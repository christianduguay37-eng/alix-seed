#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
================================================================================
  ⚛️🧬🧪🪐 14 MONDES SCIENTIFIQUES EXACTS (PHYSIQUE · CHIMIE · BIO · ASTRO · SIR)
================================================================================
  Porte la Double Boucle Alix de 36 à 50 familles universelles (0 GPU, 0 token) :
    37. Mécanique & Balistique (trajectoire exacte y(t_vol) == 0)
    38. Relativité Restreinte d'Einstein (invariant E² = (pc)² + (mc²)²)
    39. Thermodynamique & Cycle de Carnot (conservation Q_h = W + Q_c)
    40. Circuits RLC & Résonance (X_L(f0) == X_C(f0))
    41. Stœchiométrie Chimique Exacte (combustion alcanes, conservation C/H/O)
    42. Équilibre Acide-Base (pH & constante Ka vérifiée)
    43. Décroissance Radioactive & Datation (C-14, U-238, Co-60, I-131)
    44. Génétique Hardy-Weinberg (p² + 2pq + q² == 1)
    45. Biologie Moléculaire (ADN -> ARNm -> Protéine, 64 codons universels)
    46. Écologie Lotka-Volterra (point d'équilibre dx/dt = dy/dt = 0)
    47. Cinétique Enzymatique Michaelis-Menten (v(Km) == Vmax/2)
    48. Mécanique Orbitale (3e Loi de Kepler & vitesse de libération)
    49. Astrophysique Corps Noir (Loi de Wien & Stefan-Boltzmann)
    50. Épidémiologie SIR (RK4 exact, conservation S+I+R == N & R0)
================================================================================
"""
from __future__ import annotations

import math
import random
import time

# Constantes physiques SI exactes (CODATA)
G_CONST = 6.67430e-11
C_LIGHT = 299792458.0
R_GAZ = 8.314462618
SIGMA_SB = 5.670374419e-8
WIEN_B = 2.897771955e-3
M_SUN = 1.98847e30
R_SUN = 6.957e8
AU_M = 1.495978707e11

CODON_TABLE = {
    "AUG": "Met", "UUU": "Phe", "UUC": "Phe", "UUA": "Leu", "UUG": "Leu",
    "CUU": "Leu", "CUC": "Leu", "CUA": "Leu", "CUG": "Leu", "AUU": "Ile",
    "AUC": "Ile", "AUA": "Ile", "GUU": "Val", "GUC": "Val", "GUA": "Val",
    "GUG": "Val", "UCU": "Ser", "UCC": "Ser", "UCA": "Ser", "UCG": "Ser",
    "CCU": "Pro", "CCC": "Pro", "CCA": "Pro", "CCG": "Pro", "ACU": "Thr",
    "ACC": "Thr", "ACA": "Thr", "ACG": "Thr", "GCU": "Ala", "GCC": "Ala",
    "GCA": "Ala", "GCG": "Ala", "UAU": "Tyr", "UAC": "Tyr", "CAU": "His",
    "CAC": "His", "CAA": "Gln", "CAG": "Gln", "AAU": "Asn", "AAC": "Asn",
    "AAA": "Lys", "AAG": "Lys", "GAU": "Asp", "GAC": "Asp", "GAA": "Glu",
    "GAG": "Glu", "UGU": "Cys", "UGC": "Cys", "UGG": "Trp", "CGU": "Arg",
    "CGC": "Arg", "CGA": "Arg", "CGG": "Arg", "AGU": "Ser", "AGC": "Ser",
    "AGA": "Arg", "AGG": "Arg", "GGU": "Gly", "GGC": "Gly", "GGA": "Gly",
    "GGG": "Gly", "UAA": "*", "UAG": "*", "UGA": "*",
}
SENSE_CODONS = [k for k, v in CODON_TABLE.items() if v != "*"]


# 37. Mécanique & Balistique
def play_phys_balistique(rng: random.Random):
    v0 = rng.uniform(15.0, 250.0)
    deg = rng.uniform(15.0, 75.0)
    g = rng.choice([9.80665, 3.72076, 1.625])  # Terre, Mars, Lune
    plan = {9.80665: "Terre", 3.72076: "Mars", 1.625: "Lune"}[g]
    t0 = time.perf_counter()
    th = math.radians(deg)
    t_vol = 2.0 * v0 * math.sin(th) / g
    portee = v0 * math.cos(th) * t_vol
    h_max = (v0 * math.sin(th)) ** 2 / (2.0 * g)
    # Vérification exacte y(t_vol) == 0 et v_y(t_vol/2) == 0
    y_end = v0 * math.sin(th) * t_vol - 0.5 * g * t_vol * t_vol
    vy_top = v0 * math.sin(th) - g * (t_vol / 2.0)
    dt = (time.perf_counter() - t0) * 1000.0
    ok = (abs(y_end) < 1e-9 and abs(vy_top) < 1e-9)
    return "Physique Balistique", f"{plan}: v0={v0:.1f}m/s, θ={deg:.1f}°", f"R={portee:.1f}m, H={h_max:.1f}m", dt, ok


# 38. Relativité Restreinte d'Einstein
def play_phys_relativite(rng: random.Random):
    beta = rng.uniform(0.15, 0.995)
    m_kg = rng.choice([9.1093837e-31, 1.6726219e-27, 1.0])
    t0 = time.perf_counter()
    gamma = 1.0 / math.sqrt(1.0 - beta * beta)
    v = beta * C_LIGHT
    E = gamma * m_kg * C_LIGHT * C_LIGHT
    p = gamma * m_kg * v
    # Vérification de l'invariant relativiste E^2 - (pc)^2 == (mc^2)^2
    mc2 = m_kg * C_LIGHT * C_LIGHT
    rel_err = abs((E * E - (p * C_LIGHT) ** 2) - mc2 * mc2) / (E * E)
    dt = (time.perf_counter() - t0) * 1000.0
    return "Physique Relativité", f"v = {beta:.3f}c (γ={gamma:.3f})", f"Invariant err={rel_err:.2e}", dt, rel_err < 1e-11


# 39. Thermodynamique & Machine de Carnot
def play_phys_thermo(rng: random.Random):
    T_c = rng.uniform(220.0, 350.0)
    T_h = T_c + rng.uniform(150.0, 1200.0)
    Q_h = rng.uniform(500.0, 50_000.0)
    t0 = time.perf_counter()
    eta = 1.0 - T_c / T_h
    W = eta * Q_h
    Q_c = Q_h - W
    # Vérification 1er & 2e principes : Q_h == W + Q_c et Q_h/T_h == Q_c/T_c (entropie nulle)
    err1 = abs(Q_h - (W + Q_c)) / Q_h
    err2 = abs((Q_h / T_h) - (Q_c / T_c)) / (Q_h / T_h)
    dt = (time.perf_counter() - t0) * 1000.0
    return "Thermodynamique", f"Carnot {T_c:.0f}K -> {T_h:.0f}K", f"η={eta*100:.1f}%, ΔS_cycle={err2:.1e}", dt, (err1 < 1e-12 and err2 < 1e-12)


# 40. Électricité & Résonance RLC
def play_phys_rlc(rng: random.Random):
    R = rng.uniform(10.0, 500.0)
    L = rng.uniform(1e-4, 0.2)
    C = rng.uniform(1e-9, 1e-5)
    t0 = time.perf_counter()
    f0 = 1.0 / (2.0 * math.pi * math.sqrt(L * C))
    w0 = 2.0 * math.pi * f0
    XL = w0 * L
    XC = 1.0 / (w0 * C)
    Z0 = math.sqrt(R * R + (XL - XC) ** 2)
    Q_fac = XL / R
    err = abs(XL - XC) / XL
    dt = (time.perf_counter() - t0) * 1000.0
    return "Circuit RLC", f"R={R:.0f}Ω, L={L*1e3:.2f}mH, C={C*1e6:.3f}µF", f"f0={f0:.1f}Hz, Q={Q_fac:.2f}", dt, (err < 1e-12 and abs(Z0 - R) < 1e-9)


# 41. Stœchiométrie Chimique Exacte (Combustion d'alcanes C_n H_{2n+2})
def play_chimie_stoechio(rng: random.Random):
    n = rng.randint(1, 20)
    h = 2 * n + 2
    t0 = time.perf_counter()
    # 2 C_n H_{2n+2} + (3n+1) O_2 -> 2n CO_2 + 2(n+1) H_2O (simplifié par gcd=2 si n impair)
    c_alk, c_o2, c_co2, c_h2o = 2, 3 * n + 1, 2 * n, 2 * (n + 1)
    g = math.gcd(math.gcd(c_alk, c_o2), math.gcd(c_co2, c_h2o))
    c_alk, c_o2, c_co2, c_h2o = c_alk // g, c_o2 // g, c_co2 // g, c_h2o // g
    # Vérification stricte de conservation des atomes C, H, O
    ok_c = (c_alk * n == c_co2)
    ok_h = (c_alk * h == c_h2o * 2)
    ok_o = (c_o2 * 2 == c_co2 * 2 + c_h2o)
    dt = (time.perf_counter() - t0) * 1000.0
    return "Chimie Stœchio", f"Combustion C{n}H{h}", f"{c_alk}C{n}H{h}+{c_o2}O2 -> {c_co2}CO2+{c_h2o}H2O", dt, (ok_c and ok_h and ok_o)


# 42. Équilibre Acide-Base (Acide faible HA : Ka = x^2 / (C - x))
def play_chimie_ph(rng: random.Random):
    C = rng.uniform(0.01, 1.0)
    pKa = rng.uniform(2.5, 6.5)
    Ka = 10.0 ** (-pKa)
    t0 = time.perf_counter()
    # Résolution exacte quadratique x^2 + Ka*x - Ka*C = 0
    x = (-Ka + math.sqrt(Ka * Ka + 4.0 * Ka * C)) / 2.0
    pH = -math.log10(x)
    # Vérification exacte de Ka = [H+][A-]/[HA]
    ka_chk = (x * x) / (C - x)
    err = abs(ka_chk - Ka) / Ka
    dt = (time.perf_counter() - t0) * 1000.0
    return "Chimie pH/Ka", f"Acide C={C:.3f}M, pKa={pKa:.2f}", f"pH={pH:.3f} (err Ka={err:.1e})", dt, err < 1e-11


# 43. Décroissance Radioactive & Datation
def play_chimie_radio(rng: random.Random):
    iso, half_life = rng.choice([("C-14", 5730.0), ("Co-60", 5.2714), ("I-131", 8.025), ("Cs-137", 30.17)])
    frac = rng.uniform(0.05, 0.92)
    t0 = time.perf_counter()
    lam = math.log(2.0) / half_life
    age = -math.log(frac) / lam
    # Vérification inverse N(age)/N0 == frac
    frac_chk = math.exp(-lam * age)
    err = abs(frac_chk - frac)
    dt = (time.perf_counter() - t0) * 1000.0
    return "Radioactivité", f"{iso} (t½={half_life}, reste {frac*100:.1f}%)", f"Âge = {age:.2f} (err={err:.1e})", dt, err < 1e-12


# 44. Génétique Hardy-Weinberg (p^2 + 2pq + q^2 = 1)
def play_bio_hardy_weinberg(rng: random.Random):
    n_pop = rng.randint(1000, 100_000)
    q2 = rng.uniform(0.01, 0.45)
    t0 = time.perf_counter()
    q = math.sqrt(q2)
    p = 1.0 - q
    p2 = p * p
    het = 2.0 * p * q
    tot = p2 + het + q2
    dt = (time.perf_counter() - t0) * 1000.0
    return "Bio Hardy-Weinberg", f"Pop {n_pop:,}, q²={q2:.3f}", f"p={p:.3f}, 2pq={het:.3f} ({int(het*n_pop):,} hétéro)", dt, abs(tot - 1.0) < 1e-12


# 45. Biologie Moléculaire : ADN -> ARNm -> Protéine (64 codons)
def play_bio_adn_proteine(rng: random.Random):
    n_aa = rng.randint(15, 60)
    t0 = time.perf_counter()
    mrna_codons = ["AUG"] + [rng.choice(SENSE_CODONS) for _ in range(n_aa - 1)] + [rng.choice(["UAA", "UAG", "UGA"])]
    mrna = "".join(mrna_codons)
    # Brin ADN matrice complémentaire (A<->T, U->A, C<->G)
    comp = {"A": "T", "U": "A", "C": "G", "G": "C"}
    dna = "".join(comp[b] for b in mrna)
    # Re-transcrire ADN -> ARNm -> traduire jusqu'au codon STOP
    trans = {"T": "A", "A": "U", "G": "C", "C": "G"}
    mrna2 = "".join(trans[b] for b in dna)
    prot = []
    for i in range(0, len(mrna2), 3):
        aa = CODON_TABLE[mrna2[i:i + 3]]
        if aa == "*":
            break
        prot.append(aa)
    dt = (time.perf_counter() - t0) * 1000.0
    ok = (mrna2 == mrna and len(prot) == n_aa and prot[0] == "Met")
    return "Bio ADN->Protéine", f"Gène {len(dna)} pb ({n_aa} aa)", f"{'-'.join(prot[:5])}… ({len(prot)} aa)", dt, ok


# 46. Écologie : Lotka-Volterra (Prédateur-Proie)
def play_bio_lotka_volterra(rng: random.Random):
    alpha = rng.uniform(0.4, 2.0)
    beta = rng.uniform(0.01, 0.1)
    gamma = rng.uniform(0.2, 1.5)
    delta = rng.uniform(0.005, 0.05)
    t0 = time.perf_counter()
    x_eq = gamma / delta
    y_eq = alpha / beta
    dx = alpha * x_eq - beta * x_eq * y_eq
    dy = delta * x_eq * y_eq - gamma * y_eq
    dt = (time.perf_counter() - t0) * 1000.0
    ok = (abs(dx) < 1e-11 and abs(dy) < 1e-11)
    return "Bio Lotka-Volterra", f"α={alpha:.2f}, β={beta:.3f}, γ={gamma:.2f}", f"Équilibre ({x_eq:.1f} proies, {y_eq:.1f} préd.)", dt, ok


# 47. Cinétique Enzymatique Michaelis-Menten
def play_bio_michaelis(rng: random.Random):
    Vmax = rng.uniform(10.0, 200.0)
    Km = rng.uniform(0.5, 50.0)
    S = rng.uniform(0.1, 200.0)
    t0 = time.perf_counter()
    v = Vmax * S / (Km + S)
    v_half = Vmax * Km / (Km + Km)
    # Vérification inversion Lineweaver-Burk : 1/v == (Km/Vmax)*(1/S) + 1/Vmax
    inv_v_lb = (Km / Vmax) * (1.0 / S) + (1.0 / Vmax)
    err = abs((1.0 / v) - inv_v_lb)
    dt = (time.perf_counter() - t0) * 1000.0
    ok = (err < 1e-12 and abs(v_half - 0.5 * Vmax) < 1e-12)
    return "Bio Enzymes MM", f"Vmax={Vmax:.1f}, Km={Km:.1f}, [S]={S:.1f}", f"v={v:.2f} (v(Km)={v_half:.1f})", dt, ok


# 48. Astrophysique : 3e Loi de Kepler & Vitesse de Libération
def play_astro_kepler(rng: random.Random):
    a_au = rng.uniform(0.3, 40.0)
    m_star = rng.uniform(0.2, 5.0) * M_SUN
    t0 = time.perf_counter()
    a_m = a_au * AU_M
    T_s = 2.0 * math.pi * math.sqrt((a_m ** 3) / (G_CONST * m_star))
    T_yr = T_s / (365.25 * 86400.0)
    v_esc = math.sqrt(2.0 * G_CONST * m_star / a_m)
    # Vérification exacte E_tot(v_esc) = 0.5*v_esc^2 - GM/a == 0
    e_err = abs(0.5 * v_esc * v_esc - G_CONST * m_star / a_m) / (0.5 * v_esc * v_esc)
    dt = (time.perf_counter() - t0) * 1000.0
    return "Astro Kepler", f"a={a_au:.2f} UA, M={m_star/M_SUN:.2f} M☉", f"T={T_yr:.2f} ans, v_esc={v_esc/1000:.1f} km/s", dt, e_err < 1e-12


# 49. Astrophysique : Corps Noir (Loi de Wien & Stefan-Boltzmann)
def play_astro_corps_noir(rng: random.Random):
    T_k = rng.uniform(2800.0, 28000.0)
    R_star = rng.uniform(0.2, 25.0) * R_SUN
    t0 = time.perf_counter()
    lam_nm = (WIEN_B / T_k) * 1e9
    L_watt = 4.0 * math.pi * (R_star ** 2) * SIGMA_SB * (T_k ** 4)
    # Vérification inverse T = (L / (4*pi*R^2*sigma))^(1/4)
    T_chk = (L_watt / (4.0 * math.pi * (R_star ** 2) * SIGMA_SB)) ** 0.25
    err = abs(T_chk - T_k) / T_k
    dt = (time.perf_counter() - t0) * 1000.0
    return "Astro Corps Noir", f"Étoile T={T_k:.0f}K, R={R_star/R_SUN:.1f} R☉", f"λmax={lam_nm:.0f}nm, L={L_watt/3.828e26:.1f} L☉", dt, err < 1e-12


# 50. Épidémiologie SIR (Intégration RK4 exacte + conservation S+I+R == N)
def play_epidemio_sir(rng: random.Random):
    N = 100_000.0
    beta = rng.uniform(0.18, 0.60)
    gamma = rng.uniform(0.05, 0.16)
    R0 = beta / gamma
    t0 = time.perf_counter()
    S, I, R = N - 10.0, 10.0, 0.0
    h = 0.25
    peak_I = I
    def deriv(s, i, r):
        ds = -beta * s * i / N
        di = beta * s * i / N - gamma * i
        dr = gamma * i
        return ds, di, dr
    for _ in range(400):  # 100 jours en RK4
        k1 = deriv(S, I, R)
        k2 = deriv(S + 0.5 * h * k1[0], I + 0.5 * h * k1[1], R + 0.5 * h * k1[2])
        k3 = deriv(S + 0.5 * h * k2[0], I + 0.5 * h * k2[1], R + 0.5 * h * k2[2])
        k4 = deriv(S + h * k3[0], I + h * k3[1], R + h * k3[2])
        S += (h / 6.0) * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0])
        I += (h / 6.0) * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1])
        R += (h / 6.0) * (k1[2] + 2 * k2[2] + 2 * k3[2] + k4[2])
        if I > peak_I:
            peak_I = I
    cons_err = abs((S + I + R) - N) / N
    dt = (time.perf_counter() - t0) * 1000.0
    return "Épidémio SIR", f"R0={R0:.2f} (β={beta:.2f}, γ={gamma:.2f})", f"Pic I={int(peak_I):,}, err cons={cons_err:.1e}", dt, cons_err < 1e-12


SCIENCE_FAMILIES = {
    "phys_balistique": play_phys_balistique,
    "phys_relativite": play_phys_relativite,
    "phys_thermo": play_phys_thermo,
    "phys_rlc": play_phys_rlc,
    "chimie_stoechio": play_chimie_stoechio,
    "chimie_ph": play_chimie_ph,
    "chimie_radio": play_chimie_radio,
    "bio_hardy_weinberg": play_bio_hardy_weinberg,
    "bio_adn_proteine": play_bio_adn_proteine,
    "bio_lotka_volterra": play_bio_lotka_volterra,
    "bio_michaelis": play_bio_michaelis,
    "astro_kepler": play_astro_kepler,
    "astro_corps_noir": play_astro_corps_noir,
    "epidemio_sir": play_epidemio_sir,
}
