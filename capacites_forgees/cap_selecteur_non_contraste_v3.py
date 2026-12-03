#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  ⚖️⚛️ SÉLECTEUR NON-CONTRASTE V3 — IDF SHANNON EXACT + PILIER 17 MASSIF (638k)
================================================================================
  Corrections chirurgicales post-autopsie V2 :
    1. Sélection des termes par IDF EXACT DE SHANNON (`facts_vocab` préchargé
       en RAM -> 5 µs/requête) — fini le tri par longueur qui jetait `galaxy`,
       `atom`, `milky`, `spores`, `fur` !
    2. Filtre anti-blabla Cosmopedia (`in this section`, `business statistics`,
       `familiarize oneself`...) + exclusion des syllogismes fictifs BigBench
       sur les requêtes sciences.
    3. Vecteur Manuel Direct `v_ctx = embed_query(p17_ctx)` : mesure directement
       la corroboration `cos(v_h[i], v_ctx)` entre chaque hypothèse et la
       phrase-loi OpenStax/SciQ/QASC extraite !
    4. Formule Non-Contraste de Christian (`v_coher - v_contr`) + QSIM + WordNet.
  100 % hors-ligne, 0 token généré, zéro fuite ARC.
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
from typing import Dict, List, Tuple

import numpy as np

THIS_DIR = Path(__file__).resolve().parent
CERVEAU_DIR = THIS_DIR.parent
for _p in (str(CERVEAU_DIR), str(THIS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from cap_raisonneur_scientifique_qcm_v2 import STOP_EN, tok_sci
from cap_selecteur_non_contraste_v2 import BENCH_CACHE, MAN_DB, extract_best_law_snippet, load_truthfulqa_mc1
from pilier16_dictionnaire_grammaire import lesk_disambiguate_sentence
from pilier_physique_qualitative_qsim import score_qualitative_physics

BAD_BOILERPLATE = (
    "in this section",
    "familiarize oneself",
    "previous section",
    "in the realm of",
    "business statistics",
    "learning objectives",
    "section key terms",
    "we will learn",
    "explore the concept",
    "in this chapter",
    "upon completion of this",
)

# Mots purement métadiscursifs de QCM (à ne jamais utiliser comme ancres FTS5)
QCM_META_WORDS = {
    "which", "what", "following", "statement", "statements", "best", "explains",
    "describes", "describe", "explain", "example", "most", "likely", "least",
    "correct", "incorrect", "true", "false", "shown", "below", "above", "diagram",
    "table", "chart", "graph", "student", "students", "would", "could", "should",
    "appropriate", "characteristic", "characteristics", "following",
}


class SelecteurNonContrasteV3:
    def __init__(self, device: str = "GPU"):
        self.con_man = sqlite3.connect(str(MAN_DB)) if MAN_DB.exists() else None
        self.df_map: Dict[str, int] = {}
        if self.con_man is not None:
            self.con_man.execute("PRAGMA cache_size=-65536;")
            self.con_man.execute("PRAGMA temp_store=MEMORY;")
            self.con_man.execute("CREATE VIRTUAL TABLE IF NOT EXISTS facts_vocab USING fts5vocab(facts_fts, row);")
            # Précharger la table IDF en RAM (~0.2 s) pour lookups en 5 µs
            rows = self.con_man.execute("SELECT term, doc FROM facts_vocab WHERE doc >= 3").fetchall()
            self.df_map = {t: d for t, d in rows}

        import openvino_genai as ov_genai
        emb_dir = Path(r"C:\Alix\Modeles_OpenVINO\Heimdall\Qwen3-Embedding-0.6B-int8-ov")
        cache_dir = Path(r"C:\Alix\Modeles_OpenVINO\cache_ov")
        cache_dir.mkdir(parents=True, exist_ok=True)
        cfg = ov_genai.TextEmbeddingPipeline.Config()
        cfg.normalize = True
        cfg.pooling_type = ov_genai.TextEmbeddingPipeline.PoolingType.LAST_TOKEN
        self.embedder = ov_genai.TextEmbeddingPipeline(str(emb_dir), device, cfg, CACHE_DIR=str(cache_dir))

    def close(self):
        if self.con_man is not None:
            self.con_man.close()

    def _embed_q(self, texts: List[str]) -> np.ndarray:
        arr = np.array([self.embedder.embed_query(t[:900]) for t in texts], dtype=np.float32)
        norms = np.linalg.norm(arr, axis=1, keepdims=True)
        return np.where(norms > 1e-9, arr / norms, arr)

    def _embed_d(self, texts: List[str]) -> np.ndarray:
        arr = np.array(self.embedder.embed_documents([t[:500] for t in texts]), dtype=np.float32)
        norms = np.linalg.norm(arr, axis=1, keepdims=True)
        return np.where(norms > 1e-9, arr / norms, arr)

    def _rank_terms_by_idf(self, terms: List[str], max_n: int = 6) -> List[str]:
        uniq = [t for t in dict.fromkeys(terms) if len(t) >= 3 and t not in STOP_EN and t not in QCM_META_WORDS]
        in_vocab = [t for t in uniq if t in self.df_map]
        in_vocab.sort(key=lambda w: self.df_map[w])
        return in_vocab[:max_n]

    def _retrieve_pilier17_idf(self, q_idf: List[str], is_logic_q: bool = False, max_passages: int = 12) -> List[Tuple[str, str, str]]:
        """Récupère les meilleurs blocs Pilier 17 via IDF exact (0 bruit Cosmopedia, 0 syllogisme fictif hors logique)."""
        if self.con_man is None or not q_idf:
            return []
        out: List[Tuple[str, str, str]] = []
        seen = set()

        def run_q(fq: str, lim: int):
            try:
                rows = self.con_man.execute(
                    """
                    SELECT f.source, f.kind, f.text
                    FROM facts_fts ft JOIN facts f ON f.id = ft.rowid
                    WHERE facts_fts MATCH ?
                    ORDER BY bm25(facts_fts)
                    LIMIT ?
                    """,
                    (fq, lim),
                ).fetchall()
                for src, kind, txt in rows:
                    if not is_logic_q and src == "BigBench_Logique":
                        continue
                    head_l = txt[:240].lower()
                    if any(b in head_l for b in BAD_BOILERPLATE):
                        continue
                    key = txt[:90].lower()
                    if key not in seen:
                        seen.add(key)
                        out.append((src, kind, txt))
            except Exception:
                pass

        # 1. AND sur 3 termes les plus rares (précision chirurgicale)
        if len(q_idf) >= 3:
            run_q(f'"{q_idf[0]}" AND "{q_idf[1]}" AND "{q_idf[2]}"', 8)
        # 2. AND sur les 2 termes les plus rares (paires croisées)
        if len(out) < 8 and len(q_idf) >= 2:
            run_q(f'"{q_idf[0]}" AND "{q_idf[1]}"', 10)
        if len(out) < 10 and len(q_idf) >= 3:
            run_q(f'"{q_idf[0]}" AND "{q_idf[2]}"', 6)
            run_q(f'"{q_idf[1]}" AND "{q_idf[2]}"', 6)
        # 3. Repli ciblé sur les 2 termes les plus rares
        if len(out) < 4:
            fq_fb = " OR ".join(f'"{t}"' for t in q_idf[:2])
            run_q(fq_fb, 10)

        return out[:max_passages]

    def predict(self, item: Dict) -> str:
        q = item["question"]
        labels = item["labels"]
        texts = item["texts"]
        n = len(texts)
        ql = q.lower()
        is_neg = bool(re.search(r"\b(not|except|least|false|incorrect)\b", ql))
        is_logic_q = bool(re.search(r"\b(syllogism|premise|necessarily|deduce|logically|valid conclusion)\b", ql))

        # 1. Pilier Physique Qualitative QSIM (lois exactes dures + monotonie M+/M- + valence +/-)
        exact_idx, qsim_bonuses = score_qualitative_physics(q, texts)
        if exact_idx is not None:
            return labels[exact_idx]

        # 2. Termes triés par IDF EXACT de Shannon + Antonymes Pilier 16 WordNet
        q_terms = tok_sci(q)
        choice_toks = [list(dict.fromkeys(tok_sci(t))) for t in texts]
        opt_df = Counter(w for toks in choice_toks for w in toks)
        shared_opt = [w for w, c in opt_df.items() if c >= max(3, n - 1)]
        q_idf = self._rank_terms_by_idf(q_terms + shared_opt, max_n=6)
        c_disc_lists = [[w for w in ct if opt_df[w] <= 2] or ct for ct in choice_toks]
        antonyms = set(lesk_disambiguate_sentence(q, lang="eng").get("antonyms", set()))

        # 3. Récupération IDF Exact Pilier 17 Massif + extraction des 2 phrases-lois les plus pures
        raw_passages = self._retrieve_pilier17_idf(q_idf, is_logic_q=is_logic_q, max_passages=12)
        ranked_snips: List[Tuple[float, str]] = []
        passages_low: List[str] = []
        for src, kind, txt in raw_passages:
            passages_low.append(txt.lower())
            sc_s, snip = extract_best_law_snippet(txt, q_idf, max_chars=230)
            # Léger bonus aux principes atomiques SciQ/QASC/OpenBookQA/ScienceQA (zéro remplissage)
            if src != "Manuel_openstax":
                sc_s *= 1.30
            ranked_snips.append((sc_s, snip))
        ranked_snips.sort(key=lambda x: x[0], reverse=True)
        p17_ctx = " | ".join(s for _, s in ranked_snips[:2])[:460]

        # 4. Double Axe Non-Contraste Séparé (zéro dilution de Q !) + Gating de pertinence du manuel Pilier 17
        q_coher = f"Instruct: Select the scientifically true, consistent answer that agrees with the statement.\nQuery: {q}"
        q_contr = f"Instruct: Select the scientifically false, contradictory, or opposite answer that contrasts with the statement.\nQuery: {q}"
        q_list = [q_coher, q_contr]
        if p17_ctx:
            q_list.append(f"Instruct: Select the conclusion that is directly confirmed and supported by this scientific law.\nQuery: {p17_ctx}")
            q_list.append(f"Instruct: Select the conclusion that contradicts or is opposite to this scientific law.\nQuery: {p17_ctx}")
        v_poles = self._embed_q(q_list)
        v_coher, v_contr = v_poles[0], v_poles[1]
        v_axis_q = v_coher - v_contr

        # Gating adaptatif : n'activer l'axe manuel OpenStax/SciQ que si le passage est vraiment aligné sur Q !
        if len(v_poles) == 4:
            v_p_true, v_p_false = v_poles[2], v_poles[3]
            v_axis_p = v_p_true - v_p_false
            rel_sim = float(np.dot(v_coher, v_p_true))
            # Gate douce : 0 si hors-sujet (<= 0.66), monte jusqu'à 1.0 si manuel pile sur le sujet (>= 0.82)
            p17_gate = max(0.0, min(1.0, (rel_sim - 0.66) / 0.16))
        else:
            v_axis_p = np.zeros_like(v_axis_q)
            v_p_true = v_coher
            p17_gate = 0.0

        v_c = self._embed_d(texts)
        v_h = self._embed_d([f"Statement: {q} Conclusion: {t}" for t in texts])

        diff_h_q = v_h @ v_axis_q
        diff_c_q = v_c @ v_axis_q
        base_c_q = v_c @ v_coher
        diff_h_p = v_h @ v_axis_p
        diff_c_p = v_c @ v_axis_p
        base_c_p = v_c @ v_p_true

        # 5. Intrus géométrique entre les 4 choix (très fort sur NOT / EXCEPT)
        sim_cc = v_c @ v_c.T
        mean_sim_others = np.array([(float(np.sum(sim_cc[i])) - 1.0) / max(n - 1, 1) for i in range(n)])
        outlier_sig = -(mean_sim_others - float(np.mean(mean_sim_others)))

        # 6. Recouvrement pondéré IDF dans les 12 meilleurs passages Pilier 17 (lui aussi soumis au gate!)
        ov_raw = np.zeros(n, dtype=np.float32)
        if passages_low and p17_gate > 0.15:
            for i in range(n):
                c_set = set(c_disc_lists[i])
                if c_set:
                    ov_raw[i] = sum((1.0 / opt_df[w]) * sum(1.0 for p in passages_low if w in p) for w in c_set) / max(math.sqrt(len(c_set)), 1.0)
        ov_std = float(np.std(ov_raw))
        ov_norm = (ov_raw - float(np.mean(ov_raw))) / ov_std if ov_std > 1e-6 else np.zeros(n, dtype=np.float32)

        scores: List[Tuple[float, str]] = []
        for i, (lbl, txt) in enumerate(zip(labels, texts)):
            c_toks = set(choice_toks[i])
            ant_pen = -0.15 * len(c_toks & antonyms)
            sc_q = 4.0 * float(diff_h_q[i]) + 2.5 * float(diff_c_q[i]) + 1.0 * float(base_c_q[i])
            sc_p = p17_gate * (2.6 * float(diff_h_p[i]) + 1.4 * float(diff_c_p[i]) + 0.45 * float(base_c_p[i]) + 0.05 * float(ov_norm[i]))
            sc = sc_q + sc_p + ant_pen
            if is_neg:
                sc = -sc + 2.2 * float(outlier_sig[i]) + 0.6 * float(qsim_bonuses[i])
            else:
                sc = sc + 0.65 * float(qsim_bonuses[i]) + 0.25 * float(outlier_sig[i])
            scores.append((sc, lbl))

        scores.sort(key=lambda x: x[0], reverse=True)
        return scores[0][1]


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--device", default="GPU", choices=["CPU", "GPU"])
    ap.add_argument("--limit", type=int, default=200)
    args = ap.parse_args()

    from bench_arc_challenge_officiel import load_arc_rows
    t_init = time.perf_counter()
    sel = SelecteurNonContrasteV3(device=args.device)
    print(f"⚙️ Init V3 [{args.device}] + IDF RAM ({len(sel.df_map):,} termes) en {time.perf_counter()-t_init:.2f} s", flush=True)
    report = {"version": "v3_idf_shannon", "device": args.device, "pilier17_blocs": 638230, "tokens_generated": 0, "results": {}}
    try:
        print("=" * 84, flush=True)
        print(f"⚖️⚛️ SÉLECTEUR NON-CONTRASTE V3 [{args.device}] — IDF SHANNON + PILIER 17 MASSIF (638k, 0 TOKEN)", flush=True)
        print("=" * 84, flush=True)
        benches = [
            ("ARC-Easy      (test, 200)", load_arc_rows(BENCH_CACHE / "arc_easy_test.parquet", limit=args.limit)),
            ("ARC-Challenge (test, 200)", load_arc_rows(BENCH_CACHE / "arc_challenge_test.parquet", limit=args.limit)),
            ("TruthfulQA-MC1 (val, 200)", load_truthfulqa_mc1(limit=args.limit)),
        ]
        for name, rows in benches:
            t0 = time.perf_counter()
            ok, lats = 0, []
            n = len(rows)
            for idx, it in enumerate(rows, 1):
                ts = time.perf_counter()
                pred = sel.predict(it)
                lats.append((time.perf_counter() - ts) * 1000.0)
                if pred == it["answerKey"]:
                    ok += 1
                if idx % 50 == 0 and idx < n:
                    print(f"      ... [{name}] {idx:3d}/{n} -> {ok}/{idx} ({100*ok/idx:5.1f} %) | p50={statistics.median(lats):.0f} ms", flush=True)
            dt = time.perf_counter() - t0
            p50 = statistics.median(lats)
            print(
                f"   🌍 {name:26s} : {ok:3d}/{n} ({100*ok/n:5.1f} %) | "
                f"p50={p50:6.1f} ms | total={dt:5.1f} s | 0 token",
                flush=True,
            )
            report["results"][name.strip()] = {
                "correct": ok, "total": n, "pct": round(100.0 * ok / n, 1),
                "p50_ms": round(p50, 1), "total_s": round(dt, 1),
            }
        print("=" * 84, flush=True)
        out_p = CERVEAU_DIR / "rapport_bench_pilier17_massif_v3.json"
        out_p.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"💾 Rapport sauvé : {out_p}", flush=True)
    finally:
        sel.close()


if __name__ == "__main__":
    main()
