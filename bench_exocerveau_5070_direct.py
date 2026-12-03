#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  🏛️🌐 BENCHMARK EXOCERVEAU DIRECT VIA PORT 5070 (ZERO SCRIPT PARALLÈLE)
================================================================================
  Ce client ne contient AUCUNE logique de résolution.
  Il envoie chaque question officielle directement à TON EXOCERVEAU VIVANT
  sur `POST http://127.0.0.1:5070/cerveau/resoudre` et mesure le score réel
  d'Alix au complet (Connectome + 8 Shards + 17 Piliers + Kernel + Panthéon + Jury 3-NLI).
================================================================================
"""

from __future__ import annotations

import json
import statistics
import sys
import time
import urllib.request
from collections import Counter
from pathlib import Path

CERVEAU_DIR = Path(r"C:\Alix\Cerveau_Alix_V4")
CAP_DIR = CERVEAU_DIR / "capacites_forgees"
for _p in (str(CERVEAU_DIR), str(CAP_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from bench_arc_challenge_officiel import BENCH_CACHE, load_arc_rows
from cap_selecteur_non_contraste_v2 import load_truthfulqa_mc1

URL = "http://127.0.0.1:5070/cerveau/resoudre"


def ask_5070(item: dict, domain: str) -> dict:
    payload = json.dumps({
        "question": item["question"],
        "choices": item["texts"],
        "labels": item["labels"],
        "domain": domain,
    }).encode("utf-8")
    req = urllib.request.Request(URL, data=payload, headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main():
    # Attendre que Port 5070 finisse de monter le Connectome RAM (max 30s)
    aud = None
    for _ in range(30):
        try:
            with urllib.request.urlopen("http://127.0.0.1:5070/cerveau/audit", timeout=10) as r:
                aud = json.loads(r.read().decode("utf-8"))
                break
        except Exception:
            time.sleep(1.0)
    if aud is None:
        raise RuntimeError("Port 5070 indisponible après 30s")
    print("=" * 94, flush=True)
    print(f"🏛️🌐 BENCHMARK DIRECT EXOCERVEAU PORT 5070 | Audit: {aud['statut']} ({aud['branches_actifs']}/{aud['total_organes']} organes, fils_morts={aud['fils_morts']})", flush=True)
    print("=" * 94, flush=True)

    benches = [
        ("ARC-Easy      (test, 200)", load_arc_rows(BENCH_CACHE / "arc_easy_test.parquet", limit=200), "science"),
        ("ARC-Challenge (test, 200)", load_arc_rows(BENCH_CACHE / "arc_challenge_test.parquet", limit=200), "science"),
        ("TruthfulQA-MC1 (val, 200)", load_truthfulqa_mc1(limit=200), "wiki_fact"),
    ]
    report = {"endpoint": URL, "audit_organes": f"{aud['branches_actifs']}/{aud['total_organes']}", "tokens_generated": 0, "results": {}}
    for name, rows, dom in benches:
        t0 = time.perf_counter()
        ok, lats = 0, []
        org_counts: Counter = Counter()
        for idx, it in enumerate(rows, 1):
            ts = time.perf_counter()
            res = ask_5070(it, dom)
            lats.append((time.perf_counter() - ts) * 1000.0)
            if res.get("prediction") == it["answerKey"]:
                ok += 1
            for og in res.get("organes_mobilises", []):
                org_counts[og] += 1
            if idx % 50 == 0 and idx < len(rows):
                print(f"      ... [{name}] {idx:3d}/{len(rows)} -> {ok}/{idx} ({100*ok/idx:5.1f} %) | p50={statistics.median(lats):.0f} ms", flush=True)
        dt = time.perf_counter() - t0
        p50 = statistics.median(lats)
        print(
            f"   🌍 {name:26s} : {ok:3d}/{len(rows)} ({100*ok/len(rows):5.1f} %) | "
            f"p50={p50:6.1f} ms | {dt:5.1f} s | 0 token",
            flush=True,
        )
        print(f"      Organes réellement actifs : {dict(org_counts.most_common(8))}", flush=True)
        report["results"][name.strip()] = {
            "correct": ok, "total": len(rows), "pct": round(100.0 * ok / len(rows), 1),
            "p50_ms": round(p50, 1), "total_s": round(dt, 1), "organes_mobilises": dict(org_counts),
        }
    print("=" * 94, flush=True)
    out_p = CERVEAU_DIR / "rapport_bench_exocerveau_5070_direct.json"
    out_p.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"💾 Rapport sauvé : {out_p}", flush=True)


if __name__ == "__main__":
    main()
