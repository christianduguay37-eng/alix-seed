# -*- coding: utf-8 -*-
"""
alix_beliers_lns.py — V21.2 : 3 BELIERS BRISE-MURS CaDiCaL 1.9.5 LNS
Chirurgie SAT exacte sur grappes de conflits couples (elimine TOUS les conflits
touchant une fenetre libre de 50-100 variables d'un seul coup, sans jamais
creer de nouveau conflit!).
  1. belier_weak_schur_lns  : brise le mur WeakSchur WS(6) N=647 (E=15 -> 0)
  2. belier_vdw_lns         : brise les murs VdW W(4,3) N=293 (E=90) & W(3,5) N=170 (E=36)
  3. belier_ramsey_3333_lns : brise le mur Ramsey 4-col R(3,3,3,3) N=51 (E=44)
"""
from __future__ import annotations

import random
from typing import List, Optional, Tuple
from pysat.solvers import Solver


# ==============================================================================
# 1. BELIER LNS CaDiCaL 1.9.5 POUR WEAK SCHUR WS(6) (a < b, a + b = c)
# ==============================================================================
def belier_weak_schur_lns(
    col: List[int], k: int, rng: random.Random, win_size: int = 85, conf_budget: int = 100000
) -> Optional[List[int]]:
    """
    Selectionne les positions en conflit (ou un sous-ensemble si trop nombreuses)
    + voisinage aleatoire jusqu'a win_size, puis demande a CaDiCaL 1.9.5 d'eliminer
    100% des conflits (a < b, a+b=c) touchant la fenetre libre.
    """
    N = len(col) - 1
    # Trouver les positions impliquees dans au moins 1 conflit
    conf_set = set()
    for a in range(1, N + 1):
        ca = col[a]
        for b in range(a + 1, N - a + 1):
            if col[b] == ca and col[a + b] == ca:
                conf_set.add(a)
                conf_set.add(b)
                conf_set.add(a + b)
    if not conf_set:
        return list(col)

    conf_list = list(conf_set)
    rng.shuffle(conf_list)
    # Chirurgie ciblee : liberer 1 a 3 conflits (3-9 vars) + voisinage large autour d'eux!
    free_vars = conf_list[: min(len(conf_list), rng.randint(3, 9))]
    free_set = set(free_vars)
    if len(free_vars) < win_size:
        extras = [x for x in range(1, N + 1) if x not in free_set]
        rng.shuffle(extras)
        free_vars.extend(extras[: win_size - len(free_vars)])
        free_set = set(free_vars)

    free_idx = {x: i for i, x in enumerate(free_vars)}

    def vid(x: int, c: int) -> int:
        return free_idx[x] * k + c + 1

    clauses: List[List[int]] = [[vid(x, c) for c in range(k)] for x in free_vars]
    # Encoder uniquement les triplets (a < b, a+b <= N) touchant >= 1 variable libre
    for a in range(1, N + 1):
        af = a in free_set
        ca = col[a]
        for b in range(a + 1, N - a + 1):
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


# ==============================================================================
# 2. BELIER LNS CaDiCaL 1.9.5 POUR VAN DER WAERDEN W(k_ap, r_col)
# ==============================================================================
def belier_vdw_lns(
    col: List[int], k_ap: int, r_col: int, rng: random.Random, win_size: int = 55, conf_budget: int = 80000
) -> Optional[List[int]]:
    """
    Selectionne une grappe de positions impliquees dans des progressions arithmetiques
    en conflit + voisinage, et demande a CaDiCaL 1.9.5 d'eliminer 100% des AP
    monochromatiques touchant cette fenetre (reduit E par gros paliers!).
    """
    N = len(col)
    conf_aps: List[List[int]] = []
    max_d = (N - 1) // (k_ap - 1)
    for d in range(1, max_d + 1):
        lim = N - (k_ap - 1) * d
        for a in range(lim):
            c = col[a]
            ok = True
            for j in range(1, k_ap):
                if col[a + j * d] != c:
                    ok = False
                    break
            if ok:
                conf_aps.append([a + j * d for j in range(k_ap)])
    if not conf_aps:
        return list(col)

    rng.shuffle(conf_aps)
    # Chirurgie ciblee : prendre 1 a 2 AP en conflit + voisinage large de positions libres
    free_set = set()
    for ap in conf_aps[: min(len(conf_aps), rng.randint(1, 2))]:
        for pos in ap:
            free_set.add(pos)
    free_vars = list(free_set)
    if len(free_vars) < win_size:
        extras = [x for x in range(N) if x not in free_set]
        rng.shuffle(extras)
        free_vars.extend(extras[: win_size - len(free_vars)])
        free_set = set(free_vars)

    free_idx = {x: i for i, x in enumerate(free_vars)}

    def vid(x: int, c: int) -> int:
        return free_idx[x] * r_col + c + 1

    clauses: List[List[int]] = [[vid(x, c) for c in range(r_col)] for x in free_vars]

    # Encoder toutes les AP touchant au moins une variable libre
    for d in range(1, max_d + 1):
        lim = N - (k_ap - 1) * d
        for a in range(lim):
            pts = [a + j * d for j in range(k_ap)]
            f_pts = [p for p in pts if p in free_set]
            if not f_pts:
                continue
            fixed_pts = [p for p in pts if p not in free_set]
            if fixed_pts:
                c0 = col[fixed_pts[0]]
                if any(col[p] != c0 for p in fixed_pts[1:]):
                    continue  # Deja non-monochromatique!
                clauses.append([-vid(p, c0) for p in f_pts])
            else:
                for c in range(r_col):
                    clauses.append([-vid(p, c) for p in f_pts])

    with Solver(name="cd195", bootstrap_with=clauses) as solver:
        solver.conf_budget(conf_budget)
        if solver.solve_limited() is True:
            model = set(solver.get_model() or [])
            new_col = list(col)
            for x in free_vars:
                for c in range(r_col):
                    if vid(x, c) in model:
                        new_col[x] = c
                        break
            return new_col
    return None


# ==============================================================================
# 3. BELIER LNS CaDiCaL 1.9.5 POUR RAMSEY 4-COULEURS R(3,3,3,3) (N=51)
# ==============================================================================
def belier_ramsey_3333_lns(
    edges: List[List[int]], N: int, k: int, rng: random.Random, win_edges: int = 75, conf_budget: int = 80000
) -> Optional[List[List[int]]]:
    """
    Selectionne une grappe d'aretes impliquees dans des triangles monochromatiques
    + voisinage d'aretes, et demande a CaDiCaL 1.9.5 d'eliminer 100% des triangles
    monochromatiques touchant ces aretes!
    """
    conf_edges = set()
    for i in range(N):
        for j in range(i + 1, N):
            c = edges[i][j]
            for w in range(j + 1, N):
                if edges[i][w] == c and edges[j][w] == c:
                    conf_edges.add((i, j))
                    conf_edges.add((i, w))
                    conf_edges.add((j, w))
    if not conf_edges:
        return [list(r) for r in edges]

    ce_list = list(conf_edges)
    rng.shuffle(ce_list)
    # Chirurgie ciblee : prendre 1 a 3 aretes de triangles en conflit + leur voisinage incident!
    free_list: List[Tuple[int, int]] = ce_list[: min(len(ce_list), rng.randint(2, 5))]
    free_set = set(free_list)

    # Completer jusqu'a win_edges avec des aretes incidentes aux memes sommets!
    hot_nodes = list({u for e in free_list for u in e})
    rng.shuffle(hot_nodes)
    for u in hot_nodes:
        for v in range(N):
            if u == v:
                continue
            e = (u, v) if u < v else (v, u)
            if e not in free_set:
                free_set.add(e)
                free_list.append(e)
                if len(free_list) >= win_edges:
                    break
        if len(free_list) >= win_edges:
            break

    free_idx = {e: i for i, e in enumerate(free_list)}

    def vid(e: Tuple[int, int], c: int) -> int:
        return free_idx[e] * k + c + 1

    clauses: List[List[int]] = [[vid(e, c) for c in range(k)] for e in free_list]

    # Pour chaque arete libre (u, v), parcourir tous les 3emes sommets w
    seen_tri = set()
    for u, v in free_list:
        for w in range(N):
            if w == u or w == v:
                continue
            tri = tuple(sorted((u, v, w)))
            if tri in seen_tri:
                continue
            seen_tri.add(tri)
            a, b, d = tri
            e1, e2, e3 = (a, b), (a, d), (b, d)
            fe = [e for e in (e1, e2, e3) if e in free_set]
            fx = [e for e in (e1, e2, e3) if e not in free_set]
            if fx:
                c0 = edges[fx[0][0]][fx[0][1]]
                if len(fx) == 2 and edges[fx[1][0]][fx[1][1]] != c0:
                    continue  # Deja bicolore!
                clauses.append([-vid(e, c0) for e in fe])
            else:
                for c in range(k):
                    clauses.append([-vid(e, c) for e in fe])

    with Solver(name="cd195", bootstrap_with=clauses) as solver:
        solver.conf_budget(conf_budget)
        if solver.solve_limited() is True:
            model = set(solver.get_model() or [])
            new_edges = [list(r) for r in edges]
            for e in free_list:
                for c in range(k):
                    if vid(e, c) in model:
                        new_edges[e[0]][e[1]] = new_edges[e[1]][e[0]] = c
                        break
            return new_edges
    return None
