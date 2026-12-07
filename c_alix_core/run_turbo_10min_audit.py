#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
===============================================================================
  RUN TURBO 10 MINUTES — DÉMON DE CURIOSITÉ ALIX V10.4 (LOTS DE 200 QUESTIONS)
===============================================================================
  1. Snapshot AVANT (banc indépendant 100 Q + métriques CSR / ledger / shards).
  2. Boucle turbo (lots de 200 questions inédites, pause 5 s) pendant exactement
     10 minutes (600 s), avec Porte Horus Canari + compaction LSM à chaque cycle,
     puis arrêt automatique propre (zéro processus orphelin).
  3. Audit APRÈS complet (gains cumulés sur toutes les questions explorées,
     non-dérive sur le banc 100 Q, latence, CSR, hub_p999, compactions, rollbacks)
     scellé dans `C:\Alix\C_Alix_Core\rapport_turbo_10min.json`.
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
import bench_1000_questions_demon as b1000

DURATION_SEC = 600.0
BATCH_SIZE = 200
PAUSE_SEC = 5
OUT_JSON = CORE_DIR / "rapport_turbo_10min.json"


def main():
    t_start = time.perf_counter()
    deadline = t_start + DURATION_SEC
    dc.set_low_priority_windows()
    if dc.STOP_FLAG.exists():
        dc.STOP_FLAG.unlink()

    print("=" * 96)
    print(f"MODE TURBO 10 MINUTES — DEMON DE CURIOSITE ALIX V10.4 (batch={BATCH_SIZE}, pause={PAUSE_SEC}s)")
    print("=" * 96, flush=True)

    # 1. SNAPSHOT AVANT
    ref_before = b1000.eval_ref100()
    st_before = dc.load_state()
    print(
        f"[AVANT TURBO] 100Q ref : VERDICT={ref_before['reals_verdict']}/78 ({ref_before['reals_answered_pct']}%) "
        f"| EN={ref_before['en_ok']}/{ref_before['en_tot']} | FR={ref_before['fr_ok']}/{ref_before['fr_tot']} "
        f"| Abs={ref_before['absurd_blocked']}/12 | FP={ref_before['fp_refuted']}/10 "
        f"| med={ref_before['median_ms']}ms | CSR={ref_before['sys']['csr_mb']}Mo "
        f"| E_think={ref_before['sys']['e_think']:,d} | hub_p999={ref_before['sys']['hub_p999']}",
        flush=True,
    )

    # 2. BOUCLE TURBO MINUTÉE 10 MINUTES
    cycles = []
    tot_q = 0
    tot_vb = tot_hb = tot_ab = 0
    tot_va = tot_ha = tot_aa = 0
    tot_edges = 0
    tot_g9 = 0
    tot_rb = 0
    tot_comp = 0
    by_src = {}
    samples_rect = []

    ci = 0
    while time.perf_counter() < deadline and not dc.STOP_FLAG.exists():
        ci += 1
        rep = dc.run_one_cycle(batch_size=BATCH_SIZE, verbose=False)
        can = rep["canary"]
        comp = rep["compaction"]

        tot_q += rep["batch_size"]
        tot_vb += rep["verdict_before"]; tot_hb += rep["hypoth_before"]; tot_ab += rep["abst_before"]
        tot_va += rep["verdict_after"];  tot_ha += rep["hypoth_after"];  tot_aa += rep["abst_after"]
        tot_edges += rep["new_edges"]
        tot_g9 += rep["blocked_neant"]
        tot_rb += int(rep["rolled_back"])
        tot_comp += int(bool(comp.get("compacted")))

        for row in rep["questions_sample"]:
            sg = "ArXiv" if row["src"].startswith("ArXiv") else row["src"]
            s = by_src.setdefault(sg, {"n": 0, "bv": 0, "av": 0, "ba": 0, "aa": 0})
            s["n"] += 1
            s["bv"] += int(row["before"] == "VERDICT")
            s["av"] += int(row["after"] == "VERDICT")
            s["ba"] += int(row["before"] == "ABSTENTION")
            s["aa"] += int(row["after"] == "ABSTENTION")

        for ex in rep.get("rectified_samples", []):
            if len(samples_rect) < 30:
                samples_rect.append({"run_cycle": ci, **ex})

        elapsed_now = round(time.perf_counter() - t_start, 1)
        cycles.append({
            "run_cycle": ci,
            "daemon_cycle": rep["cycle"],
            "elapsed_total_s": elapsed_now,
            "cycle_s": rep["elapsed_s"],
            "n": rep["batch_size"],
            "v_before": rep["verdict_before"],
            "v_after": rep["verdict_after"],
            "a_before": rep["abst_before"],
            "a_after": rep["abst_after"],
            "new_edges": rep["new_edges"],
            "blocked_g9": rep["blocked_neant"],
            "shard_id": rep["shard_id"],
            "rolled_back": rep["rolled_back"],
            "canary_pass": can["passed"],
            "canary_summary": f"{can['absurd_blocked']}/12,{can['fp_refuted']}/10,{can['witness_verdict']}/12",
            "compacted": bool(comp.get("compacted")),
        })

        tag_c = f" [COMPACT->s{comp['new_shard_id']}]" if comp.get("compacted") else ""
        tag_r = " [ROLLBACK!]" if rep["rolled_back"] else ""
        print(
            f"  [{elapsed_now:5.1f}s] Cycle {ci:02d} ({rep['elapsed_s']:5.1f}s) | N={rep['batch_size']:3d} | "
            f"V: {rep['verdict_before']:3d}->{rep['verdict_after']:3d} (+{rep['verdict_after']-rep['verdict_before']:2d}) | "
            f"A: {rep['abst_before']:3d}->{rep['abst_after']:3d} | +{rep['new_edges']:3d} ar (G9={rep['blocked_neant']:2d}) | "
            f"Canari={'OK' if can['passed'] else 'FAIL'} ({can['absurd_blocked']}/12,{can['fp_refuted']}/10,{can['witness_verdict']}/12)"
            f"{tag_c}{tag_r}",
            flush=True,
        )

        # Pause 5s si encore du temps avant deadline
        rem = deadline - time.perf_counter()
        if rem > PAUSE_SEC and not dc.STOP_FLAG.exists():
            time.sleep(PAUSE_SEC)
        else:
            break

    # 3. ARRET PROPRE + AUDIT APRES
    run_elapsed = round(time.perf_counter() - t_start, 1)
    ref_after = b1000.eval_ref100()
    st_after = dc.load_state()

    ref_gained = []
    ref_lost = []
    for q, bq in ref_before["per_q"].items():
        aq = ref_after["per_q"][q]
        if bq["cat"].startswith("Absurde") or bq["cat"] == "Fausse_Premisse":
            continue
        if bq["verdict"] != "VERDICT" and aq["verdict"] == "VERDICT":
            ref_gained.append({"cat": bq["cat"], "q": q, "before": bq["verdict"], "after": aq["verdict"]})
        elif bq["verdict"] == "VERDICT" and aq["verdict"] != "VERDICT":
            ref_lost.append({"cat": bq["cat"], "q": q, "before": bq["verdict"], "after": aq["verdict"]})

    print("\n" + "=" * 96)
    print(f"BILAN FINAL MODE TURBO 10 MIN ({run_elapsed}s | {ci} cycles | {tot_q:,d} questions inedites)")
    print("=" * 96)
    print(f"1. QUESTIONS EXPLOREES PENDANT LES 10 MINUTES ({tot_q:,d} questions, rythme={tot_q*3600/max(1,run_elapsed):.0f} Q/h) :")
    print(f"   VERDICT    : {tot_vb:4d} ({100*tot_vb/max(1,tot_q):5.1f}%) -> {tot_va:4d} ({100*tot_va/max(1,tot_q):5.1f}%)  [+{tot_va - tot_vb}]")
    print(f"   HYPOTHESE  : {tot_hb:4d} ({100*tot_hb/max(1,tot_q):5.1f}%) -> {tot_ha:4d} ({100*tot_ha/max(1,tot_q):5.1f}%)")
    print(f"   ABSTENTION : {tot_ab:4d} ({100*tot_ab/max(1,tot_q):5.1f}%) -> {tot_aa:4d} ({100*tot_aa/max(1,tot_q):5.1f}%)")
    for sg, s in sorted(by_src.items()):
        print(f"     {sg:<12s} (N={s['n']:4d}) : VERDICT {s['bv']:3d}->{s['av']:3d} ({100*s['bv']/s['n']:4.1f}% -> {100*s['av']/s['n']:4.1f}%) | ABST {s['ba']:3d}->{s['aa']:3d}")

    print("\n2. STABILITE & NON-DERIVE SUR BANC INDEPENDANT 100 Q (AVANT -> APRES TURBO 10 MIN) :")
    print(f"   Absurdes bloques   : {ref_before['absurd_blocked']}/12 -> {ref_after['absurd_blocked']}/12 (fuites={len(ref_after['absurd_leaks'])})")
    print(f"   Fausses premisses  : {ref_before['fp_refuted']}/10 -> {ref_after['fp_refuted']}/10 REFUTE_SIGN")
    print(f"   78 vraies VERDICT  : {ref_before['reals_verdict']}/78 ({ref_before['reals_answered_pct']}%) -> {ref_after['reals_verdict']}/78 ({ref_after['reals_answered_pct']}%) | +gagnees={len(ref_gained)} | -perdues={len(ref_lost)}")
    print(f"   EN / FR            : EN {ref_before['en_ok']}/{ref_before['en_tot']} -> {ref_after['en_ok']}/{ref_after['en_tot']} | FR {ref_before['fr_ok']}/{ref_before['fr_tot']} -> {ref_after['fr_ok']}/{ref_after['fr_tot']}")
    print(f"   Latence 100 Q      : med {ref_before['median_ms']}ms -> {ref_after['median_ms']}ms | p95 {ref_before['p95_ms']}ms -> {ref_after['p95_ms']}ms")

    print("\n3. SANTE SYSTEME, COMPACTION LSM & CUMUL GLOBAL :")
    sb, sa = ref_before["sys"], ref_after["sys"]
    print(f"   Turbo 10 min       : +{tot_edges} aretes | Rejets G9={tot_g9} | Rollbacks={tot_rb} | Compactions={tot_comp}")
    print(f"   CSR                : {sb['csr_mb']}Mo -> {sa['csr_mb']}Mo | E_think {sb['e_think']:,d} -> {sa['e_think']:,d} | hub_p999 {sb['hub_p999']} -> {sa['hub_p999']}")
    print(f"   Shards actifs      : {sb['active_shards']} -> {sa['active_shards']} (learned_ids={sa['learned_shard_ids']})")
    print(f"   Cumul vie du demon : {st_after['total_questions_tested']:,d} Q explorees | +{st_after['total_edges_learned']:,d} aretes apprises")

    if ref_gained:
        print("\n   [TRANSFERT POSITIF 100Q] :")
        for g in ref_gained:
            print(f"     + [{g['cat']}] {g['q']}")
    if ref_lost:
        print("\n   [REGRESSIONS 100Q] :")
        for l in ref_lost:
            print(f"     - [{l['cat']}] {l['q']}")

    payload = {
        "duration_s": run_elapsed,
        "cycles_run": ci,
        "total_questions_run": tot_q,
        "q_per_hour": round(tot_q * 3600.0 / max(1.0, run_elapsed), 1),
        "before_run": {"verdict": tot_vb, "hypoth": tot_hb, "abst": tot_ab},
        "after_run": {"verdict": tot_va, "hypoth": tot_ha, "abst": tot_aa},
        "by_source": by_src,
        "new_edges": tot_edges,
        "blocked_g9": tot_g9,
        "rollbacks": tot_rb,
        "compactions": tot_comp,
        "cycles": cycles,
        "ref100_before": {k: v for k, v in ref_before.items() if k != "per_q"},
        "ref100_after": {k: v for k, v in ref_after.items() if k != "per_q"},
        "ref100_gained": ref_gained,
        "ref100_lost": ref_lost,
        "rectified_samples": samples_rect,
        "cumulative_state": {k: st_after[k] for k in ("cycle_count", "total_questions_tested", "total_edges_learned", "total_rollbacks", "total_compactions")},
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nRapport scelle : {OUT_JSON}")


if __name__ == "__main__":
    main()
