#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Banc comparatif V8.2 (Python seul) vs V8.3 (+ C-Core C99 lisant TOUS les 9 shards / 9,24M arêtes).
Exécute exactement les 9 suites de rapport_bench_zero_neural_v8.json.
"""
from __future__ import annotations

import json
import statistics
import sys
import time
from pathlib import Path

import pyarrow.parquet as pq

CERVEAU_DIR = Path(r"C:\Alix\Cerveau_Alix_V4")
BENCH_DIR = CERVEAU_DIR / "benchmarks_officiels"
sys.path.insert(0, str(CERVEAU_DIR))
sys.path.insert(0, str(CERVEAU_DIR / "capacites_forgees"))

from alix_pensee_totale_exocerveau import AlixPenseeTotaleExocerveau


def load_mmlu(path: Path):
    tbl = pq.read_table(path).to_pylist()
    rows = []
    lbls = ["A", "B", "C", "D"]
    for r in tbl:
        ans = r["answer"]
        ans_lbl = lbls[int(ans)] if isinstance(ans, int) else str(ans).strip()
        rows.append({
            "question": r["question"],
            "choices": list(r["choices"]),
            "labels": lbls[:len(r["choices"])],
            "answer": ans_lbl,
        })
    return rows


def load_arc(path: Path, limit: int = 200):
    tbl = pq.read_table(path).to_pylist()[:limit]
    rows = []
    for r in tbl:
        ch = r["choices"]
        rows.append({
            "question": r["question"],
            "choices": list(ch["text"]),
            "labels": list(ch["label"]),
            "answer": str(r["answerKey"]).strip(),
        })
    return rows


def main():
    baseline = json.loads((CERVEAU_DIR / "rapport_bench_zero_neural_v8.json").read_text(encoding="utf-8"))
    base_scores = {}
    for sec in ("stem_750", "extra"):
        for k, v in baseline.get(sec, {}).items():
            base_scores[k] = v

    t0 = time.perf_counter()
    eng = AlixPenseeTotaleExocerveau(device="CPU")
    init_s = time.perf_counter() - t0
    has_c = getattr(eng.base, "c_core", None) is not None
    print(f"Init AlixPenseeTotaleExocerveau V8.3 (C-Core 9M actif={has_c}) en {init_s:.2f} s", flush=True)

    suites = [
        ("MMLU-Formal-Logic", load_mmlu(BENCH_DIR / "mmlu_formal_logic.parquet")),
        ("MMLU-HS-Physics", load_mmlu(BENCH_DIR / "mmlu_hs_physics.parquet")),
        ("MMLU-HS-Math", load_mmlu(BENCH_DIR / "mmlu_hs_math.parquet")),
        ("MMLU-HS-Chem", load_mmlu(BENCH_DIR / "mmlu_hs_chemistry.parquet")),
        ("MMLU-HS-Biology", load_mmlu(BENCH_DIR / "mmlu_hs_biology.parquet")),
        ("MMLU-HS-Statistics", load_mmlu(BENCH_DIR / "mmlu_hs_statistics.parquet")),
        ("MMLU-HS-CS", load_mmlu(BENCH_DIR / "mmlu_hs_cs.parquet")),
        ("ARC-Easy (200)", load_arc(BENCH_DIR / "arc_easy_test.parquet", 200)),
        ("ARC-Challenge (200)", load_arc(BENCH_DIR / "arc_challenge_test.parquet", 200)),
    ]

    out = {"engine": "AlixPenseeTotaleExocerveau V8.3 + C-Core C99 (9 shards / 9.24M aretes)", "init_s": round(init_s, 3), "results": {}}
    stem_ok, stem_tot, stem_s = 0, 0, 0.0
    extra_ok, extra_tot = 0, 0

    print("=" * 94)
    print(f"{'Suite':22s} | {'V8.2':>7s} | {'V8.3+C99':>12s} | {'Delta':>8s} | {'p50 ms':>7s} | {'Total s':>7s}")
    print("-" * 94)
    for name, rows in suites:
        ts_all = time.perf_counter()
        ok = 0
        lats = []
        for r in rows:
            ts = time.perf_counter()
            res = eng.resoudre_qcm_total(r["question"], r["choices"], r["labels"], domain="science")
            lats.append((time.perf_counter() - ts) * 1000.0)
            if res["prediction"] == r["answer"]:
                ok += 1
        dt = time.perf_counter() - ts_all
        n = len(rows)
        pct = round(100.0 * ok / n, 1)
        p50 = round(statistics.median(lats), 2)
        b_pct = base_scores.get(name, {}).get("pct", 0.0)
        b_ok = base_scores.get(name, {}).get("correct", 0)
        delta_pct = pct - b_pct
        delta_q = ok - b_ok
        print(f"{name:22s} | {b_pct:6.1f}% | {pct:5.1f}% ({ok:3d}/{n:<3d}) | {delta_pct:+5.1f}pt ({delta_q:+d}) | {p50:7.2f} | {dt:7.2f}", flush=True)
        out["results"][name] = {"correct": ok, "total": n, "pct": pct, "delta_pct": round(delta_pct, 1), "delta_q": delta_q, "p50_ms": p50, "total_s": round(dt, 2)}
        if name in ("MMLU-Formal-Logic", "MMLU-HS-Physics", "MMLU-HS-Math", "MMLU-HS-Chem"):
            stem_ok += ok; stem_tot += n; stem_s += dt
        else:
            extra_ok += ok; extra_tot += n

    stem_pct = round(100.0 * stem_ok / stem_tot, 1)
    extra_pct = round(100.0 * extra_ok / extra_tot, 1)
    b_stem_ok = baseline["stem_750_total"]["correct"]
    b_extra_ok = sum(v["correct"] for v in baseline["extra"].values())
    print("-" * 94)
    print(f"{'TOTAL STEM 750':22s} | {baseline['stem_750_total']['pct']:6.1f}% | {stem_pct:5.1f}% ({stem_ok:3d}/{stem_tot:<3d}) | {stem_pct-baseline['stem_750_total']['pct']:+5.1f}pt ({stem_ok-b_stem_ok:+d}) | {'':>7s} | {stem_s:7.2f}")
    print(f"{'TOTAL EXTRA 1026':22s} | {100.0*b_extra_ok/extra_tot:6.1f}% | {extra_pct:5.1f}% ({extra_ok:3d}/{extra_tot:<3d}) | {extra_pct-100.0*b_extra_ok/extra_tot:+5.1f}pt ({extra_ok-b_extra_ok:+d}) |")
    print("=" * 94)

    out_path = CERVEAU_DIR / "rapport_bench_v8_3_c_core.json"
    out_path.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Rapport sauve : {out_path}")
    eng.base.close()


if __name__ == "__main__":
    main()
