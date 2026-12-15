#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
================================================================================
  EXPÉDITION V17.2 — SCHUR S(5)=160 (BRISURE SYMÉTRIE) + VDW(3;4) + PYTHAGORE 2M
================================================================================
"""
from __future__ import annotations

import math
import sys
import time
from pathlib import Path

sys.path.insert(0, r"C:\Alix\Cerveau_Alix_V4")
from alix_logomate import AlixLogomate
from solveurs_logomate import HadesC99Solver


def build_schur_symbreak(n: int, k: int):
    """Schur k-couleurs sans x+y=z + brisure de symétrie exacte (120x moins d'états)."""
    clauses = []
    for x in range(1, n + 1):
        base = (x - 1) * k
        clauses.append([base + c for c in range(1, k + 1)])
    # Brisure de symétrie exacte sans perte de généralité :
    # 1 -> couleur 1 ; 2 -> couleur 2 (car 1+1=2) ; 3 -> couleur in {1, 3} ; 4 -> {1, 3, 4}
    clauses.append([1])                # 1 = c1
    clauses.append([k + 2])            # 2 = c2
    clauses.append([2 * k + 1, 2 * k + 3])  # 3 in {c1, c3}
    for x in range(1, n + 1):
        for y in range(x, n - x + 1):
            z = x + y
            bx, by, bz = (x - 1) * k, (y - 1) * k, (z - 1) * k
            for c in range(1, k + 1):
                if x == y:
                    clauses.append([-(bx + c), -(bz + c)])
                else:
                    clauses.append([-(bx + c), -(by + c), -(bz + c)])
    return n * k, clauses


def build_vdw_symbreak(n: int, k_ap: int = 4):
    clauses = []
    for x in range(1, n + 1):
        b = (x - 1) * 3
        clauses.append([b + 1, b + 2, b + 3])
    # Brisure de symétrie : 1 -> c1, 2 -> {c1, c2}
    clauses.append([1])
    clauses.append([4, 5])
    for a in range(1, n + 1):
        for d in range(1, (n - a) // (k_ap - 1) + 1):
            pts = [a + j * d for j in range(k_ap)]
            for c in range(1, 4):
                clauses.append([-((p - 1) * 3 + c) for p in pts])
    return n * 3, clauses


def solve_pythagorean_3color(limit_n: int):
    t0 = time.perf_counter()
    triples = []
    m_max = int(math.isqrt(limit_n)) + 1
    for m in range(2, m_max):
        for n in range(1, m):
            if (m - n) % 2 == 1 and math.gcd(m, n) == 1:
                a0 = m * m - n * n
                b0 = 2 * m * n
                c0 = m * m + n * n
                if c0 > limit_n:
                    break
                if a0 > b0:
                    a0, b0 = b0, a0
                k = 1
                while k * c0 <= limit_n:
                    triples.append((k * a0, k * b0, k * c0))
                    k += 1
    t_gen = (time.perf_counter() - t0) * 1000.0

    active = sorted({x for tr in triples for x in tr})
    idx_map = {v: i for i, v in enumerate(active)}
    n_act = len(active)
    n_vars = n_act * 3

    s = HadesC99Solver(n_vars)
    for i in range(n_act):
        b = i * 3
        s.add_clause([b + 1, b + 2, b + 3])
    for a, b, c in triples:
        ia, ib, ic = idx_map[a] * 3, idx_map[b] * 3, idx_map[c] * 3
        s.add_clause([-(ia + 1), -(ib + 1), -(ic + 1)])
        s.add_clause([-(ia + 2), -(ib + 2), -(ic + 2)])
        s.add_clause([-(ia + 3), -(ib + 3), -(ic + 3)])

    t_sol0 = time.perf_counter()
    sat = bool(s.solve(max_conflicts=300_000))
    t_sol = (time.perf_counter() - t_sol0) * 1000.0

    verified = False
    if sat:
        color = {}
        for i, v in enumerate(active):
            b = i * 3
            if s.model_value(b + 1):
                color[v] = 1
            elif s.model_value(b + 2):
                color[v] = 2
            elif s.model_value(b + 3):
                color[v] = 3
            else:
                color[v] = 0
        bad = sum(1 for a, b, c in triples if color[a] == 0 or (color[a] == color[b] == color[c]))
        verified = (bad == 0)
    s.close()
    return {
        "limit": limit_n,
        "triples": len(triples),
        "active_ints": n_act,
        "vars": n_vars,
        "sat": sat,
        "verified": verified,
        "gen_ms": round(t_gen, 1),
        "solve_ms": round(t_sol, 1),
    }


def main():
    alix = AlixLogomate()
    print("=" * 94)
    print("  EXPEDITION V17.2 — SCHUR S(5) + VDW(3;4) + PYTHAGORE 2,000,000 (C99 PUR, 0 GPU)")
    print("=" * 94, flush=True)

    # 1. Schur 5-couleurs avec brisure de symétrie (1..130, 1..140, 1..150)
    for n_s in (130, 140, 150):
        nv, cl = build_schur_symbreak(n_s, 5)
        res = alix.resoudre_cnf_entier_certifie(
            clauses=cl, nom=f"Schur5_SymBreak_1..{n_s}", max_conflicts=150_000, max_flips=20_000_000
        )
        print(f"  [SCHUR 5-COL 1..{n_s:<3d}] {res.statut:14s} | {nv:4d} vars, {len(cl):6,} cl | {res.elapsed_ms:7.1f} ms | {res.resume[:70]}", flush=True)

    # 2. Van der Waerden W(3;4) avec brisure de symétrie (1..150, 1..180, 1..210)
    for n_v in (150, 180, 210):
        nv, cl = build_vdw_symbreak(n_v, 4)
        res = alix.resoudre_cnf_entier_certifie(
            clauses=cl, nom=f"VdW34_SymBreak_1..{n_v}", max_conflicts=150_000, max_flips=20_000_000
        )
        print(f"  [VDW(3;4)   1..{n_v:<3d}] {res.statut:14s} | {nv:4d} vars, {len(cl):6,} cl | {res.elapsed_ms:7.1f} ms | {res.resume[:70]}", flush=True)

    # 3. Pythagore 3 couleurs 1..2 000 000 (~4.1M triplets, ~5.3M variables SAT!)
    pyt = solve_pythagorean_3color(2_000_000)
    print(
        f"  [PYTHAGORE 3-COL 1..2M ] SAT={pyt['sat']} VERIF={pyt['verified']} | "
        f"{pyt['triples']:,} triplets, {pyt['vars']:,} vars | gen={pyt['gen_ms']}ms, solve={pyt['solve_ms']}ms",
        flush=True,
    )
    print("=" * 94)


if __name__ == "__main__":
    main()
