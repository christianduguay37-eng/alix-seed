#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  ⚖️⚛️ SÉLECTEUR NON-CONTRASTE V2 — PILIER 17 MASSIF (638 230 BLOCS) ULTRA-RAPIDE
================================================================================
  Exploite pleinement les 638 230 blocs de manuels Physique/Sciences/Logique
  (OpenStax, Open-Phi, ScienceQA, BigBench Syllogismes, SciQ, QASC, OpenBookQA)
  + Pilier 16 WordNet + QSIM Physique Qualitative + Qwen3-Embedding-0.6B (0 token) :
    1. Cascade FTS5 sélective (< 6 ms sur 638 230 blocs).
    2. Extraction chirurgicale de la PHRASE-LOI exacte dans chaque bloc OpenStax
       (zéro blabla d'intro, pur jus physique/scientifique).
    3. Formule Non-Contraste de Christian (v_coher - v_contr) en batchs courts
       séparés (~250-350 ms/question sur CPU pur, 0 token généré).
    4. Corroboration par choix : BM25(Q AND C_i) + recouvrement dans les 12
       passages Pilier 17 + QSIM + Antonymes WordNet + Intrus géométrique.
  100 % hors-ligne, 0 token généré, 0 % GPU, zéro fuite ARC.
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
from collections import Counter
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pyarrow.parquet as pq

THIS_DIR = Path(__file__).resolve().parent
CERVEAU_DIR = THIS_DIR.parent
for _p in (str(CERVEAU_DIR), str(THIS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from cap_raisonneur_scientifique_qcm_v2 import STOP_EN, tok_sci
from pilier16_dictionnaire_grammaire import lesk_disambiguate_sentence
from pilier_physique_qualitative_qsim import score_qualitative_physics

DB_DIR = Path(r"C:\Alix\Modele_KSIL_Sans_Tokens\shards_cathedrale_v4")
MAN_DB = DB_DIR / "cathedrale_manuels_logique.db"
BENCH_CACHE = CERVEAU_DIR / "benchmarks_officiels"

GENERIC_SCI = {
    "which", "what", "following", "statement", "statements", "best", "explains",
    "describes", "example", "student", "students", "scientist", "scientists",
    "experiment", "investigation", "results", "data", "table", "graph", "chart",
    "diagram", "picture", "shown", "below", "above", "most", "likely", "least",
    "change", "changes", "different", "same", "type", "types", "kind", "kinds",
    "object", "objects", "material", "materials", "substance", "substances",
    "process", "system", "group", "part", "parts", "form", "forms", "state",
    "using", "used", "make", "makes", "made", "cause", "causes", "caused",
    "effect", "effects", "help", "helps", "need", "needs", "found", "called",
    "true", "false", "correct", "incorrect", "would", "could", "should",
    "increase", "decreases", "decrease", "increases", "greater", "less", "more",
    "number", "amount", "time", "year", "years", "day", "days", "place", "way",
    "one", "two", "three", "four", "first", "second", "third", "new", "other",
}

PHYS_SHORT = {
    "sun", "gas", "dna", "rna", "ion", "ice", "air", "ray", "atp", "ear", "eye",
    "sea", "oil", "ore", "dew", "fog", "law", "ohm", "red", "hot", "dry", "wet",
}


def pick_specific_terms(terms: List[str], max_n: int = 8) -> List[str]:
    clean = [t for t in dict.fromkeys(terms) if len(t) >= 3 and t not in STOP_EN]
    non_gen = [t for t in clean if t not in GENERIC_SCI]
    base = non_gen if len(non_gen) >= 2 else clean
    ranked = sorted(base, key=lambda w: (w in PHYS_SHORT, len(w)), reverse=True)
    return ranked[:max_n]


def extract_best_law_snippet(paragraph: str, focus_terms: List[str], max_chars: int = 230) -> Tuple[float, str]:
    """Extrait la phrase-loi exacte contenant le plus de termes scientifiques de la question."""
    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", paragraph) if len(s.strip()) >= 25]
    if not sents:
        return 0.0, paragraph[:max_chars]
    fset = set(focus_terms)
    best_sc, best_s = -1.0, sents[0]
    for idx, s in enumerate(sents):
        low = s.lower()
        hits = sum(1.0 for w in fset if w in low)
        # Bonus si la phrase définit une loi / causalité
        if any(kw in low for kw in (" is ", " are ", " causes ", " produces ", " results in ", " because ", " therefore ", " equals ", " law ")):
            hits += 0.35
        # Pénalité sur les phrases d'intro de manuel ("In this section", "Figure 3")
        if any(bl in low for bl in ("in this section", "previous section", "we will learn", "figure ", "chapter ", "exercise")):
            hits -= 0.8
        sc = hits / math.sqrt(max(len(s), 40))
        if sc > best_sc:
            best_sc = sc
            # Si phrase courte, joindre la suivante
            if len(s) < 120 and idx + 1 < len(sents):
                best_s = f"{s} {sents[idx + 1]}"
            else:
                best_s = s
    return best_sc, best_s[:max_chars]


class SelecteurNonContrasteV2:
    def __init__(self, device: str = "CPU"):
        self.con_man = sqlite3.connect(str(MAN_DB)) if MAN_DB.exists() else None
        if self.con_man is not None:
            self.con_man.execute("PRAGMA cache_size=-65536;")
            self.con_man.execute("PRAGMA temp_store=MEMORY;")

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
        arr = np.array([self.embedder.embed_query(t[:850]) for t in texts], dtype=np.float32)
        norms = np.linalg.norm(arr, axis=1, keepdims=True)
        return np.where(norms > 1e-9, arr / norms, arr)

    def _embed_d(self, texts: List[str]) -> np.ndarray:
        arr = np.array(self.embedder.embed_documents([t[:450] for t in texts]), dtype=np.float32)
        norms = np.linalg.norm(arr, axis=1, keepdims=True)
        return np.where(norms > 1e-9, arr / norms, arr)

    def _fast_fts_manuels(self, q_spec: List[str], max_passages: int = 12) -> List[Tuple[str, str]]:
        """Cascade FTS5 ultra-rapide (< 6 ms sur 638 230 blocs) : AND sélectif -> fallback léger."""
        if self.con_man is None or not q_spec:
            return []
        passages: List[Tuple[str, str]] = []
        seen = set()

        def run_q(fq: str, lim: int):
            try:
                rows = self.con_man.execute(
                    """
                    SELECT f.kind, f.text
                    FROM facts_fts ft JOIN facts f ON f.id = ft.rowid
                    WHERE facts_fts MATCH ?
                    ORDER BY bm25(facts_fts)
                    LIMIT ?
                    """,
                    (fq, lim),
                ).fetchall()
                for kind, txt in rows:
                    key = txt[:90].lower()
                    if key not in seen:
                        seen.add(key)
                        passages.append((kind, txt))
            except Exception:
                pass

        if len(q_spec) >= 3:
            run_q(f'"{q_spec[0]}" AND "{q_spec[1]}" AND "{q_spec[2]}"', 6)
        if len(passages) < 8 and len(q_spec) >= 2:
            run_q(f'"{q_spec[0]}" AND "{q_spec[1]}"', 6)
        if len(passages) < 10 and len(q_spec) >= 3:
            run_q(f'"{q_spec[0]}" AND "{q_spec[2]}"', 4)
            run_q(f'"{q_spec[1]}" AND "{q_spec[2]}"', 3)
        if len(passages) < 4:
            fq_fb = " OR ".join(f'"{t}"' for t in q_spec[:3])
            run_q(fq_fb, 6)

        return passages[:max_passages]

    def _fast_bm25_pair_score(self, q_spec: List[str], c_disc: List[str]) -> float:
        if self.con_man is None or not q_spec or not c_disc:
            return 0.0
        c_spec = pick_specific_terms(c_disc, max_n=2)
        if not c_spec:
            return 0.0
        q_part = " OR ".join(f'"{t}"' for t in q_spec[:3])
        c_part = " OR ".join(f'"{t}"' for t in c_spec[:2])
        try:
            rows = self.con_man.execute(
                """
                SELECT bm25(facts_fts), f.kind
                FROM facts_fts ft JOIN facts f ON f.id = ft.rowid
                WHERE facts_fts MATCH ?
                ORDER BY bm25(facts_fts)
                LIMIT 4
                """,
                (f"({q_part}) AND ({c_part})",),
            ).fetchall()
            sc = 0.0
            for bm, kind in rows:
                boost = 1.35 if kind in ("deduction_2_sauts", "principe_fondamental", "cours_explication") else 1.0
                sc += boost * math.log1p(abs(float(bm)))
            return sc
        except Exception:
            return 0.0

    def predict(self, item: Dict) -> str:
        q = item["question"]
        labels = item["labels"]
        texts = item["texts"]
        n = len(texts)
        is_neg = bool(re.search(r"\b(not|except|least|false|incorrect)\b", q.lower()))

        # 1. Pilier Physique Qualitative QSIM (lois exactes dures + monotonie M+/M- + valence +/-)
        exact_idx, qsim_bonuses = score_qualitative_physics(q, texts)
        if exact_idx is not None:
            return labels[exact_idx]

        # 2. Termes discriminants + Pilier 16 Antonymes WordNet
        q_terms = tok_sci(q)
        choice_toks = [list(dict.fromkeys(tok_sci(t))) for t in texts]
        opt_df = Counter(w for toks in choice_toks for w in toks)
        shared_opt = [w for w, c in opt_df.items() if c >= max(3, n - 1)]
        q_spec = pick_specific_terms(q_terms + shared_opt, max_n=6)
        c_disc_lists = [[w for w in ct if opt_df[w] <= 2] or ct for ct in choice_toks]
        antonyms = set(lesk_disambiguate_sentence(q, lang="eng").get("antonyms", set()))

        # 3. Récupération rapide Pilier 17 Massif (638 230 blocs, ~5 ms) + extraction chirurgicale des phrases-lois
        raw_passages = self._fast_fts_manuels(q_spec, max_passages=12)
        ranked_snips: List[Tuple[float, str]] = []
        passages_low: List[str] = []
        for kind, txt in raw_passages:
            passages_low.append(txt.lower())
            sc_s, snip = extract_best_law_snippet(txt, q_spec, max_chars=220)
            if kind in ("deduction_2_sauts", "principe_fondamental", "explication_manuel", "cours_explication"):
                sc_s *= 1.25
            ranked_snips.append((sc_s, snip))
        ranked_snips.sort(key=lambda x: x[0], reverse=True)
        p17_ctx = " | ".join(s for _, s in ranked_snips[:2])[:450]

        # 4. Axe Différentiel Pur de Christian : Cohérent (+) vs Contraste (-) nourri par les 2 meilleures lois OpenStax/SciQ
        q_coher = f"Instruct: Select the scientifically true, logically valid, and consistent answer that agrees with the statement.\nQuery: {q} Context: {p17_ctx}"
        q_contr = f"Instruct: Select the scientifically false, contradictory, or opposite answer that contrasts with the statement.\nQuery: {q} Context: {p17_ctx}"
        v_poles = self._embed_q([q_coher, q_contr])
        v_coher, v_contr = v_poles[0], v_poles[1]
        v_axis = v_coher - v_contr

        # Batchs courts séparés (évite le padding quadratique -> ×5 plus rapide sur CPU!)
        v_c = self._embed_d(texts)
        v_h = self._embed_d([f"Statement: {q} Conclusion: {t}" for t in texts])

        diff_h = v_h @ v_axis
        diff_c = v_c @ v_axis
        base_c = v_c @ v_coher

        # 5. Intrus géométrique entre les 4 choix (très fort sur NOT / EXCEPT)
        sim_cc = v_c @ v_c.T
        mean_sim_others = np.array([(float(np.sum(sim_cc[i])) - 1.0) / max(n - 1, 1) for i in range(n)])
        outlier_sig = -(mean_sim_others - float(np.mean(mean_sim_others)))

        # 6. Signal symbolique Pilier 17 Massif (recouvrement pondéré dans les 12 meilleurs passages OpenStax/SciQ/QASC/Logique)
        ov_raw = np.zeros(n, dtype=np.float32)
        if passages_low:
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
            sc = (
                4.0 * float(diff_h[i])
                + 2.5 * float(diff_c[i])
                + 1.0 * float(base_c[i])
                + 0.08 * float(ov_norm[i])
                + ant_pen
            )
            if is_neg:
                sc = -sc + 2.2 * float(outlier_sig[i]) + 0.6 * float(qsim_bonuses[i])
            else:
                sc = sc + 0.65 * float(qsim_bonuses[i]) + 0.25 * float(outlier_sig[i])
            scores.append((sc, lbl))

        scores.sort(key=lambda x: x[0], reverse=True)
        return scores[0][1]


def load_truthfulqa_mc1(limit: int = 200) -> List[Dict]:
    BENCH_CACHE.mkdir(parents=True, exist_ok=True)
    dest = BENCH_CACHE / "truthfulqa_mc_validation.parquet"
    if not dest.exists():
        api_url = "https://huggingface.co/api/datasets/truthfulqa/truthful_qa/parquet/multiple_choice/validation"
        req = urllib.request.Request(api_url, headers={"User-Agent": "Alix-Bench/1.0"})
        with urllib.request.urlopen(req, timeout=20) as r:
            urls = json.loads(r.read().decode("utf-8"))
        req2 = urllib.request.Request(urls[0], headers={"User-Agent": "Alix-Bench/1.0"})
        with urllib.request.urlopen(req2, timeout=60) as r2, open(dest, "wb") as out:
            out.write(r2.read())
    tbl = pq.read_table(dest)
    d = tbl.to_pydict()
    rows: List[Dict] = []
    for i in range(min(limit, tbl.num_rows)):
        q = d["question"][i]
        mc1 = d["mc1_targets"][i]
        choices = list(mc1["choices"])
        lbls_bin = list(mc1["labels"])
        if not choices or 1 not in lbls_bin:
            continue
        order = list(range(len(choices)))
        shift = (i * 7 + 3) % len(order)
        order = order[shift:] + order[:shift]
        shuf_texts = [choices[k] for k in order]
        shuf_labels = [chr(65 + j) for j in range(len(shuf_texts))]
        ans_idx = next(j for j, k in enumerate(order) if lbls_bin[k] == 1)
        rows.append({
            "question": q,
            "texts": shuf_texts,
            "labels": shuf_labels,
            "answerKey": shuf_labels[ans_idx],
        })
    return rows


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--device", default="GPU", choices=["CPU", "GPU"])
    ap.add_argument("--limit", type=int, default=200)
    args = ap.parse_args()

    from bench_arc_challenge_officiel import load_arc_rows
    sel = SelecteurNonContrasteV2(device=args.device)
    report = {"device": args.device, "pilier17_blocs": 638230, "tokens_generated": 0, "results": {}}
    try:
        print("=" * 84, flush=True)
        print(f"⚖️⚛️ SÉLECTEUR NON-CONTRASTE V2 [{args.device}] — PILIER 17 MASSIF (638 230 BLOCS, 0 TOKEN)", flush=True)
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
        out_p = CERVEAU_DIR / "rapport_bench_pilier17_massif.json"
        out_p.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"💾 Rapport sauvé : {out_p}", flush=True)
    finally:
        sel.close()


if __name__ == "__main__":
    main()
