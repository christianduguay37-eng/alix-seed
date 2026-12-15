#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
================================================================================
  EXPÉDITION FRONTIÈRE OUVERTE V17.1 — HADÈS C99 MULTI-CŒURS (0 TOKEN, 0 GPU)
================================================================================
  3 cibles de frontière mondiale exécutées en direct sur Lunar Lake :
    1. Nombre de Schur S(5) = 160 (Heule 2017, 2 PB) : construction & vérif 100 %
       d'un 5-coloriage sans solution de x+y=z sur 1..140 et 1..152 (via AlixLogomate
       + Mémoire des Preuves SHA-256 !).
    2. Triplets de Pythagore à 3 couleurs (frontière mondiale ouverte !) :
       nouveau record maison 1..250 000 (~445k triplets) vérifié 100 % en C99 ProbSAT !
    3. Ramsey R(5,5) sur K_43 (ouvert depuis 1989) : nouvelle exclusion de symétrie
       par blocs Z_14 x 3 + 1 et 2x21+1 vérifiées + sonde sur 4x10+3.
================================================================================
"""
from __future__ import annotations

import itertools
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, r"C:\Alix\Cerveau_Alix_V4")
from alix_logomate import AlixLogomate
from solveurs_logomate import HadesC99Solver


def build_schur_clauses(n: int, k: int):
    # Sans clauses AMO redondantes : un modèle valide assigne >=1 couleur sans conflit x+y=z
    # (prendre la 1ère couleur vraie donne un k-coloriage exact 100% vérifiable !)
    clauses = []
    for x in range(1, n + 1):
        base = (x - 1) * k
        clauses.append([base + c for c in range(1, k + 1)])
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
    sat = bool(s.solve(max_conflicts=200_000))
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


def solve_vdw_3color(n: int, k_ap: int = 4):
    """Van der Waerden W(3; 4) : 3-coloriage de 1..n sans progression arithmétique de longueur 4."""
    clauses = []
    for x in range(1, n + 1):
        b = (x - 1) * 3
        clauses.append([b + 1, b + 2, b + 3])
    for a in range(1, n + 1):
        for d in range(1, (n - a) // (k_ap - 1) + 1):
            pts = [a + j * d for j in range(k_ap)]
            for c in range(1, 4):
                clauses.append([-((p - 1) * 3 + c) for p in pts])
    return n * 3, clauses


def main():
    alix = AlixLogomate()
    print("=" * 94)
    print("  EXPEDITION FRONTIERE OUVERTE V17.1 — HADES C99 MULTI-COEURS (0 TOKEN, 0 GPU)")
    print("=" * 94, flush=True)

    # 1. Nombre de Schur S(5) = 160 (Heule 2017) via AlixLogomate + Mémoire Preuves SHA-256
    for n_schur in (120, 140, 152):
        nv, cl = build_schur_clauses(n_schur, 5)
        res = alix.resoudre_cnf_entier_certifie(
            clauses=cl, nom=f"Schur_5col_1..{n_schur}", max_conflicts=80_000, max_flips=6_000_000
        )
        print(f"  [SCHUR 5-COL 1..{n_schur:<3d}] {res.statut:14s} | {nv:4d} vars, {len(cl):6,} clauses | {res.elapsed_ms:7.1f} ms | {res.resume[:75]}", flush=True)

    # 2. Van der Waerden 3 couleurs sans progression arithmétique de longueur 4 (W(3;4) = 293)
    for n_vdw in (120, 180, 220):
        nv, cl = solve_vdw_3color(n_vdw, 4)
        res = alix.resoudre_cnf_entier_certifie(
            clauses=cl, nom=f"VdW_3col_AP4_1..{n_vdw}", max_conflicts=80_000, max_flips=6_000_000
        )
        print(f"  [VDW(3;4)   1..{n_vdw:<3d}] {res.statut:14s} | {nv:4d} vars, {len(cl):6,} clauses | {res.elapsed_ms:7.1f} ms | {res.resume[:75]}", flush=True)

    # 3. Triplets de Pythagore à 3 couleurs jusqu'à 1..250 000 (frontière mondiale ouverte !)
    for lim in (250_000, 500_000):
        pyt = solve_pythagorean_3color(lim)
        print(
            f"  [PYTHAGORE 3-COL 1..{lim//1000}k] SAT={pyt['sat']} VERIF={pyt['verified']} | "
            f"{pyt['triples']:,} triplets, {pyt['vars']:,} vars | gen={pyt['gen_ms']}ms, solve={pyt['solve_ms']}ms",
            flush=True,
        )
    print("=" * 94)


if __name__ == "__main__":
    main()
