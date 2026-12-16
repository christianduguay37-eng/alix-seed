# -*- coding: utf-8 -*-
"""
alix_turbo_bridge.py — Pont C99 AVX2/POPCNT multi-coeurs (6 coeurs paralleles sans GIL).
Lance 6 repliques paralleles (Essaim TH114 / Parallel Tempering) dans alix_chasseur_turbo.dll
et retourne le meilleur etat exact trouve.
"""
from __future__ import annotations

import ctypes
import random
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import List, Tuple

DLL_PATH = Path(__file__).resolve().parent / "alix_chasseur_turbo.dll"
_DLL = ctypes.CDLL(str(DLL_PATH))

# Signatures C99 exactes
_DLL.c_schur_sa.argtypes = [
    ctypes.POINTER(ctypes.c_int), ctypes.c_int, ctypes.c_int,
    ctypes.c_int, ctypes.c_uint64, ctypes.c_int, ctypes.c_double, ctypes.c_double,
]
_DLL.c_schur_sa.restype = ctypes.c_int

_DLL.c_schur_mitose_lignee.argtypes = [
    ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_uint8), ctypes.POINTER(ctypes.c_uint8),
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_uint64, ctypes.c_int, ctypes.c_int,
]
_DLL.c_schur_mitose_lignee.restype = ctypes.c_int

_DLL.c_conway99_sa.argtypes = [
    ctypes.POINTER(ctypes.c_uint64), ctypes.POINTER(ctypes.c_uint64),
    ctypes.c_int, ctypes.c_uint64,
]
_DLL.c_conway99_sa.restype = ctypes.c_int

_DLL.c_schur_onde_zero.argtypes = [
    ctypes.POINTER(ctypes.c_int), ctypes.c_int, ctypes.c_int,
    ctypes.c_int, ctypes.c_uint64, ctypes.c_int, ctypes.c_int,
]
_DLL.c_schur_onde_zero.restype = ctypes.c_int

_DLL.c_vdw_sa.argtypes = [
    ctypes.POINTER(ctypes.c_int), ctypes.c_int, ctypes.c_int,
    ctypes.c_int, ctypes.c_int, ctypes.c_uint64,
]
_DLL.c_vdw_sa.restype = ctypes.c_int

_DLL.c_ramsey_3333_sa.argtypes = [
    ctypes.POINTER(ctypes.c_int), ctypes.c_int, ctypes.c_int,
    ctypes.c_int, ctypes.c_uint64,
]
_DLL.c_ramsey_3333_sa.restype = ctypes.c_int

_DLL.c_ramsey_2col_sa.argtypes = [
    ctypes.POINTER(ctypes.c_uint64), ctypes.c_int, ctypes.c_int,
    ctypes.c_int, ctypes.c_int, ctypes.c_uint64,
]
_DLL.c_ramsey_2col_sa.restype = ctypes.c_int

_DLL.c_mols10_sa.argtypes = [
    ctypes.POINTER(ctypes.c_int), ctypes.c_int, ctypes.c_uint64,
]
_DLL.c_mols10_sa.restype = ctypes.c_int

_DLL.c_ising_sa.argtypes = [
    ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
    ctypes.c_int, ctypes.c_int, ctypes.c_uint64,
]
_DLL.c_ising_sa.restype = ctypes.c_int

N_WORKERS = 6
_POOL = ThreadPoolExecutor(max_workers=N_WORKERS)


def turbo_schur_6cores(
    col: List[int], N: int, k: int, weak: int = 0, iters_per_core: int = 350000,
    rng: random.Random | None = None, pieges: List[int] | None = None, succes: List[int] | None = None,
) -> Tuple[int, List[int]]:
    """
    6 coeurs C99 paralleles combinant :
      - Coeurs 0, 1 : Mitose MEMOIRE DE LIGNEE + SUCCES (TH116/TH118 + mitose_succes.py)
                      -> herite des pieges rayes ET des blocs gagnants!
      - Coeurs 2, 3 : Chiralite miroir gauche/droite + croisement enantiomere
      - Coeurs 4, 5 : Rupture vitreuse 35% + Big Bang neuf (100% vierge)
    """
    r = rng or random.Random()
    temps = [(0.45, 0.03), (0.60, 0.03), (0.80, 0.04), (1.05, 0.04), (1.35, 0.05), (0.55, 0.02)]
    sz_p = (N + 1) * k
    base_pieges = pieges if (pieges is not None and len(pieges) == sz_p) else [0] * sz_p
    base_succes = succes if (succes is not None and len(succes) == sz_p) else [0] * sz_p

    def _worker(wid: int) -> Tuple[int, List[int], List[int] | None]:
        local_col = list(col)
        seed = r.getrandbits(63) | 1
        if wid in (0, 1):
            # MITOSE AVEC MEMOIRE DE LIGNEE + HERITAGE DES REUSSITES (Christian Duguay)
            p_arr = (ctypes.c_uint8 * sz_p)(*base_pieges)
            s_arr = (ctypes.c_uint8 * sz_p)(*base_succes)
            arr = (ctypes.c_int * (N + 1))(*local_col)
            patience = 8000 if wid == 0 else 15000
            e = _DLL.c_schur_mitose_lignee(arr, p_arr, s_arr, N, k, iters_per_core, seed, weak, patience)
            return e, [arr[i] for i in range(N + 1)], [int(p_arr[i]) for i in range(sz_p)]

        if wid == 2:
            # Brisure chirale miroir gauche/droite
            piv = r.randint(N // 3, (2 * N) // 3)
            sh = r.randint(1, k - 1)
            for x in range(piv, min(N + 1, piv + 24)):
                local_col[x] = (local_col[N + 1 - x] + sh) % k
        elif wid == 3:
            # Croisement enantiomere miroir
            a_w = r.randint(1, N - 30)
            for x in range(a_w, a_w + 26):
                if r.random() < 0.65:
                    local_col[x] = col[N + 1 - x]
        elif wid == 4:
            # Rupture vitreuse massive (detruit 35% de la structure pour sauter hors du minimum vitreux!)
            for x in r.sample(range(1, N + 1), max(20, int(N * 0.35))):
                local_col[x] = r.randrange(k)
        elif wid == 5:
            # Big Bang neuf : nouvelle vallee vierge depuis zero en C99 (evite l'impasse vitreuse!)
            local_col = [0] + [r.randrange(k) for _ in range(N)]

        arr = (ctypes.c_int * (N + 1))(*local_col)
        t0, t1 = temps[wid]
        e = _DLL.c_schur_sa(arr, N, k, iters_per_core, seed, weak, t0, t1)
        return e, [arr[i] for i in range(N + 1)], None

    results = list(_POOL.map(_worker, range(N_WORKERS)))
    # Fusionner la memoire de lignee apprise par les descendants 0 et 1 (avec evaporation douce TH118)
    if pieges is not None and len(pieges) == sz_p:
        for _, _, p_out in results:
            if p_out is not None:
                for i in range(sz_p):
                    if pieges[i] != 255 and p_out[i] > pieges[i]:
                        pieges[i] = min(20, p_out[i])
        # Evaporation douce pour ne jamais saturer la grille (regle TH118)
        if r.random() < 0.25:
            for i in range(sz_p):
                if 0 < pieges[i] < 255:
                    pieges[i] -= 1

    results.sort(key=lambda x: x[0])
    return results[0][0], results[0][1]


def turbo_vdw_6cores(col: List[int], N: int, k_ap: int, r_col: int, iters_per_core: int = 120000, rng: random.Random | None = None) -> Tuple[int, List[int]]:
    r = rng or random.Random()

    def _worker(wid: int) -> Tuple[int, List[int]]:
        local_col = list(col)
        if wid in (2, 3):
            for idx in r.sample(range(N), 10 + wid * 4):
                local_col[idx] = (local_col[idx] + r.randint(1, r_col - 1)) % r_col
        elif wid == 4:
            # Rupture vitreuse 35%
            for idx in r.sample(range(N), max(15, int(N * 0.35))):
                local_col[idx] = r.randrange(r_col)
        elif wid == 5:
            # Big Bang neuf : nouvelle vallee vierge en C99!
            local_col = [r.randrange(r_col) for _ in range(N)]
        arr = (ctypes.c_int * N)(*local_col)
        seed = r.getrandbits(63) | 1
        e = _DLL.c_vdw_sa(arr, N, k_ap, r_col, iters_per_core, seed)
        return e, [arr[i] for i in range(N)]

    results = list(_POOL.map(_worker, range(N_WORKERS)))
    results.sort(key=lambda x: x[0])
    return results[0]


def turbo_conway99_6cores(lo: List[int], hi: List[int], iters_per_core: int = 80000, rng: random.Random | None = None) -> Tuple[int, List[int], List[int]]:
    """6 coeurs C99 128-bit POPCNT sur le Probleme des 99 sommets de Conway SRG(99,14,1,2)."""
    r = rng or random.Random()

    def _worker(wid: int) -> Tuple[int, List[int], List[int]]:
        loc_lo = list(lo)
        loc_hi = list(hi)
        if wid in (2, 3):
            # Perturbation chirale de 15 aretes
            for _ in range(15):
                u, v = r.sample(range(99), 2)
                if v < 64: loc_lo[u] ^= (1 << v)
                else: loc_hi[u] ^= (1 << (v - 64))
                if u < 64: loc_lo[v] ^= (1 << u)
                else: loc_hi[v] ^= (1 << (u - 64))
        elif wid == 4:
            # Rupture vitreuse 80 aretes
            for _ in range(80):
                u, v = r.sample(range(99), 2)
                if v < 64: loc_lo[u] ^= (1 << v)
                else: loc_hi[u] ^= (1 << (v - 64))
                if u < 64: loc_lo[v] ^= (1 << u)
                else: loc_hi[v] ^= (1 << (u - 64))
        elif wid == 5:
            # Nouveau graphe aleatoire 14-regulier approx (p = 14/98 = 1/7)
            loc_lo = [0] * 99
            loc_hi = [0] * 99
            for i in range(99):
                for j in range(i + 1, 99):
                    if r.random() < (14.0 / 98.0):
                        if j < 64: loc_lo[i] |= (1 << j)
                        else: loc_hi[i] |= (1 << (j - 64))
                        if i < 64: loc_lo[j] |= (1 << i)
                        else: loc_hi[j] |= (1 << (i - 64))

        a_lo = (ctypes.c_uint64 * 99)(*loc_lo)
        a_hi = (ctypes.c_uint64 * 99)(*loc_hi)
        seed = r.getrandbits(63) | 1
        e = _DLL.c_conway99_sa(a_lo, a_hi, iters_per_core, seed)
        return e, [int(a_lo[i]) for i in range(99)], [int(a_hi[i]) for i in range(99)]

    results = list(_POOL.map(_worker, range(N_WORKERS)))
    results.sort(key=lambda x: x[0])
    return results[0]


def turbo_onde_zero_6cores(
    col: List[int], N: int, k: int, weak: int = 0, steps_per_core: int = 100000, rng: random.Random | None = None
) -> Tuple[int, List[int]]:
    """
    L'Onde du Zero (0 = Vide et Tout) sans plafond rigide sur 6 coeurs C99 paralleles!
    Chaque coeur explore une profondeur de cascade max_z differente (30 -> 320 entiers)
    pour franchir les cols d'energie jusqu'a 600,000 cascades/tir!
    """
    r = rng or random.Random()
    max_zs = [30, 55, 90, 140, 200, 320]

    def _worker(wid: int) -> Tuple[int, List[int]]:
        arr = (ctypes.c_int * (N + 1))(*col)
        seed = r.getrandbits(63) | 1
        z = _DLL.c_schur_onde_zero(arr, N, k, steps_per_core, seed, weak, max_zs[wid])
        return z, [arr[i] for i in range(N + 1)]

    results = list(_POOL.map(_worker, range(N_WORKERS)))
    results.sort(key=lambda x: x[0])
    return results[0]


def turbo_ramsey_3333_6cores(edges: List[List[int]], N: int, k: int = 4, iters_per_core: int = 250000, rng: random.Random | None = None) -> Tuple[int, List[List[int]]]:
    r = rng or random.Random()
    flat = [edges[i][j] for i in range(N) for j in range(N)]

    def _worker(wid: int) -> Tuple[int, List[int]]:
        loc = list(flat)
        if wid in (2, 3):
            for _ in range(10 + wid * 6):
                u, v = r.sample(range(N), 2)
                nc = (loc[u * N + v] + r.randint(1, k - 1)) % k
                loc[u * N + v] = loc[v * N + u] = nc
        elif wid == 4:
            # Rupture vitreuse 30% des aretes
            for _ in range((N * (N - 1)) // 6):
                u, v = r.sample(range(N), 2)
                nc = r.randrange(k)
                loc[u * N + v] = loc[v * N + u] = nc
        elif wid == 5:
            # Big Bang neuf sur K_N
            for i in range(N):
                for j in range(i + 1, N):
                    nc = r.randrange(k)
                    loc[i * N + j] = loc[j * N + i] = nc
        arr = (ctypes.c_int * (N * N))(*loc)
        seed = r.getrandbits(63) | 1
        e = _DLL.c_ramsey_3333_sa(arr, N, k, iters_per_core, seed)
        return e, [arr[i] for i in range(N * N)]

    results = list(_POOL.map(_worker, range(N_WORKERS)))
    results.sort(key=lambda x: x[0])
    best_e, best_flat = results[0]
    mat = [best_flat[i * N : (i + 1) * N] for i in range(N)]
    return best_e, mat


def turbo_ramsey_2col_6cores(adj: List[int], N: int, s: int, t: int, iters_per_core: int = 3000, rng: random.Random | None = None) -> Tuple[int, List[int]]:
    r = rng or random.Random()

    def _worker(wid: int) -> Tuple[int, List[int]]:
        loc = list(adj)
        if wid >= 2:
            for _ in range(4 + wid * 2):
                u, v = r.sample(range(N), 2)
                loc[u] ^= (1 << v)
                loc[v] ^= (1 << u)
        arr = (ctypes.c_uint64 * N)(*loc)
        seed = r.getrandbits(63) | 1
        e = _DLL.c_ramsey_2col_sa(arr, N, s, t, iters_per_core, seed)
        return e, [int(arr[i]) for i in range(N)]

    results = list(_POOL.map(_worker, range(N_WORKERS)))
    results.sort(key=lambda x: x[0])
    return results[0]


def turbo_conway99_6cores(lo: List[int], hi: List[int], iters_per_core: int = 80000, rng: random.Random | None = None) -> Tuple[int, List[int], List[int]]:
    """6 coeurs C99 128-bit POPCNT sur le Probleme des 99 sommets de Conway SRG(99,14,1,2)."""
    r = rng or random.Random()

    def _worker(wid: int) -> Tuple[int, List[int], List[int]]:
        loc_lo = list(lo)
        loc_hi = list(hi)
        if wid in (2, 3):
            # Perturbation chirale de 15 aretes
            for _ in range(15):
                u, v = r.sample(range(99), 2)
                if v < 64: loc_lo[u] ^= (1 << v)
                else: loc_hi[u] ^= (1 << (v - 64))
                if u < 64: loc_lo[v] ^= (1 << u)
                else: loc_hi[v] ^= (1 << (u - 64))
        elif wid == 4:
            # Rupture vitreuse 80 aretes
            for _ in range(80):
                u, v = r.sample(range(99), 2)
                if v < 64: loc_lo[u] ^= (1 << v)
                else: loc_hi[u] ^= (1 << (v - 64))
                if u < 64: loc_lo[v] ^= (1 << u)
                else: loc_hi[v] ^= (1 << (u - 64))
        elif wid == 5:
            # Nouveau graphe aleatoire 14-regulier approx (p = 14/98 = 1/7)
            loc_lo = [0] * 99
            loc_hi = [0] * 99
            for i in range(99):
                for j in range(i + 1, 99):
                    if r.random() < (14.0 / 98.0):
                        if j < 64: loc_lo[i] |= (1 << j)
                        else: loc_hi[i] |= (1 << (j - 64))
                        if i < 64: loc_lo[j] |= (1 << i)
                        else: loc_hi[j] |= (1 << (i - 64))

        a_lo = (ctypes.c_uint64 * 99)(*loc_lo)
        a_hi = (ctypes.c_uint64 * 99)(*loc_hi)
        seed = r.getrandbits(63) | 1
        e = _DLL.c_conway99_sa(a_lo, a_hi, iters_per_core, seed)
        return e, [int(a_lo[i]) for i in range(99)], [int(a_hi[i]) for i in range(99)]

    results = list(_POOL.map(_worker, range(N_WORKERS)))
    results.sort(key=lambda x: x[0])
    return results[0]


def turbo_onde_zero_6cores(
    col: List[int], N: int, k: int, weak: int = 0, steps_per_core: int = 100000, rng: random.Random | None = None
) -> Tuple[int, List[int]]:
    """
    L'Onde du Zero (0 = Vide et Tout) sans plafond rigide sur 6 coeurs C99 paralleles!
    Chaque coeur explore une profondeur de cascade max_z differente (30 -> 320 entiers)
    pour franchir les cols d'energie jusqu'a 600,000 cascades/tir!
    """
    r = rng or random.Random()
    max_zs = [30, 55, 90, 140, 200, 320]

    def _worker(wid: int) -> Tuple[int, List[int]]:
        arr = (ctypes.c_int * (N + 1))(*col)
        seed = r.getrandbits(63) | 1
        z = _DLL.c_schur_onde_zero(arr, N, k, steps_per_core, seed, weak, max_zs[wid])
        return z, [arr[i] for i in range(N + 1)]

    results = list(_POOL.map(_worker, range(N_WORKERS)))
    results.sort(key=lambda x: x[0])
    return results[0]


def turbo_mols10_6cores(sq: List[List[List[int]]], iters_per_core: int = 120000, rng: random.Random | None = None) -> Tuple[int, List[List[List[int]]]]:
    r = rng or random.Random()
    flat = [sq[m][row][col] for m in range(3) for row in range(10) for col in range(10)]

    def _worker(wid: int) -> Tuple[int, List[int]]:
        loc = list(flat)
        if wid >= 2:
            for _ in range(4 + wid * 2):
                m = r.randrange(3)
                row = r.randrange(10)
                c1, c2 = r.sample(range(10), 2)
                i1, i2 = m * 100 + row * 10 + c1, m * 100 + row * 10 + c2
                loc[i1], loc[i2] = loc[i2], loc[i1]
        arr = (ctypes.c_int * 300)(*loc)
        seed = r.getrandbits(63) | 1
        e = _DLL.c_mols10_sa(arr, iters_per_core, seed)
        return e, [arr[i] for i in range(300)]

    results = list(_POOL.map(_worker, range(N_WORKERS)))
    results.sort(key=lambda x: x[0])
    best_e, best_flat = results[0]
    out = [[[best_flat[m * 100 + row * 10 + col] for col in range(10)] for row in range(10)] for m in range(3)]
    return best_e, out


def turbo_ising_6cores(spins: List[int], J_h: List[int], J_v: List[int], L: int, iters_per_core: int = 300000, rng: random.Random | None = None) -> Tuple[int, List[int]]:
    r = rng or random.Random()
    N = L * L
    jh_arr = (ctypes.c_int * N)(*J_h)
    jv_arr = (ctypes.c_int * N)(*J_v)

    def _worker(wid: int) -> Tuple[int, List[int]]:
        loc = list(spins)
        if wid >= 2:
            for idx in r.sample(range(N), 4 + wid * 2):
                loc[idx] = -loc[idx]
        arr = (ctypes.c_int * N)(*loc)
        seed = r.getrandbits(63) | 1
        e = _DLL.c_ising_sa(arr, jh_arr, jv_arr, L, iters_per_core, seed)
        return e, [arr[i] for i in range(N)]

    results = list(_POOL.map(_worker, range(N_WORKERS)))
    results.sort(key=lambda x: x[0])
    return results[0]


def turbo_conway99_6cores(lo: List[int], hi: List[int], iters_per_core: int = 80000, rng: random.Random | None = None) -> Tuple[int, List[int], List[int]]:
    """6 coeurs C99 128-bit POPCNT sur le Probleme des 99 sommets de Conway SRG(99,14,1,2)."""
    r = rng or random.Random()

    def _worker(wid: int) -> Tuple[int, List[int], List[int]]:
        loc_lo = list(lo)
        loc_hi = list(hi)
        if wid in (2, 3):
            # Perturbation chirale de 15 aretes
            for _ in range(15):
                u, v = r.sample(range(99), 2)
                if v < 64: loc_lo[u] ^= (1 << v)
                else: loc_hi[u] ^= (1 << (v - 64))
                if u < 64: loc_lo[v] ^= (1 << u)
                else: loc_hi[v] ^= (1 << (u - 64))
        elif wid == 4:
            # Rupture vitreuse 80 aretes
            for _ in range(80):
                u, v = r.sample(range(99), 2)
                if v < 64: loc_lo[u] ^= (1 << v)
                else: loc_hi[u] ^= (1 << (v - 64))
                if u < 64: loc_lo[v] ^= (1 << u)
                else: loc_hi[v] ^= (1 << (u - 64))
        elif wid == 5:
            # Nouveau graphe aleatoire 14-regulier approx (p = 14/98 = 1/7)
            loc_lo = [0] * 99
            loc_hi = [0] * 99
            for i in range(99):
                for j in range(i + 1, 99):
                    if r.random() < (14.0 / 98.0):
                        if j < 64: loc_lo[i] |= (1 << j)
                        else: loc_hi[i] |= (1 << (j - 64))
                        if i < 64: loc_lo[j] |= (1 << i)
                        else: loc_hi[j] |= (1 << (i - 64))

        a_lo = (ctypes.c_uint64 * 99)(*loc_lo)
        a_hi = (ctypes.c_uint64 * 99)(*loc_hi)
        seed = r.getrandbits(63) | 1
        e = _DLL.c_conway99_sa(a_lo, a_hi, iters_per_core, seed)
        return e, [int(a_lo[i]) for i in range(99)], [int(a_hi[i]) for i in range(99)]

    results = list(_POOL.map(_worker, range(N_WORKERS)))
    results.sort(key=lambda x: x[0])
    return results[0]


def turbo_onde_zero_6cores(
    col: List[int], N: int, k: int, weak: int = 0, steps_per_core: int = 100000, rng: random.Random | None = None
) -> Tuple[int, List[int]]:
    """
    L'Onde du Zero (0 = Vide et Tout) sans plafond rigide sur 6 coeurs C99 paralleles!
    Chaque coeur explore une profondeur de cascade max_z differente (30 -> 320 entiers)
    pour franchir les cols d'energie jusqu'a 600,000 cascades/tir!
    """
    r = rng or random.Random()
    max_zs = [30, 55, 90, 140, 200, 320]

    def _worker(wid: int) -> Tuple[int, List[int]]:
        arr = (ctypes.c_int * (N + 1))(*col)
        seed = r.getrandbits(63) | 1
        z = _DLL.c_schur_onde_zero(arr, N, k, steps_per_core, seed, weak, max_zs[wid])
        return z, [arr[i] for i in range(N + 1)]

    results = list(_POOL.map(_worker, range(N_WORKERS)))
    results.sort(key=lambda x: x[0])
    return results[0]
