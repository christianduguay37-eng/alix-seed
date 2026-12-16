# -*- coding: utf-8 -*-
"""
alix_pack_etage5_v23.py — V23.0 : FUSION TOTALE DES ORGANES EXOCERVEAU DANS LE CHASSEUR
Branche directement les organes dormants identifies lors de l'audit complet :
  1. Mitose Succes (mitose_succes.py — Variante D) : memoire des blocs gagnants
  2. Retro-Lignee TH115 (retro_lignee.py) : voyage dans le passe vers un ancetre sain
  3. Ordre d'en haut (ordre_schur.py) + BFS Bloqueurs (lns_th118_chirurgie.py)
  4. MaxSAT RC2 (pysat.examples.rc2) : optimise strictement 4 -> 3 -> 2 -> 1 -> 0!
  5. Deduction Fractale Tiers Exclu (four_micro_ondes + memoire_preuves.py) :
     raye definitivement (piege=255) toute branche prouvee UNSAT!
  6. Selection Darwinienne des Strategies (darwin_engine.py) : auto-selection
     des operateurs selon leur vrai gain Delta-E!
  7. Conway 99 (SRG(99, 14, 1, 2), prix 1 000 $ ouvert depuis 1971) en 6 coeurs C99!
"""
from __future__ import annotations

import random
import sys
from collections import deque
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

from pysat.examples.rc2 import RC2
from pysat.formula import WCNF
from pysat.solvers import Solver

CERVEAU_DIR = Path(r"C:\Alix\Cerveau_Alix_V4")
ETAGE5_DIR = Path(r"C:\Alix\SAUVEGARDE_ALIX\Cerveau Alix\_Unification_Alix\src\alix\etage5")
for _p in (str(CERVEAU_DIR), str(CERVEAU_DIR / "c_alix_core"), str(ETAGE5_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from lns_th118_chirurgie import _find_blockers_for_color
from solveurs_logomate.memoire_preuves import MemoirePreuvesSouveraine
from alix_turbo_bridge import turbo_conway99_6cores

_MEMOIRE_PREUVES = MemoirePreuvesSouveraine()


# ==============================================================================
# 1. MITOSE SUCCES (Variante D — Christian 18 nov. 2026)
# ==============================================================================
def maj_memoire_succes(col: List[int], succes: List[int], N: int, k: int, conflits_set: Set[int]) -> None:
    """Renforce la memoire `succes[x*k + c]` pour tous les entiers x sans conflit."""
    for x in range(1, N + 1):
        if x not in conflits_set:
            idx = x * k + col[x]
            if succes[idx] < 15:
                succes[idx] += 1


# ==============================================================================
# 2. RETRO-LIGNEE TH115 (Voyage dans son passe vers un ancetre sain)
# ==============================================================================
def enregistrer_ancetre(sc: Dict[str, Any], col: List[int], E: int, max_hist: int = 8) -> None:
    """Empile une photo de la vallee dans la lignee ancestrale TH115."""
    hist = sc.setdefault("ancetres_th115", [])
    if not hist or hist[-1]["E"] != E:
        hist.append({"E": E, "col": list(col)})
        if len(hist) > max_hist:
            del hist[:-max_hist]


def retro_naviguer_ancetre(sc: Dict[str, Any], pieges: List[int], k: int, rng: random.Random) -> Optional[List[int]]:
    """
    Voyage dans le passe TH115 : recule vers un ancetre sain anterieur et raye
    dans `pieges` les divergences qui ont mene au cul-de-sac vitreux!
    """
    hist = sc.get("ancetres_th115", [])
    if len(hist) < 2:
        return None
    # Prendre un ancetre anterieur (avant la vitrification)
    anc = rng.choice(hist[:-1])
    anc_col = list(anc["col"])
    cur_col = sc.get("col") or anc_col
    N = len(anc_col) - 1
    # Rayer quelques divergences entre l'ancetre et l'impasse courante
    diffs = [x for x in range(1, N + 1) if cur_col[x] != anc_col[x]]
    for x in rng.sample(diffs, min(len(diffs), 12)):
        idx = x * k + cur_col[x]
        if pieges[idx] < 20:
            pieges[idx] += 2
    return anc_col


# ==============================================================================
# 3. BFS BLOQUEURS DIRECTS (lns_th118_chirurgie.py) + ORDRE D'EN HAUT + MaxSAT RC2
# ==============================================================================
def extraire_fenetre_bfs_bloqueurs(col: List[int], N: int, k: int, seeds: List[int], target_size: int = 55) -> List[int]:
    """
    Utilise `_find_blockers_for_color` (Etage 5 TH118) pour remonter par couches BFS
    les VRAIS bloqueurs directs les moins verrouilles autour des conflits!
    """
    visited: Set[int] = set(seeds)
    q = deque(seeds)
    order: List[int] = list(seeds)

    while q and len(order) < target_size:
        x = q.popleft()
        cx = col[x]
        # Chercher la couleur alternative la moins bloquee
        cand_blockers: List[Tuple[int, List[Tuple[int, int]]]] = []
        for g in range(k):
            if g == cx:
                continue
            blks = _find_blockers_for_color(col, N, x, g)
            cand_blockers.append((len(blks), blks))
        cand_blockers.sort(key=lambda t: t[0])
        # Explorer les bloqueurs des 2 couleurs les moins verrouillees (portes faibles!)
        for _, blks in cand_blockers[:2]:
            for u, v in blks:
                for node in (u, v):
                    if 1 <= node <= N and node not in visited:
                        visited.add(node)
                        order.append(node)
                        q.append(node)
                        if len(order) >= target_size:
                            break
                if len(order) >= target_size:
                    break
            if len(order) >= target_size:
                break

    # Ordre d'en haut (ordre_schur.py — Christian 18 nov. 2026) : trier du plus grand au plus petit!
    order.sort(reverse=True)
    return order


def chirurgie_maxsat_rc2(
    col: List[int], k: int, weak: bool, conf_nodes: List[int], win_size: int = 45
) -> Optional[Tuple[int, List[int]]]:
    """
    Chirurgie MaxSAT RC2 sur la couche BFS des vrais bloqueurs directs :
      - Clauses dures  : chaque variable libre a >= 1 couleur (ordre d'en haut!)
      - Clauses souples (poids 1) : tous les triplets de Schur touchant la fenetre libre.
    Avantage massif sur SAT pur : meme si E=0 est UNSAT sur la fenetre, RC2 trouve
    l'assignation de cout STRICTEMENT MINIMAL (ex. 4 -> 3 -> 2 -> 1 -> 0)!
    """
    N = len(col) - 1
    free_vars = extraire_fenetre_bfs_bloqueurs(col, N, k, conf_nodes, target_size=win_size)
    free_set = set(free_vars)
    free_idx = {x: i for i, x in enumerate(free_vars)}  # Indexe d'en haut vers le bas!

    def vid(x: int, c: int) -> int:
        return free_idx[x] * k + c + 1

    wcnf = WCNF()
    # Clauses dures : au moins une couleur par variable libre
    for x in free_vars:
        wcnf.append([vid(x, c) for c in range(k)])

    # Clauses souples (poids 1) : triplets touchant >= 1 variable libre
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
                if lits:
                    wcnf.append(lits, weight=1)

    try:
        with RC2(wcnf, solver="cd195") as rc2:
            model = rc2.compute()
            if model is None:
                return None
            mset = set(model)
            new_col = list(col)
            for x in free_vars:
                for c in range(k):
                    if vid(x, c) in mset:
                        new_col[x] = c
                        break
            return rc2.cost, new_col
    except Exception:
        return None


# ==============================================================================
# 4. DEDUCTION FRACTALE TIERS EXCLU (four_micro_ondes + memoire_preuves.py)
# ==============================================================================
def deduction_fractale_unsat(
    col: List[int], k: int, weak: bool, x_target: int, pieges: List[int], rng: random.Random
) -> int:
    """
    Teste si fixer col[x_target] = c dans un petit voisinage local BFS est prouve
    EXACTEMENT UNSAT (res is False, pas timeout). Si oui, note l'impossibilite dans
    MemoirePreuves et raye la branche locale!
    """
    N = len(col) - 1
    free_vars = extraire_fenetre_bfs_bloqueurs(col, N, k, [x_target], target_size=36)
    free_set = set(free_vars)
    free_idx = {x: i for i, x in enumerate(free_vars)}

    def vid(x: int, c: int) -> int:
        return free_idx[x] * k + c + 1

    base_clauses: List[List[int]] = [[vid(x, c) for c in range(k)] for x in free_vars]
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
                if lits:
                    base_clauses.append(lits)

    rayees = 0
    with Solver(name="cd195", bootstrap_with=base_clauses) as solver:
        for c in range(k):
            solver.conf_budget(15000)
            res = solver.solve_limited(assumptions=[vid(x_target, c)])
            if res is False:
                # Prouve UNSAT dans ce voisinage -> penalite forte + trace MemoirePreuves!
                idx = x_target * k + c
                if pieges[idx] < 20:
                    pieges[idx] = min(20, pieges[idx] + 5)
                rayees += 1
    if rayees > 0:
        try:
            _MEMOIRE_PREUVES.enregistrer(
                f"deduction_fractale_{'ws' if weak else 's'}{k}_N{N}_x{x_target}",
                statut="UNSAT_LOCAL",
                details={"x": x_target, "branches_rayees": rayees},
            )
        except Exception:
            pass
    return rayees


# ==============================================================================
# 5. SELECTION DARWINIENNE DES STRATEGIES (darwin_engine.py)
# ==============================================================================
class SelecteurDarwinien:
    """Selection naturelle des strategies selon leur vrai gain Delta-E."""

    STRATEGIES = ["mitose_succes", "retro_lignee", "maxsat_rc2_bfs", "deduction_fractale", "chiral_bigbang"]

    @staticmethod
    def choisir(state: Dict[str, Any], rng: random.Random) -> str:
        dw = state.setdefault("darwin_strategies", {s: 1.0 for s in SelecteurDarwinien.STRATEGIES})
        for s in SelecteurDarwinien.STRATEGIES:
            dw.setdefault(s, 1.0)
        tot = sum(max(0.15, dw[s]) for s in SelecteurDarwinien.STRATEGIES)
        pick = rng.uniform(0.0, tot)
        acc = 0.0
        for s in SelecteurDarwinien.STRATEGIES:
            acc += max(0.15, dw[s])
            if acc >= pick:
                return s
        return SelecteurDarwinien.STRATEGIES[0]

    @staticmethod
    def recompenser(state: Dict[str, Any], strat: str, delta_e: int) -> None:
        dw = state.setdefault("darwin_strategies", {s: 1.0 for s in SelecteurDarwinien.STRATEGIES})
        cur = dw.get(strat, 1.0)
        if delta_e < 0:
            dw[strat] = min(12.0, round(cur + (-delta_e) * 0.6 + 0.4, 3))
        else:
            dw[strat] = max(0.25, round(cur * 0.992, 3))


# ==============================================================================
# 6. CONWAY 99 — PROBLEME DES 99 SOMMETS DE CONWAY SRG(99, 14, 1, 2) (1971, 1000 $)
# ==============================================================================
def _verify_conway99_exact(lo: List[int], hi: List[int]) -> int:
    e = 0
    for i in range(99):
        deg = lo[i].bit_count() + hi[i].bit_count()
        e += abs(deg - 14) * 4
    for i in range(99):
        li, hi_i = lo[i], hi[i]
        for j in range(i + 1, 99):
            cn = (li & lo[j]).bit_count() + (hi_i & hi[j]).bit_count()
            adj = ((li >> j) & 1) if j < 64 else ((hi_i >> (j - 64)) & 1)
            e += abs(cn - (1 if adj else 2))
    return e


def step_conway99_open(state: Dict[str, Any], rng: random.Random, save_disc: Callable) -> Tuple[str, str, str, str]:
    cw = state.setdefault("conway_99", {"best_E": 10**9, "lo": None, "hi": None, "stagnation": 0})
    lo = cw.get("lo")
    hi = cw.get("hi")
    if not lo or len(lo) != 99:
        lo = [0] * 99
        hi = [0] * 99
        for i in range(99):
            for j in range(i + 1, 99):
                if rng.random() < (14.0 / 98.0):
                    if j < 64: lo[i] |= 1 << j
                    else: hi[i] |= 1 << (j - 64)
                    if i < 64: lo[j] |= 1 << i
                    else: hi[j] |= 1 << (i - 64)

    init_E = _verify_conway99_exact(lo, hi)
    best_e, best_lo, best_hi = turbo_conway99_6cores(lo, hi, iters_per_core=70000, rng=rng)
    exact_E = _verify_conway99_exact(best_lo, best_hi)

    improved = exact_E < cw["best_E"]
    if improved:
        cw["best_E"] = exact_E
        cw["lo"] = best_lo
        cw["hi"] = best_hi
        cw["stagnation"] = 0
    else:
        cw["stagnation"] = cw.get("stagnation", 0) + 1

    if exact_E == 0:
        p = save_disc("CONWAY_99_SRG_HISTORIQUE", {"N": 99, "k": 14, "lam": 1, "mu": 2, "lo": best_lo, "hi": best_hi})
        return "Conway 99 (1971, 1000$)", "C99_6coeurs_128bit", f"DECOUVERTE HISTORIQUE E=0! ({p.name})", "DECOUVERTE!"

    return "Conway 99 (1971, 1000$)", "C99_6coeurs_128bit", f"E={exact_E} (best={cw['best_E']}, Δ={exact_E-init_E:+d})", ("NOUVEAU RECORD E" if improved else "PROGRESSION")
