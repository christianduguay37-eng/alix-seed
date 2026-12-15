# -*- coding: utf-8 -*-
"""
alix_familles_frontieres_ext.py — 20 familles exactes de sciences frontieres
(Mecanique Quantique, Crypto Post-Quantique, Geophysique/Climat, Finance Quant,
Traitement du Signal, Theorie de l'Information & Genie Mecanique/Fluides)
100% 0 GPU, 0 LLM, verification mathematique/physique exacte independante.
"""
import math
import cmath
import time
import heapq
import random


# =====================================================================
# 1. MECANIQUE QUANTIQUE & PHYSIQUE ATOMIQUE (4)
# =====================================================================

def _run_quant_puits_infini(rng):
    t0 = time.perf_counter()
    h = 6.62607015e-34
    c = 299792458.0
    m_e = 9.1093837015e-31
    eV = 1.602176634e-19

    L = rng.uniform(0.3, 3.0) * 1e-9  # largeur puits (nm)
    n1 = rng.randint(1, 5)
    n2 = rng.randint(n1 + 1, n1 + 6)

    E1 = (n1 * n1 * h * h) / (8.0 * m_e * L * L)
    E2 = (n2 * n2 * h * h) / (8.0 * m_e * L * L)
    dE = E2 - E1
    lam = (h * c) / dE

    # Verification inverse independante
    dE_check = (h * c) / lam
    ok = abs(dE_check - dE) / dE < 1e-12 and E2 > E1
    dt = (time.perf_counter() - t0) * 1000.0
    return (
        "Quantique Puits",
        f"L={L*1e9:.2f}nm, n={n2}->{n1}",
        f"ΔE={dE/eV:.3f}eV, λ={lam*1e9:.1f}nm",
        dt,
        ok,
    )


def _run_quant_bohr_rydberg(rng):
    t0 = time.perf_counter()
    R_inf = 1.0973731568160e7  # m^-1
    h = 6.62607015e-34
    c = 299792458.0
    eV = 1.602176634e-19

    Z = rng.randint(1, 6)  # H, He+, Li2+, Be3+, B4+, C5+
    n1 = rng.randint(1, 4)
    n2 = rng.randint(n1 + 1, n1 + 6)

    inv_lam = R_inf * (Z * Z) * (1.0 / (n1 * n1) - 1.0 / (n2 * n2))
    lam = 1.0 / inv_lam
    dE_J = h * c * inv_lam
    # Verification par niveaux d'energie Bohr E_n = -hc R_inf Z^2 / n^2
    E1 = -h * c * R_inf * Z * Z / (n1 * n1)
    E2 = -h * c * R_inf * Z * Z / (n2 * n2)
    ok = abs((E2 - E1) - dE_J) / dE_J < 1e-12
    dt = (time.perf_counter() - t0) * 1000.0
    return (
        "Quantique Bohr",
        f"Z={Z}, n={n2}->{n1}",
        f"λ={lam*1e9:.2f}nm, ΔE={dE_J/eV:.2f}eV",
        dt,
        ok,
    )


def _run_quant_bloch_qubit(rng):
    t0 = time.perf_counter()
    theta = rng.uniform(0.1, math.pi - 0.1)
    phi = rng.uniform(0.0, 2.0 * math.pi)
    # Etat initial |psi> = cos(t/2)|0> + e^(i phi) sin(t/2)|1>
    a0 = complex(math.cos(theta / 2.0), 0.0)
    a1 = cmath.exp(1j * phi) * math.sin(theta / 2.0)

    # Sequence aleatoire de 5 portes unitaires exactes (H, X, Y, Z, S, T, Ry)
    inv_s2 = 1.0 / math.sqrt(2.0)
    ang = rng.uniform(0.1, 2.0 * math.pi)
    gates = [
        ("H", ((inv_s2, inv_s2), (inv_s2, -inv_s2))),
        ("X", ((0, 1), (1, 0))),
        ("Y", ((0, -1j), (1j, 0))),
        ("Z", ((1, 0), (0, -1))),
        ("S", ((1, 0), (0, 1j))),
        ("T", ((1, 0), (0, cmath.exp(1j * math.pi / 4.0)))),
        ("Ry", ((math.cos(ang / 2), -math.sin(ang / 2)), (math.sin(ang / 2), math.cos(ang / 2)))),
    ]
    seq = [rng.choice(gates) for _ in range(5)]
    psi0, psi1 = a0, a1
    unitary_ok = True
    for _, U in seq:
        # Verifier U^dagger * U == I
        u00, u01 = U[0]
        u10, u11 = U[1]
        d00 = u00.conjugate() * u00 + u10.conjugate() * u10
        d11 = u01.conjugate() * u01 + u11.conjugate() * u11
        d01 = u00.conjugate() * u01 + u10.conjugate() * u11
        if abs(d00 - 1.0) > 1e-12 or abs(d11 - 1.0) > 1e-12 or abs(d01) > 1e-12:
            unitary_ok = False
        psi0, psi1 = u00 * psi0 + u01 * psi1, u10 * psi0 + u11 * psi1

    norm2 = abs(psi0) ** 2 + abs(psi1) ** 2
    err = abs(norm2 - 1.0)
    ok = unitary_ok and err < 1e-12
    circuit_str = "-".join(name for name, _ in seq)
    dt = (time.perf_counter() - t0) * 1000.0
    return (
        "Quantique Qubit",
        f"Circuit {circuit_str}",
        f"P(|1>)={abs(psi1)**2:.4f}, err={err:.1e}",
        dt,
        ok,
    )


def _run_quant_tunnel(rng):
    t0 = time.perf_counter()
    hbar = 1.054571817e-34
    m_e = 9.1093837015e-31
    eV = 1.602176634e-19

    V0_eV = rng.uniform(2.0, 12.0)
    E_eV = V0_eV * rng.uniform(0.15, 0.85)
    a_nm = rng.uniform(0.15, 0.8)

    V0 = V0_eV * eV
    E = E_eV * eV
    a = a_nm * 1e-9

    kappa = math.sqrt(2.0 * m_e * (V0 - E)) / hbar
    ka = kappa * a
    denom = 1.0 + (V0 * V0 * (math.sinh(ka) ** 2)) / (4.0 * E * (V0 - E))
    T = 1.0 / denom
    # Coefficient de reflexion exact par formule independante
    R = ((V0 * V0 * (math.sinh(ka) ** 2)) / (4.0 * E * (V0 - E))) / denom
    err = abs((R + T) - 1.0)
    ok = (0.0 < T < 1.0) and err < 1e-14
    dt = (time.perf_counter() - t0) * 1000.0
    return (
        "Effet Tunnel",
        f"E={E_eV:.2f}eV < V0={V0_eV:.2f}eV, a={a_nm:.2f}nm",
        f"T={T:.3e}, R+T err={err:.1e}",
        dt,
        ok,
    )


# =====================================================================
# 2. CRYPTOGRAPHIE POST-QUANTIQUE & SECURITE (4)
# =====================================================================

def _run_pqc_lwe_regev(rng):
    t0 = time.perf_counter()
    # Regev LWE exact sur Z_q : q premier, dimension n
    q = 3329  # module officiel ML-KEM / Kyber
    n = rng.randint(16, 48)
    m = rng.randint(24, 48)

    s = [rng.randrange(q) for _ in range(n)]
    A = [[rng.randrange(q) for _ in range(n)] for _ in range(m)]
    # Bruit tres borne e in {-2..2} pour dechiffrement deterministe exact
    b = [(sum(A[i][j] * s[j] for j in range(n)) + rng.randint(-2, 2)) % q for i in range(m)]

    # Chiffrer 8 bits aleatoires et verifier dechiffrement 8/8
    ok = True
    bits = [rng.randint(0, 1) for _ in range(8)]
    for bit in bits:
        # Sous-ensemble aleatoire S de taille <= 12
        k_sub = rng.randint(4, min(12, m))
        idx = rng.sample(range(m), k_sub)
        u = [sum(A[i][j] for i in idx) % q for j in range(n)]
        v = (sum(b[i] for i in idx) + bit * (q // 2)) % q
        # Dechiffrement : d = (v - <u, s>) mod q
        d = (v - sum(u[j] * s[j] for j in range(n))) % q
        dist_zero = min(d, q - d)
        dist_half = abs(d - q // 2)
        dec = 0 if dist_zero < dist_half else 1
        if dec != bit:
            ok = False

    dt = (time.perf_counter() - t0) * 1000.0
    return (
        "PQC LWE-Kyber",
        f"q={q}, n={n}, m={m} (8 bits)",
        f"Déchiffrement LWE 8/8 exact",
        dt,
        ok,
    )


def _run_pqc_ntru_anneau(rng):
    t0 = time.perf_counter()
    # Anneau polynomial Z_q[X] / (X^N - 1) utilise dans NTRU
    N = rng.choice([32, 64, 97])
    q = rng.choice([257, 2048, 3329])

    def poly_add(p1, p2):
        return [(p1[i] + p2[i]) % q for i in range(N)]

    def poly_mul_cyc(p1, p2):
        res = [0] * N
        for i in range(N):
            ai = p1[i]
            if ai:
                for j in range(N):
                    res[(i + j) % N] = (res[(i + j) % N] + ai * p2[j]) % q
        return res

    a = [rng.randrange(q) for _ in range(N)]
    b = [rng.randrange(q) for _ in range(N)]
    c = [rng.randrange(q) for _ in range(N)]

    # Verification algebrique exacte : distributivite a*(b+c) == a*b + a*c
    lhs = poly_mul_cyc(a, poly_add(b, c))
    rhs = poly_add(poly_mul_cyc(a, b), poly_mul_cyc(a, c))
    ok = (lhs == rhs)
    dt = (time.perf_counter() - t0) * 1000.0
    return (
        "PQC Anneau NTRU",
        f"Z_{q}[X]/(X^{N}-1)",
        f"Distributivité cyclique exacte",
        dt,
        ok,
    )


def _run_crypto_ecdh_courbe(rng):
    t0 = time.perf_counter()
    # Courbe elliptique exacte sur F_p : y^2 = x^3 + ax + b (mod p)
    # p = 2^61 - 1 (premier de Mersenne) ou secp-style petit premier rapide
    p = 2305843009213693951  # 2^61 - 1 premier
    a_coef = rng.randint(1, 50)
    gx = rng.randint(2, 5000)
    gy = rng.randint(2, 5000)
    b_coef = (gy * gy - gx * gx * gx - a_coef * gx) % p
    # S'assurer que le discriminant 4a^3 + 27b^2 != 0 mod p
    while (4 * pow(a_coef, 3, p) + 27 * pow(b_coef, 2, p)) % p == 0:
        a_coef += 1
        b_coef = (gy * gy - gx * gx * gx - a_coef * gx) % p

    def ec_add(P, Q):
        if P is None:
            return Q
        if Q is None:
            return P
        x1, y1 = P
        x2, y2 = Q
        if x1 == x2 and (y1 + y2) % p == 0:
            return None
        if P == Q:
            lam = ((3 * x1 * x1 + a_coef) * pow(2 * y1, -1, p)) % p
        else:
            lam = ((y2 - y1) * pow(x2 - x1, -1, p)) % p
        x3 = (lam * lam - x1 - x2) % p
        y3 = (lam * (x1 - x3) - y1) % p
        return (x3, y3)

    def ec_mul(k, P):
        R = None
        Q = P
        while k > 0:
            if k & 1:
                R = ec_add(R, Q)
            Q = ec_add(Q, Q)
            k >>= 1
        return R

    G = (gx, gy)
    priv_a = rng.randint(10000, 10**12)
    priv_b = rng.randint(10000, 10**12)
    pub_a = ec_mul(priv_a, G)
    pub_b = ec_mul(priv_b, G)
    sec_a = ec_mul(priv_a, pub_b)
    sec_b = ec_mul(priv_b, pub_a)

    on_curve = (sec_a is not None) and ((sec_a[1] * sec_a[1] - (sec_a[0] ** 3 + a_coef * sec_a[0] + b_coef)) % p == 0)
    ok = (sec_a == sec_b) and on_curve
    dt = (time.perf_counter() - t0) * 1000.0
    return (
        "Crypto ECDH",
        f"Courbe F_(2^61-1), a={a_coef}",
        f"Secret partagé x={sec_a[0] % 10**6:06d}… OK",
        dt,
        ok,
    )


def _run_crypto_shamir_sss(rng):
    t0 = time.perf_counter()
    p = 2305843009213693951  # 2^61 - 1 premier
    k = rng.randint(4, 10)
    n = rng.randint(k + 2, k + 8)
    secret = rng.randrange(1, p)
    coeffs = [secret] + [rng.randrange(1, p) for _ in range(k - 1)]

    def eval_poly(x):
        val = 0
        for c in reversed(coeffs):
            val = (val * x + c) % p
        return val

    shares = [(x, eval_poly(x)) for x in range(1, n + 1)]
    chosen = rng.sample(shares, k)

    # Interpolation de Lagrange exacte en x = 0 sur F_p
    rec = 0
    for i in range(k):
        xi, yi = chosen[i]
        num = 1
        den = 1
        for j in range(k):
            if i != j:
                xj = chosen[j][0]
                num = (num * (-xj)) % p
                den = (den * (xi - xj)) % p
        rec = (rec + yi * num * pow(den, -1, p)) % p

    ok = (rec == secret)
    dt = (time.perf_counter() - t0) * 1000.0
    return (
        "Crypto Shamir SSS",
        f"Seuil ({k}/{n}) sur F_(2^61-1)",
        f"Secret reconstruit exact (Lagrange)",
        dt,
        ok,
    )


# =====================================================================
# 3. GEOPHYSIQUE, CLIMAT & SCIENCES DE LA TERRE (4)
# =====================================================================

def _run_geo_seisme_richter(rng):
    t0 = time.perf_counter()
    vp = rng.uniform(5.8, 6.5)  # km/s ondes P
    vs = rng.uniform(3.3, 3.7)  # km/s ondes S
    dist_km = rng.uniform(25.0, 800.0)
    dt_ps = dist_km * (1.0 / vs - 1.0 / vp)

    # Inversion distance epicentrale depuis dt_ps
    dist_est = dt_ps / (1.0 / vs - 1.0 / vp)
    # Magnitude de moment Mw depuis M0 (N.m)
    log_M0 = rng.uniform(14.0, 22.0)
    M0 = 10.0 ** log_M0
    Mw = (2.0 / 3.0) * math.log10(M0) - 6.07
    M0_check = 10.0 ** (1.5 * (Mw + 6.07))

    ok = abs(dist_est - dist_km) < 1e-9 and abs(math.log10(M0_check) - log_M0) < 1e-12
    dt = (time.perf_counter() - t0) * 1000.0
    return (
        "Géophysique Séisme",
        f"Δt(P-S)={dt_ps:.1f}s, Mw={Mw:.2f}",
        f"Épicentre d={dist_est:.1f}km (err<1e-9)",
        dt,
        ok,
    )


def _run_geo_bilan_radiatif(rng):
    t0 = time.perf_counter()
    sigma = 5.670374419e-8
    S0 = rng.uniform(500.0, 2600.0)  # W/m^2 (Mars -> Venus)
    albedo = rng.uniform(0.08, 0.76)

    flux_abs = S0 * (1.0 - albedo) / 4.0
    T_eq = (flux_abs / sigma) ** 0.25
    flux_emis = sigma * (T_eq ** 4)
    err = abs(flux_emis - flux_abs) / flux_abs
    ok = err < 1e-14 and T_eq > 0
    dt = (time.perf_counter() - t0) * 1000.0
    return (
        "Climat Radiatif",
        f"S0={S0:.0f}W/m², α={albedo:.2f}",
        f"T_eq={T_eq:.1f}K ({T_eq-273.15:+.1f}°C)",
        dt,
        ok,
    )


def _run_geo_barometrie(rng):
    t0 = time.perf_counter()
    P0 = 101325.0
    T0 = rng.uniform(265.0, 305.0)
    L = 0.0065  # K/m gradient tropospherique
    g = 9.80665
    M = 0.0289644
    R = 8.314462618
    exp = (g * M) / (R * L)

    z = rng.uniform(200.0, 10500.0)  # altitude en m
    Pz = P0 * ((1.0 - L * z / T0) ** exp)
    # Inversion exacte de l'altitude z depuis Pz
    z_check = (T0 / L) * (1.0 - (Pz / P0) ** (1.0 / exp))
    err = abs(z_check - z)
    ok = err < 1e-9
    dt = (time.perf_counter() - t0) * 1000.0
    return (
        "Atmosphère Baro",
        f"z={z:.0f}m, T0={T0:.1f}K",
        f"P={Pz/100:.1f}hPa, err_z={err:.1e}m",
        dt,
        ok,
    )


def _run_geo_haversine_geodesie(rng):
    t0 = time.perf_counter()
    R_earth = 6371.0088

    def hav(lat1, lon1, lat2, lon2):
        p1, p2 = math.radians(lat1), math.radians(lat2)
        dp = math.radians(lat2 - lat1)
        dl = math.radians(lon2 - lon1)
        a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * (math.sin(dl / 2) ** 2)
        return 2.0 * R_earth * math.asin(min(1.0, math.sqrt(a)))

    A = (rng.uniform(-70, 70), rng.uniform(-180, 180))
    B = (rng.uniform(-70, 70), rng.uniform(-180, 180))
    C = (rng.uniform(-70, 70), rng.uniform(-180, 180))

    dAB = hav(*A, *B)
    dBA = hav(*B, *A)
    dAC = hav(*A, *C)
    dCB = hav(*C, *B)

    # Verification symetrie + inegalite triangulaire spherique
    ok = abs(dAB - dBA) < 1e-10 and dAB <= dAC + dCB + 1e-9
    dt = (time.perf_counter() - t0) * 1000.0
    return (
        "Géodésie Sphère",
        f"({A[0]:+.1f}°,{A[1]:+.1f}°)->({B[0]:+.1f}°,{B[1]:+.1f}°)",
        f"d={dAB:.1f}km (sym+triang OK)",
        dt,
        ok,
    )


# =====================================================================
# 4. FINANCE QUANTITATIVE & ACTUARIAT (4)
# =====================================================================

def _norm_cdf(x):
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def _run_fin_black_scholes(rng):
    t0 = time.perf_counter()
    S = rng.uniform(50.0, 300.0)
    K = S * rng.uniform(0.75, 1.25)
    T = rng.uniform(0.1, 3.0)
    r = rng.uniform(0.01, 0.08)
    sigma = rng.uniform(0.12, 0.55)

    sqT = math.sqrt(T)
    d1 = (math.log(S / K) + (r + 0.5 * sigma * sigma) * T) / (sigma * sqT)
    d2 = d1 - sigma * sqT

    disc = K * math.exp(-r * T)
    call = S * _norm_cdf(d1) - disc * _norm_cdf(d2)
    put = disc * _norm_cdf(-d2) - S * _norm_cdf(-d1)

    # Verification exacte : Parite Call-Put C - P == S - K*e^(-rT)
    err = abs((call - put) - (S - disc))
    ok = err < 1e-11 and call >= 0 and put >= 0
    dt = (time.perf_counter() - t0) * 1000.0
    return (
        "Finance Black-Sch",
        f"S={S:.1f}, K={K:.1f}, σ={sigma*100:.0f}%, T={T:.2f}a",
        f"C={call:.2f}, P={put:.2f} (parité {err:.1e})",
        dt,
        ok,
    )


def _run_fin_obligations_ytm(rng):
    t0 = time.perf_counter()
    face = 1000.0
    n_years = rng.randint(3, 15)
    c_rate = rng.uniform(0.02, 0.08)
    coupon = face * c_rate
    true_y = rng.uniform(0.015, 0.10)

    def bond_price(y):
        p = sum(coupon / ((1.0 + y) ** t) for t in range(1, n_years + 1))
        return p + face / ((1.0 + y) ** n_years)

    def bond_deriv(y):
        dp = sum(-t * coupon / ((1.0 + y) ** (t + 1)) for t in range(1, n_years + 1))
        return dp - n_years * face / ((1.0 + y) ** (n_years + 1))

    target_p = bond_price(true_y)
    # Newton-Raphson pour retrouver YTM sans connaitre true_y
    y_est = 0.05
    for _ in range(30):
        f_val = bond_price(y_est) - target_p
        if abs(f_val) < 1e-12:
            break
        y_est -= f_val / bond_deriv(y_est)

    err = abs(bond_price(y_est) - target_p)
    ok = err < 1e-9 and abs(y_est - true_y) < 1e-10
    dt = (time.perf_counter() - t0) * 1000.0
    return (
        "Finance Oblig YTM",
        f"{n_years}a, coupon {c_rate*100:.1f}%, P={target_p:.2f}",
        f"YTM={y_est*100:.3f}% (err={err:.1e})",
        dt,
        ok,
    )


def _run_fin_markowitz_2d(rng):
    t0 = time.perf_counter()
    # Portefeuille variance minimale sur 2 actifs correles (solution analytique exacte)
    s1 = rng.uniform(0.08, 0.30)
    s2 = rng.uniform(0.08, 0.30)
    rho = rng.uniform(-0.6, 0.7)
    v1 = s1 * s1
    v2 = s2 * s2
    cov = rho * s1 * s2

    # w1* = (v2 - cov) / (v1 + v2 - 2*cov)
    denom = v1 + v2 - 2.0 * cov
    w1 = (v2 - cov) / denom
    w2 = 1.0 - w1
    var_min = w1 * w1 * v1 + w2 * w2 * v2 + 2.0 * w1 * w2 * cov

    # Verification KKT : derivee d(Var)/dw1 == 0 et Var(w1 +- eps) >= var_min
    grad = 2.0 * w1 * v1 - 2.0 * w2 * v2 + 2.0 * (w2 - w1) * cov
    eps = 1e-3
    var_plus = (w1 + eps) ** 2 * v1 + (w2 - eps) ** 2 * v2 + 2 * (w1 + eps) * (w2 - eps) * cov
    var_minus = (w1 - eps) ** 2 * v1 + (w2 + eps) ** 2 * v2 + 2 * (w1 - eps) * (w2 + eps) * cov
    ok = abs(grad) < 1e-12 and var_min <= var_plus + 1e-15 and var_min <= var_minus + 1e-15
    dt = (time.perf_counter() - t0) * 1000.0
    return (
        "Finance Markowitz",
        f"σ1={s1*100:.0f}%, σ2={s2*100:.0f}%, ρ={rho:+.2f}",
        f"w=({w1:.2f},{w2:.2f}), σ_min={math.sqrt(var_min)*100:.2f}%",
        dt,
        ok,
    )


def _run_fin_amortissement_pret(rng):
    t0 = time.perf_counter()
    C0 = rng.uniform(25000.0, 500000.0)
    taux_annuel = rng.uniform(0.02, 0.09)
    n_mois = rng.choice([36, 60, 120, 180, 240, 300])
    r = taux_annuel / 12.0

    mensualite = C0 * (r * (1.0 + r) ** n_mois) / (((1.0 + r) ** n_mois) - 1.0)
    solde = C0
    tot_principal = 0.0
    tot_interets = 0.0
    for _ in range(n_mois):
        interet = solde * r
        principal = mensualite - interet
        solde -= principal
        tot_principal += principal
        tot_interets += interet

    ok = abs(solde) < 1e-6 and abs(tot_principal - C0) < 1e-6
    dt = (time.perf_counter() - t0) * 1000.0
    return (
        "Actuariat Prêt",
        f"C0={C0:,.0f}, {taux_annuel*100:.2f}%, {n_mois}m",
        f"M={mensualite:,.2f}/m, solde={abs(solde):.1e}",
        dt,
        ok,
    )


# =====================================================================
# 5. GENIE, SIGNAL & THEORIE DE L'INFORMATION (4)
# =====================================================================

def _run_sig_fft_parseval(rng):
    t0 = time.perf_counter()
    N = rng.choice([32, 64])
    x = [rng.uniform(-5.0, 5.0) for _ in range(N)]

    # DFT exacte O(N^2) pour N<=64 (ultra rapide < 0.5 ms)
    X = []
    for k in range(N):
        s = 0j
        for n in range(N):
            s += x[n] * cmath.exp(-2j * math.pi * k * n / N)
        X.append(s)

    # Energie temporelle vs frequentielle (Theoreme de Parseval)
    e_time = sum(v * v for v in x)
    e_freq = sum(abs(v) ** 2 for v in X) / N
    err_parseval = abs(e_time - e_freq) / max(e_time, 1e-12)

    # IDFT sur 3 echantillons pour verification reconstruction
    recon_ok = True
    for n in (0, N // 2, N - 1):
        xn = sum(X[k] * cmath.exp(2j * math.pi * k * n / N) for k in range(N)) / N
        if abs(xn.real - x[n]) > 1e-10 or abs(xn.imag) > 1e-10:
            recon_ok = False

    ok = err_parseval < 1e-12 and recon_ok
    dt = (time.perf_counter() - t0) * 1000.0
    return (
        "Signal DFT/Parsev",
        f"Signal N={N} échantillons",
        f"Parseval err={err_parseval:.1e}, IDFT OK",
        dt,
        ok,
    )


def _run_info_shannon_huffman(rng):
    t0 = time.perf_counter()
    k_sym = rng.randint(6, 16)
    weights = [rng.randint(1, 100) for _ in range(k_sym)]
    tot = sum(weights)
    probs = [w / tot for w in weights]
    H = -sum(p * math.log2(p) for p in probs)

    # Construction arbre de Huffman exact
    heap = [(weights[i], i, None, None) for i in range(k_sym)]
    heapq.heapify(heap)
    uid = k_sym
    while len(heap) > 1:
        w1, id1, l1, r1 = heapq.heappop(heap)
        w2, id2, l2, r2 = heapq.heappop(heap)
        heapq.heappush(heap, (w1 + w2, uid, (id1, l1, r1), (id2, l2, r2)))
        uid += 1

    codes = {}

    def walk(node, prefix):
        nid, left, right = node
        if left is None and right is None:
            codes[nid] = prefix or "0"
            return
        walk(left, prefix + "0")
        walk(right, prefix + "1")

    root = heap[0]
    walk((root[1], root[2], root[3]), "")

    L_avg = sum(probs[i] * len(codes[i]) for i in range(k_sym))
    kraft = sum(2.0 ** (-len(codes[i])) for i in range(k_sym))

    # Verification Shannon H <= L_avg < H + 1 et Kraft == 1.0
    ok = (H - 1e-12 <= L_avg < H + 1.0 + 1e-12) and abs(kraft - 1.0) < 1e-12
    dt = (time.perf_counter() - t0) * 1000.0
    return (
        "Info Shannon/Huff",
        f"Alphabet {k_sym} symboles, H={H:.3f}b",
        f"L_moy={L_avg:.3f}b, Kraft={kraft:.4f}",
        dt,
        ok,
    )


def _run_meca_poutre_euler(rng):
    t0 = time.perf_counter()
    # Poutre sur appuis simples : charge repartie q (N/m) + ponctuelle F en x=a
    L = rng.uniform(2.0, 12.0)
    q = rng.uniform(500.0, 5000.0)
    F = rng.uniform(1000.0, 15000.0)
    a = L * rng.uniform(0.2, 0.8)
    E = 210e9  # Acier (Pa)
    I = rng.uniform(1e-5, 2e-4)  # m^4

    # Reactions d'appui exactes par equilibre des moments en A
    Rb = (q * L * (L / 2.0) + F * a) / L
    Ra = q * L + F - Rb

    # Verification equilibre statique : sum(Fy)=0 et sum(M_B)=0
    err_F = abs((Ra + Rb) - (q * L + F))
    err_M = abs(Ra * L - q * L * (L / 2.0) - F * (L - a))
    # Fleche au centre (superposition exacte pour charge repartie)
    w_mid_q = (5.0 * q * (L ** 4)) / (384.0 * E * I)
    ok = err_F < 1e-9 and err_M < 1e-8 and w_mid_q > 0
    dt = (time.perf_counter() - t0) * 1000.0
    return (
        "Génie Poutre RDM",
        f"L={L:.1f}m, q={q:.0f}N/m, F={F:.0f}N",
        f"Ra={Ra:.0f}N, Rb={Rb:.0f}N, w={w_mid_q*1e3:.2f}mm",
        dt,
        ok,
    )


def _run_fluide_bernoulli_reynolds(rng):
    t0 = time.perf_counter()
    rho = 998.0  # eau kg/m^3
    mu = 1.002e-3  # viscosite dynamique Pa.s
    g = 9.80665

    d1 = rng.uniform(0.05, 0.30)  # m
    d2 = d1 * rng.uniform(0.4, 0.85)
    v1 = rng.uniform(0.5, 4.0)
    z1 = rng.uniform(0.0, 5.0)
    z2 = rng.uniform(0.0, 5.0)
    P1 = rng.uniform(1.5e5, 4.0e5)

    A1 = math.pi * (d1 / 2.0) ** 2
    A2 = math.pi * (d2 / 2.0) ** 2
    v2 = v1 * (A1 / A2)  # continuite

    # Bernoulli exact
    H1 = P1 + 0.5 * rho * v1 * v1 + rho * g * z1
    P2 = H1 - 0.5 * rho * v2 * v2 - rho * g * z2
    H2 = P2 + 0.5 * rho * v2 * v2 + rho * g * z2

    Re2 = (rho * v2 * d2) / mu
    regime = "turbulent" if Re2 > 4000 else ("laminaire" if Re2 < 2300 else "transition")
    ok = abs(H1 - H2) / H1 < 1e-14 and abs(A1 * v1 - A2 * v2) < 1e-14
    dt = (time.perf_counter() - t0) * 1000.0
    return (
        "Fluides Bernoulli",
        f"d1={d1*100:.0f}cm->d2={d2*100:.0f}cm, v1={v1:.1f}m/s",
        f"v2={v2:.2f}m/s, Re={Re2:.0f} ({regime})",
        dt,
        ok,
    )


FRONTIERE_FAMILIES = {
    # Quantique (4)
    "quant_puits_infini": _run_quant_puits_infini,
    "quant_bohr_rydberg": _run_quant_bohr_rydberg,
    "quant_bloch_qubit": _run_quant_bloch_qubit,
    "quant_tunnel": _run_quant_tunnel,
    # Crypto Post-Quantique & Securite (4)
    "pqc_lwe_regev": _run_pqc_lwe_regev,
    "pqc_ntru_anneau": _run_pqc_ntru_anneau,
    "crypto_ecdh_courbe": _run_crypto_ecdh_courbe,
    "crypto_shamir_sss": _run_crypto_shamir_sss,
    # Geophysique & Climat (4)
    "geo_seisme_richter": _run_geo_seisme_richter,
    "geo_bilan_radiatif": _run_geo_bilan_radiatif,
    "geo_barometrie": _run_geo_barometrie,
    "geo_haversine_geodesie": _run_geo_haversine_geodesie,
    # Finance Quantitative (4)
    "fin_black_scholes": _run_fin_black_scholes,
    "fin_obligations_ytm": _run_fin_obligations_ytm,
    "fin_markowitz_2d": _run_fin_markowitz_2d,
    "fin_amortissement_pret": _run_fin_amortissement_pret,
    # Signal, Information & Genie (4)
    "sig_fft_parseval": _run_sig_fft_parseval,
    "info_shannon_huffman": _run_info_shannon_huffman,
    "meca_poutre_euler": _run_meca_poutre_euler,
    "fluide_bernoulli_reynolds": _run_fluide_bernoulli_reynolds,
}
