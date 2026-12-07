#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
===============================================================================
  RUN AUTONOME 30 MINUTES — ALIX V10.8 (SQLITE WAL + TAMPON + CURIOSITÉ ORGANIQUE)
===============================================================================
  1. Snapshot AVANT (banc indépendant 100 Q + SQLite WAL + CSR + shards).
  2. Boucle autonome 30 minutes (1 800 s) en `--web-only` (16 hôtes HTTP 200) :
       - Lots de 60 questions inédites, pause 10 s entre cycles
       - Tampon SQLite WAL (`flush_threshold = 1 200` arêtes -> ~6-7 écritures CSR
         seulement sur 30 minutes, recyclage auto des slots !)
       - Frontière de curiosité organique auto-alimentée EN + FR
       - Audit différentiel hors-Canari + Porte Horus Canari + Auto-Rollback
  3. Flush final propre + Audit APRÈS complet scellé dans
     `C:\Alix\C_Alix_Core\rapport_long_30min_v108.json`.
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

import alix_curiosite_db as cdb
import alix_demon_curiosite as dc
import alix_source_web as aweb
import bench_1000_questions_demon as b1000

DURATION_SEC = 1800.0
BATCH_SIZE = 60
FLUSH_THRESHOLD = 1200
PAUSE_SEC = 10
OUT_JSON = CORE_DIR / "rapport_long_30min_v108.json"


def main():
    t_start = time.perf_counter()
    deadline = t_start + DURATION_SEC
    dc.set_low_priority_windows()
    aweb.reset_web_stats()
    if dc.STOP_FLAG.exists():
        dc.STOP_FLAG.unlink()

    print("=" * 98)
    print(f"RUN AUTONOME 30 MINUTES — ALIX V10.8 (batch={BATCH_SIZE}, flush={FLUSH_THRESHOLD} ar, pause={PAUSE_SEC}s)")
    print("=" * 98, flush=True)

    ref_before = b1000.eval_ref100()
    st_before = dc.load_state()
    print(
        f"[AVANT 30 MIN] 100Q ref : VERDICT={ref_before['reals_verdict']}/78 ({ref_before['reals_answered_pct']}%) "
        f"| EN={ref_before['en_ok']}/{ref_before['en_tot']} | FR={ref_before['fr_ok']}/{ref_before['fr_tot']} "
        f"| Abs={ref_before['absurd_blocked']}/12 | FP={ref_before['fp_refuted']}/10 | med={ref_before['median_ms']}ms "
        f"| CSR={ref_before['sys']['csr_mb']}Mo | E_think={ref_before['sys']['e_think']:,d} | SQLite={st_before.get('committed_edges',0)} ar",
        flush=True,
    )

    cycles = []
    tot_q = tot_docs = tot_staged = tot_flushed_edges = tot_flushes = tot_g9 = tot_off = tot_rb = tot_comp = 0
    by_src = {}
    off_samples = []
    frontier_used_samples = []

    ci = 0
    while time.perf_counter() < deadline and not dc.STOP_FLAG.exists():
        ci += 1
        try:
            rep = dc.run_one_cycle(
                batch_size=BATCH_SIZE,
                verbose=False,
                web_mode="web_only",
                flush_threshold=FLUSH_THRESHOLD,
                force_flush=False,
            )
        except Exception as e:
            print(f"  [WARN] Cycle {ci:02d} erreur transitoire : {type(e).__name__}: {e}", flush=True)
            time.sleep(10)
            continue

        ws = aweb.get_web_stats()
        off_r = rep.get("off_canary_rejected") or []
        can = rep.get("canary") or {}
        comp = rep.get("compaction") or {}
        fu = rep.get("frontier_used") or {}
        if (fu.get("EN") or fu.get("FR")) and len(frontier_used_samples) < 25:
            frontier_used_samples.append({"cycle": ci, **fu})

        tot_q += rep["batch_size"]
        tot_docs += rep.get("web_docs_fetched", 0)
        tot_staged += rep.get("staged_edges", 0)
        if rep.get("flushed"):
            tot_flushes += 1
            tot_flushed_edges += rep.get("new_edges", 0)
        tot_g9 += rep["blocked_neant"]
        tot_off += len(off_r)
        tot_rb += int(rep["rolled_back"])
        tot_comp += int(bool(comp.get("compacted")))
        for x in off_r:
            if len(off_samples) < 25:
                off_samples.append(x)

        for row in rep["questions_sample"]:
            src = row["src"]
            if src.startswith("Web_ArXiv"): sg = "Web_ArXiv"
            elif src.startswith("Web_StackEx"): sg = "Web_StackEx"
            elif src.startswith("Web_DOAJ"): sg = "Web_DOAJ"
            else: sg = src
            s = by_src.setdefault(sg, {"n": 0, "bv": 0})
            s["n"] += 1
            s["bv"] += int(row["before"] == "VERDICT")

        el = round(time.perf_counter() - t_start, 1)
        cycles.append({
            "run_cycle": ci, "elapsed_s": el, "cycle_s": rep["elapsed_s"],
            "n": rep["batch_size"], "docs": rep.get("web_docs_fetched", 0),
            "staged": rep.get("staged_edges", 0), "pending": rep.get("pending_buffer", 0),
            "flushed": rep.get("flushed", False), "shard_id": rep.get("shard_id"),
            "off_rej": len(off_r), "rolled_back": rep["rolled_back"],
            "compacted": bool(comp.get("compacted")), "http_429_cum": ws["http_429"],
        })

        fl_tag = (
            f" [FLUSH->s{rep['shard_id']} Canari={'OK' if can.get('passed') else 'FAIL'}]"
            if rep.get("flushed") else f" [buf={rep.get('pending_buffer',0)}/{FLUSH_THRESHOLD}]"
        )
        cp_tag = f" [COMPACT->s{comp['new_shard_id']}]" if comp.get("compacted") else ""
        if ci <= 3 or ci % 5 == 0 or rep.get("flushed") or len(off_r) > 0:
            print(
                f"  [{el:6.1f}s] C{ci:02d} ({rep['elapsed_s']:4.1f}s) | N={rep['batch_size']:2d} | docs={rep.get('web_docs_fetched',0):3d} | "
                f"+{rep.get('staged_edges',0):3d} ar | offRej={len(off_r)} | 429={ws['http_429']} (skip={ws.get('cooldown_skips',0)})"
                f"{fl_tag}{cp_tag}",
                flush=True,
            )

        rem = deadline - time.perf_counter()
        if rem > PAUSE_SEC and not dc.STOP_FLAG.exists():
            time.sleep(PAUSE_SEC)
        else:
            break

    # FLUSH FINAL PROPRE DU TAMPON RESTANT
    db = cdb.AlixCuriositeDB()
    try:
        if db.count_pending_edges() > 0:
            st = db.load_state_dict()
            fres = dc.flush_pending_to_shard(db, st, verbose=True)
            db.save_state_dict(st)
            if fres["flushed"]:
                tot_flushes += 1
                tot_flushed_edges += fres["edges"]
                tot_rb += int(fres["rolled_back"])
                tot_comp += int(bool(fres["compaction"].get("compacted")))
        f_unexp, f_tot = db.count_frontier()
        n_seen_db = db.count_seen()
        n_comm_db = db.count_committed_edges()
        n_pend_db = db.count_pending_edges()
    finally:
        db.close()

    run_s = round(time.perf_counter() - t_start, 1)
    ws_final = aweb.get_web_stats()
    ref_after = b1000.eval_ref100()
    st_after = dc.load_state()
    db_mb = round(cdb.DB_PATH.stat().st_size / 1e6, 2)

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

    q_min = round(tot_q * 60.0 / max(1.0, run_s), 1)
    q_hr = round(tot_q * 3600.0 / max(1.0, run_s), 0)
    docs_min = round(tot_docs * 60.0 / max(1.0, run_s), 1)
    edges_min = round(tot_flushed_edges * 60.0 / max(1.0, run_s), 1)

    print("\n" + "=" * 98)
    print(f"BILAN FINAL RUN AUTONOME 30 MIN V10.8 ({run_s}s = {run_s/60:.1f} min | {ci} cycles | {tot_q:,d} questions inedites)")
    print("=" * 98)
    print("1. VOLUME & DEBIT SOUTENU :")
    print(f"   Questions inedites : {tot_q:,d}  =>  {q_min} Q/min (~{q_hr:,.0f} Q/h)")
    print(f"   Documents web lus  : {tot_docs:,d} resumes peer-reviewed  =>  {docs_min} docs/min")
    print(f"   Aretes gravees     : +{tot_flushed_edges:,d} (en {tot_flushes} flushes seulement !)  =>  +{edges_min} ar/min")
    print(f"   Gardes actives     : G9={tot_g9} | Audit hors-Canari={tot_off} rejetees | Rollbacks={tot_rb} | Compactions={tot_comp}")
    print(f"   Telemetrie HTTP    : req={ws_final['requests']} | 200_OK={ws_final['http_200']} ({100*ws_final['http_200']/max(1,ws_final['requests']):.1f}%) | 429={ws_final['http_429']} | skip={ws_final.get('cooldown_skips',0)} | err={ws_final['errors']}")
    print("   Repartition par source :")
    for sg, s in sorted(by_src.items()):
        print(f"     {sg:<14s} : N={s['n']:4d} (deja VERDICT avant={s['bv']:3d} soit {100*s['bv']/max(1,s['n']):4.1f}%)")

    print("\n2. STABILITE & TRANSFERT SUR EXAMEN TEMOIN 100 Q (AVANT -> APRES 30 MIN) :")
    print(f"   Absurdes / FP      : {ref_before['absurd_blocked']}/12 -> {ref_after['absurd_blocked']}/12 (0 fuite={len(ref_after['absurd_leaks'])==0}) | FP {ref_before['fp_refuted']}/10 -> {ref_after['fp_refuted']}/10")
    print(f"   78 vraies VERDICT  : {ref_before['reals_verdict']}/78 ({ref_before['reals_answered_pct']}%) -> {ref_after['reals_verdict']}/78 ({ref_after['reals_answered_pct']}%) | +{len(ref_gained)} / -{len(ref_lost)}")
    print(f"   EN / FR            : EN {ref_before['en_ok']}/{ref_before['en_tot']} -> {ref_after['en_ok']}/{ref_after['en_tot']} | FR {ref_before['fr_ok']}/{ref_before['fr_tot']} -> {ref_after['fr_ok']}/{ref_after['fr_tot']}")
    print(f"   Latence 100 Q      : med {ref_before['median_ms']}ms -> {ref_after['median_ms']}ms | p95 {ref_before['p95_ms']}ms -> {ref_after['p95_ms']}ms")

    print("\n3. SANTE LONG-HORIZON (SQLITE WAL + SHARDS + FRONTIERE ORGANIQUE) :")
    sb, sa = ref_before["sys"], ref_after["sys"]
    print(f"   CSR                : {sb['csr_mb']} -> {sa['csr_mb']} Mo | E_think {sb['e_think']:,d} -> {sa['e_think']:,d} | hub_p999 {sb['hub_p999']} -> {sa['hub_p999']}")
    print(f"   Shards actifs      : {sb['active_shards']} -> {sa['active_shards']} (learned_ids={sa['learned_shard_ids']})")
    print(f"   SQLite WAL         : {db_mb} Mo | {n_comm_db:,d} aretes commitees | {n_pend_db} en tampon | {n_seen_db:,d}/{st_after['total_questions_tested']:,d} Q 100% uniques")
    print(f"   Frontiere organique: {f_unexp:,d} pistes neuves en file / {f_tot:,d} concepts decouverts")

    if ref_gained:
        print("\n   [TRANSFERT POSITIF 100Q] :")
        for g in ref_gained:
            print(f"     + [{g['cat']}] {g['q']}")
    if ref_lost:
        print("\n   [REGRESSIONS 100Q] :")
        for l in ref_lost:
            print(f"     - [{l['cat']}] {l['q']}")
    if off_samples:
        print(f"\n   [ECHANTILLON REJETS HORS-CANARI ({tot_off} total)] :")
        for x in off_samples[:8]:
            print(f"     x {x['edge']} ({x['reason']})")

    payload = {
        "duration_s": run_s,
        "cycles": ci,
        "total_questions": tot_q,
        "q_per_min": q_min,
        "q_per_hour": q_hr,
        "docs_fetched": tot_docs,
        "docs_per_min": docs_min,
        "staged_edges": tot_staged,
        "flushed_edges": tot_flushed_edges,
        "flushes": tot_flushes,
        "edges_per_min": edges_min,
        "blocked_g9": tot_g9,
        "off_canary_rejected": tot_off,
        "off_canary_samples": off_samples,
        "rollbacks": tot_rb,
        "compactions": tot_comp,
        "http_stats": ws_final,
        "by_source": by_src,
        "frontier_used_samples": frontier_used_samples,
        "frontier_counts": {"unexplored": f_unexp, "total": f_tot},
        "sqlite_mb": db_mb,
        "sqlite_committed": n_comm_db,
        "sqlite_seen": n_seen_db,
        "ref100_before": {k: v for k, v in ref_before.items() if k != "per_q"},
        "ref100_after": {k: v for k, v in ref_after.items() if k != "per_q"},
        "ref100_gained": ref_gained,
        "ref100_lost": ref_lost,
        "cycles_detail": cycles,
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nRapport scelle : {OUT_JSON}")


if __name__ == "__main__":
    main()
