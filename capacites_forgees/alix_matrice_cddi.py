#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  🔺🔻 ALIX MATRICE RÉFLEXIVE CDDI V14.0 (0 TOKEN, 0 GPU, 100 % CPU SOUVERAIN)
  Concept  <--->  Dimensions  <--->  Déterminants  <--->  Indicateurs
  (Méthode Christian Duguay — Entonnoir Bidirectionnel Ascendant + Descendant
   + Contraste Dimensionnel 2x2/Préfixes + Rôles Orientés S->V->O + Plancher Physique)
================================================================================
  Implémente la géométrie fractale bidirectionnelle formulée par Christian Duguay
  (Exocerveau 2026-11-10) sur nos bases complètes locales (0 LLM, 0 sur-apprentissage) :

    1. SENS ASCENDANT (`Indicateurs Spécifiques(Q) -> Déterminants -> Dimensions(C_k)`) :
       - Sépare le Concept commun partagé par les choix des Contraintes Spécifiques de Q.
       - Projette ces contraintes via WordNet 3.1 (synonymes + hypernymes + dérivations)
         + ponts 2-sauts conjonctifs `GenericsKB+ATOMIC (1,30M)` + `Pilier 17 Manuels (638k)`.
       - Mesure la convergence vers les Dimensions Différentielles NOUVELLES de C_k
         (sans récompenser la copie littérale de surface).
    2. SENS DESCENDANT (`Concept(Q) -> Fiche Conceptuelle -> Indicateurs/Exemples(C_k)`) :
       - Identifie les concepts-sujets de Q (syntagmes 2-3 mots & termes scientifiques rares).
       - Ouvre leur fiche directe dans Wikipédia (`title_norm = ?` B-tree < 0,2 ms)
         et Pilier 17 Manuels (`"concept"` exact), puis mesure quel choix C_k instancie
         les dimensions/exemples réels de ce concept.
    3. CONTRASTE DIMENSIONNEL (`X` vs `non-X` & Grilles 2x2) :
       - Préserve les paires morphologiques négatives (`infectious` vs `non-infectious`,
         `polar` vs `nonpolar`, `aerobic` vs `anaerobic`...) et factorise les grilles 2x2.
    4. VÉRIFICATION ORIENTÉE DES RÔLES (`Agent -> Action -> Produit/Cible`, Tiers Exclu) :
       - Parse `CONVERT(A->B)`, `PRODUCE(A->B)`, `CAPTURE_USE(A->B)` (actif & passif),
         interroge `A AND B` et rejette les inversions de flèche ou confusions Agent/Produit.
    5. PLANCHER PHYSIQUE QUALITATIF ÉCOSYSTÉMIQUE (conservation Ep <-> Ek en chute/
       montée + dépendance/indépendance à la masse m1 != m2 dans les récits).
================================================================================
"""

from __future__ import annotations

import math
import re
import sqlite3
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

THIS_DIR = Path(__file__).resolve().parent
CERVEAU_DIR = THIS_DIR.parent
for _p in (str(CERVEAU_DIR), str(THIS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from cap_raisonneur_scientifique_qcm_v2 import STOP_EN, tok_sci
from pilier16_dictionnaire_grammaire import STOP_GLOSS, _ensure_nltk

# ------------------------------------------------------------------------------
# 1. DÉTECTION STRICTE D'INVERSION DE SÉLECTION (EXCEPT / NOT / LEAST / FALSE)
# ------------------------------------------------------------------------------
_CODE_LINE_RE = re.compile(r"(?:^|\n)\s*(?:line\s+\d+\s*:|def\s+\w+|if\s*\(|for\s+each\b|procedure\s+\w+)", re.I)
_SUBORD_WHY_NOT_RE = re.compile(r"\b(?:explains?\s+why|reason\s+why|why\s+(?:a|an|the|this|it|they))\b", re.I)

_SEL_NEG_RE = re.compile(
    r"\b(?:which\s+(?:of\s+the\s+following\s+)?(?:statement|one|option|item)?s?\s*(?:is|are|would|could|does|do)\s+not\b"
    r"|all\s+(?:of\s+)?the\s+following\b.{0,80}\bexcept\b"
    r"|except\s+for\s+which\b|except\s*[:?.]?\s*$"
    r"|least\s+likely\b|is\s+not\s+(?:true|correct|valid|a\s+property|a\s+characteristic)\b"
    r"|not\s+true\s+(?:of|about|for)\b|is\s+false\b|is\s+incorrect\b|false\s+statement\b|incorrect\s+statement\b)",
    re.I,
)

_CDDI_STOP: Set[str] = set(STOP_EN) | set(STOP_GLOSS) | {
    "which", "following", "best", "most", "likely", "statement", "statements", "describes",
    "describe", "description", "explains", "explain", "example", "exemplified", "shows",
    "show", "result", "results", "would", "could", "should", "must", "will", "about",
    "because", "during", "after", "before", "between", "through", "different", "several",
    "group", "student", "students", "scientist", "scientists", "each", "both", "many",
    "much", "very", "also", "other", "same", "first", "second", "third", "true", "false",
    "correct", "incorrect", "except", "least", "called", "known", "found", "given", "using",
    "used", "make", "made", "makes", "become", "becomes", "cause", "causes", "caused",
    "occur", "occurs", "able", "ability", "they", "their", "them", "these", "those", "there",
    "where", "when", "what", "how", "why", "wanted", "know", "tested", "conditions",
    "condition", "amount", "amounts", "period", "believed", "contained", "abundant",
    "reason", "probably", "provide", "examples", "question", "answer", "correct",
}

_NEG_PREFIX_RE = re.compile(r"^(non[\-\s]?|un|in|im|ir|il|dis|a|an)([a-z]{4,})$", re.I)

_DIR_ONLY_WORDS: Set[str] = {
    "gain", "gained", "gains", "lose", "lost", "loses", "increase", "increases", "increased",
    "decrease", "decreases", "decreased", "more", "less", "higher", "lower", "faster", "slower",
    "greater", "smaller", "longer", "shorter", "warmer", "cooler", "stronger", "weaker",
    "same", "equal", "different", "only", "both", "neither", "none", "all",
}


def detect_selection_negation(question: str) -> bool:
    """Détecte si la clause interrogative demande l'exception / le faux / le contraire (0 FP sur code CS & 'why ... is not')."""
    q = (question or "").strip()
    if not q:
        return False
    lines = [ln.strip() for ln in q.splitlines() if ln.strip()]
    if _CODE_LINE_RE.search(q) and len(lines) >= 2:
        tail = ""
        for ln in reversed(lines):
            if not re.match(r"^(?:line\s+\d+|[\{\}]|if\s*\(|else\b|for\b|repeat\b|return\b|display\b)", ln, re.I):
                tail = ln.lower()
                break
        tail = tail or lines[-1].lower()
    else:
        sents = re.split(r"(?<=[.!?])\s+", q.lower())
        tail = sents[-1] if sents else q.lower()
        if len(tail) < 25 and len(sents) >= 2:
            tail = sents[-2] + " " + tail
    # Ne jamais inverser une question positive demandant "explains why X is not ..." !
    if _SUBORD_WHY_NOT_RE.search(tail) and not re.search(r"\b(?:except|false|incorrect|least\s+likely)\b", tail):
        return False
    return bool(_SEL_NEG_RE.search(tail))


def _light_stem(w: str) -> str:
    w = w.lower()
    for suf in ("ational", "ization", "fulness", "ousness", "iveness", "tional", "biliti", "ically"):
        if w.endswith(suf) and len(w) > len(suf) + 3:
            return w[:-len(suf)]
    for suf in ("ious", "eous", "uous", "ment", "ness", "able", "ible", "tion", "sion", "ally", "ical", "ing", "ous", "ive", "ful", "less", "ity", "ies", "ied", "ed", "er", "es", "ly", "al", "ic"):
        if w.endswith(suf) and len(w) > len(suf) + 3:
            return w[:-len(suf)]
    if w.endswith("s") and len(w) > 4 and not w.endswith("ss"):
        return w[:-1]
    return w


def _is_symbolic_or_numeric_choices(choices: List[str]) -> bool:
    """Évite d'activer le raisonnement conceptuel/lexical sur des choix purement numériques ou formules brutes."""
    n = len(choices)
    if n < 2:
        return True
    bad = 0
    for c in choices:
        cs = c.strip()
        alpha_words = re.findall(r"[a-zA-Z]{4,}", cs)
        if re.match(r"^\s*[\$\-\+]?\d", cs) and len(alpha_words) <= 1:
            bad += 1
        elif len(alpha_words) == 0:
            bad += 1
        elif len(re.findall(r"[=<>±≤≥∑∫^_{}\[\]()/\\]", cs)) >= 3 and len(alpha_words) <= 2:
            bad += 1
    return bad >= max(2, (n + 1) // 2)


# ------------------------------------------------------------------------------
# 2. ATOMES NÉGATIFS & DÉCOMPOSITION DIMENSIONNELLE / GRILLE 2x2
# ------------------------------------------------------------------------------
def _extract_hyphen_aware_tokens(text: str) -> List[str]:
    raw = re.findall(r"[a-z]+(?:-[a-z]+)?", text.lower())
    out: List[str] = []
    for w in raw:
        if "-" in w:
            parts = w.split("-")
            if parts[0] in ("non", "anti", "sub", "semi", "pre", "post", "co", "re", "un", "in", "de") and len(parts[-1]) >= 3:
                out.append(w)
                continue
            out.append(w)
            for p in parts:
                if len(p) >= 3 and p not in _CDDI_STOP:
                    out.append(p)
        else:
            if len(w) >= 3 and w not in _CDDI_STOP:
                out.append(w)
    return list(dict.fromkeys(out))


def _find_contrastive_neg_pairs(choices: List[str]) -> List[Tuple[str, str, Set[int], Set[int]]]:
    toks_per_choice = [set(_extract_hyphen_aware_tokens(c)) for c in choices]
    all_toks = set().union(*toks_per_choice) if toks_per_choice else set()
    for i, c in enumerate(choices):
        for m in re.finditer(r"\bnon[\-\s]+([a-z]{4,})\b", c.lower()):
            toks_per_choice[i].add(f"non-{m.group(1)}")
            all_toks.add(f"non-{m.group(1)}")

    pairs: List[Tuple[str, str, Set[int], Set[int]]] = []
    seen: Set[Tuple[str, str]] = set()
    for t in sorted(all_toks):
        m = _NEG_PREFIX_RE.match(t)
        if not m:
            continue
        base = m.group(2).lower()
        if base not in all_toks:
            continue
        pos_idxs = {i for i, ts in enumerate(toks_per_choice) if base in ts and t not in ts}
        neg_idxs = {i for i, ts in enumerate(toks_per_choice) if t in ts}
        if pos_idxs and neg_idxs and (base, t) not in seen:
            seen.add((base, t))
            pairs.append((base, t, pos_idxs, neg_idxs))
    return pairs


def _detect_2x2_axes(choices: List[str]) -> Optional[List[Tuple[str, str, Set[int], Set[int]]]]:
    if len(choices) != 4:
        return None
    # Ne pas lancer de grille 2x2 sur des choix statistiques/formules pleins de chiffres/p-values
    if sum(1 for c in choices if re.search(r"\b(?:p[\-\s]?value|h_?0|h_?a|alpha|reject|fail\s+to\s+reject|\d+%|\d+\.\d+)\b", c, re.I)) >= 3:
        return None
    toks = [_extract_hyphen_aware_tokens(c) for c in choices]
    df = Counter(w for ts in toks for w in set(ts))
    bin_terms = [w for w, cnt in df.items() if cnt == 2]
    if len(bin_terms) < 4:
        return None

    mask_to_terms: Dict[Tuple[int, ...], List[str]] = {}
    for w in bin_terms:
        mask = tuple(i for i in range(4) if w in toks[i])
        mask_to_terms.setdefault(mask, []).append(w)

    def _pick_label(terms: List[str]) -> str:
        hy = [x for x in terms if "-" in x]
        if hy:
            return sorted(hy, key=lambda x: (-len(x), x))[0]
        uniq = sorted(terms, key=lambda x: (-len(x), x))
        return " ".join(uniq[:2])

    axes: List[Tuple[str, str, Set[int], Set[int]]] = []
    used_masks: Set[Tuple[int, ...]] = set()
    for m1, terms1 in mask_to_terms.items():
        if m1 in used_masks:
            continue
        m2 = tuple(i for i in range(4) if i not in m1)
        if m2 in mask_to_terms and m2 not in used_masks:
            used_masks.add(m1)
            used_masks.add(m2)
            axes.append((_pick_label(terms1), _pick_label(mask_to_terms[m2]), set(m1), set(m2)))
    return axes[:2] if len(axes) >= 2 else None


# ------------------------------------------------------------------------------
# 3. PROJECTION WORDNET 3.1 (EN RAM, CACHE LRU)
# ------------------------------------------------------------------------------
class _WordNetProjector:
    def __init__(self):
        self._wn = None
        self._cache: Dict[str, List[Tuple[Set[str], Set[str], Set[str]]]] = {}
        if _ensure_nltk():
            try:
                from nltk.corpus import wordnet as wn
                self._wn = wn
            except Exception:
                self._wn = None

    @property
    def ready(self) -> bool:
        return self._wn is not None

    def _synset_profiles(self, word: str) -> List[Tuple[Set[str], Set[str], Set[str]]]:
        w = word.lower().strip()
        if w in self._cache:
            return self._cache[w]
        if not self._wn or len(w) < 3:
            self._cache[w] = []
            return []
        out: List[Tuple[Set[str], Set[str], Set[str]]] = []
        try:
            for s in self._wn.synsets(w)[:5]:
                lemmas: Set[str] = set()
                for lm in s.lemmas():
                    for p in re.findall(r"[a-z]{3,}", lm.name().lower().replace("_", " ")):
                        if p not in _CDDI_STOP:
                            lemmas.add(p)
                    for dr in lm.derivationally_related_forms()[:3]:
                        for p in re.findall(r"[a-z]{3,}", dr.name().lower().replace("_", " ")):
                            if p not in _CDDI_STOP:
                                lemmas.add(p)
                hypers: Set[str] = set()
                for h in (list(s.hypernyms()) + list(s.similar_tos()))[:4]:
                    for lm in h.lemmas():
                        for p in re.findall(r"[a-z]{3,}", lm.name().lower().replace("_", " ")):
                            if p not in _CDDI_STOP:
                                hypers.add(p)
                    for h2 in h.hypernyms()[:2]:
                        for lm in h2.lemmas():
                            for p in re.findall(r"[a-z]{3,}", lm.name().lower().replace("_", " ")):
                                if p not in _CDDI_STOP:
                                    hypers.add(p)
                gloss_txt = s.definition() + " " + " ".join(s.examples()[:1])
                gloss = {p for p in re.findall(r"[a-z]{3,}", gloss_txt.lower()) if p not in _CDDI_STOP}
                out.append((lemmas, hypers, gloss))
        except Exception:
            pass
        self._cache[w] = out
        return out

    def disambiguated_field(self, term: str, context: Set[str]) -> Dict[str, float]:
        t = term.lower().strip()
        if t.startswith("non-"):
            return {}
        profs = self._synset_profiles(t)
        if not profs and self._wn is not None:
            cand_bases: List[str] = []
            if t.endswith("er") and len(t) >= 5:
                cand_bases.extend([t[:-1], t[:-2]])
            elif t.endswith("est") and len(t) >= 6:
                cand_bases.extend([t[:-2], t[:-3]])
            elif t.endswith("ies") and len(t) >= 5:
                cand_bases.append(t[:-3] + "y")
            elif t.endswith("es") and len(t) >= 5:
                cand_bases.extend([t[:-1], t[:-2]])
            elif t.endswith("s") and len(t) >= 4:
                cand_bases.append(t[:-1])
            elif t.endswith("ing") and len(t) >= 6:
                cand_bases.extend([t[:-3], t[:-3] + "e"])
            elif t.endswith("ed") and len(t) >= 5:
                cand_bases.extend([t[:-1], t[:-2]])
            for cb in cand_bases:
                profs = self._synset_profiles(cb)
                if profs:
                    t = cb
                    break

        field: Dict[str, float] = {t: 1.0}
        if not profs:
            return field

        best_idx = 0
        best_ov = -10
        for idx, (lms, hyps, gls) in enumerate(profs):
            ov = len((lms | hyps | gls) & context)
            score = ov * 3 - idx
            if score > best_ov:
                best_ov = score
                best_idx = idx

        chosen = [profs[best_idx]]
        if best_ov <= 0 and len(profs) > 1:
            chosen.append(profs[1])

        for lms, hyps, gls in chosen:
            for w in lms:
                field[w] = max(field.get(w, 0.0), 0.80)
            for w in hyps:
                field[w] = max(field.get(w, 0.0), 0.65)
            for w in gls:
                field[w] = max(field.get(w, 0.0), 0.45)
        return field


# ------------------------------------------------------------------------------
# 4. EXTRACTEUR DE RÔLES ORIENTÉS (AGENT -> ACTION -> PRODUIT / CIBLE)
# ------------------------------------------------------------------------------
_RE_CONVERT_PASS = re.compile(
    r"\b([a-z][a-z\s\-]{2,36}?)\s+(?:is|are|gets?|becomes?)\s+"
    r"(?:converted|transformed|changed|turned)\s+(?:in)?to\s+([a-z][a-z\s\-]{2,36})",
    re.I,
)
_RE_CONVERT_ACT = re.compile(
    r"\b([a-z][a-z\s\-]{2,30}?)\s+(?:converts?|transforms?|changes?|turns?)\s+"
    r"([a-z][a-z\s\-]{2,30}?)\s+(?:in)?to\s+([a-z][a-z\s\-]{2,36})",
    re.I,
)
_RE_CAPTURE_ACT = re.compile(
    r"\b([a-z][a-z\s\-]{2,36}?)\s+(?:captures?|absorbs?|traps?|uses?|consumes?|takes?\s+in|receives?|breaks?\s+down)\s+"
    r"([a-z][a-z\s\-]{2,36})",
    re.I,
)
_RE_CAPTURE_PASS = re.compile(
    r"\b([a-z][a-z\s\-]{2,36}?)\s+(?:is|are)\s+(?:captured|absorbed|trapped|used|consumed|broken\s+down)\s+by\s+"
    r"([a-z][a-z\s\-]{2,36})",
    re.I,
)
_RE_PRODUCE_ACT = re.compile(
    r"\b([a-z][a-z\s\-]{2,36}?)\s+(?:produces?|makes?|creates?|generates?|releases?|secretes?|forms?|synthesizes?|causes?)\s+"
    r"([a-z][a-z\s\-]{2,36})",
    re.I,
)
_RE_PRODUCE_PASS = re.compile(
    r"\b([a-z][a-z\s\-]{2,36}?)\s+(?:is|are)\s+(?:produced|made|created|generated|released|secreted|formed|synthesized|caused)\s+by\s+"
    r"([a-z][a-z\s\-]{2,36})",
    re.I,
)

_ROLE_SYN = {
    "sunlight": "light", "solar": "light", "photons": "light", "photon": "light",
    "sugar": "glucose", "sugars": "glucose", "carbohydrates": "glucose", "carbohydrate": "glucose",
    "o2": "oxygen", "co2": "carbon_dioxide", "h2o": "water",
}


def _role_terms(span: str) -> Set[str]:
    out: Set[str] = set()
    for w in tok_sci(span):
        if len(w) >= 3 and w not in _CDDI_STOP and w not in ("energy", "process", "system", "matter", "substance"):
            out.add(_ROLE_SYN.get(w, w))
    sl = span.lower()
    if "chemical energy" in sl:
        out.add("chemical_energy")
    if "light energy" in sl or "solar energy" in sl or "sunlight" in sl:
        out.add("light")
    if "thermal energy" in sl or "heat energy" in sl:
        out.add("heat")
    if "kinetic energy" in sl:
        out.add("kinetic_energy")
    if "potential energy" in sl:
        out.add("potential_energy")
    if "carbon dioxide" in sl:
        out.add("carbon_dioxide")
    return out


def extract_directed_roles(sentence: str) -> List[Tuple[str, Set[str], Set[str]]]:
    s = sentence.strip()
    roles: List[Tuple[str, Set[str], Set[str]]] = []
    for m in _RE_CONVERT_ACT.finditer(s):
        ag, inp, outp = _role_terms(m.group(1)), _role_terms(m.group(2)), _role_terms(m.group(3))
        if inp and outp:
            roles.append(("CONVERT", inp, outp))
        if ag and inp:
            roles.append(("CAPTURE_USE", ag, inp))
    for m in _RE_CONVERT_PASS.finditer(s):
        inp, outp = _role_terms(m.group(1)), _role_terms(m.group(2))
        if inp and outp:
            roles.append(("CONVERT", inp, outp))
    for m in _RE_CAPTURE_ACT.finditer(s):
        ag, tgt = _role_terms(m.group(1)), _role_terms(m.group(2))
        if ag and tgt:
            roles.append(("CAPTURE_USE", ag, tgt))
    for m in _RE_CAPTURE_PASS.finditer(s):
        tgt, ag = _role_terms(m.group(1)), _role_terms(m.group(2))
        if ag and tgt:
            roles.append(("CAPTURE_USE", ag, tgt))
    for m in _RE_PRODUCE_ACT.finditer(s):
        src, dst = _role_terms(m.group(1)), _role_terms(m.group(2))
        if src and dst:
            roles.append(("PRODUCE", src, dst))
    for m in _RE_PRODUCE_PASS.finditer(s):
        dst, src = _role_terms(m.group(1)), _role_terms(m.group(2))
        if src and dst:
            roles.append(("PRODUCE", src, dst))
    return roles


# ------------------------------------------------------------------------------
# 5. PLANCHER PHYSIQUE QUALITATIF ÉCOSYSTÉMIQUE
# ------------------------------------------------------------------------------
_MASS_VAL_RE = re.compile(r"\b(\d+(?:\.\d+)?)\s*(?:-|\s)?(kg|kilogram|g|gram|lb|pound)s?\b", re.I)
_FALL_Q_RE = re.compile(r"\b(drops?|dropped|falls?|falling|fallen|free[\-\s]?fall|rolls?\s+down|slides?\s+down)\b", re.I)
_RISE_Q_RE = re.compile(r"\b(thrown\s+up|rises?|rising|climbs?|climbing|lifted\s+up|moves?\s+upward)\b", re.I)
_FRIC_BRAKE_RE = re.compile(r"\b(friction|air\s+resistance|drag|terminal\s+velocity|parachute|braking)\b", re.I)


def _score_physical_floor(question: str, choices: List[str], is_neg: bool = False) -> List[float]:
    n = len(choices)
    sc = [0.0] * n
    ql = question.lower()
    has_energy_choices = sum(
        1 for c in choices if any(k in c.lower() for k in ("kinetic energy", "potential energy", "momentum", "speed", "velocity", "acceleration"))
    ) >= 2
    if not has_energy_choices:
        return sc

    is_fall = bool(_FALL_Q_RE.search(ql)) and not bool(_FRIC_BRAKE_RE.search(ql))
    is_rise = bool(_RISE_Q_RE.search(ql)) and not is_fall

    masses_g: List[float] = []
    for val_s, unit in _MASS_VAL_RE.findall(ql):
        v = float(val_s)
        u = unit.lower()
        if u.startswith("kg") or u.startswith("kilo"):
            v *= 1000.0
        elif u.startswith("lb") or u.startswith("pound"):
            v *= 453.6
        masses_g.append(v)
    distinct_masses = (len(masses_g) >= 2 and (max(masses_g) / max(1e-9, min(masses_g)) > 1.05)) or bool(
        re.search(r"\b(different\s+mass|heavier\b.*\blighter|lighter\b.*\bheavier|greater\s+mass)\b", ql)
    )

    dists = [float(x) for x in re.findall(r"\b(\d+(?:\.\d+)?)\s*(?:m|meter|meters|metre|metres|cm|ft)\b", ql)]
    is_halfway = (
        len(dists) >= 2 and dists[0] > 0 and abs((dists[1] / dists[0]) - 0.5) < 0.02
    ) or ("halfway" in ql or "half the distance" in ql)

    for i, ch in enumerate(choices):
        cl = ch.lower()
        if is_fall:
            if "potential energy" in cl:
                if re.search(r"\b(gain|gained|increase|increased|more|higher|greater)\b", cl):
                    sc[i] -= 1.4
                elif re.search(r"\b(los[et]|lost|decrease|decreased|less|lower)\b", cl):
                    sc[i] += 0.35
            if "kinetic energy" in cl:
                if re.search(r"\b(los[et]|lost|decrease|decreased|less|lower)\b", cl):
                    sc[i] -= 1.4
                elif re.search(r"\b(gain|gained|increase|increased|more|higher|greater)\b", cl):
                    sc[i] += 0.45
            if is_halfway and "kinetic energy" in cl and re.search(r"\b(one[\-\s]half|half|1/2|50%)\b", cl) and re.search(r"\b(gain|gained|reached|have)\b", cl):
                sc[i] += 0.90
        elif is_rise:
            if "potential energy" in cl and re.search(r"\b(los[et]|lost|decrease|decreased)\b", cl):
                sc[i] -= 1.4
            if "kinetic energy" in cl and re.search(r"\b(gain|gained|increase|increased)\b", cl):
                sc[i] -= 1.4

        if distinct_masses:
            if re.search(
                r"\b(?:same|equal)\s+(?:amount\s+of\s+)?(?:potential\s+energy|kinetic\s+energy|mechanical\s+energy|energy|momentum|weight|gravitational\s+force)\b",
                cl,
            ):
                sc[i] -= 1.4
            if is_fall and re.search(r"\b(?:same|equal)\s+(?:speed|velocity|acceleration|rate\s+of\s+fall)\b", cl):
                sc[i] += 0.65

    if is_neg:
        sc = [-x for x in sc]
    return [round(x, 4) for x in sc]


# ------------------------------------------------------------------------------
# 6. CLASSE PRINCIPALE : ALIX MATRICE CDDI V14.0 (DOUBLE SENS COMPLET)
# ------------------------------------------------------------------------------
class AlixMatriceCDDI:
    """
    Organe réflexif Concept <-> Dimensions <-> Déterminants <-> Indicateurs (V14.0).
    Combine Sens Ascendant (Indicateurs Q -> Ponts -> Dimensions C_k),
    Sens Descendant (Concept Q -> Fiche Wikipédia/P17 -> Indicateurs C_k),
    Contraste Dimensionnel (2x2 + X/non-X), Rôles Orientés S->V->O et Plancher Physique.
    """

    def __init__(
        self,
        con_props: Optional[sqlite3.Connection] = None,
        con_man: Optional[sqlite3.Connection] = None,
        con_wiki: Optional[sqlite3.Connection] = None,
        idf_fn=None,
    ):
        self.con_props = con_props
        self.con_man = con_man
        self.con_wiki = con_wiki
        self._idf_fn = idf_fn or (lambda w: 4.5)
        self.wn = _WordNetProjector()
        self._def_cache: Dict[str, str] = {}
        self._wiki_cache: Dict[str, Optional[str]] = {}

    def _idf(self, w: str) -> float:
        try:
            return float(self._idf_fn(w))
        except Exception:
            return 4.5

    @staticmethod
    def _norm_centered(arr: List[float], min_spread: float = 0.05) -> List[float]:
        n = len(arr)
        if n < 2:
            return [0.0] * n
        mu = sum(arr) / n
        mx = max(abs(x - mu) for x in arr)
        if mx <= min_spread:
            return [0.0] * n
        return [round((x - mu) / (mx + 0.18), 4) for x in arr]

    def _wiki_exact_lead(self, title_norm: str) -> Optional[str]:
        """Lookup B-tree instantané (< 0.2 ms) d'un article Wikipédia EN par titre normalisé."""
        t = title_norm.lower().strip()
        if t in self._wiki_cache:
            return self._wiki_cache[t]
        if self.con_wiki is None or len(t) < 4:
            self._wiki_cache[t] = None
            return None
        try:
            row = self.con_wiki.execute(
                "SELECT title, lead FROM articles WHERE title_norm = ? AND lang = 'en' LIMIT 1",
                (t,),
            ).fetchone()
            res = f"{row[0]}. {row[1][:900]}" if row and row[1] else None
        except Exception:
            res = None
        self._wiki_cache[t] = res
        return res

    def _get_dimension_definition(self, phrase: str) -> str:
        p = phrase.lower().replace("-", " ").strip()
        if p in self._def_cache:
            return self._def_cache[p]
        parts: List[str] = []
        w_lead = self._wiki_exact_lead(p)
        if w_lead:
            parts.append(w_lead[:750])
        if self.con_man is not None and len(p) >= 5 and not parts:
            try:
                rows = self.con_man.execute(
                    "SELECT f.text FROM facts_fts ft JOIN facts f ON f.id = ft.rowid "
                    "WHERE facts_fts MATCH ? AND f.source != 'BigBench_Logique' ORDER BY bm25(facts_fts) LIMIT 2",
                    (f'"{p}"',),
                ).fetchall()
                for (txt,) in rows:
                    parts.append(txt[:650])
            except Exception:
                pass
        if self.con_props is not None and len(p) >= 5:
            try:
                rows = self.con_props.execute(
                    "SELECT p.sentence FROM props_fts f JOIN props p ON p.id = f.rowid "
                    "WHERE props_fts MATCH ? ORDER BY bm25(props_fts) LIMIT 4",
                    (f'"{p}"',),
                ).fetchall()
                parts.extend(r[0] for r in rows)
            except Exception:
                pass
        txt_all = " ".join(parts)
        self._def_cache[p] = txt_all
        return txt_all

    # ------------------------------------------------------------------
    # CANAL 1 : CONTRASTE DIMENSIONNEL (PRÉFIXES `X/non-X` + GRILLE 2x2)
    # ------------------------------------------------------------------
    def _evidence_for_axis_term(
        self,
        term: str,
        q_low: str,
        q_field: Dict[str, float],
        q_toks: Set[str],
        q_stems: Set[str],
    ) -> float:
        tl = term.lower().strip()
        is_pref_neg = False
        base_term = tl
        m = _NEG_PREFIX_RE.match(tl)
        if m and tl.startswith("non"):
            is_pref_neg = True
            base_term = m.group(2)

        sub_terms = [w for w in re.findall(r"[a-z]{3,}", base_term) if w not in _CDDI_STOP]
        if not sub_terms:
            return 0.0

        morph_hit = 0.0
        for st in sub_terms[:2]:
            stm = _light_stem(st)
            if len(stm) >= 4 and stm in q_stems:
                if not re.search(rf"\b(?:not|no|never|without|non[\-\s]?)\s+{re.escape(stm)}", q_low):
                    morph_hit += 0.75

        wn_ov = 0.0
        for st in sub_terms[:2]:
            dfield = self.wn.disambiguated_field(st, q_toks)
            df_stems = {_light_stem(k): v for k, v in dfield.items()}
            for w, qv in q_field.items():
                if w in dfield:
                    wn_ov += dfield[w] * qv * (self._idf(w) / 6.5)
                else:
                    ws = _light_stem(w)
                    if len(ws) >= 4 and ws in df_stems:
                        wn_ov += 0.65 * df_stems[ws] * qv * (self._idf(w) / 6.5)
        wn_sc = wn_ov / (len(sub_terms) + 0.5)

        def_txt = self._get_dimension_definition(base_term)
        def_sc = 0.0
        if def_txt:
            def_toks = set(tok_sci(def_txt)) - _CDDI_STOP
            def_stems = {_light_stem(w) for w in def_toks if len(w) >= 4}
            hits_w = 0.0
            for qw in q_toks:
                if qw in def_toks:
                    hits_w += self._idf(qw)
                elif len(qw) >= 4 and _light_stem(qw) in def_stems:
                    hits_w += 0.65 * self._idf(qw)
            def_sc = hits_w / (math.sqrt(len(q_toks) + 1.0) * 6.5)

        total = morph_hit + 0.55 * wn_sc + 0.85 * def_sc
        return -total if is_pref_neg else total

    def _score_dimensions_and_grid(
        self,
        q: str,
        choices: List[str],
        q_spec_toks: Set[str],
        q_field: Dict[str, float],
        is_neg: bool,
    ) -> List[float]:
        n = len(choices)
        raw = [0.0] * n
        ql = q.lower()
        q_stems = {_light_stem(w) for w in q_spec_toks if len(w) >= 4}

        neg_pairs = _find_contrastive_neg_pairs(choices)
        for pos_t, neg_t, pos_idxs, neg_idxs in neg_pairs:
            q_denies_pos = bool(re.search(rf"\b(?:not|no|never|without|lacks?|non[\-\s]?)\s+{re.escape(pos_t)}\b", ql))
            pos_ev = self._evidence_for_axis_term(pos_t, ql, q_field, q_spec_toks, q_stems)
            neg_def_ev = 0.0
            if not neg_t.startswith("non-"):
                neg_def_ev = self._evidence_for_axis_term(neg_t, ql, q_field, q_spec_toks, q_stems)
            else:
                def_neg = self._get_dimension_definition(neg_t)
                if def_neg and re.search(rf"\bnon[\-\s]?{re.escape(pos_t)}\b", def_neg.lower()):
                    neg_sents = [s for s in re.split(r"(?<=[.!?])\s+", def_neg) if re.search(rf"\bnon[\-\s]?{re.escape(pos_t)}\b", s.lower())]
                    if neg_sents:
                        nt = set(tok_sci(" ".join(neg_sents))) - _CDDI_STOP
                        neg_def_ev = sum(self._idf(w) for w in (q_spec_toks & nt)) / (math.sqrt(len(q_spec_toks) + 1.0) * 8.0)

            if q_denies_pos:
                pos_ev -= 1.2
            delta = pos_ev - neg_def_ev
            if abs(delta) >= 0.15:
                sgn = 1.0 if delta > 0 else -1.0
                mag = min(1.6, abs(delta))
                for idx in pos_idxs:
                    raw[idx] += sgn * mag
                for idx in neg_idxs:
                    raw[idx] -= sgn * mag

        # Grille 2x2 uniquement lorsqu'au moins une paire morphologique contrastive (X / non-X) est déjà présente
        # (évite les faux positifs sur les choix statistiques génériques tout en résolvant parfaitement les grilles scientifiques 2x2)
        axes_2x2 = _detect_2x2_axes(choices) if neg_pairs else None
        if axes_2x2:
            for t1, t2, idxs1, idxs2 in axes_2x2:
                is_dup = any((idxs1 == pos_i and idxs2 == neg_i) or (idxs1 == neg_i and idxs2 == pos_i) for _, _, pos_i, neg_i in neg_pairs)
                if is_dup:
                    continue
                if any(w in _DIR_ONLY_WORDS for w in (t1.split() + t2.split())):
                    continue
                s1 = self._evidence_for_axis_term(t1, ql, q_field, q_spec_toks, q_stems)
                s2 = self._evidence_for_axis_term(t2, ql, q_field, q_spec_toks, q_stems)
                diff = s1 - s2
                if abs(diff) >= 0.12:
                    step = min(1.4, abs(diff)) * (1.0 if diff > 0 else -1.0)
                    for idx in idxs1:
                        raw[idx] += step
                    for idx in idxs2:
                        raw[idx] -= step

        if is_neg:
            raw = [-x for x in raw]
        return self._norm_centered(raw, min_spread=0.08)

    # ------------------------------------------------------------------
    # CANAL 2A : ENTONNOIR ASCENDANT 2-SAUTS (INDICATEURS Q -> PONTS -> DIM C_k)
    # ------------------------------------------------------------------
    def _build_q_ascending_field(
        self,
        q_spec_toks: Set[str],
        q_spec_ranked: List[str],
    ) -> Tuple[Dict[str, float], Dict[str, float]]:
        q_wn_field: Dict[str, float] = {}
        for w in q_spec_ranked[:10]:
            q_wn_field[w] = max(q_wn_field.get(w, 0.0), 1.0)
            if self.wn.ready:
                pf = self.wn.disambiguated_field(w, q_spec_toks - {w})
                for k, v in pf.items():
                    if k != w:
                        q_wn_field[k] = max(q_wn_field.get(k, 0.0), 0.85 * v)

        q_bridge: Dict[str, float] = {}
        clean_r = [re.sub(r"[^a-z0-9]", "", w.lower()) for w in q_spec_ranked[:5]]
        clean_r = [w for w in clean_r if len(w) >= 3 and w not in ("and", "not", "near")]
        if len(clean_r) >= 2:
            cand_queries = [f'"{clean_r[0]}" AND "{clean_r[1]}"']
            if len(clean_r) >= 3:
                cand_queries.append(f'"{clean_r[0]}" AND "{clean_r[2]}"')
                cand_queries.append(f'"{clean_r[1]}" AND "{clean_r[2]}"')

            # 1. Ponts causaux/fonctionnels dans GenericsKB + ATOMIC-2020 (1,30M — 100 % orthogonal à Pilier 17 !)
            if self.con_props is not None:
                seen_s: Set[str] = set()
                for fq in cand_queries[:3]:
                    try:
                        rows = self.con_props.execute(
                            "SELECT bm25(props_fts), p.score, p.sentence FROM props_fts f JOIN props p ON p.id = f.rowid "
                            "WHERE props_fts MATCH ? ORDER BY bm25(props_fts) LIMIT 6",
                            (fq,),
                        ).fetchall()
                        for bm, psc, sent in rows:
                            if sent in seen_s:
                                continue
                            seen_s.add(sent)
                            stoks = set(tok_sci(sent)) - _CDDI_STOP
                            qh = q_spec_toks & stoks
                            w_sent = min(1.2, 0.04 * max(0.0, -float(bm)) + 0.30 * len(qh)) * (0.7 + 0.3 * float(psc or 0.7))
                            for bt in stoks - q_spec_toks:
                                if len(bt) >= 3 and self._idf(bt) >= 3.2:
                                    q_bridge[bt] = min(2.5, q_bridge.get(bt, 0.0) + w_sent * 0.40)
                    except Exception:
                        pass
                    if len(seen_s) >= 8:
                        break
        return q_wn_field, q_bridge

    def _score_ascending_funnel(
        self,
        choices: List[str],
        q_all_toks: Set[str],
        q_spec_toks: Set[str],
        q_wn_field: Dict[str, float],
        q_bridge: Dict[str, float],
        is_neg: bool,
    ) -> List[float]:
        n = len(choices)
        choice_toks = [_extract_hyphen_aware_tokens(c) for c in choices]
        opt_df = Counter(w for ts in choice_toks for w in set(ts))
        max_df = max(1, n // 2)
        raw = [0.0] * n

        q_wn_stems = {_light_stem(k): v for k, v in q_wn_field.items() if len(k) >= 4}
        q_br_stems = {_light_stem(k): v for k, v in q_bridge.items() if len(k) >= 4}

        for i, ts in enumerate(choice_toks):
            diff_new = [w for w in ts if opt_df[w] <= max_df and w not in q_all_toks and not w.startswith("non-")]
            if not diff_new:
                continue

            wn_conv = 0.0
            bridge_conv = 0.0
            for dw in diff_new[:6]:
                if dw in q_bridge:
                    bridge_conv += q_bridge[dw] * (self._idf(dw) / 6.0)
                elif len(dw) >= 4 and _light_stem(dw) in q_br_stems:
                    bridge_conv += 0.65 * q_br_stems[_light_stem(dw)] * (self._idf(dw) / 6.0)

                if self.wn.ready:
                    dfield = self.wn.disambiguated_field(dw, q_spec_toks)
                    best_link = 0.0
                    for k, v in dfield.items():
                        if k in q_wn_field:
                            link = v * q_wn_field[k] * (self._idf(k) / 6.5)
                            if link > best_link:
                                best_link = link
                        elif len(k) >= 4 and _light_stem(k) in q_wn_stems:
                            link = 0.65 * v * q_wn_stems[_light_stem(k)] * (self._idf(k) / 6.5)
                            if link > best_link:
                                best_link = link
                        if k in q_bridge:
                            bridge_conv += 0.45 * v * q_bridge[k] * (self._idf(k) / 6.5)
                    wn_conv += best_link

            norm_d = math.sqrt(len(diff_new) + 1.0)
            raw[i] = (0.70 * wn_conv + 0.75 * bridge_conv) / norm_d

        if is_neg:
            raw = [-x for x in raw]
        return self._norm_centered(raw, min_spread=0.08)

    # ------------------------------------------------------------------
    # CANAL 2B : SENS DESCENDANT (CONCEPT(Q) -> FICHE WIKI/P17 -> INDICATEURS C_k)
    # ------------------------------------------------------------------
    def _score_descending_concept(
        self,
        q: str,
        choices: List[str],
        q_spec_ranked: List[str],
        is_neg: bool,
    ) -> List[float]:
        """
        Sens Descendant CDDI : détecte un Concept scientifique nommé dans Q
        (bigramme comme `convergent evolution`, `genetic drift`, `cell cycle`, `greenhouse effect`
        ou terme technique rare `mitosis`, `photosynthesis`, `osmosis`), ouvre sa Fiche
        Wikipédia exacte (B-tree < 0.2 ms) + définition Pilier 17, puis évalue quel choix C_k
        instancie le mieux ses dimensions/exemples concrets.
        """
        n = len(choices)
        if self.con_wiki is None and self.con_man is None:
            return [0.0] * n

        # Extraire candidats concepts (bigrammes contigus propres dans l'ordre naturel du thème)
        q_words = [w for w in re.findall(r"[a-zA-Z]+(?:-[a-zA-Z]+)?", q.lower()) if len(w) >= 3]
        bigrams: List[str] = []
        for idx in range(len(q_words) - 1):
            w1, w2 = q_words[idx], q_words[idx + 1]
            if w1 not in _CDDI_STOP and w2 not in _CDDI_STOP:
                bg = f"{w1} {w2}"
                if bg not in bigrams:
                    bigrams.append(bg)

        concept_texts: List[str] = []
        matched_concepts: List[str] = []
        # 1. Lookup B-tree ultra-rapide sur les bigrammes-concepts de Q (ex: "convergent evolution")
        for bg in bigrams[:6]:
            lead = self._wiki_exact_lead(bg)
            if not lead and bg.endswith("s"):
                lead = self._wiki_exact_lead(bg[:-1])
            if lead:
                concept_texts.append(lead)
                matched_concepts.append(bg)
                if len(concept_texts) >= 2:
                    break

        # 2. Si aucun bigramme exact dans Wiki, essayer les 2 unigrammes scientifiques les plus rares (IDF >= 6.0)
        if not concept_texts:
            for uw in q_spec_ranked[:3]:
                if len(uw) >= 5 and self._idf(uw) >= 6.0:
                    lead = self._wiki_exact_lead(uw)
                    if not lead and uw.endswith("s"):
                        lead = self._wiki_exact_lead(uw[:-1])
                    if lead:
                        concept_texts.append(lead)
                        matched_concepts.append(uw)
                        if len(concept_texts) >= 2:
                            break

        # 3. Compléter par 2 blocs Pilier 17 sur le concept principal trouvé (contient souvent les exemples de manuels !)
        if matched_concepts and self.con_man is not None:
            cp = matched_concepts[0]
            try:
                rows = self.con_man.execute(
                    "SELECT f.text FROM facts_fts ft JOIN facts f ON f.id = ft.rowid "
                    "WHERE facts_fts MATCH ? AND f.source != 'BigBench_Logique' ORDER BY bm25(facts_fts) LIMIT 2",
                    (f'"{cp}"',),
                ).fetchall()
                for (txt,) in rows:
                    concept_texts.append(txt[:900])
            except Exception:
                pass

        if not concept_texts:
            return [0.0] * n

        fiche_txt = " ".join(concept_texts)
        fiche_toks = set(tok_sci(fiche_txt)) - _CDDI_STOP
        fiche_stems = {_light_stem(w) for w in fiche_toks if len(w) >= 4}
        q_all = set(tok_sci(q)) - _CDDI_STOP

        choice_toks = [_extract_hyphen_aware_tokens(c) for c in choices]
        opt_df = Counter(w for ts in choice_toks for w in set(ts))
        max_df = max(1, n // 2)
        raw = [0.0] * n

        for i, ts in enumerate(choice_toks):
            diff = [w for w in ts if opt_df[w] <= max_df and w not in q_all and not w.startswith("non-")]
            if not diff:
                diff = [w for w in ts if opt_df[w] <= max_df and not w.startswith("non-")]
            if not diff:
                continue
            ov = 0.0
            for dw in diff[:8]:
                if dw in fiche_toks:
                    ov += self._idf(dw)
                elif len(dw) >= 4 and _light_stem(dw) in fiche_stems:
                    ov += 0.65 * self._idf(dw)
            # Atténuer si le choix nie explicitement son prédicat (`does not`, `cannot`, `never`)
            if ov > 0.0 and re.search(r"\b(?:does\s+not|do\s+not|cannot|can't|never|will\s+not|would\s+not)\b", choices[i].lower()):
                ov *= 0.25
            raw[i] = ov / (math.sqrt(len(diff) + 1.0) * 6.0)

        if is_neg:
            raw = [-x for x in raw]
        return self._norm_centered(raw, min_spread=0.08)

    # ------------------------------------------------------------------
    # CANAL 3 : VÉRIFICATION ORIENTÉE DES RÔLES (CIBLÉE SUR A AND B)
    # ------------------------------------------------------------------
    def _score_directed_roles(
        self,
        choices: List[str],
        ev_law: str,
        is_neg: bool,
    ) -> List[float]:
        n = len(choices)
        choice_roles = [extract_directed_roles(c) for c in choices]
        if not any(choice_roles):
            return [0.0] * n

        pair_queries: List[Tuple[str, str]] = []
        seen_pq: Set[Tuple[str, str]] = set()
        for rs in choice_roles:
            for _rel, srcs, dsts in rs:
                sa = sorted([w for w in srcs if "_" not in w and len(w) >= 4], key=lambda w: self._idf(w), reverse=True)
                sb = sorted([w for w in dsts if "_" not in w and len(w) >= 4], key=lambda w: self._idf(w), reverse=True)
                if sa and sb and sa[0] != sb[0]:
                    key = (sa[0], sb[0]) if sa[0] < sb[0] else (sb[0], sa[0])
                    if key not in seen_pq:
                        seen_pq.add(key)
                        pair_queries.append(key)

        ev_sents: List[str] = []
        if ev_law:
            ev_sents.extend(re.split(r"(?<=[.!?])\s+", ev_law[:1200]))

        for a, b in pair_queries[:4]:
            fq = f'"{a}" AND "{b}"'
            if self.con_man is not None:
                try:
                    rows = self.con_man.execute(
                        "SELECT f.text FROM facts_fts ft JOIN facts f ON f.id = ft.rowid "
                        "WHERE facts_fts MATCH ? AND f.source != 'BigBench_Logique' ORDER BY bm25(facts_fts) LIMIT 2",
                        (fq,),
                    ).fetchall()
                    for (txt,) in rows:
                        for s in re.split(r"(?<=[.!?])\s+", txt[:1000]):
                            sl = s.lower()
                            if a in sl and b in sl:
                                ev_sents.append(s)
                except Exception:
                    pass
            if self.con_props is not None:
                try:
                    rows = self.con_props.execute(
                        "SELECT p.sentence FROM props_fts f JOIN props p ON p.id = f.rowid "
                        "WHERE props_fts MATCH ? ORDER BY bm25(props_fts) LIMIT 4",
                        (fq,),
                    ).fetchall()
                    ev_sents.extend(r[0] for r in rows)
                except Exception:
                    pass

        ev_roles: List[Tuple[str, Set[str], Set[str]]] = []
        for s in ev_sents:
            if 18 <= len(s) <= 360:
                ev_roles.extend(extract_directed_roles(s))
        if not ev_roles:
            return [0.0] * n

        raw = [0.0] * n
        for i, c_rs in enumerate(choice_roles):
            if not c_rs:
                continue
            sc_i = 0.0
            for c_rel, c_src, c_dst in c_rs:
                for e_rel, e_src, e_dst in ev_roles:
                    fwd = bool(c_src & e_src) and bool(c_dst & e_dst)
                    rev = bool(c_src & e_dst) and bool(c_dst & e_src)
                    if c_rel == e_rel:
                        if fwd and not rev:
                            sc_i += 0.90
                        elif rev and not fwd:
                            sc_i -= 1.40
                    elif c_rel == "CONVERT" and e_rel == "CAPTURE_USE":
                        if (c_src & e_dst) and (c_dst & e_src):
                            sc_i -= 1.60
                    elif c_rel == "CAPTURE_USE" and e_rel == "CONVERT":
                        if (c_dst & e_src) and not (c_src & e_dst):
                            sc_i += 0.35
            raw[i] = max(-3.0, min(3.0, sc_i))

        if is_neg:
            raw = [-x for x in raw]
        return self._norm_centered(raw, min_spread=0.12)

    # ------------------------------------------------------------------
    # POINT D'ENTRÉE UNIFIÉ
    # ------------------------------------------------------------------
    def evaluate(
        self,
        question: str,
        choices: List[str],
        q_idf: Optional[List[str]] = None,
        ev_law: str = "",
        is_neg: Optional[bool] = None,
    ) -> Dict[str, Any]:
        n = len(choices)
        zeros = [0.0] * n
        if n < 2 or _is_symbolic_or_numeric_choices(choices):
            return {"scores": zeros, "active_channels": [], "is_neg": bool(is_neg), "channels": {}}

        neg = detect_selection_negation(question) if is_neg is None else bool(is_neg)
        q_all_toks = set(tok_sci(question)) - _CDDI_STOP
        if len(q_all_toks) < 2:
            return {"scores": zeros, "active_channels": [], "is_neg": neg, "channels": {}}

        # Séparer le Concept Commun partagé par les choix des Contraintes Spécifiques de Q
        ch_tok_sets = [set(_extract_hyphen_aware_tokens(c)) for c in choices]
        opt_df = Counter(w for ts in ch_tok_sets for w in ts)
        common_concept = {w for w, cnt in opt_df.items() if cnt >= max(3, n - 1)}
        q_spec_toks = (q_all_toks - common_concept) or q_all_toks
        q_spec_ranked = sorted(q_spec_toks, key=lambda w: self._idf(w), reverse=True)

        # 1. Plancher PHYSIQUE incompressible
        phys_sc = _score_physical_floor(question, choices, is_neg=neg)

        # 2. Entonnoir Ascendant 2-Sauts (WordNet RAM + GenericsKB/ATOMIC + Pilier 17)
        q_wn_field, q_bridge = self._build_q_ascending_field(q_spec_toks, q_spec_ranked)
        fun_up_sc = self._score_ascending_funnel(choices, q_all_toks, q_spec_toks, q_wn_field, q_bridge, is_neg=neg)

        # 3. Sens Descendant (Concept(Q) -> Fiche Wikipédia/Pilier 17 -> Indicateurs C_k)
        fun_dn_sc = self._score_descending_concept(question, choices, q_spec_ranked, is_neg=neg)

        # 4. Contraste Dimensionnel (Paires `X / non-X` + Grilles 2x2)
        dim_sc = self._score_dimensions_and_grid(question, choices, q_spec_toks, q_wn_field, is_neg=neg)

        # 5. Vérification Orientée S->V->O ciblée sur A AND B
        role_sc = self._score_directed_roles(choices, ev_law=ev_law, is_neg=neg)

        # Poids calibrés par ablation sur les 5 canaux prouvés (Double Sens Bidirectionnel + Plancher Physique + Rôles + Préfixes)
        combined = [
            round(
                1.25 * phys_sc[i]
                + 1.00 * fun_up_sc[i]
                + 0.85 * fun_dn_sc[i]
                + 0.75 * dim_sc[i]
                + 0.50 * role_sc[i],
                4,
            )
            for i in range(n)
        ]

        active = [
            name for name, vec in (
                ("CDDI_PlancherPhysique", phys_sc),
                ("CDDI_EntonnoirAscendant", fun_up_sc),
                ("CDDI_ConceptDescendant", fun_dn_sc),
                ("CDDI_Dimensions2x2_Prefix", dim_sc),
                ("CDDI_RolesOrientes_SVO", role_sc),
            )
            if any(abs(v) > 0.01 for v in vec)
        ]

        return {
            "scores": combined,
            "active_channels": active,
            "is_neg": neg,
            "channels": {
                "phys": phys_sc,
                "fun_up": fun_up_sc,
                "fun_dn": fun_dn_sc,
                "dim": dim_sc,
                "roles": role_sc,
            },
        }
