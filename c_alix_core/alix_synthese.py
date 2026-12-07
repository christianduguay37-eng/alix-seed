#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
===============================================================================
  SYNTHÈSE DISCURSIVE DÉTERMINISTE (`alix_synthese.py`) — 0 NEURONE, 0 LLM
===============================================================================
  Traduit la sortie structurée des 10 Cartouches C99 (`alix_core.dll`) en une
  réponse lisible en français ou en anglais, strictement ancrée sur les preuves
  matérielles du graphe, des lois quantitatives, des sièges Laudan et des 5
  Zéros Typés. Zéro hallucination par construction : aucun fait hors preuve.
===============================================================================
"""
from __future__ import annotations

import re
from typing import Dict, List

RE_FR_DETECT = re.compile(
    r"\b(pourquoi|comment|quel|quelle|quels|quelles|est-ce|qu'est|l'|d'|des|les|une|dans|avec|"
    r"reduit|réduit|augmente|baisse|hausse|pouvoir|travailleur|democratie|démocratie|citoyen|"
    r"photosynthese|photosynthèse|matiere|matière|pression|température)\b|[éèêëàâîïôùûç]",
    re.I,
)

VERB_FR = {
    "CAUSE": "entraîne directement",
    "EFFET_DE": "résulte de",
    "IMPLIQUE": "implique",
    "REQUIERT": "requiert",
    "PART_OF": "fait partie de",
    "A_POUR_PART": "comprend",
    "EST_UN": "est un type de",
    "SOUS_TYPE": "englobe",
    "EGAL_A": "correspond à",
    "CONTREDIT": "entre en contradiction avec",
    "OPPOSE_AXE": "s'oppose sur un axe à",
    "EXCLUT": "exclut",
    "SERT_A": "sert à",
    "USAGE_DE": "est mobilisé par",
}

VERB_EN = {
    "CAUSE": "directly causes",
    "EFFET_DE": "results from",
    "IMPLIQUE": "implies",
    "REQUIERT": "requires",
    "PART_OF": "is part of",
    "A_POUR_PART": "includes",
    "EST_UN": "is a type of",
    "SOUS_TYPE": "encompasses",
    "EGAL_A": "corresponds to",
    "CONTREDIT": "contradicts",
    "OPPOSE_AXE": "opposes along an axis",
    "EXCLUT": "excludes",
    "SERT_A": "is used for",
    "USAGE_DE": "is used by",
}


def detect_lang(question: str) -> str:
    return "fr" if RE_FR_DETECT.search(question) else "en"


def _verbalize_chain(c: dict, lang: str) -> str:
    vmap = VERB_FR if lang == "fr" else VERB_EN
    v1 = vmap.get(c["rel1"], c["rel1"].lower())
    if c["hops"] == 1:
        return f"« {c['src']} » {v1} « {c['dst']} » ({c['composed']}, {c['score']:.2f})"
    v2 = vmap.get(c["rel2"], c["rel2"].lower())
    via = "via" if lang == "fr" else "through"
    if c["hops"] == 3:
        tag3 = "3 sauts" if lang == "fr" else "3-hop"
        return f"« {c['src']} » {v1} « {c['mid']} » {via} {v2} « {c['dst']} » ({tag3}, {c['composed']}, {c['score']:.2f})"
    return f"« {c['src']} » {v1} « {c['mid']} » {via} {v2} « {c['dst']} » ({c['composed']}, {c['score']:.2f})"


def synth_answer(question: str, r: Dict) -> str:
    """Produit une réponse discursive 100 % déterministe ancrée sur les 10 Cartouches C99."""
    lang = detect_lang(question)
    lines: List[str] = []

    ql = r.get("quant_law") or {}
    pl = r.get("plural") or {}
    chains = r.get("chains") or []
    tensions = r.get("tensions") or []
    verdict = r.get("verdict", "ABSTENTION")
    conf = r.get("confidence", 0.0)
    ms = r.get("elapsed_ms", 0.0)
    zkind = r.get("zero_kind", "NONE")

    # 1. Alerte prioritaire : Fausse prémisse quantitative détectée par Cartouche #10 !
    if ql.get("matched") and ql.get("consistency") == "REFUTE_SIGN":
        if lang == "fr":
            lines.append(
                f"⚠️ PRÉMISSE RÉFUTÉE PAR LA LOI QUANTITATIVE ({ql['law_name']}) : "
                f"selon `{ql['formula']}` ({ql['ceteris_paribus']}), le signe prouvé est "
                f"`{ql['proof']}`. La variation attendue de `{ql['effect_var']}` va en sens "
                f"inverse de ce que suppose la question."
            )
        else:
            lines.append(
                f"⚠️ PREMISE REFUTED BY QUANTITATIVE LAW ({ql['law_name']}): "
                f"from `{ql['formula']}` ({ql['ceteris_paribus']}), the proven derivative sign is "
                f"`{ql['proof']}`. The actual direction of `{ql['effect_var']}` is opposite to the question's premise."
            )

    # 2. Cas Abstention pure (sans loi quantitative et sans arène pluraliste)
    if verdict == "ABSTENTION" and not ql.get("matched") and not pl.get("is_pluralist"):
        if lang == "fr":
            reason_map = {
                "ABST_NEANT": "les référents de la question sont absents du graphe souverain (arrêt net, zéro invention).",
                "ABST_COUVERTURE": "les concepts existent mais aucune chaîne de preuve valide ne les relie encore (candidat à la boucle `alix_boucle_zeros.py`).",
                "ABST_TYPAGE": "des arêtes existent mais leur composition algébrique est bloquée par la table `ALIX_COMP[1024]`.",
                "ABST_TEMOIN": "un maillon de corroboration indépendant manque pour conclure.",
            }
            why = reason_map.get(zkind, "preuve insuffisante.")
            lines.append(f"⛔ ABSTENTION ({zkind}, {ms:.2f} ms) : je ne dispose pas d'une preuve solide — {why}")
        else:
            reason_map = {
                "ABST_NEANT": "the referents are absent from the graph (hard stop, zero fabrication).",
                "ABST_COUVERTURE": "the nodes exist but verified connecting proof edges are missing (candidate for `alix_boucle_zeros.py`).",
                "ABST_TYPAGE": "edges exist but their algebraic composition is forbidden by `ALIX_COMP[1024]`.",
                "ABST_TEMOIN": "an independent corroborating witness is missing.",
            }
            why = reason_map.get(zkind, "insufficient proof.")
            lines.append(f"⛔ ABSTENTION ({zkind}, {ms:.2f} ms): no grounded proof available — {why}")
        luc = r.get("lucifer")
        if luc:
            lines.append(f"  • 🕯️ LUCIFER × Nœud D [{luc.get('epistemic_layer', '')}] : {luc.get('layer_note', '')}")
        return "\n".join(lines)

    # 3. En-tête factuel (VERDICT / HYPOTHESE / ou abstention déductive complétée par Cartouche #9/#10)
    if verdict in ("VERDICT", "HYPOTHESE"):
        if lang == "fr":
            lvl = "Verdict consolidé inter-shards" if (verdict == "VERDICT" and r.get("cross_shard_ok")) else ("Verdict" if verdict == "VERDICT" else "Hypothèse de travail")
            lines.append(f"✅ {lvl} (confiance Noisy-OR {conf:.3f}, {r.get('disjoint_paths', 0)} chemin(s) indépendant(s), {ms:.2f} ms) :")
        else:
            lvl = "Cross-shard verified verdict" if (verdict == "VERDICT" and r.get("cross_shard_ok")) else ("Verdict" if verdict == "VERDICT" else "Working hypothesis")
            lines.append(f"✅ {lvl} (Noisy-OR confidence {conf:.3f}, {r.get('disjoint_paths', 0)} independent path(s), {ms:.2f} ms):")
    elif pl.get("is_pluralist"):
        if lang == "fr":
            lines.append(f"⚖️ Question pluraliste (chaîne déductive pure en {zkind}, {ms:.2f} ms — arbitrage par Cartouche #9 Laudan) :")
        else:
            lines.append(f"⚖️ Pluralist question (pure deductive chain in {zkind}, {ms:.2f} ms — governed by Cartridge #9 Laudan):")

    # 4. Preuve quantitative (si confirmée ou neutre)
    if ql.get("matched") and ql.get("consistency") != "REFUTE_SIGN":
        if lang == "fr":
            lines.append(
                f"  • Loi quantitative prouvée ({ql['law_name']}) : `{ql['proof']}` "
                f"(à {ql['ceteris_paribus']})."
            )
        else:
            lines.append(
                f"  • Quantitative law proven ({ql['law_name']}): `{ql['proof']}` "
                f"(holding {ql['ceteris_paribus']})."
            )

    # 5. Verbalisation des meilleures chaînes algébriques C99 (dédupliquées)
    seen_ch = set()
    ch_phrases = []
    for c in chains:
        key = (c["src"], c["dst"], c["composed"])
        if key in seen_ch:
            continue
        seen_ch.add(key)
        ch_phrases.append(_verbalize_chain(c, lang))
        if len(ch_phrases) >= 4:
            break
    if ch_phrases:
        prefix = "  • Preuves du graphe : " if lang == "fr" else "  • Graph proof chains: "
        lines.append(prefix + " ; ".join(ch_phrases) + ".")

    # 6. Tensions / axes sémantiques (`alix_semlex64.bin`)
    if tensions:
        ax_str = ", ".join(f"« {t['a']} » ↔ « {t['b']} »" for t in tensions[:3])
        if lang == "fr":
            lines.append(f"  • Axe d'opposition identifié : {ax_str}.")
        else:
            lines.append(f"  • Semantic opposition axis: {ax_str}.")

    # 7. Couche Pluraliste Laudan + Bourdieu 2-hop (Cartouche #9)
    if pl.get("is_pluralist"):
        pos_active = [e["frame"] for e in pl["entries"] if e["seat"] in ("SEAT_ACTIVE", "SEAT_PROBATION") and e["stance"] > 0]
        neg_active = [e["frame"] for e in pl["entries"] if e["seat"] in ("SEAT_ACTIVE", "SEAT_PROBATION") and e["stance"] < 0]
        outside = [f"{e['frame']} [{e['seat']}]" for e in pl["entries"] if e["seat"] not in ("SEAT_ACTIVE", "SEAT_PROBATION")]

        if pl.get("conflict_detected"):
            if lang == "fr":
                lines.append(
                    f"  • Arbitrage pluraliste ({pl['arena']}) : CONFLIT DE CADRES ACTIFS — "
                    f"pôle +1 ({', '.join(pos_active)}) vs pôle -1 ({', '.join(neg_active)})."
                )
            else:
                lines.append(
                    f"  • Pluralist arbitration ({pl['arena']}): ACTIVE FRAME CONFLICT — "
                    f"pole +1 ({', '.join(pos_active)}) vs pole -1 ({', '.join(neg_active)})."
                )
        if outside:
            if lang == "fr":
                lines.append(f"  • Cadres visibles hors verdict autorisé (ni censure, ni relativisme plat) : {', '.join(outside)}.")
            else:
                lines.append(f"  • Visible frames outside authoritative verdict (no censorship, no flat relativism): {', '.join(outside)}.")

        b2 = pl.get("bourdieu_2hop")
        if b2 and b2.get("hits"):
            top_rel = b2["hits"][0]["rel"]
            peers = list(dict.fromkeys(h["peer"] for h in b2["hits"][:3]))
            if lang == "fr":
                lines.append(
                    f"  • Positionnement relationnel (Bourdieu I4, {b2['indep_relnodes']} champs indépendants, Noisy-OR {b2['noisy_or']:.3f}) : "
                    f"champ `{top_rel}` relié à {', '.join(peers)}."
                )
            else:
                lines.append(
                    f"  • Relational field positioning (Bourdieu I4, {b2['indep_relnodes']} independent fields, Noisy-OR {b2['noisy_or']:.3f}): "
                    f"field `{top_rel}` linked to {', '.join(peers)}."
                )
    elif pl.get("arena") == "MONISTE" and verdict != "ABSTENTION":
        if lang == "fr":
            lines.append("  • Régime épistémique : domaine moniste (convergence du corpus actuel, sans conflit de cadres indexé).")
        else:
            lines.append("  • Epistemic regime: monistic domain (current corpus convergence, no indexed frame conflict).")

    # 8. Couche LUCIFER × Nœud D (V11.3 : distinction Preuve Formelle vs Assertion Discursive + signaux D1..D9)
    luc = r.get("lucifer")
    if luc:
        layer = luc.get("epistemic_layer", "")
        note = luc.get("layer_note", "")
        if lang == "fr":
            lines.append(f"  • 🕯️ LUCIFER × Nœud D [{layer}] : {note}")
        else:
            lines.append(f"  • 🕯️ LUCIFER × Node D [{layer}]: {note}")
        for sig in (luc.get("node_d_signals") or [])[:3]:
            lines.append(f"    ⚠ Signal {sig['code']} : {sig['label']} (marqueurs={sig['markers']})")
        for pq in (luc.get("probe_questions") or [])[:2]:
            lines.append(f"    ↳ {pq}")

    return "\n".join(lines)
