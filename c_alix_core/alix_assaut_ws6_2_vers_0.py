#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
alix_assaut_ws6_2_vers_0.py — Rayon X + Assaut Chirurgical CaDiCaL 1.9.5
sur les 2 DERNIERS CONFLITS de WeakSchur WS(6) N=647 (record mondial = 646!).
  - Vague 1 : Fenetres BFS bloqueurs directs 120 -> 340 variables libres
  - Vague 2 : Assaut Global set_phases() + ordre d'en haut (647 vars libres, 400k conflits)
  - Verification independante 100% par force brute (1 <= a < b, a+b <= 647)
"""
from __future__ import annotations

import json
import random
import sys
import time
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Set, Tuple

from pysat.solvers import Solver

CERVEAU_DIR = Path(r"C:\Alix\Cerveau_Alix_V4")
STATE_FILE = CERVEAU_DIR / "etat_chasseur_inedit.json"
DECOUVERTES_DIR = CERVEAU_DIR / "decouvertes_inedites"


def find_weak_conflicts(col: List[int]) -> List[Tuple[int, int, int]]:
    N = len(col) - 1
    out = []
    for a in range(1, N + 1):
        ca = col[a]
        for b in range(a + 1, N - a + 1):
            if col[b] == ca and col[a + b] == ca:
                out.append((a, b, a + b))
    return out


def build_weak_neighborhood(col: List[int], seeds: Set[int], N: int, target_size: int, rng: random.Random) -> List[int]:
    scores: Counter = Counter()
    for x in seeds:
        cx = col[x]
        for y in range(1, N + 1):
            if y in seeds or y == x:
                continue
            s = x + y
            if s <= N and col[y] == col[s]:
                scores[y] += 4
                if s not in seeds:
                    scores[s] += 4
            if y < x and x - y != y:
                d = x - y
                if d >= 1 and col[y] == col[d]:
                    scores[y] += 4
                    if d not in seeds:
                        scores[d] += 4
            if col[y] == cx:
                scores[y] += 1

    free = list(seeds)
    free_set = set(free)
    n_top = int((target_size - len(free)) * 0.85)
    for v, _ in scores.most_common(int(target_size * 1.5)):
        if v not in free_set:
            free.append(v)
            free_set.add(v)
            if len(free) >= len(seeds) + n_top:
                break
    rest = [x for x in range(1, N + 1) if x not in free_set]
    rng.shuffle(rest)
    free.extend(rest[: max(0, target_size - len(free))])
    # Ordre d'en haut (ordre_schur.py)
    free.sort(reverse=True)
    return free


def solve_weak_window(col: List[int], k: int, free_vars: List[int], conf_budget: int) -> Optional[List[int]]:
    N = len(col) - 1
    free_set = set(free_vars)
    free_idx = {x: i for i, x in enumerate(free_vars)}

    def vid(x: int, c: int) -> int:
        return free_idx[x] * k + c + 1

    clauses: List[List[int]] = [[vid(x, c) for c in range(k)] for x in free_vars]
    for a in range(1, N + 1):
        af = a in free_set
        ca = col[a]
        for b in range(a + 1, N - a + 1):
            s = a + b
            bf = b in free_set
            sf = s in free_set
            if not (af or bf or sf):
                if ca == col[b] == col[s]:
                    return None
                continue
            for c in range(k):
                if (not af and ca != c) or (not bf and col[b] != c) or (not sf and col[s] != c):
                    continue
                lits = []
                if af: lits.append(-vid(a, c))
                if bf: lits.append(-vid(b, c))
                if sf: lits.append(-vid(s, c))
                clauses.append(lits)

    with Solver(name="cd195", bootstrap_with=clauses) as solver:
        solver.conf_budget(conf_budget)
        if solver.solve_limited() is True:
            model = set(solver.get_model() or [])
            new_col = list(col)
            for x in free_vars:
                for c in range(k):
                    if vid(x, c) in model:
                        new_col[x] = c
                        break
            return new_col
    return None


def solve_weak_global_phases(col: List[int], k: int, conf_budget: int = 400000) -> Optional[List[int]]:
    N = len(col) - 1
    # Ordre d'en haut : variables indexees de N vers 1 (idee Christian ordre_schur.py!)
    order = list(range(N, 0, -1))
    pos_idx = {x: i for i, x in enumerate(order)}

    def vid(x: int, c: int) -> int:
        return pos_idx[x] * k + c + 1

    clauses: List[List[int]] = [[vid(x, c) for c in range(k)] for x in order]
    for a in range(1, N + 1):
        for b in range(a + 1, N - a + 1):
            s = a + b
            for c in range(k):
                clauses.append([-vid(a, c), -vid(b, c), -vid(s, c)])

    phases = []
    for x in order:
        cx = col[x]
        for c in range(k):
            phases.append(vid(x, c) if c == cx else -vid(x, c))

    t0 = time.perf_counter()
    with Solver(name="cd195", bootstrap_with=clauses) as solver:
        solver.set_phases(phases)
        solver.conf_budget(conf_budget)
        res = solver.solve_limited()
        stats = solver.accum_stats()
        dt = time.perf_counter() - t0
        print(f"  [GLOBAL set_phases ordre-haut] Verdict={res} en {dt:.2f}s | stats={stats}", flush=True)
        if res is True:
            model = set(solver.get_model() or [])
            new_col = [0] * (N + 1)
            for x in range(1, N + 1):
                for c in range(k):
                    if vid(x, c) in model:
                        new_col[x] = c
                        break
            return new_col
    return None


def main():
    st = json.loads(STATE_FILE.read_text(encoding="utf-8"))
    ws = st["weak_schur_6"]
    col = list(ws["col"])
    N = len(col) - 1
    k = 6
    confs = find_weak_conflicts(col)
    print("=" * 72)
    print(f"  RAYON X WEAK SCHUR WS(6) N={N} (Record mondial actuel = 646)")
    print(f"  Conflits exacts ({len(confs)}) : {confs}")
    for tri in confs:
        print(f"    -> Triplet {tri} : couleur = {col[tri[0]]}")
    print("=" * 72, flush=True)

    rng = random.Random(int(time.time() * 1000) & 0xFFFFFFFF)
    seeds = {x for tri in confs for x in tri}
    winner = None

    # Vague 1 : fenetres croissantes 140 -> 380 vars libres autour des 2 conflits!
    for win, budget in [(140, 200000), (220, 300000), (300, 400000), (380, 500000)]:
        free_vars = build_weak_neighborhood(col, seeds, N, win, rng)
        t0 = time.perf_counter()
        res = solve_weak_window(col, k, free_vars, conf_budget=budget)
        dt = (time.perf_counter() - t0) * 1000.0
        if res is not None:
            vc = find_weak_conflicts(res)
            print(f"  [PERCEE VAGUE 1!] win={win}v -> {len(vc)} conflits en {dt:.1f} ms !", flush=True)
            if len(vc) == 0:
                winner = res
                break
        else:
            print(f"  [MUR VAGUE 1]     win={win}v (budget={budget//1000}k) -> UNSAT/lim ({dt:.0f} ms)", flush=True)

    # Vague 2 : Assaut Global set_phases + ordre d'en haut sur les 647 variables!
    if winner is None:
        print("\n  Lancement Vague 2 : Assaut GLOBAL 647 variables (set_phases + ordre d'en haut)...", flush=True)
        res = solve_weak_global_phases(col, k, conf_budget=400000)
        if res is not None:
            vc = find_weak_conflicts(res)
            print(f"  [VERIF INDEPENDANTE] {len(vc)} conflits !", flush=True)
            if len(vc) == 0:
                winner = res

    if winner is not None:
        DECOUVERTES_DIR.mkdir(parents=True, exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        out = DECOUVERTES_DIR / f"RECORD_MONDIAL_WEAK_SCHUR_WS6_N{N}_{ts}.json"
        out.write_text(json.dumps({"problem": "WeakSchur WS(6)", "N": N, "k": k, "conflicts": 0, "col": winner}, indent=2), encoding="utf-8")
        print(f"\n  *** RECORD MONDIAL HISTORIQUE E=0 VERIFIE ET SAUVE : {out} ***", flush=True)
    else:
        print("\n  Bilan : les 2 derniers conflits resistent encore au budget 400k.", flush=True)


if __name__ == "__main__":
    main()
