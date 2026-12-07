#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Run autonome propre V10.9 (20 minutes, SVO strict 2-canaux, zéro fallback IMPLIQUE,
filtre DOAJ EN/FR, espacement ArXiv 3.0s) suivi d'un Audit Qualité Réel NON FILTRÉ
uniquement sur les nouveaux shards créés pendant le run + Banc 100 Q + Banc hostile 9/9 !
"""
from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys
import time
from collections import Counter

CORE_DIR = pathlib.Path(r"C:\Alix\C_Alix_Core")
CERVEAU_DIR = pathlib.Path(r"C:\Alix\Cerveau_Alix_V4")
for p in (str(CORE_DIR), str(CERVEAU_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

import alix_boucle_zeros as abz
import alix_curiosite_db as cdb
import alix_demon_curiosite as dc
import alix_source_web as aweb
import bench_1000_questions_demon as b1000

DURATION_S = 1200.0  # 20 minutes nettes
BATCH_SIZE = 60
FLUSH_THRESHOLD = 250  # V10.9 est ~5x plus sélectif : ~250 vraies arêtes SVO par shard consolidé
REPORT_PATH = CORE_DIR / "rapport_long_v109.json"


def _snap_sys() -> dict:
    csr_p = CORE_DIR / "alix_think_csr.bin"
    db_p = CORE_DIR / "alix_curiosite.db"
    mf = json.loads((CERVEAU_DIR / "manifeste_cerveau_v4.json").read_text(encoding="utf-8"))
    db = cdb.AlixCuriositeDB()
    try:
        comm = db.count_committed_edges()
        pend = db.count_pending_edges()
        seen = db.count_seen()
        f_unexp, f_tot = db.count_frontier()
    finally:
        db.close()
    return {
        "csr_mb": round(csr_p.stat().st_size / (1024 * 1024), 2) if csr_p.exists() else 0.0,
        "db_mb": round(db_p.stat().st_size / (1024 * 1024), 2) if db_p.exists() else 0.0,
        "manifest_shards": [int(s["shard_id"]) for s in mf["shards"]],
        "sqlite_committed": comm,
        "sqlite_pending": pend,
        "sqlite_seen_unique": seen,
        "frontier_unexplored": f_unexp,
        "frontier_total": f_tot,
    }


def main():
    t_start = time.perf_counter()
    aweb.reset_web_stats()

    print("=" * 96)
    print(f"ALIX V10.9 — RUN AUTONOME PROPRE SVO STRICT ({int(DURATION_S // 60)} MIN | batch={BATCH_SIZE} | flush={FLUSH_THRESHOLD})")
    print("=" * 96)

    sys_before = _snap_sys()
    ref_before = b1000.eval_ref100()
    print(
        f"AVANT : Ref100 VERDICT={ref_before['reals_verdict']}/78 | "
        f"Abs={ref_before['absurd_blocked']}/12 | FP={ref_before['fp_refuted']}/10 | med={ref_before['median_ms']}ms"
    )
    print(f"SYS AVANT : {sys_before}")

    cycles_log = []
    new_shard_ids = []
    errors = 0
    rollbacks = 0
    compactions = 0
    flushes = 0
    total_q = 0
    total_staged = 0
    total_docs = 0
    total_g9 = 0
    total_hc_rej = 0
    src_totals = Counter()

    idx = 0
    while (time.perf_counter() - t_start) < DURATION_S:
        idx += 1
        elapsed = time.perf_counter() - t_start
        rem = DURATION_S - elapsed
        if rem < 25:
            break
        try:
            rep = dc.run_one_cycle(
                batch_size=BATCH_SIZE,
                verbose=False,
                web_mode="web_only",
                flush_threshold=FLUSH_THRESHOLD,
                force_flush=False,
            )
            total_q += rep["batch_size"]
            total_staged += rep["staged_edges"]
            total_docs += rep["web_docs_fetched"]
            total_g9 += rep["blocked_neant"]
            total_hc_rej += len(rep.get("off_canary_rejected", []))
            for k, v in rep["sources"].items():
                src_totals[k] += v
            if rep["flushed"]:
                flushes += 1
                if rep["rolled_back"]:
                    rollbacks += 1
                elif rep["shard_id"] is not None:
                    new_shard_ids.append(int(rep["shard_id"]))
                if (rep.get("compaction") or {}).get("compacted"):
                    compactions += 1
                    new_shard_ids.append(int(rep["compaction"]["new_shard_id"]))

            ws = aweb.get_web_stats()
            qa = rep.get("quality_audit") or {}
            qa_tag = ""
            if qa and qa.get("total_edges", 0) > 0:
                qa_tag = f" | QA: {qa['rel_pct']} sym={qa['symmetry_pct']}%"
            fl_tag = (
                f"FLUSH->s{rep['shard_id']} ({'OK' if not rep['rolled_back'] else 'ROLLBACK'})"
                if rep["flushed"]
                else f"buf={rep['pending_buffer']}/{FLUSH_THRESHOLD}"
            )
            print(
                f"  [#{idx:02d} t={time.perf_counter()-t_start:6.1f}s] {rep['batch_size']:2d}Q "
                f"docs={rep['web_docs_fetched']:3d} +{rep['staged_edges']:3d}ar {fl_tag:<22s} "
                f"200={ws['http_200']}/{ws['requests']} 429={ws['http_429']}{qa_tag}",
                flush=True,
            )
            cycles_log.append({
                "idx": idx,
                "t_s": round(time.perf_counter() - t_start, 1),
                "elapsed_s": rep["elapsed_s"],
                "q": rep["batch_size"],
                "docs": rep["web_docs_fetched"],
                "staged": rep["staged_edges"],
                "pending": rep["pending_buffer"],
                "flushed": rep["flushed"],
                "shard_id": rep["shard_id"],
                "rolled_back": rep["rolled_back"],
                "frontier": rep["frontier_used"],
                "qa": qa if qa else None,
            })
        except Exception as e:
            errors += 1
            print(f"  [#{idx:02d} ERR] {type(e).__name__}: {e}", flush=True)
            time.sleep(2.0)

    # Flush final du tampon restant
    db = cdb.AlixCuriositeDB()
    final_flush = None
    try:
        if db.count_pending_edges() > 0:
            st = db.load_state_dict()
            final_flush = dc.flush_pending_to_shard(db, st, verbose=True)
            db.save_state_dict(st)
            flushes += 1
            if final_flush["rolled_back"]:
                rollbacks += 1
            elif final_flush["shard_id"] is not None:
                new_shard_ids.append(int(final_flush["shard_id"]))
            if (final_flush.get("compaction") or {}).get("compacted"):
                compactions += 1
                new_shard_ids.append(int(final_flush["compaction"]["new_shard_id"]))
    finally:
        db.close()

    total_dt = time.perf_counter() - t_start
    ws_final = aweb.get_web_stats()
    sys_after = _snap_sys()
    ref_after = b1000.eval_ref100()

    # AUDIT QUALITÉ RÉEL 100% NON FILTRÉ UNIQUEMENT SUR LES NOUVEAUX SHARDS V10.9 !
    unique_new_sids = sorted(set(new_shard_ids))
    db = cdb.AlixCuriositeDB()
    try:
        qa_run = db.quality_audit(shard_ids=unique_new_sids, sample_size=30, seed=42, rel_names=abz.REL_NAMES)
    finally:
        db.close()

    # Lancer aussi test_hostile_v107.py pour verifier le 9/9 apres cooldown ArXiv
    p_host = subprocess.run(
        [sys.executable, str(CORE_DIR / "test_hostile_v107.py")],
        capture_output=True, text=True,
    )
    hostile_ok = (p_host.returncode == 0)
    hostile_tail = "\n".join(p_host.stdout.strip().splitlines()[-14:])

    summary = {
        "duration_s": round(total_dt, 1),
        "cycles": len(cycles_log),
        "total_questions": total_q,
        "q_per_min": round(total_q / max(1.0, total_dt / 60.0), 1),
        "total_docs": total_docs,
        "total_staged_edges": total_staged,
        "net_committed_delta": sys_after["sqlite_committed"] - sys_before["sqlite_committed"],
        "new_shard_ids": unique_new_sids,
        "flushes": flushes,
        "compactions": compactions,
        "rollbacks": rollbacks,
        "errors": errors,
        "blocked_g9": total_g9,
        "off_canary_rejected": total_hc_rej,
        "sources": dict(src_totals),
        "web_stats": ws_final,
        "sys_before": sys_before,
        "sys_after": sys_after,
        "ref100_before": ref_before,
        "ref100_after": ref_after,
        "quality_audit_v109_new_shards": qa_run,
        "hostile_v107_passed": hostile_ok,
        "hostile_v107_summary": hostile_tail,
        "cycles_log": cycles_log,
    }
    REPORT_PATH.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    print("\n" + "=" * 96)
    print(f"BILAN RUN PROPRE V10.9 ({total_dt/60:.1f} min | {len(cycles_log)} cycles | {total_q} Q | +{summary['net_committed_delta']} aretes)")
    print("=" * 96)
    print(f"  HTTP 200   : {ws_final['http_200']}/{ws_final['requests']} ({100.0*ws_final['http_200']/max(1,ws_final['requests']):.1f}%) | 429={ws_final['http_429']} | err={ws_final['errors']}")
    print(f"  Ref100     : VERDICT {ref_before['reals_verdict']}->{ref_after['reals_verdict']}/78 | Abs {ref_after['absurd_blocked']}/12 | FP {ref_after['fp_refuted']}/10 | med={ref_after['median_ms']}ms")
    print(f"  Hostile    : {'9/9 PASS' if hostile_ok else 'CHECK LOGS'}")
    print(f"  AUDIT V10.9 (shards {unique_new_sids}, N={qa_run['total_edges']} aretes) :")
    print(f"    Relations : {qa_run['rel_pct']} {qa_run['rel_counts']}")
    print(f"    Symetrie  : {qa_run['symmetry_pct']}% | Top 10 : {qa_run['top_nodes']}")
    print(f"\n  ECHANTILLON 100% ALEATOIRE (seed=42, {len(qa_run['random_sample'])} aretes brutes V10.9) :")
    for i, ex in enumerate(qa_run["random_sample"], 1):
        print(f"   {i:2d}. [s{ex['shard_id']}] {ex['edge']:<46s} (cnt={ex['cnt']}) | {ex['prov'][:80]}")
    print(f"\nRapport scelle : {REPORT_PATH}")


if __name__ == "__main__":
    main()
