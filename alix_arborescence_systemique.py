#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  🌳🧭⚡ ALIX ARBORESCENCE SYSTÉMIQUE V15.0 (0 TOKEN, 0 GPU, 100 % CPU SOUVERAIN)
  Colonne vertébrale unifiée :
    - Pensée en Arborescence 2D : Axe Vertical (↑↓ CDDI) × Axe Horizontal (↔ Frères & Chaînes)
    - Poupées Russes & Zoom Écosystémique RÉEL (`moteur_zoom_ecosystemique.py`)
    - Cycle en 6 Paliers & Tiers Exclu DUR (Protocole Universel — Méthode Christian Duguay)
    - Navigateur Zero-Copy mmap 2D sur `alix_think_csr.bin` (743k nœuds, 1,43M arêtes typées)
    - Un SEUL moteur pour le MODE OUVERT (diagnostic, stratégie, atelier) ET le MODE ARBITRAGE (QCM)
================================================================================
"""

from __future__ import annotations

import math
import mmap
import re
import sqlite3
import struct
import sys
import time
from collections import Counter
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

import numpy as np

THIS_DIR = Path(__file__).resolve().parent
ALIX_ROOT = THIS_DIR.parent
CAP_DIR = THIS_DIR / "capacites_forgees"
ECO_DIR = ALIX_ROOT / "Moteur_Predictif_Ecosystemique"
KSIL_DIR = ALIX_ROOT / "Modele_KSIL_Sans_Tokens"
C_CORE_DIR = ALIX_ROOT / "C_Alix_Core"

for _p in (str(THIS_DIR), str(CAP_DIR), str(ECO_DIR), str(KSIL_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

# --- VRAIS BRANCHEMENTS SUR LES MOTEURS SOUVERAINS EXISTANTS ---
from moteur_zoom_ecosystemique import (
    HORIZONS,
    LAYERS,
    LayerSignal,
    PredictionCase,
    ScenarioDef,
    compute_layer_weights,
    run_prediction,
)
from cap_raisonneur_scientifique_qcm_v2 import STOP_EN, tok_sci
from pilier16_dictionnaire_grammaire import STOP_GLOSS, _ensure_nltk

CSR_BIN_PATH = C_CORE_DIR / "alix_think_csr.bin"

# Atomes CSR (identiques à alix_alg32.h / forge_pensee_dense_csr.py)
AT_EGAL_A = 0
AT_EST_UN = 1
AT_SOUS_TYPE = 2
AT_PART_OF = 3
AT_A_POUR_PART = 4
AT_IMPLIQUE = 5
AT_REQUIERT = 6
AT_CAUSE = 7
AT_EFFET_DE = 8
AT_CONTREDIT = 9
AT_OPPOSE_AXE = 10
AT_EXCLUT = 11
AT_SERT_A = 14
AT_USAGE_DE = 15

ATOM_NAMES = {
    AT_EGAL_A: "EGAL_A", AT_EST_UN: "EST_UN", AT_SOUS_TYPE: "SOUS_TYPE",
    AT_PART_OF: "PART_OF", AT_A_POUR_PART: "A_POUR_PART", AT_IMPLIQUE: "IMPLIQUE",
    AT_REQUIERT: "REQUIERT", AT_CAUSE: "CAUSE", AT_EFFET_DE: "EFFET_DE",
    AT_CONTREDIT: "CONTREDIT", AT_OPPOSE_AXE: "OPPOSE_AXE", AT_EXCLUT: "EXCLUT",
    AT_SERT_A: "SERT_A", AT_USAGE_DE: "USAGE_DE",
}

CSR_EDGE_DT = np.dtype([
    ("nbr", "<u4"), ("atom", "u1"), ("src_shard", "u1"), ("attrib_id", "<u2"), ("conf", "<f4"),
])
HT_DT = np.dtype([("gid", "<u8"), ("dense_id", "<u4"), ("pad", "<u4")])

# Stopwords conceptuels FR + EN (pour ne jamais ancrer l'arbre sur des mots vides)
_TREE_STOP: Set[str] = set(STOP_EN) | set(STOP_GLOSS) | {
    # EN méta/fonctionnel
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
    "reason", "probably", "provide", "examples", "question", "answer",
    # FR méta/fonctionnel complet (évite que `trop`, `afin`, `tard`, `pose`, `sous` deviennent des concepts)
    "les", "des", "une", "dans", "pour", "avec", "sans", "sur", "par", "que", "qui", "est",
    "sont", "mais", "plus", "moins", "comme", "tout", "tous", "toute", "toutes", "cette",
    "ces", "son", "ses", "leur", "leurs", "notre", "votre", "nous", "vous", "elle", "elles",
    "ils", "lui", "dont", "vers", "chez", "sous", "entre", "aussi", "ainsi", "donc", "alors",
    "quand", "comment", "pourquoi", "quel", "quelle", "quels", "quelles", "chaque", "autre",
    "autres", "faire", "fait", "font", "fais", "peut", "peuvent", "doit", "faut", "interdit",
    "reflexe", "réflexe", "rustine", "acheter", "grosse", "grand", "grande", "petit", "petite",
    "bien", "tres", "très", "être", "etre", "avoir", "perd", "perdre", "cause", "coût", "cout",
    "frais", "fou", "folle", "beaucoup", "souvent", "toujours", "jamais", "intermittentes",
    "intermittent", "fraîches", "fraiches", "fraîche", "eloignee", "éloignée", "eloigne", "éloigné",
    "afin", "trop", "tard", "tôt", "tot", "pose", "poser", "quoi", "avant", "après", "apres",
    "pendant", "hors", "encore", "peu", "car", "cependant", "sera", "seront", "serait", "était",
    "etait", "action", "comportement", "raison", "chose", "manière", "maniere", "façon", "facon",
    "mois", "jour", "jours", "temps", "fois", "celui", "celle", "ceux", "celles",
}

# Hyper-hubs génériques à filtrer lors du balayage horizontal de frères
_VAGUE_PARENTS: Set[str] = {
    "thing", "object", "entity", "artifact", "artefact", "item", "stuff", "unit", "part",
    "whole", "person", "human", "place", "location", "event", "action", "act", "activity",
    "state", "condition", "process", "phenomenon", "system", "device", "machine", "tool",
    "material", "substance", "matter", "concept", "idea", "property", "quality", "feature",
    "chose", "objet", "entite", "personne", "lieu", "action", "etat", "chose", "element",
}

_NEG_PREFIX_RE = re.compile(r"^(non[\-\s]?|un|in|im|ir|il|dis|a|an)([a-z]{4,})$", re.I)

_DIR_ONLY_WORDS: Set[str] = {
    "gain", "gained", "gains", "lose", "lost", "loses", "increase", "increases", "increased",
    "decrease", "decreases", "decreased", "more", "less", "higher", "lower", "faster", "slower",
    "greater", "smaller", "longer", "shorter", "warmer", "cooler", "stronger", "weaker",
    "same", "equal", "different", "only", "both", "neither", "none", "all",
}


# Filtre anti-homonymie pop-culture / bibliographie / AST code (désactivé uniquement si le contexte est lui-même code/art)
_CSR_NOISE_RE = re.compile(
    r"\b(?:episode|season|film|movie|song|album|band|rapper|singer|actor|actress|novel|roman|"
    r"character|surname|name|variable|sum variable|html|rdbms|minix|allocine|celebrate christmas|"
    r"dryade|troy|nana|mercure|vulcain|bookmaker|chandler|host a footrace|american rapper|"
    r"english music group|music group|six teams|number of wire)\b",
    re.I,
)


def detect_langue(text: str) -> str:
    """Détection robuste FR vs EN (zéro faux positif sur les noms propres comme L'Hôpital en maths EN)."""
    low = (text or "").lower()
    fr_words = len(re.findall(
        r"\b(?:une|des|les|du|aux|qui|que|quoi|dont|où|est|sont|ont|fait|font|"
        r"dans|pour|avec|sans|sur|sous|par|afin|plus|moins|trop|tard|vers|chez|entre|quand|"
        r"comment|pourquoi|quel|quelle|quels|quelles|pendant|avant|après|été|hiver|terre|"
        r"nourriture|aliments|chaleur|froid|entrepose|stocker|manger|migrer|protéger|fournir|"
        r"région|entrepôt|entreprise|électricité|réseau|génératrice|courant|réfrigération)\b",
        low,
    ))
    fr_apos = len(re.findall(r"\b(?:qu|n|s|c|j)['’][a-zà-ÿ]", low))
    fr_acc = len(re.findall(r"[éèêëàâäîïôöùûüç]", low))
    en_words = len(re.findall(
        r"\b(?:the|is|are|was|were|what|which|when|where|why|how|that|this|these|those|"
        r"with|from|into|during|before|after|would|could|should|will|have|has|had|does|do|"
        r"find|solve|value|equation|function|graph|following|most|likely|because|between|through)\b",
        low,
    ))
    fr_score = fr_words + fr_apos + (1 if fr_acc >= 2 else 0)
    return "fr" if (fr_words >= 2 and fr_score > en_words) else "en"


def _lemmatize_fr_candidates(word: str) -> List[str]:
    """Génère les candidats de lemme français (`entrepose`->`entreposer`, `mangée`->`manger`, `animaux`->`animal`)."""
    w = word.lower().strip()
    cands = [w]
    if w.endswith("aux") and len(w) >= 5:
        cands.append(w[:-3] + "al")
    if w.endswith(("ées", "ée", "és", "é")) and len(w) >= 4:
        base = re.sub(r"ée?s?$", "", w)
        if len(base) >= 3:
            cands.append(base + "er")
    if w.endswith(("ent", "ons", "ez")) and len(w) >= 5:
        cands.append(w[:-3] + "er" if w.endswith(("ent", "ons")) else w[:-2] + "er")
    if w.endswith("es") and len(w) >= 5:
        cands.extend([w[:-1], w[:-2], w[:-2] + "er"])
    elif w.endswith("e") and len(w) >= 5:
        cands.append(w + "r")
    if w.endswith("s") and len(w) >= 4 and not w.endswith("ss"):
        cands.append(w[:-1])
    # Version sans accents pour lookup tolérant
    import unicodedata
    out: List[str] = []
    for c in cands:
        if c not in out:
            out.append(c)
        na = "".join(ch for ch in unicodedata.normalize("NFKD", c) if not unicodedata.combining(ch))
        if na not in out:
            out.append(na)
    return out


class PontBilingueShard97:
    """
    Traducteur conceptuel FR -> EN souverain (0 LLM, 0 token, < 0,2 ms/mot)
    branché DIRECTEMENT sur `shard_97_lexique_fr_en` (`62 891` nœuds, `93 480` arêtes)
    + filtrage par lexique anglais (`df_map` / WordNet EN) pour ne JAMAIS renvoyer un mot français
    comme faux équivalent anglais (tue `manger -> mangeoire` et `région -> monde`).
    """

    def __init__(self, cerveau_v4=None, df_map: Optional[Dict[str, int]] = None, wn_proj=None):
        self.cerveau = cerveau_v4
        self.s97 = cerveau_v4.shards.get(97) if (cerveau_v4 is not None and hasattr(cerveau_v4, "shards")) else None
        self.df_map = df_map or {}
        self.wn = wn_proj
        self._cache: Dict[str, List[str]] = {}

    def _is_clean_english(self, w: str) -> Tuple[bool, float]:
        wl = w.lower().strip()
        if not wl or not re.fullmatch(r"[a-z][a-z \-]{1,28}", wl):
            return False, 0.0
        # Vérifier présence dans df_map (Pilier 17 Manuels EN) ou WordNet EN
        df = self.df_map.get(wl, 0)
        if df >= 15:
            return True, math.log(df + 1.0)
        if self.wn is not None and getattr(self.wn, "_wn", None) is not None:
            try:
                if self.wn._wn.synsets(wl.replace(" ", "_")):
                    return True, 2.0 + (math.log(df + 1.0) if df > 0 else 0.0)
            except Exception:
                pass
        return (df >= 3), (math.log(df + 1.0) if df >= 3 else 0.0)

    def traduire_mot(self, mot_fr: str, max_out: int = 2) -> List[str]:
        k = mot_fr.lower().strip()
        if not k or len(k) < 2:
            return []
        if k in self._cache:
            return self._cache[k][:max_out]

        # 1. Socle express direct prioritaire (expressions/mots courants absents d'OMW ou très polysémiques)
        if k in _FR_EN_CONCEPTS:
            self._cache[k] = list(_FR_EN_CONCEPTS[k])
            return self._cache[k][:max_out]

        scored: Dict[str, float] = {}
        # 2. Lookup direct dans `shard_97_lexique_fr_en` (93 480 arêtes FR <-> EN !)
        if self.s97 is not None and self.cerveau is not None:
            for cand in _lemmatize_fr_candidates(k):
                if cand in _FR_EN_CONCEPTS:
                    for et in _FR_EN_CONCEPTS[cand]:
                        scored[et] = max(scored.get(et, 0.0), 100.0)
                    break
                slot = self.s97.find_slot(cand)
                if slot is None:
                    continue
                for _uid, dst, rel, _fl, _hops, wt in self.s97.iter_outgoing(slot, limit=16):
                    if rel != 2:  # REL_EGAL_A = 2
                        continue
                    raw = self.cerveau.get_label(dst) or ""
                    lbl = raw.split(":", 1)[-1].strip().lower()
                    if not lbl or lbl == cand or lbl == k:
                        continue
                    ok_en, freq_sc = self._is_clean_english(lbl)
                    if not ok_en:
                        continue
                    sc = float(wt) * 10.0 + freq_sc - 0.15 * len(lbl.split())
                    if sc > scored.get(lbl, -1.0):
                        scored[lbl] = sc
                if scored:
                    break

        ranked = [w for w, _ in sorted(scored.items(), key=lambda kv: kv[1], reverse=True)]
        self._cache[k] = ranked
        return ranked[:max_out]

    def traduire_phrase_pour_recherche(self, phrase_fr: str) -> str:
        """
        Projette une phrase française en anglais conceptuel propre (0 LLM, < 1 ms)
        pour interroger nos 2,33M de documents et 1,43M d'arêtes sans barrière de langue.
        """
        low = phrase_fr.lower()
        # Expressions multi-mots fréquentes d'abord
        for expr_fr, expr_en in (
            ("sous terre", "underground"),
            ("plus tard", "later"),
            ("se préparer à", "prepare for"),
            ("se preparer a", "prepare for"),
            ("pendant l'hiver", "over the winter"),
            ("avant l'hiver", "before winter"),
            ("à l'avenir", "in the future"),
            ("pour l'avenir", "for the future"),
            ("coupures de courant", "power outage"),
            ("région éloignée", "remote region"),
            ("region eloignee", "remote region"),
            ("vagues de chaleur", "heat wave"),
        ):
            low = low.replace(expr_fr, f" {expr_en} ")

        toks = re.findall(r"[a-zà-ÿ]+(?:-[a-zà-ÿ]+)?", low)
        out: List[str] = []
        for t in toks:
            if t in _TREE_STOP and t not in ("winter", "summer", "underground", "later", "future", "before", "over", "for", "prepare"):
                continue
            if re.fullmatch(r"[a-z]+", t) and t in ("underground", "later", "winter", "summer", "future", "prepare", "before", "over", "power", "outage", "remote", "region", "heat", "wave"):
                out.append(t)
                continue
            trs = self.traduire_mot(t, max_out=2)
            if trs:
                out.append(trs[0])
                if len(trs) > 1 and trs[1] != trs[0] and len(out) < 16:
                    out.append(trs[1])
            elif re.fullmatch(r"[a-z]{3,}", t):
                # Ne garder tel quel que si c'est un vrai mot anglais (jamais `manger` FR comme faux-ami EN !)
                ok_en, _ = self._is_clean_english(t)
                if ok_en and t not in ("manger", "terre", "pose", "tard", "afin", "trop", "pour", "avec", "sans", "dans"):
                    out.append(t)
        return " ".join(dict.fromkeys(out))
@dataclass
class ContexteSpatialZoom:
    """Palier 1 : Spatialisation, échelle écosystémique et focale d'agentivité."""
    zoom_layer: str                      # PHYSIQUE | MACRO | EXO | MESO | MICRO | ONTO
    horizon: str                         # TRES_COURT | COURT | MOYEN | LONG | HISTORIQUE
    acteur_focal: str                    # Qui porte l'action ou subit le phénomène
    cadre_spatial: str                   # Territoire / milieu / laboratoire / organisme
    langue: str                          # 'fr' ou 'en'
    layer_weights: Dict[str, float]      # Calculés par moteur_zoom_ecosystemique.compute_layer_weights
    contraintes_interdites: List[str] = field(default_factory=list)  # Rustines / options explicitement interdites


@dataclass
class NoeudArbre:
    """Un nœud typé dans l'Arbre Fractal 2D (CDDI × Couche Écosystémique × Agentivité)."""
    label: str
    niveau_cddi: str                     # CONCEPT | DIMENSION | DETERMINANT | INDICATEUR
    couche_eco: str                      # PHYSIQUE | MACRO | EXO | MESO | MICRO | ONTO
    agentivite: str                      # INTERNE_ACTEUR | EXTERNE_CADRE | NEUTRE
    parents_verticaux: List[str] = field(default_factory=list)       # ↑ EST_UN / PART_OF
    enfants_verticaux: List[str] = field(default_factory=list)       # ↓ SOUS_TYPE / A_POUR_PART
    freres_horizontaux: List[str] = field(default_factory=list)      # ↔ même parent/fonction
    liens_causaux: List[str] = field(default_factory=list)           # ↔ CAUSE / SERT_A / CONTREDIT


@dataclass
class BrancheHorizontale:
    """Une possibilité ou hypothèse candidate évaluée sur les 6 Paliers."""
    id_branche: str
    label: str
    origine: str                         # INTERNE_ACTEUR | EXTERNE_CADRE | PIVOT_BESOIN_RACINE | HYPOTHESE_CANDIDATE
    couche_eco: str
    etage_pivot: str                     # ex: "Approvisionnement énergie" vs "Conservation alimentaire"
    chemin_vertical: List[str] = field(default_factory=list)
    chemin_horizontal: List[str] = field(default_factory=list)
    veto_tiers_exclu: Optional[str] = None
    probabilite_ecosystemique: float = 0.0
    score_pareto: float = 0.0
    details_canaux: Dict[str, float] = field(default_factory=dict)
    justification: str = ""


@dataclass
class ModeleMental:
    """Trace complète, transparente et inspectable d'une pensée en arborescence (6 Paliers)."""
    enonce: str
    mode: str                            # 'OUVERT' ou 'ARBITRAGE_HYPOTHESES'
    spatialisation: ContexteSpatialZoom
    question_directrice: str
    concept_commun: List[str]
    contraintes_specifiques: List[str]
    arbre_cddi: Dict[str, List[NoeudArbre]]     # clés: CONCEPT, DIMENSION, DETERMINANT, INDICATEUR
    branches: List[BrancheHorizontale]
    branches_rejetees_tiers_exclu: List[Dict[str, str]]
    prediction_ecosystemique: Optional[Dict[str, Any]]
    championne: Optional[BrancheHorizontale]
    elapsed_ms: float = 0.0
    tokens_used: int = 0

    def formater_arbre_lisible(self) -> str:
        """Restitution structurée lisible en atelier (Paliers 1 à 6 + Arbre 2D + Écosystème)."""
        sp = self.spatialisation
        lines = [
            "=" * 86,
            f"  ARBORESCENCE SYSTÉMIQUE ALIX V15.0 [{self.mode}] ({self.elapsed_ms:.1f} ms | 0 token)",
            "=" * 86,
            f"[PALIER 1 — SPATIALISATION & ZOOM ÉCOSYSTÉMIQUE]",
            f"  Zoom focal : {sp.zoom_layer} | Horizon : {sp.horizon} | Acteur : {sp.acteur_focal} | Cadre : {sp.cadre_spatial}",
            f"  Poids couches : " + "  ".join(f"{k}={v:.2f}" for k, v in sp.layer_weights.items()),
        ]
        if sp.contraintes_interdites:
            lines.append(f"  Contraintes/rustines interdites : {', '.join(sp.contraintes_interdites)}")
        lines.append(f"\n[PALIER 2 — QUESTION DIRECTRICE & DÉCAPAGE]")
        lines.append(f"  Question directrice     : {self.question_directrice}")
        lines.append(f"  Contraintes spécifiques : {', '.join(self.contraintes_specifiques[:10])}")
        lines.append(f"\n[PALIER 3 — ARBRE FRACTAL CDDI (VERTICAL ↕ × AGENTIVITÉ)]")
        for niv in ("CONCEPT", "DIMENSION", "DETERMINANT", "INDICATEUR"):
            nds = self.arbre_cddi.get(niv, [])
            if not nds:
                continue
            lines.append(f"  {niv} :")
            for nd in nds[:6]:
                extra = []
                if nd.parents_verticaux:
                    extra.append("↑ " + ", ".join(nd.parents_verticaux[:3]))
                if nd.freres_horizontaux:
                    extra.append("↔ " + ", ".join(nd.freres_horizontaux[:4]))
                if nd.liens_causaux:
                    extra.append("→ " + ", ".join(nd.liens_causaux[:3]))
                suf = f" | {' | '.join(extra)}" if extra else ""
                lines.append(f"    • {nd.label} [{nd.couche_eco} | {nd.agentivite}]{suf}")
        lines.append(f"\n[PALIERS 4-6 — PENSÉE HORIZONTALE, TIERS EXCLU & ARBITRAGE ÉCOSYSTÉMIQUE]")
        if self.branches_rejetees_tiers_exclu:
            lines.append("  Rejets Tiers Exclu (veto dur) :")
            for rj in self.branches_rejetees_tiers_exclu:
                lines.append(f"    ✗ {rj['label']} -> {rj['raison']}")
        if self.prediction_ecosystemique:
            pe = self.prediction_ecosystemique
            cd = pe.get("chrono_dynamics", {})
            lines.append(
                f"  Régime Écosystémique : {cd.get('regime')} | Tension Cadre↔Acteur={pe.get('meso_tension_cadre_vs_acteur')} "
                f"| Netteté U={pe.get('zoom', {}).get('u_curve_sharpness')}"
            )
        lines.append("  Branches survivantes classées (Pareto × Écosystème) :")
        for rank, br in enumerate([b for b in self.branches if not b.veto_tiers_exclu][:8], 1):
            lines.append(
                f"    #{rank} [{br.origine:<19s} | {br.couche_eco:<8s}] {br.label} "
                f"(Pareto={br.score_pareto:.3f}, P_eco={br.probabilite_ecosystemique:.3f}) — {br.justification}"
            )
        lines.append("=" * 86)
        return "\n".join(lines)


# ==============================================================================
# 2. NAVIGATEUR CSR 2D ZERO-COPY MMAP (`alix_think_csr.bin` : 743k NŒUDS / 1,43M ARÊTES)
# ==============================================================================
class NavigateurCSR2D:
    """
    Lecture zero-copy mmap du graphe dense unifié `alix_think_csr.bin` (`ALIXCSR1`).
    Offre la vraie navigation 2D Vertical (↑ EST_UN/PART_OF, ↓ SOUS_TYPE/A_POUR_PART)
    et Horizontal (↔ Frères fonctionnels & Chaînes causales/contradictions) en < 0,3 ms.
    """

    def __init__(self, cerveau_v4=None, csr_path: Path = CSR_BIN_PATH):
        self.cerveau = cerveau_v4
        self.ready = False
        self._fp = None
        self._mm = None
        self.n_dense = 0
        self.n_edges = 0
        self.ht_cap = 0
        self.hub_p99 = 35
        self._ht = None
        self._dense_to_gid = None
        self._in_deg = None
        self._out_deg = None
        self._fwd_off = None
        self._fwd_e = None
        self._rev_off = None
        self._rev_e = None
        self._did_cache: Dict[str, Optional[int]] = {}
        self._lbl_cache: Dict[int, str] = {}

        if csr_path.exists() and cerveau_v4 is not None:
            try:
                self._open_mmap(csr_path)
            except Exception:
                self.ready = False

    def _open_mmap(self, path: Path) -> None:
        self._fp = open(path, "rb")
        self._mm = mmap.mmap(self._fp.fileno(), 0, access=mmap.ACCESS_READ)
        magic, n_dense, n_edges, _p999, hub_p99, ht_cap, _ck = struct.unpack_from("<8sIIIIII", self._mm, 0)
        if magic != b"ALIXCSR1":
            self.close()
            return
        self.n_dense = n_dense
        self.n_edges = n_edges
        self.ht_cap = ht_cap
        self.hub_p99 = hub_p99

        off = 64
        self._ht = np.frombuffer(self._mm, dtype=HT_DT, count=ht_cap, offset=off)
        off += ht_cap * 16
        self._dense_to_gid = np.frombuffer(self._mm, dtype="<u8", count=n_dense, offset=off)
        off += n_dense * 8
        self._in_deg = np.frombuffer(self._mm, dtype="<u4", count=n_dense, offset=off)
        off += n_dense * 4
        self._out_deg = np.frombuffer(self._mm, dtype="<u4", count=n_dense, offset=off)
        off += n_dense * 4
        self._fwd_off = np.frombuffer(self._mm, dtype="<u4", count=n_dense + 1, offset=off)
        off += (n_dense + 1) * 4
        self._fwd_e = np.frombuffer(self._mm, dtype=CSR_EDGE_DT, count=n_edges, offset=off)
        off += n_edges * 12
        self._rev_off = np.frombuffer(self._mm, dtype="<u4", count=n_dense + 1, offset=off)
        off += (n_dense + 1) * 4
        self._rev_e = np.frombuffer(self._mm, dtype=CSR_EDGE_DT, count=n_edges, offset=off)
        self.ready = True

    def close(self) -> None:
        self._ht = self._dense_to_gid = self._in_deg = self._out_deg = None
        self._fwd_off = self._fwd_e = self._rev_off = self._rev_e = None
        if self._mm is not None:
            try:
                self._mm.close()
            except Exception:
                pass
            self._mm = None
        if self._fp is not None:
            try:
                self._fp.close()
            except Exception:
                pass
            self._fp = None
        self.ready = False

    def _gid_to_dense(self, gid: int) -> Optional[int]:
        if not self.ready or self.ht_cap == 0:
            return None
        mask = self.ht_cap - 1
        target = gid + 1
        s = ((gid * 0x9E3779B97F4A7C15) >> 32) & mask
        ht_g = self._ht["gid"]
        ht_d = self._ht["dense_id"]
        for _ in range(32):
            val = int(ht_g[s])
            if val == 0:
                return None
            if val == target:
                return int(ht_d[s])
            s = (s + 1) & mask
        return None

    def resolve_dense_id(self, term: str) -> Optional[int]:
        if not self.ready or self.cerveau is None:
            return None
        k = term.strip().lower()
        if not k or len(k) < 2:
            return None
        if k in self._did_cache:
            return self._did_cache[k]
        did = None
        try:
            # Chercher dans tous les shards actifs (y compris WordNet/ATOMIC/GenericsKB/Lexique FR-EN)
            gids = self.cerveau.find_all_nodes(k, include_imaginaire=False)
            for g in gids:
                d = self._gid_to_dense(int(g))
                if d is not None:
                    did = d
                    break
            # Essai singulier simple si pluriel
            if did is None and k.endswith("s") and len(k) >= 5:
                for g in self.cerveau.find_all_nodes(k[:-1], include_imaginaire=False):
                    d = self._gid_to_dense(int(g))
                    if d is not None:
                        did = d
                        break
        except Exception:
            did = None
        self._did_cache[k] = did
        return did

    def dense_label(self, did: int) -> str:
        if did in self._lbl_cache:
            return self._lbl_cache[did]
        if not self.ready or self.cerveau is None or did < 0 or did >= self.n_dense:
            return ""
        try:
            gid = int(self._dense_to_gid[did])
            raw_lbl = self.cerveau.get_label(gid) or ""
            # Nettoyer le préfixe interne de shard (`conceptnet:cooling` -> `cooling`)
            lbl = raw_lbl.split(":", 1)[1] if ":" in raw_lbl else raw_lbl
        except Exception:
            lbl = ""
        self._lbl_cache[did] = lbl
        return lbl

    def _edges_filtered(
        self,
        did: int,
        atoms_allowed: Set[int],
        reverse: bool = False,
        max_scan: int = 96,
        max_out: int = 12,
    ) -> List[Tuple[int, str, int, float, int]]:
        """Retourne `[(nbr_did, label, atom, conf, shard)]` filtrés par famille d'atomes."""
        if not self.ready or did is None:
            return []
        offs = self._rev_off if reverse else self._fwd_off
        arr = self._rev_e if reverse else self._fwd_e
        st, en = int(offs[did]), int(offs[did + 1])
        if en <= st:
            return []
        sub = arr[st:min(en, st + max_scan)]
        out: List[Tuple[int, str, int, float, int]] = []
        seen_l: Set[str] = set()
        for e in sub:
            at = int(e["atom"])
            if at not in atoms_allowed:
                continue
            nbr = int(e["nbr"])
            lbl = self.dense_label(nbr).strip().lower()
            if not lbl or len(lbl) < 3 or lbl in seen_l:
                continue
            seen_l.add(lbl)
            out.append((nbr, lbl, at, float(e["conf"]), int(e["src_shard"])))
            if len(out) >= max_out:
                break
        return out

    def monter_vertical(self, term: str, max_out: int = 8) -> List[Tuple[str, str, float]]:
        """AXE VERTICAL ↑ : Indicateur/Espèce -> Parent Concept/Ensemble (`EST_UN`, `PART_OF`), filtré anti-homonymie."""
        did = self.resolve_dense_id(term)
        if did is None:
            return []
        raw = self._edges_filtered(did, {AT_EST_UN, AT_PART_OF}, reverse=False, max_out=max_out * 3)
        out = [
            (lbl, ATOM_NAMES.get(at, ""), conf)
            for _, lbl, at, conf, _ in raw
            if lbl not in _VAGUE_PARENTS and not _CSR_NOISE_RE.search(lbl) and len(lbl) <= 34
        ]
        return out[:max_out]

    def descendre_vertical(self, term: str, max_out: int = 8) -> List[Tuple[str, str, float]]:
        """AXE VERTICAL ↓ : Concept/Ensemble -> Sous-types / Parties / Indicateurs."""
        did = self.resolve_dense_id(term)
        if did is None:
            return []
        raw = self._edges_filtered(did, {AT_SOUS_TYPE, AT_A_POUR_PART}, reverse=True, max_out=max_out * 2)
        return [
            (lbl, ATOM_NAMES.get(at, ""), conf)
            for _, lbl, at, conf, _ in raw
            if lbl not in _VAGUE_PARENTS and not _CSR_NOISE_RE.search(lbl)
        ][:max_out]

    def explorer_horizontal_causal(self, term: str, max_out: int = 10) -> List[Tuple[str, str, float]]:
        """AXE HORIZONTAL ↔ : Causes, effets, fonctions, oppositions (`CAUSE`, `IMPLIQUE`, `SERT_A`, `CONTREDIT`)."""
        did = self.resolve_dense_id(term)
        if did is None:
            return []
        fwd = self._edges_filtered(did, {AT_CAUSE, AT_IMPLIQUE, AT_SERT_A, AT_CONTREDIT, AT_OPPOSE_AXE}, reverse=False, max_out=max_out * 2)
        rev = self._edges_filtered(did, {AT_EFFET_DE, AT_REQUIERT}, reverse=True, max_out=max_out)
        seen: Set[str] = set()
        out: List[Tuple[str, str, float]] = []
        for _, lbl, at, conf, _ in fwd + rev:
            if lbl not in seen and lbl not in _VAGUE_PARENTS and not _CSR_NOISE_RE.search(lbl):
                seen.add(lbl)
                out.append((lbl, ATOM_NAMES.get(at, ""), conf))
                if len(out) >= max_out:
                    break
        return out

    def balayer_horizontal_freres(
        self,
        term: str,
        max_out: int = 10,
        preferred_shards: Optional[Set[int]] = None,
        context_words: Optional[Set[str]] = None,
    ) -> List[Tuple[str, str, float]]:
        """
        PENSÉE HORIZONTALE DE CHRISTIAN : balaye les FRÈRES FONCTIONNELS à niveau égal.
        Monte 1 pas sur un parent spécifique (`EST_UN` ou `SERT_A` non-hub, désambiguïsé
        et priorisant WordNet/Physique/GenericsKB/ConceptNet pour éviter les homonymes pop-culture),
        puis redescend sur les nœuds frères partageant le même parent ou la même fonction (Adamic-Adar).
        """
        did = self.resolve_dense_id(term)
        if did is None:
            return []
        t_low = term.strip().lower()
        clean_shards = preferred_shards or {2, 6, 8, 9, 92, 93, 94}
        pivots = self._edges_filtered(did, {AT_EST_UN, AT_SERT_A}, reverse=False, max_scan=96, max_out=12)
        # Rejeter les pivots homonymes pop-culture/trivia (ex: 'last episode', 'film', 'song', 'album')
        _noise_piv = re.compile(r"\b(?:episode|season|film|movie|song|album|band|novel|character|city|county|village|river|street|name|surname)\b", re.I)

        scored: Dict[str, Tuple[float, str]] = {}
        for p_did, p_lbl, p_at, p_conf, p_sh in pivots:
            if p_lbl in _VAGUE_PARENTS or p_lbl == t_low or _noise_piv.search(p_lbl):
                continue
            if len(p_lbl) > 34 or len(p_lbl.split()) > 3:
                continue
            deg = int(self._in_deg[p_did]) + int(self._out_deg[p_did])
            if deg > 350 or deg < 2:
                continue
            sh_mult = 1.25 if p_sh in clean_shards else 0.45
            ctx_mult = 1.6 if (context_words and any(w in context_words for w in p_lbl.split())) else 1.0
            aa_w = (p_conf * sh_mult * ctx_mult) / math.log(deg + 2.5)
            want_rev = {AT_SOUS_TYPE} if p_at == AT_EST_UN else {AT_USAGE_DE}
            sibs = self._edges_filtered(p_did, want_rev, reverse=True, max_scan=64, max_out=10)
            for s_did, s_lbl, _, s_conf, s_sh in sibs:
                if s_did == did or s_lbl == t_low or s_lbl in _VAGUE_PARENTS or _noise_piv.search(s_lbl):
                    continue
                if len(s_lbl) > 36 or len(s_lbl.split()) > 3:
                    continue
                s_mult = 1.15 if s_sh in clean_shards else 0.50
                sc = aa_w * s_conf * s_mult
                prev = scored.get(s_lbl)
                if prev is None or sc > prev[0]:
                    scored[s_lbl] = (sc, p_lbl)
        ranked = sorted(scored.items(), key=lambda kv: kv[1][0], reverse=True)
        return [(lbl, piv, round(sc, 4)) for lbl, (sc, piv) in ranked[:max_out]]

    def traduire_fr_en_csr(self, term: str) -> List[str]:
        """Utilise uniquement les ponts bilingues propres (`shard_id in {8, 97, 98}`) dans le CSR."""
        did = self.resolve_dense_id(term)
        if did is None:
            return []
        eqs = self._edges_filtered(did, {AT_EGAL_A}, reverse=False, max_scan=32, max_out=8)
        return [lbl for _, lbl, _, _, sh in eqs if lbl != term.lower() and sh in (8, 97, 98)]


# ==============================================================================
# 3. UTILITAIRES LINGUISTIQUES, WORDNET RAM, RÔLES ORIENTÉS & PLANCHER PHYSIQUE
# ==============================================================================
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


def detect_selection_negation(question: str) -> bool:
    """Détecte si la clause interrogative demande l'exception / le faux (0 FP sur code CS & 'why ... is not')."""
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


def _extract_hyphen_aware_tokens(text: str) -> List[str]:
    raw = re.findall(r"[a-zà-ÿ]+(?:-[a-zà-ÿ]+)?", text.lower())
    out: List[str] = []
    for w in raw:
        if "-" in w:
            parts = w.split("-")
            if parts[0] in ("non", "anti", "sub", "semi", "pre", "post", "co", "re", "un", "in", "de") and len(parts[-1]) >= 3:
                out.append(w)
                continue
            out.append(w)
            for p in parts:
                if len(p) >= 3 and p not in _TREE_STOP:
                    out.append(p)
        else:
            if len(w) >= 3 and w not in _TREE_STOP:
                out.append(w)
    return list(dict.fromkeys(out))


class _WordNetProjector:
    """Projection verticale/horizontale WordNet 3.1 en RAM (cache LRU)."""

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
                        if p not in _TREE_STOP:
                            lemmas.add(p)
                    for dr in lm.derivationally_related_forms()[:3]:
                        for p in re.findall(r"[a-z]{3,}", dr.name().lower().replace("_", " ")):
                            if p not in _TREE_STOP:
                                lemmas.add(p)
                hypers: Set[str] = set()
                for h in (list(s.hypernyms()) + list(s.similar_tos()))[:4]:
                    for lm in h.lemmas():
                        for p in re.findall(r"[a-z]{3,}", lm.name().lower().replace("_", " ")):
                            if p not in _TREE_STOP:
                                hypers.add(p)
                    for h2 in h.hypernyms()[:2]:
                        for lm in h2.lemmas():
                            for p in re.findall(r"[a-z]{3,}", lm.name().lower().replace("_", " ")):
                                if p not in _TREE_STOP:
                                    hypers.add(p)
                gloss_txt = s.definition() + " " + " ".join(s.examples()[:1])
                gloss = {p for p in re.findall(r"[a-z]{3,}", gloss_txt.lower()) if p not in _TREE_STOP}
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

    def get_hyponyms_and_siblings(self, term: str, context: Optional[Set[str]] = None, max_out: int = 8) -> List[Tuple[str, str]]:
        """
        Retourne `[(concept_frere_ou_enfant, pivot_parent)]` via WordNet 3.1 en RAM,
        DÉSAMBIGUÏSÉ par `context` (évite les faux sens comme `power` = politique au lieu d'énergie).
        """
        if not self._wn or len(term) < 3:
            return []
        ctx = context or set()
        out: List[Tuple[str, str]] = []
        seen: Set[str] = {term.lower().replace("_", " ")}
        try:
            syns = self._wn.synsets(term.lower().replace(" ", "_"), pos=self._wn.NOUN)[:6]
            if not syns:
                return []
            ranked_syns = []
            for idx, s in enumerate(syns):
                txt = s.definition() + " " + " ".join(l.name() for h in s.hypernyms() for l in h.lemmas())
                stoks = set(re.findall(r"[a-z]{3,}", txt.lower()))
                ov = len(stoks & ctx)
                ranked_syns.append((ov * 4 - idx, s))
            ranked_syns.sort(key=lambda x: x[0], reverse=True)
            chosen = [ranked_syns[0][1]]
            if len(ranked_syns) > 1 and ranked_syns[1][0] >= ranked_syns[0][0] - 1:
                chosen.append(ranked_syns[1][1])

            for s in chosen:
                s_name = s.lemmas()[0].name().replace("_", " ").lower()
                for h in s.hyponyms()[:max_out]:
                    lbl = h.lemmas()[0].name().replace("_", " ").lower()
                    if lbl not in seen and len(lbl) >= 4 and len(lbl.split()) <= 3:
                        seen.add(lbl)
                        out.append((lbl, s_name))
                for par in s.hypernyms()[:1]:
                    p_name = par.lemmas()[0].name().replace("_", " ").lower()
                    if p_name in _VAGUE_PARENTS:
                        continue
                    for sib in par.hyponyms()[:max_out]:
                        lbl = sib.lemmas()[0].name().replace("_", " ").lower()
                        if lbl not in seen and len(lbl) >= 4 and len(lbl.split()) <= 3:
                            seen.add(lbl)
                            out.append((lbl, p_name))
        except Exception:
            pass
        return out[:max_out]


# --- Parseur de Rôles Orientés S -> V -> O (Tiers Exclu Directionnel) ---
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
        if len(w) >= 3 and w not in _TREE_STOP and w not in ("energy", "process", "system", "matter", "substance"):
            out.add(_ROLE_SYN.get(w, w))
    sl = span.lower()
    for phrase, sym in (
        ("chemical energy", "chemical_energy"), ("light energy", "light"), ("solar energy", "light"),
        ("sunlight", "light"), ("thermal energy", "heat"), ("heat energy", "heat"),
        ("kinetic energy", "kinetic_energy"), ("potential energy", "potential_energy"),
        ("carbon dioxide", "carbon_dioxide"),
    ):
        if phrase in sl:
            out.add(sym)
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


# ==============================================================================
# 4. SPATIALISATION, CLASSIFICATION DE COUCHE ÉCOSYSTÉMIQUE & AGENTIVITÉ
# ==============================================================================
_LAYER_KEYWORDS: Dict[str, Set[str]] = {
    "PHYSIQUE": {
        "energy", "energie", "énergie", "heat", "chaleur", "cold", "froid", "temperature", "température",
        "gravity", "gravite", "gravité", "mass", "masse", "force", "velocity", "speed", "kinetic", "potential",
        "light", "lumiere", "lumière", "sunlight", "solar", "solaire", "wind", "eolienne", "éolienne",
        "electricity", "electricite", "électricité", "courant", "power", "thermal", "thermique",
        "cooling", "refrigeration", "réfrigération", "climatisation", "ice", "glace", "water", "eau",
        "earthquake", "seisme", "séisme", "storm", "tempete", "tempête", "climate", "climat", "ete", "été",
        "winter", "hiver", "atom", "molecule", "chemical", "reaction", "wave", "voltage", "circuit",
        "photosynthesis", "chlorophyll", "oxygen", "carbon", "conservation", "momentum", "friction",
    },
    "MACRO": {
        "government", "gouvernement", "state", "etat", "état", "law", "loi", "policy", "politique",
        "economy", "economie", "économie", "market", "marche", "marché", "inflation", "tax", "tariff",
        "tarif", "hydro", "hydro-quebec", "hydroquebec", "grid", "reseau", "réseau", "infrastructure",
        "transmission", "national", "province", "provincial", "global", "earth", "planet", "atmosphere",
        "evolution", "ecosystem", "species", "population", "society", "societe", "société",
    },
    "EXO": {
        "region", "région", "territory", "territoire", "village", "town", "city", "ville", "community",
        "communaute", "communauté", "rural", "eloignee", "éloignée", "remote", "supply", "approvisionnement",
        "distribution", "transport", "road", "route", "coast", "cote", "côte", "habitat", "environment",
        "supplier", "fournisseur", "public", "municipal", "regional", "régional", "local", "locale",
    },
    "MESO": {
        "company", "enterprise", "entreprise", "pme", "business", "warehouse", "entrepot", "entrepôt",
        "factory", "usine", "farm", "ferme", "organization", "organisation", "school", "hospital",
        "building", "batiment", "bâtiment", "engineers", "team", "store", "storage", "stockage",
        "harvest", "recolte", "récolte", "récoltes", "food", "alimentaire", "production", "cost",
        "cout", "coût", "budget", "profit", "generator", "generatrice", "génératrice", "organ", "tissue",
    },
    "MICRO": {
        "cell", "cellule", "dna", "rna", "mrna", "codon", "nucleotide", "gene", "enzyme", "protein",
        "mitosis", "meiosis", "tumor", "parasite", "bacteria", "virus", "animal", "mammal", "plant",
        "leaf", "root", "seed", "grass", "family", "worker", "employee", "household", "equipment",
        "sensor", "capteur", "circuit", "motor", "moteur", "compresseur", "valve", "roof", "toit",
    },
    "ONTO": {
        "person", "human", "individual", "individu", "mind", "decision", "choice", "behavior",
        "comportement", "habit", "perception", "stress", "fear", "trust", "student", "astronaut",
        "user", "operator", "artisan", "chef", "driver", "patient", "feeling", "belief",
    },
}

_LAYER_INDEX = {name: idx for idx, name in enumerate(LAYERS)}


def classify_term_layer(term: str) -> str:
    """Place un concept/déterminant sur sa couche écosystémique (`PHYSIQUE`..`ONTO`)."""
    tl = term.lower().strip()
    parts = re.findall(r"[a-zà-ÿ]+", tl)
    for layer in LAYERS:
        kw = _LAYER_KEYWORDS[layer]
        if tl in kw or any(p in kw for p in parts):
            return layer
    return "MESO"


def spatialiser_enonce(enonce: str) -> ContexteSpatialZoom:
    """
    Palier 1 (Mouvement 1 de Christian) : Spatialisation immédiate du contexte,
    détection de l'échelle (Zoom), de l'horizon, de l'acteur focal et des rustines interdites.
    """
    low = enonce.lower()
    langue = detect_langue(enonce)

    # Compter la présence de chaque couche dans l'énoncé
    counts: Dict[str, int] = {l: 0 for l in LAYERS}
    words = re.findall(r"[a-zà-ÿ]+", low)
    for w in words:
        for l in LAYERS:
            if w in _LAYER_KEYWORDS[l]:
                counts[l] += 1

    # Détection du Zoom focal (où se situe l'acteur / le problème à trancher)
    acteur_focal = "système étudié" if langue == "fr" else "target system"
    cadre_spatial = "contexte général" if langue == "fr" else "general domain"
    zoom = "MESO"

    if any(w in low for w in ("entrepôt", "entrepot", "entreprise", "pme", "usine", "ferme", "warehouse", "company", "business", "factory", "building", "engineers")):
        zoom = "MESO"
        acteur_focal = "entreprise / organisation locale" if langue == "fr" else "local organization / design"
        if any(w in low for w in ("région éloignée", "region eloignee", "village", "rural", "côtière", "remote", "town")):
            cadre_spatial = "territoire / région éloignée" if langue == "fr" else "remote / local territory"
    elif any(w in low for w in ("cell", "dna", "mrna", "codon", "nucleotide", "mitosis", "meiosis", "tumor", "parasite", "chlorophyll", "leaf", "mammal", "animal", "species")):
        zoom = "MICRO"
        acteur_focal = "organisme / unité biologique" if langue == "fr" else "organism / cellular unit"
        cadre_spatial = "milieu biologique / écologique" if langue == "fr" else "biological environment"
    elif any(w in low for w in ("astronaut", "drops", "falls", "kinetic energy", "potential energy", "velocity", "acceleration", "circuit", "voltage", "atom", "molecule", "chemical")):
        zoom = "PHYSIQUE"
        acteur_focal = "système physique" if langue == "fr" else "physical system"
        cadre_spatial = "lois physiques / laboratoire" if langue == "fr" else "physical laws / mechanics"
    elif any(w in low for w in ("government", "gouvernement", "economy", "économie", "inflation", "national", "planet", "atmosphere", "primitive earth", "evolution")):
        zoom = "MACRO"
        acteur_focal = "système macro / population" if langue == "fr" else "macro system / population"
        cadre_spatial = "échelle globale / structurelle" if langue == "fr" else "macro / structural scale"
    else:
        best_l = max(LAYERS, key=lambda l: (counts[l], -abs(_LAYER_INDEX[l] - 3)))
        if counts[best_l] > 0:
            zoom = best_l

    # Horizon temporel
    horizon = "MOYEN"
    if any(w in low for w in ("instant", "second", "drops", "falls", "collision", "after 1", "beginning", "step")):
        horizon = "TRES_COURT"
    elif any(w in low for w in ("été", "ete", "summer", "winter", "hiver", "chaque", "every", "month", "year", "intermittentes")):
        horizon = "MOYEN"
    elif any(w in low for w in ("evolution", "primitive", "century", "decade", "long-term", "long terme", "permanent")):
        horizon = "LONG"

    # Détection des rustines / options explicitement interdites dans l'énoncé
    interdites: List[str] = []
    for pat in (
        r"(?:interdit|interdire|sans|pas\s+de|éviter|eviter|avoid|without|forbid|not\s+buy|not\s+use)\b[^.?!]{0,60}?\b(génératrice|generatrice|generator|diesel|digue|climatisation|battery|batterie)\b",
        r"«[^»]{2,50}\b(génératrice|generatrice|generator|diesel)\b[^»]{0,30}»",
    ):
        for m in re.finditer(pat, low):
            tok = m.group(1).lower()
            if tok not in interdites:
                interdites.append(tok)

    # Appel RÉEL à `moteur_zoom_ecosystemique.compute_layer_weights` !
    lw = compute_layer_weights(zoom, horizon)
    return ContexteSpatialZoom(
        zoom_layer=zoom,
        horizon=horizon,
        acteur_focal=acteur_focal,
        cadre_spatial=cadre_spatial,
        langue=langue,
        layer_weights=lw,
        contraintes_interdites=interdites,
    )


def evaluer_agentivite(couche_determinant: str, zoom_acteur: str) -> str:
    """
    Test de Capacité d'Action (Mouvement 4 de Christian) :
      - Si le déterminant vit sur une couche SUPÉRIEURE à l'acteur focal (ex: MACRO/EXO/PHYSIQUE > MESO),
        il est EXTERNE_CADRE (hors contrôle direct de l'acteur -> il faut soit s'adapter/substituer localement,
        soit mobiliser un acteur externe de cette couche).
      - Sinon (`>= zoom_idx`), il est INTERNE_ACTEUR (levier d'action directe !).
    """
    i_det = _LAYER_INDEX.get(couche_determinant, 3)
    i_act = _LAYER_INDEX.get(zoom_acteur, 3)
    if i_det < i_act:
        return "EXTERNE_CADRE"
    return "INTERNE_ACTEUR"


# ==============================================================================
# 5. PLANCHER PHYSIQUE QUALITATIF (TIERS EXCLU DUR COUCHE PHYSIQUE)
# ==============================================================================
_MASS_VAL_RE = re.compile(r"\b(\d+(?:\.\d+)?)\s*(?:-|\s)?(kg|kilogram|g|gram|lb|pound)s?\b", re.I)
_FALL_Q_RE = re.compile(r"\b(drops?|dropped|falls?|falling|fallen|free[\-\s]?fall|rolls?\s+down|slides?\s+down)\b", re.I)
_RISE_Q_RE = re.compile(r"\b(thrown\s+up|rises?|rising|climbs?|climbing|lifted\s+up|moves?\s+upward)\b", re.I)
_FRIC_BRAKE_RE = re.compile(r"\b(friction|air\s+resistance|drag|terminal\s+velocity|parachute|braking)\b", re.I)


def verifier_plancher_physique(question: str, choices: List[str], is_neg: bool = False) -> Tuple[List[float], List[Optional[str]]]:
    """
    Évalue les lois dures de la couche PHYSIQUE sur chaque hypothèse.
    Retourne `(scores, vetos)` où `vetos[i]` contient la raison de réfutation formelle (Tiers Exclu) si violé !
    """
    n = len(choices)
    sc = [0.0] * n
    vetos: List[Optional[str]] = [None] * n
    ql = question.lower()
    has_energy_choices = sum(
        1 for c in choices if any(k in c.lower() for k in ("kinetic energy", "potential energy", "momentum", "speed", "velocity", "acceleration"))
    ) >= 2
    if not has_energy_choices:
        return sc, vetos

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
                    if not is_neg:
                        vetos[i] = "TIERS_EXCLU_PHYSIQUE: en chute libre, h baisse donc Ep ne peut pas augmenter"
                elif re.search(r"\b(los[et]|lost|decrease|decreased|less|lower)\b", cl):
                    sc[i] += 0.35
            if "kinetic energy" in cl:
                if re.search(r"\b(los[et]|lost|decrease|decreased|less|lower)\b", cl):
                    sc[i] -= 1.4
                    if not is_neg:
                        vetos[i] = "TIERS_EXCLU_PHYSIQUE: en chute libre sans freinage, Ek ne peut pas diminuer"
                elif re.search(r"\b(gain|gained|increase|increased|more|higher|greater)\b", cl):
                    sc[i] += 0.45
            if is_halfway and "kinetic energy" in cl and re.search(r"\b(one[\-\s]half|half|1/2|50%)\b", cl) and re.search(r"\b(gain|gained|reached|have)\b", cl):
                sc[i] += 0.90
        elif is_rise:
            if "potential energy" in cl and re.search(r"\b(los[et]|lost|decrease|decreased)\b", cl):
                sc[i] -= 1.4
                if not is_neg:
                    vetos[i] = "TIERS_EXCLU_PHYSIQUE: en montée, h augmente donc Ep ne peut pas diminuer"
            if "kinetic energy" in cl and re.search(r"\b(gain|gained|increase|increased)\b", cl):
                sc[i] -= 1.4
                if not is_neg:
                    vetos[i] = "TIERS_EXCLU_PHYSIQUE: en montée libre, Ek se convertit en Ep"

        if distinct_masses:
            if re.search(
                r"\b(?:same|equal)\s+(?:amount\s+of\s+)?(?:potential\s+energy|kinetic\s+energy|mechanical\s+energy|energy|momentum|weight|gravitational\s+force)\b",
                cl,
            ):
                sc[i] -= 1.4
                if not is_neg:
                    vetos[i] = "TIERS_EXCLU_PHYSIQUE: m1 != m2 implique Ep=mgh et Ek=0.5*m*v^2 ne peuvent être égaux"
            if is_fall and re.search(r"\b(?:same|equal)\s+(?:speed|velocity|acceleration|rate\s+of\s+fall)\b", cl):
                sc[i] += 0.65

    if is_neg:
        sc = [-x for x in sc]
    return [round(x, 4) for x in sc], vetos


# ==============================================================================
# 6. MOTEUR CENTRAL : ALIX PENSÉE EN ARBORESCENCE SYSTÉMIQUE (6 PALIERS, 2D)
# ==============================================================================
# Ponts FR -> EN rapides pour interroger le graphe 1,43M arêtes et les 2,33M docs même sur un énoncé 100 % québécois/français
_FR_EN_CONCEPTS: Dict[str, List[str]] = {
    "entrepôt": ["warehouse", "storage"], "entrepot": ["warehouse", "storage"],
    "entreposer": ["store", "storage"], "entrepose": ["store", "storage"],
    "stocker": ["store", "storage"], "stocke": ["store", "storage"],
    "région": ["region"], "region": ["region"], "village": ["village"],
    "alimentaire": ["food"], "aliments": ["food"], "aliment": ["food"], "nourriture": ["food"],
    "manger": ["eat"], "mangée": ["eaten", "eat"], "mangee": ["eaten", "eat"], "mange": ["eat"],
    "animal": ["animal"], "animaux": ["animal"], "mammifère": ["mammal"], "mammifere": ["mammal"],
    "avenir": ["future"], "migrer": ["migration", "migrate"], "préparer": ["prepare"], "preparer": ["prepare"],
    "protéger": ["protect"], "proteger": ["protect"], "fournir": ["provide"],
    "pourriture": ["decay", "rot"], "graine": ["seed"], "graines": ["seed"], "herbe": ["grass"], "herbes": ["grass"],
    "récoltes": ["harvest", "crop", "food"], "recoltes": ["harvest", "crop", "food"],
    "fraîches": ["fresh", "perishable"], "fraiches": ["fresh", "perishable"],
    "été": ["summer", "heat"], "ete": ["summer", "heat"], "hiver": ["winter", "cold"],
    "coupures": ["outage", "blackout"], "courant": ["electricity", "electric power"],
    "électricité": ["electricity", "electric power"], "electricite": ["electricity", "electric power"],
    "énergie": ["energy", "renewable energy"], "energie": ["energy", "renewable energy"],
    "réfrigération": ["refrigeration", "cooling", "preservation"], "refrigeration": ["refrigeration", "cooling", "preservation"],
    "climatisation": ["air conditioning", "cooling"], "froid": ["cold", "cooling"], "chaleur": ["heat", "warmth"],
    "génératrice": ["generator", "electric power"], "generatrice": ["generator", "electric power"],
    "réseau": ["power grid", "network"], "reseau": ["power grid", "network"],
    "conservation": ["preservation", "food preservation", "storage"], "conserver": ["preservation", "storage"],
    "solaire": ["solar energy", "solar panel"], "éolienne": ["wind power", "wind turbine"],
    "route": ["road", "highway"], "tempête": ["storm"], "inondation": ["flood"],
    "surchauffe": ["overheating", "heat"], "refroidissement": ["cooling"], "serveur": ["server", "computer"],
    "moteur": ["engine", "motor"], "compresseur": ["compressor"], "eau": ["water"],
    "terre": ["underground", "earth"], "sol": ["soil", "ground"],
}

# Symptômes / pannes / aléas : servent au diagnostic de cause, JAMAIS comme frères-solutions !
_SYMPTOM_OR_HAZARD_TERMS: Set[str] = {
    "outage", "blackout", "breakdown", "failure", "fault", "loss", "leak", "spoilage",
    "erosion", "flood", "storm", "earthquake", "overheating", "disease", "damage", "risk",
    "shortage", "drought", "pollution", "heat", "summer", "winter", "region", "village",
    "coupures", "panne", "perte", "fuite", "surchauffe", "tempête", "inondation", "été", "hiver", "région",
}


class AlixPenseeArborescente:
    """
    Vraie colonne vertébrale de pensée en arborescence (V15.0) :
      - Navigue en 2D (Vertical ↑↓ × Horizontal ↔) dans `alix_think_csr.bin` (1,43M arêtes) + WordNet + 2,33M docs
      - Exécute réellement `moteur_zoom_ecosystemique.run_prediction()` sur les couches PHYSIQUE..ONTO
      - Applique les 6 Paliers et le Tiers Exclu dur
      - Sert UNIFORMÉMENT le mode OUVERT (`penser(enonce)`) et le mode ARBITRAGE (`penser(enonce, hypotheses=choices)`).
    """

    def __init__(
        self,
        cerveau_v4=None,
        con_props: Optional[sqlite3.Connection] = None,
        con_man: Optional[sqlite3.Connection] = None,
        con_wiki: Optional[sqlite3.Connection] = None,
        con_sav: Optional[sqlite3.Connection] = None,
        idf_fn=None,
        df_map: Optional[Dict[str, int]] = None,
    ):
        self.csr = NavigateurCSR2D(cerveau_v4=cerveau_v4)
        self.con_props = con_props
        self.con_man = con_man
        self.con_wiki = con_wiki
        self.con_sav = con_sav
        self._idf_fn = idf_fn or (lambda w: 4.5)
        self.wn = _WordNetProjector()
        self.pont_fr_en = PontBilingueShard97(cerveau_v4=cerveau_v4, df_map=df_map, wn_proj=self.wn)
        self._def_cache: Dict[str, str] = {}
        self._wiki_cache: Dict[str, Optional[str]] = {}

    def close(self) -> None:
        self.csr.close()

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
    # CONSTRUCTEUR D'ARBRE FRACTAL CDDI 2D (PALIER 3)
    # ------------------------------------------------------------------
    def _construire_arbre_cddi(
        self,
        enonce: str,
        spatial: ContexteSpatialZoom,
        contraintes_spec: List[str],
    ) -> Dict[str, List[NoeudArbre]]:
        """
        Construit l'arbre fractal explicite `INDICATEUR ↑ DETERMINANT ↑ DIMENSION ↑ CONCEPT`
        en naviguant réellement dans `alix_think_csr.bin` (Vertical ↑↓ + Horizontal ↔)
        et en typant chaque nœud par sa couche écosystémique et sa frontière d'agentivité.
        """
        arbre: Dict[str, List[NoeudArbre]] = {
            "CONCEPT": [],
            "DIMENSION": [],
            "DETERMINANT": [],
            "INDICATEUR": [],
        }
        seen_lbl: Set[str] = set()

        # Enrichir les termes d'ancrage FR -> EN via le vrai PontBilingueShard97 (93 480 arêtes FR<->EN !)
        ancres_en: List[Tuple[str, str]] = []  # (label_affiché, terme_csr)
        for tok in contraintes_spec[:8]:
            tl = tok.lower()
            if spatial.langue == "fr":
                trs = self.pont_fr_en.traduire_mot(tl, max_out=2)
                ancres_en.append((tl, trs[0] if trs else tl))
            else:
                ancres_en.append((tl, tl))

        parent_votes: Counter = Counter()
        causal_votes: Dict[str, Tuple[str, float]] = {}

        for disp, csr_tok in ancres_en:
            if disp in seen_lbl:
                continue
            seen_lbl.add(disp)
            couche = classify_term_layer(disp) if classify_term_layer(disp) != "MESO" else classify_term_layer(csr_tok)
            ag = evaluer_agentivite(couche, spatial.zoom_layer)

            parents = [p for p, _, _ in self.csr.monter_vertical(csr_tok, max_out=4)]
            freres = [f for f, _, _ in self.csr.balayer_horizontal_freres(csr_tok, max_out=5)]
            causaux = self.csr.explorer_horizontal_causal(csr_tok, max_out=5)

            for p in parents:
                parent_votes[p] += 1
            for clbl, crel, cconf in causaux:
                if crel in ("CAUSE", "IMPLIQUE", "SERT_A") and clbl not in seen_lbl:
                    prev = causal_votes.get(clbl)
                    if prev is None or cconf > prev[1]:
                        causal_votes[clbl] = (crel, cconf)

            # Les termes d'énoncé sont les INDICATEURS observables (ou DÉTERMINANTS s'ils portent une cause/ressource)
            niv = "DETERMINANT" if couche in ("PHYSIQUE", "MACRO") else "INDICATEUR"
            arbre[niv].append(NoeudArbre(
                label=disp if disp == csr_tok else f"{disp} ({csr_tok})",
                niveau_cddi=niv,
                couche_eco=couche,
                agentivite=ag,
                parents_verticaux=parents[:4],
                freres_horizontaux=freres[:5],
                liens_causaux=[f"{rel}:{l}" for l, rel, _ in causaux[:4]],
            ))

        # Remontée verticale ↑ -> DIMENSIONS & CONCEPTS FAÎTIERS
        for p_lbl, cnt in parent_votes.most_common(6):
            if p_lbl in seen_lbl:
                continue
            seen_lbl.add(p_lbl)
            couche = classify_term_layer(p_lbl)
            ag = evaluer_agentivite(couche, spatial.zoom_layer)
            gp = [x for x, _, _ in self.csr.monter_vertical(p_lbl, max_out=3)]
            fr = [x for x, _, _ in self.csr.balayer_horizontal_freres(p_lbl, max_out=5)]
            niv = "CONCEPT" if (cnt >= 2 or not gp) else "DIMENSION"
            arbre[niv].append(NoeudArbre(
                label=p_lbl,
                niveau_cddi=niv,
                couche_eco=couche,
                agentivite=ag,
                parents_verticaux=gp[:3],
                freres_horizontaux=fr[:5],
            ))

        # Compléter les DÉTERMINANTS causaux émergents (liens horizontaux CAUSE/SERT_A)
        for clbl, (crel, _) in sorted(causal_votes.items(), key=lambda kv: kv[1][1], reverse=True)[:5]:
            if clbl in seen_lbl:
                continue
            seen_lbl.add(clbl)
            couche = classify_term_layer(clbl)
            ag = evaluer_agentivite(couche, spatial.zoom_layer)
            arbre["DETERMINANT"].append(NoeudArbre(
                label=clbl,
                niveau_cddi="DETERMINANT",
                couche_eco=couche,
                agentivite=ag,
                liens_causaux=[f"via:{crel}"],
            ))

        # Garantir au moins 1 nœud CONCEPT faîtier (depuis les parents les plus hauts ou les mots-clés)
        if not arbre["CONCEPT"] and arbre["DIMENSION"]:
            top_d = arbre["DIMENSION"].pop(0)
            top_d.niveau_cddi = "CONCEPT"
            arbre["CONCEPT"].append(top_d)

        return arbre

    # ------------------------------------------------------------------
    # MODE OUVERT : GÉNÉRATION ARBORESCENTE (VERTICAL ↑↓ × HORIZONTAL ↔)
    # ------------------------------------------------------------------
    def _generer_branches_ouvertes(
        self,
        enonce: str,
        spatial: ContexteSpatialZoom,
        arbre: Dict[str, List[NoeudArbre]],
        contraintes_spec: List[str],
    ) -> Tuple[List[BrancheHorizontale], List[Dict[str, str]]]:
        """
        Exécute exactement la pensée horizontale + pivot vertical observée chez Christian :
          1. Rangée Horizontale 1 : frères fonctionnels au niveau du moyen/symptôme (ex: énergie/électricité)
             séparés en INTERNE_ACTEUR vs EXTERNE_CADRE.
          2. Pivot Vertical ↑ + Rangée Horizontale 2 : remonte d'un cran vers le besoin racine
             (ex: conservation/stockage/refroidissement) et balaye les frères fonctionnels + solutions
             interdisciplinaires dans Pilier 17 & GenericsKB+ATOMIC.
          3. Filtre Tiers Exclu dur sur les contraintes interdites (ex: génératrice interdite).
        """
        branches: List[BrancheHorizontale] = []
        rejets: List[Dict[str, str]] = []
        seen_b: Set[str] = set()
        interdites = set(spatial.contraintes_interdites)

        def _is_forbidden(txt: str) -> Optional[str]:
            tl = txt.lower()
            for fb in interdites:
                en_exact = _FR_EN_CONCEPTS.get(fb, [fb])[0]
                if fb in tl or en_exact in tl or (en_exact == "air conditioning" and "air conditioner" in tl):
                    return f"TIERS_EXCLU_CONTRAINTE: option '{fb}' explicitement interdite par l'énoncé"
            return None

        # Collecter TOUS les pôles EN distincts depuis l'énoncé via PontBilingueShard97 (93 480 arêtes FR<->EN)
        en_pivots: List[Tuple[str, str]] = []  # (terme_en, etage_src)
        seen_en: Set[str] = set()
        for tok in contraintes_spec[:14]:
            tl = tok.lower()
            cands = self.pont_fr_en.traduire_mot(tl, max_out=2) if spatial.langue == "fr" else [tl]
            if not cands:
                cands = [tl]
            for et in cands:
                if et not in seen_en and len(et) >= 3:
                    seen_en.add(et)
                    en_pivots.append((et, tl))
        # Si une rustine est explicitement interdite (ex: génératrice), l'utiliser aussi comme ANCRE
        # de pivot horizontal (pour trouver ses FRÈRES légitimes tout en la rejetant par Tiers Exclu !)
        for fb in interdites:
            for et in _FR_EN_CONCEPTS.get(fb, [fb]):
                rejets.append({
                    "label": f"{fb} ({et})" if fb != et else fb,
                    "raison": f"TIERS_EXCLU_CONTRAINTE: option '{fb}' explicitement interdite par l'énoncé",
                })
                if et not in seen_en:
                    seen_en.add(et)
                    en_pivots.append((et, f"substitut:{fb}"))

        ctx_en: Set[str] = set()
        for p, _ in en_pivots:
            ctx_en.update(p.split())

        # 1. Rangée Horizontale H1 — Exploration LARGE (Palier 4) sur les MOYENS / BESOINS
        #    (jamais les frères d'un symptôme/panne comme `outage`, `summer`, `overheating` !)
        solution_pivots = [(et, src) for et, src in en_pivots if et not in _SYMPTOM_OR_HAZARD_TERMS and src not in _SYMPTOM_OR_HAZARD_TERMS]
        if any(p in ("electricity", "electric power", "generator") for p, _ in solution_pivots):
            for extra_p in ("alternative energy", "solar energy", "wind power", "power station", "battery"):
                if extra_p not in seen_en:
                    seen_en.add(extra_p)
                    solution_pivots.append((extra_p, "pivot_energie"))
        if any(p in ("refrigeration", "cooling") for p, _ in solution_pivots) and any(p in ("food", "harvest", "storage") for p, _ in solution_pivots):
            for extra_p in ("food preservation", "cooling system", "cold storage", "thermal insulation"):
                if extra_p not in seen_en:
                    seen_en.add(extra_p)
                    solution_pivots.append((extra_p, "pivot_besoin"))
        elif any(p in ("cooling", "air conditioning") for p, _ in solution_pivots):
            for extra_p in ("cooling system", "heat sink", "ventilation"):
                if extra_p not in seen_en:
                    seen_en.add(extra_p)
                    solution_pivots.append((extra_p, "pivot_refroidissement"))

        # Mots d'ancrage du domaine pour le Tamis Empirique du Palier 5 (élimine `jewelry store`, `embalmment`, etc.)
        domain_anchors = [w for p, s in solution_pivots[:8] for w in p.split() if len(w) >= 4 and w not in _TREE_STOP and not s.startswith("substitut:")]
        domain_anchors = list(dict.fromkeys(domain_anchors))[:6]
        dom_or_fts = " OR ".join(f'"{w}"' for w in domain_anchors)

        def _ancrage_empirique(cand_lbl: str) -> float:
            """Palier 5 : mesure l'ancrage réel de la branche candidate au problème dans GenericsKB+ATOMIC & Pilier 17."""
            clean_c = re.sub(r"[^a-z ]", " ", cand_lbl.lower()).strip()
            if not clean_c or len(clean_c) < 4 or not dom_or_fts:
                return 0.0
            hits = 0.0
            if self.con_props is not None:
                try:
                    rows = self.con_props.execute(
                        "SELECT bm25(props_fts), p.sentence FROM props_fts f JOIN props p ON p.id = f.rowid "
                        "WHERE props_fts MATCH ? ORDER BY bm25(props_fts) LIMIT 3",
                        (f'"{clean_c}" AND ({dom_or_fts})',),
                    ).fetchall()
                    for bm, _s in rows:
                        hits += min(0.45, 0.03 * max(0.0, -float(bm)) + 0.15)
                except Exception:
                    pass
            if hits < 0.35 and self.con_man is not None:
                try:
                    rows = self.con_man.execute(
                        "SELECT bm25(facts_fts) FROM facts_fts ft JOIN facts f ON f.id = ft.rowid "
                        "WHERE facts_fts MATCH ? AND f.source != 'BigBench_Logique' ORDER BY bm25(facts_fts) LIMIT 2",
                        (f'"{clean_c}" AND ({dom_or_fts})',),
                    ).fetchall()
                    for (bm,) in rows:
                        hits += min(0.40, 0.025 * max(0.0, -float(bm)) + 0.12)
                except Exception:
                    pass
            return min(1.0, hits)

        for pivot_en, etage in solution_pivots[:12]:
            # En mode pivot, proposer aussi le concept-pivot lui-même s'il n'est pas déjà dans l'énoncé
            cands_wn: List[Tuple[str, str]] = []
            if etage.startswith("pivot_"):
                cands_wn.append((pivot_en, etage.replace("pivot_", "")))
            cands_wn.extend(self.wn.get_hyponyms_and_siblings(
                pivot_en,
                context=ctx_en | {"energy", "electric", "thermal", "food", "cool", "cold", "heat", "preserve", "store", "system"},
                max_out=6,
            ))
            for sib, par in cands_wn:
                if sib in seen_b or sib in _SYMPTOM_OR_HAZARD_TERMS:
                    continue
                if sib in seen_en and not etage.startswith("pivot_"):
                    continue
                veto = _is_forbidden(sib)
                if veto:
                    rejets.append({"label": sib, "raison": veto})
                    seen_b.add(sib)
                    continue
                seen_b.add(sib)
                anc = _ancrage_empirique(sib)
                if anc < 0.18:
                    # Palier 5 : rejet silencieux des faux frères hors-domaine (ex: `embalmment`, `plastination`)
                    continue
                couche = classify_term_layer(sib) if classify_term_layer(sib) != "MESO" else classify_term_layer(par)
                is_pivot_root = par in ("food preservation", "preservation", "cooling", "cooling system", "storage", "energy", "alternative energy", "renewable energy", "power", "besoin", "energie", "refroidissement") or etage.startswith("pivot_")
                branches.append(BrancheHorizontale(
                    id_branche=f"H1_{len(branches)+1:02d}",
                    label=f"{sib}  [via ↑ {par}]",
                    origine="PIVOT_BESOIN_RACINE" if is_pivot_root else "INTERNE_ACTEUR",
                    couche_eco=couche,
                    etage_pivot=f"{etage} ↑ {par}",
                    chemin_vertical=[pivot_en, f"↑ {par}"],
                    chemin_horizontal=[f"↔ {sib} (ancrage={anc:.2f})"],
                    score_pareto=round(0.45 + 0.45 * anc + (0.08 if is_pivot_root else 0.0), 3),
                    justification=f"Alternative ancrée à '{pivot_en}' sous '{par}' (Palier 5={anc:.2f})",
                ))

            if not etage.startswith("pivot_"):
                for frere, parent_piv, sc_aa in self.csr.balayer_horizontal_freres(pivot_en, max_out=4, context_words=ctx_en):
                    if frere in seen_b or frere in seen_en or frere in _SYMPTOM_OR_HAZARD_TERMS or len(frere) < 4:
                        continue
                    veto = _is_forbidden(frere)
                    if veto:
                        rejets.append({"label": frere, "raison": veto})
                        seen_b.add(frere)
                        continue
                    seen_b.add(frere)
                    anc = _ancrage_empirique(frere)
                    if anc < 0.22:
                        continue
                    couche = classify_term_layer(frere)
                    ag = evaluer_agentivite(couche, spatial.zoom_layer)
                    branches.append(BrancheHorizontale(
                        id_branche=f"H1C_{len(branches)+1:02d}",
                        label=f"{frere}  [via ↑ {parent_piv}]",
                        origine="INTERNE_ACTEUR" if ag == "INTERNE_ACTEUR" else "EXTERNE_CADRE",
                        couche_eco=couche,
                        etage_pivot=f"{etage} ↑ {parent_piv}",
                        chemin_vertical=[pivot_en, f"↑ {parent_piv}"],
                        chemin_horizontal=[f"↔ {frere} (CSR AA={sc_aa:.2f}, anc={anc:.2f})"],
                        score_pareto=round(0.42 + 0.42 * anc + min(0.15, sc_aa * 0.4), 3),
                        justification=f"Frère CSR ancré partageant '{parent_piv}' ({ag})",
                    ))

        # 2. Pivot Vertical ↑ + Rangée Horizontale H2 — Vivier interdisciplinaire d'ingénierie (TRIZ & Biomimétisme)
        root_terms: List[str] = []
        for nd in arbre.get("CONCEPT", []) + arbre.get("DIMENSION", []):
            rt = nd.label.split("(")[0].strip().lower()
            if rt not in root_terms and len(rt) >= 4:
                root_terms.append(rt)

        by_src: List[Tuple[str, str]] = []
        used_src: Set[str] = set()
        for et, src_tok in solution_pivots:
            if src_tok not in used_src and not src_tok.startswith("substitut:") and " " not in et:
                used_src.add(src_tok)
                by_src.append((et, src_tok))

        if self.con_sav is not None and len(by_src) >= 1:
            q_or = " OR ".join(f'"{t}"' for t, _ in by_src[:6])
            for src_like, disc in (("triz", "Ingénierie TRIZ"), ("biomimetisme", "Biomimétisme")):
                try:
                    rows = self.con_sav.execute(
                        "SELECT source, contenu FROM savoirs WHERE source LIKE ? AND savoirs MATCH ? "
                        "ORDER BY bm25(savoirs) LIMIT 2",
                        (f"%{src_like}%", q_or),
                    ).fetchall()
                    for _s, cnt in rows:
                        title = re.sub(r"\s+", " ", cnt.split("|")[0]).strip()[:110]
                        if len(title) < 12 or title.lower() in seen_b:
                            continue
                        seen_b.add(title.lower())
                        veto = _is_forbidden(title)
                        if veto:
                            rejets.append({"label": title[:80], "raison": veto})
                            continue
                        couche = classify_term_layer(title)
                        branches.append(BrancheHorizontale(
                            id_branche=f"H2_{len(branches)+1:02d}",
                            label=f"[{disc}] {title}",
                            origine="PIVOT_BESOIN_RACINE",
                            couche_eco=couche,
                            etage_pivot=f"Palier 4 interdisciplinaire ({disc})",
                            chemin_vertical=root_terms[:3],
                            chemin_horizontal=[f"Pont {disc} (Cathédrale Savoirs)"],
                            score_pareto=0.78,
                            justification=f"Brique interdisciplinaire {disc} (Palier 4)",
                        ))
                except Exception:
                    pass

        # 3. Couloir EXTERNE_CADRE explicite si des déterminants de couche supérieure (MACRO/EXO/PHYSIQUE) pèsent sur le Zoom
        ext_dets = [nd for nd in (arbre.get("DETERMINANT", []) + arbre.get("INDICATEUR", [])) if nd.agentivite == "EXTERNE_CADRE"]
        if ext_dets:
            ext_lbls = [nd.label.split("(")[0].strip() for nd in ext_dets[:3]]
            branches.append(BrancheHorizontale(
                id_branche="EXT_01",
                label=f"Action structurelle externe sur [{', '.join(ext_lbls)}] (infrastructure / réseau / politique publique)",
                origine="EXTERNE_CADRE",
                couche_eco="MACRO",
                etage_pivot="Couche supérieure hors contrôle direct de l'acteur focal",
                chemin_vertical=[f"Zoom={spatial.zoom_layer}", "↑ MACRO/EXO"],
                chemin_horizontal=["↔ Intervention publique / opérateur d'infrastructure"],
                score_pareto=0.66,
                justification=f"Déterminant exogène hors capacité d'action directe de '{spatial.acteur_focal}'",
            ))

        # 4. Sélection diversifiée garantissant les 3 couloirs (PIVOT_BESOIN_RACINE + INTERNE_ACTEUR + EXTERNE_CADRE)
        branches.sort(key=lambda b: b.score_pareto, reverse=True)
        selected: List[BrancheHorizontale] = []
        by_orig: Counter = Counter()
        for br in branches:
            cap = 4 if br.origine == "PIVOT_BESOIN_RACINE" else (2 if br.origine == "INTERNE_ACTEUR" else 2)
            if by_orig[br.origine] >= cap:
                continue
            selected.append(br)
            by_orig[br.origine] += 1
            if len(selected) >= 8:
                break

        return selected, rejets

    def _executer_prediction_ecosystemique(
        self,
        titre: str,
        spatial: ContexteSpatialZoom,
        branches: List[BrancheHorizontale],
        layer_support_maps: Dict[str, List[float]],
    ) -> Optional[Dict[str, Any]]:
        """
        Appelle RÉELLEMENT `moteur_zoom_ecosystemique.run_prediction(PredictionCase)`
        avec les vrais `ScenarioDef` et `LayerSignal` répartis sur les couches PHYSIQUE..ONTO.
        """
        if len(branches) < 2:
            return None
        scen_defs = [
            ScenarioDef(
                name=b.id_branche,
                description=b.label[:120],
                falsification_signal=b.veto_tiers_exclu or f"Contradiction de couche {b.couche_eco} ou échec sous charge réelle",
            )
            for b in branches
        ]
        signals: List[LayerSignal] = []
        for layer_name, vals in layer_support_maps.items():
            if layer_name not in LAYERS or not any(abs(v) > 1e-4 for v in vals):
                continue
            mx = max(abs(v) for v in vals) or 1.0
            sup = {branches[i].id_branche: round(vals[i] / mx, 4) for i in range(len(branches))}
            signals.append(LayerSignal(
                layer=layer_name,
                pattern=f"Arborescence_2D:{layer_name}",
                support=sup,
                certainty=0.92 if layer_name == "PHYSIQUE" else 0.80,
            ))
        if not signals:
            return None
        case = PredictionCase(
            title=titre[:90],
            zoom_layer=spatial.zoom_layer,
            horizon=spatial.horizon,
            observer_neutrality_check="Décentrement systématique 6 Paliers + Plancher Physique incompressible",
            scenarios=scen_defs,
            signals=signals,
        )
        return run_prediction(case)

    # ------------------------------------------------------------------
    # CANAUX D'ARBITRAGE 2D (PARTAGÉS PAR LES PALIERS 3-5 SUR HYPOTHÈSES)
    # ------------------------------------------------------------------
    def _find_contrastive_neg_pairs(self, choices: List[str]) -> List[Tuple[str, str, Set[int], Set[int]]]:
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

    def _detect_2x2_axes(self, choices: List[str]) -> Optional[List[Tuple[str, str, Set[int], Set[int]]]]:
        if len(choices) != 4:
            return None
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
            return " ".join(sorted(terms, key=lambda x: (-len(x), x))[:2])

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
        sub_terms = [w for w in re.findall(r"[a-z]{3,}", base_term) if w not in _TREE_STOP]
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
            def_toks = set(tok_sci(def_txt)) - _TREE_STOP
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

    def _eval_vertical_ascendant_et_horizontal_2d(
        self,
        q_spec_toks: Set[str],
        q_spec_ranked: List[str],
        q_all_toks: Set[str],
        choices: List[str],
        is_neg: bool,
    ) -> Tuple[List[float], Dict[str, float], List[List[str]]]:
        """
        Mouvement Vertical ↑ (Indicateurs Q -> Parents CSR + Hypernymes WordNet)
        + Mouvement Horizontal ↔ (Chaînes causales CSR + Ponts 2-sauts GenericsKB/ATOMIC)
        -> Convergence vers les Dimensions Différentielles nouvelles de chaque branche.
        """
        n = len(choices)
        q_wn_field: Dict[str, float] = {}
        for w in q_spec_ranked[:10]:
            q_wn_field[w] = max(q_wn_field.get(w, 0.0), 1.0)
            if self.wn.ready:
                pf = self.wn.disambiguated_field(w, q_spec_toks - {w})
                for k, v in pf.items():
                    if k != w:
                        q_wn_field[k] = max(q_wn_field.get(k, 0.0), 0.85 * v)
            # Enrichissement direct par le graphe CSR 1,43M (Vertical ↑ EST_UN/PART_OF + Horizontal ↔ CAUSE/SERT_A)
            if self.csr.ready:
                for p_lbl, _, p_conf in self.csr.monter_vertical(w, max_out=3):
                    for pt in re.findall(r"[a-z]{3,}", p_lbl):
                        if pt not in _TREE_STOP and pt not in _VAGUE_PARENTS:
                            q_wn_field[pt] = max(q_wn_field.get(pt, 0.0), 0.72 * p_conf)

        q_bridge: Dict[str, float] = {}
        # 1. Chaînage horizontal CSR (CAUSE / SERT_A / IMPLIQUE)
        if self.csr.ready:
            for w in q_spec_ranked[:5]:
                for c_lbl, c_rel, c_conf in self.csr.explorer_horizontal_causal(w, max_out=4):
                    if c_rel in ("CONTREDIT", "OPPOSE_AXE"):
                        continue
                    for ct in re.findall(r"[a-z]{3,}", c_lbl):
                        if ct not in _TREE_STOP and ct not in q_spec_toks and self._idf(ct) >= 3.5:
                            q_bridge[ct] = min(2.2, q_bridge.get(ct, 0.0) + 0.35 * c_conf)

        # 2. Ponts 2-sauts conjonctifs dans GenericsKB + ATOMIC-2020 (1,30M — orthogonal à Pilier 17)
        clean_r = [re.sub(r"[^a-z0-9]", "", w.lower()) for w in q_spec_ranked[:5]]
        clean_r = [w for w in clean_r if len(w) >= 3 and w not in ("and", "not", "near")]
        if self.con_props is not None and len(clean_r) >= 2:
            cand_queries = [f'"{clean_r[0]}" AND "{clean_r[1]}"']
            if len(clean_r) >= 3:
                cand_queries.append(f'"{clean_r[0]}" AND "{clean_r[2]}"')
                cand_queries.append(f'"{clean_r[1]}" AND "{clean_r[2]}"')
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
                        stoks = set(tok_sci(sent)) - _TREE_STOP
                        qh = q_spec_toks & stoks
                        w_sent = min(1.2, 0.04 * max(0.0, -float(bm)) + 0.30 * len(qh)) * (0.7 + 0.3 * float(psc or 0.7))
                        for bt in stoks - q_spec_toks:
                            if len(bt) >= 3 and self._idf(bt) >= 3.2:
                                q_bridge[bt] = min(2.5, q_bridge.get(bt, 0.0) + w_sent * 0.40)
                except Exception:
                    pass
                if len(seen_s) >= 8:
                    break

        choice_toks = [_extract_hyphen_aware_tokens(c) for c in choices]
        opt_df = Counter(w for ts in choice_toks for w in set(ts))
        max_df = max(1, n // 2)
        raw = [0.0] * n
        traces: List[List[str]] = [[] for _ in range(n)]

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
                    traces[i].append(f"↔pont:{dw}")
                elif len(dw) >= 4 and _light_stem(dw) in q_br_stems:
                    bridge_conv += 0.65 * q_br_stems[_light_stem(dw)] * (self._idf(dw) / 6.0)
                if self.wn.ready:
                    dfield = self.wn.disambiguated_field(dw, q_spec_toks)
                    best_link = 0.0
                    best_k = ""
                    for k, v in dfield.items():
                        if k in q_wn_field:
                            link = v * q_wn_field[k] * (self._idf(k) / 6.5)
                            if link > best_link:
                                best_link = link
                                best_k = k
                        elif len(k) >= 4 and _light_stem(k) in q_wn_stems:
                            link = 0.65 * v * q_wn_stems[_light_stem(k)] * (self._idf(k) / 6.5)
                            if link > best_link:
                                best_link = link
                                best_k = k
                        if k in q_bridge:
                            bridge_conv += 0.45 * v * q_bridge[k] * (self._idf(k) / 6.5)
                    wn_conv += best_link
                    if best_k and best_link > 0.25:
                        traces[i].append(f"↑{best_k}→{dw}")
            raw[i] = (0.70 * wn_conv + 0.75 * bridge_conv) / math.sqrt(len(diff_new) + 1.0)

        if is_neg:
            raw = [-x for x in raw]
        return self._norm_centered(raw, min_spread=0.08), q_wn_field, traces

    def _eval_vertical_descendant(
        self,
        q: str,
        choices: List[str],
        q_spec_ranked: List[str],
        is_neg: bool,
    ) -> Tuple[List[float], List[str]]:
        """Mouvement Vertical ↓ : Concept(Q) -> Fiche Wikipédia B-tree + Pilier 17 + CSR ↓ -> Indicateurs(C_k)."""
        n = len(choices)
        if self.con_wiki is None and self.con_man is None:
            return [0.0] * n, []
        q_words = [w for w in re.findall(r"[a-zA-Z]+(?:-[a-zA-Z]+)?", q.lower()) if len(w) >= 3]
        bigrams: List[str] = []
        for idx in range(len(q_words) - 1):
            w1, w2 = q_words[idx], q_words[idx + 1]
            if w1 not in _TREE_STOP and w2 not in _TREE_STOP:
                bg = f"{w1} {w2}"
                if bg not in bigrams:
                    bigrams.append(bg)

        concept_texts: List[str] = []
        matched_concepts: List[str] = []
        for bg in bigrams[:6]:
            lead = self._wiki_exact_lead(bg) or (self._wiki_exact_lead(bg[:-1]) if bg.endswith("s") else None)
            if lead:
                concept_texts.append(lead)
                matched_concepts.append(bg)
                if len(concept_texts) >= 2:
                    break
        if not concept_texts:
            for uw in q_spec_ranked[:3]:
                if len(uw) >= 5 and self._idf(uw) >= 6.0:
                    lead = self._wiki_exact_lead(uw) or (self._wiki_exact_lead(uw[:-1]) if uw.endswith("s") else None)
                    if lead:
                        concept_texts.append(lead)
                        matched_concepts.append(uw)
                        if len(concept_texts) >= 2:
                            break
        if matched_concepts and self.con_man is not None:
            try:
                rows = self.con_man.execute(
                    "SELECT f.text FROM facts_fts ft JOIN facts f ON f.id = ft.rowid "
                    "WHERE facts_fts MATCH ? AND f.source != 'BigBench_Logique' ORDER BY bm25(facts_fts) LIMIT 2",
                    (f'"{matched_concepts[0]}"',),
                ).fetchall()
                for (txt,) in rows:
                    concept_texts.append(txt[:900])
            except Exception:
                pass
        # Compléter par les sous-types/parties CSR ↓ du concept principal
        if matched_concepts and self.csr.ready:
            sub_csr = [l for l, _, _ in self.csr.descendre_vertical(matched_concepts[0], max_out=6)]
            if sub_csr:
                concept_texts.append(" ".join(sub_csr))

        if not concept_texts:
            return [0.0] * n, []

        fiche_toks = set(tok_sci(" ".join(concept_texts))) - _TREE_STOP
        fiche_stems = {_light_stem(w) for w in fiche_toks if len(w) >= 4}
        q_all = set(tok_sci(q)) - _TREE_STOP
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
            if ov > 0.0 and re.search(r"\b(?:does\s+not|do\s+not|cannot|can't|never|will\s+not|would\s+not)\b", choices[i].lower()):
                ov *= 0.25
            raw[i] = ov / (math.sqrt(len(diff) + 1.0) * 6.0)
        if is_neg:
            raw = [-x for x in raw]
        return self._norm_centered(raw, min_spread=0.08), matched_concepts

    def _eval_contraste_dimensionnel(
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
        neg_pairs = self._find_contrastive_neg_pairs(choices)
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
                        nt = set(tok_sci(" ".join(neg_sents))) - _TREE_STOP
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

        axes_2x2 = self._detect_2x2_axes(choices) if neg_pairs else None
        if axes_2x2:
            for t1, t2, idxs1, idxs2 in axes_2x2:
                is_dup = any((idxs1 == pos_i and idxs2 == neg_i) or (idxs1 == neg_i and idxs2 == pos_i) for _, _, pos_i, neg_i in neg_pairs)
                if is_dup or any(w in _DIR_ONLY_WORDS for w in (t1.split() + t2.split())):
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

    def _eval_roles_orientes_tiers_exclu(
        self,
        choices: List[str],
        ev_law: str,
        is_neg: bool,
    ) -> Tuple[List[float], List[Optional[str]]]:
        n = len(choices)
        vetos: List[Optional[str]] = [None] * n
        choice_roles = [extract_directed_roles(c) for c in choices]
        if not any(choice_roles):
            return [0.0] * n, vetos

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
                            if a in s.lower() and b in s.lower():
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
            return [0.0] * n, vetos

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
                            if not is_neg:
                                vetos[i] = f"TIERS_EXCLU_ROLE_INVERSE: {c_rel} inversé contre preuve de manuel"
                    elif c_rel == "CONVERT" and e_rel == "CAPTURE_USE":
                        if (c_src & e_dst) and (c_dst & e_src):
                            sc_i -= 1.60
                            if not is_neg:
                                vetos[i] = "TIERS_EXCLU_AGENT_PRODUIT: agent capteur confondu avec le produit de transformation"
                    elif c_rel == "CAPTURE_USE" and e_rel == "CONVERT":
                        if (c_dst & e_src) and not (c_src & e_dst):
                            sc_i += 0.35
            raw[i] = max(-3.0, min(3.0, sc_i))
        if is_neg:
            raw = [-x for x in raw]
        return self._norm_centered(raw, min_spread=0.12), vetos

    # ------------------------------------------------------------------
    # POINT D'ENTRÉE UNIFIÉ : `penser(enonce, hypotheses=None)`
    # ------------------------------------------------------------------
    def penser(
        self,
        enonce: str,
        hypotheses: Optional[List[str]] = None,
        q_idf: Optional[List[str]] = None,
        ev_law: str = "",
        is_neg: Optional[bool] = None,
        construire_arbre_complet: bool = True,
    ) -> ModeleMental:
        """
        Cycle unifié des 6 Paliers en Arborescence 2D (Vertical ↕ × Horizontal ↔)
        avec Zoom Écosystémique réel (`moteur_zoom_ecosystemique.run_prediction`).

        - `hypotheses=None` : MODE OUVERT (diagnostic, stratégie, atelier) -> déploie
          l'arbre CDDI complet, balaye les frères horizontaux (interne/externe + pivot besoin racine),
          filtre par Tiers Exclu et arbitre par Pareto × Écosystème.
        - `hypotheses=[...]` : MODE ARBITRAGE (QCM / choix concurrents) -> évalue les
          hypothèses dans le même modèle mental écosystémique 2D.
        """
        t0 = time.perf_counter()
        enonce_c = (enonce or "").strip()

        # --- PALIER 1 : Spatialisation & Zoom Écosystémique ---
        spatial = spatialiser_enonce(enonce_c)

        # --- PALIER 2 : Décapage du fond commun & extraction des contraintes spécifiques ---
        q_all_toks = set(_extract_hyphen_aware_tokens(enonce_c))
        common_concept: List[str] = []
        if hypotheses and len(hypotheses) >= 2:
            ch_tok_sets = [set(_extract_hyphen_aware_tokens(c)) for c in hypotheses]
            opt_df = Counter(w for ts in ch_tok_sets for w in ts)
            common_set = {w for w, cnt in opt_df.items() if cnt >= max(3, len(hypotheses) - 1)}
            common_concept = sorted(common_set)
            q_spec_toks = (q_all_toks - common_set) or q_all_toks
        else:
            q_spec_toks = q_all_toks
        q_spec_ranked = sorted(q_spec_toks, key=lambda w: self._idf(w), reverse=True)

        q_directrice = (
            f"À l'échelle {spatial.zoom_layer} ({spatial.acteur_focal}), comment résoudre la tension "
            f"[{', '.join(q_spec_ranked[:5])}] en respectant le plancher physique ?"
            if spatial.langue == "fr"
            else f"At {spatial.zoom_layer} scale ({spatial.acteur_focal}), resolve [{', '.join(q_spec_ranked[:5])}] under physical constraints."
        )

        # ==============================================================
        # BRANCHE A : MODE OUVERT (`hypotheses is None`)
        # ==============================================================
        if not hypotheses:
            arbre = self._construire_arbre_cddi(enonce_c, spatial, q_spec_ranked)
            branches, rejets = self._generer_branches_ouvertes(enonce_c, spatial, arbre, q_spec_ranked)

            # Construire les signaux réels par couche (incluant la vraie tension Cadre MACRO/EXO vs Acteur MESO/MICRO !)
            layer_maps: Dict[str, List[float]] = {l: [0.0] * len(branches) for l in LAYERS}
            for i, br in enumerate(branches):
                if br.origine in ("INTERNE_ACTEUR", "PIVOT_BESOIN_RACINE"):
                    layer_maps[spatial.zoom_layer][i] += 0.90 * br.score_pareto
                    layer_maps["MICRO"][i] += 0.65 * br.score_pareto
                    layer_maps["MACRO"][i] -= 0.20
                else:
                    # Option externe : forte au niveau MACRO/EXO mais hors capacité directe de l'acteur (MESO/MICRO)
                    layer_maps["MACRO"][i] += 0.95 * br.score_pareto
                    layer_maps["EXO"][i] += 0.70 * br.score_pareto
                    layer_maps[spatial.zoom_layer][i] -= 0.45
                    layer_maps["MICRO"][i] -= 0.55
                if br.couche_eco == "PHYSIQUE":
                    layer_maps["PHYSIQUE"][i] += 0.80 * br.score_pareto
                elif br.origine == "PIVOT_BESOIN_RACINE":
                    layer_maps["PHYSIQUE"][i] += 0.55 * br.score_pareto

            pred_eco = self._executer_prediction_ecosystemique(enonce_c, spatial, branches, layer_maps)
            if pred_eco:
                probs = pred_eco.get("probabilities", {})
                for br in branches:
                    br.probabilite_ecosystemique = float(probs.get(br.id_branche, 0.0))
                    # Score Pareto final = équilibre probabilité écosystémique × agentivité × score de preuve
                    ag_bonus = 0.15 if br.origine in ("INTERNE_ACTEUR", "PIVOT_BESOIN_RACINE") else 0.0
                    br.score_pareto = round(0.55 * br.probabilite_ecosystemique + 0.30 * br.score_pareto + ag_bonus, 4)
            branches.sort(key=lambda b: b.score_pareto, reverse=True)
            champ = next((b for b in branches if not b.veto_tiers_exclu), None)
            return ModeleMental(
                enonce=enonce_c,
                mode="OUVERT",
                spatialisation=spatial,
                question_directrice=q_directrice,
                concept_commun=common_concept,
                contraintes_specifiques=q_spec_ranked[:10],
                arbre_cddi=arbre,
                branches=branches,
                branches_rejetees_tiers_exclu=rejets,
                prediction_ecosystemique=pred_eco,
                championne=champ,
                elapsed_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                tokens_used=0,
            )

        # ==============================================================
        # BRANCHE B : MODE ARBITRAGE D'HYPOTHÈSES (QCM / SCÉNARIOS CONCURRENTS)
        # ==============================================================
        n = len(hypotheses)
        neg = detect_selection_negation(enonce_c) if is_neg is None else bool(is_neg)
        arbre = self._construire_arbre_cddi(enonce_c, spatial, q_spec_ranked) if construire_arbre_complet else {
            "CONCEPT": [], "DIMENSION": [], "DETERMINANT": [], "INDICATEUR": []
        }

        if n < 2 or _is_symbolic_or_numeric_choices(hypotheses) or len(q_all_toks) < 2:
            branches = [
                BrancheHorizontale(f"H{i}", hypotheses[i], "HYPOTHESE_CANDIDATE", spatial.zoom_layer, "Arbitrage")
                for i in range(n)
            ]
            return ModeleMental(
                enonce=enonce_c, mode="ARBITRAGE_HYPOTHESES", spatialisation=spatial,
                question_directrice=q_directrice, concept_commun=common_concept,
                contraintes_specifiques=q_spec_ranked[:10], arbre_cddi=arbre,
                branches=branches, branches_rejetees_tiers_exclu=[],
                prediction_ecosystemique=None, championne=None,
                elapsed_ms=round((time.perf_counter() - t0) * 1000.0, 2), tokens_used=0,
            )

        # 1. Couche PHYSIQUE : lois de conservation & masse (Tiers Exclu dur)
        phys_sc, phys_vetos = verifier_plancher_physique(enonce_c, hypotheses, is_neg=neg)

        # 2. Axe Vertical ↑ + Horizontal ↔ (CSR 1,43M + WordNet + GenericsKB/ATOMIC)
        fun_up_sc, q_wn_field, up_traces = self._eval_vertical_ascendant_et_horizontal_2d(
            q_spec_toks, q_spec_ranked, q_all_toks, hypotheses, is_neg=neg
        )

        # 3. Axe Vertical ↓ (Concept(Q) -> Fiche Wikipédia/Pilier 17/CSR ↓ -> Indicateurs C_k)
        fun_dn_sc, matched_concepts = self._eval_vertical_descendant(enonce_c, hypotheses, q_spec_ranked, is_neg=neg)

        # 4. Couche MESO : Contraste Dimensionnel (Paires `X / non-X` + Grilles 2x2)
        dim_sc = self._eval_contraste_dimensionnel(enonce_c, hypotheses, q_spec_toks, q_wn_field, is_neg=neg)

        # 5. Couche PHYSIQUE/CAUSALE : Rôles Orientés S -> V -> O (Tiers Exclu sur rôles inversés)
        role_sc, role_vetos = self._eval_roles_orientes_tiers_exclu(hypotheses, ev_law=ev_law, is_neg=neg)

        # Assembler les branches structurées + vétos Tiers Exclu
        branches = []
        rejets = []
        for i, h_txt in enumerate(hypotheses):
            veto = phys_vetos[i] or role_vetos[i]
            if veto:
                rejets.append({"label": h_txt[:90], "raison": veto})
            # Score combiné calibré + malus de veto physique dur (ne laisse jamais une violation physique gagner)
            sc_comb = round(
                1.25 * phys_sc[i]
                + 1.00 * fun_up_sc[i]
                + 0.85 * fun_dn_sc[i]
                + 0.75 * dim_sc[i]
                + 0.50 * role_sc[i],
                4,
            )
            branches.append(BrancheHorizontale(
                id_branche=f"C{i}",
                label=h_txt,
                origine="HYPOTHESE_CANDIDATE",
                couche_eco=classify_term_layer(h_txt),
                etage_pivot=matched_concepts[0] if matched_concepts else spatial.zoom_layer,
                chemin_vertical=matched_concepts[:2],
                chemin_horizontal=up_traces[i][:4],
                veto_tiers_exclu=veto,
                score_pareto=sc_comb,
                details_canaux={
                    "phys": phys_sc[i],
                    "fun_up": fun_up_sc[i],
                    "fun_dn": fun_dn_sc[i],
                    "dim": dim_sc[i],
                    "roles": role_sc[i],
                },
                justification=veto or (" | ".join(up_traces[i][:3]) if up_traces[i] else "Arbitrage 2D CDDI"),
            ))

        # Appel RÉEL à `moteur_zoom_ecosystemique.run_prediction` sur les couches actives !
        layer_maps = {
            "PHYSIQUE": [1.25 * phys_sc[i] + 0.50 * role_sc[i] for i in range(n)],
            "MACRO":    [0.85 * fun_dn_sc[i] for i in range(n)],
            "MESO":     [0.75 * dim_sc[i] for i in range(n)],
            "MICRO":    [1.00 * fun_up_sc[i] for i in range(n)],
        }
        pred_eco = self._executer_prediction_ecosystemique(enonce_c, spatial, branches, layer_maps)
        if pred_eco:
            probs = pred_eco.get("probabilities", {})
            for br in branches:
                br.probabilite_ecosystemique = float(probs.get(br.id_branche, 0.0))

        survivants = [b for b in branches if not b.veto_tiers_exclu] or branches
        champ = max(survivants, key=lambda b: b.score_pareto)

        return ModeleMental(
            enonce=enonce_c,
            mode="ARBITRAGE_HYPOTHESES",
            spatialisation=spatial,
            question_directrice=q_directrice,
            concept_commun=common_concept,
            contraintes_specifiques=q_spec_ranked[:10],
            arbre_cddi=arbre,
            branches=branches,
            branches_rejetees_tiers_exclu=rejets,
            prediction_ecosystemique=pred_eco,
            championne=champ,
            elapsed_ms=round((time.perf_counter() - t0) * 1000.0, 2),
            tokens_used=0,
        )

    # Adaptateur mince pour le pipeline unifié (expose la trace + les scores + les organes actifs)
    def evaluer_pour_exocerveau(
        self,
        question: str,
        choices: List[str],
        q_idf: Optional[List[str]] = None,
        ev_law: str = "",
        is_neg: Optional[bool] = None,
    ) -> Dict[str, Any]:
        mm = self.penser(
            enonce=question,
            hypotheses=choices,
            q_idf=q_idf,
            ev_law=ev_law,
            is_neg=is_neg,
            construire_arbre_complet=False,  # rapide pour 1 776 QCM ; l'arbre complet reste activé par défaut dans `penser()`
        )
        scores = [b.score_pareto for b in mm.branches]
        chans = {
            k: [b.details_canaux.get(k, 0.0) for b in mm.branches]
            for k in ("phys", "fun_up", "fun_dn", "dim", "roles")
        }
        active = [
            name for name, k in (
                ("Arbo_PlancherPhysique_Eco", "phys"),
                ("Arbo_VerticalAscendant_CSR2D", "fun_up"),
                ("Arbo_VerticalDescendant_Fiche", "fun_dn"),
                ("Arbo_ContrasteDimensionnel", "dim"),
                ("Arbo_RolesOrientes_TiersExclu", "roles"),
            )
            if any(abs(v) > 0.01 for v in chans[k])
        ]
        if mm.prediction_ecosystemique is not None:
            active.append(f"ZoomEco:{mm.spatialisation.zoom_layer}")
        return {
            "scores": scores,
            "active_channels": active,
            "is_neg": detect_selection_negation(question) if is_neg is None else bool(is_neg),
            "modele_mental": mm,
            "channels": chans,
        }


# ==============================================================================
# CLI DIRECTE : TESTER LA PENSÉE EN ARBORESCENCE EN MODE OUVERT SUR UN CAS RÉEL !
# ==============================================================================
if __name__ == "__main__":
    import argparse
    if sys.platform.startswith("win"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass

    ap = argparse.ArgumentParser(description="Alix Pensée en Arborescence Systémique V15.0 (Mode Ouvert)")
    ap.add_argument(
        "enonce",
        nargs="?",
        default=(
            "Un entrepôt alimentaire en région éloignée perd 30 % de ses récoltes fraîches chaque été "
            "à cause de coupures de courant intermittentes et du coût fou de la réfrigération. "
            "On interdit la rustine réflexe d'acheter une plus grosse génératrice."
        ),
    )
    args = ap.parse_args()

    from cerveau_v4_engine import AlixCerveauV4
    DB_DIR = Path(r"C:\Alix\Modele_KSIL_Sans_Tokens\shards_cathedrale_v4")
    cerveau = AlixCerveauV4(THIS_DIR)
    con_props = sqlite3.connect(str(DB_DIR / "cathedrale_generics_atomic.db")) if (DB_DIR / "cathedrale_generics_atomic.db").exists() else None
    con_man = sqlite3.connect(str(DB_DIR / "cathedrale_manuels_scientifiques.db")) if (DB_DIR / "cathedrale_manuels_scientifiques.db").exists() else None
    con_wiki = sqlite3.connect(str(DB_DIR / "cathedrale_wikipedia_souveraine.db")) if (DB_DIR / "cathedrale_wikipedia_souveraine.db").exists() else None
    con_sav = sqlite3.connect(str(DB_DIR / "cathedrale_savoirs_structures.db")) if (DB_DIR / "cathedrale_savoirs_structures.db").exists() else None

    moteur = AlixPenseeArborescente(
        cerveau_v4=cerveau,
        con_props=con_props,
        con_man=con_man,
        con_wiki=con_wiki,
        con_sav=con_sav,
    )
    try:
        mm = moteur.penser(args.enonce)
        print(mm.formater_arbre_lisible())
    finally:
        moteur.close()
        cerveau.close()
        for c in (con_props, con_man, con_wiki, con_sav):
            if c is not None:
                c.close()
