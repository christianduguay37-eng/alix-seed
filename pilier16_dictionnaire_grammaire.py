#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  📖🔤 PILIER 16 — DICTIONNAIRE DE SENS (WORDNET EN+FR) & GRAMMAIRE FR/EN
================================================================================
  Architecture suggérée par Christian Duguay (2026-12-02) :
    1. Dictionnaire de définitions par sens (WordNet EN 117k synsets + OMW FR)
       stocké 100 % hors-ligne dans la Cathédrale du Savoir Universel.
    2. Règles de grammaire & liaisons de mots (FR & EN) :
       - Étiquetage grammatical POS (Nom / Verbe / Adjectif / Adverbe)
       - Groupes Nominaux Soudés (EN: ADJ/NOM + NOM ; FR: NOM + ADJ / NOM + de + NOM)
       - Polarité & directionnalité verbale (+1 / -1) + négation
    3. Désambiguïsation de Lesk Étendue (1986, TRL 9, 0 token, < 2 ms) :
       - Choisit le SEUL sens du dictionnaire dont la définition + hyperonymes
         recouvrent le contexte de la phrase (élimine era->baseball, fold->poker).
================================================================================
"""

from __future__ import annotations

import re
import unicodedata
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

PILIER16_NLTK_DIR = Path(
    r"C:\Alix\SAUVEGARDE_ALIX\Cerveau Alix\Cathedrale_du_Savoir_Universel\16_Dictionnaire_Grammaire_FR_EN\nltk_data"
)

_WN_READY = False
_WN = None
_POS_TAG = None

STOP_GLOSS = {
    "the", "a", "an", "of", "to", "in", "on", "for", "with", "at", "by", "from", "as", "or",
    "and", "is", "are", "was", "were", "be", "been", "being", "that", "this", "which", "who",
    "it", "its", "by", "into", "over", "under", "about", "through", "such", "some", "any",
    "one", "two", "something", "someone", "having", "made", "used", "using", "form", "act",
    "state", "process", "part", "kind", "type", "way", "place", "thing", "person", "cause",
    "make", "having", "characterized", "relating", "pertaining", "consisting", "having",
}

INCREASE_WORDS = {
    "increase", "increases", "increased", "more", "higher", "faster", "warmer", "hotter",
    "longer", "stronger", "greater", "rise", "rises", "grow", "grows", "gain", "gains",
    "expand", "expands", "higher", "most", "maximum", "quickly", "rapidly",
    "augmente", "plus", "rapide", "chaud", "fort", "grand",
}

DECREASE_WORDS = {
    "decrease", "decreases", "decreased", "less", "lower", "slower", "cooler", "colder",
    "shorter", "weaker", "smaller", "reduce", "reduces", "reduced", "drop", "drops",
    "lose", "loses", "lost", "shrink", "unable", "prevent", "prevents", "stop", "stops",
    "block", "blocks", "blocked", "diminue", "moins", "lent", "froid", "faible", "court",
}


def _ensure_nltk() -> bool:
    global _WN_READY, _WN, _POS_TAG
    if _WN_READY:
        return True
    try:
        import nltk
        if str(PILIER16_NLTK_DIR) not in nltk.data.path:
            nltk.data.path.insert(0, str(PILIER16_NLTK_DIR))
        from nltk.corpus import wordnet as wn
        _WN = wn
        _POS_TAG = nltk.pos_tag
        # Warm-up rapide
        _WN.synsets("water")
        _WN_READY = True
        return True
    except Exception:
        return False


def _tok_clean(text: str) -> List[str]:
    return [w for w in re.findall(r"[a-zA-Z]+", text.lower()) if len(w) >= 3 and w not in STOP_GLOSS]


def _penn_to_wn(tag: str):
    if not _WN:
        return None
    if tag.startswith("NN"):
        return _WN.NOUN
    if tag.startswith("VB"):
        return _WN.VERB
    if tag.startswith("JJ"):
        return _WN.ADJ
    if tag.startswith("RB"):
        return _WN.ADV
    return None


def extraire_liaisons_en(sentence: str) -> Dict[str, Any]:
    """
    Règles de grammaire anglaise :
      - Étiquetage POS (Nom / Verbe / Adjectif / Adverbe)
      - Extraction des Groupes Nominaux Soudés : (JJ|VBN|VBG)* (NN|NNS|NNP|NNPS)+
      - Extraction des verbes principaux + polarité (+1 / -1) + négation
    """
    tokens = re.findall(r"[A-Za-z]+(?:-[A-Za-z]+)?", sentence)
    tagged: List[Tuple[str, str]] = []
    if _ensure_nltk() and _POS_TAG is not None and tokens:
        try:
            tagged = _POS_TAG(tokens)
        except Exception:
            tagged = [(t, "NN") for t in tokens]
    else:
        tagged = [(t, "NN") for t in tokens]

    # Chunking grammatical EN : (JJ|VBN|VBG)* NN+
    noun_phrases: List[str] = []
    cur: List[Tuple[str, str]] = []
    for word, tag in tagged:
        if tag in ("JJ", "JJR", "JJS", "VBN", "VBG", "NN", "NNS", "NNP", "NNPS"):
            cur.append((word, tag))
        else:
            if cur and any(t.startswith("NN") for _, t in cur):
                # Retirer les adjectifs/participes qui traînent après le dernier nom
                while cur and not cur[-1][1].startswith("NN"):
                    cur.pop()
                if len(cur) >= 2:
                    np_str = " ".join(w.lower() for w, _ in cur)
                    if np_str not in noun_phrases:
                        noun_phrases.append(np_str)
            cur = []
    if cur and any(t.startswith("NN") for _, t in cur):
        while cur and not cur[-1][1].startswith("NN"):
            cur.pop()
        if len(cur) >= 2:
            np_str = " ".join(w.lower() for w, _ in cur)
            if np_str not in noun_phrases:
                noun_phrases.append(np_str)

    verbs = [w.lower() for w, t in tagged if t.startswith("VB") and len(w) >= 3]
    nouns = [w.lower() for w, t in tagged if t.startswith("NN") and len(w) >= 3]
    adjs = [w.lower() for w, t in tagged if t.startswith("JJ") and len(w) >= 3]

    low_set = {w.lower() for w in tokens}
    pol = 0
    if low_set & INCREASE_WORDS:
        pol += 1
    if low_set & DECREASE_WORDS:
        pol -= 1
    has_neg = bool(re.search(r"\b(not|never|no|without|unable|except|least|false|incorrect)\b", sentence.lower()))

    return {
        "tagged": tagged,
        "noun_phrases": noun_phrases,
        "nouns": nouns,
        "verbs": verbs,
        "adjs": adjs,
        "polarity": pol,
        "has_negation": has_neg,
    }


def extraire_liaisons_fr(sentence: str) -> Dict[str, Any]:
    """
    Règles de grammaire française pour les liaisons de mots :
      - Groupes nominaux 'NOM + de/du/des/d' + NOM' (ex: 'vitesse de la lumière', 'planète du soleil')
      - Groupes 'NOM + ADJ' ou 'ADJ + NOM' (ex: 'recherche binaire', 'relativité générale', 'grande muraille')
    """
    n = unicodedata.normalize("NFKD", sentence.lower())
    clean = "".join(c for c in n if not unicodedata.combining(c))
    phrases: List[str] = []
    for m in re.finditer(r"\b([a-z]{3,})\s+(?:de\s+la|de\s+l'|du|des|de|d')\s*([a-z]{3,})\b", clean):
        phrases.append(f"{m.group(1)} de {m.group(2)}")
    tokens = re.findall(r"[a-z]{3,}", clean)
    low_set = set(tokens)
    pol = (1 if (low_set & INCREASE_WORDS) else 0) - (1 if (low_set & DECREASE_WORDS) else 0)
    has_neg = bool(re.search(r"\b(ne|n'|pas|aucun|aucune|jamais|sans|faux|non)\b", clean))
    return {"noun_phrases": phrases, "polarity": pol, "has_negation": has_neg}


def _synset_signature(syn) -> Set[str]:
    """Construit le sac définitionnel complet d'un sens WordNet (définition + exemples + hyperonymes + méronymes)."""
    bag: Set[str] = set(_tok_clean(syn.definition()))
    for ex in syn.examples():
        bag.update(_tok_clean(ex))
    for l in syn.lemmas():
        bag.update(_tok_clean(l.name().replace("_", " ")))
    for hyp in syn.hypernyms():
        bag.update(_tok_clean(hyp.definition()))
        for l in hyp.lemmas():
            bag.update(_tok_clean(l.name().replace("_", " ")))
    for mer in (syn.part_meronyms() + syn.substance_meronyms())[:4]:
        for l in mer.lemmas():
            bag.update(_tok_clean(l.name().replace("_", " ")))
    return bag


def lesk_disambiguate_sentence(sentence: str, lang: str = "eng") -> Dict[str, Any]:
    """
    Désambiguïsation de Lesk Étendue guidée par POS + Groupes Nominaux Soudés :
      - Pour chaque groupe nominal puis chaque mot porteur (avec sa classe grammaticale POS),
        sélectionne le SEUL synset WordNet dont la définition recouvre au maximum la phrase.
      - Retourne :
          * `senses` : liste des sens retenus (mot, synset, définition, hyperonymes, antonymes)
          * `expanded_gloss_terms` : vocabulaire définitionnel PROPRE (zéro polysémie parasite!)
          * `noun_phrases` : groupes nominaux soudés
          * `antonyms` : antonymes exacts des termes clés (crucial pour contraster dry vs wet, etc.)
    """
    if not _ensure_nltk() or _WN is None:
        return {"senses": [], "expanded_gloss_terms": set(), "noun_phrases": [], "antonyms": set(), "grammar": {}}

    gram = extraire_liaisons_en(sentence) if lang == "eng" else extraire_liaisons_fr(sentence)
    ctx_tokens: Set[str] = set(_tok_clean(sentence))

    # Pré-enrichir le contexte avec les définitions des mots NON-AMBIGUS (1 ou 2 synsets max, ex: 'mesozoic', 'sedimentary', 'magnet')
    if lang == "eng":
        for w, tag in gram["tagged"]:
            wl = w.lower()
            if len(wl) < 3 or wl in STOP_GLOSS:
                continue
            wn_pos = _penn_to_wn(tag)
            syns = _WN.synsets(wl, pos=wn_pos) if wn_pos else _WN.synsets(wl)
            if 1 <= len(syns) <= 2:
                ctx_tokens.update(_tok_clean(syns[0].definition()))
                for h in syns[0].hypernyms():
                    ctx_tokens.update(_tok_clean(h.definition()))

    senses = []
    expanded_gloss: Set[str] = set()
    antonyms: Set[str] = set()
    seen_words: Set[str] = set()

    # 1. D'abord tester les Groupes Nominaux Soudés dans WordNet (ex: 'sedimentary_rock', 'metamorphic_rock', 'chemical_property')
    for np_str in gram.get("noun_phrases", []):
        wn_key = np_str.replace(" ", "_")
        syns = _WN.synsets(wn_key, lang=lang) if lang != "eng" else _WN.synsets(wn_key)
        if syns:
            best = syns[0]
            sig = _synset_signature(best)
            senses.append({
                "term": np_str,
                "synset": best.name(),
                "pos": best.pos(),
                "definition": best.definition(),
                "hypernyms": [h.lemmas()[0].name().replace("_", " ") for h in best.hypernyms() if h.lemmas()],
            })
            expanded_gloss.update(sig)
            for w in np_str.split():
                seen_words.add(w)

    # 2. Ensuite désambiguïser chaque mot porteur avec sa vraie catégorie grammaticale POS
    tagged = gram.get("tagged", [(w, "NN") for w in _tok_clean(sentence)])
    for word, tag in tagged:
        wl = word.lower()
        if len(wl) < 3 or wl in STOP_GLOSS or wl in seen_words:
            continue
        wn_pos = _penn_to_wn(tag) if lang == "eng" else None
        if wn_pos is None and lang == "eng":
            continue
        syns = _WN.synsets(wl, pos=wn_pos) if lang == "eng" else _WN.synsets(wl, lang=lang)
        if not syns:
            continue
        seen_words.add(wl)

        # Algorithme de Lesk Étendu : scorer chaque synset par chevauchement avec ctx_tokens
        ctx_other = ctx_tokens - {wl}
        best_syn = syns[0]
        best_ov = -1.0
        for idx_s, syn in enumerate(syns[:10]):
            sig = _synset_signature(syn)
            ov = float(len(sig & ctx_other))
            # Léger a priori fréquence (sens #0 légèrement favorisé en cas d'égalité stricte)
            score = ov + (0.15 / (1.0 + idx_s))
            if score > best_ov:
                best_ov = score
                best_syn = syn

        sig_best = _synset_signature(best_syn)
        expanded_gloss.update(sig_best)
        for lem in best_syn.lemmas():
            for ant in lem.antonyms():
                antonyms.add(ant.name().lower().replace("_", " "))

        senses.append({
            "term": wl,
            "synset": best_syn.name(),
            "pos": best_syn.pos(),
            "definition": best_syn.definition(),
            "hypernyms": [h.lemmas()[0].name().replace("_", " ") for h in best_syn.hypernyms() if h.lemmas()],
        })

    return {
        "senses": senses,
        "expanded_gloss_terms": expanded_gloss,
        "noun_phrases": gram.get("noun_phrases", []),
        "antonyms": antonyms,
        "grammar": gram,
    }


if __name__ == "__main__":
    print("=" * 78)
    print("📖🔤 TEST PILIER 16 — DÉSAMBIGUÏSATION DE LESK & GRAMMAIRE FR/EN")
    print("=" * 78)
    for sample in (
        "A fold observed in layers of sedimentary rock most likely resulted from",
        "why many plants and animals died out at the end of the Mesozoic era",
        "George wants to warm his hands quickly by rubbing them",
        "Which of the following statements best explains why magnets usually stick to a refrigerator door",
    ):
        res = lesk_disambiguate_sentence(sample, lang="eng")
        print(f"\nQ: {sample}")
        print(f"   Groupes nominaux soudés : {res['noun_phrases']}")
        for s in res["senses"][:5]:
            print(f"   • {s['term']:16s} -> {s['synset']:20s} : {s['definition'][:85]}")
