#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  alix_langage_ir.py — V26.0 : LE LANGAGE UNIFIÉ D'ALIX (ALIX-IR v1.0)
================================================================================
  Séparation stricte des pouvoirs (Architecture Souveraine Christian Duguay) :
    1. Le Traducteur (Phi-4-mini sur NPU) ne RÉSOUT RIEN et ne CALCULE RIEN.
       Son UNIQUE rôle : comprendre la phrase humaine (FR/EN) et la traduire en
       une fiche déclarative pure `Alix-IR` (objets, faits, relations, objectif).
    2. Ce module (`executer_alix_ir`) est le COMPILATEUR & EXÉCUTEUR DÉTERMINISTE
       d'Alix (0 LLM, 0 hallucination) : il lit la fiche `Alix-IR`, choisit les
       lois mathématiques/physiques/logiques appropriées, route vers les organes
       du Bus Unifié et PROUVE la réponse exacte.

  8 DOMAINES CANONIQUES D'ALIX-IR v1.0 :
    1. ARITHMETIQUE_ALGEBRE  : variables, bases positionnelles `base("17", b)`,
                               divisibilité polynomiale exacte, équations SymPy,
                               recherches entières bornées.
    2. GEOMETRIE_2D          : chaînes colinéaires, points, réflexions, milieux,
                               barycentres, aires exactes par coordonnées affines
                               rationnelles + formule du lacet (Shoelace).
    3. PHYSIQUE_MECANIQUE    : collisions élastiques/inélastiques 1D & 2D par
                               géométrie exacte des normales de contact + SymPy,
                               lois de conservation & cinématique symbolique.
    4. LOGIQUE_LMH           : Logique Modale Hybride v2/v3 (Ring-0 T1-T7, R1-R11).
    5. CONTRAINTES_SMT       : Hadès CDCL(T) / SMT / contraintes booléennes & IDL.
    6. OPTIMISATION_LP       : Poséidon Simplexe Révisé (`max/min c·x, A·x <= b`).
    7. CAUSALITE_SIGNEE      : Moteur Déductif Causal v10 + propagation signée (+/-).
    8. CHIMIE_STOICHIOMETRIE : Équilibrage & conservation atomique exacte.
================================================================================
"""
from __future__ import annotations

import json
import math
import re
import sys
import time
from fractions import Fraction
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import sympy as sp

CERVEAU_DIR = Path(r"C:\Alix\Cerveau_Alix_V4")
UNIF_SRC = Path(r"C:\Alix\SAUVEGARDE_ALIX\Cerveau Alix\_Unification_Alix\src")
for _p in (str(CERVEAU_DIR), str(CERVEAU_DIR / "c_alix_core"), str(UNIF_SRC)):
    if _p not in sys.path:
        sys.path.insert(0, _p)


# ==============================================================================
# GRAMMAIRE COMPACTE D'ALIX-IR (DOCUMENTATION INJECTÉE AU TRADUCTEUR NPU)
# ==============================================================================
ALIX_IR_DOMAIN_LIST = (
    "ARITHMETIQUE_ALGEBRE",
    "GEOMETRIE_2D",
    "PHYSIQUE_MECANIQUE",
    "OPTIMISATION_LP",
    "CONTRAINTES_SMT",
    "CAUSALITE_SIGNEE",
    "CHIMIE_STOICHIOMETRIE",
    "LOGIQUE_LMH",
)

ALIX_IR_DOMAIN_SPECS: Dict[str, str] = {
    "ARITHMETIQUE_ALGEBRE": """Output ONLY one ```json ... ``` object matching this EXACT schema (do NOT solve or expand numbers):
{"domaine": "ARITHMETIQUE_ALGEBRE", "faits": {"variables": [{"nom": "<var>", "type": "int|real", "min": <inclusive_int_or_null>, "max": <inclusive_int_or_null>}], "contraintes": [<constraints>]}, "objectif": {"type": "somme|compter|lister|resoudre|min|max|produit", "cible": "<var>"}}
Constraint types:
- Divisibility ("A is a divisor of B" / "A divides B" / "A divise B"): {"type": "divise", "diviseur": "<A>", "dividende": "<B>"}
- Divisible by constant ("x is divisible by 4"): {"type": "mod", "expr": "x", "par": 4, "reste": 0}
- Equation ("A = B"): {"type": "eq", "gauche": "<A>", "droite": "<B>"}
Rules:
- "n > 5" for integer n -> "min": 6, "max": null. "1 <= x <= 50" -> "min": 1, "max": 50.
- Base notation "23_k" -> ALWAYS write "base('23', k)" verbatim! Never write 23/k or eq!
Toy example ("Find the sum of all integer bases n > 4 for which 12_n divides 52_n"):
```json
{"domaine": "ARITHMETIQUE_ALGEBRE", "faits": {"variables": [{"nom": "n", "type": "int", "min": 5, "max": null}], "contraintes": [{"type": "divise", "diviseur": "base('12', n)", "dividende": "base('52', n)"}]}, "objectif": {"type": "somme", "cible": "n"}}
```""",
    "GEOMETRIE_2D": """Output ONLY one ```json ... ``` object matching this EXACT schema (do NOT solve or compute areas):
{"domaine": "GEOMETRIE_2D", "faits": {"chaines_colineaires": [{"points": ["<P1>", "<P2>", ...], "longueurs": [<L1>, ...]}], "transformations": [{"point": "<new>", "type": "reflexion", "de": "<src>", "par": "<center>"}], "aires_connues": [{"polygone": ["<P1>", ...], "valeur": <num>}]}, "objectif": {"type": "aire|distance", "polygone": ["<P1>", ...]}}
Rules:
- Copy EVERY vertex letter of every polygon in the EXACT order written in the question (do NOT drop any letter!).
- "Let X be the reflection of P through Q" -> {"point": "X", "type": "reflexion", "de": "P", "par": "Q"}.
- "Let K be the midpoint of P and Q" -> {"point": "K", "type": "milieu", "de": ["P", "Q"]}.
Toy example ("On triangle PQR, P,S,Q lie in order on PQ with PS=2, SQ=6, and P,T,R lie in order on PR with PT=3, TR=9. Let U be the reflection of S through T. Triangle PST has area 10. Find the area of quadrilateral PSUR."):
```json
{"domaine": "GEOMETRIE_2D", "faits": {"chaines_colineaires": [{"points": ["P", "S", "Q"], "longueurs": [2, 6]}, {"points": ["P", "T", "R"], "longueurs": [3, 9]}], "transformations": [{"point": "U", "type": "reflexion", "de": "S", "par": "T"}], "aires_connues": [{"polygone": ["P", "S", "T"], "valeur": 10}]}, "objectif": {"type": "aire", "polygone": ["P", "S", "U", "R"]}}
```""",
    "PHYSIQUE_MECANIQUE": """Output ONLY one ```json ... ``` object matching this EXACT schema (do NOT solve or compute velocities):
{"domaine": "PHYSIQUE_MECANIQUE", "faits": {"type_systeme": "collision_disques_2d|collision_1d|equations", "corps": [{"id": 1, "masse": "m", "rayon": "R", "etat": "repos|mobile", "vitesse_initiale": "0|v", "contact_avec": []}], "elastique": true, "friction": false, "simultanee": true, "equations": []}, "objectif": {"type": "vitesse_finale|resoudre", "cible": <id_du_corps_demande>}}
Rules:
- Use "faits" as a JSON object {...}, NEVER a list.
- For identical disks/balls, use identical symbols "masse": "m", "rayon": "R".
- Set "cible" to the integer id of the body whose final velocity is asked.""",
    "OPTIMISATION_LP": """Output ONLY one ```json ... ``` object:
{"domaine": "OPTIMISATION_LP", "faits": {"variables": ["x", "y"], "contraintes": ["..."], "sens": "max|min", "fonction": "..."}, "objectif": {"type": "optimiser"}}""",
    "CONTRAINTES_SMT": """Output ONLY one ```json ... ``` object:
{"domaine": "CONTRAINTES_SMT", "faits": {"texte_contraintes": "..."}, "objectif": {"type": "sat"}}""",
    "CAUSALITE_SIGNEE": """Output ONLY one ```json ... ``` object:
{"domaine": "CAUSALITE_SIGNEE", "faits": {"texte": "...", "source": "...", "cible": "..."}, "objectif": {"type": "chaine|causes"}}""",
    "CHIMIE_STOICHIOMETRIE": """Output ONLY one ```json ... ``` object:
{"domaine": "CHIMIE_STOICHIOMETRIE", "faits": {"equation": "..."}, "objectif": {"type": "verifier_equilibre"}}""",
    "LOGIQUE_LMH": """Output ONLY one ```json ... ``` object:
{"domaine": "LOGIQUE_LMH", "faits": {"formule_texte": "..."}, "objectif": {"type": "compiler_verifier"}}""",
}

ALIX_IR_SPEC_TEXT = "\n\n".join(f"### {k}\n{v}" for k, v in ALIX_IR_DOMAIN_SPECS.items())


# ==============================================================================
# UTILITAIRES EXPRESSIONS SYMBOLIQUES & POSITIONNELLES (BASE b)
# ==============================================================================
def _expand_base_calls(expr_str: str) -> Tuple[str, int]:
    """
    Développe génériquement toute notation `base('digits', b)` ou `base(17, b)`
    en polynôme exact en b, et retourne aussi la base minimale implicite (max_digit + 1).
    Ex: base('17', b) -> (1*(b)**1 + 7*(b)**0), min_base = 8.
    """
    min_base = 2

    def _repl(m: re.Match) -> str:
        nonlocal min_base
        raw_digits = m.group(1).strip().strip("'\"")
        base_var = m.group(2).strip()
        terms = []
        n = len(raw_digits)
        for idx, ch in enumerate(raw_digits):
            if ch.isdigit():
                d = int(ch)
            elif ch.isalpha():
                d = 10 + (ord(ch.upper()) - ord("A"))
            else:
                continue
            min_base = max(min_base, d + 1)
            power = n - 1 - idx
            if power == 0:
                terms.append(f"({d})")
            elif power == 1:
                terms.append(f"({d}*({base_var}))")
            else:
                terms.append(f"({d}*({base_var})**{power})")
        return "(" + " + ".join(terms) + ")" if terms else "0"

    pattern = re.compile(r"base\(\s*(['\"]?[0-9A-Za-z]+['\"]?)\s*,\s*([A-Za-z_][A-Za-z0-9_]*)\s*\)")
    expanded = pattern.sub(_repl, str(expr_str))
    # Supporte aussi la notation brute 17_b si le traducteur l'a laissée telle quelle
    raw_sub = re.compile(r"\b([0-9]+)_([A-Za-z][A-Za-z0-9]*)\b")
    expanded = raw_sub.sub(_repl, expanded)
    return expanded, min_base


def _parse_sym(expr_str: Any, locals_map: Dict[str, sp.Symbol]) -> Tuple[sp.Expr, int]:
    expanded, min_base = _expand_base_calls(str(expr_str))
    expr = sp.sympify(expanded, locals=locals_map)
    return expr, min_base


# ==============================================================================
# MOTEUR 1 — ARITHMETIQUE_ALGEBRE (100 % GÉNÉRIQUE, ZÉRO HARDCODING)
# ==============================================================================
def _solve_arithmetique_algebre(faits: Dict[str, Any], objectif: Dict[str, Any]) -> Dict[str, Any]:
    vars_spec = faits.get("variables", [])
    contraintes = faits.get("contraintes", [])
    sym_map: Dict[str, sp.Symbol] = {}
    var_info: Dict[str, Dict[str, Any]] = {}

    for v in vars_spec:
        if isinstance(v, str):
            v = {"nom": v, "type": "int"}
        name = str(v["nom"])
        is_int = str(v.get("type", "int")).lower() in ("int", "integer", "entier", "pos_int")
        sym_map[name] = sp.Symbol(name, integer=True) if is_int else sp.Symbol(name, real=True)
        var_info[name] = dict(v)

    target_name = str(objectif.get("cible") or (next(iter(sym_map)) if sym_map else "x"))
    if target_name not in sym_map and re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", target_name):
        sym_map[target_name] = sp.Symbol(target_name, integer=True, real=True)
        var_info[target_name] = {"nom": target_name, "type": "int"}

    proof_steps: List[str] = []
    min_base_implicit = 2

    # Extraire les contraintes structurées
    div_constraints: List[Tuple[sp.Expr, sp.Expr]] = []
    eq_constraints: List[sp.Eq] = []
    mod_constraints: List[Tuple[sp.Expr, int, int]] = []
    ineq_bounds: Dict[str, Tuple[Optional[int], Optional[int]]] = {}

    for name, vi in var_info.items():
        lo = vi.get("min")
        hi = vi.get("max")
        # Support gt/lt/ge/le si le traducteur les a utilisés
        if lo is None and vi.get("gt") is not None:
            lo = int(vi["gt"]) + 1
        if hi is None and vi.get("lt") is not None:
            hi = int(vi["lt"]) - 1
        ineq_bounds[name] = (int(lo) if lo is not None else None, int(hi) if hi is not None else None)

    for c in contraintes:
        ctype = str(c.get("type", "")).lower()
        if ctype in ("divise", "divides", "divisor"):
            d_raw = c.get("diviseur") or c.get("divisor") or c.get("a")
            n_raw = c.get("dividende") or c.get("dividend") or c.get("b")
            d_expr, mb1 = _parse_sym(d_raw, sym_map)
            n_expr, mb2 = _parse_sym(n_raw, sym_map)
            min_base_implicit = max(min_base_implicit, mb1, mb2)
            # Si le diviseur est une constante entière (ex: 3 divise x), c'est une contrainte modulaire exacte!
            if not d_expr.free_symbols and d_expr.is_integer and int(d_expr) != 0:
                mod_constraints.append((n_expr, abs(int(d_expr)), 0))
                proof_steps.append(f"Contrainte modulaire (diviseur constant) : ({n_expr}) == 0 (mod {abs(int(d_expr))})")
            else:
                div_constraints.append((d_expr, n_expr))
                proof_steps.append(f"Contrainte divisibilite : ({d_expr}) | ({n_expr})")
        elif ctype in ("mod", "modulo", "rem", "divisible_par"):
            e_raw = c.get("expr") or c.get("variable") or target_name
            par = int(c.get("par") or c.get("mod") or c.get("divisor") or c.get("diviseur"))
            reste = int(c.get("reste", c.get("rem", 0)))
            e_expr, mb = _parse_sym(e_raw, sym_map)
            min_base_implicit = max(min_base_implicit, mb)
            mod_constraints.append((e_expr, par, reste))
            proof_steps.append(f"Contrainte modulaire : ({e_expr}) == {reste} (mod {par})")
        elif ctype in ("eq", "egal", "equation"):
            g_expr, mb1 = _parse_sym(c.get("gauche", c.get("lhs", "0")), sym_map)
            d_expr, mb2 = _parse_sym(c.get("droite", c.get("rhs", "0")), sym_map)
            min_base_implicit = max(min_base_implicit, mb1, mb2)
            eq_constraints.append(sp.Eq(g_expr, d_expr))
            proof_steps.append(f"Equation : {g_expr} = {d_expr}")
        elif ctype in ("gt", "ge", "lt", "le"):
            vname = str(c.get("variable") or c.get("gauche") or target_name)
            val = int(c.get("valeur", c.get("droite", 0)))
            lo, hi = ineq_bounds.get(vname, (None, None))
            if ctype == "gt":
                lo = max(lo, val + 1) if lo is not None else val + 1
            elif ctype == "ge":
                lo = max(lo, val) if lo is not None else val
            elif ctype == "lt":
                hi = min(hi, val - 1) if hi is not None else val - 1
            elif ctype == "le":
                hi = min(hi, val) if hi is not None else val
            ineq_bounds[vname] = (lo, hi)

    # CAS 0 : Vérification d'un prédicat arithmétique purement constant (0 variable, ex: 144 % 12 == 0)
    if not vars_spec and not div_constraints and (mod_constraints or eq_constraints):
        all_const_mod = all(not e.free_symbols for e, _, _ in mod_constraints)
        all_const_eq = all(not eq.free_symbols for eq in eq_constraints)
        if all_const_mod and all_const_eq:
            verdict = True
            for e, par, reste in mod_constraints:
                val_e = int(sp.simplify(e))
                ok_m = (val_e % par) == (reste % par)
                proof_steps.append(f"Verification modulaire : {val_e} mod {par} = {val_e % par} (attendu {reste % par}) -> {ok_m}")
                if not ok_m:
                    verdict = False
            for eq in eq_constraints:
                ok_e = bool(sp.simplify(eq.lhs - eq.rhs) == 0)
                proof_steps.append(f"Verification egalite : {eq.lhs} == {eq.rhs} -> {ok_e}")
                if not ok_e:
                    verdict = False
            return {"ok": True, "result": "VRAI (OUI)" if verdict else "FAUX (NON)", "proof": proof_steps}

    # CAS A : Contrainte de divisibilité polynomiale sur 1 variable entière (ex: P(b) | Q(b), même non bornée!)
    if div_constraints and len(sym_map) == 1:
        vname = next(iter(sym_map))
        vsym = sym_map[vname]
        lo, hi = ineq_bounds.get(vname, (None, None))
        if min_base_implicit > 2:
            lo = max(lo, min_base_implicit) if lo is not None else min_base_implicit

        candidates_sets: List[set[int]] = []
        for d_expr, n_expr in div_constraints:
            q_poly, r_poly = sp.div(sp.Poly(n_expr, vsym), sp.Poly(d_expr, vsym))
            proof_steps.append(f"Division euclidienne : ({n_expr}) = ({q_poly.as_expr()})*({d_expr}) + ({r_poly.as_expr()})")
            if r_poly.is_zero:
                # Toujours divisible si borné
                if lo is not None and hi is not None and hi - lo <= 200000:
                    candidates_sets.append(set(range(lo, hi + 1)))
                else:
                    return {"ok": False, "error": "Infinité de solutions (reste identiquement nul)"}
            elif r_poly.total_degree() == 0:
                # r est une constante rationnelle -> multiplier par dénominateur si besoin
                r_rat = sp.Rational(r_poly.as_expr())
                # Travailler en entier exact : k * n_expr = k * q * d_expr + k * r
                denom_lcm = int(sp.lcm([sp.fraction(sp.Rational(c))[1] for c in q_poly.all_coeffs()] + [r_rat.q]))
                R_int = abs(int(r_rat * denom_lcm))
                divs = sp.divisors(R_int)
                all_divs = list(divs) + [-d for d in divs]
                proof_steps.append(f"Diviseurs de |{R_int}| : {divs}")
                sols_i: set[int] = set()
                for dv in all_divs:
                    for s in sp.solve(sp.Eq(d_expr, dv), vsym):
                        if s.is_integer:
                            sv = int(s)
                            if lo is not None and sv < lo:
                                continue
                            if hi is not None and sv > hi:
                                continue
                            # Vérification exacte directe !
                            d_val = int(d_expr.subs(vsym, sv))
                            n_val = int(n_expr.subs(vsym, sv))
                            if d_val != 0 and n_val % d_val == 0:
                                sols_i.add(sv)
                candidates_sets.append(sols_i)
            else:
                # Degré du reste >= 1 : énumération si borné
                if lo is not None and hi is not None and hi - lo <= 200000:
                    sols_i = set()
                    for sv in range(lo, hi + 1):
                        d_val = int(d_expr.subs(vsym, sv))
                        n_val = int(n_expr.subs(vsym, sv))
                        if d_val != 0 and n_val % d_val == 0:
                            sols_i.add(sv)
                    candidates_sets.append(sols_i)
                else:
                    return {"ok": False, "error": f"Reste non constant non borné : {r_poly.as_expr()}"}

        sols = sorted(set.intersection(*candidates_sets)) if candidates_sets else []
        # Filtrer aussi par éventuelles contraintes modulaires
        if mod_constraints:
            sols = [
                sv for sv in sols
                if all(int(e.subs(vsym, sv)) % par == reste for e, par, reste in mod_constraints)
            ]
        proof_steps.append(f"Solutions entieres exactes verifiees : {sols}")
        return _apply_goal(sols, objectif, proof_steps)

    # CAS B : Domaine entier fini sur 1 variable (contraintes modulaires / équations)
    if len(sym_map) == 1:
        vname = next(iter(sym_map))
        vsym = sym_map[vname]
        lo, hi = ineq_bounds.get(vname, (None, None))
        if lo is not None and hi is not None and hi - lo <= 500000 and (mod_constraints or not eq_constraints):
            sols = []
            for sv in range(lo, hi + 1):
                ok = True
                for e, par, reste in mod_constraints:
                    if int(e.subs(vsym, sv)) % par != reste:
                        ok = False
                        break
                if ok and eq_constraints:
                    for eq in eq_constraints:
                        if sp.simplify(eq.lhs.subs(vsym, sv) - eq.rhs.subs(vsym, sv)) != 0:
                            ok = False
                            break
                if ok:
                    sols.append(sv)
            proof_steps.append(f"Enumeration exacte [{lo}..{hi}] -> {len(sols)} solutions")
            return _apply_goal(sols, objectif, proof_steps)

    # CAS C : Système algébrique symbolique général (SymPy)
    if eq_constraints:
        sols = sp.solve(eq_constraints, list(sym_map.values()), dict=True)
        proof_steps.append(f"Resolution symbolique SymPy : {sols}")
        cible = objectif.get("cible")
        if isinstance(cible, str) and cible in sym_map and sols:
            vals = [s[sym_map[cible]] for s in sols if sym_map[cible] in s]
            return _apply_goal(vals, objectif, proof_steps)
        if isinstance(cible, list) and sols:
            want = [c for c in cible if isinstance(c, str) and c in sym_map]
            if want:
                fmt = [{w: str(sp.simplify(s[sym_map[w]])) for w in want if sym_map[w] in s} for s in sols]
                return {"ok": True, "result": fmt[0] if len(fmt) == 1 else fmt, "proof": proof_steps}
        fmt_all = [{str(k): str(sp.simplify(v)) for k, v in s.items()} for s in sols] if sols else []
        return {"ok": bool(fmt_all), "result": fmt_all[0] if len(fmt_all) == 1 else fmt_all, "proof": proof_steps}

    return {"ok": False, "error": "Aucune contrainte resoluble dans ARITHMETIQUE_ALGEBRE", "proof": proof_steps}


def solve_equations_universelles(faits: Dict[str, Any], objectif: Dict[str, Any]) -> Dict[str, Any]:
    """
    TRAPPE UNIVERSELLE `EQUATIONS` (V27.3) :
    Résout N'IMPORTE QUEL système d'équations ou évalue N'IMPORTE QUELLE expression
    symbolique/rationnelle exacte via `sympy.parsing.sympy_parser.parse_expr`
    (multiplication implicite `2x`, `^` -> `**`, rationnels exacts `3/8 -> Rational(3,8)`,
    notation `base('17', b)`, `comb`/`perm`/`binomial`/`factorial`/`sqrt`/`sin`/`cos`/`log`/`exp`).
    Zéro `eval()`/`exec()` Python — 100 % déterministe et sûr.
    """
    from sympy.parsing.sympy_parser import (
        convert_xor,
        implicit_multiplication_application,
        parse_expr,
        rationalize,
        standard_transformations,
    )

    transforms = standard_transformations + (convert_xor, implicit_multiplication_application, rationalize)
    cible = objectif.get("cible")
    pos_names = {str(p) for p in (faits.get("positifs") or [])}
    if objectif.get("positif") or faits.get("positif"):
        if isinstance(cible, str):
            pos_names.add(cible)
        elif isinstance(cible, list):
            pos_names.update(str(x) for x in cible)

    safe_funcs: Dict[str, Any] = {
        "sqrt": sp.sqrt, "sin": sp.sin, "cos": sp.cos, "tan": sp.tan,
        "asin": sp.asin, "acos": sp.acos, "atan": sp.atan,
        "log": sp.log, "ln": sp.log, "log10": lambda z: sp.log(z, 10), "exp": sp.exp,
        "abs": sp.Abs, "Abs": sp.Abs, "pi": sp.pi, "E": sp.E, "oo": sp.oo,
        "factorial": sp.factorial, "binomial": sp.binomial, "comb": sp.binomial,
        "C": sp.binomial, "perm": lambda n, k: sp.factorial(n) / sp.factorial(n - k),
        "gcd": sp.gcd, "lcm": sp.lcm, "Rational": sp.Rational, "floor": sp.floor, "ceiling": sp.ceiling,
    }
    sym_cache: Dict[str, sp.Symbol] = {}

    def _get_sym(name: str) -> sp.Symbol:
        if name not in sym_cache:
            sym_cache[name] = sp.Symbol(name, positive=True) if name in pos_names else sp.Symbol(name, real=True)
        return sym_cache[name]

    # Pré-déclarer les identifiants rencontrés pour éviter que `parse_expr` confonde `S`, `I`, `E`, `N`, `Q`, `C`, `O`
    raw_eqs = faits.get("equations") or []
    if isinstance(raw_eqs, str):
        raw_eqs = [raw_eqs]
    raw_expr = faits.get("expr_eval") or faits.get("expression")
    valeurs = faits.get("valeurs") or {}

    def _rewrite_log_base(txt: str) -> str:
        # Convertit log_2(x) / log_10(y+1) en log(x, 2) / log(y+1, 10)
        return re.sub(r"\blog_(\d+(?:\.\d+)?)\s*\(([^()]+)\)", r"log(\2, \1)", txt)

    raw_eqs = [_rewrite_log_base(str(e)) for e in raw_eqs]
    if raw_expr is not None:
        raw_expr = _rewrite_log_base(str(raw_expr))

    all_text = " ".join(raw_eqs + ([raw_expr] if raw_expr else []) + list(map(str, valeurs.keys())))
    if isinstance(cible, str) and cible not in ("all", "none", ""):
        all_text += " " + _rewrite_log_base(cible)
    for tok in set(re.findall(r"\b[A-Za-z_][A-Za-z0-9_]*\b", all_text)):
        if tok not in safe_funcs and tok != "base":
            if (objectif.get("positif") or faits.get("positif")) and not pos_names:
                pos_names.add(tok)
            _get_sym(tok)
    if isinstance(cible, str) and cible not in ("all", "none", "") and re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", cible):
        _get_sym(cible)
    elif isinstance(cible, list):
        for cn in cible:
            if isinstance(cn, str) and re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", cn):
                _get_sym(cn)

    local_dict = {**sym_cache, **safe_funcs}
    global_dict = {
        "Symbol": sp.Symbol, "Integer": sp.Integer, "Float": sp.Float,
        "Rational": sp.Rational, "Add": sp.Add, "Mul": sp.Mul, "Pow": sp.Pow,
        "Function": sp.Function, "Number": sp.Number,
    }

    def _p(s: Any) -> sp.Expr:
        exp_s, _ = _expand_base_calls(str(s).strip())
        # Remplacer `e` scientifique intact (1e-3) via parse_expr; `local_dict` garde les fonctions
        return parse_expr(exp_s, local_dict=local_dict, global_dict=global_dict, transformations=transforms)

    subs_map: Dict[sp.Symbol, sp.Expr] = {}
    proof: List[str] = []
    for k, v in valeurs.items():
        if v is None:
            continue
        sk = _get_sym(str(k))
        sv = _p(v)
        subs_map[sk] = sv
    if subs_map:
        proof.append("Valeurs substituees : " + ", ".join(f"{k}={v}" for k, v in subs_map.items()))

    # Mode 1 : Évaluation directe d'une expression exacte (ex: "(3/8)*(2/7)" ou "comb(3,2)/comb(8,2)")
    if raw_expr or (len(raw_eqs) == 1 and "=" not in str(raw_eqs[0])):
        target_e = raw_expr if raw_expr else raw_eqs[0]
        expr = _p(target_e)
        val = sp.simplify(expr.subs(subs_map))
        proof.append(f"Evaluation exacte : {expr} -> {val}")
        res_out = int(val) if getattr(val, "is_integer", False) else str(val)
        return {"ok": True, "result": res_out, "symbolic": val, "proof": proof}

    # Mode 2 : Système d'équations symboliques/numériques
    eqs: List[sp.Eq] = []
    for er in raw_eqs:
        s = str(er).strip()
        if not s:
            continue
        if "==" in s:
            lhs_s, rhs_s = s.split("==", 1)
        elif "=" in s:
            lhs_s, rhs_s = s.split("=", 1)
        else:
            lhs_s, rhs_s = s, "0"
        lhs, rhs = _p(lhs_s).subs(subs_map), _p(rhs_s).subs(subs_map)
        eqs.append(sp.Eq(lhs, rhs))
        proof.append(f"Equation : {lhs} = {rhs}")

    if not eqs:
        return {"ok": False, "error": "Aucune equation ni expression fournie dans EQUATIONS_UNIVERSELLES"}

    # Déterminer les inconnues à résoudre
    free_syms = sorted(set().union(*(e.free_symbols for e in eqs)), key=lambda z: z.name)
    if isinstance(cible, str) and cible in sym_cache and sym_cache[cible] in free_syms:
        solve_vars = [sym_cache[cible]]
    elif isinstance(cible, list):
        solve_vars = [sym_cache[c] for c in cible if isinstance(c, str) and c in sym_cache and sym_cache[c] in free_syms] or free_syms
    else:
        solve_vars = free_syms

    # Si plusieurs équations et 1 cible avec auxiliaires, résoudre conjointement toutes les variables libres
    if len(eqs) > len(solve_vars) and len(free_syms) <= 6:
        sols = sp.solve(eqs, free_syms, dict=True)
    else:
        sols = sp.solve(eqs, solve_vars, dict=True)

    # Si positifs demandés et solve a quand même renvoyé des négatifs, filtrer proprement
    if not sols and pos_names:
        # Re-tenter sans contrainte positive stricte
        raw_syms = {k: sp.Symbol(k, real=True) for k in sym_cache}
        eqs_r = [e.subs({sym_cache[k]: raw_syms[k] for k in sym_cache}) for e in eqs]
        sv_r = [raw_syms[v.name] for v in solve_vars]
        sols = sp.solve(eqs_r, sv_r, dict=True)
        sols = [s for s in sols if all((s[sym].is_nonnegative is not False) for sym in s if sym.name in pos_names)]

    if not sols:
        return {"ok": False, "error": "Aucune solution trouvee par SymPy", "proof": proof}

    def _fmt(val: sp.Expr) -> Any:
        vs = sp.simplify(val)
        return int(vs) if getattr(vs, "is_integer", False) and vs.is_number else str(vs)

    def _agg(vals_sym: List[sp.Expr]) -> Any:
        otype = str(objectif.get("type") or "resoudre").lower()
        if otype in ("somme", "sum"):
            return _fmt(sum(vals_sym, sp.Integer(0)))
        if otype in ("produit", "product"):
            p = sp.Integer(1)
            for v in vals_sym:
                p *= v
            return _fmt(p)
        if otype in ("compter", "count"):
            return len(vals_sym)
        if otype == "min":
            return _fmt(min(vals_sym, key=lambda z: float(z.evalf())))
        if otype == "max":
            return _fmt(max(vals_sym, key=lambda z: float(z.evalf())))
        fmtd = [_fmt(v) for v in vals_sym]
        return fmtd[0] if len(fmtd) == 1 else fmtd

    if isinstance(cible, str) and cible in sym_cache:
        extracted_sym: List[sp.Expr] = []
        seen_fmt = set()
        for s in sols:
            for k, v in s.items():
                if k.name == cible:
                    fv = _fmt(v)
                    if fv not in seen_fmt:
                        seen_fmt.add(fv)
                        extracted_sym.append(sp.simplify(v))
        if extracted_sym:
            agg_res = _agg(extracted_sym)
            proof.append(f"Solution exacte ({objectif.get('type', 'resoudre')}) {cible} = {agg_res}")
            return {"ok": True, "result": agg_res, "solutions": [_fmt(v) for v in extracted_sym], "proof": proof}

    # Cible composée (ex: "x + y", "a * b")
    if isinstance(cible, str) and cible not in ("all", "none", "") and cible not in sym_cache:
        try:
            cible_expr = _p(_rewrite_log_base(cible))
            extracted_sym = []
            seen_fmt = set()
            for s in sols:
                val_c = sp.simplify(cible_expr.subs(s))
                fv = _fmt(val_c)
                if fv not in seen_fmt:
                    seen_fmt.add(fv)
                    extracted_sym.append(val_c)
            if extracted_sym:
                agg_res = _agg(extracted_sym)
                proof.append(f"Evaluation cible ({cible}) = {agg_res}")
                return {"ok": True, "result": agg_res, "solutions": [_fmt(v) for v in extracted_sym], "proof": proof}
        except Exception:
            pass

    if isinstance(cible, list):
        want = {str(c) for c in cible}
        fmt_list = [{k.name: _fmt(v) for k, v in s.items() if k.name in want} for s in sols]
        fmt_list = [d for d in fmt_list if d]
        if fmt_list:
            proof.append(f"Solutions exactes : {fmt_list}")
            return {"ok": True, "result": fmt_list[0] if len(fmt_list) == 1 else fmt_list, "proof": proof}

    fmt_all = [{k.name: _fmt(v) for k, v in s.items()} for s in sols]
    proof.append(f"Solutions exactes : {fmt_all}")
    return {"ok": True, "result": fmt_all[0] if len(fmt_all) == 1 else fmt_all, "proof": proof}


def _apply_goal(sols: List[Any], objectif: Dict[str, Any], proof_steps: List[str]) -> Dict[str, Any]:
    gtype = str(objectif.get("type", "lister")).lower()
    if gtype in ("somme", "sum"):
        res = sum(sols)
        proof_steps.append(f"Objectif somme -> {res}")
        return {"ok": True, "result": res, "solutions": sols, "proof": proof_steps}
    if gtype in ("compter", "count", "nombre"):
        res = len(sols)
        proof_steps.append(f"Objectif compter -> {res}")
        return {"ok": True, "result": res, "solutions": sols, "proof": proof_steps}
    if gtype in ("min", "minimum"):
        return {"ok": True, "result": min(sols) if sols else None, "solutions": sols, "proof": proof_steps}
    if gtype in ("max", "maximum"):
        return {"ok": True, "result": max(sols) if sols else None, "solutions": sols, "proof": proof_steps}
    if gtype in ("produit", "product"):
        p = 1
        for x in sols:
            p *= x
        return {"ok": True, "result": p, "solutions": sols, "proof": proof_steps}
    res = sols[0] if len(sols) == 1 and gtype in ("resoudre", "solve", "evaluer") else sols
    return {"ok": True, "result": res, "solutions": sols, "proof": proof_steps}


# ==============================================================================
# MOTEUR 2 — GEOMETRIE_2D (COORDONNÉES AFFINES RATIONNELLES + SHOELACE EXACT)
# ==============================================================================
def _shoelace_area(pts: List[Tuple[Fraction, Fraction]]) -> Fraction:
    n = len(pts)
    if n < 3:
        return Fraction(0)
    s = Fraction(0)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        s += x1 * y2 - x2 * y1
    return abs(s) / 2


def _solve_geometrie_2d(faits: Dict[str, Any], objectif: Dict[str, Any]) -> Dict[str, Any]:
    coords: Dict[str, Tuple[Fraction, Fraction]] = {}
    proof_steps: List[str] = []

    # 1. Points explicites éventuels
    for pname, xy in (faits.get("points") or {}).items():
        if isinstance(xy, (list, tuple)) and len(xy) == 2:
            coords[str(pname)] = (Fraction(str(xy[0])), Fraction(str(xy[1])))

    # 2. Chaînes colinéaires (ex: A-D-E-B de longueurs 4,16,8 et A-F-G-C de longueurs 13,52,26)
    chaines = faits.get("chaines_colineaires") or faits.get("segments") or []
    if chaines:
        # Trouver l'origine partagée entre 2 chaînes (ex: "A"), sinon le 1er point de la 1re chaîne
        first_pts = [str(c["points"][0]) for c in chaines if c.get("points")]
        origin = first_pts[0] if first_pts else None
        for idx, c in enumerate(chaines):
            pts = [str(p) for p in c.get("points", [])]
            lens = [Fraction(str(L)) for L in c.get("longueurs", c.get("distances", []))]
            if not pts or len(lens) != len(pts) - 1:
                continue
            # Déterminer l'axe affine : 1re chaîne sur +x, 2e chaîne partant d'un point connu sur +y
            if idx == 0 and pts[0] not in coords:
                coords[pts[0]] = (Fraction(0), Fraction(0))
                direction = (Fraction(1), Fraction(0))
            elif pts[0] in coords:
                direction = (Fraction(0), Fraction(1)) if idx == 1 else (Fraction(1), Fraction(1))
            elif pts[-1] in coords:
                # Chaîne inversée
                pts = list(reversed(pts))
                lens = list(reversed(lens))
                direction = (Fraction(0), Fraction(1))
            else:
                coords[pts[0]] = (Fraction(0), Fraction(0))
                direction = (Fraction(0), Fraction(1)) if idx == 1 else (Fraction(1), Fraction(0))

            x0, y0 = coords[pts[0]]
            cum = Fraction(0)
            for p_next, seg_len in zip(pts[1:], lens):
                cum += seg_len
                coords[p_next] = (x0 + direction[0] * cum, y0 + direction[1] * cum)
            proof_steps.append(f"Chaine affine {pts} (longueurs={[float(x) for x in lens]}) -> { {p: (float(coords[p][0]), float(coords[p][1])) for p in pts} }")

    # 3. Transformations affines itératives (réflexion par point, milieu, homothétie, barycentre)
    transforms = faits.get("transformations") or []
    for _ in range(len(transforms) + 2):
        changed = False
        for tr in transforms:
            out_p = str(tr.get("point", ""))
            if not out_p or out_p in coords:
                continue
            ttype = str(tr.get("type", "")).lower()
            if ttype in ("reflexion", "reflection", "symetrie"):
                src = str(tr.get("de", tr.get("source", "")))
                ctr = str(tr.get("par", tr.get("centre", tr.get("through", ""))))
                if src in coords and ctr in coords:
                    xs, ys = coords[src]
                    xc, yc = coords[ctr]
                    coords[out_p] = (2 * xc - xs, 2 * yc - ys)
                    proof_steps.append(f"Reflexion {out_p} = 2*{ctr} - {src} = {coords[out_p]}")
                    changed = True
            elif ttype in ("milieu", "midpoint"):
                pair = tr.get("de") or tr.get("points") or []
                if len(pair) == 2 and str(pair[0]) in coords and str(pair[1]) in coords:
                    x1, y1 = coords[str(pair[0])]
                    x2, y2 = coords[str(pair[1])]
                    coords[out_p] = ((x1 + x2) / 2, (y1 + y2) / 2)
                    proof_steps.append(f"Milieu {out_p} = ({pair[0]}+{pair[1]})/2 = {coords[out_p]}")
                    changed = True
        if not changed:
            break

    # 4. Déterminer le facteur d'échelle d'aire affine exact S = aire_reelle / aire_affine
    scale = Fraction(1)
    aires_connues = faits.get("aires_connues") or []
    for ak in aires_connues:
        poly_names = [str(p) for p in ak.get("polygone", [])]
        val = Fraction(str(ak.get("valeur", ak.get("value", 0))))
        if all(p in coords for p in poly_names):
            aff_area = _shoelace_area([coords[p] for p in poly_names])
            if aff_area > 0:
                scale = val / aff_area
                proof_steps.append(f"Aire affine({''.join(poly_names)}) = {aff_area} | Aire reelle = {val} -> facteur d'echelle S = {scale}")
                break

    # 5. Évaluer l'objectif exact
    otype = str(objectif.get("type", "aire")).lower()
    if otype in ("aire", "area"):
        poly_names = [str(p) for p in (objectif.get("polygone") or objectif.get("cible") or [])]
        if isinstance(objectif.get("polygone"), str):
            poly_names = list(objectif["polygone"].strip())
        missing = [p for p in poly_names if p not in coords]
        if missing:
            return {"ok": False, "error": f"Points manquants en geometrie 2D : {missing}", "proof": proof_steps}
        aff_target = _shoelace_area([coords[p] for p in poly_names])
        exact_area = aff_target * scale
        proof_steps.append(f"Aire affine({''.join(poly_names)}) = {aff_target} -> Aire exacte = {aff_target} * {scale} = {exact_area}")
        res_val = int(exact_area) if exact_area.denominator == 1 else exact_area
        return {"ok": True, "result": res_val, "proof": proof_steps}

    if otype in ("distance", "longueur"):
        pair = objectif.get("points") or objectif.get("cible") or []
        if len(pair) == 2 and str(pair[0]) in coords and str(pair[1]) in coords:
            x1, y1 = coords[str(pair[0])]
            x2, y2 = coords[str(pair[1])]
            d = sp.sqrt(sp.Rational(x2 - x1) ** 2 + sp.Rational(y2 - y1) ** 2)
            return {"ok": True, "result": sp.simplify(d), "proof": proof_steps}

    return {"ok": False, "error": f"Objectif geometrique non supporte : {objectif}", "proof": proof_steps}


# ==============================================================================
# MOTEUR 3 — PHYSIQUE_MECANIQUE (NORMALES DE CONTACT 2D + CONSERVATION SYMPY)
# ==============================================================================
def _solve_physique_mecanique(faits: Dict[str, Any], objectif: Dict[str, Any]) -> Dict[str, Any]:
    proof_steps: List[str] = []
    tsys = str(faits.get("type_systeme", "")).lower()
    corps = faits.get("corps") or []
    elastique = bool(faits.get("elastique", True))
    friction = bool(faits.get("friction", False))

    # CAS A : Collision 2D symétrique de 3 disques/sphères (2 en contact au repos + 1 projectile perpendiculaire vers leur milieu)
    if tsys in ("collision_disques_2d", "collision_2d") or (len(corps) == 3 and not friction):
        # Identifier le corps mobile et les 2 corps au repos en contact
        moving = [c for c in corps if c.get("vitesse_initiale") not in (None, 0, "0", [0, 0]) or str(c.get("etat", "")).lower() in ("mobile", "lance", "moving")]
        resting = [c for c in corps if c not in moving]
        if len(moving) == 1 and len(resting) == 2:
            m_proj_raw = moving[0].get("masse", "m")
            m_rest_raw = resting[0].get("masse", "m")
            r_proj_raw = moving[0].get("rayon", "R")
            r_rest_raw = resting[0].get("rayon", "R")
            v_raw = moving[0].get("vitesse_initiale", "v")

            m, M, R_p, R_r, v = sp.symbols("m M R_p R_r v", positive=True)
            v_str = str(v_raw).strip()
            v_sym = sp.Symbol(v_str, positive=True) if re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", v_str) else None
            # Masse & rayon : identiques si même symbole ou valeur
            m_p = sp.sympify(str(m_proj_raw), locals={"m": m, "M": M})
            m_r = sp.sympify(str(m_rest_raw), locals={"m": m, "M": M})
            r_p = sp.sympify(str(r_proj_raw), locals={"R": R_p, "r": R_p})
            r_r = sp.sympify(str(r_rest_raw), locals={"R": R_p if str(r_rest_raw) == str(r_proj_raw) else R_r, "r": R_p if str(r_rest_raw) == str(r_proj_raw) else R_r})
            v0 = v_sym if v_sym is not None else sp.sympify(v_str, locals={"v": v})

            # Géométrie exacte au moment de la collision simultanée :
            sin_th = sp.simplify(r_r / (r_p + r_r))
            cos_th = sp.simplify(sp.sqrt(1 - sin_th ** 2))
            proof_steps.append(f"Geometrie contact 2D : sin(theta) = {sin_th}, cos(theta) = {cos_th}")

            # Symboles internes dédiés (aucune collision possible même si v0 s'appelle 'u' ou 'vf'!)
            u_tgt, v_fin = sp.symbols("_u_tgt _v_fin", real=True)
            eq_p = sp.Eq(m_p * v_fin + 2 * m_r * u_tgt * cos_th, m_p * v0)
            if elastique:
                eq_e = sp.Eq(m_p * v_fin ** 2 + 2 * m_r * u_tgt ** 2, m_p * v0 ** 2)
                sols = sp.solve([eq_p, eq_e], [v_fin, u_tgt], dict=True)
                non_trivial = [s for s in sols if sp.simplify(s[u_tgt]) != 0]
                if non_trivial:
                    vf_sol = sp.simplify(non_trivial[0][v_fin])
                    u_sol = sp.simplify(non_trivial[0][u_tgt])
                    proof_steps.append(f"Conservation qdm + energie -> vf = {vf_sol}, u_cibles = {u_sol}")
                    direction_txt = "opposite" if sp.simplify(vf_sol / v0).is_negative else ("same" if sp.simplify(vf_sol / v0).is_positive else "zero")
                    mag = sp.simplify(abs(vf_sol))
                    return {
                        "ok": True,
                        "result": f"{vf_sol} ({mag} {direction_txt})" if direction_txt != "zero" else "0",
                        "symbolic": vf_sol,
                        "magnitude": mag,
                        "direction": direction_txt,
                        "proof": proof_steps,
                    }

    # CAS B : Collision 1D de 2 corps
    if len(corps) == 2 and tsys in ("collision_1d", "collision"):
        m1, m2, v1, v2 = sp.symbols("m1 m2 v1 v2", real=True)
        c1, c2 = corps[0], corps[1]
        M1 = sp.sympify(str(c1.get("masse", "m1")), locals={"m": m1, "m1": m1, "m2": m2})
        M2 = sp.sympify(str(c2.get("masse", "m2")), locals={"m": m1, "m1": m1, "m2": m2})
        V1 = sp.sympify(str(c1.get("vitesse_initiale", 0)), locals={"v": v1, "v1": v1, "v2": v2})
        V2 = sp.sympify(str(c2.get("vitesse_initiale", 0)), locals={"v": v1, "v1": v1, "v2": v2})
        e = sp.Integer(1) if elastique else sp.sympify(str(faits.get("restitution", 0)))
        vf1, vf2 = sp.symbols("vf1 vf2", real=True)
        sol = sp.solve([sp.Eq(M1 * vf1 + M2 * vf2, M1 * V1 + M2 * V2), sp.Eq(vf2 - vf1, e * (V1 - V2))], [vf1, vf2], dict=True)
        if sol:
            cible = objectif.get("cible", 1)
            ans = sp.simplify(sol[0][vf1] if str(cible) == str(c1.get("id", 1)) else sol[0][vf2])
            return {"ok": True, "result": ans, "symbolic": ans, "proof": proof_steps}

    # CAS C : Équations physiques symboliques générales -> trappe universelle exacte
    if faits.get("equations") or faits.get("expr_eval") or faits.get("expression"):
        return solve_equations_universelles(faits, objectif)

    return {"ok": False, "error": "Configuration physique non resolue", "proof": proof_steps}


# ==============================================================================
# CORRESPONDANCE QCM DÉTERMINISTE (SUR VALEUR EXACTE PROUVÉE PAR ALIX)
# ==============================================================================
def _match_choice(res_dict: Dict[str, Any], choices: Optional[List[str]]) -> Optional[str]:
    if not choices or not res_dict.get("ok"):
        return None
    sym = res_dict.get("symbolic")
    direction = res_dict.get("direction", "")
    mag = res_dict.get("magnitude")
    res_str = str(res_dict.get("result", "")).lower().replace(" ", "")

    for i, ch in enumerate(choices):
        letter = chr(65 + i)
        chl = ch.lower().strip()
        chl_nosp = chl.replace(" ", "")
        # Correspondance exacte magnitude + direction (ex: "v/5 opposite")
        if mag is not None and direction:
            mag_s = str(mag).lower().replace(" ", "")
            if mag_s in chl_nosp and direction in chl:
                return f"({letter}) {ch}"
            if direction == "zero" and chl_nosp in ("0", "zero", "0v"):
                return f"({letter}) {ch}"
        # Correspondance directe
        if res_str == chl_nosp or (sym is not None and str(sym).lower().replace(" ", "") == chl_nosp):
            return f"({letter}) {ch}"
    return None


# ==============================================================================
# DISPATCHEUR CENTRAL D'ALIX-IR v1.0 (UNIFIE LES 8 DOMAINES)
# ==============================================================================
def executer_alix_ir(ir: Dict[str, Any], choices: Optional[List[str]] = None) -> Dict[str, Any]:
    t0 = time.perf_counter()
    domaine = str(ir.get("domaine", "")).upper().strip()
    faits = ir.get("faits") or {}
    # Normalisation défensive si le traducteur a emballé faits dans une liste [ {...} ]
    if isinstance(faits, list):
        if len(faits) == 1 and isinstance(faits[0], dict):
            faits = faits[0]
        else:
            merged: Dict[str, Any] = {}
            for item in faits:
                if isinstance(item, dict):
                    merged.update(item)
            faits = merged
    objectif = ir.get("objectif") or {}

    try:
        if domaine in ("EQUATIONS_UNIVERSELLES", "EQUATIONS", "EQUATION"):
            out = solve_equations_universelles(faits, objectif)
        elif domaine in ("ARITHMETIQUE_ALGEBRE", "ARITHMETIQUE", "ALGEBRE", "ARITHMETIC"):
            out = _solve_arithmetique_algebre(faits, objectif)
        elif domaine in ("GEOMETRIE_2D", "GEOMETRIE", "GEOMETRY"):
            out = _solve_geometrie_2d(faits, objectif)
        elif domaine in ("PHYSIQUE_MECANIQUE", "PHYSIQUE", "PHYSICS"):
            out = _solve_physique_mecanique(faits, objectif)
        elif domaine == "CHIMIE_STOICHIOMETRIE":
            from alix_bus_unifie_total import get_bus_unifie
            r = get_bus_unifie().dispatch_solveur("stoich: " + str(faits.get("equation", "")))
            out = {"ok": bool(r), "result": r["answer"] if r else None, "raw": r}
        elif domaine == "LOGIQUE_LMH":
            from alix_bus_unifie_total import get_bus_unifie
            r = get_bus_unifie().dispatch_solveur("lmh: " + str(faits.get("formule_texte", "")))
            out = {"ok": bool(r), "result": r["answer"] if r else None, "raw": r}
        elif domaine == "CAUSALITE_SIGNEE":
            from alix_bus_unifie_total import get_bus_unifie
            src, dst = faits.get("source"), faits.get("cible")
            q = f"abduction: {src} -> {dst}" if (src and dst) else f"abduction: {faits.get('texte', src or '')}"
            r = get_bus_unifie().dispatch_solveur(q)
            out = {"ok": bool(r), "result": r["answer"] if r else None, "raw": r}
        elif domaine == "CONTRAINTES_SMT":
            from alix_bus_unifie_total import get_bus_unifie
            r = get_bus_unifie().dispatch_solveur("smt: " + str(faits.get("texte_contraintes", "")))
            out = {"ok": bool(r), "result": r["answer"] if r else None, "raw": r}
        elif domaine == "OPTIMISATION_LP":
            from alix_logomate import AlixLogomate
            sens = "Maximiser" if str(faits.get("sens", "max")).lower().startswith("max") else "Minimiser"
            txt = f"{sens} {faits.get('fonction', '')} sous {' et '.join(faits.get('contraintes', []))}"
            r = AlixLogomate().analyser(txt)
            out = {"ok": r.statut == "OPTIMAL", "result": r.resume, "raw": r.donnees}
        else:
            out = {"ok": False, "error": f"Domaine Alix-IR inconnu : {domaine}"}
    except Exception as exc:
        out = {"ok": False, "error": f"{type(exc).__name__}: {exc}"}

    out["domaine"] = domaine
    out["exec_ms"] = round((time.perf_counter() - t0) * 1000.0, 2)
    matched = _match_choice(out, choices)
    if matched:
        out["matched_choice"] = matched
        out["result"] = matched
    return out


if __name__ == "__main__":
    # Auto-test unitaire des moteurs déterministes Alix-IR (0 LLM)
    tests = [
        (
            "Arithmetique modulaire",
            {"domaine": "ARITHMETIQUE_ALGEBRE", "faits": {"variables": [{"nom": "x", "type": "int", "min": 1, "max": 100}], "contraintes": [{"type": "mod", "expr": "x", "par": 3, "reste": 0}, {"type": "mod", "expr": "x", "par": 5, "reste": 0}]}, "objectif": {"type": "somme", "cible": "x"}},
            None,
        ),
        (
            "Arithmetique base-b",
            {"domaine": "ARITHMETIQUE_ALGEBRE", "faits": {"variables": [{"nom": "b", "type": "int", "min": 10}], "contraintes": [{"type": "divise", "diviseur": "base('17', b)", "dividende": "base('97', b)"}]}, "objectif": {"type": "somme", "cible": "b"}},
            None,
        ),
        (
            "Geometrie 2D affine + reflexions",
            {"domaine": "GEOMETRIE_2D", "faits": {"chaines_colineaires": [{"points": ["A", "D", "E", "B"], "longueurs": [4, 16, 8]}, {"points": ["A", "F", "G", "C"], "longueurs": [13, 52, 26]}], "transformations": [{"point": "M", "type": "reflexion", "de": "D", "par": "F"}, {"point": "N", "type": "reflexion", "de": "G", "par": "E"}], "aires_connues": [{"polygone": ["D", "E", "G", "F"], "valeur": 288}]}, "objectif": {"type": "aire", "polygone": ["A", "F", "N", "B", "C", "E", "M"]}},
            None,
        ),
        (
            "Physique collision 2D 3 disques",
            {"domaine": "PHYSIQUE_MECANIQUE", "faits": {"type_systeme": "collision_disques_2d", "corps": [{"id": 1, "masse": "m", "rayon": "R", "etat": "repos", "contact_avec": [2]}, {"id": 2, "masse": "m", "rayon": "R", "etat": "repos", "contact_avec": [1]}, {"id": 3, "masse": "m", "rayon": "R", "vitesse_initiale": "v", "direction": "vers_milieu_perpendiculaire", "cibles": [1, 2]}], "elastique": True, "friction": False, "simultanee": True}, "objectif": {"type": "vitesse_finale", "cible": 3}},
            ["v/3 opposite", "v/3 same", "0", "v/5 opposite", "v/5 same"],
        ),
    ]
    for label, ir, ch in tests:
        r = executer_alix_ir(ir, choices=ch)
        print(f"[{label}] ok={r['ok']} | {r['exec_ms']} ms | RESULT={r.get('result')}")
        for step in r.get("proof", []):
            print(f"    -> {step}")
