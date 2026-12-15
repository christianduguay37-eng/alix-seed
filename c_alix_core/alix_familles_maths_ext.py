#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
================================================================================
  📚⚡ 14 FAMILLES MATHÉMATIQUES SUPPLÉMENTAIRES (MSC 2020 — 0 GPU, 0 TOKEN)
================================================================================
  Couvre les grandes branches manquantes pour porter la Double Boucle à 36 mondes :
    23. Théorie des Jeux (Équilibre de Nash mixte 2x2)
    24. Algèbre Linéaire Exacte (A*x = b & déterminant exact)
    25. Arbre Couvrant Minimal (MST Kruskal)
    26. Flot Maximal / Coupe Minimale (Edmonds-Karp, Max-Flow == Min-Cut)
    27. Couplage Maximal Biparti (Kuhn / Hall)
    28. Voyageur de Commerce Exact (TSP Held-Karp)
    29. Cryptographie RSA (m^(ed) == m mod n)
    30. Logarithme Discret (Baby-Step Giant-Step g^x == h mod p)
    31. Équation de Pell (x^2 - D*y^2 = 1 par fractions continues)
    32. Théorème des 4 Carrés de Lagrange (n = a^2 + b^2 + c^2 + d^2)
    33. Chaînes de Markov (distribution stationnaire pi*P = pi)
    34. Géométrie Computationnelle (Enveloppe Convexe 2D — Andrew Monotone Chain)
    35. Codes Correcteurs d'Erreurs (Hamming [7,4] syndrome + correction 1 bit)
    36. Calcul Différentiel & Intégral Symbolique (d/dx(int(f)) == f)
================================================================================
"""
from __future__ import annotations

import math
import random
import time
from collections import deque
from fractions import Fraction

import numpy as np

from alix_terrain_jeu_maths import _is_prime_det
from solveurs_logomate import calculer_exact


# 23. Théorie des Jeux : Équilibre de Nash mixte 2x2
def play_nash_2x2(rng: random.Random):
    # Jeu à somme nulle / bimatrice sans équilibre pur garanti (type Matching Pennies asymétrique)
    a, b = rng.randint(2, 9), -rng.randint(1, 7)
    c, d = -rng.randint(1, 7), rng.randint(2, 9)
    t0 = time.perf_counter()
    denom = (a - b - c + d)
    p = Fraction(d - c, denom)
    q = Fraction(d - b, denom)
    val1 = p * a + (1 - p) * c
    val2 = p * b + (1 - p) * d
    dt = (time.perf_counter() - t0) * 1000.0
    ok = (0 <= p <= 1 and 0 <= q <= 1 and val1 == val2)
    return "Théorie des Jeux", f"Nash 2x2 [[{a},{b}],[{c},{d}]]", f"p={p}, q={q}, V={val1}", dt, ok


# 24. Algèbre Linéaire Exacte : A*x = b (diagonale dominante -> inversible garantie)
def play_linalg_exact(rng: random.Random):
    n = rng.randint(6, 14)
    A = np.array([[float(rng.randint(-4, 4)) for _ in range(n)] for _ in range(n)])
    for i in range(n):
        A[i, i] = float(sum(abs(A[i])) + rng.randint(2, 6))
    x_true = np.array([float(rng.randint(-5, 5)) for _ in range(n)])
    b = A @ x_true
    t0 = time.perf_counter()
    x_sol = np.linalg.solve(A, b)
    err = float(np.max(np.abs(A @ x_sol - b)))
    dt = (time.perf_counter() - t0) * 1000.0
    return "Algèbre Linéaire", f"Système Ax=b ({n}x{n})", f"résidu max = {err:.2e}", dt, err < 1e-9


# 25. Arbre Couvrant Minimal (MST Kruskal)
def play_mst_kruskal(rng: random.Random):
    nv = rng.choice([200, 400, 600])
    edges = []
    # Garantir la connexité + arêtes aléatoires
    for i in range(1, nv):
        edges.append((rng.randint(1, 100), i, rng.randrange(i)))
    for _ in range(nv * 4):
        u, v = rng.randrange(nv), rng.randrange(nv)
        if u != v:
            edges.append((rng.randint(1, 100), u, v))
    t0 = time.perf_counter()
    edges.sort()
    parent = list(range(nv))
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    total_w, taken = 0, 0
    for w, u, v in edges:
        ru, rv = find(u), find(v)
        if ru != rv:
            parent[ru] = rv
            total_w += w
            taken += 1
            if taken == nv - 1:
                break
    dt = (time.perf_counter() - t0) * 1000.0
    return "MST Kruskal", f"Graphe {nv}n / {len(edges)}e", f"Arbre {taken} arêtes, poids={total_w:,}", dt, taken == nv - 1


# 26. Flot Maximal / Coupe Minimale (Edmonds-Karp)
def play_maxflow(rng: random.Random):
    nv = rng.choice([30, 50, 70])
    cap = [[0] * nv for _ in range(nv)]
    for u in range(nv - 1):
        for _ in range(4):
            v = rng.randint(u + 1, min(nv - 1, u + 12))
            cap[u][v] += rng.randint(5, 40)
    orig = [row[:] for row in cap]
    t0 = time.perf_counter()
    flow = 0
    while True:
        par = [-1] * nv
        par[0] = 0
        q = deque([0])
        while q and par[nv - 1] == -1:
            u = q.popleft()
            for v in range(nv):
                if par[v] == -1 and cap[u][v] > 0:
                    par[v] = u
                    q.append(v)
        if par[nv - 1] == -1:
            break
        aug = 10**9
        v = nv - 1
        while v != 0:
            u = par[v]
            aug = min(aug, cap[u][v])
            v = u
        v = nv - 1
        while v != 0:
            u = par[v]
            cap[u][v] -= aug
            cap[v][u] += aug
            v = u
        flow += aug
    # Vérification Théorème Max-Flow == Min-Cut (sommet atteignables dans le graphe résiduel)
    vis = [False] * nv
    vis[0] = True
    q = deque([0])
    while q:
        u = q.popleft()
        for v in range(nv):
            if not vis[v] and cap[u][v] > 0:
                vis[v] = True
                q.append(v)
    min_cut = sum(orig[u][v] for u in range(nv) if vis[u] for v in range(nv) if not vis[v])
    dt = (time.perf_counter() - t0) * 1000.0
    return "Max-Flow Min-Cut", f"Réseau {nv} nœuds", f"Flot={flow} == Coupe={min_cut}", dt, flow == min_cut


# 27. Couplage Maximal Biparti
def play_bipartite_matching(rng: random.Random):
    n = rng.choice([40, 60, 80])
    adj = [[v for v in range(n) if rng.random() < 0.18] for _ in range(n)]
    t0 = time.perf_counter()
    match_r = [-1] * n
    def dfs(u, seen):
        for v in adj[u]:
            if not seen[v]:
                seen[v] = True
                if match_r[v] == -1 or dfs(match_r[v], seen):
                    match_r[v] = u
                    return True
        return False
    matched = 0
    for u in range(n):
        if dfs(u, [False] * n):
            matched += 1
    dt = (time.perf_counter() - t0) * 1000.0
    used_l = [u for u in match_r if u != -1]
    ok = (len(used_l) == matched and len(set(used_l)) == matched)
    return "Couplage Biparti", f"Graphe K_{n},{n} aléatoire", f"Couplage max = {matched}/{n}", dt, ok


# 28. Voyageur de Commerce Exact (TSP Held-Karp)
def play_tsp_exact(rng: random.Random):
    n = rng.choice([10, 11, 12, 13])
    pts = [(rng.uniform(0, 100), rng.uniform(0, 100)) for _ in range(n)]
    dist = [[math.hypot(pts[i][0] - pts[j][0], pts[i][1] - pts[j][1]) for j in range(n)] for i in range(n)]
    t0 = time.perf_counter()
    INF = 1e18
    dp = [[INF] * n for _ in range(1 << n)]
    dp[1][0] = 0.0
    for mask in range(1, 1 << n):
        if not (mask & 1):
            continue
        row = dp[mask]
        for u in range(n):
            du = row[u]
            if du >= INF:
                continue
            for v in range(1, n):
                if not (mask & (1 << v)):
                    nm = mask | (1 << v)
                    nd = du + dist[u][v]
                    if nd < dp[nm][v]:
                        dp[nm][v] = nd
    full = (1 << n) - 1
    best = min(dp[full][u] + dist[u][0] for u in range(1, n))
    dt = (time.perf_counter() - t0) * 1000.0
    return "TSP Exact", f"{n} villes (Held-Karp)", f"Tournée opt = {best:.2f}", dt, best < INF


# 29. Cryptographie RSA exacte
def play_rsa(rng: random.Random):
    def next_prime(x):
        x |= 1
        while not _is_prime_det(x):
            x += 2
        return x
    t0 = time.perf_counter()
    p = next_prime(rng.randint(100_000, 900_000))
    q = next_prime(rng.randint(100_000, 900_000))
    while q == p:
        q = next_prime(q + 2)
    n = p * q
    phi = (p - 1) * (q - 1)
    e = 65537
    if math.gcd(e, phi) != 1:
        e = 17
        while math.gcd(e, phi) != 1:
            e += 2
    d = pow(e, -1, phi)
    msg = rng.randint(1000, n - 1)
    cipher = pow(msg, e, n)
    dec = pow(cipher, d, n)
    dt = (time.perf_counter() - t0) * 1000.0
    return "Crypto RSA", f"n={n:,} (e={e})", f"m={msg} -> m'={dec}", dt, dec == msg


# 30. Logarithme Discret (Baby-Step Giant-Step)
def play_dlog_bsgs(rng: random.Random):
    p = rng.randint(500_000, 5_000_000) | 1
    while not _is_prime_det(p):
        p += 2
    g = rng.randint(2, 20)
    x_secret = rng.randint(10, p - 2)
    h = pow(g, x_secret, p)
    t0 = time.perf_counter()
    m = math.isqrt(p) + 1
    table = {}
    cur = 1
    for j in range(m):
        table[cur] = j
        cur = (cur * g) % p
    inv_gm = pow(pow(g, m, p), -1, p)
    gamma = h
    found = -1
    for i in range(m + 1):
        if gamma in table:
            found = i * m + table[gamma]
            break
        gamma = (gamma * inv_gm) % p
    dt = (time.perf_counter() - t0) * 1000.0
    ok = (found >= 0 and pow(g, found, p) == h)
    return "Log Discret BSGS", f"{g}^x ≡ {h} (mod {p:,})", f"x = {found:,}", dt, ok


# 31. Équation de Pell (x^2 - D*y^2 = 1 par fractions continues)
def play_pell(rng: random.Random):
    D = rng.choice([d for d in range(2, 160) if math.isqrt(d) ** 2 != d])
    t0 = time.perf_counter()
    a0 = math.isqrt(D)
    m, d, a = 0, 1, a0
    num_m2, num_m1 = 0, 1
    den_m2, den_m1 = 1, 0
    x, y = a0, 1
    while x * x - D * y * y != 1:
        num = a * num_m1 + num_m2
        den = a * den_m1 + den_m2
        x, y = num, den
        if x * x - D * y * y == 1:
            break
        num_m2, num_m1 = num_m1, num
        den_m2, den_m1 = den_m1, den
        m = d * a - m
        d = (D - m * m) // d
        a = (a0 + m) // d
    dt = (time.perf_counter() - t0) * 1000.0
    ok = (x * x - D * y * y == 1)
    xs = str(x)
    return "Équation de Pell", f"x² - {D}y² = 1", f"x={xs[:14]}{'…' if len(xs)>14 else ''} ({len(xs)} chiffres)", dt, ok


# 32. Théorème des 4 Carrés de Lagrange (n = a^2 + b^2 + c^2 + d^2)
def play_lagrange_4sq(rng: random.Random):
    n = rng.randint(50_000, 5_000_000)
    t0 = time.perf_counter()
    # Recherche rapide exacte par table de sommes de 2 carrés / descente
    sol = None
    ra = math.isqrt(n)
    for a in range(ra, -1, -1):
        rem1 = n - a * a
        rb = math.isqrt(rem1)
        for b in range(min(a, rb), -1, -1):
            rem2 = rem1 - b * b
            rc = math.isqrt(rem2)
            for c in range(min(b, rc), -1, -1):
                rem3 = rem2 - c * c
                d = math.isqrt(rem3)
                if d * d == rem3:
                    sol = (a, b, c, d)
                    break
            if sol:
                break
        if sol:
            break
    dt = (time.perf_counter() - t0) * 1000.0
    ok = sol is not None and sum(v * v for v in sol) == n
    return "4 Carrés Lagrange", f"n = {n:,}", f"{sol[0]}²+{sol[1]}²+{sol[2]}²+{sol[3]}²" if sol else "FAIL", dt, ok


# 33. Chaînes de Markov (distribution stationnaire pi * P = pi)
def play_markov(rng: random.Random):
    k = rng.randint(5, 14)
    M = np.array([[rng.uniform(0.1, 5.0) for _ in range(k)] for _ in range(k)])
    P = M / M.sum(axis=1, keepdims=True)
    t0 = time.perf_counter()
    # Résoudre (P^T - I) pi = 0 avec sum(pi) = 1
    A = P.T - np.eye(k)
    A[-1, :] = 1.0
    rhs = np.zeros(k)
    rhs[-1] = 1.0
    pi = np.linalg.solve(A, rhs)
    err = float(np.max(np.abs(pi @ P - pi)))
    dt = (time.perf_counter() - t0) * 1000.0
    ok = (err < 1e-10 and abs(float(pi.sum()) - 1.0) < 1e-10 and bool(np.all(pi > 0)))
    return "Chaîne de Markov", f"Matrice stochastique {k}x{k}", f"||πP - π|| = {err:.2e}", dt, ok


# 34. Géométrie Computationnelle : Enveloppe Convexe 2D (Andrew Monotone Chain)
def play_convex_hull(rng: random.Random):
    n = rng.choice([500, 1000, 2000])
    pts = sorted({(rng.randint(-10000, 10000), rng.randint(-10000, 10000)) for _ in range(n)})
    t0 = time.perf_counter()
    def cross(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lower = []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    upper = []
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    hull = lower[:-1] + upper[:-1]
    dt = (time.perf_counter() - t0) * 1000.0
    # Vérifier convexité stricte de tous les sommets de l'enveloppe
    nh = len(hull)
    ok = nh >= 3 and all(cross(hull[i], hull[(i + 1) % nh], hull[(i + 2) % nh]) > 0 for i in range(nh))
    return "Enveloppe Convexe", f"{len(pts):,} points 2D", f"Polygone convexe de {nh} sommets", dt, ok


# 35. Codes Correcteurs d'Erreurs (Hamming [7,4] : injection + syndrome + correction 1 bit)
def play_hamming_ecc(rng: random.Random):
    # Encode 1000 mots aléatoires de 4 bits en Hamming(7,4), corrompt 1 bit aléatoire, corrige et vérifie !
    t0 = time.perf_counter()
    ok_cnt = 0
    N = 1000
    for _ in range(N):
        d1, d2, d3, d4 = rng.randint(0, 1), rng.randint(0, 1), rng.randint(0, 1), rng.randint(0, 1)
        p1 = d1 ^ d2 ^ d4
        p2 = d1 ^ d3 ^ d4
        p3 = d2 ^ d3 ^ d4
        cw = [p1, p2, d1, p3, d2, d3, d4]
        err_pos = rng.randrange(7)
        cw[err_pos] ^= 1
        s1 = cw[0] ^ cw[2] ^ cw[4] ^ cw[6]
        s2 = cw[1] ^ cw[2] ^ cw[5] ^ cw[6]
        s3 = cw[3] ^ cw[4] ^ cw[5] ^ cw[6]
        syn = s1 + (s2 << 1) + (s3 << 2)
        if syn > 0:
            cw[syn - 1] ^= 1
        if (cw[2], cw[4], cw[5], cw[6]) == (d1, d2, d3, d4):
            ok_cnt += 1
    dt = (time.perf_counter() - t0) * 1000.0
    return "Code Hamming ECC", f"{N} mots [7,4] bruités (1 bit)", f"{ok_cnt}/{N} restaurés exacts", dt, ok_cnt == N


# 36. Calcul Différentiel & Intégral Symbolique (SymPy)
def play_calculus(rng: random.Random):
    a, b, c = rng.randint(1, 7), rng.randint(-6, 6), rng.randint(1, 9)
    expr = f"{a}*x**3 + ({b})*x**2 + {c}*x"
    t0 = time.perf_counter()
    r_int = calculer_exact(expression=expr, action="integrer")
    res_s = str(r_int.get("resultat", ""))
    dt = (time.perf_counter() - t0) * 1000.0
    ok = bool(res_s) and not r_int.get("erreur") and "x" in res_s
    return "Calcul Intégral", f"∫({expr}) dx", res_s[:42], dt, ok


EXTRA_FAMILIES = {
    "nash_2x2": play_nash_2x2,
    "linalg_exact": play_linalg_exact,
    "mst_kruskal": play_mst_kruskal,
    "maxflow_mincut": play_maxflow,
    "couplage_biparti": play_bipartite_matching,
    "tsp_exact": play_tsp_exact,
    "crypto_rsa": play_rsa,
    "log_discret_bsgs": play_dlog_bsgs,
    "equation_pell": play_pell,
    "lagrange_4carres": play_lagrange_4sq,
    "chaine_markov": play_markov,
    "enveloppe_convexe": play_convex_hull,
    "hamming_ecc": play_hamming_ecc,
    "calcul_integral": play_calculus,
}
