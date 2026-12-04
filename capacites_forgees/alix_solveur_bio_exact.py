#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# capacites_forgees/alix_solveur_bio_exact.py
# Solveur formel exact Étage 1 — Biologie, Génétique & Écologie quantitative
# 0 token, stdlib pure, < 0.5 ms, 100 % déterministe (abstention stricte si non prouvé)

from __future__ import annotations

import itertools
import math
import re
from collections import Counter
from fractions import Fraction
from typing import Dict, List, Optional, Sequence, Set, Tuple

# ============================================================================
# 0. TABLES UNIVERSELLES (CODE GÉNÉTIQUE STANDARD 64 CODONS)
# ============================================================================

CODON_TABLE_3: Dict[str, str] = {
    "UUU": "Phe", "UUC": "Phe", "UUA": "Leu", "UUG": "Leu",
    "CUU": "Leu", "CUC": "Leu", "CUA": "Leu", "CUG": "Leu",
    "AUU": "Ile", "AUC": "Ile", "AUA": "Ile", "AUG": "Met",
    "GUU": "Val", "GUC": "Val", "GUA": "Val", "GUG": "Val",
    "UCU": "Ser", "UCC": "Ser", "UCA": "Ser", "UCG": "Ser",
    "CCU": "Pro", "CCC": "Pro", "CCA": "Pro", "CCG": "Pro",
    "ACU": "Thr", "ACC": "Thr", "ACA": "Thr", "ACG": "Thr",
    "GCU": "Ala", "GCC": "Ala", "GCA": "Ala", "GCG": "Ala",
    "UAU": "Tyr", "UAC": "Tyr", "UAA": "STOP", "UAG": "STOP",
    "CAU": "His", "CAC": "His", "CAA": "Gln", "CAG": "Gln",
    "AAU": "Asn", "AAC": "Asn", "AAA": "Lys", "AAG": "Lys",
    "GAU": "Asp", "GAC": "Asp", "GAA": "Glu", "GAG": "Glu",
    "UGU": "Cys", "UGC": "Cys", "UGA": "STOP", "UGG": "Trp",
    "CGU": "Arg", "CGC": "Arg", "CGA": "Arg", "CGG": "Arg",
    "AGU": "Ser", "AGC": "Ser", "AGA": "Arg", "AGG": "Arg",
    "GGU": "Gly", "GGC": "Gly", "GGA": "Gly", "GGG": "Gly",
}

AA_FULL_TO_3: Dict[str, str] = {
    "phenylalanine": "Phe", "leucine": "Leu", "isoleucine": "Ile",
    "methionine": "Met", "valine": "Val", "serine": "Ser",
    "proline": "Pro", "threonine": "Thr", "alanine": "Ala",
    "tyrosine": "Tyr", "histidine": "His", "glutamine": "Gln",
    "asparagine": "Asn", "lysine": "Lys", "aspartic acid": "Asp",
    "aspartate": "Asp", "glutamic acid": "Glu", "glutamate": "Glu",
    "cysteine": "Cys", "tryptophan": "Trp", "arginine": "Arg",
    "glycine": "Gly", "stop": "STOP",
}

AA_3_TO_1: Dict[str, str] = {
    "Phe": "F", "Leu": "L", "Ile": "I", "Met": "M", "Val": "V",
    "Ser": "S", "Pro": "P", "Thr": "T", "Ala": "A", "Tyr": "Y",
    "His": "H", "Gln": "Q", "Asn": "N", "Lys": "K", "Asp": "D",
    "Glu": "E", "Cys": "C", "Trp": "W", "Arg": "R", "Gly": "G",
}

AA_1_TO_3: Dict[str, str] = {v: k for k, v in AA_3_TO_1.items()}
AA_3_LOWER: Dict[str, str] = {k.lower(): k for k in AA_3_TO_1} | {"stop": "STOP"}

DNA_COMP = str.maketrans("ATCG", "TAGC")
DNA_TO_RNA_COMP = str.maketrans("ATCG", "UAGC")

_NEG_Q_RE = re.compile(
    r"\b(?:not|except|false|incorrect|least\s+likely|cannot\s+be|impossible)\b",
    re.IGNORECASE,
)


# ============================================================================
# UTILITAIRES DE PARSING & MATCHING STRICT (UNIQUEMENT SI EXACTEMENT 1 MATCH)
# ============================================================================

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


def _parse_numeric_choice(choice: str, as_probability: bool = False) -> Optional[float]:
    c = choice.strip().rstrip(".")
    m_in = re.match(r"^(?:about\s+|approximately\s+|~)?(\d+(?:\.\d+)?)\s+(?:in|out\s+of)\s+(\d[\d,]*(?:\.\d+)?)\b", c, re.I)
    if m_in:
        num = float(m_in.group(1))
        den = float(m_in.group(2).replace(",", ""))
        return (num / den) if den > 0 else None

    m_fr = re.match(r"^([+-]?\d+)\s*/\s*(\d+)(?:\s*(?:or|=).*)?$", c)
    if m_fr:
        den = int(m_fr.group(2))
        return (int(m_fr.group(1)) / den) if den != 0 else None

    m_num = re.match(
        r"^(?:about\s+|approximately\s+|~)?([+-]?\d[\d,]*(?:\.\d+)?|\.\d+)"
        r"(?:\s*(?:[eE]([+-]?\d+)|(?:×|x|\*)\s*10\^?\{?([+-]?\d+)\}?))?\s*(%?)\s*([A-Za-z°/]{0,16})?$",
        c,
    )
    if not m_num:
        return None
    val = float(m_num.group(1).replace(",", ""))
    exp_s = m_num.group(2) or m_num.group(3)
    if exp_s:
        val *= 10.0 ** int(exp_s)
    is_pct = bool(m_num.group(4))
    if as_probability:
        if is_pct:
            return val / 100.0
        return val
    return val


def _match_unique_number(
    choices: Sequence[str],
    target: float,
    rel_tol: float = 0.015,
    abs_tol: float = 1e-4,
    as_probability: bool = False,
    allow_pct_scale: bool = False,
) -> Optional[int]:
    hits: List[Tuple[int, float]] = []
    for i, ch in enumerate(choices):
        v = _parse_numeric_choice(ch, as_probability=as_probability)
        if v is None:
            continue
        candidates = [v]
        if allow_pct_scale and "%" not in ch and 1.0 < v <= 100.0 and 0.0 <= target <= 1.0:
            candidates.append(v / 100.0)
        best_err = min(abs(cand - target) for cand in candidates)
        tol = max(abs_tol, rel_tol * abs(target))
        if best_err <= tol:
            hits.append((i, best_err))
    if len(hits) == 1:
        return hits[0][0]
    return None


# ============================================================================
# 1. RÈGLES DE CHARGAFF (ADN DOUBLE BRIN)
# ============================================================================

_BASE_PATTERNS = [
    ("A", re.compile(r"\badenine\b|\bA\s+bases?\b", re.I)),
    ("T", re.compile(r"\bthymine\b|\bT\s+bases?\b", re.I)),
    ("C", re.compile(r"\bcytosine\b|\bC\s+bases?\b", re.I)),
    ("G", re.compile(r"\bguanine\b|\bG\s+bases?\b", re.I)),
]


def _solve_chargaff(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = q.lower()
    if "dna" not in ql:
        return None
    if re.search(r"\b(?:single[- ]stranded|ssdna|rna|mrna|trna|rrna|uracil)\b", ql):
        return None

    premise, focus = _split_premise_focus(q)
    given_base: Optional[str] = None
    given_pct: Optional[float] = None

    m_pair = re.search(
        r"\b(G\s*\+\s*C|GC|C\s*\+\s*G|A\s*\+\s*T|AT|T\s*\+\s*A)\b[^%\d]{0,35}(\d+(?:\.\d+)?)\s*%"
        r"|(\d+(?:\.\d+)?)\s*%[^A-Za-z]{0,20}\b(G\s*\+\s*C|GC|C\s*\+\s*G|A\s*\+\s*T|AT|T\s*\+\s*A)\b",
        premise,
        re.I,
    )
    if m_pair:
        tag = (m_pair.group(1) or m_pair.group(4)).upper().replace(" ", "").replace("+", "")
        val = float(m_pair.group(2) or m_pair.group(3))
        if 0.0 < val < 100.0:
            given_base = "GC" if "G" in tag else "AT"
            given_pct = val
    else:
        for bcode, bname in (
            ("A", r"adenine|A"),
            ("T", r"thymine|T"),
            ("C", r"cytosine|C"),
            ("G", r"guanine|G"),
        ):
            m1 = re.search(rf"(\d+(?:\.\d+)?)\s*%\s*(?:of\s+(?:the\s+)?(?:bases|nucleotides)?\s*(?:are|is)?\s*)?(?:{bname})\b", premise, re.I)
            m2 = re.search(rf"\b(?:{bname})\b[^%\d]{{0,30}}(\d+(?:\.\d+)?)\s*%", premise, re.I)
            m = m1 or m2
            if m:
                val = float(m.group(1))
                if 0.0 < val < 50.0:
                    given_base = bcode
                    given_pct = val
                    break

    if given_base is None or given_pct is None:
        return None

    if given_base in ("A", "T"):
        pA = pT = given_pct
        pC = pG = 50.0 - given_pct
    elif given_base in ("C", "G"):
        pC = pG = given_pct
        pA = pT = 50.0 - given_pct
    elif given_base == "GC":
        pG = pC = given_pct / 2.0
        pA = pT = (100.0 - given_pct) / 2.0
    else:
        pA = pT = given_pct / 2.0
        pG = pC = (100.0 - given_pct) / 2.0

    target_val: Optional[float] = None
    target_tag = ""
    if re.search(r"\b(?:G\s*\+\s*C|GC|guanine\s+and\s+cytosine|cytosine\s+and\s+guanine)\b", focus, re.I):
        target_val, target_tag = pG + pC, "GC"
    elif re.search(r"\b(?:A\s*\+\s*T|AT|adenine\s+and\s+thymine|thymine\s+and\s+adenine)\b", focus, re.I):
        target_val, target_tag = pA + pT, "AT"
    elif re.search(r"\bpurines?\b", focus, re.I):
        target_val, target_tag = pA + pG, "purines"
    elif re.search(r"\bpyrimidines?\b", focus, re.I):
        target_val, target_tag = pC + pT, "pyrimidines"
    else:
        found = [b for b, pat in _BASE_PATTERNS if pat.search(focus)]
        if len(found) == 1:
            b = found[0]
            target_val = {"A": pA, "T": pT, "C": pC, "G": pG}[b]
            target_tag = b

    if target_val is None:
        return None

    idx = _match_unique_number(choices, target_val, rel_tol=0.01, abs_tol=0.15)
    if idx is None:
        idx = _match_unique_number(choices, target_val / 100.0, rel_tol=0.01, abs_tol=0.002, as_probability=True)
    if idx is not None:
        return idx, f"CHARGAFF({given_base}={given_pct}%->{target_tag}={target_val:.1f}%)"
    return None


# ============================================================================
# 2. MOTEUR SÉQUENCES ADN / ARN / TRADUCTION (64 CODONS + POLARITÉ 5'↔3')
# ============================================================================

_SEQ_RE = re.compile(
    r"(?:([35])['′]\s*[-]?\s*)?([ATCGU](?:[\s-]?[ATCGU]){4,})(?:\s*[-]?\s*([35])['′])?"
)


def _extract_bio_sequence(text: str) -> Optional[Tuple[str, Optional[str], Optional[str]]]:
    best: Optional[Tuple[str, Optional[str], Optional[str]]] = None
    for m in _SEQ_RE.finditer(text):
        p_left, raw, p_right = m.group(1), m.group(2), m.group(3)
        seq = re.sub(r"[\s-]", "", raw)
        if len(seq) < 5:
            continue
        if "T" in seq and "U" in seq:
            continue
        if best is None or len(seq) > len(best[0]):
            best = (seq, p_left, p_right)
    return best


def _translate_mrna_5to3(mrna: str, start_at_aug: bool = False) -> List[str]:
    s = mrna.upper().replace("T", "U")
    idx = 0
    if start_at_aug:
        pos = s.find("AUG")
        if pos == -1:
            return []
        idx = pos
    aas: List[str] = []
    while idx + 3 <= len(s):
        cod = s[idx:idx + 3]
        aa = CODON_TABLE_3.get(cod)
        if aa is None or aa == "STOP":
            break
        aas.append(aa)
        idx += 3
    return aas


def _parse_aa_choice(choice: str) -> Optional[List[str]]:
    c = choice.strip()
    c = re.sub(r"^(?:N[- ]?term(?:inus)?|NH2|H2N)\s*[-:]?\s*", "", c, flags=re.I)
    c = re.sub(r"\s*[-:]?\s*(?:C[- ]?term(?:inus)?|COOH)$", "", c, flags=re.I)
    raw_toks = [t.strip() for t in re.split(r"[\s,\-–—>→]+", c) if t.strip()]
    if len(raw_toks) >= 2:
        out: List[str] = []
        ok = True
        for t in raw_toks:
            tl = t.lower()
            if tl in AA_3_LOWER:
                out.append(AA_3_LOWER[tl])
            elif tl in AA_FULL_TO_3:
                out.append(AA_FULL_TO_3[tl])
            else:
                ok = False
                break
        if ok:
            if out and out[-1] == "STOP":
                out = out[:-1]
            return out
    compact = re.sub(r"[\s-]", "", c)
    if 2 <= len(compact) <= 20 and compact.isupper() and all(ch in AA_1_TO_3 for ch in compact):
        return [AA_1_TO_3[ch] for ch in compact]
    return None


def _solve_sequence(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    if not re.search(
        r"\b(?:dna|rna|mrna|trna|codon|anticodon|strand|transcri|translat|"
        r"complement|polypeptide|amino\s+acid|template|coding\s+strand)\b",
        q,
        re.I,
    ):
        return None
    if re.search(r"\b(?:mutat|frameshift|intron|exon|splic|delet|insert|substitut)\b", q, re.I):
        return None

    seq_info = _extract_bio_sequence(q)
    if not seq_info:
        return None
    seq, p_left, p_right = seq_info
    is_rna_in = "U" in seq or (re.search(r"\bmrna\b", q, re.I) is not None and "T" not in seq)

    in_dir: Optional[str] = None
    if p_left == "5" and p_right == "3":
        in_dir = "53"
    elif p_left == "3" and p_right == "5":
        in_dir = "35"

    ql = q.lower()

    if re.search(r"\b(?:translat|polypeptide|amino\s+acid|protein\s+sequence|peptide)\b", ql):
        mrna_53: Optional[str] = None
        if is_rna_in:
            mrna_53 = seq[::-1] if in_dir == "35" else seq
        else:
            is_coding = bool(re.search(r"\b(?:coding\s+strand|sense\s+strand|non[- ]?template)\b", ql))
            is_template = bool(re.search(r"\b(?:template\s+strand|antisense\s+strand|transcribed\s+strand)\b", ql))
            if is_coding and not is_template:
                mrna_53 = (seq[::-1] if in_dir == "35" else seq).replace("T", "U")
            elif is_template:
                if in_dir == "35":
                    mrna_53 = seq.translate(DNA_TO_RNA_COMP)
                elif in_dir == "53":
                    mrna_53 = seq[::-1].translate(DNA_TO_RNA_COMP)
                else:
                    return None
            else:
                return None

        start_aug = bool(re.search(r"\b(?:start\s+codon|open\s+reading\s+frame|orf)\b", ql))
        aas = _translate_mrna_5to3(mrna_53, start_at_aug=start_aug)
        if not aas:
            return None

        if re.search(r"\bhow\s+many\s+amino\s+acids?\b|\blength\s+of\s+(?:the\s+)?polypeptide\b", ql):
            idx = _match_unique_number(choices, float(len(aas)), rel_tol=0.0, abs_tol=1e-6)
            if idx is not None:
                return idx, f"BIO_TRANSLATE_LEN({len(aas)})"

        hits = [i for i, ch in enumerate(choices) if _parse_aa_choice(ch) == aas]
        if len(hits) == 1:
            return hits[0], f"BIO_TRANSLATE({'-'.join(aas[:4])})"
        return None

    if re.search(r"\b(?:mrna|transcri)\b", ql) and not is_rna_in:
        is_coding = bool(re.search(r"\b(?:coding\s+strand|sense\s+strand|non[- ]?template)\b", ql))
        if is_coding:
            direct_rna = seq.replace("T", "U")
            rev_rna = direct_rna[::-1]
            target_53 = direct_rna if in_dir != "35" else rev_rna
            target_35 = target_53[::-1]
        else:
            comp_direct = seq.translate(DNA_TO_RNA_COMP)
            comp_rev = comp_direct[::-1]
            if in_dir == "35":
                target_53, target_35 = comp_direct, comp_rev
            elif in_dir == "53":
                target_53, target_35 = comp_rev, comp_direct
            else:
                target_53, target_35 = comp_direct, comp_rev

        return _match_oriented_seq_choice(
            q, choices, target_53, target_35, in_dir is not None, "BIO_TRANSCRIBE"
        )

    if re.search(r"\bcomplement(?:ary)?\b", ql) and not is_rna_in and "rna" not in ql:
        comp_direct = seq.translate(DNA_COMP)
        comp_rev = comp_direct[::-1]
        if in_dir == "53":
            target_35, target_53 = comp_direct, comp_rev
        elif in_dir == "35":
            target_53, target_35 = comp_direct, comp_rev
        else:
            target_53, target_35 = comp_direct, comp_rev
        return _match_oriented_seq_choice(
            q, choices, target_53, target_35, in_dir is not None, "BIO_DNA_COMP"
        )

    return None


def _match_oriented_seq_choice(
    q: str,
    choices: Sequence[str],
    target_53: str,
    target_35: str,
    input_oriented: bool,
    tag: str,
) -> Optional[Tuple[int, str]]:
    ask_53 = bool(re.search(r"5['′]\s*(?:to|-|→)\s*3['′]", q, re.I))
    ask_35 = bool(re.search(r"3['′]\s*(?:to|-|→)\s*5['′]", q, re.I))

    hits: List[int] = []
    for i, ch in enumerate(choices):
        c_info = _extract_bio_sequence(ch)
        if not c_info:
            continue
        c_seq, pl, pr = c_info
        if pl == "5" and pr == "3":
            if c_seq == target_53:
                hits.append(i)
        elif pl == "3" and pr == "5":
            if c_seq == target_35:
                hits.append(i)
        else:
            if ask_53:
                if c_seq == target_53:
                    hits.append(i)
            elif ask_35:
                if c_seq == target_35:
                    hits.append(i)
            elif not input_oriented:
                if c_seq == target_53:
                    hits.append(i)
            else:
                if c_seq == target_53 or c_seq == target_35:
                    hits.append(i)

    if len(hits) == 1:
        return hits[0], f"{tag}({target_53[:9]})"
    return None


# ============================================================================
# 3. MOTEUR MENDÉLIEN UNIVERSEL (PUNNETT N-LOCI EN FRACTIONS EXACTES)
# ============================================================================

_MENDEL_GUARD_RE = re.compile(
    r"\b(?:linked|linkage|crossing[- ]over|recombin|epistasis|polygenic|"
    r"sex[- ]linked|x[- ]linked|y[- ]linked|hemophilia|color[- ]?blind|"
    r"pedigree|codominan|incomplete\s+dominan|lethal\s+allele|blood\s+type)\b",
    re.I,
)


def _parse_diploid_genotype(token: str) -> Optional[List[Tuple[str, str]]]:
    t = token.strip()
    if len(t) < 2 or len(t) > 10 or len(t) % 2 != 0 or not t.isalpha():
        return None
    pairs: List[Tuple[str, str]] = []
    seen_loci: Set[str] = set()
    for i in range(0, len(t), 2):
        a, b = t[i], t[i + 1]
        if a.lower() != b.lower():
            return None
        locus = a.lower()
        if locus in seen_loci:
            return None
        seen_loci.add(locus)
        pair = (a, b) if (a.isupper() or not b.isupper()) else (b, a)
        pairs.append(pair)
    return pairs


def _canonical_genotype_str(pairs: Sequence[Tuple[str, str]]) -> str:
    return "".join(a + b for a, b in pairs)


def _punnett_cross(
    p1: List[Tuple[str, str]],
    p2: List[Tuple[str, str]],
) -> Tuple[Dict[str, Fraction], Dict[str, Fraction]]:
    p2_map = {a.lower(): (a, b) for a, b in p2}
    if {a.lower() for a, _ in p1} != set(p2_map.keys()):
        return {}, {}
    p2_aligned = [p2_map[a.lower()] for a, _ in p1]

    g1_list = list(itertools.product(*p1))
    g2_list = list(itertools.product(*p2_aligned))
    w = Fraction(1, len(g1_list) * len(g2_list))

    geno_dist: Dict[str, Fraction] = {}
    pheno_dist: Dict[str, Fraction] = {}

    for gam1 in g1_list:
        for gam2 in g2_list:
            off_pairs = []
            pheno_bits = []
            for a, b in zip(gam1, gam2):
                pair = (a, b) if (a.isupper() or not b.isupper()) else (b, a)
                off_pairs.append(pair)
                pheno_bits.append("D" if (a.isupper() or b.isupper()) else "r")
            g_str = _canonical_genotype_str(off_pairs)
            p_str = "".join(pheno_bits)
            geno_dist[g_str] = geno_dist.get(g_str, Fraction(0)) + w
            pheno_dist[p_str] = pheno_dist.get(p_str, Fraction(0)) + w

    return geno_dist, pheno_dist


def _parse_ratio_choice(choice: str) -> Optional[Tuple[int, ...]]:
    m = re.match(r"^\s*(\d+(?:\s*:\s*\d+){1,5})\s*$", choice)
    if not m:
        return None
    nums = [int(x.strip()) for x in m.group(1).split(":")]
    if any(x <= 0 for x in nums):
        return None
    g = math.gcd(*nums)
    return tuple(sorted((x // g for x in nums), reverse=True))


def _dist_to_ratio_sig(dist: Dict[str, Fraction]) -> Tuple[int, ...]:
    lcm_den = 1
    for fr in dist.values():
        lcm_den = math.lcm(lcm_den, fr.denominator)
    ints = [int(fr * lcm_den) for fr in dist.values() if fr > 0]
    g = math.gcd(*ints)
    return tuple(sorted((x // g for x in ints), reverse=True))


def _solve_mendelian(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    if _MENDEL_GUARD_RE.search(q):
        return None
    if not re.search(
        r"\b(?:cross(?:ed|ing)?|genotype|phenotype|offspring|progeny|punnett|"
        r"gametes?|heterozyg|homozyg|allele|mendel|f1|f2)\b",
        q,
        re.I,
    ):
        return None

    premise, focus = _split_premise_focus(q)
    ql = q.lower()

    if re.search(r"\bhow\s+many\s+(?:different\s+|distinct\s+)?(?:types\s+of\s+)?gametes?\b", ql):
        genos = []
        for tok in re.findall(r"\b[A-Za-z]{2,10}\b", q):
            if any(c.isupper() for c in tok) and _parse_diploid_genotype(tok):
                genos.append(_parse_diploid_genotype(tok))
        if len(genos) == 1 and genos[0] is not None:
            k_het = sum(1 for a, b in genos[0] if a != b)
            n_gam = 2 ** k_het
            idx = _match_unique_number(choices, float(n_gam), rel_tol=0.0, abs_tol=1e-6)
            if idx is not None:
                return idx, f"MENDEL_GAMETES(2^{k_het}={n_gam})"

    p1_pairs: Optional[List[Tuple[str, str]]] = None
    p2_pairs: Optional[List[Tuple[str, str]]] = None

    m_x = re.search(
        r"\b([A-Za-z]{2,10})\s*(?:x|×|crossed\s+with|and)\s*([A-Za-z]{2,10})\b",
        q,
    )
    if m_x:
        c1, c2 = _parse_diploid_genotype(m_x.group(1)), _parse_diploid_genotype(m_x.group(2))
        if c1 and c2 and {a.lower() for a, _ in c1} == {a.lower() for a, _ in c2}:
            if any(ch.isupper() for ch in m_x.group(1) + m_x.group(2)):
                p1_pairs, p2_pairs = c1, c2

    if p1_pairs is None:
        if re.search(r"\btwo\s+heterozygous\b|\bboth\s+(?:parents\s+)?(?:are\s+)?heterozygous\b", ql):
            p1_pairs, p2_pairs = [("A", "a")], [("A", "a")]
        elif re.search(r"\bhomozygous\s+dominant\b", ql) and re.search(r"\bhomozygous\s+recessive\b", ql):
            p1_pairs, p2_pairs = [("A", "A")], [("a", "a")]
        elif re.search(r"\bheterozygous\b", ql) and re.search(r"\bhomozygous\s+recessive\b", ql):
            p1_pairs, p2_pairs = [("A", "a")], [("a", "a")]
        elif re.search(r"\bheterozygous\b", ql) and re.search(r"\bhomozygous\s+dominant\b", ql):
            p1_pairs, p2_pairs = [("A", "a")], [("A", "A")]

    if p1_pairs is None or p2_pairs is None:
        return None

    geno_dist, pheno_dist = _punnett_cross(p1_pairs, p2_pairs)
    if not geno_dist:
        return None
    n_loci = len(p1_pairs)

    if re.search(r"\bphenotypic\s+ratio\b", focus, re.I):
        sig = _dist_to_ratio_sig(pheno_dist)
        hits = [i for i, ch in enumerate(choices) if _parse_ratio_choice(ch) == sig]
        if len(hits) == 1:
            return hits[0], f"MENDEL_PHENO_RATIO({':'.join(map(str, sig))})"
    if re.search(r"\bgenotypic\s+ratio\b", focus, re.I):
        sig = _dist_to_ratio_sig(geno_dist)
        hits = [i for i, ch in enumerate(choices) if _parse_ratio_choice(ch) == sig]
        if len(hits) == 1:
            return hits[0], f"MENDEL_GENO_RATIO({':'.join(map(str, sig))})"

    target_prob: Optional[Fraction] = None
    target_desc = ""

    loci_set = {a.lower() for a, _ in p1_pairs}
    for tok in re.findall(r"\b[A-Za-z]{2,10}\b", focus):
        parsed = _parse_diploid_genotype(tok)
        if parsed and {a.lower() for a, _ in parsed} == loci_set:
            pmap = {a.lower(): (a, b) for a, b in parsed}
            canon = _canonical_genotype_str([pmap[a.lower()] for a, _ in p1_pairs])
            target_prob = geno_dist.get(canon, Fraction(0))
            target_desc = f"geno={canon}"
            break

    if target_prob is None:
        if n_loci == 1:
            if re.search(r"\bhomozygous\s+recessive\b", focus, re.I):
                canon = p1_pairs[0][0].lower() * 2
                target_prob, target_desc = geno_dist.get(canon, Fraction(0)), "hom_rec"
            elif re.search(r"\bhomozygous\s+dominant\b", focus, re.I):
                canon = p1_pairs[0][0].upper() * 2
                target_prob, target_desc = geno_dist.get(canon, Fraction(0)), "hom_dom"
            elif re.search(r"\bheterozygous\b|\bcarriers?\b", focus, re.I):
                canon = p1_pairs[0][0].upper() + p1_pairs[0][0].lower()
                target_prob, target_desc = geno_dist.get(canon, Fraction(0)), "het"
            elif re.search(r"\brecessive\s+(?:phenotype|trait)\b", focus, re.I):
                target_prob, target_desc = pheno_dist.get("r", Fraction(0)), "pheno_rec"
            elif re.search(r"\bdominant\s+(?:phenotype|trait)\b", focus, re.I):
                target_prob, target_desc = pheno_dist.get("D", Fraction(0)), "pheno_dom"
        else:
            if re.search(r"\bboth\s+recessive\b|\ball\s+recessive\b", focus, re.I):
                target_prob, target_desc = pheno_dist.get("r" * n_loci, Fraction(0)), "all_rec"
            elif re.search(r"\bboth\s+dominant\b|\ball\s+dominant\b", focus, re.I):
                target_prob, target_desc = pheno_dist.get("D" * n_loci, Fraction(0)), "all_dom"

    if target_prob is None:
        return None

    idx = _match_unique_number(
        choices,
        float(target_prob),
        rel_tol=0.01,
        abs_tol=0.002,
        as_probability=True,
        allow_pct_scale=True,
    )
    if idx is not None:
        return idx, f"MENDEL_PUNNETT({target_desc}={target_prob})"
    return None


# ============================================================================
# 4. SOLVEUR ALGÉBRIQUE DE HARDY-WEINBERG (p + q = 1, p² + 2pq + q² = 1)
# ============================================================================

def _extract_hw_fraction(text: str, pop_size: Optional[int]) -> Optional[float]:
    m_in = re.search(r"\b(\d+(?:\.\d+)?)\s+(?:in|out\s+of)\s+(\d[\d,]*(?:\.\d+)?)\b", text, re.I)
    if m_in:
        num, den = float(m_in.group(1)), float(m_in.group(2).replace(",", ""))
        if 0 < num < den:
            return num / den
    m_pct = re.search(r"\b(\d+(?:\.\d+)?)\s*%", text)
    if m_pct:
        v = float(m_pct.group(1))
        if 0.0 < v < 100.0:
            return v / 100.0
    m_dec = re.search(r"\b(0?\.\d+)\b", text)
    if m_dec:
        v = float(m_dec.group(1))
        if 0.0 < v < 1.0:
            return v
    if pop_size and pop_size > 1:
        for m_cnt in re.finditer(r"\b(\d[\d,]*)\b", text):
            cnt = int(m_cnt.group(1).replace(",", ""))
            if 0 < cnt < pop_size:
                return cnt / pop_size
    return None


def _solve_hardy_weinberg(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = q.lower()
    if not (
        "hardy-weinberg" in ql
        or "hardy weinberg" in ql
        or (
            "population" in ql
            and re.search(r"\b(?:allele\s+frequenc|allelic\s+frequenc|equilibrium|gene\s+pool)\b", ql)
        )
    ):
        return None
    if re.search(r"\b(?:not\s+in\s+equilibrium|selection|inbreeding|genetic\s+drift)\b", ql):
        return None

    premise, focus = _split_premise_focus(q)

    pop_size: Optional[int] = None
    m_pop = re.search(r"\bpopulation\s+of\s+(\d[\d,]*)\b", q, re.I)
    if m_pop:
        pop_size = int(m_pop.group(1).replace(",", ""))

    val = _extract_hw_fraction(premise, pop_size)
    if val is None:
        return None

    pl = premise.lower()
    p: Optional[float] = None
    q_freq: Optional[float] = None

    if re.search(r"\brecessive\s+allele\b|\bfrequency\s+of\s+(?:the\s+)?(?:allele\s+)?[a-z]\b|\bq\s*=", premise):
        q_freq = val
        p = 1.0 - q_freq
    elif re.search(r"\bdominant\s+allele\b|\bfrequency\s+of\s+(?:the\s+)?(?:allele\s+)?[A-Z]\b|\bp\s*=", premise):
        p = val
        q_freq = 1.0 - p
    elif re.search(r"\b(?:homozygous\s+recessive|recessive\s+(?:phenotype|trait|condition|disorder|disease)|affected|q\^?2)\b", pl):
        q_freq = math.sqrt(val)
        p = 1.0 - q_freq
    elif re.search(r"\b(?:homozygous\s+dominant|p\^?2)\b", pl):
        p = math.sqrt(val)
        q_freq = 1.0 - p
    elif re.search(r"\bdominant\s+(?:phenotype|trait)\b", pl):
        q_freq = math.sqrt(max(0.0, 1.0 - val))
        p = 1.0 - q_freq

    if p is None or q_freq is None or not (0.0 <= p <= 1.0 and 0.0 <= q_freq <= 1.0):
        return None

    fl = focus.lower()
    target_prob: Optional[float] = None
    tag = ""
    if re.search(r"\b(?:heterozyg|carriers?|2pq)\b", fl):
        target_prob, tag = 2.0 * p * q_freq, "2pq"
    elif re.search(r"\b(?:homozygous\s+dominant|p\^?2)\b", fl):
        target_prob, tag = p * p, "p^2"
    elif re.search(r"\b(?:homozygous\s+recessive|recessive\s+(?:phenotype|trait)|q\^?2)\b", fl):
        target_prob, tag = q_freq * q_freq, "q^2"
    elif re.search(r"\bdominant\s+(?:phenotype|trait)\b", fl):
        target_prob, tag = p * p + 2.0 * p * q_freq, "p^2+2pq"
    elif re.search(r"\brecessive\s+allele\b|\bfrequency\s+of\s+q\b", fl):
        target_prob, tag = q_freq, "q"
    elif re.search(r"\bdominant\s+allele\b|\bfrequency\s+of\s+p\b", fl):
        target_prob, tag = p, "p"

    if target_prob is None:
        return None

    ask_count = bool(re.search(r"\bhow\s+many\s+(?:individuals|people|organisms|plants|animals|flies|birds|members)\b", fl))
    if ask_count and pop_size:
        target_count = target_prob * pop_size
        idx = _match_unique_number(choices, target_count, rel_tol=0.02, abs_tol=0.6)
        if idx is not None:
            return idx, f"HW_COUNT({tag}*N={target_count:.1f})"
        return None

    idx = _match_unique_number(
        choices,
        target_prob,
        rel_tol=0.02,
        abs_tol=0.003,
        as_probability=True,
        allow_pct_scale=True,
    )
    if idx is not None:
        return idx, f"HARDY_WEINBERG({tag}={target_prob:.4f})"
    return None


# ============================================================================
# 5. PLOÏDIE (MITOSE / MÉIOSE) & CROISSANCE CLONALE (N0 * 2^k)
# ============================================================================

def _solve_cell_division(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = q.lower()

    if "chromosome" in ql and not re.search(
        r"\b(?:chromatid|tetrad|bivalent|trisomy|monosomy|nondisjunction|"
        r"triploid|tetraploid|polyploid|dna\s+content|autosome|sex\s+chromosome)\b",
        ql,
    ):
        premise, focus = _split_premise_focus(q)
        m_pairs = re.search(r"\b(\d+)\s+pairs?\s+of\s+chromosomes?\b", premise, re.I)
        m_2n = re.search(r"\b2n\s*=\s*(\d+)\b", premise, re.I)
        m_n = re.search(r"(?<!2)\bn\s*=\s*(\d+)\b", premise, re.I)
        m_chr = re.search(r"\b(\d+)\s+chromosomes?\b", premise, re.I)

        diploid: Optional[int] = None
        haploid: Optional[int] = None
        if m_2n:
            diploid = int(m_2n.group(1))
        elif m_pairs:
            diploid = 2 * int(m_pairs.group(1))
        elif m_n:
            haploid = int(m_n.group(1))
        elif m_chr:
            val = int(m_chr.group(1))
            if re.search(r"\b(?:diploid|somatic|body\s+cell|skin\s+cell|muscle\s+cell|liver\s+cell|zygote)\b", premise, re.I):
                diploid = val
            elif re.search(r"\b(?:haploid|gamete|sperm|egg|ovum|pollen)\b", premise, re.I):
                haploid = val

        if diploid is not None and diploid % 2 == 0:
            haploid = diploid // 2
        elif haploid is not None:
            diploid = 2 * haploid

        if diploid is not None and haploid is not None:
            fl = focus.lower()
            target: Optional[int] = None
            tag = ""
            if re.search(r"\b(?:gamete|sperm|egg|ovum|haploid|after\s+meiosis|meiosis)\b", fl) and "mitosis" not in fl:
                target, tag = haploid, "n"
            elif re.search(r"\b(?:diploid|somatic|body\s+cell|zygote|after\s+mitosis|mitosis|daughter\s+cell)\b", fl) and "meiosis" not in fl:
                target, tag = diploid, "2n"
            if target is not None and "pair" not in fl:
                idx = _match_unique_number(choices, float(target), rel_tol=0.0, abs_tol=1e-6)
                if idx is not None:
                    return idx, f"BIO_PLOIDY({tag}={target})"

    if re.search(r"\b(?:bacteri|cell|cells|mitotic\s+division|binary\s+fission|doubles?\s+every|divides?\s+every)\b", ql):
        if re.search(r"\b(?:meiosis|death|die|mutation|carrying\s+capacity|logistic)\b", ql):
            return None
        n0 = 1.0
        m_n0 = re.search(r"\b(?:starts?\s+with|initial(?:ly)?|begin(?:s|ning)?\s+with)\s+(\d[\d,]*)\s+(?:bacteri|cell)", ql)
        if m_n0:
            n0 = float(m_n0.group(1).replace(",", ""))
        elif not re.search(r"\b(?:a\s+single|one|1)\s+(?:bacteri|cell)\b", ql):
            m_lead = re.search(r"\b(\d[\d,]*)\s+(?:bacteri|cells)\b", ql)
            if m_lead:
                n0 = float(m_lead.group(1).replace(",", ""))

        k_div: Optional[float] = None
        m_k = re.search(r"\b(?:after|undergoes?)\s+(\d+)\s+(?:consecutive\s+)?(?:rounds?\s+of\s+)?(?:mitotic\s+divisions?|mitosis|cell\s+divisions?|generations?|doublings?)\b", ql)
        if m_k:
            k_div = float(m_k.group(1))
        else:
            m_td = re.search(r"\b(?:divides?|doubles?)\s+every\s+(\d+(?:\.\d+)?)\s*(minutes?|mins?|hours?|hrs?|days?)\b", ql)
            m_tot = re.search(r"\b(?:after|in|for|over)\s+(\d+(?:\.\d+)?)\s*(minutes?|mins?|hours?|hrs?|days?)\b", ql)
            if m_td and m_tot:
                unit_min = {"m": 1.0, "h": 60.0, "d": 1440.0}
                td = float(m_td.group(1)) * unit_min[m_td.group(2)[0]]
                tot = float(m_tot.group(1)) * unit_min[m_tot.group(2)[0]]
                if td > 0 and tot >= td:
                    k_div = tot / td

        if k_div is not None and abs(k_div - round(k_div)) < 1e-6 and 1 <= round(k_div) <= 40:
            k_int = int(round(k_div))
            ans = n0 * (2 ** k_int)
            idx = _match_unique_number(choices, ans, rel_tol=0.001, abs_tol=1e-6)
            if idx is not None:
                return idx, f"BIO_DOUBLING({int(n0)}*2^{k_int}={int(ans)})"

    return None


# ============================================================================
# 6. LOI TROPHIQUE DES 10 % (LINDEMAN — ÉCOLOGIE)
# ============================================================================

_TROPHIC_LEVELS: List[Tuple[re.Pattern, int, str]] = [
    (re.compile(r"\b(?:producers?|primary\s+producers?|autotrophs?)\b", re.I), 0, "L0_prod"),
    (re.compile(r"\b(?:primary\s+consumers?|first[- ]level\s+consumers?|herbivores?)\b", re.I), 1, "L1_prim"),
    (re.compile(r"\b(?:secondary\s+consumers?|second[- ]level\s+consumers?)\b", re.I), 2, "L2_sec"),
    (re.compile(r"\b(?:tertiary\s+consumers?|third[- ]level\s+consumers?)\b", re.I), 3, "L3_tert"),
    (re.compile(r"\b(?:quaternary\s+consumers?|fourth[- ]level\s+consumers?)\b", re.I), 4, "L4_quat"),
]


def _solve_trophic_10pct(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = q.lower()
    if not re.search(r"\b(?:energy|kcal|kilocalories?|calories?|joules?|kj)\b", ql):
        return None
    if not re.search(r"\b(?:producers?|consumers?|trophic|pyramid|food\s+chain|food\s+web|10\s*%)\b", ql):
        return None
    m_eff = re.search(r"\b(\d+(?:\.\d+)?)\s*%", ql)
    if m_eff and abs(float(m_eff.group(1)) - 10.0) > 1e-6:
        return None

    premise, focus = _split_premise_focus(q)

    m_e = re.search(
        r"\b(\d[\d,]*(?:\.\d+)?)\s*(kcal|kilocalories?|calories?|cal|kJ|kilojoules?|joules?|J)\b",
        premise,
        re.I,
    )
    if not m_e:
        return None
    e_src = float(m_e.group(1).replace(",", ""))

    src_hits = [(lvl, name) for pat, lvl, name in _TROPHIC_LEVELS if pat.search(premise)]
    dst_hits = [(lvl, name) for pat, lvl, name in _TROPHIC_LEVELS if pat.search(focus)]

    if len(src_hits) != 1 or len(dst_hits) != 1:
        return None
    l_src, n_src = src_hits[0]
    l_dst, n_dst = dst_hits[0]
    if l_src == l_dst:
        return None

    e_dst = e_src * (10.0 ** (l_src - l_dst))
    idx = _match_unique_number(choices, e_dst, rel_tol=0.005, abs_tol=1e-6)
    if idx is not None:
        return idx, f"BIO_TROPHIC_10PCT({n_src}->{n_dst}={e_dst:g})"
    return None


# ============================================================================
# POINT D'ENTRÉE UNIQUE ÉTAGE 1
# ============================================================================

class AlixSolveurBioExact:
    """Solveur formel exact Biologie / Génétique / Écologie V1+V2 (0 token, < 0.5 ms)."""

    SOLVERS = (
        _solve_chargaff,
        _solve_sequence,
        _solve_mendelian,
        _solve_hardy_weinberg,
        _solve_cell_division,
        _solve_trophic_10pct,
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
        if neg:
            return None

        for fn in self.SOLVERS:
            res = fn(question, choices)
            if res is not None:
                idx, rule = res
                return idx, 1.0, rule
        return None


def resoudre_bio_exact(
    question: str,
    choices: Sequence[str],
    is_neg: Optional[bool] = None,
) -> Optional[Tuple[int, float, str]]:
    return AlixSolveurBioExact().resoudre(question, choices, is_neg=is_neg)


try:
    from capacites_forgees.alix_solveur_bio_v2_ext import SOLVERS_BIO_V2
except ImportError:
    from alix_solveur_bio_v2_ext import SOLVERS_BIO_V2

AlixSolveurBioExact.SOLVERS = AlixSolveurBioExact.SOLVERS + SOLVERS_BIO_V2


# ============================================================================
# AUTO-TESTS UNITAIRES + PIÈGES INTER-DOMAINES (0 FAUX POSITIF)
# ============================================================================

if __name__ == "__main__":
    solver = AlixSolveurBioExact()

    r = solver.resoudre(
        "In a double-stranded DNA molecule, 22% of the bases are adenine. What percentage are cytosine?",
        ["22%", "28%", "44%", "56%"],
    )
    assert r and r[0] == 1, r

    assert solver.resoudre(
        "In a single-stranded RNA molecule, 22% of the bases are adenine. What percentage are cytosine?",
        ["22%", "28%", "44%", "56%"],
    ) is None

    r = solver.resoudre(
        "What is the mRNA sequence transcribed from the DNA template strand 3'-TACGGCAT-5'?",
        ["5'-AUGCCGUA-3'", "5'-AUGCCGAU-3'", "5'-UACCCGUA-3'", "5'-ATGCCGTA-3'"],
    )
    assert r and r[0] == 0, r

    r = solver.resoudre(
        "Translate the mRNA sequence 5'-AUGUUUUGGUGAAAA-3' into an amino acid sequence.",
        ["Met-Phe-Trp-Lys", "Met-Phe-Trp", "Met-Leu-Trp", "Val-Phe-Trp"],
    )
    assert r and r[0] == 1, r

    r = solver.resoudre(
        "What is the expected phenotypic ratio of offspring from the cross AaBb x AaBb?",
        ["3:1", "1:2:1", "9:3:3:1", "1:1:1:1"],
    )
    assert r and r[0] == 2, r

    r = solver.resoudre(
        "In a cross between AaBb and AaBb, what fraction of offspring will have genotype aabb?",
        ["1/4", "1/8", "1/16", "3/16"],
    )
    assert r and r[0] == 2, r

    r = solver.resoudre(
        "How many different types of gametes can an organism with genotype AaBbCcDD produce?",
        ["4", "8", "16", "32"],
    )
    assert r and r[0] == 1, r

    r = solver.resoudre(
        "In a population in Hardy-Weinberg equilibrium, 16% of individuals express the recessive phenotype. What percentage are heterozygous carriers?",
        ["16%", "36%", "48%", "64%"],
    )
    assert r and r[0] == 2, r

    r = solver.resoudre(
        "In a population of 500 individuals at Hardy-Weinberg equilibrium, the frequency of the recessive allele is 0.2. How many individuals are homozygous dominant?",
        ["20", "160", "320", "400"],
    )
    assert r and r[0] == 2, r

    r = solver.resoudre(
        "A human somatic cell contains 23 pairs of chromosomes. How many chromosomes are found in a sperm cell?",
        ["12", "23", "46", "92"],
    )
    assert r and r[0] == 1, r

    r = solver.resoudre(
        "A single bacterium divides every 20 minutes. How many bacteria will be present after 2 hours?",
        ["16", "32", "64", "128"],
    )
    assert r and r[0] == 2, r

    r = solver.resoudre(
        "If producers in an ecosystem contain 10,000 kcal of energy, how much energy is available to tertiary consumers?",
        ["1,000 kcal", "100 kcal", "10 kcal", "1 kcal"],
    )
    assert r and r[0] == 2, r

    assert solver.resoudre("What is the acceleration of a 4 kg block under 12 N?", ["3 m/s^2", "48 J", "3 N", "12 m/s"]) is None
    assert solver.resoudre("If all A are B and no B are C, which follows?", ["No A are C", "Some A are C", "All C are A", "None"]) is None
    assert solver.resoudre("In Emile Durkheim's sociology, anomie refers to:", ["Normlessness", "Class conflict", "Bureaucracy", "Rationalization"]) is None
    r_xl = solver.resoudre("In a sex-linked recessive cross X^H X^h x X^H Y, what fraction of sons are affected?", ["0%", "25%", "50%", "100%"])
    assert r_xl is None or r_xl[0] == 2, r_xl

    print("OK — 16/16 tests unitaires & anti-FP passés à 100 %.")
