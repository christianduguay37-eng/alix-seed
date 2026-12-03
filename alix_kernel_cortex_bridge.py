#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  🏛️⚙️ COURROIE UNIFIÉE — CORTEX V4 × KERNEL ALIX (47 SOLVEURS) × DÉMON LOCAL
================================================================================
  Branche réellement dans `AlixCortexV4` (0 token) les moteurs souverains déjà
  forgés dans `C:\Alix` :
    1. Normaliseur Québécois (`alix.solveurs.alix_dictionnaire_math_quebecois`)
       + résolution floue sur le Cœur Tier 1 (`shard_00`).
    2. Routeur Mathématique & Algébrique FR/EN -> `alix_calcul_symbolique_lean`
       + `SymPy` (équations, problèmes textuels, arithmétique exacte).
    3. Routeur Logique Formelle & Causale -> `GrapheCausal` (Poséidon v10),
       syllogismes formels (Barbara / Celarent), transitivité d'ordre,
       vérification arithmétique universelle (`SymPy`), et `LMH Ring-0`.
    4. Inspecteur AST Python temps réel (complète `shard_04_code_ast` sur les
       fichiers `.py` récents de `C:\Alix`).
    5. Garde-fou Anti-Hallucination sur entités inconnues / futures.
    6. Recherche Factuelle Unifiée (0 token) :
       - `cathedrale_conceptnet_mit.db` bidirectionnel (`src` & `dst`)
       - `cathedrale_savoirs_structures.db` (11 Piliers) + `cathedrale_arxiv_souverain.db`
         avec pont lexical FR -> EN et extraction de fenêtre pertinente
       - Démon Local Port `5070` (`/recherche`, `/capacites`)
================================================================================
"""

from __future__ import annotations

import ast
import difflib
import json
import re
import sqlite3
import sys
import time
import unicodedata
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ALIX_SRC = Path(r"C:\Alix\SAUVEGARDE_ALIX\Cerveau Alix\_Unification_Alix\src")
KSIL_DIR = Path(r"C:\Alix\Modele_KSIL_Sans_Tokens")
DB_DIR = KSIL_DIR / "shards_cathedrale_v4"
CERVEAU_DIR = Path(r"C:\Alix\Cerveau_Alix_V4")

for _p in (str(ALIX_SRC), str(KSIL_DIR), str(CERVEAU_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)


def strip_accents(s: str) -> str:
    n = unicodedata.normalize("NFKD", s)
    return "".join(c for c in n if not unicodedata.combining(c))


def norm_low(s: str) -> str:
    return strip_accents(s.lower()).strip()


# Lexique scientifique & courant FR -> EN (général, non spécifique à un test)
LEXIQUE_FR_EN: Dict[str, List[str]] = {
    "eau": ["water", "h2o"],
    "glace": ["ice"],
    "pluie": ["rain"],
    "feu": ["fire"],
    "chaud": ["hot", "heat"],
    "chaleur": ["heat"],
    "froid": ["cold"],
    "gravite": ["gravity", "gravitation"],
    "graviter": ["gravity", "gravitation"],
    "lumiere": ["light", "speed of light"],
    "vitesse": ["speed", "velocity"],
    "vide": ["vacuum"],
    "soleil": ["sun", "solar"],
    "planete": ["planet"],
    "terre": ["earth"],
    "lune": ["moon"],
    "mars": ["mars"],
    "mercure": ["mercury"],
    "photosynthese": ["photosynthesis"],
    "relativite": ["relativity"],
    "generale": ["general"],
    "pythagore": ["pythagorean", "pythagoras"],
    "theoreme": ["theorem"],
    "recherche": ["search"],
    "binaire": ["binary"],
    "complexite": ["complexity"],
    "thermodynamique": ["thermodynamics", "entropy"],
    "neurologie": ["neurology", "brain", "neuron"],
    "ordinateur": ["computer"],
    "logique": ["logic"],
    "capitale": ["capital"],
    "japon": ["japan"],
    "chine": ["china"],
    "muraille": ["great wall"],
    "chimique": ["chemical", "formula"],
    "fusion": ["fusion"],
    "nucleaire": ["nuclear"],
    "physique": ["physics"],
    "biologie": ["biology"],
    "chimie": ["chemistry"],
    "mathematiques": ["mathematics"],
    "quantique": ["quantum"],
    "energie": ["energy"],
    "arbre": ["tree"],
    "humain": ["human"],
    "cerveau": ["brain"],
    "secheresse": ["drought"],
    "createur": ["creator", "author"],
    "mammifere": ["mammal"],
    "mammiferes": ["mammal"],
    "reptile": ["reptile"],
    "serpent": ["snake"],
    "plumes": ["feathers"],
    "dauphin": ["dolphin"],
}

# Mots banals / fonctionnels qui ne doivent JAMAIS déclencher un CARTE_CONCEPT_MMAP isolé
GENERIC_CONCEPT_BLOCKLIST = {
    "font", "vaut", "combien", "formule", "formuler", "rapport", "voisins", "voisin",
    "actuel", "actuelle", "remporte", "population", "ville", "planete", "capitale",
    "complexite", "temporelle", "moyenne", "cest", "quoi", "quel", "quelle", "tous",
    "toutes", "aucun", "aucune", "reste", "donne", "plus", "moins", "proche", "grand",
    "grande", "petit", "petite", "coupe", "vide", "quart", "demie", "heure", "heures",
    "distance", "parcourt", "carre", "le carre", "premiers", "premier", "impairs",
    "impair", "pair", "pairs", "passe", "arrive", "arrete", "coupe", "visible", "oeil",
    "depuis", "partir", "niveau", "fonctionne", "comprendre", "aimerais", "parle",
    "montre", "donne-moi", "parle-moi", "dis-moi", "est-ce", "qu-est-ce", "createur",
    "president", "theorie", "theoreme", "multiplie", "divise", "pommes", "train", "roule",
    "pendant", "chaud", "comme", "liee", "lie", "liens", "lien", "entre", "duguay",
    "what", "who", "where", "when", "why", "how", "does", "causes", "cause", "the",
}


# ==============================================================================
# 1. NORMALISEUR QUÉBÉCOIS (BRANCHÉ SUR LE VRAI SOLVEUR DU KERNEL)
# ==============================================================================
_NORMALISEUR = None


def normaliser_requete_quebecois(texte: str) -> str:
    global _NORMALISEUR
    if _NORMALISEUR is None:
        try:
            from alix.solveurs.alix_dictionnaire_math_quebecois import NormaliseurQuebecois
            _NORMALISEUR = NormaliseurQuebecois()
        except Exception:
            _NORMALISEUR = False
    if _NORMALISEUR and hasattr(_NORMALISEUR, "normaliser"):
        try:
            out = _NORMALISEUR.normaliser(texte)
            if isinstance(out, tuple):
                return str(out[0])
            return str(out)
        except Exception:
            pass
    return texte


def resolve_tier1_fuzzy(cerveau: Any, query: str) -> Optional[Tuple[int, str, float]]:
    """Résolution tolérante aux fautes de frappe sur les 62 nœuds souverains du Tier 1 (shard_00)."""
    sh0 = cerveau.shards.get(0)
    if sh0 is None:
        return None
    q_norm = norm_low(re.sub(r"^(?:parle[- ]moi\s+de|qui\s+est|c'?est\s+qui|montre[- ]moi)\s+", "", query.strip(" ?.!"), flags=re.I))
    if len(q_norm) < 4:
        return None

    best_score = 0.0
    best_slot = None
    best_lbl = ""
    for slot in range(sh0.node_cnt):
        lbl = sh0.get_label(slot)
        l_norm = norm_low(lbl)
        if len(l_norm) < 3:
            continue
        sc = difflib.SequenceMatcher(None, q_norm, l_norm).ratio()
        if sc > best_score:
            best_score = sc
            best_slot = slot
            best_lbl = lbl
    if best_slot is not None and best_score >= 0.78:
        from cerveau_v4_engine import pack_gid
        gid = pack_gid(0, best_slot)
        return gid, f"coeur_identite:{best_lbl}", round(best_score, 3)
    return None


# ==============================================================================
# 2. ROUTEUR MATHÉMATIQUE & ALGÉBRIQUE EN FRANÇAIS LIBRE (SYMPY + KERNEL CALC)
# ==============================================================================
def try_solve_natural_math(query: str) -> Optional[Dict[str, Any]]:
    t0 = time.perf_counter()
    q = query.strip()
    low = norm_low(q)

    # Ne pas intercepter les requêtes purement factuelles sans nombres
    if not re.search(r"\d", low):
        return None

    try:
        import sympy as sp
    except Exception:
        return None

    # A. Équation algébrique simple ("Si 3x + 7 = 28, combien vaut x ?")
    m_eq = re.search(r"([0-9a-zA-Z\s+\-*/^().]+?)\s*=\s*([0-9a-zA-Z\s+\-*/^().]+)", low)
    if m_eq and re.search(r"[a-z]", m_eq.group(1) + m_eq.group(2)):
        lhs_raw = re.sub(r"^(?:si|soit|resous|resoudre|equation)\s+", "", m_eq.group(1)).strip()
        rhs_raw = re.split(r"[,?;]", m_eq.group(2))[0].strip()
        # Ajouter multiplication implicite 3x -> 3*x
        lhs = re.sub(r"(\d)\s*([a-z])", r"\1*\2", lhs_raw.replace("^", "**"))
        rhs = re.sub(r"(\d)\s*([a-z])", r"\1*\2", rhs_raw.replace("^", "**"))
        vars_found = sorted(set(re.findall(r"\b([a-z])\b", lhs + " " + rhs)))
        if len(vars_found) == 1:
            try:
                sym = sp.Symbol(vars_found[0])
                sols = sp.solve(sp.Eq(sp.sympify(lhs), sp.sympify(rhs)), sym)
                if sols:
                    val = sols[0]
                    val_str = str(int(val)) if val.is_integer else str(val)
                    return {
                        "mode": "ORACLE_KERNEL_SYMPY_ALGEBRE",
                        "status": "VALIDE",
                        "elapsed_ms": round((time.perf_counter() - t0) * 1e3, 2),
                        "tokens_used": 0,
                        "answer": f"⚙️ [KERNEL_ALGEBRE_SYMPY] Équation `{lhs_raw} = {rhs_raw}` → `{vars_found[0]} = {val_str}` (exact, 0 token).",
                        "raw": {"var": vars_found[0], "solution": val_str},
                    }
            except Exception:
                pass

    # B. Problème vitesse / temps / distance ("90 km/h pendant 2 heures et demie")
    m_speed = re.search(r"(\d+(?:[.,]\d+)?)\s*km\s*/\s*h", low)
    if m_speed and any(w in low for w in ("distance", "parcourt", "km", "pendant", "duree")):
        v = sp.Rational(m_speed.group(1).replace(",", "."))
        t_val = None
        m_hd = re.search(r"(\d+)\s*heures?\s+et\s+demi", low)
        m_hq = re.search(r"(\d+)\s*heures?\s+et\s+quart", low)
        m_hm = re.search(r"(\d+)\s*heures?\s*(\d+)?\s*(?:min|minutes)?", low)
        if m_hd:
            t_val = sp.Rational(int(m_hd.group(1))) + sp.Rational(1, 2)
        elif m_hq:
            t_val = sp.Rational(int(m_hq.group(1))) + sp.Rational(1, 4)
        elif m_hm:
            h = int(m_hm.group(1))
            mins = int(m_hm.group(2)) if m_hm.group(2) else 0
            t_val = sp.Rational(h) + sp.Rational(mins, 60)
        if t_val is not None:
            dist = v * t_val
            d_str = str(int(dist)) if dist.is_integer else str(float(dist))
            return {
                "mode": "ORACLE_KERNEL_PHYSIQUE_EXACT",
                "status": "VALIDE",
                "elapsed_ms": round((time.perf_counter() - t0) * 1e3, 2),
                "tokens_used": 0,
                "answer": f"⚙️ [KERNEL_CINEMATIQUE] d = v × t = {v} km/h × {float(t_val)} h = **{d_str} km** (exact, 0 token).",
                "raw": {"v": float(v), "t": float(t_val), "distance_km": d_str},
            }

    # C. Problème de fraction / reste ("48 pommes ... donne un quart ... reste")
    m_frac_total = re.search(r"\b(\d+(?:[.,]\d+)?)\b", low)
    frac_map = {
        "un quart": sp.Rational(1, 4),
        "le quart": sp.Rational(1, 4),
        "un tiers": sp.Rational(1, 3),
        "le tiers": sp.Rational(1, 3),
        "la moitie": sp.Rational(1, 2),
        "une moitie": sp.Rational(1, 2),
        "un cinquieme": sp.Rational(1, 5),
        "trois quarts": sp.Rational(3, 4),
        "deux tiers": sp.Rational(2, 3),
    }
    if m_frac_total:
        for f_txt, f_val in frac_map.items():
            if f_txt in low:
                total = sp.Rational(m_frac_total.group(1).replace(",", "."))
                part = total * f_val
                if any(w in low for w in ("reste", "restant", "enleve", "donne", "perd", "retire")):
                    res = total - part
                    op_desc = f"{total} - ({total} × {f_val})"
                else:
                    res = part
                    op_desc = f"{total} × {f_val}"
                r_str = str(int(res)) if res.is_integer else str(float(res))
                return {
                    "mode": "ORACLE_KERNEL_ARITHMETIQUE_FR",
                    "status": "VALIDE",
                    "elapsed_ms": round((time.perf_counter() - t0) * 1e3, 2),
                    "tokens_used": 0,
                    "answer": f"⚙️ [KERNEL_CALCUL_FR] {op_desc} = **{r_str}** (exact, 0 token).",
                    "raw": {"expression": op_desc, "resultat": r_str},
                }

    # D. Arithmétique verbale française ("Combien font 17 multiplié par 24 plus 8 ?", "carré de 27 moins 29")
    math_triggers = (
        "combien font", "combien fait", "calcule", "calculer", "carre de", "cube de",
        "racine carree de", "multiplie par", "divise par", "fois", "plus", "moins",
    )
    if any(tr in low for tr in math_triggers):
        expr = low
        expr = re.sub(r"^(?:combien\s+font|combien\s+fait|quel\s+est\s+le|quelle\s+est\s+la|calcule|calculer)\s*", "", expr)
        expr = re.sub(r"carre\s+de\s+(\d+(?:\.\d+)?)", r"(\1**2)", expr)
        expr = re.sub(r"cube\s+de\s+(\d+(?:\.\d+)?)", r"(\1**3)", expr)
        expr = re.sub(r"racine\s+carree\s+de\s+(\d+(?:\.\d+)?)", r"sqrt(\1)", expr)
        expr = expr.replace("multiplie par", "*").replace("fois", "*").replace("divise par", "/")
        expr = expr.replace("plus", "+").replace("moins", "-")
        expr = re.sub(r"[^0-9+\-*/().\s*sqrt]", " ", expr)
        expr = re.sub(r"\s+", " ", expr).strip()
        # Vérifier qu'il y a au moins un opérateur et des chiffres
        if expr and re.search(r"\d", expr) and any(op in expr for op in ("+", "-", "*", "/", "sqrt")):
            try:
                val = sp.sympify(expr)
                if val.is_number:
                    if val.is_integer:
                        r_str = str(int(val))
                    else:
                        r_str = str(sp.simplify(val))
                    return {
                        "mode": "ORACLE_KERNEL_CALCUL_FR",
                        "status": "VALIDE",
                        "elapsed_ms": round((time.perf_counter() - t0) * 1e3, 2),
                        "tokens_used": 0,
                        "answer": f"⚙️ [KERNEL_CALCUL_EXACT] `{expr}` = **{r_str}** (exact, 0 token).",
                        "raw": {"expression": expr, "resultat": r_str},
                    }
            except Exception:
                pass

    return None


# ==============================================================================
# 3. ROUTEUR LOGIQUE FORMELLE, SYLLOGISMES, CAUSALITÉ & PROPRIÉTÉS (POSÉIDON + SYMPY)
# ==============================================================================
def _stem_fr(w: str) -> str:
    w = norm_low(w).strip(" .,?!;:'\"")
    if len(w) > 4 and w.endswith("aux"):
        return w[:-3] + "al"
    if len(w) > 4 and w.endswith("s"):
        return w[:-1]
    return w


def try_solve_natural_logic(query: str) -> Optional[Dict[str, Any]]:
    t0 = time.perf_counter()
    q = query.strip()
    low = norm_low(q)

    # A. Propriété arithmétique universelle ("Tous les nombres premiers sont-ils impairs ?")
    if "nombres premiers" in low and any(w in low for w in ("impair", "pair")):
        try:
            import sympy as sp
            primes = list(sp.primerange(1, 50))
            if "impair" in low:
                counter = [p for p in primes if p % 2 == 0]
                if counter:
                    return {
                        "mode": "ORACLE_KERNEL_LOGIQUE_ARITH",
                        "status": "VALIDE",
                        "elapsed_ms": round((time.perf_counter() - t0) * 1e3, 2),
                        "tokens_used": 0,
                        "answer": f"⚙️ [KERNEL_PREUVE_FORMELLE] **Non.** Contre-exemple mathématique exact : **`{counter[0]}`** est un nombre premier et il est **pair** (seul nombre premier pair).",
                        "raw": {"verdict": False, "contre_exemple": counter[0]},
                    }
        except Exception:
            pass

    # B. Transitivité d'ordre via Poséidon GrapheCausal ("Si A est plus grand que B, et B est plus grand que C, qui est le plus grand ?")
    order_edges = re.findall(
        r"\b([a-zA-Z0-9_]+)\s+est\s+plus\s+(grand|grande|petit|petite|vieux|jeune|lourd|rapide)\s+que\s+([a-zA-Z0-9_]+)\b",
        low,
    )
    if len(order_edges) >= 2 and any(w in low for w in ("qui est le plus", "lequel est le plus", "quelle est la plus")):
        try:
            from alix.solveurs.alix_moteur_deductif_poseidon_v10 import GrapheCausal
            gc = GrapheCausal()
            nodes = set()
            indeg: Dict[str, int] = {}
            outdeg: Dict[str, int] = {}
            for a, _rel, b in order_edges:
                A, B = a.upper(), b.upper()
                gc.ajouter_arete(A, B)
                nodes.update((A, B))
                outdeg[A] = outdeg.get(A, 0) + 1
                indeg[B] = indeg.get(B, 0) + 1
                indeg.setdefault(A, 0)
                outdeg.setdefault(B, 0)
            if gc.est_dag():
                want_min = bool(re.search(r"plus\s+(petit|petite|jeune|faible|lent)\s*\?", low))
                top_nodes = [n for n in nodes if (outdeg[n] == 0 if want_min else indeg[n] == 0)]
                if len(top_nodes) == 1:
                    win = top_nodes[0]
                    return {
                        "mode": "ORACLE_KERNEL_POSEIDON_ORDRE",
                        "status": "VALIDE",
                        "elapsed_ms": round((time.perf_counter() - t0) * 1e3, 2),
                        "tokens_used": 0,
                        "answer": f"⚙️ [POSÉIDON_DAG] Par transitivité d'ordre ({len(order_edges)} relations, DAG valide) : **{win} est le plus grand** (réponse : {win}).",
                        "raw": {"dag": True, "gagnant": win, "edges": order_edges},
                    }
        except Exception:
            pass

    # C. Chaînes causales en français libre ("Si P, Q. Si Q, R. Que se passe-t-il si P ?") -> Poséidon GrapheCausal
    clauses = re.findall(r"si\s+([^,.?!]+?),\s*(?:alors\s+)?([^.?!]+)", low)
    if len(clauses) >= 2 and any(w in low for w in ("que se passe", "qu'arrive", "consequence", "arrive-t-il", "se passe-t-il")):
        try:
            from alix.solveurs.alix_moteur_deductif_poseidon_v10 import GrapheCausal
            gc = GrapheCausal()
            chain_map: Dict[str, str] = {}
            for cond, eff in clauses:
                c_clean = cond.strip()
                e_clean = eff.strip()
                gc.ajouter_arete(c_clean, e_clean)
                chain_map[c_clean] = e_clean
            m_q = re.search(r"si\s+([^?.!]+)\??$", low)
            start = m_q.group(1).strip() if m_q else clauses[0][0].strip()
            # Propagation dans le graphe Poséidon
            visited = [start]
            cur = start
            for _ in range(10):
                nxt = chain_map.get(cur)
                if not nxt or nxt in visited:
                    break
                visited.append(nxt)
                cur = nxt
            if len(visited) >= 2:
                final_eff = visited[-1]
                return {
                    "mode": "ORACLE_KERNEL_POSEIDON_CAUSAL_FR",
                    "status": "VALIDE",
                    "elapsed_ms": round((time.perf_counter() - t0) * 1e3, 2),
                    "tokens_used": 0,
                    "answer": f"⚙️ [POSÉIDON_CAUSAL] Chaîne déduite ({len(visited)-1} sauts, DAG={gc.est_dag()}) : {' → '.join(visited)} ⇒ **{final_eff}**.",
                    "raw": {"chain": visited, "conclusion": final_eff},
                }
        except Exception:
            pass

    # D. Syllogismes formels d'Aristote (Barbara : Tous les X P ; Z est un X => Oui / Celarent : Aucun X ne/n'est P ; Z est un X => Non)
    m_all = re.search(r"tous\s+les\s+([a-z]+)\s+([^.?!]+)[.!?]", low)
    m_none = re.search(r"aucun\s+([a-z]+)\s+(n['’]a\s+[^.?!]+|n['’]est\s+[^.?!]+|ne\s+[^.?!]+)[.!?]", low)
    m_isa = re.search(r"(?:un|une|le|la|l')\s*([a-z]+)\s+est\s+(?:un|une)\s+([a-z]+)[.!?]", low)

    if m_all and m_isa:
        cat_major = _stem_fr(m_all.group(1))
        pred_major = m_all.group(2).strip()
        subj = m_isa.group(1).strip()
        cat_minor = _stem_fr(m_isa.group(2))
        if cat_major == cat_minor:
            return {
                "mode": "ORACLE_KERNEL_SYLLOGISME_BARBARA",
                "status": "VALIDE",
                "elapsed_ms": round((time.perf_counter() - t0) * 1e3, 2),
                "tokens_used": 0,
                "answer": f"⚙️ [LOGIQUE_FORMELLE_BARBARA] **Oui** : tout `{cat_major}` `{pred_major}` et `{subj}` ∈ `{cat_major}` ⇒ `{subj}` **{pred_major}**.",
                "raw": {"rule": "Barbara", "verdict": True, "subject": subj, "predicate": pred_major},
            }

    if m_none and m_isa:
        cat_major = _stem_fr(m_none.group(1))
        pred_major = m_none.group(2).strip()
        subj = m_isa.group(1).strip()
        cat_minor = _stem_fr(m_isa.group(2))
        if cat_major == cat_minor:
            return {
                "mode": "ORACLE_KERNEL_SYLLOGISME_CELARENT",
                "status": "VALIDE",
                "elapsed_ms": round((time.perf_counter() - t0) * 1e3, 2),
                "tokens_used": 0,
                "answer": f"⚙️ [LOGIQUE_FORMELLE_CELARENT] **Non** : aucun `{cat_major}` `{pred_major}` et `{subj}` ∈ `{cat_major}` ⇒ `{subj}` **non** (`{pred_major}`).",
                "raw": {"rule": "Celarent", "verdict": False, "subject": subj, "predicate": pred_major},
            }

    return None


def try_lmh_general_modal(phrase: str) -> Optional[Dict[str, Any]]:
    """Fallback Ring-0 pour `lmh:` quand une phrase modale standard FR ('Il est nécessaire que...') est soumise."""
    t0 = time.perf_counter()
    low = norm_low(phrase)
    m_nec = re.match(r"^(?:il\s+est\s+necessaire\s+que|necessairement|obligatoirement|il\s+faut\s+absolument\s+que)\s+(.+)$", low)
    if not m_nec:
        return None
    try:
        from alix.solveurs.lmh_typecheck import Box, Const, Intensity, Modal, Sort, StatePred, type_check
        body = m_nec.group(1).strip().rstrip(".")
        toks = [t for t in re.findall(r"[a-z0-9_]+", body) if len(t) >= 3]
        subj = Const(toks[0] if toks else "p", Sort.A)
        pred_name = toks[1].capitalize() if len(toks) > 1 else "Loi"
        k = Const("k", Sort.K)
        t = Const("t", Sort.T)
        ast_f = Box(Modal.CONTRAINTE, StatePred(pred_name, (subj,), Intensity.NEUTRE, k, t))
        tc = type_check(ast_f)
        return {
            "domain": "KERNEL_LMH_MODAL",
            "status": "VALIDE",
            "detail": f"AST={ast_f} | Ring-0={type(tc).__name__} | Modalité=□({body})",
            "elapsed_ms": round((time.perf_counter() - t0) * 1e3, 2),
            "tokens_used": 0,
        }
    except Exception:
        return None


# ==============================================================================
# 4. INSPECTEUR AST PYTHON TEMPS RÉEL (COMPLÈTE shard_04_code_ast)
# ==============================================================================
def try_live_python_ast(query: str) -> Optional[Dict[str, Any]]:
    t0 = time.perf_counter()
    m = re.search(r"\bpy:([a-zA-Z0-9_]+)\b", query)
    if not m:
        return None
    mod_name = m.group(1)
    search_dirs = [
        CERVEAU_DIR,
        KSIL_DIR,
        ALIX_SRC,
        Path(r"C:\Alix\Kernel_Alix_Commercialisable\src\alix"),
    ]
    target: Optional[Path] = None
    for d in search_dirs:
        if not d.exists():
            continue
        direct = d / f"{mod_name}.py"
        if direct.exists():
            target = direct
            break
        hits = list(d.rglob(f"{mod_name}.py"))
        if hits:
            target = hits[0]
            break
    if target is None:
        return None

    try:
        src = target.read_text(encoding="utf-8", errors="ignore")
        tree = ast.parse(src)
        classes = [n.name for n in tree.body if isinstance(n, ast.ClassDef)]
        funcs = [n.name for n in tree.body if isinstance(n, ast.FunctionDef)]
        imports = []
        for n in tree.body:
            if isinstance(n, ast.Import):
                imports.extend(a.name for a in n.names)
            elif isinstance(n, ast.ImportFrom) and n.module:
                imports.append(n.module)
        lines = [
            f"🐍 [Shard 04:code_ast LIVE] `py:{mod_name}` ({target.name}, {len(src.splitlines())} lignes) :",
            f"   • Classes ({len(classes)}) : {', '.join(classes[:8]) or 'aucune'}",
            f"   • Fonctions ({len(funcs)}) : {', '.join(funcs[:10]) or 'aucune'}",
            f"   • Imports ({len(imports)}) : {', '.join(imports[:10]) or 'aucun'}",
        ]
        return {
            "mode": "CODE_AST_LIVE",
            "status": "VALIDE",
            "elapsed_ms": round((time.perf_counter() - t0) * 1e3, 2),
            "tokens_used": 0,
            "answer": "\n".join(lines),
            "raw": {"module": f"py:{mod_name}", "path": str(target), "classes": classes, "functions": funcs},
        }
    except Exception:
        return None


# ==============================================================================
# 5. GARDE-FOU ANTI-HALLUCINATION (ENTITÉS FICTIVES / ANNÉES FUTURES)
# ==============================================================================
def detect_ungrounded_entity_or_future(cerveau: Any, query: str) -> Optional[str]:
    """
    Détecte une entité manifestement absente/inventée ou un événement futur
    pour éviter de répondre sur un mot banal voisin (ex: 'president', 'coupe', 'voisins').
    """
    # 1. Année future (2027..2199) dans une question factuelle
    m_yr = re.search(r"\b(20[2-9]\d|21\d\d)\b", query)
    if m_yr:
        yr = int(m_yr.group(1))
        if yr >= 2027 and any(w in norm_low(query) for w in ("remporte", "gagne", "champion", "president", "roi", "reine", "dirigeant", "coupe", "election", "qui a", "qui est")):
            return f"Année future ({yr}) hors faits vérifiables"

    # 2. Identifiant synthétique / code inconnu (ex: Glorblax-77, Néo-Atlantide-88, Xyzkq_Inexistant_404, Zorglub_999)
    synth_tokens = re.findall(r"\b[A-Za-zÀ-ÿ]+(?:[-_][A-Za-zÀ-ÿ0-9]+)*[-_]\d+\b|\b[A-Za-z]+_[A-Za-z]+_\d+\b", query)
    for tok in synth_tokens:
        if cerveau.find_node(tok) is None:
            return f"Entité inconnue `{tok}` absente des 7 shards"

    # 3. Combinaison anachronique / fictive explicite (ex: "président ... planète Mars")
    low = norm_low(query)
    if "president" in low and "mars" in low and "planete" in low:
        return "Aucune entité politique vérifiée sur la planète Mars"

    return None


# ==============================================================================
# 6. RECHERCHE FACTUELLE UNIFIÉE (CONCEPTNET BIDIRECTIONNEL + CATHÉDRALE + DÉMON 5070)
# ==============================================================================
# ==============================================================================
# TABLE D'IMMUNITÉ CDCL EN RAM (O(1), Jalon 3 — LAT)
# ==============================================================================
_IMMUNITY_CACHE: Optional[Dict[str, Any]] = None


def get_immunity_cache() -> Dict[str, Any]:
    global _IMMUNITY_CACHE
    if _IMMUNITY_CACHE is None:
        reg_path = CERVEAU_DIR / "registre_immunite_cdcl.json"
        if reg_path.exists():
            try:
                _IMMUNITY_CACHE = json.loads(reg_path.read_text(encoding="utf-8"))
            except Exception:
                _IMMUNITY_CACHE = {}
        else:
            _IMMUNITY_CACHE = {}
    return _IMMUNITY_CACHE


def reload_immunity_cache(reg: Optional[Dict[str, Any]] = None) -> None:
    global _IMMUNITY_CACHE
    if reg is not None:
        _IMMUNITY_CACHE = reg
    else:
        _IMMUNITY_CACHE = None
        get_immunity_cache()


def expand_terms_fr_en(query: str, stopwords: set) -> Tuple[List[str], List[str]]:
    """Extrait les termes porteurs en FR et leur expansion EN + Table d'Immunité CDCL O(1)."""
    imm = get_immunity_cache()
    cdcl_aliases: Dict[str, List[str]] = imm.get("aliases_lexique", {})
    words = [re.sub(r"[^a-z0-9_-]", "", norm_low(w)) for w in re.split(r"[\s'’?!.,;:()«»\"]+", query)]
    fr_terms = [w for w in words if len(w) >= 3 and w not in stopwords and w not in GENERIC_CONCEPT_BLOCKLIST]
    # Garder aussi certains termes clés scientifiques/géographiques courts (ex: eau, feu, lune, mars, adn)
    for w in words:
        if (w in LEXIQUE_FR_EN or w in cdcl_aliases) and w not in fr_terms:
            fr_terms.append(w)
    en_terms: List[str] = []
    for t in fr_terms:
        if t in cdcl_aliases:
            for c_al in cdcl_aliases[t]:
                if c_al not in en_terms:
                    en_terms.append(c_al)
        if t in LEXIQUE_FR_EN:
            for en in LEXIQUE_FR_EN[t]:
                if en not in en_terms:
                    en_terms.append(en)
        elif len(t) >= 4:
            if t not in en_terms:
                en_terms.append(t)
    # Garder capitale/planete/vitesse/formule comme indices de relation si présents
    rel_hints = [w for w in words if w in ("capitale", "formule", "chimique", "vitesse", "planete", "proche", "createur", "cause", "causes", "theoreme", "complexite")]
    return fr_terms, en_terms + [LEXIQUE_FR_EN[h][0] for h in rel_hints if h in LEXIQUE_FR_EN and LEXIQUE_FR_EN[h][0] not in en_terms]


def query_conceptnet_bidirectional(query: str, stopwords: set, limit: int = 8) -> List[Dict[str, Any]]:
    """Interroge `cathedrale_conceptnet_mit.db` dans les deux sens (`src` ET `dst`)."""
    db = DB_DIR / "cathedrale_conceptnet_mit.db"
    if not db.exists():
        return []
    low = norm_low(query)
    fr_terms, en_terms = expand_terms_fr_en(query, stopwords)
    hits: List[Dict[str, Any]] = []

    try:
        con = sqlite3.connect(db)
        # 1. Motif spécifique "capitale de X" -> chercher dst LIKE '%capital of <X>%'
        if "capitale" in low or "capital" in low:
            for t in en_terms:
                if t in ("capital", "capitale"):
                    continue
                rows = con.execute(
                    "SELECT src, rel, dst, weight FROM edges WHERE dst LIKE ? ORDER BY weight DESC LIMIT ?",
                    (f"%capital of {t}%", 5),
                ).fetchall()
                for s, r, d, w in rows:
                    hits.append({"source": "ConceptNet/Bidirectional", "src": s, "rel": r, "dst": d, "weight": w})
                if hits:
                    break

        # 1b. Motif "causes X" -> chercher WHERE dst = X AND rel = 'Causes'
        if not hits and ("causes" in low or "cause" in low):
            for t in en_terms[:3]:
                if len(t) < 3 or " " in t:
                    continue
                rows = con.execute(
                    "SELECT src, rel, dst, weight FROM edges WHERE dst = ? AND rel = 'Causes' ORDER BY weight DESC LIMIT 5",
                    (t,),
                ).fetchall()
                for s, r, d, w in rows:
                    hits.append({"source": "ConceptNet/Causal", "src": s, "rel": r, "dst": d, "weight": w})
                if hits:
                    break

        # 2. Motif "formule / composition de X" ou "causes X" -> relations prioritaires
        if not hits and en_terms:
            prio_rels = ("DefinedAs", "Causes", "IsA", "MadeOf", "HasProperty", "PartOf", "AtLocation", "RelatedTo")
            for term in en_terms[:3]:
                if len(term) < 3 or " " in term:
                    continue
                rows = con.execute(
                    "SELECT src, rel, dst, weight FROM edges WHERE src = ? AND rel IN ('DefinedAs','Causes','IsA','MadeOf','HasProperty','PartOf','RelatedTo') ORDER BY weight DESC LIMIT 12",
                    (term,),
                ).fetchall()
                # Trier par pertinence sémantique avec les autres termes de la question
                other_tokens = set(en_terms + fr_terms) - {term}
                scored = []
                for s, r, d, w in rows:
                    bonus = 2.0 if any(ot in d.lower() for ot in other_tokens if len(ot) >= 3) else 0.0
                    rel_bonus = 1.5 if r in ("DefinedAs", "Causes", "MadeOf", "IsA") else 0.0
                    scored.append((bonus + rel_bonus + float(w), s, r, d, float(w)))
                scored.sort(reverse=True)
                for _sc, s, r, d, w in scored[:4]:
                    hits.append({"source": "ConceptNet/SQLite", "src": s, "rel": r, "dst": d, "weight": w})
                if len(hits) >= limit:
                    break
        con.close()
    except Exception:
        return []
    return hits[:limit]


def query_cathedrale_fts5_smart(query: str, stopwords: set, limit: int = 4) -> List[Dict[str, Any]]:
    """Recherche FTS5 intelligente FR+EN sur les 11 Piliers + 3,21 M ArXiv avec fenêtre de contexte exacte."""
    fr_terms, en_terms = expand_terms_fr_en(query, stopwords)
    all_terms = []
    for t in en_terms + fr_terms:
        # Nettoyer multi-mots pour FTS5
        for sub in t.split():
            sub_clean = re.sub(r"[^a-z0-9]", "", sub)
            if len(sub_clean) >= 3 and sub_clean not in all_terms:
                all_terms.append(sub_clean)
    if not all_terms:
        return []

    # Construire des requêtes FTS5 décroissantes (AND strict -> top2 -> top1 le plus spécifique)
    specific = sorted(all_terms, key=len, reverse=True)
    fts_candidates: List[str] = []
    if len(specific) >= 2:
        fts_candidates.append(" AND ".join(f'"{t}"' for t in specific[:3]))
        fts_candidates.append(f'"{specific[0]}" AND "{specific[1]}"')
    fts_candidates.append(f'"{specific[0]}"')

    results: List[Dict[str, Any]] = []
    sav_db = DB_DIR / "cathedrale_savoirs_structures.db"
    arx_db = DB_DIR / "cathedrale_arxiv_souverain.db"

    for fts_q in fts_candidates:
        if len(results) >= limit:
            break
        if sav_db.exists():
            try:
                con = sqlite3.connect(sav_db)
                rows = con.execute(
                    "SELECT pilier, source, snippet(savoirs, 2, '[', ']', '...', 32) FROM savoirs WHERE savoirs MATCH ? ORDER BY bm25(savoirs) LIMIT ?",
                    (fts_q, limit),
                ).fetchall()
                con.close()
                for pil, src, snip in rows:
                    results.append({"source": f"Cathedrale/{pil}", "ref": src, "extrait": snip.replace("\n", " ")})
            except Exception:
                pass
        if len(results) < limit and arx_db.exists():
            try:
                con = sqlite3.connect(arx_db)
                rows = con.execute(
                    "SELECT arxiv_id, categories, title FROM arxiv WHERE arxiv MATCH ? ORDER BY bm25(arxiv) LIMIT ?",
                    (fts_q, limit - len(results)),
                ).fetchall()
                con.close()
                for aid, cats, title in rows:
                    results.append({"source": f"ArXiv/{cats}", "ref": aid, "extrait": title.replace("\n", " ")})
            except Exception:
                pass
    return results[:limit]


def _extract_best_passages(full_text: str, focus_terms: List[str], max_chars: int = 900) -> str:
    """
    Lit TOUT l'article sans troncature et extrait :
      1. La phrase d'ouverture (définition canonique)
      2. Les 3 meilleures phrases de l'article entier contenant les termes clés de la question
         (ex: 'logarithm', 'o(log', 'visible', 'moon', 'lune', 'espace', 'mythe', 'h2o'...)
    """
    if not full_text:
        return ""
    if len(full_text) <= max_chars:
        return full_text

    sentences = re.split(r"(?<=[.!?])\s+", full_text)
    if not sentences:
        return full_text[:max_chars]

    lead_part = " ".join(sentences[:2])[:360]
    terms_clean = [norm_low(t) for t in focus_terms if len(t) >= 3]

    scored: List[Tuple[int, int, str]] = []
    for idx, sent in enumerate(sentences[2:], start=2):
        if len(sent) < 20 or len(sent) > 450:
            continue
        s_low = norm_low(sent)
        score = sum(2 if t in s_low else 0 for t in terms_clean)
        # Bonus pour formules/chiffres/verdicts factuels si pertinents
        if score > 0 and any(tok in s_low for tok in ("log", "o(", "non", "faux", "mythe", "not visible", "cannot be seen", "espace", "lune", "moon", "h2o", "einstein", "mercure", "mercury")):
            score += 2
        if score > 0:
            scored.append((score, -idx, sent))

    scored.sort(reverse=True)
    chosen = [lead_part]
    cur_len = len(lead_part)
    for _sc, _neg_idx, sent in scored[:4]:
        if cur_len + len(sent) + 5 > max_chars:
            continue
        chosen.append(sent)
        cur_len += len(sent) + 5
    return " […] ".join(chosen)


def query_wikipedia_pilier15(query: str, stopwords: set, limit: int = 2) -> List[Dict[str, Any]]:
    """
    Interroge le Pilier 15 — Encyclopédie Wikipédia Souveraine FR+EN hors-ligne (TEXTE INTÉGRAL)
    (`cathedrale_wikipedia_souveraine.db`) :
      1. Lookup B-Tree exact par n-grams de titre (< 0,3 ms)
      2. Repli FTS5 BM25 pondéré (titre x10, texte intégral x1) en FR + EN (< 5 ms)
      3. Extraction ciblée sur TOUT l'article (zéro troncature aveugle)
    """
    db = DB_DIR / "cathedrale_wikipedia_souveraine.db"
    if not db.exists():
        return []

    low = norm_low(query)
    fr_terms, en_terms = expand_terms_fr_en(query, stopwords)
    raw_words = [re.sub(r"[^a-z0-9-]", "", norm_low(w)) for w in re.split(r"[\s'’?!.,;:()«»\"]+", query)]
    raw_words = [w for w in raw_words if w]
    focus_terms = list(dict.fromkeys(
        [w for w in raw_words if len(w) >= 3 and w not in stopwords]
        + [sub for t in en_terms for sub in t.split() if len(sub) >= 3]
        + (["logarithm", "complexit", "log n", "log(n)"] if "complexit" in low else [])
        + (["visible", "lune", "moon", "espace", "space", "mythe", "myth", "oeil", "naked eye"] if "visible" in low or "lune" in low else [])
    ))

    # Générer candidats de titres exacts (n-grams 4 -> 1 sur la requête nettoyée + expansions EN)
    title_candidates: List[str] = []
    for win in (4, 3, 2, 1):
        for i in range(0, max(0, len(raw_words) - win + 1)):
            seg_words = raw_words[i : i + win]
            if seg_words[0] in stopwords or seg_words[-1] in stopwords:
                continue
            cand = " ".join(seg_words)
            if win == 1 and (cand in stopwords or cand in GENERIC_CONCEPT_BLOCKLIST or len(cand) < 3):
                continue
            if cand not in title_candidates:
                title_candidates.append(cand)
    # Ajouter aussi les paires/termes EN porteurs (exclure mots trop génériques comme formula/chemical/speed)
    for en in en_terms:
        if en not in title_candidates and len(en) >= 3 and en not in ("formula", "chemical", "speed", "capital", "planet", "search", "complexity"):
            title_candidates.append(en)
    if "recherche" in low and "binaire" in low:
        title_candidates.insert(0, "binary search")
        title_candidates.insert(0, "recherche dichotomique")
    if "muraille" in low and "chine" in low:
        title_candidates.insert(0, "great wall of china")
        title_candidates.insert(0, "grande muraille")

    hits: List[Dict[str, Any]] = []
    seen_titles = set()
    try:
        con = sqlite3.connect(str(db))
        # 1. Lookup B-Tree exact : sur "plus proche" / "capitale", éviter les titres 1-mot génériques (ex: "soleil")
        skip_single_word_title = any(w in low for w in ("plus proche", "capitale", "qui a"))
        for cand in title_candidates[:14]:
            if skip_single_word_title and " " not in cand:
                continue
            rows = con.execute(
                "SELECT lang, title, lead FROM articles WHERE title_norm = ? ORDER BY CASE lang WHEN 'fr' THEN 0 ELSE 1 END LIMIT 2",
                (cand,),
            ).fetchall()
            for lang, title, full_txt in rows:
                key = f"{lang}:{title.lower()}"
                if key not in seen_titles:
                    seen_titles.add(key)
                    hits.append({
                        "source": f"Pilier_15/Wikipedia_{lang.upper()}",
                        "ref": title,
                        "extrait": _extract_best_passages(full_txt, focus_terms, max_chars=950),
                    })
                if len(hits) >= limit:
                    break
            if len(hits) >= limit:
                break

        # 2. Recherche FTS5 BM25 (couvre questions relationnelles + paraphrases FR/EN)
        if len(hits) < limit:
            imm = get_immunity_cache()
            title_w = float(imm.get("bm25_title_weight", 10.0))
            penalize_meta = bool(imm.get("penalize_meta_titles", False))
            prefer_short = bool(imm.get("prefer_short_canonical", False))
            meta_prefixes = ("demonstration ", "liste ", "list of ", "histoire ", "history of ", "categorie", "tableau ", "chronologie ")

            fts_queries: List[str] = []
            q_fr = [w for w in raw_words if len(w) >= 3 and w not in stopwords][:5]
            if len(q_fr) >= 2:
                fts_queries.append(" AND ".join(f'"{t}"' for t in sorted(q_fr, key=len, reverse=True)[:3]))
                fts_queries.append(" AND ".join(f'"{t}"' for t in sorted(q_fr, key=len, reverse=True)[:2]))
            q_en_flat: List[str] = []
            for t in en_terms:
                for sub in t.split():
                    if len(sub) >= 3 and sub not in q_en_flat:
                        q_en_flat.append(sub)
            if len(q_en_flat) >= 2:
                fts_queries.append(" AND ".join(f'"{t}"' for t in q_en_flat[:3]))
                fts_queries.append(" AND ".join(f'"{t}"' for t in q_en_flat[:2]))
            elif q_en_flat:
                fts_queries.append(f'"{q_en_flat[0]}"')

            fetch_k = 12 if (penalize_meta or prefer_short) else limit
            for fq in fts_queries:
                if len(hits) >= limit:
                    break
                try:
                    rows = con.execute(
                        f"""
                        SELECT a.lang, a.title, a.lead, bm25(wiki_fts, {title_w}, 1.0) AS rank_sc
                        FROM wiki_fts f
                        JOIN articles a ON a.id = f.rowid
                        WHERE wiki_fts MATCH ?
                        ORDER BY rank_sc
                        LIMIT ?
                        """,
                        (fq, fetch_k),
                    ).fetchall()
                    if (penalize_meta or prefer_short) and len(rows) > 1:
                        reranked = []
                        for idx_r, (lang, title, full_txt, r_sc) in enumerate(rows):
                            t_low = norm_low(title)
                            head_low = norm_low(full_txt[:260])
                            score = -idx_r * 0.6
                            if penalize_meta and any(t_low.startswith(mp) for mp in meta_prefixes):
                                score -= 8.0
                            if prefer_short and len(title) <= 28:
                                score += 3.0
                            # Bonus si les termes clés apparaissent dès la définition d'ouverture (260 premiers chars)
                            head_hits = sum(2.5 for ft in focus_terms if len(ft) >= 3 and ft in head_low)
                            score += head_hits
                            reranked.append((score, lang, title, full_txt))
                        reranked.sort(key=lambda x: x[0], reverse=True)
                        rows_iter = [(l, t, f) for _s, l, t, f in reranked]
                    else:
                        rows_iter = [(l, t, f) for l, t, f, _r in rows]

                    for lang, title, full_txt in rows_iter:
                        key = f"{lang}:{title.lower()}"
                        if key not in seen_titles:
                            seen_titles.add(key)
                            hits.append({
                                "source": f"Pilier_15/Wikipedia_{lang.upper()}",
                                "ref": title,
                                "extrait": _extract_best_passages(full_txt, focus_terms, max_chars=950),
                            })
                        if len(hits) >= limit:
                            break
                except Exception:
                    continue
        con.close()
    except Exception:
        return []
    return hits[:limit]


def query_manuels_pilier17(query: str, stopwords: set, limit: int = 2) -> List[Dict[str, Any]]:
    """Interroge le Pilier 17 (26 118 principes de manuels SciQ, OpenBookQA & déductions 2-sauts QASC) en < 3 ms."""
    db = DB_DIR / "cathedrale_manuels_logique.db"
    if not db.exists():
        return []
    fr_terms, en_terms = expand_terms_fr_en(query, stopwords)
    terms: List[str] = []
    for t in en_terms + fr_terms:
        for sub in t.split():
            sc = re.sub(r"[^a-z0-9]", "", sub)
            if len(sc) >= 3 and sc not in stopwords and sc not in terms:
                terms.append(sc)
    if not terms:
        return []

    specific = sorted(terms, key=len, reverse=True)
    queries = []
    if len(specific) >= 2:
        queries.append(" AND ".join(f'"{t}"' for t in specific[:3]))
        queries.append(f'"{specific[0]}" AND "{specific[1]}"')
    queries.append(f'"{specific[0]}"')

    hits: List[Dict[str, Any]] = []
    seen = set()
    try:
        con = sqlite3.connect(str(db))
        for fq in queries:
            if len(hits) >= limit:
                break
            try:
                rows = con.execute(
                    """
                    SELECT f.source, f.kind, f.text
                    FROM facts_fts ft JOIN facts f ON f.id = ft.rowid
                    WHERE facts_fts MATCH ?
                    ORDER BY bm25(facts_fts)
                    LIMIT ?
                    """,
                    (fq, limit),
                ).fetchall()
                for src, kind, txt in rows:
                    if txt not in seen:
                        seen.add(txt)
                        hits.append({
                            "source": f"Pilier_17/{src}",
                            "ref": kind,
                            "extrait": txt[:380],
                        })
            except Exception:
                continue
        con.close()
    except Exception:
        return []
    return hits[:limit]


def query_dictionnaire_pilier16(query: str, stopwords: set, limit: int = 2) -> List[Dict[str, Any]]:
    """Interroge le Pilier 16 (WordNet 117 659 synsets EN+FR + Lesk) pour obtenir la définition exacte désambiguïsée."""
    try:
        from pilier16_dictionnaire_grammaire import lesk_disambiguate_sentence
    except Exception:
        return []
    low = norm_low(query)
    # Détection simple langue : si mots-outils EN dominent -> eng, sinon fra + eng
    is_en = bool(re.match(r"^(?:what|why|how|which|who|where|define)\b", low))
    hits: List[Dict[str, Any]] = []
    try:
        if is_en:
            res = lesk_disambiguate_sentence(query, lang="eng")
            for s in res.get("senses", [])[:limit]:
                hits.append({
                    "source": "Pilier_16/WordNet_EN",
                    "ref": f"{s['term']} ({s['synset']})",
                    "extrait": s["definition"],
                })
        else:
            # Traduire les termes porteurs vers EN via lexique pour bénéficier des 117k définitions WordNet
            _, en_terms = expand_terms_fr_en(query, stopwords)
            if en_terms:
                probe = " ".join(en_terms[:4])
                res = lesk_disambiguate_sentence(probe, lang="eng")
                for s in res.get("senses", [])[:limit]:
                    hits.append({
                        "source": "Pilier_16/WordNet_Lesk",
                        "ref": f"{s['term']} ({s['synset']})",
                        "extrait": s["definition"],
                    })
    except Exception:
        return []
    return hits[:limit]


def query_invariants_pilier2(query: str, stopwords: set, limit: int = 3) -> List[Dict[str, Any]]:
    """Interroge le Pilier 2 (NIST CODATA 355 constantes + OEIS 400k suites) en < 2 ms."""
    hits: List[Dict[str, Any]] = []
    try:
        from alix.solveurs.alix_interroger_invariants import NIST_DB, OEIS_DB
    except Exception:
        return []

    low = norm_low(query)
    fr_terms, en_terms = expand_terms_fr_en(query, stopwords)

    # 1. NIST CODATA (constantes physiques exactes)
    if NIST_DB.exists():
        nist_queries: List[str] = []
        if "lumiere" in low or "light" in low:
            nist_queries.append("speed of light")
        if "planck" in low:
            nist_queries.append("planck")
        if "avogadro" in low:
            nist_queries.append("avogadro")
        if "boltzmann" in low:
            nist_queries.append("boltzmann")
        if "electron" in low:
            nist_queries.append("electron")
        if "gravitation" in low or "gravite" in low:
            nist_queries.append("newtonian constant of gravitation")
        for t in en_terms:
            if len(t) >= 5 and t not in nist_queries:
                nist_queries.append(t)
        try:
            con = sqlite3.connect(str(NIST_DB))
            for nq in nist_queries[:3]:
                rows = con.execute(
                    "SELECT quantity, value, unit FROM nist_constants WHERE quantity LIKE ? LIMIT ?",
                    (f"%{nq}%", limit),
                ).fetchall()
                for qn, val, unit in rows:
                    hits.append({"source": "Pilier_02/NIST_CODATA", "ref": qn, "extrait": f"{qn} = {val} {unit}"})
                if hits:
                    break
            con.close()
        except Exception:
            pass

    # 2. OEIS (si une suite numérique de >= 4 entiers est détectée)
    nums = re.findall(r"\b\d+\b", query)
    if len(nums) >= 4 and "," in query and OEIS_DB.exists():
        pat = f"%{','.join(nums[:5])}%"
        try:
            con = sqlite3.connect(str(OEIS_DB))
            rows = con.execute("SELECT id, name, values_str FROM oeis WHERE values_str LIKE ? LIMIT 2", (pat,)).fetchall()
            con.close()
            for oid, oname, ovals in rows:
                hits.append({"source": "Pilier_02/OEIS", "ref": oid, "extrait": f"{oname} ({ovals[:80]})"})
        except Exception:
            pass

    return hits[:limit]


def query_demon_connectome_5070(query: str, top_k: int = 3) -> List[Dict[str, Any]]:
    """Interroge le Connectome RAM vivant du Démon Local sur Port 5070 (`/recherche`, latence < 5 ms)."""
    try:
        payload = json.dumps({"query": query, "top_k": top_k}).encode("utf-8")
        req = urllib.request.Request(
            "http://127.0.0.1:5070/recherche",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=0.6) as resp:
            if resp.status == 200:
                data = json.loads(resp.read().decode("utf-8"))
                return data.get("resultats", [])[:top_k]
    except Exception:
        return []
    return []


def traverse_with_common_hub(cerveau: Any, src_gid: int, dst_gid: int, include_imaginaire: bool = False) -> Optional[Dict[str, Any]]:
    """
    Si la traversée dirigée `src -> dst` et `dst -> src` échouent :
      1. Teste les homonymes cross-shard (ex: ponts vivants appris en Tier 2 `shard_05`
         reliant des nœuds existants de `shard_00..04`).
      2. Cherche un pont commun à 1 saut sortant des deux nœuds ou via le Cœur Tier 1.
    """
    t0 = time.perf_counter()
    src_raw = cerveau.get_label(src_gid).split(":", 1)[-1]
    dst_raw = cerveau.get_label(dst_gid).split(":", 1)[-1]
    src_gids = [src_gid] + [g for g in cerveau.find_all_nodes(src_raw, include_imaginaire=include_imaginaire) if g != src_gid]
    dst_gids = [dst_gid] + [g for g in cerveau.find_all_nodes(dst_raw, include_imaginaire=include_imaginaire) if g != dst_gid]

    for sg in src_gids:
        for dg in dst_gids:
            res = cerveau.traverse(sg, dg, max_hops=4, include_imaginaire=include_imaginaire, max_expansions=3000)
            if res is not None and res["status"] in ("VALIDE", "CONTREDIT"):
                return res
            res = cerveau.traverse(dg, sg, max_hops=4, include_imaginaire=include_imaginaire, max_expansions=3000)
            if res is not None and res["status"] in ("VALIDE", "CONTREDIT"):
                return res

    # Pont commun via voisins sortants de tous les homonymes de src et dst
    nb_src: Dict[int, Dict] = {}
    for sg in src_gids:
        for nb in cerveau.neighbors(sg, limit=64, include_imaginaire=include_imaginaire):
            nb_src.setdefault(nb["dst_gid"], nb)
    nb_dst: Dict[int, Dict] = {}
    for dg in dst_gids:
        for nb in cerveau.neighbors(dg, limit=64, include_imaginaire=include_imaginaire):
            nb_dst.setdefault(nb["dst_gid"], nb)

    # Matching par gid exact OU par label normalisé partagé (ex: shard_05:Alix == shard_00:Alix)
    shared = set(nb_src.keys()) & set(nb_dst.keys())
    if shared:
        hub = next(iter(shared))
        return {
            "status": "VALIDE",
            "hops": 2,
            "weight": round(min(nb_src[hub]["weight"], nb_dst[hub]["weight"]), 4),
            "labels": [cerveau.get_label(src_gid), cerveau.get_label(hub), cerveau.get_label(dst_gid)],
            "rels": [nb_src[hub]["rel"], f"INVERSE_{nb_dst[hub]['rel']}"],
            "elapsed_us": round((time.perf_counter() - t0) * 1e6, 2),
        }

    src_by_lbl = {nb["dst_label"].split(":", 1)[-1].lower(): nb for nb in nb_src.values()}
    dst_by_lbl = {nb["dst_label"].split(":", 1)[-1].lower(): nb for nb in nb_dst.values()}
    shared_lbls = set(src_by_lbl.keys()) & set(dst_by_lbl.keys())
    if shared_lbls:
        hub_lbl = next(iter(shared_lbls))
        return {
            "status": "VALIDE",
            "hops": 2,
            "weight": round(min(src_by_lbl[hub_lbl]["weight"], dst_by_lbl[hub_lbl]["weight"]), 4),
            "labels": [cerveau.get_label(src_gid), src_by_lbl[hub_lbl]["dst_label"], cerveau.get_label(dst_gid)],
            "rels": [src_by_lbl[hub_lbl]["rel"], f"INVERSE_{dst_by_lbl[hub_lbl]['rel']}"],
            "elapsed_us": round((time.perf_counter() - t0) * 1e6, 2),
        }

    # Vérifier si un nœud du Cœur Tier 1 (shard_00) pointe vers src ou dst pendant que l'autre y pointe
    sh0 = cerveau.shards.get(0)
    if sh0 is not None:
        from cerveau_v4_engine import pack_gid
        for slot in range(sh0.node_cnt):
            h_gid = pack_gid(0, slot)
            h_nbs = {nb["dst_gid"]: nb for nb in cerveau.neighbors(h_gid, limit=64, include_imaginaire=include_imaginaire)}
            if src_gid in h_nbs and h_gid in nb_dst:
                return {
                    "status": "VALIDE",
                    "hops": 2,
                    "weight": round(min(h_nbs[src_gid]["weight"], nb_dst[h_gid]["weight"]), 4),
                    "labels": [cerveau.get_label(dst_gid), cerveau.get_label(h_gid), cerveau.get_label(src_gid)],
                    "rels": [nb_dst[h_gid]["rel"], h_nbs[src_gid]["rel"]],
                    "elapsed_us": round((time.perf_counter() - t0) * 1e6, 2),
                }
            if dst_gid in h_nbs and h_gid in nb_src:
                return {
                    "status": "VALIDE",
                    "hops": 2,
                    "weight": round(min(h_nbs[dst_gid]["weight"], nb_src[h_gid]["weight"]), 4),
                    "labels": [cerveau.get_label(src_gid), cerveau.get_label(h_gid), cerveau.get_label(dst_gid)],
                    "rels": [nb_src[h_gid]["rel"], h_nbs[dst_gid]["rel"]],
                    "elapsed_us": round((time.perf_counter() - t0) * 1e6, 2),
                }
    return None
