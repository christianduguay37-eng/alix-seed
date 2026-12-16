#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
alix_assaut_phases_global.py — Assaut GLOBAL CaDiCaL 1.9.5 avec set_phases()
depuis nos deux vallees historiques a E=4 :
  - Schur S(6) N=538      : seuls {111, 222, 333, 444} en conflit!
  - WeakSchur WS(6) N=647 : seuls {1, 2, 3, 4, 5} en conflit!
Contrairement au LNS a fenetre figee (qui bloque sur les minima vitreux),
set_phases() laisse TOUTES les N variables libres tout en guidant CaDiCaL
directement a partir de la coloration a 99.3% valide!
"""
from __future__ import annotations

import json
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import List, Tuple

from pysat.solvers import Solver

CERVEAU_DIR = Path(r"C:\Alix\Cerveau_Alix_V4")
ETAGE5_DIR = Path(r"C:\Alix\SAUVEGARDE_ALIX\Cerveau Alix\_Unification_Alix\src\alix\etage5")
for _p in (str(CERVEAU_DIR / "c_alix_core"), str(ETAGE5_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from essaim_schur_s6 import verifier_partition_schur

STATE_FILE = CERVEAU_DIR / "etat_chasseur_inedit.json"
DECOUVERTES_DIR = CERVEAU_DIR / "decouvertes_inedites"


def verify_exact(col: List[int], k: int, weak: bool) -> int:
    N = len(col) - 1
    if not weak:
        _, c = verifier_partition_schur(col, k)
        return c
    confs = 0
    for a in range(1, N + 1):
        ca = col[a]
        for b in range(a + 1, N - a + 1):
            if col[b] == ca and col[a + b] == ca:
                confs += 1
    return confs


def global_cadical_phases(name: str, col: List[int], k: int, weak: bool, conf_budget: int = 300000) -> Tuple[bool, List[int]]:
    N = len(col) - 1
    t0 = time.perf_counter()

    def vid(x: int, c: int) -> int:
        return (x - 1) * k + c + 1

    clauses: List[List[int]] = []
    # Au moins une couleur par entier (sans AMO redondant)
    for x in range(1, N + 1):
        clauses.append([vid(x, c) for c in range(k)])
    # Toutes les clauses de Schur / WeakSchur
    for a in range(1, N + 1):
        b_start = a + 1 if weak else a
        for b in range(b_start, N - a + 1):
            s = a + b
            if a == b:
                for c in range(k):
                    clauses.append([-vid(a, c), -vid(s, c)])
            else:
                for c in range(k):
                    clauses.append([-vid(a, c), -vid(b, c), -vid(s, c)])

    # Phases initiales = ta coloration a E=4!
    phases: List[int] = []
    for x in range(1, N + 1):
        cx = col[x]
        for c in range(k):
            phases.append(vid(x, c) if c == cx else -vid(x, c))

    t_build = time.perf_counter() - t0
    print(f"\n[{name}] CNF construite : {N*k:,} vars, {len(clauses):,} clauses en {t_build:.2f}s. Lancement CaDiCaL 1.9.5 (budget={conf_budget:,})...", flush=True)

    t1 = time.perf_counter()
    with Solver(name="cd195", bootstrap_with=clauses) as solver:
        solver.set_phases(phases)
        solver.conf_budget(conf_budget)
        res = solver.solve_limited()
        stats = solver.accum_stats()
        dt = time.perf_counter() - t1
        print(f"[{name}] Verdict CaDiCaL = {res} en {dt:.2f}s | stats={stats}", flush=True)
        if res is True:
            model = set(solver.get_model() or [])
            new_col = [0] * (N + 1)
            for x in range(1, N + 1):
                for c in range(k):
                    if vid(x, c) in model:
                        new_col[x] = c
                        break
            c_ver = verify_exact(new_col, k, weak)
            print(f"[{name}] VERIFICATION INDEPENDANTE EXACTE : {c_ver} conflits !", flush=True)
            if c_ver == 0:
                DECOUVERTES_DIR.mkdir(parents=True, exist_ok=True)
                ts = datetime.now().strftime("%Y%m%d_%H%M%S")
                tag = f"RECORD_MONDIAL_{'WEAK_SCHUR_WS6' if weak else 'SCHUR_S6'}_N{N}"
                out = DECOUVERTES_DIR / f"{tag}_{ts}.json"
                out.write_text(json.dumps({"name": name, "N": N, "k": k, "weak": weak, "conflicts": 0, "col": new_col}, indent=2), encoding="utf-8")
                print(f"*** RECORD MONDIAL E=0 SAUVE DANS {out} ***", flush=True)
                return True, new_col
    return False, col


def main():
    st = json.loads(STATE_FILE.read_text(encoding="utf-8"))
    global_cadical_phases("Schur S(6) N=538", st["schur_s6"]["col"], 6, weak=False, conf_budget=250000)
    global_cadical_phases("WeakSchur WS(6) N=647", st["weak_schur_6"]["col"], 6, weak=True, conf_budget=250000)


if __name__ == "__main__":
    main()
