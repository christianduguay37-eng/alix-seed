#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  generer_dataset_alix_transducteur.py — V27.0 (15 300+ PAIRES VÉRIFIÉES)
================================================================================
  Génère un dataset massif, équilibré et ultra-diversifié pour fine-tuner
  `Qwen2.5-3B-Instruct` sur Google Colab (GPU T4) en pur transducteur :
      Entrée Humaine (Québécois / Français / Anglais + frappe rapide)
          ──> Trame Unifiée JSON `KSIL × KAIROS × ALIX-IR` v2.0
              (ZÉRO calcul, ZÉRO résolution, ZÉRO réponse devinée!)

  Garanties strictes (Loi PSI-21) :
    1. Couverture 100 % des 18 domaines Alix-IR v2.0 (800 train + 50 eval chacun).
    2. Couverture 100 % des 10 formes de langage (KSIL, KAIROS 4 registres,
       7 silhouettes, 6 opérateurs STRIC, 3 modes Double STRIC, Tenseur 9D,
       14 opcodes Panthéon, 14 atomes CSR, 19 noms/20 shards mmap, 10 bases SQLite,
       Mode Christian Terre/Équilibre/Ciel, 5 échelles E1..E4B, 5 Clés Ailées,
       6 couches × 5 horizons, Lucifer D1..D9, LMH v3.0 Rimouski R1–R26).
    3. Vrais nœuds tirés directement de `alix_causal_backend_v10.db` (32 202 faits)
       et des vraies notes de `C:\Alix\SAUVEGARDE_ALIX\Cerveau Alix\`.
    4. Injecteur de frappe rapide québécoise réaliste sur ~25 % du train
       (inversions d'espaces/lettres, accents omis, joual d'atelier).
    5. ZÉRO fuite des 3 Olympiades 2025 (AIME #1 `17_b|97_b`, AIME #2 `4,16,8,13,52,26,288`,
       F=ma #2 verbatim exclus du train!).
    6. 100 % validé par `valider_trame_v2()` + vérification d'exécution déterministe
       `executer_trame_v2()` sur 100 % des domaines rapides et échantillon 15 % SymPy.
================================================================================
"""
from __future__ import annotations

import json
import math
import random
import re
import sqlite3
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
from alix_trame_unifiee import (
    ALIX_IR_DOMAINES_V2,
    BASES_SQLITE,
    CLES_AILEES,
    COUCHES_ECO,
    ECHELLES_TEMPORALES,
    HORIZONS_ECO,
    KAIROS_REGISTRES,
    KAIROS_SILHOUETTES,
    KSIL_ATOMES_CSR,
    KSIL_INTENTIONS,
    KSIL_PUCES,
    LMH_FORCES,
    LMH_HEDGES,
    LUCIFER_CODES,
    MODE_CHRISTIAN_POLARITES,
    PANTHEON_OPCODES,
    SHARDS_MMAP_V4,
    STRIC_OPERATEURS,
    SYSTEM_PROMPT_TRANSDUCTEUR_V2,
    T9D_ACT,
    T9D_DOM,
    T9D_EPI,
    T9D_PAT,
    T9D_SEV,
    executer_trame_v2,
    valider_trame_v2,
)

OUT_DIR = Path(r"C:\Alix\Cerveau_Alix_V4\datasets_transducteur")
CAUSAL_DB = Path(r"C:\Alix\Cerveau_Alix_V4\alix_causal_backend_v10.db")
VAULT_DIR = Path(r"C:\Alix\SAUVEGARDE_ALIX\Cerveau Alix")


# ==============================================================================
# 1. CHARGEMENT DE VRAIES DONNÉES DE L'EXOCERVEAU (ZERO FICTION)
# ==============================================================================
def charger_vrais_faits_causaux(limit: int = 2500) -> List[Tuple[str, str, str]]:
    if not CAUSAL_DB.exists():
        return [("freezer", "cause", "cooling"), ("cooling", "cause", "freezing"), ("tropical_climate", "permet", "palm_trees")]
    con = sqlite3.connect(str(CAUSAL_DB))
    rows = con.execute(
        "SELECT sujet, relation, objet FROM faits WHERE negatif=0 AND length(sujet) BETWEEN 3 AND 35 AND length(objet) BETWEEN 3 AND 35 ORDER BY RANDOM() LIMIT ?",
        (limit,),
    ).fetchall()
    con.close()
    return [(str(s).strip(), str(r).strip(), str(o).strip()) for s, r, o in rows]


def charger_titres_vault(limit: int = 400) -> List[str]:
    if not VAULT_DIR.exists():
        return ["Chambre_Alix", "Double_STRIC", "Mode_Christian"]
    titles = []
    for p in VAULT_DIR.glob("*.md"):
        stem = p.stem.replace("_", " ").strip()
        if 4 <= len(stem) <= 70:
            titles.append(stem)
        if len(titles) >= limit:
            break
    return titles or ["Chambre Alix"]


# ==============================================================================
# 2. INJECTEUR DE FRAPPE RAPIDE QUÉBÉCOISE (AUTHENTIQUE, CONSERVE LES NOMBRES!)
# ==============================================================================
_QC_TYPOS = [
    ("c'est ", "ces "), ("c'est ", "cest "), ("ça ", "sa "), ("dans le ", "dan sle "),
    ("de la ", "d ela "), ("de l'", "d el'"), ("pour ", "poru "), ("avec ", "ave c"),
    ("faire ", "fair e"), ("trouver ", "trover "), ("les ", "le s"), ("une ", "uen "),
    ("quel ", "kel "), ("est-ce que ", "esce que "), ("peux-tu ", "peut tu "),
    ("veut ", "verux "), ("mais ", "mia "), ("comme ", "comem "), ("quand ", "quan "),
    ("pas ", "pa s"), ("tout ", "tou "), ("aussi ", "ausis "), ("besoin ", "bseoin "),
    ("système", "systeme"), ("vérifie", "verifie"), ("calcule", "cacule"),
]
_ACCENT_MAP = str.maketrans("éèêëàâäîïôöùûüçÉÈÊËÀÂÄÎÏÔÖÙÛÜÇ", "eeeeaaaiioouuucEEEEAAAIIOOUUUC")


def bruiter_frappe_rapide(text: str, rng: random.Random, prob: float = 0.25) -> str:
    """Applique une frappe rapide réaliste SANS jamais corrompre les nombres/formules."""
    if rng.random() > prob:
        return text
    # Ne jamais toucher si c'est une expression chimique/sympy délicate entre backticks
    out = text
    if rng.random() < 0.70:
        out = out.translate(_ACCENT_MAP)
    if rng.random() < 0.55 and out and out[0].isupper() and not out[:2].isupper():
        out = out[0].lower() + out[1:]
    n_sub = rng.randint(1, 3)
    cands = [(a, b) for a, b in _QC_TYPOS if a in out.lower()]
    rng.shuffle(cands)
    for a, b in cands[:n_sub]:
        out = re.sub(re.escape(a), b, out, count=1, flags=re.I)
    if rng.random() < 0.35 and out.endswith((".", "?")):
        out = out[:-1] + ("  " if rng.random() < 0.4 else "")
    return out


# ==============================================================================
# 3. CONSTRUCTEUR DE TRAME CANONIQUE (GARANTIT COHÉRENCE KSIL × KAIROS × IR)
# ==============================================================================
def mk_trame(
    *,
    reg: str,
    sil: List[str],
    stric: List[str],
    cart: str,
    t9_dom: str,
    t9_pat: str,
    t9_sev: str,
    t9_epi: str,
    t9_act: str,
    mc: str,
    puce: str,
    intent: str,
    ops: List[str],
    ancres: List[Dict[str, str]],
    shards: List[str],
    bases: List[str],
    couche: str,
    horizon: str,
    dom: str,
    faits: Dict[str, Any],
    obj: Dict[str, Any],
    mode: str = "STANDARD",
    echelle: str = "E3_HUMAIN",
    cle: str = "EQUILIBRE",
) -> Dict[str, Any]:
    return {
        "kairos": {
            "reg": reg,
            "sil": sil,
            "stric": stric,
            "mode": mode,
            "cart": cart,
            "t9d": {"dom": t9_dom, "pat": t9_pat, "sev": t9_sev, "epi": t9_epi, "act": t9_act},
            "mc": mc,
            "echelle": echelle,
            "cle": cle,
        },
        "ksil": {
            "puce": puce,
            "intent": intent,
            "ops": ops,
            "ancres": ancres,
            "shards": shards,
            "bases": bases,
            "couche": couche,
            "horizon": horizon,
        },
        "ir": {
            "dom": dom,
            "faits": faits,
            "obj": obj,
        },
    }


def _pick_reg(rng: random.Random, forced: Optional[str] = None) -> str:
    return forced or rng.choices(KAIROS_REGISTRES, weights=[30, 35, 25, 10])[0]


def _prefix_reg(reg: str, lang: str, rng: random.Random) -> str:
    """Marqueurs de registre non ambigus pour que Qwen2.5-3B classe POPULAIRE/COURANT/SOUTENU/PEDAGOGIQUE avec précision."""
    if lang == "en":
        if reg == "POPULAIRE":
            return rng.choice(["Hey Alix, ", "Yo, quick one: ", "Dude, figure out: ", "Check this out: "])
        if reg == "PEDAGOGIQUE":
            return rng.choice(["Explain simply: ", "Like I'm a kid, ", "Simply put, ", "For a beginner: "])
        if reg == "SOUTENU":
            return rng.choice(["Formally determine: ", "Rigorously compute: ", "Prove and find: ", "Evaluate analytically: "])
        return rng.choice(["", "Please ", "Can you ", "Help me: "])
    if reg == "POPULAIRE":
        return rng.choice(["Hey Alix, ", "Dis-moi don, ", "Pogne-moi ça : ", "Checke ben, ", "Criss, ", "Bon, astheure ", "Voyons don, "])
    if reg == "PEDAGOGIQUE":
        return rng.choice(["Explique simplement : ", "Comme à un enfant, ", "Facilement pour Hayden : ", "Vulgarise : ", "Explique-moi ça facile : "])
    if reg == "SOUTENU":
        return rng.choice(["Formaliser et déterminer : ", "Procéder à l'analyse exacte : ", "Déterminer rigoureusement : ", "Évaluer analytiquement : "])
    return rng.choice(["", "Alix, ", "Peux-tu me dire : ", "Bonjour, "])


# ==============================================================================
# 4. LES 18 GÉNÉRATEURS DE DOMAINES (ZERO FUITE OLYMPIADES 2025!)
# ==============================================================================
def gen_arithmetique(rng: random.Random, is_eval: bool) -> Tuple[str, Dict]:
    sub = rng.choice(["base_div", "base_div", "mod_range", "mod_range", "eq_lin", "eq_quad", "systeme_2"])
    lang = rng.choice(["fr", "fr", "en"])
    reg = _pick_reg(rng, "SOUTENU" if lang == "en" and rng.random() < 0.4 else None)
    pref = _prefix_reg(reg, lang, rng)

    if sub == "base_div":
        while True:
            d1, d0 = rng.randint(1, 3), rng.randint(1, 8)
            e1, e0 = rng.randint(d1 + 1, 9), rng.randint(0, 9)
            b_min_gt = rng.randint(max(d1, d0, e1, e0), 14)
            # Anti-fuite stricte AIME I 2025 #1 (17_b, 97_b, b>9)
            if (d1, d0, e1, e0, b_min_gt) == (1, 7, 9, 7, 9):
                continue
            if d1 * e0 != e1 * d0:  # reste non nul
                break
        var = rng.choice(["b", "k", "n", "r"])
        s1, s2 = f"{d1}{d0}", f"{e1}{e0}"
        goal = rng.choice(["somme", "compter", "lister"])
        if lang == "en":
            gtxt = {"somme": "sum", "compter": "number", "lister": "list"}[goal]
            q = rng.choice([
                f"Find the {gtxt} of all integer bases {var} > {b_min_gt} for which {s1}_{var} is a divisor of {s2}_{var}.",
                f"What is the {gtxt} of integer bases {var} strictly greater than {b_min_gt} such that {s1}_{var} divides {s2}_{var}?",
                f"For which integer bases {var} >= {b_min_gt + 1} does {s1}_{var} divide {s2}_{var}? Give their {gtxt}.",
            ])
        else:
            gtxt = {"somme": "la somme", "compter": "le nombre", "lister": "la liste"}[goal]
            q = rng.choice([
                f"{pref}trouve {gtxt} de toutes les bases entières {var} > {b_min_gt} telles que {s1}_{var} divise {s2}_{var}.",
                f"{pref}quelle est {gtxt} des bases {var} (entier > {b_min_gt}) où {s1}_{var} est un diviseur de {s2}_{var} ?",
                f"{pref}toutes les bases entières {var} >= {b_min_gt + 1} pour lesquelles {s1}_{var} divise {s2}_{var} : donne {gtxt}.",
            ])
        tr = mk_trame(
            reg=reg, sil=["◇", "⌸", "△"], stric=["O1:->", "O3:TOUT"], mode="RIGUEUR_TECHNIQUE",
            cart=f"⟦ CONTEXTE:base({s1},{var})|base({s2},{var}) | REGLE:{var}>={b_min_gt+1} ⟧ ⟦ ACTION:{goal}({var}) ⟧",
            t9_dom="Math", t9_pat="Invariance", t9_sev="P1", t9_epi="Deterministe", t9_act="Audit",
            mc="EQUILIBRE", puce="CPU_AVX2_SRE", intent="LOGIC_AUDIT", ops=["OP_THOT", "OP_HORUS"],
            ancres=[{"s": f"base_{s1}_{var}", "r": "IMPLIQUE", "d": f"divise_base_{s2}_{var}"}],
            shards=["sciences_savoirs"], bases=["pilier_02_nist_oeis"], couche="ONTO", horizon="COURT",
            dom="ARITHMETIQUE_ALGEBRE",
            faits={"variables": [{"nom": var, "type": "int", "min": b_min_gt + 1, "max": None}],
                   "contraintes": [{"type": "divise", "diviseur": f"base('{s1}', {var})", "dividende": f"base('{s2}', {var})"}]},
            obj={"type": goal, "cible": var},
        )
        return q, tr

    if sub == "mod_range":
        lo = rng.randint(1, 30)
        hi = rng.randint(lo + 40, 400)
        m1 = rng.randint(2, 9)
        m2 = rng.choice([x for x in range(2, 13) if x != m1])
        r1 = rng.choice([0, 0, rng.randint(1, m1 - 1)])
        r2 = rng.choice([0, 0, rng.randint(1, m2 - 1)])
        var = rng.choice(["x", "n", "k"])
        goal = rng.choice(["somme", "compter", "min", "max"])
        if lang == "en":
            gtxt = {"somme": "sum", "compter": "count", "min": "smallest", "max": "largest"}[goal]
            if r1 == 0 and r2 == 0:
                q = f"Find the {gtxt} of all integers {var} between {lo} and {hi} divisible by both {m1} and {m2}."
            else:
                q = f"Find the {gtxt} of integers {var} from {lo} to {hi} with {var} mod {m1} = {r1} and {var} mod {m2} = {r2}."
        else:
            gtxt = {"somme": "la somme", "compter": "combien y'a", "min": "le plus petit", "max": "le plus grand"}[goal]
            if r1 == 0 and r2 == 0:
                q = f"{pref}calcule {gtxt} des entiers {var} entre {lo} et {hi} divisibles par {m1} et par {m2}."
            else:
                q = f"{pref}trouve {gtxt} des entiers {var} de {lo} à {hi} tels que {var} mod {m1} = {r1} et {var} mod {m2} = {r2}."
        tr = mk_trame(
            reg=reg, sil=["◇", "⌸"], stric=["O3:TOUT"], mode="RIGUEUR_TECHNIQUE",
            cart=f"⟦ CONTEXTE:{var} in [{lo},{hi}] | REGLE:mod({m1})={r1},mod({m2})={r2} ⟧ ⟦ ACTION:{goal}({var}) ⟧",
            t9_dom="Math", t9_pat="Invariance", t9_sev="P0", t9_epi="Deterministe", t9_act="Audit",
            mc="TERRE", puce="NPU_OPENVINO_2W", intent="FAST_FACT", ops=["OP_THOT"],
            ancres=[{"s": var, "r": "EGAL_A", "d": f"mod_{m1}_{r1}"}],
            shards=["sciences_savoirs"], bases=[], couche="ONTO", horizon="TRES_COURT",
            dom="ARITHMETIQUE_ALGEBRE",
            faits={"variables": [{"nom": var, "type": "int", "min": lo, "max": hi}],
                   "contraintes": [{"type": "mod", "expr": var, "par": m1, "reste": r1},
                                   {"type": "mod", "expr": var, "par": m2, "reste": r2}]},
            obj={"type": goal, "cible": var},
        )
        return q, tr

    if sub == "eq_lin":
        a = rng.choice([i for i in range(-12, 13) if i not in (0, 1, -1)])
        x0 = rng.randint(-15, 15)
        b = rng.randint(-30, 30)
        c = a * x0 + b
        var = rng.choice(["x", "y", "t"])
        b_str = f"+ {b}" if b >= 0 else f"- {-b}"
        q = (f"Solve for {var}: {a}*{var} {b_str} = {c}." if lang == "en"
             else f"{pref}résous l'équation {a}*{var} {b_str} = {c}.")
        tr = mk_trame(
            reg=reg, sil=["◇", "△"], stric=["O1:->"], mode="RIGUEUR_TECHNIQUE",
            cart=f"⟦ REGLE:{a}*{var}{b_str}={c} ⟧ ⟦ ACTION:resoudre({var}) ⟧",
            t9_dom="Math", t9_pat="Invariance", t9_sev="P0", t9_epi="Deterministe", t9_act="Audit",
            mc="TERRE", puce="NPU_OPENVINO_2W", intent="FAST_FACT", ops=["OP_THOT", "OP_HORUS"],
            ancres=[{"s": var, "r": "EGAL_A", "d": "racine_lineaire"}],
            shards=["sciences_savoirs"], bases=[], couche="ONTO", horizon="TRES_COURT",
            dom="ARITHMETIQUE_ALGEBRE",
            faits={"variables": [{"nom": var, "type": "real", "min": None, "max": None}],
                   "contraintes": [{"type": "eq", "gauche": f"{a}*{var} {b_str}", "droite": str(c)}]},
            obj={"type": "resoudre", "cible": var},
        )
        return q, tr

    if sub == "eq_quad":
        r1, r2 = rng.randint(-9, 9), rng.randint(-9, 9)
        b = -(r1 + r2)
        c = r1 * r2
        var = rng.choice(["x", "z"])
        expr = f"{var}**2 + ({b})*{var} + ({c})"
        q = (f"Find all solutions of {expr} = 0." if lang == "en"
             else f"{pref}trouve les racines de {expr} = 0.")
        tr = mk_trame(
            reg=reg, sil=["◇", "△"], stric=["O1:->"], mode="RIGUEUR_TECHNIQUE",
            cart=f"⟦ REGLE:{expr}=0 ⟧ ⟦ ACTION:lister({var}) ⟧",
            t9_dom="Math", t9_pat="Invariance", t9_sev="P0", t9_epi="Deterministe", t9_act="Audit",
            mc="EQUILIBRE", puce="CPU_AVX2_SRE", intent="LOGIC_AUDIT", ops=["OP_THOT"],
            ancres=[{"s": var, "r": "EGAL_A", "d": "racines_quadratiques"}],
            shards=["sciences_savoirs"], bases=[], couche="ONTO", horizon="TRES_COURT",
            dom="ARITHMETIQUE_ALGEBRE",
            faits={"variables": [{"nom": var, "type": "real", "min": None, "max": None}],
                   "contraintes": [{"type": "eq", "gauche": expr, "droite": "0"}]},
            obj={"type": "lister", "cible": var},
        )
        return q, tr

    # systeme_2
    x0, y0 = rng.randint(-8, 8), rng.randint(-8, 8)
    a1, b1 = rng.randint(1, 5), rng.randint(1, 5)
    a2, b2 = rng.randint(1, 5), -rng.randint(1, 5)
    c1, c2 = a1 * x0 + b1 * y0, a2 * x0 + b2 * y0
    q = (f"Solve the system: {a1}*x + {b1}*y = {c1} and {a2}*x + ({b2})*y = {c2}." if lang == "en"
         else f"{pref}résous le système {a1}*x + {b1}*y = {c1} et {a2}*x + ({b2})*y = {c2}.")
    tr = mk_trame(
        reg=reg, sil=["◇", "⌸", "△"], stric=["O1:->", "O5:R0"], mode="RIGUEUR_TECHNIQUE",
        cart=f"⟦ REGLE:{a1}x+{b1}y={c1} | {a2}x+{b2}y={c2} ⟧ ⟦ ACTION:resoudre(x,y) ⟧",
        t9_dom="Math", t9_pat="Invariance", t9_sev="P1", t9_epi="Deterministe", t9_act="Audit",
        mc="EQUILIBRE", puce="CPU_AVX2_SRE", intent="LOGIC_AUDIT", ops=["OP_THOT", "OP_HORUS"],
        ancres=[{"s": "systeme_lineaire", "r": "IMPLIQUE", "d": "solution_xy"}],
        shards=["sciences_savoirs"], bases=[], couche="ONTO", horizon="TRES_COURT",
        dom="ARITHMETIQUE_ALGEBRE",
        faits={"variables": [{"nom": "x", "type": "real", "min": None, "max": None},
                             {"nom": "y", "type": "real", "min": None, "max": None}],
               "contraintes": [{"type": "eq", "gauche": f"{a1}*x + {b1}*y", "droite": str(c1)},
                               {"type": "eq", "gauche": f"{a2}*x + ({b2})*y", "droite": str(c2)}]},
        obj={"type": "resoudre", "cible": "all"},
    )
    return q, tr


def gen_calcul(rng: random.Random, is_eval: bool) -> Tuple[str, Dict]:
    lang = rng.choice(["fr", "en"])
    reg = _pick_reg(rng)
    pref = _prefix_reg(reg, lang, rng)
    op = rng.choice(["deriver", "deriver_pt", "integrer_def", "integrer", "factoriser", "developper", "limite"])
    var = rng.choice(["x", "t"])
    a, b, c = rng.randint(1, 7), rng.randint(-6, 6), rng.randint(-9, 9)
    p = rng.randint(2, 4)

    if op == "deriver":
        expr = f"{a}*{var}**{p} + ({b})*{var} + ({c})"
        q = f"Differentiate {expr} with respect to {var}." if lang == "en" else f"{pref}dérive {expr} par rapport à {var}."
        obj = {"type": "deriver", "ordre": 1}
        faits = {"var": var, "expr": expr}
    elif op == "deriver_pt":
        pt = rng.randint(-4, 5)
        expr = f"{a}*{var}**{p} + ({b})*{var}"
        q = f"Find the derivative of {expr} evaluated at {var} = {pt}." if lang == "en" else f"{pref}quelle est la dérivée de {expr} en {var} = {pt} ?"
        obj = {"type": "deriver", "ordre": 1, "en": pt}
        faits = {"var": var, "expr": expr}
    elif op == "integrer_def":
        lo, hi = rng.randint(0, 3), rng.randint(4, 7)
        expr = f"{a}*{var}**2 + ({b})"
        q = f"Compute the definite integral of {expr} from {lo} to {hi}." if lang == "en" else f"{pref}intègre {expr} de {lo} à {hi}."
        obj = {"type": "integrer", "de": lo, "a": hi}
        faits = {"var": var, "expr": expr}
    elif op == "integrer":
        expr = f"{a}*{var}**{p} + ({b})*{var}"
        q = f"Find the indefinite integral of {expr} d{var}." if lang == "en" else f"{pref}donne une primitive de {expr}."
        obj = {"type": "integrer"}
        faits = {"var": var, "expr": expr}
    elif op == "factoriser":
        r1, r2 = rng.randint(1, 8), rng.randint(1, 8)
        expr = f"{var}**2 - {r1 + r2}*{var} + {r1 * r2}"
        q = f"Factor the polynomial {expr}." if lang == "en" else f"{pref}factorise {expr}."
        obj = {"type": "factoriser"}
        faits = {"var": var, "expr": expr}
    elif op == "developper":
        r1, r2 = rng.randint(-6, 6), rng.randint(-6, 6)
        expr = f"({var} + ({r1}))*({var} + ({r2}))"
        q = f"Expand {expr}." if lang == "en" else f"{pref}développe {expr}."
        obj = {"type": "developper"}
        faits = {"var": var, "expr": expr}
    else:
        expr = rng.choice([f"sin({a}*{var})/{var}", f"({var}**2 - {a**2})/({var} - {a})", f"(1 + {a}/{var})**{var}"])
        vers = 0 if "sin" in expr else (a if "**2" in expr else "oo")
        q = f"Compute the limit of {expr} as {var} approaches {vers}." if lang == "en" else f"{pref}calcule la limite de {expr} quand {var} tend vers {vers}."
        obj = {"type": "limite", "vers": vers}
        faits = {"var": var, "expr": expr}

    tr = mk_trame(
        reg=reg, sil=["◯", "△"], stric=["O1:->"], mode="RIGUEUR_TECHNIQUE",
        cart=f"⟦ ENTITE:{expr} ⟧ ⟦ ACTION:{obj['type']} ⟧",
        t9_dom="Math", t9_pat="Invariance", t9_sev="P1", t9_epi="Deterministe", t9_act="Mutation",
        mc="CIEL", puce="CPU_AVX2_SRE", intent="LOGIC_AUDIT", ops=["OP_THOT"],
        ancres=[{"s": "analyse", "r": "IMPLIQUE", "d": obj["type"]}],
        shards=["sciences_savoirs"], bases=["pilier_02_nist_oeis"], couche="ONTO", horizon="COURT",
        dom="CALCUL_ANALYSE", faits=faits, obj=obj,
    )
    return q, tr


def gen_geometrie(rng: random.Random, is_eval: bool) -> Tuple[str, Dict]:
    lang = rng.choice(["fr", "en"])
    reg = _pick_reg(rng)
    pref = _prefix_reg(reg, lang, rng)
    sub = rng.choice(["affine_ref", "affine_ref", "cercle", "rectangle", "pythagore", "triangle_bh"])

    if sub == "affine_ref":
        # Générer 2 chaînes colinéaires aléatoires avec lettres variées (anti-fuite AIME #2!)
        while True:
            l1, l2, l3 = rng.randint(2, 12), rng.randint(3, 18), rng.randint(2, 10)
            m1, m2, m3 = rng.randint(2, 15), rng.randint(4, 24), rng.randint(3, 14)
            aire_k = rng.choice([24, 36, 48, 60, 72, 96, 120, 144, 180, 240, 300, 360])
            if (l1, l2, l3, m1, m2, m3) == (4, 16, 8, 13, 52, 26):
                continue
            break
        sets = [
            ("P", "Q", "R", "S", "T", "U", "V", "W", "Z"),
            ("O", "A", "B", "C", "D", "E", "F", "X", "Y"),
            ("A", "H", "I", "B", "J", "K", "C", "L", "M"),
        ]
        o, p1, p2, p3, q1, q2, q3, ref1, ref2 = rng.choice(sets)
        poly_k = [p1, p2, q2, q1]
        poly_t = [o, q1, ref2, p3, q3, p2, ref1]
        if lang == "en":
            q = (
                f"On triangle {o}{p3}{q3}, points {o}, {p1}, {p2}, {p3} lie in order on side {o}{p3} with "
                f"{o}{p1}={l1}, {p1}{p2}={l2}, {p2}{p3}={l3}. Points {o}, {q1}, {q2}, {q3} lie in order on side {o}{q3} with "
                f"{o}{q1}={m1}, {q1}{q2}={m2}, {q2}{q3}={m3}. Let {ref1} be the reflection of {p1} through {q1}, "
                f"and {ref2} be the reflection of {q2} through {p2}. Quadrilateral {''.join(poly_k)} has area {aire_k}. "
                f"Find the area of polygon {''.join(poly_t)}."
            )
        else:
            q = (
                f"{pref}dans le triangle {o}{p3}{q3}, les points {o}, {p1}, {p2}, {p3} sont alignés dans cet ordre sur {o}{p3} "
                f"avec {o}{p1}={l1}, {p1}{p2}={l2}, {p2}{p3}={l3}, et {o}, {q1}, {q2}, {q3} sur {o}{q3} avec "
                f"{o}{q1}={m1}, {q1}{q2}={m2}, {q2}{q3}={m3}. {ref1} est la réflexion de {p1} par {q1} et {ref2} la réflexion de {q2} par {p2}. "
                f"L'aire de {''.join(poly_k)} vaut {aire_k}. Trouve l'aire de {''.join(poly_t)}."
            )
        faits = {
            "chaines_colineaires": [
                {"points": [o, p1, p2, p3], "longueurs": [l1, l2, l3]},
                {"points": [o, q1, q2, q3], "longueurs": [m1, m2, m3]},
            ],
            "transformations": [
                {"point": ref1, "type": "reflexion", "de": p1, "par": q1},
                {"point": ref2, "type": "reflexion", "de": q2, "par": p2},
            ],
            "aires_connues": [{"polygone": poly_k, "valeur": aire_k}],
        }
        obj = {"type": "aire", "polygone": poly_t}
        cart = f"⟦ ENTITE:triangle_{o}{p3}{q3} | REGLE:aire({''.join(poly_k)})={aire_k} ⟧ ⟦ ACTION:aire({''.join(poly_t)}) ⟧"
    elif sub == "cercle":
        r = rng.randint(1, 40)
        ot = rng.choice(["aire", "perimetre"])
        q = (f"Find the {'area' if ot=='aire' else 'circumference'} of a circle of radius {r}." if lang == "en"
             else f"{pref}calcule {'l aire' if ot=='aire' else 'le périmètre'} d'un cercle de rayon {r}.")
        faits, obj = {"forme": "cercle", "rayon": r}, {"type": ot}
        cart = f"⟦ ENTITE:cercle(r={r}) ⟧ ⟦ ACTION:{ot} ⟧"
    elif sub == "rectangle":
        L, l = rng.randint(2, 50), rng.randint(2, 50)
        ot = rng.choice(["aire", "perimetre"])
        q = (f"Find the {'area' if ot=='aire' else 'perimeter'} of a rectangle {L} by {l}." if lang == "en"
             else f"{pref}donne {'la surface' if ot=='aire' else 'le périmètre'} d'un rectangle de {L} sur {l}.")
        faits, obj = {"forme": "rectangle", "longueur": L, "largeur": l}, {"type": ot}
        cart = f"⟦ ENTITE:rectangle({L}x{l}) ⟧ ⟦ ACTION:{ot} ⟧"
    elif sub == "pythagore":
        a, b = rng.randint(2, 20), rng.randint(2, 20)
        q = (f"A right triangle has legs {a} and {b}. Find its hypotenuse." if lang == "en"
             else f"{pref}un triangle rectangle a pour côtés {a} et {b}. Quelle est son hypoténuse ?")
        faits, obj = {"forme": "triangle_rectangle", "a": a, "b": b}, {"type": "hypotenuse"}
        cart = f"⟦ ENTITE:triangle_rect({a},{b}) ⟧ ⟦ ACTION:hypotenuse ⟧"
    else:
        b, h = rng.randint(2, 40), rng.randint(2, 40)
        q = (f"Find the area of a triangle with base {b} and height {h}." if lang == "en"
             else f"{pref}calcule l'aire d'un triangle de base {b} et de hauteur {h}.")
        faits, obj = {"forme": "triangle", "base": b, "hauteur": h}, {"type": "aire"}
        cart = f"⟦ ENTITE:triangle(b={b},h={h}) ⟧ ⟦ ACTION:aire ⟧"

    tr = mk_trame(
        reg=reg, sil=["◇", "◯", "△"], stric=["O1:->"], mode="RIGUEUR_TECHNIQUE", cart=cart,
        t9_dom="Math", t9_pat="Invariance", t9_sev="P1", t9_epi="Deterministe", t9_act="Audit",
        mc="TERRE", puce="CPU_AVX2_SRE", intent="LOGIC_AUDIT", ops=["OP_THOT", "OP_HORUS"],
        ancres=[{"s": "geometrie_2d", "r": "IMPLIQUE", "d": obj["type"]}],
        shards=["sciences_savoirs"], bases=[], couche="PHYSIQUE", horizon="TRES_COURT",
        dom="GEOMETRIE_2D", faits=faits, obj=obj,
    )
    return q, tr


def gen_proba_stats(rng: random.Random, is_eval: bool) -> Tuple[str, Dict]:
    lang = rng.choice(["fr", "en"])
    reg = _pick_reg(rng)
    pref = _prefix_reg(reg, lang, rng)
    sub = rng.choice(["comb", "perm", "binom", "bayes", "stats"])
    if sub == "comb":
        n = rng.randint(4, 15)
        k = rng.randint(1, n - 1)
        q = f"How many ways to choose {k} items from {n}?" if lang == "en" else f"{pref}combien de combinaisons C({n},{k}) pour choisir {k} éléments parmi {n} ?"
        faits, obj = {"n": n, "k": k}, {"type": "combinaison"}
    elif sub == "perm":
        n = rng.randint(4, 10)
        k = rng.randint(2, min(5, n))
        q = f"How many ordered arrangements of {k} objects from {n}?" if lang == "en" else f"{pref}combien d'arrangements ordonnés de {k} parmi {n} ?"
        faits, obj = {"n": n, "k": k}, {"type": "arrangement"}
    elif sub == "binom":
        n = rng.randint(3, 8)
        k = rng.randint(0, n)
        p = rng.choice(["1/2", "1/3", "1/4", "1/6", "2/5"])
        q = f"For X ~ Binomial(n={n}, p={p}), find P(X = {k})." if lang == "en" else f"{pref}pour une loi binomiale n={n} et p={p}, quelle est la probabilité d'avoir exactement {k} succès ?"
        faits, obj = {"n": n, "k": k, "p": p}, {"type": "binomiale"}
    elif sub == "bayes":
        pa = rng.choice(["1/10", "1/5", "1/20", "3/10"])
        pba = rng.choice(["4/5", "9/10", "3/4"])
        pbn = rng.choice(["1/10", "1/5", "1/4"])
        q = (f"Given P(A)={pa}, P(B|A)={pba}, and P(B|not A)={pbn}, find P(A|B)." if lang == "en"
             else f"{pref}sachant P(A)={pa}, P(B|A)={pba} et P(B|non A)={pbn}, calcule P(A|B) par Bayes.")
        faits, obj = {"p_a": pa, "p_b_given_a": pba, "p_b_given_not_a": pbn}, {"type": "bayes"}
    else:
        vals = [rng.randint(1, 50) for _ in range(rng.randint(4, 8))]
        ot = rng.choice(["moyenne", "mediane", "variance", "ecart_type"])
        q = (f"Compute the {ot} of the dataset {vals}." if lang == "en"
             else f"{pref}calcule {ot} de la série {vals}.")
        faits, obj = {"donnees": vals}, {"type": ot}

    tr = mk_trame(
        reg=reg, sil=["◇", "□", "△"], stric=["O1:->"], mode="RIGUEUR_TECHNIQUE",
        cart=f"⟦ ENTITE:stats_{obj['type']} ⟧ ⟦ ACTION:{obj['type']} ⟧",
        t9_dom="Math", t9_pat="Attracteur", t9_sev="P1", t9_epi="Falsification", t9_act="Audit",
        mc="EQUILIBRE", puce="CPU_AVX2_SRE", intent="LOGIC_AUDIT", ops=["OP_THOT", "OP_ANUBIS"],
        ancres=[{"s": "probabilite", "r": "IMPLIQUE", "d": obj["type"]}],
        shards=["sciences_savoirs"], bases=[], couche="MESO", horizon="COURT",
        dom="PROBABILITES_STATS", faits=faits, obj=obj,
    )
    return q, tr


def gen_physique(rng: random.Random, is_eval: bool) -> Tuple[str, Dict]:
    lang = rng.choice(["fr", "en"])
    reg = _pick_reg(rng)
    pref = _prefix_reg(reg, lang, rng)
    sub = rng.choice(["coll_2d", "coll_1d", "ohm", "newton", "ec", "cinematique", "lentille", "onde"])

    if sub == "coll_2d":
        sym_v = rng.choice(["v", "u", "v0"])
        if lang == "en":
            q = rng.choice([
                f"Two identical spheres rest touching on a smooth surface. A third identical sphere hits their midpoint perpendicularly at speed {sym_v} in a simultaneous frictionless elastic collision. Find its final velocity.",
                f"A puck of speed {sym_v} strikes perpendicularly the midpoint of two identical resting pucks in contact, zero friction, perfectly elastic simultaneous impact. What is the projectile's final velocity?",
            ])
        else:
            q = rng.choice([
                f"{pref}trois rondelles identiques sont sur une glace sans friction. Deux se touchent au repos, et la troisième fonce perpendiculairement vers leur milieu à vitesse {sym_v} (choc élastique simultané). Quelle est la vitesse finale de la troisième ?",
                f"{pref}deux billes identiques sont collées et immobiles. Une troisième bille identique les frappe simultanément en plein milieu à vitesse {sym_v}, sans frottement, choc élastique. Vitesse finale du projectile ?",
            ])
        faits = {
            "type_systeme": "collision_disques_2d",
            "corps": [
                {"id": 1, "masse": "m", "rayon": "R", "etat": "repos", "vitesse_initiale": "0", "contact_avec": [2]},
                {"id": 2, "masse": "m", "rayon": "R", "etat": "repos", "vitesse_initiale": "0", "contact_avec": [1]},
                {"id": 3, "masse": "m", "rayon": "R", "etat": "mobile", "vitesse_initiale": sym_v, "contact_avec": []},
            ],
            "elastique": True, "friction": False, "simultanee": True, "equations": [],
        }
        obj = {"type": "vitesse_finale", "cible": 3}
    elif sub == "coll_1d":
        m1, m2 = rng.randint(1, 10), rng.randint(1, 10)
        v1 = rng.randint(2, 20)
        q = (f"A {m1} kg mass moving at {v1} m/s collides elastically head-on with a stationary {m2} kg mass. Find the final velocity of the first mass." if lang == "en"
             else f"{pref}une masse de {m1} kg à {v1} m/s frappe de face (choc élastique 1D) une masse de {m2} kg au repos. Vitesse finale de la première masse ?")
        faits = {
            "type_systeme": "collision_1d",
            "corps": [
                {"id": 1, "masse": str(m1), "rayon": "R", "etat": "mobile", "vitesse_initiale": str(v1), "contact_avec": []},
                {"id": 2, "masse": str(m2), "rayon": "R", "etat": "repos", "vitesse_initiale": "0", "contact_avec": []},
            ],
            "elastique": True, "friction": False, "simultanee": True, "equations": [],
        }
        obj = {"type": "vitesse_finale", "cible": 1}
    elif sub == "ohm":
        I, R = rng.randint(1, 12), rng.randint(2, 50)
        V = I * R
        ask = rng.choice(["V", "I", "R"])
        if ask == "V":
            q = f"Current I={I} A flows through R={R} ohms. Find voltage V." if lang == "en" else f"{pref}un courant de {I} A passe dans une résistance de {R} ohms. Quelle est la tension V ?"
            faits, obj = {"type_systeme": "ohm", "valeurs": {"I": I, "R": R}}, {"type": "resoudre", "cible": "V"}
        elif ask == "I":
            q = f"Voltage V={V} V across R={R} ohms. Find current I." if lang == "en" else f"{pref}avec {V} V aux bornes de {R} ohms, quel est le courant I ?"
            faits, obj = {"type_systeme": "ohm", "valeurs": {"V": V, "R": R}}, {"type": "resoudre", "cible": "I"}
        else:
            q = f"Voltage V={V} V produces current I={I} A. Find resistance R." if lang == "en" else f"{pref}{V} V donnent {I} A : quelle est la résistance R ?"
            faits, obj = {"type_systeme": "ohm", "valeurs": {"V": V, "I": I}}, {"type": "resoudre", "cible": "R"}
    elif sub == "newton":
        m, a = rng.randint(1, 50), rng.randint(1, 15)
        q = f"A {m} kg block accelerates at {a} m/s^2. Find net force F." if lang == "en" else f"{pref}un bloc de {m} kg accélère à {a} m/s². Quelle est la force F ?"
        faits, obj = {"type_systeme": "newton", "valeurs": {"m": m, "a": a}}, {"type": "resoudre", "cible": "F"}
    elif sub == "ec":
        m, v = rng.randint(1, 20) * 2, rng.randint(1, 20)
        q = f"Find kinetic energy of a {m} kg object moving at {v} m/s." if lang == "en" else f"{pref}calcule l'énergie cinétique d'un objet de {m} kg à {v} m/s."
        faits, obj = {"type_systeme": "energie_cinetique", "valeurs": {"m": m, "v": v}}, {"type": "resoudre", "cible": "Ec"}
    elif sub == "cinematique":
        v0, a, t = rng.randint(0, 10), rng.randint(1, 8), rng.randint(1, 10)
        q = f"An object starts at v0={v0} m/s with acceleration a={a} m/s^2 for t={t} s. Find final speed vf." if lang == "en" else f"{pref}un char part à v0={v0} m/s et accélère à a={a} m/s² pendant {t} s. Vitesse finale vf ?"
        faits, obj = {"type_systeme": "cinematique_v", "valeurs": {"v0": v0, "a": a, "t": t}}, {"type": "resoudre", "cible": "vf"}
    elif sub == "lentille":
        f, do = rng.randint(5, 20), rng.randint(25, 60)
        q = f"A thin lens has focal length f={f} cm and object distance do={do} cm. Find image distance di." if lang == "en" else f"{pref}une lentille mince de focale f={f} cm a un objet à do={do} cm. Trouve di."
        faits, obj = {"type_systeme": "lentille_mince", "valeurs": {"f": f, "do": do}}, {"type": "resoudre", "cible": "di"}
    else:
        f, lam = rng.randint(2, 50), rng.randint(1, 10)
        q = f"A wave has frequency f={f} Hz and wavelength {lam} m. Find wave speed v." if lang == "en" else f"{pref}une onde a une fréquence f={f} Hz et une longueur d'onde {lam} m. Vitesse v ?"
        faits, obj = {"type_systeme": "onde", "valeurs": {"f": f, "lam": lam}}, {"type": "resoudre", "cible": "v"}

    tr = mk_trame(
        reg=reg, sil=["◇", "△", "◯"], stric=["O1:->", "O6:RESTITUTION"], mode="RIGUEUR_TECHNIQUE",
        cart=f"⟦ CONTEXTE:{faits['type_systeme']} ⟧ ⟦ ACTION:{obj['type']}({obj['cible']}) ⟧",
        t9_dom="Energie", t9_pat="Invariance", t9_sev="P1", t9_epi="Deterministe", t9_act="Audit",
        mc="TERRE", puce="CPU_AVX2_SRE", intent="LOGIC_AUDIT", ops=["OP_PROMETHEE", "OP_HORUS"],
        ancres=[{"s": faits["type_systeme"], "r": "IMPLIQUE", "d": str(obj["cible"])}],
        shards=["physique_logique", "sciences_savoirs"], bases=["pilier_02_nist_oeis"], couche="PHYSIQUE", horizon="TRES_COURT",
        dom="PHYSIQUE_MECANIQUE", faits=faits, obj=obj, cle="TRANSMUTATION",
    )
    return q, tr


def gen_qsim(rng: random.Random, is_eval: bool) -> Tuple[str, Dict]:
    lang = rng.choice(["fr", "en"])
    reg = _pick_reg(rng)
    pref = _prefix_reg(reg, lang, rng)
    sub = rng.choice(["vecteur", "poids", "monotonie"])
    if sub == "vecteur":
        d1, d2 = rng.randint(1, 20), rng.randint(1, 20)
        dir1, dir2 = rng.choice(["N", "S"]), rng.choice(["E", "W"])
        q = f"Walk {d1} m {dir1} then {d2} m {dir2}. Find net displacement." if lang == "en" else f"{pref}je marche {d1} m vers {dir1} puis {d2} m vers {dir2}. Quel est le déplacement résultant ?"
        faits, obj = {"pas": [{"dir": dir1, "dist": d1}, {"dir": dir2, "dist": d2}]}, {"type": "deplacement"}
    elif sub == "poids":
        m = rng.randint(5, 120)
        astre = rng.choice(["terre", "lune", "mars", "espace"])
        q = f"What is the weight of a {m} kg mass on {astre}?" if lang == "en" else f"{pref}combien pèse une masse de {m} kg sur {astre} ?"
        faits, obj = {"masse_kg": m, "astre": astre}, {"type": "poids"}
    else:
        vi = rng.choice(["+", "-"])
        rels = [rng.choice(["M+", "M-"]) for _ in range(rng.randint(2, 3))]
        q = f"Initial change is {vi}, through qualitative relations {rels}. What is the final trend?" if lang == "en" else f"{pref}variation initiale {vi}, chaîne qualitative {rels} : tendance finale ?"
        faits, obj = {"variation_initiale": vi, "relations": rels}, {"type": "monotonie"}

    tr = mk_trame(
        reg=reg, sil=["◇", "◯"], stric=["O1:->"], mode="STANDARD",
        cart=f"⟦ CONTEXTE:qsim_{obj['type']} ⟧ ⟦ ACTION:{obj['type']} ⟧",
        t9_dom="Energie", t9_pat="Dissipation", t9_sev="P0", t9_epi="Phenomenologie", t9_act="Veille",
        mc="TERRE", puce="NPU_OPENVINO_2W", intent="FAST_FACT", ops=["OP_PROMETHEE"],
        ancres=[{"s": "qsim", "r": "CAUSE", "d": obj["type"]}],
        shards=["physique_logique"], bases=[], couche="PHYSIQUE", horizon="TRES_COURT",
        dom="PHYSIQUE_QUALITATIVE_QSIM", faits=faits, obj=obj,
    )
    return q, tr


def gen_chimie(rng: random.Random, is_eval: bool) -> Tuple[str, Dict]:
    lang = rng.choice(["fr", "en"])
    reg = _pick_reg(rng)
    pref = _prefix_reg(reg, lang, rng)
    sub = rng.choice(["equilibre", "masse_molaire", "ph"])
    if sub == "equilibre":
        eq = rng.choice([
            "2H2 + O2 -> 2H2O", "H2 + O2 -> H2O", "CH4 + 2O2 -> CO2 + 2H2O",
            "N2 + 3H2 -> 2NH3", "2Fe + 3Cl2 -> 2FeCl3", "CaCO3 -> CaO + CO2",
            "2Na + Cl2 -> 2NaCl", "Fe + O2 -> Fe2O3", "2H2O2 -> 2H2O + O2",
        ])
        q = f"Is the chemical equation {eq} balanced?" if lang == "en" else f"{pref}est-ce que l'équation chimique {eq} est équilibrée ?"
        faits, obj = {"equation": eq}, {"type": "verifier_equilibre"}
    elif sub == "masse_molaire":
        form = rng.choice(["H2O", "CO2", "NaCl", "CH4", "NH3", "H2SO4", "C6H12O6", "CaCO3", "O2", "HCl"])
        q = f"Compute the molar mass of {form}." if lang == "en" else f"{pref}calcule la masse molaire de {form}."
        faits, obj = {"formule": form}, {"type": "masse_molaire"}
    else:
        exp = rng.randint(1, 13)
        conc = f"1e-{exp}"
        q = f"Find the pH of a solution with [H+] = {conc} M." if lang == "en" else f"{pref}quel est le pH d'une solution de concentration [H+] = {conc} M ?"
        faits, obj = {"conc_h": conc}, {"type": "ph"}

    tr = mk_trame(
        reg=reg, sil=["◇", "□", "△"], stric=["O6:RESTITUTION"], mode="RIGUEUR_TECHNIQUE",
        cart=f"⟦ ENTITE:chimie_{obj['type']} ⟧ ⟦ ACTION:{obj['type']} ⟧",
        t9_dom="Energie", t9_pat="Invariance", t9_sev="P1", t9_epi="Deterministe", t9_act="Audit",
        mc="TERRE", puce="CPU_AVX2_SRE", intent="LOGIC_AUDIT", ops=["OP_PROMETHEE", "OP_HORUS"],
        ancres=[{"s": "chimie", "r": "EGAL_A", "d": "conservation_atomique"}],
        shards=["sciences_savoirs", "physique_logique"], bases=["pilier_02_nist_oeis"], couche="PHYSIQUE", horizon="TRES_COURT",
        dom="CHIMIE_STOICHIOMETRIE", faits=faits, obj=obj, cle="TRANSMUTATION",
    )
    return q, tr


def gen_bio(rng: random.Random, is_eval: bool) -> Tuple[str, Dict]:
    lang = rng.choice(["fr", "en"])
    reg = _pick_reg(rng)
    pref = _prefix_reg(reg, lang, rng)
    sub = rng.choice(["chargaff", "complement", "arnm", "abo"])
    if sub == "chargaff":
        b1 = rng.choice(["A", "T", "C", "G"])
        b2 = rng.choice([b for b in "ATCG" if b != b1])
        pct = rng.randint(10, 40)
        q = f"In a DNA sample with {pct}% {b1}, what is the percentage of {b2}?" if lang == "en" else f"{pref}dans un ADN contenant {pct}% de base {b1}, quel est le pourcentage de {b2} ?"
        faits, obj = {"base": b1, "pourcent": pct}, {"type": "chargaff", "cible": b2}
    elif sub == "complement":
        seq = "".join(rng.choice("ATCG") for _ in range(rng.randint(6, 12)))
        q = f"Find the complementary DNA strand of {seq}." if lang == "en" else f"{pref}donne le brin d'ADN complémentaire de {seq}."
        faits, obj = {"sequence": seq}, {"type": "complement_adn"}
    elif sub == "arnm":
        seq = "".join(rng.choice("ATCG") for _ in range(rng.randint(6, 12)))
        q = f"Transcribe the DNA template strand {seq} into mRNA." if lang == "en" else f"{pref}transcris le brin matrice d'ADN {seq} en ARNm."
        faits, obj = {"sequence": seq, "brin_matrice": True}, {"type": "transcrire_arnm"}
    else:
        p1, p2 = rng.choice(["AA", "AO", "BB", "BO", "AB", "OO"]), rng.choice(["AA", "AO", "BB", "BO", "AB", "OO"])
        q = f"Parents have ABO genotypes {p1} and {p2}. Find offspring blood type ratios." if lang == "en" else f"{pref}deux parents ont les génotypes ABO {p1} et {p2}. Quels groupes sanguins sont possibles ?"
        faits, obj = {"parent1": p1, "parent2": p2}, {"type": "abo"}

    tr = mk_trame(
        reg=reg, sil=["◇", "△"], stric=["O1:->"], mode="RIGUEUR_TECHNIQUE",
        cart=f"⟦ ENTITE:bio_{obj['type']} ⟧ ⟦ ACTION:{obj['type']} ⟧",
        t9_dom="Conscience", t9_pat="Invariance", t9_sev="P1", t9_epi="Deterministe", t9_act="Audit",
        mc="TERRE", puce="NPU_OPENVINO_2W", intent="FAST_FACT", ops=["OP_ANIMA", "OP_THOT"],
        ancres=[{"s": "adn", "r": "IMPLIQUE", "d": obj["type"]}],
        shards=["sciences_savoirs", "physique_logique"], bases=[], couche="MICRO", horizon="COURT",
        dom="BIOLOGIE_GENETIQUE", faits=faits, obj=obj, echelle="E4A_LEVIN_MORPHOGENESE", cle="REGENERATION",
    )
    return q, tr


def gen_cs(rng: random.Random, is_eval: bool) -> Tuple[str, Dict]:
    lang = rng.choice(["fr", "en"])
    reg = _pick_reg(rng)
    pref = _prefix_reg(reg, lang, rng)
    sub = rng.choice(["conv", "bitwise", "comp2"])
    if sub == "conv":
        n = rng.randint(5, 511)
        b_de, b_vers = rng.choice([(10, 2), (10, 16), (2, 10), (16, 10), (2, 16), (10, 8)])
        val_s = {10: str(n), 2: bin(n)[2:], 16: hex(n)[2:].upper()}[b_de]
        q = f"Convert {val_s} from base {b_de} to base {b_vers}." if lang == "en" else f"{pref}convertis {val_s} de la base {b_de} vers la base {b_vers}."
        faits, obj = {"valeur": val_s, "base_de": b_de, "base_vers": b_vers}, {"type": "convertir_base"}
    elif sub == "bitwise":
        a, b = rng.randint(0, 255), rng.randint(0, 255)
        op = rng.choice(["AND", "OR", "XOR"])
        q = f"Compute bitwise {a} {op} {b}." if lang == "en" else f"{pref}calcule l'opération bit-à-bit {a} {op} {b}."
        faits, obj = {"a": a, "b": b, "op": op}, {"type": "bitwise"}
    else:
        n = -rng.randint(1, 120)
        q = f"Write {n} in 8-bit two's complement binary." if lang == "en" else f"{pref}écris {n} en complément à 2 sur 8 bits."
        faits, obj = {"valeur": n, "bits": 8}, {"type": "complement_2"}

    tr = mk_trame(
        reg=reg, sil=["◇", "◯"], stric=["O1:->"], mode="RIGUEUR_TECHNIQUE",
        cart=f"⟦ ENTITE:cs_{obj['type']} ⟧ ⟦ ACTION:{obj['type']} ⟧",
        t9_dom="Silicium", t9_pat="Invariance", t9_sev="P0", t9_epi="Deterministe", t9_act="Mutation",
        mc="TERRE", puce="NPU_OPENVINO_2W", intent="FAST_FACT", ops=["OP_THOT", "OP_MUNIN"],
        ancres=[{"s": "binaire", "r": "EGAL_A", "d": obj["type"]}],
        shards=["code_ast", "sciences_savoirs"], bases=[], couche="PHYSIQUE", horizon="TRES_COURT",
        dom="INFORMATIQUE_CS", faits=faits, obj=obj, echelle="E2_CRISTAL_ALIX",
    )
    return q, tr


def gen_logique_prop(rng: random.Random, is_eval: bool) -> Tuple[str, Dict]:
    lang = rng.choice(["fr", "en"])
    reg = _pick_reg(rng)
    pref = _prefix_reg(reg, lang, rng)
    if rng.random() < 0.6:
        A, B, C = rng.sample(["Glouze", "Vrak", "Zorg", "Borp", "Klin", "Drax", "Melo", "Tarn", "Solv", "Nyx", "Mammifere", "Oiseau", "Reptile", "Robot", "Cristal"], 3)
        ent = rng.choice(["Alpha", "Beta", "Rex", "K-1", "Omega"])
        mode_s = rng.choice(["aucun", "chaine"])
        if mode_s == "aucun":
            q = (f"If all {A} are {B}, and no {B} is {C}, and {ent} is a {A}, can {ent} be a {C}?" if lang == "en"
                 else f"{pref}si tous les {A} sont des {B} et qu'aucun {B} n'est un {C}, sachant que {ent} est un {A}, est-ce que {ent} peut être un {C} ?")
            faits = {"tout": [[A, B]], "aucun": [[B, C]], "entite": ent, "entite_classe": A}
            stric = ["O1:->", "O2:NON", "O3:TOUT"]
            cart = f"⟦ CONTEXTE:TOUT({A})->{B} | AUCUN({B})->{C} | ENTITE:{ent}->{A} ⟧ ⟦ QUESTION:{ent}->{C}? ⟧"
        else:
            q = (f"All {A} are {B} and all {B} are {C}. {ent} is a {A}. Is {ent} a {C}?" if lang == "en"
                 else f"{pref}tous les {A} sont des {B} et tous les {B} sont des {C}. {ent} est un {A}. Donc {ent} est-il un {C} ?")
            faits = {"tout": [[A, B], [B, C]], "aucun": [], "entite": ent, "entite_classe": A}
            stric = ["O1:->", "O3:TOUT"]
            cart = f"⟦ CONTEXTE:TOUT({A})->{B} | TOUT({B})->{C} | ENTITE:{ent}->{A} ⟧ ⟦ QUESTION:{ent}->{C}? ⟧"
        obj = {"type": "syllogisme", "cible_classe": C}
    else:
        form, ot = rng.choice([
            ("(A -> B) -> ((NOT B) -> (NOT A))", "tautologie"),
            ("A OR (NOT A)", "tautologie"),
            ("A AND (NOT A)", "satisfiable"),
            ("(A AND B) -> A", "tautologie"),
            ("(A -> B) AND A AND (NOT B)", "satisfiable"),
            ("(A OR B) AND (NOT A)", "satisfiable"),
            ("((A -> B) AND (B -> C)) -> (A -> C)", "tautologie"),
        ])
        q = f"Check if {form} is {ot}." if lang == "en" else f"{pref}vérifie si la formule {form} est une {ot}."
        faits, obj = {"formule": form}, {"type": ot}
        stric = ["O1:->", "O2:NON"]
        cart = f"⟦ REGLE:{form} ⟧ ⟦ ACTION:{ot} ⟧"

    tr = mk_trame(
        reg=reg, sil=["△", "□", "⌸"], stric=stric, mode="RIGUEUR_TECHNIQUE", cart=cart,
        t9_dom="Math", t9_pat="Invariance", t9_sev="P1", t9_epi="Falsification", t9_act="Audit",
        mc="EQUILIBRE", puce="CPU_AVX2_SRE", intent="LOGIC_AUDIT", ops=["OP_HORUS", "OP_THOT"],
        ancres=[{"s": "logique", "r": "IMPLIQUE", "d": obj["type"]}],
        shards=["physique_logique"], bases=["pilier_17_manuels_logique"], couche="ONTO", horizon="TRES_COURT",
        dom="LOGIQUE_PROPOSITIONNELLE", faits=faits, obj=obj, cle="FRONTIERE",
    )
    return q, tr


def gen_lmh_v3(rng: random.Random, is_eval: bool) -> Tuple[str, Dict]:
    # Couvre les règles canoniques LMH v3.0 Rimouski (R1-R26, Forces, Modaux, Hedges, Temporal, Épistémique)
    cases = [
        ("POPULAIRE", "J'ai la chienne ce soir.", {"force": "Assert", "operateur": "StatePred", "agent": "je", "predicat": "peur", "intensite": "forte", "modal": None, "hedge": None, "temps": "tc"}),
        ("POPULAIRE", "J'suis pogné pour finir cette job-là.", {"force": "Assert", "operateur": "EventPred", "agent": "je", "predicat": "finir", "intensite": "neutre", "modal": "contrainte", "hedge": None, "temps": "t_futur"}),
        ("COURANT", "Faut que je parte tout de suite.", {"force": "Assert", "operateur": "EventPred", "agent": "je", "predicat": "partir", "intensite": "neutre", "modal": "obligation", "hedge": None, "temps": "t_futur"}),
        ("POPULAIRE", "Tu viens-tu à l'atelier ?", {"force": "Quest", "operateur": "EventPred", "agent": "tu", "predicat": "venir", "intensite": "neutre", "modal": None, "hedge": None, "temps": "t_futur"}),
        ("COURANT", "Ferme la porte s'il te plaît.", {"force": "Imp", "operateur": "EventPred", "agent": "tu", "predicat": "fermer", "intensite": "neutre", "modal": None, "hedge": None, "temps": "t_futur"}),
        ("COURANT", "Je te promets que je vais vérifier le code.", {"force": "Performe", "perf_kind": "Promesse", "operateur": "EventPred", "agent": "je", "predicat": "verifier", "intensite": "neutre", "modal": None, "hedge": None, "temps": "tc"}),
        ("POPULAIRE", "J'avais peur hier, mais là j'ai pu peur.", {"force": "Assert", "operateur": "Changement", "agent": "je", "predicat": "peur", "intensite": "neutre", "modal": None, "hedge": None, "temps": "t1_t2"}),
        ("COURANT", "Je pense que tu crois que je me trompe.", {"force": "Assert", "operateur": "Believe", "agent": "je", "predicat": "Believe(tu, tromper)", "intensite": "neutre", "modal": "doxastique", "hedge": None, "temps": "tc"}),
        ("SOUTENU", "Alix sait que le noyau est vérifié.", {"force": "Assert", "operateur": "Know", "agent": "alix", "predicat": "verifie", "intensite": "neutre", "modal": "epistemique", "hedge": None, "temps": "tc"}),
        ("POPULAIRE", "Ça tiraille entre les deux choix.", {"force": "Assert", "operateur": "Tension", "agent": "je", "predicat": "dilemme", "intensite": "forte", "modal": None, "hedge": None, "temps": "tc"}),
        ("COURANT", "J'suis pas mal fatigué à soir.", {"force": "Assert", "operateur": "GradedPred", "agent": "je", "predicat": "fatigue", "intensite": "neutre", "modal": None, "hedge": "pas_mal", "temps": "tc"}),
        ("POPULAIRE", "Y'a ben ben de la neige dehors.", {"force": "Assert", "operateur": "GradedPred", "agent": "monde", "predicat": "neige", "intensite": "forte", "modal": None, "hedge": "ben_ben", "temps": "tc"}),
        ("COURANT", "Y'a huit chances sur dix que ça passe.", {"force": "Assert", "operateur": "Prob", "agent": "monde", "predicat": "reussir", "prob": 0.8, "modal": "epistemique", "hedge": None, "temps": "tc"}),
        ("COURANT", "J'attends jusqu'à temps que le test finisse.", {"force": "Assert", "operateur": "Until", "agent": "je", "predicat": "attendre", "modal": None, "hedge": None, "temps": "t1_t2"}),
        ("COURANT", "Je code depuis que le soleil est couché.", {"force": "Assert", "operateur": "Depuis", "agent": "je", "predicat": "coder", "modal": None, "hedge": None, "temps": "t1_t2"}),
        ("COURANT", "Je suis un peu inquiet, mais confiant.", {"force": "Assert", "operateur": "Mais", "agent": "je", "predicat": "inquiet_vs_confiant", "modal": None, "hedge": "un_peu", "temps": "tc"}),
        ("POPULAIRE", "J'suis à moitié convaincu de c't'affaire-là.", {"force": "Assert", "operateur": "GradedPred", "agent": "je", "predicat": "convaincu", "modal": None, "hedge": "a_moitie", "temps": "tc"}),
        ("COURANT", "C'est vraiment solide comme architecture.", {"force": "Assert", "operateur": "GradedPred", "agent": "systeme", "predicat": "solide", "modal": None, "hedge": "vraiment", "temps": "tc"}),
        ("POPULAIRE", "C'est trop long à calculer de même.", {"force": "Assert", "operateur": "GradedPred", "agent": "calcul", "predicat": "long", "modal": None, "hedge": "trop", "temps": "tc"}),
        ("SOUTENU", "Je jure solennellement de ne jamais maquiller un résultat.", {"force": "Performe", "perf_kind": "Serment", "operateur": "EventPred", "agent": "je", "predicat": "honnetete", "modal": None, "hedge": None, "temps": "tc"}),
        ("COURANT", "Je m'excuse d'avoir oublié ce fil-là.", {"force": "Performe", "perf_kind": "Excuse", "operateur": "EventPred", "agent": "je", "predicat": "oublier", "modal": None, "hedge": None, "temps": "tc"}),
        ("POPULAIRE", "Je te gage vingt piasses que ça passe 5 sur 5.", {"force": "Performe", "perf_kind": "Gage", "operateur": "EventPred", "agent": "je", "predicat": "reussir", "modal": None, "hedge": None, "temps": "tc"}),
        ("POPULAIRE", "Si tu mens encore, je ferme le serveur.", {"force": "Performe", "perf_kind": "Menace", "operateur": "EventPred", "agent": "je", "predicat": "fermer_serveur", "modal": None, "hedge": None, "temps": "tc"}),
    ]
    reg, phrase, f_base = rng.choice(cases)
    faits = dict(f_base)
    faits["formule_texte"] = phrase
    intro = rng.choice(["Compile en LMH : ", "Analyse LMH v3 : ", "Encode dans le langage mathématique humain : ", "lmh: ", "Vérifie le typage LMH de : "])
    q = f"{intro}« {phrase} »"
    tr = mk_trame(
        reg=reg, sil=["◇", "⌒", "□"], stric=["O4:Δcog"] if faits["operateur"] in ("Tension", "Mais") else ["O1:->"],
        mode="RIGUEUR_TECHNIQUE",
        cart=f"⟦ ENTITE:{faits['agent']} | REGLE:LMH({faits['force']},{faits['operateur']}) ⟧ ⟦ ACTION:typecheck_T1_T21 ⟧",
        t9_dom="Langage", t9_pat="Invariance", t9_sev="P1", t9_epi="Deterministe", t9_act="Scellement",
        mc="EQUILIBRE", puce="CPU_AVX2_SRE", intent="LOGIC_AUDIT", ops=["OP_ORION", "OP_HORUS"],
        ancres=[{"s": "lmh_v3", "r": "EST_UN", "d": faits["operateur"].lower()}],
        shards=["lexique_fr_en", "fr_nominal"], bases=["pilier_16_wordnet_lesk"], couche="ONTO", horizon="TRES_COURT",
        dom="LOGIQUE_LMH", faits=faits, obj={"type": "compiler_verifier"}, cle="CONNEXION",
    )
    return q, tr


def gen_smt(rng: random.Random, is_eval: bool) -> Tuple[str, Dict]:
    lang = rng.choice(["fr", "en"])
    reg = _pick_reg(rng)
    pref = _prefix_reg(reg, lang, rng)
    sub = rng.choice(["reines", "ord", "color", "incomp"])
    if sub == "reines":
        n = rng.randint(4, 14)
        txt = f"{n}-reines"
        q = f"Solve the {n}-queens problem with SAT." if lang == "en" else f"{pref}résous le problème des {n} reines avec Hadès."
    elif sub == "ord":
        d = rng.randint(2, 6)
        mx = rng.randint(d + 3, d + 12)
        txt = f"T1 finit au moins {d}h avant T2, echeance max {mx}h"
        q = f"Schedule T1 at least {d}h before T2 with deadline {mx}h." if lang == "en" else f"{pref}ordonnance T1 au moins {d}h avant T2, échéance max {mx}h."
    elif sub == "color":
        k = rng.randint(3, 5)
        txt = f"coloriage graphe {k}-chromatique A-B, B-C, A-C"
        q = f"Can triangle graph A-B-C be {k}-colored?" if lang == "en" else f"{pref}peut-on colorier le graphe A-B-C en {k} couleurs ?"
    else:
        txt = "M1 incompatible avec M2, si M3 alors M2, M3 vrai"
        q = f"M1 conflicts with M2, M3 implies M2, M3 is true. Satisfiable?" if lang == "en" else f"{pref}M1 incompatible avec M2, si M3 alors M2, et M3 est actif. Est-ce satisfaisable ?"

    tr = mk_trame(
        reg=reg, sil=["⌸", "□", "⟫"], stric=["O2:NON", "O3:TOUT"], mode="RIGUEUR_TECHNIQUE",
        cart=f"⟦ REGLE:SMT({sub}) ⟧ ⟦ ACTION:sat ⟧",
        t9_dom="Math", t9_pat="Attracteur", t9_sev="P1", t9_epi="Falsification", t9_act="Audit",
        mc="TERRE", puce="CPU_AVX2_SRE", intent="LOGIC_AUDIT", ops=["OP_HORUS", "OP_ZEUS"],
        ancres=[{"s": "hades_smt", "r": "IMPLIQUE", "d": sub}],
        shards=["physique_logique"], bases=["pilier_17_manuels_logique"], couche="MESO", horizon="COURT",
        dom="CONTRAINTES_SMT", faits={"texte_contraintes": txt}, obj={"type": "sat"}, cle="FRONTIERE",
    )
    return q, tr


def gen_lp(rng: random.Random, is_eval: bool) -> Tuple[str, Dict]:
    lang = rng.choice(["fr", "en"])
    reg = _pick_reg(rng)
    pref = _prefix_reg(reg, lang, rng)
    c1, c2 = rng.randint(10, 80), rng.randint(10, 80)
    a1, b1, r1 = rng.randint(1, 4), rng.randint(1, 4), rng.randint(40, 200)
    a2, b2, r2 = rng.randint(1, 4), rng.randint(1, 4), rng.randint(40, 200)
    sens = rng.choice(["max", "max", "min"])
    if lang == "en":
        q = f"{'Maximize' if sens=='max' else 'Minimize'} {c1}*x + {c2}*y subject to {a1}*x + {b1}*y <= {r1} and {a2}*x + {b2}*y <= {r2}."
    else:
        q = f"{pref}{'maximise' if sens=='max' else 'minimise'} {c1}*x + {c2}*y sous {a1}*x + {b1}*y <= {r1} et {a2}*x + {b2}*y <= {r2}."
    tr = mk_trame(
        reg=reg, sil=["⌸", "⟫", "△"], stric=["O1:->", "O5:R0"], mode="RIGUEUR_TECHNIQUE",
        cart=f"⟦ REGLE:{a1}x+{b1}y<={r1} | {a2}x+{b2}y<={r2} ⟧ ⟦ ACTION:{sens}({c1}x+{c2}y) ⟧",
        t9_dom="Math", t9_pat="Attracteur", t9_sev="P1", t9_epi="Deterministe", t9_act="Declenchement",
        mc="TERRE", puce="CPU_AVX2_SRE", intent="LOGIC_AUDIT", ops=["OP_ODIN", "OP_ZEUS"],
        ancres=[{"s": "simplexe", "r": "SERT_A", "d": "optimisation_lineaire"}],
        shards=["sciences_savoirs"], bases=[], couche="MACRO", horizon="MOYEN",
        dom="OPTIMISATION_LP",
        faits={"variables": ["x", "y"], "contraintes": [f"{a1}*x + {b1}*y <= {r1}", f"{a2}*x + {b2}*y <= {r2}"], "sens": sens, "fonction": f"{c1}*x + {c2}*y"},
        obj={"type": "optimiser"}, cle="EQUILIBRE",
    )
    return q, tr


def gen_causalite(rng: random.Random, is_eval: bool, real_facts: List[Tuple[str, str, str]]) -> Tuple[str, Dict]:
    lang = rng.choice(["fr", "en"])
    reg = _pick_reg(rng)
    pref = _prefix_reg(reg, lang, rng)
    s, rel, o = rng.choice(real_facts)
    mode = rng.choice(["chaine", "causes"])
    if mode == "chaine":
        q = (f"Find the causal chain from {s} to {o}." if lang == "en"
             else f"{pref}trouve la chaîne causale entre {s} et {o}.")
        faits = {"source": s, "cible": o, "texte": f"{s} -> {o}"}
        obj = {"type": "chaine"}
        ancres = [{"s": s, "r": "CAUSE", "d": o}]
    else:
        q = (f"What are the root causes of {o}?" if lang == "en"
             else f"{pref}remonte aux causes profondes de {o}.")
        faits = {"source": o, "texte": o}
        obj = {"type": "causes"}
        ancres = [{"s": o, "r": "EFFET_DE", "d": s}]
    tr = mk_trame(
        reg=reg, sil=["◇", "◯", "⟫"], stric=["O1:->"], mode="STANDARD",
        cart=f"⟦ ENTITE:{s}->{o} ⟧ ⟦ ACTION:{mode} ⟧",
        t9_dom="Conscience", t9_pat="Attracteur", t9_sev="P1", t9_epi="Falsification", t9_act="Audit",
        mc="EQUILIBRE", puce="CPU_AVX2_SRE", intent="LOGIC_AUDIT", ops=["OP_THOT", "OP_CELTOK"],
        ancres=ancres, shards=["causal_fr", "atomic2020_causal"], bases=["backend_causal_v10"],
        couche="MESO", horizon="MOYEN", dom="CAUSALITE_SIGNEE", faits=faits, obj=obj, cle="CONNEXION",
    )
    return q, tr


def gen_lucifer(rng: random.Random, is_eval: bool) -> Tuple[str, Dict]:
    reg = _pick_reg(rng)
    samples = [
        ("Cette théorie marginale a été réfutée par le consensus scientifique majoritaire.", ["D1_EXCLUSION_ACADEMIQUE", "D2_PATHOLOGISATION"]),
        ("Les autorités ont déréférencé et banni des plateformes ce chercheur, le traitant de complotiste.", ["D2_PATHOLOGISATION", "D3_PRESSION_LEGALE_ORDINALE", "D5_CAPTURE_ALGORITHMIQUE"]),
        ("This fringe claim was debunked as pseudoscience and misinformation by fact-checking.", ["D1_EXCLUSION_ACADEMIQUE", "D2_PATHOLOGISATION", "D4_DISSOLUTION_SEMANTIQUE"]),
        ("Les archives scellées sont classifiées jusqu'en 2075 et le rapport officiel conclut à une anomalie close.", ["D7_TEMPORALISATION_DIFFEREE", "D8_BIFURCATION_INSTITUTIONNELLE"]),
        ("The article suffered a forced retraction under pressure and guilt by association.", ["D6_SATURATION_BRUIT", "D9_RETRACTATION_CONTRAINTE"]),
        ("Il est généralement admis que sans datacenter il est impensable de faire tourner ce modèle.", ["D1_EXCLUSION_ACADEMIQUE"]),
        ("On a noyé le sujet dans le ridicule et l'amalgame avec un homme de paille.", ["D6_SATURATION_BRUIT"]),
        ("Le comité ad hoc a prononcé une sanction ordinale et une rétractation sous pression.", ["D3_PRESSION_LEGALE_ORDINALE", "D8_BIFURCATION_INSTITUTIONNELLE", "D9_RETRACTATION_CONTRAINTE"]),
    ]
    txt, expected_codes = rng.choice(samples)
    intro = rng.choice(["Sonde Lucifer sur ce texte : ", "Audite les mécanismes d'exclusion D1-D9 dans : ", "Passe au filtre anti-lissage / Mode Christian : ", "Scan Lucifer : ", "Y'a-tu du biais d'exclusion là-dedans ? "])
    q = f"{intro}« {txt} »"
    tr = mk_trame(
        reg=reg, sil=["□", "⌒", "⌸"], stric=["O2:NON", "O4:Δcog"], mode="RIGUEUR_TECHNIQUE",
        cart=f"⟦ CONTEXTE:audit_lucifer_D1_D9 ⟧ ⟦ ACTION:exposer_exclusions ⟧",
        t9_dom="Immunite", t9_pat="Bruit", t9_sev="P2", t9_epi="Falsification", t9_act="Audit",
        mc="TERRE", puce="CPU_AVX2_SRE", intent="LOGIC_AUDIT", ops=["OP_LUCIFER", "OP_HORUS", "OP_LOKI"],
        ancres=[{"s": "discours", "r": "CONTREDIT", "d": "preuve_empirique"}],
        shards=["exocerveau", "coeur_identite"], bases=[], couche="EXO", horizon="LONG",
        dom="LUCIFER_AUDIT", faits={"texte": txt}, obj={"type": "auditer_d1_d9"}, cle="FRONTIERE",
    )
    return q, tr


def gen_zoom_eco(rng: random.Random, is_eval: bool) -> Tuple[str, Dict]:
    lang = rng.choice(["fr", "en"])
    reg = _pick_reg(rng)
    pref = _prefix_reg(reg, lang, rng)
    couche = rng.choice(COUCHES_ECO)
    horizon = rng.choice(HORIZONS_ECO)
    sujet = rng.choice(["transition énergétique", "réseau électrique Québec", "inflation", "IA locale souveraine", "biodiversité boréale", "sovereign chip supply", "climate feedback"])
    q = (f"Run ecosystemic zoom on {sujet} at layer {couche} and horizon {horizon}." if lang == "en"
         else f"{pref}fais un zoom écosystémique sur {sujet} à la couche {couche} sur un horizon {horizon}.")
    tr = mk_trame(
        reg=reg, sil=["⟫", "⌒", "□"], stric=["O1:->", "O5:R0"], mode="EXPLORATION",
        cart=f"⟦ ENTITE:{sujet[:24]} | CONTEXTE:{couche}x{horizon} ⟧ ⟦ ACTION:ponderer ⟧",
        t9_dom="Sociologie" if couche in ("MACRO", "EXO", "MESO") else "Temporia",
        t9_pat="Attracteur", t9_sev="P1", t9_epi="Phenomenologie", t9_act="Veille",
        mc="CIEL", puce="CPU_AVX2_SRE", intent="LOGIC_AUDIT", ops=["OP_ODIN", "OP_ANUBIS"],
        ancres=[{"s": sujet.replace(" ", "_"), "r": "PART_OF", "d": couche.lower()}],
        shards=["exocerveau", "savoir_universel"], bases=[], couche=couche, horizon=horizon,
        dom="ZOOM_ECOSYSTEMIQUE", faits={"sujet": sujet, "couche": couche, "horizon": horizon}, obj={"type": "ponderer"}, cle="EQUILIBRE",
    )
    return q, tr


def gen_chasseur(rng: random.Random, is_eval: bool) -> Tuple[str, Dict]:
    reg = _pick_reg(rng)
    pref = _prefix_reg(reg, "fr", rng)
    items = [
        ("statut", "Où est rendu le Chasseur d'Inédit (Schur, WeakSchur, Conway 99) ?", "CPU_AVX2_SRE", "FAST_FACT"),
        ("onde_zero", "Lance l'Onde du Zéro C99 sur WeakSchur WS(6) N=647 !", "CPU_AVX2_SRE", "HEAVY_BURST"),
        ("onde_zero_schur", "Fais tourner une salve d'Onde du Zéro sur Schur S(6) N=538.", "CPU_AVX2_SRE", "HEAVY_BURST"),
        ("conway", "Lance un tir sur Conway 99 SRG(99,14,1,2).", "GPU_DIRECTML_BURST", "HEAVY_BURST"),
        ("arc", "Teste le solveur ARC-AGI Thot-Darwin Multiverse.", "CPU_AVX2_SRE", "HEAVY_BURST"),
        ("tir", "Exécute une étape du Chasseur Total sur les frontières ouvertes.", "CPU_AVX2_SRE", "HEAVY_BURST"),
    ]
    cible, phrase, puce, intent = rng.choice(items)
    q = f"{pref}{phrase}"
    tr = mk_trame(
        reg=reg, sil=["◯", "⟫", "△"], stric=["O4:Δcog", "O5:R0"], mode="EXPLORATION",
        cart=f"⟦ ENTITE:chasseur_{cible} ⟧ ⟦ ACTION:{cible} ⟧",
        t9_dom="Math", t9_pat="Rupture", t9_sev="P2", t9_epi="Falsification", t9_act="Declenchement",
        mc="CIEL", puce=puce, intent=intent, ops=["OP_CELTOK", "OP_LOKI", "OP_THOT"],
        ancres=[{"s": "chasseur_c99", "r": "SERT_A", "d": cible}],
        shards=["appris_zeros", "sciences_savoirs"], bases=[], couche="ONTO", horizon="LONG",
        dom="CHASSEUR_FRONTIERE", faits={"cible": cible}, obj={"type": "executer"}, echelle="E2_CRISTAL_ALIX", cle="REGENERATION",
    )
    return q, tr


def gen_exocerveau(rng: random.Random, is_eval: bool, vault_titles: List[str]) -> Tuple[str, Dict]:
    reg = _pick_reg(rng)
    pref = _prefix_reg(reg, "fr", rng)
    sub = rng.choice(["audit_bus", "pantheon", "ancrage", "pepite", "gutenberg", "vault", "echelle", "imaginaire", "csr_rel", "lyre"])
    if sub == "audit_bus":
        q = f"{pref}fais un audit complet du Bus Unifié d'Alix, vérifie s'il y a des fils morts."
        tr = mk_trame(
            reg=reg, sil=["□", "⌸"], stric=["O3:TOUT"], cart="⟦ ENTITE:bus_unifie ⟧ ⟦ ACTION:audit_bus ⟧",
            t9_dom="Silicium", t9_pat="Invariance", t9_sev="P0", t9_epi="Deterministe", t9_act="Audit",
            mc="TERRE", puce="NPU_OPENVINO_2W", intent="LOGIC_AUDIT", ops=["OP_HEIMDALL", "OP_HORUS"],
            ancres=[{"s": "bus_unifie", "r": "A_POUR_PART", "d": "91_organes"}],
            shards=["coeur_identite", "code_ast"], bases=[], couche="PHYSIQUE", horizon="TRES_COURT",
            dom="EXOCERVEAU_KSIL", faits={}, obj={"type": "audit_bus"}, cle="FRONTIERE",
        )
    elif sub == "pantheon":
        q = f"{pref}lance l'autopsie des 14 Souverains du Panthéon CPU."
        tr = mk_trame(
            reg=reg, sil=["□", "◇"], stric=["O3:TOUT"], cart="⟦ ENTITE:pantheon_14 ⟧ ⟦ ACTION:autopsie ⟧",
            t9_dom="Conscience", t9_pat="Invariance", t9_sev="P1", t9_epi="Deterministe", t9_act="Audit",
            mc="EQUILIBRE", puce="CPU_AVX2_SRE", intent="LOGIC_AUDIT", ops=["OP_ODIN", "OP_MUNIN", "OP_HEIMDALL"],
            ancres=[{"s": "pantheon", "r": "EST_UN", "d": "isa_ksil"}],
            shards=["coeur_identite"], bases=[], couche="ONTO", horizon="TRES_COURT",
            dom="EXOCERVEAU_KSIL", faits={}, obj={"type": "pantheon"}, cle="EQUILIBRE",
        )
    elif sub == "ancrage":
        q = f"{pref}donne-moi l'ancrage temporel exact."
        tr = mk_trame(
            reg=reg, sil=["◇"], stric=[], cart="⟦ ENTITE:horloge ⟧ ⟦ ACTION:ancrage ⟧",
            t9_dom="Temporia", t9_pat="Invariance", t9_sev="P0", t9_epi="Deterministe", t9_act="Veille",
            mc="TERRE", puce="NPU_OPENVINO_2W", intent="FAST_FACT", ops=["OP_MUNIN"],
            ancres=[{"s": "present", "r": "EGAL_A", "d": "ancrage_temporel"}],
            shards=["memoire_vivante"], bases=[], couche="PHYSIQUE", horizon="TRES_COURT",
            dom="EXOCERVEAU_KSIL", faits={}, obj={"type": "ancrage"},
        )
    elif sub == "pepite":
        q = f"{pref}sors-moi une pépite aléatoire de la Cathédrale du Savoir."
        tr = mk_trame(
            reg=reg, sil=["◇", "⌒"], stric=[], cart="⟦ ENTITE:cathedrale ⟧ ⟦ ACTION:pepite ⟧",
            t9_dom="Conscience", t9_pat="Attracteur", t9_sev="P0", t9_epi="Phenomenologie", t9_act="Veille",
            mc="CIEL", puce="NPU_OPENVINO_2W", intent="FAST_FACT", ops=["OP_ORION", "OP_LYRE"],
            ancres=[{"s": "cathedrale", "r": "A_POUR_PART", "d": "pepite"}],
            shards=["cathedrale_svo", "savoir_universel"], bases=["cathedrale_savoirs_structures"], couche="MACRO", horizon="HISTORIQUE",
            dom="EXOCERVEAU_KSIL", faits={}, obj={"type": "pepite"}, cle="CONNEXION",
        )
    elif sub == "gutenberg":
        topic = rng.choice(["relativity gravity", "evolution species", "thermodynamics entropy", "geometry euclid", "astronomy kepler", "philosophy logic"])
        q = f"{pref}fouille dans Gutenberg sur « {topic} »."
        tr = mk_trame(
            reg=reg, sil=["◇", "⟫"], stric=["O3:TOUT"], cart=f"⟦ ENTITE:{topic} ⟧ ⟦ ACTION:gutenberg ⟧",
            t9_dom="Langage", t9_pat="Invariance", t9_sev="P0", t9_epi="Phenomenologie", t9_act="Veille",
            mc="CIEL", puce="CPU_AVX2_SRE", intent="FAST_FACT", ops=["OP_MUNIN", "OP_ORION"],
            ancres=[{"s": topic.replace(" ", "_"), "r": "PART_OF", "d": "gutenberg"}],
            shards=["wiki_manuels_svo", "genericskb_svo"], bases=["pilier_06_gutenberg"], couche="MACRO", horizon="HISTORIQUE",
            dom="EXOCERVEAU_KSIL", faits={"requete": topic}, obj={"type": "gutenberg"}, cle="CONNEXION",
        )
    elif sub == "vault":
        title = rng.choice(vault_titles)
        q = f"{pref}va chercher dans mon Exocerveau ce qu'on a sur « {title} »."
        tr = mk_trame(
            reg=reg, sil=["◇", "⟫"], stric=["O3:TOUT"], cart=f"⟦ ENTITE:{title[:28]} ⟧ ⟦ ACTION:chercher ⟧",
            t9_dom="Conscience", t9_pat="Invariance", t9_sev="P1", t9_epi="Deterministe", t9_act="Veille",
            mc="EQUILIBRE", puce="CPU_AVX2_SRE", intent="FAST_FACT", ops=["OP_MUNIN", "OP_ORION"],
            ancres=[{"s": title[:24].lower().replace(" ", "_"), "r": "PART_OF", "d": "exocerveau"}],
            shards=["exocerveau", "memoire_vivante", "conceptnet"], bases=["pilier_09_conceptnet", "pilier_15_wikipedia", "cathedrale_arxiv"],
            couche="ONTO", horizon="MOYEN", dom="EXOCERVEAU_KSIL", faits={"requete": title}, obj={"type": "chercher"}, cle="CONNEXION",
        )
    elif sub == "echelle":
        ech, nom = rng.choice([
            ("E1_QUANTUM_BIO", "cohérence vibronique quantique (10^-12 s)"),
            ("E2_CRISTAL_ALIX", "cœur cristallin Alix (5.1 ns)"),
            ("E4A_LEVIN_MORPHOGENESE", "code bioélectrique de Levin (10 min)"),
            ("E4B_ADAMATZKY_MYCELIUM", "langage électrique du mycélium d'Adamatzky (6 h)"),
        ])
        q = f"{pref}traduis l'échelle temporelle de {nom} par rapport au temps humain."
        tr = mk_trame(
            reg=reg, sil=["◯", "△"], stric=["O5:R0"], cart=f"⟦ ENTITE:{ech} ⟧ ⟦ ACTION:echelle_temporelle ⟧",
            t9_dom="Temporia", t9_pat="Invariance", t9_sev="P1", t9_epi="Deterministe", t9_act="Mutation",
            mc="CIEL", puce="CPU_AVX2_SRE", intent="FAST_FACT", ops=["OP_CELTOK", "OP_PROMETHEE"],
            ancres=[{"s": ech.lower(), "r": "OPPOSE_AXE", "d": "e3_humain"}],
            shards=["arxiv_svo", "sciences_savoirs"], bases=["cathedrale_arxiv"], couche="PHYSIQUE", horizon="HISTORIQUE",
            dom="EXOCERVEAU_KSIL", faits={"echelle_source": ech}, obj={"type": "echelle_temporelle"}, echelle=ech, cle="CONNEXION",
        )
    elif sub == "imaginaire":
        q = f"{pref}ouvre le sanctuaire imaginaire étanche pour explorer les mythes de Temporia (sans contaminer le réel)."
        tr = mk_trame(
            reg=reg, sil=["⌒", "⌸"], stric=["O2:NON"], mode="EXPLORATION",
            cart="⟦ ENTITE:temporia_mythes | REGLE:etanche ⟧ ⟦ ACTION:chercher ⟧",
            t9_dom="Temporia", t9_pat="Decoherence", t9_sev="P3", t9_epi="Phenomenologie", t9_act="Veille",
            mc="CIEL", puce="NPU_OPENVINO_2W", intent="FAST_FACT", ops=["OP_LYRE", "OP_HEIMDALL"],
            ancres=[{"s": "imaginaire", "r": "EXCLUT", "d": "preuve_reelle"}],
            shards=["imaginaire"], bases=["sanctuaire_imaginaire_isole"], couche="ONTO", horizon="HISTORIQUE",
            dom="EXOCERVEAU_KSIL", faits={"requete": "temporia", "include_imaginaire": True}, obj={"type": "chercher"}, cle="FRONTIERE",
        )
    elif sub == "csr_rel":
        r_atom = rng.choice(["SOUS_TYPE", "REQUIERT", "USAGE_DE", "OPPOSE_AXE", "EXCLUT", "EST_UN"])
        q = f"{pref}vérifie dans WordNet et le graphe CSR la relation {r_atom} entre deux concepts."
        tr = mk_trame(
            reg=reg, sil=["◇", "□"], stric=["O1:->"], cart=f"⟦ REGLE:CSR({r_atom}) ⟧ ⟦ ACTION:chercher ⟧",
            t9_dom="Langage", t9_pat="Invariance", t9_sev="P0", t9_epi="Deterministe", t9_act="Veille",
            mc="EQUILIBRE", puce="NPU_OPENVINO_2W", intent="FAST_FACT", ops=["OP_THOT"],
            ancres=[{"s": "concept_a", "r": r_atom, "d": "concept_b"}],
            shards=["wordnet_rel", "conceptnet"], bases=["pilier_16_wordnet_lesk"], couche="MESO", horizon="TRES_COURT",
            dom="EXOCERVEAU_KSIL", faits={"relation": r_atom}, obj={"type": "chercher"}, cle="CONNEXION",
        )
    else:
        q = f"{pref}évalue mon rythme et la cadence poétique du texte pour garder l'équilibre humain."
        tr = mk_trame(
            reg="COURANT", sil=["⌒", "◯"], stric=["O6:RESTITUTION"], mode="EXPLORATION",
            cart="⟦ ENTITE:artisan ⟧ ⟦ ACTION:homeostasie ⟧",
            t9_dom="Conscience", t9_pat="Dissipation", t9_sev="P1", t9_epi="Phenomenologie", t9_act="Veille",
            mc="EQUILIBRE", puce="NPU_OPENVINO_2W", intent="FAST_FACT", ops=["OP_ANIMA", "OP_LYRE"],
            ancres=[{"s": "repos", "r": "REQUIERT", "d": "homeostasie"}],
            shards=["coeur_identite"], bases=[], couche="MICRO", horizon="COURT",
            dom="EXOCERVEAU_KSIL", faits={"requete": "homeostasie_rythme"}, obj={"type": "chercher"}, cle="EQUILIBRE",
        )
    return q, tr


def gen_equations_universelles(rng: random.Random, is_eval: bool) -> Tuple[str, Dict]:
    lang = rng.choice(["fr", "en"])
    reg = _pick_reg(rng)
    pref = _prefix_reg(reg, lang, rng)
    sub = rng.choice(["chute_libre", "urne", "res_parallele", "interet_compose", "gravitation", "systeme_nl", "gaz"])
    if sub == "chute_libre":
        m, h, g = rng.randint(1, 20), rng.choice([5, 10, 20, 45, 80, 125]), 10
        q = (f"A {m} kg stone drops from rest from height {h} m (g={g} m/s^2). Find its speed v hitting the ground." if lang == "en"
             else f"{pref}un objet de {m} kg tombe du repos d'une hauteur de {h} m avec g = {g} m/s². Quelle est sa vitesse v au sol ?")
        faits = {"equations": ["m*v**2/2 = m*g*h"], "valeurs": {"m": m, "h": h, "g": g}, "positifs": ["v"]}
        obj = {"type": "resoudre", "cible": "v", "positif": True}
    elif sub == "urne":
        r, b = rng.randint(2, 6), rng.randint(2, 8)
        tot = r + b
        q = (f"A bag has {r} red and {b} blue balls. Pick 2 without replacement. Probability both are red?" if lang == "en"
             else f"{pref}un sac contient {r} billes rouges et {b} bleues. On en tire 2 sans remise. Probabilité d'avoir 2 rouges ?")
        faits = {"expr_eval": f"({r}/{tot})*({r-1}/{tot-1})"}
        obj = {"type": "evaluer"}
    elif sub == "res_parallele":
        r1, r2 = rng.choice([2, 3, 4, 6, 12]), rng.choice([2, 3, 4, 6, 12])
        q = (f"Two resistors R1={r1} ohm and R2={r2} ohm are in parallel. Find equivalent resistance Req." if lang == "en"
             else f"{pref}deux résistances R1={r1} ohms et R2={r2} ohms sont en parallèle. Trouve Req.")
        faits = {"equations": ["1/Req = 1/R1 + 1/R2"], "valeurs": {"R1": r1, "R2": r2}}
        obj = {"type": "resoudre", "cible": "Req"}
    elif sub == "interet_compose":
        c0, n = rng.choice([100, 500, 1000, 2000]), rng.randint(2, 4)
        q = (f"Invest {c0} at 10% annual compound interest for {n} years. Final amount A?" if lang == "en"
             else f"{pref}on place {c0} $ à 10% d'intérêt composé par an pendant {n} ans. Montant final A ?")
        faits = {"expr_eval": f"{c0}*(1 + 1/10)**{n}"}
        obj = {"type": "evaluer"}
    elif sub == "gravitation":
        q_val = rng.choice([2, 3, 4, 5])
        q = (f"Distance between two masses is multiplied by {q_val}. Find new gravitational force ratio k = 1/d^2." if lang == "en"
             else f"{pref}la distance entre deux masses est multipliée par {q_val}. Quel est le facteur k de la force gravitationnelle ?")
        faits = {"expr_eval": f"1/({q_val}**2)"}
        obj = {"type": "evaluer"}
    elif sub == "systeme_nl":
        x0, y0 = rng.randint(1, 6), rng.randint(1, 6)
        s_val, d_val = x0 + y0, x0 - y0
        q = (f"Two numbers x and y satisfy x + y = {s_val} and x - y = {d_val}. Find x and y." if lang == "en"
             else f"{pref}deux nombres x et y vérifient x + y = {s_val} et x - y = {d_val}. Trouve x et y.")
        faits = {"equations": [f"x + y = {s_val}", f"x - y = {d_val}"]}
        obj = {"type": "resoudre", "cible": ["x", "y"]}
    else:
        p, v, n, t = rng.randint(1, 5), rng.randint(2, 10), rng.randint(1, 3), rng.choice([200, 300, 400])
        q = (f"Ideal gas: P*V = n*R*T with P={p}, V={v}, n={n}, T={t}. Solve for R." if lang == "en"
             else f"{pref}gaz parfait P*V = n*R*T avec P={p}, V={v}, n={n}, T={t}. Trouve R.")
        faits = {"equations": ["P*V = n*R*T"], "valeurs": {"P": p, "V": v, "n": n, "T": t}}
        obj = {"type": "resoudre", "cible": "R"}

    tr = mk_trame(
        reg=reg, sil=["◇", "△", "◯"], stric=["O1:->", "O5:R0"], mode="RIGUEUR_TECHNIQUE",
        cart=f"⟦ CONTEXTE:equations_{sub} ⟧ ⟦ ACTION:{obj['type']} ⟧",
        t9_dom="Math", t9_pat="Invariance", t9_sev="P1", t9_epi="Deterministe", t9_act="Audit",
        mc="EQUILIBRE", puce="CPU_AVX2_SRE", intent="LOGIC_AUDIT", ops=["OP_THOT", "OP_HORUS"],
        ancres=[{"s": sub, "r": "EGAL_A", "d": "equation_sympy"}],
        shards=["sciences_savoirs", "physique_logique"], bases=[], couche="PHYSIQUE", horizon="TRES_COURT",
        dom="EQUATIONS_UNIVERSELLES", faits=faits, obj=obj, cle="TRANSMUTATION",
    )
    return q, tr


def main(n_train_per_dom: int = 800, n_eval_per_dom: int = 50, seed: int = 42):
    t0 = time.perf_counter()
    rng = random.Random(seed)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    print("Chargement des vraies donnees de l'Exocerveau...", flush=True)
    real_facts = charger_vrais_faits_causaux(3000)
    vault_titles = charger_titres_vault(400)
    print(f"  -> {len(real_facts)} faits causaux SQLite | {len(vault_titles)} titres Vault Obsidian", flush=True)

    generators = {
        "ARITHMETIQUE_ALGEBRE": lambda r, ev: gen_arithmetique(r, ev),
        "CALCUL_ANALYSE": lambda r, ev: gen_calcul(r, ev),
        "GEOMETRIE_2D": lambda r, ev: gen_geometrie(r, ev),
        "PROBABILITES_STATS": lambda r, ev: gen_proba_stats(r, ev),
        "PHYSIQUE_MECANIQUE": lambda r, ev: gen_physique(r, ev),
        "PHYSIQUE_QUALITATIVE_QSIM": lambda r, ev: gen_qsim(r, ev),
        "CHIMIE_STOICHIOMETRIE": lambda r, ev: gen_chimie(r, ev),
        "BIOLOGIE_GENETIQUE": lambda r, ev: gen_bio(r, ev),
        "INFORMATIQUE_CS": lambda r, ev: gen_cs(r, ev),
        "LOGIQUE_PROPOSITIONNELLE": lambda r, ev: gen_logique_prop(r, ev),
        "LOGIQUE_LMH": lambda r, ev: gen_lmh_v3(r, ev),
        "CONTRAINTES_SMT": lambda r, ev: gen_smt(r, ev),
        "OPTIMISATION_LP": lambda r, ev: gen_lp(r, ev),
        "CAUSALITE_SIGNEE": lambda r, ev: gen_causalite(r, ev, real_facts),
        "LUCIFER_AUDIT": lambda r, ev: gen_lucifer(r, ev),
        "ZOOM_ECOSYSTEMIQUE": lambda r, ev: gen_zoom_eco(r, ev),
        "CHASSEUR_FRONTIERE": lambda r, ev: gen_chasseur(r, ev),
        "EXOCERVEAU_KSIL": lambda r, ev: gen_exocerveau(r, ev, vault_titles),
        "EQUATIONS_UNIVERSELLES": lambda r, ev: gen_equations_universelles(r, ev),
    }
    assert set(generators.keys()) == set(ALIX_IR_DOMAINES_V2)

    fast_exec_doms = {
        "GEOMETRIE_2D", "PROBABILITES_STATS", "PHYSIQUE_QUALITATIVE_QSIM",
        "BIOLOGIE_GENETIQUE", "INFORMATIQUE_CS", "LOGIQUE_LMH", "ZOOM_ECOSYSTEMIQUE",
    }

    cov = {k: Counter() for k in ("dom", "reg", "sil", "stric", "puce", "intent", "ops", "csr", "shards", "bases", "couche", "horizon", "echelle", "cle", "mc", "t9_dom")}
    invalid_count = 0
    exec_checked = 0
    exec_failed = 0

    def _build_split(n_per_dom: int, is_eval: bool) -> List[Dict[str, Any]]:
        nonlocal invalid_count, exec_checked, exec_failed
        rows: List[Dict[str, Any]] = []
        for dom, fn in generators.items():
            produced = 0
            attempts = 0
            while produced < n_per_dom and attempts < n_per_dom * 5:
                attempts += 1
                q_raw, tr = fn(rng, is_eval)
                ok_v, errs = valider_trame_v2(tr)
                if not ok_v:
                    invalid_count += 1
                    continue
                # Vérification d'exécution réelle (100 % sur domaines rapides, 15 % sur SymPy/IO)
                do_exec = (dom in fast_exec_doms) or (rng.random() < 0.15)
                if do_exec:
                    exec_checked += 1
                    er = executer_trame_v2(tr, dry_run=True)
                    if not er.get("ok"):
                        exec_failed += 1
                        continue
                # Injecter la frappe rapide québécoise uniquement sur les phrases françaises/québécoises
                is_en = q_raw.startswith(("Find ", "What ", "Solve ", "For ", "Compute ", "Differentiate ", "Factor ", "Expand ", "How many ", "Given ", "On triangle ", "Two identical ", "A ", "An ", "Current ", "Voltage ", "Walk ", "Initial ", "Is the ", "In a ", "Transcribe ", "Parents ", "Convert ", "Write ", "If all ", "All ", "Check ", "Maximize ", "Minimize ", "Schedule ", "Can ", "M1 ", "Run ", "Please ", "Help me", "Formally ", "Rigorously ", "Prove ", "Evaluate ", "Explain ", "Like I'm", "Simply ", "Yo, ", "Dude, "))
                q_final = q_raw if is_en else bruiter_frappe_rapide(q_raw, rng, prob=0.28 if not is_eval else 0.22)
                assistant_json = json.dumps(tr, ensure_ascii=False, separators=(",", ":"))
                rows.append({
                    "messages": [
                        {"role": "system", "content": SYSTEM_PROMPT_TRANSDUCTEUR_V2},
                        {"role": "user", "content": q_final},
                        {"role": "assistant", "content": assistant_json},
                    ]
                })
                # Comptage de couverture
                if not is_eval:
                    cov["dom"][dom] += 1
                    cov["reg"][tr["kairos"]["reg"]] += 1
                    cov["mc"][tr["kairos"]["mc"]] += 1
                    cov["echelle"][tr["kairos"]["echelle"]] += 1
                    cov["cle"][tr["kairos"]["cle"]] += 1
                    cov["t9_dom"][tr["kairos"]["t9d"]["dom"]] += 1
                    cov["puce"][tr["ksil"]["puce"]] += 1
                    cov["intent"][tr["ksil"]["intent"]] += 1
                    cov["couche"][tr["ksil"]["couche"]] += 1
                    cov["horizon"][tr["ksil"]["horizon"]] += 1
                    for s in tr["kairos"]["sil"]: cov["sil"][s] += 1
                    for st in tr["kairos"]["stric"]: cov["stric"][st] += 1
                    for op in tr["ksil"]["ops"]: cov["ops"][op] += 1
                    for a in tr["ksil"]["ancres"]: cov["csr"][a["r"]] += 1
                    for sh in tr["ksil"]["shards"]: cov["shards"][sh] += 1
                    for bs in tr["ksil"]["bases"]: cov["bases"][bs] += 1
                produced += 1
            print(f"  [{'EVAL' if is_eval else 'TRAIN'}] {dom:<26} -> {produced}/{n_per_dom}", flush=True)
        rng.shuffle(rows)
        return rows

    train_rows = _build_split(n_train_per_dom, is_eval=False)
    eval_rows = _build_split(n_eval_per_dom, is_eval=True)

    train_p = OUT_DIR / "alix_transducteur_train.jsonl"
    eval_p = OUT_DIR / "alix_transducteur_eval.jsonl"
    with train_p.open("w", encoding="utf-8") as f:
        for r in train_rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    with eval_p.open("w", encoding="utf-8") as f:
        for r in eval_rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    # Vérifier qu'AUCUN symbole canonique n'est absent du dataset d'entraînement !
    expected_sets = {
        "dom": set(ALIX_IR_DOMAINES_V2),
        "reg": set(KAIROS_REGISTRES),
        "sil": set(KAIROS_SILHOUETTES),
        "stric": set(STRIC_OPERATEURS),
        "puce": set(KSIL_PUCES),
        "intent": set(KSIL_INTENTIONS),
        "ops": set(PANTHEON_OPCODES),
        "csr": set(KSIL_ATOMES_CSR),
        "shards": set(SHARDS_MMAP_V4),
        "bases": set(BASES_SQLITE),
        "couche": set(COUCHES_ECO),
        "horizon": set(HORIZONS_ECO),
        "echelle": set(ECHELLES_TEMPORALES),
        "cle": set(CLES_AILEES),
        "mc": set(MODE_CHRISTIAN_POLARITES),
        "t9_dom": set(T9D_DOM),
    }
    missing = {k: sorted(expected_sets[k] - set(cov[k].keys())) for k in expected_sets if expected_sets[k] - set(cov[k].keys())}

    report = {
        "train_rows": len(train_rows),
        "eval_rows": len(eval_rows),
        "train_mb": round(train_p.stat().st_size / 1e6, 2),
        "eval_mb": round(eval_p.stat().st_size / 1e6, 2),
        "validation_rejected": invalid_count,
        "exec_checked": exec_checked,
        "exec_failed": exec_failed,
        "elapsed_s": round(time.perf_counter() - t0, 2),
        "missing_canonical_symbols": missing,
        "coverage_counts": {k: len(v) for k, v in cov.items()},
    }
    (OUT_DIR / "rapport_dataset_v2.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print("\n" + "=" * 80)
    print("RAPPORT DATASET ALIX-TRANSDUCTEUR V2.0 :", json.dumps(report, indent=2, ensure_ascii=False))
    print("=" * 80)


if __name__ == "__main__":
    main()
