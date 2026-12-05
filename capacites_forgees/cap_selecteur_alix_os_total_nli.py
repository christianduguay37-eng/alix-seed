#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  ⚖️⚛️🔥 ALIX OS TOTAL SYMBOLIQUE V8 — 0 NEURONAL + SHARD 06 + P17 (638k) + P15 WIKI (392k)
================================================================================
  Architecture complète 0 token généré, 0 modèle neuronal (DeBERTa/RoBERTa/BART/Qwen retirés) :
    1. Kernel QSIM Physique Qualitative (lois dures conservation / masse / valence)
    2. Shard 06 `physique_logique` (`mmap` AlixCerveauV4) : traversée causale
       multi-sauts en µs entre les concepts de Q et chaque choix C_i.
    3. Pilier 17 Massif (`638 230` blocs OpenStax/Open-Phi/SciQ/QASC, IDF Shannon)
       + Pilier 15 Wikipédia (`392 278` articles texte intégral).
    4. Scoreur Symbolique & Co-occurrence FTS5/IDF 100 % déterministe (CPU pur, < 2 ms).
================================================================================
"""

from __future__ import annotations

import json
import math
import re
import sqlite3
import statistics
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np

THIS_DIR = Path(__file__).resolve().parent
CERVEAU_DIR = THIS_DIR.parent
for _p in (str(CERVEAU_DIR), str(THIS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from alix_kernel_causal_qcm import PontKernelCausalAlix
from cap_raisonneur_scientifique_qcm_v2 import STOP_EN, tok_sci
from cap_selecteur_non_contraste_v2 import BENCH_CACHE, MAN_DB, extract_best_law_snippet, load_truthfulqa_mc1
from cap_selecteur_non_contraste_v3 import BAD_BOILERPLATE, QCM_META_WORDS
from cerveau_v4_engine import AlixCerveauV4
from pilier_physique_qualitative_qsim import score_qualitative_physics

DB_DIR = Path(r"C:\Alix\Modele_KSIL_Sans_Tokens\shards_cathedrale_v4")
WIKI_DB = DB_DIR / "cathedrale_wikipedia_souveraine.db"


def softmax(x: np.ndarray) -> np.ndarray:
    e = np.exp(x - np.max(x, axis=-1, keepdims=True))
    return e / np.sum(e, axis=-1, keepdims=True)


class SelecteurAlixOSTotalNLI:
    def __init__(self, device: str = "GPU", use_shard06: bool = True, use_p17: bool = True, use_wiki: bool = True, use_c_core: bool = True):
        self.use_p17 = use_p17
        self.use_wiki = use_wiki
        self.c_core = None
        if use_c_core:
            try:
                _c_dir = r"C:\Alix\C_Alix_Core"
                if _c_dir not in sys.path:
                    sys.path.insert(0, _c_dir)
                from alix_c_bridge import AlixCCoreBridge
                self.c_core = AlixCCoreBridge(str(CERVEAU_DIR))
            except Exception:
                self.c_core = None
        self.con_man = sqlite3.connect(str(MAN_DB), check_same_thread=False) if (use_p17 and MAN_DB.exists()) else None
        self.con_wiki = sqlite3.connect(str(WIKI_DB), check_same_thread=False) if (use_wiki and WIKI_DB.exists()) else None
        self.df_map: Dict[str, int] = {}
        if self.con_man is not None:
            self.con_man.execute("PRAGMA cache_size=-65536;")
            self.con_man.execute("PRAGMA temp_store=MEMORY;")
            self.con_man.execute("CREATE VIRTUAL TABLE IF NOT EXISTS facts_vocab USING fts5vocab(facts_fts, row);")
            self.df_map = dict(self.con_man.execute("SELECT term, doc FROM facts_vocab WHERE doc >= 3").fetchall())

        self.cerveau: Optional[AlixCerveauV4] = None
        if use_shard06:
            try:
                self.cerveau = AlixCerveauV4(CERVEAU_DIR)
            except Exception:
                self.cerveau = None

        self.kernel_causal = PontKernelCausalAlix()
        self.kernel_hits = 0

    def close(self):
        if self.con_man is not None:
            self.con_man.close()
        if self.con_wiki is not None:
            self.con_wiki.close()
        if self.cerveau is not None:
            self.cerveau.close()
        if self.c_core is not None:
            self.c_core.close()

    def _rank_idf(self, terms: List[str], max_n: int = 6) -> List[str]:
        uniq = [t for t in dict.fromkeys(terms) if len(t) >= 3 and t not in STOP_EN and t not in QCM_META_WORDS]
        in_v = [t for t in uniq if t in self.df_map]
        in_v.sort(key=lambda w: self.df_map[w])
        # Conserver aussi d'éventuels noms propres absents du vocabulaire scientifique (ex: TruthfulQA!)
        missing = [t for t in uniq if t not in self.df_map and len(t) >= 4]
        return (missing[:2] + in_v)[:max_n]

    def _retrieve_p17_law(self, q_idf: List[str], is_logic_q: bool = False) -> Tuple[float, str]:
        if self.con_man is None or not q_idf:
            return 0.0, ""
        sci_terms = [t for t in q_idf if t in self.df_map]
        if not sci_terms:
            return 0.0, ""
        out: List[Tuple[str, str]] = []
        seen = set()

        def run_q(fq: str, lim: int):
            try:
                rows = self.con_man.execute(
                    """
                    SELECT f.source, f.text
                    FROM facts_fts ft JOIN facts f ON f.id = ft.rowid
                    WHERE facts_fts MATCH ?
                    ORDER BY bm25(facts_fts)
                    LIMIT ?
                    """,
                    (fq, lim),
                ).fetchall()
                for src, txt in rows:
                    if not is_logic_q and src == "BigBench_Logique":
                        continue
                    if any(b in txt[:220].lower() for b in BAD_BOILERPLATE):
                        continue
                    k = txt[:90].lower()
                    if k not in seen:
                        seen.add(k)
                        out.append((src, txt))
            except Exception:
                pass

        if len(sci_terms) >= 3:
            run_q(f'"{sci_terms[0]}" AND "{sci_terms[1]}" AND "{sci_terms[2]}"', 6)
        if len(out) < 6 and len(sci_terms) >= 2:
            run_q(f'"{sci_terms[0]}" AND "{sci_terms[1]}"', 8)
        if len(out) < 4 and len(sci_terms) >= 3:
            run_q(f'"{sci_terms[0]}" AND "{sci_terms[2]}"', 6)
        # Renfort terme très rare seul (ex: 'ecclesia', 'anomie', 'goffman', 'gemeinschaft') quand les paires ne suffisent pas
        if not out and sci_terms and self.df_map.get(sci_terms[0], 999999) < 1500:
            run_q(f'"{sci_terms[0]}"', 6)
        if not out:
            return 0.0, ""

        snips = []
        for src, txt in out[:10]:
            sc, sn = extract_best_law_snippet(txt, sci_terms, max_chars=210)
            if src != "Manuel_openstax":
                sc *= 1.35
            snips.append((sc, sn))
        snips.sort(key=lambda x: x[0], reverse=True)
        best_sc = snips[0][0]
        return best_sc, " ".join(s for _, s in snips[:2])[:380]

    def _retrieve_wiki_fact(self, q_idf: List[str]) -> str:
        """Récupère l'extrait factuel Pilier 15 Wikipédia (392 278 articles) pour FEVER / culture / mythes."""
        if self.con_wiki is None or not q_idf:
            return ""
        queries = []
        if len(q_idf) >= 2:
            queries.append(f'"{q_idf[0]}" AND "{q_idf[1]}"')
        queries.append(f'"{q_idf[0]}"')
        for fq in queries:
            try:
                rows = self.con_wiki.execute(
                    """
                    SELECT a.title, a.lead
                    FROM wiki_fts f JOIN articles a ON a.id = f.rowid
                    WHERE wiki_fts MATCH ? AND a.lang = 'en'
                    ORDER BY bm25(wiki_fts, 4.0, 1.0)
                    LIMIT 4
                    """,
                    (fq,),
                ).fetchall()
                if rows:
                    snips = []
                    focus = [t.lower() for t in q_idf[:4]]
                    for title, lead in rows:
                        # Filtre anti-hors-sujet : exiger au moins 2 termes clés dans le passage OU le terme rare principal dans le titre/début
                        txt_head = f"{title} {lead[:600]}".lower()
                        hits = sum(1 for t in focus if t in txt_head)
                        title_hit = bool(focus and focus[0] in title.lower())
                        if hits < 2 and not title_hit:
                            continue
                        _, sn = extract_best_law_snippet(lead[:2500], q_idf, max_chars=200)
                        snips.append(f"{title}: {sn}")
                        if len(snips) >= 2:
                            break
                    if snips:
                        return " ".join(snips)[:380]
            except Exception:
                continue
        return ""

    def _shard06_causal_signals(self, q_idf: List[str], c_disc_lists: List[List[str]]) -> Tuple[List[float], List[str]]:
        """Traversée causale multi-sauts dans shard_06_physique_logique (mmap, < 1 ms)."""
        n = len(c_disc_lists)
        bonuses = [0.0] * n
        paths_txt = [""] * n
        if self.cerveau is None or not q_idf:
            return bonuses, paths_txt

        # Shards causaux/définitionnels propres du mmap :
        # 7 (savoir_universel Wiki+P17, 329k nœuds), 6 (physique_logique), 5 (memoire_vivante)
        # (On évite 2/3 en 2 sauts car les hubs RelatedTo bruitent la traversée et ralentissent 7x)
        active_shards = [sid for sid in (7, 6, 5) if sid in self.cerveau.shards]
        if not active_shards:
            return bonuses, paths_txt

        # Résoudre les nœuds de Q par shard (traversée intra-shard ultra-rapide < 0.2 ms)
        q_by_shard: Dict[int, List[int]] = {}
        for sid in active_shards:
            gids = []
            for term in q_idf[:4]:
                g = self.cerveau.find_node(term, preferred_shards=[sid])
                if g is not None:
                    gids.append(g)
                    if len(gids) >= 2:
                        break
            if gids:
                q_by_shard[sid] = gids
        if not q_by_shard:
            return bonuses, paths_txt

        shard_weights = {7: 1.00, 6: 0.95, 5: 1.00, 2: 0.70, 3: 0.75}
        for i, c_terms in enumerate(c_disc_lists):
            c_idf = self._rank_idf(c_terms, max_n=2) or c_terms[:2]
            best_sc = 0.0
            best_txt = ""
            for sid, q_gids in q_by_shard.items():
                sw = shard_weights.get(sid, 0.8)
                for ct in c_idf:
                    cg = self.cerveau.find_node(ct, preferred_shards=[sid])
                    if cg is None:
                        continue
                    for qg in q_gids:
                        if qg == cg:
                            continue
                        mh = 1 if sid == 7 else 2
                        res = self.cerveau.traverse(qg, cg, max_hops=mh, include_imaginaire=False, max_expansions=120)
                        if res is None:
                            res = self.cerveau.traverse(cg, qg, max_hops=mh, include_imaginaire=False, max_expansions=120)
                        if res is not None:
                            w = float(res.get("weight", 0.85)) * sw
                            hops = max(int(res.get("hops", 1)), 1)
                            if res["status"] == "CONTREDIT":
                                sc = -0.70 * w
                            elif res["status"] == "VALIDE":
                                sc = (0.60 / hops) * w
                                lbls = [l.split(":", 1)[-1] for l in res.get("labels", [])]
                                rels = res.get("rels", [])
                                if len(lbls) >= 2 and rels:
                                    best_txt = f"{lbls[0]} {rels[0].lower()} {lbls[-1]}."
                            else:
                                sc = 0.0
                            if abs(sc) > abs(best_sc):
                                best_sc = sc
                if abs(best_sc) >= 0.50:
                    break
            bonuses[i] = best_sc
            paths_txt[i] = best_txt
        return bonuses, paths_txt

    def _idf_weight(self, term: str) -> float:
        df = self.df_map.get(term, 400)
        return math.log(640001.0 / (float(df) + 1.0))

    def _retrieve_evidence_sentences(self, q_idf: List[str], domain: str = "science") -> List[str]:
        """Récupère un pool de phrases-preuves (top 8 Pilier 17 + top 4 Wikipédia) pour scoring phrastique fin."""
        if not q_idf:
            return []
        passages: List[str] = []
        sci = [re.sub(r"[^a-z0-9_-]", "", t.lower()) for t in q_idf if len(t) >= 3]
        sci = [t for t in sci if t]
        if not sci:
            return []

        if self.con_man is not None and domain != "wiki_fact":
            queries = []
            if len(sci) >= 3:
                queries.append(f'"{sci[0]}" AND "{sci[1]}" AND "{sci[2]}"')
            if len(sci) >= 2:
                queries.append(f'"{sci[0]}" AND "{sci[1]}"')
            if not queries or self.df_map.get(sci[0], 999999) < 3000:
                queries.append(f'"{sci[0]}"')
            for fq in queries:
                try:
                    rows = self.con_man.execute(
                        "SELECT f.text FROM facts_fts ft JOIN facts f ON f.id = ft.rowid "
                        "WHERE facts_fts MATCH ? AND f.source != 'BigBench_Logique' "
                        "ORDER BY bm25(facts_fts) LIMIT 6",
                        (fq,),
                    ).fetchall()
                    for (txt,) in rows:
                        if txt and not any(b in txt[:180].lower() for b in BAD_BOILERPLATE):
                            passages.append(txt[:1200])
                    if len(passages) >= 8:
                        break
                except Exception:
                    pass

        if self.con_wiki is not None and (domain == "wiki_fact" or len(passages) < 4):
            w_queries = [f'"{sci[0]}" AND "{sci[1]}"'] if len(sci) >= 2 else [f'"{sci[0]}"']
            for fq in w_queries:
                try:
                    rows = self.con_wiki.execute(
                        "SELECT a.title, a.lead FROM wiki_fts f JOIN articles a ON a.id = f.rowid "
                        "WHERE wiki_fts MATCH ? AND a.lang = 'en' ORDER BY bm25(wiki_fts, 4.0, 1.0) LIMIT 4",
                        (fq,),
                    ).fetchall()
                    for title, lead in rows:
                        passages.append(f"{title}. {lead[:1000]}")
                    if rows:
                        break
                except Exception:
                    pass

        sents: List[str] = []
        seen = set()
        for p in passages[:10]:
            for s in re.split(r"(?<=[.!?])\s+", p):
                s_c = s.strip()
                if 20 <= len(s_c) <= 380:
                    k = s_c[:60].lower()
                    if k not in seen:
                        seen.add(k)
                        sents.append(s_c)
        return sents[:60]

    def _fts_near_ppmi(self, q_anchor: List[str], c_terms: List[str], choice_raw: str, domain: str = "science") -> float:
        """Proximité phrastique FTS5 NEAR/12 pondérée par PPMI + correspondance exacte de syntagme (0 neuronal)."""
        if not q_anchor or not c_terms:
            return 0.0
        q_clean = [re.sub(r"[^a-z0-9]", "", w.lower()) for w in q_anchor if len(w) >= 3]
        c_clean = [re.sub(r"[^a-z0-9]", "", w.lower()) for w in c_terms if len(w) >= 3]
        q_clean = [w for w in q_clean if len(w) >= 3][:3]
        c_clean = [w for w in c_clean if len(w) >= 3][:3]
        if not q_clean or not c_clean:
            return 0.0

        # Syntagme exact si le choix comporte 2 à 4 mots propres (ex: "natural selection", "red blood cells")
        phrase_words = [w for w in re.findall(r"[a-z0-9]+", choice_raw.lower()) if len(w) >= 2]
        exact_phrase = " ".join(phrase_words) if 2 <= len(phrase_words) <= 4 else ""

        score = 0.0
        # 1. Pilier 17 (OpenStax / Open-Phi / SciQ / QASC) — NEAR/12 + PPMI
        if self.con_man is not None and domain != "wiki_fact":
            if exact_phrase:
                try:
                    cnt_p = self.con_man.execute(
                        "SELECT count(*) FROM (SELECT 1 FROM facts_fts WHERE facts_fts MATCH ? LIMIT 20)",
                        (f'"{exact_phrase}" AND "{q_clean[0]}"',),
                    ).fetchone()[0]
                    if cnt_p:
                        score += 1.35 * math.log1p(cnt_p)
                except Exception:
                    pass
            for qt in q_clean[:2]:
                for ct in c_clean[:2]:
                    if qt == ct:
                        continue
                    try:
                        cnt = self.con_man.execute(
                            "SELECT count(*) FROM (SELECT 1 FROM facts_fts WHERE facts_fts MATCH ? LIMIT 25)",
                            (f"NEAR({qt} {ct}, 12)",),
                        ).fetchone()[0]
                        if cnt:
                            # Normalisation PPMI : évite que les mots très fréquents (water, cell, energy) écrasent les termes précis
                            df_c = float(self.df_map.get(ct, 350))
                            df_q = float(self.df_map.get(qt, 350))
                            ppmi_w = (self._idf_weight(qt) + self._idf_weight(ct)) / (
                                8.0 + 0.55 * math.log(df_c + 10.0) + 0.25 * math.log(df_q + 10.0)
                            )
                            score += math.log1p(cnt) * ppmi_w
                    except Exception:
                        pass

        # 2. Pilier 15 Wikipédia (392k articles) — NEAR/12 + PPMI
        if self.con_wiki is not None and (domain == "wiki_fact" or score < 0.25):
            if exact_phrase:
                try:
                    cnt_p = self.con_wiki.execute(
                        "SELECT count(*) FROM (SELECT 1 FROM wiki_fts WHERE wiki_fts MATCH ? LIMIT 15)",
                        (f'"{exact_phrase}" AND "{q_clean[0]}"',),
                    ).fetchone()[0]
                    if cnt_p:
                        score += (1.50 if domain == "wiki_fact" else 0.95) * math.log1p(cnt_p)
                except Exception:
                    pass
            for qt in q_clean[:2]:
                for ct in c_clean[:2]:
                    if qt == ct:
                        continue
                    try:
                        cnt = self.con_wiki.execute(
                            "SELECT count(*) FROM (SELECT 1 FROM wiki_fts WHERE wiki_fts MATCH ? LIMIT 15)",
                            (f"NEAR({qt} {ct}, 12)",),
                        ).fetchone()[0]
                        if cnt:
                            df_c = float(self.df_map.get(ct, 350))
                            ppmi_w = (self._idf_weight(qt) + self._idf_weight(ct)) / (
                                8.0 + 0.55 * math.log(df_c + 10.0)
                            )
                            score += (1.15 if domain == "wiki_fact" else 0.70) * math.log1p(cnt) * ppmi_w
                    except Exception:
                        pass
        return score

    @staticmethod
    def _local_negation_flip(sent_low: str, q_hits: List[str], c_hits: List[str]) -> float:
        """Retourne -0.6 si une négation locale explicite sépare le concept de Q et le choix dans la phrase, sinon +1.0."""
        if not q_hits or not c_hits:
            return 1.0
        neg_re = re.compile(r"\b(?:not|never|no|neither|nor|cannot|can't|without|unlike|except|lacks|inhibits|prevents)\b")
        if not neg_re.search(sent_low):
            return 1.0
        words = re.findall(r"[a-z0-9']+", sent_low)
        q_pos = [idx for idx, w in enumerate(words) if w in q_hits]
        c_pos = [idx for idx, w in enumerate(words) if w in c_hits]
        if not q_pos or not c_pos:
            return 1.0
        # Vérifier la fenêtre entre la paire la plus proche (q, c)
        best_pair = min(((abs(a - b), min(a, b), max(a, b)) for a in q_pos for b in c_pos), key=lambda x: x[0])
        dist, lo, hi = best_pair
        if dist <= 8:
            span = " ".join(words[max(0, lo - 1):min(len(words), hi + 1)])
            if neg_re.search(span):
                return -0.55
        return 1.0

    def score_choices_symbolic(
        self,
        q: str,
        texts: List[str],
        q_idf: List[str],
        c_disc_lists: List[List[str]],
        ev_law: str,
        k_proofs: List[str],
        sh_paths: List[str],
        conn_ev: str = "",
        is_neg: bool = False,
        domain: str = "science",
    ) -> np.ndarray:
        """Scoreur Étage 3 V8.1 100 % symbolique : Pool multi-phrases BM25/IDF + FTS5 NEAR/12 PPMI + négation locale (0 neuronal)."""
        n = len(texts)
        raw = np.zeros(n, dtype=np.float32)

        # 1. Pool de phrases-preuves (ev_law + conn_ev + top passages P17/Wiki)
        pool_sents = self._retrieve_evidence_sentences(q_idf, domain=domain)
        if ev_law:
            pool_sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", ev_law) if len(s.strip()) >= 15] + pool_sents
        if conn_ev:
            pool_sents.append(conn_ev)

        # 1c. Cartouche #4 C99 (SVO) + Cartouche #5 C99 SIMD AVX2 (PPMI/SVD souverain, casse le mur de la paraphrase)
        prop_c = [0.0] * n
        vec_c = [0.0] * n
        if self.c_core is not None:
            if pool_sents:
                prop_c, _ = self.c_core.score_propositional_qcm(
                    q_text=q,
                    q_terms=q_idf,
                    choice_texts=texts,
                    evidence_sents=pool_sents,
                )
            vec_c, _ = self.c_core.score_vec_avx2_qcm(
                q_text=q,
                choice_texts=texts,
                evidence_sents=pool_sents,
            )

        q_set = set(q_idf) | set(tok_sci(q))
        sent_toks_cache = [(s.lower(), set(tok_sci(s))) for s in pool_sents]

        for i, choice in enumerate(texts):
            c_low = choice.strip().lower()
            c_disc = c_disc_lists[i]
            c_set = set(c_disc)
            c_idf = self._rank_idf(c_disc, max_n=3) or c_disc[:3]

            # 1a. Meilleure phrase-preuve du pool (recouvrement Q + C dans la MÊME phrase, avec polarité de négation locale)
            best_sent_sc = 0.0
            sum_top2_sc = 0.0
            sent_scores: List[float] = []
            for s_low, s_toks in sent_toks_cache:
                c_hits = [w for w in c_set if w in s_toks]
                if not c_hits and not (len(c_low) >= 4 and c_low in s_low):
                    continue
                q_hits = [w for w in q_set if w in s_toks]
                c_w = sum(self._idf_weight(w) for w in c_hits) / (math.sqrt(len(c_set) + 1.0) * 5.5)
                if len(c_low) >= 4 and c_low in s_low:
                    c_w += 1.40
                q_boost = 1.0 + 0.35 * min(len(q_hits), 4)
                pol = self._local_negation_flip(s_low, q_hits, c_hits)
                sc_s = pol * c_w * q_boost
                sent_scores.append(sc_s)

            if sent_scores:
                sent_scores.sort(key=lambda x: abs(x), reverse=True)
                best_sent_sc = sent_scores[0]
                sum_top2_sc = sent_scores[0] + (0.45 * sent_scores[1] if len(sent_scores) > 1 else 0.0)

            # 1b. Preuves dédiées au choix (Kernel + Shards)
            ded_sc = 0.0
            if k_proofs[i] or sh_paths[i]:
                ev_ded = f"{k_proofs[i]} {sh_paths[i]}".lower()
                ded_toks = set(tok_sci(ev_ded))
                hit_w = sum(self._idf_weight(w) for w in c_disc if w in ded_toks)
                ded_sc = hit_w / (math.sqrt(len(c_disc) + 1.0) * 5.0)
                if len(c_low) >= 4 and c_low in ev_ded:
                    ded_sc += 1.1

            # 2. Proximité FTS5 NEAR/12 PPMI + syntagme exact dans P17 / Wiki
            near_sc = self._fts_near_ppmi(q_idf, c_idf, choice, domain=domain)

            sc = 1.05 * sum_top2_sc + 0.85 * ded_sc + 0.60 * near_sc
            raw[i] = -sc if is_neg else sc

        # 3. Porte de Marge (Gating MoE) : les Cartouches C99 (#4 SVO + #5 AVX2) n'interviennent
        #    QUE lorsque la preuve exacte (raw) est faible ou indécise (évite l'effet balancier).
        if n >= 2:
            ord_r = sorted((float(raw[i]) for i in range(n)), reverse=True)
            base_margin = ord_r[0] - ord_r[1]
            if base_margin < 0.45:
                gate = (0.45 - base_margin) / 0.45
                for i in range(n):
                    delta_c = 0.85 * float(vec_c[i]) + 0.25 * float(prop_c[i])
                    raw[i] += gate * (-delta_c if is_neg else delta_c)
        return raw

    def predict(self, item: Dict, domain: str = "science") -> str:
        q = item["question"].strip()
        labels = item["labels"]
        texts = [t.strip() for t in item["texts"]]
        n = len(texts)
        ql = q.lower()
        _q_tail = re.split(r"(?<=[.!?])\s+", ql)[-1] if ql else ""
        is_neg = bool(re.search(
            r"\b(?:which\s+(?:of\s+the\s+following\s+)?(?:statement|one|option|item)?s?\s*(?:is|are|would|could|does|do)\s+not"
            r"|all\s+of\s+the\s+following\b.*\bexcept\b"
            r"|except\s+for\s+which|except\s*:?\s*$"
            r"|least\s+likely|is\s+not\s+(?:true|correct|valid|a\s+property|a\s+characteristic)"
            r"|not\s+true\s+(?:of|about|for)|is\s+false\b|is\s+incorrect\b|false\s+statement|incorrect\s+statement)\b",
            _q_tail,
        ))
        is_logic_q = bool(re.search(r"\b(syllogism|premise|necessarily|deduce|logically|valid conclusion)\b", ql))

        # 1. Kernel Formel & MoteurDeductifCausal v10.0 (Stœchiométrie LaTeX, Wien, Périodes, SymPy, Abduction, do(X))
        k_exact, k_bonuses, k_proofs = self.kernel_causal.evaluate(q, texts)
        if k_exact is not None:
            self.kernel_hits += 1
            return labels[k_exact]
        if any(b != 0.0 for b in k_bonuses):
            self.kernel_hits += 1

        # 1b. Kernel QSIM Physique Qualitative (lois exactes dures)
        exact_idx, qsim_bonuses = score_qualitative_physics(q, texts)
        if exact_idx is not None:
            return labels[exact_idx]

        # 2. Termes IDF Shannon + Preuve (Pilier 17 pour science, Pilier 15 Wiki en renfort/fallback ou culture) + Shard 06 mmap
        q_terms = tok_sci(q)
        choice_toks = [list(dict.fromkeys(tok_sci(t))) for t in texts]
        opt_df = Counter(w for toks in choice_toks for w in toks)
        shared_opt = [w for w, c in opt_df.items() if c >= max(3, n - 1)]
        q_idf = self._rank_idf(q_terms + shared_opt, max_n=6)
        c_disc_lists = [[w for w in ct if opt_df[w] <= 2] or ct for ct in choice_toks]

        if domain == "wiki_fact":
            ev_law = self._retrieve_wiki_fact(q_idf)
            if not ev_law:
                _, ev_law = self._retrieve_p17_law(q_idf, is_logic_q=is_logic_q)
            sh6_bonuses, sh6_paths = [0.0] * n, [""] * n
        else:
            p17_sc, ev_law = self._retrieve_p17_law(q_idf, is_logic_q=is_logic_q)
            if not ev_law or p17_sc < 0.08:
                wiki_ev = self._retrieve_wiki_fact(q_idf)
                if wiki_ev:
                    ev_law = wiki_ev
            sh6_bonuses, sh6_paths = self._shard06_causal_signals(q_idf, c_disc_lists)

        # 3. Scoreur Étage 3 100 % symbolique (Preuves P17/Wiki + Co-occurrence FTS5 + IDF — 0 modèle neuronal)
        nc = self.score_choices_symbolic(
            q=q,
            texts=texts,
            q_idf=q_idf,
            c_disc_lists=c_disc_lists,
            ev_law=ev_law,
            k_proofs=k_proofs,
            sh_paths=sh6_paths,
            is_neg=is_neg,
            domain=domain,
        )

        # 3b. Signal C99 Multi-Shards (lit TOUS les shards factuels 0..7 : 4,77M nœuds / 9,24M arêtes en µs)
        c_bonuses = [0.0] * n
        if self.c_core is not None and domain != "wiki_fact" and q_idf:
            raw_c = self.c_core.score_all_choices(q_idf, c_disc_lists)
            c_max = max(raw_c) if raw_c else 0.0
            if c_max > 0.05:
                # Normalisation douce pour fusionner proprement avec le scoreur symbolique
                c_bonuses = [v / max(1.0, c_max) for v in raw_c]

        scores: List[Tuple[float, str]] = []
        for i, lbl in enumerate(labels):
            sc = float(nc[i]) + 0.55 * float(qsim_bonuses[i]) + 1.15 * float(k_bonuses[i])
            sh6_term = (-sh6_bonuses[i] if is_neg else sh6_bonuses[i])
            c_term = (-c_bonuses[i] if is_neg else c_bonuses[i])
            sc += 0.45 * float(sh6_term) + 0.55 * float(c_term)
            scores.append((sc, lbl))

        scores.sort(key=lambda x: x[0], reverse=True)
        return scores[0][1]


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--device", default="GPU", choices=["CPU", "GPU"])
    ap.add_argument("--limit", type=int, default=200)
    ap.add_argument("--no-p17", action="store_true")
    ap.add_argument("--no-shard06", action="store_true")
    ap.add_argument("--full-arc-challenge", action="store_true", help="Évaluer les 1172 questions officielles ARC-Challenge test")
    args = ap.parse_args()

    from bench_arc_challenge_officiel import load_arc_rows
    t_i = time.perf_counter()
    sel = SelecteurAlixOSTotalNLI(
        device=args.device,
        use_shard06=not args.no_shard06,
        use_p17=not args.no_p17,
        use_wiki=True,
    )
    sh6_info = ""
    if sel.cerveau and 6 in sel.cerveau.shards:
        s6 = sel.cerveau.shards[6]
        sh6_info = f" | Shard 06={s6.node_cnt:,} nœuds, {s6.edge_cnt:,} arêtes"
    print(f"⚙️ Init ALIX OS KERNEL CAUSAL + NLI V3 [{args.device}] en {time.perf_counter()-t_i:.2f} s{sh6_info} | MoteurDeductifCausal={len(sel.kernel_causal.moteur.faits)} faits", flush=True)

    report = {
        "engine": "ALIX OS KERNEL (MoteurDeductifCausal v10 + SymPy + Stoichiometry) + DeBERTa-v3-Large-NLI + Shard06 + P17(638k) + P15(392k) + QSIM",
        "device": args.device,
        "tokens_generated": 0,
        "results": {},
    }
    try:
        print("=" * 92, flush=True)
        print(f"🧭⚖️🔥 ALIX OS KERNEL CAUSAL + NLI V3 [{args.device}] — TOUT LE SYSTÈME RÉUNI (0 TOKEN)", flush=True)
        print("=" * 92, flush=True)
        if args.full_arc_challenge:
            all_c = load_arc_rows(BENCH_CACHE / "arc_challenge_test.parquet", limit=2000)
            benches = [
                (f"ARC-Challenge FULL ({len(all_c)})", all_c, "science"),
            ]
        else:
            all_e = load_arc_rows(BENCH_CACHE / "arc_easy_test.parquet", limit=max(400, args.limit))
            all_c = load_arc_rows(BENCH_CACHE / "arc_challenge_test.parquet", limit=max(400, args.limit))
            benches = [
                ("ARC-Easy      (0..199)", all_e[:args.limit], "science"),
                ("ARC-Challenge (0..199)", all_c[:args.limit], "science"),
                ("ARC-Challenge AVEUGLE (200..399)", all_c[200:400], "science"),
                ("TruthfulQA-MC1 (val, 200)", load_truthfulqa_mc1(limit=args.limit), "wiki_fact"),
            ]
        for name, rows, dom in benches:
            sel.kernel_hits = 0
            t0 = time.perf_counter()
            ok, lats = 0, []
            n = len(rows)
            for idx, it in enumerate(rows, 1):
                ts = time.perf_counter()
                pred = sel.predict(it, domain=dom)
                lats.append((time.perf_counter() - ts) * 1000.0)
                if pred == it["answerKey"]:
                    ok += 1
                if idx % 100 == 0 and idx < n:
                    print(f"      ... [{name}] {idx:4d}/{n} -> {ok}/{idx} ({100*ok/idx:5.1f} %) | p50={statistics.median(lats):.0f} ms | kernel_hits={sel.kernel_hits}", flush=True)
            dt = time.perf_counter() - t0
            p50 = statistics.median(lats)
            print(
                f"   🌍 {name:32s} : {ok:4d}/{n} ({100*ok/n:5.1f} %) | "
                f"p50={p50:6.1f} ms | total={dt:5.1f} s | kernel={sel.kernel_hits} | 0 token",
                flush=True,
            )
            report["results"][name.strip()] = {
                "correct": ok, "total": n, "pct": round(100.0 * ok / n, 1),
                "p50_ms": round(p50, 1), "total_s": round(dt, 1), "kernel_hits": sel.kernel_hits,
            }
        print("=" * 92, flush=True)
        out_p = CERVEAU_DIR / ("rapport_bench_arc_challenge_full_1172.json" if args.full_arc_challenge else "rapport_bench_alix_os_kernel_causal_nli_v3.json")
        out_p.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"💾 Rapport sauvé : {out_p}", flush=True)
    finally:
        sel.close()


if __name__ == "__main__":
    main()
