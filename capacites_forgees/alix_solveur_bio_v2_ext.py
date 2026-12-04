#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# capacites_forgees/alix_solveur_bio_v2_ext.py
# Extension V2 du solveur formel exact Biologie / Génétique / Physiologie
# 0 token, stdlib pure, < 0.5 ms — zéro faux positif, abstention stricte sur ambiguïté.

from __future__ import annotations

import math
import re
from fractions import Fraction
from typing import Dict, List, Optional, Sequence, Tuple

def _split_premise_focus(q: str) -> Tuple[str, str]:
    sents = [s.strip() for s in re.split(r"(?<=[.?!])\s+", q.strip()) if s.strip()]
    if len(sents) >= 2:
        return " ".join(sents[:-1]), sents[-1]
    m = re.search(
        r"\b(what|which|how\s+many|how\s+much|find|calculate|determine|predict)\b",
        q,
        re.IGNORECASE,
    )
    if m and m.start() > 5:
        return q[:m.start()].strip(" ,;:"), q[m.start():].strip()
    return q, q


def _parse_bio_num(choice: str, as_probability: bool = False) -> Optional[float]:
    c = choice.strip().rstrip(".").replace("−", "-").replace("–", "-")
    m_in = re.match(
        r"^(?:about\s+|approximately\s+|~)?(\d+(?:\.\d+)?)\s+(?:in|out\s+of)\s+(\d[\d,]*(?:\.\d+)?)\b",
        c,
        re.I,
    )
    if m_in:
        den = float(m_in.group(2).replace(",", ""))
        return float(m_in.group(1)) / den if den > 0 else None

    m_fr = re.match(r"^([+-]?\d+)\s*/\s*(\d+)(?:\s*(?:or|=).*)?$", c)
    if m_fr:
        den = int(m_fr.group(2))
        return int(m_fr.group(1)) / den if den != 0 else None

    m_num = re.match(
        r"^(?:about\s+|approximately\s+|~)?([+-]?(?:\d[\d,]*(?:\.\d+)?|\.\d+))"
        r"(?:\s*(?:[eE]([+-]?\d+)|(?:×|x|\*)\s*10\^?\{?([+-]?\d+)\}?))?\s*(%?)\s*([A-Za-z°µμ/²³·\-]{0,20})?$",
        c,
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
    rel_tol: float = 0.015,
    abs_tol: float = 1e-3,
    as_probability: bool = False,
    allow_pct_scale: bool = False,
) -> Optional[int]:
    hits: List[int] = []
    for i, ch in enumerate(choices):
        v = _parse_bio_num(ch, as_probability=as_probability)
        if v is None:
            continue
        cands = [v]
        if allow_pct_scale and "%" not in ch and 1.0 < v <= 100.0 and 0.0 <= target <= 1.0:
            cands.append(v / 100.0)
        tol = max(abs_tol, rel_tol * abs(target))
        if min(abs(c - target) for c in cands) <= tol:
            hits.append(i)
    return hits[0] if len(hits) == 1 else None


# ============================================================================
# 1. GÉNÉTIQUE LIÉE À L'X (X-LINKED RECESSIVE / DOMINANT)
# ============================================================================

_XLINK_TRIGGER_RE = re.compile(
    r"\b(?:x[- ]?linked|sex[- ]?linked|hemophili\w*|haemophili\w*|"
    r"color[- ]?blind\w*|colour[- ]?blind\w*|duchenne)\b|X\^?\{?[A-Za-z]\}?\s*Y\b",
    re.I,
)


def _solve_x_linked(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    if not _XLINK_TRIGGER_RE.search(q):
        return None
    if re.search(r"\b(?:y[- ]?linked|holandric|autosomal|codominan|incomplete|pedigree|linked\s+genes)\b", q, re.I):
        return None

    is_dominant = bool(re.search(r"\b(?:x[- ]?linked|sex[- ]?linked)\s+dominant\b", q, re.I))
    premise, focus = _split_premise_focus(q)

    mother: Optional[Tuple[str, str]] = None
    father_x: Optional[str] = None

    m_f = re.search(r"X\^?\{?([A-Za-z])\}?\s*X\^?\{?([A-Za-z])\}?", q)
    m_m = re.search(r"X\^?\{?([A-Za-z])\}?\s*Y\b", q)
    if m_f and m_m:
        a1, a2, am = m_f.group(1), m_f.group(2), m_m.group(1)
        if a1.lower() == a2.lower() == am.lower():
            mother = ("D" if a1.isupper() else "r", "D" if a2.isupper() else "r")
            father_x = "D" if am.isupper() else "r"

    if (mother is None or father_x is None) and not is_dominant:
        pl = premise.lower()
        if mother is None:
            if re.search(
                r"\b(?:carrier|heterozygous)\s+(?:woman|mother|female)\b"
                r"|\b(?:woman|mother|female)\s+(?:who\s+is\s+)?(?:a\s+carrier|heterozygous)\b",
                pl,
            ):
                mother = ("D", "r")
            elif re.search(
                r"\b(?:affected|color[- ]?blind|hemophili\w*|homozygous\s+recessive)\s+(?:woman|mother|female)\b"
                r"|\b(?:woman|mother|female)\s+(?:with|who\s+has)\s+(?:hemophili\w*|color[- ]?blind\w*|the\s+(?:trait|disorder))\b",
                pl,
            ):
                mother = ("r", "r")
            elif re.search(
                r"\b(?:homozygous\s+(?:dominant|normal)|non[- ]?carrier)\s+(?:woman|mother|female)\b",
                pl,
            ):
                mother = ("D", "D")
        if father_x is None:
            if re.search(
                r"\b(?:affected|color[- ]?blind|hemophili\w*)\s+(?:man|father|male)\b"
                r"|\b(?:man|father|male)\s+(?:with|who\s+has)\s+(?:hemophili\w*|color[- ]?blind\w*|the\s+(?:trait|disorder))\b",
                pl,
            ):
                father_x = "r"
            elif re.search(
                r"\b(?:normal|unaffected|healthy)\s+(?:man|father|male)\b",
                pl,
            ):
                father_x = "D"

    if mother is None or father_x is None:
        return None

    offspring: List[Tuple[str, bool, bool]] = []
    for mx in mother:
        f_aff = ("D" in (mx, father_x)) if is_dominant else (mx == "r" and father_x == "r")
        f_car = (not is_dominant) and (mx != father_x)
        offspring.append(("F", f_aff, f_car))
        m_aff = (mx == "D") if is_dominant else (mx == "r")
        offspring.append(("M", m_aff, False))

    fl = focus.lower()
    cond_m = bool(re.search(
        r"\b(?:of|among)\s+(?:their|the)?\s*(?:sons?|boys?|male\s+(?:offspring|children))\b"
        r"|\bif\s+(?:they\s+have\s+a|the\s+child\s+is\s+a)\s+(?:son|boy)\b",
        fl,
    ))
    cond_f = bool(re.search(
        r"\b(?:of|among)\s+(?:their|the)?\s*(?:daughters?|girls?|female\s+(?:offspring|children))\b"
        r"|\bif\s+(?:they\s+have\s+a|the\s+child\s+is\s+a)\s+(?:daughter|girl)\b",
        fl,
    ))
    joint_m = (not cond_m) and bool(re.search(r"\b(?:son|boy|male\s+child|male\s+offspring)\b", fl))
    joint_f = (not cond_f) and bool(re.search(r"\b(?:daughter|girl|female\s+child|female\s+offspring)\b", fl))

    if (cond_m and cond_f) or (joint_m and joint_f):
        return None

    ask_carrier = bool(re.search(r"\bcarriers?\b", fl))
    ask_affected = bool(re.search(
        r"\b(?:affected|color[- ]?blind\w*|hemophili\w*|have\s+(?:the\s+)?(?:trait|disorder|disease)|express)\b",
        fl,
    ))
    ask_normal = bool(re.search(r"\b(?:normal|unaffected|healthy)\b", fl))

    if sum([ask_carrier, ask_affected, ask_normal]) != 1:
        return None

    pool = [o for o in offspring if (o[0] == "M" if cond_m else (o[0] == "F" if cond_f else True))]
    good = 0
    for sex, aff, car in pool:
        if joint_m and sex != "M":
            continue
        if joint_f and sex != "F":
            continue
        if (ask_carrier and car) or (ask_affected and aff) or (ask_normal and not aff):
            good += 1

    prob = Fraction(good, len(pool))
    idx = _match_unique_val(
        choices, float(prob), rel_tol=0.01, abs_tol=0.002, as_probability=True, allow_pct_scale=True
    )
    if idx is not None:
        return idx, f"BIO_XLINKED({prob})"
    return None


# ============================================================================
# 2. GROUPES SANGUINS ABO (CODOMINANCE & ALLÈLES MULTIPLES)
# ============================================================================

def _parse_abo_parents(premise: str) -> Optional[List[Tuple[str, str]]]:
    parents: List[Tuple[str, str]] = []
    exp_re = re.compile(
        r"\b(?:I\^?\{?([AB])\}?\s*I\^?\{?([AB])\}?|I\^?\{?([AB])\}?\s*i|ii)\b"
    )
    for m in exp_re.finditer(premise):
        tok = m.group(0)
        if tok == "ii":
            parents.append(("O", "O"))
        elif m.group(1) and m.group(2):
            parents.append((m.group(1), m.group(2)))
        elif m.group(3):
            parents.append((m.group(3), "O"))
    if len(parents) == 2:
        return parents
    if len(parents) > 2:
        return None

    parents = []
    verb_re = re.compile(
        r"\b(?:(homozygous|heterozygous)\s+(?:for\s+)?)?(?:blood\s+)?(?:type|group)\s+(AB|A|B|O)\b",
        re.I,
    )
    for m in verb_re.finditer(premise):
        mod = (m.group(1) or "").lower()
        bt = m.group(2).upper()
        if bt == "AB":
            parents.append(("A", "B"))
        elif bt == "O":
            parents.append(("O", "O"))
        elif mod == "homozygous":
            parents.append((bt, bt))
        elif mod == "heterozygous":
            parents.append((bt, "O"))
        else:
            return None

    return parents if len(parents) == 2 else None


def _abo_phenotype(a: str, b: str) -> str:
    s = {a, b}
    if s == {"O"}:
        return "O"
    if s == {"A", "B"}:
        return "AB"
    return "A" if "A" in s else "B"


def _solve_abo_blood(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    if not re.search(r"\b(?:blood\s+(?:type|group)|abo\s+blood)\b|I\^?\{?[AB]\}?", q, re.I):
        return None
    if re.search(r"\b(?:rh\s*(?:factor|positive|negative|\+|-)|transfusion|antibod|antigen|bombay|agglutin)\b", q, re.I):
        return None

    premise, focus = _split_premise_focus(q)
    parents = _parse_abo_parents(premise)
    if not parents:
        return None

    p1, p2 = parents
    dist: Dict[str, Fraction] = {"A": Fraction(0), "B": Fraction(0), "AB": Fraction(0), "O": Fraction(0)}
    for a in p1:
        for b in p2:
            dist[_abo_phenotype(a, b)] += Fraction(1, 4)

    targets = re.findall(r"\b(?:blood\s+)?(?:type|group)\s+(AB|A|B|O)\b", focus, re.I)
    targets_u = list(dict.fromkeys(t.upper() for t in targets))
    if len(targets_u) != 1:
        return None
    tgt = targets_u[0]
    prob = dist[tgt]

    idx = _match_unique_val(
        choices, float(prob), rel_tol=0.01, abs_tol=0.002, as_probability=True, allow_pct_scale=True
    )
    if idx is not None:
        return idx, f"BIO_ABO(type_{tgt}={prob})"
    return None


# ============================================================================
# 3. POTENTIEL HYDRIQUE (Ψ = Ψs + Ψp  ET  Ψs = -iCRT)
# ============================================================================

def _extract_potential_val(text: str, kind: str) -> Optional[float]:
    pat = re.compile(
        rf"\b{kind}\s+potential\b[^-\d−+]{{0,25}}([+-−]?\d+(?:\.\d+)?)\s*(?:bars?|MPa|kPa)?",
        re.I,
    )
    m = pat.search(text)
    if not m:
        return None
    return float(m.group(1).replace("−", "-"))


def _solve_water_potential(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    if not re.search(r"\b(?:water|solute|pressure|osmotic)\s+potential\b", q, re.I):
        return None

    premise, focus = _split_premise_focus(q)
    fl = focus.lower()
    open_sys = bool(re.search(r"\bopen\s+(?:beaker|container|flask|to\s+the\s+atmosphere)\b", q, re.I))

    psi_s = _extract_potential_val(premise, r"(?:solute|osmotic)")
    psi_p = _extract_potential_val(premise, r"pressure")
    psi_w = _extract_potential_val(premise, r"water")
    if psi_p is None and open_sys:
        psi_p = 0.0

    target: Optional[float] = None
    tag = ""
    if re.search(r"\bwater\s+potential\b", fl) and psi_s is not None and psi_p is not None and psi_w is None:
        target, tag = psi_s + psi_p, f"PSI_SUM({psi_s:g}+{psi_p:g})"
    elif re.search(r"\b(?:solute|osmotic)\s+potential\b", fl) and psi_w is not None and psi_p is not None and psi_s is None:
        target, tag = psi_w - psi_p, f"PSI_S({psi_w:g}-{psi_p:g})"
    elif re.search(r"\bpressure\s+potential\b", fl) and psi_w is not None and psi_s is not None and psi_p is None:
        target, tag = psi_w - psi_s, f"PSI_P({psi_w:g}-{psi_s:g})"

    if target is None:
        m_c = re.search(r"\b(\d+(?:\.\d+)?)\s*(?:M\b|mol/L|molar)\b", q)
        m_tc = re.search(r"\b(\d+(?:\.\d+)?)\s*(?:°\s*C|degrees?\s*C(?:elsius)?|C\b)", q)
        m_tk = re.search(r"\b(\d+(?:\.\d+)?)\s*K\b", q)
        if m_c and (m_tc or m_tk):
            C = float(m_c.group(1))
            T = (float(m_tc.group(1)) + 273.15) if m_tc else float(m_tk.group(1))
            i_val: Optional[float] = None
            m_i = re.search(r"\bi\s*=\s*(\d+(?:\.\d+)?)\b", q)
            if m_i:
                i_val = float(m_i.group(1))
            elif re.search(r"\b(?:sucrose|glucose|fructose|mannitol|urea)\b", q, re.I):
                i_val = 1.0
            elif re.search(r"\b(?:NaCl|sodium\s+chloride|KCl|potassium\s+chloride)\b", q, re.I):
                i_val = 2.0
            elif re.search(r"\b(?:CaCl2|MgCl2|calcium\s+chloride)\b", q, re.I):
                i_val = 3.0

            if i_val is not None:
                joined_ch = " ".join(choices)
                if "MPa" in joined_ch:
                    R = 0.00831
                elif "kPa" in joined_ch:
                    R = 8.314
                else:
                    R = 0.0831
                calc_psi_s = -i_val * C * R * T
                if re.search(r"\b(?:solute|osmotic)\s+potential\b", fl):
                    target, tag = calc_psi_s, f"VANT_HOFF_PSIS({calc_psi_s:.2f})"
                elif re.search(r"\bwater\s+potential\b", fl) and psi_p is not None:
                    target, tag = calc_psi_s + psi_p, f"VANT_HOFF_PSI({calc_psi_s + psi_p:.2f})"

    if target is None:
        return None
    idx = _match_unique_val(choices, target, rel_tol=0.02, abs_tol=0.03)
    return (idx, f"BIO_{tag}") if idx is not None else None


# ============================================================================
# 4. COEFFICIENT Q10 & CINÉTIQUE DE MICHAELIS-MENTEN
# ============================================================================

_CONC_SCALE: Dict[str, float] = {"M": 1.0, "mM": 1e-3, "uM": 1e-6, "µM": 1e-6, "μM": 1e-6, "nM": 1e-9}


def _extract_conc(pattern: str, text: str) -> Optional[float]:
    m = re.search(pattern + r"\s*(?:=|is|of)?\s*(\d+(?:\.\d+)?)\s*(M|mM|uM|µM|μM|nM)?\b", text, re.I)
    if not m:
        return None
    val = float(m.group(1))
    unit = m.group(2)
    return val * _CONC_SCALE[unit] if (unit and unit in _CONC_SCALE) else val


def _solve_q10_kinetics(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    if re.search(r"\bQ_?10\b", q):
        premise, focus = _split_premise_focus(q)
        temps_all = [float(x) for x in re.findall(r"(\d+(?:\.\d+)?)\s*(?:°\s*C|degrees?\s*C|K\b)", q)]
        if len(temps_all) == 2 and abs(temps_all[1] - temps_all[0]) > 1e-6:
            t1, t2 = temps_all[0], temps_all[1]
            if re.search(r"\bQ_?10\b", focus):
                m_rr = re.search(
                    r"\b(?:from|increases?\s+from|changes?\s+from)\s+(\d+(?:\.\d+)?)\s*(?:[A-Za-z/]+)?\s+to\s+(\d+(?:\.\d+)?)",
                    premise,
                    re.I,
                )
                if m_rr:
                    r1, r2 = float(m_rr.group(1)), float(m_rr.group(2))
                    if r1 > 0 and r2 > 0:
                        q10 = (r2 / r1) ** (10.0 / (t2 - t1))
                        idx = _match_unique_val(choices, q10, rel_tol=0.02, abs_tol=0.02)
                        if idx is not None:
                            return idx, f"BIO_Q10_VAL({q10:.2f})"
            m_q10 = re.search(r"\bQ_?10\s*(?:=|of|is)\s*(\d+(?:\.\d+)?)", premise, re.I)
            m_r1 = re.search(r"\brate\s*(?:=|of|is)\s*(\d+(?:\.\d+)?)", premise, re.I)
            if m_q10 and m_r1:
                q10_val, r1 = float(m_q10.group(1)), float(m_r1.group(1))
                if q10_val > 0 and r1 > 0:
                    r2 = r1 * (q10_val ** ((t2 - t1) / 10.0))
                    idx = _match_unique_val(choices, r2, rel_tol=0.02, abs_tol=0.05)
                    if idx is not None:
                        return idx, f"BIO_Q10_RATE({r2:g})"

    if re.search(r"\b(?:michaelis|K_?m|V_?max)\b", q, re.I) and re.search(
        r"\b(?:enzyme|substrate|velocity|reaction\s+rate|v_?0)\b", q, re.I
    ):
        if re.search(r"\b(?:inhibit|competitive|noncompetitive|uncompetitive|allosteric|lineweaver)\b", q, re.I):
            return None
        premise, focus = _split_premise_focus(q)
        m_vm = re.search(r"\bV_?max\s*(?:=|is|of)\s*(\d+(?:\.\d+)?)", q, re.I)
        km = _extract_conc(r"\bK_?m", q)
        s_conc = _extract_conc(r"(?:\[S\]|\bsubstrate\s+concentration(?:\s+\[S\])?)", q)
        if m_vm and km is not None and s_conc is not None and km > 0 and s_conc >= 0:
            vmax = float(m_vm.group(1))
            if re.search(r"\b(?:velocity|rate|v_?0)\b", focus, re.I):
                v0 = (vmax * s_conc) / (km + s_conc)
                idx = _match_unique_val(choices, v0, rel_tol=0.015, abs_tol=0.05)
                if idx is not None:
                    return idx, f"BIO_MICHAELIS_MENTEN(v0={v0:g})"

    return None


# ============================================================================
# 5. TEST DU CHI-CARRÉ (χ²) MENDÉLIEN & DEGRÉS DE LIBERTÉ
# ============================================================================

def _solve_chi_square(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    if not re.search(r"\bchi[- ]?square\b|χ²|χ\^2", q, re.I):
        return None

    premise, focus = _split_premise_focus(q)
    m_ratio = re.search(r"\b(\d+(?:\s*:\s*\d+){1,5})\b", q)
    ratio_parts = [int(x.strip()) for x in m_ratio.group(1).split(":")] if m_ratio else None

    if re.search(r"\bdegrees?\s+of\s+freedom\b", focus, re.I):
        k: Optional[int] = None
        if ratio_parts and len(ratio_parts) >= 2:
            k = len(ratio_parts)
        else:
            m_k = re.search(r"\b(\d+)\s+(?:phenotypic\s+)?(?:classes|categories|phenotypes|groups)\b", q, re.I)
            if m_k:
                k = int(m_k.group(1))
        if k is not None and k >= 2:
            idx = _match_unique_val(choices, float(k - 1), rel_tol=0.0, abs_tol=1e-6)
            if idx is not None:
                return idx, f"BIO_CHISQ_DF({k - 1})"
        return None

    if not re.search(r"\b(?:chi[- ]?square|χ²|χ\^2)\s*(?:value|statistic)?\b", focus, re.I):
        return None

    p_clean = re.sub(r"\b\d+(?:\s*:\s*\d+){1,5}\b", " ", premise)
    m_obs_seg = re.search(r"\b(?:observe[ds]?|obtained|yielded|counted|produced)\b(.+)", p_clean, re.I)
    if not m_obs_seg:
        return None
    obs_nums = [float(x.replace(",", "")) for x in re.findall(r"\b(\d[\d,]*(?:\.\d+)?)\b", m_obs_seg.group(1))]

    if ratio_parts and len(ratio_parts) >= 2:
        k = len(ratio_parts)
        if len(obs_nums) == k + 1 and abs(obs_nums[0] - sum(obs_nums[1:])) < 1e-6:
            obs_nums = obs_nums[1:]
        if len(obs_nums) == k and sum(obs_nums) > 0:
            total = sum(obs_nums)
            r_sum = sum(ratio_parts)
            exp_nums = [total * (r / r_sum) for r in ratio_parts]
            chi2 = sum(((o - e) ** 2) / e for o, e in zip(obs_nums, exp_nums) if e > 0)
            idx = _match_unique_val(choices, chi2, rel_tol=0.02, abs_tol=0.02)
            if idx is not None:
                return idx, f"BIO_CHISQ({chi2:.2f})"

    return None


SOLVERS_BIO_V2 = (
    _solve_x_linked,
    _solve_abo_blood,
    _solve_water_potential,
    _solve_q10_kinetics,
    _solve_chi_square,
)


if __name__ == "__main__":
    def _run(q: str, ch: Sequence[str]):
        for fn in SOLVERS_BIO_V2:
            r = fn(q, ch)
            if r is not None:
                return r
        return None

    assert _run(
        "In an X-linked recessive cross X^H X^h x X^H Y, what percentage of their sons will be affected?",
        ["0%", "25%", "50%", "100%"],
    )[0] == 2
    assert _run(
        "A carrier woman for hemophilia marries a normal man. What is the probability their child will be an affected son?",
        ["0%", "25%", "50%", "75%"],
    )[0] == 1
    assert _run(
        "A woman with hemophilia marries an unaffected man. What percentage of their daughters will be carriers?",
        ["0%", "25%", "50%", "100%"],
    )[0] == 3

    assert _run(
        "A man with genotype I^A i and a woman with genotype I^B i have a child. What is the probability the child has blood type O?",
        ["0%", "25%", "50%", "75%"],
    )[0] == 1
    assert _run(
        "If a parent with blood type AB and a parent with blood type O have children, what fraction will have blood type B?",
        ["0", "1/4", "1/2", "3/4"],
    )[0] == 2
    assert _run(
        "A person with blood type A and a person with blood type B have a child. What is the probability of blood type O?",
        ["0%", "25%", "50%", "75%"],
    ) is None

    assert _run(
        "A plant cell has a solute potential of -0.7 MPa and a pressure potential of 0.4 MPa. What is its water potential?",
        ["-1.1 MPa", "-0.3 MPa", "0.3 MPa", "1.1 MPa"],
    )[0] == 1
    assert _run(
        "Calculate the solute potential of a 0.2 M sucrose solution at 27 °C in an open beaker.",
        ["-4.99 bars", "-9.98 bars", "4.99 bars", "-0.45 bars"],
    )[0] == 0
    assert _run(
        "What is the water potential of a 0.1 M NaCl solution at 20 °C in an open container?",
        ["-2.44 bars", "-4.87 bars", "-9.74 bars", "4.87 bars"],
    )[0] == 1

    assert _run(
        "An enzyme reaction has a Q10 of 2 and a rate of 15 units/min at 20 °C. What is the rate at 40 °C?",
        ["30", "45", "60", "120"],
    )[0] == 2
    assert _run(
        "A metabolic rate increases from 10 to 40 when temperature rises from 15 °C to 35 °C. What is the Q10 value?",
        ["1.5", "2", "3", "4"],
    )[0] == 1
    assert _run(
        "An enzyme has Vmax = 100 µmol/min and Km = 2 mM. What is the initial reaction velocity when substrate concentration [S] = 6 mM?",
        ["25 µmol/min", "50 µmol/min", "75 µmol/min", "90 µmol/min"],
    )[0] == 2

    assert _run(
        "In a genetic cross with an expected 3:1 ratio, you observe 70 dominant and 30 recessive offspring. What is the chi-square value?",
        ["0.67", "1.33", "2.50", "3.84"],
    )[0] == 1
    assert _run(
        "In a dihybrid cross with a 9:3:3:1 phenotypic ratio, how many degrees of freedom are used in a chi-square test?",
        ["1", "2", "3", "4"],
    )[0] == 2

    assert _run("What is the electric potential of a 2 C charge at 3 m?", ["1 V", "2 V", "3 V", "6 V"]) is None
    assert _run("In Max Weber's sociology, rationalization refers to:", ["Tradition", "Calculation", "Charisma", "Anomie"]) is None

    print("OK — 16/16 tests Bio V2 & anti-FP passés à 100 %.")
