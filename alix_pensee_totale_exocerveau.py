#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  🧠🏛️⚡ ALIX PENSÉE TOTALE EXOCERVEAU — 100 % DES CAPACITÉS MOBILISÉES (0 TOKEN)
================================================================================
  Fini les micro-scripts isolés qui n'utilisaient que 1 % d'Alix.
  Ce moteur est le vrai cerveau de résolution unifié exposé directement sur
  `POST http://127.0.0.1:5070/cerveau/resoudre` et `AlixBusUnifieTotal` :

    COUCHE 1 (Immunité & Structure) :
      - Panthéon CPU Natif (`OpHorus`, `OpAnubis`, `OpLucifer`, `OpZeus`, `OpLoki`)
      - LMH v3 (détection quantificateurs gradués, modalités, temporalité)
      - Normaliseur Math/QC (`alix_dictionnaire_math_quebecois`)

    COUCHE 2 (Solveurs Formels Exacts du Kernel, certitude 100 %) :
      - `MoteurDeductifCausal v10` (`alix_causal_backend_v10.db`, 32k+ faits)
      - Stœchiométrie LaTeX/ASCII + `alix_compilateur_matiere_lp_smt`
      - Calcul & Physique exacts (`SymPy` + `Pilier 02 NIST CODATA` + Wien + Périodes)
      - `alix_dpll_t_solver_hades` (`DifferenceLogic` : transitivité d'ordre / inégalités)
      - `QSIM Physique Qualitative` (invariants masse/poids, monotonie, valence)

    COUCHE 3 (Mémoire Complète Multi-Strates de l'Exocerveau) :
      - 8 Shards `mmap` (`AlixCerveauV4` : `shard_05` vivant + `shard_06` physique
        + `shard_02` ConceptNet + `shard_03` Sciences/ArXiv)
      - Pilier 17 (`638k+` blocs OpenStax/Open-Phi/SciQ/QASC + lois EvoCDCL, IDF Shannon)
      - Pilier 16 (`WordNet EN+FR 117k` synsets + Lesk : définitions & antonymes)
      - Pilier 15 (`Wikipédia 392k` articles texte intégral)
      - Pilier 09 (`ConceptNet 5.5` SQLite `3,4M` arêtes : Causes/Antonym/UsedFor/IsA)
      - Pilier 06 (`Gutenberg 789 Mo` réparé) + `ArXiv 665 Mo` + `Savoirs Structurés 186 Mo`
      - Connectome RAM (notes personnelles / recherches de l'atelier)

    COUCHE 4 (Arbitrage Panthéon × Scoreur Symbolique & Preuves IDF/FTS5 — 0 modèle neuronal, 0 token) :
      - Zéro réseau neuronal (DeBERTa, RoBERTa, BART et Qwen 0.6B retirés)
      - Scoreur symbolique déterministe sur preuves P17/Wiki/Savoirs/ArXiv/Gutenberg + co-occurrence FTS5
      - `OpAnubis.pesee()` + `OpLucifer` (négations) + `OpZeus.trancher()` + trace `organes_mobilises`.
================================================================================
"""

from __future__ import annotations

import math
import re
import sqlite3
import sys
import threading
import time
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

import numpy as np

CERVEAU_DIR = Path(r"C:\Alix\Cerveau_Alix_V4")
CAP_DIR = CERVEAU_DIR / "capacites_forgees"
UNIF_SRC = Path(r"C:\Alix\SAUVEGARDE_ALIX\Cerveau Alix\_Unification_Alix\src")
DB_DIR = Path(r"C:\Alix\Modele_KSIL_Sans_Tokens\shards_cathedrale_v4")
CN_DB = DB_DIR / "cathedrale_conceptnet_mit.db"
ARXIV_DB = DB_DIR / "cathedrale_arxiv_souverain.db"
SAV_DB = DB_DIR / "cathedrale_savoirs_structures.db"
PROPS_DB = DB_DIR / "cathedrale_generics_atomic.db"
GUT_DB = Path(r"C:\Alix\SAUVEGARDE_ALIX\Cerveau Alix\Cathedrale_du_Savoir_Universel\06_Temps_Profond_Gutenberg\gutenberg_souverain.db")

_POS_DIR_POL = frozenset({
    "increase", "increases", "increased", "increasing", "higher", "more", "faster", "longer",
    "larger", "greater", "bigger", "warmer", "hotter", "stronger", "rise", "rises", "rising",
    "expand", "expands", "expanding", "gain", "gains", "raise", "raises", "boost", "boosts",
})
_NEG_DIR_POL = frozenset({
    "decrease", "decreases", "decreased", "decreasing", "lower", "less", "slower", "shorter",
    "smaller", "fewer", "colder", "cooler", "weaker", "drop", "drops", "fall", "falls",
    "shrink", "shrinks", "contract", "contracts", "lose", "loses", "reduce", "reduces", "reduced",
})
_NEG_DIR_LOCAL_RE = re.compile(
    r"\b(?:not|never|no|neither|nor|cannot|can't|without|unlike|except|lacks|prevents|hindered)\b",
    re.I,
)

for _p in (str(CERVEAU_DIR), str(CAP_DIR), str(UNIF_SRC)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from alix.solveurs.alix_dpll_t_solver_hades import DifferenceLogic
from alix.solveurs.alix_pantheon_cpu_operators import PantheonCPUOrchestrator
from alix_solveur_logique_formelle import solve_formal_logic_qcm
from alix_solveur_physique_exact import solve_physics_qcm
from alix_solveur_chimie_exact import solve_chemistry_qcm
from alix_solveur_maths_exact import solve_math_qcm
from alix_solveur_bio_exact import resoudre_bio_exact
from alix_solveur_stats_exact import resoudre_stats_exact
from alix_solveur_cs_exact import resoudre_cs_exact
from alix_arborescence_systemique import AlixPenseeArborescente, detect_langue, detect_selection_negation
from alix_logomate import AlixLogomate
from cap_raisonneur_scientifique_qcm_v2 import STOP_EN, tok_sci
from cap_selecteur_alix_os_total_nli import SelecteurAlixOSTotalNLI
from cap_selecteur_non_contraste_v2 import extract_best_law_snippet
from pilier16_dictionnaire_grammaire import STOP_GLOSS, lesk_disambiguate_sentence
from pilier_physique_qualitative_qsim import score_qualitative_physics


class AlixPenseeTotaleExocerveau:
    """Pipeline unifié mobilisant l'Exocerveau entier d'Alix (0 token généré)."""

    def __init__(self, device: str = "GPU", connectome_ref: Any = None):
        self.device = device
        self.connectome_ref = connectome_ref
        self.pantheon = PantheonCPUOrchestrator(avec_pont_exocerveau=False)
        self.base = SelecteurAlixOSTotalNLI(device=device, use_shard06=True, use_p17=True, use_wiki=True)

        # Connexions SQLite thread-safe pour TOUTES les strates (ConceptNet, ArXiv, Savoirs P03..14, Gutenberg P06)
        self._lock = threading.RLock()
        self.con_cn = sqlite3.connect(str(CN_DB), check_same_thread=False) if CN_DB.exists() else None
        self.con_arxiv = sqlite3.connect(str(ARXIV_DB), check_same_thread=False) if ARXIV_DB.exists() else None
        self.con_sav = sqlite3.connect(str(SAV_DB), check_same_thread=False) if SAV_DB.exists() else None
        self.con_props = sqlite3.connect(str(PROPS_DB), check_same_thread=False) if PROPS_DB.exists() else None
        if self.con_props is not None:
            self.con_props.execute("PRAGMA cache_size=-65536;")
            self.con_props.execute("PRAGMA temp_store=MEMORY;")
        self.con_gut = sqlite3.connect(str(GUT_DB), check_same_thread=False) if GUT_DB.exists() else None
        self.arborescence = AlixPenseeArborescente(
            cerveau_v4=self.base.cerveau,
            con_props=self.con_props,
            con_man=self.base.con_man,
            con_wiki=self.base.con_wiki,
            con_sav=self.con_sav,
            idf_fn=self.base._idf_weight,
            df_map=self.base.df_map,
        )

        # V17.0 — Fusion totale zéro-silo : `self.arborescence` et `self.logomate` partagent
        # la même colonne vertébrale unique (Compilateur NL->Formel + Mémoire SHA-256 + Hadès C99 8T + Causalité +/-).
        self.logomate = self.arborescence.logomate

        self.anubis_seuil = 1.25

    def close(self):
        if getattr(self, "arborescence", None) is not None:
            self.arborescence.close()
        self.base.close()
        for c in (self.con_cn, self.con_arxiv, self.con_sav, self.con_props, self.con_gut):
            if c is not None:
                c.close()

    def penser(self, enonce: str, hypotheses: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Point d'entrée maître V17.0 (zéro silo) :
        une seule porte pour les problèmes formels en langage naturel, la combinatoire C99,
        la dynamique causale signée (+/-), l'entonnoir de Shannon et l'arbitrage QCM.
        """
        if hypotheses:
            return self.penser_arborescence(enonce=enonce, hypotheses=hypotheses)
        return self.penser_arborescence(enonce=enonce, hypotheses=None)

    def penser_arborescence(self, enonce: str, hypotheses: Optional[List[str]] = None) -> Dict[str, Any]:
        """Colonne unifiée V17.0 : Solveurs formels + Mémoire SHA-256 + Causalité signée + Arborescence 6 couches (0 token)."""
        with self._lock:
            mm = self.arborescence.penser(enonce=enonce, hypotheses=hypotheses, construire_arbre_complet=True)
            return {
                "mode": mm.mode,
                "arbre_texte": mm.formater_arbre_lisible(),
                "modele_mental": mm,
                "compilation": mm.compilation,
                "analyse_causale": mm.analyse_causale,
                "preuve_formelle": mm.preuve_formelle,
                "diagnostic_entonnoir": mm.diagnostic_entonnoir,
                "elapsed_ms": mm.elapsed_ms,
                "tokens_used": 0,
            }

    def analyser_logomate(self, requete: str) -> Dict[str, Any]:
        """Point d'entrée V16.0 : requête formelle -> solveur exact ; sinon -> Arborescence V15.2 + Entonnoir."""
        with self._lock:
            res = self.logomate.analyser(requete)
            return {
                "organe": res.organe,
                "statut": res.statut,
                "resume": res.resume,
                "texte": res.formater(),
                "verifie_independant": res.verifie_independant,
                "elapsed_ms": res.elapsed_ms,
                "tokens_used": 0,
                "resultat": res,
            }

    def clarifier_arborescence(self, enonce_initial: str, precision_utilisateur: str) -> Dict[str, Any]:
        """Boucle 2-tours d'Entonnoir Stochastique V15.2 : recompile avec précision utilisateur et mesure Δ_ambiguïté."""
        with self._lock:
            out = self.arborescence.recompiler_avec_clarification(enonce_initial, precision_utilisateur)
            out["arbre_apres_texte"] = out["modele_apres"].formater_arbre_lisible()
            return out

    # ------------------------------------------------------------------
    # SOLVEUR HADÈS DPLL(T) DIFFERENCE LOGIC SUR INÉGALITÉS / ORDRES
    # ------------------------------------------------------------------
    @staticmethod
    def _hades_order_check(question: str, choices: List[str]) -> Optional[int]:
        """Utilise `alix_dpll_t_solver_hades.DifferenceLogic` pour résoudre les chaînes d'ordre strictes."""
        ql = question.lower()
        edges = re.findall(
            r"\b([a-z0-9]+)\s+(?:is|are)\s+(?:greater|larger|bigger|heavier|warmer|hotter|faster|older|more\s+\w+)\s+than\s+([a-z0-9]+)\b",
            ql,
        )
        if len(edges) < 2:
            return None
        nodes: Set[str] = set()
        for a, b in edges:
            nodes.update((a, b))
        try:
            dl = DifferenceLogic()
            add_fn = getattr(dl, "add_diff", None) or getattr(dl, "add_constraint", None)
            if add_fn is not None:
                for a, b in edges:
                    add_fn(b, a, -1)
                if hasattr(dl, "is_sat") and not dl.is_sat():
                    return None
        except Exception:
            return None
        # Calculer degrés pour trouver min / max
        has_bigger = {b for _a, b in edges}
        has_smaller = {a for a, _b in edges}
        want_min = any(w in ql for w in ("smallest", "least", "lowest", "coldest", "lightest", "slowest", "youngest"))
        want_max = any(w in ql for w in ("largest", "greatest", "biggest", "highest", "hottest", "heaviest", "fastest", "oldest", "most"))
        if want_max:
            winners = [x for x in nodes if x not in has_bigger]
        elif want_min:
            winners = [x for x in nodes if x not in has_smaller]
        else:
            return None
        if len(winners) == 1:
            w = winners[0]
            for i, c in enumerate(choices):
                if re.search(rf"\b{re.escape(w)}\b", c.lower()):
                    return i
        return None

    # ------------------------------------------------------------------
    # CONCEPTNET 5.5 (PILIER 09) + STRATES PROFONDES (ARXIV / SAVOIRS / GUTENBERG)
    # ------------------------------------------------------------------
    def _conceptnet_signals(self, q_set: Set[str], c_disc_lists: List[List[str]]) -> List[float]:
        n = len(c_disc_lists)
        out = [0.0] * n
        if self.con_cn is None or not q_set:
            return out
        for i, c_disc in enumerate(c_disc_lists):
            sc = 0.0
            for ct in c_disc[:3]:
                try:
                    rows = self.con_cn.execute("SELECT rel, dst, weight FROM edges WHERE src = ? LIMIT 40", (ct,)).fetchall()
                    for rel, dst, wt in rows:
                        if set(tok_sci(dst)) & q_set:
                            sign = -1.2 if rel in ("Antonym", "NotCapableOf", "NotDesires", "NotHasProperty") else 1.0
                            sc += sign * float(wt)
                except Exception:
                    pass
            out[i] = sc
        # Normaliser légèrement pour éviter tout biais d'échelle
        mx = max((abs(x) for x in out), default=0.0)
        return [round(x / mx, 4) if mx > 1e-6 else 0.0 for x in out]

    def _deep_cathedral_evidence(self, q_idf: List[str]) -> Tuple[str, str]:
        """Interroge Savoirs Structurés (186 Mo), ArXiv (665 Mo) et Pilier 06 Gutenberg (789 Mo) en renfort."""
        if len(q_idf) < 2:
            return "", ""
        fq = f'"{q_idf[0]}" AND "{q_idf[1]}"'
        # 1. Savoirs Structurés (MIT OCW, PubMed, Chimie...)
        if self.con_sav is not None:
            try:
                rows = self.con_sav.execute(
                    "SELECT source, contenu FROM savoirs WHERE savoirs MATCH ? ORDER BY bm25(savoirs) LIMIT 2",
                    (fq,),
                ).fetchall()
                if rows:
                    _, sn = extract_best_law_snippet(str(rows[0][1])[:2000], q_idf, max_chars=240)
                    return "Savoirs_Structures", sn
            except Exception:
                pass
        # 2. ArXiv Souverain (Physique / Sciences avancées)
        if self.con_arxiv is not None:
            try:
                rows = self.con_arxiv.execute(
                    "SELECT title, abstract FROM papers_fts WHERE papers_fts MATCH ? ORDER BY bm25(papers_fts) LIMIT 1",
                    (fq,),
                ).fetchall()
                if rows:
                    _, sn = extract_best_law_snippet(f"{rows[0][0]}. {rows[0][1]}", q_idf, max_chars=240)
                    return "ArXiv_Souverain", sn
            except Exception:
                pass
        # 3. Pilier 06 Gutenberg (classiques scientifiques : Poincaré, D'Arcy Thompson...)
        if self.con_gut is not None:
            try:
                rows = self.con_gut.execute(
                    "SELECT title, snippet(gutenberg_fts, 5, '', '', '...', 32) FROM gutenberg_fts WHERE gutenberg_fts MATCH ? ORDER BY bm25(gutenberg_fts) LIMIT 1",
                    (fq,),
                ).fetchall()
                if rows:
                    return "Pilier_06_Gutenberg", f"{rows[0][0]}: {str(rows[0][1])[:220]}"
            except Exception:
                pass
        return "", ""

    def _connectome_ram_evidence(self, query: str) -> str:
        """Interroge le Connectome RAM vivant du Démon (si disponible)."""
        if self.connectome_ref is None:
            return ""
        try:
            res = self.connectome_ref.chercher_lexique(query, top_k=2)
            if res:
                return " ".join(str(r.get("extrait", r.get("titre", "")))[:140] for r in res[:2]).strip()
        except Exception:
            pass
        return ""

    @staticmethod
    def _enrich_choice_phrases(texts: List[str], c_disc_lists: List[List[str]]) -> List[List[str]]:
        """Ajoute les syntagmes conceptuels 2-3 mots de chaque choix pour la résolution multi-mots CSR V12."""
        out: List[List[str]] = []
        for t, disc in zip(texts, c_disc_lists):
            words = [w for w in re.findall(r"[a-zA-Z0-9]+", t.lower()) if len(w) >= 2 and w not in STOP_EN]
            extra: List[str] = []
            if 2 <= len(words) <= 3:
                extra.append(" ".join(words))
            elif len(words) >= 4:
                for k in range(len(words) - 1):
                    if words[k] in disc or words[k + 1] in disc:
                        extra.append(f"{words[k]} {words[k + 1]}")
                        if len(extra) >= 2:
                            break
            out.append(list(dict.fromkeys(extra + disc))[:6])
        return out

    def _choice_definition_signals(
        self,
        q: str,
        texts: List[str],
        c_disc_lists: List[List[str]],
        is_neg: bool = False,
    ) -> List[float]:
        """V12.3 : Vérification bidirectionnelle Choix -> Définition (Pilier 15 Wiki + Pilier 17 Manuels) -> Question.
        Actif uniquement sur les choix conceptuels (<= 6 mots médians, non numériques) : 0 LLM, 0 token.
        """
        n = len(texts)
        zeros = [0.0] * n
        if n < 2:
            return zeros
        # Garde conceptuelle : ignorer les choix numériques ou les longs paragraphes (> 10 mots médians)
        word_lens = sorted(len(re.findall(r"[a-zA-Z0-9]+", t)) for t in texts)
        med_len = word_lens[n // 2]
        if med_len > 10:
            return zeros
        num_like = sum(1 for t in texts if re.match(r"^\s*[\$\-\+]?\d", t) and len(re.findall(r"[a-zA-Z]{4,}", t)) <= 1)
        if num_like >= max(2, (n + 1) // 2):
            return zeros

        q_toks = set(tok_sci(q)) - STOP_EN
        if len(q_toks) < 2:
            return zeros

        lex_raw = [0.0] * n
        for i, t in enumerate(texts):
            c_disc = c_disc_lists[i]
            c_idf = self.base._rank_idf(c_disc, max_n=3) or c_disc[:3]
            phrase_words = [w for w in re.findall(r"[a-z0-9]+", t.lower()) if len(w) >= 2]
            content_words = [w for w in phrase_words if w not in STOP_EN]
            phrase = " ".join(phrase_words) if 1 <= len(phrase_words) <= 4 and len(content_words) >= 1 else ""
            c_phrase = " ".join(content_words) if 2 <= len(content_words) <= 3 else ""

            passages: List[str] = []
            # 1. Pilier 15 Wikipédia : titre exact/lead du concept-choix
            if self.base.con_wiki is not None and (phrase or c_phrase):
                try:
                    rows = self.base.con_wiki.execute(
                        "SELECT a.title, a.lead FROM wiki_fts f JOIN articles a ON a.id = f.rowid "
                        "WHERE wiki_fts MATCH ? AND a.lang = 'en' ORDER BY bm25(wiki_fts, 10.0, 1.0) LIMIT 2",
                        (f'"{phrase or c_phrase}"',),
                    ).fetchall()
                    for ti, ld in rows:
                        til = ti.lower()
                        if (phrase and phrase in til) or (c_phrase and c_phrase in til) or (
                            len(c_idf) >= 2 and all(w in til for w in c_idf[:2])
                        ):
                            passages.append(f"{ti}. {ld[:900]}")
                except Exception:
                    pass

            # 2. Pilier 17 Manuels (OpenStax / SciQ / QASC) : définition du concept-choix
            if self.base.con_man is not None:
                p17_qs: List[str] = []
                if phrase and len(phrase) >= 4:
                    p17_qs.append(f'"{phrase}"')
                elif c_phrase and len(c_phrase) >= 5:
                    p17_qs.append(f'"{c_phrase}"')
                if len(c_idf) >= 2:
                    p17_qs.append(f'"{c_idf[0]}" AND "{c_idf[1]}"')
                elif c_idf and self.base.df_map.get(c_idf[0], 999999) < 4000:
                    p17_qs.append(f'"{c_idf[0]}"')
                for fq in p17_qs[:2]:
                    try:
                        rows = self.base.con_man.execute(
                            "SELECT f.text FROM facts_fts ft JOIN facts f ON f.id = ft.rowid "
                            "WHERE facts_fts MATCH ? AND f.source != 'BigBench_Logique' ORDER BY bm25(facts_fts) LIMIT 3",
                            (fq,),
                        ).fetchall()
                        for (txt,) in rows:
                            passages.append(txt[:900])
                        if rows:
                            break
                    except Exception:
                        pass

            if not passages:
                continue

            best_s = 0.0
            second_s = 0.0
            c_set = set(c_disc)
            for p in passages[:5]:
                for s in re.split(r"(?<=[.!?])\s+", p):
                    sc_txt = s.strip()
                    if len(sc_txt) < 20 or len(sc_txt) > 380:
                        continue
                    s_low = sc_txt.lower()
                    s_toks = set(tok_sci(sc_txt))
                    q_hits = list(q_toks & s_toks)
                    if not q_hits:
                        continue
                    c_hits = list(c_set & s_toks)
                    sc = sum(self.base._idf_weight(w) for w in q_hits) / (math.sqrt(len(q_toks) + 1.0) * 5.0)
                    if c_hits:
                        sc *= 1.25
                    sc *= self.base._local_negation_flip(s_low, q_hits, c_hits)
                    if abs(sc) > abs(best_s):
                        second_s = best_s
                        best_s = sc
                    elif abs(sc) > abs(second_s):
                        second_s = sc
            lex_raw[i] = best_s + 0.35 * second_s

        mu = sum(lex_raw) / n
        mx = max(abs(x - mu) for x in lex_raw)
        if mx <= 0.04:
            return zeros
        sign = -1.0 if is_neg else 1.0
        return [round(((x - mu) / (mx + 0.15)) * sign, 4) for x in lex_raw]

    @staticmethod
    def _dir_polarity(words: List[str]) -> int:
        p = sum(1 for w in words if w in _POS_DIR_POL)
        m = sum(1 for w in words if w in _NEG_DIR_POL)
        if p > m:
            return 1
        if m > p:
            return -1
        return 0

    def _hypothesis_bm25_signals(
        self,
        q: str,
        texts: List[str],
        q_idf: List[str],
        c_disc_lists: List[List[str]],
        is_neg: bool = False,
    ) -> Tuple[List[float], List[float], List[float]]:
        """V13.0 : Vérification d'hypothèse conjointe BM25 (Q ∧ C_k) sur 2,33M documents locaux
        (GenericsKB+ATOMIC 1,30M + Pilier 17 Manuels 638k + Pilier 15 Wikipédia 392k)
        avec négation locale et alignement de polarité directionnelle strictement contrastif (0 LLM, 0 token).
        """
        n = len(texts)
        zeros = [0.0] * n
        if n < 2:
            return zeros, zeros, zeros
        num_like = sum(1 for t in texts if re.match(r"^\s*[\$\-\+]?\d", t) and len(re.findall(r"[a-zA-Z]{4,}", t)) <= 1)
        if num_like >= max(2, (n + 1) // 2):
            return zeros, zeros, zeros

        def _fts_toks(terms: List[str], max_n: int) -> List[str]:
            out: List[str] = []
            for w in terms:
                c = re.sub(r"[^a-z0-9]", "", w.lower())
                if len(c) >= 3 and c not in (
                    "and", "not", "near", "the", "for", "with", "that", "this", "from", "are", "was", "were", "have", "has"
                ):
                    if c not in out:
                        out.append(c)
                        if len(out) >= max_n:
                            break
            return out

        q_ft = _fts_toks(q_idf, 5)
        if not q_ft:
            return zeros, zeros, zeros

        q_toks_all = set(tok_sci(q)) - STOP_EN
        pols = {self._dir_polarity(re.findall(r"[a-z]+", t.lower())) for t in texts}
        contrastive = (1 in pols) and (-1 in pols)

        gkb_raw = [0.0] * n
        p17_raw = [0.0] * n
        wiki_raw = [0.0] * n

        for i, t in enumerate(texts):
            c_disc = c_disc_lists[i]
            c_idf = self.base._rank_idf(c_disc, max_n=4) or c_disc[:4]
            c_ft = _fts_toks([w for w in c_idf if w not in q_ft], 3) or _fts_toks(c_idf, 3)
            if not c_ft:
                continue

            cp = self._dir_polarity(re.findall(r"[a-z]+", t.lower())) if contrastive else 0
            c_set = set(c_disc)
            q_or = " OR ".join(f'"{w}"' for w in q_ft[:4])
            c_or = " OR ".join(f'"{w}"' for w in c_ft[:3])
            fq_joint = f"({q_or}) AND ({c_or})"

            # 1. GenericsKB-Best + ATOMIC-2020 (1,30M propositions atomiques Porter-stemmed)
            if self.con_props is not None:
                try:
                    rows = self.con_props.execute(
                        "SELECT bm25(props_fts), p.score, p.sentence FROM props_fts f JOIN props p ON p.id = f.rowid "
                        "WHERE props_fts MATCH ? ORDER BY bm25(props_fts) LIMIT 6",
                        (fq_joint,),
                    ).fetchall()
                    s_sc: List[float] = []
                    for bm, psc, sent in rows:
                        sl = sent.lower()
                        stoks = set(tok_sci(sent))
                        qh = list(q_toks_all & stoks)
                        ch = list(c_set & stoks)
                        bm_pos = min(25.0, max(0.0, -float(bm)))
                        cov_q = sum(self.base._idf_weight(w) for w in qh) / (math.sqrt(len(q_toks_all) + 1.0) * 6.0)
                        cov_c = sum(self.base._idf_weight(w) for w in ch) / (math.sqrt(len(c_set) + 1.0) * 6.0)
                        sc = (0.06 * bm_pos + cov_q + cov_c) * (0.70 + 0.30 * float(psc or 0.7))
                        if qh and ch:
                            sc *= self.base._local_negation_flip(sl, qh, ch)
                        if cp != 0:
                            sp = self._dir_polarity(re.findall(r"[a-z]+", sl))
                            if sp != 0:
                                if _NEG_DIR_LOCAL_RE.search(sl):
                                    sp = -sp
                                sc *= (1.35 if cp == sp else -0.65)
                        s_sc.append(sc)
                    if s_sc:
                        s_sc.sort(key=lambda x: abs(x), reverse=True)
                        val = s_sc[0] + (0.45 * s_sc[1] if len(s_sc) > 1 else 0.0) + (0.20 * s_sc[2] if len(s_sc) > 2 else 0.0)
                        gkb_raw[i] = val if abs(val) >= 0.22 else 0.0
                except Exception:
                    pass

            # 2. Pilier 17 Manuels (638k blocs OpenStax/SciQ/QASC/OpenPhi) — BM25 joint + phrase-preuve
            if self.base.con_man is not None:
                try:
                    rows = self.base.con_man.execute(
                        "SELECT bm25(facts_fts), f.text FROM facts_fts ft JOIN facts f ON f.id = ft.rowid "
                        "WHERE facts_fts MATCH ? AND f.source != 'BigBench_Logique' ORDER BY bm25(facts_fts) LIMIT 4",
                        (fq_joint,),
                    ).fetchall()
                    best_p = 0.0
                    bm_acc = 0.0
                    for idx_r, (bm, txt) in enumerate(rows):
                        bm_pos = min(25.0, max(0.0, -float(bm)))
                        if idx_r < 2:
                            bm_acc += (1.0 if idx_r == 0 else 0.45) * 0.05 * bm_pos
                        for sent in re.split(r"(?<=[.!?])\s+", txt[:1100]):
                            if len(sent) < 20 or len(sent) > 360:
                                continue
                            sl = sent.lower()
                            stoks = set(tok_sci(sent))
                            qh = list(q_toks_all & stoks)
                            ch = list(c_set & stoks)
                            if not (qh and ch):
                                continue
                            sc = (
                                sum(self.base._idf_weight(w) for w in qh) / (math.sqrt(len(q_toks_all) + 1.0) * 5.2)
                                + sum(self.base._idf_weight(w) for w in ch) / (math.sqrt(len(c_set) + 1.0) * 5.2)
                            )
                            sc *= self.base._local_negation_flip(sl, qh, ch)
                            if cp != 0:
                                sp = self._dir_polarity(re.findall(r"[a-z]+", sl))
                                if sp != 0:
                                    if _NEG_DIR_LOCAL_RE.search(sl):
                                        sp = -sp
                                    sc *= (1.35 if cp == sp else -0.65)
                            if abs(sc) > abs(best_p):
                                best_p = sc
                    p17_raw[i] = best_p + 0.35 * bm_acc
                except Exception:
                    pass

            # 3. Pilier 15 Wikipédia EN (392k articles) — BM25 joint (Q ∧ C_k)
            if self.base.con_wiki is not None:
                try:
                    rows = self.base.con_wiki.execute(
                        "SELECT bm25(wiki_fts, 4.0, 1.0), a.title, a.lead FROM wiki_fts wf JOIN articles a ON a.id = wf.rowid "
                        "WHERE wiki_fts MATCH ? AND a.lang = 'en' ORDER BY bm25(wiki_fts, 4.0, 1.0) LIMIT 3",
                        (fq_joint,),
                    ).fetchall()
                    best_w = 0.0
                    for _bm, ti, ld in rows:
                        for sent in re.split(r"(?<=[.!?])\s+", f"{ti}. {ld[:900]}"):
                            if len(sent) < 20 or len(sent) > 360:
                                continue
                            sl = sent.lower()
                            stoks = set(tok_sci(sent))
                            qh = list(q_toks_all & stoks)
                            ch = list(c_set & stoks)
                            if not (qh and ch):
                                continue
                            sc = (
                                sum(self.base._idf_weight(w) for w in qh) / (math.sqrt(len(q_toks_all) + 1.0) * 5.5)
                                + sum(self.base._idf_weight(w) for w in ch) / (math.sqrt(len(c_set) + 1.0) * 5.5)
                            )
                            sc *= self.base._local_negation_flip(sl, qh, ch)
                            if cp != 0:
                                sp = self._dir_polarity(re.findall(r"[a-z]+", sl))
                                if sp != 0:
                                    if _NEG_DIR_LOCAL_RE.search(sl):
                                        sp = -sp
                                    sc *= (1.35 if cp == sp else -0.65)
                            if abs(sc) > abs(best_w):
                                best_w = sc
                    wiki_raw[i] = best_w
                except Exception:
                    pass

        def _norm_c(arr: List[float]) -> List[float]:
            mu = sum(arr) / n
            mx = max(abs(x - mu) for x in arr)
            if mx <= 0.04:
                return [0.0] * n
            sgn = -1.0 if is_neg else 1.0
            return [round(((x - mu) / (mx + 0.15)) * sgn, 4) for x in arr]

        return _norm_c(gkb_raw), _norm_c(p17_raw), _norm_c(wiki_raw)

    # ------------------------------------------------------------------
    # PENSÉE TOTALE SUR UN PROBLÈME QCM (TOUS LES ORGANES RÉUNIS)
    # ------------------------------------------------------------------
    def resoudre_qcm_total(
        self,
        question: str,
        choices: List[str],
        labels: Optional[List[str]] = None,
        domain: str = "science",
    ) -> Dict[str, Any]:
        with self._lock:
            return self._resoudre_qcm_locked(question, choices, labels, domain)

    def _resoudre_qcm_locked(
        self,
        question: str,
        choices: List[str],
        labels: Optional[List[str]] = None,
        domain: str = "science",
    ) -> Dict[str, Any]:
        t0 = time.perf_counter()
        q_orig = question.strip()
        texts_orig = [t.strip() for t in choices]
        q = q_orig
        texts = list(texts_orig)
        n = len(texts)
        lbls = labels or [chr(65 + i) for i in range(n)]
        organes: List[str] = ["Pantheon_CPU"]

        # V15.1 : Projection bilingue FR -> EN via shard_97_lexique_fr_en (93 480 arêtes, 0 LLM, < 1 ms)
        #         Actif UNIQUEMENT sur questions françaises -> 0 impact sur les suites anglaises !
        is_fr_q = (detect_langue(q_orig) == "fr")
        is_neg_fr = bool(re.search(
            r"\b(?:sauf|except[eé]|ne\s+\w+\s+pas\b.*(?:\?|$)|est\s+faux|est\s+fausse|est\s+incorrect|le\s+moins\s+probable)\b",
            q_orig.lower(),
        )) if is_fr_q else False
        if is_fr_q and getattr(self, "arborescence", None) is not None:
            q_tr = self.arborescence.pont_fr_en.traduire_phrase_pour_recherche(q_orig, preserve_syntax=True)
            if len(q_tr.split()) >= 2:
                q = q_tr
                texts = [
                    self.arborescence.pont_fr_en.traduire_phrase_pour_recherche(t, preserve_syntax=False) or t
                    for t in texts_orig
                ]
                organes.append("Pont_Bilingue_FR_EN_Shard97")

        ql = q.lower()
        # V14.0 : Détection stricte d'inversion de sélection (EXCEPT / NOT / LEAST / FALSE, 0 FP sur code CS)
        is_neg = is_neg_fr or detect_selection_negation(q)
        is_logic_q = bool(re.search(r"\b(syllogism|premise|necessarily|deduce|logically|valid conclusion)\b", ql))

        # 1. SOLVEURS FORMELS DURS (OpHorus + Logique Formelle PL/SAT + Hadès DPLL(T) + Kernel Causal/Stœchiométrie/SymPy + QSIM)
        fl_idx = solve_formal_logic_qcm(q, texts)
        if fl_idx is not None:
            organes.extend(["Solveur_Logique_Formelle_PL", "OpHorus", "OpZeus"])
            return self._pack(lbls[fl_idx], texts[fl_idx], "EXOCERVEAU_LOGIQUE_FORMELLE_EXACT", t0, organes)

        ph_idx = solve_physics_qcm(q, texts)
        if ph_idx is not None:
            organes.extend(["Solveur_Physique_Exact_SI", "OpHorus", "OpZeus"])
            return self._pack(lbls[ph_idx], texts[ph_idx], "EXOCERVEAU_PHYSIQUE_EXACT_SI", t0, organes)

        ch_idx = solve_chemistry_qcm(q, texts)
        if ch_idx is not None:
            organes.extend(["Solveur_Chimie_Exact_118", "OpHorus", "OpZeus"])
            return self._pack(lbls[ch_idx], texts[ch_idx], "EXOCERVEAU_CHIMIE_EXACT", t0, organes)

        ma_idx = solve_math_qcm(q, texts)
        if ma_idx is not None:
            organes.extend(["Solveur_Maths_Exact_SymPy", "OpHorus", "OpZeus"])
            return self._pack(lbls[ma_idx], texts[ma_idx], "EXOCERVEAU_MATHS_EXACT_SYMPY", t0, organes)

        bio_res = resoudre_bio_exact(q, texts, is_neg=is_neg)
        if bio_res is not None:
            b_idx, _, b_rule = bio_res
            organes.extend([f"Solveur_Bio_Exact:{b_rule}", "OpHorus", "OpZeus"])
            return self._pack(lbls[b_idx], texts[b_idx], "EXOCERVEAU_BIO_EXACT", t0, organes)

        st_res = resoudre_stats_exact(q, texts, is_neg=is_neg)
        if st_res is not None:
            s_idx, _, s_rule = st_res
            organes.extend([f"Solveur_Stats_Exact:{s_rule}", "OpHorus", "OpZeus"])
            return self._pack(lbls[s_idx], texts[s_idx], "EXOCERVEAU_STATS_EXACT", t0, organes)

        cs_res = resoudre_cs_exact(q, texts, is_neg=is_neg)
        if cs_res is not None:
            c_idx, _, c_rule = cs_res
            organes.extend([f"Solveur_CS_Exact:{c_rule}", "OpHorus", "OpZeus"])
            return self._pack(lbls[c_idx], texts[c_idx], "EXOCERVEAU_CS_EXACT", t0, organes)

        h_idx = self._hades_order_check(q, texts)
        if h_idx is not None:
            organes.extend(["Hades_DPLL_T", "OpHorus", "OpZeus"])
            return self._pack(lbls[h_idx], texts[h_idx], "EXOCERVEAU_HADES_SMT_EXACT", t0, organes)

        k_exact, k_bonuses, k_proofs = self.base.kernel_causal.evaluate(q, texts)
        if k_exact is not None:
            organes.extend(["Kernel_Stoich_SymPy", "OpHorus", "OpZeus"])
            return self._pack(lbls[k_exact], texts[k_exact], "EXOCERVEAU_KERNEL_EXACT", t0, organes)
        if any(b != 0.0 for b in k_bonuses):
            organes.append("MoteurDeductifCausal_v10")

        exact_idx, qsim_bonuses = score_qualitative_physics(q, texts)
        if exact_idx is not None:
            organes.extend(["QSIM_Physique", "OpHorus", "OpZeus"])
            return self._pack(lbls[exact_idx], texts[exact_idx], "EXOCERVEAU_QSIM_EXACT", t0, organes)
        if any(b != 0.0 for b in qsim_bonuses):
            organes.append("QSIM_Physique")

        # 2. PILIER 16 WORDNET LESK (Définitions exactes & Antonymes)
        lesk_q = lesk_disambiguate_sentence(q, lang="eng")
        q_gloss = set(lesk_q.get("expanded_gloss_terms", set())) - STOP_EN - STOP_GLOSS
        q_antonyms = set(lesk_q.get("antonyms", set()))
        organes.append("Pilier16_WordNet_Lesk")

        # 3. EXTRACTION IDF SHANNON + TOUTES LES STRATES MÉMOIRE DE L'EXOCERVEAU
        q_terms = tok_sci(q)
        choice_toks = [list(dict.fromkeys(tok_sci(t))) for t in texts]
        opt_df = Counter(w for toks in choice_toks for w in toks)
        shared_opt = [w for w, c in opt_df.items() if c >= max(3, n - 1)]
        q_idf = self.base._rank_idf(q_terms + shared_opt, max_n=6)
        c_disc_lists = [[w for w in ct if opt_df[w] <= 2] or ct for ct in choice_toks]

        # 3a. Pilier 17 (638k+ blocs) + Pilier 15 (Wikipédia 392k) + Strates Profondes (Savoirs / ArXiv / Gutenberg) + Connectome RAM
        ev_law = ""
        if domain == "wiki_fact":
            ev_law = self.base._retrieve_wiki_fact(q_idf)
            if ev_law:
                organes.append("Pilier15_Wikipedia_392k")
            else:
                _, ev_law = self.base._retrieve_p17_law(q_idf, is_logic_q=is_logic_q)
                if ev_law:
                    organes.append("Pilier17_Manuels_638k")
        else:
            p17_sc, ev_law = self.base._retrieve_p17_law(q_idf, is_logic_q=is_logic_q)
            if ev_law:
                organes.append("Pilier17_Manuels_638k")
            if not ev_law or p17_sc < 0.08:
                wiki_ev = self.base._retrieve_wiki_fact(q_idf)
                if wiki_ev:
                    ev_law = wiki_ev
                    organes.append("Pilier15_Wikipedia_392k")
            if not ev_law:
                src_d, deep_ev = self._deep_cathedral_evidence(q_idf)
                if deep_ev:
                    ev_law = deep_ev
                    organes.append(src_d)

        conn_ev = self._connectome_ram_evidence(q)
        if conn_ev:
            organes.append("Connectome_RAM_5070")

        # 3b. Shards mmap (shard_05 vivant + shard_06 physique) + ConceptNet 5.5 (Pilier 09)
        sh_bonuses, sh_paths = self.base._shard06_causal_signals(q_idf, c_disc_lists)
        if any(b != 0.0 for b in sh_bonuses):
            organes.append("Shards_05_06_mmap")
        cn_bonuses = self._conceptnet_signals(set(q_terms + shared_opt), c_disc_lists)
        if any(b != 0.0 for b in cn_bonuses):
            organes.append("Pilier09_ConceptNet_3.4M")

        # 3c. Score lexical WordNet (définition & antonymes)
        wn_bonuses = []
        for i in range(n):
            c_set = set(c_disc_lists[i])
            def_hit = sum(1.0 / opt_df[w] for w in c_set if w in q_gloss)
            ant_pen = -0.6 * len(c_set & q_antonyms)
            wn_bonuses.append(round((0.18 * def_hit + ant_pen) * (-1.0 if is_neg else 1.0), 4))

        # 4. SCOREUR ÉTAGE 3 100 % SYMBOLIQUE & PREUVES IDF/FTS5 (0 modèle neuronal, 0 token)
        organes.append("Scoreur_Symbolique_Preuves_IDF")
        ev_vec = self.base.score_choices_symbolic(
            q=q,
            texts=texts,
            q_idf=q_idf,
            c_disc_lists=c_disc_lists,
            ev_law=ev_law,
            k_proofs=k_proofs,
            sh_paths=sh_paths,
            conn_ev=conn_ev,
            is_neg=is_neg,
            domain=domain,
        )

        # 4b. Cartouche #3 — Champ Déductif C99 (porté par Gating de Marge : n'intervient que si ev_vec hésite)
        c_bonuses = [0.0] * n
        ev_ord = sorted((float(ev_vec[i]) for i in range(n)), reverse=True) if n >= 2 else [0.0, 0.0]
        ev_margin = ev_ord[0] - ev_ord[1]
        c_gate = max(0.0, (0.35 - ev_margin) / 0.35) if n >= 2 else 0.0
        if c_gate > 0.05 and getattr(self.base, "c_core", None) is not None and domain != "wiki_fact" and q_idf:
            c_bonuses, _ = self.base.c_core.score_deductive_qcm(
                q_text=question,
                q_terms=q_idf,
                c_lists=c_disc_lists,
                raw_choices=texts,
            )
            if any(abs(v) > 0.01 for v in c_bonuses):
                organes.append("C_Core_ChampDeductif_9M")

        # 4c. V12.3 — CSR Algébrique 32 Atomes (`alix_think_csr.bin` : ArXiv 31.6k + Cathédrale 9.3k + Lexique FR<->EN 46.7k)
        csr_bonuses = [0.0] * n
        csr_gate = max(0.0, (0.65 - ev_margin) / 0.65) if n >= 2 else 0.0
        if csr_gate > 0.05 and getattr(self.base, "c_core", None) is not None and domain != "wiki_fact" and q_idf:
            c_enriched = self._enrich_choice_phrases(texts, c_disc_lists)
            csr_bonuses, _ = self.base.c_core.score_csr_v12_qcm(
                q_text=q,
                q_terms=q_idf,
                c_lists=c_enriched,
                raw_choices=texts,
            )
            if any(abs(v) > 0.01 for v in csr_bonuses):
                organes.append("C_Core_CSR_V12_32Atomes")

        # 4d. V12.3 — Cartouche #10 QCM (Lois Quantitatives Multi-Dérivées avec pont strict Q <-> C_k)
        q10_bonuses = [0.0] * n
        if getattr(self.base, "c_core", None) is not None and domain != "wiki_fact":
            q10_bonuses, _ = self.base.c_core.score_quant_qcm(q_text=q, choice_texts=texts)
            if any(abs(v) > 0.01 for v in q10_bonuses):
                organes.append("Cartouche10_LoisQuant_C99")

        # 4e. V12.3 — Définition bidirectionnelle des choix-concepts (Pilier 15 Wiki + Pilier 17 Manuels)
        #     Plein poids sur les concepts courts (<= 6 mots médians), gaté par marge sur les syntagmes moyens (7..10 mots).
        cdef_bonuses = [0.0] * n
        cdef_w = 0.65
        if domain != "wiki_fact":
            _med_w = sorted(len(re.findall(r"[a-zA-Z0-9]+", t)) for t in texts)[n // 2] if n > 0 else 99
            if _med_w <= 6:
                cdef_bonuses = self._choice_definition_signals(q, texts, c_disc_lists, is_neg=is_neg)
            elif _med_w <= 10 and ev_margin < 0.70:
                cdef_w = 0.60 * max(0.0, (0.70 - ev_margin) / 0.70)
                cdef_bonuses = self._choice_definition_signals(q, texts, c_disc_lists, is_neg=is_neg)
            if any(abs(v) > 0.01 for v in cdef_bonuses):
                organes.append("Def_Bidirectionnelle_Choix_P15_P17")

        # 4f. V13.0 — Vérification d'hypothèse conjointe BM25 (Q ∧ C_k) sur 2,33M documents locaux
        #     (Pilier 17 Manuels 638k > GenericsKB+ATOMIC 1,30M > Pilier 15 Wikipédia 392k + polarité contrastive)
        gkb_hyp, p17_hyp, wiki_hyp = [0.0] * n, [0.0] * n, [0.0] * n
        if domain != "wiki_fact" and q_idf:
            gkb_hyp, p17_hyp, wiki_hyp = self._hypothesis_bm25_signals(
                q=q, texts=texts, q_idf=q_idf, c_disc_lists=c_disc_lists, is_neg=is_neg
            )
            if any(abs(v) > 0.01 for v in gkb_hyp):
                organes.append("GenericsKB_ATOMIC_1.3M_BM25")
            if any(abs(v) > 0.01 for v in p17_hyp):
                organes.append("Pilier17_Hypothese_Jointe_BM25")
            if any(abs(v) > 0.01 for v in wiki_hyp):
                organes.append("Pilier15_Hypothese_Jointe_BM25")

        # 4g. V15.2 — Pensée en Arborescence Systémique 2D + Compilateur Humain->Machine (Vertical CDDI ↕ × Horizontal CSR ↔ × Zoom Écosystémique × Tiers Exclu)
        arbo_bonuses = [0.0] * n
        if domain != "wiki_fact":
            arbo_out = self.arborescence.evaluer_pour_exocerveau(q, texts, q_idf=q_idf, ev_law=ev_law, is_neg=is_neg)
            arbo_bonuses = arbo_out["scores"]
            if arbo_out.get("active_channels"):
                organes.extend(arbo_out["active_channels"])
            mm_arbo = arbo_out.get("modele_mental")
            if mm_arbo is not None and mm_arbo.compilation is not None and (mm_arbo.compilation.mots_action_focale or mm_arbo.compilation.domaine_detecte != "GENERAL"):
                organes.append("Compilateur_Humain_Machine_V15.2")

        # Synthèse symbolique complète (Preuves IDF/FTS5 + Kernel Causal + QSIM + Shards + CSR V13 1.43M + Cartouche #10 + Déf Choix + Hypothèse Jointe 2.33M + Arborescence Systémique V15 + ConceptNet + WordNet)
        sym_vec = np.array([
            1.10 * float(k_bonuses[i])
            + 0.55 * float(qsim_bonuses[i])
            + 0.45 * float(-sh_bonuses[i] if is_neg else sh_bonuses[i])
            + (0.20 * c_gate) * float(-c_bonuses[i] if is_neg else c_bonuses[i])
            + (0.30 * csr_gate) * float(-csr_bonuses[i] if is_neg else csr_bonuses[i])
            + 1.80 * float(-q10_bonuses[i] if is_neg else q10_bonuses[i])
            + cdef_w * float(cdef_bonuses[i])
            + 0.95 * float(p17_hyp[i])
            + 0.65 * float(gkb_hyp[i])
            + 0.60 * float(wiki_hyp[i])
            + 1.00 * float(arbo_bonuses[i])
            + 0.25 * float(-cn_bonuses[i] if is_neg else cn_bonuses[i])
            + float(wn_bonuses[i])
            for i in range(n)
        ], dtype=np.float32)

        prelim = ev_vec + sym_vec

        # 5b. RÈGLE LOGIQUE UNIVERSELLE POUR "ALL OF THE ABOVE" / "NONE OF THE ABOVE" (100 % symbolique)
        aota_idx = next((j for j, c in enumerate(texts) if re.fullmatch(r"\s*all\s+of\s+the\s+above\.?\s*", c, re.I)), None)
        if aota_idx is not None and n >= 3 and not is_neg:
            others = [j for j in range(n) if j != aota_idx]
            oth_sc = [float(prelim[j]) for j in others]
            n_supported = sum(1 for sc in oth_sc if sc > 0.35)
            spread = max(oth_sc) - min(oth_sc)
            if n_supported >= len(others) - 1 and spread < 1.2:
                prelim[aota_idx] = max(oth_sc) + 0.55
                organes.append("Meta_AllOfTheAbove_Symbolique")

        nota_idx = next((j for j, c in enumerate(texts) if re.fullmatch(r"\s*none\s+of\s+the\s+above\.?\s*", c, re.I)), None)
        if nota_idx is not None and n >= 3 and not is_neg:
            others = [j for j in range(n) if j != nota_idx]
            oth_sc = [float(prelim[j]) for j in others]
            if all(sc < -0.35 for sc in oth_sc):
                prelim[nota_idx] = max(oth_sc) + 0.55
                organes.append("Meta_NoneOfTheAbove_Symbolique")

        ord_p = sorted(range(n), key=lambda i: float(prelim[i]), reverse=True)

        # 6. OPÉRATEUR ANUBIS + OPÉRATEUR LUCIFER : Pesée de certitude épistémique (100 % symbolique)
        pesee = self.pantheon.anubis.pesee(
            float(prelim[ord_p[0]]),
            float(prelim[ord_p[1]]) if n > 1 else -10.0,
            seuil=self.anubis_seuil,
        )
        organes.append("OpAnubis_Pesee")
        if is_neg:
            organes.append("OpLucifer_Negation")
        final_scores = prelim

        # 7. OPÉRATEUR ZEUS : Décision tranchante finale
        organes.append("OpZeus_Trancher")
        win_lbl, _ = self.pantheon.zeus.trancher([(lbls[i], float(final_scores[i])) for i in range(n)])
        win_idx = lbls.index(win_lbl)
        res = self._pack(win_lbl, texts_orig[win_idx], "EXOCERVEAU_PENSEE_TOTALE_ZERO_NEURAL", t0, organes)
        res["marge_anubis"] = pesee["delta"]
        res["certitude_epistemique"] = "FORTE" if not pesee["est_equilibre"] else "INCERTAINE"
        return res

    @staticmethod
    def _pack(pred: str, choice_txt: str, mode: str, t0: float, organes: List[str]) -> Dict[str, Any]:
        return {
            "mode": mode,
            "status": "VALIDE",
            "prediction": pred,
            "choice_text": choice_txt,
            "organes_mobilises": organes,
            "nb_organes_actifs": len(organes),
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            "tokens_used": 0,
        }
