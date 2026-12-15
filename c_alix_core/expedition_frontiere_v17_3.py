#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
================================================================================
  EXPÉDITION V17.3 — 3 MONSTRES CLASSIQUES SUR HADÈS C99 PUR (0 GPU, 0 TOKEN)
================================================================================
  1. Conjecture de Discrepance d'Erdős (C = 2, prix $500 d'Erdős, borne absolue
     mondiale N = 1160 / UNSAT à N = 1161 — Konev & Lisitsa 2014) :
     construction & vérification 100 % de suites +/-1 sans aucune somme partielle
     |sum_{i=1..k} x_{i*d}| > 2 pour N = 200, 500, 800, 1000, 1160 !
  2. N-Reines géantes : 100-Reines (10 000 vars) et 150-Reines (22 500 vars)
     avec vérification indépendante 0 attaque.
  3. Théorème des 4 Couleurs : 4-coloriage vérifié d'une triangulation planaire
     aléatoire géante de 10 000 sommets (~30 000 arêtes) en C99 !
================================================================================
"""
from __future__ import annotations

import random
import sys
import time

sys.path.insert(0, r"C:\Alix\Cerveau_Alix_V4")
from solveurs_logomate import HadesC99Solver


# ------------------------------------------------------------------------------
# 1. DISCREPANCE D'ERDŐS (C = 2) : |sum_{i=1..k} x_{i*d}| <= 2 pour tout d, k
# ------------------------------------------------------------------------------
def solve_erdos_discrepancy_c2(n: int, max_conflicts: int = 250_000):
    """
    Encodage automate exact des sommes partielles s(d, k) in {-2, -1, 0, +1, +2}.
    x_i = True (+1) / False (-1) pour i = 1..n.
    """
    t0 = time.perf_counter()
    s = HadesC99Solver(n * 8)
    # Variables x_1..x_n (indices 1..n)
    x = [0] + [s.new_var() for _ in range(n)]
    # Brisure de symétrie : x_1 = +1
    s.add_clause([x[1]])

    # Pour chaque pas d >= 1 tel que 3*d <= n (car 1 ou 2 termes ne dépassent jamais 2)
    for d in range(1, n // 3 + 1):
        m = n // d
        # États possibles après k termes (parité = k % 2) :
        # k impair : {-1, +1} -> 1 seule variable booléenne st_pos (True = +1, False = -1)
        # k pair   : {-2, 0, +2} -> 2 variables (is_p2, is_m2) avec ~(is_p2 & is_m2)
        prev_odd_var = x[d]  # k=1 : sum = +1 iff x[d] else -1
        for k in range(2, m + 1):
            xi = x[k * d]
            if k % 2 == 0:
                # Transition impair {-1, +1} + xi -> pair {-2, 0, +2}
                p2 = s.new_var()
                m2 = s.new_var()
                # p2 <=> prev_odd_var & xi
                s.add_clause([-prev_odd_var, -xi, p2])
                s.add_clause([-p2, prev_odd_var])
                s.add_clause([-p2, xi])
                # m2 <=> ~prev_odd_var & ~xi
                s.add_clause([prev_odd_var, xi, m2])
                s.add_clause([-m2, -prev_odd_var])
                s.add_clause([-m2, -xi])
                prev_p2, prev_m2 = p2, m2
            else:
                # Transition pair {-2, 0, +2} + xi -> impair {-1, +1} (INTERDIT +3 et -3 !)
                # Interdit : prev_p2 & xi (+3), prev_m2 & ~xi (-3)
                s.add_clause([-prev_p2, -xi])
                s.add_clause([-prev_m2, xi])
                cur_odd = s.new_var()
                # Si prev_p2 (alors xi=False) -> sum = +1 -> cur_odd = True
                s.add_clause([-prev_p2, cur_odd])
                # Si prev_m2 (alors xi=True) -> sum = -1 -> cur_odd = False
                s.add_clause([-prev_m2, -cur_odd])
                # Si prev == 0 (~prev_p2 & ~prev_m2) -> cur_odd <=> xi
                s.add_clause([prev_p2, prev_m2, -xi, cur_odd])
                s.add_clause([prev_p2, prev_m2, xi, -cur_odd])
                prev_odd_var = cur_odd

    t_enc = (time.perf_counter() - t0) * 1000.0
    t1 = time.perf_counter()
    sat = bool(s.solve(max_conflicts=max_conflicts))
    t_sol = (time.perf_counter() - t1) * 1000.0
    nvars = getattr(s, "nvars", 0)
    ncl = getattr(s, "nclauses", 0)

    verified = False
    max_disc = -1
    if sat:
        seq = [0] + [1 if s.model_value(x[i]) else -1 for i in range(1, n + 1)]
        max_disc = 0
        for d in range(1, n + 1):
            acc = 0
            for j in range(d, n + 1, d):
                acc += seq[j]
                if abs(acc) > max_disc:
                    max_disc = abs(acc)
        verified = (max_disc <= 2)
    s.close()
    return {
        "n": n, "vars": nvars, "clauses": ncl,
        "sat": sat, "verified": verified, "max_disc": max_disc,
        "enc_ms": round(t_enc, 1), "solve_ms": round(t_sol, 1),
    }


# ------------------------------------------------------------------------------
# 2. N-REINES GÉANTES EN C99 (100-REINES & 150-REINES, ENCODAGE SINZ O(N^2))
# ------------------------------------------------------------------------------
def _at_most_one_sinz(s: HadesC99Solver, lits: list[int]):
    k = len(lits)
    if k <= 1:
        return
    if k <= 4:
        for i in range(k):
            for j in range(i + 1, k):
                s.add_clause([-lits[i], -lits[j]])
        return
    # Compteur séquentiel de Sinz (3k-4 clauses au lieu de k*(k-1)/2 !)
    r = [s.new_var() for _ in range(k - 1)]
    s.add_clause([-lits[0], r[0]])
    for i in range(1, k - 1):
        s.add_clause([-lits[i], r[i]])
        s.add_clause([-r[i - 1], r[i]])
        s.add_clause([-lits[i], -r[i - 1]])
    s.add_clause([-lits[k - 1], -r[k - 2]])


def solve_giant_nqueens(n: int):
    t0 = time.perf_counter()
    s = HadesC99Solver(n * n * 4)
    grid = [[s.new_var() for _ in range(n)] for _ in range(n)]
    # Lignes : ALO + AMO(Sinz)
    for r in range(n):
        s.add_clause(grid[r])
        _at_most_one_sinz(s, grid[r])
    # Colonnes : ALO + AMO(Sinz)
    for c in range(n):
        col = [grid[r][c] for r in range(n)]
        s.add_clause(col)
        _at_most_one_sinz(s, col)
    # Diagonales
    for d in range(-(n - 1), n):
        d1 = [grid[r][r - d] for r in range(n) if 0 <= r - d < n]
        _at_most_one_sinz(s, d1)
    for d in range(2 * n - 1):
        d2 = [grid[r][d - r] for r in range(n) if 0 <= d - r < n]
        _at_most_one_sinz(s, d2)

    t_enc = (time.perf_counter() - t0) * 1000.0
    t1 = time.perf_counter()
    sat = bool(s.solve(max_conflicts=200_000))
    t_sol = (time.perf_counter() - t1) * 1000.0
    nvars, ncl = getattr(s, "nvars", 0), getattr(s, "nclauses", 0)

    verified = False
    if sat:
        queens = []
        for r in range(n):
            for c in range(n):
                if s.model_value(grid[r][c]):
                    queens.append((r, c))
        rows = {r for r, _ in queens}
        cols = {c for _, c in queens}
        d1s = {r - c for r, c in queens}
        d2s = {r + c for r, c in queens}
        verified = (len(queens) == n and len(rows) == n and len(cols) == n and len(d1s) == n and len(d2s) == n)
    s.close()
    return {"n": n, "vars": nvars, "clauses": ncl, "sat": sat, "verified": verified, "enc_ms": round(t_enc, 1), "solve_ms": round(t_sol, 1)}


# ------------------------------------------------------------------------------
# 3. THÉORÈME DES 4 COULEURS : TRIANGULATION PLANAIRE DE 10 000 SOMMETS
# ------------------------------------------------------------------------------
def solve_planar_4color(n_verts: int = 10_000, seed: int = 42):
    """Construit une triangulation planaire maximale aléatoire de n_verts sommets (3n-6 arêtes) et la 4-colorie en C99."""
    t0 = time.perf_counter()
    rng = random.Random(seed)
    # Démarrer avec un triangle (0, 1, 2) et subdiviser des faces aléatoires (garantit planarité maximale!)
    faces = [(0, 1, 2)]
    edges = [(0, 1), (1, 2), (0, 2)]
    for v in range(3, n_verts):
        idx = rng.randrange(len(faces))
        a, b, c = faces[idx]
        edges.append((a, v))
        edges.append((b, v))
        edges.append((c, v))
        faces[idx] = (a, b, v)
        faces.append((b, c, v))
        faces.append((c, a, v))

    s = HadesC99Solver(n_verts * 4)
    for v in range(n_verts):
        b = v * 4
        s.add_clause([b + 1, b + 2, b + 3, b + 4])
    for u, v in edges:
        bu, bv = u * 4, v * 4
        for c in range(1, 5):
            s.add_clause([-(bu + c), -(bv + c)])

    t_enc = (time.perf_counter() - t0) * 1000.0
    t1 = time.perf_counter()
    sat = bool(s.solve(max_conflicts=200_000))
    t_sol = (time.perf_counter() - t1) * 1000.0

    verified = False
    if sat:
        col = [0] * n_verts
        for v in range(n_verts):
            b = v * 4
            for c in range(1, 5):
                if s.model_value(b + c):
                    col[v] = c
                    break
        bad = sum(1 for u, v in edges if col[u] == 0 or col[u] == col[v])
        verified = (bad == 0)
    s.close()
    return {"verts": n_verts, "edges": len(edges), "sat": sat, "verified": verified, "enc_ms": round(t_enc, 1), "solve_ms": round(t_sol, 1)}


def main():
    print("=" * 94)
    print("  EXPEDITION V17.3 — ERDOS DISCREPANCY (C=2) + 100/150-REINES + 4-COULEURS 10K (C99 PUR)")
    print("=" * 94, flush=True)

    # 1. Discrepance d'Erdős C = 2 : montée vers la borne absolue mondiale N = 1160 !
    for n_erd in (200, 500, 800, 1000, 1160):
        r = solve_erdos_discrepancy_c2(n_erd, max_conflicts=300_000)
        print(
            f"  [ERDOS C=2 N={n_erd:4d}] SAT={str(r['sat']):5s} VERIF={str(r['verified']):5s} max_disc={r['max_disc']} | "
            f"{r['vars']:6,} vars, {r['clauses']:7,} cl | enc={r['enc_ms']:6.1f}ms, solve={r['solve_ms']:7.1f}ms",
            flush=True,
        )

    # 2. N-Reines géantes (Sinz O(N^2)) : 100-Reines & 150-Reines !
    for nq in (100, 150):
        r = solve_giant_nqueens(nq)
        print(
            f"  [{nq:3d}-REINES      ] SAT={str(r['sat']):5s} VERIF={str(r['verified']):5s} | "
            f"{r['vars']:6,} vars, {r['clauses']:7,} cl | enc={r['enc_ms']:6.1f}ms, solve={r['solve_ms']:7.1f}ms",
            flush=True,
        )

    # 3. Théorème des 4 Couleurs sur triangulation planaire maximale de 10 000 sommets (~30 000 arêtes) !
    r4 = solve_planar_4color(10_000)
    print(
        f"  [4-COULEURS 10k  ] SAT={str(r4['sat']):5s} VERIF={str(r4['verified']):5s} | "
        f"{r4['verts']:,} sommets, {r4['edges']:,} aretes | enc={r4['enc_ms']:6.1f}ms, solve={r4['solve_ms']:7.1f}ms",
        flush=True,
    )
    print("=" * 94)


if __name__ == "__main__":
    main()
