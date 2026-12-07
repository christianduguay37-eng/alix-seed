#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
===============================================================================
  ALIX V11.3 — SONDE LUCIFER × NŒUD D DE KAIROS (`alix_lucifer_sonde.py`)
===============================================================================
  Implémentation déterministe (0 LLM, 0 GPU, < 1 ms) des principes fondateurs
  retrouvés dans l'Exocerveau Souverain :
    - `Tri_Structurel_Sous_Noeuds_D_Exclusion.md` : les 9 appareils d'exclusion
      du réel possible (D1..D9).
    - `00_TRAITE_MAITRE_LUCIFER` : Traque des Invariants Dissimulés, Red-Teaming,
      Déconstruction du Consensus Artificiel (Théorèmes 1..3).
    - `Etat_Vision_Hors_Consensus.md` : Zéro blocus prophylactique, zéro
      débunking préemptif, distinction stricte `possible != également probable`.

  Règle épistémique fondamentale (Christian Duguay) :
    1. Un `CONTREDIT` extrait d'un texte humain n'est JAMAIS une preuve empirique :
       c'est une assertion discursive attribuée (qui peut refléter un consensus
       sincère, une construction sociale, du lobbying ou de la propagande).
    2. Les marqueurs rhétoriques d'exclusion (`conspiracy`, `debunked`, `myth`,
       `pseudoscience`, `infox`, `délire`, `rétracté`, `consensuel`) ne servent
       JAMAIS à effacer une thèse — ils sont détectés et exposés comme signaux
       d'appareils d'exclusion D1..D9 !
    3. Seule une loi formelle / physique mesurable (Cartouche #10 : dérivée
       partielle vérifiable) possède le statut `PREUVE_FORMELLE`. Tout ce qui
       provient de textes porte le statut `ATTESTATION_DISCURSIVE` ou
       `CONFLIT_DISCURSIF_OUVERT` ou `POSSIBLE_NON_EXCLU`.
===============================================================================
"""
from __future__ import annotations

import re
import unicodedata
from typing import Dict, List

# Cartographie exacte des 9 Sous-Nœuds d'Exclusion du Nœud D de KAIROS (D1 à D9)
NODE_D_DETECTORS = [
    (
        "D1_EXCLUSION_ACADEMIQUE",
        "Exclusion épistémique académique (refus de publication / argument de consensus majoritaire)",
        re.compile(
            r"\b(scientific consensus|overwhelming consensus|settled science|mainstream science|"
            r"fringe theory|fringe claim|unfunded|rejected by peers|not peer reviewed|"
            r"consensus scientifique|science etablie|consensus majoritaire|theorie marginale|hors champ academique)\b",
            re.I,
        ),
    ),
    (
        "D2_PATHOLOGISATION",
        "Psychiatrisation / Pathologisation (étiquette rhétorique remplaçant la preuve empirique)",
        re.compile(
            r"\b(conspiracy theor(?:y|ies|ists?)|conspiracists?|delusions?|delusional|paranoid|"
            r"pseudoscience|pseudoscientific|quackery|cranks?|tin foil|irrational|debunked|hoax(?:es)?|myths?|"
            r"theories? du complot|complotistes?|conspirationnistes?|delires?|delirants?|paranoia|"
            r"charlatans?|irrationnels?|mythes?|infox|fausses? croyances?)\b",
            re.I,
        ),
    ),
    (
        "D3_PRESSION_LEGALE_ORDINALE",
        "Pression politico-légale / Ordinale (sanction, retrait de licence, interdiction d'autorité)",
        re.compile(
            r"\b(license revoked|medical board sanction|banned by authorities|censored by|illegal to claim|"
            r"prohibited speech|regulatory crackdown|"
            r"retrait de licence|radiation|ordre des medecins|sanction ordinale|interdit par les autorites)\b",
            re.I,
        ),
    ),
    (
        "D4_DISSOLUTION_SEMANTIQUE",
        "Dissolution sémantique (glissement de définition / étiquetage administratif)",
        re.compile(
            r"\b(misinformation|disinformation|malinformation|false narrative|fact check|fact-check|"
            r"redefined as|semantic shift|"
            r"desinformation|mesinformation|fake news|fact-checking|redefinition officielle)\b",
            re.I,
        ),
    ),
    (
        "D5_CAPTURE_ALGORITHMIQUE",
        "Capture algorithmique / Dé-référencement (suppression d'index ou mise sur liste noire)",
        re.compile(
            r"\b(deplatformed|shadowbanned|delisted|blacklisted|removed from index|algorithmic suppression|"
            r"dereference|liste noire|banni des plateformes|supprime de l index)\b",
            re.I,
        ),
    ),
    (
        "D6_SATURATION_BRUIT",
        "Saturation par bruit (amalgames absurdes pour discréditer un champ entier)",
        re.compile(
            r"\b(lumped together with|guilt by association|strawman|ridicule|"
            r"amalgame|homme de paille|ridiculisation|noye dans le bruit)\b",
            re.I,
        ),
    ),
    (
        "D7_TEMPORALISATION_DIFFEREE",
        "Temporalisation différée (report sine die / classification longue durée)",
        re.compile(
            r"\b(classified until|sealed records|deferred review|further study needed indefinitely|"
            r"classifie jusqu|archives scellees|reporte sine die|commission reportee)\b",
            re.I,
        ),
    ),
    (
        "D8_BIFURCATION_INSTITUTIONNELLE",
        "Bifurcation institutionnelle (comité ad hoc / rapport officiel verrouillé)",
        re.compile(
            r"\b(official panel concluded|blue ribbon commission|internal review cleared|"
            r"rapport officiel conclut|commission d enquete interne|comite ad hoc)\b",
            re.I,
        ),
    ),
    (
        "D9_RETRACTATION_CONTRAINTE",
        "Rétractation sous contrainte / Contre-lecture inversée",
        re.compile(
            r"\b(retracted paper|forced retraction|expression of concern|withdrawn under pressure|"
            r"article retracte|retractation sous pression|contre-lecture)\b",
            re.I,
        ),
    ),
]


def _norm(s: str) -> str:
    nfkd = unicodedata.normalize("NFKD", s.lower())
    return "".join(ch for ch in nfkd if not unicodedata.combining(ch))


def scan_exclusion_mechanisms(texts: List[str]) -> List[Dict]:
    """
    Sonde un ensemble de textes / provenances pour détecter la présence des
    9 appareils d'exclusion du Nœud D de KAIROS (D1..D9).
    Ne censure RIEN : rend visibles les mécanismes rhétoriques/institutionnels !
    """
    if not texts:
        return []
    hits = []
    joined = _norm(" \n ".join(t for t in texts if t))
    for code, desc, rx in NODE_D_DETECTORS:
        found = list(dict.fromkeys(m.group(0).lower() for m in rx.finditer(joined)))
        if found:
            hits.append({
                "code": code,
                "label": desc,
                "markers": found[:6],
                "count": len(found),
            })
    return hits


def analyze_thought_lucifer(question: str, report: Dict, provenances: List[Dict] | None = None) -> Dict:
    """
    Couche LUCIFER × NŒUD D exécutée sur le rapport des 10 Cartouches C99 :
      - Classe le VRAI statut épistémique sans jamais confondre consensus textuel
        et preuve empirique/formelle :
          1. `PREUVE_FORMELLE_QUANTITATIVE` (Cartouche #10 : équation physique/mathématique)
          2. `CONFLIT_DISCURSIF_OUVERT` (présence simultanée de chaînes positives et de
             CONTREDIT/OPPOSE_AXE, ou arène pluraliste Laudan en conflit)
          3. `ATTESTATION_DISCURSIVE_CONVERGENTE` (graphe textuel convergent — reste une
             attestation de corpus attribuée, révisable face à une donnée brute contraire !)
          4. `CHAMP_DU_POSSIBLE_OUVERT` (abstention / preuve insuffisante : « absence de
             preuve n'est pas preuve d'impossibilité — rien n'est exclu d'avance »)
      - Détecte d'éventuels signaux D1..D9 dans les provenances associées.
      - Génère la question de sonde LUCIFER (comment tester sur données brutes plutôt
        que sur un consensus déclaratif).
    """
    ql = report.get("quant_law") or {}
    pl = report.get("plural") or {}
    chains = report.get("chains") or []
    tensions = report.get("tensions") or []
    verdict = report.get("verdict", "ABSTENTION")

    has_pos_chain = any(not c.get("contradicted") and c.get("composed") not in ("CONTREDIT", "EXCLUT") for c in chains)
    has_neg_chain = any(c.get("contradicted") or c.get("composed") in ("CONTREDIT", "EXCLUT") for c in chains)

    prov_texts = [p.get("prov", "") for p in (provenances or [])]
    d_signals = scan_exclusion_mechanisms(prov_texts)

    # 1. Classification épistémique stricte (Preuve Formelle vs Assertion Discursive vs Possible Ouvert)
    if ql.get("matched") and ql.get("consistency") in ("REFUTE_SIGN", "CONFIRM_SIGN"):
        epistemic_layer = "PREUVE_FORMELLE_QUANTITATIVE"
        layer_note = (
            f"Statut formel (Cartouche #10 — {ql.get('law_name')}) : dérivée partielle calculée "
            f"directement sur loi physique/mathématique (`{ql.get('formula')}`), indépendante du consensus textuel."
        )
    elif (has_pos_chain and has_neg_chain) or pl.get("conflict_detected"):
        epistemic_layer = "CONFLIT_DISCURSIF_OUVERT"
        layer_note = (
            "Coexistence d'affirmations positives et de contestations (`CONTREDIT`) dans les sources. "
            "Un `CONTREDIT` textuel n'est PAS une preuve empirique : les deux pôles restent visibles "
            "sans effacement ni censure thématique."
        )
    elif has_neg_chain and not has_pos_chain:
        epistemic_layer = "CONTESTATION_DISCURSIVE_NON_EMPIRIQUE"
        layer_note = (
            "Les sources indexées portent des contestations déclaratives (`CONTREDIT`). "
            "Rappel LUCIFER : un `CONTREDIT` textuel reflète une position de corpus (qui peut inclure "
            "consensus, cadrage social ou propagande), pas une démonstration empirique définitive."
        )
    elif verdict in ("VERDICT", "HYPOTHESE") and has_pos_chain:
        epistemic_layer = "ATTESTATION_DISCURSIVE_CONVERGENTE"
        layer_note = (
            "Convergence textuelle multi-shards dans le corpus actuel (statut : attestation discursive "
            "attribuée, toujours falsifiable par mesure physique directe ou donnée brute primaire)."
        )
    else:
        epistemic_layer = "CHAMP_DU_POSSIBLE_OUVERT"
        layer_note = (
            "Aucune chaîne attestée ni réfutation formelle : conformément au Nœud D de KAIROS, "
            "l'absence de preuve dans l'index n'exclut pas le réel possible (possible ≠ également probable)."
        )

    # 2. Avertissement de sonde LUCIFER (Théorèmes 1..3)
    probe_questions = []
    if d_signals:
        codes = ", ".join(s["code"].split("_")[0] for s in d_signals)
        probe_questions.append(
            f"Alerte Nœud D ({codes}) : des marqueurs rhétoriques d'exclusion apparaissent dans les sources "
            f"— vérifier les données brutes primaires au lieu de l'étiquette sociale."
        )
    if epistemic_layer in ("CONTESTATION_DISCURSIVE_NON_EMPIRIQUE", "CONFLIT_DISCURSIF_OUVERT"):
        probe_questions.append(
            "Sonde LUCIFER (Th. 3) : séparer (a) les mesures instrumentales / essais reproductibles, "
            "(b) l'indépendance réelle des sources (dédoublonnage SimHash anti-dépêches clonées), et "
            "(c) les intérêts institutionnels ou glissements sémantiques (D1/D4)."
        )
    elif epistemic_layer == "ATTESTATION_DISCURSIVE_CONVERGENTE" and not ql.get("matched"):
        probe_questions.append(
            "Sonde LUCIFER (Th. 1) : l'accord du corpus n'exclut pas un angle mort implicite — "
            "tester sur une grandeur mesurable ou une condition aux limites."
        )

    return {
        "epistemic_layer": epistemic_layer,
        "layer_note": layer_note,
        "has_pos_chain": has_pos_chain,
        "has_neg_chain": has_neg_chain,
        "has_tensions": bool(tensions),
        "node_d_signals": d_signals,
        "probe_questions": probe_questions,
        "censorship_active": False,
    }
