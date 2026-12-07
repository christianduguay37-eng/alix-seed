#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
===============================================================================
  TEST LIMITE DE RAPIDITÉ NATURELLE — 5 MINUTES WEB-ONLY (ALIX V10.5)
===============================================================================
  Mesure le débit naturel soutenable du générateur d'adaptation branché sur nos
  4 APIs scientifiques ouvertes (OpenAlex EN/FR, Wikipédia FR/EN, ArXiv) sans
  pause artificielle (pause = 0 s, lots dynamiques de 80 Q, 8 workers polis) :
    - Questions inédites / minute & / heure
    - Résumés peer-reviewed digérés / minute
    - Nouvelles arêtes vérifiées / minute (avec provenance DOI/URL)
    - Télémétrie HTTP (200 vs 429 rate-limit vs erreurs)
    - Porte Horus Canari + Compaction LSM + non-dérive banc 100 Q indépendant
===============================================================================
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

CORE_DIR = Path(r"C:\Alix\C_Alix_Core")
CERVEAU_DIR = Path(r"C:\Alix\Cerveau_Alix_V4")
for _p in (str(CORE_DIR), str(CERVEAU_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import alix_demon_curiosite as dc
import alix_source_web as aweb
import bench_1000_questions_demon as b1000

DURATION_SEC = 300.0
BATCH_SIZE = 80
OUT_JSON = CORE_DIR / "rapport_web_maxspeed_5min.json"


def main():
    t_start = time.perf_counter()
    deadline = t_start + DURATION_SEC
    dc.set_low_priority_windows()
    aweb.reset_web_stats()
    if dc.STOP_FLAG.exists():
        dc.STOP_FLAG.unlink()

    print("=" * 96)
    print(f"TEST LIMITE DE RAPIDITE NATURELLE — 5 MINUTES WEB-ONLY (batch={BATCH_SIZE}, pause=0s, 8 workers)")
    print("=" * 96, flush=True)

    ref_before = b1000.eval_ref100()
    st_before = dc.load_state()
    print(
        f"[AVANT 5 MIN] 100Q ref : VERDICT={ref_before['reals_verdict']}/78 ({ref_before['reals_answered_pct']}%) "
        f"| Abs={ref_before['absurd_blocked']}/12 | FP={ref_before['fp_refuted']}/10 "
        f"| med={ref_before['median_ms']}ms | CSR={ref_before['sys']['csr_mb']}Mo | E_think={ref_before['sys']['e_think']:,d}",
        flush=True,
    )

    cycles = []
    tot_q = tot_docs = tot_vb = tot_va = tot_ab = tot_aa = tot_edges = tot_g9 = tot_rb = tot_comp = 0
    by_src = {}
    samples_rect = []

    ci = 0
    while time.perf_counter() < deadline and not dc.STOP_FLAG.exists():
        ci += 1
        rep = dc.run_one_cycle(batch_size=BATCH_SIZE, verbose=False, web_mode="web_only")
        can = rep["canary"]
        comp = rep["compaction"]
        ws = aweb.get_web_stats()

        tot_q += rep["batch_size"]
        tot_docs += rep.get("web_docs_fetched", 0)
        tot_vb += rep["verdict_before"]; tot_va += rep["verdict_after"]
        tot_ab += rep["abst_before"];    tot_aa += rep["abst_after"]
        tot_edges += rep["new_edges"]
        tot_g9 += rep["blocked_neant"]
        tot_rb += int(rep["rolled_back"])
        tot_comp += int(bool(comp.get("compacted")))

        for row in rep["questions_sample"]:
            sg = "Web_ArXiv" if row["src"].startswith("Web_ArXiv") else row["src"]
            s = by_src.setdefault(sg, {"n": 0, "bv": 0, "av": 0, "ba": 0, "aa": 0})
            s["n"] += 1
            s["bv"] += int(row["before"] == "VERDICT")
            s["av"] += int(row["after"] == "VERDICT")
            s["ba"] += int(row["before"] == "ABSTENTION")
            s["aa"] += int(row["after"] == "ABSTENTION")

        for ex in rep.get("rectified_samples", []):
            if len(samples_rect) < 20:
                samples_rect.append({"run_cycle": ci, **ex})

        el = round(time.perf_counter() - t_start, 1)
        cycles.append({
            "run_cycle": ci,
            "elapsed_s": el,
            "cycle_s": rep["elapsed_s"],
            "n": rep["batch_size"],
            "docs": rep.get("web_docs_fetched", 0),
            "v_before": rep["verdict_before"],
            "v_after": rep["verdict_after"],
            "new_edges": rep["new_edges"],
            "blocked_g9": rep["blocked_neant"],
            "rolled_back": rep["rolled_back"],
            "canary_pass": can["passed"],
            "compacted": bool(comp.get("compacted")),
            "http_429_cum": ws["http_429"],
        })

        tag_c = f" [COMPACT->s{comp['new_shard_id']}]" if comp.get("compacted") else ""
        tag_r = " [ROLLBACK!]" if rep["rolled_back"] else ""
        print(
            f"  [{el:5.1f}s] C{ci:02d} ({rep['elapsed_s']:4.1f}s) | N={rep['batch_size']:2d} | docs={rep.get('web_docs_fetched',0):3d} | "
            f"V:{rep['verdict_before']:2d}->{rep['verdict_after']:2d} (+{rep['verdict_after']-rep['verdict_before']:2d}) | "
            f"+{rep['new_edges']:3d} ar | 429={ws['http_429']} | "
            f"Canari={'OK' if can['passed'] else 'FAIL'}({can['absurd_blocked']}/12,{can['fp_refuted']}/10,{can['witness_verdict']}/12)"
            f"{tag_c}{tag_r}",
            flush=True,
        )

    run_s = round(time.perf_counter() - t_start, 1)
    ws_final = aweb.get_web_stats()
    ref_after = b1000.eval_ref100()
    st_after = dc.load_state()

    q_min = round(tot_q * 60.0 / max(1.0, run_s), 1)
    q_hr = round(tot_q * 3600.0 / max(1.0, run_s), 0)
    docs_min = round(tot_docs * 60.0 / max(1.0, run_s), 1)
    edges_min = round(tot_edges * 60.0 / max(1.0, run_s), 1)

    ref_gained = []
    ref_lost = []
    for q, bq in ref_before["per_q"].items():
        aq = ref_after["per_q"][q]
        if bq["cat"].startswith("Absurde") or bq["cat"] == "Fausse_Premisse":
            continue
        if bq["verdict"] != "VERDICT" and aq["verdict"] == "VERDICT":
            ref_gained.append({"cat": bq["cat"], "q": q})
        elif bq["verdict"] == "VERDICT" and aq["verdict"] != "VERDICT":
            ref_lost.append({"cat": bq["cat"], "q": q})

    print("\n" + "=" * 96)
    print(f"BILAN VITESSE MAX NATURELLE WEB-ONLY ({run_s}s | {ci} cycles | {tot_q:,d} questions inedites)")
    print("=" * 96)
    print(f"1. DEBIT NATUREL MESURE :")
    print(f"   Questions inedites : {tot_q:,d} en {run_s}s  =>  {q_min} Q/min  (~{q_hr:,.0f} Q/heure !)")
    print(f"   Documents web lus  : {tot_docs:,d} resumes peer-reviewed  =>  {docs_min} docs/min")
    print(f"   Aretes gravees     : +{tot_edges:,d} aretes verifiees (G9 bloques={tot_g9})  =>  +{edges_min} aretes/min")
    print(f"   Telemetrie HTTP    : req={ws_final['requests']} | 200_OK={ws_final['http_200']} | 429_RateLimit={ws_final['http_429']} | err={ws_final['errors']}")

    print(f"\n2. APPRENTISSAGE SUR LES {tot_q:,d} QUESTIONS WEB :")
    print(f"   VERDICT    : {tot_vb:4d} ({100*tot_vb/max(1,tot_q):5.1f}%) -> {tot_va:4d} ({100*tot_va/max(1,tot_q):5.1f}%)  [+{tot_va - tot_vb}]")
    print(f"   ABSTENTION : {tot_ab:4d} ({100*tot_ab/max(1,tot_q):5.1f}%) -> {tot_aa:4d} ({100*tot_aa/max(1,tot_q):5.1f}%)")
    for sg, s in sorted(by_src.items()):
        print(f"     {sg:<16s} (N={s['n']:3d}) : VERDICT {s['bv']:3d}->{s['av']:3d} ({100*s['bv']/s['n']:4.1f}% -> {100*s['av']/s['n']:4.1f}%) | ABST {s['ba']:3d}->{s['aa']:3d}")

    print("\n3. STABILITE & NON-DERIVE BANC 100 Q INDEPENDANT :")
    sb, sa = ref_before["sys"], ref_after["sys"]
    print(f"   Absurdes / FP      : {ref_before['absurd_blocked']}/12 -> {ref_after['absurd_blocked']}/12 | FP {ref_before['fp_refuted']}/10 -> {ref_after['fp_refuted']}/10")
    print(f"   78 vraies VERDICT  : {ref_before['reals_verdict']}/78 -> {ref_after['reals_verdict']}/78 (+{len(ref_gained)} / -{len(ref_lost)})")
    print(f"   Latence 100 Q      : med {ref_before['median_ms']}ms -> {ref_after['median_ms']}ms | p95 {ref_before['p95_ms']}ms -> {ref_after['p95_ms']}ms")
    print(f"   CSR / hub / shards : {sb['csr_mb']}->{sa['csr_mb']}Mo | E_think {sb['e_think']:,d}->{sa['e_think']:,d} | hub_p999 {sb['hub_p999']}->{sa['hub_p999']} | Rollbacks={tot_rb} | Compacts={tot_comp}")
    print(f"   Unicite cumulee    : {st_after['total_questions_tested']:,d} Q / {len(st_after['seen_hashes']):,d} hashes uniques")

    if ref_lost:
        print("   [REGRESSIONS 100Q]:", ref_lost)
    if ref_gained:
        print("   [TRANSFERT +100Q]:", ref_gained)

    payload = {
        "duration_s": run_s,
        "cycles": ci,
        "total_questions": tot_q,
        "q_per_min": q_min,
        "q_per_hour": q_hr,
        "docs_fetched": tot_docs,
        "docs_per_min": docs_min,
        "new_edges": tot_edges,
        "edges_per_min": edges_min,
        "blocked_g9": tot_g9,
        "rollbacks": tot_rb,
        "compactions": tot_comp,
        "http_stats": ws_final,
        "before_web": {"verdict": tot_vb, "abst": tot_ab},
        "after_web": {"verdict": tot_va, "abst": tot_aa},
        "by_source": by_src,
        "cycles_detail": cycles,
        "ref100_before": {k: v for k, v in ref_before.items() if k != "per_q"},
        "ref100_after": {k: v for k, v in ref_after.items() if k != "per_q"},
        "ref100_gained": ref_gained,
        "ref100_lost": ref_lost,
        "rectified_samples": samples_rect,
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nRapport scelle : {OUT_JSON}")


if __name__ == "__main__":
    main()
