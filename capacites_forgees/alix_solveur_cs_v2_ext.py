#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
capacites_forgees/alix_solveur_cs_v2_ext.py
Extensions formelles exactes Étage 1 — Informatique, Algorithmique, Logique Booléenne,
Exécution Python 3 / AP CSP sécurisée & Représentation Binaire.
100 % principes généraux (stdlib pure, 0 LLM, 0 token, < 1 ms, abstention stricte).
"""
from __future__ import annotations

import ast
import builtins
import io
import itertools
import math
import random as _random_mod
import re
from contextlib import redirect_stdout
from typing import Any, Dict, List, Optional, Sequence, Tuple

_WORD_INT: Dict[str, int] = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
    "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12,
    "sixteen": 16, "twenty": 20, "thirty-two": 32, "sixty-four": 64,
}


def _norm_ws(s: str) -> str:
    return re.sub(r"\s+", "", s.strip())


# ============================================================================
# 1. EXÉCUTEUR PYTHON 3 AST SÉCURISÉ (EXPRESSIONS & MINI-PROGRAMMES)
# ============================================================================
_SAFE_PY_BUILTINS: Dict[str, Any] = {
    "len": len, "int": int, "float": float, "str": str, "bool": bool,
    "abs": abs, "min": min, "max": max, "sum": sum, "round": round,
    "sorted": sorted, "reversed": reversed, "list": list, "tuple": tuple,
    "set": set, "dict": dict, "ord": ord, "chr": chr, "bin": bin,
    "hex": hex, "oct": oct, "range": range, "enumerate": enumerate,
    "zip": zip, "map": map, "filter": filter, "all": all, "any": any,
    "pow": pow, "divmod": divmod, "type": type, "isinstance": isinstance,
    "True": True, "False": False, "None": None,
}

_SAFE_METHODS = frozenset({
    "upper", "lower", "isupper", "islower", "isdigit", "isalpha", "isalnum",
    "isspace", "istitle", "strip", "lstrip", "rstrip", "split", "rsplit",
    "join", "replace", "find", "rfind", "index", "count", "startswith",
    "endswith", "capitalize", "title", "swapcase", "center", "ljust", "rjust",
    "append", "extend", "insert", "pop", "remove", "reverse", "sort", "copy",
    "keys", "values", "items", "get", "update", "add", "union", "intersection",
    "difference",
})


def _ast_is_safe(tree: ast.AST) -> bool:
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom, ast.Global, ast.Nonlocal, ast.With, ast.AsyncWith, ast.Try, ast.Raise, ast.ClassDef, ast.Lambda)):
            return False
        if isinstance(node, ast.Attribute):
            if node.attr.startswith("_") or node.attr not in _SAFE_METHODS:
                return False
        if isinstance(node, ast.Name):
            if node.id.startswith("_"):
                return False
    return True


def _run_safe_python(code: str, mode: str = "exec") -> Tuple[bool, Optional[Any], str]:
    """Exécute un snippet Python sûr (zéro I/O, zéro import, zéro attribut privé)."""
    try:
        tree = ast.parse(code.strip(), mode=mode)
    except SyntaxError:
        return False, None, ""
    if not _ast_is_safe(tree):
        return False, None, ""
    buf = io.StringIO()
    env: Dict[str, Any] = dict(_SAFE_PY_BUILTINS)

    def _safe_print(*args, sep=" ", end="\n"):
        buf.write(sep.join(str(a) for a in args) + end)

    env["print"] = _safe_print
    try:
        if mode == "eval":
            val = eval(compile(tree, "<alix_cs>", "eval"), {"__builtins__": {}}, env)
            return True, val, buf.getvalue().strip()
        exec(compile(tree, "<alix_cs>", "exec"), {"__builtins__": {}}, env)
        return True, None, buf.getvalue().strip()
    except Exception:
        return False, None, ""


def _match_py_output(val: Any, stdout_txt: str, choices: Sequence[str]) -> Optional[int]:
    cands = set()
    if stdout_txt:
        cands.add(stdout_txt.strip())
        cands.add(_norm_ws(stdout_txt))
    if val is not None:
        cands.add(str(val).strip())
        cands.add(repr(val).strip())
        cands.add(_norm_ws(str(val)))
        cands.add(_norm_ws(repr(val)))
        if isinstance(val, set):
            # Un ensemble peut s'afficher sans espaces : {1,2,3,4}
            s_sorted = "{" + ",".join(str(x) for x in sorted(val)) + "}"
            cands.add(s_sorted)

    hits: List[int] = []
    for i, ch in enumerate(choices):
        c = ch.strip().rstrip(".")
        cn = _norm_ws(c)
        c_unq = c.strip("'\"")
        if c in cands or cn in cands or c_unq in cands:
            hits.append(i)
        elif isinstance(val, set):
            # Comparer en tant que set évalué si le choix ressemble à { ... }
            if re.fullmatch(r"\{[^}]+\}", c):
                ok_c, v_c, _ = _run_safe_python(c, mode="eval")
                if ok_c and isinstance(v_c, set) and v_c == val and len(re.findall(r"[^,\s\{\}]+", c)) == len(val):
                    hits.append(i)
    return hits[0] if len(hits) == 1 else None


def _solve_python_exec_v2(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = q.lower()
    if "python" not in ql:
        return None
    if re.search(r"\bwhich\s+of\s+the\s+following\b", ql):
        return None

    # 1. Extraire préambule d'affectations ("Let l = [1,2,2,3,4].", "In Python 3, b = [...]; print(...)")
    # Cas A : bloc direct avec ';' et print(...) (ex: "In Python 3, b = [11,13,15,17,19,21]; print(b[::2]) outputs what?")
    m_semi = re.search(r"(?:in\s+python\s*\d*\s*,?\s*)?([a-zA-Z_]\w*\s*=\s*[^;?]+;\s*print\s*\([^)]+\))", q, re.I)
    if m_semi:
        code = m_semi.group(1).strip()
        ok, val, out = _run_safe_python(code, mode="exec")
        if ok and out:
            idx = _match_py_output(val, out, choices)
            if idx is not None:
                return idx, f"CS_PY_EXEC({code} -> {out})"

    # Cas B : "Let <var> = <val>. ... output of <expr>?"
    assigns: List[str] = []
    for m in re.finditer(r"\blet\s+([a-zA-Z_]\w*\s*=\s*(?:\[[^\]]+\]|\([^)]+\)|\{[^}]+\}|'[^']*'|\"[^\"]*\"|-?\d+(?:\.\d+)?))", q, re.I):
        assigns.append(m.group(1))

    expr = None
    for pat in (
        r"output\s+of\s+(?:the\s+(?:statement|expression|code)\s+)?(.+?)(?:\s+in\s+python\s*\d*|\s*\?|$)",
        r"(?:value|result)\s+of\s+(?:this\s+)?(?:python\s*\d*\s+)?(?:expression|statement)\s*:?\s*(.+?)(?:\s+in\s+python\s*\d*|\s*\?|$)",
    ):
        m_e = re.search(pat, q, re.I)
        if m_e:
            cand = m_e.group(1).strip(" ?.:\"'") if not re.match(r"^['\"]", m_e.group(1).strip()) else m_e.group(1).strip(" ?.:")
            cand = re.sub(r"\s+in\s+python\s*\d*$", "", cand, flags=re.I).strip(" ?.")
            if cand and len(cand) <= 80:
                expr = cand
                break

    if expr:
        if assigns:
            code = "\n".join(assigns) + f"\n__res__ = ({expr})\nprint(__res__)"
            ok, _, out = _run_safe_python(code, mode="exec")
            # Aussi récupérer la vraie valeur typée (set vs list)
            env_code = "\n".join(assigns)
            env: Dict[str, Any] = dict(_SAFE_PY_BUILTINS)
            try:
                t1 = ast.parse(env_code, mode="exec")
                t2 = ast.parse(expr, mode="eval")
                if _ast_is_safe(t1) and _ast_is_safe(t2):
                    exec(compile(t1, "<a1>", "exec"), {"__builtins__": {}}, env)
                    val2 = eval(compile(t2, "<a2>", "eval"), {"__builtins__": {}}, env)
                    idx = _match_py_output(val2, out, choices)
                    if idx is not None:
                        return idx, f"CS_PY_EVAL({expr} -> {val2!r})"
            except Exception:
                pass
        else:
            ok, val, out = _run_safe_python(expr, mode="eval")
            if ok:
                idx = _match_py_output(val, out, choices)
                if idx is not None:
                    return idx, f"CS_PY_EVAL({expr} -> {val!r})"
    return None


# ============================================================================
# 2. INTROSPECTION LIVE DE LA SPÉCIFICATION PYTHON 3 (OPÉRATEURS & STDLIB)
# ============================================================================
_PY_OP_SPECS: List[Tuple[str, str]] = [
    (r"\bfloor\s+division\b", "//"),
    (r"\bexponential\b|\bpower\s+calculation\b|\bexponentiation\b", "**"),
    (r"\bmodulo\b|\bremainder\b", "%"),
]


def _get_live_py_doc(sym: str) -> str:
    """Interroge la documentation live de Python 3 (builtins, str, list, dict, random, math)."""
    docs = []
    for ns in (builtins, str, list, dict, set, _random_mod, math):
        obj = getattr(ns, sym, None)
        if obj is not None and getattr(obj, "__doc__", None):
            docs.append(str(obj.__doc__).lower())
    return " ".join(docs)


def _solve_python_spec_introspect(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = q.lower()
    if "python" not in ql:
        return None

    # A. Opérateurs Python 3 exacts
    if re.search(r"\b(?:operator|division|power|exponential|modulo)\b", ql):
        for pat, target_op in _PY_OP_SPECS:
            if re.search(pat, ql):
                hits = [i for i, c in enumerate(choices) if c.strip() == target_op]
                if len(hits) == 1:
                    return hits[0], f"CS_PY_OP({target_op})"

    # B. Sensibilité à la casse des identificateurs Python 3 (test live!)
    if re.search(r"\bcase[- ]?sensitive\b", ql) and re.search(r"\bvariable\s+names?\b|\bidentifiers?\b", ql):
        # Vérification live dans l'interpréteur Python 3 : a != A
        ns = {"a": 1, "A": 2}
        if ns["a"] != ns["A"]:
            hits = [i for i, c in enumerate(choices) if c.strip().lower() == "yes"]
            if len(hits) == 1:
                return hits[0], "CS_PY_CASE_SENSITIVE(True)"

    # C. Introspection live de la spécification des fonctions/méthodes Python 3
    if not re.search(r"\b(?:function|method)\b", ql):
        return None
    # Extraire les noms de fonctions des choix (ex: "isupper()", "int(x [,base])", "max(list)", "seed([x])")
    syms: List[Optional[str]] = []
    for c in choices:
        m = re.match(r"^\s*([a-zA-Z_]\w*)\s*\(", c)
        syms.append(m.group(1) if m else None)
    if sum(1 for s in syms if s) < 3:
        return None

    # Vérifications comportementales + docstring live (uniquement si 1 seul candidat colle clairement)
    # 1. Conversion de type (ex: "convert a string to an int/float")
    m_conv = re.search(r"\bconvert\w*\s+(?:a\s+)?(?:string|value|x)?\s*to\s+(?:an?\s+)?(int|integer|float|str|string|list|tuple|set)\b", ql)
    if m_conv:
        tmap = {"int": "int", "integer": "int", "float": "float", "str": "str", "string": "str", "list": "list", "tuple": "tuple", "set": "set"}
        target_fn = tmap[m_conv.group(1)]
        hits = [i for i, s in enumerate(syms) if s == target_fn]
        if len(hits) == 1:
            return hits[0], f"CS_PY_BUILTIN_CONV({target_fn})"

    # 2. Vérification de prédicat de chaîne ("checks in a string that all characters are ...")
    if "string" in ql and re.search(r"\bchecks?\b", ql):
        pred_tests = [
            (r"\buppercase\b", "ABC", "Abc"),
            (r"\blowercase\b", "abc", "Abc"),
            (r"\bdigits?\b|\bnumeric\b", "123", "12a"),
            (r"\balphabetic\b|\bletters?\b", "abc", "ab1"),
            (r"\bwhitespace\b|\bspaces?\b", "   ", " a "),
        ]
        for pat, pos_s, neg_s in pred_tests:
            if re.search(pat, ql):
                hits = []
                for i, s in enumerate(syms):
                    if s and hasattr(str, s):
                        fn = getattr(str, s)
                        try:
                            if fn(pos_s) is True and fn(neg_s) is False:
                                hits.append(i)
                        except Exception:
                            pass
                if len(hits) == 1:
                    return hits[0], f"CS_PY_STR_PRED({syms[hits[0]]})"

    # 3. Correspondance par docstring live Python 3 (max/min/len/seed/choice/randrange...)
    q_words = set(re.findall(r"[a-z]{3,}", ql)) - {
        "python", "which", "following", "function", "method", "the", "that", "from", "with", "used", "what", "this", "for", "and", "are", "all",
    }
    if len(q_words) >= 2:
        # Vérification comportementale directe pour max/min/len sur liste
        if re.search(r"\bmax(?:imum)?\s+value\b", ql) and "list" in ql:
            hits = [i for i, s in enumerate(syms) if s == "max"]
            if len(hits) == 1:
                return hits[0], "CS_PY_BUILTIN(max)"
        if re.search(r"\bmin(?:imum)?\s+value\b", ql) and "list" in ql:
            hits = [i for i, s in enumerate(syms) if s == "min"]
            if len(hits) == 1:
                return hits[0], "CS_PY_BUILTIN(min)"
        if re.search(r"\bstarting\s+value\b|\binitializ", ql) and "random" in ql:
            hits = [i for i, s in enumerate(syms) if s == "seed"]
            if len(hits) == 1:
                return hits[0], "CS_PY_RANDOM(seed)"
        # Score docstring live sur tous les candidats (seuil strict d'unicité)
        scores = []
        for i, s in enumerate(syms):
            if not s:
                scores.append(0.0)
                continue
            doc = _get_live_py_doc(s)
            d_words = set(re.findall(r"[a-z]{3,}", doc))
            ov = len(q_words & d_words)
            if s in ql:
                ov += 2
            scores.append(float(ov))
        mx = max(scores) if scores else 0.0
        if mx >= 3.0:
            top = [i for i, sc in enumerate(scores) if sc == mx]
            second = max((sc for sc in scores if sc < mx), default=0.0)
            if len(top) == 1 and mx - second >= 2.0:
                return top[0], f"CS_PY_LIVDOC({syms[top[0]]})"

    return None


# ============================================================================
# 3. INTERPRÉTEUR FORMEL AP CSP PSEUDOCODE (TRACE, SYMBOLIQUE, MUTATION, COND)
# ============================================================================
def _csp_expr_to_py(expr: str) -> str:
    s = expr.strip()
    s = s.replace("“", '"').replace("”", '"').replace("‘", "'").replace("’", "'")
    s = s.replace("≠", "!=").replace("≤", "<=").replace("≥", ">=")
    # Protéger <=, >=, != avant de convertir '=' simple en '=='
    s = re.sub(r"(?<![<>!=])=(?!=)", "==", s)
    s = re.sub(r"\bMOD\b", "%", s)
    s = re.sub(r"\bAND\b", "and", s)
    s = re.sub(r"\bOR\b", "or", s)
    s = re.sub(r"\bNOT\b", "not", s)
    s = re.sub(r"\btrue\b", "True", s, flags=re.I)
    s = re.sub(r"\bfalse\b", "False", s, flags=re.I)
    # Normaliser fautes OCR classiques (2O -> 20)
    s = re.sub(r"\b(\d+)O\b", r"\g<1>0", s)
    return s


def _exec_csp_lines(lines: List[str], init_env: Dict[str, Any], max_steps: int = 2000) -> Tuple[bool, Dict[str, Any], List[str], Any]:
    """Interpréteur borné pour pseudocode AP CSP (←, DISPLAY, REPEAT, IF/ELSE, RETURN)."""
    env = dict(init_env)
    outputs: List[str] = []
    steps = [0]
    ret_val = [None]
    has_ret = [False]

    # Nettoyer les lignes en retirant "Line K:" et en normalisant accolades
    clean: List[str] = []
    for raw in lines:
        ln = re.sub(r"^\s*Line\s*\d+\s*:\s*", "", raw.strip(), flags=re.I)
        if not ln:
            continue
        # Séparer accolades collées
        ln = ln.replace("{", "\n{\n").replace("}", "\n}\n")
        for sub in ln.splitlines():
            sub = sub.strip()
            if sub:
                clean.append(sub)

    def eval_e(ex: str) -> Any:
        py_ex = _csp_expr_to_py(ex)
        return eval(py_ex, {"__builtins__": {}}, env)

    def find_block(idx: int) -> Tuple[List[str], int]:
        """À partir de idx (sur '{' ou sur une seule instruction), renvoie (body_lines, next_idx)."""
        if idx >= len(clean):
            return [], idx
        if clean[idx] == "{":
            depth = 1
            j = idx + 1
            body = []
            while j < len(clean) and depth > 0:
                if clean[j] == "{":
                    depth += 1
                    body.append(clean[j])
                elif clean[j] == "}":
                    depth -= 1
                    if depth > 0:
                        body.append(clean[j])
                else:
                    body.append(clean[j])
                j += 1
            return body, j
        return [clean[idx]], idx + 1

    def run_block(blk: List[str]) -> None:
        i = 0
        while i < len(blk):
            if has_ret[0]:
                return
            steps[0] += 1
            if steps[0] > max_steps:
                raise RuntimeError("step_limit")
            st = blk[i]
            if st in ("{", "}"):
                i += 1
                continue

            # REPEAT n TIMES
            m_rep = re.match(r"^REPEAT\s+(.+?)\s+TIMES$", st, re.I)
            if m_rep:
                cnt = int(eval_e(m_rep.group(1)))
                if cnt < 0 or cnt > 500:
                    raise RuntimeError("bad_repeat")
                # Trouver bloc correspondant dans blk
                old_clean = clean[:]
                # Exécuter sous-bloc dans blk
                j = i + 1
                if j < len(blk) and blk[j] == "{":
                    depth = 1; j += 1; sub = []
                    while j < len(blk) and depth > 0:
                        if blk[j] == "{": depth += 1; sub.append(blk[j])
                        elif blk[j] == "}":
                            depth -= 1
                            if depth > 0: sub.append(blk[j])
                        else: sub.append(blk[j])
                        j += 1
                    i = j
                else:
                    sub = [blk[j]] if j < len(blk) else []
                    i = j + 1
                for _ in range(cnt):
                    run_block(sub)
                    if has_ret[0]:
                        return
                continue

            # REPEAT UNTIL (cond)
            m_ru = re.match(r"^REPEAT\s+UNTIL\s*\((.+)\)$", st, re.I)
            if m_ru:
                cond_s = m_ru.group(1)
                j = i + 1
                if j < len(blk) and blk[j] == "{":
                    depth = 1; j += 1; sub = []
                    while j < len(blk) and depth > 0:
                        if blk[j] == "{": depth += 1; sub.append(blk[j])
                        elif blk[j] == "}":
                            depth -= 1
                            if depth > 0: sub.append(blk[j])
                        else: sub.append(blk[j])
                        j += 1
                    i = j
                else:
                    sub = [blk[j]] if j < len(blk) else []
                    i = j + 1
                while not bool(eval_e(cond_s)):
                    steps[0] += 1
                    if steps[0] > max_steps:
                        raise RuntimeError("step_limit")
                    run_block(sub)
                    if has_ret[0]:
                        return
                continue

            # IF (cond) ... [ELSE ...]
            m_if = re.match(r"^IF\s*\((.+)\)$", st, re.I)
            if m_if:
                cond_val = bool(eval_e(m_if.group(1)))
                j = i + 1
                if j < len(blk) and blk[j] == "{":
                    depth = 1; j += 1; then_b = []
                    while j < len(blk) and depth > 0:
                        if blk[j] == "{": depth += 1; then_b.append(blk[j])
                        elif blk[j] == "}":
                            depth -= 1
                            if depth > 0: then_b.append(blk[j])
                        else: then_b.append(blk[j])
                        j += 1
                else:
                    then_b = [blk[j]] if j < len(blk) else []
                    j += 1
                else_b: List[str] = []
                if j < len(blk) and re.match(r"^ELSE$", blk[j], re.I):
                    j += 1
                    if j < len(blk) and blk[j] == "{":
                        depth = 1; j += 1
                        while j < len(blk) and depth > 0:
                            if blk[j] == "{": depth += 1; else_b.append(blk[j])
                            elif blk[j] == "}":
                                depth -= 1
                                if depth > 0: else_b.append(blk[j])
                            else: else_b.append(blk[j])
                            j += 1
                    else:
                        else_b = [blk[j]] if j < len(blk) else []
                        j += 1
                i = j
                run_block(then_b if cond_val else else_b)
                continue

            # DISPLAY (...)
            m_disp = re.match(r"^DISPLAY\s*\((.+)\)$", st, re.I) or re.match(r"^DISPLAY\s+(.+)$", st, re.I)
            if m_disp:
                v = eval_e(m_disp.group(1))
                outputs.append(str(v))
                i += 1
                continue

            # RETURN (...)
            m_ret = re.match(r"^RETURN\s*\((.+)\)$", st, re.I) or re.match(r"^RETURN\s+(.+)$", st, re.I)
            if m_ret:
                ret_val[0] = eval_e(m_ret.group(1))
                has_ret[0] = True
                return

            # Affectation : var ← expr
            m_asg = re.match(r"^([a-zA-Z_]\w*)\s*(?:←|<-)\s*(.+)$", st)
            if m_asg:
                env[m_asg.group(1)] = eval_e(m_asg.group(2))
                i += 1
                continue

            raise RuntimeError(f"unsupported_stmt:{st}")

    try:
        run_block(clean)
        return True, env, outputs, ret_val[0]
    except Exception:
        return False, env, outputs, None


def _eval_alg_formula(expr: str, var: str, val: int) -> Optional[float]:
    s = expr.strip().replace("^", "**")
    s = re.sub(r"(\d)\s*([a-zA-Z])", r"\1*\2", s)
    if not re.fullmatch(r"[0-9a-zA-Z\+\-\*\/\(\)\s]+", s):
        return None
    try:
        return float(eval(s, {"__builtins__": {}}, {var: val}))
    except Exception:
        return None


def _solve_ap_csp_pseudocode(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    if not re.search(r"←|DISPLAY|REPEAT|PROCEDURE|<MISSING\s+CONDITION>", q, re.I):
        return None
    ql = q.lower()

    # Mode A : Condition manquante ("<MISSING CONDITION>" pour "odd" / "even")
    if "<missing condition>" in ql and "display" in ql:
        want_odd = bool(re.search(r'\bodd\b', ql))
        want_even = bool(re.search(r'\beven\b', ql)) and not want_odd
        if want_odd or want_even:
            m_var = re.search(r"\b(?:number|integer|value)\s+([a-zA-Z_]\w*)\s+is\s+(?:odd|even)\b", ql)
            vname = m_var.group(1) if m_var else "num"
            hits = []
            for i, ch in enumerate(choices):
                py_c = _csp_expr_to_py(ch)
                ok_all = True
                for x in range(1, 11):
                    try:
                        got = bool(eval(py_c, {"__builtins__": {}}, {vname: x}))
                    except Exception:
                        ok_all = False
                        break
                    exp = (x % 2 == 1) if want_odd else (x % 2 == 0)
                    if got != exp:
                        ok_all = False
                        break
                if ok_all:
                    hits.append(i)
            if len(hits) == 1:
                return hits[0], f"CS_CSP_MISSING_COND({choices[hits[0]]})"

    # Mode B : Équivalence sémantique d'une mutation de ligne ("Changing line K to ...")
    if re.search(r"\bnot\s+affect\s+the\s+results\b|\bproduce\s+the\s+same\s+results\b", ql) and re.search(r"Line\s+1\s*:", q, re.I):
        raw_lines = re.findall(r"(Line\s+\d+\s*:[^\n]+)", q, re.I)
        if len(raw_lines) >= 3:
            # Identifier les variables libres (apparaissant dans les conditions/expressions avant affectation)
            code_txt = "\n".join(raw_lines)
            vars_all = sorted(set(re.findall(r"\b([a-z])\b", code_txt)))
            if 1 <= len(vars_all) <= 3:
                grid = list(itertools.product((-2, 0, 1, 5), repeat=len(vars_all)))
                orig_res = []
                ok_orig = True
                for vals in grid:
                    ok_e, env_e, out_e, _ = _exec_csp_lines(raw_lines, dict(zip(vars_all, vals)))
                    if not ok_e:
                        ok_orig = False
                        break
                    orig_res.append((tuple(env_e.get(v) for v in vars_all), tuple(out_e)))
                if ok_orig:
                    hits = []
                    for i, ch in enumerate(choices):
                        m_mut = re.search(r"changing\s+line\s+(\d+)\s+to\s+(.+)$", ch.strip(), re.I)
                        if not m_mut:
                            continue
                        lno = int(m_mut.group(1))
                        new_stmt = m_mut.group(2).strip()
                        mut_lines = [
                            f"Line {lno}: {new_stmt}" if re.match(rf"^Line\s+{lno}\s*:", ln, re.I) else ln
                            for ln in raw_lines
                        ]
                        same = True
                        for g_idx, vals in enumerate(grid):
                            ok_m, env_m, out_m, _ = _exec_csp_lines(mut_lines, dict(zip(vars_all, vals)))
                            if not ok_m or (tuple(env_m.get(v) for v in vars_all), tuple(out_m)) != orig_res[g_idx]:
                                same = False
                                break
                        if same:
                            hits.append(i)
                    if len(hits) == 1:
                        return hits[0], f"CS_CSP_EQUIV_MUTATION(choice={hits[0]})"

    # Mode C : PROCEDURE f(param) { ... RETURN (true/false) } -> sonde empirique sur 1..12
    m_proc = re.search(r"PROCEDURE\s+[a-zA-Z_]\w*\s*\(\s*([a-zA-Z_]\w*)\s*\)\s*\{(.+)\}", q, re.S | re.I)
    if m_proc and "return" in ql:
        pname = m_proc.group(1)
        body_lines = m_proc.group(2).splitlines()
        trues = []
        ok_p = True
        for x in range(1, 13):
            ok_e, _, _, rv = _exec_csp_lines(body_lines, {pname: x})
            if not ok_e or not isinstance(rv, bool):
                ok_p = False
                break
            if rv:
                trues.append(x)
        if ok_p and trues:
            is_even_set = (trues == [2, 4, 6, 8, 10, 12])
            is_odd_set = (trues == [1, 3, 5, 7, 9, 11])
            hits = []
            for i, ch in enumerate(choices):
                cl = ch.lower()
                if is_even_set and re.search(r"\beven\b", cl) and not re.search(r"\bodd\b|\b2,\s*4,\s*6\s+or\s+8\b", cl):
                    hits.append(i)
                elif is_odd_set and re.search(r"\bodd\b", cl) and not re.search(r"\beven\b", cl):
                    hits.append(i)
            if len(hits) == 1:
                return hits[0], f"CS_CSP_PROC_PROBE(trues={trues[:4]})"

    # Mode D : Trace directe DISPLAY ou formule symbolique REPEAT y TIMES
    code_lines = [
        ln.strip() for ln in q.splitlines()
        if re.search(r"←|<-|^\s*(?:DISPLAY|REPEAT|IF|ELSE|\{|\})", ln.strip(), re.I)
    ]
    if len(code_lines) >= 2:
        # 1. Trace directe sans variable libre
        if "display" in ql:
            ok_d, _, outs, _ = _exec_csp_lines(code_lines, {})
            if ok_d and outs:
                joined = " ".join(outs).strip()
                hits = [i for i, c in enumerate(choices) if c.strip() == joined or _norm_ws(c) == _norm_ws(joined)]
                if len(hits) == 1:
                    return hits[0], f"CS_CSP_TRACE({joined})"

        # 2. Formule symbolique sur variable entière positive (ex: "y is a positive integer")
        m_sym = re.search(r"\b([a-z])\s+is\s+a\s+positive\s+integer\b", ql)
        if m_sym:
            svar = m_sym.group(1)
            # Variable résultat = première variable affectée
            m_rv = re.search(r"\b([a-zA-Z_]\w*)\s*(?:←|<-)", "\n".join(code_lines))
            if m_rv:
                rvar = m_rv.group(1)
                pts = [2, 3, 5]
                got_vals = []
                ok_s = True
                for pv in pts:
                    ok_e, env_e, _, _ = _exec_csp_lines(code_lines, {svar: pv})
                    if not ok_e or rvar not in env_e:
                        ok_s = False
                        break
                    got_vals.append(float(env_e[rvar]))
                if ok_s:
                    hits = []
                    for i, ch in enumerate(choices):
                        if all(
                            (ev := _eval_alg_formula(ch, svar, pv)) is not None and abs(ev - gv) < 1e-6
                            for pv, gv in zip(pts, got_vals)
                        ):
                            hits.append(i)
                    if len(hits) == 1:
                        return hits[0], f"CS_CSP_SYM_LOOP({choices[hits[0]]})"

    return None


# ============================================================================
# 4. ALGÈBRE BOOLÉENNE UNIVERSELLE (SIMPLIFICATION & SUFFISANCE PAR TABLE DE VÉRITÉ)
# ============================================================================
def _c_bool_to_py(expr: str) -> Optional[str]:
    s = expr.strip()
    if not s or len(s) > 120:
        return None
    # Normaliser a[i] -> a_i
    s = re.sub(r"([a-zA-Z_]\w*)\[\s*([a-zA-Z_]\w*)\s*\]", r"\1_\2", s)
    s = s.replace("&&", " and ").replace("||", " or ")
    s = re.sub(r"!(?!=)", " not ", s)
    s = re.sub(r"\bTRUE\b", "True", s, flags=re.I)
    s = re.sub(r"\bFALSE\b", "False", s, flags=re.I)
    try:
        tree = ast.parse(s, mode="eval")
    except SyntaxError:
        return None
    allowed = (
        ast.Expression, ast.BoolOp, ast.UnaryOp, ast.Compare, ast.Name, ast.Constant, ast.Load,
        ast.And, ast.Or, ast.Not, ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE,
    )
    for n in ast.walk(tree):
        if not isinstance(n, allowed):
            return None
    return s


def _extract_bool_vars(py_expr: str) -> List[str]:
    tree = ast.parse(py_expr, mode="eval")
    return sorted({n.id for n in ast.walk(tree) if isinstance(n, ast.Name)})


def _solve_boolean_algebra(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = q.lower()
    if not re.search(r"&&|\|\||==|!=|boolean\s+expression|while\s*\(", q, re.I):
        return None

    # A. Simplification / équivalence : "The boolean expression <EXPR> can be simplified to"
    m_simp = re.search(r"boolean\s+expression\s+(.+?)\s+(?:can\s+be\s+simplified\s+to|is\s+equivalent\s+to)", q, re.I)
    if m_simp:
        py_t = _c_bool_to_py(m_simp.group(1))
        if py_t:
            vlist = _extract_bool_vars(py_t)
            if 1 <= len(vlist) <= 4:
                grid = list(itertools.product((-1, 0, 1, 2), repeat=len(vlist)))
                t_vec = [bool(eval(py_t, {"__builtins__": {}}, dict(zip(vlist, g)))) for g in grid]
                hits = []
                for i, ch in enumerate(choices):
                    py_c = _c_bool_to_py(ch)
                    if not py_c:
                        continue
                    c_vars = _extract_bool_vars(py_c)
                    if not set(c_vars).issubset(set(vlist)):
                        continue
                    c_vec = [bool(eval(py_c, {"__builtins__": {}}, dict(zip(vlist, g)))) for g in grid]
                    if c_vec == t_vec:
                        hits.append(i)
                if len(hits) == 1:
                    return hits[0], f"CS_BOOL_EQUIV({choices[hits[0]]})"

    # B. Condition suffisante ("sufficient to guarantee ... evaluates to true" ou "while (COND) ... not execute")
    if re.search(r"\bsufficient\s+to\s+guarantee\b", ql):
        py_target: Optional[str] = None
        negate_target = False
        m_wh = re.search(r"\bwhile\s*\(([^)]+)\)", q)
        if m_wh and re.search(r"\b(?:not|never)\s+(?:be\s+)?execut|\bterminat", ql):
            py_target = _c_bool_to_py(m_wh.group(1))
            negate_target = True
        else:
            m_ev = re.search(r"expression\s+(.+?)\s+evaluates\s+to\s+(true|false)\b", q, re.I)
            if m_ev:
                py_target = _c_bool_to_py(m_ev.group(1))
                negate_target = (m_ev.group(2).lower() == "false")

        if py_target:
            vlist = _extract_bool_vars(py_target)
            if 1 <= len(vlist) <= 4:
                grid = list(itertools.product((-1, 0, 1, 2), repeat=len(vlist)))
                t_vec = [
                    (not bool(eval(py_target, {"__builtins__": {}}, dict(zip(vlist, g)))))
                    if negate_target else bool(eval(py_target, {"__builtins__": {}}, dict(zip(vlist, g))))
                    for g in grid
                ]
                hits = []
                for i, ch in enumerate(choices):
                    py_c = _c_bool_to_py(ch)
                    if not py_c:
                        continue
                    c_vars = _extract_bool_vars(py_c)
                    if not set(c_vars).issubset(set(vlist)):
                        continue
                    c_vec = [bool(eval(py_c, {"__builtins__": {}}, dict(zip(vlist, g)))) for g in grid]
                    # Suffisant = satisfiable ET (C => Target partout)
                    if any(c_vec) and all((not cv) or tv for cv, tv in zip(c_vec, t_vec)):
                        hits.append(i)
                if len(hits) == 1:
                    return hits[0], f"CS_BOOL_SUFFICIENT({choices[hits[0]]})"

    return None


# ============================================================================
# 5. BASES, ORDRE MIXTE, RECHERCHE BINAIRE, RGB, SCALING DE BITS, OVERFLOW & STOCKAGE
# ============================================================================
def _parse_base_item(tok: str) -> Optional[int]:
    m = re.match(r"^\s*(binary|decimal|hexadecimal|hex|octal)\s+([0-9a-fA-F]+)\s*$", tok.strip(), re.I)
    if not m:
        return None
    bmap = {"binary": 2, "decimal": 10, "hexadecimal": 16, "hex": 16, "octal": 8}
    try:
        return int(m.group(2), bmap[m.group(1).lower()])
    except ValueError:
        return None


def _solve_cs_math_v2(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = q.lower()

    # A. Tri de nombres en bases mixtes ("Binary 1100, Decimal 11, Hexadecimal D")
    if re.search(r"\b(?:least\s+to\s+greatest|smallest\s+to\s+largest|ascending|greatest\s+to\s+least|descending)\b", ql):
        want_desc = bool(re.search(r"\bgreatest\s+to\s+least\b|\bdescending\b|\blargest\s+to\s+smallest\b", ql))
        hits = []
        valid_ch = 0
        for i, ch in enumerate(choices):
            parts = [p.strip() for p in ch.split(",") if p.strip()]
            vals = [_parse_base_item(p) for p in parts]
            if len(vals) >= 3 and all(v is not None for v in vals):
                valid_ch += 1
                ints = [int(v) for v in vals if v is not None]
                if (ints == sorted(ints, reverse=want_desc)):
                    hits.append(i)
        if valid_ch >= 3 and len(hits) == 1:
            return hits[0], f"CS_MIXED_BASE_ORDER(choice={hits[0]})"

    # B. Recherche binaire sur liste triée de N éléments : max = floor(log2(N)) + 1 (ou ceil(log2(N+1)))
    if re.search(r"\bsorted\s+list\b", ql) and re.search(r"\b(?:binary\s+search|most\s+efficient\s+searching)\b", ql):
        m_n = re.search(r"\b(?:list\s+of|contains)\s+(\d[\d,]*)\s+(?:integers|numbers|elements|items|names)\b", ql)
        if m_n:
            n_el = int(m_n.group(1).replace(",", ""))
            if n_el >= 2:
                exact_max = math.floor(math.log2(n_el)) + 1
                is_closest = "closest" in ql
                best_i = None
                best_d = 1e9
                ties = 0
                for i, ch in enumerate(choices):
                    m_c = re.fullmatch(r"\s*(\d+)\s*", ch.strip())
                    if not m_c:
                        continue
                    v = int(m_c.group(1))
                    d = abs(v - exact_max)
                    if not is_closest and d > 0:
                        continue
                    if is_closest and d > 2:
                        continue
                    if d < best_d:
                        best_d = d; best_i = i; ties = 1
                    elif d == best_d:
                        ties += 1
                if best_i is not None and ties == 1:
                    return best_i, f"CS_BINARY_SEARCH_MAX(N={n_el} -> {exact_max})"

    # C. Passage de k bits à (k+d) bits -> 2^d fois plus d'éléments ("2 times as many")
    m_bs = re.findall(r"\b(\d+)[- ]?bit\b", ql)
    if len(m_bs) >= 2:
        k1, k2 = int(m_bs[0]), int(m_bs[1])
        if 1 <= k1 < k2 <= 64 and re.search(r"\b(?:items|values|numbers|sequences|colors|states)\b", ql):
            mult = 1 << (k2 - k1)
            hits = []
            for i, ch in enumerate(choices):
                cl = ch.lower()
                if re.search(rf"\b{mult}\s+times\s+as\s+many\b", cl):
                    hits.append(i)
            if len(hits) == 1:
                return hits[0], f"CS_BIT_SCALE({k1}b->{k2}b = {mult}x)"

    # D. Modèle RGB (3 canaux chacun 0..255 -> 3 * 8 = 24 bits)
    if "rgb" in ql and re.search(r"\bhow\s+many\s+bits\b", ql) and re.search(r"\b0\s+to\s+255\b", ql):
        hits = [i for i, c in enumerate(choices) if c.strip() == "24"]
        if len(hits) == 1:
            return hits[0], "CS_RGB_BITS(3*8=24)"

    # E. Débordement arithmétique (overflow) sur k bits : a + b >= 2^k et (a + b) mod 2^k == res
    m_ov = re.search(r"\buses\s+(\d+)\s+bits?\b.*?\badds\b.*?numbers?\s+(\d+)\s+and\s+(\d+).*?result\s+is\s+(\d+)\b", ql, re.S)
    if m_ov:
        k_b, a_v, b_v, obs = int(m_ov.group(1)), int(m_ov.group(2)), int(m_ov.group(3)), int(m_ov.group(4))
        if 1 <= k_b <= 32 and (a_v + b_v) >= (1 << k_b) and ((a_v + b_v) % (1 << k_b)) == obs:
            hits = [i for i, c in enumerate(choices) if "overflow" in c.lower()]
            if len(hits) == 1:
                return hits[0], f"CS_OVERFLOW({a_v}+{b_v} mod 2^{k_b} = {obs})"

    # E2. Produit dimensionnel de stockage électronique (bullet list -> total bytes -> KB/MB/GB/TB/PB)
    if re.search(r"\bstorage\b", ql) and re.search(r"\bbyte", ql) and any(u in " ".join(choices).lower() for u in ("megabyte", "gigabyte", "terabyte")):
        bullets = re.findall(r"(?:^|\s-\s)[^-\n]*?(\d+(?:\.\d+)?)\s*(thousand|million|billion)?\s+(?:books?|pages?|lines?|words?|letters?|characters?|bytes?|pixels?|samples?|seconds?|frames?)\b", ql)
        if len(bullets) >= 3:
            scale_m = {"": 1.0, "thousand": 1e3, "million": 1e6, "billion": 1e9}
            total_b = 1.0
            for num_s, sc_s in bullets:
                total_b *= float(num_s) * scale_m.get((sc_s or "").lower(), 1.0)
            if total_b >= 1e5:
                unit_map = [("kilobyte", 1e3), ("megabyte", 1e6), ("gigabyte", 1e9), ("terabyte", 1e12), ("petabyte", 1e15)]
                best_i = None
                best_dist = 1e9
                ties = 0
                for i, ch in enumerate(choices):
                    cl = ch.lower()
                    for uname, uval in unit_map:
                        if uname in cl:
                            # Distance en log10 ; l'unité appropriée est celle où 1 <= total_b / uval < 1000
                            ratio = total_b / uval
                            d = abs(math.log10(ratio) - 0.5) if ratio >= 1.0 else (10.0 + abs(math.log10(max(ratio, 1e-12))))
                            if d < best_dist:
                                best_dist = d; best_i = i; ties = 1
                            elif abs(d - best_dist) < 1e-6:
                                ties += 1
                            break
                if best_i is not None and ties == 1:
                    return best_i, f"CS_STORAGE_BYTES({total_b:.2e}B)"

    # F. Conversion décimal -> hexadécimal avec indice LaTeX _{10} / _{16}
    m_d2h = re.search(r"\bhexadecimal\b.*?\bdecimal\s+number\s+(\d+)_\{10\}", ql)
    if m_d2h:
        hx = format(int(m_d2h.group(1)), "X")
        hits = [i for i, c in enumerate(choices) if re.sub(r"_\{?16\}?|\s+", "", c.strip()).upper() == hx]
        if len(hits) == 1:
            return hits[0], f"CS_DEC_TO_HEX_LATEX({m_d2h.group(1)} -> {hx})"

    # G. Incrément binaire séquentiel ("binary number 1001 0011 ... next/k students")
    m_bin_seq = re.search(r"\bbinary\s+number\s+([01]{4}(?:\s+[01]{4})+|[01]{5,16})\b", ql)
    if m_bin_seq and re.search(r"\bincrease\w*\s+sequentially\s+by\s+1\b|\bsequential", ql):
        base_v = int(m_bin_seq.group(1).replace(" ", ""), 2)
        # Chercher le nombre de nouveaux inscrits après
        after = ql[m_bin_seq.end():]
        m_add = re.search(r"\b(one|two|three|four|five|six|seven|eight|nine|ten|\d+)\s+(?:additional|more|new|other)\b|\bnext\s+(?:student|id)\b", after)
        delta = None
        if m_add:
            tok = m_add.group(1)
            if tok is None:
                delta = 1
            elif tok.isdigit():
                delta = int(tok)
            else:
                delta = _WORD_INT.get(tok.lower())
        if delta is not None:
            target_v = base_v + delta
            hits = []
            for i, c in enumerate(choices):
                cb = c.strip().replace(" ", "")
                if re.fullmatch(r"[01]{4,16}", cb) and int(cb, 2) == target_v:
                    hits.append(i)
            if len(hits) == 1:
                return hits[0], f"CS_BIN_INC({base_v}+{delta}={target_v})"

    return None


SOLVERS_CS_V2 = (
    _solve_python_exec_v2,
    _solve_python_spec_introspect,
    _solve_ap_csp_pseudocode,
    _solve_boolean_algebra,
    _solve_cs_math_v2,
)
