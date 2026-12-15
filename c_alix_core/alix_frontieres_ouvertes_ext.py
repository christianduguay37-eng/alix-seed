# -*- coding: utf-8 -*-
"""
alix_frontieres_ouvertes_ext.py — 10 Frontieres Ouvertes Mondiales supplementaires
+ 2 Moteurs d'Invention & Falsification Autonome de Conjectures (Lucifer)
100% 0 GPU, 0 LLM, 0 token, verification exacte independante.
"""
from __future__ import annotations

import math
import random
from typing import Any, Callable, Dict, List, Optional, Tuple


def _is_prime(n: int) -> bool:
    if n < 2: return False
    for p in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
        if n == p: return True
        if n % p == 0: return False
    d, s = n - 1, 0
    while d % 2 == 0:
        d //= 2
        s += 1
    for a in (2, 325, 9375, 28178, 450775, 9780504, 1795265022):
        if a % n == 0: continue
        x = pow(a, d, n)
        if x == 1 or x == n - 1: continue
        for _ in range(s - 1):
            x = (x * x) % n
            if x == n - 1: break
        else:
            return False
    return True


# ==============================================================================
# 7. VAN DER WAERDEN W(3, 5) OUVERT MONDIAL (Borne 169 -> Cible N=170)
# ==============================================================================
def step_vdw_3_5(state: Dict[str, Any], rng: random.Random, save_disc: Callable) -> Tuple[str, str, str, str]:
    k_ap, r_col = 3, 5
    vd = state.setdefault("vdw_3_5", {"N": 170, "best_E": 10**9, "stagnation": 0, "col": None})
    N = vd["N"]
    col = vd.get("col")
    if not col or len(col) != N:
        col = [rng.randrange(r_col) for _ in range(N)]

    def count_ap3(c_arr):
        cnt = 0
        for i in range(N):
            ci = c_arr[i]
            max_d = (N - 1 - i) // 2
            for d in range(1, max_d + 1):
                if c_arr[i + d] == ci and c_arr[i + 2 * d] == ci:
                    cnt += 1
        return cnt

    def pos_conf(c_arr, idx, color):
        cnt = 0
        # idx en position 0 : idx, idx+d, idx+2d
        for d in range(1, (N - 1 - idx) // 2 + 1):
            if c_arr[idx + d] == color and c_arr[idx + 2 * d] == color:
                cnt += 1
        # idx en position 1 : idx-d, idx, idx+d
        for d in range(1, min(idx, N - 1 - idx) + 1):
            if c_arr[idx - d] == color and c_arr[idx + d] == color:
                cnt += 1
        # idx en position 2 : idx-2d, idx-d, idx
        for d in range(1, idx // 2 + 1):
            if c_arr[idx - 2 * d] == color and c_arr[idx - d] == color:
                cnt += 1
        return cnt

    cur_E = count_ap3(col)
    init_E = cur_E
    best_E, best_col = cur_E, list(col)

    mode = "recuit_ap3"
    if vd.get("stagnation", 0) >= 4:
        mode = "lucifer_kick_w35"
        vd["stagnation"] = 0
        for idx in rng.sample(range(N), 12):
            col[idx] = (col[idx] + rng.randint(1, r_col - 1)) % r_col
        cur_E = count_ap3(col)

    temp = 0.5
    for _ in range(1800):
        if cur_E == 0:
            break
        idx = rng.randrange(N)
        old_c = col[idx]
        c_old = pos_conf(col, idx, old_c)
        if c_old == 0 and rng.random() < 0.85:
            continue
        best_c, best_d = old_c, 10**9
        for g in range(r_col):
            if g == old_c: continue
            d = pos_conf(col, idx, g) - c_old
            if d < best_d or (d == best_d and rng.random() < 0.5):
                best_d, best_c = d, g
        if best_d <= 0 or rng.random() < math.exp(-best_d / max(temp, 0.05)):
            col[idx] = best_c
            cur_E += best_d
            if cur_E < best_E:
                best_E, best_col = cur_E, list(col)
        temp *= 0.9985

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
# 8. RAMSEY R(5, 5) — LE PLUS CELEBRE PROBLEME OUVERT DE RAMSEY (43 <= R(5,5) <= 46)
# ==============================================================================
def _count_k5(adj: List[int], n: int) -> int:
    cnt = 0
    for a in range(n):
        m1 = adj[a] & ~((1 << (a + 1)) - 1)
        if m1.bit_count() < 4: continue
        while m1:
            l1 = m1 & -m1; b = l1.bit_length() - 1; m1 ^= l1
            m2 = m1 & adj[b]
            if m2.bit_count() < 3: continue
            while m2:
                l2 = m2 & -m2; c = l2.bit_length() - 1; m2 ^= l2
                m3 = m2 & adj[c]
                if m3.bit_count() < 2: continue
                while m3:
                    l3 = m3 & -m3; d = l3.bit_length() - 1; m3 ^= l3
                    cnt += (m3 & adj[d]).bit_count()
    return cnt


def step_ramsey_5_5(state: Dict[str, Any], rng: random.Random, save_disc: Callable) -> Tuple[str, str, str, str]:
    N = 43
    rm = state.setdefault("ramsey_5_5", {"N": N, "best_E": 10**9, "stagnation": 0, "adj": None})
    adj = rm.get("adj")
    if not adj or len(adj) != N:
        # Amorcer par graphe de Paley QR(43) (auto-complementaire, tres proche du minimum!)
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
    if rm.get("stagnation", 0) >= 4:
        mode = "lucifer_bris_paley"
        rm["stagnation"] = 0
        for _ in range(6):
            u, v = rng.sample(range(N), 2)
            adj[u] ^= 1 << v; adj[v] ^= 1 << u
        cur_E = energy(adj)

    temp = 1.5
    for _ in range(90):
        if cur_E == 0: break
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
        p = save_disc("RAMSEY_R5_5_N43", {"N": 43, "adj_bitmasks": best_adj})
        return "Ramsey R(5,5) N=43", mode, f"DECOUVERTE HISTORIQUE E=0! ({p.name})", "DECOUVERTE!"

    return "Ramsey R(5,5) N=43", mode, f"E={exact_E} (best={rm['best_E']}, Δ={exact_E-init_E:+d})", ("NOUVEAU RECORD E" if improved else "PROGRESSION")


# ==============================================================================
# 9. CONJECTURE DE BEAL (Prix 1 000 000 $ : A^x + B^y = C^z, x,y,z>=3, gcd=1)
# ==============================================================================
def step_beal_conjecture(state: Dict[str, Any], rng: random.Random, save_disc: Callable) -> Tuple[str, str, str, str]:
    be = state.setdefault("beal", {"tested": 0, "best_rel_err": 1.0, "best_near_miss": ""})
    # Generer des exposants x,y,z >= 3 et bases copremieres aleatoires
    x = rng.randint(3, 9)
    y = rng.randint(3, 9)
    z = rng.randint(3, 9)
    tested = 0
    found = None
    best_rel = be["best_rel_err"]
    best_nm = be["best_near_miss"]

    for _ in range(3000):
        A = rng.randint(2, 400)
        B = rng.randint(2, 400)
        if math.gcd(A, B) != 1:
            continue
        S = pow(A, x) + pow(B, y)
        # Racine z-ieme entiere approx
        C = int(round(S ** (1.0 / z)))
        for cand in (max(2, C - 1), max(2, C), C + 1):
            cz = pow(cand, z)
            diff = abs(S - cz)
            tested += 1
            if diff == 0 and math.gcd(A, cand) == 1:
                found = (A, x, B, y, cand, z)
                break
            rel = diff / S
            if rel < best_rel:
                best_rel = rel
                best_nm = f"{A}^{x}+{B}^{y}≈{cand}^{z} (Δ={diff})"
        if found:
            break

    be["tested"] = be.get("tested", 0) + tested
    improved = best_rel < be["best_rel_err"]
    if improved:
        be["best_rel_err"] = best_rel
        be["best_near_miss"] = best_nm

    if found:
        p = save_disc("BEAL_CONTRE_EXEMPLE", {"A": found[0], "x": found[1], "B": found[2], "y": found[3], "C": found[4], "z": found[5]})
        return "Beal (1M$ ouvert)", f"exp=({x},{y},{z})", f"CONTRE-EXEMPLE EXACT! ({p.name})", "DECOUVERTE!"

    return "Beal (1M$ ouvert)", f"exp=({x},{y},{z})", f"tot={be['tested']:,} | quasi={best_nm[:34]}", ("NOUVEAU QUASI-MISS" if improved else "FRONTIERE AVANCEE")


# ==============================================================================
# 10. SOMMES DE 3 CUBES OUVERTES (x^3 + y^3 + z^3 = k, k in {114, 390, 579, ...})
# ==============================================================================
_OPEN_3CUBES = [114, 390, 579, 627, 633, 732, 921, 975]


def step_three_cubes_open(state: Dict[str, Any], rng: random.Random, save_disc: Callable) -> Tuple[str, str, str, str]:
    tc = state.setdefault("three_cubes", {"tested_pairs": 0, "best_diff": 10**18, "best_desc": ""})
    k = rng.choice(_OPEN_3CUBES)
    # Recherche rapide autour de z aleatoire : x^3 + y^3 = k - z^3
    # Filtre mod 9 : x^3 in {-1, 0, 1} mod 9
    tested = 0
    found = None
    best_d = tc["best_diff"]
    best_desc = tc["best_desc"]

    for _ in range(2500):
        x = rng.randint(-50000, 50000)
        y = rng.randint(-50000, 50000)
        rem = k - x * x * x - y * y * y
        # Racine cubique entiere
        sign = 1 if rem >= 0 else -1
        z = sign * int(round(abs(rem) ** (1.0 / 3.0)))
        for cz in (z - 1, z, z + 1):
            d = abs(x * x * x + y * y * y + cz * cz * cz - k)
            tested += 1
            if d == 0:
                found = (x, y, cz, k)
                break
            if d < best_d:
                best_d = d
                best_desc = f"k={k}: ({x},{y},{cz}) err={d}"
        if found:
            break

    tc["tested_pairs"] = tc.get("tested_pairs", 0) + tested
    improved = best_d < tc["best_diff"]
    if improved:
        tc["best_diff"] = best_d
        tc["best_desc"] = best_desc

    if found:
        p = save_disc(f"3CUBES_K{found[3]}", {"k": found[3], "x": found[0], "y": found[1], "z": found[2]})
        return f"3 Cubes k={k} (ouvert)", "scan_cubique", f"SOLUTION INEDITE! ({p.name})", "DECOUVERTE!"

    return f"3 Cubes k={k} (ouvert)", "scan_cubique", f"tot={tc['tested_pairs']:,} | best={best_desc[:32]}", ("NOUVEAU RECORD Δ" if improved else "FRONTIERE AVANCEE")


# ==============================================================================
# 11. NOMBRES DE LYCHREL (196 et candidats ouverts : n + rev(n) sans palindrome)
# ==============================================================================
def step_lychrel_196(state: Dict[str, Any], _rng: random.Random, save_disc: Callable) -> Tuple[str, str, str, str]:
    ly = state.setdefault("lychrel_196", {"iter": 0, "val": "196"})
    val = int(ly["val"])
    iters = ly["iter"]
    # Si le nombre devient tres grand (> 4000 chiffres), on bascule sur le prochain candidat ouvert (879, 1997, ...)
    if len(str(val)) > 4000:
        cand = state.setdefault("lychrel_cand", 879)
        ly["val"] = str(cand)
        ly["iter"] = 0
        state["lychrel_cand"] = cand + 2
        val = cand
        iters = 0

    found = False
    for _ in range(150):
        s = str(val)
        rev = s[::-1]
        if iters > 0 and s == rev:
            found = True
            break
        val += int(rev)
        iters += 1

    ly["iter"] = iters
    ly["val"] = str(val)
    digits = len(ly["val"])

    if found:
        p = save_disc(f"LYCHREL_PALINDROME_IT{iters}", {"iter": iters, "digits": digits})
        return "Lychrel 196 (ouvert)", "iter_exact", f"PALINDROME TROUVE iter={iters}! ({p.name})", "DECOUVERTE!"

    return "Lychrel 196 (ouvert)", "iter_exact", f"iter={iters:,} ({digits} chiffres, 0 palindrome)", "FRONTIERE AVANCEE"


# ==============================================================================
# 12. COLLATZ GENERALISE (5n+1 / 3n+1) : CHASSE AUX CYCLES INCONNUS & RECORDS
# ==============================================================================
def step_collatz_cycles(state: Dict[str, Any], rng: random.Random, save_disc: Callable) -> Tuple[str, str, str, str]:
    co = state.setdefault("collatz_gen", {"n_3n1": 100_000_001, "max_vol_3n1": 0, "best_n_3n1": 0})
    # 1) Chasse records de temps de vol sur 3n+1 au-dela de 100M
    n0 = co["n_3n1"]
    best_vol = co["max_vol_3n1"]
    best_n = co["best_n_3n1"]
    improved = False

    for n in range(n0, n0 + 1500, 2):
        x = n
        steps = 0
        while x != 1 and steps < 3000:
            if x & 1:
                x = (3 * x + 1) >> 1
                steps += 2
            else:
                x >>= 1
                steps += 1
        if steps > best_vol:
            best_vol = steps
            best_n = n
            improved = True

    co["n_3n1"] = n0 + 1500
    co["max_vol_3n1"] = best_vol
    co["best_n_3n1"] = best_n

    # 2) Chasse aux cycles inconnus sur 5n+1 (ouvert : seulement quelques cycles connus!)
    known_5n1_mins = {1, 13, 17}
    new_cycle = None
    for _ in range(40):
        start = rng.randint(19, 500000) | 1
        x = start
        seen = {}
        for t in range(400):
            if x in seen:
                cyc_min = min(list(seen.keys())[seen[x]:])
                if cyc_min not in known_5n1_mins:
                    new_cycle = (start, cyc_min, t - seen[x])
                break
            seen[x] = t
            x = (5 * x + 1) if (x & 1) else (x >> 1)
            if x > 10**18:
                break
        if new_cycle:
            break

    if new_cycle:
        p = save_disc(f"COLLATZ_5N1_CYCLE_{new_cycle[1]}", {"start": new_cycle[0], "min_cycle": new_cycle[1], "len": new_cycle[2]})
        return "Collatz 3n+1/5n+1", "chasse_cycles_5n1", f"NOUVEAU CYCLE 5n+1 min={new_cycle[1]}! ({p.name})", "DECOUVERTE!"

    return "Collatz 3n+1/5n+1", "records_vol+5n+1", f"n={co['n_3n1']:,} | record vol={best_vol} (n={best_n:,})", ("NOUVEAU RECORD VOL" if improved else "FRONTIERE AVANCEE")


# ==============================================================================
# 13. CONJECTURE DE POLIGNAC / ECARTS RECORDS ENTRE PREMIERS
# ==============================================================================
def step_polignac_gaps(state: Dict[str, Any], _rng: random.Random, save_disc: Callable) -> Tuple[str, str, str, str]:
    po = state.setdefault("polignac", {"cursor": 10_000_000_001, "max_gap": 0, "max_gap_p": 0})
    n = po["cursor"] | 1
    prev_p = None
    max_gap = po["max_gap"]
    max_p = po["max_gap_p"]
    improved = False
    found_primes = 0

    for _ in range(3000):
        if _is_prime(n):
            found_primes += 1
            if prev_p is not None:
                gap = n - prev_p
                if gap > max_gap:
                    max_gap = gap
                    max_p = prev_p
                    improved = True
            prev_p = n
        n += 2

    po["cursor"] = n
    po["max_gap"] = max_gap
    po["max_gap_p"] = max_p
    return "Polignac / Écarts", "scan_premiers_10G+", f"n={n:,} | écart record={max_gap} après {max_p:,}", ("NOUVEAU RECORD GAP" if improved else "FRONTIERE AVANCEE")


# ==============================================================================
# 14. ENSEMBLES DE SIDON DENSES (B2-sequences : toutes sommes a+b distinctes)
#     Frontiere ouverte d'Erdos-Turan sur la densite maximale de Sidon
# ==============================================================================
def step_sidon_extremal(state: Dict[str, Any], rng: random.Random, save_disc: Callable) -> Tuple[str, str, str, str]:
    si = state.setdefault("sidon", {"N": 1000, "best_size": 0, "best_set": []})
    N = si["N"]
    # Construction gloutonne aleatorisee + swaps locaux pour maximiser |A| <= N sans a+b=c+d
    order = list(range(1, N + 1))
    rng.shuffle(order)
    A: List[int] = []
    sums = set()
    for x in order:
        ok = True
        new_s = []
        if 2 * x in sums:
            continue
        new_s.append(2 * x)
        for a in A:
            s = a + x
            if s in sums:
                ok = False
                break
            new_s.append(s)
        if ok:
            A.append(x)
            sums.update(new_s)

    A.sort()
    improved = len(A) > si["best_size"]
    if improved:
        si["best_size"] = len(A)
        si["best_set"] = A

    return f"Sidon Extrémal N={N}", "glouton_aleatoire", f"|A|={len(A)} (record={si['best_size']}, √N={math.sqrt(N):.1f})", ("NOUVEAU RECORD |A|" if improved else "PROGRESSION")


# ==============================================================================
# 15. CONJECTUREUR AUTONOME #1 : INVENTE & TENTE DE FALSIFIER DES CONJECTURES
#     DIOPHANTIENNES INEDITES (a*x^p + b*y^q = c*z^r + d)
# ==============================================================================
def step_conjectureur_diophantien(state: Dict[str, Any], rng: random.Random, save_disc: Callable) -> Tuple[str, str, str, str]:
    cd = state.setdefault("conjectures_dioph", {"inventees": 0, "falsifiees": 0, "survivantes": 0})
    # Invente une equation diophantienne inedite a exposants >= 3
    a = rng.randint(1, 7)
    b = rng.randint(1, 7)
    c = rng.randint(1, 7)
    d = rng.choice([-3, -2, -1, 1, 2, 3])
    p, q, r = rng.randint(3, 5), rng.randint(3, 5), rng.randint(3, 5)

    # Phase 1 : Lucifer tente activement de FALSIFIER la conjecture "0 solution en entiers 1..60"
    B = 55
    rhs_map = {}
    for z in range(1, B + 1):
        val = c * pow(z, r) + d
        rhs_map[val] = z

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
        # Solution primitive non triviale trouvee!
        if max(sol) >= 12:
            save_disc(f"DIOPH_SOL_PRIMITIVE", {"eq": eq_str, "sol": sol})
        return "Conjectureur Dioph", "invention+falsif_Lucifer", f"{eq_str} -> FALSIFIEE par {sol}!", "CONTRE-EXEMPLE"
    else:
        cd["survivantes"] += 1
        return "Conjectureur Dioph", "invention+falsif_Lucifer", f"{eq_str} -> SURVIT sur [1..{B}] (tot={cd['survivantes']})", "CONJECTURE SURVIVANTE"


# ==============================================================================
# 16. CONJECTUREUR AUTONOME #2 : POLYNOMES PREMIERS RECORDS & GRAPHES SANS C4
#     (Probleme de Zarankiewicz / Turan ex(n, C4) ouvert pour grands n!)
# ==============================================================================
def step_conjectureur_poly_graphe(state: Dict[str, Any], rng: random.Random, save_disc: Callable) -> Tuple[str, str, str, str]:
    pg = state.setdefault("conjectures_pg", {"best_poly_len": 0, "best_poly": "", "best_c4_edges": 0, "c4_n": 35})

    if rng.random() < 0.5:
        # Chasse aux polynomes n^2 + a*n + b generant une longue chaine de premiers (type Euler)
        best_l = pg["best_poly_len"]
        best_p = pg["best_poly"]
        improved = False
        for _ in range(400):
            a = rng.randint(-999, 999)
            b = rng.randint(3, 50000) | 1
            if not _is_prime(b):
                continue
            k = 0
            while k < 80:
                val = k * k + a * k + b
                if val < 2 or not _is_prime(val):
                    break
                k += 1
            if k > best_l:
                best_l = k
                best_p = f"n²{a:+d}n+{b}"
                improved = True
        pg["best_poly_len"] = best_l
        pg["best_poly"] = best_p
        return "Inventeur Poly-Prem", "chasse_euler_records", f"Record={best_l} premiers consécutifs ({best_p})", ("NOUVEAU RECORD POLY" if improved else "PROGRESSION")
    else:
        # Probleme de Turan/Zarankiewicz ex(N, C4) : maximiser les aretes sans aucun 4-cycle C4!
        N = pg["c4_n"]
        adj = [0] * N
        edges = 0
        pairs = [(i, j) for i in range(N) for j in range(i + 1, N)]
        rng.shuffle(pairs)
        for u, v in pairs:
            # Ajouter (u,v) cree un C4 ssi u et v ont >= 1 voisin commun qui partage un autre voisin?
            # Plus exactement : (u,v) ferme un C4 ssi il existe w voisin de u et z voisin de v tels que (w,z) est une arete
            # En bitmask : pour tout w dans adj[u], adj[w] & adj[v] doit etre 0!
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

        improved = edges > pg["best_c4_edges"]
        if improved:
            pg["best_c4_edges"] = edges
        return f"Turán ex({N},C4)", "graphe_extremal_sans_C4", f"E={edges} arêtes sans C4 (record={pg['best_c4_edges']})", ("NOUVEAU RECORD C4" if improved else "PROGRESSION")


FRONTIERES_EXT = [
    ("vdw_3_5", step_vdw_3_5),
    ("ramsey_5_5", step_ramsey_5_5),
    ("beal", step_beal_conjecture),
    ("three_cubes", step_three_cubes_open),
    ("lychrel_196", step_lychrel_196),
    ("collatz_gen", step_collatz_cycles),
    ("polignac", step_polignac_gaps),
    ("sidon", step_sidon_extremal),
    ("conjectures_dioph", step_conjectureur_diophantien),
    ("conjectures_pg", step_conjectureur_poly_graphe),
]
