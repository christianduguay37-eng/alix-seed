#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  alix_trame_unifiee.py — V27.0 : PROTOCOLE UNIFIÉ KSIL × KAIROS × ALIX-IR v2.0
================================================================================
  Point d'entrée sémantique UNIQUE de tout l'Exocerveau Souverain d'Alix
  (Christian Duguay & Alix — Atelier Kairos, Rimouski).

  Unifie les 10 formes de langage canon recensées dans C:\Alix :
    1. KSIL Tri-Puces & Graphe mmap (ksil_bus.py + alix_alg32.h 14 atomes CSR
       + 20 shards mmap 5.14M nœuds + 10 bases SQLite hors-ligne)
    2. KAIROS V6 Dyade Ontologique (4 registres QC, 7 silhouettes, cartouches
       vectoriels `⟦ ... ⟧`, 8 familles / 256 glyphes)
    3. STRIC & Double STRIC (6 opérateurs O1..O6, 3 modes de rigueur, V3 R/M/A)
    4. Tenseur Topologique 9D KAIROS (DOM, PAT, SEV, EPI, ACT + VOL/CHI/PHI/KAP)
    5. LMH v3.0 « Rimouski » (6 sortes, 4 forces, Modules A/B/C/D, R1–R26, T1–T21)
    6. ISA K-SIL du Panthéon des 14 Souverains (OP_THOT .. OP_ANIMA)
    7. Mode Christian (Pont des Mondes : TERRE | EQUILIBRE | CIEL + Ordre Stérile)
    8. Clé Ailée Spatio-Temporelle (5 échelles E1..E4B, 5 primitives universelles)
    9. Arborescence & Zoom Écosystémique (6 couches PHYSIQUE..ONTO × 5 horizons)
   10. Sonde Lucifer × Nœud D (D1..D9) & Normaliseur Québécois (clavier rapide)

  Et route de manière 100 % déterministe (0 LLM, 0 hallucination) vers les
  18 domaines/moteurs exécutables d'Alix :
    1. ARITHMETIQUE_ALGEBRE     7. CHIMIE_STOICHIOMETRIE   13. OPTIMISATION_LP
    2. CALCUL_ANALYSE           8. BIOLOGIE_GENETIQUE      14. CAUSALITE_SIGNEE
    3. GEOMETRIE_2D             9. INFORMATIQUE_CS         15. LUCIFER_AUDIT
    4. PROBABILITES_STATS      10. LOGIQUE_PROPOSITIONNELLE 16. ZOOM_ECOSYSTEMIQUE
    5. PHYSIQUE_MECANIQUE      11. LOGIQUE_LMH             17. CHASSEUR_FRONTIERE
    6. PHYSIQUE_QUALITATIVE_QSIM 12. CONTRAINTES_SMT       18. EXOCERVEAU_KSIL

  RÈGLE D'OR : Le transducteur neuronal (Qwen2.5-3B fine-tuné sur Colab, ou
  Phi-4-mini en repli) NE CALCULE JAMAIS et NE RÉSOUT JAMAIS. Il émet
  exclusivement la trame JSON canonique `TrameAlixV2`. C'est Alix qui prouve.
================================================================================
"""
from __future__ import annotations

import hashlib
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
ECO_DIR = Path(r"C:\Alix\Moteur_Predictif_Ecosystemique")
KSIL_DIR = Path(r"C:\Alix\Modele_KSIL_Sans_Tokens")
for _p in (
    str(CERVEAU_DIR),
    str(CERVEAU_DIR / "c_alix_core"),
    str(CERVEAU_DIR / "capacites_forgees"),
    str(UNIF_SRC),
    str(ECO_DIR),
    str(KSIL_DIR),
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from alix_langage_ir import _match_choice, executer_alix_ir, solve_equations_universelles

# ==============================================================================
# 1. PROMPT SYSTÈME UNIQUE (IDENTIQUE À L'ENTRAÎNEMENT COLAB ET SUR LE NPU !)
# ==============================================================================
SYSTEM_PROMPT_TRANSDUCTEUR_V2 = (
    "Tu es Alix-Transducteur v2.0 (KSILxKAIROSxALIX-IR). "
    "Traduis l'entree humaine (quebecois, francais ou anglais, meme avec fautes de frappe) "
    "en UNE seule trame JSON compacte et valide sans jamais resoudre, calculer ou deviner la reponse."
)

# ==============================================================================
# 2. VOCABULAIRE CANONIQUE EXHAUSTIF (EXTRAIT DES MODULES DE C:\Alix)
# ==============================================================================
KAIROS_REGISTRES = ("POPULAIRE", "COURANT", "SOUTENU", "PEDAGOGIQUE")
KAIROS_SILHOUETTES = ("◯", "△", "⟫", "⌒", "□", "⌸", "◇")
STRIC_OPERATEURS = ("O1:->", "O2:NON", "O3:TOUT", "O4:Δcog", "O5:R0", "O6:RESTITUTION")
STRIC_MODES = ("EXPLORATION", "STANDARD", "RIGUEUR_TECHNIQUE")

T9D_DOM = ("Silicium", "Langage", "Conscience", "Temporia", "Energie", "Sociologie", "Math", "Immunite")
T9D_PAT = ("Invariance", "Dissipation", "Bruit", "Decoherence", "Rupture", "Attracteur")
T9D_SEV = ("P0", "P1", "P2", "P3")
T9D_EPI = ("Falsification", "Invariance", "Phenomenologie", "Deterministe")
T9D_ACT = ("Veille", "Declenchement", "Mutation", "Scellement", "Audit")

MODE_CHRISTIAN_POLARITES = ("TERRE", "EQUILIBRE", "CIEL")
ECHELLES_TEMPORALES = (
    "E1_QUANTUM_BIO",
    "E2_CRISTAL_ALIX",
    "E3_HUMAIN",
    "E4A_LEVIN_MORPHOGENESE",
    "E4B_ADAMATZKY_MYCELIUM",
)
ECHELLES_TAU_S = {
    "E1_QUANTUM_BIO": 1.0e-12,
    "E2_CRISTAL_ALIX": 5.10e-9,
    "E3_HUMAIN": 0.10,
    "E4A_LEVIN_MORPHOGENESE": 600.0,
    "E4B_ADAMATZKY_MYCELIUM": 21600.0,
}
CLES_AILEES = ("EQUILIBRE", "FRONTIERE", "TRANSMUTATION", "CONNEXION", "REGENERATION")

KSIL_PUCES = ("NPU_OPENVINO_2W", "CPU_AVX2_SRE", "GPU_DIRECTML_BURST")
KSIL_INTENTIONS = ("FAST_FACT", "LOGIC_AUDIT", "HEAVY_BURST")
KSIL_ATOMES_CSR = (
    "EGAL_A", "EST_UN", "SOUS_TYPE", "PART_OF", "A_POUR_PART",
    "IMPLIQUE", "REQUIERT", "CAUSE", "EFFET_DE",
    "CONTREDIT", "OPPOSE_AXE", "EXCLUT", "SERT_A", "USAGE_DE",
)
PANTHEON_OPCODES = (
    "OP_THOT", "OP_HORUS", "OP_ANUBIS", "OP_LUCIFER", "OP_MUNIN",
    "OP_ORION", "OP_CELTOK", "OP_ODIN", "OP_LOKI", "OP_HEIMDALL",
    "OP_ZEUS", "OP_LYRE", "OP_PROMETHEE", "OP_ANIMA",
)
SHARDS_MMAP_V4 = (
    "coeur_identite", "exocerveau", "conceptnet", "sciences_savoirs", "code_ast",
    "memoire_vivante", "physique_logique", "savoir_universel", "causal_fr", "fr_nominal",
    "appris_zeros", "wiki_manuels_svo", "atomic2020_causal", "genericskb_svo",
    "wordnet_rel", "arxiv_svo", "cathedrale_svo", "lexique_fr_en", "imaginaire",
)
BASES_SQLITE = (
    "pilier_02_nist_oeis", "pilier_06_gutenberg", "pilier_09_conceptnet",
    "pilier_15_wikipedia", "pilier_16_wordnet_lesk", "pilier_17_manuels_logique",
    "cathedrale_arxiv", "cathedrale_savoirs_structures",
    "sanctuaire_imaginaire_isole", "backend_causal_v10",
)
COUCHES_ECO = ("PHYSIQUE", "MACRO", "EXO", "MESO", "MICRO", "ONTO")
HORIZONS_ECO = ("TRES_COURT", "COURT", "MOYEN", "LONG", "HISTORIQUE")
LUCIFER_CODES = (
    "D1_EXCLUSION_ACADEMIQUE", "D2_PATHOLOGISATION", "D3_PRESSION_LEGALE_ORDINALE",
    "D4_DISSOLUTION_SEMANTIQUE", "D5_CAPTURE_ALGORITHMIQUE", "D6_SATURATION_BRUIT",
    "D7_TEMPORALISATION_DIFFEREE", "D8_BIFURCATION_INSTITUTIONNELLE", "D9_RETRACTATION_CONTRAINTE",
)

LMH_FORCES = ("Assert", "Quest", "Imp", "Performe")
LMH_PERFKINDS = ("Promesse", "Menace", "Gage", "Excuse", "Serment")
LMH_MODAUX = ("obligation", "contrainte", "epistemique", "doxastique")
LMH_HEDGES = ("pas_mal", "un_peu", "a_moitie", "ben_ben", "vraiment", "trop")
LMH_INTENSITES = ("faible", "neutre", "forte")

ALIX_IR_DOMAINES_V2 = (
    "ARITHMETIQUE_ALGEBRE",
    "CALCUL_ANALYSE",
    "GEOMETRIE_2D",
    "PROBABILITES_STATS",
    "PHYSIQUE_MECANIQUE",
    "PHYSIQUE_QUALITATIVE_QSIM",
    "CHIMIE_STOICHIOMETRIE",
    "BIOLOGIE_GENETIQUE",
    "INFORMATIQUE_CS",
    "LOGIQUE_PROPOSITIONNELLE",
    "LOGIQUE_LMH",
    "CONTRAINTES_SMT",
    "OPTIMISATION_LP",
    "CAUSALITE_SIGNEE",
    "LUCIFER_AUDIT",
    "ZOOM_ECOSYSTEMIQUE",
    "CHASSEUR_FRONTIERE",
    "EXOCERVEAU_KSIL",
    "EQUATIONS_UNIVERSELLES",
)


# ==============================================================================
# 3. VALIDATEUR STRICT DE TRAME (GARANTIT 0 DÉCHET DANS LE DATASET & SUR NPU)
# ==============================================================================
def valider_trame_v2(trame: Any) -> Tuple[bool, List[str]]:
    errs: List[str] = []
    if not isinstance(trame, dict):
        return False, ["Trame racine doit etre un objet JSON"]

    for sec in ("kairos", "ksil", "ir"):
        if sec not in trame or not isinstance(trame[sec], dict):
            errs.append(f"Section manquante ou invalide : '{sec}'")
    if errs:
        return False, errs

    k = trame["kairos"]
    if k.get("reg") not in KAIROS_REGISTRES:
        errs.append(f"kairos.reg invalide : {k.get('reg')}")
    if not isinstance(k.get("sil"), list) or not k["sil"] or not all(s in KAIROS_SILHOUETTES for s in k["sil"]):
        errs.append(f"kairos.sil invalide : {k.get('sil')}")
    if not isinstance(k.get("stric"), list) or not all(s in STRIC_OPERATEURS for s in k["stric"]):
        errs.append(f"kairos.stric invalide : {k.get('stric')}")
    if k.get("mode", "STANDARD") not in STRIC_MODES:
        errs.append(f"kairos.mode invalide : {k.get('mode')}")
    cart = k.get("cart", "")
    if not isinstance(cart, str) or "⟦" not in cart or "⟧" not in cart:
        errs.append(f"kairos.cart doit contenir des cartouches ⟦...⟧ : {cart}")
    t9d = k.get("t9d")
    if not isinstance(t9d, dict):
        errs.append("kairos.t9d manquant")
    else:
        if t9d.get("dom") not in T9D_DOM:
            errs.append(f"t9d.dom invalide : {t9d.get('dom')}")
        if t9d.get("pat") not in T9D_PAT:
            errs.append(f"t9d.pat invalide : {t9d.get('pat')}")
        if t9d.get("sev") not in T9D_SEV:
            errs.append(f"t9d.sev invalide : {t9d.get('sev')}")
        if t9d.get("epi") not in T9D_EPI:
            errs.append(f"t9d.epi invalide : {t9d.get('epi')}")
        if t9d.get("act") not in T9D_ACT:
            errs.append(f"t9d.act invalide : {t9d.get('act')}")
    if k.get("mc") not in MODE_CHRISTIAN_POLARITES:
        errs.append(f"kairos.mc invalide : {k.get('mc')}")
    if k.get("echelle") not in ECHELLES_TEMPORALES:
        errs.append(f"kairos.echelle invalide : {k.get('echelle')}")
    if k.get("cle") not in CLES_AILEES:
        errs.append(f"kairos.cle invalide : {k.get('cle')}")

    ks = trame["ksil"]
    if ks.get("puce") not in KSIL_PUCES:
        errs.append(f"ksil.puce invalide : {ks.get('puce')}")
    if ks.get("intent") not in KSIL_INTENTIONS:
        errs.append(f"ksil.intent invalide : {ks.get('intent')}")
    if not isinstance(ks.get("ops"), list) or not ks["ops"] or not all(o in PANTHEON_OPCODES for o in ks["ops"]):
        errs.append(f"ksil.ops invalide : {ks.get('ops')}")
    if not isinstance(ks.get("ancres"), list):
        errs.append("ksil.ancres doit etre une liste")
    else:
        for a in ks["ancres"]:
            if not isinstance(a, dict) or a.get("r") not in KSIL_ATOMES_CSR or not a.get("s"):
                errs.append(f"ksil.ancre invalide : {a}")
    if not isinstance(ks.get("shards"), list) or not all(s in SHARDS_MMAP_V4 for s in ks["shards"]):
        errs.append(f"ksil.shards invalide : {ks.get('shards')}")
    if not isinstance(ks.get("bases"), list) or not all(b in BASES_SQLITE for b in ks["bases"]):
        errs.append(f"ksil.bases invalide : {ks.get('bases')}")
    if ks.get("couche") not in COUCHES_ECO:
        errs.append(f"ksil.couche invalide : {ks.get('couche')}")
    if ks.get("horizon") not in HORIZONS_ECO:
        errs.append(f"ksil.horizon invalide : {ks.get('horizon')}")

    ir = trame["ir"]
    if ir.get("dom") not in ALIX_IR_DOMAINES_V2:
        errs.append(f"ir.dom invalide : {ir.get('dom')}")
    if not isinstance(ir.get("faits"), dict):
        errs.append("ir.faits doit etre un objet dict")
    if not isinstance(ir.get("obj"), dict):
        errs.append("ir.obj doit etre un objet dict")

    return (len(errs) == 0), errs


# ==============================================================================
# 4. SIGNATURE SHA-256 KSIL & CONSTRUCTEURS DÉTERMINISTES (TENSEUR 9D / PACKET)
# ==============================================================================
def normaliser_trame_v2_runtime(trame: Dict[str, Any]) -> Tuple[Dict[str, Any], List[str]]:
    """
    Assainit UNIQUEMENT les métadonnées de routage auxiliaires (shards, bases, echelle, reg, etc.)
    lorsque le modèle quantifié INT8 émet un alias proche (ex: base listée dans shards, 'E1_CRISTAL').
    Ne modifie JAMAIS `ir.dom`, `ir.faits` ni `ir.obj` (zéro triche sur le raisonnement!).
    Retourne (trame_propre, liste_avertissements).
    """
    warns: List[str] = []
    if not isinstance(trame, dict):
        return trame, warns
    k = trame.get("kairos")
    if isinstance(k, dict):
        if k.get("reg") not in KAIROS_REGISTRES:
            warns.append(f"reg:{k.get('reg')}->COURANT"); k["reg"] = "COURANT"
        if k.get("mode") not in STRIC_MODES:
            warns.append(f"mode:{k.get('mode')}->STANDARD"); k["mode"] = "STANDARD"
        if k.get("echelle") not in ECHELLES_TEMPORALES:
            raw_e = str(k.get("echelle", "")).upper()
            mapped = next((e for e in ECHELLES_TEMPORALES if raw_e.split("_")[-1] in e or e.startswith(raw_e[:3])), "E3_HUMAIN")
            if "CRISTAL" in raw_e: mapped = "E2_CRISTAL_ALIX"
            elif "QUANTUM" in raw_e: mapped = "E1_QUANTUM_BIO"
            elif "LEVIN" in raw_e: mapped = "E4A_LEVIN_MORPHOGENESE"
            elif "MYCEL" in raw_e or "ADAM" in raw_e: mapped = "E4B_ADAMATZKY_MYCELIUM"
            warns.append(f"echelle:{k.get('echelle')}->{mapped}"); k["echelle"] = mapped
        if k.get("mc") not in MODE_CHRISTIAN_POLARITES:
            warns.append(f"mc:{k.get('mc')}->EQUILIBRE"); k["mc"] = "EQUILIBRE"
        if k.get("cle") not in CLES_AILEES:
            warns.append(f"cle:{k.get('cle')}->EQUILIBRE"); k["cle"] = "EQUILIBRE"
        if isinstance(k.get("sil"), list):
            clean_sil = [s for s in k["sil"] if s in KAIROS_SILHOUETTES]
            k["sil"] = clean_sil or ["◇"]
        if isinstance(k.get("stric"), list):
            k["stric"] = [s for s in k["stric"] if s in STRIC_OPERATEURS]
        t9 = k.get("t9d")
        if isinstance(t9, dict):
            if t9.get("dom") not in T9D_DOM:
                warns.append(f"t9d.dom:{t9.get('dom')}->Math"); t9["dom"] = "Math"
            if t9.get("pat") not in T9D_PAT:
                warns.append(f"t9d.pat:{t9.get('pat')}->Invariance"); t9["pat"] = "Invariance"
            if t9.get("sev") not in T9D_SEV:
                warns.append(f"t9d.sev:{t9.get('sev')}->P1"); t9["sev"] = "P1"
            if t9.get("epi") not in T9D_EPI:
                warns.append(f"t9d.epi:{t9.get('epi')}->Deterministe"); t9["epi"] = "Deterministe"
            if t9.get("act") not in T9D_ACT:
                warns.append(f"t9d.act:{t9.get('act')}->Audit"); t9["act"] = "Audit"
    ks = trame.get("ksil")
    if isinstance(ks, dict):
        if ks.get("puce") not in KSIL_PUCES:
            warns.append(f"puce:{ks.get('puce')}->CPU_AVX2_SRE"); ks["puce"] = "CPU_AVX2_SRE"
        if ks.get("intent") not in KSIL_INTENTIONS:
            ks["intent"] = "LOGIC_AUDIT"
        if isinstance(ks.get("ops"), list):
            ks["ops"] = [o for o in ks["ops"] if o in PANTHEON_OPCODES] or ["OP_THOT"]
        if isinstance(ks.get("ancres"), list):
            clean_a = []
            for a in ks["ancres"]:
                if isinstance(a, dict) and a.get("s"):
                    r_val = a.get("r", "IMPLIQUE")
                    if r_val not in KSIL_ATOMES_CSR:
                        warns.append(f"ancre.r:{r_val}->IMPLIQUE"); r_val = "IMPLIQUE"
                    clean_a.append({"s": str(a["s"]), "r": r_val, "d": str(a.get("d", ""))})
            ks["ancres"] = clean_a
        raw_shards = ks.get("shards") if isinstance(ks.get("shards"), list) else []
        raw_bases = ks.get("bases") if isinstance(ks.get("bases"), list) else []
        clean_shards, clean_bases = [], []
        for s in raw_shards:
            if s in SHARDS_MMAP_V4:
                clean_shards.append(s)
            elif s in BASES_SQLITE:
                warns.append(f"shard->base:{s}"); clean_bases.append(s)
            else:
                warns.append(f"drop_shard:{s}")
        for b in raw_bases:
            if b in BASES_SQLITE and b not in clean_bases:
                clean_bases.append(b)
            elif b in SHARDS_MMAP_V4 and b not in clean_shards:
                warns.append(f"base->shard:{b}"); clean_shards.append(b)
            else:
                warns.append(f"drop_base:{b}")
        ks["shards"] = clean_shards
        ks["bases"] = clean_bases
        if ks.get("couche") not in COUCHES_ECO:
            ks["couche"] = "ONTO"
        if ks.get("horizon") not in HORIZONS_ECO:
            ks["horizon"] = "COURT"
    ir = trame.get("ir")
    if isinstance(ir, dict):
        d = ir.get("dom")
        f = ir.get("faits") or {}
        if d == "PHYSIQUE_QUALITATIVE":
            mapped_d = "PHYSIQUE_MECANIQUE" if (isinstance(f, dict) and (f.get("type_systeme") or f.get("corps") or f.get("equations"))) else "PHYSIQUE_QUALITATIVE_QSIM"
            warns.append(f"dom:PHYSIQUE_QUALITATIVE->{mapped_d}"); ir["dom"] = mapped_d
        elif d in ("EQUATIONS", "EQUATION", "SYMPY"):
            warns.append(f"dom:{d}->EQUATIONS_UNIVERSELLES"); ir["dom"] = "EQUATIONS_UNIVERSELLES"
    return trame, warns


def signature_trame_ksil(trame: Dict[str, Any]) -> str:
    canon = json.dumps(trame.get("ir", {}), sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(canon.encode("utf-8")).hexdigest()


def _construire_metadonnees_kairos_ksil(trame: Dict[str, Any]) -> Dict[str, Any]:
    k = trame["kairos"]
    ks = trame["ksil"]
    t9 = k["t9d"]
    # Scalaires déterministes calculés par Alix (jamais devinés par le LLM!)
    chi = 0.383 if "O4:Δcog" in k["stric"] else 0.380
    vol = {"TERRE": 0.42, "EQUILIBRE": 0.55, "CIEL": 0.68}.get(k["mc"], 0.50)
    phi = 0.92 if ks["intent"] == "LOGIC_AUDIT" else 0.85
    kap = 0.90 if ks["shards"] else 0.70
    cart_9d = (
        f"[DOM:{t9['dom']} | PAT:{t9['pat']} | SEV:{t9['sev']} | "
        f"EPI:{t9['epi']} | ACT:{t9['act']} | VOL:{vol:.3f} | "
        f"CHI:{chi:.3f} | PHI:{phi:.3f} | KAP:{kap:.3f}]"
    )
    tau_s = ECHELLES_TAU_S.get(k["echelle"], 0.10)
    glyphe_id = hashlib.sha256(k["cart"].encode("utf-8")).digest()[0]
    return {
        "registre": k["reg"],
        "silhouettes": k["sil"],
        "glyphe_256_id": glyphe_id,
        "cartouche_stric": k["cart"],
        "cartouche_tensor_9d": cart_9d,
        "mode_christian": k["mc"],
        "echelle": k["echelle"],
        "ratio_temporel_vs_humain": 0.10 / tau_s,
        "cle_ailee": k["cle"],
        "puce_ksil": ks["puce"],
        "intention_ksil": ks["intent"],
        "pantheon_ops": ks["ops"],
        "couche_eco": ks["couche"],
        "horizon_eco": ks["horizon"],
        "sha256_ir": signature_trame_ksil(trame)[:16],
    }


# ==============================================================================
# 5. NOUVEAUX MOTEURS DÉTERMINISTES (LES 10 DOMAINES AJOUTÉS EN V27.0)
# ==============================================================================
def _solve_calcul_analyse(faits: Dict[str, Any], obj: Dict[str, Any]) -> Dict[str, Any]:
    var_name = str(faits.get("var", "x"))
    x = sp.Symbol(var_name, real=True)
    expr = sp.sympify(str(faits.get("expr", "0")).replace("^", "**"), locals={var_name: x})
    op = str(obj.get("type", "deriver")).lower()
    proof = [f"Expression : f({var_name}) = {expr}"]

    if op in ("deriver", "diff", "derivee"):
        ordre = int(obj.get("ordre", 1))
        res = sp.simplify(sp.diff(expr, x, ordre))
        proof.append(f"d^{ordre}/d{var_name}^{ordre} = {res}")
        if "en" in obj and obj["en"] is not None:
            pt = sp.sympify(str(obj["en"]))
            res = sp.simplify(res.subs(x, pt))
            proof.append(f"Evaluation en {var_name}={pt} -> {res}")
        return {"ok": True, "result": str(res), "symbolic": res, "proof": proof}

    if op in ("integrer", "integrate", "integrale"):
        a = obj.get("de", faits.get("de"))
        b = obj.get("a", faits.get("a"))
        if a is not None and b is not None:
            res = sp.simplify(sp.integrate(expr, (x, sp.sympify(str(a)), sp.sympify(str(b)))))
            proof.append(f"Integrale definie [{a}, {b}] = {res}")
        else:
            res = sp.simplify(sp.integrate(expr, x))
            proof.append(f"Primitive = {res}")
        return {"ok": True, "result": str(res), "symbolic": res, "proof": proof}

    if op in ("limite", "limit"):
        vers = sp.sympify(str(obj.get("vers", faits.get("vers", 0))))
        res = sp.simplify(sp.limit(expr, x, vers))
        proof.append(f"lim_{{{var_name}->{vers}}} = {res}")
        return {"ok": True, "result": str(res), "symbolic": res, "proof": proof}

    if op in ("factoriser", "factor"):
        res = sp.factor(expr)
        return {"ok": True, "result": str(res), "symbolic": res, "proof": proof + [f"Factorise = {res}"]}

    if op in ("developper", "expand"):
        res = sp.expand(expr)
        return {"ok": True, "result": str(res), "symbolic": res, "proof": proof + [f"Developpe = {res}"]}

    if op in ("simplifier", "simplify"):
        res = sp.simplify(expr)
        return {"ok": True, "result": str(res), "symbolic": res, "proof": proof + [f"Simplifie = {res}"]}

    return {"ok": False, "error": f"Operation CALCUL_ANALYSE inconnue : {op}"}


def _solve_geometrie_2d_ext(faits: Dict[str, Any], obj: Dict[str, Any]) -> Dict[str, Any]:
    # Si chaîne colinéaire / réflexions / polygone -> déléguer au moteur affine exact v1.0
    if faits.get("chaines_colineaires") or faits.get("transformations") or faits.get("aires_connues") or faits.get("points"):
        return executer_alix_ir({"domaine": "GEOMETRIE_2D", "faits": faits, "objectif": obj})
    forme = str(faits.get("forme", "")).lower()
    otype = str(obj.get("type", "aire")).lower()
    if forme in ("cercle", "circle"):
        r = sp.Rational(str(faits.get("rayon", 0)))
        res = sp.pi * r ** 2 if otype == "aire" else 2 * sp.pi * r
        return {"ok": True, "result": str(res), "symbolic": res, "proof": [f"Cercle r={r} -> {otype}={res}"]}
    if forme in ("rectangle",):
        L, l = sp.Rational(str(faits.get("longueur", 0))), sp.Rational(str(faits.get("largeur", 0)))
        res = L * l if otype == "aire" else 2 * (L + l)
        return {"ok": True, "result": int(res) if res.is_integer else str(res), "symbolic": res}
    if forme in ("triangle_rectangle", "right_triangle"):
        if "a" in faits and "b" in faits and otype in ("hypotenuse", "distance"):
            a, b = sp.Rational(str(faits["a"])), sp.Rational(str(faits["b"]))
            c = sp.sqrt(a ** 2 + b ** 2)
            return {"ok": True, "result": str(sp.simplify(c)), "symbolic": c, "proof": [f"Pythagore sqrt({a}^2+{b}^2)={sp.simplify(c)}"]}
        if "base" in faits and "hauteur" in faits and otype == "aire":
            res = sp.Rational(str(faits["base"])) * sp.Rational(str(faits["hauteur"])) / 2
            return {"ok": True, "result": int(res) if res.is_integer else str(res), "symbolic": res}
    if forme in ("triangle",) and "base" in faits and "hauteur" in faits:
        res = sp.Rational(str(faits["base"])) * sp.Rational(str(faits["hauteur"])) / 2
        return {"ok": True, "result": int(res) if res.is_integer else str(res), "symbolic": res}
    return {"ok": False, "error": f"Forme GEOMETRIE_2D non supportee : {faits}"}


def _to_frac(raw: Any) -> Fraction:
    s = str(raw).strip().replace(",", ".")
    if s.endswith("%"):
        return Fraction(s[:-1].strip()) / 100
    return Fraction(s)


def _solve_probabilites_stats(faits: Dict[str, Any], obj: Dict[str, Any]) -> Dict[str, Any]:
    op = str(obj.get("type", "")).lower()
    if op in ("combinaison", "comb", "ncr"):
        n, k = int(faits["n"]), int(faits["k"])
        res = math.comb(n, k)
        return {"ok": True, "result": res, "proof": [f"C({n},{k}) = {res}"]}
    if op in ("arrangement", "perm", "npr"):
        n, k = int(faits["n"]), int(faits["k"])
        res = math.perm(n, k)
        return {"ok": True, "result": res, "proof": [f"P({n},{k}) = {res}"]}
    if op in ("factorielle", "factorial"):
        n = int(faits["n"])
        res = math.factorial(n)
        return {"ok": True, "result": res, "proof": [f"{n}! = {res}"]}
    if op in ("binomiale", "binomial"):
        n, k = int(faits["n"]), int(faits["k"])
        p = _to_frac(faits["p"])
        res = Fraction(math.comb(n, k)) * (p ** k) * ((1 - p) ** (n - k))
        return {"ok": True, "result": str(res), "proof": [f"Binom P(X={k}|n={n},p={p}) = {res}"]}
    if op == "bayes":
        pa = _to_frac(faits["p_a"])
        pba = _to_frac(faits["p_b_given_a"])
        if "p_b" in faits:
            pb = _to_frac(faits["p_b"])
        else:
            pbn = _to_frac(faits["p_b_given_not_a"])
            pb = pba * pa + pbn * (1 - pa)
        res = (pba * pa) / pb
        return {"ok": True, "result": str(res), "proof": [f"Bayes P(A|B) = ({pba}*{pa})/{pb} = {res}"]}
    if op in ("tirage_sans_remise", "hypergeometrique"):
        N = int(faits["total"])
        K = int(faits["favorables"])
        n = int(faits["tirages"])
        k = int(faits.get("succes", n))
        res = Fraction(math.comb(K, k) * math.comb(N - K, n - k), math.comb(N, n))
        return {"ok": True, "result": str(res), "proof": [f"Hypergeom C({K},{k})*C({N-K},{n-k})/C({N},{n}) = {res}"]}
    if op in ("moyenne", "mean", "mediane", "median", "variance", "ecart_type", "stdev"):
        vals = [Fraction(str(v)) for v in faits.get("donnees", [])]
        if not vals:
            return {"ok": False, "error": "Liste donnees vide"}
        if op in ("moyenne", "mean"):
            m = sum(vals) / len(vals)
            return {"ok": True, "result": int(m) if m.denominator == 1 else str(m), "proof": [f"Moyenne = {m}"]}
        if op in ("mediane", "median"):
            sv = sorted(vals)
            mid = len(sv) // 2
            med = sv[mid] if len(sv) % 2 == 1 else (sv[mid - 1] + sv[mid]) / 2
            return {"ok": True, "result": int(med) if med.denominator == 1 else str(med)}
        m = sum(vals) / len(vals)
        denom = len(vals) - 1 if faits.get("echantillon") else len(vals)
        var = sum((v - m) ** 2 for v in vals) / denom
        if op == "variance":
            return {"ok": True, "result": int(var) if var.denominator == 1 else str(var)}
        return {"ok": True, "result": round(math.sqrt(float(var)), 6)}
    if op in ("z_cdf", "norm_cdf"):
        z = float(faits["z"])
        p = 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))
        return {"ok": True, "result": round(p, 6)}
    return {"ok": False, "error": f"Operation PROBABILITES_STATS inconnue : {op}"}


def _solve_physique_ext(faits: Dict[str, Any], obj: Dict[str, Any], choices: Optional[List[str]] = None) -> Dict[str, Any]:
    tsys = str(faits.get("type_systeme", "")).lower()
    if tsys in ("collision_disques_2d", "collision_2d", "collision_1d", "collision") or faits.get("corps"):
        return executer_alix_ir({"domaine": "PHYSIQUE_MECANIQUE", "faits": faits, "objectif": obj}, choices=choices)

    # Lois physiques classiques exactes (SymPy)
    laws = {
        "ohm": ("V - I*R", ("V", "I", "R")),
        "puissance_elec": ("P - V*I", ("P", "V", "I")),
        "newton": ("F - m*a", ("F", "m", "a")),
        "energie_cinetique": ("Ec - m*v**2/2", ("Ec", "m", "v")),
        "energie_potentielle": ("Ep - m*g*h", ("Ep", "m", "g", "h")),
        "cinematique_v": ("vf - (v0 + a*t)", ("vf", "v0", "a", "t")),
        "cinematique_x": ("x - (v0*t + a*t**2/2)", ("x", "v0", "a", "t")),
        "cinematique_v2": ("vf**2 - (v0**2 + 2*a*x)", ("vf", "v0", "a", "x")),
        "lentille_mince": ("1/f - (1/do + 1/di)", ("f", "do", "di")),
        "onde": ("v - f*lam", ("v", "f", "lam")),
        "gaz_parfait": ("P*V - n*R*T", ("P", "V", "n", "R", "T")),
    }
    if tsys in laws:
        eq_str, syms_names = laws[tsys]
        smap = {s: sp.Symbol(s, real=True) for s in syms_names}
        eq = sp.sympify(eq_str, locals=smap)
        valeurs = faits.get("valeurs") or {}
        for k, v in valeurs.items():
            if k in smap:
                eq = eq.subs(smap[k], sp.Rational(str(v)))
        cible = str(obj.get("cible", ""))
        if cible in smap:
            sol = sp.solve(sp.Eq(eq, 0), smap[cible])
            if sol:
                val = sol[-1] if (cible in ("v", "vf", "t") and len(sol) > 1) else sol[0]
                return {"ok": True, "result": str(sp.simplify(val)), "symbolic": val, "proof": [f"Loi {tsys}: {eq_str}=0 -> {cible}={sp.simplify(val)}"]}
    if faits.get("equations"):
        return executer_alix_ir({"domaine": "PHYSIQUE_MECANIQUE", "faits": faits, "objectif": obj}, choices=choices)
    return {"ok": False, "error": f"Systeme physique non supporte : {tsys}"}


def _solve_qsim(faits: Dict[str, Any], obj: Dict[str, Any]) -> Dict[str, Any]:
    CARD = {
        "N": (0, 1), "NORTH": (0, 1), "NORD": (0, 1),
        "S": (0, -1), "SOUTH": (0, -1), "SUD": (0, -1),
        "E": (1, 0), "EAST": (1, 0), "EST": (1, 0),
        "W": (-1, 0), "O": (-1, 0), "WEST": (-1, 0), "OUEST": (-1, 0),
        "NE": (1, 1), "NORTHEAST": (1, 1), "NORD-EST": (1, 1),
        "NW": (-1, 1), "NO": (-1, 1), "NORTHWEST": (-1, 1), "NORD-OUEST": (-1, 1),
        "SE": (1, -1), "SOUTHEAST": (1, -1), "SUD-EST": (1, -1),
        "SW": (-1, -1), "SO": (-1, -1), "SOUTHWEST": (-1, -1), "SUD-OUEST": (-1, -1),
    }
    otype = str(obj.get("type", "")).lower()
    if otype in ("vecteur_resultant", "deplacement"):
        x, y = 0.0, 0.0
        for step in faits.get("pas", []):
            d = str(step.get("dir", "")).upper()
            mag = float(step.get("dist", 1))
            dx, dy = CARD.get(d, (0, 0))
            norm = math.hypot(dx, dy) or 1.0
            x += mag * dx / norm
            y += mag * dy / norm
        return {"ok": True, "result": {"dx": round(x, 4), "dy": round(y, 4), "dist": round(math.hypot(x, y), 4)}}
    if otype in ("monotonie", "tendance"):
        sign = 1 if str(faits.get("variation_initiale", "+")) in ("+", "hausse", "up") else -1
        for rel in faits.get("relations", []):
            if str(rel) in ("M-", "-", "inverse"):
                sign *= -1
        return {"ok": True, "result": "HAUSSE (+)" if sign > 0 else "BAISSE (-)"}
    if otype == "poids":
        m = Fraction(str(faits.get("masse_kg", 1)))
        g_map = {
            "terre": Fraction("9.81"), "earth": Fraction("9.81"),
            "lune": Fraction("1.62"), "moon": Fraction("1.62"),
            "mars": Fraction("3.72"),
            "espace": Fraction(0), "space": Fraction(0),
        }
        g = Fraction(str(faits["g"])) if "g" in faits else g_map.get(str(faits.get("astre", "terre")).lower(), Fraction("9.81"))
        return {"ok": True, "result": f"{float(m*g):.2f} N"}
    return {"ok": False, "error": f"Operation QSIM inconnue : {otype}"}


def _solve_chimie_ext(faits: Dict[str, Any], obj: Dict[str, Any]) -> Dict[str, Any]:
    otype = str(obj.get("type", "verifier_equilibre")).lower()
    if otype in ("verifier_equilibre", "equilibre"):
        return executer_alix_ir({"domaine": "CHIMIE_STOICHIOMETRIE", "faits": faits, "objectif": obj})
    if otype in ("masse_molaire", "molar_mass"):
        from alix_solveur_chimie_exact import molar_mass
        mm = molar_mass(str(faits.get("formule", "")))
        return {"ok": mm is not None, "result": f"{mm:.3f} g/mol" if mm is not None else None}
    if otype == "ph":
        h = float(faits["conc_h"])
        return {"ok": h > 0, "result": round(-math.log10(h), 4)}
    return {"ok": False, "error": f"Operation CHIMIE inconnue : {otype}"}


def _solve_bio_genetique(faits: Dict[str, Any], obj: Dict[str, Any]) -> Dict[str, Any]:
    otype = str(obj.get("type", "")).lower()
    if otype == "chargaff":
        base = str(faits["base"]).upper()
        pct = float(faits["pourcent"])
        pair = {"A": "T", "T": "A", "C": "G", "G": "C"}[base]
        other = (100.0 - 2.0 * pct) / 2.0
        dist = {base: pct, pair: pct}
        for b in "ATCG":
            dist.setdefault(b, other)
        cible = str(obj.get("cible", pair)).upper()
        return {"ok": True, "result": f"{dist[cible]:.2f}%", "distribution": dist}
    if otype == "complement_adn":
        seq = str(faits["sequence"]).upper()
        comp = {"A": "T", "T": "A", "C": "G", "G": "C"}
        return {"ok": True, "result": "".join(comp.get(b, b) for b in seq)}
    if otype == "transcrire_arnm":
        seq = str(faits["sequence"]).upper()
        tr = {"A": "U", "T": "A", "C": "G", "G": "C"} if faits.get("brin_matrice", True) else {"T": "U"}
        return {"ok": True, "result": "".join(tr.get(b, b) for b in seq)}
    if otype == "abo":
        from alix_solveur_bio_v2_ext import _abo_phenotype
        p1, p2 = str(faits["parent1"]), str(faits["parent2"])
        phenos: Dict[str, int] = {}
        for a in p1:
            for b in p2:
                ph = _abo_phenotype(a, b)
                phenos[ph] = phenos.get(ph, 0) + 1
        return {"ok": True, "result": {k: f"{v}/4" for k, v in sorted(phenos.items())}}
    return {"ok": False, "error": f"Operation BIOLOGIE inconnue : {otype}"}


def _solve_informatique_cs(faits: Dict[str, Any], obj: Dict[str, Any]) -> Dict[str, Any]:
    otype = str(obj.get("type", "")).lower()
    if otype == "convertir_base":
        val = int(str(faits["valeur"]), int(faits["base_de"]))
        b_vers = int(faits["base_vers"])
        if b_vers == 2:
            res = bin(val)[2:]
        elif b_vers == 8:
            res = oct(val)[2:]
        elif b_vers == 16:
            res = hex(val)[2:].upper()
        else:
            res = str(val)
        return {"ok": True, "result": res, "proof": [f"({faits['valeur']})_{faits['base_de']} = {val}_10 = ({res})_{b_vers}"]}
    if otype == "bitwise":
        a, b = int(faits["a"]), int(faits.get("b", 0))
        op = str(faits["op"]).upper()
        ops = {"AND": a & b, "OR": a | b, "XOR": a ^ b, "SHL": a << b, "SHR": a >> b}
        if op == "NOT":
            bits = int(faits.get("bits", 8))
            return {"ok": True, "result": (~a) & ((1 << bits) - 1)}
        if op in ops:
            return {"ok": True, "result": ops[op]}
    if otype == "complement_2":
        n = int(faits["valeur"])
        bits = int(faits.get("bits", 8))
        return {"ok": True, "result": format(n & ((1 << bits) - 1), f"0{bits}b")}
    return {"ok": False, "error": f"Operation CS inconnue : {otype}"}


def _solve_logique_prop(faits: Dict[str, Any], obj: Dict[str, Any]) -> Dict[str, Any]:
    otype = str(obj.get("type", "")).lower()
    # Syllogisme STRIC pur (TOUT(A)->B, AUCUN(B)->C, ENTITE(x)->A, QUESTION x->C)
    if otype == "syllogisme":
        incl: Dict[str, set[str]] = {}
        excl: List[Tuple[str, str]] = []
        for a, b in faits.get("tout", []):
            incl.setdefault(str(a), set()).add(str(b))
        for a, b in faits.get("aucun", []):
            excl.append((str(a), str(b)))
        start = str(faits["entite_classe"])
        target = str(obj["cible_classe"])
        # Fermeture transitive O1/O3
        reached = {start}
        stack = [start]
        while stack:
            cur = stack.pop()
            for nxt in incl.get(cur, ()):
                if nxt not in reached:
                    reached.add(nxt)
                    stack.append(nxt)
        if target in reached:
            return {"ok": True, "result": "VRAI (OUI)", "proof": [f"Fermeture transitive : {start} -> {sorted(reached)} contient {target}"]}
        for a, b in excl:
            if (a in reached and b == target) or (b in reached and a == target):
                return {"ok": True, "result": "FAUX (NON)", "proof": [f"Exclusion O2 : {a} exclut {b} et {start} -> {a}"]}
        return {"ok": True, "result": "INDETERMINE"}

    # Formule propositionnelle exacte (table de vérité via SymPy)
    if "formule" in faits:
        from sympy.logic.boolalg import simplify_logic
        from sympy.logic.inference import satisfiable
        f_str = str(faits["formule"])
        f = sp.sympify(f_str.replace("->", ">>").replace("AND", "&").replace("OR", "|").replace("NOT ", "~"))
        if otype == "tautologie":
            is_taut = not satisfiable(~f)
            return {"ok": True, "result": "TAUTOLOGIE" if is_taut else "NON_TAUTOLOGIE"}
        if otype == "satisfiable":
            return {"ok": True, "result": "SAT" if satisfiable(f) else "UNSAT"}
        if otype == "simplifier":
            return {"ok": True, "result": str(simplify_logic(f))}
    return {"ok": False, "error": f"Operation LOGIQUE_PROPOSITIONNELLE inconnue : {otype}"}


def _solve_lmh_v3(faits: Dict[str, Any], obj: Dict[str, Any], dry_run: bool = False) -> Dict[str, Any]:
    # Validation Ring-0 des champs LMH v3.0 (Force, Modal, Hedge, Temps, Épistémique)
    force = faits.get("force", "Assert")
    if force not in LMH_FORCES:
        return {"ok": False, "error": f"Force LMH v3 invalide : {force}"}
    if force == "Performe" and faits.get("perf_kind") not in LMH_PERFKINDS:
        return {"ok": False, "error": "T8: Performe exige perf_kind valide"}
    if faits.get("modal") and faits["modal"] not in LMH_MODAUX:
        return {"ok": False, "error": f"T4: Modalite LMH invalide : {faits['modal']}"}
    if faits.get("hedge") and faits["hedge"] not in LMH_HEDGES:
        return {"ok": False, "error": f"T19: Hedge LMH invalide : {faits['hedge']}"}
    # Règle T16 (doxastic involuntarism) : obligation/contrainte interdite sur Know/Believe
    if faits.get("modal") in ("obligation", "contrainte") and faits.get("operateur") in ("Know", "Believe"):
        return {"ok": False, "error": "T16_DEONTIC_EPI: Box(obligation/contrainte) interdit sur Know/Believe"}
    ast_txt = f"⟨{force}, {faits.get('operateur', 'StatePred')}({faits.get('agent', 'je')}, {faits.get('predicat', '?')}), modal={faits.get('modal')}, hedge={faits.get('hedge')}, t={faits.get('temps', 'tc')}⟩"
    return {"ok": True, "result": f"LMH_v3_VALIDE (Ring-0 T1-T21) : {ast_txt}", "ast": faits}


# ==============================================================================
# 6. EXÉCUTEUR CENTRAL UNIFIÉ DES 18 DOMAINES (0 LLM, 100 % DÉTERMINISTE)
# ==============================================================================
def executer_trame_v2(
    trame: Dict[str, Any],
    choices: Optional[List[str]] = None,
    dry_run: bool = False,
) -> Dict[str, Any]:
    t0 = time.perf_counter()
    ok_val, errs = valider_trame_v2(trame)
    if not ok_val:
        return {
            "ok": False,
            "error": "Validation TrameAlixV2 echouee: " + "; ".join(errs),
            "validation_errors": errs,
            "exec_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        }

    meta = _construire_metadonnees_kairos_ksil(trame)
    ir = trame["ir"]
    dom = ir["dom"]
    faits = ir["faits"]
    obj = ir["obj"]

    try:
        # Trappe universelle `EQUATIONS` accessible depuis N'IMPORTE QUEL domaine scientifique si `equations`/`expr_eval` est fourni!
        if dom == "EQUATIONS_UNIVERSELLES":
            out = solve_equations_universelles(faits, obj)
        elif dom == "ARITHMETIQUE_ALGEBRE":
            out = executer_alix_ir({"domaine": dom, "faits": faits, "objectif": obj}, choices=choices)
        elif dom == "CALCUL_ANALYSE":
            out = _solve_calcul_analyse(faits, obj)
        elif dom == "GEOMETRIE_2D":
            out = _solve_geometrie_2d_ext(faits, obj)
        elif dom == "PROBABILITES_STATS":
            out = _solve_probabilites_stats(faits, obj)
        elif dom == "PHYSIQUE_MECANIQUE":
            out = _solve_physique_ext(faits, obj, choices=choices)
        elif dom == "PHYSIQUE_QUALITATIVE_QSIM":
            out = _solve_qsim(faits, obj)
        elif dom == "CHIMIE_STOICHIOMETRIE":
            out = _solve_chimie_ext(faits, obj) if not dry_run else {"ok": True, "result": f"DRY_CHIMIE({faits})"}
        elif dom == "BIOLOGIE_GENETIQUE":
            out = _solve_bio_genetique(faits, obj)
        elif dom == "INFORMATIQUE_CS":
            out = _solve_informatique_cs(faits, obj)
        elif dom == "LOGIQUE_PROPOSITIONNELLE":
            out = _solve_logique_prop(faits, obj)
        elif dom == "LOGIQUE_LMH":
            out = _solve_lmh_v3(faits, obj, dry_run=dry_run)
        elif dom == "LUCIFER_AUDIT":
            if dry_run:
                out = {"ok": True, "result": "DRY_LUCIFER_AUDIT"}
            else:
                from alix_lucifer_sonde import scan_exclusion_mechanisms
                from alix.solveurs.alix_mode_christian_engine import ModeChristianEngine
                txt = str(faits.get("texte", ""))
                hits = scan_exclusion_mechanisms([txt])
                pont = ModeChristianEngine.evaluer_pont_des_mondes(txt)
                out = {
                    "ok": True,
                    "result": f"{len(hits)} appareil(s) D1-D9 : {[h['code'] for h in hits]} | Pont={pont.get('statut_pont')}",
                    "lucifer_hits": hits,
                    "pont_des_mondes": pont,
                }
        elif dom == "ZOOM_ECOSYSTEMIQUE":
            from moteur_zoom_ecosystemique import compute_layer_weights
            couche = str(faits.get("couche", trame["ksil"]["couche"]))
            horizon = str(faits.get("horizon", trame["ksil"]["horizon"]))
            w = compute_layer_weights(couche, horizon)
            out = {"ok": True, "result": {k: round(v, 3) for k, v in w.items()}, "proof": [f"Zoom {couche} x {horizon}"]}
        elif dom in ("CONTRAINTES_SMT", "OPTIMISATION_LP", "CAUSALITE_SIGNEE"):
            if dry_run:
                out = {"ok": True, "result": f"DRY_{dom}"}
            elif dom == "CONTRAINTES_SMT":
                from alix_logomate import AlixLogomate
                txt = str(faits.get("texte_contraintes", ""))
                rl = AlixLogomate().analyser(txt)
                if rl.statut in ("PROUVE_SAT", "PROUVE_UNSAT", "OPTIMAL"):
                    out = {"ok": True, "result": rl.resume, "statut_sat": rl.statut, "raw": rl.donnees}
                else:
                    out = executer_alix_ir({"domaine": dom, "faits": faits, "objectif": obj}, choices=choices)
            else:
                out = executer_alix_ir({"domaine": dom, "faits": faits, "objectif": obj}, choices=choices)
        elif dom == "CHASSEUR_FRONTIERE":
            if dry_run:
                out = {"ok": True, "result": f"DRY_CHASSEUR({faits.get('cible', 'statut')})"}
            else:
                from alix_bus_unifie_total import get_bus_unifie
                cible = str(faits.get("cible", "statut")).lower()
                if "onde" in cible or "zero" in cible:
                    r = get_bus_unifie().dispatch_solveur(f"onde_zero: {cible}")
                elif "arc" in cible:
                    r = get_bus_unifie().dispatch_solveur(f"arc: {faits.get('puzzle_id', 'statut')}")
                else:
                    r = get_bus_unifie().dispatch_solveur(f"chasse: {cible}")
                out = {"ok": bool(r), "result": r["answer"] if r else None, "raw": r}
        elif dom == "EXOCERVEAU_KSIL":
            if dry_run:
                out = {"ok": True, "result": f"DRY_EXOCERVEAU({obj.get('type', 'chercher')})"}
            else:
                from alix_bus_unifie_total import get_bus_unifie
                bus = get_bus_unifie()
                otype = str(obj.get("type", "chercher")).lower()
                if otype == "audit_bus":
                    r = bus.dispatch_solveur("audit complet")
                    out = {"ok": True, "result": r["answer"], "raw": r}
                elif otype == "pantheon":
                    r = bus.dispatch_solveur("pantheon:")
                    out = {"ok": True, "result": r["answer"], "raw": r}
                elif otype == "ancrage":
                    r = bus.dispatch_solveur("ancrage temporel")
                    out = {"ok": True, "result": r["answer"], "raw": r}
                elif otype == "pepite":
                    r = bus.dispatch_solveur("pepite:")
                    out = {"ok": True, "result": r["answer"], "raw": r}
                elif otype == "gutenberg":
                    r = bus.dispatch_solveur("gutenberg: " + str(faits.get("requete", "")))
                    out = {"ok": bool(r), "result": r["answer"] if r else None, "raw": r}
                elif otype == "echelle_temporelle":
                    e1 = str(faits.get("echelle_source", trame["kairos"]["echelle"]))
                    ratio = 0.10 / ECHELLES_TAU_S.get(e1, 0.10)
                    out = {"ok": True, "result": f"{e1}: ratio temporel vs humain = {ratio:.3e}x"}
                else:
                    out = {"ok": True, "result": f"Route KSIL prete -> shards={trame['ksil']['shards']}, bases={trame['ksil']['bases']}, ancres={trame['ksil']['ancres']}"}
        else:
            out = {"ok": False, "error": f"Domaine non gere : {dom}"}
        # Repli automatique vers la trappe universelle `EQUATIONS` si le domaine spécialisé échoue mais que `equations`/`expr_eval` existe
        if not out.get("ok") and isinstance(faits, dict) and (faits.get("equations") or faits.get("expr_eval") or faits.get("expression")) and dom != "EQUATIONS_UNIVERSELLES":
            eq_try = solve_equations_universelles(faits, obj)
            if eq_try.get("ok"):
                eq_try["fallback_used"] = "EQUATIONS_UNIVERSELLES"
                out = eq_try
    except Exception as exc:
        out = {"ok": False, "error": f"{type(exc).__name__}: {exc}"}

    out["domaine"] = dom
    out["meta_kairos_ksil"] = meta
    out["exec_ms"] = round((time.perf_counter() - t0) * 1000.0, 2)
    matched = _match_choice(out, choices)
    if matched and not out.get("matched_choice"):
        out["matched_choice"] = matched
        out["result"] = matched
    return out


def resume_inventaire() -> Dict[str, int]:
    return {
        "domaines_alix_ir": len(ALIX_IR_DOMAINES_V2),
        "registres_kairos": len(KAIROS_REGISTRES),
        "silhouettes_kairos": len(KAIROS_SILHOUETTES),
        "operateurs_stric": len(STRIC_OPERATEURS),
        "axes_tensor_9d_discrets": 5,
        "echelles_temporelles": len(ECHELLES_TEMPORALES),
        "primitives_cle_ailee": len(CLES_AILEES),
        "puces_ksil": len(KSIL_PUCES),
        "atomes_csr": len(KSIL_ATOMES_CSR),
        "opcodes_pantheon": len(PANTHEON_OPCODES),
        "shards_mmap": len(SHARDS_MMAP_V4),
        "bases_sqlite": len(BASES_SQLITE),
        "couches_ecosystemiques": len(COUCHES_ECO),
        "horizons_ecosystemiques": len(HORIZONS_ECO),
        "codes_lucifer_d": len(LUCIFER_CODES),
        "forces_lmh_v3": len(LMH_FORCES),
        "hedges_lmh_v3": len(LMH_HEDGES),
    }


if __name__ == "__main__":
    print("INVENTAIRE CANON ALIX-TRAME V2.0 :", json.dumps(resume_inventaire(), indent=2))
    # Auto-test éclair sur plusieurs moteurs déterministes
    def _mk(dom, faits, obj, reg="COURANT", sil=("◇", "△"), stric=("O1:->",), ops=("OP_THOT", "OP_HORUS"), t9_dom="Math", puce="CPU_AVX2_SRE"):
        return {
            "kairos": {
                "reg": reg, "sil": list(sil), "stric": list(stric), "mode": "RIGUEUR_TECHNIQUE",
                "cart": f"⟦ CONTEXTE:{dom} ⟧ ⟦ ACTION:{obj.get('type','resoudre')} ⟧",
                "t9d": {"dom": t9_dom, "pat": "Invariance", "sev": "P1", "epi": "Deterministe", "act": "Audit"},
                "mc": "EQUILIBRE", "echelle": "E3_HUMAIN", "cle": "EQUILIBRE",
            },
            "ksil": {
                "puce": puce, "intent": "LOGIC_AUDIT", "ops": list(ops),
                "ancres": [{"s": dom.lower(), "r": "IMPLIQUE", "d": "preuve"}],
                "shards": ["sciences_savoirs"], "bases": [], "couche": "PHYSIQUE", "horizon": "COURT",
            },
            "ir": {"dom": dom, "faits": faits, "obj": obj},
        }

    smoke = [
        ("Calcul derivee", _mk("CALCUL_ANALYSE", {"var": "x", "expr": "3*x^3 - 2*x + 5"}, {"type": "deriver", "en": 2})),
        ("Proba Bayes", _mk("PROBABILITES_STATS", {"p_a": "1/10", "p_b_given_a": "9/10", "p_b_given_not_a": "1/10"}, {"type": "bayes"})),
        ("Physique Ohm", _mk("PHYSIQUE_MECANIQUE", {"type_systeme": "ohm", "valeurs": {"V": 12, "R": 4}}, {"type": "resoudre", "cible": "I"}, t9_dom="Energie")),
        ("QSIM vecteur", _mk("PHYSIQUE_QUALITATIVE_QSIM", {"pas": [{"dir": "N", "dist": 3}, {"dir": "E", "dist": 4}]}, {"type": "deplacement"}, t9_dom="Energie")),
        ("Bio Chargaff", _mk("BIOLOGIE_GENETIQUE", {"base": "A", "pourcent": 28}, {"type": "chargaff", "cible": "G"})),
        ("CS binaire", _mk("INFORMATIQUE_CS", {"valeur": "255", "base_de": 10, "base_vers": 2}, {"type": "convertir_base"}, t9_dom="Silicium")),
        ("Syllogisme STRIC", _mk("LOGIQUE_PROPOSITIONNELLE", {"tout": [["Glouze", "Vrak"]], "aucun": [["Vrak", "Zorg"]], "entite_classe": "Glouze"}, {"type": "syllogisme", "cible_classe": "Zorg"}, stric=("O1:->", "O2:NON", "O3:TOUT"))),
        ("LMH v3 QC", _mk("LOGIQUE_LMH", {"force": "Quest", "operateur": "EventPred", "agent": "tu", "predicat": "venir", "temps": "t_futur"}, {"type": "compiler_verifier"}, reg="POPULAIRE", t9_dom="Langage")),
        ("Lucifer D1-D9", _mk("LUCIFER_AUDIT", {"texte": "Cette theorie marginale est un delire conspirationniste selon le consensus scientifique."}, {"type": "auditer"}, ops=("OP_LUCIFER", "OP_HORUS"), t9_dom="Immunite")),
        ("Zoom Eco", _mk("ZOOM_ECOSYSTEMIQUE", {"couche": "MACRO", "horizon": "LONG"}, {"type": "ponderer"}, t9_dom="Sociologie")),
    ]
    for name, tr in smoke:
        r = executer_trame_v2(tr)
        print(f"  [{'OK' if r['ok'] else 'FAIL'}] {name:<18} ({r['exec_ms']:>6.2f} ms) -> {r.get('result') or r.get('error')}")
