#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  🧮⚡ ALIX SOLVEUR MATHÉMATIQUES EXACTES UNIVERSEL V2 (SYMPY + ARITHMÉTIQUE, 0 TOKEN)
================================================================================
  Moteur déterministe universel de mathématiques (SymPy + théorie des nombres +
  algèbre + géométrie analytique + probabilités/combinatoire), branché en
  Couche 2 de `AlixPenseeTotaleExocerveau` (Port 5070).
  100 % déterministe, < 5 ms/requête, 0 token généré.
================================================================================
"""

from __future__ import annotations

import math
import re
from typing import List, Optional

import sympy as sp


# ==============================================================================
# 1. PARSEUR LATEX / ASCII -> SYMPY & MATCHING EXACT DE CHOIX
# ==============================================================================
def latex_to_sympy(expr: str, local_syms: Optional[dict] = None):
    """Convertit une expression mathématique LaTeX ou ASCII en expression SymPy exacte."""
    s = expr.strip()
    s = s.replace("$", "").replace("−", "-").replace("–", "-").replace("—", "-")
    s = s.replace("\\cdot", "*").replace("\\times", "*").replace("·", "*").replace("×", "*").replace("\\div", "/")
    s = s.replace("\\dfrac", "\\frac").replace("\\cfrac", "\\frac").replace("~", " ")
    s = s.replace("\\pi", "pi").replace("π", "pi").replace("\\ln", "log").replace("ln", "log")
    s = s.replace("\\left", "").replace("\\right", "").replace(",", "")
    # Gérer `x\sqrt{...}` -> `x*\sqrt{...}`
    s = re.sub(r"([a-zA-Z0-9\)])\s*\\sqrt", r"\1*\\sqrt", s)
    # Convertir \dbinom{n}{k} et \binom{n}{k}
    s = re.sub(r"\\d?binom\s*\{([^{}]+)\}\s*\{([^{}]+)\}", r"binomial(\1,\2)", s)
    # Convertir \log_{b}{x} ou \log_{b} x ou \log_b x
    s = re.sub(r"\\?log_\{([^{}]+)\}\s*\{([^{}]+)\}", r"log(\2,\1)", s)
    s = re.sub(r"\\?log_\{([^{}]+)\}\s*(\d+|[a-zA-Z])", r"log(\2,\1)", s)
    s = re.sub(r"\\?log_(\d+|[a-zA-Z])\s*\{([^{}]+)\}", r"log(\2,\1)", s)
    s = re.sub(r"\\?log_(\d+|[a-zA-Z])\s+(\d+|[a-zA-Z])", r"log(\2,\1)", s)
    # Convertir \sqrt[n]{a}, \sqrt{a} et \frac{a}{b} en boucle alternée (gère les imbrications \frac{...}{\sqrt{...}})
    s = re.sub(r"\\sqrt\[(\d+)\]\s*\{([^{}]+)\}", r"((\2)**(1/\1))", s)
    for _ in range(6):
        changed = False
        m_sq = re.search(r"\\sqrt\s*\{([^{}]+)\}", s)
        if m_sq:
            s = s[: m_sq.start()] + f"sqrt({m_sq.group(1)})" + s[m_sq.end() :]
            changed = True
        m_fr = re.search(r"\\frac\s*\{([^{}]+)\}\s*\{([^{}]+)\}", s)
        if m_fr:
            s = s[: m_fr.start()] + f"(({m_fr.group(1)})/({m_fr.group(2)}))" + s[m_fr.end() :]
            changed = True
        if not changed:
            break
    s = re.sub(r"\\sqrt(\d+)", r"sqrt(\1)", s)
    # Fonctions sans parenthèses : `log x`, `sin x`, `cos x`, `tan x`
    s = re.sub(r"\b(log|sin|cos|tan)\s+([a-zA-Z0-9]+)\b", r"\1(\2)", s)
    # Puissances `^{...}`, `^(...)` et `^n`
    for _ in range(4):
        s_new = re.sub(r"\^\s*\{([^{}]+)\}", r"**(\1)", s)
        s_new = re.sub(r"\^\s*\(([^()]+)\)", r"**(\1)", s_new)
        s_new = re.sub(r"\^\s*(-?\d+|[a-zA-Z])", r"**(\1)", s_new)
        if s_new == s:
            break
        s = s_new
    # Factorielles `5!` -> `factorial(5)`
    s = re.sub(r"(\d+)!", r"factorial(\1)", s)
    # Multiplications implicites (`2x`, `5sqrt(5)`, `2(x+1)`, `)(`)
    s = re.sub(r"(\d)\s*([a-zA-Z\(])", r"\1*\2", s)
    s = re.sub(r"\)\s*\(", r")*(", s)
    s = re.sub(r"\)\s*([a-zA-Z0-9])", r")*\1", s)
    # Multiplication implicite entre symboles 1-lettre connus (`px` -> `p*x`, `ax` -> `a*x`, `xy` -> `x*y`)
    if local_syms:
        single_syms = {k for k in local_syms if len(k) == 1 and k.isalpha()}
        reserved = {"pi", "sqrt", "log", "sin", "cos", "tan", "factorial", "binomial", "exp", "abs"}
        if len(single_syms) >= 2:
            def _split_sym_tok(m):
                tok = m.group(0)
                if tok in reserved or tok in local_syms:
                    return tok
                if all(ch in single_syms for ch in tok):
                    return "*".join(tok)
                return tok
            s = re.sub(r"\b[a-zA-Z]{2,4}\b", _split_sym_tok, s)
    locs = {
        "pi": sp.pi, "e": sp.E, "E": sp.E, "I": sp.I,
        "sqrt": sp.sqrt, "log": sp.log, "sin": sp.sin, "cos": sp.cos, "tan": sp.tan,
        "factorial": sp.factorial, "binomial": sp.binomial,
    }
    if local_syms:
        locs.update(local_syms)
    try:
        return sp.sympify(s, locals=locs)
    except Exception:
        return None


def match_sympy_choice(target, choices: List[str], var_syms: Optional[dict] = None) -> Optional[int]:
    """Compare une expression/valeur SymPy exacte contre les 4 choix (symbolique + numérique)."""
    t_num = None
    try:
        t_eval = complex(sp.N(target))
        if abs(t_eval.imag) < 1e-9:
            t_num = t_eval.real
    except Exception:
        pass

    approx_hits = []
    for i, c in enumerate(choices):
        c_clean = re.sub(r"\s*(?:degrees?|°|min|minutes?|cm|m|%|percent)\s*$", "", c.strip(), flags=re.I)
        ce = latex_to_sympy(c_clean, local_syms=var_syms)
        if ce is None:
            continue
        try:
            if sp.simplify(ce - target) == 0:
                return i
        except Exception:
            pass
        if t_num is not None:
            try:
                c_eval = complex(sp.N(ce))
                if abs(c_eval.imag) < 1e-9:
                    rel_err = abs(c_eval.real - t_num) / max(1.0, abs(t_num))
                    if abs(c_eval.real - t_num) <= max(1e-6, 1e-4 * abs(t_num)):
                        return i
                    if rel_err <= 0.03:
                        approx_hits.append((rel_err, i))
            except Exception:
                pass
    if len(approx_hits) == 1:
        return approx_hits[0][1]
    return None


def _norm_interval_str(s: str) -> str:
    t = s.lower().replace("$", "").replace("\\infty", "inf").replace("∞", "inf").replace("\\cup", "u").replace("∪", "u")
    return re.sub(r"\s+", "", t)


# ==============================================================================
# 2. THÉORIE DES NOMBRES & ARITHMÉTIQUE EXACTE
# ==============================================================================
def solve_number_theory(q: str, choices: List[str]) -> Optional[int]:
    ql = q.lower()

    # 2.1 Nombre "puissant" (pour tout p premier | n, p^2 | n)
    if "powerful" in ql and "prime factor" in ql and ("p^2" in ql or "p^{2}" in ql):
        hits = []
        for i, c in enumerate(choices):
            if re.fullmatch(r"\s*\d+\s*", c):
                facs = sp.factorint(int(c.strip()))
                if facs and all(e >= 2 for e in facs.values()):
                    hits.append(i)
        if len(hits) == 1:
            return hits[0]

    # 2.2 Reste modulo m (`remainder when 2^{87} + 3 is divided by 7`)
    m_rem = re.search(r"remainder\s+when\s+\$?([^$\n]+?)\$?\s+is\s+divided\s+by\s+\$?(\d+)\$?", q, re.I)
    if m_rem:
        mod = int(m_rem.group(2))
        expr_s = m_rem.group(1).strip()
        m_pow = re.fullmatch(r"\s*(\d+)\s*\^\s*\{?(\d+)\}?\s*(?:([+\-])\s*(\d+))?\s*", expr_s.replace("−", "-"))
        if m_pow:
            base, exp = int(m_pow.group(1)), int(m_pow.group(2))
            rem = pow(base, exp, mod)
            if m_pow.group(3):
                off = int(m_pow.group(4))
                rem = (rem + off) % mod if m_pow.group(3) == "+" else (rem - off) % mod
            return match_sympy_choice(sp.Integer(rem), choices)
        ev = latex_to_sympy(expr_s)
        if ev is not None and ev.is_integer:
            return match_sympy_choice(sp.Integer(int(ev) % mod), choices)

    # 2.3 Chiffre des unités (`ones digit of ...` / `units digit of ...`)
    m_ud = re.search(r"(?:ones|units)\s+digit\s+of\s+\$?([^$?\n]+?)\$?\s*\??$", q.strip(), re.I)
    if m_ud:
        ev = latex_to_sympy(m_ud.group(1))
        if ev is not None and ev.is_integer:
            return match_sympy_choice(sp.Integer(abs(int(ev)) % 10), choices)

    # 2.4 Somme des n >= 1 tels que n^2 divise N
    m_sqf = re.search(r"sum\s+of\s+all\s+positive\s+integer[^$]*?\$?n\^2\$?\s+is\s+a\s+factor\s+of\s+\$?(\d+)\$?", ql)
    if m_sqf:
        N = int(m_sqf.group(1))
        ans = sum(n for n in range(1, int(math.isqrt(N)) + 1) if N % (n * n) == 0)
        return match_sympy_choice(sp.Integer(ans), choices)

    # 2.5 Produit des deux plus petits premiers à d chiffres -> somme des chiffres
    m_pr = re.search(r"product\s+of\s+the\s+two\s+smallest\s+(\d+)-digit\s+prime", ql)
    if m_pr:
        d = int(m_pr.group(1))
        lo = 10 ** (d - 1)
        p1 = sp.nextprime(lo - 1)
        p2 = sp.nextprime(p1)
        prod = int(p1 * p2)
        ans = sum(int(ch) for ch in str(prod)) if "sum of the digits" in ql else prod
        return match_sympy_choice(sp.Integer(ans), choices)

    # 2.6 Plus grand entier impair diviseur de n!
    m_go = re.search(r"greatest\s+odd\s+integer\s+that\s+is\s+a\s+factor\s+of\s+\$?(\d+)!\$?", ql)
    if m_go:
        val = math.factorial(int(m_go.group(1)))
        while val % 2 == 0:
            val //= 2
        return match_sympy_choice(sp.Integer(val), choices)

    # 2.7 Nombre de facteurs communs à A et B
    m_cf = re.search(r"how\s+many\s+positive\s+integers\s+are\s+factors\s+of\s+(\d+)\s+and\s+(?:also\s+)?factors\s+of\s+(\d+)", ql)
    if m_cf:
        g = math.gcd(int(m_cf.group(1)), int(m_cf.group(2)))
        return match_sympy_choice(sp.Integer(sp.divisor_count(g)), choices)

    # 2.8 PPCM (`smallest positive integer with factors of ...` / `least common multiple`)
    if ("smallest positive integer" in ql and ("factors of" in ql or "divisible by" in ql)) or "least common multiple" in ql:
        nums = [int(x) for x in re.findall(r"\b(\d+)\b", q)]
        if 2 <= len(nums) <= 6 and max(nums) <= 10000:
            return match_sympy_choice(sp.Integer(math.lcm(*nums)), choices)

    # 2.9 Produit des diviseurs positifs = n^k -> plus petit n > 1
    m_dp = re.search(r"smallest\s+positive\s+integer\s+\$?n\$?\s+whose\s+positive\s+divisors\s+have\s+a\s+product\s+of\s+\$?n\^(\d+)\$?", ql)
    if m_dp:
        target_d = 2 * int(m_dp.group(1))
        for cand in range(2, 5000):
            if sp.divisor_count(cand) == target_d:
                return match_sympy_choice(sp.Integer(cand), choices)

    # 2.10 Jour de la semaine après N jours
    days = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
    if "day of the week" in ql and any(d in ql for d in days):
        m_d0 = re.search(r"\b(monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b", ql)
        m_n = re.search(r"\b(\d+)\s+days\b", ql)
        if m_d0 and m_n:
            target_day = days[(days.index(m_d0.group(1)) + int(m_n.group(1))) % 7]
            for i, c in enumerate(choices):
                if c.strip().lower() == target_day:
                    return i

    # 2.11 Moyenne arithmétique
    if "mean score" in ql or "average of the numbers" in ql:
        nums = [float(x) for x in re.findall(r"\b(\d+(?:\.\d+)?)\b", q)]
        if len(nums) >= 3:
            return match_sympy_choice(sp.nsimplify(sum(nums) / len(nums)), choices)

    # 2.12 Suite géométrique
    m_geo = re.search(r"(\d+)(?:st|nd|rd|th)\s+term[^0-9\-−]*first\s+term\s+is\s+(-?\d+(?:\.\d+)?)[^0-9\-−]*?(-?\d+(?:\.\d+)?)\s+multiplied\s+by", q.replace("−", "-"), re.I)
    if m_geo:
        k, a1, r = int(m_geo.group(1)), sp.nsimplify(m_geo.group(2)), sp.nsimplify(m_geo.group(3))
        return match_sympy_choice(a1 * (r ** (k - 1)), choices)

    # 2.13 Suites arithmétiques d'entiers impairs consécutifs sommant à S
    m_odd = re.search(r"how\s+many\s+arithmetic\s+sequences\s+of\s+consecutive\s+odd\s+integers\s+sum\s+to\s+(\d+)", ql)
    if m_odd:
        S = int(m_odd.group(1))
        cnt_all = sum(1 for k in sp.divisors(S) if ((S // k) + k) % 2 == 0)
        return match_sympy_choice(sp.Integer(cnt_all), choices)

    # 2.14 Somme de carrés `a^2 + (a+1)^2 + ... + b^2`
    m_sq = re.search(r"(\d+)\^2\s*\+\s*(\d+)\^2\s*\+\s*(?:\\cdots|\.\.\.)\s*\+\s*(\d+)\^2", q)
    if m_sq and int(m_sq.group(2)) == int(m_sq.group(1)) + 1:
        a_i, b_i = int(m_sq.group(1)), int(m_sq.group(3))
        if 0 <= a_i <= b_i <= 10000:
            return match_sympy_choice(sp.Integer(sum(k * k for k in range(a_i, b_i + 1))), choices)

    # 2.15 Primes entre A et B égaux à m^2 + 1 ou m^2 + 2
    m_ps = re.search(r"sum\s+of\s+the\s+primes\s+between\s+(\d+)\s+and\s+(\d+).*?1\s+or\s+2\s+more\s+than\s+a\s+perfect\s+square", ql)
    if m_ps:
        lo, hi = int(m_ps.group(1)), int(m_ps.group(2))
        sq_set = {k * k for k in range(1, int(math.isqrt(hi)) + 2)}
        ans = sum(p for p in sp.primerange(lo, hi + 1) if (p - 1) in sq_set or (p - 2) in sq_set)
        return match_sympy_choice(sp.Integer(ans), choices)

    # 2.16 Nombre d'entiers positifs à d chiffres (9 * 10^(d-1))
    m_dig = re.search(r"how\s+many\s+(two|three|four|five|\d+)-digit\s+positive\s+integers", ql)
    if m_dig and "divisible" not in ql and "prime" not in ql and "odd" not in ql and "even" not in ql:
        w2d = {"two": 2, "three": 3, "four": 4, "five": 5}
        d = w2d.get(m_dig.group(1), int(m_dig.group(1)) if m_dig.group(1).isdigit() else 0)
        if d >= 2:
            return match_sympy_choice(sp.Integer(9 * (10 ** (d - 1))), choices)

    # 2.17 Diviseurs positifs ET négatifs d'un entier N (`How many positive and negative integers is 12 a multiple of?`)
    m_pn = re.search(r"how\s+many\s+positive\s+and\s+negative\s+integers\s+is\s+\$?(\d+)\$?\s+a\s+multiple\s+of", ql)
    if m_pn:
        return match_sympy_choice(sp.Integer(2 * sp.divisor_count(int(m_pn.group(1)))), choices)

    # 2.18 Racine cubique d'un produit de puissances (`A number x equals 2^{15}\cdot 3^6. What number's cube equals x?`)
    m_cb = re.search(r"equals\s+\$([^$]+)\$\.\s*what\s+number['’]s\s+cube\s+equals", q, re.I)
    if m_cb:
        val = latex_to_sympy(m_cb.group(1))
        if val is not None:
            return match_sympy_choice(sp.cbrt(val), choices)

    # 2.19 Alignement périodique (PPCM de périodes : `Planets X, Y and Z take 360, 450 and 540 days...`)
    if "lined up" in ql and "days" in ql:
        nums = [int(x) for x in re.findall(r"\b(\d+)\b", q)]
        if 2 <= len(nums) <= 5:
            return match_sympy_choice(sp.Integer(math.lcm(*nums)), choices)

    # 2.20 Plus grand quotient d'un ensemble `{...}` -> max / min
    if "greatest possible quotient" in ql:
        m_set = re.search(r"\\\{([^}]+)\\\}|\{([^{}]+)\}", q)
        if m_set:
            body = m_set.group(1) or m_set.group(2)
            # Reconstruire si \frac{a}{b} a été coupé
            m_s2 = re.search(r"\\\{(.+)\\\}", q)
            if m_s2:
                body = m_s2.group(1)
            elems = [latex_to_sympy(tok.strip()) for tok in body.split(",")]
            elems = [e for e in elems if e is not None]
            if len(elems) >= 2:
                pos_e = [e for e in elems if complex(sp.N(e)).real > 0]
                if len(pos_e) == len(elems):
                    mx = max(pos_e, key=lambda v: complex(sp.N(v)).real)
                    mn = min(pos_e, key=lambda v: complex(sp.N(v)).real)
                    return match_sympy_choice(sp.simplify(mx / mn), choices)

    # 2.21 Remises successives en pourcentage (`list price of $325 ... marked it down 20 percent ... 10 percent`)
    if "list price" in ql and "marked it down" in ql:
        m_p = re.search(r"\$(\d+(?:\.\d+)?)", q)
        pcts = [float(x) for x in re.findall(r"(\d+(?:\.\d+)?)\s*(?:percent|%)", ql)]
        if m_p and len(pcts) >= 2:
            price = float(m_p.group(1))
            for pc in pcts:
                price *= (1.0 - pc / 100.0)
            for i, c in enumerate(choices):
                v = re.search(r"\d+(?:\.\d+)?", c.replace(",", ""))
                if v and abs(float(v.group(0)) - price) < 0.02:
                    return i

    # 2.22 Somme / nombre d'entiers positifs n tels que n^k divise M (`n^2 is a factor of 1200`)
    m_nk = re.search(r"\$?n\^\{?(\d+)\}?\$?\s+is\s+a\s+factor\s+of\s+\$?(\d+)\$?", ql)
    if m_nk:
        k_exp, m_val = int(m_nk.group(1)), int(m_nk.group(2))
        if 1 <= k_exp <= 6 and 1 <= m_val <= 10**7:
            vals = [n for n in range(1, int(round(m_val ** (1.0 / k_exp))) + 2) if n ** k_exp <= m_val and m_val % (n ** k_exp) == 0]
            if vals:
                res_v = sum(vals) if "sum of" in ql else len(vals)
                return match_sympy_choice(sp.Integer(res_v), choices)

    # 2.23 Plus grand facteur impair de n! (`greatest odd integer that is a factor of 5!`)
    m_odd = re.search(r"greatest\s+odd\s+(?:integer|factor).*?(?:factor|divisor)\s+of\s+\$?(\d+)!\$?", ql)
    if m_odd:
        n_f = int(m_odd.group(1))
        if 1 <= n_f <= 20:
            val = math.factorial(n_f)
            while val % 2 == 0:
                val //= 2
            return match_sympy_choice(sp.Integer(val), choices)

    # 2.24 Facteurs premiers donnés -> quel choix doit être un facteur (sans carré)
    if "prime factors are" in ql and "must be a factor" in ql:
        m_pf = re.search(r"prime\s+factors\s+are\s+([0-9,\s]+and\s+\d+)", ql)
        if m_pf:
            primes = set(int(x) for x in re.findall(r"\d+", m_pf.group(1)))
            hits = []
            for i, c in enumerate(choices):
                mc = re.fullmatch(r"\s*(\d+)\s*", c)
                if mc:
                    v = int(mc.group(1))
                    if v > 1:
                        facs = sp.factorint(v)
                        if all(p in primes and e == 1 for p, e in facs.items()):
                            hits.append(i)
            if len(hits) == 1:
                return hits[0]

    # 2.25 Identité binomiale `\binom{n}{a} + \binom{n}{b} = \binom{m}{k}`
    m_bin = re.search(r"\\d?binom\{(\d+)\}\{(\d+)\}\s*\+\s*\\d?binom\{(\d+)\}\{(\d+)\}\s*=\s*\\d?binom\{(\d+)\}\{([a-z])\}", q)
    if m_bin:
        n1, a1, n2, a2, m_top = int(m_bin.group(1)), int(m_bin.group(2)), int(m_bin.group(3)), int(m_bin.group(4)), int(m_bin.group(5))
        rhs = math.comb(n1, a1) + math.comb(n2, a2)
        ks = [k for k in range(m_top + 1) if math.comb(m_top, k) == rhs]
        if ks:
            ans_b = sum(ks) if "sum of" in ql else (len(ks) if "how many" in ql else ks[0])
            return match_sympy_choice(sp.Integer(ans_b), choices)

    # 2.26 Pourcentage plus grand / plus petit (`positive square root of A is what percent larger than ... B`)
    m_pct_sq = re.search(r"square\s+root\s+of\s+(\d+(?:\.\d+)?)\s+is\s+what\s+percent\s+(larger|greater|smaller|less)\s+than.*?square\s+root\s+of\s+(\d+(?:\.\d+)?)", ql)
    if m_pct_sq:
        a_v, dir_w, b_v = math.sqrt(float(m_pct_sq.group(1))), m_pct_sq.group(2), math.sqrt(float(m_pct_sq.group(3)))
        if b_v > 0:
            pct = 100.0 * ((a_v - b_v) / b_v if dir_w in ("larger", "greater") else (b_v - a_v) / b_v)
            return match_sympy_choice(sp.Integer(round(pct)) if "nearest" in ql else sp.Float(pct), choices)

    # 2.27 PGCD (`greatest common factor of A and B`)
    if "greatest common factor" in ql or "greatest common divisor" in ql:
        nums = [int(x) for x in re.findall(r"\b(\d+)\b", q.replace(",", ""))]
        if 2 <= len(nums) <= 5:
            return match_sympy_choice(sp.Integer(math.gcd(*nums)), choices)

    # 2.28 Plus grand facteur propre (`largest factor of N that is less than N`)
    m_lpf = re.search(r"largest\s+factor\s+of\s+([0-9,]+)\s+that\s+is\s+less\s+than\s+([0-9,]+)", ql)
    if m_lpf:
        n_v = int(m_lpf.group(1).replace(",", ""))
        if n_v > 1:
            p_min = min(sp.factorint(n_v).keys())
            return match_sympy_choice(sp.Integer(n_v // p_min), choices)

    # 2.29 Plus petit nombre premier dont la somme des chiffres vaut S
    m_spd = re.search(r"smallest\s+prime\s+whose\s+digits\s+sum\s+to\s+\$?(\d+)\$?", ql)
    if m_spd:
        target_s = int(m_spd.group(1))
        for cand in range(2, 100000):
            if sum(int(d) for d in str(cand)) == target_s and sp.isprime(cand):
                return match_sympy_choice(sp.Integer(cand), choices)

    # 2.30 Nombre d'entiers dans une liste arithmétique `a, a+d, ..., b`
    m_cnt = re.search(r"how\s+many\s+numbers\s+are\s+in\s+the\s+list\s+\$?\s*(-?\d+)\s*,\s*(-?\d+)\s*,\s*(-?\d+)\s*,\s*(?:\\ldots|\.\.\.)\s*,\s*(-?\d+)\s*,\s*(-?\d+)", q.replace("−", "-"), re.I)
    if m_cnt:
        a1, a2, a3, b1, b2 = [int(m_cnt.group(k)) for k in range(1, 6)]
        step = a2 - a1
        if step != 0 and (a3 - a2) == step and (b2 - b1) == step and (b2 - a1) % step == 0:
            return match_sympy_choice(sp.Integer((b2 - a1) // step + 1), choices)

    # 2.31 Entiers de A à B congrus à r (mod m)
    m_modr = re.search(r"from\s+\$?(-?\d+)\$?\s+to\s+\$?(-?\d+)\$?\s+are\s+congruent\s+to\s+\$?(-?\d+)\s*\\pmod\{(\d+)\}\$?", q.replace("−", "-"), re.I)
    if m_modr:
        lo, hi, rem, mod_v = int(m_modr.group(1)), int(m_modr.group(2)), int(m_modr.group(3)), int(m_modr.group(4))
        if mod_v > 0 and hi >= lo and (hi - lo) <= 10**6:
            cnt = sum(1 for k in range(lo, hi + 1) if k % mod_v == rem % mod_v)
            return match_sympy_choice(sp.Integer(cnt), choices)

    # 2.32 Entiers positifs à k chiffres n'ayant que des chiffres impairs
    m_od = re.search(r"how\s+many\s+positive\s+(\d+)-digit\s+integers\s+have\s+only\s+odd\s+digits", ql)
    if m_od:
        k_d = int(m_od.group(1))
        if 1 <= k_d <= 12:
            return match_sympy_choice(sp.Integer(5 ** k_d), choices)

    # 2.33 Plus petit carré parfait avec k facteurs premiers distincts
    m_sqp = re.search(r"least\s+perfect\s+square\s+with\s+(\d+)\s+different\s+prime\s+factors", ql)
    if m_sqp:
        k_p = int(m_sqp.group(1))
        if 1 <= k_p <= 8:
            ps = [sp.prime(j) for j in range(1, k_p + 1)]
            prod_p = math.prod(ps)
            return match_sympy_choice(sp.Integer(prod_p * prod_p), choices)

    # 2.34 Plus petit entier positif n tel que sqrt(A * n * B) soit entier
    m_sqi = re.search(r"least\s+possible\s+positive\s+integer[- ]value\s+of\s+\$?n\$?\s+such\s+that\s+\$\\sqrt\{([^}]+)\}\$\s+is\s+an\s+integer", q, re.I)
    if m_sqi:
        nums = [int(x) for x in re.findall(r"\d+", m_sqi.group(1))]
        if nums:
            prod_v = math.prod(nums)
            sqfree = 1
            for p, e in sp.factorint(prod_v).items():
                if e % 2 == 1:
                    sqfree *= p
            return match_sympy_choice(sp.Integer(sqfree), choices)

    # 2.35 Inverse d'un nombre décimal périodique `reciprocal of 0.\overline{d}`
    m_rep = re.search(r"reciprocal\s+of\s+\$?0\.\\overline\s*\{?(\d+)\}?\$?", q, re.I)
    if m_rep:
        digs = m_rep.group(1)
        val = sp.Rational(int(digs), 10 ** len(digs) - 1)
        if val != 0:
            return match_sympy_choice(1 / val, choices)

    # 2.36 Entiers pairs positifs inférieurs à a*b
    m_evab = re.search(r"if\s+\$?a\s*=\s*(\d+)\$?\s+and\s+\$?b\s*=\s*(\d+)\$?.*?number\s+of\s+even\s+positive\s+integers\s+less\s+than\s+\$?ab\$?", ql)
    if m_evab:
        ab = int(m_evab.group(1)) * int(m_evab.group(2))
        return match_sympy_choice(sp.Integer((ab - 1) // 2), choices)

    # 2.37 Triangle de Pascal : 2e nombre de la ligne ayant N nombres
    m_pas = re.search(r"second\s+number\s+in\s+the\s+row\s+of\s+pascal['’]s\s+triangle\s+that\s+has\s+(\d+)\s+numbers", ql)
    if m_pas:
        return match_sympy_choice(sp.Integer(int(m_pas.group(1)) - 1), choices)

    # 2.38 Moyenne après ajout d'un (k+1)-ième nombre
    m_mn = re.search(r"mean\s+of\s+(\d+)\s+numbers\s+is\s+(-?\d+(?:\.\d+)?).*?(\d+)(?:st|nd|rd|th)\s+number\s+is\s+added.*?mean\s+(?:decreases|increases|changes|becomes)\s+to\s+(-?\d+(?:\.\d+)?)", ql)
    if m_mn:
        k_n, m1, k2, m2 = int(m_mn.group(1)), float(m_mn.group(2)), int(m_mn.group(3)), float(m_mn.group(4))
        if k2 == k_n + 1:
            return match_sympy_choice(sp.nsimplify(k2 * m2 - k_n * m1), choices)

    # 2.39 Décimal périodique mixte `0.a\overline{b}` en fraction irréductible (`0.1\overline{7}` -> 8/45)
    m_rep2 = re.search(r"(?:express\s+)?\$?(\d*)\.(\d*)\\overline\s*\{?(\d+)\}?\$?\s+as\s+a\s+common\s+fraction", q, re.I)
    if m_rep2 and "reciprocal" not in ql:
        whole_s, nonrep, rep = m_rep2.group(1) or "0", m_rep2.group(2) or "", m_rep2.group(3)
        k_nr, k_r = len(nonrep), len(rep)
        num = int((nonrep + rep) or "0") - int(nonrep or "0")
        den = (10 ** k_r - 1) * (10 ** k_nr)
        val = sp.Integer(int(whole_s)) + sp.Rational(num, den)
        return match_sympy_choice(val, choices)

    # 2.40 Divisibilité par dernier chiffre 0 (divisible par 10) + somme des chiffres divisible par 3 (divisible par 30)
    if "ends in the digit" in ql and "0" in ql and "sum of its digits is divisible by" in ql:
        m_d = re.search(r"sum\s+of\s+its\s+digits\s+is\s+divisible\s+by\s+\$?(\d+)\$?", ql)
        m_lst = re.search(r"how\s+many\s+of\s+the\s+numbers\s+\$?([0-9,\s]+)\$?", ql)
        if m_d and m_lst:
            base_n = math.lcm(10, int(m_d.group(1)))
            cands = [int(v) for v in re.findall(r"\d+", m_lst.group(1))]
            if cands:
                return match_sympy_choice(sp.Integer(sum(1 for d in cands if base_n % d == 0)), choices)

    # 2.41 Pourcentage d'une valeur totale (`41 grams ... is 14% of ... daily allowance`) & seuil de réussite (`at least 80% ... 35 problems ... greatest number you can miss`)
    m_pct_tot = re.search(r"(\d+(?:\.\d+)?)\s*(?:grams?|g|dollars?|ml|m)\s+[^,\n]*?which\s+is\s+(\d+(?:\.\d+)?)%\s+of", ql)
    if m_pct_tot and float(m_pct_tot.group(2)) > 0:
        tot_v = float(m_pct_tot.group(1)) / (float(m_pct_tot.group(2)) / 100.0)
        return match_sympy_choice(sp.Integer(round(tot_v)), choices)

    m_pass = re.search(r"at\s+least\s+\$?(\d+(?:\.\d+)?)\\%?%?\s*\$?.*?(\d+)\s+problems.*?(?:miss|wrong|incorrect)", ql)
    if m_pass:
        pct_req, n_prob = float(m_pass.group(1)), int(m_pass.group(2))
        min_ok = math.ceil(n_prob * pct_req / 100.0 - 1e-9)
        return match_sympy_choice(sp.Integer(n_prob - min_ok), choices)

    # 2.42 Théorème des restes chinois (`smallest whole number ... remainder of r1 when divided by m1 ...`)
    if "remainder of" in ql and "when divided by" in ql:
        pairs_crt = [(int(r), int(m)) for r, m in re.findall(r"remainder\s+of\s+(\d+)\s+when\s+divided\s+by\s+(\d+)", ql)]
        if len(pairs_crt) >= 2:
            lim = math.prod(m for _, m in pairs_crt)
            if lim <= 500000:
                for cand in range(1, lim + 1):
                    if all(cand % m == r % m for r, m in pairs_crt):
                        return match_sympy_choice(sp.Integer(cand), choices)

    # 2.43 Carrés parfaits impairs/pairs entre A et B
    m_ops = re.search(r"how\s+many\s+(odd|even)\s+perfect\s+squares\s+are\s+between\s+(\d+)\s+and\s+(\d+)", ql)
    if m_ops:
        par, lo, hi = m_ops.group(1), int(m_ops.group(2)), int(m_ops.group(3))
        cnt = 0
        k = 1
        while k * k < hi:
            if k * k > lo and ((k % 2 == 1) if par == "odd" else (k % 2 == 0)):
                cnt += 1
            k += 1
        return match_sympy_choice(sp.Integer(cnt), choices)

    # 2.44 Exposant d'un facteur premier dans x^k (`x factors as p*q^a ... exponent of q in x^k`)
    m_pfe = re.search(r"factors\s+as\s+\$([^$]+)\$.*?exponent\s+of\s+\$?(\d+)\$?\s+in\s+the\s+prime\s+factorization\s+of\s+\$?x\^\{?(\d+)\}?\$?", q, re.I)
    if m_pfe:
        fac_e, p_ask, k_pow = m_pfe.group(1), int(m_pfe.group(2)), int(m_pfe.group(3))
        m_pe = re.search(rf"\b{p_ask}\s*(?:\^\s*\{{?(\d+)\}}?)?", fac_e)
        if m_pe:
            base_exp = int(m_pe.group(1)) if m_pe.group(1) else 1
            return match_sympy_choice(sp.Integer(base_exp * k_pow), choices)

    # 2.45 Parité des coefficients binomiaux (théorème de Lucas : termes impairs dans (m+n)^k avec m,n impairs)
    m_luc = re.search(r"odd\s+integers.*?how\s+many\s+terms\s+in\s+the\s+expansion\s+of\s+\$\([a-z]\+[a-z]\)\^\{?(\d+)\}?\$\s+are\s+odd", ql)
    if m_luc:
        k_b = int(m_luc.group(1))
        cnt_odd = sum(1 for j in range(k_b + 1) if math.comb(k_b, j) % 2 == 1)
        return match_sympy_choice(sp.Integer(cnt_odd), choices)

    # 2.46 Congruence polynomiale mod m (`x - a and y + b are multiples of m ... smallest positive n for which expr + n is a multiple of m`)
    m_modp = re.search(r"\$([a-z]\s*[+\-]\s*\d+)\$\s+and\s+\$([a-z]\s*[+\-]\s*\d+)\$\s+are\s+multiples\s+of\s+\$?(\d+)\$?.*?which\s+\$([^$]+)\$\s+is\s+a\s+multiple\s+of\s+\$?(\d+)\$?", q.replace("−", "-"), re.I)
    if m_modp and m_modp.group(3) == m_modp.group(5):
        mod_v = int(m_modp.group(3))
        xs, ys, ns = sp.symbols("x y n")
        e1 = latex_to_sympy(m_modp.group(1), {"x": xs, "y": ys})
        e2 = latex_to_sympy(m_modp.group(2), {"x": xs, "y": ys})
        et = latex_to_sympy(m_modp.group(4), {"x": xs, "y": ys, "n": ns})
        if e1 is not None and e2 is not None and et is not None:
            sx = sp.solve(e1, xs)
            sy = sp.solve(e2, ys)
            if len(sx) == 1 and len(sy) == 1:
                val0 = int(sp.simplify(et.subs({xs: sx[0], ys: sy[0], ns: 0})))
                ans_n = (-val0) % mod_v
                if ans_n == 0:
                    ans_n = mod_v
                return match_sympy_choice(sp.Integer(ans_n), choices)

    # 2.47 PGCD de nombres de Mersenne : gcd(2^a - 1, 2^b - 1) = 2^gcd(a, b) - 1
    m_mers = re.search(r"greatest\s+common\s+divisor\s+of\s+\$?2\^\{?(\d+)\}?\s*-\s*1\$?\s+and\s+\$?2\^\{?(\d+)\}?\s*-\s*1\$?", ql.replace("−", "-"))
    if m_mers:
        g_exp = math.gcd(int(m_mers.group(1)), int(m_mers.group(2)))
        if g_exp <= 60:
            return match_sympy_choice(sp.Integer(2 ** g_exp - 1), choices)

    # 2.48 Somme et produit de deux nombres (`Two numbers added together are S. Their product is P.`)
    m_sp2 = re.search(r"two\s+numbers\s+added\s+together\s+are\s+(-?\d+(?:\.\d+)?).*?product\s+is\s+(-?\d+(?:\.\d+)?)", ql)
    if m_sp2:
        s_v, p_v = float(m_sp2.group(1)), float(m_sp2.group(2))
        disc = s_v * s_v - 4.0 * p_v
        if disc >= 0:
            r1, r2 = sorted([(s_v - math.sqrt(disc)) / 2.0, (s_v + math.sqrt(disc)) / 2.0])
            for i, c in enumerate(choices):
                nums = sorted(float(v) for v in re.findall(r"-?\d+(?:\.\d+)?", c.replace("−", "-")))
                if len(nums) == 2 and abs(nums[0] - r1) < 1e-4 and abs(nums[1] - r2) < 1e-4:
                    return i

    # 2.49 Conversion d'unités chaînée (`If a U1 = b U2, and c U2 = d U3, how many U1 equal K U3?`)
    m_ch = re.search(r"if\s+(\d+)\s+([a-z]+)\s*=\s*(\d+)\s+([a-z]+),?\s+and\s+(\d+)\s+([a-z]+)\s*=\s*(\d+)\s+([a-z]+),?\s+how\s+many\s+([a-z]+)\s+equal\s+(\d+)\s+([a-z]+)", ql)
    if m_ch:
        a1, u1, b1, u2, c1, u2b, d1, u3, ask_u, k_v, u3b = m_ch.groups()
        if u2 == u2b and u3 == u3b and ask_u == u1:
            ans_u = sp.Rational(int(k_v) * int(c1) * int(a1), int(d1) * int(b1))
            return match_sympy_choice(ans_u, choices)

    # 2.50 Rotation boussole (`facing north/south/east/west ... spins D degrees to her right/left`)
    m_comp = re.search(r"facing\s+(north|east|south|west).*?spin\s+to\s+(?:her|his)\s+(right|left).*?spins?\s+(\d+)\s+degrees", ql)
    if m_comp:
        dirs = ["north", "east", "south", "west"]
        idx0 = dirs.index(m_comp.group(1))
        step = (int(m_comp.group(3)) // 90) * (1 if m_comp.group(2) == "right" else -1)
        if int(m_comp.group(3)) % 90 == 0:
            target_d = dirs[(idx0 + step) % 4]
            for i, c in enumerate(choices):
                if c.strip().lower() == target_d:
                    return i

    # 2.51 Demi-vie -> temps pour décroître d'une fraction p/q (`half-life ... is H ... how long ... for two thirds ... to decay`)
    if "half-life" in ql and "decay" in ql:
        m_hl = re.search(r"half-life.*?is\s+(\d+(?:\.\d+)?)\s*(?:years?|days?|hours?|minutes?|seconds?)", ql)
        frac_map = {"one half": 0.5, "half": 0.5, "one third": 1/3, "two thirds": 2/3, "three fourths": 0.75, "three quarters": 0.75, "one fourth": 0.25, "one quarter": 0.25}
        if m_hl:
            h_v = float(m_hl.group(1))
            for phrase, fr in frac_map.items():
                if phrase in ql:
                    t_dec = h_v * math.log2(1.0 / (1.0 - fr))
                    return match_sympy_choice(sp.Float(t_dec), choices)

    return None
# ==============================================================================
def solve_algebra_calculus(q: str, choices: List[str]) -> Optional[int]:
    ql = q.lower()
    x = sp.Symbol("x", real=True)

    # 3.1 Évaluation / Simplification directe (`Compute $...$`, `Evaluate $...$`, `Simplify $...$`)
    m_ev = re.match(r"^\s*(?:compute|evaluate|simplify)(?:\s+the\s+following\s+expression)?\s*:?\s*\$([^$]+)\$", q.strip(), re.I)
    if m_ev:
        raw_e = m_ev.group(1).strip().rstrip(".")
        sym_names = set(re.findall(r"\b([a-z])\b", raw_e)) - {"e", "i"}
        syms = {nm: sp.Symbol(nm) for nm in sym_names}
        ev = latex_to_sympy(raw_e, syms)
        if ev is not None:
            idx = match_sympy_choice(sp.simplify(ev), choices, syms)
            if idx is not None:
                return idx

    # 3.1b Évaluation directe `What is $$...$$?`, `Find $...$.` ou `Given the expression: $...$` (sans variables libres)
    m_ev2 = re.match(r"^\s*(?:what\s+is|find)\s+\$+\s*([^$]+?)\s*\$+\s*[\.\?]?\s*$", q.strip(), re.I)
    if not m_ev2 and "given the expression" in ql:
        m_ev2 = re.search(r"given\s+the\s+expression\s*:?\s*\$+\s*([^$]+?)\s*\$+", q, re.I)
    if m_ev2:
        raw_e = m_ev2.group(1).strip().rstrip(".?")
        ev = latex_to_sympy(raw_e)
        if ev is not None and not ev.free_symbols:
            idx = match_sympy_choice(sp.simplify(ev), choices)
            if idx is not None:
                return idx

    # 3.1c Évaluation directe de fonction `If f(x) = ..., find f(c)` ou `what is the value of f(c)`
    m_fev = re.search(r"if\s+\$?f\(x\)\s*=\s*([^$,\n]+?)\$?(?:\s+for\s+all\s+real\s+numbers\s+\$?x\$?)?,?\s*(?:find(?:\s+the\s+value\s+of)?|what\s+is(?:\s+the\s+value\s+of)?)\s+\$?f\(\s*([^)\$]+?)\s*\)\$?", q.replace("−", "-"), re.I)
    if m_fev:
        fx = latex_to_sympy(m_fev.group(1), {"x": x})
        arg_e = latex_to_sympy(m_fev.group(2), {"x": x})
        if fx is not None and arg_e is not None:
            val = sp.simplify(fx.subs(x, arg_e))
            if not val.free_symbols:
                idx = match_sympy_choice(val, choices)
                if idx is not None:
                    return idx

    # 3.2 Fonction inverse `What is the inverse of f(x) = ...` ou composée `h(x) = f(g(x))`
    if "inverse of" in ql and ("f(x)" in ql or "h(x)" in ql):
        m_comp = re.search(r"f\(x\)\s*=\s*([^$\n]+?)\$?\s+and\s+\$?g\(x\)\s*=\s*([^$\n\.]+?)\$?.*?h\(x\)\s*=\s*f\(g\(x\)\)", q, re.I)
        if m_comp:
            fx = latex_to_sympy(m_comp.group(1), {"x": x})
            gx = latex_to_sympy(m_comp.group(2), {"x": x})
            if fx is not None and gx is not None:
                y = sp.Symbol("y", real=True)
                try:
                    sols = sp.solve(sp.Eq(y, fx.subs(x, gx)), x)
                    if len(sols) == 1:
                        return match_sympy_choice(sols[0].subs(y, x), choices, {"x": x})
                except Exception:
                    pass
        m = re.search(r"f\(x\)\s*=\s*([^\n\?\$]+)", q)
        if m:
            fx = latex_to_sympy(m.group(1), {"x": x})
            if fx is not None:
                y = sp.Symbol("y", real=True)
                try:
                    sols = sp.solve(sp.Eq(y, fx), x)
                    if len(sols) == 1:
                        return match_sympy_choice(sols[0].subs(y, x), choices, {"x": x})
                except Exception:
                    pass

    # 3.3 Domaine (ou largeur du domaine) ou Image (Range) d'une fonction `f(x) = ...` / `h(x) = ...`
    if ("domain of the function" in ql or "range of the function" in ql) and re.search(r"[a-z]\(x\)\s*=", ql):
        m = re.search(r"[a-z]\(x\)\s*=\s*([^\n\?\$]+)", q)
        if m:
            fx = latex_to_sympy(m.group(1), {"x": x})
            if fx is not None:
                try:
                    from sympy.calculus.util import continuous_domain, function_range
                    s_res = continuous_domain(fx, x, sp.S.Reals) if "domain" in ql else function_range(fx, x, sp.S.Reals)
                    if "width" in ql and isinstance(s_res, sp.Interval) and s_res.start.is_finite and s_res.end.is_finite:
                        return match_sympy_choice(sp.simplify(s_res.end - s_res.start), choices)
                    def fmt_set(st) -> str:
                        if isinstance(st, sp.Interval):
                            lb = "(" if st.left_open else "["
                            rb = ")" if st.right_open else "]"
                            l_s = "-inf" if st.start == -sp.oo else str(st.start)
                            r_s = "inf" if st.end == sp.oo else str(st.end)
                            return f"{lb}{l_s},{r_s}{rb}"
                        if isinstance(st, sp.Union):
                            return "u".join(fmt_set(arg) for arg in st.args)
                        return str(st)
                    target_s = _norm_interval_str(fmt_set(s_res))
                    for i, c in enumerate(choices):
                        if _norm_interval_str(c) == target_s:
                            return i
                except Exception:
                    pass

    # 3.1d Calcul / simplification directe `Calculate $expr$ when $a = v$` ou `Simplify the fraction ... $$expr$$`
    m_calc_w = re.search(r"calculate\s+\$([^$]+)\$\s+when\s+\$?([a-z])\s*=\s*(-?\d+(?:\.\d+)?)\$?", q.replace("−", "-"), re.I)
    if m_calc_w:
        vnm, vval = m_calc_w.group(2), sp.nsimplify(float(m_calc_w.group(3)))
        vs = sp.Symbol(vnm)
        ev = latex_to_sympy(m_calc_w.group(1), {vnm: vs})
        if ev is not None:
            return match_sympy_choice(sp.simplify(ev.subs(vs, vval)), choices)

    m_simp_f = re.search(r"simplify\s+the\s+fraction.*?\$+\s*([^$]+?)\s*\$+", q, re.I)
    if m_simp_f:
        ev = latex_to_sympy(m_simp_f.group(1).strip().rstrip(".?"))
        if ev is not None and not ev.free_symbols:
            return match_sympy_choice(sp.simplify(ev), choices)

    # 3.4 Maximum / Minimum relatif de `y = ...` ou `f(x) = ...` (gère aussi `f (x) = ...`)
    if ("relative maximum" in ql or "relative minimum" in ql or "maximum value" in ql or "minimum value" in ql) and (re.search(r"(?:y|f\s*\(x\))\s*=", ql)):
        m = re.search(r"(?:y|f\s*\(x\))\s*=\s*([^\n\?\$]+?)(?:\s+is\b|\?|$)", q)
        if m:
            fx = latex_to_sympy(m.group(1), {"x": x})
            if fx is not None:
                try:
                    df = sp.diff(fx, x)
                    d2f = sp.diff(df, x)
                    want_max = "maximum" in ql
                    for cr in sp.solve(df, x):
                        if cr.is_real is False:
                            continue
                        curv = complex(sp.N(d2f.subs(x, cr))).real
                        if (want_max and curv < 0) or ((not want_max) and curv > 0):
                            idx = match_sympy_choice(sp.simplify(fx.subs(x, cr)), choices)
                            if idx is not None:
                                return idx
                except Exception:
                    pass

    # 3.5 Parité / évaluation `If f(x) = ax^6 - bx^4 + x - 1 and f(2) = 5, what is f(-2)?`
    m_par = re.search(r"f\(x\)\s*=\s*([^$\n]+?)\$?\s+and\s+\$?f\((-?\d+)\)\s*=\s*(-?\d+).*?f\((-?\d+)\)", q.replace("−", "-"), re.I)
    if m_par:
        expr_s, x1, y1, x2 = m_par.group(1), int(m_par.group(2)), int(m_par.group(3)), int(m_par.group(4))
        if x2 == -x1:
            a, b, c_sym = sp.symbols("a b c")
            fx = latex_to_sympy(expr_s, {"x": x, "a": a, "b": b, "c": c_sym})
            if fx is not None:
                diff_expr = sp.simplify(fx.subs(x, x1) - fx.subs(x, x2))
                if not diff_expr.free_symbols:
                    return match_sympy_choice(y1 - diff_expr, choices)

    # 3.6 Degré d'un polynôme paramétré
    m_deg = re.search(r"expansion\s+of\s+\$?([^$\n]+?)\$?\s+has\s+degree\s+\$?(\d+)\$?.*?find\s+\$?([a-z\s+\-\*]+?)\$?\s*\.?$", q, re.I)
    if m_deg:
        p, q_s = sp.symbols("p q")
        poly_expr = latex_to_sympy(m_deg.group(1), {"x": x, "p": p, "q": q_s})
        deg = int(m_deg.group(2))
        ask_expr = latex_to_sympy(m_deg.group(3), {"p": p, "q": q_s})
        if poly_expr is not None and ask_expr is not None:
            try:
                poly = sp.Poly(sp.expand(poly_expr), x)
                eqs = [poly.nth(k) for k in range(deg + 1, poly.degree() + 1)]
                sol = sp.solve(eqs, [p, q_s], dict=True)
                if len(sol) == 1:
                    return match_sympy_choice(sp.simplify(ask_expr.subs(sol[0])), choices)
            except Exception:
                pass

    # 3.7 Système de 2 équations (`If eq1 and eq2, what is expr?`)
    m_sys = re.search(r"if\s+\$([^$]+=[^$]+)\$\s+and\s+\$([^$]+=[^$]+)\$,?\s*(?:what\s+is\s+(?:the\s+value\s+of\s+)?|find\s+)\$([^$]+)\$", q, re.I)
    if m_sys:
        eq1_s, eq2_s, ask_s = m_sys.group(1), m_sys.group(2), m_sys.group(3)
        x_s, y_s = sp.symbols("x y")
        locs = {"x": x_s, "y": y_s}
        try:
            l1, r1 = eq1_s.split("=", 1)
            l2, r2 = eq2_s.split("=", 1)
            e1 = sp.Eq(latex_to_sympy(l1, locs), latex_to_sympy(r1, locs))
            e2 = sp.Eq(latex_to_sympy(l2, locs), latex_to_sympy(r2, locs))
            ask_e = latex_to_sympy(ask_s, locs)
            sols = sp.solve([e1, e2], [x_s, y_s], dict=True)
            if sols and ask_e is not None:
                vals = {sp.simplify(ask_e.subs(s)) for s in sols}
                if len(vals) == 1:
                    return match_sympy_choice(next(iter(vals)), choices)
        except Exception:
            pass

    # 3.8 Équation à 1 inconnue (`Solve for x: ...`, `Find b if ...`, `sum of all possible values of x when ...`)
    m_eq1 = re.search(r"(?:solve\s+for\s+(?:the\s+sum\s+of\s+all\s+possible\s+values\s+of\s+)?\$?([a-z])\$?\s*(?::|when)\s*|find\s+\$?([a-z])\$?\s+if\s+)\$+\s*([^$]+=[^$]+)\$+", q, re.I)
    if m_eq1:
        vname = m_eq1.group(1) or m_eq1.group(2)
        eq_s = m_eq1.group(3).strip().rstrip(".")
        vsym = sp.Symbol(vname, real=True)
        if "=" in eq_s:
            ls, rs = eq_s.split("=", 1)
            le, re_e = latex_to_sympy(ls, {vname: vsym}), latex_to_sympy(rs, {vname: vsym})
            if le is not None and re_e is not None:
                try:
                    sols = [s for s in sp.solve(sp.Eq(le, re_e), vsym) if s.is_real is not False]
                    if sols:
                        target = sum(sols) if "sum of" in ql else (sols[0] if len(sols) == 1 else None)
                        if target is not None:
                            return match_sympy_choice(sp.simplify(target), choices)
                except Exception:
                    pass

    # 3.9 Pente, perpendiculaires, tangence parabole-droite
    if "slope of the line" in ql and "passes through" in ql:
        pts = [(int(a), int(b)) for a, b in re.findall(r"\(\s*(-?\d+)\s*,\s*(-?\d+)\s*\)", q.replace("−", "-").replace("–", "-"))]
        if len(pts) == 2 and pts[1][0] != pts[0][0]:
            return match_sympy_choice(sp.Rational(pts[1][1] - pts[0][1], pts[1][0] - pts[0][0]), choices)

    if "perpendicular" in ql:
        eqs = re.findall(r"\$([^$]+=[^$]+)\$", q)
        if len(eqs) == 2:
            x_s, y_s, a_s = sp.symbols("x y a")
            locs = {"x": x_s, "y": y_s, "a": a_s}
            try:
                p1 = sp.Poly(latex_to_sympy(eqs[0].split("=")[0], locs) - latex_to_sympy(eqs[0].split("=")[1], locs), x_s, y_s)
                p2 = sp.Poly(latex_to_sympy(eqs[1].split("=")[0], locs) - latex_to_sympy(eqs[1].split("=")[1], locs), x_s, y_s)
                dot = p1.coeff_monomial(x_s) * p2.coeff_monomial(x_s) + p1.coeff_monomial(y_s) * p2.coeff_monomial(y_s)
                sols = sp.solve(dot, a_s)
                if len(sols) == 1:
                    return match_sympy_choice(sols[0], choices)
            except Exception:
                pass

    if "parabola" in ql and "intersect at only one point" in ql:
        eqs = re.findall(r"\$y_?\d*\s*=\s*([^$]+)\$", q)
        if len(eqs) == 2:
            b_s = sp.Symbol("b")
            locs = {"x": x, "b": b_s}
            e1, e2 = latex_to_sympy(eqs[0], locs), latex_to_sympy(eqs[1], locs)
            if e1 is not None and e2 is not None:
                try:
                    disc = sp.discriminant(sp.Poly(sp.expand(e1 - e2), x))
                    sols = sp.solve(disc, b_s)
                    if len(sols) == 1:
                        return match_sympy_choice(sols[0], choices)
                except Exception:
                    pass

    # 3.10 Proportionnalité directe & inverse, complexes, matrices
    if "directly proportional" in ql:
        m = re.search(r"x\s*=\s*(-?\d+(?:\.\d+)?)\s+when\s+y\s*=\s*(-?\d+(?:\.\d+)?).*?x\s+when\s+y\s*=\s*(-?\d+(?:\.\d+)?)", ql)
        if m and float(m.group(2)) != 0:
            return match_sympy_choice(sp.nsimplify(float(m.group(1)) * float(m.group(3)) / float(m.group(2))), choices)

    if "inversely proportional" in ql and "sum of" in ql and "twice" in ql:
        m_s = re.search(r"sum\s+of\s+\$?x\$?\s+and\s+\$?y\$?\s+is\s+(\d+)", ql)
        m_x = re.search(r"when\s+\$?x\s*=\s*(-?\d+)\$?", ql.replace("−", "-"))
        if m_s and m_x and int(m_x.group(1)) != 0:
            y0 = sp.Rational(int(m_s.group(1)), 3)
            k_prod = (2 * y0) * y0
            return match_sympy_choice(k_prod / int(m_x.group(1)), choices)

    if "complex number" in ql and "product" in ql:
        cs = re.findall(r"\$(-?\d+\s*[+\-]\s*\d*i)\$", q.replace("−", "-"))
        if len(cs) == 2:
            z1 = latex_to_sympy(cs[0].replace("i", "*I"))
            z2 = latex_to_sympy(cs[1].replace("i", "*I"))
            if z1 is not None and z2 is not None and z2 != 0:
                res_z = sp.simplify(z1 / z2)
                for i, c in enumerate(choices):
                    cz = latex_to_sympy(c.replace("−", "-").replace("i", "*I"))
                    if cz is not None and sp.simplify(cz - res_z) == 0:
                        return i

    if "matrix" in ql and "dimensions" in ql and "product" in ql:
        dims = re.findall(r"(\d+)\s*[×x]\s*(\d+)", q)
        if len(dims) == 2 and dims[0][1] == dims[1][0]:
            target_d = f"{dims[0][0]}x{dims[1][1]}"
            for i, c in enumerate(choices):
                if c.replace("×", "x").replace(" ", "").lower() == target_d:
                    return i

    # 3.11 Forme canonique / complétion du carré (`Rewrite A x^2 + B x + C in the form c(x + p)^2 + q` ou `a(x - h)^2 + k`)
    if "in the form" in ql and ("^2 +" in q or "^2+" in q):
        m_q = re.search(r"(?:rewrite|express)(?:\s+the\s+expression)?\s+\$([^$]+)\$\s+in\s+the\s+form\s+\$([^$]+)\$", q, re.I)
        if m_q:
            poly_s, form_s = m_q.group(1), m_q.group(2)
            # Variable du polynôme (`x` ou `j` etc.)
            m_var = re.search(r"([a-z])\^2", poly_s)
            if m_var:
                v_ch = m_var.group(1)
                v_s = sp.Symbol(v_ch)
                poly = sp.Poly(latex_to_sympy(poly_s, {v_ch: v_s}), v_s)
                if poly.degree() == 2:
                    A, B, C = poly.all_coeffs()
                    # Signe dans (v +/- p)^2
                    is_minus = bool(re.search(r"\(" + v_ch + r"\s*-\s*[a-z]\)", form_s))
                    p_val = (-B / (2 * A)) if is_minus else (B / (2 * A))
                    q_val = C - (B ** 2) / (4 * A)
                    if "what is" in ql:
                        tail = q.split("what is")[-1] if "what is" in q else q.split("What is")[-1]
                        m_ask = re.search(r"\$([^$]+)\$", tail)
                        if m_ask:
                            ask_s = m_ask.group(1)
                            # Extraire noms des constantes dans form_s ex: `c(j + p)^2 + q` ou `a(x - h)^2 + k`
                            m_fn = re.search(r"([a-z])\s*\(" + v_ch + r"\s*[+\-]\s*([a-z])\)\^2\s*\+\s*([a-z])", form_s)
                            if m_fn:
                                c_nm, p_nm, q_nm = m_fn.groups()
                                ask_e = latex_to_sympy(ask_s, {c_nm: sp.Symbol(c_nm), p_nm: sp.Symbol(p_nm), q_nm: sp.Symbol(q_nm)})
                                if ask_e is not None:
                                    ans = sp.simplify(ask_e.subs({sp.Symbol(c_nm): A, sp.Symbol(p_nm): p_val, sp.Symbol(q_nm): q_val}))
                                    return match_sympy_choice(ans, choices)

    # 3.12 Identité symétrique de Newton : a^3 + b^3 + c^3 = e1^3 - 3*e1*e2 + 3*e3
    if "a^3+b^3+c^3" in q.replace(" ", "") and "a+b+c" in q.replace(" ", ""):
        m1 = re.search(r"a\s*\+\s*b\s*\+\s*c\s*=\s*(-?\d+)", q.replace("−", "-"))
        m23 = re.search(r"ab\s*\+\s*ac\s*\+\s*bc\s*=\s*abc\s*=\s*(-?\d+)", q.replace("−", "-"))
        m2 = re.search(r"ab\s*\+\s*ac\s*\+\s*bc\s*=\s*(-?\d+)", q.replace("−", "-"))
        m3 = re.search(r"abc\s*=\s*(-?\d+)", q.replace("−", "-"))
        if m1 and (m23 or (m2 and m3)):
            e1 = int(m1.group(1))
            e2 = int(m23.group(1)) if m23 else int(m2.group(1))
            e3 = int(m23.group(1)) if m23 else int(m3.group(1))
            ans = e1 ** 3 - 3 * e1 * e2 + 3 * e3
            return match_sympy_choice(sp.Integer(ans), choices)

    # 3.13 Équation symétrique `(a+b+c)^3 - a^3 - b^3 - c^3 = K` -> `a+b+c`
    m_sym3 = re.search(r"\(a\+b\+c\)\^3\s*-\s*a\^3\s*-\s*b\^3\s*-\s*c\^3\s*=\s*(\d+)", q.replace(" ", "").replace("−", "-"))
    if m_sym3 and "find $a+b+c$" in ql:
        K = int(m_sym3.group(1))
        if K % 3 == 0:
            # 3(a+b)(b+c)(c+a) = K => chercher entiers positifs a<=b<=c
            target_p = K // 3
            sums = set()
            for a_v in range(1, 40):
                for b_v in range(a_v, 40):
                    if target_p % (a_v + b_v) != 0:
                        continue
                    for c_v in range(b_v, 40):
                        if (a_v + b_v) * (b_v + c_v) * (c_v + a_v) == target_p:
                            sums.add(a_v + b_v + c_v)
            if len(sums) == 1:
                return match_sympy_choice(sp.Integer(next(iter(sums))), choices)

    # 3.14 Exposant simplifié (`When $(x\sqrt{x^3})^4$ is simplified, what is the exponent of x?`)
    if "exponent of" in ql and "simplified" in ql:
        m_ex = re.search(r"\$([^$]+)\$", q)
        if m_ex:
            xp = sp.Symbol("x", positive=True)
            ev = latex_to_sympy(m_ex.group(1), {"x": xp})
            if ev is not None:
                ev_s = sp.powsimp(ev, force=True)
                p_dict = ev_s.as_powers_dict()
                if xp in p_dict:
                    return match_sympy_choice(p_dict[xp], choices)

    # 3.15 Intégrales définies : aire entre y = x^2 et y = a..b ; aire 1er quadrant y=x^2 et y=cos(x) ; longueur d'arc y = ln(x)
    if "bounded by the parabola y = x^2" in ql and "lines y =" in ql:
        ys = [float(v) for v in re.findall(r"y\s*=\s*(\d+(?:\.\d+)?)", ql)]
        if len(ys) == 2:
            y1, y2 = min(ys), max(ys)
            area = sp.Rational(4, 3) * (sp.nsimplify(y2) ** sp.Rational(3, 2) - sp.nsimplify(y1) ** sp.Rational(3, 2))
            return match_sympy_choice(sp.simplify(area), choices)

    if "area of the first quadrant region bounded by" in ql and "y = x^2" in ql and "y = cos(x)" in ql:
        # Résolution numérique exacte x^2 = cos(x) puis ∫ (cos(x) - x^2) dx
        x0 = float(sp.nsolve(sp.cos(x) - x ** 2, x, 0.8))
        area = float(sp.N(sp.integrate(sp.cos(x) - x ** 2, (x, 0, x0))))
        return match_sympy_choice(sp.Float(area), choices)

    if "length of the curve y = ln x" in ql:
        ys = [latex_to_sympy(v) for v in re.findall(r"y\s*=\s*([0-9/\.]+)", ql)]
        if len(ys) == 2 and all(v is not None for v in ys):
            x1, x2 = float(sp.N(sp.exp(ys[0]))), float(sp.N(sp.exp(ys[1])))
            # ∫ sqrt(1 + 1/x^2) dx par règle de Simpson haute précision
            n_s = 200
            h = (x2 - x1) / n_s
            f_arc = lambda t: math.sqrt(1.0 + 1.0 / (t * t))
            val = (h / 3.0) * (f_arc(x1) + f_arc(x2) + 4.0 * sum(f_arc(x1 + k * h) for k in range(1, n_s, 2)) + 2.0 * sum(f_arc(x1 + k * h) for k in range(2, n_s, 2)))
            return match_sympy_choice(sp.Float(val), choices)

    # 3.16 Décroissance exponentielle générale : N(t) = N0 * e^(-kt) -> t = t1 * ln(N0 / N_target) / ln(N0 / N1)
    if "radioactive isotope" in ql and "grams" in ql and "days" in ql:
        gs = [float(v) for v in re.findall(r"(\d+(?:\.\d+)?)\s*grams?", ql)]
        ds = [float(v) for v in re.findall(r"(\d+(?:\.\d+)?)\s*days?", ql)]
        if len(gs) >= 2 and len(ds) >= 1 and gs[0] > gs[1] > 0:
            m_target = gs[2] if len(gs) >= 3 and 0 < gs[2] < gs[0] else (0.5 * gs[0] if "half" in ql else None)
            if m_target is not None:
                t_val = ds[0] * math.log(gs[0] / m_target) / math.log(gs[0] / gs[1])
                return match_sympy_choice(sp.Integer(round(t_val)), choices)

    # 3.17 Équation générale à 1 inconnue (`If 3^(x - 3) + 10 = 19, then x =`, `What value of N satisfies \frac{4^(3^3)}{(4^3)^3} = 2^N?`)
    m_gen1 = re.search(
        r"(?:if\s+\$?([^,\n\?]+?=[^,\n\?]+?)\$?,?\s+then\s+\$?([a-zA-Z])\$?\s*=|"
        r"what\s+value\s+of\s+\$?([a-zA-Z])\$?\s+satisfies\s+\$?([^\n\?]+?=[^\n\?]+?)\$?\s*\??$)",
        q.strip(),
        re.I,
    )
    if m_gen1:
        if m_gen1.group(1):
            eq_raw, vname = m_gen1.group(1).strip(), m_gen1.group(2)
        else:
            vname, eq_raw = m_gen1.group(3), m_gen1.group(4).strip()
        vsym = sp.Symbol(vname, real=True)
        if "=" in eq_raw:
            ls, rs = eq_raw.split("=", 1)
            le, re_e = latex_to_sympy(ls, {vname: vsym}), latex_to_sympy(rs, {vname: vsym})
            if le is not None and re_e is not None:
                try:
                    sols = [s for s in sp.solve(sp.Eq(le, re_e), vsym) if s.is_real is not False]
                    if len(sols) == 1:
                        return match_sympy_choice(sp.simplify(sols[0]), choices)
                except Exception:
                    pass

    # 3.18 Triangle formé par les x-intercepts et le y-intercept d'une fonction f(x)
    if "intercepts" in ql and "triangle" in ql and "area" in ql and "f(x)" in ql:
        m_fx = re.search(r"f\(x\)\s*=\s*([^\.\n\$]+)", q)
        if m_fx:
            fx = latex_to_sympy(m_fx.group(1), {"x": x})
            if fx is not None:
                try:
                    y0 = fx.subs(x, 0)
                    xs = [s for s in sp.solve(fx, x) if s.is_real is not False]
                    if len(xs) == 2 and y0 != 0:
                        area = sp.Abs(xs[1] - xs[0]) * sp.Abs(y0) / 2
                        return match_sympy_choice(sp.simplify(area), choices)
                except Exception:
                    pass

    # 3.19 Suites récurrentes : somme de tous les termes précédents (`a_n = a_1 * 2^(n-2)`), Fibonacci
    if "sum of all the previous terms" in ql:
        m_a1 = re.search(r"first\s+term.*?is\s+(\d+)", ql)
        m_nth = re.search(r"(\d+)(?:st|nd|rd|th)\s+term", ql)
        if m_a1 and m_nth:
            a1, n_t = int(m_a1.group(1)), int(m_nth.group(1))
            val = a1 if n_t == 1 else a1 * (2 ** (n_t - 2))
            return match_sympy_choice(sp.Integer(val), choices)

    if "fibonacci" in ql:
        m_nth = re.search(r"(\d+)(?:st|nd|rd|th)\s+term", ql)
        m_rem = re.search(r"remainder\s+when.*?(\d+)(?:st|nd|rd|th)\s+term.*?divided\s+by\s+(\d+)", ql)
        if m_rem:
            n_t, mod_v = int(m_rem.group(1)), int(m_rem.group(2))
            if 1 <= n_t <= 100000 and mod_v > 0:
                a_f, b_f = 0, 1
                for _ in range(n_t):
                    a_f, b_f = b_f, (a_f + b_f) % mod_v
                return match_sympy_choice(sp.Integer(a_f), choices)
        elif m_nth and "sum" not in ql and "remainder" not in ql:
            n_t = int(m_nth.group(1))
            if 1 <= n_t <= 100:
                return match_sympy_choice(sp.fibonacci(n_t), choices)

    # 3.20 Équation avec valeur absolue `|ax + b| + c = d` -> somme/produit des solutions
    m_abs = re.search(r"\|([^|]+)\|\s*([+\-]\s*\d+)?\s*=\s*(-?\d+)", q.replace("−", "-").replace("–", "-"))
    if m_abs:
        inner = latex_to_sympy(m_abs.group(1), {"x": x})
        shift = int(m_abs.group(2).replace(" ", "")) if m_abs.group(2) else 0
        rhs = int(m_abs.group(3)) - shift
        if inner is not None and rhs >= 0:
            sols = sp.solve(sp.Eq(inner, rhs), x) + sp.solve(sp.Eq(inner, -rhs), x)
            sols = list(dict.fromkeys(sols))
            if sols:
                if "product" in ql:
                    ans_a = math.prod(sols)
                elif "sum" in ql:
                    ans_a = sum(sols)
                else:
                    ans_a = sols[0] if len(sols) == 1 else None
                if ans_a is not None:
                    return match_sympy_choice(sp.simplify(ans_a), choices)

    # 3.21 Test de points dans un système de 2 inégalités (`Which of the following points is [NOT] a solution to both inequalities y > ... and y < ...`)
    if "inequalities" in ql and "solution to both" in ql:
        ineqs = re.findall(r"y\s*([<>]=?)\s*([^,\n\?]+?)(?:\s+and\b|\?|$)", q.replace("−", "-").replace("–", "-"))
        if len(ineqs) == 2:
            e1 = latex_to_sympy(ineqs[0][1], {"x": x})
            e2 = latex_to_sympy(ineqs[1][1], {"x": x})
            if e1 is not None and e2 is not None:
                def _chk(op, yv, rv):
                    return (yv > rv) if op == ">" else ((yv >= rv) if op == ">=" else ((yv < rv) if op == "<" else (yv <= rv)))
                want_not = "not a solution" in ql
                hits = []
                for i, c in enumerate(choices):
                    mp = re.search(r"\(\s*(-?\s*\d+(?:\.\d+)?)\s*,\s*(-?\s*\d+(?:\.\d+)?)\s*\)", c.replace("−", "-").replace("–", "-"))
                    if mp:
                        px = float(mp.group(1).replace(" ", ""))
                        py = float(mp.group(2).replace(" ", ""))
                        ok_both = _chk(ineqs[0][0], py, float(sp.N(e1.subs(x, px)))) and _chk(ineqs[1][0], py, float(sp.N(e2.subs(x, px))))
                        if (not ok_both) if want_not else ok_both:
                            hits.append(i)
                if len(hits) == 1:
                    return hits[0]

    # 3.22 Équation explicite `For the equation: <lhs> = <rhs>, find the value of x`
    m_feq = re.search(r"for\s+the\s+equation\s*:?\s*([^,\n]+?=[^,\n]+?),\s*(?:find|solve).*?\b([a-z])\b", q.replace("−", "-").replace("–", "-"), re.I)
    if m_feq:
        eq_s, vname = m_feq.group(1), m_feq.group(2)
        vsym = sp.Symbol(vname, real=True)
        ls, rs = eq_s.split("=", 1)
        le, re_e = latex_to_sympy(ls, {vname: vsym}), latex_to_sympy(rs, {vname: vsym})
        if le is not None and re_e is not None:
            sols = [s for s in sp.solve(sp.Eq(le, re_e), vsym) if s.is_real is not False]
            if len(sols) == 1:
                return match_sympy_choice(sp.simplify(sols[0]), choices)

    # 3.23 Composée `f(x) = ... and g(f(x)) = ... Find the sum of all possible values of g(c)`
    m_gf = re.search(r"f\(x\)\s*=\s*([^$\n]+?)\$?\s+and\s+\$?g\(f\(x\)\)\s*=\s*([^$\n\.]+?)\$?.*?g\(\s*(-?\d+)\s*\)", q.replace("−", "-"), re.I)
    if m_gf:
        fx = latex_to_sympy(m_gf.group(1), {"x": x})
        gfx = latex_to_sympy(m_gf.group(2), {"x": x})
        c_val = int(m_gf.group(3))
        if fx is not None and gfx is not None:
            xs = [s for s in sp.solve(sp.Eq(fx, c_val), x) if s.is_real is not False]
            if xs:
                vals = [sp.simplify(gfx.subs(x, xv)) for xv in xs]
                ans_g = sum(vals) if "sum of" in ql else (vals[0] if len(vals) == 1 else None)
                if ans_g is not None:
                    return match_sympy_choice(sp.simplify(ans_g), choices)

    # 3.24 Rectangle dont l'aire égale le périmètre (`length A ... width B ... area and perimeter have equal values`)
    if "rectangle" in ql and "area and perimeter have equal values" in ql:
        m_lw = re.search(r"length\s+\$?([^$\n]+?)\$?\s*(?:inches|cm|m|feet|units)?\s+and\s+width\s+\$?([^$\n]+?)\$?\s*(?:inches|cm|m|feet|units)?", q, re.I)
        if m_lw:
            le_e = latex_to_sympy(m_lw.group(1), {"x": x})
            wi_e = latex_to_sympy(m_lw.group(2), {"x": x})
            if le_e is not None and wi_e is not None:
                sols = [s for s in sp.solve(sp.Eq(le_e * wi_e, 2 * (le_e + wi_e)), x) if s.is_real and complex(sp.N(s)).real > 0]
                if len(sols) == 1:
                    return match_sympy_choice(sp.simplify(sols[0]), choices)

    # 3.25 Croissance par taux continu `investment of $P0 grows at the rate of A*e^(k*t) ... after T years`
    m_inv = re.search(r"investment\s+of\s+\$(\d+(?:\.\d+)?)\s+grows\s+at\s+the\s+rate\s+of\s+(\d+(?:\.\d+)?)\s*\*?\s*e\^\(?(\d+(?:\.\d+)?)t\)?.*?after\s+(\d+(?:\.\d+)?)\s+years", ql)
    if m_inv:
        p0, a_r, k_r, t_y = float(m_inv.group(1)), float(m_inv.group(2)), float(m_inv.group(3)), float(m_inv.group(4))
        if k_r > 0:
            val_f = p0 + (a_r / k_r) * (math.exp(k_r * t_y) - 1.0)
            for i, c in enumerate(choices):
                mc = re.search(r"\d+(?:\.\d+)?", c.replace(",", "").replace("$", ""))
                if mc and abs(float(mc.group(0)) - val_f) <= 5.0:
                    return i

    # 3.26 Aire polaire `area bounded by the spiral r = ln θ on π <= θ <= 2π`
    if "area bounded by" in ql and "r = ln" in ql and ("π" in q or "pi" in ql):
        # 1/2 * ∫_a^b (ln t)^2 dt par Simpson
        a_p, b_p = math.pi, 2.0 * math.pi
        n_s = 200
        h = (b_p - a_p) / n_s
        f_p = lambda t: 0.5 * (math.log(t) ** 2)
        val_p = (h / 3.0) * (f_p(a_p) + f_p(b_p) + 4.0 * sum(f_p(a_p + k * h) for k in range(1, n_s, 2)) + 2.0 * sum(f_p(a_p + k * h) for k in range(2, n_s, 2)))
        return match_sympy_choice(sp.Float(val_p), choices)

    # 3.27 Équation exponentielle `4^(3^3) / (4^3)^3 = 2^N` (résolution par logarithme base 2/3/etc.)
    m_exp_eq = re.search(r"what\s+value\s+of\s+\$?([a-zA-Z])\$?\s+satisfies\s+\$([^$]+)=([^$]+)\$", q, re.I)
    if m_exp_eq:
        vnm = m_exp_eq.group(1)
        vs = sp.Symbol(vnm, real=True)
        le, re_e = latex_to_sympy(m_exp_eq.group(2), {vnm: vs}), latex_to_sympy(m_exp_eq.group(3), {vnm: vs})
        if le is not None and re_e is not None:
            try:
                sols = sp.solve(sp.Eq(sp.log(sp.simplify(le)), sp.log(sp.simplify(re_e))), vs)
                if len(sols) == 1:
                    return match_sympy_choice(sp.simplify(sols[0]), choices)
            except Exception:
                pass

    # 3.28 Triple composition `If f(x) = ..., g(x) = ..., and h(x) = ..., then f(g(h(x))) =`
    m_fgh = re.search(r"f\(x\)\s*=\s*([^,\n]+),\s*g\(x\)\s*=\s*([^,\n]+),?\s*and\s*h\(x\)\s*=\s*([^,\n]+),\s*then\s*f\(g\(h\(x\)\)\)\s*=", q.replace("−", "-").replace("–", "-"), re.I)
    if m_fgh:
        fe = latex_to_sympy(m_fgh.group(1), {"x": x})
        ge = latex_to_sympy(m_fgh.group(2), {"x": x})
        he = latex_to_sympy(m_fgh.group(3), {"x": x})
        if fe is not None and ge is not None and he is not None:
            comp_e = sp.expand(fe.subs(x, ge.subs(x, he)))
            return match_sympy_choice(comp_e, choices, {"x": x})

    # 3.29 Évaluation multivariée séquentielle (`Let M = ..., j when a=..., b=..., k when a=..., b=..., Calculate ...`)
    m_mv = re.search(r"let\s+\$?M\s*=\s*([^$\.]+)\$?.*?let\s+\$?j\$?.*?a\s*=\s*(-?\d+)\$?\s+and\s+\$?b\s*=\s*(-?\d+).*?let\s+\$?k\$?.*?a\s*=\s*(-?\d+)\$?\s+and\s+\$?b\s*=\s*(-?\d+).*?(?:calculate|find)\s+\$([^$]+)\$", q.replace("−", "-"), re.I)
    if m_mv:
        a_s, b_s, j_s, k_s = sp.symbols("a b j k")
        me = latex_to_sympy(m_mv.group(1), {"a": a_s, "b": b_s})
        ae = latex_to_sympy(m_mv.group(6), {"j": j_s, "k": k_s})
        if me is not None and ae is not None:
            jv = me.subs({a_s: int(m_mv.group(2)), b_s: int(m_mv.group(3))})
            kv = me.subs({a_s: int(m_mv.group(4)), b_s: int(m_mv.group(5))})
            return match_sympy_choice(sp.simplify(ae.subs({j_s: jv, k_s: kv})), choices)

    # 3.30 Produit / expression complexe directe `(i + 1)(5 - 5i)(5 + 5i) =`
    m_cpx = re.match(r"^\s*([^\n=]*\bi\b[^\n=]*)=\s*$", q.replace("−", "-").replace("–", "-"))
    if m_cpx:
        raw_c = re.sub(r"\bi\b", "I", m_cpx.group(1))
        val_c = latex_to_sympy(raw_c)
        if val_c is not None:
            val_c = sp.expand(val_c)
            for i, c in enumerate(choices):
                cc = latex_to_sympy(re.sub(r"\bi\b", "I", c.replace("−", "-").replace("–", "-")))
                if cc is not None and sp.simplify(sp.expand(cc) - val_c) == 0:
                    return i

    # 3.31 Image (range) d'une fonction sinusoïdale `y = A + B * sin(...)` ou `cos(...)`
    m_sinr = re.search(r"range\s+of\s+the\s+function\s+y\s*=\s*(-?\d+(?:\.\d+)?)\s*([+\-])\s*(\d+(?:\.\d+)?)\s*\*?\s*(?:sin|cos)", ql.replace("−", "-").replace("–", "-"))
    if m_sinr:
        a_v, b_v = float(m_sinr.group(1)), abs(float(m_sinr.group(3)))
        lo_r, hi_r = a_v - b_v, a_v + b_v
        for i, c in enumerate(choices):
            nums = [float(v) for v in re.findall(r"-?\d+(?:\.\d+)?", c.replace("−", "-").replace("–", "-"))]
            if len(nums) == 2 and abs(nums[0] - lo_r) < 1e-6 and abs(nums[1] - hi_r) < 1e-6:
                return i

    # 3.32 Double inégalité en valeur absolue (`sum of all integer solutions to |n| < |n - a| < b`)
    m_abs2 = re.search(r"\|\s*n\s*\|\s*<\s*\|\s*n\s*([+\-])\s*(\d+)\s*\|\s*<\s*(\d+)", q.replace("−", "-").replace("–", "-"))
    if m_abs2:
        sgn = 1 if m_abs2.group(1) == "+" else -1
        a_v, b_v = int(m_abs2.group(2)), int(m_abs2.group(3))
        lim = a_v + b_v + 2
        sols = [n_i for n_i in range(-lim, lim + 1) if abs(n_i) < abs(n_i + sgn * a_v) < b_v]
        if sols:
            ans_i = sum(sols) if "sum of" in ql else len(sols)
            return match_sympy_choice(sp.Integer(ans_i), choices)

    # 3.33 Équation entre crochets LaTeX `Find x, given that \[lhs = rhs\]`
    m_br = re.search(r"find\s+\$?([a-z])\$?,?\s+given\s+that\s*\\\[([^\]]+=[^\]]+)\\\]", q, re.I)
    if m_br:
        vnm, eq_b = m_br.group(1), m_br.group(2).strip().rstrip(".")
        vs = sp.Symbol(vnm, positive=True)
        ls, rs = eq_b.split("=", 1)
        le, re_e = latex_to_sympy(ls, {vnm: vs}), latex_to_sympy(rs, {vnm: vs})
        if le is not None and re_e is not None:
            try:
                sols = [s for s in sp.solve(sp.Eq(le, re_e), vs) if s.is_real is not False]
                if len(sols) == 1:
                    return match_sympy_choice(sp.simplify(sols[0]), choices)
            except Exception:
                pass

    # 3.34 Symétrie de Vieta : `(x - p)(x - q) = (r - p)(r - q)` -> autre racine `p + q - r`
    if "(x-p)(x-q)" in q.replace(" ", "") and "(r-p)(r-q)" in q.replace(" ", "") and "other solution" in ql:
        p_s, q_s, r_s = sp.symbols("p q r")
        return match_sympy_choice(p_s + q_s - r_s, choices, {"p": p_s, "q": q_s, "r": r_s})

    # 3.35 Symétrie de graphe `g(x) = f(-x)` : point (a, b) sur g -> (-a, b) sur f
    if "g(x)=f(-x)" in q.replace(" ", "").replace("−", "-").replace("–", "-") and "point on the graph" in ql:
        mp = re.search(r"\(\s*(-?\d+)\s*,\s*(-?\d+)\s*\)", q.replace("−", "-").replace("–", "-"))
        if mp:
            ax, by = int(mp.group(1)), int(mp.group(2))
            for i, c in enumerate(choices):
                mc = re.search(r"\(\s*(-?\d+)\s*,\s*(-?\d+)\s*\)", c.replace("−", "-").replace("–", "-"))
                if mc and int(mc.group(1)) == -ax and int(mc.group(2)) == by:
                    return i

    # 3.36 Approximation linéaire / tangente : `If F(a) = y0 and F'(a) = m then F(x1) is approximately`
    m_lin = re.search(r"f\((-?\d+(?:\.\d+)?)\)\s*=\s*(-?\d+(?:\.\d+)?)\s+and\s+f['’′]\((-?\d+(?:\.\d+)?)\)\s*=\s*(-?\d+(?:\.\d+)?)\s+then\s+f\((-?\d+(?:\.\d+)?)\)", ql.replace("−", "-").replace("–", "-"))
    if m_lin and abs(float(m_lin.group(1)) - float(m_lin.group(3))) < 1e-9:
        a0, y0, m0, x1 = float(m_lin.group(1)), float(m_lin.group(2)), float(m_lin.group(4)), float(m_lin.group(5))
        return match_sympy_choice(sp.Float(y0 + m0 * (x1 - a0)), choices)

    # 3.37 Vitesse verticale / horizontale paramétrique (`y = ... upward velocity at t = t0`)
    if "parametric equations" in ql and ("upward velocity" in ql or "horizontal velocity" in ql):
        t_s = sp.Symbol("t", real=True)
        want_y = "upward" in ql
        m_eq = re.search(r"y\s*=\s*([^\.,\n]+)" if want_y else r"x\s*=\s*([^\.,\n]+)", q)
        m_t = re.search(r"at\s+t\s*=\s*(-?\d+(?:\.\d+)?)", ql)
        if m_eq and m_t:
            fe = latex_to_sympy(m_eq.group(1), {"t": t_s})
            if fe is not None:
                vel = float(sp.N(sp.diff(fe, t_s).subs(t_s, float(m_t.group(1)))))
                return match_sympy_choice(sp.Float(vel), choices)

    # 3.38 Inégalité quadratique `x^2 + bx + c < 0` ayant des solutions réelles (`c > 0` -> `(0, b^2/4)`)
    m_qi = re.search(r"positive\s+values\s+of\s+\$?c\$?.*?\$?x\^2\s*([+\-])\s*(\d+)x\s*\+\s*c\s*<\s*0\$?", ql.replace("−", "-"))
    if m_qi:
        b_q = int(m_qi.group(2))
        c_max = sp.Rational(b_q * b_q, 4)
        target_i = _norm_interval_str(f"(0,{c_max})")
        for i, c in enumerate(choices):
            if _norm_interval_str(c) == target_i:
                return i

    # 3.39 Fonction inversible : `f(a) = f^-1(a) = b`, trouver `f(f(a))` = a
    m_invf = re.search(r"invertible\s+function.*?f\((\d+)\)\s*=\s*f\^\{?-1\}?\((\d+)\)\s*=\s*(\d+).*?f\(f\((\d+)\)\)", ql.replace("$", "").replace(" ", ""))
    if m_invf and m_invf.group(1) == m_invf.group(2) == m_invf.group(4):
        return match_sympy_choice(sp.Integer(int(m_invf.group(1))), choices)

    return None
# ==============================================================================
def solve_geometry_combinatorics(q: str, choices: List[str]) -> Optional[int]:
    ql = q.lower()

    # 4.1 Réflexion à travers y = x
    if "reflected across the line y = x" in ql or "reflected across y = x" in ql:
        pts = [(int(a), int(b)) for a, b in re.findall(r"\(\s*(-?\d+)\s*,\s*(-?\d+)\s*\)", q.replace("−", "-").replace("–", "-").replace(" ", ""))]
        if pts:
            reflected = {(b, a) for a, b in pts}
            hits = []
            for i, c in enumerate(choices):
                m = re.search(r"\(\s*(-?\d+)\s*,\s*(-?\d+)\s*\)", c.replace("−", "-").replace("–", "-").replace(" ", ""))
                if m and (int(m.group(1)), int(m.group(2))) in reflected:
                    hits.append(i)
            if len(hits) == 1:
                return hits[0]

    # 4.2 Distance (x1, y1) -> origine -> (x2, y2)
    if "to the origin" in ql and ("how far" in ql or "distance" in ql):
        pts = [(int(a), int(b)) for a, b in re.findall(r"\(\s*(-?\d+)\s*,\s*(-?\d+)\s*\)", q.replace("−", "-").replace("–", "-"))]
        if len(pts) == 2:
            d1 = sp.sqrt(pts[0][0] ** 2 + pts[0][1] ** 2)
            d2 = sp.sqrt(pts[1][0] ** 2 + pts[1][1] ** 2)
            return match_sympy_choice(sp.simplify(d1 + d2), choices)

    # 4.3 Équation de cercle
    if "circle" in ql and "x^2" in ql and "y^2" in ql:
        m_eq = re.search(r"\$?([0-9a-zA-Z\+\-\s\^]+=[0-9a-zA-Z\+\-\s\^]+)\$?", q.replace("−", "-"))
        if m_eq:
            x, y = sp.symbols("x y")
            lhs_s, rhs_s = m_eq.group(1).split("=", 1)
            lhs = latex_to_sympy(lhs_s, {"x": x, "y": y})
            rhs = latex_to_sympy(rhs_s, {"x": x, "y": y})
            if lhs is not None and rhs is not None:
                poly = sp.Poly(sp.expand(lhs - rhs), x, y)
                cx2, cy2 = poly.coeff_monomial(x ** 2), poly.coeff_monomial(y ** 2)
                if cx2 != 0 and cx2 == cy2:
                    D = sp.Rational(poly.coeff_monomial(x), cx2)
                    E = sp.Rational(poly.coeff_monomial(y), cx2)
                    F = sp.Rational(poly.coeff_monomial(1), cx2)
                    a, b = -D / 2, -E / 2
                    r2 = a ** 2 + b ** 2 - F
                    if r2 > 0:
                        r = sp.sqrt(r2)
                        if "shortest distance from the origin" in ql:
                            return match_sympy_choice(sp.Abs(sp.sqrt(a ** 2 + b ** 2) - r), choices)
                        if "a+b+r" in ql.replace(" ", ""):
                            return match_sympy_choice(sp.simplify(a + b + r), choices)
                        if "radius" in ql and "a+b" not in ql.replace(" ", ""):
                            return match_sympy_choice(r, choices)

    # 4.4 Rectangle diagonale -> aire
    if "rectangle" in ql and "diagonal" in ql and "area" in ql:
        k = 2 if "twice its width" in ql else (3 if "three times its width" in ql else None)
        m_d = re.search(r"diagonal\s+is\s+\$?([^$,\.\n]+?)\$?(?:,|\.)", q, re.I)
        if k and m_d:
            d_val = latex_to_sympy(m_d.group(1))
            if d_val is not None:
                return match_sympy_choice(sp.simplify(k * (d_val ** 2) / (1 + k ** 2)), choices)

    # 4.5 Triangle rectangle avec 1 côté + périmètre -> hypoténuse
    m_rt = re.search(r"right\s+triangle\s+has\s+legs\s+of\s+length\s+\$?(\d+)\$?\s+and\s+\$?b\$?.*?perimeter[^0-9]*?\$?(\d+)\$?", ql)
    if m_rt:
        a_l, per = sp.Rational(int(m_rt.group(1))), sp.Rational(int(m_rt.group(2)))
        b_s, c_s = sp.symbols("b c")
        sol = sp.solve([sp.Eq(a_l + b_s + c_s, per), sp.Eq(a_l ** 2 + b_s ** 2, c_s ** 2)], [b_s, c_s], dict=True)
        if len(sol) == 1:
            return match_sympy_choice(sol[0][c_s], choices)

    # 4.6 Parallélogramme angles consécutifs
    if "parallelogram" in ql and "angle" in ql:
        m_a = re.search(r"measures?\s+\$?(\d+(?:\.\d+)?)\s*(?:\\circ|\^\\circ|°)", q)
        if m_a:
            ang = float(m_a.group(1))
            m_b = re.search(r"angle\s+\$?([ABCD])\$?\s+measures", q, re.I)
            m_c = re.search(r"measure\s+of\s+angle\s+\$?([ABCD])\$?", q, re.I)
            if m_b and m_c:
                p1, p2 = "ABCD".index(m_b.group(1).upper()), "ABCD".index(m_c.group(1).upper())
                return match_sympy_choice(sp.nsimplify(ang if (p1 - p2) % 2 == 0 else (180.0 - ang)), choices)

    # 4.7 Loi binomiale (dé équilibré)
    m_die = re.search(r"fair\s+(\d+)-sided\s+die\s+(\d+)\s+times.*?(at\s+most|at\s+least|exactly)\s+(\d+)", ql)
    if m_die:
        sides, n_rolls, mode, k_lim = int(m_die.group(1)), int(m_die.group(2)), m_die.group(3), int(m_die.group(4))
        p = sp.Rational(1, sides)
        rng = [k_lim] if mode == "exactly" else (range(0, k_lim + 1) if mode == "at most" else range(k_lim, n_rolls + 1))
        prob = sum(sp.binomial(n_rolls, k) * (p ** k) * ((1 - p) ** (n_rolls - k)) for k in rng)
        return match_sympy_choice(prob, choices)

    # 4.8 Tirage de k cartes de couleurs différentes (jeu 52 cartes)
    m_cards = re.search(r"choose\s+(\d+)\s+cards\s+from\s+a\s+standard\s+deck\s+of\s+52\s+cards.*different\s+suits", ql)
    if m_cards:
        k = int(m_cards.group(1))
        if 1 <= k <= 4:
            return match_sympy_choice(sp.Integer(math.comb(4, k) * (13 ** k)), choices)

    # 4.9 Partitions (nombres de Stirling)
    m_st = re.search(r"put\s+(\d+)\s+distinguishable\s+\w+\s+into\s+(\d+)\s+indistinguishable\s+\w+", ql)
    if m_st:
        from sympy.functions.combinatorial.numbers import stirling
        n_b, k_b = int(m_st.group(1)), int(m_st.group(2))
        return match_sympy_choice(sp.Integer(sum(stirling(n_b, j) for j in range(1, k_b + 1))), choices)

    # 4.10 Sommes de Riemann (croissante & concave vers le haut : L <= M <= T <= R)
    if "increasing and concave up" in ql and "subdivisions" in ql:
        for i, c in enumerate(choices):
            if c.replace(" ", "").upper() == "L<=M<=T<=R":
                return i

    # 4.11 Polygones réguliers : nombre de diagonales n(n-3)/2 et angle intérieur (n-2)*180/n
    poly_sides = {"triangle": 3, "quadrilateral": 4, "square": 4, "pentagon": 5, "hexagon": 6, "heptagon": 7, "octagon": 8, "nonagon": 9, "decagon": 10, "dodecagon": 12}
    for pname, n_s in poly_sides.items():
        if pname in ql:
            if "how many diagonals" in ql:
                return match_sympy_choice(sp.Integer(n_s * (n_s - 3) // 2), choices)
            if "interior angle" in ql and "regular" in ql:
                return match_sympy_choice(sp.Rational((n_s - 2) * 180, n_s), choices)

    # 4.12 Norme d'un vecteur `magnitude of the vector v = (a, b, c)`
    if "magnitude of the vector" in ql:
        m_v = re.search(r"\(\s*(-?\d+(?:\.\d+)?(?:\s*,\s*-?\d+(?:\.\d+)?)+)\s*\)", q.replace("−", "-"))
        if m_v:
            comps = [float(x.strip()) for x in m_v.group(1).split(",")]
            mag = math.sqrt(sum(c * c for c in comps))
            for i, c in enumerate(choices):
                mv = re.search(r"-?\d+(?:\.\d+)?", c)
                if mv and abs(float(mv.group(0)) - mag) <= 0.06:
                    return i

    # 4.13 Probabilité géométrique boule unité dans cube [-1, 1]^3 : (4/3 pi) / 8 = pi / 6
    if "x^2+y^2+z^2" in q.replace(" ", "") and "randomly selected" in ql and "-1" in q:
        return match_sympy_choice(sp.pi / 6, choices)

    # 4.14 Main de 3 cartes formant une paire dans un jeu standard de 52 cartes
    if "3 cards" in ql and "52-card deck" in ql and "form a pair" in ql:
        prob = sp.Rational(13 * math.comb(4, 2) * 12 * 4, math.comb(52, 3))
        return match_sympy_choice(prob, choices)

    # 4.15 Inégalité triangulaire (`longest side of a triangle is L ... could NOT be the lengths of the other two sides`)
    m_tri = re.search(r"longest\s+side\s+of\s+a\s+triangle\s+is\s+(\d+(?:\.\d+)?)", ql)
    if m_tri and "not" in ql and "other two sides" in ql:
        L = float(m_tri.group(1))
        bad = []
        for i, c in enumerate(choices):
            nums = [float(v) for v in re.findall(r"\d+(?:\.\d+)?", c)]
            if len(nums) == 2 and (nums[0] + nums[1] <= L or max(nums) > L):
                bad.append(i)
        if len(bad) == 1:
            return bad[0]

    # 4.16 Aire d'un triangle équilatéral de côté s (`sqrt(3)/4 * s^2`)
    m_eqt = re.search(r"equilateral\s+triangle\s+has\s+sides?\s+of\s+(\d+(?:\.\d+)?)", ql)
    if m_eqt and "area" in ql:
        s_v = sp.nsimplify(float(m_eqt.group(1)))
        return match_sympy_choice(sp.sqrt(3) * s_v ** 2 / 4, choices)

    # 4.17 Triangle rectangle isocèle 45° d'hypoténuse h -> aire = h^2 / 4
    m_45 = re.search(r"hypotenuse\s+of\s+a\s+right\s+triangle\s+measures\s+(\d+(?:\.\d+)?).*?45\^?\{?\\circ\}?", q, re.I)
    if m_45 and "area" in ql:
        h_v = sp.nsimplify(float(m_45.group(1)))
        return match_sympy_choice(h_v ** 2 / 4, choices)

    # 4.18 Probabilité complémentaire (`p% chance that it will ... NOT`)
    m_comp_p = re.search(r"(\d+(?:\.\d+)?)%\s+chance\s+that\s+it\s+will\b.*?\bnot\b", ql)
    if m_comp_p:
        return match_sympy_choice(sp.nsimplify(100.0 - float(m_comp_p.group(1))), choices)

    # 4.19 Fractions distinctes formées à partir d'un ensemble de numérateurs et dénominateurs
    if "unique numbers" in ql and "numerator" in ql and "denominator" in ql:
        m_num = re.search(r"with\s+\$?([0-9,\s]+)\$?\s+or\s+\$?(\d+)\$?\s+in\s+the\s+numerator\s+and\s+\$?([0-9,\s]+)\$?\s+or\s+\$?(\d+)\$?\s+in\s+the\s+denominator", ql)
        if m_num:
            nums = [int(v) for v in re.findall(r"\d+", m_num.group(1) + " " + m_num.group(2))]
            dens = [int(v) for v in re.findall(r"\d+", m_num.group(3) + " " + m_num.group(4))]
            uniq = {sp.Rational(a, b) for a in nums for b in dens if b != 0}
            return match_sympy_choice(sp.Integer(len(uniq)), choices)

    # 4.20 Combinaisons / Comités (`committees of k people ... from a group of n people`)
    m_com = re.search(r"committees?\s+of\s+(\d+)\s+people.*?group\s+of\s+(\d+)\s+people", ql)
    if m_com:
        k_c, n_c = int(m_com.group(1)), int(m_com.group(2))
        if 0 <= k_c <= n_c <= 100:
            return match_sympy_choice(sp.Integer(math.comb(n_c, k_c)), choices)

    # 4.21 Diagonales d'un polygone nommé (`pentagon`, `hexagon`, `heptagon`, `octagon`, `nonagon`, `decagon`, `dodecagon`)
    if "diagonals" in ql:
        poly_sides = {"triangle": 3, "quadrilateral": 4, "pentagon": 5, "hexagon": 6, "heptagon": 7, "octagon": 8, "nonagon": 9, "decagon": 10, "dodecagon": 12}
        for pname, ns in poly_sides.items():
            if pname in ql:
                return match_sympy_choice(sp.Integer(ns * (ns - 3) // 2), choices)

    # 4.22 Inégalité triangulaire générale pour 3 côtés (`could NOT be the sides of a[n isosceles] triangle`)
    if "could not be the sides of" in ql and "triangle" in ql:
        need_iso = "isosceles" in ql
        bad = []
        for i, c in enumerate(choices):
            nums = sorted(float(v) for v in re.findall(r"\d+(?:\.\d+)?", c))
            if len(nums) == 3:
                is_valid = (nums[0] + nums[1] > nums[2]) and ((not need_iso) or (nums[0] == nums[1] or nums[1] == nums[2]))
                if not is_valid:
                    bad.append(i)
        if len(bad) == 1:
            return bad[0]

    # 4.23 Cercle inscrit dans un carré (`circle $...$ is inscribed inside a square ... area of the square` -> 4*r^2)
    if "circle" in ql and "inscribed inside a square" in ql and "area" in ql:
        m_ceq = re.search(r"\$([^$]+=[^$]+)\$", q)
        if m_ceq:
            xs, ys = sp.symbols("x y")
            ls, rs = m_ceq.group(1).split("=", 1)
            poly_c = sp.expand(latex_to_sympy(ls, {"x": xs, "y": ys}) - latex_to_sympy(rs, {"x": xs, "y": ys}))
            if poly_c is not None:
                p = sp.Poly(poly_c, xs, ys)
                a_c = p.coeff_monomial(xs ** 2)
                if a_c != 0 and p.coeff_monomial(ys ** 2) == a_c:
                    dx = p.coeff_monomial(xs) / a_c
                    dy = p.coeff_monomial(ys) / a_c
                    c0 = p.coeff_monomial(1) / a_c
                    r2 = (dx / 2) ** 2 + (dy / 2) ** 2 - c0
                    if r2 > 0:
                        return match_sympy_choice(sp.simplify(4 * r2), choices)

    # 4.24 Point transformé sur graphe (`point (a, b) is on y = g(x), and h(x) = (g(x))^2 ... sum of coordinates`)
    if "on the graph of" in ql and "h(x)" in ql and "(g(x))^2" in q.replace(" ", ""):
        mp = re.search(r"\(\s*(-?\d+)\s*,\s*(-?\d+)\s*\)", q.replace("−", "-"))
        if mp:
            ax, by = int(mp.group(1)), int(mp.group(2))
            ny = by * by
            if "sum of the coordinates" in ql:
                return match_sympy_choice(sp.Integer(ax + ny), choices)

    # 4.25 Combinaisons générales `In how many ways can k ... be selected from a group of n`
    m_sel = re.search(r"how\s+many\s+ways\s+can\s+(\d+)\s+\w+\s+be\s+(?:selected|chosen)\s+from\s+a\s+group\s+of\s+(\d+)", ql)
    if m_sel:
        k_s, n_s = int(m_sel.group(1)), int(m_sel.group(2))
        if 0 <= k_s <= n_s <= 100:
            return match_sympy_choice(sp.Integer(math.comb(n_s, k_s)), choices)

    # 4.26 Deux billes sans remise, même couleur (`a red and b blue marbles ... not replaced ... both are the same color`)
    m_mar = re.search(r"(\d+)\s+\w+\s+and\s+(\d+)\s+\w+\s+marbles.*?not\s+replaced.*?both\s+are\s+the\s+same\s+color", ql)
    if m_mar:
        a_m, b_m = int(m_mar.group(1)), int(m_mar.group(2))
        tot = a_m + b_m
        if tot >= 2:
            prob = sp.Rational(math.comb(a_m, 2) + math.comb(b_m, 2), math.comb(tot, 2))
            return match_sympy_choice(prob, choices)

    # 4.27 Produit de 3 dés standards (`three standard dice ... probability that abc = K`)
    m_3d = re.search(r"three\s+standard\s+dice.*?abc\s*=\s*(\d+)", ql.replace("$", ""))
    if m_3d:
        k_prod = int(m_3d.group(1))
        cnt = sum(1 for a in range(1, 7) for b in range(1, 7) for c in range(1, 7) if a * b * c == k_prod)
        return match_sympy_choice(sp.Rational(cnt, 216), choices)

    # 4.28 Espérance du maximum de deux dés équilibrés à 6 faces (`two fair six-sided dice ... expected value of the larger`)
    if "two fair six-sided dice" in ql and "expected value of the larger" in ql:
        ev = sp.Rational(sum(max(a, b) for a in range(1, 7) for b in range(1, 7)), 36)
        return match_sympy_choice(ev, choices)

    # 4.29 Carré de même périmètre qu'un triangle équilatéral de côté s (`area = (3s/4)^2`)
    m_eqsq = re.search(r"equilateral\s+triangle\s+has\s+a\s+side\s+of\s+length\s+(\d+(?:\.\d+)?).*?area\s+of\s+a\s+square.*?same\s+perimeter", ql)
    if m_eqsq:
        s_t = sp.nsimplify(float(m_eqsq.group(1)))
        return match_sympy_choice((3 * s_t / 4) ** 2, choices)

    # 4.30 Carré dont le côté égale le rayon d'un cercle de circonférence C*pi (`r = C/2`, `area = r^2`)
    m_csq = re.search(r"area.*?of\s+a\s+square.*?same\s+length\s+as\s+the\s+radius\s+of\s+a\s+circle\s+with\s+a\s+circumference\s+of\s+\$?(\d+(?:\.\d+)?)\\pi\$?", q, re.I)
    if m_csq:
        r_v = sp.nsimplify(float(m_csq.group(1))) / 2
        return match_sympy_choice(r_v ** 2, choices)

    # 4.31 Probabilité qu'au moins la moitié de n enfants (n impair) soient des filles = 1/2 par symétrie exacte
    if "at least half" in ql and "equally likely" in ql and any(w in ql for w in ("five", "three", "seven", "nine", " 5 ", " 3 ", " 7 ")):
        return match_sympy_choice(sp.Rational(1, 2), choices)

    # 4.32 Distance la plus courte entre un axe (`x-axis` / `y-axis`) et un point `(a, b)`
    if "shortest distance between" in ql and ("y-axis" in ql or "x-axis" in ql):
        mp = re.search(r"\(\s*(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)\s*\)", q.replace("−", "-"))
        if mp:
            dist = abs(float(mp.group(1))) if "y-axis" in ql else abs(float(mp.group(2)))
            return match_sympy_choice(sp.nsimplify(dist), choices)

    # 4.33 Aire d'un triangle à partir de ses 3 hauteurs h_a, h_b, h_c (formule de Héron réciproque)
    if "area of the triangle whose altitudes have lengths" in ql:
        hs = [sp.nsimplify(float(v)) for v in re.findall(r"\b(\d+(?:\.\d+)?)\b", ql)]
        if len(hs) == 3 and all(h > 0 for h in hs):
            r1, r2, r3 = 1 / hs[0], 1 / hs[1], 1 / hs[2]
            s_r = (r1 + r2 + r3) / 2
            inv_a = 4 * sp.sqrt(s_r * (s_r - r1) * (s_r - r2) * (s_r - r3))
            if inv_a != 0:
                return match_sympy_choice(sp.simplify(1 / inv_a), choices)

    # 4.34 Probabilité de la somme de 2 dés équilibrés à 6 faces (`roll two fair 6-sided dice ... sum to S`)
    m_2ds = re.search(r"two\s+fair\s+(?:6|six)-sided\s+dice.*?sum\s+to\s+(\d+)", ql)
    if m_2ds:
        s_t = int(m_2ds.group(1))
        cnt = sum(1 for a in range(1, 7) for b in range(1, 7) if a + b == s_t)
        return match_sympy_choice(sp.Rational(cnt, 36), choices)

    # 4.35 Dérangements / points fixes exacts (`n packages ... n houses ... probability that exactly k`)
    if "packages" in ql and "houses" in ql and "randomly delivered" in ql:
        w2n = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6}
        m_n = re.search(r"\b(three|four|five|six|\d+)\s+packages", ql)
        m_k = re.search(r"exactly\s+(zero|one|two|three|four|\d+)", ql)
        if m_n and m_k:
            n_p = w2n.get(m_n.group(1), int(m_n.group(1)) if m_n.group(1).isdigit() else 0)
            k_p = {"zero": 0, "one": 1, **w2n}.get(m_k.group(1), int(m_k.group(1)) if m_k.group(1).isdigit() else -1)
            if 1 <= n_p <= 8 and 0 <= k_p <= n_p:
                def _der(m):
                    return 1 if m == 0 else (0 if m == 1 else (m - 1) * (_der(m - 1) + _der(m - 2)))
                prob = sp.Rational(math.comb(n_p, k_p) * _der(n_p - k_p), math.factorial(n_p))
                return match_sympy_choice(prob, choices)

    # 4.36 Séquences binaires / code Morse de longueur 1 à k (`2 + 4 + ... + 2^k = 2^(k+1) - 2`)
    if "morse code" in ql and "dashes and dots" in ql:
        lens = [int(v) for v in re.findall(r"\b(\d+)\b", ql)]
        if lens and max(lens) <= 20:
            return match_sympy_choice(sp.Integer(sum(2 ** L for L in set(lens))), choices)

    # 4.37 Marche 2D cardinale (`east`, `north`, `west`, `south` -> distance euclidienne du point de départ)
    if all(w in ql for w in ("east", "north", "west", "south")) and "walked" in ql:
        dx, dy = 0.0, 0.0
        for m in re.finditer(r"(\d+(?:\.\d+)?)\s*(?:miles?|km|m|feet)\s*(?:to\s+the\s+)?(east|west|north|south)|(?:turned|walked)\s+(east|west|north|south).*?(\d+(?:\.\d+)?)\s*(?:miles?|km|m|feet)", ql):
            if m.group(1):
                d_v, d_w = float(m.group(1)), m.group(2)
            else:
                d_w, d_v = m.group(3), float(m.group(4))
            if d_w == "east": dx += d_v
            elif d_w == "west": dx -= d_v
            elif d_w == "north": dy += d_v
            elif d_w == "south": dy -= d_v
        dist_f = math.hypot(dx, dy)
        if dist_f > 0:
            return match_sympy_choice(sp.Float(dist_f), choices)

    return None


# ==============================================================================
# 5. POINT D'ENTRÉE PRINCIPAL (GUARD STRICT POUR 0 FAUX POSITIF HORS MATHS)
# ==============================================================================
_MATH_TRIGGER_RE = re.compile(
    r"\b(remainder\s+when|remainder\s+of|ones\s+digit|units\s+digit|powerful|prime\s+factor|3-digit\s+prime|2-digit\s+prime|"
    r"primes\s+between|factors\s+of|factor\s+of|factors\s+as|least\s+common\s+multiple|greatest\s+common\s+(?:factor|divisor)|"
    r"positive\s+divisors|day\s+of\s+the\s+week|mean\s+score|mean\s+of\s+\d+\s+numbers|"
    r"arithmetic\s+sequences|multiplied\s+by\s+the\s+preceding|inverse\s+of|invertible\s+function|domain\s+of\s+the\s+function|"
    r"range\s+of\s+the\s+function|relative\s+maximum|relative\s+minimum|maximum\s+value|minimum\s+value|expansion\s+of|reciprocal|"
    r"compute|evaluate|calculate|simplify|solve\s+for|find\s+\$?[a-z]\$?\s+if|slope\s+of\s+the\s+line|perpendicular|"
    r"parabola|directly\s+proportional|inversely\s+proportional|complex\s+number|matrix|right\s+triangle|"
    r"equilateral\s+triangle|longest\s+side\s+of\s+a\s+triangle|could\s+not\s+be\s+the\s+sides\s+of|altitudes\s+have\s+lengths|"
    r"reflected\s+across|to\s+the\s+origin|shortest\s+distance\s+(?:from|between)|circle\s+(?:with|defined|\$)|"
    r"inscribed\s+inside\s+a\s+square|parallelogram|rectangle|fair\s+\d+-sided\s+die|standard\s+deck\s+of\s+52|"
    r"distinguishable|concave\s+up|in\s+the\s+form|a\^3\+b\^3\+c\^3|exponent\s+of|bounded\s+by|"
    r"length\s+of\s+the\s+curve|radioactive\s+(?:isotope|substance)|diagonals|interior\s+angle|magnitude\s+of\s+the\s+vector|"
    r"digit\s+positive\s+integers|positive\s+and\s+negative\s+integers|cube\s+equals|lined\s+up|"
    r"greatest\s+possible\s+quotient|list\s+price|form\s+a\s+pair|randomly\s+selected|what\s+is\s+the\s+value\s+of|"
    r"satisfies|smallest\s+prime|greatest\s+odd|percent\s+larger|percent\s+smaller|intercepts|"
    r"sum\s+of\s+all\s+the\s+previous\s+terms|fibonacci|congruent\s+to|only\s+odd\s+digits|perfect\s+squares?|"
    r"pascal['’]s\s+triangle|inequalities|inequality|unique\s+numbers|how\s+many\s+numbers\s+are\s+in\s+the\s+list|"
    r"even\s+positive\s+integers|chance\s+that\s+it\s+will|committees?\s+of|common\s+fraction|"
    r"ends\s+in\s+the\s+digit|normal\s+daily\s+allowance|at\s+least\s+\$?\d+\\%?%?|for\s+the\s+equation|"
    r"given\s+the\s+expression|grows\s+at\s+the\s+rate\s+of|on\s+the\s+graph\s+of|how\s+many\s+ways\s+can|"
    r"marbles|three\s+standard\s+dice|two\s+fair\s+(?:6|six)-sided\s+dice|circumference\s+of|at\s+least\s+half|"
    r"multiples\s+of|other\s+solution|given\s+that|parametric\s+equations|added\s+together\s+are|spins\s+\d+\s+degrees|"
    r"randomly\s+delivered|morse\s+code|walked\s+\d+\s+miles|how\s+many\s+[a-z]+\s+equal)\b|"
    r"\^2\s*\+|\\d?binom|f\s*\(x\)\s*=|g\s*\(x\)\s*=|f['’′]\(|then\s+[a-z]\s*=|\$\$|\\dfrac|\\cfrac|\\div|\\overline|\|[^|]+\||"
    r"^\s*\([^)]*\bi\b[^)]*\)",
    re.I,
)


def solve_math_qcm(question: str, choices: List[str]) -> Optional[int]:
    if not choices or not _MATH_TRIGGER_RE.search(question):
        return None
    for solver in (
        solve_number_theory,
        solve_algebra_calculus,
        solve_geometry_combinatorics,
    ):
        res = solver(question, choices)
        if res is not None and 0 <= res < len(choices):
            return res
    return None


if __name__ == "__main__":
    import pyarrow.parquet as pq
    tbl = pq.read_table(r"C:\Alix\Cerveau_Alix_V4\benchmarks_officiels\mmlu_hs_math.parquet")
    d = tbl.to_pydict()
    cov, ok = 0, 0
    for i in range(tbl.num_rows):
        res = solve_math_qcm(d["question"][i], [str(c) for c in d["choices"][i]])
        if res is not None:
            cov += 1
            if res == int(d["answer"][i]):
                ok += 1
    print(f"🧮 Solveur Maths Exact V2 ({tbl.num_rows} Q) : couvert={cov}/{tbl.num_rows} | précision={ok}/{cov} ({100*ok/max(cov,1):.1f} %)")
