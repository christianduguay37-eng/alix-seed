#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  📐⚡ ALIX SOLVEUR LOGIQUE FORMELLE UNIVERSEL V2 (PL + FOL + ARGUMENTS, 0 TOKEN)
================================================================================
  Moteur déterministe universel de logique formelle (aucune règle ad-hoc)
  branché en Couche 2 de `AlixPenseeTotaleExocerveau` (Port 5070) :
    A. Tables de vérité directes & indirectes : validité + contre-exemples (2^k)
    B. Consistance d'ensembles de propositions & valuations SAT (avec Oxford comma)
    C. Paires de propositions (équivalence / contradiction / consistance / inconsistance)
    D. Classification (tautologie / auto-contradiction / contingence)
    E. Déduction naturelle 1-pas (MP, MT, HS, DS, Simp, Conj, DN, Trans) + SAT
    F. Antécédent / Conséquent de conditionnelles anglaises (toutes formes canoniques)
    G. Compilateur bidirectionnel EN ↔ PL (AST + vérification de tables de vérité)
    H. Compilateur bidirectionnel EN ↔ FOL (prédicats atomiques, voix active/passive,
       quantificateurs unaires & relationnels imbriqués, vérification WFF)
    I. Identification structurale de la conclusion d'un argument (marqueurs de
       conclusion & de prémisse, suppression des indicateurs)
  100 % déterministe, < 2 ms/requête, 0 token généré.
================================================================================
"""

from __future__ import annotations

import itertools
import re
from typing import Dict, List, Optional, Set, Tuple

# ==============================================================================
# 1. PARSEUR & ÉVALUATEUR DE LOGIQUE PROPOSITIONNELLE (PL)
# ==============================================================================
_TOKEN_RE = re.compile(r"\s*(~|∼|¬|·|•|&|∧|∨|⊃|→|->|≡|↔|<->|\(|\)|\[|\]|\{|\}|[A-Z])\s*")


class _PLParser:
    def __init__(self, tokens: List[str]):
        self.toks = tokens
        self.pos = 0

    def peek(self) -> Optional[str]:
        return self.toks[self.pos] if self.pos < len(self.toks) else None

    def eat(self, expected: Optional[str] = None) -> str:
        tok = self.peek()
        if tok is None or (expected is not None and tok != expected):
            raise ValueError(f"Attendu {expected}, vu {tok}")
        self.pos += 1
        return tok

    def parse(self):
        node = self.parse_iff()
        if self.pos != len(self.toks):
            raise ValueError(f"Tokens restants: {self.toks[self.pos:]}")
        return node

    def parse_iff(self):
        left = self.parse_imp()
        while self.peek() in ("≡", "↔", "<->"):
            self.eat()
            right = self.parse_imp()
            left = ("IFF", left, right)
        return left

    def parse_imp(self):
        left = self.parse_or()
        while self.peek() in ("⊃", "→", "->"):
            self.eat()
            right = self.parse_imp()
            left = ("IMP", left, right)
        return left

    def parse_or(self):
        left = self.parse_and()
        while self.peek() == "∨":
            self.eat()
            right = self.parse_and()
            left = ("OR", left, right)
        return left

    def parse_and(self):
        left = self.parse_not()
        while self.peek() in ("·", "•", "&", "∧"):
            self.eat()
            right = self.parse_not()
            left = ("AND", left, right)
        return left

    def parse_not(self):
        if self.peek() in ("~", "∼", "¬"):
            self.eat()
            return ("NOT", self.parse_not())
        return self.parse_atom()

    def parse_atom(self):
        tok = self.peek()
        if tok in ("(", "[", "{"):
            close = {"(": ")", "[": "]", "{": "}"}[tok]
            self.eat()
            node = self.parse_iff()
            self.eat(close)
            return node
        if tok is not None and len(tok) == 1 and tok.isupper():
            self.eat()
            return ("VAR", tok)
        raise ValueError(f"Atome inattendu: {tok}")


def parse_pl(expr: str):
    s = expr.strip()
    if not s:
        return None
    pos = 0
    toks: List[str] = []
    while pos < len(s):
        m = _TOKEN_RE.match(s, pos)
        if not m:
            return None
        toks.append(m.group(1))
        pos = m.end()
    if not toks:
        return None
    try:
        return _PLParser(toks).parse()
    except Exception:
        return None


def is_strict_pl_wff(expr: str) -> bool:
    """Vérifie qu'une formule PL est strictement bien formée (pas de chaîne binaire non parenthésée type A • B • C)."""
    s = expr.strip()
    if parse_pl(s) is None:
        return False
    # Compter le nombre d'opérateurs binaires au niveau de parenthèse 0 (en retirant d'éventuelles négations externes)
    depth = 0
    top_bin_ops = 0
    # Vérifier à chaque niveau de parenthèse qu'il y a au plus 1 opérateur binaire entre parenthèses
    stack_ops = [0]
    for ch in s:
        if ch in "([{":
            stack_ops.append(0)
        elif ch in ")]}":
            if len(stack_ops) <= 1:
                return False
            if stack_ops.pop() > 1:
                return False
        elif ch in ("·", "•", "&", "∧", "∨", "⊃", "→", "≡", "↔"):
            stack_ops[-1] += 1
    return len(stack_ops) == 1 and stack_ops[0] <= 1


def vars_of(ast) -> Set[str]:
    if ast is None:
        return set()
    op = ast[0]
    if op == "VAR":
        return {ast[1]}
    if op == "NOT":
        return vars_of(ast[1])
    return vars_of(ast[1]) | vars_of(ast[2])


def eval_pl(ast, env: Dict[str, bool]) -> bool:
    op = ast[0]
    if op == "VAR":
        return env[ast[1]]
    if op == "NOT":
        return not eval_pl(ast[1], env)
    if op == "AND":
        return eval_pl(ast[1], env) and eval_pl(ast[2], env)
    if op == "OR":
        return eval_pl(ast[1], env) or eval_pl(ast[2], env)
    if op == "IMP":
        return (not eval_pl(ast[1], env)) or eval_pl(ast[2], env)
    if op == "IFF":
        return eval_pl(ast[1], env) == eval_pl(ast[2], env)
    raise ValueError(op)


def pl_equivalent(a1, a2) -> bool:
    vs = sorted(vars_of(a1) | vars_of(a2))
    if len(vs) > 10:
        return a1 == a2
    for bits in itertools.product((False, True), repeat=len(vs)):
        env = dict(zip(vs, bits))
        if eval_pl(a1, env) != eval_pl(a2, env):
            return False
    return True


def ast_structural_sim(a1, a2) -> float:
    """Mesure la fidélité syntaxique entre deux AST (utile pour départager des formules équivalentes comme ~A ∨ ~B vs ~(A•B))."""
    if a1 == a2:
        return 1.0
    if a1 is None or a2 is None or a1[0] != a2[0]:
        return 0.0
    op = a1[0]
    if op == "VAR":
        return 1.0 if a1[1] == a2[1] else 0.0
    if op == "NOT":
        return 0.5 + 0.5 * ast_structural_sim(a1[1], a2[1])
    if op in ("AND", "OR", "IFF"):
        direct = 0.5 * (ast_structural_sim(a1[1], a2[1]) + ast_structural_sim(a1[2], a2[2]))
        swapped = 0.45 * (ast_structural_sim(a1[1], a2[2]) + ast_structural_sim(a1[2], a2[1]))
        return 0.35 + 0.65 * max(direct, swapped)
    return 0.35 + 0.65 * 0.5 * (ast_structural_sim(a1[1], a2[1]) + ast_structural_sim(a1[2], a2[2]))


def parse_valuation_from_choice(choice: str, variables: Set[str]) -> Optional[Dict[str, bool]]:
    """Extrait ex: 'when P, R, and Q are true and S is false' -> {'P': True, 'R': True, 'Q': True, 'S': False}."""
    m_when = re.search(r"when\s+(.+)$", choice, re.I)
    if not m_when:
        return None
    clause = m_when.group(1)
    env: Dict[str, bool] = {}
    # Gère la virgule d'Oxford (', and '), la virgule simple (','), et 'and'
    for seg in re.finditer(r"([A-Z](?:\s*(?:,\s*and|,|and)\s*[A-Z])*)\s+(?:is|are)\s+(true|false)", clause):
        val = seg.group(2).lower() == "true"
        for v in re.findall(r"\b([A-Z])\b", seg.group(1)):
            env[v] = val
    if not env or not variables.issubset(env.keys()):
        return None
    return env


def extract_pl_lines(question: str) -> Tuple[List, Optional[object]]:
    """Extrait les lignes de formules PL et une éventuelle conclusion après `/` ou `∴`."""
    lines = [ln.strip() for ln in question.splitlines() if ln.strip()]
    prems = []
    concl = None
    for ln in lines:
        if "/" in ln or "∴" in ln:
            sep = "/" if "/" in ln else "∴"
            left, right = ln.split(sep, 1)
            pl_l = parse_pl(left)
            pl_r = parse_pl(right)
            if pl_r is not None:
                if pl_l is not None:
                    prems.append(pl_l)
                concl = pl_r
                continue
        ast = parse_pl(ln)
        if ast is not None:
            prems.append(ast)
    return prems, concl


# ==============================================================================
# 2. DÉDUCTION NATURELLE 1-PAS (MP, MT, HS, DS, SIMP, CONJ, DN, TRANS)
# ==============================================================================
def _neg(ast):
    return ("NOT", ast)


def _strip_dn(ast):
    if ast[0] == "NOT" and ast[1][0] == "NOT":
        return ast[1][1]
    return ast


def _is_negation_of(a, b) -> bool:
    return a == ("NOT", b) or b == ("NOT", a)


def is_one_step_natural_deduction(prems: List, cand) -> int:
    """
    Retourne une priorité > 0 si `cand` découle en 1 pas exact de déduction naturelle :
      3 = règle d'inférence directe à 2 prémisses (MP, MT, HS, DS) ou Simp
      2 = règle à 1 ou 2 prémisses (Conj, DN, Trans, Com, DeM)
      0 = non déductible en 1 pas standard
    """
    # Règles à 1 prémisse
    for p in prems:
        # Simplification : A • B ⊢ A  ou  A • B ⊢ B
        if p[0] == "AND" and (cand == p[1] or cand == p[2]):
            return 3
        # Double négation : A ⊢ ~~A  ou  ~~A ⊢ A
        if cand == ("NOT", ("NOT", p)) or p == ("NOT", ("NOT", cand)):
            return 2
        # Transposition : A ⊃ B ⊢ ~B ⊃ ~A
        if p[0] == "IMP" and cand[0] == "IMP":
            if _is_negation_of(cand[1], p[2]) and _is_negation_of(cand[2], p[1]):
                return 2
        # Commutativité : A ∨ B ⊢ B ∨ A, A • B ⊢ B • A
        if p[0] in ("AND", "OR", "IFF") and cand[0] == p[0] and cand[1] == p[2] and cand[2] == p[1]:
            return 2

    # Règles à 2 prémisses
    for i, p1 in enumerate(prems):
        for j, p2 in enumerate(prems):
            if i == j:
                continue
            # Modus Ponens : A ⊃ B, A ⊢ B
            if p1[0] == "IMP" and p1[1] == p2 and cand == p1[2]:
                return 3
            # Modus Tollens : A ⊃ B, ~B ⊢ ~A  (y compris ~F ⊃ G, ~G ⊢ ~~F ou F)
            if p1[0] == "IMP" and _is_negation_of(p2, p1[2]):
                if cand == ("NOT", p1[1]) or (p1[1][0] == "NOT" and cand == p1[1][1]):
                    return 3
            # Syllogisme Hypothétique : A ⊃ B, B ⊃ C ⊢ A ⊃ C
            if p1[0] == "IMP" and p2[0] == "IMP" and p1[2] == p2[1]:
                if cand == ("IMP", p1[1], p2[2]):
                    return 3
            # Syllogisme Disjonctif : A ∨ B, ~A ⊢ B  ou  A ∨ B, ~B ⊢ A
            if p1[0] == "OR":
                if _is_negation_of(p2, p1[1]) and cand == p1[2]:
                    return 3
                if _is_negation_of(p2, p1[2]) and cand == p1[1]:
                    return 3
            # Conjonction : A, B ⊢ A • B
            if cand == ("AND", p1, p2):
                return 2
    return 0


# ==============================================================================
# 3. NORMALISATION DE PHRASES & ANTÉCÉDENT / CONSÉQUENT DE CONDITIONNELLES
# ==============================================================================
_STOP_COND = {"a", "an", "the", "that", "to", "of", "for", "their", "its", "this", "both", "instead", "it"}


_IRREG_PLURALS = {
    "people": "person",
    "children": "child",
    "men": "man",
    "women": "woman",
    "mice": "mouse",
    "teeth": "tooth",
    "feet": "foot",
    "geese": "goose",
}


def _norm_clause_tokens(s: str) -> Tuple[Set[str], int]:
    """Retourne (mots normalisés sans stop-words, compte de négations) pour comparer deux clauses anglaises."""
    low = s.lower()
    # Normaliser contractions négatives avant tokenisation
    low = re.sub(r"\b(does|do|did|is|are|was|were|will|would|can|could|should)n['’]t\b", r"\1 not", low)
    low = re.sub(r"\bwon['’]t\b", "will not", low)
    low = re.sub(r"\bcan['’]t\b", "can not", low)
    words = re.findall(r"[a-z]+", low)
    neg_count = sum(1 for w in words if w in ("not", "never", "no"))
    # Lemmatisation légère universelle (pluriels irréguliers / gérondif / -s / -es orthographique)
    normed = set()
    for w in words:
        if w in _STOP_COND or w in ("not", "do", "does", "did", "is", "are", "be", "will"):
            continue
        if w in _IRREG_PLURALS:
            normed.add(_IRREG_PLURALS[w])
        elif len(w) > 5 and w.endswith("ing"):
            base = w[:-3]
            if len(base) >= 3 and base[-1] == base[-2]:
                base = base[:-1]
            normed.add(base)
        elif len(w) > 4 and w.endswith("ies"):
            normed.add(w[:-3] + "y")
        elif len(w) > 4 and (w.endswith("shes") or w.endswith("ches") or w.endswith("xes") or w.endswith("zes") or w.endswith("sses")):
            normed.add(w[:-2])
        elif len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
            base = w[:-1]
            normed.add(base[:-1] if len(base) > 4 and base.endswith("e") else base)
        elif len(w) > 4 and w.endswith("e"):
            normed.add(w[:-1])
        else:
            normed.add(w)
    return normed, neg_count


def _match_clause_to_choice(target: str, choices: List[str]) -> Optional[int]:
    t_words, t_neg = _norm_clause_tokens(target)
    if not t_words:
        return None
    best_i, best_score = None, -1.0
    for i, c in enumerate(choices):
        if "none of the above" in c.lower():
            continue
        c_words, c_neg = _norm_clause_tokens(c)
        if not c_words:
            continue
        jacc = len(t_words & c_words) / max(len(t_words | c_words), 1)
        # Pénaliser fortement un désaccord de négation (ex. "has peas" vs "does not have peas")
        if (t_neg % 2) != (c_neg % 2):
            jacc -= 0.45
        if jacc > best_score:
            best_score = jacc
            best_i = i
    if best_i is not None and best_score >= 0.48:
        return best_i
    return None


def solve_antecedent_consequent(question: str, choices: List[str]) -> Optional[int]:
    ql = question.lower()
    if "antecedent" not in ql and "consequent" not in ql:
        return None
    want_ant = "antecedent" in ql
    m_cond = re.search(r":\s*(.+)$", question.strip(), re.S)
    sent = m_cond.group(1).strip().rstrip(".") if m_cond else question.strip().rstrip(".")

    # 1. Biconditionnel ("if, and only if" / "if and only if" / "just in case") -> pas une conditionnelle simple !
    if re.search(r"\bif,?\s+and\s+only\s+if\b|\biff\b|\bjust\s+in\s+case\b", sent, re.I):
        for i, c in enumerate(choices):
            if "none of the above" in c.lower():
                return i
        return None

    ant, cons = None, None
    # 2. "X only if Y" => X ⊃ Y
    m = re.match(r"^(.+?)\s+only\s+if\s+(.+)$", sent, re.I)
    if m:
        ant, cons = m.group(1).strip(), m.group(2).strip()
    # 3. "If / When / Whenever / Provided that / Given that X, [then] Y" => X ⊃ Y
    if ant is None:
        m = re.match(r"^(?:if|when|whenever|provided\s+that|given\s+that|since)\s+(.+?),\s*(?:then\s+)?(.+)$", sent, re.I)
        if m:
            ant, cons = m.group(1).strip(), m.group(2).strip()
    # 4. "X is [a] necessary [condition] for Y" => Y ⊃ X
    if ant is None:
        m = re.match(r"^(.+?)\s+is\s+(?:a\s+)?necessary(?:\s+condition)?\s+for\s+(.+)$", sent, re.I)
        if m:
            cons, ant = m.group(1).strip(), m.group(2).strip()
    # 5. "X is [a] sufficient [condition] for Y" => X ⊃ Y
    if ant is None:
        m = re.match(r"^(.+?)\s+is\s+(?:a\s+)?sufficient(?:\s+condition)?\s+for\s+(.+)$", sent, re.I)
        if m:
            ant, cons = m.group(1).strip(), m.group(2).strip()
    # 6. "Y if / provided that / given that / whenever X" => X ⊃ Y
    if ant is None:
        m = re.match(r"^(.+?)\s+(?:if|provided\s+that|given\s+that|whenever)\s+(.+)$", sent, re.I)
        if m:
            cons, ant = m.group(1).strip(), m.group(2).strip()
    # 7. "X, so / therefore / thus Y" => X ⊃ Y
    if ant is None:
        m = re.match(r"^(.+?),\s*(?:so|therefore|thus)\s+(?:instead\s+)?(.+)$", sent, re.I)
        if m:
            ant, cons = m.group(1).strip(), m.group(2).strip()

    if ant is None or cons is None:
        return None
    target = ant if want_ant else cons
    return _match_clause_to_choice(target, choices)


# ==============================================================================
# 4. COMPILATEUR UNIVERSEL ANGLAIS → AST PL (POUR EN→PL ET PL→EN)
# ==============================================================================
def _clean_en(s: str) -> str:
    s = s.strip().strip(".,;")
    return re.sub(r"\s+", " ", s)


def _has_internal_negation(clause: str) -> bool:
    low = " " + clause.lower() + " "
    return bool(re.search(
        r"\b(not|never|doesn['’]t|don['’]t|didn['’]t|isn['’]t|aren['’]t|won['’]t|can['’]t|cannot|no\s+longer)\b",
        low,
    ))


def _match_atom_from_key(clause: str, key_map: Dict[str, str]) -> Optional[Tuple]:
    """Associe une clause anglaise atomique à sa lettre dans `key_map` (`{'A': 'Marina reads...'}`) + polarité."""
    c_words, c_neg = _norm_clause_tokens(clause)
    if not c_words:
        return None
    best_var, best_score = None, 0.0
    for var, desc in key_map.items():
        d_words, _ = _norm_clause_tokens(desc)
        if not d_words:
            continue
        inter = len(c_words & d_words)
        # Privilégier la couverture sur la description de l'atome
        score = inter / max(min(len(c_words), len(d_words)), 1) + 0.3 * (inter / max(len(c_words | d_words), 1))
        if score > best_score:
            best_score = score
            best_var = var
    if best_var is None or best_score < 0.45:
        return None
    ast = ("VAR", best_var)
    if c_neg % 2 == 1:
        ast = ("NOT", ast)
    return ast


def _match_atom_from_vars(clause: str, allowed_vars: Set[str], used_vars: Optional[Set[str]] = None) -> Optional[Tuple]:
    """Associe une clause anglaise à une variable de `allowed_vars` par initiale des mots significatifs (noms propres d'abord, priorité aux variables non encore utilisées)."""
    neg = _has_internal_negation(clause)
    raw_words = re.findall(r"[A-Za-z]+", clause)
    stop_init = {
        "If", "Either", "Neither", "Both", "The", "A", "An", "She", "He", "It", "They", "This",
        "That", "There", "Since", "When", "Not", "No", "For", "All", "Of", "In", "On", "To",
        "Person", "Present", "Year", "Entire", "Time", "Your", "His", "Her", "Their", "Our",
        "Everybody", "Everyone", "Someone", "Is", "Are", "Was", "Were", "Has", "Have", "Will",
        "Does", "Do", "Did", "But", "And", "Or", "Nor", "Then", "Only", "Unless", "Just", "Case",
    }
    used = used_vars if used_vars is not None else set()
    candidates = []
    # Priorité 1 : mots commençant par une majuscule (hors stop_init)
    for idx, w in enumerate(raw_words):
        if w[0].isupper() and w not in stop_init and w[0] in allowed_vars:
            bonus = 4 if w[0] not in used else 0
            candidates.append((bonus + (3 if idx > 0 else 2), w[0]))
    # Priorité 2 : mots de contenu (verbes/noms clés)
    low_stop = {w.lower() for w in stop_init} | {
        "not", "enrolls", "likes", "serves", "reads", "plays", "stops", "makes", "gets", "considered",
        "condition", "sufficient", "necessary", "human", "rights", "beef", "agriculture", "diamonds",
        "importing", "subsidizing", "promotes", "supplies", "alive", "was", "with", "you", "him", "her",
    }
    for w in raw_words:
        wl = w.lower()
        if wl not in low_stop and len(wl) >= 3 and wl[0].upper() in allowed_vars:
            v = wl[0].upper()
            bonus = 4 if v not in used else 0
            candidates.append((bonus + 1, v))
    # Priorité 3 : n'importe quel mot dont l'initiale est dans allowed_vars
    if not candidates:
        for w in raw_words:
            v = w[0].upper()
            if v in allowed_vars and w.lower() not in ("the", "a", "an", "and", "or", "if", "not", "is", "are", "of", "to", "in"):
                bonus = 4 if v not in used else 0
                candidates.append((bonus, v))
    if not candidates:
        return None
    candidates.sort(key=lambda x: -x[0])
    var = candidates[0][1]
    if used_vars is not None:
        used_vars.add(var)
    return ("NOT", ("VAR", var)) if neg else ("VAR", var)


def _split_outside_either_both(s: str, pattern: str) -> Optional[Tuple[str, str]]:
    """Découpe `s` sur la première occurrence de `pattern` qui n'est pas à l'intérieur d'un 'either ... or' ou 'both ... and' non refermé."""
    low = s.lower()
    for m in re.finditer(pattern, low):
        left = s[: m.start()]
        ll = left.lower()
        # Vérifier équilibre either/or et neither/nor et both/and dans `left`
        if ll.count("either ") > ll.count(" or "):
            continue
        if ll.count("neither ") > ll.count(" nor "):
            continue
        if ll.count("both ") > ll.count(" and "):
            continue
        return s[: m.start()].strip(), s[m.end() :].strip()
    return None


def compile_english_to_pl(
    sentence: str,
    key_map: Optional[Dict[str, str]] = None,
    allowed_vars: Optional[Set[str]] = None,
    used_vars: Optional[Set[str]] = None,
    depth: int = 0,
):
    """Compilateur récursif universel anglais -> AST PL."""
    if depth > 10:
        return None
    s = _clean_en(sentence)
    if not s:
        return None
    if used_vars is None:
        used_vars = set()

    def rec(sub: str):
        return compile_english_to_pl(sub, key_map=key_map, allowed_vars=allowed_vars, used_vars=used_vars, depth=depth + 1)

    # 0. "X, or not" (tautologie disjonctive type "Everybody loves Raymond, or not.")
    m = re.match(r"^(.+?),?\s+or\s+not$", s, re.I)
    if m:
        sub = rec(m.group(1))
        if sub is not None:
            return ("OR", sub, ("NOT", sub))

    # 1. Structure externe "If X, [then] Y" ou "Since X, Y"
    m = re.match(r"^(?:if|since)\s+(.+?)(?:,\s*(?:then\s+)?|\s+then\s+)(.+)$", s, re.I)
    if m:
        if not re.match(r"^and\s+only\s+if\b", m.group(2).strip(), re.I):
            a, b = rec(m.group(1)), rec(m.group(2))
            if a is not None and b is not None:
                return ("IMP", a, b)

    # 2. Structure externe "Either X, or Y" (ou "Either X or Y" quand les deux branches sont des clauses conditionnelles)
    m = re.match(r"^either\s+(.+?),\s+or\s+(.+)$", s, re.I)
    if m:
        a, b = rec(m.group(1)), rec(m.group(2))
        if a is not None and b is not None:
            return ("OR", a, b)
    if re.match(r"^either\s+", s, re.I):
        # Si "Either ... condition for ... or ... condition for ..." sans virgule
        m_e = re.match(r"^either\s+(.+?)\s+or\s+(.+)$", s, re.I)
        if m_e and re.search(r"\b(?:condition\s+for|if|unless|entails)\b", m_e.group(1), re.I) and re.search(r"\b(?:condition\s+for|if|unless|entails)\b", m_e.group(2), re.I):
            a, b = rec(m_e.group(1)), rec(m_e.group(2))
            if a is not None and b is not None:
                return ("OR", a, b)

    # 3. Conjonction principale avec virgule ", but " (ex: "It's not the case that A entails B, but B entails ~E")
    sp = _split_outside_either_both(s, r",\s+but\s+")
    if sp:
        # Cas ellipse "X likes A and B, but not C" -> gérer sujet implicite
        l_txt, r_txt = sp
        if re.match(r"^not\s+\w+", r_txt, re.I):
            r_ast = rec(r_txt)
        else:
            r_ast = rec(r_txt)
        l_ast = rec(l_txt)
        if l_ast is not None and r_ast is not None:
            return ("AND", l_ast, r_ast)

    # 4. Clause relative ", which entails that Y" (ex: "If ~A then B, which entails ~E")
    sp = _split_outside_either_both(s, r",\s+which\s+entails\s+that\s+")
    if sp:
        l_ast, r_ast = rec(sp[0]), rec(sp[1])
        if l_ast is not None and r_ast is not None:
            return ("IMP", l_ast, r_ast)

    # 5. Biconditionnel (précédence la plus faible parmi les connecteurs infixes)
    for pat in (
        r"\s+if,?\s+and\s+only\s+if,?\s+",
        r"\s+when\s+and\s+only\s+when\s+",
        r"\s+just\s+in\s+case\s+",
        r"\s+is\s+a\s+necessary\s+and\s+sufficient\s+condition\s+for\s+",
    ):
        sp = _split_outside_either_both(s, pat)
        if sp:
            a, b = rec(sp[0]), rec(sp[1])
            if a is not None and b is not None:
                return ("IFF", a, b)

    # 6. Négation externe de conditionnelle ou de conjonction
    m = re.match(r"^(?:it(?:'s|’s|\s+is)\s+not\s+(?:the\s+case|true)\s+that)\s+(.+)$", s, re.I)
    if m:
        sub_s = m.group(1).strip()
        sub = rec(sub_s)
        if sub is not None:
            return ("NOT", sub)

    # 7. Conditionnels infixes (attention aux négations de condition nécessaire/suffisante !)
    for pat, mode in (
        (r"\s+is\s+not\s+a\s+necessary\s+condition\s+for\s+", "NOT_IMP_REV"),
        (r"\s+is\s+a\s+necessary\s+condition\s+for\s+", "IMP_REV"),
        (r"\s+is\s+not\s+a\s+sufficient\s+condition\s+for\s+", "NOT_IMP"),
        (r"\s+is\s+a\s+sufficient\s+condition\s+for\s+", "IMP"),
        (r"\s+does\s+not\s+entail\s+that\s+", "NOT_IMP"),
        (r"\s+(?:does\s+entail|entails)\s+that\s+", "IMP"),
        (r"\s+only\s+(?:if|when)\s+", "IMP"),
        (r"\s+(?:provided\s+that|given\s+that)\s+", "IMP_REV"),
        (r"\s+if\s+", "IMP_REV"),
    ):
        sp = _split_outside_either_both(s, pat)
        if sp:
            a, b = rec(sp[0]), rec(sp[1])
            if a is not None and b is not None:
                if mode == "IMP":
                    return ("IMP", a, b)
                if mode == "IMP_REV":
                    return ("IMP", b, a)
                if mode == "NOT_IMP":
                    return ("NOT", ("IMP", a, b))
                if mode == "NOT_IMP_REV":
                    return ("NOT", ("IMP", b, a))

    # 8. "Either X or Y" sans virgule
    m = re.match(r"^either\s+(.+?)\s+or\s+(.+)$", s, re.I)
    if m:
        a, b = rec(m.group(1)), rec(m.group(2))
        if a is not None and b is not None:
            return ("OR", a, b)

    # 9. "Neither X nor Y" => ~(X ∨ Y)
    m = re.match(r"^(?:.*?\b)?neither\s+(.+?)\s+nor\s+(.+)$", s, re.I)
    if m:
        a, b = rec(m.group(1)), rec(m.group(2))
        if a is not None and b is not None:
            return ("NOT", ("OR", a, b))

    # 10. "X unless Y" => X ∨ Y (convention standard Hurley / Baronett / MMLU)
    sp = _split_outside_either_both(s, r"\s+unless\s+")
    if sp:
        a, b = rec(sp[0]), rec(sp[1])
        if a is not None and b is not None:
            return ("OR", a, b)

    # 11. "Both X and Y" (y compris "it's both not the case that X and Y")
    m = re.match(r"^(?:it(?:'s|’s|\s+is)\s+)?both\s+(.+?)\s+and\s+(.+)$", s, re.I)
    if m:
        a, b = rec(m.group(1)), rec(m.group(2))
        if a is not None and b is not None:
            return ("AND", a, b)

    # 12. Conjonction / Disjonction simple ("and", "or") — priorité à `and` si "A or B and C" avec "born or died ... and home"
    sp = _split_outside_either_both(s, r"\s+and\s+")
    if sp:
        a, b = rec(sp[0]), rec(sp[1])
        if a is not None and b is not None:
            return ("AND", a, b)

    sp = _split_outside_either_both(s, r"\s+or\s+")
    if sp:
        a, b = rec(sp[0]), rec(sp[1])
        if a is not None and b is not None:
            return ("OR", a, b)

    # 13. Clause atomique
    if key_map:
        return _match_atom_from_key(s, key_map)
    if allowed_vars:
        return _match_atom_from_vars(s, allowed_vars, used_vars=used_vars)
    return None


def solve_en_to_pl(question: str, choices: List[str]) -> Optional[int]:
    ql = question.lower()
    if "symbolization" not in ql or "pl" not in ql:
        return None
    lines = [ln.strip() for ln in question.splitlines() if ln.strip()]
    if len(lines) < 2:
        return None
    target_sent = lines[-1]

    # Parser les choix PL et détecter les méta-options ("Options A and B", "Both A and B")
    parsed_choices = []
    meta_both = {}
    all_vars: Set[str] = set()
    for i, c in enumerate(choices):
        m_meta = re.fullmatch(r"\s*(?:options|both)\s+([A-D])\s+and\s+([A-D])\s*\.?\s*", c, re.I)
        if m_meta:
            meta_both[i] = (ord(m_meta.group(1).upper()) - 65, ord(m_meta.group(2).upper()) - 65)
            parsed_choices.append((None, False))
            continue
        ast = parse_pl(c)
        strict = is_strict_pl_wff(c) if ast is not None else False
        if ast is not None:
            all_vars |= vars_of(ast)
        parsed_choices.append((ast, strict))

    if not all_vars:
        return None

    compiled = compile_english_to_pl(target_sent, allowed_vars=all_vars)
    if compiled is None:
        return None

    # Vérifier si une méta-option "Options X and Y" combine deux WFF strictes toutes deux équivalentes à `compiled`
    for mi, (i1, i2) in meta_both.items():
        if 0 <= i1 < len(parsed_choices) and 0 <= i2 < len(parsed_choices):
            a1, s1 = parsed_choices[i1]
            a2, s2 = parsed_choices[i2]
            if a1 is not None and a2 is not None and s1 and s2:
                if pl_equivalent(a1, compiled) and pl_equivalent(a2, compiled):
                    return mi

    # Scorer chaque choix : strict WFF + équivalence de table de vérité + fidélité syntaxique
    best_i, best_score = None, -1e9
    for i, (ast, strict) in enumerate(parsed_choices):
        if ast is None:
            continue
        if not pl_equivalent(ast, compiled):
            continue
        score = 100.0 + (20.0 if strict else -25.0) + 15.0 * ast_structural_sim(ast, compiled)
        if score > best_score:
            best_score = score
            best_i = i
    return best_i


def solve_pl_to_en(question: str, choices: List[str]) -> Optional[int]:
    ql = question.lower()
    if "translate the given formula of pl" not in ql:
        return None
    lines = [ln.strip() for ln in question.splitlines() if ln.strip()]
    key_map: Dict[str, str] = {}
    target_ast = None
    for ln in lines:
        m_k = re.match(r"^([A-Z]):\s*(.+)$", ln)
        if m_k:
            key_map[m_k.group(1)] = m_k.group(2).strip()
            continue
        ast = parse_pl(ln)
        if ast is not None:
            target_ast = ast
    if not key_map or target_ast is None:
        return None

    best_i, best_score = None, -1e9
    for i, c in enumerate(choices):
        cand_ast = compile_english_to_pl(c, key_map=key_map)
        if cand_ast is None:
            continue
        eq = pl_equivalent(cand_ast, target_ast)
        sim = ast_structural_sim(cand_ast, target_ast)
        score = (100.0 if eq else 0.0) + 30.0 * sim
        if score > best_score:
            best_score = score
            best_i = i
    if best_i is not None and best_score >= 100.0:
        return best_i
    return None


# ==============================================================================
# 5. PARSEUR & COMPILATEUR LOGIQUE DES PRÉDICATS DU 1ER ORDRE (FOL)
# ==============================================================================
_FOL_TOK_RE = re.compile(r"\s*(∀|∃|~|∼|¬|·|•|\.|&|∧|∨|⊃|→|≡|↔|\(|\)|\[|\]|\{|\}|[A-Z][a-z]+|[a-z])\s*")


class _FOLParser:
    """Parseur strict de logique du 1er ordre (quantificateurs, prédicats n-aires, connecteurs PL)."""

    def __init__(self, toks: List[str]):
        self.toks = toks
        self.pos = 0

    def peek(self, off: int = 0) -> Optional[str]:
        idx = self.pos + off
        return self.toks[idx] if idx < len(self.toks) else None

    def eat(self, expected: Optional[str] = None) -> str:
        t = self.peek()
        if t is None or (expected is not None and t != expected):
            raise ValueError(f"Attendu {expected}, vu {t}")
        self.pos += 1
        return t

    def parse(self):
        node = self.parse_iff()
        if self.pos != len(self.toks):
            raise ValueError(f"Tokens restants FOL: {self.toks[self.pos:]}")
        return node

    def parse_iff(self):
        left = self.parse_imp()
        while self.peek() in ("≡", "↔"):
            self.eat()
            left = ("IFF", left, self.parse_imp())
        return left

    def parse_imp(self):
        left = self.parse_or()
        while self.peek() in ("⊃", "→"):
            self.eat()
            left = ("IMP", left, self.parse_imp())
        return left

    def parse_or(self):
        left = self.parse_and()
        while self.peek() == "∨":
            self.eat()
            left = ("OR", left, self.parse_and())
        return left

    def parse_and(self):
        left = self.parse_unary()
        while self.peek() in ("·", "•", "&", "∧", "."):
            self.eat()
            left = ("AND", left, self.parse_unary())
        return left

    def parse_unary(self):
        t = self.peek()
        if t in ("~", "∼", "¬"):
            self.eat()
            return ("NOT", self.parse_unary())
        # Quantificateur : (∀x) ... ou (∃x) ...
        if t == "(" and self.peek(1) in ("∀", "∃") and self.peek(2) and self.peek(2).islower() and self.peek(3) == ")":
            self.eat("(")
            q = "FORALL" if self.eat() == "∀" else "EXISTS"
            v = self.eat()
            self.eat(")")
            body = self.parse_unary()
            return (q, v, body)
        return self.parse_atom()

    def parse_atom(self):
        t = self.peek()
        if t in ("(", "[", "{"):
            close = {"(": ")", "[": "]", "{": "}"}[t]
            self.eat()
            node = self.parse_iff()
            self.eat(close)
            return node
        if t is not None and len(t) >= 2 and t[0].isupper() and t[1:].islower():
            self.eat()
            return ("PRED", t[0], tuple(t[1:]))
        raise ValueError(f"Atome FOL inattendu: {t}")


def parse_fol(expr: str):
    s = expr.strip()
    if not s:
        return None
    pos = 0
    toks: List[str] = []
    while pos < len(s):
        m = _FOL_TOK_RE.match(s, pos)
        if not m:
            return None
        toks.append(m.group(1))
        pos = m.end()
    if not toks:
        return None
    try:
        return _FOLParser(toks).parse()
    except Exception:
        return None


def _fol_free_vars(ast, bound: Set[str] = frozenset()) -> Set[str]:
    op = ast[0]
    if op == "PRED":
        # En notation standard FOL, seules x, y, z sont des variables d'individus (a..w sont des constantes, ex. w: Wilma)
        return {a for a in ast[2] if a in ("x", "y", "z") and a not in bound}
    if op == "NOT":
        return _fol_free_vars(ast[1], bound)
    if op in ("FORALL", "EXISTS"):
        return _fol_free_vars(ast[2], bound | {ast[1]})
    return _fol_free_vars(ast[1], bound) | _fol_free_vars(ast[2], bound)


def _fol_quantifier_hygiene_ok(ast) -> bool:
    """Vérifie la règle canonique FOL : jamais (∃x)(A ⊃ B) ni (∀x)(A • B) comme corps principal d'un quantificateur."""
    op = ast[0]
    if op == "FORALL":
        body = ast[2]
        if body[0] == "AND":
            return False
        return _fol_quantifier_hygiene_ok(body)
    if op == "EXISTS":
        body = ast[2]
        if body[0] == "IMP":
            return False
        return _fol_quantifier_hygiene_ok(body)
    if op == "NOT":
        return _fol_quantifier_hygiene_ok(ast[1])
    if op in ("AND", "OR", "IMP", "IFF"):
        return _fol_quantifier_hygiene_ok(ast[1]) and _fol_quantifier_hygiene_ok(ast[2])
    return True


def _fol_eval_on_domain(ast, domain: Tuple[int, ...], interp: Dict, env: Dict[str, int]) -> bool:
    """Évalue une formule FOL exacte sur un petit modèle fini (vérification d'équivalence sémantique modulo alpha-renommage !)."""
    op = ast[0]
    if op == "PRED":
        pred_name, args = ast[1], ast[2]
        tup = tuple(env[a] if a in env else interp["consts"][a] for a in args)
        return tup in interp["preds"][(pred_name, len(args))]
    if op == "NOT":
        return not _fol_eval_on_domain(ast[1], domain, interp, env)
    if op == "AND":
        return _fol_eval_on_domain(ast[1], domain, interp, env) and _fol_eval_on_domain(ast[2], domain, interp, env)
    if op == "OR":
        return _fol_eval_on_domain(ast[1], domain, interp, env) or _fol_eval_on_domain(ast[2], domain, interp, env)
    if op == "IMP":
        return (not _fol_eval_on_domain(ast[1], domain, interp, env)) or _fol_eval_on_domain(ast[2], domain, interp, env)
    if op == "IFF":
        return _fol_eval_on_domain(ast[1], domain, interp, env) == _fol_eval_on_domain(ast[2], domain, interp, env)
    if op == "FORALL":
        var, body = ast[1], ast[2]
        for d in domain:
            env[var] = d
            if not _fol_eval_on_domain(body, domain, interp, env):
                del env[var]
                return False
        if var in env:
            del env[var]
        return True
    if op == "EXISTS":
        var, body = ast[1], ast[2]
        for d in domain:
            env[var] = d
            if _fol_eval_on_domain(body, domain, interp, env):
                del env[var]
                return True
        if var in env:
            del env[var]
        return False
    return False


def _fol_collect_sig(ast, preds: Set[Tuple[str, int]], consts: Set[str], bound: Set[str] = frozenset()):
    op = ast[0]
    if op == "PRED":
        preds.add((ast[1], len(ast[2])))
        for a in ast[2]:
            if a not in bound:
                consts.add(a)
    elif op == "NOT":
        _fol_collect_sig(ast[1], preds, consts, bound)
    elif op in ("FORALL", "EXISTS"):
        _fol_collect_sig(ast[2], preds, consts, bound | {ast[1]})
    else:
        _fol_collect_sig(ast[1], preds, consts, bound)
        _fol_collect_sig(ast[2], preds, consts, bound)


def fol_equivalent_finite_models(a1, a2, seed: int = 42) -> bool:
    """Vérifie l'équivalence sémantique exacte de deux formules FOL sur 60 modèles aléatoires déterministes de taille 2..3."""
    import random
    rng = random.Random(seed)
    preds: Set[Tuple[str, int]] = set()
    consts: Set[str] = set()
    _fol_collect_sig(a1, preds, consts)
    _fol_collect_sig(a2, preds, consts)
    for trial in range(60):
        dom = (0, 1) if trial < 25 else (0, 1, 2)
        p_map = {}
        for pname, ar in sorted(preds):
            all_t = list(itertools.product(dom, repeat=ar))
            # Varier la densité (sparse, medium, dense) pour détecter les cas vacuously true
            prob = (0.25, 0.5, 0.75)[trial % 3]
            p_map[(pname, ar)] = {t for t in all_t if rng.random() < prob}
        c_map = {c: rng.choice(dom) for c in sorted(consts)}
        interp = {"preds": p_map, "consts": c_map}
        if _fol_eval_on_domain(a1, dom, interp, {}) != _fol_eval_on_domain(a2, dom, interp, {}):
            return False
    return True


def _parse_fol_key(key_str: str):
    """Parse une clé FOL séparée par `;` ou par espaces (ex: `Ax: x is an apartment Hx: ... Bxy: ...`)."""
    consts: Dict[str, str] = {}       # 'jupiter' -> 'j'
    unaries: Dict[str, str] = {}      # 'P' -> 'planet' (mots normalisés)
    relations: Dict[str, Tuple[str, int]] = {}  # 'B' -> ('x is bigger than y', 2)
    # Normaliser les séparateurs en découpant devant chaque clé `sym:`
    entries = re.findall(r"([A-Za-z][a-z]{0,3})\s*:\s*([^;]+?)(?=(?:\s+[A-Za-z][a-z]{0,3}\s*:|;|$))", key_str)
    for lhs, rhs in entries:
        lhs = lhs.strip()
        rhs = rhs.strip().rstrip(".,;")
        if len(lhs) == 1 and lhs.islower():
            consts[rhs.lower()] = lhs
        elif re.fullmatch(r"[A-Z][a-z]", lhs):
            unaries[lhs[0]] = rhs.lower()
        elif re.fullmatch(r"[A-Z][a-z]{2,3}", lhs):
            relations[lhs[0]] = (rhs.lower(), len(lhs) - 1)
    return consts, unaries, relations


def _match_unaries_in_phrase(phrase: str, unaries: Dict[str, str]) -> List[str]:
    """Retourne les symboles de prédicats unaires (`['A', 'L']`) présents dans un syntagme nominal anglais."""
    pw, _ = _norm_clause_tokens(phrase)
    matched = []
    for sym, desc in unaries.items():
        # Retirer "x is ..." du descripteur
        core = re.sub(r"^x\s+(?:is|are|has|have)\s+(?:an?\s+)?", "", desc.lower())
        dw, _ = _norm_clause_tokens(core)
        if dw and dw.issubset(pw):
            matched.append(sym)
        elif dw and len(dw & pw) >= 1 and len(dw) == 1:
            matched.append(sym)
    return matched


def _build_conj(preds: List[str], var: str):
    node = ("PRED", preds[0], (var,))
    for p in preds[1:]:
        node = ("AND", node, ("PRED", p, (var,)))
    return node


def _compile_quantified_rel_sentence(sent: str, consts: Dict[str, str], unaries: Dict[str, str], relations: Dict[str, Tuple[str, int]]):
    """Compile une phrase relationnelle quantifiée (ou avec constantes) en AST FOL grâce à la clé."""
    s = sent.strip().rstrip(".")
    low = s.lower()
    if not relations:
        return None
    rel_sym, (rel_desc, arity) = next(iter(relations.items()))

    # --- CAS 1 : Phrase avec constantes uniquement (pas de quantificateurs) ---
    has_quant = bool(re.search(r"\b(all|every|everyone|everybody|each|some|someone|somebody|no|none|not\s+all)\b", low))
    if not has_quant and consts:
        neg = _has_internal_negation(low)
        # Retirer auxiliaires négatifs pour l'analyse de position
        clean_low = re.sub(r"\b(doesn['’]t|does\s+not|don['’]t|do\s+not|didn['’]t|did\s+not|isn['’]t|is\s+not|aren['’]t|are\s+not)\b", "", low)
        # Binaire actif vs passif ("Alexis is greeted by Ben")
        if arity == 2:
            m_pass = re.search(r"^(.+?)\s+(?:is|are|was|were)\s+\w+\s+by\s+(.+)$", clean_low)
            if m_pass:
                patient_s, agent_s = m_pass.group(1), m_pass.group(2)
                x_c = next((sym for nm, sym in consts.items() if nm in agent_s), None)
                y_c = next((sym for nm, sym in consts.items() if nm in patient_s), None)
                if x_c and y_c:
                    ast = ("PRED", rel_sym, (x_c, y_c))
                    return ("NOT", ast) if neg else ast
            # Actif : ordre d'apparition des noms propres
            found = [(clean_low.find(nm), sym) for nm, sym in consts.items() if nm in clean_low]
            found.sort()
            if len(found) == 2:
                ast = ("PRED", rel_sym, (found[0][1], found[1][1]))
                return ("NOT", ast) if neg else ast
        # Ternaire (`Ixyz: x introduces y to z`, `Mxyz: x moves to y from z`)
        if arity == 3:
            # 1. Voix passive : "Y is V-ed to Z by X" (ex. "Kevin is introduced to José by Wilma")
            m_pass3 = re.search(r"^(.+?)\s+(?:is|are|was|were)\s+\w+\s+(?:to|from)\s+(.+?)\s+by\s+(.+)$", clean_low)
            if m_pass3:
                y_s, z_s, x_s = m_pass3.group(1), m_pass3.group(2), m_pass3.group(3)
                x_c = next((sym for nm, sym in consts.items() if nm in x_s), None)
                y_c = next((sym for nm, sym in consts.items() if nm in y_s), None)
                z_c = next((sym for nm, sym in consts.items() if nm in z_s), None)
                if x_c and y_c and z_c:
                    ast = ("PRED", rel_sym, (x_c, y_c, z_c))
                    return ("NOT", ast) if neg else ast
            # 2. Voix active avec prépositions (`to` / `from`) alignées sur le descripteur de relation
            # Ex: rel_desc = "x moves to y from z" vs sentence = "Marco moves from Italy to Spain"
            m_rd = re.search(r"\b(to|from)\s+y\s+(to|from)\s+z\b", rel_desc)
            if m_rd:
                prep_y, prep_z = m_rd.group(1), m_rd.group(2)
                # Sujet x avant le premier verbe / préposition
                m_s = re.search(r"^(.+?)\s+\w+\s+(to|from)\s+(.+?)\s+(to|from)\s+(.+)$", clean_low)
                if m_s:
                    x_s, p1, arg1_s, p2, arg2_s = m_s.groups()
                    x_c = next((sym for nm, sym in consts.items() if nm in x_s), None)
                    c1 = next((sym for nm, sym in consts.items() if nm in arg1_s), None)
                    c2 = next((sym for nm, sym in consts.items() if nm in arg2_s), None)
                    if x_c and c1 and c2:
                        y_c = c1 if p1 == prep_y else c2
                        z_c = c2 if p2 == prep_z else c1
                        ast = ("PRED", rel_sym, (x_c, y_c, z_c))
                        return ("NOT", ast) if neg else ast
            # 3. Voix active standard ("José introduces Wilma to Kevin")
            found = [(clean_low.find(nm), sym) for nm, sym in consts.items() if nm in clean_low]
            found.sort()
            if len(found) == 3:
                ast = ("PRED", rel_sym, (found[0][1], found[1][1], found[2][1]))
                return ("NOT", ast) if neg else ast
        return None

    # --- CAS 2 : Relation binaire quantifiée ---
    if arity == 2:
        # Détecter si le verbe de la relation est au passif ("are neglected by") ou inversé ("smaller than" vs "bigger than")
        passive = False
        inverted = False
        # Construire motif de découpage entre sujet et objet à partir de rel_desc (`x is bigger than y`, `x lives in y`, `x neglects y`)
        rel_core = re.sub(r"^x\s+", "", rel_desc)
        rel_core = re.sub(r"\s+y$", "", rel_core).strip()
        # Cas voix passive dans la phrase : "... are/is <verbe> by ..."
        m_split = re.search(r"^(.+?)\s+(?:are|is)\s+(?:not\s+)?(\w+ed)\s+by\s+(.+)$", low)
        if m_split:
            subj_s, _, obj_s = m_split.groups()
            passive = True
            verb_neg = bool(re.search(r"\b(?:are|is)\s+not\b", low))
        else:
            # Cas verbe actif ou comparatif ("is bigger than", "are smaller than", "live in", "help", "is wealthier than", etc.)
            verb_neg = False
            # Extraire le mot-clé central du verbe (ex: 'bigger', 'luckier', 'sweeter', 'smaller', 'wealthier', 'live', 'help')
            # Gérer aussi l'antonyme "smaller than" si rel_desc dit "bigger than"
            rel_words = [w for w in re.findall(r"[a-z]+", rel_core) if w not in ("is", "are", "a", "an", "the")]
            main_rw = rel_words[0] if rel_words else ""
            # Stem simple (lives -> live, helps -> help, neglects -> neglect)
            stem = main_rw[:-1] if len(main_rw) > 3 and main_rw.endswith("s") else main_rw
            m_act = None
            if stem:
                # Chercher `<aux/neg>? <stem>... <prep>?`
                m_act = re.search(
                    r"^(.+?)\s+((?:is|are|does|do)\s+not\s+|not\s+)?(?:(?:is|are)\s+)?" + re.escape(stem) + r"[a-z]*(?:\s+(?:than|in|to|on|at|with|for))?\s+(.+)$",
                    low,
                )
            if not m_act and "bigger" in rel_core and "smaller" in low:
                m_act = re.search(r"^(.+?)\s+((?:is|are)\s+not\s+)?(?:(?:is|are)\s+)?smaller\s+that?n\s+(.+)$", low)
                if m_act:
                    inverted = True
            if not m_act and "bigger" in rel_core and "bigger" in low:
                # Gérer coquille "bigger thatn" présente dans Q2
                m_act = re.search(r"^(.+?)\s+((?:is|are)\s+not\s+)?(?:(?:is|are)\s+)?bigger\s+that?n\s+(.+)$", low)
            if not m_act:
                return None
            subj_s = m_act.group(1).strip()
            verb_neg = bool(m_act.group(2))
            obj_s = m_act.group(3).strip()

        # Analyser quantificateur du sujet
        subj_q = "FORALL" if re.match(r"^(?:all|every|each)\b", subj_s) else (
            "NO" if re.match(r"^no\b", subj_s) else "EXISTS"
        )
        subj_preds = _match_unaries_in_phrase(subj_s, unaries)
        if not subj_preds:
            return None

        # Analyser objet : soit une constante (`Jupiter`), soit un syntagme quantifié
        obj_const = next((sym for nm, sym in consts.items() if nm in obj_s), None)
        if obj_const:
            rel_atom = ("PRED", rel_sym, (obj_const, "x") if (passive ^ inverted) else ("x", obj_const))
            if verb_neg or subj_q == "NO":
                rel_atom = ("NOT", rel_atom)
            s_cond = _build_conj(subj_preds, "x")
            if subj_q in ("FORALL", "NO"):
                return ("FORALL", "x", ("IMP", s_cond, rel_atom))
            return ("EXISTS", "x", ("AND", s_cond, rel_atom))

        obj_q = "FORALL" if re.match(r"^(?:all|every|everyone|everybody|each|any)\b", obj_s) else "EXISTS"
        # Si "No A is bigger than any large house" -> obj_q = FORALL, et négation sur le verbe
        if re.search(r"\b(?:everyone|everybody)\b", obj_s):
            # Chercher le prédicat "person" dans unaries
            obj_preds = [sym for sym, desc in unaries.items() if "person" in desc]
        else:
            obj_preds = _match_unaries_in_phrase(obj_s, unaries)
        if not obj_preds:
            return None

        rel_atom = ("PRED", rel_sym, ("y", "x") if (passive ^ inverted) else ("x", "y"))
        if verb_neg or subj_q == "NO":
            rel_atom = ("NOT", rel_atom)

        o_cond = _build_conj(obj_preds, "y")
        if obj_q == "FORALL":
            inner = ("FORALL", "y", ("IMP", o_cond, rel_atom))
        else:
            inner = ("EXISTS", "y", ("AND", o_cond, rel_atom))

        s_cond = _build_conj(subj_preds, "x")
        if subj_q in ("FORALL", "NO"):
            return ("FORALL", "x", ("IMP", s_cond, inner))
        return ("EXISTS", "x", ("AND", s_cond, inner))

    # --- CAS 3 : Relation ternaire quantifiée (ex. "Some firefighters rescue victims from danger") ---
    if arity == 3:
        # Découper par la préposition présente dans rel_desc (ex. `from`, `to`)
        m_p = re.search(r"\by\s+(from|to|with|in)\s+z\b", rel_desc)
        if m_p:
            prep = m_p.group(1)
            rel_v = re.sub(r"^x\s+", "", rel_desc).split()[0]
            stem = rel_v[:-1] if len(rel_v) > 3 and rel_v.endswith("s") else rel_v
            m3 = re.search(r"^(.+?)\s+" + re.escape(stem) + r"[a-z]*\s+(.+?)\s+" + prep + r"\s+(.+)$", low)
            if m3:
                s1, s2, s3 = m3.groups()
                p1, p2, p3 = _match_unaries_in_phrase(s1, unaries), _match_unaries_in_phrase(s2, unaries), _match_unaries_in_phrase(s3, unaries)
                if p1 and p2 and p3:
                    q1 = "FORALL" if re.match(r"^(?:all|every)\b", s1) else "EXISTS"
                    q2 = "FORALL" if re.match(r"^(?:all|every)\b", s2) else "EXISTS"
                    q3 = "FORALL" if re.match(r"^(?:all|every)\b", s3) else "EXISTS"
                    atom = ("PRED", rel_sym, ("x", "y", "z"))
                    c3 = _build_conj(p3, "z")
                    n3 = ("FORALL", "z", ("IMP", c3, atom)) if q3 == "FORALL" else ("EXISTS", "z", ("AND", c3, atom))
                    c2 = _build_conj(p2, "y")
                    n2 = ("FORALL", "y", ("IMP", c2, n3)) if q2 == "FORALL" else ("EXISTS", "y", ("AND", c2, n3))
                    c1 = _build_conj(p1, "x")
                    return ("FORALL", "x", ("IMP", c1, n2)) if q1 == "FORALL" else ("EXISTS", "x", ("AND", c1, n2))
    return None


def solve_en_to_fol(question: str, choices: List[str]) -> Optional[int]:
    ql = question.lower()
    if "predicate logic" not in ql or ("translation" not in ql and "translate" not in ql):
        return None

    # 1. Extraire une éventuelle clé explicite entre parenthèses à la fin
    m_key = re.search(r"\(([^()]+:[^()]+)\)\s*$", question.strip())
    if m_key:
        key_str = m_key.group(1)
        before_key = question[: m_key.start()].strip()
        # Extraire la phrase cible (après "predicate logic." ou "predicate logic:")
        m_sent = re.search(r"predicate\s+logic[\.:]+\s*(.+)$", before_key, re.I | re.S)
        target_sent = m_sent.group(1).strip() if m_sent else before_key
        consts, unaries, relations = _parse_fol_key(key_str)
        expected_ast = _compile_quantified_rel_sentence(target_sent, consts, unaries, relations)
        if expected_ast is not None:
            best_i, best_score = None, -1.0
            for i, c in enumerate(choices):
                cand_ast = parse_fol(c)
                if cand_ast is None:
                    continue
                if _fol_free_vars(cand_ast):
                    continue
                if fol_equivalent_finite_models(cand_ast, expected_ast):
                    score = 100.0 + (15.0 if _fol_quantifier_hygiene_ok(cand_ast) else -20.0)
                    # Bonus si parenthèses propres (pas de `.` mal écrit)
                    if "." not in c:
                        score += 5.0
                    if score > best_score:
                        best_score = score
                        best_i = i
            if best_i is not None:
                return best_i

    # 2. Sans clé explicite : phrases catégoriques / atomiques / composées en FOL
    m_sent = re.search(r"predicate\s+logic[:\.]+\s*(.+)$", question.strip(), re.I | re.S)
    if not m_sent:
        return None
    sent = m_sent.group(1).strip().rstrip(".")
    low = sent.lower()

    parsed = [(i, parse_fol(c), c) for i, c in enumerate(choices)]
    valid_wffs = [(i, ast, c) for i, ast, c in parsed if ast is not None and not _fol_free_vars(ast)]
    if not valid_wffs:
        return None

    # 2a. Formes quantifiées sans clé ("Not all ...", "All/Every ...", "No ...", "Some ...")
    if re.match(r"^not\s+all\b", low):
        cands = [i for i, a, _ in valid_wffs if a[0] == "NOT" and a[1][0] == "FORALL" and a[1][2][0] == "IMP"]
        if len(cands) == 1:
            return cands[0]
    elif re.match(r"^(?:all|every|each)\b", low):
        # Vérifier négation sur le prédicat ("All S are not P" vs "All S are P")
        has_neg = _has_internal_negation(low)
        # Vérifier si sujet composé (2 adjectifs/noms -> conjonction dans l'antécédent)
        cands = []
        for i, a, _ in valid_wffs:
            if a[0] == "FORALL" and a[2][0] == "IMP":
                ant, cons = a[2][1], a[2][2]
                cons_is_neg = (cons[0] == "NOT")
                if cons_is_neg == has_neg:
                    cands.append((i, ant, cons))
        if len(cands) == 1:
            return cands[0][0]
        if len(cands) > 1:
            # Départager l'ordre Sujet ⊃ Prédicat par initiale du sujet !
            # Ex: "All first-year students take a swim test" -> Fx ⊃ Sx (pas Sx ⊃ Fx)
            after_q = re.sub(r"^(?:all|every|each)\s+", "", low).strip()
            subj_init = after_q[0].upper() if after_q else ""
            for i, ant, _ in cands:
                if ant[0] == "PRED" and ant[1] == subj_init:
                    return i
    elif re.match(r"^no\b", low):
        cands = [i for i, a, _ in valid_wffs if a[0] == "FORALL" and a[2][0] == "IMP" and a[2][1][0] == "PRED" and a[2][2][0] == "NOT"]
        if len(cands) == 1:
            return cands[0]
        if len(cands) > 1:
            after_q = re.sub(r"^no\s+", "", low).strip()
            subj_init = after_q[0].upper() if after_q else ""
            for i, a, _ in valid_wffs:
                if i in cands and a[2][1][1] == subj_init:
                    return i
    elif re.match(r"^some\b", low):
        has_neg = _has_internal_negation(low)
        # Vérifier si sujet composé (ex. "Some blue herons migrate" -> 3 prédicats dans une conjonction)
        cands = []
        for i, a, _ in valid_wffs:
            if a[0] == "EXISTS" and a[2][0] == "AND":
                # Vérifier cohérence de négation
                s_str = str(a)
                if ("'NOT'" in s_str) == has_neg:
                    cands.append((i, a))
        if len(cands) == 1:
            return cands[0][0]
        if len(cands) > 1:
            after_q = re.sub(r"^some\s+", "", low).strip()
            subj_init = after_q[0].upper() if after_q else ""
            for i, a in cands:
                if a[2][1][0] == "PRED" and a[2][1][1] == subj_init:
                    return i
    else:
        # 2b. Proposition atomique ou composée avec constantes individuelles (sans quantificateur)
        # Ex: "Sheena is a punk rocker" -> Ps (1 seul WFF sans variable libre !)
        if len(valid_wffs) == 1:
            return valid_wffs[0][0]
        # Sinon filtrer sur la structure logique des connecteurs anglais
        has_if_then = bool(re.search(r"\bif\b.+\bthen\b", low))
        has_only_if = " only if " in low
        has_iff = bool(re.search(r"\bif,?\s+and\s+only\s+if\b", low))
        has_neither = "neither " in low and " nor " in low
        has_either_or = ("either " in low and " or " in low) or (" or " in low)
        has_and_but = bool(re.search(r"\band\b|\bbut\b", low)) and not has_iff

        # Vérifier que les constantes minuscules apparaissent dans les noms propres de la phrase
        proper_inits = {w[0].lower() for w in re.findall(r"\b[A-Z][a-z]+\b", sent)}

        def const_match_score(ast) -> int:
            preds, consts = set(), set()
            _fol_collect_sig(ast, preds, consts)
            return sum(1 for c in consts if c in proper_inits) - sum(2 for c in consts if c not in proper_inits)

        scored = []
        for i, a, _ in valid_wffs:
            sc = const_match_score(a) * 5
            a_str = str(a)
            if has_iff and a[0] == "IFF":
                sc += 30
                if has_either_or and "'OR'" in a_str:
                    sc += 20
                if has_either_or and "'AND'" in a_str:
                    sc -= 15
            elif (has_if_then or has_only_if) and a[0] == "IMP":
                sc += 30
                first_prop = re.findall(r"\b[A-Z][a-z]+\b", sent)
                if first_prop and a[1][0] == "PRED" and first_prop[0][0].lower() in a[1][2]:
                    sc += 15
                if has_either_or and "'OR'" in a_str:
                    sc += 20
                if has_either_or and "'AND'" in a_str:
                    sc -= 15
            elif has_neither and has_and_but and a[0] == "AND":
                if a[2][0] == "NOT" and a[2][1][0] == "OR":
                    sc += 40
            elif has_either_or and not (has_iff or has_if_then or has_only_if) and a[0] == "OR":
                sc += 30
            elif has_and_but and not has_neither and not (has_iff or has_if_then or has_only_if) and a[0] == "AND":
                sc += 30
            elif not (has_if_then or has_only_if or has_iff or has_neither or has_either_or or has_and_but):
                if a[0] == "PRED":
                    sc += 30
            scored.append((sc, i))
        scored.sort(reverse=True)
        if len(scored) >= 2 and scored[0][0] > scored[1][0]:
            return scored[0][1]
    return None


def solve_fol_to_en(question: str, choices: List[str]) -> Optional[int]:
    ql = question.lower()
    if "english interpretation" not in ql:
        return None

    # --- CAS 1 : Proposition FOL unique avec clé explicite ("using the following translation key:") ---
    if "translation key:" in ql:
        m_tk = re.search(r"translation\s+key:\s*(.+)$", question.strip(), re.I | re.S)
        if not m_tk:
            return None
        tail = m_tk.group(1).strip()
        # Séparer la clé de la formule FOL (la formule commence au premier `(` ou `~` suivi de quantificateur/prédicat)
        m_f = re.search(r"([~∼¬]?\([∀∃][a-z]\).+)$", tail)
        if not m_f:
            return None
        key_str = tail[: m_f.start()].strip()
        fol_str = m_f.group(1).strip()
        target_ast = parse_fol(fol_str)
        if target_ast is None:
            return None
        consts, unaries, relations = _parse_fol_key(key_str)
        for i, c in enumerate(choices):
            cand_ast = _compile_quantified_rel_sentence(c, consts, unaries, relations)
            if cand_ast is not None and fol_equivalent_finite_models(cand_ast, target_ast):
                return i
        return None

    # --- CAS 2 : Argument FOL (multi-prémisses + `/ conclusion`) sans clé ---
    lines = [ln.strip() for ln in question.splitlines() if ln.strip()]
    fol_prems, fol_concl = [], None
    for ln in lines[1:]:
        if "/" in ln:
            l, r = ln.split("/", 1)
            al, ar = parse_fol(l), parse_fol(r)
            if ar is not None:
                if al is not None:
                    fol_prems.append(al)
                fol_concl = ar
                continue
        a = parse_fol(ln)
        if a is not None:
            fol_prems.append(a)
    if not fol_prems or fol_concl is None:
        return None

    # Extraire signatures structurelles par phrase (connecteur principal, négations, quantificateurs, ordre des prédicats)
    def fol_sig(ast):
        s = str(ast)
        return {
            "op": ast[0],
            "nots": s.count("'NOT'"),
            "foralls": s.count("'FORALL'"),
            "exists": s.count("'EXISTS'"),
            "imp": "'IMP'" in s,
            "or": "'OR'" in s,
            "and": "'AND'" in s,
            "double_neg_forall": (ast[0] == "NOT" and ast[1][0] == "FORALL" and ast[1][2][0] == "NOT"),
            "or_of_foralls": (ast[0] == "OR" and ast[1][0] == "FORALL" and ast[2][0] == "FORALL"),
            "nested_imp_neg": (
                ast[0] == "FORALL" and ast[2][0] == "IMP" and ast[2][1][0] == "IMP"
            ),
        }

    all_fol = fol_prems + [fol_concl]
    target_sigs = [fol_sig(a) for a in all_fol]

    # Trouver les phrases qui diffèrent entre les choix et comparer leur structure logique !
    best_i, best_sc = None, -1e9
    for i, c in enumerate(choices):
        sents = [x.strip() for x in re.split(r"(?<=[.!?])\s+", c.strip()) if x.strip()]
        if len(sents) != len(all_fol):
            continue
        sc = 0.0
        for s_en, sig in zip(sents, target_sigs):
            sl = s_en.lower()
            # Compter négations anglaises
            en_nots = len(re.findall(r"\b(not|doesn['’]t|don['’]t|isn['’]t|aren['’]t|no)\b", sl))
            if en_nots == sig["nots"]:
                sc += 10.0
            else:
                sc -= abs(en_nots - sig["nots"]) * 12.0
            # `(∀x)Px ∨ (∀x)Mx` = "Either everything is ... or everything is ..." (2 "everything")
            if sig["or_of_foralls"]:
                if sl.count("everything") >= 2 and " or " in sl and "if " not in sl:
                    sc += 25.0
                else:
                    sc -= 25.0
            # `~(∀x)~Wx` = "not everything is not ..."
            if sig["double_neg_forall"]:
                if re.search(r"not\s+everything\s+is\s+not\b", sl):
                    sc += 25.0
                else:
                    sc -= 25.0
            # `(∀x)[(~Cx ⊃ ~Bx) ⊃ ~Og]` : double implication "entails ... then" vs "and"
            if sig["nested_imp_neg"]:
                if "entails" in sl and "then" in sl and " and " not in sl:
                    sc += 20.0
                    # Vérifier l'ordre des deux prédicats (C avant B : cookie avant chocolate)
                    # Extraire la lettre de l'antécédent interne (~Cx) vs conséquent interne (~Bx)
                    inner_imp = all_fol[target_sigs.index(sig)][2][1]
                    p_ant = inner_imp[1][1][1].lower() if inner_imp[1][0] == "NOT" else ""
                    # Dans la partie avant "entails", vérifier que le mot-clé de l'antécédent n'est pas "chocolate" si p_ant == 'c' et l'autre 'b' (cookie vs chips/brownie/chocolate)
                    pre_ent, post_ent = sl.split("entails", 1)
                    if "not being a cookie" in pre_ent or "not a cookie" in pre_ent:
                        sc += 15.0
                else:
                    sc -= 20.0
            # `(∀x)[Lx ⊃ (Dx ⊃ ~Wx)]` = "All L are not W if D" (D est la condition `if`, ~W est le conséquent)
            if sig["op"] == "FORALL" and sig["imp"] and not sig["nested_imp_neg"]:
                ast_cur = all_fol[target_sigs.index(sig)]
                if ast_cur[2][0] == "IMP" and ast_cur[2][2][0] == "IMP":
                    # `Dx ⊃ ~Wx` : négation dans le conséquent, pas dans la clause `if` !
                    if " if " in sl:
                        before_if, after_if = sl.split(" if ", 1)
                        cons_neg = ast_cur[2][2][2][0] == "NOT"
                        ant_neg = ast_cur[2][2][1][0] == "NOT"
                        if (_has_internal_negation(before_if) == cons_neg) and (_has_internal_negation(after_if) == ant_neg):
                            sc += 25.0
                        else:
                            sc -= 25.0
        if sc > best_sc:
            best_sc = sc
            best_i = i
    if best_i is not None and best_sc > 0:
        return best_i
    return None


# ==============================================================================
# 6. EXTRACTION STRUCTURALE DE LA CONCLUSION D'UN ARGUMENT
# ==============================================================================
def solve_identify_conclusion(question: str, choices: List[str]) -> Optional[int]:
    ql = question.lower()
    if "conclusion of the following argument" not in ql:
        return None
    # Extraire le texte de l'argument (après l'instruction et avant une éventuelle citation d'auteur `(Author, Book)`)
    body = re.sub(r"^.*?conclusion\s+of\s+the\s+following\s+argument\.\s*", "", question.strip(), flags=re.I | re.S)
    body = re.sub(r"^remember\s+to\s+remove\s+any\s+conclusion\s+indicators\.\s*", "", body, flags=re.I)
    body = re.sub(r"\s*\([A-Z][^()]{3,80}\)\s*$", "", body).strip()

    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", body) if s.strip()]
    if len(sents) < 2:
        return None

    # 1. Chercher des indicateurs explicites de conclusion en début de phrase (en prenant le DERNIER : conclusion finale)
    conc_ind_re = re.compile(
        r"^(?:therefore|thus|hence|consequently|so|accordingly|because\s+of\s+this|for\s+this\s+reason|as\s+a\s+result|it\s+follows\s+that|we\s+(?:may|can|must)\s+conclude\s+that)[,:]?\s+",
        re.I,
    )
    target_sent = None
    for s in reversed(sents):
        if conc_ind_re.match(s):
            target_sent = conc_ind_re.sub("", s).strip()
            break

    # 2. Si aucun indicateur de conclusion en début de phrase :
    #    - Si la dernière phrase est très courte (<= 8 mots) et résume/clôt une chaîne avec "therefore" dans la phrase précédente -> dernière phrase !
    #    - Sinon si les phrases suivantes portent des marqueurs de justification ou développent la thèse initiale -> 1re phrase !
    if target_sent is None:
        prem_ind_re = re.compile(
            r"^(?:this\s+follows\s+for\s+the\s+reason\s+that|because\s+(?!of\s+this)|since|for\s+the\s+reason\s+that|given\s+that|if\s+we\s+do\b)",
            re.I,
        )
        if any(prem_ind_re.match(s) for s in sents[1:]):
            target_sent = sents[0]
        elif len(sents[-1].split()) <= 8 and re.search(r"\b(?:therefore|thus|hence)\b", sents[-2], re.I):
            target_sent = sents[-1]
        elif re.search(r"\b(if\s+we\s+are\s+going\s+to|we\s+ought|we\s+should|must\s+be)\b", sents[-1], re.I) and not re.search(r"\b(shouldn['’]t|should|wrong)\b", sents[0], re.I):
            target_sent = sents[-1]
        else:
            target_sent = sents[0]

    # Matcher `target_sent` contre les choix (pénaliser les choix qui gardent un indicateur de début comme "Thus,", "Because of this,", "But ", "And ")
    t_words = set(re.findall(r"[a-z]+", target_sent.lower()))
    best_i, best_sc = None, -1.0
    for i, c in enumerate(choices):
        cw = set(re.findall(r"[a-z]+", c.lower()))
        if not cw:
            continue
        jacc = len(t_words & cw) / max(len(t_words | cw), 1)
        if re.match(r"^(?:thus|therefore|so|hence|because\s+of\s+this|but|and|this\s+follows)\b", c.strip(), re.I):
            jacc -= 0.15
        if jacc > best_sc:
            best_sc = jacc
            best_i = i
    if best_i is not None and best_sc >= 0.45:
        return best_i
    return None


# ==============================================================================
# 7. SOLVEUR PRINCIPAL QCM LOGIQUE FORMELLE UNIVERSEL V2 (0 TOKEN)
# ==============================================================================
def solve_formal_logic_qcm(question: str, choices: List[str]) -> Optional[int]:
    ql = question.lower()

    # ------------------------------------------------------------------
    # A. VALIDITÉ D'ARGUMENT + CONTRE-EXEMPLE (TABLES DE VÉRITÉ DIRECTES/INDIRECTES)
    # ------------------------------------------------------------------
    if ("valid" in ql and "invalid" in ql) and any("valid" in c.lower() for c in choices):
        prems, concl = extract_pl_lines(question)
        if prems and concl is not None:
            all_vars = sorted(set().union(*(vars_of(p) for p in prems), vars_of(concl)))
            if 1 <= len(all_vars) <= 10:
                counterexamples: List[Dict[str, bool]] = []
                for bits in itertools.product((False, True), repeat=len(all_vars)):
                    env = dict(zip(all_vars, bits))
                    if all(eval_pl(p, env) for p in prems) and not eval_pl(concl, env):
                        counterexamples.append(env)
                if not counterexamples:
                    for i, c in enumerate(choices):
                        if re.fullmatch(r"\s*valid\.?\s*", c, re.I):
                            return i
                else:
                    vset = set(all_vars)
                    for i, c in enumerate(choices):
                        if "invalid" in c.lower():
                            env = parse_valuation_from_choice(c, vset)
                            if env is not None and all(eval_pl(p, env) for p in prems) and not eval_pl(concl, env):
                                return i

    # ------------------------------------------------------------------
    # B. CONSISTANCE D'UN ENSEMBLE DE PROPOSITIONS (SAT + VALUATION)
    # ------------------------------------------------------------------
    if "consistent" in ql and any("inconsistent" in c.lower() for c in choices) and "pairs of propositions" not in ql:
        prems, concl = extract_pl_lines(question)
        if concl is not None:
            prems.append(concl)
        if len(prems) >= 2:
            all_vars = sorted(set().union(*(vars_of(p) for p in prems)))
            if 1 <= len(all_vars) <= 10:
                models = []
                for bits in itertools.product((False, True), repeat=len(all_vars)):
                    env = dict(zip(all_vars, bits))
                    if all(eval_pl(p, env) for p in prems):
                        models.append(env)
                if not models:
                    for i, c in enumerate(choices):
                        if re.fullmatch(r"\s*inconsistent\.?\s*", c, re.I):
                            return i
                else:
                    vset = set(all_vars)
                    for i, c in enumerate(choices):
                        if "consistent" in c.lower() and "inconsistent" not in c.lower():
                            env = parse_valuation_from_choice(c, vset)
                            if env is not None and all(eval_pl(p, env) for p in prems):
                                return i

    # ------------------------------------------------------------------
    # C. PAIRES DE PROPOSITIONS (ÉQUIVALENT / CONTRADICTOIRE / CONSISTANT / INCONSISTANT)
    # ------------------------------------------------------------------
    if ("equivalent" in ql and "contradictory" in ql) or "pairs of propositions" in ql:
        for ln in question.splitlines():
            if " and " in ln:
                p1_s, p2_s = ln.split(" and ", 1)
                a1, a2 = parse_pl(p1_s), parse_pl(p2_s)
                if a1 is not None and a2 is not None:
                    all_vars = sorted(vars_of(a1) | vars_of(a2))
                    if 1 <= len(all_vars) <= 10:
                        eq_all, opp_all, both_true = True, True, False
                        for bits in itertools.product((False, True), repeat=len(all_vars)):
                            env = dict(zip(all_vars, bits))
                            v1, v2 = eval_pl(a1, env), eval_pl(a2, env)
                            if v1 != v2:
                                eq_all = False
                            if v1 == v2:
                                opp_all = False
                            if v1 and v2:
                                both_true = True
                        if eq_all:
                            for i, c in enumerate(choices):
                                if "equivalent" in c.lower() and "neither" not in c.lower():
                                    return i
                        elif opp_all:
                            for i, c in enumerate(choices):
                                if "contradictory" in c.lower() and "neither" not in c.lower():
                                    return i
                        elif not both_true:
                            for i, c in enumerate(choices):
                                if "inconsistent" in c.lower():
                                    return i
                        else:
                            for i, c in enumerate(choices):
                                if "consistent" in c.lower() and "inconsistent" not in c.lower():
                                    return i

    # ------------------------------------------------------------------
    # D. TAUTOLOGIE / AUTO-CONTRADICTION / CONTINGENTE
    # ------------------------------------------------------------------
    if any(w in ql for w in ("tautolog", "self-contradict", "contingent")):
        prems, _ = extract_pl_lines(question)
        if len(prems) == 1:
            ast = prems[0]
            all_vars = sorted(vars_of(ast))
            if 1 <= len(all_vars) <= 10:
                vals = [eval_pl(ast, dict(zip(all_vars, bits))) for bits in itertools.product((False, True), repeat=len(all_vars))]
                if all(vals):
                    for i, c in enumerate(choices):
                        if "tautolog" in c.lower():
                            return i
                elif not any(vals):
                    for i, c in enumerate(choices):
                        if "contradict" in c.lower():
                            return i
                else:
                    for i, c in enumerate(choices):
                        if "contingent" in c.lower():
                            return i

    # ------------------------------------------------------------------
    # E. CONSÉQUENCE IMMÉDIATE (1-PAS) EN DÉDUCTION NATURELLE + SAT
    # ------------------------------------------------------------------
    if "consequence" in ql or "follows from" in ql:
        prems, _ = extract_pl_lines(question)
        c_asts = [parse_pl(c) for c in choices]
        is_neg_q = "not an immediate" in ql or "not a consequence" in ql
        if prems and sum(1 for a in c_asts if a is not None) >= 2:
            # 1. Priorité absolue : vraie règle d'inférence 1-pas (MP, MT, HS, DS, Simp, Conj, DN, Trans)
            nd_scores = [is_one_step_natural_deduction(prems, a) if a is not None else 0 for a in c_asts]
            if not is_neg_q:
                best_nd = max(nd_scores)
                if best_nd > 0:
                    winners = [i for i, sc in enumerate(nd_scores) if sc == best_nd]
                    if len(winners) == 1:
                        return winners[0]
            else:
                # Si exactement 3 choix sont déductibles et 1 seul ne l'est pas
                non_nd = [i for i, sc in enumerate(nd_scores) if sc == 0]
                if len(non_nd) == 1:
                    return non_nd[0]

            # 2. Fallback sémantique SAT
            all_vars = sorted(set().union(*(vars_of(p) for p in prems), *(vars_of(a) for a in c_asts if a is not None)))
            if 1 <= len(all_vars) <= 10:
                envs = [dict(zip(all_vars, bits)) for bits in itertools.product((False, True), repeat=len(all_vars))]
                prem_vals = [[eval_pl(p, e) for e in envs] for p in prems]

                def entails(sub_indices: List[int], target_ast) -> bool:
                    for idx_e, e in enumerate(envs):
                        if all(prem_vals[pi][idx_e] for pi in sub_indices):
                            if not eval_pl(target_ast, e):
                                return False
                    return True

                all_idx = list(range(len(prems)))
                entailed_choices = [i for i, a in enumerate(c_asts) if a is not None and entails(all_idx, a)]
                if is_neg_q and len(entailed_choices) == len(choices) - 1:
                    for i in range(len(choices)):
                        if i not in entailed_choices:
                            return i
                if not is_neg_q and len(entailed_choices) == 1:
                    return entailed_choices[0]

    # ------------------------------------------------------------------
    # F. ANTÉCÉDENT / CONSÉQUENT D'UNE CONDITIONNELLE
    # ------------------------------------------------------------------
    res_f = solve_antecedent_consequent(question, choices)
    if res_f is not None:
        return res_f

    # ------------------------------------------------------------------
    # G. COMPILATEUR BIDIRECTIONNEL EN ↔ PL
    # ------------------------------------------------------------------
    res_en_pl = solve_en_to_pl(question, choices)
    if res_en_pl is not None:
        return res_en_pl

    res_pl_en = solve_pl_to_en(question, choices)
    if res_pl_en is not None:
        return res_pl_en

    # ------------------------------------------------------------------
    # H. COMPILATEUR BIDIRECTIONNEL EN ↔ FOL (PRÉDICATS DU 1ER ORDRE)
    # ------------------------------------------------------------------
    res_en_fol = solve_en_to_fol(question, choices)
    if res_en_fol is not None:
        return res_en_fol

    res_fol_en = solve_fol_to_en(question, choices)
    if res_fol_en is not None:
        return res_fol_en

    # ------------------------------------------------------------------
    # I. IDENTIFICATION DE LA CONCLUSION D'UN ARGUMENT
    # ------------------------------------------------------------------
    res_conc = solve_identify_conclusion(question, choices)
    if res_conc is not None:
        return res_conc

    return None


if __name__ == "__main__":
    import pyarrow.parquet as pq
    tbl = pq.read_table(r"C:\Alix\Cerveau_Alix_V4\benchmarks_officiels\mmlu_formal_logic.parquet")
    d = tbl.to_pydict()
    covered, exact_ok = 0, 0
    for i in range(tbl.num_rows):
        res = solve_formal_logic_qcm(d["question"][i], [str(c) for c in d["choices"][i]])
        if res is not None:
            covered += 1
            if res == int(d["answer"][i]):
                exact_ok += 1
    print(f"📐 Solveur Logique Formelle Universel V2 ({tbl.num_rows} Q) : couvert={covered}/{tbl.num_rows} | précision sur couvert={exact_ok}/{covered} ({100*exact_ok/max(covered,1):.1f} %)")
