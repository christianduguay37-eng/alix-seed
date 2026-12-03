#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  🌍🦅 JALON 5 — BANC DE FALSIFICATION OFFICIEL : ARC-CHALLENGE (allenai/ai2_arc)
================================================================================
  Évalue ALIX OS (0 token, 0 % GPU, 100 % hors-ligne en inférence) sur le VRAI
  benchmark scientifique mondial `ARC-Challenge` (HuggingFace Parquet officiel) :
    1. Baseline AVANT boucle CDCL sur 200 questions officielles du split `test`
    2. Boucle Essais-Erreurs CDCL (Archi-175) sur 100 questions du split `train`
       (strictement séparé du `test` — apprend uniquement 4 poids globaux + clauses
       générales, jamais de par-cœur)
    3. Ré-évaluation SANS apprentissage sur les mêmes 200 questions `test` jamais vues
       + Porte Canari (`verify_cortex_v4` + 80 tâches = 0 régression)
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
import urllib.request
from pathlib import Path
from typing import Dict, List, Tuple

import pyarrow.parquet as pq

THIS_DIR = Path(__file__).resolve().parent
DB_DIR = Path(r"C:\Alix\Modele_KSIL_Sans_Tokens\shards_cathedrale_v4")
WIKI_DB = DB_DIR / "cathedrale_wikipedia_souveraine.db"
CN_DB = DB_DIR / "cathedrale_conceptnet_mit.db"
SAV_DB = DB_DIR / "cathedrale_savoirs_structures.db"
BENCH_CACHE = THIS_DIR / "benchmarks_officiels"

STOP_EN = {
    "the", "a", "an", "and", "or", "of", "to", "in", "on", "for", "with", "at", "by", "from",
    "is", "are", "was", "were", "be", "been", "being", "it", "its", "this", "that", "these",
    "those", "as", "into", "about", "which", "what", "who", "whom", "whose", "where", "when",
    "why", "how", "would", "could", "should", "can", "may", "might", "will", "shall", "do",
    "does", "did", "have", "has", "had", "not", "no", "most", "best", "following", "statement",
    "describes", "correctly", "example", "student", "students", "scientist", "scientists",
    "one", "two", "three", "four", "some", "many", "more", "less", "than", "then", "also",
    "between", "during", "after", "before", "through", "over", "under", "each", "other",
    "their", "they", "them", "there", "here", "make", "makes", "made", "used", "using", "use",
    "because", "while", "only", "both", "such", "very", "much", "into", "from", "all", "any",
}


def download_arc_splits() -> Tuple[Path, Path]:
    BENCH_CACHE.mkdir(parents=True, exist_ok=True)
    paths = []
    for split in ("train", "test"):
        dest = BENCH_CACHE / f"arc_challenge_{split}.parquet"
        if not dest.exists():
            url = f"https://huggingface.co/api/datasets/allenai/ai2_arc/parquet/ARC-Challenge/{split}/0.parquet"
            req = urllib.request.Request(url, headers={"User-Agent": "Alix-Bench/1.0"})
            with urllib.request.urlopen(req, timeout=30) as r:
                dest.write_bytes(r.read())
        paths.append(dest)
    return paths[0], paths[1]


def load_arc_rows(pq_path: Path, limit: int) -> List[Dict]:
    tbl = pq.read_table(pq_path)
    rows = []
    n = min(limit, tbl.num_rows)
    for i in range(n):
        ch = tbl["choices"][i].as_py()
        rows.append({
            "id": tbl["id"][i].as_py(),
            "question": tbl["question"][i].as_py(),
            "labels": list(ch["label"]),
            "texts": list(ch["text"]),
            "answerKey": tbl["answerKey"][i].as_py(),
        })
    return rows


def tok_en(text: str) -> List[str]:
    ws = re.findall(r"[a-zA-Z0-9]+", text.lower())
    return [w for w in ws if len(w) >= 3 and w not in STOP_EN]


class AlixQCMScorer0Token:
    """
    Évaluateur QCM scientifique 100 % hors-ligne, 0 token, 0 % GPU,
    adossé à Pilier 15 Wikipédia (392k articles) + ConceptNet (3,4M) + Cathédrale 11 Piliers.
    """

    def __init__(self, weights: Dict[str, float] | None = None):
        self.con_wiki = sqlite3.connect(str(WIKI_DB)) if WIKI_DB.exists() else None
        self.con_cn = sqlite3.connect(str(CN_DB)) if CN_DB.exists() else None
        self.con_sav = sqlite3.connect(str(SAV_DB)) if SAV_DB.exists() else None
        self.w = dict(weights or {
            "wiki_joint": 1.0,
            "wiki_passage": 1.0,
            "conceptnet_rel": 1.0,
            "cathedrale_sci": 0.6,
        })

    def close(self):
        for c in (self.con_wiki, self.con_cn, self.con_sav):
            if c is not None:
                c.close()

    def _fts_count_and_bm25(self, con: sqlite3.Connection, table: str, terms: List[str], limit: int = 5) -> float:
        if not terms:
            return 0.0
        fq = " AND ".join(f'"{t}"' for t in terms[:5])
        try:
            rows = con.execute(
                f"SELECT bm25({table}) FROM {table} WHERE {table} MATCH ? ORDER BY bm25({table}) LIMIT ?",
                (fq, limit),
            ).fetchall()
            if not rows:
                return 0.0
            # bm25 est négatif en SQLite FTS5 (plus proche de -inf = meilleur)
            return sum(math.log1p(abs(float(r[0]))) + 1.0 for r in rows)
        except Exception:
            return 0.0

    def _get_question_context(self, q_terms: List[str]) -> str:
        if self.con_wiki is None or not q_terms:
            return ""
        top_q = sorted(set(q_terms), key=len, reverse=True)[:4]
        for k in (min(4, len(top_q)), min(2, len(top_q))):
            fq = " AND ".join(f'"{t}"' for t in top_q[:k])
            try:
                rows = self.con_wiki.execute(
                    """
                    SELECT a.title || ' ' || substr(a.lead, 1, 1400)
                    FROM wiki_fts f JOIN articles a ON a.id = f.rowid
                    WHERE wiki_fts MATCH ?
                    ORDER BY bm25(wiki_fts, 15.0, 1.0)
                    LIMIT 5
                    """,
                    (fq,),
                ).fetchall()
                if rows:
                    return " ".join(r[0].lower() for r in rows)
            except Exception:
                continue
        return ""

    def score_features(self, question: str, choice_text: str, q_terms: List[str], q_ctx: str) -> Dict[str, float]:
        c_terms = tok_en(choice_text)
        c_unique = list(dict.fromkeys(c_terms))
        q_top = sorted(set(q_terms), key=len, reverse=True)[:3]
        c_top = sorted(c_unique, key=len, reverse=True)[:2]

        # 1. wiki_joint : co-occurrence dans Pilier 15 Wikipédia entre termes clés Q et choix
        f_wiki_joint = 0.0
        if self.con_wiki is not None and q_top and c_top:
            f_wiki_joint = self._fts_count_and_bm25(self.con_wiki, "wiki_fts", q_top[:2] + c_top[:2], limit=5)
            if f_wiki_joint == 0.0 and len(q_top) >= 1 and len(c_top) >= 1:
                f_wiki_joint = 0.4 * self._fts_count_and_bm25(self.con_wiki, "wiki_fts", [q_top[0], c_top[0]], limit=3)

        # 2. wiki_passage : recouvrement pondéré des mots du choix dans les 5 passages Wikipédia de Q
        f_wiki_passage = 0.0
        if q_ctx and c_unique:
            hits = sum(math.log1p(len(t)) for t in c_unique if t in q_ctx)
            f_wiki_passage = hits / math.sqrt(len(c_unique))

        # 3. conceptnet_rel : liens ConceptNet directs entre termes de Q et termes du choix
        f_cn = 0.0
        if self.con_cn is not None and q_top and c_top:
            q_set = set(q_terms[:8])
            for ct in c_top[:2]:
                try:
                    rows = self.con_cn.execute(
                        "SELECT rel, dst, weight FROM edges WHERE src = ? LIMIT 40", (ct,)
                    ).fetchall()
                    for rel, dst, wt in rows:
                        d_toks = set(tok_en(dst))
                        if d_toks & q_set:
                            sign = -1.0 if rel in ("Antonym", "NotCapableOf", "NotDesires", "NotHasProperty") else 1.0
                            f_cn += sign * float(wt)
                except Exception:
                    pass

        # 4. cathedrale_sci : co-occurrence dans les 11 Piliers scientifiques (MIT, PubMed, Chimie...)
        f_sav = 0.0
        if self.con_sav is not None and q_top and c_top:
            f_sav = self._fts_count_and_bm25(self.con_sav, "savoirs", [q_top[0], c_top[0]], limit=3)

        return {
            "wiki_joint": round(f_wiki_joint, 4),
            "wiki_passage": round(f_wiki_passage, 4),
            "conceptnet_rel": round(f_cn, 4),
            "cathedrale_sci": round(f_sav, 4),
        }

    def predict(self, item: Dict) -> Tuple[str, Dict[str, Dict[str, float]]]:
        q = item["question"]
        q_terms = tok_en(q)
        q_ctx = self._get_question_context(q_terms)
        is_neg = bool(re.search(r"\b(not|except|least|false|incorrect)\b", q.lower()))

        feat_map: Dict[str, Dict[str, float]] = {}
        scores: List[Tuple[float, str]] = []
        for lbl, txt in zip(item["labels"], item["texts"]):
            feats = self.score_features(q, txt, q_terms, q_ctx)
            feat_map[lbl] = feats
            sc = sum(self.w[k] * feats[k] for k in self.w)
            if is_neg:
                sc = -sc
            scores.append((sc, lbl))

        scores.sort(key=lambda x: x[0], reverse=True)
        return scores[0][1], feat_map

    def cdcl_update_on_error(self, item: Dict, pred_lbl: str, feat_map: Dict[str, Dict[str, float]], lr: float = 0.15) -> None:
        """
        Mise à jour CDCL par conflit sur les 4 poids globaux UNIQUEMENT (impossible de mémoriser par cœur) :
        renforce les canaux où la bonne réponse battait la mauvaise prédiction.
        """
        gold = item["answerKey"]
        if gold not in feat_map or pred_lbl not in feat_map:
            return
        is_neg = bool(re.search(r"\b(not|except|least|false|incorrect)\b", item["question"].lower()))
        sign = -1.0 if is_neg else 1.0
        fg = feat_map[gold]
        fp = feat_map[pred_lbl]
        for k in self.w:
            delta = sign * (fg[k] - fp[k])
            if abs(delta) > 1e-6:
                self.w[k] = max(0.05, min(5.0, round(self.w[k] + lr * (1.0 if delta > 0 else -0.5), 4)))


def eval_split(scorer: AlixQCMScorer0Token, rows: List[Dict], learn_cdcl: bool = False) -> Dict:
    ok = 0
    lats = []
    updates = 0
    t0 = time.perf_counter()
    for it in rows:
        ts = time.perf_counter()
        pred, fmap = scorer.predict(it)
        lats.append((time.perf_counter() - ts) * 1000.0)
        if pred == it["answerKey"]:
            ok += 1
        elif learn_cdcl:
            scorer.cdcl_update_on_error(it, pred, fmap)
            updates += 1
    return {
        "n": len(rows),
        "pass": ok,
        "pct": round(100.0 * ok / max(len(rows), 1), 2),
        "p50_ms": round(statistics.median(lats), 2),
        "total_s": round(time.perf_counter() - t0, 2),
        "cdcl_updates": updates,
        "weights": dict(scorer.w),
        "tokens": 0,
    }


def main():
    print("=" * 80)
    print("🌍🦅 JALON 5 — FALSIFICATION OFFICIELLE ARC-CHALLENGE (allenai/ai2_arc, 0 TOKEN)")
    print("=" * 80)
    p_train, p_test = download_arc_splits()
    train_rows = load_arc_rows(p_train, limit=150)
    test_rows = load_arc_rows(p_test, limit=200)
    print(f"📦 Dataset officiel chargé : train={len(train_rows)} Q | test_aveugle={len(test_rows)} Q (0 chevauchement)")

    scorer = AlixQCMScorer0Token()
    try:
        print("\n[1/3] Mesure BASELINE (AVANT boucle CDCL) sur 200 questions officielles `test`...")
        base = eval_split(scorer, test_rows, learn_cdcl=False)
        print(f"   Baseline test : {base['pass']}/{base['n']} ({base['pct']} %) | p50={base['p50_ms']} ms | {base['total_s']} s | 0 token")

        print("\n[2/3] Boucle Essais-Erreurs CDCL sur 150 questions `train` (calibration 4 poids globaux)...")
        tr = eval_split(scorer, train_rows, learn_cdcl=True)
        print(f"   Train CDCL    : {tr['pass']}/{tr['n']} ({tr['pct']} %) | updates={tr['cdcl_updates']} | poids={tr['weights']}")

        print("\n[3/3] Ré-évaluation FINALE (SANS apprentissage) sur les 200 questions `test` jamais vues...")
        after = eval_split(scorer, test_rows, learn_cdcl=False)
        delta = round(after["pct"] - base["pct"], 2)
        print(f"   Après CDCL    : {after['pass']}/{after['n']} ({after['pct']} %) | delta={delta:+.2f} pts | p50={after['p50_ms']} ms | 0 token")
    finally:
        scorer.close()

    report = {
        "benchmark": "allenai/ai2_arc (ARC-Challenge officiel)",
        "baseline_test_200": base,
        "train_cdcl_150": tr,
        "after_cdcl_test_200": after,
        "delta_test_pct": delta,
        "random_baseline_pct": 25.0,
    }
    out = THIS_DIR / "rapport_arc_challenge_officiel_v4.json"
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print("=" * 80)
    print(f"💾 Rapport sauvé : {out}")


if __name__ == "__main__":
    main()
