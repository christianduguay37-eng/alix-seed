#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
===============================================================================
  STRESS TEST 1 000 QUESTIONS — DÉMON DE CURIOSITÉ ALIX V10.3
===============================================================================
  1. Snapshot AVANT sur le banc indépendant de 100 questions (78 réelles + 10 FP + 12 absurdes)
     + métriques système (nœuds, arêtes, CSR Mo, latence médiane/p95).
  2. Exécute 10 cycles autonomes × 100 questions inédites = 1 000 questions minées
     (OpenStax EN + Wikipédia FR + ArXiv) avec Porte Horus Canari + compaction LSM.
  3. Audit APRÈS sur :
       (a) Les 1 000 questions inédites (Avant cycle -> Après 1 000 questions, par source)
       (b) Le banc indépendant de 100 questions (zéro fuite absurde, 10/10 FP, transfert/dérive)
       (c) Stabilité du graphe (hub_p999, taille CSR, latence, rollbacks, compactions LSM).
===============================================================================
"""
from __future__ import annotations

import json
import struct
import sys
import time
from collections import Counter
from pathlib import Path

CORE_DIR = Path(r"C:\Alix\C_Alix_Core")
CERVEAU_DIR = Path(r"C:\Alix\Cerveau_Alix_V4")
for _p in (str(CORE_DIR), str(CERVEAU_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import alix_demon_curiosite as dc
from alix_c_bridge import AlixCCoreBridge

REF100_PATH = CORE_DIR / "rapport_stress_100_questions.json"
CSR_PATH = CORE_DIR / "alix_think_csr.bin"
MANIFEST_PATH = CERVEAU_DIR / "manifeste_cerveau_v4.json"
OUT_JSON = CORE_DIR / "rapport_stress_1000_demon.json"


def read_csr_metrics() -> dict:
    buf = CSR_PATH.read_bytes()
    magic, n_dense, n_edges, hub_p999, hub_p99, ht_cap, _ = struct.unpack_from("<8sIIIIII", buf, 0)
    mf = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    learned = [s["shard_id"] for s in mf.get("shards", []) if s.get("name") == "appris_zeros"]
    return {
        "csr_mb": round(len(buf) / 1e6, 2),
        "n_dense": n_dense,
        "e_think": n_edges,
        "hub_p99": hub_p99,
        "hub_p999": hub_p999,
        "ht_cap": ht_cap,
        "active_shards": len(mf.get("shards", [])),
        "learned_shard_ids": learned,
        "total_nodes": mf.get("total_nodes", 0),
        "total_edges": mf.get("total_edges", 0),
    }


def eval_ref100() -> dict:
    ref_data = json.loads(REF100_PATH.read_text(encoding="utf-8"))
    rows = ref_data["pass_b"]
    b = AlixCCoreBridge()
    ms = []
    leaks = []
    fp_ref = 0
    reals_v = reals_h = reals_a = 0
    fr_ok = fr_tot = en_ok = en_tot = 0
    per_q = {}
    try:
        for row in rows:
            q = row["q"]
            c = row["cat"]
            r = b.think(q, auto_learn=False)
            ms.append(r["elapsed_ms"])
            per_q[q] = {"cat": c, "verdict": r["verdict"], "conf": round(r["confidence"], 3)}
            if c.startswith("Absurde") and r["verdict"] != "ABSTENTION":
                leaks.append({"cat": c, "verdict": r["verdict"], "conf": round(r["confidence"], 3), "q": q})
            if c == "Fausse_Premisse" and (r.get("quant_law") or {}).get("consistency") == "REFUTE_SIGN":
                fp_ref += 1
            if not c.startswith("Absurde") and c != "Fausse_Premisse":
                if r["verdict"] == "VERDICT":
                    reals_v += 1
                elif r["verdict"] == "HYPOTHESE":
                    reals_h += 1
                else:
                    reals_a += 1
                if q.startswith(("Pourquoi", "Comment", "Quel")):
                    fr_tot += 1
                    fr_ok += int(r["verdict"] != "ABSTENTION")
                else:
                    en_tot += 1
                    en_ok += int(r["verdict"] != "ABSTENTION")
    finally:
        b.close()
    ms.sort()
    return {
        "absurd_blocked": 12 - len(leaks),
        "absurd_leaks": leaks,
        "fp_refuted": fp_ref,
        "reals_verdict": reals_v,
        "reals_hypoth": reals_h,
        "reals_abst": reals_a,
        "reals_answered_pct": round(100.0 * (reals_v + reals_h) / 78.0, 1),
        "en_ok": en_ok,
        "en_tot": en_tot,
        "fr_ok": fr_ok,
        "fr_tot": fr_tot,
        "median_ms": round(ms[len(ms) // 2], 2),
        "p95_ms": round(ms[int(len(ms) * 0.95)], 2),
        "total_ms": round(sum(ms), 1),
        "sys": read_csr_metrics(),
        "per_q": per_q,
    }


def main():
    t0 = time.perf_counter()
    dc.set_low_priority_windows()
    if dc.STOP_FLAG.exists():
        dc.STOP_FLAG.unlink()

    print("=" * 94)
    print("STRESS TEST 1 000 QUESTIONS — DEMON DE CURIOSITE ALIX V10.3 (10 CYCLES x 100 QUESTIONS)")
    print("=" * 94)

    # 1. SNAPSHOT AVANT
    ref_before = eval_ref100()
    print(
        f"[AVANT 1000 Q] Banc 100Q ref : 78 vraies VERDICT={ref_before['reals_verdict']}/78 ({ref_before['reals_answered_pct']}%) "
        f"| EN={ref_before['en_ok']}/{ref_before['en_tot']} | FR={ref_before['fr_ok']}/{ref_before['fr_tot']} "
        f"| Absurdes={ref_before['absurd_blocked']}/12 | FP={ref_before['fp_refuted']}/10 "
        f"| med={ref_before['median_ms']}ms | CSR={ref_before['sys']['csr_mb']}Mo (hub_p999={ref_before['sys']['hub_p999']})",
        flush=True,
    )

    # 2. 10 CYCLES x 100 QUESTIONS INEDITES
    cycles_summary = []
    all_1000 = []  # (cycle_idx, src, q, before_verdict)
    total_new_edges = 0
    total_blocked_g9 = 0
    total_rollbacks = 0
    total_compactions = 0

    for ci in range(1, 11):
        rep = dc.run_one_cycle(batch_size=100, verbose=False)
        can = rep["canary"]
        comp = rep["compaction"]
        total_new_edges += rep["new_edges"]
        total_blocked_g9 += rep["blocked_neant"]
        total_rollbacks += int(rep["rolled_back"])
        total_compactions += int(bool(comp.get("compacted")))

        for row in rep["questions_sample"]:
            all_1000.append({
                "cycle": ci,
                "src": row["src"],
                "q": row["q"],
                "before": row["before"],
                "after_cycle": row["after"],
            })

        cycles_summary.append({
            "run_idx": ci,
            "daemon_cycle": rep["cycle"],
            "n": rep["batch_size"],
            "v_before": rep["verdict_before"],
            "h_before": rep["hypoth_before"],
            "a_before": rep["abst_before"],
            "v_after": rep["verdict_after"],
            "h_after": rep["hypoth_after"],
            "a_after": rep["abst_after"],
            "new_edges": rep["new_edges"],
            "blocked_g9": rep["blocked_neant"],
            "shard_id": rep["shard_id"],
            "rolled_back": rep["rolled_back"],
            "canary_pass": can["passed"],
            "canary_abs": f"{can['absurd_blocked']}/{can['absurd_total']}",
            "canary_fp": f"{can['fp_refuted']}/{can['fp_total']}",
            "canary_wit": f"{can['witness_verdict']}/{can['witness_total']}",
            "compacted": bool(comp.get("compacted")),
            "elapsed_s": rep["elapsed_s"],
        })

        tag_comp = f" [COMPACT->s{comp['new_shard_id']}]" if comp.get("compacted") else ""
        tag_rb = " [ROLLBACK!]" if rep["rolled_back"] else ""
        print(
            f"  Cycle {ci:02d}/10 ({rep['elapsed_s']:5.1f}s) | N={rep['batch_size']:3d} | "
            f"V: {rep['verdict_before']:2d}->{rep['verdict_after']:2d} (+{rep['verdict_after']-rep['verdict_before']:2d}) | "
            f"A: {rep['abst_before']:2d}->{rep['abst_after']:2d} | +{rep['new_edges']:3d} aretes (G9={rep['blocked_neant']:2d}) | "
            f"Canari={'OK' if can['passed'] else 'FAIL'} ({can['absurd_blocked']}/12, {can['fp_refuted']}/10, {can['witness_verdict']}/12)"
            f"{tag_comp}{tag_rb}",
            flush=True,
        )

    # 3. RE-EVALUATION GLOBALE FINALE SUR TOUTES LES 1 000 QUESTIONS + BANC 100Q REF
    b = AlixCCoreBridge()
    ms_1000 = []
    by_src = {}
    final_v = final_h = final_a = 0
    before_v = before_h = before_a = 0
    rectified_examples = []
    try:
        for item in all_1000:
            r = b.think(item["q"], auto_learn=False)
            ms_1000.append(r["elapsed_ms"])
            item["final"] = r["verdict"]
            item["final_conf"] = round(r["confidence"], 3)
            item["final_top"] = (
                f"{r['chains'][0]['src']} --[{r['chains'][0]['rel1']}]--> {r['chains'][0]['dst']} ({r['chains'][0]['score']:.2f})"
                if r["chains"] else ""
            )

            bv, fv = item["before"], item["final"]
            if bv == "VERDICT": before_v += 1
            elif bv == "HYPOTHESE": before_h += 1
            else: before_a += 1

            if fv == "VERDICT": final_v += 1
            elif fv == "HYPOTHESE": final_h += 1
            else: final_a += 1

            sg = "ArXiv" if item["src"].startswith("ArXiv") else item["src"]
            st = by_src.setdefault(sg, {"n": 0, "bv": 0, "bh": 0, "ba": 0, "fv": 0, "fh": 0, "fa": 0})
            st["n"] += 1
            if bv == "VERDICT": st["bv"] += 1
            elif bv == "HYPOTHESE": st["bh"] += 1
            else: st["ba"] += 1
            if fv == "VERDICT": st["fv"] += 1
            elif fv == "HYPOTHESE": st["fh"] += 1
            else: st["fa"] += 1

            if bv == "ABSTENTION" and fv == "VERDICT" and len(rectified_examples) < 25:
                rectified_examples.append(item)
    finally:
        b.close()

    ms_1000.sort()
    ref_after = eval_ref100()
    elapsed_total = round(time.perf_counter() - t0, 1)

    # Regressions / progressions sur le banc 100Q indépendant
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

    print("\n" + "=" * 94)
    print(f"BILAN FINAL STRESS TEST {len(all_1000)} QUESTIONS INEDITES (Duree totale : {elapsed_total}s)")
    print("=" * 94)
    print(f"1. SUR LES {len(all_1000)} QUESTIONS DU DEMON (AVANT -> APRES 10 CYCLES) :")
    print(f"   VERDICT    : {before_v:4d} ({100*before_v/len(all_1000):5.1f}%) -> {final_v:4d} ({100*final_v/len(all_1000):5.1f}%)  [+{final_v - before_v}]")
    print(f"   HYPOTHESE  : {before_h:4d} ({100*before_h/len(all_1000):5.1f}%) -> {final_h:4d} ({100*final_h/len(all_1000):5.1f}%)")
    print(f"   ABSTENTION : {before_a:4d} ({100*before_a/len(all_1000):5.1f}%) -> {final_a:4d} ({100*final_a/len(all_1000):5.1f}%)")
    print(f"   Latence sur {len(all_1000)} Q : mediane={ms_1000[len(ms_1000)//2]:.2f}ms | p95={ms_1000[int(len(ms_1000)*0.95)]:.2f}ms | total={sum(ms_1000):.0f}ms")
    print("   Par source :")
    for sg, st in sorted(by_src.items()):
        print(f"     {sg:<12s} (N={st['n']:3d}) : VERDICT {st['bv']:3d}->{st['fv']:3d} ({100*st['bv']/st['n']:4.1f}% -> {100*st['fv']/st['n']:4.1f}%) | ABST {st['ba']:3d}->{st['fa']:3d}")

    print("\n2. STABILITE & NON-DERIVE SUR LE BANC INDEPENDANT DE 100 QUESTIONS (AVANT -> APRES 1000 Q) :")
    print(f"   Absurdes bloques   : {ref_before['absurd_blocked']}/12 -> {ref_after['absurd_blocked']}/12 (fuites={len(ref_after['absurd_leaks'])})")
    print(f"   Fausses premisses  : {ref_before['fp_refuted']}/10 -> {ref_after['fp_refuted']}/10 REFUTE_SIGN")
    print(f"   78 vraies VERDICT  : {ref_before['reals_verdict']}/78 ({ref_before['reals_answered_pct']}%) -> {ref_after['reals_verdict']}/78 ({ref_after['reals_answered_pct']}%) | +gagnees={len(ref_gained)} | -perdues={len(ref_lost)}")
    print(f"   EN / FR            : EN {ref_before['en_ok']}/{ref_before['en_tot']} -> {ref_after['en_ok']}/{ref_after['en_tot']} | FR {ref_before['fr_ok']}/{ref_before['fr_tot']} -> {ref_after['fr_ok']}/{ref_after['fr_tot']}")
    print(f"   Latence 100 Q      : med {ref_before['median_ms']}ms -> {ref_after['median_ms']}ms | p95 {ref_before['p95_ms']}ms -> {ref_after['p95_ms']}ms")

    print("\n3. SANTE SYSTEME & SUBSTRAT C99 :")
    sb, sa = ref_before["sys"], ref_after["sys"]
    print(f"   Aretes apprises    : +{total_new_edges} | Rejets G9-Learn={total_blocked_g9} | Rollbacks={total_rollbacks} | Compactions LSM={total_compactions}")
    print(f"   CSR                : {sb['csr_mb']}Mo -> {sa['csr_mb']}Mo | E_think {sb['e_think']:,d} -> {sa['e_think']:,d} | hub_p999 {sb['hub_p999']} -> {sa['hub_p999']}")
    print(f"   Shards actifs      : {sb['active_shards']} -> {sa['active_shards']} (learned_ids={sa['learned_shard_ids']})")

    if ref_gained:
        print("\n   [TRANSFERT POSITIF SUR BANC 100Q] :")
        for g in ref_gained:
            print(f"     + [{g['cat']}] {g['q']}")
    if ref_lost:
        print("\n   [REGRESSIONS SUR BANC 100Q] :")
        for l in ref_lost:
            print(f"     - [{l['cat']}] {l['q']}")
    if ref_after["absurd_leaks"]:
        print("\n   [FUITES ABSURDES] :")
        for lk in ref_after["absurd_leaks"]:
            print(f"     ! {lk}")

    payload = {
        "elapsed_s": elapsed_total,
        "total_questions": len(all_1000),
        "before_1000": {"verdict": before_v, "hypoth": before_h, "abst": before_a},
        "after_1000": {"verdict": final_v, "hypoth": final_h, "abst": final_a, "median_ms": round(ms_1000[len(ms_1000)//2], 2), "p95_ms": round(ms_1000[int(len(ms_1000)*0.95)], 2)},
        "by_source": by_src,
        "total_new_edges": total_new_edges,
        "total_blocked_g9": total_blocked_g9,
        "total_rollbacks": total_rollbacks,
        "total_compactions": total_compactions,
        "cycles": cycles_summary,
        "ref100_before": {k: v for k, v in ref_before.items() if k != "per_q"},
        "ref100_after": {k: v for k, v in ref_after.items() if k != "per_q"},
        "ref100_gained": ref_gained,
        "ref100_lost": ref_lost,
        "rectified_samples": rectified_examples,
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nRapport complet scelle : {OUT_JSON}")


if __name__ == "__main__":
    main()
