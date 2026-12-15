# -*- coding: utf-8 -*-
"""
alix_frontieres_ouvertes_ext.py — V19.3 : 100% TERRITOIRE VIERGE OUVERT MONDIAL
Zero exercice deja connu, zero zone deja scannee par supercalculateur.
Uniquement des frontieres combinatoires ouvertes ou un PC local + SAT/Recuit/Lucifer
peut reellement battre un record mondial ou produire un temoin inedit :
  - Van der Waerden W(3,5) N=170 (ouvert)
  - Ramsey R(5,5) N=43 (ouvert)
  - Ramsey 4-couleurs R(3,3,3,3) N=51 (51 <= R <= 62, ouvert!)
  - Weak Schur WS(6) N=647 (a+b=c avec a!=b, ouvert!)
  - Turan / Zarankiewicz ex(N, C4) pour N=35..50 (valeurs exactes inconnues!)
  - Conjectureur Diophantien Autonome (equations inedites + falsification Lucifer)
"""
from __future__ import annotations

import math
import random
from typing import Any, Callable, Dict, List, Tuple


# ==============================================================================
# 1. VAN DER WAERDEN W(3, 5) OUVERT MONDIAL (Borne 169 -> Cible N=170)
# ==============================================================================
def step_vdw_3_5(state: Dict[str, Any], rng: random.Random, save_disc: Callable) -> Tuple[str, str, str, str]:
    r_col = 5
    vd = state.setdefault("vdw_3_5", {"N": 170, "best_E": 10**9, "stagnation": 0, "col": None})
    N = vd["N"]
    col = vd.get("col")
    if not col or len(col) != N:
        col = [rng.randrange(r_col) for _ in range(N)]

    def count_ap3(c_arr):
        cnt = 0
        for i in range(N):
            ci = c_arr[i]
            for d in range(1, (N - 1 - i) // 2 + 1):
                if c_arr[i + d] == ci and c_arr[i + 2 * d] == ci:
                    cnt += 1
        return cnt

    def pos_conf(c_arr, idx, color):
        cnt = 0
        for d in range(1, (N - 1 - idx) // 2 + 1):
            if c_arr[idx + d] == color and c_arr[idx + 2 * d] == color:
                cnt += 1
        for d in range(1, min(idx, N - 1 - idx) + 1):
            if c_arr[idx - d] == color and c_arr[idx + d] == color:
                cnt += 1
        for d in range(1, idx // 2 + 1):
            if c_arr[idx - 2 * d] == color and c_arr[idx - d] == color:
                cnt += 1
        return cnt

    cur_E = count_ap3(col)
    init_E = cur_E
    best_E, best_col = cur_E, list(col)

    mode = "recuit_ap3"
    if vd.get("stagnation", 0) >= 3:
        mode = "lucifer_kick_w35"
        vd["stagnation"] = 0
        for idx in rng.sample(range(N), 12):
            col[idx] = (col[idx] + rng.randint(1, r_col - 1)) % r_col
        cur_E = count_ap3(col)

    temp = 0.5
    for _ in range(2500):
        if cur_E == 0:
            break
        idx = rng.randrange(N)
        old_c = col[idx]
        c_old = pos_conf(col, idx, old_c)
        if c_old == 0 and rng.random() < 0.85:
            continue
        best_c, best_d = old_c, 10**9
        for g in range(r_col):
            if g == old_c:
                continue
            d = pos_conf(col, idx, g) - c_old
            if d < best_d or (d == best_d and rng.random() < 0.5):
                best_d, best_c = d, g
        if best_d <= 0 or rng.random() < math.exp(-best_d / max(temp, 0.05)):
            col[idx] = best_c
            cur_E += best_d
            if cur_E < best_E:
                best_E, best_col = cur_E, list(col)
        temp *= 0.9988

    exact_E = count_ap3(best_col)
    improved = exact_E < vd["best_E"]
    if improved:
        vd["best_E"] = exact_E
        vd["col"] = best_col
        vd["stagnation"] = 0
    else:
        vd["stagnation"] = vd.get("stagnation", 0) + 1

    if exact_E == 0:
        p = save_disc(f"VDW_W3_5_N{N}", {"k": 3, "r": 5, "N": N, "col": best_col})
        vd["N"] = N + 1
        vd["best_E"] = 10**9
        vd["col"] = None
        return f"VdW W(3,5) N={N}", mode, f"RECORD MONDIAL E=0! ({p.name})", "DECOUVERTE!"

    return f"VdW W(3,5) N={N}", mode, f"E={exact_E} (best={vd['best_E']}, Δ={exact_E-init_E:+d})", ("NOUVEAU RECORD E" if improved else "PROGRESSION")


# ==============================================================================
# 2. RAMSEY R(5, 5) — OUVERT CELEBRE (43 <= R(5,5) <= 46)
# ==============================================================================
def _count_k5(adj: List[int], n: int) -> int:
    cnt = 0
    for a in range(n):
        m1 = adj[a] & ~((1 << (a + 1)) - 1)
        if m1.bit_count() < 4:
            continue
        while m1:
            l1 = m1 & -m1; b = l1.bit_length() - 1; m1 ^= l1
            m2 = m1 & adj[b]
            if m2.bit_count() < 3:
                continue
            while m2:
                l2 = m2 & -m2; c = l2.bit_length() - 1; m2 ^= l2
                m3 = m2 & adj[c]
                if m3.bit_count() < 2:
                    continue
                while m3:
                    l3 = m3 & -m3; d = l3.bit_length() - 1; m3 ^= l3
                    cnt += (m3 & adj[d]).bit_count()
    return cnt


def step_ramsey_5_5(state: Dict[str, Any], rng: random.Random, save_disc: Callable) -> Tuple[str, str, str, str]:
    N = 43
    rm = state.setdefault("ramsey_5_5", {"N": N, "best_E": 10**9, "stagnation": 0, "adj": None})
    adj = rm.get("adj")
    if not adj or len(adj) != N:
        qrs = {(x * x) % 43 for x in range(1, 43)}
        adj = [0] * N
        for i in range(N):
            for j in range(i + 1, N):
                if ((j - i) % 43) in qrs:
                    adj[i] |= 1 << j
                    adj[j] |= 1 << i

    adj = list(adj)
    full = (1 << N) - 1

    def energy(a_mat):
        comp = [(~a_mat[i]) & full & ~(1 << i) for i in range(N)]
        return _count_k5(a_mat, N) + _count_k5(comp, N)

    cur_E = energy(adj)
    init_E = cur_E
    best_E, best_adj = cur_E, list(adj)

    mode = "paley_tabou_r55"
    if rm.get("stagnation", 0) >= 3:
        mode = "lucifer_bris_paley"
        rm["stagnation"] = 0
        for _ in range(6):
            u, v = rng.sample(range(N), 2)
            adj[u] ^= 1 << v; adj[v] ^= 1 << u
        cur_E = energy(adj)

    temp = 1.5
    for _ in range(120):
        if cur_E == 0:
            break
        u, v = rng.sample(range(N), 2)
        adj[u] ^= 1 << v; adj[v] ^= 1 << u
        new_E = energy(adj)
        d = new_E - cur_E
        if d <= 0 or rng.random() < math.exp(-d / max(temp, 0.1)):
            cur_E = new_E
            if cur_E < best_E:
                best_E, best_adj = cur_E, list(adj)
        else:
            adj[u] ^= 1 << v; adj[v] ^= 1 << u
        temp *= 0.98

    exact_E = energy(best_adj)
    improved = exact_E < rm["best_E"]
    if improved:
        rm["best_E"] = exact_E
        rm["adj"] = best_adj
        rm["stagnation"] = 0
    else:
        rm["stagnation"] = rm.get("stagnation", 0) + 1

    if exact_E == 0:
        p = save_disc(f"RAMSEY_R5_5_N{N}", {"N": N, "adj_bitmasks": best_adj})
        rm["N"] = N + 1
        rm["best_E"] = 10**9
        rm["adj"] = None
        return f"Ramsey R(5,5) N={N}", mode, f"DECOUVERTE HISTORIQUE E=0! ({p.name})", "DECOUVERTE!"

    return "Ramsey R(5,5) N=43", mode, f"E={exact_E} (best={rm['best_E']}, Δ={exact_E-init_E:+d})", ("NOUVEAU RECORD E" if improved else "PROGRESSION")


# ==============================================================================
# 3. RAMSEY 4-COULEURS R(3,3,3,3) OUVERT MONDIAL (51 <= R(3,3,3,3) <= 62!)
#    4-coloration des aretes de K_51 sans aucun triangle monochromatique
# ==============================================================================
def step_ramsey_3333(state: Dict[str, Any], rng: random.Random, save_disc: Callable) -> Tuple[str, str, str, str]:
    N = 51
    k = 4
    r4 = state.setdefault("ramsey_3333", {"N": N, "best_E": 10**9, "stagnation": 0, "edges": None})
    # Matrice d'aretes stockee en liste plate de couleurs (i < j)
    edges = r4.get("edges")
    if not edges or len(edges) != N:
        edges = [[0] * N for _ in range(N)]
        for i in range(N):
            for j in range(i + 1, N):
                c = rng.randrange(k)
                edges[i][j] = c
                edges[j][i] = c
    else:
        edges = [list(row) for row in edges]

    # Bitmasks par couleur pour comptage de triangles O(1) via bit_count()!
    masks = [[0] * N for _ in range(k)]
    for i in range(N):
        for j in range(i + 1, N):
            c = edges[i][j]
            masks[c][i] |= 1 << j
            masks[c][j] |= 1 << i

    def total_triangles():
        tot = 0
        for c in range(k):
            mc = masks[c]
            for i in range(N):
                mi = mc[i] >> (i + 1)
                if not mi:
                    continue
                m = mc[i] & ~((1 << (i + 1)) - 1)
                while m:
                    lsb = m & -m
                    j = lsb.bit_length() - 1
                    m ^= lsb
                    tot += (m & mc[j]).bit_count()
        return tot

    cur_E = total_triangles()
    init_E = cur_E
    best_E = cur_E
    best_edges = [list(row) for row in edges]

    mode = "bitmask_4col_K51"
    if r4.get("stagnation", 0) >= 3:
        mode = "lucifer_kick_r3333"
        r4["stagnation"] = 0
        for _ in range(12):
            u, v = rng.sample(range(N), 2)
            oc = edges[u][v]
            nc = (oc + rng.randint(1, k - 1)) % k
            masks[oc][u] ^= 1 << v; masks[oc][v] ^= 1 << u
            masks[nc][u] ^= 1 << v; masks[nc][v] ^= 1 << u
            edges[u][v] = edges[v][u] = nc
        cur_E = total_triangles()

    temp = 0.65
    for _ in range(2500):
        if cur_E == 0:
            break
        u, v = rng.sample(range(N), 2)
        oc = edges[u][v]
        # Nombre de triangles utilisant (u,v) en couleur c = (masks[c][u] & masks[c][v]).bit_count()
        c_old = (masks[oc][u] & masks[oc][v]).bit_count()
        if c_old == 0 and rng.random() < 0.85:
            continue
        best_c, best_d = oc, 10**9
        for g in range(k):
            if g == oc:
                continue
            d = (masks[g][u] & masks[g][v]).bit_count() - c_old
            if d < best_d or (d == best_d and rng.random() < 0.5):
                best_d, best_c = d, g
        if best_d <= 0 or rng.random() < math.exp(-best_d / max(temp, 0.05)):
            masks[oc][u] ^= 1 << v; masks[oc][v] ^= 1 << u
            masks[best_c][u] ^= 1 << v; masks[best_c][v] ^= 1 << u
            edges[u][v] = edges[v][u] = best_c
            cur_E += best_d
            if cur_E < best_E:
                best_E = cur_E
                best_edges = [list(row) for row in edges]
        temp *= 0.9988

    # Re-verifier exactement depuis best_edges
    masks = [[0] * N for _ in range(k)]
    for i in range(N):
        for j in range(i + 1, N):
            c = best_edges[i][j]
            masks[c][i] |= 1 << j
            masks[c][j] |= 1 << i
    exact_E = total_triangles()

    improved = exact_E < r4["best_E"]
    if improved:
        r4["best_E"] = exact_E
        r4["edges"] = best_edges
        r4["stagnation"] = 0
    else:
        r4["stagnation"] = r4.get("stagnation", 0) + 1

    if exact_E == 0:
        p = save_disc(f"RAMSEY_R3333_N{N}", {"N": N, "k": 4, "edges": best_edges})
        r4["N"] = N + 1
        r4["best_E"] = 10**9
        r4["edges"] = None
        return f"Ramsey R(3,3,3,3) N={N}", mode, f"RECORD MONDIAL E=0! ({p.name})", "DECOUVERTE!"

    return f"Ramsey R(3,3,3,3) N={N}", mode, f"E={exact_E} triangles (best={r4['best_E']}, Δ={exact_E-init_E:+d})", ("NOUVEAU RECORD E" if improved else "PROGRESSION")


# ==============================================================================
# 4. WEAK SCHUR WS(6) OUVERT MONDIAL (a + b = c avec a != b, borne 646 -> N=647)
# ==============================================================================
def step_weak_schur_6(state: Dict[str, Any], rng: random.Random, save_disc: Callable) -> Tuple[str, str, str, str]:
    k = 6
    ws = state.setdefault("weak_schur_6", {"N": 647, "best_E": 10**9, "stagnation": 0, "col": None})
    N = ws["N"]
    col = ws.get("col")
    if not col or len(col) != N + 1:
        col = [0] + [rng.randrange(k) for _ in range(N)]
    else:
        col = list(col)

    M = [0] * k
    R = [0] * k
    for x in range(1, N + 1):
        g = col[x]
        M[g] |= 1 << x
        R[g] |= 1 << (N - x)

    def weak_conf_for(x: int, g: int) -> int:
        # Paires a < b avec a + b = x (exclut a == b = x/2!)
        bit_x = 1 << x
        bit_rx = 1 << (N - x)
        m = M[g] & ~bit_x
        r = R[g] & ~bit_rx
        # Masquer x/2 si x pair
        if (x & 1) == 0:
            half = x >> 1
            m_no_h = m & ~(1 << half)
            r_no_h = r & ~(1 << (N - half))
            c_sum = (m_no_h & (r_no_h >> (N - x))).bit_count() // 2
        else:
            c_sum = (m & (r >> (N - x))).bit_count() // 2
        # Diff : b - a = x -> b = a + x, exclut a == x (qui donnerait 2x = b)
        c_diff = ((m << x) & m).bit_count()
        # Si 2x <= N et 2x dans m, c_diff compte a=x? Non car x est retire de m!
        return c_sum + c_diff

    def total_weak_conflicts() -> int:
        tot = 0
        for x in range(1, N + 1):
            g = col[x]
            m = M[g] & ~(1 << x)
            r = R[g] & ~(1 << (N - x))
            if (x & 1) == 0:
                h = x >> 1
                m &= ~(1 << h)
                r &= ~(1 << (N - h))
            tot += (m & (r >> (N - x))).bit_count() // 2
        return tot

    cur_E = total_weak_conflicts()
    init_E = cur_E
    best_E, best_col = cur_E, list(col)

    mode = "bitmask_weak_schur"
    if ws.get("stagnation", 0) >= 3:
        mode = "lucifer_kick_ws6"
        ws["stagnation"] = 0
        for x in rng.sample(range(1, min(120, N + 1)), 14):
            oc = col[x]
            nc = (oc + rng.randint(1, k - 1)) % k
            M[oc] ^= 1 << x; R[oc] ^= 1 << (N - x)
            M[nc] ^= 1 << x; R[nc] ^= 1 << (N - x)
            col[x] = nc
        cur_E = total_weak_conflicts()

    temp = 0.55
    for _ in range(3500):
        if cur_E == 0:
            break
        x = rng.randint(1, N)
        oc = col[x]
        c_old = weak_conf_for(x, oc)
        if c_old == 0 and rng.random() < 0.85:
            continue
        best_c, best_d = oc, 10**9
        for g in range(k):
            if g == oc:
                continue
            d = weak_conf_for(x, g) - c_old
            if d < best_d or (d == best_d and rng.random() < 0.5):
                best_d, best_c = d, g
        if best_d <= 0 or rng.random() < math.exp(-best_d / max(temp, 0.05)):
            M[oc] ^= 1 << x; R[oc] ^= 1 << (N - x)
            M[best_c] ^= 1 << x; R[best_c] ^= 1 << (N - x)
            col[x] = best_c
            cur_E += best_d
            if cur_E < best_E:
                best_E, best_col = cur_E, list(col)
        temp *= 0.9992

    # Verification exacte independante (a < b, a+b <= N)
    ver_conf = 0
    for a in range(1, N + 1):
        ca = best_col[a]
        for b in range(a + 1, N - a + 1):
            if best_col[b] == ca and best_col[a + b] == ca:
                ver_conf += 1

    improved = ver_conf < ws["best_E"]
    if improved:
        ws["best_E"] = ver_conf
        ws["col"] = best_col
        ws["stagnation"] = 0
    else:
        ws["stagnation"] = ws.get("stagnation", 0) + 1

    if ver_conf == 0:
        p = save_disc(f"WEAK_SCHUR_WS6_N{N}", {"k": 6, "N": N, "col": best_col})
        ws["N"] = N + 1
        ws["best_E"] = 10**9
        ws["col"] = None
        return f"WeakSchur WS(6) N={N}", mode, f"RECORD MONDIAL E=0! ({p.name})", "DECOUVERTE!"

    return f"WeakSchur WS(6) N={N}", mode, f"E={ver_conf} (best={ws['best_E']}, Δ={ver_conf-init_E:+d})", ("NOUVEAU RECORD E" if improved else "PROGRESSION")


# ==============================================================================
# 5. TURAN / ZARANKIEWICZ ex(N, C4) — VALEURS EXACTES INCONNUES DES N >= 33!
#    Maximise les aretes d'un graphe a N=37 sommets sans aucun cycle C4
# ==============================================================================
def step_turan_c4_open(state: Dict[str, Any], rng: random.Random, save_disc: Callable) -> Tuple[str, str, str, str]:
    N = 37  # ex(37, C4) est une frontiere ouverte de Zarankiewicz!
    tu = state.setdefault("turan_c4_37", {"N": N, "best_edges": 0, "adj": None})
    adj = [0] * N
    edges = 0
    pairs = [(i, j) for i in range(N) for j in range(i + 1, N)]
    rng.shuffle(pairs)

    for u, v in pairs:
        creates_c4 = False
        m = adj[u]
        av = adj[v]
        while m:
            lsb = m & -m
            w = lsb.bit_length() - 1
            m ^= lsb
            if adj[w] & av:
                creates_c4 = True
                break
        if not creates_c4:
            adj[u] |= 1 << v
            adj[v] |= 1 << u
            edges += 1

    improved = edges > tu["best_edges"]
    if improved:
        tu["best_edges"] = edges
        tu["adj"] = adj
        if edges >= 108:  # Seuil record interessant pour N=37
            save_disc(f"TURAN_C4_N{N}_E{edges}", {"N": N, "edges": edges, "adj_bitmasks": adj})

    return f"Turán ex({N},C4)", "extremal_sans_C4", f"E={edges} arêtes sans C4 (record={tu['best_edges']})", ("NOUVEAU RECORD C4" if improved else "PROGRESSION")


# ==============================================================================
# 6. CONJECTUREUR DIOPHANTIEN AUTONOME (Invente des equations inedites + Lucifer)
# ==============================================================================
def step_conjectureur_diophantien(state: Dict[str, Any], rng: random.Random, save_disc: Callable) -> Tuple[str, str, str, str]:
    cd = state.setdefault("conjectures_dioph", {"inventees": 0, "falsifiees": 0, "survivantes": 0, "B": 65})
    a, b, c = rng.randint(1, 13), rng.randint(1, 13), rng.randint(1, 13)
    d = rng.choice([-7, -5, -3, -2, -1, 1, 2, 3, 5, 7])
    p, q, r = rng.randint(3, 7), rng.randint(3, 7), rng.randint(3, 7)

    B = cd.get("B", 65)
    cd["B"] = min(250, B + 2)  # Monte progressivement la portee de falsification!
    rhs_map = {c * pow(z, r) + d: z for z in range(1, B + 1)}
    sol = None
    for x in range(1, B + 1):
        axp = a * pow(x, p)
        for y in range(1, B + 1):
            lhs = axp + b * pow(y, q)
            if lhs in rhs_map:
                z = rhs_map[lhs]
                if math.gcd(math.gcd(x, y), z) == 1:
                    sol = (x, y, z)
                    break
        if sol:
            break

    cd["inventees"] += 1
    eq_str = f"{a}x^{p}+{b}y^{q}={c}z^{r}{d:+d}"
    if sol:
        cd["falsifiees"] += 1
        if max(sol) >= 12:
            save_disc("DIOPH_INEDIT_SOL", {"eq": eq_str, "sol": sol})
        return "Conjectureur Dioph", "invention+falsif_Lucifer", f"{eq_str} -> FALSIFIEE par {sol}!", "CONTRE-EXEMPLE"
    cd["survivantes"] += 1
    return "Conjectureur Dioph", "invention+falsif_Lucifer", f"{eq_str} -> SURVIT [1..{B}] (tot={cd['survivantes']})", "CONJECTURE SURVIVANTE"


FRONTIERES_EXT = [
    ("vdw_3_5", step_vdw_3_5),
    ("ramsey_5_5", step_ramsey_5_5),
    ("ramsey_3333", step_ramsey_3333),
    ("weak_schur_6", step_weak_schur_6),
    ("turan_c4_37", step_turan_c4_open),
    ("conjectures_dioph", step_conjectureur_diophantien),
]
