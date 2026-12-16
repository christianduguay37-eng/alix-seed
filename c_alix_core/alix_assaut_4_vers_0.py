#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
alix_assaut_4_vers_0.py — Assaut chirurgical CaDiCaL 1.9.5 sur les 4 derniers
conflits de Schur S(6) N=538 (E=4) et WeakSchur WS(6) N=647 (E=4).
Selectionne le VOISINAGE DE CONTRAINTES EXACT (sommes/differences autour des
4 conflits) au lieu de variables aleatoires, avec escalade 140 -> 260 vars!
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
ETAGE5_DIR = Path(r"C:\Alix\SAUVEGARDE_ALIX\Cerveau Alix\_Unification_Alix\src\alix\etage5")
for _p in (str(CERVEAU_DIR / "c_alix_core"), str(ETAGE5_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from essaim_schur_s6 import verifier_partition_schur

STATE_FILE = CERVEAU_DIR / "etat_chasseur_inedit.json"
DECOUVERTES_DIR = CERVEAU_DIR / "decouvertes_inedites"


def find_conflicts(col: List[int], weak: bool) -> List[Tuple[int, int, int]]:
    N = len(col) - 1
    out = []
    for a in range(1, N + 1):
        ca = col[a]
        b_start = a + 1 if weak else a
        for b in range(b_start, N - a + 1):
            if col[b] == ca and col[a + b] == ca:
                out.append((a, b, a + b))
    return out


def build_constraint_neighborhood(col: List[int], seed_vars: Set[int], N: int, target_size: int, rng: random.Random) -> List[int]:
    """
    Choisit les variables les PLUS FORTEMENT COUPLEES aux seed_vars par des
    relations additives (a+b=c de meme couleur ou couleur proche).
    """
    scores: Counter = Counter()
    for x in seed_vars:
        cx = col[x]
        # Pour tout y dans 1..N, si y et (x+y) ou |x-y| ont une couleur proche/identique
        for y in range(1, N + 1):
            if y in seed_vars:
                continue
            s = x + y
            if s <= N and col[y] == col[s]:
                scores[y] += 3
                if s not in seed_vars:
                    scores[s] += 3
            if y < x:
                d = x - y
                if d >= 1 and col[y] == col[d]:
                    scores[y] += 3
                    if d not in seed_vars:
                        scores[d] += 3
            if col[y] == cx:
                scores[y] += 1

    # Melanger top-couples + un peu d'aleatoire (20%) pour eviter les symetries rigides
    ranked = [v for v, _ in scores.most_common(int(target_size * 1.4))]
    free = list(seed_vars)
    free_set = set(free)
    n_top = int((target_size - len(free)) * 0.80)
    for v in ranked:
        if v not in free_set:
            free.append(v)
            free_set.add(v)
            if len(free) >= len(seed_vars) + n_top:
                break
    rest = [x for x in range(1, N + 1) if x not in free_set]
    rng.shuffle(rest)
    free.extend(rest[: max(0, target_size - len(free))])
    return free


def solve_lns_window(
    col: List[int], k: int, weak: bool, free_vars: List[int], conf_budget: int = 300000
) -> Optional[List[int]]:
    N = len(col) - 1
    free_set = set(free_vars)
    free_idx = {x: i for i, x in enumerate(free_vars)}

    def vid(x: int, c: int) -> int:
        return free_idx[x] * k + c + 1

    clauses: List[List[int]] = [[vid(x, c) for c in range(k)] for x in free_vars]
    for a in range(1, N + 1):
        af = a in free_set
        ca = col[a]
        b_start = a + 1 if weak else a
        for b in range(b_start, N - a + 1):
            s = a + b
            bf = b in free_set
            sf = s in free_set
            if not (af or bf or sf):
                continue
            for c in range(k):
                if (not af and ca != c) or (not bf and col[b] != c) or (not sf and col[s] != c):
                    continue
                lits = []
                if af: lits.append(-vid(a, c))
                if bf and b != a: lits.append(-vid(b, c))
                if sf: lits.append(-vid(s, c))
                if not lits:
                    return None
                clauses.append(lits)

    with Solver(name="cd195", bootstrap_with=clauses) as solver:
        solver.conf_budget(conf_budget)
        res = solver.solve_limited()
        if res is True:
            model = set(solver.get_model() or [])
            new_col = list(col)
            for x in free_vars:
                for c in range(k):
                    if vid(x, c) in model:
                        new_col[x] = c
                        break
            return new_col
    return None


def attack_target(name: str, col: List[int], k: int, weak: bool) -> Tuple[int, List[int]]:
    N = len(col) - 1
    rng = random.Random(int(time.time() * 1000) & 0xFFFFFFFF)
    cur_col = list(col)
    confs = find_conflicts(cur_col, weak)
    print(f"\n==================================================================")
    print(f"  ASSAUT CHIRURGICAL : {name} (N={N}, k={k}, weak={weak})")
    print(f"  Conflits initiaux ({len(confs)}) : {confs}")
    print(f"==================================================================", flush=True)

    # Phase 1 : Tenter de liquider TOUS les conflits d'un coup (fenetres 140 -> 240 vars)
    # Phase 2 : Si resiste, tenter de liquider 1 seul conflit a la fois (4 -> 3 -> 2 -> 1 -> 0!)
    plans = [
        ("TOUS_CONFLITS", 150, 250000),
        ("TOUS_CONFLITS", 190, 400000),
        ("TOUS_CONFLITS", 230, 500000),
        ("1_CONFLIT_CIBLE", 140, 250000),
        ("1_CONFLIT_CIBLE", 180, 400000),
        ("1_CONFLIT_CIBLE", 220, 500000),
    ]

    for mode, win, budget in plans:
        confs = find_conflicts(cur_col, weak)
        if not confs:
            break
        if mode == "TOUS_CONFLITS":
            seeds = {x for tri in confs for x in tri}
        else:
            tri = rng.choice(confs)
            seeds = set(tri)

        free_vars = build_constraint_neighborhood(cur_col, seeds, N, win, rng)
        t0 = time.perf_counter()
        res = solve_lns_window(cur_col, k, weak, free_vars, conf_budget=budget)
        dt = (time.perf_counter() - t0) * 1000.0
        if res is not None:
            new_confs = find_conflicts(res, weak)
            print(f"  [SUCCES!] {mode:15s} win={win:3d}v -> E: {len(confs)} -> {len(new_confs)} ({dt:.0f} ms)!", flush=True)
            if len(new_confs) < len(confs):
                cur_col = res
                if len(new_confs) == 0:
                    break
        else:
            print(f"  [MUR]     {mode:15s} win={win:3d}v (budget={budget//1000}k) -> UNSAT/lim ({dt:.0f} ms)", flush=True)

    final_confs = find_conflicts(cur_col, weak)
    if len(final_confs) == 0:
        # Double verification independante absolue!
        if not weak:
            ok_v, c_v = verifier_partition_schur(cur_col, k)
            assert ok_v and c_v == 0, "Echec verification independante Schur!"
        DECOUVERTES_DIR.mkdir(parents=True, exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        tag = f"RECORD_MONDIAL_{'WEAK_SCHUR_WS6' if weak else 'SCHUR_S6'}_N{N}"
        out = DECOUVERTES_DIR / f"{tag}_{ts}.json"
        out.write_text(json.dumps({"name": name, "N": N, "k": k, "weak": weak, "conflicts": 0, "col": cur_col}, indent=2), encoding="utf-8")
        print(f"\n  *** RECORD MONDIAL VERIFIE E=0 SAUVE DANS {out} ***", flush=True)

    return len(final_confs), cur_col


def main():
    st = json.loads(STATE_FILE.read_text(encoding="utf-8"))
    e_s6, col_s6 = attack_target("Schur S(6) N=538", st["schur_s6"]["col"], 6, weak=False)
    e_ws6, col_ws6 = attack_target("WeakSchur WS(6) N=647", st["weak_schur_6"]["col"], 6, weak=True)
    print(f"\nBILAN ASSAUT : Schur S(6) N=538 -> E={e_s6} | WeakSchur WS(6) N=647 -> E={e_ws6}")


if __name__ == "__main__":
    main()
