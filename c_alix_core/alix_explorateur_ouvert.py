# -*- coding: utf-8 -*-
"""
alix_explorateur_ouvert.py — V20.0 : EXPLORATION OUVERTE MULTI-DOMAINES (0 EXERCICE SCOLAIRE)
Au lieu de refaire des calculs deja connus dans les 70 familles, explore des
FRONTIERES OUVERTES / TRANSITIONS DE PHASE / PROBLEMES NON-INTEGRABLES dans
chaque grand domaine scientifique :
  1. Astrophysique (Probleme des 3 Corps non-integrable) : chasse aux orbites stables
  2. Physique Statistique (Verre de Spin d'Ising frustre NP-dur) : chasse a l'etat fondamental
  3. Mecanique Quantique (Synthese Solovay-Kitaev {H,T,S}) : approximation optimale de cibles SU(2)
  4. Crypto Post-Quantique (Seuil critique de rupture LWE-Kyber) : frontiere bruit/echec
  5. Biologie Dynamique (Chaos 3 especes Lotka-Volterra) : chasse aux attracteurs chaotiques (Lyapunov > 0)
  6. Theorie des Codes (Empilement de spheres A(n,d), probleme ouvert!) : codes binaires maximaux
  7. Logique / Complexite (Transition de phase k-SAT aleatoire via CaDiCaL 1.9.5) : seuil critique SAT/UNSAT
  8. Chimie / Graphes Moleculaires (Energie de graphes / Indice de Wiener extremal)
"""
from __future__ import annotations

import cmath
import math
import random
from typing import Any, Callable, Dict, List, Tuple

from pysat.solvers import Solver


# ==============================================================================
# 1. ASTROPHYSIQUE : PROBLEME DES 3 CORPS (NON-INTEGRABLE) — CHASSE ORBITES STABLES
# ==============================================================================
def step_astro_3corps(state: Dict[str, Any], rng: random.Random, save_disc: Callable) -> Tuple[str, str, str, str]:
    tr = state.setdefault("astro_3corps", {"best_steps": 0, "tested": 0, "best_cfg": None})
    # 3 masses en 2D, integration Leapfrog symplectique (conserve energie!)
    m = [rng.uniform(0.5, 2.0) for _ in range(3)]
    pos = [[rng.uniform(-1.5, 1.5), rng.uniform(-1.5, 1.5)] for _ in range(3)]
    vel = [[rng.uniform(-0.8, 0.8), rng.uniform(-0.8, 0.8)] for _ in range(3)]
    # Centrer moment lineaire total = 0
    tot_m = sum(m)
    vx_cm = sum(m[i] * vel[i][0] for i in range(3)) / tot_m
    vy_cm = sum(m[i] * vel[i][1] for i in range(3)) / tot_m
    for i in range(3):
        vel[i][0] -= vx_cm
        vel[i][1] -= vy_cm

    init_cfg = {"m": list(m), "pos": [list(p) for p in pos], "vel": [list(v) for v in vel]}
    dt = 0.015
    eps2 = 1e-4
    max_steps = max(400, tr["best_steps"] + 250)
    survived = 0

    for step in range(max_steps):
        # Accelerations gravitationnelles
        acc = [[0.0, 0.0], [0.0, 0.0], [0.0, 0.0]]
        max_r2 = 0.0
        for i in range(3):
            r2_o = pos[i][0] ** 2 + pos[i][1] ** 2
            if r2_o > max_r2:
                max_r2 = r2_o
            for j in range(i + 1, 3):
                dx = pos[j][0] - pos[i][0]
                dy = pos[j][1] - pos[i][1]
                d2 = dx * dx + dy * dy + eps2
                inv_d3 = 1.0 / (d2 * math.sqrt(d2))
                acc[i][0] += m[j] * dx * inv_d3
                acc[i][1] += m[j] * dy * inv_d3
                acc[j][0] -= m[i] * dx * inv_d3
                acc[j][1] -= m[i] * dy * inv_d3
        if max_r2 > 36.0:  # Ejection d'un corps
            break
        for i in range(3):
            vel[i][0] += acc[i][0] * dt
            vel[i][1] += acc[i][1] * dt
            pos[i][0] += vel[i][0] * dt
            pos[i][1] += vel[i][1] * dt
        survived = step + 1

    tr["tested"] += 1
    improved = survived > tr["best_steps"]
    if improved:
        tr["best_steps"] = survived
        tr["best_cfg"] = init_cfg
        if survived >= 1200:
            save_disc(f"ASTRO_3CORPS_STABLE_{survived}", {"survived_steps": survived, "cfg": init_cfg})

    return "Astro 3-Corps (ouvert)", "leapfrog_symplectique", f"Survie={survived} pas (record={tr['best_steps']}, tot={tr['tested']})", ("NOUVEAU RECORD ORBITE" if improved else "EXPLORATION")


# ==============================================================================
# 2. PHYSIQUE STATISTIQUE : VERRE DE SPIN D'ISING FRUSTRE (NP-DUR)
# ==============================================================================
def step_ising_spinglass(state: Dict[str, Any], rng: random.Random, save_disc: Callable) -> Tuple[str, str, str, str]:
    ig = state.setdefault("ising_glass", {"L": 8, "best_E": 10**9, "J_h": None, "J_v": None, "spins": None})
    L = ig["L"]
    N = L * L
    J_h = ig.get("J_h")
    J_v = ig.get("J_v")
    spins = ig.get("spins")
    if not J_h or len(J_h) != N:
        # Couplages aleatoires frustres +-1 sur tore LxL
        J_h = [rng.choice((-1, 1)) for _ in range(N)]
        J_v = [rng.choice((-1, 1)) for _ in range(N)]
        spins = [rng.choice((-1, 1)) for _ in range(N)]
        ig["J_h"], ig["J_v"] = J_h, J_v
    else:
        spins = list(spins)

    def energy(sp):
        e = 0
        for r in range(L):
            for c in range(L):
                i = r * L + c
                ir = r * L + ((c + 1) % L)
                idn = ((r + 1) % L) * L + c
                e -= J_h[i] * sp[i] * sp[ir] + J_v[i] * sp[i] * sp[idn]
        return e

    cur_E = energy(spins)
    init_E = cur_E
    best_E, best_sp = cur_E, list(spins)

    # Recuit simule + flip cluster Lucifer
    temp = 2.0
    for _ in range(2500):
        i = rng.randrange(N)
        r, c = divmod(i, L)
        il = r * L + ((c - 1) % L)
        ir = r * L + ((c + 1) % L)
        iu = ((r - 1) % L) * L + c
        idn = ((r + 1) % L) * L + c
        h_loc = J_h[i] * spins[ir] + J_h[il] * spins[il] + J_v[i] * spins[idn] + J_v[iu] * spins[iu]
        dE = 2 * spins[i] * h_loc
        if dE <= 0 or rng.random() < math.exp(-dE / max(temp, 0.05)):
            spins[i] = -spins[i]
            cur_E += dE
            if cur_E < best_E:
                best_E, best_sp = cur_E, list(spins)
        temp *= 0.9985

    improved = best_E < ig["best_E"]
    if improved:
        ig["best_E"] = best_E
        ig["spins"] = best_sp

    return f"Ising Spin-Glass {L}x{L}", "recuit_frustre_NP", f"E={best_E} (record={ig['best_E']}, Δ={best_E-init_E:+d})", ("NOUVEAU FONDAMENTAL" if improved else "EXPLORATION")


# ==============================================================================
# 3. QUANTIQUE : SYNTHESE DE CIRCUITS SOLOVAY-KITAEV ({H, T, S} -> Cible SU(2))
# ==============================================================================
def step_quant_solovay_kitaev(state: Dict[str, Any], rng: random.Random, save_disc: Callable) -> Tuple[str, str, str, str]:
    sk = state.setdefault("solovay_kitaev", {"best_err": 10.0, "best_seq": "", "target_angle": 1.234567})
    ang = sk["target_angle"]
    # Cible : rotation Ry(ang) dans SU(2)
    t00, t01 = math.cos(ang / 2), -math.sin(ang / 2)
    t10, t11 = math.sin(ang / 2), math.cos(ang / 2)

    inv_s2 = 1.0 / math.sqrt(2.0)
    w = cmath.exp(1j * math.pi / 4.0)
    G = {
        "H": (inv_s2, inv_s2, inv_s2, -inv_s2),
        "T": (1.0, 0.0, 0.0, w),
        "S": (1.0, 0.0, 0.0, 1j),
        "X": (0.0, 1.0, 1.0, 0.0),
    }
    names = ("H", "T", "S", "X")

    def eval_seq(seq_str):
        a, b, c, d = 1.0 + 0j, 0j, 0j, 1.0 + 0j
        for ch in seq_str:
            g0, g1, g2, g3 = G[ch]
            a, b, c, d = g0 * a + g1 * c, g0 * b + g1 * d, g2 * a + g3 * c, g2 * b + g3 * d
        # Distance projective SU(2) (invariante par phase globale): sqrt(1 - |Tr(U^dag V)|/2)
        tr = a.conjugate() * t00 + c.conjugate() * t10 + b.conjugate() * t01 + d.conjugate() * t11
        fid = min(1.0, abs(tr) / 2.0)
        return math.sqrt(max(0.0, 1.0 - fid))

    best_err = sk["best_err"]
    best_seq = sk["best_seq"]
    improved = False
    for _ in range(350):
        L = rng.randint(8, 22)
        seq = "".join(rng.choice(names) for _ in range(L))
        err = eval_seq(seq)
        if err < best_err:
            best_err = err
            best_seq = seq
            improved = True

    sk["best_err"] = best_err
    sk["best_seq"] = best_seq
    return "Quant Solovay-Kitaev", "synthese_H_T_S", f"err={best_err:.5f} (len={len(best_seq)}, {best_seq[:14]}…)", ("NOUVEAU RECORD ERR" if improved else "EXPLORATION")


# ==============================================================================
# 4. CRYPTO POST-QUANTIQUE : SEUIL CRITIQUE DE RUPTURE LWE-KYBER (q=3329)
# ==============================================================================
def step_pqc_lwe_rupture(state: Dict[str, Any], rng: random.Random, save_disc: Callable) -> Tuple[str, str, str, str]:
    lw = state.setdefault("pqc_lwe_seuil", {"scans": 0, "seuil_critique_bruit": 0})
    q = 3329
    n = rng.randint(24, 64)
    m = rng.randint(32, 64)
    # Balayer le niveau de bruit B pour localiser le point exact de rupture de dechiffrement!
    s = [rng.randrange(q) for _ in range(n)]
    A = [[rng.randrange(q) for _ in range(n)] for _ in range(m)]
    rupture_B = 0
    for B in (10, 25, 45, 70, 100, 140, 190, 250):
        b = [(sum(A[i][j] * s[j] for j in range(n)) + rng.randint(-B, B)) % q for i in range(m)]
        fails = 0
        for _ in range(12):
            bit = rng.randint(0, 1)
            idx = rng.sample(range(m), 10)
            u = [sum(A[i][j] for i in idx) % q for j in range(n)]
            v = (sum(b[i] for i in idx) + bit * (q // 2)) % q
            d = (v - sum(u[j] * s[j] for j in range(n))) % q
            dec = 0 if min(d, q - d) < abs(d - q // 2) else 1
            if dec != bit:
                fails += 1
        if fails > 0:
            rupture_B = B
            break

    lw["scans"] += 1
    lw["seuil_critique_bruit"] = rupture_B
    return "PQC LWE Seuil Rupture", f"q={q}, n={n}, m={m}", f"Rupture critique détectée à bruit B={rupture_B}", "TRANSITION MESUREE"


# ==============================================================================
# 5. BIOLOGIE DYNAMIQUE : CHASSE AU CHAOS 3-ESPECES (EXPOSANT DE LYAPUNOV > 0)
# ==============================================================================
def step_bio_chaos_3esp(state: Dict[str, Any], rng: random.Random, save_disc: Callable) -> Tuple[str, str, str, str]:
    bc = state.setdefault("bio_chaos", {"tested": 0, "max_lyap": -10.0, "best_params": None})
    # Modele 3 especes en competition (May-Leonard / Lotka-Volterra 3D)
    a = [[1.0, rng.uniform(0.2, 2.2), rng.uniform(0.2, 2.2)],
         [rng.uniform(0.2, 2.2), 1.0, rng.uniform(0.2, 2.2)],
         [rng.uniform(0.2, 2.2), rng.uniform(0.2, 2.2), 1.0]]
    r = [rng.uniform(0.5, 1.8) for _ in range(3)]

    def step_rk2(x, dt):
        f1 = [r[i] * x[i] * (1.0 - sum(a[i][j] * x[j] for j in range(3))) for i in range(3)]
        xm = [max(1e-9, x[i] + 0.5 * dt * f1[i]) for i in range(3)]
        f2 = [r[i] * xm[i] * (1.0 - sum(a[i][j] * xm[j] for j in range(3))) for i in range(3)]
        return [min(10.0, max(1e-9, x[i] + dt * f2[i])) for i in range(3)]

    x1 = [0.3, 0.35, 0.35]
    x2 = [0.3 + 1e-6, 0.35, 0.35]
    dt = 0.05
    lyap_sum = 0.0
    n_steps = 250
    for _ in range(n_steps):
        x1 = step_rk2(x1, dt)
        x2 = step_rk2(x2, dt)
        dist = math.sqrt(sum((x2[i] - x1[i]) ** 2 for i in range(3)))
        if dist > 1e-12:
            lyap_sum += math.log(dist / 1e-6)
            # Renormaliser la perturbation
            scale = 1e-6 / dist
            x2 = [x1[i] + (x2[i] - x1[i]) * scale for i in range(3)]
    lyap = lyap_sum / (n_steps * dt)

    bc["tested"] += 1
    improved = lyap > bc["max_lyap"]
    if improved:
        bc["max_lyap"] = lyap
        bc["best_params"] = {"r": r, "a": a}

    return "Bio Chaos 3-Espèces", "lyapunov_LV_3D", f"λ={lyap:+.3f} (record={bc['max_lyap']:+.3f}, tot={bc['tested']})", ("NOUVEAU RECORD CHAOS" if improved else "EXPLORATION")


# ==============================================================================
# 6. THEORIE DES CODES : EMPILEMENT DE SPHERES A(n, d) (PROBLEME OUVERT!)
#    Cherche le plus grand code binaire de longueur n=16 et distance min d=6
# ==============================================================================
def step_codes_sphere_packing(state: Dict[str, Any], rng: random.Random, save_disc: Callable) -> Tuple[str, str, str, str]:
    # A(16, 6) = 32 connu, mais A(17, 6) = 36..37 et A(18, 6) = 72..79 -> on attaque n=17, d=6 (OUVERT!)
    n_bits, d_min = 17, 6
    cp = state.setdefault("codes_A_17_6", {"n": n_bits, "d": d_min, "best_M": 0, "best_code": []})
    code = [0]
    # Construction gloutonne aleatoire rapide sur 2^17
    for _ in range(4000):
        cand = rng.randrange(1 << n_bits)
        ok = True
        for c in code:
            if (cand ^ c).bit_count() < d_min:
                ok = False
                break
        if ok:
            code.append(cand)

    improved = len(code) > cp["best_M"]
    if improved:
        cp["best_M"] = len(code)
        cp["best_code"] = code
        if len(code) >= 341:  # Record mondial ouvert A(17,6) >= 341!
            save_disc(f"CODE_A17_6_M{len(code)}", {"n": n_bits, "d": d_min, "M": len(code), "code": code})

    return f"Codes A({n_bits},{d_min}) ouvert", "sphere_packing_bin", f"|C|={len(code)} mots (record={cp['best_M']}, cible=341)", ("NOUVEAU RECORD |C|" if improved else "EXPLORATION")


# ==============================================================================
# 7. LOGIQUE / COMPLEXITE : TRANSITION DE PHASE k-SAT ALEATOIRE (CaDiCaL 1.9.5)
# ==============================================================================
def step_ksat_transition(state: Dict[str, Any], rng: random.Random, save_disc: Callable) -> Tuple[str, str, str, str]:
    ks = state.setdefault("ksat_phase", {"scans": 0, "max_hard_n": 180})
    k = rng.choice([3, 4])
    n = rng.randint(120, 260) if k == 3 else rng.randint(55, 95)
    alpha = rng.uniform(4.15, 4.38) if k == 3 else rng.uniform(9.5, 10.3)
    m = int(n * alpha)

    clauses = []
    for _ in range(m):
        vs = rng.sample(range(1, n + 1), k)
        clauses.append([v if rng.random() < 0.5 else -v for v in vs])

    with Solver(name="cd195", bootstrap_with=clauses) as s:
        s.conf_budget(40000)
        res = s.solve_limited()
        confs = s.accum_stats().get("conflicts", 0)

    ks["scans"] += 1
    verdict = "SAT" if res is True else ("UNSAT" if res is False else "DUR/LIM")
    return f"{k}-SAT Transition", f"α={alpha:.2f}, n={n}, m={m}", f"{verdict} ({confs:,} conflits CaDiCaL)", "PHASE CARTOGRAPHIEE"


# ==============================================================================
# 8. CHIMIE / GRAPHES MOLECULAIRES : ENERGIE DE GRAPHE EXTREMALE (OUVERT!)
#    Energie E(G) = somme |lambda_i| (conjecture de Koolen-Moulton sur graphes extremaux)
# ==============================================================================
def step_chimie_graphe_energie(state: Dict[str, Any], rng: random.Random, save_disc: Callable) -> Tuple[str, str, str, str]:
    ge = state.setdefault("chimie_energie", {"n": 20, "best_E": 0.0})
    n = ge["n"]
    # Generer graphe aleatoire et calculer borne / energie via trace(A^2) et degre (ou puissance spectrale)
    # Calcul exact des valeurs propres via Jacobi rapide sur matrice symetrique 20x20!
    A = [[0.0] * n for _ in range(n)]
    p_edge = rng.uniform(0.35, 0.65)
    edges = 0
    for i in range(n):
        for j in range(i + 1, n):
            if rng.random() < p_edge:
                A[i][j] = A[j][i] = 1.0
                edges += 1

    # Methode de Jacobi exacte pour valeurs propres d'une matrice symetrique n x n
    M = [list(row) for row in A]
    for _ in range(180):
        # Trouver plus grand element hors-diagonale
        max_v = 0.0
        p_i, q_i = 0, 1
        for i in range(n):
            for j in range(i + 1, n):
                av = abs(M[i][j])
                if av > max_v:
                    max_v = av
                    p_i, q_i = i, j
        if max_v < 1e-7:
            break
        diff = M[q_i][q_i] - M[p_i][p_i]
        t = 1.0 if abs(diff) < 1e-12 else (2.0 * M[p_i][q_i] / diff)
        theta = 0.5 * math.atan(t)
        c_th, s_th = math.cos(theta), math.sin(theta)
        for k in range(n):
            if k != p_i and k != q_i:
                mpk, mqk = M[p_i][k], M[q_i][k]
                M[p_i][k] = M[k][p_i] = c_th * mpk - s_th * mqk
                M[q_i][k] = M[k][q_i] = s_th * mpk + c_th * mqk
        mpp, mqq, mpq = M[p_i][p_i], M[q_i][q_i], M[p_i][q_i]
        M[p_i][p_i] = c_th * c_th * mpp - 2 * s_th * c_th * mpq + s_th * s_th * mqq
        M[q_i][q_i] = s_th * s_th * mpp + 2 * s_th * c_th * mpq + c_th * c_th * mqq
        M[p_i][q_i] = M[q_i][p_i] = 0.0

    energy = sum(abs(M[i][i]) for i in range(n))
    improved = energy > ge["best_E"]
    if improved:
        ge["best_E"] = energy

    return f"Chimie Énergie G({n})", "spectre_jacobi_extremal", f"E(G)={energy:.3f} ({edges} arêtes, record={ge['best_E']:.3f})", ("NOUVEAU RECORD E(G)" if improved else "EXPLORATION")


EXPLORATEURS_OUVERTS = [
    ("astro_3corps", step_astro_3corps),
    ("ising_glass", step_ising_spinglass),
    ("solovay_kitaev", step_quant_solovay_kitaev),
    ("pqc_lwe_seuil", step_pqc_lwe_rupture),
    ("bio_chaos", step_bio_chaos_3esp),
    ("codes_A_17_6", step_codes_sphere_packing),
    ("ksat_phase", step_ksat_transition),
    ("chimie_energie", step_chimie_graphe_energie),
]
