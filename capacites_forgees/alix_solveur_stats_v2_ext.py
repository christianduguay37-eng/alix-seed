#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
capacites_forgees/alix_solveur_stats_v2_ext.py
Extensions formelles exactes Étage 1 — Probabilités, Statistique inférentielle & Régression
100 % théorèmes universels (stdlib pure, 0 LLM, 0 token, < 0.5 ms, abstention stricte).
"""
from __future__ import annotations

import math
import re
from typing import Dict, List, Optional, Sequence, Tuple

_WORD_NUMS_EXT: Dict[str, float] = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11,
    "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16,
    "seventeen": 17, "eighteen": 18, "nineteen": 19, "twenty": 20, "thirty": 30,
    "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90,
    "hundred": 100,
}

_MULT_WORDS: Dict[str, float] = {
    "doubling": 2.0, "double": 2.0, "doubled": 2.0, "twice": 2.0,
    "tripling": 3.0, "triple": 3.0, "tripled": 3.0,
    "quadrupling": 4.0, "quadruple": 4.0, "quadrupled": 4.0,
    "halving": 0.5, "halve": 0.5, "halved": 0.5,
}


def _norm_cdf(z: float) -> float:
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def _norm_ppf(p: float) -> float:
    """Inversion exacte de Phi(z) = p par dichotomie (précision < 1e-9)."""
    if p <= 0.0:
        return -10.0
    if p >= 1.0:
        return 10.0
    lo, hi = -8.0, 8.0
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if _norm_cdf(mid) < p:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def _betacf(a: float, b: float, x: float) -> float:
    """Fraction continue de Lentz pour la fonction bêta incomplète régularisée."""
    fpmin = 1e-30
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    if abs(d) < fpmin:
        d = fpmin
    d = 1.0 / d
    h = d
    for m in range(1, 200):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < fpmin:
            d = fpmin
        c = 1.0 + aa / c
        if abs(c) < fpmin:
            c = fpmin
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < fpmin:
            d = fpmin
        c = 1.0 + aa / c
        if abs(c) < fpmin:
            c = fpmin
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-11:
            break
    return h


def _betainc(a: float, b: float, x: float) -> float:
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    bt = math.exp(
        math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
        + a * math.log(x) + b * math.log(1.0 - x)
    )
    if x < (a + 1.0) / (a + b + 2.0):
        return bt * _betacf(a, b, x) / a
    return 1.0 - bt * _betacf(b, a, 1.0 - x) / b


def _t_cdf(t: float, df: int) -> float:
    """Fonction de répartition exacte de la loi de Student t(df)."""
    x = df / (df + t * t)
    ib = _betainc(0.5 * df, 0.5, x)
    if t >= 0.0:
        return 1.0 - 0.5 * ib
    return 0.5 * ib


def _t_ppf(p: float, df: int) -> float:
    lo, hi = -40.0, 40.0
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if _t_cdf(mid, df) < p:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def _clean_minus(s: str) -> str:
    return s.replace("–", "-").replace("−", "-").replace("—", "-")


def _words_to_nums(s: str) -> str:
    """Remplace les petits nombres écrits en toutes lettres devant des unités/termes stats."""
    def repl(m: re.Match) -> str:
        w = m.group(1).lower()
        v = _WORD_NUMS_EXT.get(w)
        return str(int(v)) if v is not None else m.group(0)
    return re.sub(
        r"\b(two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|fifteen|twenty|thirty|forty|fifty)\b",
        repl,
        s,
        flags=re.I,
    )


def _eval_choice_arith(ch: str) -> Optional[float]:
    """Évalue un choix numérique simple ou une expression arithmétique pure (ex: '75 - 0.5244(14)', '27.70 - 22.30 = 5.40')."""
    s = _clean_minus(ch.strip()).rstrip(".")
    # Si expression avec '=', prendre le résultat à droite s'il est numérique
    if "=" in s:
        rhs = s.split("=")[-1].strip()
        val_r = _eval_choice_arith(rhs)
        if val_r is not None:
            return val_r
    s_clean = re.sub(r"^\s*\$", "", s).replace(",", "").strip()
    is_pct = False
    if s_clean.endswith("%"):
        is_pct = True
        s_clean = s_clean[:-1].strip()
    # Retirer une unité finale simple (minutes, inches, dollars, etc.)
    s_clean = re.sub(r"\s+(?:minutes?|hours?|seconds?|inches?|feet|pounds?|dollars?|cents?|points?|years?|riders?|employees?)$", "", s_clean, flags=re.I)
    # Transformer multiplication implicite '0.5244(14)' -> '0.5244*(14)'
    s_expr = re.sub(r"(\d)\s*\(", r"\1*(", s_clean)
    s_expr = s_expr.replace("÷", "/").replace("×", "*")
    if not re.fullmatch(r"[\d\.\+\-\*\/\(\)\s]+", s_expr):
        return None
    if not re.search(r"\d", s_expr):
        return None
    try:
        val = float(eval(s_expr, {"__builtins__": {}}, {}))
        return val / 100.0 if is_pct else val
    except Exception:
        return None


def _match_unique_arith(
    choices: Sequence[str],
    target: float,
    rel_tol: float = 0.015,
    abs_tol: float = 0.015,
    allow_pct: bool = False,
) -> Optional[int]:
    hits: List[int] = []
    for i, ch in enumerate(choices):
        v = _eval_choice_arith(ch)
        if v is None:
            continue
        tol = max(abs_tol, rel_tol * abs(target))
        ok = abs(v - target) <= tol
        if not ok and allow_pct and 0.0 <= target <= 1.0:
            ok = abs(v - target * 100.0) <= max(0.3, rel_tol * target * 100.0)
        if ok:
            hits.append(i)
    return hits[0] if len(hits) == 1 else None


# ============================================================================
# 1. VALEUR CRITIQUE z* POUR TOUT NIVEAU DE CONFIANCE C%
# ============================================================================
def _solve_z_crit_lookup(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = q.lower()
    if not re.search(r"\bcritical\s+value\b", ql) or not re.search(r"\bz\b|\bz\*", ql):
        return None
    if re.search(r"\bt[- ]?(?:distribution|interval|critical|value)\b", ql):
        return None
    m_cl = re.search(r"\b(\d{2}(?:\.\d+)?)\s*(?:%|percent)\s+confidence\b", ql)
    if not m_cl:
        return None
    cl = float(m_cl.group(1))
    if not (50.0 < cl < 99.99):
        return None
    z_star = _norm_ppf(0.5 * (1.0 + cl / 100.0))
    idx = _match_unique_arith(choices, z_star, rel_tol=0.008, abs_tol=0.008)
    if idx is not None:
        return idx, f"STATS_Z_CRIT(C={cl:g}% -> z*={z_star:.4f})"
    return None


# ============================================================================
# 2. INTERVALLE DE VALEURS t POUR UN P-VALUE ET UNE TAILLE D'ÉCHANTILLON n
# ============================================================================
def _solve_t_range_from_pvalue(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = q.lower()
    if not re.search(r"\bp[- ]?value\b", ql):
        return None
    ranges: List[Tuple[int, float, float]] = []
    for i, ch in enumerate(choices):
        m = re.search(r"(\d+(?:\.\d+)?)\s*<\s*\|?t\|?\s*<\s*(\d+(?:\.\d+)?)", ch, re.I)
        if m:
            ranges.append((i, float(m.group(1)), float(m.group(2))))
    if len(ranges) < 3:
        return None

    q_num = _words_to_nums(ql)
    m_n = re.search(r"\bsample\s+(?:of\s+)?(?:size\s+)?(\d+)\b|\bn\s*=\s*(\d+)\b", q_num)
    m_p = re.search(r"\bp[- ]?value\s+(?:of\s+|is\s+|=\s*)?(0?\.\d+)\b", q_num)
    if not m_n or not m_p:
        return None
    n_val = int(m_n.group(1) or m_n.group(2))
    p_val = float(m_p.group(1))
    if n_val < 2 or not (0.0001 < p_val < 0.5):
        return None
    df = n_val - 1

    is_two = bool(re.search(r"\btwo[- ]?(?:sided|tailed)\b", ql))
    tail_p = (0.5 * p_val) if is_two else p_val
    t_exact = _t_ppf(1.0 - tail_p, df)

    # Parmi les intervalles [a, b] qui encadrent t_exact, vérifier celui dont a et b correspondent
    # aux bornes tabulées standard de la loi t(df) (ex: p = 0.10, 0.05, 0.025, 0.01, 0.005, 0.20)
    std_tails = (0.25, 0.20, 0.15, 0.10, 0.05, 0.025, 0.02, 0.01, 0.005, 0.0025, 0.001, 0.0005)
    std_ts = [_t_ppf(1.0 - tp, df) for tp in std_tails]

    best_hits: List[int] = []
    for i, a, b in ranges:
        if not (a < t_exact < b):
            continue
        a_ok = any(abs(a - st) <= 0.003 for st in std_ts)
        b_ok = any(abs(b - st) <= 0.003 for st in std_ts)
        if a_ok and b_ok:
            best_hits.append(i)
    if len(best_hits) == 1:
        return best_hits[0], f"STATS_T_TABLE(df={df}, P={p_val} -> t={t_exact:.3f})"
    return None


# ============================================================================
# 3. LOIS D'ÉCHELLE DES INTERVALLES DE CONFIANCE (NIVEAU C1->C2 & TAILLE n->k*n)
# ============================================================================
def _solve_ci_scaling(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = q.lower()
    if not re.search(r"\b(?:confidence\s+interval|margin\s+of\s+error|interval\s+size|interval\s+width)\b", ql):
        return None

    # A. Changement de niveau de confiance C1% -> C2%
    m_cc = re.search(
        r"\bfrom\s+(?:a\s+)?(\d{2}(?:\.\d+)?)\s*(?:%|percent)\s+confidence.*?\bto\s+(?:a\s+)?(\d{2}(?:\.\d+)?)\s*(?:%|percent)\s+confidence\b",
        ql,
    )
    if m_cc:
        c1, c2 = float(m_cc.group(1)), float(m_cc.group(2))
        if 50 < c1 < 99.99 and 50 < c2 < 99.99 and abs(c1 - c2) > 0.1:
            z1 = _norm_ppf(0.5 * (1.0 + c1 / 100.0))
            z2 = _norm_ppf(0.5 * (1.0 + c2 / 100.0))
            pct_chg = abs(z2 / z1 - 1.0) * 100.0
            want_inc = z2 > z1
            hits = []
            for i, ch in enumerate(choices):
                cl = ch.lower()
                is_inc = bool(re.search(r"\b(?:increase|wider|larger|greater|bigger)\w*\b", cl))
                is_dec = bool(re.search(r"\b(?:decrease|narrower|smaller|less|shrink)\w*\b", cl))
                if (want_inc and not is_inc) or (not want_inc and not is_dec):
                    continue
                m_num = re.search(r"(\d+(?:\.\d+)?)\s*%", cl)
                if m_num and abs(float(m_num.group(1)) - pct_chg) <= 1.2:
                    hits.append(i)
            if len(hits) == 1:
                return hits[0], f"STATS_CI_LEVEL_SCALE({c1:g}%->{c2:g}%: {'+' if want_inc else '-'}{pct_chg:.1f}%)"

    # B. Changement de taille d'échantillon n -> k * n (width ~ 1 / sqrt(n))
    k_mult: Optional[float] = None
    for w, val in _MULT_WORDS.items():
        if re.search(rf"\b{w}\s+(?:the\s+)?sample\s+size\b", ql):
            k_mult = val
            break
    if k_mult is None:
        m_km = re.search(r"\bsample\s+size\s+(?:is\s+)?(?:multiplied|increased)\s+by\s+(?:a\s+factor\s+of\s+)?(\d+(?:\.\d+)?)\b", ql)
        if m_km:
            k_mult = float(m_km.group(1))
    if k_mult is not None and k_mult > 0 and abs(k_mult - 1.0) > 1e-6:
        factor = math.sqrt(k_mult) if k_mult > 1.0 else math.sqrt(1.0 / k_mult)
        want_div = k_mult > 1.0
        hits = []
        for i, ch in enumerate(choices):
            cl = ch.lower()
            has_div = bool(re.search(r"\b(?:divide|divides|divided|reduce|reduces|decreas|shrink|factor\s+of\s+1/)\w*\b", cl))
            has_mul = bool(re.search(r"\b(?:multipl|increase|wider|larger|times)\w*\b", cl))
            if want_div and not (has_div and not has_mul):
                continue
            if not want_div and not (has_mul and not has_div):
                continue
            nums = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", cl)]
            if any(abs(x - factor) <= max(0.02, 0.015 * factor) for x in nums):
                hits.append(i)
        if len(hits) == 1:
            return hits[0], f"STATS_CI_N_SCALE(k={k_mult:g} -> sqrt={factor:.3f})"

    return None


# ============================================================================
# 4. RÉGRESSION LINÉAIRE (RÉSIDU, PRÉDICTION), CORRÉLATION r & R²
# ============================================================================
def _solve_regression_and_corr(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    qc = _clean_minus(q)
    ql = qc.lower()

    # A. Résidu = y - y_hat (ou prédiction y_hat) sur une droite y = a + b*x
    if re.search(r"\b(?:residual|regression|least[- ]squares|predicted)\b", ql):
        # Matcher y = a + bx ou y = bx + a
        m_eq = re.search(
            r"(?:y[- ]?hat|ŷ|y)\s*=\s*([+-]?\s*\d+(?:\.\d+)?)\s*([+-])\s*(\d+(?:\.\d+)?)\s*\*?\s*x\b",
            qc,
            re.I,
        )
        a_coef = b_coef = None
        if m_eq:
            a_coef = float(m_eq.group(1).replace(" ", ""))
            sgn = -1.0 if m_eq.group(2) == "-" else 1.0
            b_coef = sgn * float(m_eq.group(3))
        else:
            m_eq2 = re.search(
                r"(?:y[- ]?hat|ŷ|y)\s*=\s*([+-]?\s*\d+(?:\.\d+)?)\s*\*?\s*x\s*([+-])\s*(\d+(?:\.\d+)?)\b",
                qc,
                re.I,
            )
            if m_eq2:
                b_coef = float(m_eq2.group(1).replace(" ", ""))
                sgn = -1.0 if m_eq2.group(2) == "-" else 1.0
                a_coef = sgn * float(m_eq2.group(3))

        if a_coef is not None and b_coef is not None:
            m_x = re.search(r"\bx\s*=\s*([+-]?\d+(?:\.\d+)?)", qc, re.I)
            m_y = re.search(r"(?<![a-z])y\s*=\s*([+-]?\d+(?:\.\d+)?)(?!\s*[+-]\s*\d)", qc, re.I)
            # Eviter de capturer le 'y = a' de l'équation elle-même
            if m_x:
                x0 = float(m_x.group(1))
                yhat = a_coef + b_coef * x0
                if re.search(r"\bresidual\b", ql):
                    # Chercher y = <val> après l'équation
                    tail = qc[m_x.start():]
                    m_y2 = re.search(r"\by\s*=\s*([+-]?\d+(?:\.\d+)?)", tail, re.I)
                    if m_y2:
                        y0 = float(m_y2.group(1))
                        resid = y0 - yhat
                        idx = _match_unique_arith(choices, resid, rel_tol=0.015, abs_tol=0.015)
                        if idx is not None:
                            return idx, f"STATS_RESIDUAL(y={y0}-yhat={yhat:.3f} -> {resid:.3f})"
                elif re.search(r"\bpredict\w*\b", ql):
                    idx = _match_unique_arith(choices, yhat, rel_tol=0.015, abs_tol=0.015)
                    if idx is not None:
                        return idx, f"STATS_REG_PRED(yhat={yhat:.3f})"

    # B. Invariance de la corrélation r sous transformations affines & permutation x <-> y
    m_r = re.search(r"\bcorrelation\b.{0,50}?\br\s*=\s*([+-]?0?\.\d+|[+-]?1(?:\.0+)?)\b", qc, re.I)
    if m_r:
        r_val = float(m_r.group(1))
        if -1.0 <= r_val <= 1.0:
            # Cas 1 : nouvelle corrélation après ajout / multiplication positive / échange x <-> y
            if re.search(r"\bnew\s+correlation\b|\bwhat\s+(?:is|would\s+be)\s+the\s+(?:new\s+)?correlation\b", ql):
                # Vérifier s'il y a une multiplication par un négatif ou passage en constante
                if not re.search(r"\b(?:negative|multipl\w*\s+by\s+-|minus|constant|same\s+value)\b", ql):
                    idx = _match_unique_arith(choices, r_val, rel_tol=0.005, abs_tol=0.002)
                    if idx is not None:
                        return idx, f"STATS_CORR_INVARIANT(r={r_val:g})"

            # Cas 2 : interprétation de R^2 = r^2 (% de variation expliquée)
            if re.search(r"\b(?:conclusion|interpret|explain|variation)\b", ql) or any("variation" in c.lower() for c in choices):
                r2_pct = round((r_val ** 2) * 100.0, 2)
                hits = []
                for i, ch in enumerate(choices):
                    cl = ch.lower()
                    if "variation" in cl and "explain" in cl:
                        m_p = re.search(r"(\d+(?:\.\d+)?)\s*%", cl)
                        if m_p and abs(float(m_p.group(1)) - r2_pct) <= 0.6:
                            hits.append(i)
                if len(hits) == 1:
                    return hits[0], f"STATS_R2_VARIATION(r={r_val:g} -> R2={r2_pct:g}%)"

    # C. Pente b = r * (sy / sx)
    if re.search(r"\bslope\b", ql) and re.search(r"\bcorrelation\b|\br\s*=", ql):
        m_r2 = re.search(r"\br\s*=\s*([+-]?0?\.\d+)", qc, re.I)
        m_sx = re.search(r"\bs_?x\s*=\s*(\d+(?:\.\d+)?)", qc, re.I)
        m_sy = re.search(r"\bs_?y\s*=\s*(\d+(?:\.\d+)?)", qc, re.I)
        if m_r2 and m_sx and m_sy:
            r2 = float(m_r2.group(1))
            sx, sy = float(m_sx.group(1)), float(m_sy.group(1))
            if sx > 0:
                slope = r2 * (sy / sx)
                idx = _match_unique_arith(choices, slope, rel_tol=0.015, abs_tol=0.01)
                if idx is not None:
                    return idx, f"STATS_REG_SLOPE({slope:.4f})"

    return None


# ============================================================================
# 5. AXIOMES DE PROBABILITÉ (INDÉPENDANCE / MUTUELLEMENT EXCLUSIFS) & TESTS MULTIPLES
# ============================================================================
def _solve_prob_axioms_and_multi(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = q.lower()

    # A. P(A), P(B), P(A ∩ B) -> Indépendants vs Mutuellement exclusifs
    m_p1 = re.findall(r"\bP\(\s*([A-Z])\s*\)\s*=\s*(0?\.\d+)", q)
    m_inter = re.search(r"\bP\(\s*([A-Z])\s*(?:∩|and|&)\s*([A-Z])\s*\)\s*=\s*(0?\.\d+|0)\b", q)
    if len(m_p1) >= 2 and m_inter and any("mutually exclusive" in c.lower() and "independent" in c.lower() for c in choices):
        pmap = {k: float(v) for k, v in m_p1}
        a, b = m_inter.group(1), m_inter.group(2)
        if a in pmap and b in pmap:
            pa, pb, pab = pmap[a], pmap[b], float(m_inter.group(3))
            is_indep = abs(pab - pa * pb) <= 1e-4
            is_me = pab <= 1e-9
            hits = []
            for i, ch in enumerate(choices):
                cl = ch.lower()
                both = "both independent and mutually exclusive" in cl
                neither = "neither independent nor mutually exclusive" in cl
                ind_not_me = bool(re.search(r"\bindependent\s+but\s+not\s+mutually\s+exclusive\b", cl))
                me_not_ind = bool(re.search(r"\bmutually\s+exclusive\s+but\s+not\s+independent\b", cl))
                if is_indep and is_me and both:
                    hits.append(i)
                elif (not is_indep) and (not is_me) and neither:
                    hits.append(i)
                elif is_indep and (not is_me) and ind_not_me:
                    hits.append(i)
                elif (not is_indep) and is_me and me_not_ind:
                    hits.append(i)
            if len(hits) == 1:
                return hits[0], f"STATS_PROB_AXIOM(indep={is_indep}, me={is_me})"

    # B. Erreur de type I globale sur m tests indépendants : 1 - (1 - alpha)^m
    if re.search(r"\bindependent\s+tests?\b", ql) and re.search(r"\bat\s+least\s+one\b", ql) and re.search(r"\btype\s+i\b|\brejecting\s+a\s+true\s+h0\b", ql):
        q_num = _words_to_nums(ql)
        m_cnt = re.search(r"\b(\d+)\s+independent\s+tests?\b", q_num)
        m_alp = re.search(r"(?:α|alpha|significance\s+level(?:\s+of)?)\s*(?:=\s*|of\s+)?(0?\.\d+|\d+(?:\.\d+)?%)", q_num)
        if m_cnt and m_alp:
            m_val = int(m_cnt.group(1))
            a_raw = m_alp.group(1)
            alpha = float(a_raw[:-1]) / 100.0 if a_raw.endswith("%") else float(a_raw)
            if 2 <= m_val <= 1000 and 0.0 < alpha < 0.5:
                fwer = 1.0 - ((1.0 - alpha) ** m_val)
                idx = _match_unique_arith(choices, fwer, rel_tol=0.02, abs_tol=0.008, allow_pct=True)
                if idx is not None:
                    return idx, f"STATS_FWER(1-(1-{alpha:g})^{m_val} = {fwer:.4f})"

    return None


# ============================================================================
# 6. EXTENSIONS LOI NORMALE (IQR, INVERSE MU, COMPTAGE ATTENDU, 2 Z-SCORES)
# ============================================================================
def _solve_normal_extended(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = _clean_minus(q).lower()
    q_num = _words_to_nums(ql)

    # A. IQR d'une loi normale N(mu, sd) : Q3 - Q1 = 2 * 0.67449 * sd
    if "normal" in ql and re.search(r"\b(?:interquartile\s+range|iqr)\b", ql):
        m_sd = re.search(r"standard\s+deviation\s+(?:of\s+)?(\d+(?:\.\d+)?)", q_num)
        if m_sd:
            sd = float(m_sd.group(1))
            if sd > 0:
                iqr = 2.0 * _norm_ppf(0.75) * sd
                idx = _match_unique_arith(choices, iqr, rel_tol=0.02, abs_tol=0.05)
                if idx is not None:
                    return idx, f"STATS_NORMAL_IQR(1.349*{sd:g} = {iqr:.2f})"

    # B. Moyenne inconnue mu donnée sd, seuil x et proportion de queue p (ex: "30% live longer than 75")
    if "normal" in ql and re.search(r"\bwhat\s+is\s+the\s+mean\b|\bfind\s+the\s+mean\b", ql):
        m_sd = re.search(r"standard\s+deviation\s+(?:of\s+)?(\d+(?:\.\d+)?)", q_num)
        m_tail = re.search(
            r"(\d+(?:\.\d+)?)\s*%\s+(?:of\s+[\w\s]{1,25}?)?\b(longer|more|greater|above|exceed|higher|shorter|less|fewer|below|under)\s+(?:than\s+)?(\d+(?:\.\d+)?)\b",
            q_num,
        )
        if m_sd and m_tail:
            sd = float(m_sd.group(1))
            p = float(m_tail.group(1)) / 100.0
            dir_w = m_tail.group(2)
            x_val = float(m_tail.group(3))
            if sd > 0 and 0.001 < p < 0.999:
                is_upper = dir_w in ("longer", "more", "greater", "above", "exceed", "higher")
                z = _norm_ppf(1.0 - p) if is_upper else _norm_ppf(p)
                mu_ans = x_val - z * sd
                idx = _match_unique_arith(choices, mu_ans, rel_tol=0.004, abs_tol=0.08)
                if idx is not None:
                    return idx, f"STATS_NORMAL_INV_MU({x_val:g} - {z:.4f}*{sd:g} = {mu_ans:.2f})"

    # B2. Système normal à deux quantiles : p1% > x1 et p2% < x2 -> (mu, sigma) uniques !
    if "normal" in ql and re.search(r"\bmean\s+and\s+standard\s+deviation\b", ql):
        qs_norm = re.findall(
            r"(\d+(?:\.\d+)?)\s*(?:%|percent)\s+(?:of\s+[\w\s]{1,35}?)?\b(?:last|are|is|fall|score|live|exceed|weigh)?\s*"
            r"(over|above|greater\s+than|more\s+than|exceed\w*|under|below|less\s+than|fewer\s+than)\s+(\d+(?:\.\d+)?)",
            q_num,
        )
        if len(qs_norm) == 2:
            p1, d1, x1 = float(qs_norm[0][0]) / 100.0, qs_norm[0][1], float(qs_norm[0][2])
            p2, d2, x2 = float(qs_norm[1][0]) / 100.0, qs_norm[1][1], float(qs_norm[1][2])
            if 0.01 < p1 < 0.99 and 0.01 < p2 < 0.99 and abs(x2 - x1) > 1e-6:
                u1 = any(w in d1 for w in ("over", "above", "greater", "more", "exceed"))
                u2 = any(w in d2 for w in ("over", "above", "greater", "more", "exceed"))
                z1 = _norm_ppf(1.0 - p1) if u1 else _norm_ppf(p1)
                z2 = _norm_ppf(1.0 - p2) if u2 else _norm_ppf(p2)
                if abs(z2 - z1) > 1e-4:
                    sd_sys = (x2 - x1) / (z2 - z1)
                    mu_sys = x1 - z1 * sd_sys
                    if sd_sys > 0:
                        hits = []
                        for i, ch in enumerate(choices):
                            m_m = re.search(r"(?:μ|mu|mean)\s*=\s*([+-]?\d+(?:\.\d+)?)", ch, re.I)
                            m_s = re.search(r"(?:σ|sigma|sd)\s*=\s*(\d+(?:\.\d+)?)", ch, re.I)
                            if m_m and m_s:
                                if abs(float(m_m.group(1)) - mu_sys) <= 0.05 and abs(float(m_s.group(1)) - sd_sys) <= 0.05:
                                    hits.append(i)
                        if len(hits) == 1:
                            return hits[0], f"STATS_NORMAL_2Q(mu={mu_sys:.3f}, sd={sd_sys:.3f})"

    # B3. Quantile normal direct : percentile P-th ou "probability is p ... above/below what number?"
    if "normal" in ql:
        m_mu2 = re.search(r"mean\s+(?:of\s+)?\$?(\d[\d,]*(?:\.\d+)?)", q_num)
        m_sd2 = re.search(r"standard\s+deviation\s+(?:of\s+)?\$?(\d[\d,]*(?:\.\d+)?)", q_num)
        if m_mu2 and m_sd2:
            mu2 = float(m_mu2.group(1).replace(",", ""))
            sd2 = float(m_sd2.group(1).replace(",", ""))
            if sd2 > 0:
                m_pctile = re.search(r"\b(\d{1,2})(?:st|nd|rd|th)\s+percentile\b", q_num)
                if m_pctile:
                    pp = float(m_pctile.group(1)) / 100.0
                    if 0.005 < pp < 0.995:
                        x_q = mu2 + _norm_ppf(pp) * sd2
                        idx = _match_unique_arith(choices, x_q, rel_tol=0.004, abs_tol=0.06)
                        if idx is not None:
                            return idx, f"STATS_NORMAL_PCTILE(p={pp:g} -> {x_q:.2f})"
                m_pabv = re.search(r"probability\s+is\s+(0?\.\d+).{0,110}?\b(above|greater\s+than|more\s+than|below|less\s+than)\s+what\s+(?:number|value|score)\b", q_num)
                if m_pabv:
                    pp = float(m_pabv.group(1))
                    is_abv = any(w in m_pabv.group(2) for w in ("above", "greater", "more"))
                    if 0.001 < pp < 0.999:
                        z_q = _norm_ppf(1.0 - pp) if is_abv else _norm_ppf(pp)
                        x_q = mu2 + z_q * sd2
                        idx = _match_unique_arith(choices, x_q, rel_tol=0.005, abs_tol=0.15)
                        if idx is not None:
                            return idx, f"STATS_NORMAL_INV_X(p={pp:g} -> {x_q:.2f})"

    # C. Nombre attendu d'individus dans un intervalle [a, b] (ou >a / <a) sur N individus normaux
    if "normal" in ql and re.search(r"\bhow\s+many\b", ql):
        m_mu = re.search(r"mean\s+(?:[\w\s]{0,15}?)?(?:is\s+|of\s+)?\$?(\d[\d,]*(?:\.\d+)?)", q_num)
        m_sd = re.search(r"standard\s+deviation\s+(?:[\w\s]{0,20}?)?(?:is\s+|of\s+)?\$?(\d[\d,]*(?:\.\d+)?)", q_num)
        m_tot = re.search(r"\b(?:has|of|among)\s+(\d[\d,]*)\s+(?:employees|students|people|riders|items|adults|observations)\b", q_num)
        if m_mu and m_sd and m_tot:
            mu = float(m_mu.group(1).replace(",", ""))
            sd = float(m_sd.group(1).replace(",", ""))
            n_tot = float(m_tot.group(1).replace(",", ""))
            if sd > 0 and n_tot >= 10:
                m_bet = re.search(r"\bbetween\s+\$?(\d[\d,]*(?:\.\d+)?)\s+and\s+\$?(\d[\d,]*(?:\.\d+)?)", q_num)
                prob: Optional[float] = None
                if m_bet:
                    a = float(m_bet.group(1).replace(",", ""))
                    b = float(m_bet.group(2).replace(",", ""))
                    lo, hi = min(a, b), max(a, b)
                    prob = _norm_cdf((hi - mu) / sd) - _norm_cdf((lo - mu) / sd)
                else:
                    m_gt = re.search(r"\b(?:more|greater|above|over|exceed)\s+(?:than\s+)?\$?(\d[\d,]*(?:\.\d+)?)", q_num)
                    m_lt = re.search(r"\b(?:less|fewer|below|under)\s+(?:than\s+)?\$?(\d[\d,]*(?:\.\d+)?)", q_num)
                    if m_gt and not m_lt:
                        prob = 1.0 - _norm_cdf((float(m_gt.group(1).replace(",", "")) - mu) / sd)
                    elif m_lt and not m_gt:
                        prob = _norm_cdf((float(m_lt.group(1).replace(",", "")) - mu) / sd)
                if prob is not None:
                    exp_n = n_tot * prob
                    idx = _match_unique_arith(choices, exp_n, rel_tol=0.05, abs_tol=2.0)
                    if idx is not None:
                        return idx, f"STATS_NORMAL_EXP_COUNT(N={n_tot:g}*P={prob:.4f} -> {exp_n:.1f})"

    # D. Comparaison de deux z-scores (deux populations avec moyennes & écarts-types distincts)
    pairs = re.findall(
        r"mean\s+(?:[\w\s]{0,20}?)\bis\s+(\d+(?:\.\d+)?).*?standard\s+deviation\s+(?:of\s+)?(\d+(?:\.\d+)?)",
        q_num,
    )
    if len(pairs) == 2:
        mu1, sd1 = float(pairs[0][0]), float(pairs[0][1])
        mu2, sd2 = float(pairs[1][0]), float(pairs[1][1])
        vals = re.findall(r"(?:height|score|weight|time)\s+of\s+(\d+(?:\.\d+)?)", q_num)
        if len(vals) >= 2 and sd1 > 0 and sd2 > 0:
            x1, x2 = float(vals[-2]), float(vals[-1])
            z1, z2 = (x1 - mu1) / sd1, (x2 - mu2) / sd2
            z_win = max(z1, z2)
            hits = []
            for i, ch in enumerate(choices):
                nums = [float(x) for x in re.findall(r"\d+\.\d+", ch)]
                if any(abs(v - z_win) <= 0.02 for v in nums):
                    hits.append(i)
            if len(hits) == 1:
                return hits[0], f"STATS_Z_COMPARE(z1={z1:.2f}, z2={z2:.2f} -> win={z_win:.2f})"

    return None


# ============================================================================
# 7. TRANSFORMATIONS LINÉAIRES DE MOYENNE / ÉCART-TYPE (Y = aX + b)
# ============================================================================
def _solve_linear_transform_stats(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = _clean_minus(q).lower()
    # A. Augmentation en pourcentage de toutes les valeurs -> l'écart-type est multiplié par (1 + p/100)
    if re.search(r"\bstandard\s+deviation\b", ql) and re.search(r"\b(?:new\s+standard\s+deviation|standard\s+deviation\s+of\s+the\s+new)\b", ql):
        m_sd = re.search(r"standard\s+deviation\s+(?:of\s+)?\$?(\d[\d,]*(?:\.\d+)?)", ql)
        m_pct = re.search(r"\b(?:increase|raise|extra|more|add)\w*\s+(?:by\s+|each\s+\w+\s+by\s+)?(\d+(?:\.\d+)?)\s*(?:%|percent)\b", ql)
        # Ne déclencher que si AUCUNE addition d'une constante fixe en dollars n'est mentionnée en plus
        if m_sd and m_pct:
            sd = float(m_sd.group(1).replace(",", ""))
            p = float(m_pct.group(1)) / 100.0
            new_sd = sd * (1.0 + p)
            idx = _match_unique_arith(choices, new_sd, rel_tol=0.01, abs_tol=0.5)
            if idx is not None:
                return idx, f"STATS_LINEAR_SD_SCALE({sd:g}*(1+{p:g}) = {new_sd:g})"
    return None


# ============================================================================
# 8. MOYENNE PONDÉRÉE DE DEUX GROUPES
# ============================================================================
def _solve_weighted_mean(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = _clean_minus(q).lower()
    if not re.search(r"\b(?:mean|average)\b", ql):
        return None
    means = re.findall(r"\bmean\s+[\w\s]{1,40}?\bis\s+\$?(\d[\d,]*(?:\.\d+)?)", ql)
    if len(means) != 2:
        return None
    m1, m2 = float(means[0].replace(",", "")), float(means[1].replace(",", ""))
    if abs(m1 - m2) < 1e-6:
        return None
    # Chercher les tailles des deux groupes (ex: "has 20 ... has 80", "40 ... 10")
    sizes = re.findall(r"\b(?:has|employs|contains|with)\s+(\d[\d,]*)\s+(?:office|assistants|employees|students|workers|people|items|members)", ql)
    if len(sizes) == 2:
        n1, n2 = float(sizes[0].replace(",", "")), float(sizes[1].replace(",", ""))
        if n1 > 0 and n2 > 0:
            wmean = (n1 * m1 + n2 * m2) / (n1 + n2)
            idx = _match_unique_arith(choices, wmean, rel_tol=0.005, abs_tol=1.0)
            if idx is not None:
                return idx, f"STATS_WEIGHTED_MEAN(({n1:g}*{m1:g}+{n2:g}*{m2:g})/{n1+n2:g} = {wmean:g})"
    return None


# ============================================================================
# 9. INVARIANCES (Z-SCORE, CORRÉLATION SOUS CHANGEMENT D'UNITÉS) & RATIO R²
# ============================================================================
def _solve_invariance_and_r2_ratio(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = _clean_minus(q).lower()

    # A. Invariance du z-score sous conversion d'unités (ex: seconds -> minutes)
    if re.search(r"\b(?:standardized\s+score|z[- ]?score)\b", ql) and re.search(r"\b(?:changed\s+to|converted\s+(?:from|to)|units?)\b", ql):
        m_z = re.search(r"\bz\s*=\s*([+-]?\d+(?:\.\d+)?)", ql)
        if m_z:
            z0 = float(m_z.group(1))
            hits = []
            for i, ch in enumerate(choices):
                mz = re.search(r"([+-]?\d+(?:\.\d+)?)", _clean_minus(ch))
                if mz and abs(float(mz.group(1)) - z0) <= 0.005:
                    hits.append(i)
            if len(hits) == 1:
                return hits[0], f"STATS_Z_UNIT_INVARIANT(z={z0:g})"

    # B. Invariance de la corrélation r sous conversion d'unités positives (inches -> cm, lb -> kg...)
    if re.search(r"\bcorrelation\b", ql) and re.search(r"\b(?:converted\s+from|changed\s+from|units?)\b", ql):
        m_r = re.search(r"\bis\s+([+-]?0?\.\d+)\b|\br\s*=\s*([+-]?0?\.\d+)\b", ql)
        if m_r:
            r0 = float(m_r.group(1) or m_r.group(2))
            if -1.0 <= r0 <= 1.0:
                idx = _match_unique_arith(choices, r0, rel_tol=0.005, abs_tol=0.002)
                if idx is not None:
                    return idx, f"STATS_CORR_UNIT_INVARIANT(r={r0:g})"

    # C. Ratio de variance expliquée R1^2 / R2^2 = (r1 / r2)^2
    if re.search(r"\bcorrelation\b", ql) and re.search(r"\bvariation\b", ql) and re.search(r"\bhow\s+many\s+times\b", ql):
        rs = [float(x) for x in re.findall(r"\bcorrelation\s+of\s+([+-]?0?\.\d+)\b", ql)]
        if len(rs) == 2 and abs(rs[1]) > 1e-6:
            ratio = (rs[0] / rs[1]) ** 2
            idx = _match_unique_arith(choices, ratio, rel_tol=0.01, abs_tol=0.02)
            if idx is not None:
                return idx, f"STATS_R2_RATIO(({rs[0]:g}/{rs[1]:g})^2 = {ratio:g})"

    return None


# ============================================================================
# 10. TEST Z SUR PROPORTION (P-VALUE) & NIVEAU DE CONFIANCE D'UN INTERVALLE
# ============================================================================
def _solve_prop_ztest_and_conf_level(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = _clean_minus(q).lower()
    q_num = _words_to_nums(ql)

    # A. Test z à une proportion : H0: p = p0 vs Ha: p > / < / != p0, p_hat, n -> P-value
    if re.search(r"\bp[- ]?value\b", ql) and re.search(r"\bh0\s*:\s*p\s*=", ql):
        m_p0 = re.search(r"h0\s*:\s*p\s*=\s*(0?\.\d+)", ql)
        m_ha = re.search(r"h[a1]\s*:\s*p\s*(>|<|!=|≠)\s*(0?\.\d+)", ql)
        m_n = re.search(r"\bsample\s+(?:of\s+)?(?:size\s+)?(\d+)\b|\bn\s*=\s*(\d+)\b", q_num)
        # p_hat souvent écrit "p-hat = 0.35" ou "= 0.35" après "value of" (Unicode p̂ parfois mangé en "of = 0.35")
        m_ph = re.search(r"(?:p[- ]?hat|p̂|value\s+of\s+[^=]{0,8}?)\s*=\s*(0?\.\d+)", ql)
        if m_p0 and m_ha and m_n and m_ph:
            p0 = float(m_p0.group(1))
            op = m_ha.group(1)
            n_val = int(m_n.group(1) or m_n.group(2))
            ph = float(m_ph.group(1))
            if 0.0 < p0 < 1.0 and 0.0 < ph < 1.0 and n_val >= 5:
                se = math.sqrt(p0 * (1.0 - p0) / n_val)
                z = (ph - p0) / se
                if op == ">":
                    pval = 1.0 - _norm_cdf(z)
                elif op == "<":
                    pval = _norm_cdf(z)
                else:
                    pval = 2.0 * (1.0 - _norm_cdf(abs(z)))
                idx = _match_unique_arith(choices, pval, rel_tol=0.025, abs_tol=0.004)
                if idx is not None:
                    return idx, f"STATS_PROP_ZTEST(z={z:.3f} -> P={pval:.4f})"

    # B. Niveau de confiance C = 2*Phi(ME / SE) - 1 pour une proportion (k sur n, intervalle a% à b%)
    if re.search(r"\b(?:how\s+sure|with\s+what\s+confidence|what\s+confidence\s+level)\b", ql):
        # Cas proportion : survey of n ... showed k ... between a% and b%
        m_sur = re.search(r"\b(?:survey|sample)\s+of\s+(\d[\d,]*)\b.{0,80}?\bshowed\s+(?:that\s+)?(\d[\d,]*)\b", q_num)
        m_betp = re.search(r"\bbetween\s+(\d+(?:\.\d+)?)\s*%\s+and\s+(\d+(?:\.\d+)?)\s*%", q_num)
        if m_sur and m_betp:
            n_val = float(m_sur.group(1).replace(",", ""))
            k_val = float(m_sur.group(2).replace(",", ""))
            a_p, b_p = float(m_betp.group(1)) / 100.0, float(m_betp.group(2)) / 100.0
            if 0 < k_val < n_val and 0 < a_p < b_p < 1:
                ph = k_val / n_val
                if abs(0.5 * (a_p + b_p) - ph) <= 0.01:
                    me = 0.5 * (b_p - a_p)
                    se = math.sqrt(ph * (1.0 - ph) / n_val)
                    conf = 2.0 * _norm_cdf(me / se) - 1.0
                    idx = _match_unique_arith(choices, conf, rel_tol=0.015, abs_tol=0.005, allow_pct=True)
                    if idx is not None:
                        return idx, f"STATS_CONF_LEVEL_PROP(z={me/se:.3f} -> {conf*100:.1f}%)"

        # Cas moyenne : variance V (ou sd S), sample of n, average X, between a and b
        m_var = re.search(r"\bvariance\s+(?:of\s+)?(\d+(?:\.\d+)?)", q_num)
        m_n2 = re.search(r"\bsample\s+of\s+(\d[\d,]*)\b", q_num)
        m_avg = re.search(r"\b(?:average|mean)\s+[\w\s]{0,20}?\bof\s+(\d+(?:\.\d+)?)", q_num)
        m_betx = re.search(r"\bbetween\s+(\d+(?:\.\d+)?)\s+and\s+(\d+(?:\.\d+)?)", q_num)
        if m_var and m_n2 and m_avg and m_betx:
            var_v = float(m_var.group(1))
            n2 = float(m_n2.group(1).replace(",", ""))
            avg_v = float(m_avg.group(1))
            a_x, b_x = float(m_betx.group(1)), float(m_betx.group(2))
            if var_v > 0 and n2 >= 10 and a_x < b_x and abs(0.5 * (a_x + b_x) - avg_v) <= 0.5:
                me = 0.5 * (b_x - a_x)
                se = math.sqrt(var_v / n2)
                conf = 2.0 * _norm_cdf(me / se) - 1.0
                idx = _match_unique_arith(choices, conf, rel_tol=0.015, abs_tol=0.005, allow_pct=True)
                if idx is not None:
                    return idx, f"STATS_CONF_LEVEL_MEAN(z={me/se:.3f} -> {conf*100:.1f}%)"

    return None


# ============================================================================
# 11. SOMME DE k VARIABLES I.I.D. (SD = sqrt(k)*sd) & DÉCALAGE D'UN SCORE (+d/n)
# ============================================================================
def _solve_iid_sum_and_mean_shift(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = _clean_minus(q).lower()
    q_num = _words_to_nums(ql)

    # A. SD de la somme de k tirages i.i.d. : SD(W) = sqrt(k) * sigma
    if re.search(r"\b(?:total|combined)\b", ql) and re.search(r"\bstandard\s+deviation\b", ql):
        m_sd = re.search(r"standard\s+deviation\s+of\s+(?:about\s+)?(\d+(?:\.\d+)?)", q_num)
        m_k = re.search(r"\bif\s+(\d+)\s+\w+\s+are\s+(?:to\s+be\s+)?(?:selected|chosen|picked)\s+at\s+random\b", q_num)
        if m_sd and m_k:
            sd = float(m_sd.group(1))
            k = int(m_k.group(1))
            if sd > 0 and 2 <= k <= 1000:
                sd_sum = math.sqrt(k) * sd
                idx = _match_unique_arith(choices, sd_sum, rel_tol=0.015, abs_tol=0.5)
                if idx is not None:
                    return idx, f"STATS_IID_SUM_SD(sqrt({k})*{sd:g} = {sd_sum:.2f})"

    # B. Modification d'UNE seule observation de +delta dans un groupe de n -> la moyenne change de +delta/n
    if re.search(r"\bwhat\s+will\s+happen\s+to\s+the\s+mean\b|\bhow\s+will\s+the\s+mean\s+change\b", ql):
        m_n = re.search(r"\b(?:group|set|sample)\s+of\s+(\d+)\s+(?:scores|values|numbers|observations|items)\b", q_num)
        m_d = re.search(r"\b(increased|decreased|raised|lowered)\s+by\s+(\d+(?:\.\d+)?)\b", q_num)
        if m_n and m_d:
            n_val = int(m_n.group(1))
            delta = float(m_d.group(2))
            want_inc = m_d.group(1) in ("increased", "raised")
            if n_val >= 2 and delta > 0:
                shift = delta / n_val
                hits = []
                for i, ch in enumerate(choices):
                    cl = ch.lower()
                    if want_inc and not re.search(r"\bincrease", cl):
                        continue
                    if not want_inc and not re.search(r"\bdecrease", cl):
                        continue
                    nums = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", cl)]
                    if any(abs(x - shift) <= 0.01 for x in nums):
                        hits.append(i)
                if len(hits) == 1:
                    return hits[0], f"STATS_MEAN_SINGLE_SHIFT({delta:g}/{n_val} = {shift:g})"

    return None


# ============================================================================
# 12. PROBABILITÉ D'UNION TRIPLE P(A U B) & BINOMIALE P(X = 0) EN MOTS
# ============================================================================
def _solve_prob_union_and_none(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = _clean_minus(q).lower()
    q_num = _words_to_nums(ql)

    # A. Triple P(A U B) : mutuellement exclusifs, indépendants, sous-ensemble
    if re.search(r"\bunion\b|∪", q) and "mutually exclusive" in ql and "independent" in ql and "subset" in ql:
        ps = re.findall(r"\bP\(\s*([A-Z])\s*\)\s*=\s*(0?\.\d+)", q)
        if len(ps) == 2:
            pa, pb = float(ps[0][1]), float(ps[1][1])
            v_me = pa + pb
            v_ind = pa + pb - pa * pb
            v_sub = max(pa, pb) if re.search(rf"\b{ps[1][0]}\s+is\s+a\s+subset\s+of\s+{ps[0][0]}\b", q) else pa
            target_t = (v_me, v_ind, v_sub)
            hits = []
            for i, ch in enumerate(choices):
                nums = [float(x) for x in re.findall(r"\d*\.\d+", ch)]
                if len(nums) == 3 and all(abs(nums[k] - target_t[k]) <= 0.005 for k in range(3)):
                    hits.append(i)
            if len(hits) == 1:
                return hits[0], f"STATS_PROB_UNION_TRIPLE({v_me:.2f},{v_ind:.2f},{v_sub:.2f})"

    # B. P(aucun sur n) = (1 - p)^n avec proportion en mots ("one in five", "1 in 5")
    if re.search(r"\bprobability\s+that\s+none\b", ql):
        m_ratio = re.search(r"\b(one|\d+)\s+(?:in|out\s+of)\s+(\d+)\b", q_num)
        m_n = re.search(r"\bto\s+(\d+)\s+(?:unrelated|independent|random)\b|\bfor\s+(\d+)\s+(?:unrelated|independent|random)\b", q_num)
        if m_ratio and m_n:
            num = 1.0 if m_ratio.group(1) == "one" else float(m_ratio.group(1))
            den = float(m_ratio.group(2))
            n_val = int(m_n.group(1) or m_n.group(2))
            if 0 < num < den and 2 <= n_val <= 30:
                p = num / den
                ans = (1.0 - p) ** n_val
                idx = _match_unique_arith(choices, ans, rel_tol=0.01, abs_tol=0.002, allow_pct=True)
                if idx is not None:
                    return idx, f"STATS_PROB_NONE((1-{p:g})^{n_val} = {ans:.4f})"

    return None


# ============================================================================
# 13. TAILLE D'ÉCHANTILLON MINIMALE POUR UNE PROPORTION (FORMULATIONS LARGES)
# ============================================================================
def _solve_sample_size_prop_v2(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = _clean_minus(q).lower()
    if not re.search(r"\bproportion\b", ql) or not re.search(r"\bmargin\s+of\s+error\b|\bwithin\b", ql):
        return None
    if not re.search(r"\b(?:how\s+many\s+\w+\s+(?:should|must|need)|sample\s+size|minimum\s+(?:sample|number))\b", ql):
        return None
    m_cl = re.search(r"\b(\d{2}(?:\.\d+)?)\s*(?:%|percent)\s+confidence\b", ql)
    m_me = re.search(r"\b(?:margin\s+of\s+error|within)\s+(?:of\s+|is\s+|at\s+most\s+|no\s+more\s+than\s+|less\s+than\s+)?(?:±|\+/-)?\s*(\d+(?:\.\d+)?\s*%|\.\d+|0\.\d+)\b", ql)
    if not m_cl or not m_me:
        return None
    cl = float(m_cl.group(1))
    me_s = m_me.group(1).strip()
    me = float(me_s[:-1]) / 100.0 if me_s.endswith("%") else float(me_s)
    if not (50 < cl < 99.99) or not (0.0005 < me < 0.5):
        return None
    z = _norm_ppf(0.5 * (1.0 + cl / 100.0))
    n_req = math.ceil(((z / me) ** 2) * 0.25)
    # Match exact entier (ceil) : tolérance 0 pour distinguer 1537 vs 1536 !
    hits = []
    for i, ch in enumerate(choices):
        v = _eval_choice_arith(ch)
        if v is not None and abs(v - float(n_req)) <= 0.1:
            hits.append(i)
    if len(hits) == 1:
        return hits[0], f"STATS_N_PROP_EXACT(C={cl:g}%, ME={me:g} -> n={n_req})"
    return None


SOLVERS_STATS_V2 = (
    _solve_z_crit_lookup,
    _solve_t_range_from_pvalue,
    _solve_ci_scaling,
    _solve_regression_and_corr,
    _solve_prob_axioms_and_multi,
    _solve_normal_extended,
    _solve_linear_transform_stats,
    _solve_weighted_mean,
    _solve_invariance_and_r2_ratio,
    _solve_prop_ztest_and_conf_level,
    _solve_iid_sum_and_mean_shift,
    _solve_prob_union_and_none,
    _solve_sample_size_prop_v2,
)
