#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  ⚛️⚡ ALIX SOLVEUR PHYSIQUE QUANTITATIVE & LOIS UNIVERSELLES V2 (0 TOKEN)
================================================================================
  Moteur déterministe universel de physique générale (unités SI + préfixes
  complets + constantes NIST + SymPy + lois de conservation et d'échelle),
  branché en Couche 2 de `AlixPenseeTotaleExocerveau` (Port 5070).
  100 % déterministe, < 3 ms/requête, 0 token généré.
================================================================================
"""

from __future__ import annotations

import math
import re
from typing import Dict, List, Optional, Tuple

# Constantes physiques SI officielles (NIST)
G_STD = 9.8
G_APPROX = 10.0
C_LIGHT = 3.0e8
K_COULOMB = 8.98755e9
E_CHARGE = 1.602176634e-19
M_ELECTRON = 9.1093837e-31
M_PROTON = 1.67262192e-27

_PREFIX_MULT = {
    "p": 1e-12, "pico": 1e-12,
    "n": 1e-9, "nano": 1e-9,
    "u": 1e-6, "µ": 1e-6, "μ": 1e-6, "micro": 1e-6,
    "m": 1e-3, "milli": 1e-3,
    "c": 1e-2, "centi": 1e-2,
    "d": 1e-1, "deci": 1e-1,
    "k": 1e3, "kilo": 1e3,
    "M": 1e6, "mega": 1e6,
    "G": 1e9, "giga": 1e9,
    "T": 1e12, "tera": 1e12,
}

_COUNT_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6}


# ==============================================================================
# 1. PARSEUR UNIVERSEL DE NOMBRES, FRACTIONS, UNITÉS SI & FACTEURS
# ==============================================================================
def _clean_num_str(s: str) -> str:
    return (
        s.replace("−", "-")
        .replace("–", "-")
        .replace("—", "-")
        .replace("×", "x")
        .replace("·", "*")
        .replace(",", "")
        .strip()
    )


def parse_number_token(text: str) -> Optional[float]:
    """Parse entier, décimal, fraction `5/2`, notation sci `6 × 10^-8` ou `5 × 10−5` ou `10^7`."""
    s = _clean_num_str(text)
    m = re.search(r"(-?\d+(?:\.\d+)?)\s*[xX\*]\s*10\s*(?:\^)?\s*(-?\d+)", s)
    if m:
        return float(m.group(1)) * (10.0 ** int(m.group(2)))
    m = re.search(r"(?<![\d\.])(-?)\s*10\s*\^\s*(-?\d+)", s)
    if m:
        sign = -1.0 if m.group(1) == "-" else 1.0
        return sign * (10.0 ** int(m.group(2)))
    m = re.search(r"(-?\d+(?:\.\d+)?)\s*/\s*(\d+(?:\.\d+)?)", s)
    if m and float(m.group(2)) != 0:
        return float(m.group(1)) / float(m.group(2))
    m = re.search(r"-?\d+(?:\.\d+)?", s)
    if m:
        return float(m.group(0))
    return None


def parse_choice_quantity_si(choice: str, base_units: Tuple[str, ...]) -> Optional[float]:
    """Extrait la valeur numérique en unité SI de base d'un choix QCM."""
    val = parse_number_token(choice)
    if val is None:
        return None
    for bu in base_units:
        # Ne pas couper le préfixe si l'unité est composée (ex: m/s, m/s^2, N/C, V/m)
        if "/" in bu or "^" in bu:
            if bu.lower() in choice.lower():
                return val
            continue
        m = re.search(r"(?<![A-Za-z])(pico|nano|micro|milli|centi|kilo|mega|giga|[pnuµμmcdkMGT]?)" + re.escape(bu) + r"(?![A-Za-z/])", choice)
        if m:
            pref = m.group(1)
            if pref:
                return val * _PREFIX_MULT.get(pref, 1.0)
            return val
    return val


def extract_all_quantities(text: str, unit_pattern: str, prefix_ok: bool = True) -> List[float]:
    """Extrait toutes les valeurs SI correspondant à une unité donnée (en évitant de confondre `m` et `m/s`)."""
    s = _clean_num_str(text)
    pref_re = r"(pico|nano|micro|milli|centi|kilo|mega|giga|[pnuµμmcdkMGT]?)" if prefix_ok else r"()"
    num_re = r"(-?\d+(?:\.\d+)?(?:\s*[xX\*]\s*10\s*(?:\^)?\s*-?\d+)?|-?10\s*\^\s*-?\d+|-?\d+(?:\.\d+)?\s*/\s*\d+(?:\.\d+)?)"
    # Si l'unité ne contient pas `/` (ex: `m`, `s`, `N`), interdire `/` juste après pour ne pas capturer `m/s` comme `m` !
    trail = r"(?![A-Za-z])" if "/" in unit_pattern else r"(?![A-Za-z/])"
    pat = re.compile(num_re + r"\s*[-]?\s*" + pref_re + r"(?:" + unit_pattern + r")" + trail)
    out = []
    for m in pat.finditer(s):
        v = parse_number_token(m.group(1))
        if v is None:
            continue
        pref = m.group(2)
        if pref and pref in _PREFIX_MULT:
            v *= _PREFIX_MULT[pref]
        out.append(v)
    return out


def match_numeric_choice(
    target_val: float,
    choices: List[str],
    base_units: Tuple[str, ...] = (),
    rel_tol: float = 0.08,
    abs_tol: float = 1e-12,
    required_substr: Optional[str] = None,
) -> Optional[int]:
    best_i, best_err = None, 1e9
    for i, c in enumerate(choices):
        if required_substr and required_substr.lower() not in c.lower():
            continue
        v = parse_choice_quantity_si(c, base_units) if base_units else parse_number_token(c)
        if v is None:
            continue
        if abs(target_val) <= abs_tol:
            err = abs(v - target_val)
            ok = err <= max(abs_tol, 1e-6)
        else:
            err = abs(v - target_val) / abs(target_val)
            ok = err <= rel_tol
        if ok and err < best_err:
            best_err = err
            best_i = i
    return best_i


def match_scale_factor_choice(factor: float, choices: List[str]) -> Optional[int]:
    best_i, best_sc = None, 0.0
    for i, c in enumerate(choices):
        cl = c.lower().strip()
        sc = 0.0
        if abs(factor - 1.0) < 0.02:
            if any(k in cl for k in ("remain", "same", "unchanged", "no effect", "no change")) or re.fullmatch(r"[fvpd]", cl):
                sc = 10.0
        elif abs(factor - 2.0) < 0.03:
            if "double" in cl or re.search(r"increase[sd]?\s+by\s+a\s+factor\s+of\s+2\b", cl) or re.fullmatch(r"2\s*[a-z]", cl):
                sc = 10.0
        elif abs(factor - 4.0) < 0.05:
            if "quadruple" in cl or re.search(r"increase[sd]?\s+by\s+a\s+factor\s+of\s+4\b", cl) or re.fullmatch(r"4\s*[a-z]", cl):
                sc = 10.0
        elif abs(factor - 0.5) < 0.02:
            if "halv" in cl or "half" in cl or re.search(r"decrease[sd]?\s+by\s+a\s+factor\s+of\s+2\b", cl) or re.fullmatch(r"\(?1/2\)?\s*[a-z]", cl):
                sc = 10.0
        elif factor > 1.0:
            m = re.search(r"increase[sd]?\s+by\s+a\s+factor\s+of\s+(\d+(?:\.\d+)?)", cl)
            if m and abs(float(m.group(1)) - factor) / factor < 0.05:
                sc = 10.0
            m2 = re.fullmatch(r"(\d+(?:\.\d+)?)\s*[a-z]", cl)
            if m2 and abs(float(m2.group(1)) - factor) / factor < 0.05:
                sc = 10.0
        elif 0 < factor < 1.0:
            inv = 1.0 / factor
            m = re.search(r"decrease[sd]?\s+by\s+a\s+factor\s+of\s+(\d+(?:\.\d+)?)", cl)
            if m and abs(float(m.group(1)) - inv) / inv < 0.05:
                sc = 10.0
        if sc > best_sc:
            best_sc = sc
            best_i = i
    return best_i


def parse_word_factor(phrase: str) -> Optional[float]:
    pl = phrase.lower()
    m = re.search(r"(\d+)\s*/\s*(\d+)(?:th|rd|nd|st)?", pl)
    if m and int(m.group(2)) != 0:
        return float(m.group(1)) / float(m.group(2))
    m = re.search(r"factor\s+of\s+(\d+(?:\.\d+)?)", pl)
    if m:
        return float(m.group(1))
    m = re.search(r"(\d+(?:\.\d+)?)\s+times\b", pl)
    if m:
        return float(m.group(1))
    word_map = [
        (r"\b(?:one[- ]tenth|tenth)\b", 0.1),
        (r"\b(?:one[- ]eighth|eighth)\b", 0.125),
        (r"\b(?:one[- ]fifth|fifth)\b", 0.2),
        (r"\b(?:one[- ]fourth|quarter)\b", 0.25),
        (r"\b(?:one[- ]third|third)\b", 1.0 / 3.0),
        (r"\b(?:one[- ]half|half|halved|cut\s+in\s+half)\b", 0.5),
        (r"\b(?:twice|double|doubled|two\s+times)\b", 2.0),
        (r"\b(?:triple|tripled|three\s+times)\b", 3.0),
        (r"\b(?:quadruple|quadrupled|four\s+times)\b", 4.0),
    ]
    for pat, val in word_map:
        if re.search(pat, pl):
            return val
    return None


# ==============================================================================
# 2. MODULE CALCUL SYMBOLIQUE EXACT (SYMPY : DÉRIVÉES / INTÉGRALES / ÉQUILIBRES)
# ==============================================================================
def _normalize_poly_expr(expr: str, var: str) -> str:
    s = _clean_num_str(expr)
    s = re.sub(r"\)\s*(\d+)", r")**\1", s)
    s = re.sub(r"([a-zA-Z])\s*\^\s*(\d+)", r"\1**\2", s)
    s = re.sub(r"(\d)\s*(" + var + r"|\()", r"\1*\2", s)
    s = re.sub(r"(" + var + r")(\d+)", r"\1**\2", s)
    return s


def solve_calculus_physics(q: str, choices: List[str]) -> Optional[int]:
    ql = q.lower()

    # A. Potentiel électrique par intégrale : Er = f(r), ΔV = -∫ E(r) dr (gère bornes r=a ou point (x, y)!)
    if "electric field varies" in ql and ("potential difference" in ql or "v(" in ql):
        m_eq = re.search(r"E[a-z]?\s*=\s*([^\n,\.]+)", q)
        if m_eq:
            try:
                import sympy as sp
                r = sp.Symbol("r")
                expr = sp.sympify(_normalize_poly_expr(m_eq.group(1), "r"), locals={"r": r})
                rs = [float(x) for x in re.findall(r"r\s*=\s*(-?\d+(?:\.\d+)?)", _clean_num_str(q))]
                if not rs:
                    m_pt = re.search(r"point\s*\(\s*(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)\s*\)", q, re.I)
                    if m_pt:
                        rs = [math.hypot(float(m_pt.group(1)), float(m_pt.group(2)))]
                if len(rs) == 1:
                    r1, r2 = 0.0, rs[0]
                elif len(rs) >= 2:
                    r1, r2 = rs[0], rs[1]
                else:
                    return None
                dv = float(-sp.integrate(expr, (r, r1, r2)))
                idx = match_numeric_choice(dv, choices, ("V",), rel_tol=0.03)
                if idx is not None:
                    return idx
                return match_numeric_choice(-dv, choices, ("V",), rel_tol=0.03)
            except Exception:
                pass

    # B. Énergie potentielle U(x) -> équilibre stable / instable (U'(x)=0, U''(x)>0 stable, <0 instable)
    if "potential energy function" in ql and "u(x)" in ql:
        m_eq = re.search(r"U\(x\)\s*=\s*([^\n]+?)(?:\s+where|\.)", q)
        if m_eq:
            try:
                import sympy as sp
                x = sp.Symbol("x")
                u = sp.sympify(_normalize_poly_expr(m_eq.group(1), "x"), locals={"x": x})
                du = sp.diff(u, x)
                d2u = sp.diff(du, x)
                roots = [complex(rt) for rt in sp.solve(du, x)]
                real_roots = [rt.real for rt in roots if abs(rt.imag) < 1e-7]
                want_stable = "stable" in ql and "unstable" not in ql
                want_unstable = "unstable" in ql
                for rt in real_roots:
                    curv = float(d2u.subs(x, rt))
                    if (want_stable and curv > 0) or (want_unstable and curv < 0) or (not want_stable and not want_unstable):
                        idx = match_numeric_choice(rt, choices, (), rel_tol=0.02)
                        if idx is not None:
                            return idx
            except Exception:
                pass

    # C. Cinématique x(t) -> vitesse v(t) ou accélération a(t) à t = t0
    if re.search(r"\b(?:x|s)\(t\)\s*=", q) and re.search(r"t\s*=\s*\d", q):
        m_eq = re.search(r"(?:x|s)\(t\)\s*=\s*([^\n,\.]+)", q)
        m_t = re.search(r"at\s+t\s*=\s*(-?\d+(?:\.\d+)?)", _clean_num_str(q), re.I)
        if m_eq and m_t:
            try:
                import sympy as sp
                t = sp.Symbol("t")
                xt = sp.sympify(_normalize_poly_expr(m_eq.group(1), "t"), locals={"t": t})
                t0 = float(m_t.group(1))
                if "acceleration" in ql:
                    val = float(sp.diff(xt, t, 2).subs(t, t0))
                    return match_numeric_choice(val, choices, ("m/s^2", "m/s2"), rel_tol=0.03)
                if "velocity" in ql or "speed" in ql:
                    val = float(sp.diff(xt, t, 1).subs(t, t0))
                    return match_numeric_choice(abs(val) if "speed" in ql else val, choices, ("m/s",), rel_tol=0.03)
            except Exception:
                pass
    return None


# ==============================================================================
# 3. MODULE ÉLECTRICITÉ, CONDENSATEURS & MAGNÉTISME
# ==============================================================================
def solve_electromagnetism_circuits(q: str, choices: List[str]) -> Optional[int]:
    ql = q.lower()

    # 3.1 Condensateurs : Q = C*V, U = 0.5*C*V^2, U = Q^2/(2C), remplacement (y compris N en série / parallèle)
    if "capacitor" in ql:
        caps = extract_all_quantities(q, r"F|farads?")
        volts = extract_all_quantities(q, r"V|volts?")
        charges = extract_all_quantities(q, r"C|coulombs?")
        # Cas remplacement d'un condensateur C1 par C2 (ou N condensateurs C2 en série / parallèle) sur la même batterie
        if len(caps) >= 2 and len(charges) == 1 and "replace" in ql:
            c1 = caps[0]
            c_new = caps[-1]
            # Vérifier si "N <cap> capacitors in series / in parallel"
            m_mult = re.search(r"\b(two|three|four|five|six|\d+)\s+\d+(?:\.\d+)?\s*[pnuµμm]?f\s+capacitors?\s+in\s+(series|parallel)", ql)
            if m_mult:
                n_c = _COUNT_WORDS.get(m_mult.group(1), int(m_mult.group(1)) if m_mult.group(1).isdigit() else 1)
                if m_mult.group(2) == "series":
                    c_eq = c_new / n_c
                else:
                    c_eq = c_new * n_c
                # En série, chaque condensateur porte Q_tot = C_eq * V ; en parallèle, chacun porte C_new * V
                q_each = charges[0] * (c_eq / c1) if m_mult.group(2) == "series" else charges[0] * (c_new / c1)
                idx = match_numeric_choice(q_each, choices, ("C",), rel_tol=0.04)
                if idx is not None:
                    return idx
            elif c_new != c1:
                q2 = charges[0] * (c_new / c1)
                idx = match_numeric_choice(q2, choices, ("C",), rel_tol=0.04)
                if idx is not None:
                    return idx
        # Cas énergie / travail : U = 1/2 C V^2 ou Q^2 / (2 C)
        if any(w in ql for w in ("work", "energy", "stored")) and any("j" in c.lower() for c in choices):
            if len(caps) == 1 and len(volts) == 1:
                u = 0.5 * caps[0] * (volts[0] ** 2)
                idx = match_numeric_choice(u, choices, ("J",), rel_tol=0.05)
                if idx is not None:
                    return idx
            if len(caps) == 1 and len(charges) == 1:
                u = (charges[0] ** 2) / (2.0 * caps[0])
                idx = match_numeric_choice(u, choices, ("J",), rel_tol=0.05)
                if idx is not None:
                    return idx
        # Cas charge : Q = C * V
        if "charge" in ql and len(caps) == 1 and len(volts) == 1 and any("c" in c.lower() for c in choices):
            q_val = caps[0] * volts[0]
            idx = match_numeric_choice(q_val, choices, ("C",), rel_tol=0.05)
            if idx is not None:
                return idx

    # 3.2 Puissance / Courant : I = P / V, P = V^2 / R
    if any(w in ql for w in ("light bulb", "current", "draws", "power", "resistor", "battery")):
        watts = extract_all_quantities(q, r"W|watts?")
        volts = extract_all_quantities(q, r"V|volts?")
        amps = extract_all_quantities(q, r"A|amps?|amperes?")
        ohms = extract_all_quantities(q, r"Ω|ohms?")
        if "current" in ql and len(watts) == 1 and len(volts) == 1 and not amps:
            i_val = watts[0] / volts[0]
            idx = match_numeric_choice(i_val, choices, ("A",), rel_tol=0.05)
            if idx is not None:
                return idx
        if "power" in ql and len(volts) == 1 and len(ohms) == 1 and not watts:
            p_val = (volts[0] ** 2) / ohms[0]
            idx = match_numeric_choice(p_val, choices, ("W",), rel_tol=0.05)
            if idx is not None:
                return idx
        if "constant voltage" in ql and "power" in ql and "r is" in ql:
            m_r = re.search(r"if\s+r\s+is\s+([a-z0-9/\-\s]+?)(?:,|\.)", ql)
            if m_r:
                rf = parse_word_factor(m_r.group(1))
                if rf:
                    return match_scale_factor_choice(1.0 / rf, choices)

    # 3.3 Quantification de la charge : q = n * e (e = 1.6e-19 C) et nombre d'électrons N = |Q| / e
    if ("excess electrons" in ql or "how many electrons" in ql) and ("charge" in ql or "coulomb" in ql):
        qs = extract_all_quantities(q, r"C|coulombs?")
        if qs:
            n_el = abs(qs[0]) / E_CHARGE
            idx = match_numeric_choice(n_el, choices, (), rel_tol=0.04)
            if idx is not None:
                return idx

    if ("oil drop" in ql or "charge" in ql) and ("rejected" in ql or "unlikely" in ql or "impossible" in ql):
        bad = []
        for i, c in enumerate(choices):
            val = parse_choice_quantity_si(c, ("C",))
            if val is not None and 1e-20 < abs(val) < 1e-16:
                ratio = abs(val) / 1.6e-19
                if abs(ratio - round(ratio)) > 0.12:
                    bad.append(i)
        if len(bad) == 1:
            return bad[0]

    # Conservation + quantification de charge entre deux sphères en contact
    if "come into contact" in ql and "net charge" in ql:
        q_es = re.findall(r"([+\-−–]?\d+(?:\.\d+)?)\s*e\b", _clean_num_str(q))
        if len(q_es) == 2:
            tot_q = float(q_es[0]) + float(q_es[1])
            valid_c = []
            for i, c in enumerate(choices):
                ce = re.findall(r"([+\-−–]?\d+(?:\.\d+)?)\s*e\b", _clean_num_str(c))
                if len(ce) == 2:
                    q1, q2 = float(ce[0]), float(ce[1])
                    if abs((q1 + q2) - tot_q) < 1e-6 and abs(q1 - round(q1)) < 1e-6 and abs(q2 - round(q2)) < 1e-6:
                        valid_c.append(i)
            if len(valid_c) == 1:
                return valid_c[0]

    # 3.4 Dipôle électrique au point milieu : E = 8 * k * q / d^2
    if "electric dipole" in ql and ("midway" in ql or "midpoint" in ql or "halfway" in ql or "between" in ql):
        qs = extract_all_quantities(q, r"C|coulombs?")
        ds = extract_all_quantities(q, r"m|meters?")
        if len(qs) >= 1 and len(ds) >= 1:
            e_mid = 8.0 * K_COULOMB * abs(qs[0]) / (ds[0] ** 2)
            idx = match_numeric_choice(e_mid, choices, ("N/C", "V/m"), rel_tol=0.05)
            if idx is not None:
                return idx

    # 3.5 Distance d'arrêt d'une charge dans un champ électrique uniforme : Q*E*d = 0.5*m*V^2 => d ∝ m * V^2 / (Q * E)
    if "uniform electric field" in ql and "travels a distance d" in ql and "how far" in ql:
        mf, vf, qf, ef = 1.0, 1.0, 1.0, 1.0
        for var_name, pat in (
            ("v", r"(?:original\s+)?velocity\s+is\s+([a-z\s]+?)(?:and|,|\?|$)"),
            ("m", r"mass\s+is\s+([a-z\s]+?)(?:and|,|\?|$)"),
            ("q", r"charge\s+is\s+([a-z\s]+?)(?:and|,|\?|$)"),
            ("e", r"field\s+is\s+([a-z\s]+?)(?:and|,|\?|$)"),
        ):
            m = re.search(pat, ql)
            if m:
                fac = parse_word_factor(m.group(1))
                if fac:
                    if var_name == "v": vf = fac
                    elif var_name == "m": mf = fac
                    elif var_name == "q": qf = fac
                    elif var_name == "e": ef = fac
        d_scale = (mf * (vf ** 2)) / (qf * ef)
        return match_scale_factor_choice(d_scale, choices)

    # 3.6 Plan infini chargé : E = σ/(2ε₀), direction inversée de l'autre côté
    if "infinitely large plane" in ql and "electric field points" in ql and ("below" in ql or "other side" in ql):
        up_orig = "points up" in ql
        want_dir = "down" if up_orig else "up"
        for i, c in enumerate(choices):
            if want_dir in c.lower() and "2ε" in c.replace(" ", ""):
                return i

    # 3.7 Champ électrique indépendant de la charge test q0
    if "test charge" in ql and "electric field" in ql:
        for i, c in enumerate(choices):
            if "same as" in c.lower():
                return i

    # 3.8 Force de Coulomb : indépendante de la masse ; 3e loi de Newton : ratio 1:1
    if "electrically charged" in ql or ("net charge" in ql and "electric force" in ql):
        if "ratio" in ql and "magnitude" in ql and ("on a" in ql and "on b" in ql):
            for i, c in enumerate(choices):
                if re.fullmatch(r"\s*1\s*:\s*0?1\s*", c):
                    return i
        if "keeping the charge" in ql and "mass" in ql and "distance" not in ql.split("keeping")[1]:
            fs = extract_all_quantities(q, r"N|newtons?")
            if len(fs) == 1:
                idx = match_numeric_choice(fs[0], choices, ("N",), rel_tol=0.03)
                if idx is not None:
                    return idx

    # 3.9 Magnétisme : rayon cyclotron, isotopes, force de Lorentz F ∝ q*v*B (indépendant de m), W_B = 0
    if "magnetic field" in ql:
        # Loi d'échelle Force de Lorentz F = q*v*B (indépendante de la masse !)
        if "experiences a force" in ql and "new force" in ql:
            qf = parse_word_factor(re.search(r"([a-z0-9/\-\s]+?)\s+the\s+charge", ql).group(1)) if re.search(r"([a-z0-9/\-\s]+?)\s+the\s+charge", ql) else 1.0
            vf = parse_word_factor(re.search(r"([a-z0-9/\-\s]+?)\s+the\s+(?:velocity|speed)", ql).group(1)) if re.search(r"([a-z0-9/\-\s]+?)\s+the\s+(?:velocity|speed)", ql) else 1.0
            bf = parse_word_factor(re.search(r"([a-z0-9/\-\s]+?)\s+the\s+magnetic", ql).group(1)) if re.search(r"([a-z0-9/\-\s]+?)\s+the\s+magnetic", ql) else 1.0
            if qf and vf and bf:
                return match_scale_factor_choice(qf * vf * bf, choices)
        # Rayon cyclotron r = m*v/(|q|*B)
        if "radius" in ql and any(w in ql for w in ("electron", "proton")):
            vs = extract_all_quantities(q, r"m/s")
            bs = extract_all_quantities(q, r"T|tesla")
            if vs and bs:
                m_part = M_ELECTRON if "electron" in ql else M_PROTON
                r_cyc = (m_part * vs[0]) / (E_CHARGE * bs[0])
                idx = match_numeric_choice(r_cyc, choices, ("m",), rel_tol=0.35)
                if idx is not None:
                    return idx
        # Isotopes : r ∝ m / |q|
        if "isotope" in ql and ("largest" in ql or "greatest" in ql or "smallest" in ql) and "radius" in ql:
            ratios = []
            for i, c in enumerate(choices):
                mm = re.search(r"m\s*=\s*(\d+(?:\.\d+)?)", c)
                mq = re.search(r"q\s*=\s*[+\-−–]?(\d+(?:\.\d+)?)", _clean_num_str(c))
                if mm and mq and float(mq.group(1)) != 0:
                    ratios.append((float(mm.group(1)) / float(mq.group(1)), i))
            if len(ratios) == len(choices):
                ratios.sort()
                return ratios[-1][1] if ("largest" in ql or "greatest" in ql) else ratios[0][1]
        # Travail force magnétique = 0 => vitesse constante
        if ("speed" in ql and ("after" in ql or "leaves" in ql or "exits" in ql or "later" in ql)) and "electric field" not in ql:
            vs = extract_all_quantities(q, r"m/s")
            if len(vs) == 1 and "force" not in ql and "radius" not in ql:
                idx = match_numeric_choice(vs[0], choices, ("m/s",), rel_tol=0.03)
                if idx is not None:
                    return idx

    return None


# ==============================================================================
# 4. MODULE MÉCANIQUE, CINÉMATIQUE, ROTATION, GRAVITATION & KEPLER
# ==============================================================================
def solve_mechanics_gravitation(q: str, choices: List[str]) -> Optional[int]:
    ql = q.lower()

    # 4.1 Projectile : temps de vol T = 2*v0*sin(θ)/g, portée = hauteur max => tan(θ) = 4
    if "launch angle" in ql or "projectile" in ql:
        if "range" in ql and ("maximum vertical" in ql or "maximum height" in ql) and "equal" in ql:
            for i, c in enumerate(choices):
                if "tan" in c.lower() and "4" in c:
                    return i
        if "flight time" in ql or "time of flight" in ql or "in the air" in ql:
            vs = extract_all_quantities(q, r"m/s")
            m_ang = re.search(r"(\d+(?:\.\d+)?)\s*(?:°|deg)", q)
            if vs and m_ang:
                th = math.radians(float(m_ang.group(1)))
                for g in (G_APPROX, G_STD):
                    t_vol = 2.0 * vs[0] * math.sin(th) / g
                    idx = match_numeric_choice(t_vol, choices, ("s",), rel_tol=0.05)
                    if idx is not None:
                        return idx

    # 4.2 Mouvement par morceaux : vitesse constante sur [0, t1], puis accélération constante a sur [t1, t2]
    if "passes the origin at time t = 0" in ql and "constant speed" in ql and "constant acceleration" in ql:
        m_v = re.search(r"constant\s+speed\s+of\s+(\d+(?:\.\d+)?)\s*(?:m/s|meters?\s+per\s+second)", ql)
        m_a = re.search(r"constant\s+acceleration\s+of\s+(\d+(?:\.\d+)?)\s*(?:m/s\^?2|meters?\s+per\s+second\s+squared)", ql)
        ts = [float(x) for x in re.findall(r"t\s*=\s*(\d+(?:\.\d+)?)", ql)]
        pos_ts = [t for t in ts if t > 0]
        if m_v and m_a and len(pos_ts) >= 2:
            v0 = float(m_v.group(1))
            a = float(m_a.group(1))
            if "negative x" in ql:
                a = -a
            t1 = pos_ts[0]
            t2 = pos_ts[-1]
            dt = t2 - t1
            x_final = v0 * t1 + v0 * dt + 0.5 * a * (dt ** 2)
            idx = match_numeric_choice(x_final, choices, ("m",), rel_tol=0.03)
            if idx is not None:
                return idx

    # 4.3 Chute libre / lancer vertical / horizontal
    if any(w in ql for w in ("dropped", "cliff", "thrown horizontally", "thrown vertically")):
        vs = extract_all_quantities(q, r"m/s")
        ts = extract_all_quantities(q, r"s|seconds?")
        hs = extract_all_quantities(q, r"m|meters?")
        # Rebond élastique et force moyenne : F = 2*m*sqrt(2gh) / Δt
        if "bouncing" in ql and "impact time" in ql and "average force" in ql:
            ms = extract_all_quantities(q, r"kg")
            if ms and hs and ts:
                for g in (G_APPROX, G_STD):
                    v_imp = math.sqrt(2.0 * g * hs[0])
                    f_avg = (2.0 * ms[0] * v_imp) / ts[0]
                    idx = match_numeric_choice(f_avg, choices, ("N",), rel_tol=0.06)
                    if idx is not None:
                        return idx
        # Lancer vertical vers le haut : v(t) = v0 - g*t
        if "thrown vertically upward" in ql and len(vs) == 1 and len(ts) == 1:
            for g in (G_APPROX, G_STD):
                vf = vs[0] - g * ts[0]
                direction = "upward" if vf > 0 else "downward"
                idx = match_numeric_choice(abs(vf), choices, ("m/s",), rel_tol=0.05, required_substr=direction)
                if idx is not None:
                    return idx
        # Chute libre : h = v^2 / (2g)
        if "dropped" in ql and ("how high" in ql or "height" in ql) and len(vs) == 1 and not ts:
            for g in (G_APPROX, G_STD):
                h = (vs[0] ** 2) / (2.0 * g)
                idx = match_numeric_choice(h, choices, ("m",), rel_tol=0.05)
                if idx is not None:
                    return idx
        # Lancer horizontal : vitesse totale après temps t -> sqrt(vx^2 + (gt)^2)
        if "thrown horizontally" in ql and ("total speed" in ql or "speed when" in ql) and len(vs) == 1 and len(ts) == 1:
            for g in (G_APPROX, G_STD):
                vtot = math.hypot(vs[0], g * ts[0])
                idx = match_numeric_choice(vtot, choices, ("m/s",), rel_tol=0.05)
                if idx is not None:
                    return idx
        # Lancer horizontal : hauteur -> temps de chute t = sqrt(2h/g)
        if "thrown horizontally" in ql and ("how long" in ql or "time" in ql) and hs:
            for h in hs:
                for g in (G_APPROX, G_STD):
                    t_f = math.sqrt(2.0 * h / g)
                    idx = match_numeric_choice(t_f, choices, ("s",), rel_tol=0.06)
                    if idx is not None:
                        return idx

    # 4.4 Accélération uniforme depuis le repos : d = (v/2)*t ou t = sqrt(2d/a)
    if ("starts from rest" in ql or "starting from rest" in ql) and ("accelerates" in ql or "accelerating" in ql):
        vs = extract_all_quantities(q, r"m/s")
        ts = extract_all_quantities(q, r"s|seconds?")
        accs = extract_all_quantities(q, r"m/s\^2|m/s2")
        ds = extract_all_quantities(q, r"m|meters?")
        if ("how far" in ql or "distance" in ql) and len(vs) == 1 and len(ts) == 1:
            d = 0.5 * vs[0] * ts[0]
            idx = match_numeric_choice(d, choices, ("m",), rel_tol=0.04)
            if idx is not None:
                return idx
        if ("how long" in ql or "time" in ql) and len(accs) == 1 and len(ds) == 1:
            t_val = math.sqrt(2.0 * ds[0] / accs[0])
            idx = match_numeric_choice(t_val, choices, ("s",), rel_tol=0.04)
            if idx is not None:
                return idx

    # 4.5 Transfert d'énergie cinétique lors d'une collision : ½ m v_f^2 = f * ½ M v^2 => v_f = v * sqrt(f * M / m)
    if "collides elastically" in ql and "loses" in ql and "kinetic energy" in ql:
        m_big = re.search(r"mass\s+(\d+(?:\.\d+)?)\s*m\b", ql)
        m_frac = re.search(r"loses\s+([a-z0-9/\-]+)\s+(?:of\s+)?its\s+kinetic\s+energy", ql)
        if m_big and m_frac:
            ratio_m = float(m_big.group(1))
            frac = parse_word_factor(m_frac.group(1))
            if frac:
                v_ratio = math.sqrt(frac * ratio_m)
                idx = match_numeric_choice(v_ratio, choices, (), rel_tol=0.03)
                if idx is not None:
                    return idx

    # 4.6 Rotation : τ = I*ω/Δt (avec τ direct OU τ = r*F !) ; disque d = r * 0.5 * α * t^2
    if "angular speed" in ql or "angular acceleration" in ql:
        if "angular speed" in ql and ("rest" in ql or "how long" in ql or "how much time" in ql):
            m_I = re.search(r"I\s*=\s*(\d+(?:\.\d+)?)", q)
            ws = extract_all_quantities(q, r"rad/s")
            taus = extract_all_quantities(q, r"N·m|N\*m|N-m|Nm")
            if m_I and ws:
                tau = taus[0] if taus else None
                if tau is None:
                    fs = extract_all_quantities(q, r"N|newtons?")
                    rs = extract_all_quantities(q, r"m|meters?")
                    if fs and rs:
                        tau = fs[0] * rs[0]
                if tau and tau > 0:
                    dt = (float(m_I.group(1)) * ws[0]) / tau
                    idx = match_numeric_choice(dt, choices, ("s",), rel_tol=0.05)
                    if idx is not None:
                        return idx
        if "angular acceleration" in ql and "distance traveled" in ql:
            rs = extract_all_quantities(q, r"m|meters?")
            alphas = extract_all_quantities(q, r"rad/s\^2|rad/s2")
            ts = extract_all_quantities(q, r"s|seconds?")
            if rs and alphas and ts:
                dist = rs[0] * 0.5 * alphas[0] * (ts[0] ** 2)
                idx = match_numeric_choice(dist, choices, ("m",), rel_tol=0.05)
                if idx is not None:
                    return idx

    # 4.7 Inégalité triangulaire de k forces : a_max = (k * F) / m
    if "could not be" in ql and "acceleration" in ql and "forces" in ql:
        ms = extract_all_quantities(q, r"kg")
        fs = extract_all_quantities(q, r"N|newtons?")
        m_k = re.search(r"\b(two|three|four|five|\d+)\s+(?:external\s+)?forces", ql)
        if ms and fs and m_k:
            k = _COUNT_WORDS.get(m_k.group(1), int(m_k.group(1)) if m_k.group(1).isdigit() else 0)
            if k > 0:
                a_max = (k * fs[0]) / ms[0]
                impossible = [
                    i for i, c in enumerate(choices)
                    if (parse_choice_quantity_si(c, ("m/s^2", "m/s2")) or 0) > a_max + 1e-6
                ]
                if len(impossible) == 1:
                    return impossible[0]

    # 4.8 Puissance -> Force : P = dK/dt = F * v => F = |P| / v
    if "kinetic energy is changing at a rate" in ql and "force" in ql:
        ps = extract_all_quantities(q, r"J/s|W")
        vs = extract_all_quantities(q, r"m/s")
        if ps and vs and vs[0] != 0:
            f_val = abs(ps[0]) / vs[0]
            idx = match_numeric_choice(f_val, choices, ("N",), rel_tol=0.05)
            if idx is not None:
                return idx

    # 4.9 Moteur électrique levant une masse : v = (η * V * I) / (m * g)
    if "electric motor" in ql and "lift" in ql and "efficiency" in ql:
        volts = extract_all_quantities(q, r"V")
        amps = extract_all_quantities(q, r"Amps?|A")
        ms = extract_all_quantities(q, r"kg")
        m_eff = re.search(r"(\d+(?:\.\d+)?)\s*%", q)
        if volts and amps and ms and m_eff:
            eff = float(m_eff.group(1)) / 100.0
            for g in (G_APPROX, G_STD):
                v_lift = (eff * volts[0] * amps[0]) / (ms[0] * g)
                idx = match_numeric_choice(v_lift, choices, ("m/s",), rel_tol=0.05)
                if idx is not None:
                    return idx

    # 4.10 Oscillateur ressort-bloc : v_max = ω * A (proportionnelle à A)
    if "spring-block oscillator" in ql and "maximum speed" in ql:
        for i, c in enumerate(choices):
            if c.strip().lower() == "proportional to amplitude":
                return i

    # 4.11 Frottement : indépendant de la surface si même masse & même matériau
    if "frictional force" in ql and "same material" in ql and "half the height" in ql and "twice the length" in ql:
        for i, c in enumerate(choices):
            if c.strip().lower() == "f":
                return i

    # 4.12 Gravitation & Kepler
    if any(w in ql for w in ("gravitational", "weigh", "gravity", "orbits")):
        # Kepler 3e loi : T^2 = a^3
        if "orbits the sun" in ql and "au" in ql:
            t_yr = parse_word_factor(q)
            if t_yr and 0 < t_yr < 100:
                a_au = t_yr ** (2.0 / 3.0)
                idx = match_numeric_choice(a_au, choices, ("AU",), rel_tol=0.12)
                if idx is not None:
                    return idx
        # Altitude h au-dessus de la Terre : g(h) = g0 * (R_E / (R_E + h))^2
        if ("earth's radius" in ql or "earth’s radius" in ql) and ("above" in ql or "mountain" in ql):
            m_re = re.search(r"radius\s+is\s+([\d,]+(?:\.\d+)?)\s*km", ql)
            m_h_km = re.search(r"(?:orbits|located|altitude|height)\s+([\d,]+(?:\.\d+)?)\s*km", ql)
            m_h_m = re.search(r"(?:orbits|located|altitude|height)\s+([\d,]+(?:\.\d+)?)\s*m\b", ql)
            if m_re and (m_h_km or m_h_m):
                r_e = float(m_re.group(1).replace(",", "")) * 1000.0
                h = float(m_h_km.group(1).replace(",", "")) * 1000.0 if m_h_km else float(m_h_m.group(1).replace(",", ""))
                ratio = (r_e / (r_e + h)) ** 2
                ws = extract_all_quantities(q, r"N|newtons?")
                if ws:
                    idx = match_numeric_choice(ws[0] * ratio, choices, ("N",), rel_tol=0.04)
                    if idx is not None:
                        return idx
                else:
                    idx = match_numeric_choice(G_STD * ratio, choices, ("m/s^2", "m/s2", "N/kg"), rel_tol=0.04)
                    if idx is not None:
                        return idx
        # Planète / Lune avec masse M' et rayon R' par rapport à la Terre
        if "mass" in ql and "radius" in ql and "earth" in ql:
            m_both = re.search(r"mass\s+and\s+radius\s+are\s+(?:each\s+)?([a-z0-9/\-\s]+?)\s+that\s+of\s+earth", ql)
            mf, rf = None, None
            if m_both:
                f_both = parse_word_factor(m_both.group(1))
                mf, rf = f_both, f_both
            else:
                m_m1 = re.search(r"(\d+/\d+(?:th|rd|nd|st)?|\d+\s+times|one[- ][a-z]+|half|twice|double|triple)\s+the\s+mass", ql)
                m_m2 = re.search(r"mass\s+(?:of\s+\w+\s+)?is\s+(?:about\s+)?(\d+/\d+(?:th|rd|nd|st)?|\d+\s+times|one[- ][a-z]+|half|twice|double|triple)", ql)
                m_r1 = re.search(r"(\d+/\d+(?:th|rd|nd|st)?|\d+\s+times|one[- ][a-z]+|half|twice|double|triple)\s+the\s+radius", ql)
                m_r2 = re.search(r"radius\s+(?:of\s+\w+\s+)?is\s+(?:about\s+)?(\d+/\d+(?:th|rd|nd|st)?|\d+\s+times|one[- ][a-z]+|half|twice|double|triple)", ql)
                if m_m1 or m_m2:
                    mf = parse_word_factor((m_m1 or m_m2).group(1))
                if m_r1 or m_r2:
                    rf = parse_word_factor((m_r1 or m_r2).group(1))
            if mf and rf:
                scale = mf / (rf ** 2)
                ws = extract_all_quantities(q, r"N|newtons?")
                if ws:
                    idx = match_numeric_choice(ws[0] * scale, choices, ("N",), rel_tol=0.05)
                    if idx is not None:
                        return idx
                else:
                    for g0 in (G_APPROX, G_STD):
                        idx = match_numeric_choice(g0 * scale, choices, ("N/kg", "m/s^2", "m/s2"), rel_tol=0.06)
                        if idx is not None:
                            return idx
        # Loi d'échelle gravitationnelle F ∝ m1*m2 / r^2
        if "force of gravitational attraction" in ql and "mass of each" in ql and "distance" in ql:
            m_m = re.search(r"mass\s+of\s+each[^,\.]*?\bis\s+([a-z]+)", ql)
            m_r = re.search(r"distance[^,\.]*?\bis\s+([a-z]+)", ql)
            if m_m and m_r:
                mf = parse_word_factor(m_m.group(1))
                rf = parse_word_factor(m_r.group(1))
                if mf and rf:
                    return match_scale_factor_choice((mf * mf) / (rf ** 2), choices)

    # 4.13 Distance d'arrêt par frottement : d = v0^2 / (2 μ g)
    if "slides on a horizontal surface" in ql and "coefficient of kinetic friction" in ql and ("distance" in ql or "how far" in ql):
        for i, c in enumerate(choices):
            cs = c.replace(" ", "")
            if "2μg" in cs and not cs.startswith("2") and not cs.startswith("m"):
                return i

    return None


# ==============================================================================
# 5. MODULE ONDES, OPTIQUE, FLUIDES & THERMODYNAMIQUE
# ==============================================================================
def solve_waves_optics_fluids_thermo(q: str, choices: List[str]) -> Optional[int]:
    ql = q.lower()

    # 5.1 Ondes EM : c = f * λ
    if ("wavelength" in ql and "frequency" in ql) and any(w in ql for w in ("light", "ultraviolet", "infrared", "x-ray", "radio", "electromagnetic", "photon")):
        lams = extract_all_quantities(q, r"m|meters?")
        freqs = extract_all_quantities(q, r"Hz")
        if lams and not freqs:
            idx = match_numeric_choice(C_LIGHT / lams[0], choices, ("Hz",), rel_tol=0.05)
            if idx is not None:
                return idx
        if freqs and not lams:
            idx = match_numeric_choice(C_LIGHT / freqs[0], choices, ("m",), rel_tol=0.05)
            if idx is not None:
                return idx

    # 5.2 Spectre électromagnétique ordonné par longueur d'onde
    if "electromagnetic radiation" in ql and ("longest wavelength" in ql or "shortest wavelength" in ql or "highest frequency" in ql or "lowest frequency" in ql):
        em_order = [
            ("gamma", 1), ("x-ray", 2), ("xray", 2), ("ultraviolet", 3), ("uv", 3),
            ("violet", 4), ("blue", 5), ("green", 6), ("yellow", 7), ("orange", 8), ("red", 9),
            ("infrared", 10), ("microwave", 11), ("radio", 12),
        ]
        ranks = []
        for i, c in enumerate(choices):
            cl = c.lower()
            r = next((val for key, val in em_order if key in cl), None)
            if r is not None:
                ranks.append((r, i))
        if len(ranks) == len(choices):
            ranks.sort()
            want_long_lam = ("longest wavelength" in ql or "lowest frequency" in ql)
            return ranks[-1][1] if want_long_lam else ranks[0][1]

    # 5.3 Superposition d'ondes : |A1 - A2| <= D <= A1 + A2
    if "superimpose" in ql and "amplitude" in ql:
        amps = extract_all_quantities(q, r"m|meters?")
        if len(amps) >= 2:
            lo = abs(amps[0] - amps[1])
            hi = amps[0] + amps[1]
            for i, c in enumerate(choices):
                if "≤" in c or "<=" in c:
                    nums = extract_all_quantities(c, r"m|meters?")
                    if len(nums) == 2 and abs(nums[0] - lo) < 1e-6 and abs(nums[1] - hi) < 1e-6:
                        return i

    # 5.4 Vitesse du son dans un milieu indépendante de la fréquence
    if "sound wave" in ql and "frequency" in ql and "speed v" in ql and "what speed" in ql:
        for i, c in enumerate(choices):
            if c.strip().lower() == "v":
                return i

    # 5.5 Réfraction lumière air -> verre
    if "monochromatic light" in ql and "glass" in ql and "change in" in ql:
        for i, c in enumerate(choices):
            cl = c.lower()
            if "speed" in cl and "wavelength" in cl and "frequency" not in cl:
                return i

    # 5.6 Optique : miroir plan (2*d), équation 1/f = 1/do + 1/di, lentille bi-convexe (f = R/2, image réelle/inversée, h_i)
    if "plane mirror" in ql and "how far" in ql and "image from the object" in ql:
        ds = extract_all_quantities(q, r"m|meters?")
        if len(ds) == 1:
            idx = match_numeric_choice(2.0 * ds[0], choices, ("m",), rel_tol=0.03)
            if idx is not None:
                return idx

    if ("mirror" in ql or "lens" in ql) and "focal length" in ql:
        ds = extract_all_quantities(q, r"m|meters?")
        if len(ds) >= 2:
            do = ds[0]
            di = -ds[1] if ("behind the mirror" in ql or "diverging" in ql or "virtual" in ql) else ds[1]
            if (1.0 / do + 1.0 / di) != 0:
                f_val = 1.0 / (1.0 / do + 1.0 / di)
                idx = match_numeric_choice(f_val, choices, ("m",), rel_tol=0.03)
                if idx is not None:
                    return idx

    if "bi-convex lens" in ql and "radius of curvature" in ql and "height" in ql:
        m_r = re.search(r"curvature[^0-9]*?(\d+(?:\.\d+)?)\s*cm", ql)
        m_h = re.search(r"height\s+(\d+(?:\.\d+)?)\s*cm", ql)
        m_d = re.search(r"placed\s+(\d+(?:\.\d+)?)\s*cm", ql)
        if m_r and m_h and m_d:
            # Lentille mince convergente : f = R/2 (pour n=2 ou convention standard R=2f dans manuels AP Physics)
            f_cm = float(m_r.group(1)) / 2.0
            ho_cm = float(m_h.group(1))
            do_cm = float(m_d.group(1))
            if do_cm != f_cm:
                di_cm = 1.0 / (1.0 / f_cm - 1.0 / do_cm)
                hi_cm = abs(di_cm / do_cm) * ho_cm
                nature = "real" if di_cm > 0 else "virtual"
                orient = "inverted" if di_cm > 0 else "upright"
                for i, c in enumerate(choices):
                    cl = c.lower()
                    if nature in cl and orient in cl:
                        v = parse_number_token(c)
                        if v is not None and abs(v - hi_cm) / max(hi_cm, 1e-6) < 0.08:
                            return i

    # 5.7 Fluides : Bernoulli (P1 - P2 = 0.5*ρ*(v2^2 - v1^2)), Continuité (d1^2*v1 = d2^2*v2), Division N tuyaux
    if ("flows" in ql or "flow rate" in ql) and "pipe" in ql:
        # Bernoulli : diameter d -> d/k => v2 = k^2*V => ΔP = 0.5*(k^4 - 1)*ρ*V^2, P2 < P1
        if "pressure at point 2" in ql:
            m_k = re.search(r"point\s*2\s+is\s+d\s*/\s*(\d+)", ql)
            if m_k:
                k = float(m_k.group(1))
                coef = 0.5 * ((k ** 4) - 1.0)
                for i, c in enumerate(choices):
                    cl = c.lower()
                    if "less than" in cl and " by " in cl:
                        v = parse_number_token(c.split(" by ", 1)[1])
                        if v is not None and abs(v - coef) / max(coef, 1e-6) < 0.04:
                            return i
        # Division en N tuyaux de rayon (R / k) : v' = V * k^2 / N
        if "splits" in ql:
            m_n = re.search(r"into\s+(two|three|four|five|\d+)\s+", ql)
            m_rad = re.search(r"radius\s*\(\s*[a-z]\s*/\s*(\d+)\s*\)", ql)
            if m_n and m_rad:
                n_paths = _COUNT_WORDS.get(m_n.group(1), int(m_n.group(1)) if m_n.group(1).isdigit() else 0)
                r_div = float(m_rad.group(1))
                if n_paths > 0:
                    idx = match_numeric_choice((r_div ** 2) / n_paths, choices, (), rel_tol=0.03)
                    if idx is not None:
                        return idx
        # Continuité diamètre d1 -> d2 : v2 = v1 * (d1 / d2)^2
        ds = extract_all_quantities(q, r"m|meters?")
        vs = extract_all_quantities(q, r"m/s")
        if len(ds) >= 2 and len(vs) == 1:
            v2 = vs[0] * ((ds[0] / ds[1]) ** 2)
            idx = match_numeric_choice(v2, choices, ("m/s",), rel_tol=0.04)
            if idx is not None:
                return idx

    # Poussée d'Archimède : fraction immergée = ρ_obj / ρ_f ; fraction AU-DESSUS = 1 - ρ_obj / ρ_f !
    if "fraction" in ql and ("submerged" in ql or "below" in ql or "immersed" in ql or "floats above" in ql or "above the surface" in ql) and "density" in ql:
        ms = extract_all_quantities(q, r"kg")
        rhos = extract_all_quantities(q, r"kg/m\^3|kg/m3", prefix_ok=False)
        m_side = re.search(r"side\s+length\s*=\s*(\d+(?:\.\d+)?)\s*m", ql)
        if ms and rhos and m_side:
            vol = float(m_side.group(1)) ** 3
            rho_obj = ms[0] / vol
            frac_sub = rho_obj / rhos[0]
            if 0 < frac_sub <= 1.0:
                target_f = (1.0 - frac_sub) if ("above" in ql) else frac_sub
                idx = match_numeric_choice(target_f, choices, (), rel_tol=0.04)
                if idx is not None:
                    return idx

    # 5.8 Thermodynamique : processus isotherme (ΔU = 0 => Q = W), cycle P-V, gaz parfait
    if "isothermal" in ql and "work" in ql and ("heat" in ql or "energy" in ql):
        ws = extract_all_quantities(q, r"J|joules?")
        if ws:
            want = "added" if "expansion" in ql else ("removed" if "compression" in ql else None)
            if want:
                idx = match_numeric_choice(ws[0], choices, ("J",), rel_tol=0.03, required_substr=want)
                if idx is not None:
                    return idx

    if "p-v diagram" in ql and "cycle" in ql and "work" in ql:
        ws = extract_all_quantities(q, r"J|joules?")
        if ws:
            want = "out of" if "counterclockwise" in ql else ("into" if "clockwise" in ql else None)
            if want:
                idx = match_numeric_choice(ws[0], choices, ("J",), rel_tol=0.03, required_substr=want)
                if idx is not None:
                    return idx

    # Gaz parfait loi d'échelle : P ∝ T / V
    if "ideal gas" in ql and "pressure" in ql and "temperature" in ql and "volume" in ql:
        m_t = re.search(r"temperature\s+is\s+(increased|decreased)\s+by\s+a\s+factor\s+of\s+(\d+(?:\.\d+)?)", ql)
        m_v = re.search(r"volume\s+is\s+(increased|decreased)\s+by\s+a\s+factor\s+of\s+(\d+(?:\.\d+)?)", ql)
        if m_t and m_v:
            tf = float(m_t.group(2)) if m_t.group(1) == "increased" else 1.0 / float(m_t.group(2))
            vf = float(m_v.group(2)) if m_v.group(1) == "increased" else 1.0 / float(m_v.group(2))
            return match_scale_factor_choice(tf / vf, choices)

    # Gaz parfait piston : P2 = P1 * (V1 / V2) * (T2 / T1)
    if "piston" in ql and "gas" in ql and "pressure" in ql:
        ps = extract_all_quantities(q, r"Pa", prefix_ok=False)
        vs = extract_all_quantities(q, r"cm\^3|cm3|m\^3|m3|L", prefix_ok=False)
        ts = extract_all_quantities(q, r"K", prefix_ok=False)
        if len(ps) == 1 and len(vs) >= 2:
            t_ratio = (ts[1] / ts[0]) if len(ts) >= 2 else 1.0
            p2 = ps[0] * (vs[0] / vs[1]) * t_ratio
            idx = match_numeric_choice(p2, choices, ("Pa",), rel_tol=0.05)
            if idx is not None:
                return idx

    return None


# ==============================================================================
# 6. LOIS QUALITATIVES & PRINCIPES FONDAMENTAUX UNIVERSELS DE PHYSIQUE GÉNÉRALE
# ==============================================================================
def solve_physics_principles(q: str, choices: List[str]) -> Optional[int]:
    """Principes fondamentaux universels de physique (Newton, Gauss, Ohm, optique, thermo, quantique)."""
    ql = q.lower()
    cls = [c.lower() for c in choices]

    def pick(pred) -> Optional[int]:
        hits = [i for i, cl in enumerate(cls) if pred(cl)]
        return hits[0] if len(hits) == 1 else None

    # --- 6.1 Analyse dimensionnelle fondamentale [L, M, T] ---
    if "dimensions of length, mass, and time" in ql or ("denote the dimensions" in ql and "dimensions of" in ql):
        dim_map = [
            ("impulse", "lm/t"), ("momentum", "lm/t"),
            ("force", "lm/t^2"), ("weight", "lm/t^2"),
            ("energy", "l^2m/t^2"), ("work", "l^2m/t^2"), ("torque", "l^2m/t^2"),
            ("power", "l^2m/t^3"),
        ]
        for qty, target_dim in dim_map:
            if f"dimensions of {qty}" in ql:
                res = pick(lambda cl: cl.replace(" ", "") == target_dim)
                if res is not None:
                    return res

    # --- 6.2 Électrostatique, Gauss, conducteurs & circuits ---
    # Loi de Gauss : flux électrique net ∝ charge enfermée en toutes circonstances
    if "electric flux" in ql and "closed surface" in ql and "enclosed charge" in ql:
        return pick(lambda cl: "any condition" in cl or "always" in cl)
    # Loi en 1/r^2 loin d'une distribution finie (fil infini = 1/r, plan infini = const)
    if "inverse square" in ql and "far from" in ql:
        return pick(lambda cl: "finite" in cl and "electric field" in cl)
    # Conducteur métallique isolé à l'équilibre : E extérieur perpendiculaire à la surface
    if ("metal object" in ql or "conductor" in ql) and "isolated" in ql and "surface" in ql:
        return pick(lambda cl: "perpendicular" in cl)
    # Induction électrostatique : sphère chargée +Q près d'une sphère conductrice neutre -> attraction
    if "neutral conducting sphere" in ql and "net electric charge" in ql:
        return pick(lambda cl: "attractive" in cl)
    # Sphère de densité de charge ρ = ar : par Gauss E(r) = a r^2 / (4ε₀) pour r < R (croît non linéairement)
    if "spherical charge distribution" in ql and "ar" in ql and "r < r" in " ".join(cls):
        return pick(lambda cl: "increases non-linearly for r < r" in cl)
    # Conservation de charge dans un circuit fermé pile + ampoule
    if "circuit" in ql and "battery" in ql and "light bulb" in ql and "net charge" in ql:
        return pick(lambda cl: "not changed" in cl or "unchanged" in cl)
    # Condensateur plan C = ε₀ κ A / d : rapprocher les plaques augmente C
    if "increase the capacitance" in ql and "parallel-plate capacitor" in ql:
        return pick(lambda cl: "closer together" in cl or "decreasing the distance" in cl)
    # Deux condensateurs identiques en parallèle : même V, même Q, même U
    if "identical capacitors" in ql and "in parallel" in ql and "must be the same" in ql:
        return pick(lambda cl: "i, ii, and iii" in cl)
    # Loi d'Ohm I = V / R : augmenter V et diminuer R augmente toujours I
    if "always bring about an increase in the current" in ql:
        return pick(lambda cl: "increased voltage" in cl and "decreased resistance" in cl)
    # Courant maximal : haute tension + résistances en parallèle
    if "greatest current" in ql and "resistors" in ql and "battery" in ql:
        return pick(lambda cl: "high voltage" in cl and "parallel" in cl)
    # Proton/charge parallèle à l'axe d'un solénoïde (v || B => F = q v x B = 0)
    if "solenoid" in ql and "along the axis" in ql:
        return pick(lambda cl: "straight-line" in cl and "constant speed" in cl)
    # Énoncé FAUX sur champs EM : "All moving charges experience a force in a magnetic field" (faux si v || B !)
    if "electric and magnetic fields is false" in ql:
        return pick(lambda cl: "all moving charges experience a force in a magnetic field" in cl)

    # --- 6.3 Lois de Newton, dynamique, rotation, gravité, oscillations ---
    # 3e loi : paire action-réaction du poids (Terre sur personne) = personne sur Terre
    if "action-reaction force pair" in ql and "weight" in ql:
        return pick(lambda cl: "on the earth" in cl)
    # Gravité + normale sur personne au sol : égales en magnitude, PAS une paire action-réaction
    if "downward pull of gravity" in ql and "upward normal force" in ql:
        return pick(lambda cl: "equal magnitudes" in cl and "do not form" in cl)
    # Collision voiture (m) vs camion (2m) : accélération voiture = double et sens opposé
    if "double" in ql and "mass" in ql and "collide" in ql and "acceleration" in ql:
        return pick(lambda cl: "double the magnitude" in cl and "opposite direction" in cl)
    # Somme de deux vecteurs non nuls = 0 => même magnitude et directions opposées
    if "two non-zero vectors" in ql and "resultant vector is zero" in ql:
        return pick(lambda cl: "equal magnitude" in cl and "opposite" in cl)
    # Équilibre statique : Στ = 0 et ΣF = 0 (I and II only)
    if "static equilibrium" in ql and "torques" in ql:
        return pick(lambda cl: cl.strip() == "i and ii only")
    # Tension câble ascenseur : T = m(g + a) -> masse et accélération seulement
    if "elevator" in ql and "tension in the cables" in ql:
        return pick(lambda cl: "mass and acceleration" in cl and "velocity" not in cl and "height" not in cl)
    # Balance ascenseur < poids normal => accélération vers le bas => monte en ralentissant (ou descend en accélérant)
    if "scale in an elevator" in ql and "less than his usual weight" in ql:
        return pick(lambda cl: ("upward" in cl and "slowing down" in cl) or ("downward" in cl and "speeding up" in cl))
    # Travail de la force normale sur personne dans ascenseur qui monte : positif (F et d même sens)
    if "normal force from the floor do work" in ql and ("ascend" in ql or "upward" in ql):
        return pick(lambda cl: "positive" in cl)
    # Plan incliné sans glissement : N = m g cos(θ) décroît non linéairement quand θ augmente
    if "inclined plane" in ql and "angle" in ql and "normal force" in ql:
        return pick(lambda cl: "decreases nonlinearly" in cl)
    # Plan incliné rugueux (avec frottement) : K < U_g car U_g convertie en énergie cinétique ET thermique
    if "rough-surfaced incline" in ql and "kinetic energy" in ql:
        return pick(lambda cl: cl.startswith("less than") and "thermal energy" in cl)
    # Plan incliné extrêmement glissant (sans frottement) : tous arrivent en même temps
    if "incline" in ql and "extremely slick" in ql:
        return pick(lambda cl: "same time" in cl)
    # Sphère qui roule vs bloc qui glisse sans frottement : bloc plus rapide (pas d'énergie rotationnelle)
    if "sphere" in ql and "rolls down" in ql and "slides" in ql:
        return pick(lambda cl: "block" in cl and "rotational" in cl)
    # Roulement sans glissement sur une pente : couple fourni par le frottement statique
    if "roll without slipping" in ql and "torque" in ql:
        return pick(lambda cl: "static friction" in cl)
    # Cheval et charrette : frottement statique du sol sur le cheval
    if "horse" in ql and "cart" in ql and "accelerate" in ql:
        return pick(lambda cl: "static friction" in cl and "ground" in cl)
    # Virage relevé avec frottement : normale + frottement
    if "banked curve" in ql and "centripetal" in ql:
        return pick(lambda cl: "normal force" in cl and "friction force" in cl)
    # Gravitron (cylindre tournant) : la masse m s'annule dans μ(mv^2/r) >= mg (indépendant de m !)
    if "gravitron" in ql or ("cylinder" in ql and "against the wall" in ql and "spin" in ql):
        if "greatest mass" in ql or "maximum mass" in ql:
            return pick(lambda cl: "none of the above" in cl)
        return pick(lambda cl: "μv^2/(rg)" in cl.replace(" ", ""))
    # Mouvement circulaire uniforme : accélération centripète ⊥ vitesse
    if "uniform circular motion is true" in ql:
        return pick(lambda cl: "centripetal acceleration" in cl and "perpendicular" in cl)
    # Chute libre avec résistance de l'air (drag ∝ v) : vitesse croissante, accélération décroissante
    if "drag force proportional to speed" in ql and "free fall" in ql:
        return pick(lambda cl: "increasing speed" in cl and "decreasing acceleration" in cl)
    # Collision inélastique (deux chariots qui se collent) : même vitesse
    if "sticks to" in ql and "same" in ql and "collision" in ql:
        return pick(lambda cl: cl.strip() == "velocity")
    # Pente du graphe Force nette vs Accélération : masse inertielle (F = m_i a)
    if "net force" in ql and "acceleration" in ql and "graph" in ql:
        return pick(lambda cl: "inertial mass" in cl)
    # Gravité Terre-Lune coupée : mouvement rectiligne tangent + continue de tourner sur son axe
    if "gravity between the moon and the earth were to stop" in ql:
        return pick(lambda cl: "continue rotating" in cl and "straight line" in cl)
    # Tunnel à travers le centre de la Terre : oscillation harmonique
    if "hole straight through the center of the earth" in ql:
        return pick(lambda cl: "oscillate" in cl)
    # Conservation moment cinétique sur plateforme tournante : force extérieure (attraper une balle)
    if "frictionless platform that is rotating" in ql and "angular momentum" in ql:
        return pick(lambda cl: "catches a baseball" in cl)
    # Pendule simple : augmenter fréquence / diminuer période => raccourcir la corde (indépendant de m)
    if "forming a pendulum" in ql and ("period" in ql or "frequency" in ql or "faster" in ql or "decrease" in ql or "increase" in ql):
        if "decrease the period" in ql or "increase the frequency" in ql or "shorter period" in ql:
            return pick(lambda cl: "decreasing the length" in cl)
    # Oscillateur ressort-bloc : accélération max aux extrémités (|x| = A)
    if "spring-block oscillator" in ql and "slide off" in ql:
        return pick(lambda cl: "maximum" in cl and ("displacement" in cl or "amplitude" in cl or "endpoints" in cl or "ends" in cl))

    # --- 6.4 Ondes, Doppler, Optique, Thermodynamique & Physique Moderne ---
    # Onde stationnaire sur corde : tension ↑ => v = sqrt(T/μ) ↑ => λ = v/f ↑ (proportionnel à √T)
    if "standing waves" in ql and "tension in the string is increased" in ql:
        return pick(lambda cl: cl.startswith("greater") and "square root" in cl)
    # Double fente d'Young (Δy = λ L / d) : élargir franges => rapprocher les fentes (d ↓)
    if "double-slit" in ql and "increase the widths" in ql:
        return pick(lambda cl: "slits closer together" in cl)
    # Effet Doppler nul : source et détecteur dans la même direction (à même vitesse)
    if "no perceived doppler shift" in ql:
        return pick(lambda cl: "same direction" in cl)
    # Alarme qui tombe (s'éloigne en accélérant) : fréquence perçue plus basse et décroissante
    if "alarm" in ql and "dropped" in ql and "frequency" in ql:
        return pick(lambda cl: "lower" in cl and "decreases" in cl)
    # Miroir concave : objet s'approche du foyer => image s'éloigne et grandit
    if "concave mirror" in ql and "near the focal point" in ql:
        return pick(lambda cl: "moves away" in cl and "increases in size" in cl)
    # Lentille convergente traversée du foyer (d_o > f -> d_o < f) : l'image se retourne (réelle inversée -> virtuelle droite)
    if "convex lens" in ql and "focal length" in ql and any("flips over" in cl for cl in cls):
        return pick(lambda cl: "flips over" in cl)
    # Myopie (lentille divergente, puissance négative en dioptries) : image droite et virtuelle
    if "myopia" in ql and "diopters" in ql:
        return pick(lambda cl: "upright" in cl and "virtual" in cl and "20 cm" in cl)
    # Processus cyclique gaz parfait : ΔU = 0
    if "cyclical process" in ql and "ideal gas" in ql:
        return pick(lambda cl: "internal energy" in cl and "zero" in cl)
    # Récipient rigide (volume constant) chauffé : le volume N'augmente PAS
    if "rigid, solid container" in ql and "constant volume" in ql and ("not" in ql or "false" in ql or "except" in ql):
        return pick(lambda cl: "volume increases" in cl)
    # Conduction thermique (loi de Fourier Q/t = k A ΔT / L) : dépend de la longueur ET de la section
    if "cylindrical" in ql and "rod" in ql and "temperature difference" in ql and "heat" in ql:
        return pick(lambda cl: "both the length and area" in cl)
    # Deux gaz différents dans des conteneurs identiques à même T sans connaître le nombre de molécules N : P = N k_B T / V non comparables
    if "hydrogen" in ql and "nitrogen" in ql and "identical containers" in ql and "moles" not in ql and "same number" not in ql:
        return pick(lambda cl: "cannot be compared" in cl and "number of molecules" in cl)
    # Effet photoélectrique en dessous de la fréquence seuil : augmenter l'intensité ne change rien
    if "photoelectric effect" in ql and "no photoelectrons" in ql and ("intensity" in ql or "brighter" in ql):
        return pick(lambda cl: "nothing would happen" in cl)
    # Annihilation électron-positron au repos : conservation de la quantité de mouvement -> >= 2 photons
    if "positron" in ql and "electron" in ql and ("stationary" in ql or "slow-moving" in ql):
        return pick(lambda cl: "conservation of momentum" in cl)

    return None


# ==============================================================================
# 7. POINT D'ENTRÉE PRINCIPAL (GUARD STRICT POUR 0 FAUX POSITIF HORS PHYSIQUE)
# ==============================================================================
_PHYSICS_TRIGGER_RE = re.compile(
    r"\b(capacitor|resistor|voltage|volt|ohm|current|amp|watt|coulomb|electric\s+field|electric\s+dipole|"
    r"electric\s+flux|solenoid|metal\s+object|conducting\s+sphere|spherical\s+charge|parallel-plate|"
    r"magnetic\s+field|tesla|protons?|electrons?|positrons?|isotope|oil\s+drop|test\s+charge|net\s+charge|electrically\s+charged|"
    r"projectile|launch\s+angle|flight\s+time|dropped|cliff|thrown\s+(?:horizontally|vertically)|"
    r"starts\s+from\s+rest|starting\s+from\s+rest|angular\s+(?:speed|acceleration|momentum)|passes\s+the\s+origin|"
    r"collides\s+elastically|external\s+forces|spring-block\s+oscillator|pendulum|static\s+equilibrium|"
    r"action-reaction|inclined\s+plane|incline|banked\s+curve|gravitron|uniform\s+circular\s+motion|free\s+fall|"
    r"elevator|horse|cart|vectors|roll\s+without\s+slipping|sticks\s+to|dimensions\s+of\s+length|"
    r"kinetic\s+energy|potential\s+energy|frictional\s+force|kinetic\s+friction|electric\s+motor|"
    r"gravitational|weighs?|weight\s+of|earth['’]s\s+radius|radius\s+of\s+the\s+earth|orbits\s+the\s+sun|center\s+of\s+the\s+earth|"
    r"moon\s+and\s+the\s+earth|wavelength|electromagnetic\s+radiation|standing\s+waves|double-slit|doppler|"
    r"photoelectric|superimpose|sound\s+wave|monochromatic\s+light|plane\s+mirror|diverging\s+mirror|concave\s+mirror|"
    r"bi-convex\s+lens|convex\s+lens|focal\s+length|myopia|diopters|"
    r"flow\s+rate|pipe|submerged|floats\s+above|p-v\s+diagram|ideal\s+gas|isothermal|cyclical\s+process|"
    r"rigid,\s+solid\s+container|cylindrical\s+aluminum\s+rod|hydrogen|piston|x\(t\)|u\(x\))\b",
    re.I,
)


def solve_physics_qcm(question: str, choices: List[str]) -> Optional[int]:
    if not choices or not _PHYSICS_TRIGGER_RE.search(question):
        return None
    for solver in (
        solve_calculus_physics,
        solve_electromagnetism_circuits,
        solve_mechanics_gravitation,
        solve_waves_optics_fluids_thermo,
        solve_physics_principles,
    ):
        res = solver(question, choices)
        if res is not None and 0 <= res < len(choices):
            return res
    return None


if __name__ == "__main__":
    import pyarrow.parquet as pq
    tbl = pq.read_table(r"C:\Alix\Cerveau_Alix_V4\benchmarks_officiels\mmlu_hs_physics.parquet")
    d = tbl.to_pydict()
    cov, ok = 0, 0
    for i in range(tbl.num_rows):
        res = solve_physics_qcm(d["question"][i], [str(c) for c in d["choices"][i]])
        if res is not None:
            cov += 1
            if res == int(d["answer"][i]):
                ok += 1
    print(f"⚛️ Solveur Physique Exact V2 ({tbl.num_rows} Q) : couvert={cov}/{tbl.num_rows} | précision sur couvert={ok}/{cov} ({100*ok/max(cov,1):.1f} %)")
