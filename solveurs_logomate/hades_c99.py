#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Pont ctypes zéro-surcharge vers `alix_hades_core.dll` / `.so` / `.dylib` (C99 natif V16.1).
Compatible 100 % avec l'API de `solveurs_logomate.hades_dpll_t.Solver` (mode SAT pur).
"""
from __future__ import annotations

import ctypes
import os
import platform
from pathlib import Path
from typing import Iterable, List, Optional, Sequence

HERE = Path(__file__).resolve().parent


def _find_lib_path() -> Optional[Path]:
    sys_name = platform.system().lower()
    names = (
        ["alix_hades_core.dll"] if sys_name == "windows"
        else ["libalix_hades_core.dylib", "alix_hades_core.dylib"] if sys_name == "darwin"
        else ["libalix_hades_core.so", "alix_hades_core.so"]
    )
    for nm in names:
        p = HERE / nm
        if p.exists():
            return p
    return None


_LIB = None
_LIB_TRIED = False


def _load_lib():
    global _LIB, _LIB_TRIED
    if _LIB_TRIED:
        return _LIB
    _LIB_TRIED = True
    p = _find_lib_path()
    if p is None:
        return None
    try:
        lib = ctypes.CDLL(str(p))
        lib.hades_new.argtypes = [ctypes.c_int32]
        lib.hades_new.restype = ctypes.c_void_p

        lib.hades_free.argtypes = [ctypes.c_void_p]
        lib.hades_free.restype = None

        lib.hades_new_var.argtypes = [ctypes.c_void_p]
        lib.hades_new_var.restype = ctypes.c_int32

        lib.hades_add_clause.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_int32), ctypes.c_int32]
        lib.hades_add_clause.restype = ctypes.c_int32

        lib.hades_add_clauses_bulk.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_int32), ctypes.c_int32]
        lib.hades_add_clauses_bulk.restype = ctypes.c_int32

        lib.hades_solve.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_int32), ctypes.c_int32, ctypes.c_int64]
        lib.hades_solve.restype = ctypes.c_int32

        lib.hades_get_model.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_int8), ctypes.c_int32]
        lib.hades_get_model.restype = None

        lib.hades_get_core.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_int32), ctypes.c_int32]
        lib.hades_get_core.restype = ctypes.c_int32

        lib.hades_get_stats.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint64)]
        lib.hades_get_stats.restype = None

        if hasattr(lib, "hades_solve_parallel"):
            lib.hades_solve_parallel.argtypes = [
                ctypes.c_void_p, ctypes.c_int32, ctypes.c_int64, ctypes.c_int64, ctypes.POINTER(ctypes.c_int32)
            ]
            lib.hades_solve_parallel.restype = ctypes.c_int32

        _LIB = lib
    except Exception:
        _LIB = None
    return _LIB


def hades_c99_available() -> bool:
    return _load_lib() is not None


class HadesC99Solver:
    """
    Solveur CDCL C99 natif à interface drop-in avec `hades_dpll_t.Solver`.
    Bufferise les clauses ajoutées et les envoie en lot (`hades_add_clauses_bulk`)
    juste avant `solve()`, supprimant 99 % du coût FFI Python -> C !
    """

    def __init__(self, nvars_hint: int = 0):
        lib = _load_lib()
        if lib is None:
            raise RuntimeError("Bibliothèque C99 `alix_hades_core` absente (lancez `python solveurs_logomate/build_hades_c99.py`).")
        self._lib = lib
        self._h = lib.hades_new(int(nvars_hint))
        self.ok: bool = True
        self.nvars: int = max(0, int(nvars_hint))
        self.model: List[bool] = [False] * (self.nvars + 1)
        self.core: List[int] = []
        self.n_conflicts: int = 0
        self.n_decisions: int = 0
        self.n_props: int = 0
        self.n_restarts: int = 0
        self.n_clauses_added: int = 0
        self.last_winner_kind: str = "CDCL"
        self._pending_flat: List[int] = []

    def __del__(self):
        self.close()

    def close(self) -> None:
        h = getattr(self, "_h", None)
        if h:
            try:
                self._lib.hades_free(h)
            except Exception:
                pass
            self._h = None

    def new_var(self) -> int:
        self.nvars += 1
        return self.nvars

    def add_clause(self, lits: Iterable[int]) -> bool:
        if not self.ok:
            return False
        buf = self._pending_flat
        mv = self.nvars
        empty = True
        for l in lits:
            li = int(l)
            al = li if li > 0 else -li
            if al > mv:
                mv = al
            buf.append(li)
            empty = False
        if mv > self.nvars:
            self.nvars = mv
        if empty:
            self.ok = False
            return False
        buf.append(0)
        self.n_clauses_added += 1
        return True

    def add_soft(self, lits: Iterable[int]) -> int:
        sel = self.new_var()
        self.add_clause([-sel, *lits])
        return sel

    def _flush_clauses(self) -> bool:
        if not self._pending_flat:
            return self.ok
        if not self.ok:
            self._pending_flat.clear()
            return False
        n = len(self._pending_flat)
        arr = (ctypes.c_int32 * n)(*self._pending_flat)
        self._pending_flat.clear()
        ok = bool(self._lib.hades_add_clauses_bulk(self._h, arr, n))
        if not ok:
            self.ok = False
        return self.ok

    def _sync_stats(self) -> None:
        st = (ctypes.c_uint64 * 4)()
        self._lib.hades_get_stats(self._h, st)
        self.n_conflicts = int(st[0])
        self.n_decisions = int(st[1])
        self.n_props = int(st[2])
        self.n_restarts = int(st[3])

    def solve(
        self,
        assumptions: Sequence[int] = (),
        max_conflicts: Optional[int] = None,
        n_threads: int = 0,
        max_flips: int = 8_000_000,
    ) -> Optional[bool]:
        """
        Résout la formule CNF :
          - `n_threads == 0` (auto) : sur les grosses instances sans assomptions (`>= 2500` clauses),
            déclenche automatiquement le Portfolio Multi-Cœurs C99 (CDCL diversifiés + ProbSAT natif) !
          - `n_threads == 1` : CDCL mono-cœur déterministe.
        """
        self.core = []
        if not self._flush_clauses():
            self._sync_stats()
            return False

        n_a = len(assumptions) if self.nvars > 0 else 0
        mc = -1 if max_conflicts is None else int(max_conflicts)

        use_par = (
            n_a == 0
            and hasattr(self._lib, "hades_solve_parallel")
            and (n_threads > 1 or (n_threads == 0 and self.n_clauses_added >= 2500))
        )
        if use_par:
            nth = n_threads if n_threads > 1 else min(8, max(2, os.cpu_count() or 4))
            wkind = ctypes.c_int32(0)
            rc = int(self._lib.hades_solve_parallel(self._h, int(nth), mc, int(max_flips), ctypes.byref(wkind)))
            self.last_winner_kind = "ProbSAT_C99" if wkind.value == 2 else f"CDCL_Portfolio_{nth}T"
        else:
            a_arr = (ctypes.c_int32 * n_a)(*(int(x) for x in assumptions)) if n_a > 0 else None
            rc = int(self._lib.hades_solve(self._h, a_arr, n_a, mc))
            self.last_winner_kind = "CDCL_1T"

        self._sync_stats()
        if rc == 1:
            if self.nvars > 0:
                mbuf = (ctypes.c_int8 * self.nvars)()
                self._lib.hades_get_model(self._h, mbuf, self.nvars)
                self.model = [False] + [bool(mbuf[i]) for i in range(self.nvars)]
            else:
                self.model = [False]
            return True
        if rc == 0:
            if n_a > 0:
                cbuf = (ctypes.c_int32 * max(1, n_a + 4))()
                clen = int(self._lib.hades_get_core(self._h, cbuf, len(cbuf)))
                self.core = [int(cbuf[i]) for i in range(min(clen, len(cbuf)))]
            return False
        return None

    def model_value(self, lit: int) -> bool:
        al = lit if lit > 0 else -lit
        v = self.model[al] if al < len(self.model) else False
        return v if lit > 0 else (not v)

    def minimal_unsat_subset(self, assumptions: Sequence[int]) -> Optional[List[int]]:
        assumps = list(dict.fromkeys(int(x) for x in assumptions))
        if self.solve(assumps):
            return None
        core = set(self.core)
        todo = [a for a in assumps if a in core]
        keep: List[int] = []
        while todo:
            a = todo.pop()
            if self.solve(keep + todo):
                keep.append(a)
            else:
                core = set(self.core)
                todo = [x for x in todo if x in core]
        return keep
