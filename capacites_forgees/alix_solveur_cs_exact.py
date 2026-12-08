#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# capacites_forgees/alix_solveur_cs_exact.py
# Solveur formel exact Étage 1 — Informatique, Algorithmique & Réseaux
# 0 token, stdlib pure, < 0.5 ms, 100 % déterministe (abstention stricte si non prouvé)

from __future__ import annotations

import ipaddress
import math
import re
from typing import Dict, List, Optional, Sequence, Tuple

_NEG_Q_RE = re.compile(
    r"\b(?:not|except|false|incorrect|least\s+likely|cannot\s+be|impossible)\b",
    re.IGNORECASE,
)

_FOREIGN_DOMAIN_RE = re.compile(
    r"\b(?:hardy[- ]?weinberg|punnett|allele|genotype|phenotype|chromosome|"
    r"dna|rna|codon|molarity|molar\s+mass|enthalpy|titration|stoichiometr|"
    r"velocity|acceleration|kinetic\s+energy|wavelength|resistor|"
    r"standard\s+deviation|confidence\s+interval|p[- ]?value|binomial\s+distribution|"
    r"syllogism|tautology|modus\s+ponens|modus\s+tollens|contrapositive)\b",
    re.IGNORECASE,
)


def _split_premise_focus(q: str) -> Tuple[str, str]:
    sents = [s.strip() for s in re.split(r"(?<=[.?!])\s+", q.strip()) if s.strip()]
    if len(sents) >= 2:
        return " ".join(sents[:-1]), sents[-1]
    return q, q


def _match_unique_int(choices: Sequence[str], target: int) -> Optional[int]:
    hits: List[int] = []
    for i, ch in enumerate(choices):
        c = ch.strip().rstrip(".").replace("−", "-").replace("–", "-")
        if re.search(r"\b(?:0x|0b|0o)\w+|_[28]|_16\b", c, re.I):
            continue
        m = re.match(
            r"^(?:about\s+|approximately\s+)?([+-]?\d[\d,]*)\s*(?:bits?|bytes?|hosts?|addresses?|values?|states?)?$",
            c,
            re.I,
        )
        if not m:
            continue
        try:
            val = int(m.group(1).replace(",", ""))
        except ValueError:
            continue
        if val == target:
            hits.append(i)
    return hits[0] if len(hits) == 1 else None


# ============================================================================
# 1. CONVERSIONS DE BASES & COMPLÉMENT À 2
# ============================================================================

_BASE_NAMES: List[Tuple[re.Pattern, int]] = [
    (re.compile(r"\b(?:hexadecimal|hex|base[- ]?16)\b", re.I), 16),
    (re.compile(r"\b(?:binary|base[- ]?2)\b", re.I), 2),
    (re.compile(r"\b(?:octal|base[- ]?8)\b", re.I), 8),
    (re.compile(r"\b(?:decimal|base[- ]?10)\b", re.I), 10),
]

_FLOAT_GUARD_RE = re.compile(
    r"\b(?:ieee\s*754|floating[- ]?point|mantissa|significand|exponent\s+bias|single[- ]?precision|double[- ]?precision)\b",
    re.I,
)


def _parse_choice_in_base(choice: str, base: int, bit_width: Optional[int] = None) -> Optional[int]:
    c = choice.strip().rstrip(".").replace("−", "-").replace("–", "-")
    c = re.sub(r"^\(([^)]+)\)(?:_|\s*base\s*)\d+$", r"\1", c, flags=re.I)
    c = re.sub(r"_(?:2|8|10|16)$", "", c)
    c = re.sub(r"\s+", "", c)
    if base == 16:
        c = re.sub(r"^0x", "", c, flags=re.I)
        c = re.sub(r"h$", "", c, flags=re.I)
        if not re.match(r"^[+-]?[0-9A-Fa-f]+$", c):
            return None
        return int(c, 16)
    if base == 2:
        c = re.sub(r"^0b", "", c, flags=re.I)
        if not re.match(r"^[01]+$", c):
            return None
        if bit_width is not None and len(c) != bit_width:
            return None
        return int(c, 2)
    if base == 8:
        c = re.sub(r"^0o", "", c, flags=re.I)
        if not re.match(r"^[+-]?[0-7]+$", c):
            return None
        return int(c, 8)
    if base == 10:
        c = c.replace(",", "")
        if not re.match(r"^[+-]?\d+$", c):
            return None
        return int(c, 10)
    return None


def _solve_base_and_twos_comp(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    if _FLOAT_GUARD_RE.search(q):
        return None
    ql = q.lower()

    if re.search(r"\b(?:two'?s|twos|2'?s)\s+complement\b", ql):
        m_bits = re.search(r"\b(\d+)[- ]?bits?\b", ql)
        m_bin = re.search(r"\b(?:0b)?([01]{4,32})\b", q)
        if m_bin and re.search(r"\b(?:decimal|value|integer|signed|represent)\b", ql):
            bits = m_bin.group(1)
            k = int(m_bits.group(1)) if m_bits else len(bits)
            if len(bits) == k and 4 <= k <= 32:
                raw = int(bits, 2)
                val = raw - (1 << k) if bits[0] == "1" else raw
                idx = _match_unique_int(choices, val)
                if idx is not None:
                    return idx, f"CS_TWOS_TO_DEC({bits}->{val})"

        if m_bits and not m_bin:
            k = int(m_bits.group(1))
            if 4 <= k <= 32:
                cands = []
                for m_d in re.finditer(r"(?<![A-Za-z0-9_])([+-]?\d+)\b(?!\s*[- ]?bits?)", q):
                    if m_d.start() == m_bits.start(1):
                        continue
                    v = int(m_d.group(1))
                    if -(1 << (k - 1)) <= v < (1 << (k - 1)):
                        cands.append(v)
                if len(cands) == 1:
                    v = cands[0]
                    unsigned_v = v & ((1 << k) - 1)
                    hits = [
                        i for i, ch in enumerate(choices)
                        if _parse_choice_in_base(ch, 2, bit_width=k) == unsigned_v
                    ]
                    if len(hits) == 1:
                        return hits[0], f"CS_DEC_TO_TWOS({v}->{unsigned_v:0{k}b})"
        return None

    base_mentions: List[Tuple[int, int]] = []
    for pat, b in _BASE_NAMES:
        for m in pat.finditer(q):
            base_mentions.append((m.start(), b))
    base_mentions.sort(key=lambda x: x[0])

    src_val: Optional[int] = None
    src_base: Optional[int] = None
    tgt_base: Optional[int] = None

    m_pref = re.search(r"\b(0x[0-9A-Fa-f]+|0b[01]+|0o[0-7]+)\b", q)
    if m_pref:
        lit = m_pref.group(1)
        pref_map = {"0x": 16, "0b": 2, "0o": 8}
        src_base = pref_map[lit[:2].lower()]
        src_val = int(lit, src_base)
        other_bases = [b for _, b in base_mentions if b != src_base]
        if len(set(other_bases)) == 1:
            tgt_base = other_bases[0]
    elif len(base_mentions) >= 2:
        m_to = re.search(
            r"\b(hexadecimal|hex|base[- ]?16|binary|base[- ]?2|octal|base[- ]?8|decimal|base[- ]?10)\b"
            r"(.{1,35}?)\b(?:to|into|in)\s+(hexadecimal|hex|base[- ]?16|binary|base[- ]?2|octal|base[- ]?8|decimal|base[- ]?10)\b",
            q,
            re.I,
        )
        m_of = re.search(
            r"\b(hexadecimal|hex|base[- ]?16|binary|base[- ]?2|octal|base[- ]?8|decimal|base[- ]?10)\s+"
            r"(?:equivalent|representation|value|form|number)\s+of\s+(?:the\s+)?"
            r"(hexadecimal|hex|base[- ]?16|binary|base[- ]?2|octal|base[- ]?8|decimal|base[- ]?10)\s+(?:number\s+)?([0-9A-Fa-f]+)\b",
            q,
            re.I,
        )

        def _name_to_base(s: str) -> int:
            sl = s.lower()
            if "16" in sl or "hex" in sl:
                return 16
            if "2" in sl or "bin" in sl:
                return 2
            if "8" in sl or "oct" in sl:
                return 8
            return 10

        if m_of:
            tgt_base = _name_to_base(m_of.group(1))
            src_base = _name_to_base(m_of.group(2))
            raw_num = m_of.group(3)
            try:
                src_val = int(raw_num, src_base)
            except ValueError:
                src_val = None
        elif m_to:
            src_base = _name_to_base(m_to.group(1))
            tgt_base = _name_to_base(m_to.group(3))
            mid = m_to.group(2)
            toks = re.findall(r"\b([0-9A-Fa-f]{2,32}|\d+)\b", mid)
            valid_toks = []
            for t in toks:
                if t.lower() in ("number", "value", "base", "from"):
                    continue
                try:
                    valid_toks.append(int(t, src_base))
                except ValueError:
                    pass
            if len(valid_toks) == 1:
                src_val = valid_toks[0]

    if src_val is None or src_base is None or tgt_base is None or src_base == tgt_base:
        return None

    hits = [i for i, ch in enumerate(choices) if _parse_choice_in_base(ch, tgt_base) == src_val]
    if len(hits) == 1:
        return hits[0], f"CS_BASE({src_base}->{tgt_base}={src_val})"
    return None


# ============================================================================
# 2. OPÉRATIONS BIT-À-BIT & PORTES LOGIQUES
# ============================================================================

def _solve_bitwise_and_gates(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = q.lower()

    m_shift = re.search(r"\b(0x[0-9A-Fa-f]+|0b[01]+|\d+)\s*(<<|>>)\s*(\d+)\b", q)
    if m_shift:
        raw_a, op_s, sh_s = m_shift.group(1), m_shift.group(2), m_shift.group(3)
        base_a = 16 if raw_a.lower().startswith("0x") else (2 if raw_a.lower().startswith("0b") else 10)
        a_val = int(raw_a, base_a)
        sh = int(sh_s)
        if 0 <= sh <= 32:
            res = (a_val << sh) if op_s == "<<" else (a_val >> sh)
            for b_try in (10, 2, 16):
                hits = [i for i, ch in enumerate(choices) if _parse_choice_in_base(ch, b_try) == res]
                if len(hits) == 1:
                    return hits[0], f"CS_SHIFT({raw_a}{op_s}{sh}={res})"

    has_bw_ctx = bool(re.search(r"\b(?:bitwise|bit[- ]?by[- ]?bit|binary|logic\s+gate|xor|nand|nor|0b|0x)\b", ql))
    if not has_bw_ctx:
        return None

    m_binop = re.search(
        r"\b(0x[0-9A-Fa-f]+|0b[01]+|[01]{4,32})\s*(AND|OR|XOR|NAND|NOR|&|\||\^)\s*(0x[0-9A-Fa-f]+|0b[01]+|[01]{4,32})\b",
        q,
        re.I,
    )
    if not m_binop:
        return None

    t1, op_raw, t2 = m_binop.group(1), m_binop.group(2).upper(), m_binop.group(3)

    def _tok_val_width(t: str) -> Tuple[int, int]:
        if t.lower().startswith("0x"):
            return int(t, 16), (len(t) - 2) * 4
        if t.lower().startswith("0b"):
            return int(t, 2), len(t) - 2
        return int(t, 2), len(t)

    v1, w1 = _tok_val_width(t1)
    v2, w2 = _tok_val_width(t2)
    width = max(w1, w2)
    mask = (1 << width) - 1

    if op_raw in ("AND", "&"):
        res = v1 & v2
    elif op_raw in ("OR", "|"):
        res = v1 | v2
    elif op_raw in ("XOR", "^"):
        res = v1 ^ v2
    elif op_raw == "NAND":
        res = (~(v1 & v2)) & mask
    elif op_raw == "NOR":
        res = (~(v1 | v2)) & mask
    else:
        return None

    for b_try in (2, 16, 10):
        hits = [i for i, ch in enumerate(choices) if _parse_choice_in_base(ch, b_try) == res]
        if len(hits) == 1:
            return hits[0], f"CS_BITWISE({op_raw}={res:0{width}b})"
    return None


# ============================================================================
# 3. MASTER THEOREM & RÉCURRENCES ASYMPTOTIQUES
# ============================================================================

ComplexitySig = Tuple[str, float, float]


def _parse_complexity_sig(raw: str) -> Optional[ComplexitySig]:
    s = raw.strip().rstrip(".")
    s = re.sub(r"\\?(?:Theta|Omega|Big-?O|O|Θ|Ω)\s*\((.+)\)$", r"\1", s, flags=re.I)
    s = s.replace("$", "").replace("\\cdot", "*").replace("\\times", "*").replace("·", "*")
    s = s.replace("\\log", "log").replace("\\ln", "log").replace("{", "(").replace("}", ")")
    s = re.sub(r"\s+", " ", s).strip()
    sl = s.lower()

    if sl in ("1", "c", "const", "constant"):
        return ("polylog", 0.0, 0.0)
    if re.match(r"^n!$", sl):
        return ("fact", 0.0, 0.0)
    if re.match(r"^2\^?\(?n\)?$", sl):
        return ("exp2", 1.0, 0.0)

    m_nlog = re.match(r"^n\s*\^\s*\(?\s*log_?(\d+)\s*\(?(\d+)\)?\s*\)?$", sl)
    if m_nlog:
        b_v, a_v = int(m_nlog.group(1)), int(m_nlog.group(2))
        if b_v > 1 and a_v > 0:
            return ("polylog", math.log(a_v, b_v), 0.0)

    sl = re.sub(r"\b(?:log_?\d+|lg|ln)\b", "log", sl)
    sl = re.sub(r"^\d+(?:\.\d+)?\s*\*?\s*", "", sl)
    sl = sl.replace("*", " ")
    sl = re.sub(r"\s+", " ", sl).strip()

    if sl in ("sqrt(n)", "n^(1/2)", "n^0.5"):
        return ("polylog", 0.5, 0.0)

    poly_exp = 0.0
    log_exp = 0.0
    rem = sl

    m_log = re.search(
        r"\(\s*log\s*\(?n\)?\s*\)\s*\^\s*(\d+(?:\.\d+)?)"
        r"|log\s*\^\s*(\d+(?:\.\d+)?)\s*\(?n\)?"
        r"|log\s*\(?\s*n\s*\)?\s*\^\s*(\d+(?:\.\d+)?)"
        r"|log\s*\(?\s*n\s*\)?",
        rem,
    )
    if m_log:
        k_s = m_log.group(1) or m_log.group(2) or m_log.group(3)
        log_exp = float(k_s) if k_s else 1.0
        rem = (rem[:m_log.start()] + " " + rem[m_log.end():]).strip()

    if rem:
        m_n = re.match(r"^n(?:\s*\^\s*\(?\s*(\d+(?:\.\d+)?(?:/\d+)?)\s*\)?)?$", rem)
        if not m_n:
            return None
        p_s = m_n.group(1)
        if not p_s:
            poly_exp = 1.0
        elif "/" in p_s:
            num, den = p_s.split("/")
            poly_exp = float(num) / float(den)
        else:
            poly_exp = float(p_s)

    if poly_exp == 0.0 and log_exp == 0.0 and sl not in ("1", "c"):
        return None
    return ("polylog", poly_exp, log_exp)


def _sigs_equal(a: ComplexitySig, b: ComplexitySig) -> bool:
    if a[0] != b[0]:
        return False
    return abs(a[1] - b[1]) <= 0.02 and abs(a[2] - b[2]) <= 0.02


def _match_unique_complexity(choices: Sequence[str], target: ComplexitySig) -> Optional[int]:
    hits: List[int] = []
    for i, ch in enumerate(choices):
        sig = _parse_complexity_sig(ch)
        if sig is not None and _sigs_equal(sig, target):
            hits.append(i)
    return hits[0] if len(hits) == 1 else None


def _solve_master_theorem(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    if not re.search(r"\bT\s*\(\s*n\s*\)\s*=", q):
        return None

    m_dc = re.search(
        r"\bT\s*\(\s*n\s*\)\s*=\s*(\d*)\s*\*?\s*T\s*\(\s*n\s*/\s*(\d+)\s*\)\s*\+\s*([^\n.,;?]+)",
        q,
    )
    if m_dc:
        a = int(m_dc.group(1)) if m_dc.group(1) else 1
        b = int(m_dc.group(2))
        f_raw = m_dc.group(3).strip()
        f_raw = re.split(r"\b(?:where|for|with|and|if|is|has)\b", f_raw, maxsplit=1, flags=re.I)[0].strip()
        if a >= 1 and b >= 2:
            f_sig = _parse_complexity_sig(f_raw)
            if f_sig and f_sig[0] == "polylog":
                d, k = f_sig[1], f_sig[2]
                c_crit = math.log(a, b)
                eps = 1e-6
                target: ComplexitySig
                if d < c_crit - eps:
                    target = ("polylog", c_crit, 0.0)
                    case_tag = "M1"
                elif abs(d - c_crit) <= eps and k >= 0.0:
                    target = ("polylog", d, k + 1.0)
                    case_tag = "M2"
                elif d > c_crit + eps:
                    target = ("polylog", d, k)
                    case_tag = "M3"
                else:
                    return None

                idx = _match_unique_complexity(choices, target)
                if idx is not None:
                    return idx, f"CS_MASTER_{case_tag}(a={a},b={b},d={d:g},k={k:g})"

    m_sub = re.search(
        r"\bT\s*\(\s*n\s*\)\s*=\s*(\d*)\s*\*?\s*T\s*\(\s*n\s*-\s*(\d+)\s*\)\s*\+\s*([^\n.,;?]+)",
        q,
    )
    if m_sub:
        a = int(m_sub.group(1)) if m_sub.group(1) else 1
        step = int(m_sub.group(2))
        f_raw = re.split(r"\b(?:where|for|with|and|if|is|has)\b", m_sub.group(3).strip(), maxsplit=1, flags=re.I)[0].strip()
        f_sig = _parse_complexity_sig(f_raw)
        if f_sig and f_sig[0] == "polylog" and step >= 1:
            d, k = f_sig[1], f_sig[2]
            if a == 1 and k == 0.0:
                target = ("polylog", d + 1.0, 0.0)
                idx = _match_unique_complexity(choices, target)
                if idx is not None:
                    return idx, f"CS_REC_LINEAR(n^{d+1:g})"
            elif a == 2 and step == 1:
                target = ("exp2", 1.0, 0.0)
                idx = _match_unique_complexity(choices, target)
                if idx is not None:
                    return idx, "CS_REC_EXP(2^n)"

    return None


# ============================================================================
# 4. RÉSEAU IPv4 / CIDR SUBNETTING (STDLIB ipaddress)
# ============================================================================

_SUBNET_COMPLEX_GUARD = re.compile(
    r"\b(?:divide\s+into|split\s+into|borrow\w*|vlsm|how\s+many\s+subnets)\b",
    re.I,
)


def _extract_ipv4_network(q: str) -> Optional[ipaddress.IPv4Network]:
    m_cidr = re.search(r"\b(\d{1,3}(?:\.\d{1,3}){3}/\d{1,2})\b", q)
    if m_cidr:
        try:
            return ipaddress.IPv4Network(m_cidr.group(1), strict=False)
        except ValueError:
            return None

    ips = re.findall(r"\b(\d{1,3}(?:\.\d{1,3}){3})\b", q)
    if len(ips) == 2 and re.search(r"\b(?:subnet\s+mask|netmask|mask)\b", q, re.I):
        try:
            return ipaddress.IPv4Network(f"{ips[0]}/{ips[1]}", strict=False)
        except ValueError:
            return None

    m_pref = re.search(r"(?:^|\s)/(\d{1,2})\b", q)
    if m_pref and re.search(r"\b(?:cidr|subnet|network|ipv4|mask|hosts?)\b", q, re.I):
        p = int(m_pref.group(1))
        if 1 <= p <= 32:
            return ipaddress.IPv4Network(f"10.0.0.0/{p}", strict=False)
    return None


def _solve_cidr_network(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    if _SUBNET_COMPLEX_GUARD.search(q):
        return None
    ql = q.lower()
    if not re.search(r"\b(?:cidr|subnet|netmask|broadcast|ipv4|usable\s+hosts?|host\s+addresses?|network\s+address)\b|/\d{1,2}\b", ql):
        return None

    net = _extract_ipv4_network(q)
    if net is None:
        return None

    _, focus = _split_premise_focus(q)
    fl = focus.lower()

    if re.search(r"\b(?:subnet\s+mask|netmask)\b", fl) and not re.search(r"\b(?:hosts?|addresses?|broadcast|network\s+address)\b", fl):
        mask_str = str(net.netmask)
        hits = [i for i, ch in enumerate(choices) if mask_str in ch]
        if len(hits) == 1:
            return hits[0], f"CS_CIDR_MASK(/{net.prefixlen}->{mask_str})"

    if re.search(r"\bbroadcast\s+address\b", fl):
        bcast = str(net.broadcast_address)
        hits = [i for i, ch in enumerate(choices) if bcast in ch]
        if len(hits) == 1:
            return hits[0], f"CS_CIDR_BCAST({bcast})"

    if re.search(r"\bnetwork\s+(?:address|id)\b", fl):
        naddr = str(net.network_address)
        hits = [i for i, ch in enumerate(choices) if naddr in ch]
        if len(hits) == 1:
            return hits[0], f"CS_CIDR_NET({naddr})"

    if re.search(r"\bfirst\s+(?:usable\s+|valid\s+)?host\b", fl) and net.prefixlen <= 30:
        first_h = str(net.network_address + 1)
        hits = [i for i, ch in enumerate(choices) if first_h in ch]
        if len(hits) == 1:
            return hits[0], f"CS_CIDR_FIRST({first_h})"
    if re.search(r"\blast\s+(?:usable\s+|valid\s+)?host\b", fl) and net.prefixlen <= 30:
        last_h = str(net.broadcast_address - 1)
        hits = [i for i, ch in enumerate(choices) if last_h in ch]
        if len(hits) == 1:
            return hits[0], f"CS_CIDR_LAST({last_h})"

    if re.search(r"\b(?:usable|valid|assignable)\s+(?:host\s+)?(?:addresses?|hosts?|ips?)\b|\bhow\s+many\s+hosts?\b", fl):
        if net.prefixlen <= 30:
            n_hosts = net.num_addresses - 2
            idx = _match_unique_int(choices, n_hosts)
            if idx is not None:
                return idx, f"CS_CIDR_HOSTS(/{net.prefixlen}->{n_hosts})"
    elif re.search(r"\btotal\s+(?:number\s+of\s+)?(?:ip\s+)?addresses?\b", fl):
        idx = _match_unique_int(choices, net.num_addresses)
        if idx is not None:
            return idx, f"CS_CIDR_TOTAL(/{net.prefixlen}->{net.num_addresses})"

    return None


# ============================================================================
# 5. BITS, BORNES ENTIÈRES & ESPACE D'ADRESSAGE MÉMOIRE
# ============================================================================

_MEM_UNITS_BIN: Dict[str, int] = {
    "b": 1, "byte": 1, "bytes": 1,
    "kb": 1 << 10, "kib": 1 << 10, "kilobytes": 1 << 10,
    "mb": 1 << 20, "mib": 1 << 20, "megabytes": 1 << 20,
    "gb": 1 << 30, "gib": 1 << 30, "gigabytes": 1 << 30,
    "tb": 1 << 40, "tib": 1 << 40, "terabytes": 1 << 40,
}


def _parse_mem_bytes(choice: str) -> Optional[int]:
    c = choice.strip().rstrip(".")
    m = re.match(r"^(\d[\d,]*(?:\.\d+)?)\s*(bytes?|KiB|MiB|GiB|TiB|KB|MB|GB|TB|kilobytes?|megabytes?|gigabytes?|terabytes?)$", c, re.I)
    if not m:
        return None
    val = float(m.group(1).replace(",", ""))
    unit = m.group(2).lower()
    if unit not in _MEM_UNITS_BIN:
        return None
    total = val * _MEM_UNITS_BIN[unit]
    return int(round(total)) if abs(total - round(total)) < 1e-6 else None


def _solve_bits_and_memory(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = q.lower()

    if re.search(r"\b(?:minimum|least|fewest|how\s+many)\s+(?:number\s+of\s+)?bits?\b", ql) and re.search(
        r"\b(?:represent|encode|address|distinguish|unique|distinct)\b", ql
    ):
        m_n = re.search(r"\b(\d[\d,]*)\s+(?:distinct|unique|different)?\s*(?:values?|states?|symbols?|characters?|items?|colors?|instructions?|addresses?|locations?)\b", ql)
        if m_n:
            n_vals = int(m_n.group(1).replace(",", ""))
            if n_vals >= 2:
                n_bits = math.ceil(math.log2(n_vals))
                idx = _match_unique_int(choices, n_bits)
                if idx is not None:
                    return idx, f"CS_MIN_BITS(N={n_vals}->{n_bits})"

    m_kbits = re.search(r"\b(\d+)[- ]?bits?\b", ql)
    if m_kbits:
        k = int(m_kbits.group(1))
        if 1 <= k <= 64:
            if re.search(r"\b(?:address\s+bus|address\s+space|address\s+lines?|memory\s+locations?|byte[- ]?addressable)\b", ql) and re.search(
                r"\b(?:maximum|total|how\s+much|size\s+of)\s+(?:physical\s+)?(?:memory|ram|address\s+space)\b", ql
            ):
                if re.search(r"\bbyte[- ]?addressable\b|\bbytes?\b", ql) or any(_parse_mem_bytes(c) is not None for c in choices):
                    target_bytes = 1 << k
                    hits = [i for i, ch in enumerate(choices) if _parse_mem_bytes(ch) == target_bytes]
                    if len(hits) == 1:
                        return hits[0], f"CS_ADDR_SPACE(2^{k}B)"

            is_twos = bool(re.search(r"\b(?:two'?s\s+complement|signed)\b", ql)) and not re.search(r"\b(?:one'?s\s+complement|sign[- ]?magnitude)\b", ql)
            is_unsigned = bool(re.search(r"\bunsigned\b", ql))

            if is_twos and re.search(r"\b(?:minimum|smallest|most\s+negative|lowest)\b", ql):
                idx = _match_unique_int(choices, -(1 << (k - 1)))
                if idx is not None:
                    return idx, f"CS_SIGNED_MIN({k}b)"
            if is_twos and re.search(r"\b(?:maximum|largest|highest|greatest)\b", ql):
                idx = _match_unique_int(choices, (1 << (k - 1)) - 1)
                if idx is not None:
                    return idx, f"CS_SIGNED_MAX({k}b)"
            if is_unsigned and re.search(r"\b(?:maximum|largest|highest|greatest)\b", ql):
                idx = _match_unique_int(choices, (1 << k) - 1)
                if idx is not None:
                    return idx, f"CS_UNSIGNED_MAX({k}b)"
            if re.search(r"\bhow\s+many\s+(?:distinct|unique|different)\s+(?:values?|numbers?|patterns?|states?|combinations?)\b", ql):
                idx = _match_unique_int(choices, 1 << k)
                if idx is not None:
                    return idx, f"CS_BIT_STATES(2^{k})"

    return None


# ============================================================================
# 6. COMPLEXITÉ DE BOUCLES FOR IMBRIQUÉES (ANALYSE STRUCTURELLE)
# ============================================================================

_LOOP_GUARD_RE = re.compile(
    r"\b(?:break|continue|return|while|recursion|recursive|sort|heap|hash|tree)\b",
    re.I,
)


def _solve_loop_complexity(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    if _LOOP_GUARD_RE.search(q):
        return None
    if not re.search(r"\b(?:time\s+complexity|big[- ]?o|asymptotic|running\s+time)\b", q, re.I):
        return None

    c_loops = re.findall(
        r"\bfor\s*\(\s*(?:(?:int|long|size_t|let|var)\s+)?([a-z])\s*=\s*([^;]+);\s*([^;]+);\s*([^)]+)\)",
        q,
    )
    if not c_loops:
        return None

    first_pos = q.find("for")
    last_pos = q.rfind("for")
    if "}" in q[first_pos:last_pos]:
        return None

    poly = 0.0
    log_p = 0.0
    vars_seen: List[str] = []

    for var, init_s, cond_s, step_s in c_loops:
        init_c = init_s.strip()
        cond_c = cond_s.strip()
        step_c = step_s.strip()

        if re.search(rf"^{re.escape(var)}\s*(?:<=?)\s*n\b", cond_c):
            pass
        elif vars_seen and any(re.search(rf"^{re.escape(var)}\s*(?:<=?)\s*{re.escape(v)}\b", cond_c) for v in vars_seen):
            pass
        elif re.search(rf"^{re.escape(var)}\s*(?:>=?)\s*[01]\b", cond_c) and init_c == "n":
            pass
        else:
            return None

        if re.search(rf"^(?:{re.escape(var)}\+\+|\+\+{re.escape(var)}|{re.escape(var)}--|--{re.escape(var)}|{re.escape(var)}\s*[+-]=\s*\d+|{re.escape(var)}\s*=\s*{re.escape(var)}\s*[+-]\s*\d+)$", step_c):
            poly += 1.0
        elif re.search(rf"^(?:{re.escape(var)}\s*[*/]=\s*[2-9]\d*|{re.escape(var)}\s*=\s*{re.escape(var)}\s*[*/]\s*[2-9]\d*)$", step_c):
            log_p += 1.0
        else:
            return None

        vars_seen.append(var)

    target: ComplexitySig = ("polylog", poly, log_p)
    idx = _match_unique_complexity(choices, target)
    if idx is not None:
        return idx, f"CS_LOOP_O(n^{poly:g}*log^{log_p:g})"
    return None


def _safe_eval_py_expr(expr: str, env: Dict[str, object]) -> Optional[object]:
    """Évalue une expression Python pure (AST whitelist strict, zéro effet de bord)."""
    import ast
    allowed_nodes = (
        ast.Expression, ast.Constant, ast.Name, ast.Load, ast.Tuple, ast.List, ast.Dict, ast.Set,
        ast.UnaryOp, ast.BinOp, ast.BoolOp, ast.Compare, ast.Subscript, ast.Slice, ast.Call,
        ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.Mod, ast.Pow,
        ast.LShift, ast.RShift, ast.BitOr, ast.BitXor, ast.BitAnd, ast.Invert,
        ast.UAdd, ast.USub, ast.Not, ast.And, ast.Or,
        ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.In, ast.NotIn,
    )
    safe_funcs = {
        "len": len, "int": int, "float": float, "str": str, "bool": bool,
        "abs": abs, "min": min, "max": max, "sum": sum, "round": round,
        "sorted": sorted, "list": list, "tuple": tuple, "set": set,
        "ord": ord, "chr": chr, "bin": bin, "hex": hex, "oct": oct, "range": range,
    }
    try:
        tree = ast.parse(expr.strip(), mode="eval")
    except SyntaxError:
        return None
    for node in ast.walk(tree):
        if not isinstance(node, allowed_nodes):
            return None
        if isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name) or node.func.id not in safe_funcs:
                return None
    local_env = dict(safe_funcs)
    local_env.update(env)
    try:
        return eval(compile(tree, "<cs_exact>", "eval"), {"__builtins__": {}}, local_env)
    except Exception:
        return None


def _solve_python_snippet(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    """Résout les questions Python 3 directes : 'Let x = 1. What is x << 3', 'output of print X if Y = ...'."""
    ql = q.lower()
    if "python" not in ql and not re.search(r"\b(?:<<|>>|\*\*|//|print\s+)", q):
        return None

    env: Dict[str, object] = {}
    # 1. Extraire les affectations simples (ex: "Let x = 1", "if tuple = ( 'abcd', 786 )")
    for m in re.finditer(
        r"(?:let\s+|if\s+|given\s+|where\s+)?([a-zA-Z_]\w*)\s*=\s*(\([^)]+\)|\[[^\]]+\]|\{[^}]+\}|'[^']*'|\"[^\"]*\"|-?\d+(?:\.\d+)?)",
        q,
        re.I,
    ):
        var = m.group(1)
        if var.lower() in ("what", "which", "output", "result", "value", "print"):
            continue
        val = _safe_eval_py_expr(m.group(2), env)
        if val is not None:
            env[var] = val

    # 2. Extraire l'expression cible
    expr = None
    m_out = re.search(r"output\s+of\s+(?:print\s*\(?\s*)?(.+?)(?:\s*\)\s*)?(?:\s+if\s+|\?|$)", q, re.I)
    if m_out:
        expr = m_out.group(1).strip(" ?.")
    else:
        m_what = re.search(r"what\s+is\s+(?:the\s+(?:value|result|output)\s+of\s+)?(.+?)(?:\s+in\s+python\s*\d*|\?|$)", q, re.I)
        if m_what:
            expr = m_what.group(1).strip(" ?.")

    if not expr or len(expr) > 80:
        return None
    res = _safe_eval_py_expr(expr, env)
    if res is None:
        return None

    # 3. Matcher de façon unique dans les choix
    res_s = str(res).strip()
    res_r = repr(res).strip()
    hits = []
    for i, ch in enumerate(choices):
        c = ch.strip().rstrip(".")
        if c == res_s or c == res_r or c.strip("'\"") == res_s:
            hits.append(i)
        elif isinstance(res, int) and not isinstance(res, bool):
            try:
                if int(c.replace(",", "")) == res:
                    hits.append(i)
            except ValueError:
                pass
    if len(hits) == 1:
        return hits[0], f"python_ast_eval({expr} -> {res_s})"
    return None


def _solve_max_ndigit_base(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    """Résout 'largest base-10 integer represented with N-digit base-B / hexadecimal / binary'."""
    ql = q.lower()
    if not re.search(r"\b(largest|maximum|max|greatest)\b", ql):
        return None
    wmap = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "ten": 10, "sixteen": 16}
    m_dig = re.search(r"\b(\d+|one|two|three|four|five|six|seven|eight|ten|sixteen)[- ]?(?:digit|character|place|bit)s?\b", ql)
    if not m_dig:
        return None
    tok = m_dig.group(1)
    n = int(tok) if tok.isdigit() else wmap.get(tok, 0)
    if not (1 <= n <= 32):
        return None
    base = None
    if re.search(r"\b(?:hexadecimal|hex|base[- ]?16)\b", ql):
        base = 16
    elif re.search(r"\b(?:octal|base[- ]?8)\b", ql):
        base = 8
    elif re.search(r"\b(?:binary|base[- ]?2|bit)\b", ql) and "signed" not in ql and "complement" not in ql:
        base = 2
    if base is None:
        return None
    target = (base ** n) - 1
    idx = _match_unique_int(choices, target)
    if idx is not None:
        return idx, f"max_ndigit_base({base}^{n}-1 = {target})"
    return None


class AlixSolveurCSExact:
    """Solveur formel exact Informatique & Algorithmique (0 token, < 0.5 ms)."""

    SOLVERS = (
        _solve_python_snippet,
        _solve_max_ndigit_base,
        _solve_cidr_network,
        _solve_master_theorem,
        _solve_loop_complexity,
        _solve_base_and_twos_comp,
        _solve_bitwise_and_gates,
        _solve_bits_and_memory,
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


def resoudre_cs_exact(
    question: str,
    choices: Sequence[str],
    is_neg: Optional[bool] = None,
) -> Optional[Tuple[int, float, str]]:
    return AlixSolveurCSExact().resoudre(question, choices, is_neg=is_neg)


try:
    from capacites_forgees.alix_solveur_cs_v2_ext import SOLVERS_CS_V2
except ImportError:
    from alix_solveur_cs_v2_ext import SOLVERS_CS_V2

AlixSolveurCSExact.SOLVERS = AlixSolveurCSExact.SOLVERS + SOLVERS_CS_V2


if __name__ == "__main__":
    s = AlixSolveurCSExact()

    assert s.resoudre("Convert the binary number 101101 to decimal.", ["43", "45", "47", "53"])[0] == 1
    assert s.resoudre("What is the decimal value of 0x2F?", ["31", "45", "47", "63"])[0] == 2
    assert s.resoudre("What is the binary equivalent of the decimal number 45?", ["101011", "101101", "110101", "100111"])[0] == 1
    assert s.resoudre("Convert decimal 255 to hexadecimal.", ["FE", "FF", "100", "EE"])[0] == 1
    assert s.resoudre("What is the 8-bit two's complement representation of -25?", ["11100110", "11100111", "10011001", "11101001"])[0] == 1
    assert s.resoudre("What signed decimal integer does the 8-bit two's complement binary 11110110 represent?", ["-10", "-9", "-11", "246"])[0] == 0

    assert s.resoudre("Compute the bitwise operation 10101100 XOR 11001010.", ["01100110", "10001000", "11101110", "01101110"])[0] == 0
    assert s.resoudre("What is the result of 5 << 3?", ["15", "20", "40", "64"])[0] == 2

    assert s.resoudre("Solve the recurrence T(n) = 2T(n/2) + n.", ["O(n)", "O(n log n)", "O(n^2)", "O(log n)"])[0] == 1
    assert s.resoudre("What is the tight asymptotic bound for T(n) = 4T(n/2) + n?", ["Theta(n)", "Theta(n log n)", "Theta(n^2)", "Theta(n^2 log n)"])[0] == 2
    assert s.resoudre("Solve the recurrence T(n) = 2T(n/2) + n^2.", ["O(n)", "O(n log n)", "O(n^2)", "O(n^2 log n)"])[0] == 2
    assert s.resoudre("Solve T(n) = 2T(n/2) + n log n.", ["O(n log n)", "O(n log^2 n)", "O(n^2)", "O(n^2 log n)"])[0] == 1
    assert s.resoudre("What is the time complexity of T(n) = T(n/2) + 1?", ["O(1)", "O(log n)", "O(n)", "O(n log n)"])[0] == 1
    assert s.resoudre("Solve the recurrence T(n) = 2T(n - 1) + 1.", ["O(n)", "O(n^2)", "O(2^n)", "O(n!)"])[0] == 2

    assert s.resoudre("How many usable host addresses are available in the network 192.168.10.0/26?", ["30", "62", "64", "126"])[0] == 1
    assert s.resoudre("What is the broadcast address of the subnet containing 192.168.10.70/26?", ["192.168.10.63", "192.168.10.126", "192.168.10.127", "192.168.10.255"])[0] == 2
    assert s.resoudre("What is the dotted-decimal subnet mask for a /22 CIDR block?", ["255.255.248.0", "255.255.252.0", "255.255.254.0", "255.255.255.0"])[0] == 1

    assert s.resoudre("What is the minimum number of bits required to represent 1,000 distinct values?", ["8", "9", "10", "11"])[0] == 2
    assert s.resoudre("What is the minimum value of an 8-bit signed two's complement integer?", ["-256", "-128", "-127", "0"])[0] == 1
    assert s.resoudre("A byte-addressable CPU has a 20-bit address bus. What is the maximum physical memory size?", ["512 KB", "1 MB", "2 MB", "4 MB"])[0] == 1

    assert s.resoudre("What is the time complexity of: for (int i = 0; i < n; i++) { for (int j = 1; j < n; j *= 2) { sum++; } }", ["O(n)", "O(n log n)", "O(n^2)", "O(log n)"])[0] == 1

    assert s.resoudre("If P -> Q and Q -> R is a tautology, which follows?", ["P -> R", "R -> P", "Not P", "Q"]) is None
    assert s.resoudre("What is the acceleration of a 4 kg block under 12 N?", ["3 m/s^2", "48 J", "3 N", "12 m/s"]) is None
    assert s.resoudre("In a binomial distribution with n=20 and p=0.3, what is the variance?", ["2.05", "3.00", "4.20", "6.00"]) is None
    assert s.resoudre("Which of the following is NOT a valid binary number?", ["1010", "1101", "1021", "0001"]) is None

    print("OK — 25/25 tests unitaires CS & anti-FP passés à 100 %.")
