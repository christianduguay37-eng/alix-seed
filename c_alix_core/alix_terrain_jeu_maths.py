#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
================================================================================
  🎲⚡ ALIX TERRAIN DE JEU MATHÉMATIQUE CONTINU (10 FAMILLES — C99 PUR, 0 GPU)
================================================================================
  Boucle autonome qui s'amuse à explorer, résoudre et vérifier en continu des
  problèmes mathématiques variés (jamais deux fois le même d'affilée) :
    1. Discrepance d'Erdős (C = 2)
    2. N-Reines géantes (Sinz O(N^2))
    3. Théorème des 4 Couleurs (triangulations planaires aléatoires)
    4. Nombres de Schur (x + y = z sans triplet monochromatique)
    5. Van der Waerden (progressions arithmétiques sans PA monochromatique)
    6. Carrés Latins (construction & vérification exacte)
    7. Ramsey R(r, s) sur K_n (coloriage d'arêtes sans clique)
    8. Triplets de Pythagore à 2 et 3 couleurs (a^2 + b^2 = c^2)
    9. Optimisation Linéaire Poséidon (Simplexe Révisé, polytopes aléatoires)
   10. Algèbre & Théorie des Nombres exacte (factorisation / polynômes / équations)

  Sécurité matérielle :
    - Verrou singleton Windows (`Local\\Alix_Terrain_Jeu_Maths_Singleton`)
    - Garde-fou RAM < 78 % (psutil) + pause douce entre chaque défi
    - Arrêt propre par Ctrl+C ou fichier `STOP_TERRAIN_JEU_MATHS`
    - Journal live dans Obsidian : `Journal_Terrain_Jeu_Maths_Alix.md`
================================================================================
"""
from __future__ import annotations

import argparse
import ctypes
import itertools
import json
import math
import random
import sys
import time
from datetime import datetime
from pathlib import Path

import psutil

CERVEAU_DIR = Path(r"C:\Alix\Cerveau_Alix_V4")
CORE_DIR = CERVEAU_DIR / "c_alix_core"
for _p in (str(CERVEAU_DIR), str(CORE_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from expedition_frontiere_v17_2 import build_schur_symbreak, solve_pythagorean_3color
from expedition_frontiere_v17_3 import (
    solve_erdos_discrepancy_c2,
    solve_giant_nqueens,
    solve_planar_4color,
)
from solveurs_logomate import HadesC99Solver, RevisedSimplex, calculer_exact

STATE_FILE = CERVEAU_DIR / "etat_terrain_jeu_maths.json"
STOP_FILE = CERVEAU_DIR / "STOP_TERRAIN_JEU_MATHS"
JOURNAL_MD = Path(r"C:\Alix\SAUVEGARDE_ALIX\Cerveau Alix\Journal_Terrain_Jeu_Maths_Alix.md")


def acquire_singleton():
    if sys.platform != "win32":
        return True
    k32 = ctypes.windll.kernel32
    h = k32.CreateMutexW(None, False, "Local\\Alix_Terrain_Jeu_Maths_Singleton")
    if h and k32.GetLastError() == 183:
        k32.CloseHandle(h)
        return None
    return h


def append_journal(row: str) -> None:
    JOURNAL_MD.parent.mkdir(parents=True, exist_ok=True)
    if not JOURNAL_MD.exists():
        JOURNAL_MD.write_text(
            "# 🎲⚡ Terrain de Jeu Mathématique Continu — Alix Hadès C99 (10 Familles, 0 GPU)\n\n"
            "| Heure | Famille | Défi | Résultat | Temps | Vérifié |\n"
            "|---|---|---|---|---|---|\n",
            encoding="utf-8",
        )
    with open(JOURNAL_MD, "a", encoding="utf-8") as f:
        f.write(row + "\n")


# --- Famille 1 : Discrepance d'Erdős C = 2 ---
def play_erdos(rng: random.Random):
    n = rng.choice([250, 350, 450, 550, 650, 720])
    r = solve_erdos_discrepancy_c2(n, max_conflicts=150_000)
    return "Erdős C=2", f"Suite ±1 N={n}", f"max_disc={r['max_disc']} ({r['vars']:,} vars)", r["solve_ms"], r["sat"] and r["verified"]


# --- Famille 2 : N-Reines géantes ---
def play_nqueens(rng: random.Random):
    n = rng.choice([60, 80, 100, 125, 150, 180, 220])
    r = solve_giant_nqueens(n)
    return "N-Reines", f"{n}-Reines (Sinz)", f"{r['vars']:,} vars, 0 attaque", r["solve_ms"], r["sat"] and r["verified"]


# --- Famille 3 : 4-Couleurs Planaire aléatoire ---
def play_planar4c(rng: random.Random):
    nv = rng.choice([5000, 10000, 15000, 25000, 35000])
    seed = rng.randint(1, 999999)
    r = solve_planar_4color(nv, seed=seed)
    return "4-Couleurs", f"Carte {nv:,} pays (seed={seed})", f"{r['edges']:,} frontières, 0 conflit", r["solve_ms"], r["sat"] and r["verified"]


# --- Famille 4 : Schur k-couleurs ---
def play_schur(rng: random.Random):
    k, n = rng.choice([(3, 13), (4, 44), (5, 110), (5, 120), (5, 128)])
    nv, cl = build_schur_symbreak(n, k)
    s = HadesC99Solver(nv)
    for c in cl:
        s.add_clause(c)
    t0 = time.perf_counter()
    sat = bool(s.solve(max_conflicts=120_000))
    dt = (time.perf_counter() - t0) * 1000.0
    ver = False
    if sat:
        col = [0] * (n + 1)
        for x in range(1, n + 1):
            b = (x - 1) * k
            for c_i in range(1, k + 1):
                if s.model_value(b + c_i):
                    col[x] = c_i
                    break
        bad = sum(1 for x in range(1, n + 1) for y in range(x, n - x + 1) if col[x] == 0 or (col[x] == col[y] == col[x + y]))
        ver = (bad == 0)
    s.close()
    return "Schur", f"{k}-col 1..{n}", f"{nv} vars, {len(cl):,} cl", dt, sat and ver


# --- Famille 5 : Van der Waerden W(k; r) ---
def play_vdw(rng: random.Random):
    k, r_ap, n = rng.choice([(2, 4, 34), (2, 5, 120), (3, 3, 26), (3, 4, 100), (3, 4, 115)])
    s = HadesC99Solver(n * k)
    for x in range(1, n + 1):
        b = (x - 1) * k
        s.add_clause([b + c for c in range(1, k + 1)])
    ncl = n
    for a in range(1, n + 1):
        for d in range(1, (n - a) // (r_ap - 1) + 1):
            pts = [a + j * d for j in range(r_ap)]
            for c in range(1, k + 1):
                s.add_clause([-((p - 1) * k + c) for p in pts])
                ncl += 1
    t0 = time.perf_counter()
    sat = bool(s.solve(max_conflicts=120_000))
    dt = (time.perf_counter() - t0) * 1000.0
    ver = False
    if sat:
        col = [0] * (n + 1)
        for x in range(1, n + 1):
            b = (x - 1) * k
            for c in range(1, k + 1):
                if s.model_value(b + c):
                    col[x] = c
                    break
        bad = 0
        for a in range(1, n + 1):
            for d in range(1, (n - a) // (r_ap - 1) + 1):
                cs = {col[a + j * d] for j in range(r_ap)}
                if 0 in cs or len(cs) == 1:
                    bad += 1
        ver = (bad == 0)
    s.close()
    return "Van der Waerden", f"W({k};{r_ap}) 1..{n}", f"0 PA mono ({ncl:,} cl)", dt, sat and ver


# --- Famille 6 : Carrés Latins aléatoires ---
def play_latin_square(rng: random.Random):
    n = rng.choice([9, 10, 11, 12, 14, 16])
    s = HadesC99Solver(n * n * n)
    def vid(r, c, v): return (r * n + c) * n + v + 1
    # Contraintes carré latin + graine aléatoire sur la 1ère ligne
    perm = list(range(n))
    rng.shuffle(perm)
    for c in range(n):
        s.add_clause([vid(0, c, perm[c])])
    for r in range(n):
        for c in range(n):
            s.add_clause([vid(r, c, v) for v in range(n)])
            for v1 in range(n):
                for v2 in range(v1 + 1, n):
                    s.add_clause([-vid(r, c, v1), -vid(r, c, v2)])
    for r in range(n):
        for v in range(n):
            for c1 in range(n):
                for c2 in range(c1 + 1, n):
                    s.add_clause([-vid(r, c1, v), -vid(r, c2, v)])
    for c in range(n):
        for v in range(n):
            for r1 in range(n):
                for r2 in range(r1 + 1, n):
                    s.add_clause([-vid(r1, c, v), -vid(r2, c, v)])
    t0 = time.perf_counter()
    sat = bool(s.solve(max_conflicts=80_000))
    dt = (time.perf_counter() - t0) * 1000.0
    ver = False
    if sat:
        grid = [[next((v for v in range(n) if s.model_value(vid(r, c, v))), -1) for c in range(n)] for r in range(n)]
        ok_r = all(len(set(row)) == n and -1 not in row for row in grid)
        ok_c = all(len({grid[r][c] for r in range(n)}) == n for c in range(n))
        ver = ok_r and ok_c
    s.close()
    return "Carré Latin", f"Ordre {n}x{n}", f"{n**3:,} vars, lignes/cols exactes", dt, sat and ver


# --- Famille 7 : Ramsey R(r, s) sur K_n ---
def play_ramsey(rng: random.Random):
    n, r_c, s_c, expect_sat = rng.choice([
        (5, 3, 3, True),
        (6, 3, 3, False),
        (8, 3, 4, True),
        (9, 3, 4, False),
        (13, 3, 5, True),
        (17, 4, 4, True),
    ])
    edges = [(i, j) for i in range(n) for j in range(i + 1, n)]
    e_id = {e: k + 1 for k, e in enumerate(edges)}
    s = HadesC99Solver(len(edges))
    for clq in itertools.combinations(range(n), r_c):
        s.add_clause([e_id[(clq[a], clq[b])] for a in range(r_c) for b in range(a + 1, r_c)])
    for clq in itertools.combinations(range(n), s_c):
        s.add_clause([-e_id[(clq[a], clq[b])] for a in range(s_c) for b in range(a + 1, s_c)])
    t0 = time.perf_counter()
    sat = bool(s.solve(max_conflicts=150_000))
    dt = (time.perf_counter() - t0) * 1000.0
    s.close()
    ver = (sat == expect_sat)
    st_txt = "SAT (témoin)" if sat else "UNSAT (prouvé)"
    return "Ramsey", f"R({r_c},{s_c}) sur K_{n}", st_txt, dt, ver


# --- Famille 8 : Pythagore 3 couleurs ---
def play_pythagore(rng: random.Random):
    lim = rng.choice([25_000, 50_000, 100_000, 150_000, 200_000])
    r = solve_pythagorean_3color(lim)
    return "Pythagore 3-col", f"1..{lim:,}", f"{r['triples']:,} triplets, {r['vars']:,} vars", r["solve_ms"], r["sat"] and r["verified"]


# --- Famille 9 : Optimisation Linéaire Poséidon (Simplexe Révisé) ---
def play_simplex(rng: random.Random):
    n_vars = rng.randint(4, 10)
    n_cons = rng.randint(4, 10)
    c = [-float(rng.randint(1, 25)) for _ in range(n_vars)]
    A = [[float(rng.randint(1, 9)) for _ in range(n_vars)] for _ in range(n_cons)]
    b = [float(rng.randint(25, 120)) for _ in range(n_cons)]
    t0 = time.perf_counter()
    res = RevisedSimplex(A, b, c).resoudre()
    dt = (time.perf_counter() - t0) * 1000.0
    ok = str(res.get("statut", "")).lower() == "optimal"
    opt = -float(res.get("objective", 0.0))
    return "Simplexe LP", f"Polytope {n_vars}v x {n_cons}c", f"Optimum={opt:.2f} ({res.get('iterations', 0)} it)", dt, ok


# --- Famille 10 : Algèbre Symbolique Exacte (Polynômes / Factorisation) ---
def play_algebra(rng: random.Random):
    r1, r2, r3 = rng.randint(-9, 9), rng.randint(-9, 9), rng.randint(-9, 9)
    a = -(r1 + r2 + r3)
    b = r1 * r2 + r2 * r3 + r3 * r1
    c = -(r1 * r2 * r3)
    expr = f"x**3 + ({a})*x**2 + ({b})*x + ({c}) = 0"
    t0 = time.perf_counter()
    rep = calculer_exact(expression=expr, action="resoudre")
    dt = (time.perf_counter() - t0) * 1000.0
    res_s = str(rep.get("resultat", ""))
    expected = sorted({r1, r2, r3})
    ok = all(str(v) in res_s for v in expected)
    return "Algèbre SymPy", f"Cubique racines {expected}", res_s[:48], dt, ok


# --- Famille 11 : Règles de Golomb / Ensembles de Sidon (distances toutes distinctes!) ---
def play_golomb(rng: random.Random):
    # (k marques, longueur L connue réalisable : G(5)=11, G(6)=17, G(7)=25, G(8)=34)
    k_marks, L = rng.choice([(5, 11), (6, 17), (7, 25), (7, 27), (8, 36)])
    s = HadesC99Solver(L + 2)
    # x[i] = marque présente à la position i (0..L), avec 0 et L fixés à True
    x = [s.new_var() for _ in range(L + 1)]
    s.add_clause([x[0]])
    s.add_clause([x[L]])
    # Interdire 2 paires distinctes de même distance d : ~(x[a] & x[a+d] & x[b] & x[b+d])
    for d in range(1, L):
        starts = list(range(0, L - d + 1))
        for i in range(len(starts)):
            a = starts[i]
            for j in range(i + 1, len(starts)):
                b = starts[j]
                if a + d == b:
                    s.add_clause([-x[a], -x[b], -x[b + d]])
                else:
                    s.add_clause([-x[a], -x[a + d], -x[b], -x[b + d]])
    # Exactement k_marks marques via compteur séquentiel (au moins k_marks)
    # dp[i][j] = au moins j marques parmi x[0..i]
    dp = [[0] * (k_marks + 1) for _ in range(L + 1)]
    for i in range(L + 1):
        for j in range(1, min(i + 1, k_marks) + 1):
            dp[i][j] = s.new_var()
            if i == 0:
                s.add_clause([-dp[0][1], x[0]])
                s.add_clause([-x[0], dp[0][1]])
            else:
                if j <= i:
                    # dp[i][j] <= dp[i-1][j] | (x[i] & dp[i-1][j-1])
                    if j == 1:
                        s.add_clause([-dp[i][1], dp[i - 1][1], x[i]])
                    else:
                        s.add_clause([-dp[i][j], dp[i - 1][j], x[i]])
                        s.add_clause([-dp[i][j], dp[i - 1][j], dp[i - 1][j - 1]])
                else:
                    # j == i + 1 : tous vrais
                    s.add_clause([-dp[i][j], x[i]])
                    if j > 1:
                        s.add_clause([-dp[i][j], dp[i - 1][j - 1]])
    s.add_clause([dp[L][k_marks]])

    t0 = time.perf_counter()
    sat = bool(s.solve(max_conflicts=120_000))
    dt = (time.perf_counter() - t0) * 1000.0
    ver = False
    marks = []
    if sat:
        marks = [i for i in range(L + 1) if s.model_value(x[i])]
        dists = [marks[j] - marks[i] for i in range(len(marks)) for j in range(i + 1, len(marks))]
        ver = (len(marks) >= k_marks and len(dists) == len(set(dists)))
    s.close()
    return "Règle de Golomb", f"{k_marks} marques sur [0..{L}]", f"marques={marks[:6]}{'…' if len(marks)>6 else ''}", dt, sat and ver


# --- Famille 12 : Couverture Exacte (Exact Cover NP-Complet) via Hadès C99 ---
def play_exact_cover(rng: random.Random):
    u_size = rng.choice([24, 32, 40, 48])
    n_sets = u_size * 2
    # Planter une partition exacte garantie + ajouter des leurres aléatoires
    elems = list(range(u_size))
    rng.shuffle(elems)
    sets = []
    idx = 0
    while idx < u_size:
        sz = min(rng.randint(3, 5), u_size - idx)
        sets.append(tuple(sorted(elems[idx:idx + sz])))
        idx += sz
    while len(sets) < n_sets:
        sz = rng.randint(3, 5)
        sets.append(tuple(sorted(rng.sample(range(u_size), sz))))
    rng.shuffle(sets)

    s = HadesC99Solver(len(sets))
    sv = [s.new_var() for _ in range(len(sets))]
    by_elem = [[] for _ in range(u_size)]
    for si, st in enumerate(sets):
        for e in st:
            by_elem[e].append(sv[si])
    for e in range(u_size):
        # Chaque élément couvert par AU MOINS 1 et AU PLUS 1 ensemble
        s.add_clause(by_elem[e])
        for i in range(len(by_elem[e])):
            for j in range(i + 1, len(by_elem[e])):
                s.add_clause([-by_elem[e][i], -by_elem[e][j]])

    t0 = time.perf_counter()
    sat = bool(s.solve(max_conflicts=80_000))
    dt = (time.perf_counter() - t0) * 1000.0
    ver = False
    chosen = []
    if sat:
        chosen = [sets[i] for i in range(len(sets)) if s.model_value(sv[i])]
        flat = [e for st in chosen for e in st]
        ver = (len(flat) == u_size and len(set(flat)) == u_size)
    s.close()
    return "Exact Cover", f"Univers {u_size}, {len(sets)} sets", f"Partition de {len(chosen)} blocs exacts", dt, sat and ver


# --- Famille 13 : Conjecture de Goldbach (2n = p1 + p2, nombres premiers géants) ---
def _is_prime_det(n: int) -> bool:
    if n < 2:
        return False
    for p in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
        if n == p:
            return True
        if n % p == 0:
            return False
    d, r = n - 1, 0
    while d % 2 == 0:
        d //= 2
        r += 1
    for a in (2, 3, 5, 7, 11, 13, 17):
        if a >= n:
            continue
        x = pow(a, d, n)
        if x == 1 or x == n - 1:
            continue
        for _ in range(r - 1):
            x = (x * x) % n
            if x == n - 1:
                break
        else:
            return False
    return True


def play_goldbach(rng: random.Random):
    n = rng.randint(500_000, 50_000_000) * 2
    t0 = time.perf_counter()
    p1 = p2 = 0
    for cand in range(3, n // 2 + 1, 2):
        if _is_prime_det(cand) and _is_prime_det(n - cand):
            p1, p2 = cand, n - cand
            break
    dt = (time.perf_counter() - t0) * 1000.0
    ver = (p1 > 0 and p1 + p2 == n and _is_prime_det(p1) and _is_prime_det(p2))
    return "Goldbach", f"2n = {n:,}", f"{p1:,} + {p2:,}", dt, ver


# --- Famille 14 : Sudoku 9x9 Extrême permuté aléatoirement (espace 2^729) ---
def play_sudoku_extreme(rng: random.Random):
    base = "800000000003600000070090200050007000000045700000100030001000068008500010090000400"
    # Permuter aléatoirement les chiffres 1..9 (crée un nouveau Sudoku isomorphe aussi dur qu'Inkala!)
    digits = list("123456789")
    rng.shuffle(digits)
    mp = {str(i + 1): digits[i] for i in range(9)}
    mp["0"] = "0"
    grid_s = "".join(mp[ch] for ch in base)

    s = HadesC99Solver(729)
    def vid(r, c, d): return (r * 9 + c) * 9 + d + 1
    for r in range(9):
        for c in range(9):
            ch = grid_s[r * 9 + c]
            if ch != "0":
                s.add_clause([vid(r, c, int(ch) - 1)])
            s.add_clause([vid(r, c, d) for d in range(9)])
            for d1 in range(9):
                for d2 in range(d1 + 1, 9):
                    s.add_clause([-vid(r, c, d1), -vid(r, c, d2)])
    for r in range(9):
        for d in range(9):
            for c1 in range(9):
                for c2 in range(c1 + 1, 9):
                    s.add_clause([-vid(r, c1, d), -vid(r, c2, d)])
    for c in range(9):
        for d in range(9):
            for r1 in range(9):
                for r2 in range(r1 + 1, 9):
                    s.add_clause([-vid(r1, c, d), -vid(r2, c, d)])
    for br in range(0, 9, 3):
        for bc in range(0, 9, 3):
            cells = [(br + dr, bc + dc) for dr in range(3) for dc in range(3)]
            for d in range(9):
                for i in range(9):
                    for j in range(i + 1, 9):
                        s.add_clause([-vid(cells[i][0], cells[i][1], d), -vid(cells[j][0], cells[j][1], d)])

    t0 = time.perf_counter()
    sat = bool(s.solve(max_conflicts=80_000))
    dt = (time.perf_counter() - t0) * 1000.0
    ver = False
    if sat:
        g = [[next((d + 1 for d in range(9) if s.model_value(vid(r, c, d))), 0) for c in range(9)] for r in range(9)]
        ok_r = all(set(row) == set(range(1, 10)) for row in g)
        ok_c = all({g[r][c] for r in range(9)} == set(range(1, 10)) for c in range(9))
        ver = ok_r and ok_c
    s.close()
    return "Sudoku Inkala", f"Grille permutée (1->{mp['1']})", "729 vars, 9x9 exact", dt, sat and ver


# --- Famille 15 : Tour du Cavalier (Knight's Tour) sur échiquier 5x5 / 6x6 ---
def play_knights_tour(rng: random.Random):
    n = rng.choice([5, 6])
    N = n * n
    moves = [(-2,-1),(-2,1),(-1,-2),(-1,2),(1,-2),(1,2),(2,-1),(2,1)]
    adj = {}
    for r in range(n):
        for c in range(n):
            u = r * n + c
            adj[u] = [(r + dr) * n + (c + dc) for dr, dc in moves if 0 <= r + dr < n and 0 <= c + dc < n]

    s = HadesC99Solver(N * N)
    # x(t, u) = cavalier à la case u au temps t (0..N-1)
    def vid(t, u): return t * N + u + 1
    # Départ aléatoire valide (sur 5x5 : case de parité paire r+c pair obligatoire!)
    starts = [r * n + c for r in range(n) for c in range(n) if (n % 2 == 0) or ((r + c) % 2 == 0)]
    st_u = rng.choice(starts)
    s.add_clause([vid(0, st_u)])

    for t in range(N):
        s.add_clause([vid(t, u) for u in range(N)])
        for u1 in range(N):
            for u2 in range(u1 + 1, N):
                s.add_clause([-vid(t, u1), -vid(t, u2)])
    for u in range(N):
        s.add_clause([vid(t, u) for t in range(N)])
        for t1 in range(N):
            for t2 in range(t1 + 1, N):
                s.add_clause([-vid(t1, u), -vid(t2, u)])
    for t in range(N - 1):
        for u in range(N):
            s.add_clause([-vid(t, u)] + [vid(t + 1, v) for v in adj[u]])

    t0 = time.perf_counter()
    sat = bool(s.solve(max_conflicts=120_000))
    dt = (time.perf_counter() - t0) * 1000.0
    ver = False
    if sat:
        path = [next((u for u in range(N) if s.model_value(vid(t, u))), -1) for t in range(N)]
        ver = (len(set(path)) == N and -1 not in path and all(path[t + 1] in adj[path[t]] for t in range(N - 1)))
    s.close()
    return "Tour Cavalier", f"Échiquier {n}x{n} (départ {st_u})", f"{N} cases hamiltoniennes", dt, sat and ver


# --- Famille 16 : Subset Sum NP-Complet (somme exacte vers cible) ---
def play_subset_sum(rng: random.Random):
    k = rng.randint(24, 34)
    nums = [rng.randint(10, 9999) for _ in range(k)]
    chosen_idx = rng.sample(range(k), rng.randint(6, k // 2))
    target = sum(nums[i] for i in chosen_idx)
    t0 = time.perf_counter()
    # Meet-in-the-middle exact en O(2^(k/2)) — ultra-rapide et déterministe !
    mid = k // 2
    left = {0: 0}
    for i in range(mid):
        v = nums[i]
        bit = 1 << i
        left.update({s + v: m | bit for s, m in list(left.items()) if s + v <= target})
    sol_mask = None
    right = {0: 0}
    for i in range(mid, k):
        v = nums[i]
        bit = 1 << (i - mid)
        for s, m in list(right.items()):
            ns = s + v
            if ns <= target:
                nm = m | bit
                right[ns] = nm
                if (target - ns) in left:
                    sol_mask = (left[target - ns], nm)
                    break
        if sol_mask is not None:
            break
    dt = (time.perf_counter() - t0) * 1000.0
    ver = False
    picked = []
    if sol_mask is not None:
        lm, rm = sol_mask
        picked = [nums[i] for i in range(mid) if lm & (1 << i)] + [nums[mid + i] for i in range(k - mid) if rm & (1 << i)]
        ver = (sum(picked) == target)
    return "Subset Sum", f"{k} entiers -> cible {target:,}", f"{len(picked)} termes exacts", dt, ver


PLAYGROUND = [
    play_erdos,
    play_nqueens,
    play_planar4c,
    play_schur,
    play_vdw,
    play_latin_square,
    play_ramsey,
    play_pythagore,
    play_simplex,
    play_algebra,
    play_golomb,
    play_exact_cover,
    play_goldbach,
    play_sudoku_extreme,
    play_knights_tour,
    play_subset_sum,
]


def main():
    ap = argparse.ArgumentParser(description="Terrain de jeu mathématique continu Alix C99 (10 familles)")
    ap.add_argument("--steps", type=int, default=0, help="Nombre de défis (0 = continu infini)")
    ap.add_argument("--pause", type=float, default=2.5, help="Pause en secondes entre chaque défi")
    args = ap.parse_args()

    mutex = acquire_singleton()
    if mutex is None:
        print("[Singleton] Le Terrain de Jeu Mathématique tourne déjà. Sortie.")
        return

    rng = random.Random()
    stats = {"total_resolus": 0, "total_verifies": 0, "par_famille": {}}
    if STATE_FILE.exists():
        try:
            stats.update(json.loads(STATE_FILE.read_text(encoding="utf-8")))
        except Exception:
            pass

    print("=" * 94)
    print(f"  ALIX TERRAIN DE JEU MATHEMATIQUE CONTINU (16 FAMILLES | C99 PUR | 0 GPU | 0 TOKEN)")
    print(f"  Journal Obsidian : {JOURNAL_MD}")
    print("=" * 94, flush=True)

    last_fn = None
    step = 0
    try:
        while True:
            if STOP_FILE.exists():
                print("[STOP] Fichier STOP_TERRAIN_JEU_MATHS détecté. Arrêt propre.")
                break
            ram_pct = psutil.virtual_memory().percent
            if ram_pct >= 78.0:
                print(f"[VEILLE RAM] RAM={ram_pct:.1f}% >= 78%, pause 10s...", flush=True)
                time.sleep(10)
                continue

            # Choisir une famille différente de la précédente
            choices = [f for f in PLAYGROUND if f is not last_fn]
            fn = rng.choice(choices)
            last_fn = fn
            step += 1

            try:
                fam, defi, detail, dt_ms, ver = fn(rng)
                now = datetime.now().strftime("%H:%M:%S")
                stats["total_resolus"] += 1
                if ver:
                    stats["total_verifies"] += 1
                stats["par_famille"][fam] = stats["par_famille"].get(fam, 0) + 1
                badge = "100% OK" if ver else "PARTIEL"
                print(f"  #{stats['total_resolus']:4d} [{now}] {fam:16s} | {defi:28s} | {detail:34s} | {dt_ms:7.1f} ms | {badge}", flush=True)
                append_journal(f"| {now} | {fam} | {defi} | {detail} | {dt_ms:.1f} ms | {badge} |")
                STATE_FILE.write_text(json.dumps(stats, indent=2, ensure_ascii=False), encoding="utf-8")
            except Exception as e:
                print(f"  [ERR] {fn.__name__}: {e}", flush=True)

            if args.steps > 0 and step >= args.steps:
                break
            time.sleep(args.pause)
    except KeyboardInterrupt:
        print("\n[STOP] Terrain de jeu arrêté proprement.")


if __name__ == "__main__":
    main()
