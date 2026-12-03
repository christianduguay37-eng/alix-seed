#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  🌍🏛️ BATTERIE MULTI-MONDE EXOCERVEAU PORT 5070 — 7 BENCHMARKS OFFICIELS (0 TOKEN)
================================================================================
  Client HTTP pur envoyant 700 questions officielles (7 domaines distincts)
  directement à `POST http://127.0.0.1:5070/cerveau/resoudre` :
    1. MMLU-Sociology           (test, 100 Q | 4 choix | hasard 25 %)
    2. MMLU-High School Physics (test, 100 Q | 4 choix | hasard 25 %)
    3. MMLU-Formal Logic        (test, 100 Q | 4 choix | hasard 25 %)
    4. MMLU-Philosophy          (test, 100 Q | 4 choix | hasard 25 %)
    5. HellaSwag                (val,  100 Q | 4 choix | hasard 25 %)
    6. WinoGrande-XL            (val,  100 Q | 2 choix | hasard 50 %)
    7. BoolQ                    (val,  100 Q | 2 choix | hasard 50 %)
  Zéro logique de résolution dans ce client : 100 % évalué par ton Exocerveau
  vivant sur Port 5070 (`59/59` organes, `0` token généré).
================================================================================
"""

from __future__ import annotations

import json
import statistics
import time
import urllib.request
from pathlib import Path
from typing import Dict, List

import pyarrow.parquet as pq

CERVEAU_DIR = Path(r"C:\Alix\Cerveau_Alix_V4")
BENCH_CACHE = CERVEAU_DIR / "benchmarks_officiels"
URL_5070 = "http://127.0.0.1:5070/cerveau/resoudre"

HF_ENDPOINTS = {
    "mmlu_sociology": "https://huggingface.co/api/datasets/cais/mmlu/parquet/sociology/test",
    "mmlu_hs_physics": "https://huggingface.co/api/datasets/cais/mmlu/parquet/high_school_physics/test",
    "mmlu_formal_logic": "https://huggingface.co/api/datasets/cais/mmlu/parquet/formal_logic/test",
    "mmlu_philosophy": "https://huggingface.co/api/datasets/cais/mmlu/parquet/philosophy/test",
    "hellaswag": "https://huggingface.co/api/datasets/Rowan/hellaswag/parquet/default/validation",
    "winogrande": "https://huggingface.co/api/datasets/allenai/winogrande/parquet/winogrande_xl/validation",
    "boolq": "https://huggingface.co/api/datasets/google/boolq/parquet/default/validation",
}


def ensure_parquet(tag: str) -> Path:
    BENCH_CACHE.mkdir(parents=True, exist_ok=True)
    dest = BENCH_CACHE / f"{tag}.parquet"
    if dest.exists() and dest.stat().st_size > 1_000:
        return dest
    req = urllib.request.Request(HF_ENDPOINTS[tag], headers={"User-Agent": "Alix-Bench/2.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        urls = json.loads(r.read().decode("utf-8"))
    tmp = dest.with_suffix(".tmp")
    req2 = urllib.request.Request(urls[0], headers={"User-Agent": "Alix-Bench/2.0"})
    with urllib.request.urlopen(req2, timeout=120) as r2, open(tmp, "wb") as out:
        out.write(r2.read())
    tmp.replace(dest)
    return dest


def load_mmlu(tag: str, limit: int = 100) -> List[Dict]:
    tbl = pq.read_table(ensure_parquet(tag))
    d = tbl.to_pydict()
    rows = []
    for i in range(min(limit, tbl.num_rows)):
        ans_i = int(d["answer"][i])
        choices = [str(c) for c in d["choices"][i]]
        labels = [chr(65 + j) for j in range(len(choices))]
        rows.append({
            "question": str(d["question"][i]),
            "texts": choices,
            "labels": labels,
            "answerKey": labels[ans_i],
        })
    return rows


def load_hellaswag(limit: int = 100) -> List[Dict]:
    tbl = pq.read_table(ensure_parquet("hellaswag"))
    d = tbl.to_pydict()
    rows = []
    for i in range(tbl.num_rows):
        lbl_raw = str(d["label"][i]).strip()
        if not lbl_raw.isdigit():
            continue
        ans_i = int(lbl_raw)
        ctx = str(d["ctx"][i]).strip()
        endings = [str(e).strip() for e in d["endings"][i]]
        labels = [chr(65 + j) for j in range(len(endings))]
        rows.append({
            "question": f"{ctx} What happens next?",
            "texts": endings,
            "labels": labels,
            "answerKey": labels[ans_i],
        })
        if len(rows) >= limit:
            break
    return rows


def load_winogrande(limit: int = 100) -> List[Dict]:
    tbl = pq.read_table(ensure_parquet("winogrande"))
    d = tbl.to_pydict()
    rows = []
    for i in range(tbl.num_rows):
        ans_raw = str(d["answer"][i]).strip()
        if ans_raw not in ("1", "2"):
            continue
        sent = str(d["sentence"][i]).replace("_", "___")
        o1, o2 = str(d["option1"][i]).strip(), str(d["option2"][i]).strip()
        rows.append({
            "question": sent,
            "texts": [o1, o2],
            "labels": ["A", "B"],
            "answerKey": "A" if ans_raw == "1" else "B",
        })
        if len(rows) >= limit:
            break
    return rows


def load_boolq(limit: int = 100) -> List[Dict]:
    tbl = pq.read_table(ensure_parquet("boolq"))
    d = tbl.to_pydict()
    rows = []
    for i in range(min(limit, tbl.num_rows)):
        pas = str(d["passage"][i]).strip()[:650]
        q = str(d["question"][i]).strip()
        ans_bool = bool(d["answer"][i])
        rows.append({
            "question": f"{pas} Question: {q}?",
            "texts": [f"Yes, {q}.", f"No, it is not true that {q}."],
            "labels": ["A", "B"],
            "answerKey": "A" if ans_bool else "B",
        })
    return rows


def ask_5070(item: Dict, domain: str) -> Dict:
    payload = json.dumps({
        "question": item["question"],
        "choices": item["texts"],
        "labels": item["labels"],
        "domain": domain,
    }).encode("utf-8")
    req = urllib.request.Request(URL_5070, data=payload, headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main():
    with urllib.request.urlopen("http://127.0.0.1:5070/cerveau/audit", timeout=10) as r:
        aud = json.loads(r.read().decode("utf-8"))
    print("=" * 96, flush=True)
    print(f"🌍🏛️ BATTERIE MULTI-MONDE DIRECTE PORT 5070 | Audit: {aud['statut']} ({aud['branches_actifs']}/{aud['total_organes']} organes, 0 token)", flush=True)
    print("=" * 96, flush=True)

    suite = [
        ("MMLU-Sociology (test, 100)", load_mmlu("mmlu_sociology", 100), "wiki_fact", 25.0),
        ("MMLU-HS Physics (test, 100)", load_mmlu("mmlu_hs_physics", 100), "science", 25.0),
        ("MMLU-Formal Logic (test, 100)", load_mmlu("mmlu_formal_logic", 100), "science", 25.0),
        ("MMLU-Philosophy (test, 100)", load_mmlu("mmlu_philosophy", 100), "wiki_fact", 25.0),
        ("HellaSwag (val, 100)", load_hellaswag(100), "science", 25.0),
        ("WinoGrande-XL (val, 100)", load_winogrande(100), "science", 50.0),
        ("BoolQ (val, 100)", load_boolq(100), "wiki_fact", 50.0),
    ]

    report = {"endpoint": URL_5070, "audit": f"{aud['branches_actifs']}/{aud['total_organes']}", "tokens_generated": 0, "results": {}}
    t_all = time.perf_counter()
    for name, rows, dom, chance in suite:
        t0 = time.perf_counter()
        ok, lats = 0, []
        for it in rows:
            ts = time.perf_counter()
            res = ask_5070(it, dom)
            lats.append((time.perf_counter() - ts) * 1000.0)
            if res.get("prediction") == it["answerKey"]:
                ok += 1
        dt = time.perf_counter() - t0
        p50 = statistics.median(lats)
        pct = 100.0 * ok / max(len(rows), 1)
        print(
            f"   🌍 {name:30s} : {ok:3d}/{len(rows)} ({pct:5.1f} % vs hasard {chance:4.1f}%) | "
            f"p50={p50:5.1f} ms | {dt:4.1f} s | 0 token",
            flush=True,
        )
        report["results"][name] = {
            "correct": ok, "total": len(rows), "pct": round(pct, 1),
            "chance_pct": chance, "gain_over_chance": round(pct - chance, 1),
            "p50_ms": round(p50, 1), "total_s": round(dt, 1),
        }

    print("=" * 96, flush=True)
    print(f"🏁 700 questions officielles terminées en {time.perf_counter()-t_all:.1f} s | 0 token généré", flush=True)
    out_p = CERVEAU_DIR / "rapport_bench_multimonde_5070.json"
    out_p.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"💾 Rapport sauvé : {out_p}", flush=True)


if __name__ == "__main__":
    main()
