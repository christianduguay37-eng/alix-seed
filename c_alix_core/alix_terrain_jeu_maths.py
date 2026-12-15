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
    c = [float(rng.randint(1, 25)) for _ in range(n_vars)]
    A = [[float(rng.randint(0, 9)) for _ in range(n_vars)] for _ in range(n_cons)]
    b = [float(rng.randint(20, 120)) for _ in range(n_cons)]
    t0 = time.perf_counter()
    res = RevisedSimplex().resoudre(c, A, b)
    dt = (time.perf_counter() - t0) * 1000.0
    ok = res.get("statut") == "OPTIMAL"
    opt = res.get("optimum", 0.0)
    return "Simplexe LP", f"Polytope {n_vars}v x {n_cons}c", f"Optimum={opt:.2f} ({res.get('iterations', 0)} it)", dt, ok


# --- Famille 10 : Algèbre Symbolique Exacte (Polynômes / Factorisation) ---
def play_algebra(rng: random.Random):
    r1, r2, r3 = rng.randint(-9, 9), rng.randint(-9, 9), rng.randint(-9, 9)
    # Construire (x - r1)(x - r2)(x - r3) développé et demander à Alix de le factoriser/résoudre !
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
    print(f"  ALIX TERRAIN DE JEU MATHEMATIQUE CONTINU (10 FAMILLES | C99 PUR | 0 GPU | 0 TOKEN)")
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
