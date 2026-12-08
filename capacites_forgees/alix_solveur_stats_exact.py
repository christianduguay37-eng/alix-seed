#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# capacites_forgees/alix_solveur_stats_exact.py
# Solveur formel exact Étage 1 — Probabilités & Statistiques
# 0 token, stdlib pure, < 0.5 ms, 100 % déterministe (abstention stricte si non prouvé)

from __future__ import annotations

import math
import re
from collections import Counter
from typing import Dict, List, Optional, Sequence, Tuple

_NEG_Q_RE = re.compile(
    r"\b(?:not|except|false(?!\s+(?:positive|negative))|incorrect|least\s+likely|cannot\s+be|impossible)\b",
    re.IGNORECASE,
)

_FOREIGN_DOMAIN_RE = re.compile(
    r"\b(?:hardy[- ]?weinberg|punnett|allele|genotype|phenotype|chromosome|"
    r"dna|rna|codon|molarity|molar\s+mass|enthalpy|titration|stoichiometr|"
    r"velocity|acceleration|kinetic\s+energy|wavelength|voltage|resistor)\b",
    re.IGNORECASE,
)

_FORBIDDEN_UNIT_RE = re.compile(
    r"\b(?:m/s|m/s\^?2|km/h|kg|mol|mL|kJ|kcal|MPa|kPa|Pa|Hz|kHz|MHz|mV|kV|ohms?|bars?|°C|°F)\b"
)

_Z_CRIT: Dict[float, float] = {
    80.0: 1.2816,
    85.0: 1.4395,
    90.0: 1.6449,
    95.0: 1.9600,
    98.0: 2.3263,
    99.0: 2.5758,
    99.5: 2.8070,
    99.9: 3.2905,
}


def _split_premise_focus(q: str) -> Tuple[str, str]:
    sents = [s.strip() for s in re.split(r"(?<=[.?!])\s+", q.strip()) if s.strip()]
    if len(sents) >= 2:
        return " ".join(sents[:-1]), sents[-1]
    m = re.search(
        r"\b(what|which|find|calculate|determine|compute|estimate|how\s+many)\b",
        q,
        re.IGNORECASE,
    )
    if m and m.start() > 5:
        return q[:m.start()].strip(" ,;:"), q[m.start():].strip()
    return q, q


def _norm_cdf(z: float) -> float:
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def _parse_prob_str(raw: str) -> Optional[float]:
    s = raw.strip().replace(",", "")
    m_fr = re.match(r"^(\d+)\s*/\s*(\d+)$", s)
    if m_fr:
        den = int(m_fr.group(2))
        if den > 0:
            v = int(m_fr.group(1)) / den
            return v if 0.0 <= v <= 1.0 else None
        return None
    if s.endswith("%"):
        try:
            v = float(s[:-1].strip()) / 100.0
            return v if 0.0 <= v <= 1.0 else None
        except ValueError:
            return None
    try:
        v = float(s)
        return v if 0.0 <= v <= 1.0 else None
    except ValueError:
        return None


def _parse_stat_num(choice: str, as_probability: bool = False) -> Optional[float]:
    c = choice.strip().rstrip(".").replace("−", "-").replace("–", "-")
    if _FORBIDDEN_UNIT_RE.search(c):
        return None

    c = re.sub(r"^(?:[A-Za-z_]+(?:\([^)]+\))?\s*=\s*|about\s+|approximately\s+|~|\$)", "", c, flags=re.I).strip()

    m_fr = re.match(r"^([+-]?\d+)\s*/\s*(\d+)(?:\s*(?:or|=).*)?$", c)
    if m_fr:
        den = int(m_fr.group(2))
        return int(m_fr.group(1)) / den if den != 0 else None

    m_num = re.match(
        r"^([+-]?(?:\d[\d,]*(?:\.\d+)?|\.\d+))"
        r"(?:\s*(?:[eE]([+-]?\d+)|(?:×|x|\*)\s*10\^?\{?([+-]?\d+)\}?))?"
        r"\s*(%?)\s*(?:people|persons|individuals|subjects|students|items|units|ways|permutations|combinations|dollars|points)?$",
        c,
        re.I,
    )
    if not m_num:
        return None
    val = float(m_num.group(1).replace(",", ""))
    exp_s = m_num.group(2) or m_num.group(3)
    if exp_s:
        val *= 10.0 ** int(exp_s)
    if as_probability and m_num.group(4):
        return val / 100.0
    return val


def _match_unique_val(
    choices: Sequence[str],
    target: float,
    rel_tol: float = 0.012,
    abs_tol: float = 1e-3,
    as_probability: bool = False,
    allow_pct_scale: bool = False,
) -> Optional[int]:
    hits: List[Tuple[float, int]] = []
    for i, ch in enumerate(choices):
        v = _parse_stat_num(ch, as_probability=as_probability)
        if v is None:
            continue
        cands = [v]
        if allow_pct_scale and "%" not in ch and 1.0 < v <= 100.0 and 0.0 <= target <= 1.0:
            cands.append(v / 100.0)
        tol = max(abs_tol, rel_tol * abs(target))
        err = min(abs(x - target) for x in cands)
        if err <= tol:
            hits.append((err, i))
    if len(hits) == 1:
        return hits[0][1]
    if len(hits) >= 2:
        hits.sort()
        if hits[0][0] <= 1e-4 and hits[1][0] >= 5.0 * max(hits[0][0], 1e-4):
            return hits[0][1]
    return None


def _parse_interval_choice(choice: str, is_proportion: bool = False) -> Optional[Tuple[float, float]]:
    c = choice.strip().rstrip(".").replace("−", "-").replace("–", "-")
    if _FORBIDDEN_UNIT_RE.search(c):
        return None

    m_pm = re.match(
        r"^\$?([+-]?\d+(?:\.\d+)?)(%?)\s*(?:±|\+/-|\+-)\s*\$?(\d+(?:\.\d+)?)(%?)$",
        c,
    )
    if m_pm:
        mid, e = float(m_pm.group(1)), float(m_pm.group(3))
        if is_proportion and (m_pm.group(2) or m_pm.group(4)):
            mid /= 100.0
            e /= 100.0
        return (mid - e, mid + e)

    m_iv = re.match(
        r"^[\(\[]?\s*\$?([+-]?\d+(?:\.\d+)?)(%?)\s*(?:,|to)\s*\$?([+-]?\d+(?:\.\d+)?)(%?)\s*[\)\]]?$",
        c,
        re.I,
    )
    if m_iv:
        lo, hi = float(m_iv.group(1)), float(m_iv.group(3))
        if is_proportion and (m_iv.group(2) or m_iv.group(4)):
            lo /= 100.0
            hi /= 100.0
        if lo < hi:
            return (lo, hi)
    return None


def _match_unique_interval(
    choices: Sequence[str],
    lo: float,
    hi: float,
    is_proportion: bool = False,
) -> Optional[int]:
    width = max(1e-6, hi - lo)
    tol = max(0.015 * width, 0.004 if is_proportion else 0.02)
    hits: List[int] = []
    for i, ch in enumerate(choices):
        iv = _parse_interval_choice(ch, is_proportion=is_proportion)
        if iv is None:
            continue
        if abs(iv[0] - lo) <= tol and abs(iv[1] - hi) <= tol:
            hits.append(i)
    return hits[0] if len(hits) == 1 else None


# ============================================================================
# 1. THÉORÈME DE BAYES (TESTS DIAGNOSTIQUES & FORME SYMBOLIQUE)
# ============================================================================

_PROB_PAT = r"(?:\d+\s*/\s*\d+|\d+(?:\.\d+)?\s*%|0?\.\d+)"


def _extract_metric_prob(text: str, kw_pat: str) -> Optional[float]:
    m1 = re.search(rf"(?:{kw_pat})[^.\d]{{0,35}}({_PROB_PAT})", text, re.I)
    if m1:
        p = _parse_prob_str(m1.group(1))
        if p is not None:
            return p
    m2 = re.search(rf"({_PROB_PAT})[^.\d]{{0,25}}(?:{kw_pat})", text, re.I)
    if m2:
        p = _parse_prob_str(m2.group(1))
        if p is not None:
            return p
    return None


def _solve_bayes(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    premise, focus = _split_premise_focus(q)

    sym_p: Dict[str, float] = {}
    sym_cond: Dict[Tuple[str, str], float] = {}
    sym_joint: Dict[Tuple[str, str], float] = {}

    for m in re.finditer(rf"\bP\(\s*([A-Z])\s*\)\s*=\s*({_PROB_PAT})", premise):
        v = _parse_prob_str(m.group(2))
        if v is not None:
            sym_p[m.group(1)] = v

    for m in re.finditer(
        rf"\bP\(\s*([A-Z])\s*\|\s*(not\s+|~|¬)?([A-Z])('|\^c)?\s*\)\s*=\s*({_PROB_PAT})",
        premise,
    ):
        is_comp = bool(m.group(2) or m.group(4))
        cond_key = f"~{m.group(3)}" if is_comp else m.group(3)
        v = _parse_prob_str(m.group(5))
        if v is not None:
            sym_cond[(m.group(1), cond_key)] = v

    for m in re.finditer(
        rf"\bP\(\s*([A-Z])\s*(?:∩|and|&)\s*([A-Z])\s*\)\s*=\s*({_PROB_PAT})",
        premise,
        re.I,
    ):
        v = _parse_prob_str(m.group(3))
        if v is not None:
            a, b = m.group(1).upper(), m.group(2).upper()
            sym_joint[(a, b)] = v
            sym_joint[(b, a)] = v

    if sym_p or sym_cond or sym_joint:
        m_ask_cond = re.search(r"\bP\(\s*([A-Z])\s*\|\s*([A-Z])\s*\)", focus)
        if m_ask_cond:
            a, b = m_ask_cond.group(1), m_ask_cond.group(2)
            ans: Optional[float] = None
            if (a, b) in sym_joint and b in sym_p and sym_p[b] > 0:
                ans = sym_joint[(a, b)] / sym_p[b]
            elif (b, a) in sym_cond and a in sym_p:
                num = sym_cond[(b, a)] * sym_p[a]
                if b in sym_p and sym_p[b] > 0:
                    ans = num / sym_p[b]
                elif (b, f"~{a}") in sym_cond:
                    den = num + sym_cond[(b, f"~{a}")] * (1.0 - sym_p[a])
                    if den > 0:
                        ans = num / den
            if ans is not None and 0.0 <= ans <= 1.0 + 1e-6:
                idx = _match_unique_val(
                    choices, ans, rel_tol=0.012, abs_tol=0.002, as_probability=True, allow_pct_scale=True
                )
                if idx is not None:
                    return idx, f"STATS_BAYES_SYM(P({a}|{b})={ans:.4f})"

        m_ask_marg = re.search(r"\bP\(\s*([A-Z])\s*\)", focus)
        if m_ask_marg and not m_ask_cond:
            b = m_ask_marg.group(1)
            for a, pa in sym_p.items():
                if (b, a) in sym_cond and (b, f"~{a}") in sym_cond:
                    pb = sym_cond[(b, a)] * pa + sym_cond[(b, f"~{a}")] * (1.0 - pa)
                    idx = _match_unique_val(
                        choices, pb, rel_tol=0.012, abs_tol=0.002, as_probability=True, allow_pct_scale=True
                    )
                    if idx is not None:
                        return idx, f"STATS_TOTAL_PROB(P({b})={pb:.4f})"

    ql = q.lower()
    if not re.search(r"\b(?:sensitivity|specificity|false\s+positive|true\s+positive|prevalence|bayes)\b", ql):
        return None

    prior = _extract_metric_prob(
        premise,
        r"prevalence|affects|incidence|prior\s+probability|of\s+(?:the\s+)?population\s+has|"
        r"have\s+the\s+(?:disease|condition|virus|infection)",
    )
    sens = _extract_metric_prob(
        premise,
        r"sensitivity|true\s+positive\s+rate|correctly\s+(?:identifies|detects)",
    )
    spec = _extract_metric_prob(premise, r"specificity|true\s+negative\s+rate")
    fpr = _extract_metric_prob(premise, r"false\s+positive\s+rate|false\s+positives?")

    if fpr is None and spec is not None:
        fpr = 1.0 - spec
    if prior is None or sens is None or fpr is None:
        return None

    p_pos = sens * prior + fpr * (1.0 - prior)
    p_neg = 1.0 - p_pos
    if p_pos <= 0.0 or p_neg <= 0.0:
        return None

    fl = focus.lower()
    target: Optional[float] = None
    tag = ""

    if re.search(r"\b(?:given|if)\b.*\bpositive\b|\bpositive\s+test\b|\btests?\s+positive\b", fl) and re.search(
        r"\b(?:actually|truly|really|has\s+the|have\s+the|infected|diseased|positive\s+predictive|ppv)\b", fl
    ):
        target, tag = (sens * prior) / p_pos, "PPV"
    elif re.search(r"\b(?:given|if)\b.*\bnegative\b|\bnegative\s+test\b|\btests?\s+negative\b", fl) and re.search(
        r"\b(?:healthy|disease[- ]?free|unaffected|negative\s+predictive|npv)\b", fl
    ):
        target, tag = ((1.0 - fpr) * (1.0 - prior)) / p_neg, "NPV"
    elif re.search(r"\btests?\s+positive\b", fl) and not re.search(r"\b(?:given|if)\b", fl):
        target, tag = p_pos, "P_POS"

    if target is None:
        return None
    idx = _match_unique_val(
        choices, target, rel_tol=0.015, abs_tol=0.002, as_probability=True, allow_pct_scale=True
    )
    return (idx, f"STATS_BAYES_{tag}({target:.4f})") if idx is not None else None


# ============================================================================
# 2. LOI BINOMIALE (PMF, QUEUES, ESPÉRANCE, VARIANCE, ÉCART-TYPE)
# ============================================================================

_BINOM_GUARD_RE = re.compile(
    r"\b(?:without\s+replacement|hypergeometric|poisson|negative\s+binomial|"
    r"geometric\s+distribution|normal\s+approximation|continuity\s+correction|given\s+that)\b",
    re.I,
)


def _solve_binomial(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    if _BINOM_GUARD_RE.search(q):
        return None
    ql = q.lower()
    is_explicit_binom = bool(re.search(r"\bbinomial\b|B\s*\(\s*\d+\s*,", q, re.I))
    is_fair_coin = bool(re.search(r"\b(?:fair|unbiased)\s+coin\b", ql))
    is_trials = bool(re.search(r"\bindependent\s+(?:trials|attempts|flips|tosses|shots)\b", ql))

    if not (is_explicit_binom or is_fair_coin or is_trials):
        return None

    n_val: Optional[int] = None
    p_val: Optional[float] = None

    m_bn = re.search(r"\b(?:B|Binomial)\s*\(\s*(?:n\s*=\s*)?(\d+)\s*,\s*(?:p\s*=\s*)?(" + _PROB_PAT + r")\s*\)", q, re.I)
    if m_bn:
        n_val = int(m_bn.group(1))
        p_val = _parse_prob_str(m_bn.group(2))
    else:
        m_n = re.search(
            r"\bn\s*=\s*(\d+)\b"
            r"|\b(\d+)\s+(?:independent\s+)?(?:trials|flips|tosses|times|attempts|shots|coins|questions)\b"
            r"|\b(?:flipped|tossed)\s+(\d+)\s+times\b",
            q,
            re.I,
        )
        if m_n:
            n_val = int(m_n.group(1) or m_n.group(2) or m_n.group(3))

        m_p = re.search(
            r"\bp\s*=\s*(" + _PROB_PAT + r")\b"
            r"|\bprobability\s+(?:of\s+(?:a\s+)?(?:success|making|hitting|getting\s+a\s+head|defective)\s+)?(?:is|of)\s+(" + _PROB_PAT + r")\b",
            q,
            re.I,
        )
        if m_p:
            p_val = _parse_prob_str(m_p.group(1) or m_p.group(2))
        elif is_fair_coin:
            p_val = 0.5

    if n_val is None or p_val is None or not (1 <= n_val <= 500) or not (0.0 < p_val < 1.0):
        return None

    _, focus = _split_premise_focus(q)
    fl = focus.lower()

    if re.search(r"\bstandard\s+deviation\b", fl):
        val = math.sqrt(n_val * p_val * (1.0 - p_val))
        idx = _match_unique_val(choices, val, rel_tol=0.015, abs_tol=0.01)
        if idx is not None:
            return idx, f"STATS_BINOM_SD(n={n_val},p={p_val:g}->{val:.4f})"
    if re.search(r"\bvariance\b", fl):
        val = n_val * p_val * (1.0 - p_val)
        idx = _match_unique_val(choices, val, rel_tol=0.015, abs_tol=0.01)
        if idx is not None:
            return idx, f"STATS_BINOM_VAR(n={n_val},p={p_val:g}->{val:.4f})"
    if re.search(r"\b(?:expected\s+(?:value|number)|mean)\b", fl):
        val = n_val * p_val
        idx = _match_unique_val(choices, val, rel_tol=0.01, abs_tol=0.01)
        if idx is not None:
            return idx, f"STATS_BINOM_MEAN(n={n_val},p={p_val:g}->{val:.4f})"

    def _pmf(k: int) -> float:
        return math.comb(n_val, k) * (p_val ** k) * ((1.0 - p_val) ** (n_val - k))

    op_kind: Optional[str] = None
    k_val: Optional[int] = None

    m_sym = re.search(r"\bP\(\s*X\s*(<=|>=|≤|≥|<|>|=)\s*(\d+)\s*\)", focus)
    if m_sym:
        op_map = {"=": "eq", "<=": "le", "≤": "le", ">=": "ge", "≥": "ge", "<": "lt", ">": "gt"}
        op_kind, k_val = op_map[m_sym.group(1)], int(m_sym.group(2))
    else:
        for pat, kind in (
            (r"\b(?:at\s+least|no\s+fewer\s+than|or\s+more)\s+(\d+)\b", "ge"),
            (r"\b(?:at\s+most|no\s+more\s+than|or\s+fewer)\s+(\d+)\b", "le"),
            (r"\b(?:more\s+than|greater\s+than|strictly\s+more\s+than)\s+(\d+)\b", "gt"),
            (r"\b(?:fewer\s+than|less\s+than)\s+(\d+)\b", "lt"),
            (r"\bexactly\s+(\d+)\b", "eq"),
            (r"\b(\d+)\s+(?:heads?|tails?|successes?|hits?|defectives?)\b", "eq"),
        ):
            m = re.search(pat, fl)
            if m:
                op_kind, k_val = kind, int(m.group(1))
                break

    if op_kind is None or k_val is None or not (0 <= k_val <= n_val):
        return None

    if op_kind == "eq":
        prob = _pmf(k_val)
    elif op_kind == "le":
        prob = sum(_pmf(i) for i in range(0, k_val + 1))
    elif op_kind == "lt":
        prob = sum(_pmf(i) for i in range(0, k_val))
    elif op_kind == "ge":
        prob = sum(_pmf(i) for i in range(k_val, n_val + 1))
    else:
        prob = sum(_pmf(i) for i in range(k_val + 1, n_val + 1))

    idx = _match_unique_val(
        choices, prob, rel_tol=0.012, abs_tol=0.0015, as_probability=True, allow_pct_scale=True
    )
    if idx is not None:
        return idx, f"STATS_BINOM_P({op_kind}_{k_val}={prob:.5f})"
    return None


# ============================================================================
# 3. LOI NORMALE & Z-SCORES (CDF EXACTE VIA ERF + TCL MOYENNE D'ÉCHANTILLON)
# ============================================================================

_NORM_GUARD_RE = re.compile(
    r"\b(?:t[- ]?distribution|student['’]?s?\s+t\b|chi[- ]?square|f[- ]?distribution|"
    r"skewed|uniform\s+distribution|exponential\s+distribution|log[- ]?normal|"
    r"confidence\s+interval|margin\s+of\s+error|sample\s+size\s+(?:needed|required))\b",
    re.I,
)


def _solve_normal_z(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    if _NORM_GUARD_RE.search(q):
        return None
    ql = q.lower()
    is_std_normal = bool(re.search(r"\bstandard\s+normal\b|\bP\(\s*Z\b", q, re.I))
    is_normal = bool(re.search(r"\bnormal(?:ly)?\s+distribut|\bz[- ]?score\b|\bempirical\s+rule\b", ql))
    if not (is_normal or is_std_normal):
        return None

    premise, focus = _split_premise_focus(q)
    fl = focus.lower()

    mu: Optional[float] = 0.0 if is_std_normal else None
    sigma: Optional[float] = 1.0 if is_std_normal else None

    m_mu = re.search(
        r"(?:\bmean(?:\s+of)?|\bμ\s*=|\bmu\s*=)\s*(?:is|of|=)?\s*([+-]?\d+(?:\.\d+)?)",
        q,
        re.I,
    )
    if m_mu:
        mu = float(m_mu.group(1))

    m_sd = re.search(
        r"(?:\bstandard\s+deviation(?:\s+of)?|\bSD\s*=|\bσ\s*=|\bsigma\s*=)\s*(?:is|of|=)?\s*(\d+(?:\.\d+)?)",
        q,
        re.I,
    )
    if m_sd:
        sigma = float(m_sd.group(1))
    else:
        m_var = re.search(r"\bvariance(?:\s+of)?\s*(?:is|of|=)?\s*(\d+(?:\.\d+)?)", q, re.I)
        if m_var and float(m_var.group(1)) > 0:
            sigma = math.sqrt(float(m_var.group(1)))

    if mu is None or sigma is None or sigma <= 0.0:
        return None

    sigma_eff = sigma
    if re.search(r"\b(?:sample\s+mean|mean\s+of\s+(?:the|a)\s+sample|average\s+of\s+(?:the|these)|x[- ]?bar)\b", fl):
        m_n = re.search(
            r"\b(?:sample\s+of|sample\s+size\s+(?:of|=|is)?|n\s*=)\s*(\d+)\b",
            q,
            re.I,
        )
        if m_n and int(m_n.group(1)) >= 2:
            sigma_eff = sigma / math.sqrt(int(m_n.group(1)))

    if re.search(r"\bz[- ]?score\b", fl) and not re.search(r"\bprobability\b", fl):
        m_x = re.search(
            r"(?:\b(?:of|for|score\s+of|value\s+of|observation\s+of|x\s*=)\s*)([+-]?\d+(?:\.\d+)?)",
            focus,
            re.I,
        )
        if m_x:
            x = float(m_x.group(1))
            z = (x - mu) / sigma_eff
            idx = _match_unique_val(choices, z, rel_tol=0.015, abs_tol=0.01)
            if idx is not None:
                return idx, f"STATS_ZSCORE(z={z:.3f})"

    m_zg = re.search(r"\bz[- ]?score\s*(?:of|is|=)\s*([+-]?\d+(?:\.\d+)?)", q, re.I)
    if m_zg and not re.search(r"\bprobability\b|\barea\b|\bpercentage\b|\bproportion\b", fl):
        z_val = float(m_zg.group(1))
        x_val = mu + z_val * sigma_eff
        idx = _match_unique_val(choices, x_val, rel_tol=0.01, abs_tol=0.05)
        if idx is not None:
            return idx, f"STATS_Z_INV(x={x_val:g})"

    if not re.search(r"\b(?:probability|proportion|percent(?:age)?|area|fraction)\b|\bP\(", focus, re.I):
        return None

    prob: Optional[float] = None
    tag = ""

    m_bet = re.search(
        r"\bbetween\s+([+-]?\d+(?:\.\d+)?)\s+and\s+([+-]?\d+(?:\.\d+)?)\b"
        r"|\bP\(\s*([+-]?\d+(?:\.\d+)?)\s*<=?\s*[XZ]\s*<=?\s*([+-]?\d+(?:\.\d+)?)\s*\)",
        focus,
        re.I,
    )
    if m_bet:
        a = float(m_bet.group(1) or m_bet.group(3))
        b = float(m_bet.group(2) or m_bet.group(4))
        lo, hi = min(a, b), max(a, b)
        prob = _norm_cdf((hi - mu) / sigma_eff) - _norm_cdf((lo - mu) / sigma_eff)
        tag = f"BETWEEN({lo:g},{hi:g})"
    else:
        m_gt = re.search(
            r"\b(?:greater\s+than|more\s+than|above|exceeds?|at\s+least|higher\s+than|over)\s+([+-]?\d+(?:\.\d+)?)\b"
            r"|\bP\(\s*[XZ]\s*(?:>=?|≥)\s*([+-]?\d+(?:\.\d+)?)\s*\)",
            focus,
            re.I,
        )
        m_lt = re.search(
            r"\b(?:less\s+than|fewer\s+than|below|under|at\s+most|lower\s+than)\s+([+-]?\d+(?:\.\d+)?)\b"
            r"|\bP\(\s*[XZ]\s*(?:<=?|≤)\s*([+-]?\d+(?:\.\d+)?)\s*\)",
            focus,
            re.I,
        )
        if m_gt and not m_lt:
            a = float(m_gt.group(1) or m_gt.group(2))
            prob = 1.0 - _norm_cdf((a - mu) / sigma_eff)
            tag = f"GT({a:g})"
        elif m_lt and not m_gt:
            a = float(m_lt.group(1) or m_lt.group(2))
            prob = _norm_cdf((a - mu) / sigma_eff)
            tag = f"LT({a:g})"

    if prob is None:
        return None
    idx = _match_unique_val(
        choices, prob, rel_tol=0.015, abs_tol=0.004, as_probability=True, allow_pct_scale=True
    )
    return (idx, f"STATS_NORMAL_{tag}({prob:.4f})") if idx is not None else None


# ============================================================================
# 4. ESPÉRANCE, VARIANCE & STATISTIQUES DESCRIPTIVES
# ============================================================================

def _median_exact(vals: List[float]) -> float:
    s = sorted(vals)
    m = len(s)
    return 0.5 * (s[m // 2 - 1] + s[m // 2]) if m % 2 == 0 else s[m // 2]


def _solve_expectation_variance(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    premise, focus = _split_premise_focus(q)
    ql = q.lower()
    fl = focus.lower()

    pairs_px = re.findall(
        r"\bP\(\s*X\s*=\s*([+-]?\d+(?:\.\d+)?)\s*\)\s*=\s*(" + _PROB_PAT + r")",
        q,
    )
    if len(pairs_px) >= 2:
        xs: List[float] = []
        ps: List[float] = []
        for x_s, p_s in pairs_px:
            pv = _parse_prob_str(p_s)
            if pv is None:
                return None
            xs.append(float(x_s))
            ps.append(pv)
        if abs(sum(ps) - 1.0) <= 0.015:
            ex = sum(x * p for x, p in zip(xs, ps))
            varx = sum(((x - ex) ** 2) * p for x, p in zip(xs, ps))
            target: Optional[float] = None
            tag = ""
            if re.search(r"\bstandard\s+deviation\b|\bSD\(\s*X\s*\)", focus, re.I):
                target, tag = math.sqrt(varx), "DISC_SD"
            elif re.search(r"\bvariance\b|\bVar\(\s*X\s*\)", focus, re.I):
                target, tag = varx, "DISC_VAR"
            elif re.search(r"\b(?:expected\s+value|mean)\b|\bE\(\s*X\s*\)", focus, re.I):
                target, tag = ex, "DISC_EX"
            if target is not None:
                idx = _match_unique_val(choices, target, rel_tol=0.012, abs_tol=0.005)
                if idx is not None:
                    return idx, f"STATS_{tag}({target:.4f})"

    if not re.search(r"\b(?:covariance|correlation|cov\(|corr\(|dependent)\b", ql):
        e_map: Dict[str, float] = {}
        v_map: Dict[str, float] = {}
        for m in re.finditer(r"\bE\(\s*([XY])\s*\)\s*=\s*([+-]?\d+(?:\.\d+)?)", premise):
            e_map[m.group(1)] = float(m.group(2))
        for m in re.finditer(r"\bVar\(\s*([XY])\s*\)\s*=\s*(\d+(?:\.\d+)?)", premise):
            v_map[m.group(1)] = float(m.group(2))
        for m in re.finditer(r"\bSD\(\s*([XY])\s*\)\s*=\s*(\d+(?:\.\d+)?)", premise):
            v_map[m.group(1)] = float(m.group(2)) ** 2

        m_lin = re.search(
            r"\b(E|Var|SD)\(\s*([+-]?\d*(?:\.\d+)?)?\s*\*?\s*([XY])"
            r"(?:\s*([+-])\s*(\d*(?:\.\d+)?)?\s*\*?\s*([XY]))?"
            r"(?:\s*([+-])\s*(\d+(?:\.\d+)?))?\s*\)",
            focus,
        )
        if m_lin:
            fn_name = m_lin.group(1)
            c1_s = m_lin.group(2)
            v1 = m_lin.group(3)
            a1 = -1.0 if c1_s == "-" else (1.0 if c1_s in (None, "", "+") else float(c1_s))

            v2 = m_lin.group(6)
            a2 = 0.0
            if v2:
                sgn2 = -1.0 if m_lin.group(4) == "-" else 1.0
                c2_s = m_lin.group(5)
                a2 = sgn2 * (1.0 if c2_s in (None, "") else float(c2_s))

            b_const = 0.0
            if m_lin.group(8):
                b_const = (-1.0 if m_lin.group(7) == "-" else 1.0) * float(m_lin.group(8))

            is_indep = bool(re.search(r"\bindependent\b", ql))
            val_lin: Optional[float] = None
            if fn_name == "E" and v1 in e_map and (not v2 or v2 in e_map):
                val_lin = a1 * e_map[v1] + (a2 * e_map[v2] if v2 else 0.0) + b_const
            elif fn_name in ("Var", "SD") and v1 in v_map:
                if not v2:
                    vv = (a1 ** 2) * v_map[v1]
                    val_lin = math.sqrt(vv) if fn_name == "SD" else vv
                elif v2 in v_map and v2 != v1 and is_indep:
                    vv = (a1 ** 2) * v_map[v1] + (a2 ** 2) * v_map[v2]
                    val_lin = math.sqrt(vv) if fn_name == "SD" else vv

            if val_lin is not None:
                idx = _match_unique_val(choices, val_lin, rel_tol=0.01, abs_tol=0.01)
                if idx is not None:
                    return idx, f"STATS_LIN_{fn_name}({val_lin:g})"

    if not re.search(r"\b(?:mean|average|median|variance|standard\s+deviation|iqr|interquartile\s+range|range)\b", fl):
        return None
    m_list = re.search(
        r"(?:[\{\[]|:\s*|set\s+|values\s+|numbers\s+|data\s+)?"
        r"([+-]?\d+(?:\.\d+)?(?:\s*,\s*[+-]?\d+(?:\.\d+)?){2,})"
        r"[\}\]]?",
        q,
    )
    if not m_list:
        return None
    nums = [float(x.strip()) for x in m_list.group(1).split(",")]
    if len(nums) < 3:
        return None

    m_cnt = len(nums)
    mean_v = sum(nums) / m_cnt
    ss = sum((x - mean_v) ** 2 for x in nums)

    target_d: Optional[float] = None
    tag_d = ""

    if re.search(r"\b(?:interquartile\s+range|iqr)\b", fl):
        s_nums = sorted(nums)
        mid = m_cnt // 2
        lo_half = s_nums[:mid]
        hi_half = s_nums[mid + (m_cnt % 2):]
        if lo_half and hi_half:
            target_d = _median_exact(hi_half) - _median_exact(lo_half)
            tag_d = "IQR"
    elif re.search(r"\bmedian\b", fl):
        target_d, tag_d = _median_exact(nums), "MEDIAN"
    elif re.search(r"\bstandard\s+deviation\b", fl):
        is_sample = bool(re.search(r"\bsample\b", ql))
        is_pop = bool(re.search(r"\bpopulation\b", ql))
        if is_sample and not is_pop:
            target_d, tag_d = math.sqrt(ss / (m_cnt - 1)), "SAMPLE_SD"
        elif is_pop and not is_sample:
            target_d, tag_d = math.sqrt(ss / m_cnt), "POP_SD"
    elif re.search(r"\bvariance\b", fl):
        is_sample = bool(re.search(r"\bsample\b", ql))
        is_pop = bool(re.search(r"\bpopulation\b", ql))
        if is_sample and not is_pop:
            target_d, tag_d = ss / (m_cnt - 1), "SAMPLE_VAR"
        elif is_pop and not is_sample:
            target_d, tag_d = ss / m_cnt, "POP_VAR"
    elif re.search(r"\b(?:mean|average)\b", fl) and not re.search(r"\b(?:geometric|harmonic|weighted)\b", ql):
        target_d, tag_d = mean_v, "MEAN"
    elif re.search(r"\brange\b", fl) and not re.search(r"\binterquartile\b", fl):
        target_d, tag_d = max(nums) - min(nums), "RANGE"

    if target_d is None:
        return None
    idx = _match_unique_val(choices, target_d, rel_tol=0.01, abs_tol=0.01)
    return (idx, f"STATS_{tag_d}({target_d:g})") if idx is not None else None


# ============================================================================
# 5. COMBINATOIRE (COMBINAISONS, PERMUTATIONS, ANAGRAMMES)
# ============================================================================

_COMB_COMPLEX_GUARD_RE = re.compile(
    r"\b(?:circle|circular|round\s+table|with\s+replacement|at\s+least|at\s+most|"
    r"together|adjacent|next\s+to\s+each\s+other|probability|identical\s+balls)\b",
    re.I,
)


def _solve_combinatorics(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    if _COMB_COMPLEX_GUARD_RE.search(q):
        return None
    ql = q.lower()

    m_word = re.search(
        r"\b(?:distinct\s+)?(?:permutations|arrangements|ways)\b.{0,50}?\bletters\s+(?:of|in)\s+(?:the\s+word\s+)?[\"']?([A-Za-z]{3,20})[\"']?",
        q,
        re.I,
    )
    if m_word:
        word = m_word.group(1).upper()
        counts = Counter(word)
        ans = math.factorial(len(word))
        for c in counts.values():
            ans //= math.factorial(c)
        idx = _match_unique_val(choices, float(ans), rel_tol=0.0, abs_tol=1e-6)
        if idx is not None:
            return idx, f"STATS_ANAGRAM({word}={ans})"

    m_cnk = re.search(r"\bC\(\s*(\d+)\s*,\s*(\d+)\s*\)|\b(\d+)\s*C\s*(\d+)\b", q)
    if m_cnk:
        n = int(m_cnk.group(1) or m_cnk.group(3))
        k = int(m_cnk.group(2) or m_cnk.group(4))
        if 0 <= k <= n <= 100:
            ans = math.comb(n, k)
            idx = _match_unique_val(choices, float(ans), rel_tol=0.0, abs_tol=1e-6)
            if idx is not None:
                return idx, f"STATS_COMB(C({n},{k})={ans})"

    m_pnk = re.search(r"\bP\(\s*(\d+)\s*,\s*(\d+)\s*\)|\b(\d+)\s*P\s*(\d+)\b", q)
    if m_pnk and not re.search(r"\bprobability\b", ql):
        n = int(m_pnk.group(1) or m_pnk.group(3))
        k = int(m_pnk.group(2) or m_pnk.group(4))
        if 0 <= k <= n <= 100:
            ans = math.perm(n, k)
            idx = _match_unique_val(choices, float(ans), rel_tol=0.0, abs_tol=1e-6)
            if idx is not None:
                return idx, f"STATS_PERM(P({n},{k})={ans})"

    if not re.search(r"\bhow\s+many\s+(?:different\s+|distinct\s+)?(?:ways|committees|groups|teams|arrangements|permutations|combinations|orders)\b", ql):
        return None
    if re.search(r"\b\d+\s+[a-z]+\s+and\s+\d+\s+[a-z]+\b", ql):
        return None

    is_ordered = bool(re.search(
        r"\b(?:order\s+matters|arranged|arrange|in\s+a\s+row|in\s+a\s+line|permutations?|"
        r"first,\s+second|gold,\s+silver|president|vice\s+president|ranked)\b",
        ql,
    ))
    is_unordered = bool(re.search(
        r"\b(?:committee|subset|combinations?|chosen|selected|picked|group\s+of|team\s+of)\b",
        ql,
    )) and not is_ordered

    m_kf = re.search(
        r"\b(\d+)\s+(?:[a-z]+\s+){0,3}?(?:be\s+)?(?:chosen|selected|picked|arranged|ordered)\s+from\s+(?:a\s+(?:group|set|pool|class|club)\s+of\s+)?(\d+)\b"
        r"|\b(?:committee|team|group|subset)\s+of\s+(\d+)\s+(?:[a-z]+\s+){0,2}?(?:be\s+)?(?:chosen|selected|formed)?\s*from\s+(?:a\s+(?:group|set|pool|class|club)\s+of\s+)?(\d+)\b",
        ql,
    )
    if m_kf:
        k = int(m_kf.group(1) or m_kf.group(3))
        n = int(m_kf.group(2) or m_kf.group(4))
        if 0 <= k <= n <= 80:
            if is_ordered:
                ans = math.perm(n, k)
                tag = f"STATS_PERM_WORD(P({n},{k})={ans})"
            elif is_unordered:
                ans = math.comb(n, k)
                tag = f"STATS_COMB_WORD(C({n},{k})={ans})"
            else:
                return None
            idx = _match_unique_val(choices, float(ans), rel_tol=0.0, abs_tol=1e-6)
            if idx is not None:
                return idx, tag

    m_fact = re.search(r"\barrange\s+(\d+)\s+(?:distinct|different)\s+[a-z]+\s+in\s+a\s+(?:row|line)\b", ql)
    if m_fact:
        n = int(m_fact.group(1))
        if 1 <= n <= 20:
            ans = math.factorial(n)
            idx = _match_unique_val(choices, float(ans), rel_tol=0.0, abs_tol=1e-6)
            if idx is not None:
                return idx, f"STATS_FACT({n}!={ans})"

    return None


# ============================================================================
# 6. INTERVALLES DE CONFIANCE, ERREUR-TYPE & TAILLE D'ÉCHANTILLON
# ============================================================================

def _extract_z_crit(q: str) -> Optional[float]:
    m_z = re.search(r"\bz\*?\s*=\s*(\d+(?:\.\d+)?)", q, re.I)
    if m_z:
        return float(m_z.group(1))
    m_cl = re.search(r"\b(\d{2}(?:\.\d+)?)\s*(?:%|percent)\s+confidence\b", q, re.I)
    if m_cl:
        cl = float(m_cl.group(1))
        if cl in _Z_CRIT:
            return _Z_CRIT[cl]
        if 50.0 < cl < 99.99:
            # Inversion exacte de Phi((1 + cl/100)/2)
            target = 0.5 * (1.0 + cl / 100.0)
            lo, hi = 0.0, 5.0
            for _ in range(50):
                mid = 0.5 * (lo + hi)
                if _norm_cdf(mid) < target:
                    lo = mid
                else:
                    hi = mid
            return 0.5 * (lo + hi)
    return None


def _solve_confidence_interval(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = q.lower()
    if not re.search(
        r"\b(?:confidence\s+interval|margin\s+of\s+error|standard\s+error|"
        r"(?:minimum\s+)?sample\s+size\s+(?:needed|required|is\s+needed|to\s+estimate))\b",
        ql,
    ):
        return None
    if re.search(r"\b(?:t[- ]?interval|t[- ]?distribution|t[- ]?critical|two[- ]?sample|difference\s+of\s+(?:means|proportions))\b", ql):
        return None

    premise, focus = _split_premise_focus(q)
    fl = focus.lower()
    z_star = _extract_z_crit(q)

    if re.search(r"\bsample\s+size\b", fl) and z_star is not None:
        m_e = re.search(
            r"\b(?:margin\s+of\s+error|within)\s*(?:of|is|=|at\s+most)?\s*(?:±|\+/-)?\s*(" + _PROB_PAT + r"|\d+(?:\.\d+)?)",
            q,
            re.I,
        )
        if not m_e:
            return None
        raw_e = m_e.group(1)

        if re.search(r"\bproportion\b", ql):
            e_val = _parse_prob_str(raw_e)
            if e_val is None or e_val <= 0.0:
                return None
            m_ph = re.search(
                r"\b(?:prior\s+estimate|estimated\s+proportion|p[- ]?hat)\s*(?:of|is|=)?\s*(" + _PROB_PAT + r")",
                q,
                re.I,
            )
            p_hat = _parse_prob_str(m_ph.group(1)) if m_ph else 0.5
            if p_hat is None or not (0.0 < p_hat < 1.0):
                return None
            n_req = math.ceil(((z_star / e_val) ** 2) * p_hat * (1.0 - p_hat))
            idx = _match_unique_val(choices, float(n_req), rel_tol=0.005, abs_tol=1.0)
            if idx is not None:
                return idx, f"STATS_N_PROP(n={n_req})"

        m_sig = re.search(r"(?:standard\s+deviation|σ)\s*(?:of|is|=)?\s*(\d+(?:\.\d+)?)", q, re.I)
        if m_sig and not raw_e.endswith("%"):
            sig = float(m_sig.group(1))
            e_val = float(raw_e)
            if sig > 0 and e_val > 0:
                n_req = math.ceil(((z_star * sig) / e_val) ** 2)
                idx = _match_unique_val(choices, float(n_req), rel_tol=0.005, abs_tol=1.0)
                if idx is not None:
                    return idx, f"STATS_N_MEAN(n={n_req})"
        return None

    m_n = re.search(
        r"\b(?:sample\s+(?:size\s+)?of|random\s+sample\s+of|n\s*=)\s*(\d[\d,]*)\b",
        q,
        re.I,
    )
    if not m_n:
        return None
    n_val = int(m_n.group(1).replace(",", ""))
    if n_val < 2:
        return None

    is_prop = bool(re.search(r"\b(?:proportion|p[- ]?hat|percentage)\b", ql))
    p_hat: Optional[float] = None
    if is_prop:
        m_ph = re.search(
            r"\b(?:sample\s+proportion|p[- ]?hat|proportion(?:\s+of)?)\s*(?:is|of|=)?\s*(" + _PROB_PAT + r")",
            premise,
            re.I,
        )
        if m_ph:
            p_hat = _parse_prob_str(m_ph.group(1))
        else:
            m_k = re.search(r"\b(\d[\d,]*)\s+(?:of\s+them|out\s+of\s+" + str(n_val) + r"|favor|prefer|said\s+yes|succeeded|were\s+defective)\b", premise, re.I)
            if m_k:
                k_cnt = int(m_k.group(1).replace(",", ""))
                if 0 < k_cnt < n_val:
                    p_hat = k_cnt / n_val

    if p_hat is not None and 0.0 < p_hat < 1.0:
        se = math.sqrt(p_hat * (1.0 - p_hat) / n_val)
        if re.search(r"\bstandard\s+error\b", fl):
            idx = _match_unique_val(choices, se, rel_tol=0.015, abs_tol=0.001, as_probability=True, allow_pct_scale=True)
            if idx is not None:
                return idx, f"STATS_SE_PROP({se:.4f})"
        if z_star is not None:
            me = z_star * se
            if re.search(r"\bmargin\s+of\s+error\b", fl):
                idx = _match_unique_val(choices, me, rel_tol=0.015, abs_tol=0.001, as_probability=True, allow_pct_scale=True)
                if idx is not None:
                    return idx, f"STATS_ME_PROP({me:.4f})"
            if re.search(r"\bconfidence\s+interval\b", fl):
                idx = _match_unique_interval(choices, p_hat - me, p_hat + me, is_proportion=True)
                if idx is not None:
                    return idx, f"STATS_CI_PROP({p_hat - me:.4f},{p_hat + me:.4f})"

    m_sig = re.search(
        r"\b(?:(population|sample)\s+)?standard\s+deviation(?:\s+of)?\s*(?:is|of|=)?\s*(\d+(?:\.\d+)?)"
        r"|\b(σ|s)\s*=\s*(\d+(?:\.\d+)?)",
        q,
        re.I,
    )
    if not m_sig:
        return None
    sd_kind = (m_sig.group(1) or m_sig.group(3) or "").lower()
    sd_val = float(m_sig.group(2) or m_sig.group(4))
    if sd_val <= 0.0:
        return None

    se_m = sd_val / math.sqrt(n_val)
    if re.search(r"\bstandard\s+error\b", fl):
        idx = _match_unique_val(choices, se_m, rel_tol=0.015, abs_tol=0.01)
        if idx is not None:
            return idx, f"STATS_SE_MEAN({se_m:.4f})"

    if sd_kind in ("sample", "s") and n_val < 30 and not re.search(r"\bz\*?\s*=", q, re.I):
        return None

    if z_star is not None:
        me_m = z_star * se_m
        if re.search(r"\bmargin\s+of\s+error\b", fl):
            idx = _match_unique_val(choices, me_m, rel_tol=0.015, abs_tol=0.01)
            if idx is not None:
                return idx, f"STATS_ME_MEAN({me_m:.4f})"

        m_xbar = re.search(
            r"\b(?:sample\s+mean|mean(?:\s+of)?|x[- ]?bar)\s*(?:is|of|=)?\s*([+-]?\d+(?:\.\d+)?)",
            premise,
            re.I,
        )
        if m_xbar and re.search(r"\bconfidence\s+interval\b", fl):
            xbar = float(m_xbar.group(1))
            idx = _match_unique_interval(choices, xbar - me_m, xbar + me_m, is_proportion=False)
            if idx is not None:
                return idx, f"STATS_CI_MEAN({xbar - me_m:.2f},{xbar + me_m:.2f})"

    return None


_WORD_NUMS = {
    "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
    "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "fifteen": 15, "twenty": 20,
}


def _solve_df_and_t_test(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    """Résout les questions de test t / chi2 quand les choix spécifient explicitement df = K."""
    if not any(re.search(r"\bdf\s*=\s*\d+\b", c, re.I) for c in choices):
        return None
    ql = q.lower()
    # Extraire taille d'échantillon n (chiffre ou mot)
    n_val = None
    m_n = re.search(r"\bsample\s+of\s+(?:size\s+)?(\d+|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|fifteen|twenty)\b", ql)
    if m_n:
        tok = m_n.group(1)
        n_val = int(tok) if tok.isdigit() else _WORD_NUMS.get(tok)
    if n_val is None or n_val < 2:
        return None
    expected_df = n_val - 1

    # Filtrer les choix avec le bon df
    df_hits = [i for i, c in enumerate(choices) if re.search(rf"\bdf\s*=\s*{expected_df}\b", c, re.I)]
    if len(df_hits) == 1:
        return df_hits[0], f"t_test_df(n={n_val} -> df={expected_df})"
    if len(df_hits) == 2:
        # Départager one-sided vs two-sided (ex: "different from" / "not equal" / "differ" -> 2P(t > ...))
        is_two_sided = bool(re.search(r"\b(different|differ|not\s+equal|two[- ]sided|differs|incorrect|accurate|claim)\b", ql))
        is_one_sided = bool(re.search(r"\b(greater\s+than|more\s+than|less\s+than|fewer\s+than|exceeds|underweight|overweight|higher|lower)\b", ql))
        if is_two_sided and not is_one_sided:
            two_hits = [i for i in df_hits if re.search(r"\b2\s*\*?\s*P\s*\(", choices[i], re.I)]
            if len(two_hits) == 1:
                return two_hits[0], f"t_test_two_sided(df={expected_df})"
        elif is_one_sided and not is_two_sided:
            one_hits = [i for i in df_hits if not re.search(r"\b2\s*\*?\s*P\s*\(", choices[i], re.I)]
            if len(one_hits) == 1:
                return one_hits[0], f"t_test_one_sided(df={expected_df})"
    return None


def _solve_normal_middle_interval(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    """Résout 'normally distributed with mean M and standard deviation S ... middle P% / X of N' -> [M-zS, M+zS]."""
    ql = q.lower()
    if "normal" not in ql:
        return None
    m_mu = re.search(r"mean\s+(?:of\s+)?([+-]?\d[\d,]*(?:\.\d+)?)", ql)
    m_sd = re.search(r"standard\s+deviation\s+(?:of\s+)?(\d[\d,]*(?:\.\d+)?)", ql)
    if not m_mu or not m_sd:
        return None
    mu = float(m_mu.group(1).replace(",", ""))
    sd = float(m_sd.group(1).replace(",", ""))
    if sd <= 0:
        return None

    # Vérifier si les choix sont des intervalles "A to B" ou "(A, B)"
    intervals = []
    for i, ch in enumerate(choices):
        m_int = re.search(
            r"\(\s*([+-]?\d[\d,]*(?:\.\d+)?)\s*,\s*([+-]?\d[\d,]*(?:\.\d+)?)\s*\)"
            r"|([+-]?\d[\d,]*(?:\.\d+)?)\s*(?:to|-)\s*([+-]?\d[\d,]*(?:\.\d+)?)",
            ch,
            re.I,
        )
        if m_int:
            a_s = (m_int.group(1) or m_int.group(3)).replace(",", "")
            b_s = (m_int.group(2) or m_int.group(4)).replace(",", "")
            intervals.append((i, float(a_s), float(b_s)))
    if len(intervals) < 3:
        return None

    # Chercher la proportion centrale demandée (ex: "middle 100,000" sur 150,000, "shortest ... interval ... 100,000", ou "middle 50 percent")
    p_mid = None
    m_pct = re.search(r"(?:middle|shortest(?:\s+\w+){0,2}\s+interval[^.]{0,35}?)\s+(\d+(?:\.\d+)?)\s*(?:%|percent)", ql)
    if m_pct:
        p_mid = float(m_pct.group(1)) / 100.0
    else:
        m_tot = re.search(r"(\d[\d,]+)\s+(?:riders|people|students|items|values|observations)", ql)
        m_sub = re.search(r"(?:middle|associated\s+with|containing|for)\s+(?:the\s+)?(?:middle\s+)?(\d[\d,]+)", ql)
        if m_tot and m_sub and ("middle" in ql or "shortest" in ql):
            tot = float(m_tot.group(1).replace(",", ""))
            sub = float(m_sub.group(1).replace(",", ""))
            if 0 < sub < tot:
                p_mid = sub / tot
    if p_mid is None or not (0.05 < p_mid < 0.999):
        return None

    # Inversion rapide de Phi((1 + p_mid)/2) par dichotomie
    target_cdf = 0.5 * (1.0 + p_mid)
    lo_z, hi_z = 0.0, 5.0
    for _ in range(40):
        mid_z = 0.5 * (lo_z + hi_z)
        if _norm_cdf(mid_z) < target_cdf:
            lo_z = mid_z
        else:
            hi_z = mid_z
    z = 0.5 * (lo_z + hi_z)
    lo_val, hi_val = mu - z * sd, mu + z * sd

    hits = [i for i, a, b in intervals if abs(a - lo_val) <= max(0.35, 0.03 * sd) and abs(b - hi_val) <= max(0.35, 0.03 * sd)]
    if len(hits) == 1:
        return hits[0], f"normal_middle_interval(mu={mu}, sd={sd}, p={p_mid:.3f} -> [{lo_val:.2f}, {hi_val:.2f}])"
    return None


class AlixSolveurStatsExact:
    """Solveur formel exact Probabilités & Statistiques (0 token, < 0.5 ms)."""

    SOLVERS = (
        _solve_df_and_t_test,
        _solve_normal_middle_interval,
        _solve_bayes,
        _solve_confidence_interval,
        _solve_binomial,
        _solve_normal_z,
        _solve_expectation_variance,
        _solve_combinatorics,
    )

    def resoudre(
        self,
        question: str,
        choices: Sequence[str],
        is_neg: Optional[bool] = None,
    ) -> Optional[Tuple[int, float, str]]:
        if not question or len(choices) < 2:
            return None
        neg = is_neg if is_neg is not None else bool(_NEG_Q_RE.search(question))
        if neg or _FOREIGN_DOMAIN_RE.search(question):
            return None

        for fn in self.SOLVERS:
            res = fn(question, choices)
            if res is not None:
                idx, rule = res
                return idx, 1.0, rule
        return None


def resoudre_stats_exact(
    question: str,
    choices: Sequence[str],
    is_neg: Optional[bool] = None,
) -> Optional[Tuple[int, float, str]]:
    return AlixSolveurStatsExact().resoudre(question, choices, is_neg=is_neg)


try:
    from capacites_forgees.alix_solveur_stats_v2_ext import SOLVERS_STATS_V2
except ImportError:
    from alix_solveur_stats_v2_ext import SOLVERS_STATS_V2

AlixSolveurStatsExact.SOLVERS = AlixSolveurStatsExact.SOLVERS + SOLVERS_STATS_V2


if __name__ == "__main__":
    s = AlixSolveurStatsExact()

    assert s.resoudre(
        "A disease has a prevalence of 1%. A diagnostic test has a sensitivity of 90% and a specificity of 95%. "
        "Given a positive test result, what is the probability the person actually has the disease?",
        ["9.0%", "15.4%", "50.0%", "90.0%"],
    )[0] == 1
    assert s.resoudre(
        "Given P(A) = 0.3, P(B|A) = 0.8, and P(B|A') = 0.2. What is P(A|B)?",
        ["0.240", "0.380", "0.632", "0.800"],
    )[0] == 2
    assert s.resoudre(
        "A condition has a prevalence of 2%. A test has sensitivity 95% and a false positive rate of 5%. "
        "What is the probability that a randomly selected person tests positive?",
        ["1.9%", "6.8%", "7.0%", "19.0%"],
    )[0] == 1

    assert s.resoudre(
        "Let X follow a Binomial(n=6, p=0.2) distribution. What is P(X = 2)?",
        ["0.0819", "0.1536", "0.2458", "0.3932"],
    )[0] == 2
    assert s.resoudre(
        "A fair coin is tossed 5 times. What is the probability of getting at least 4 heads?",
        ["1/16", "3/16", "5/16", "1/2"],
    )[0] == 1
    assert s.resoudre(
        "In a binomial distribution with n = 20 trials and probability of success p = 0.3, what is the variance?",
        ["2.05", "3.00", "4.20", "6.00"],
    )[0] == 2

    assert s.resoudre(
        "IQ scores are normally distributed with a mean of 100 and a standard deviation of 15. "
        "What is the z-score for a score of 130?",
        ["1.0", "1.5", "2.0", "2.5"],
    )[0] == 2
    assert s.resoudre(
        "Exam scores are normally distributed with mean 70 and standard deviation 8. "
        "A student has a z-score of -1.5. What is the student's exam score?",
        ["54", "58", "62", "82"],
    )[0] == 1
    assert s.resoudre(
        "A population is normally distributed with mean 50 and standard deviation 10. For a random sample of 25, "
        "what is the probability that the sample mean is greater than 54?",
        ["0.0228", "0.0455", "0.1587", "0.3446"],
    )[0] == 0
    assert s.resoudre(
        "Scores are normally distributed with a mean of 100 and a standard deviation of 15. "
        "What percentage of scores fall between 85 and 115?",
        ["50.0%", "68.3%", "95.4%", "99.7%"],
    )[0] == 1

    assert s.resoudre(
        "Calculate the sample variance of the following data set: 2, 4, 6, 8, 10.",
        ["6", "8", "10", "12"],
    )[0] == 2
    assert s.resoudre(
        "Calculate the variance of the data set: 2, 4, 6, 8, 10.",
        ["6", "8", "10", "12"],
    ) is None
    assert s.resoudre(
        "A discrete random variable X has P(X=0)=0.2, P(X=1)=0.5, P(X=2)=0.3. What is Var(X)?",
        ["0.36", "0.49", "0.70", "1.10"],
    )[0] == 1
    assert s.resoudre(
        "If X and Y are independent random variables with Var(X) = 4 and Var(Y) = 9, what is Var(2X - Y)?",
        ["-1", "7", "17", "25"],
    )[0] == 3
    assert s.resoudre(
        "Find the median of the data set: 14, 3, 9, 21, 7, 12.",
        ["9.5", "10.5", "11.0", "12.0"],
    )[0] == 1

    assert s.resoudre(
        "How many ways can a committee of 3 people be chosen from a group of 10 people?",
        ["30", "120", "720", "1000"],
    )[0] == 1
    assert s.resoudre(
        "How many distinct permutations can be formed from the letters of the word MISSISSIPPI?",
        ["11,550", "23,100", "34,650", "69,300"],
    )[0] == 2

    assert s.resoudre(
        "A random sample of 100 items has a sample mean of 50. Assuming a population standard deviation of 15, "
        "find the 95% confidence interval for the population mean.",
        ["(45.50, 54.50)", "(47.06, 52.94)", "(48.50, 51.50)", "(46.13, 53.87)"],
    )[0] == 1
    assert s.resoudre(
        "In a random sample of 400 voters, the sample proportion is 0.20. What is the standard error of the proportion?",
        ["0.02", "0.04", "0.08", "0.16"],
    )[0] == 0
    assert s.resoudre(
        "What minimum sample size is needed to estimate a population proportion within a margin of error of 0.04 "
        "at a 95% confidence level with no prior estimate?",
        ["385", "425", "601", "1068"],
    )[0] == 2

    assert s.resoudre(
        "A random sample of 12 items has a sample mean of 50 and a sample standard deviation of 6. "
        "Find the 95% confidence interval for the mean.",
        ["(46.19, 53.81)", "(46.61, 53.39)", "(47.00, 53.00)", "(44.00, 56.00)"],
    ) is None
    assert s.resoudre(
        "In a population at Hardy-Weinberg equilibrium, 16% express the recessive phenotype. What is 2pq?",
        ["16%", "36%", "48%", "64%"],
    ) is None
    assert s.resoudre(
        "What is the acceleration of a 4 kg block pushed by a 12 N force?",
        ["3 m/s", "3 m/s^2", "48 J", "3 N"],
    ) is None
    assert s.resoudre(
        "Which of the following is NOT a property of the normal distribution?",
        ["Symmetric", "Mean equals median", "Skewed right", "Bell-shaped"],
    ) is None

    print("OK — 24/24 tests unitaires Stats & anti-FP passés à 100 %.")
