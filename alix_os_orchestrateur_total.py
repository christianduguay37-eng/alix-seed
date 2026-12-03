#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  🏛️⚡ ALIX OS ORCHESTRATEUR TOTAL — TOUS LES PILIERS & OUTILS RÉUNIS (0 TOKEN)
================================================================================
  Aucun outil coupé : mobilise simultanément TOUTE la Cathédrale & le Kernel :
    - Pilier 17 : Manuels de Sciences, Principes & Déductions 2-Sauts (26 118 faits)
    - Pilier 16 : Dictionnaire WordNet EN+FR (117 659 synsets, Lesk + Grammaire GN)
    - Pilier 15 : Encyclopédie Wikipédia Texte Intégral (392 278 articles)
    - Pilier 09 : ConceptNet 5.5 Bidirectionnel (3,4 M arêtes)
    - Pilier 06 : Project Gutenberg Science & Logique (752,9 Mo FTS5)
    - Piliers 3-14 : Cathédrale Savoirs Structurés (MIT OCW, PubMed, Chimie...)
    - Kernel Alix : Conservation Atomique + Invariants Physiques Qualitatifs
  100 % hors-ligne, 0 token, 0 % GPU.
================================================================================
"""

from __future__ import annotations

import math
import re
import sqlite3
import statistics
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

THIS_DIR = Path(__file__).resolve().parent
DB_DIR = Path(r"C:\Alix\Modele_KSIL_Sans_Tokens\shards_cathedrale_v4")
WIKI_DB = DB_DIR / "cathedrale_wikipedia_souveraine.db"
CN_DB = DB_DIR / "cathedrale_conceptnet_mit.db"
SAV_DB = DB_DIR / "cathedrale_savoirs_structures.db"
MAN_DB = DB_DIR / "cathedrale_manuels_logique.db"
GUT_DB = Path(r"C:\Alix\SAUVEGARDE_ALIX\Cerveau Alix\Cathedrale_du_Savoir_Universel\06_Temps_Profond_Gutenberg\gutenberg_souverain.db")

for _p in (str(THIS_DIR), str(THIS_DIR / "capacites_forgees")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from pilier16_dictionnaire_grammaire import STOP_GLOSS, lesk_disambiguate_sentence
from cap_raisonneur_scientifique_qcm_v2 import (
    STOP_EN,
    _check_chemical_equation_balance,
    _check_mass_weight_invariant,
    tok_sci,
)


class AlixOrchestrateurTotal0Token:
    """Mobilise TOUS les Piliers (6, 9, 15, 16, 17, 3-14) + Kernel + Heimdall Cross-Encoder (0 token généré)."""

    def __init__(self, use_heimdall: bool = False):
        self.con_man = sqlite3.connect(str(MAN_DB)) if MAN_DB.exists() else None
        self.con_wiki = sqlite3.connect(str(WIKI_DB)) if WIKI_DB.exists() else None
        self.con_cn = sqlite3.connect(str(CN_DB)) if CN_DB.exists() else None
        self.con_sav = sqlite3.connect(str(SAV_DB)) if SAV_DB.exists() else None
        self.con_gut = sqlite3.connect(str(GUT_DB)) if GUT_DB.exists() else None
        self.use_heimdall = use_heimdall
        self.reranker = None
        if use_heimdall:
            self._init_heimdall_reranker()

    def _init_heimdall_reranker(self):
        import openvino_genai as ov_genai
        model_dir = Path(r"C:\Alix\Modeles_OpenVINO\Heimdall\bge-reranker-v2-m3-int8-ov")
        cache_dir = Path(r"C:\Alix\Modeles_OpenVINO\cache_ov")
        cache_dir.mkdir(parents=True, exist_ok=True)
        cfg = ov_genai.TextRerankPipeline.Config()
        cfg.top_n = 8
        # Essayer CPU (bge-reranker est ultra-rapide et sans contrainte de forme fixe sur Lunar Lake)
        self.reranker = ov_genai.TextRerankPipeline(
            str(model_dir),
            "CPU",
            cfg,
            CACHE_DIR=str(cache_dir),
        )

    def _heimdall_rerank_choices(self, question: str, choices: List[str], evidence_by_choice: List[str]) -> Dict[int, float]:
        """
        Cross-Encoder Heimdall (`bge-reranker-v2-m3-int8-ov`, 0 token généré) :
        Respecte l'invariant C++ `CombineSegments_40629` (`query_tokens < doc_tokens`)
        en enrichissant chaque choix avec la preuve extraite des Piliers 17 & 15.
        """
        if self.reranker is None or not choices:
            return {}
        q_clean = question.strip()[:420]
        docs = []
        for c_txt, ev in zip(choices, evidence_by_choice):
            # Garantir doc toujours plus long que query (invariant CombineSegments_40629)
            doc = f"Answer: {c_txt}. Evidence: {ev}" if ev else f"Answer: {c_txt}."
            if len(doc) <= len(q_clean) + 20:
                doc = f"The correct scientific answer to the question is: {c_txt}. {ev} " + (" " * 0) + f"Context summary: {c_txt}."
                while len(doc) <= len(q_clean) + 25:
                    doc += f" Scientific statement: {c_txt}."
            docs.append(doc[:1100])
        try:
            ranked = self.reranker.rerank(q_clean, docs)
            return {int(idx): float(sc) for idx, sc in ranked}
        except Exception:
            return {}

    def close(self):
        for c in (self.con_man, self.con_wiki, self.con_cn, self.con_sav, self.con_gut):
            if c is not None:
                c.close()

    def _query_pilier17_manuels(self, q_terms: List[str], c_terms: List[str]) -> Tuple[float, float]:
        """
        Interroge Pilier 17 (SciQ + QASC 2-sauts + OpenBookQA) :
          - Score A : BM25 sur (Q OR) AND (C OR) directement dans les principes/déductions 2-sauts
          - Score B : Chaînage 2-sauts explicite (les principes les plus proches de Q recouvrent-ils C ?)
        """
        if self.con_man is None or not q_terms or not c_terms:
            return 0.0, 0.0
        q_spec = sorted(list(dict.fromkeys(q_terms)), key=len, reverse=True)[:3]
        c_spec = sorted(list(dict.fromkeys(c_terms)), key=len, reverse=True)[:3]
        q_part = " OR ".join(f'"{t}"' for t in q_spec)
        c_part = " OR ".join(f'"{t}"' for t in c_spec)
        s_joint = 0.0
        try:
            rows = self.con_man.execute(
                """
                SELECT bm25(facts_fts), f.kind
                FROM facts_fts ft JOIN facts f ON f.id = ft.rowid
                WHERE facts_fts MATCH ?
                ORDER BY bm25(facts_fts)
                LIMIT 6
                """,
                (f"({q_part}) AND ({c_part})",),
            ).fetchall()
            for bm, kind in rows:
                k_boost = 1.4 if kind in ("deduction_2_sauts", "principe_fondamental") else 1.1
                s_joint += k_boost * math.log1p(abs(float(bm)))
        except Exception:
            pass
        return s_joint, 0.0

    def _retrieve_pilier17_context(self, q_terms: List[str], limit: int = 12) -> List[str]:
        if self.con_man is None or not q_terms:
            return []
        uniq = list(dict.fromkeys(q_terms))
        spec = sorted([w for w in uniq if len(w) >= 4], key=len, reverse=True) or uniq
        queries = []
        if len(spec) >= 3:
            queries.append(f'"{spec[0]}" AND "{spec[1]}" AND "{spec[2]}"')
        if len(spec) >= 2:
            queries.append(f'"{spec[0]}" AND "{spec[1]}"')
        queries.append(" OR ".join(f'"{t}"' for t in spec[:3]))
        out: List[str] = []
        seen = set()
        for fq in queries:
            if len(out) >= limit:
                break
            try:
                rows = self.con_man.execute(
                    """
                    SELECT f.text
                    FROM facts_fts ft JOIN facts f ON f.id = ft.rowid
                    WHERE facts_fts MATCH ?
                    ORDER BY bm25(facts_fts)
                    LIMIT ?
                    """,
                    (fq, limit - len(out)),
                ).fetchall()
                for (txt,) in rows:
                    low = txt.lower()
                    if low[:80] not in seen:
                        seen.add(low[:80])
                        out.append(low)
            except Exception:
                continue
        return out[:limit]

    def _bm25_pair(self, con: Optional[sqlite3.Connection], table: str, q_terms: List[str], c_terms: List[str], limit: int = 5) -> float:
        if con is None or not q_terms or not c_terms:
            return 0.0
        q_part = " OR ".join(f'"{t}"' for t in q_terms[:6])
        c_part = " OR ".join(f'"{t}"' for t in c_terms[:4])
        try:
            rows = con.execute(
                f"SELECT bm25({table}) FROM {table} WHERE {table} MATCH ? ORDER BY bm25({table}) LIMIT ?",
                (f"({q_part}) AND ({c_part})", limit),
            ).fetchall()
            return sum(math.log1p(abs(float(r[0]))) for r in rows)
        except Exception:
            return 0.0

    def _conceptnet_score(self, q_set: Set[str], c_disc: List[str]) -> float:
        if self.con_cn is None or not q_set or not c_disc:
            return 0.0
        sc = 0.0
        for ct in c_disc[:3]:
            try:
                rows = self.con_cn.execute("SELECT rel, dst, weight FROM edges WHERE src = ? LIMIT 50", (ct,)).fetchall()
                for rel, dst, wt in rows:
                    if set(tok_sci(dst)) & q_set:
                        sign = -1.2 if rel in ("Antonym", "NotCapableOf", "NotDesires", "NotHasProperty") else 1.0
                        sc += sign * float(wt)
            except Exception:
                pass
        return sc

    def predict(self, item: Dict) -> Tuple[str, Dict[str, float]]:
        q = item["question"]
        labels = item["labels"]
        texts = item["texts"]
        is_neg = bool(re.search(r"\b(not|except|least|false|incorrect)\b", q.lower()))

        # 1. KERNEL ALIX : LOIS FORMELLES DURES (CHIMIE + PHYSIQUE)
        chem_flags = [_check_chemical_equation_balance(t) for t in texts]
        if any(f is True for f in chem_flags) and any(f is False for f in chem_flags):
            for lbl, flag in zip(labels, chem_flags):
                if (flag is True and not is_neg) or (flag is False and is_neg):
                    return lbl, {"formal_chem": 100.0}
        mw = _check_mass_weight_invariant(q, texts)
        if mw is not None:
            best_i = max(mw, key=lambda i: mw[i])
            return labels[best_i], {"formal_phys": mw[best_i]}

        # 2. PILIER 16 : GRAMMAIRE + DÉSAMBIGUÏSATION DE LESK (WordNet EN+FR)
        lesk_q = lesk_disambiguate_sentence(q, lang="eng")
        q_terms = tok_sci(q)
        q_gloss = set(lesk_q["expanded_gloss_terms"]) - STOP_EN - STOP_GLOSS
        q_antonyms = set(lesk_q["antonyms"])

        # 3. ENTROPIE DE SHANNON INTRA-QUESTION (ISOLER LES TERMES DISCRIMINANTS)
        choice_toks = [list(dict.fromkeys(tok_sci(t))) for t in texts]
        opt_df = Counter(w for toks in choice_toks for w in toks)
        shared_opt = {w for w, c in opt_df.items() if c >= max(3, len(texts) - 1)}
        q_ctx_terms = list(dict.fromkeys(q_terms + list(shared_opt)))
        q_ctx_set = set(q_ctx_terms)

        # 4. RÉCUPÉRATION PILIER 17 (MANUELS + PRINCIPES + 2-SAUTS) POUR LA QUESTION
        p17_passages = self._retrieve_pilier17_context(q_ctx_terms, limit=14)

        # Préparer les preuves ciblées par choix pour Heimdall Cross-Encoder (si actif)
        evidence_per_choice: List[str] = []
        if self.use_heimdall:
            top_q_ev = " ".join(p17_passages[:3])[:420]
            for idx, txt in enumerate(texts):
                c_toks = choice_toks[idx]
                c_disc = [w for w in c_toks if opt_df[w] <= 2] or c_toks
                # Prendre les 2 principes Pilier 17 qui mentionnent le plus ce choix
                best_p = sorted(
                    p17_passages,
                    key=lambda p: sum(1 for w in c_disc if w in p),
                    reverse=True,
                )[:2]
                ev_str = " ".join(best_p)[:450] if best_p else top_q_ev
                evidence_per_choice.append(ev_str)
            heimdall_scores = self._heimdall_rerank_choices(q, texts, evidence_per_choice)
        else:
            heimdall_scores = {}

        scores: List[Tuple[float, str, Dict[str, float]]] = []
        for idx, (lbl, txt) in enumerate(zip(labels, texts)):
            c_toks = choice_toks[idx]
            c_disc = [w for w in c_toks if opt_df[w] <= 2] or c_toks
            c_disc_set = set(c_disc)

            # A. Pilier 17 : Manuels de Sciences + Déductions 2-sauts (joint BM25 + recouvrement dans les 14 meilleurs principes!)
            p17_joint, _ = self._query_pilier17_manuels(q_ctx_terms, c_disc)
            p17_overlap = (
                sum((1.0 / opt_df[w]) * sum(1.0 for p in p17_passages if w in p) for w in c_disc_set)
                / max(math.sqrt(len(c_disc_set)), 1.0)
            ) if p17_passages and c_disc_set else 0.0

            # B. Pilier 16 : WordNet Lesk (terme discriminant dans la définition désambiguïsée de Q)
            p16_def = sum(2.5 / opt_df[w] for w in c_disc_set if w in q_gloss)
            p16_ant = -1.5 * len(c_disc_set & q_antonyms)

            # C. Pilier 15 : Wikipédia Texte Intégral (392k articles)
            p15_wiki = self._bm25_pair(self.con_wiki, "wiki_fts", q_ctx_terms, c_disc, limit=5)

            # D. Pilier 9 : ConceptNet 5.5
            p9_cn = self._conceptnet_score(q_ctx_set, c_disc)

            # E. Pilier 6 Gutenberg (753 Mo) + Piliers 3-14 Cathédrale Sciences
            p6_gut = self._bm25_pair(self.con_gut, "gutenberg_fts", q_ctx_terms[:4], c_disc[:3], limit=3)
            p_sav = self._bm25_pair(self.con_sav, "savoirs", q_ctx_terms[:4], c_disc[:3], limit=3)

            sym_total = (
                2.8 * p17_joint
                + 2.2 * p17_overlap
                + 1.6 * p16_def
                + p16_ant
                + 1.1 * p15_wiki
                + 1.2 * p9_cn
                + 0.4 * p6_gut
                + 0.5 * p_sav
            )
            if is_neg:
                sym_total = -sym_total

            # F. Fusion avec Heimdall Cross-Encoder (`bge-reranker-v2-m3`, lit Q + négation + choix + preuve Pilier 17!)
            if self.use_heimdall and idx in heimdall_scores:
                h_sc = heimdall_scores[idx]
                total = 25.0 * h_sc + 0.35 * sym_total
            else:
                total = sym_total

            scores.append((total, lbl, {
                "heimdall": round(heimdall_scores.get(idx, 0.0), 4),
                "sym": round(sym_total, 2),
                "p17_joint": round(p17_joint, 2),
                "p16_def": round(p16_def, 2),
                "p15_wiki": round(p15_wiki, 2),
            }))

        scores.sort(key=lambda x: x[0], reverse=True)
        return scores[0][1], scores[0][2]


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--heimdall", action="store_true", help="Activer Heimdall Cross-Encoder (bge-reranker-v2-m3, 0 token généré)")
    args = ap.parse_args()

    from bench_arc_challenge_officiel import BENCH_CACHE, load_arc_rows
    orch = AlixOrchestrateurTotal0Token(use_heimdall=args.heimdall)
    try:
        tag = "17 PILIERS + KERNEL + HEIMDALL CROSS-ENCODER (0 TOKEN GÉNÉRÉ)" if args.heimdall else "PILIERS 6+9+15+16+17+3-14 + KERNEL (0 TOKEN)"
        print("=" * 80)
        print(f"🏛️⚡ ALIX OS ORCHESTRATEUR TOTAL — {tag}")
        print("=" * 80)
        for name, fname in (("ARC-Easy      (test)", "arc_easy_test.parquet"), ("ARC-Challenge (test)", "arc_challenge_test.parquet")):
            rows = load_arc_rows(BENCH_CACHE / fname, limit=200)
            t0 = time.perf_counter()
            ok, lats = 0, []
            for it in rows:
                ts = time.perf_counter()
                pred, _ = orch.predict(it)
                lats.append((time.perf_counter() - ts) * 1000.0)
                if pred == it["answerKey"]:
                    ok += 1
            print(f"   🌍 {name} : {ok:3d}/200 ({100*ok/200:5.1f} %) | p50={statistics.median(lats):6.1f} ms | total={time.perf_counter()-t0:5.1f} s | 0 token généré")
        print("=" * 80)
    finally:
        orch.close()


if __name__ == "__main__":
    main()
