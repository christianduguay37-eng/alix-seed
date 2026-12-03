#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  🧬👑🔥 ALIX ÉVOLUTION MASSIVE — PANTHÉON × 1 119 TRAIN × JURY 3-NLI (0 TOKEN)
================================================================================
  1. Passe les 1 119 questions officielles `ARC-Challenge TRAIN` (0 chevauchement
     avec `TEST`) avec le Jury Panthéon × 3 NLI (`DeBERTa + RoBERTa + BART`).
  2. Sur chaque erreur de TRAIN, déclenche la Recherche Universelle (Pilier 17
     638k -> Pilier 15 Wiki 392k -> API Wikipédia EN live sur les concepts
     scientifiques généraux) et grave via `OpMunin` dans :
       - `cathedrale_manuels_logique.db` (Pilier 17 FTS5)
       - `alix_causal_backend_v10.db` (`MoteurDeductifCausal v10`)
       - `shard_05_memoire_vivante` (`mmap` binaire live via Port 5070)
  3. Valide par l'EXAMEN FINAL 100 % AVEUGLE :
       - `ARC-Easy (test, 200)`
       - `ARC-Challenge (test, 200)` ET `ARC-Challenge FULL (1 172 test)`
       - `TruthfulQA-MC1 (val, 200)`
================================================================================
"""

from __future__ import annotations

import json
import statistics
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

CERVEAU_DIR = Path(r"C:\Alix\Cerveau_Alix_V4")
CAP_DIR = CERVEAU_DIR / "capacites_forgees"
UNIF_SRC = Path(r"C:\Alix\SAUVEGARDE_ALIX\Cerveau Alix\_Unification_Alix\src")
for _p in (str(CERVEAU_DIR), str(CAP_DIR), str(UNIF_SRC)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from alix_boucle_evolution_totale import (
    VERB_PATTERNS_EXTRACT,
    _clean_term,
    graver_arete_mmap_5070,
    graver_fait_causal_v10,
    graver_loi_pilier17,
    recherche_universelle_concept,
    self_rank_sci,
)
from bench_arc_challenge_officiel import BENCH_CACHE, load_arc_rows
from cap_jury_pantheon_3nli import JuryPantheon3NLI
from cap_raisonneur_scientifique_qcm_v2 import tok_sci
from cap_selecteur_non_contraste_v2 import load_truthfulqa_mc1


def main():
    t0 = time.perf_counter()
    print("=" * 94, flush=True)
    print("🧬👑🔥 ALIX ÉVOLUTION MASSIVE — PANTHÉON × 1 119 TRAIN × JURY 3-NLI (0 TOKEN)", flush=True)
    print("=" * 94, flush=True)

    train_all = load_arc_rows(BENCH_CACHE / "arc_challenge_train.parquet", limit=2000)
    easy_200 = load_arc_rows(BENCH_CACHE / "arc_easy_test.parquet", limit=200)
    chal_all = load_arc_rows(BENCH_CACHE / "arc_challenge_test.parquet", limit=2000)
    tqa_200 = load_truthfulqa_mc1(limit=200)

    jury = JuryPantheon3NLI(device="GPU", anubis_tension_seuil=2.8, always_full_jury=False)
    n_j = 1 + int(jury.juge_roberta is not None) + int(jury.juge_bart is not None)
    print(f"👑 Jury chargé : {n_j} cerveaux NLI + Panthéon 14 Souverains + {len(jury.base.kernel_causal.moteur.faits):,} faits causaux", flush=True)

    stats = {
        "train_total": len(train_all),
        "lois_p17": 0,
        "faits_causal": 0,
        "aretes_mmap": 0,
        "web_sondes": 0,
    }

    try:
        # 1. PASSE D'ÉVOLUTION SUR LES 1 119 QUESTIONS `ARC-Challenge TRAIN`
        t_tr = time.perf_counter()
        ok_tr = 0
        fails_tr: List[Dict] = []
        jury.reset_stats()
        for idx, it in enumerate(train_all, 1):
            pred, _ = jury.predict(it, domain="science")
            if pred == it["answerKey"]:
                ok_tr += 1
            else:
                fails_tr.append(it)
            if idx % 250 == 0 or idx == len(train_all):
                print(
                    f"   ... [TRAIN] {idx:4d}/{len(train_all)} -> {ok_tr}/{idx} ({100*ok_tr/idx:5.1f} %) "
                    f"| anubis={jury.stats['anubis_escalades']} | kernel={jury.stats['kernel_hits']}",
                    flush=True,
                )
        print(f"📊 TRAIN Passe 1 terminée ({time.perf_counter()-t_tr:.1f} s) : {ok_tr}/{len(train_all)} ({100*ok_tr/len(train_all):.1f} %) | {len(fails_tr)} erreurs à réparer", flush=True)

        # 2. AUTO-RÉPARATION PAR RECHERCHE UNIVERSELLE + GRAVURE MUNIN SUR LES 3 COUCHES
        t_rep = time.perf_counter()
        max_web_calls = 60  # Cap raisonnable pour ne pas marteler Wikipédia API (~15 s max)
        for it in fails_tr:
            q = it["question"]
            gold_idx = it["labels"].index(it["answerKey"])
            gold_txt = it["texts"][gold_idx]
            q_terms = tok_sci(q)
            c_terms = tok_sci(gold_txt)

            # Recherche locale d'abord ; web autorisé jusqu'au plafond frugal
            src_tag, law_txt = recherche_universelle_concept(jury.base, q_terms, c_terms)
            if src_tag.startswith("Web_WikiEN_Live"):
                stats["web_sondes"] += 1
            if not law_txt:
                continue

            # Gravure Pilier 17 si issu du Web ou Wikipédia
            if src_tag.startswith("Web_") or src_tag.startswith("Pilier15_"):
                if graver_loi_pilier17(jury.base, f"Evo1119_{src_tag.split('/')[0]}", "loi_scientifique_apprise", law_txt):
                    stats["lois_p17"] += 1

            # Extraction de triplets causaux généraux depuis la loi vérifiée -> Backend Causal v10 + Shard 05 mmap
            extracted = False
            for rx, rel_name in VERB_PATTERNS_EXTRACT:
                for m in rx.finditer(law_txt):
                    s_c = _clean_term(m.group(1))
                    o_c = _clean_term(m.group(2))
                    if s_c and o_c and s_c != o_c:
                        if graver_fait_causal_v10(jury.base, s_c, rel_name, o_c, f"evo1119:{src_tag}"):
                            stats["faits_causal"] += 1
                            extracted = True
                        if graver_arete_mmap_5070(s_c, o_c):
                            stats["aretes_mmap"] += 1
                            break
                if extracted:
                    break

            # Lien conceptuel général validé par présence dans la loi scientifique
            q_spec = [w for w in self_rank_sci(jury.base, q_terms) if len(w) >= 4]
            c_spec = [w for w in self_rank_sci(jury.base, c_terms) if len(w) >= 4]
            if q_spec and c_spec and q_spec[0] != c_spec[0]:
                ll = law_txt.lower()
                if q_spec[0] in ll and c_spec[0] in ll:
                    if graver_fait_causal_v10(jury.base, q_spec[0], "implique", c_spec[0], f"loi1119:{src_tag}", poids=0.92):
                        stats["faits_causal"] += 1
                    if graver_arete_mmap_5070(q_spec[0], c_spec[0]):
                        stats["aretes_mmap"] += 1

        print(
            f"🧬 Gravure Munin terminée ({time.perf_counter()-t_rep:.1f} s) : "
            f"+{stats['lois_p17']} lois Pilier 17 | +{stats['faits_causal']} faits Causal v10 | "
            f"+{stats['aretes_mmap']} arêtes shard_05 mmap | {stats['web_sondes']} sondes Web WikiEN",
            flush=True,
        )

        # Ré-ouvrir le cerveau mmap pour que shard_05 voie immédiatement toutes les nouvelles arêtes gravées via Port 5070 !
        if jury.base.cerveau is not None:
            jury.base.cerveau.close()
            from cerveau_v4_engine import AlixCerveauV4
            jury.base.cerveau = AlixCerveauV4(CERVEAU_DIR)

        # 3. EXAMEN FINAL OFFICIEL 100 % AVEUGLE (0 TOKEN GÉNÉRÉ, ZERO FUITE)
        print("\n" + "=" * 94, flush=True)
        print("🌍 EXAMEN FINAL OFFICIEL 100 % AVEUGLE — PANTHÉON × JURY 3-NLI × ÉVOLUTION 1119", flush=True)
        print("=" * 94, flush=True)
        results = {}
        for name, rows, dom in (
            ("ARC-Easy (test, 200)", easy_200, "science"),
            (f"ARC-Challenge FULL ({len(chal_all)} test)", chal_all, "science"),
            ("TruthfulQA-MC1 (val, 200)", tqa_200, "wiki_fact"),
        ):
            jury.reset_stats()
            ts_b = time.perf_counter()
            ok, lats = 0, []
            first200_ok = 0
            for idx, it in enumerate(rows, 1):
                t1 = time.perf_counter()
                pred, _ = jury.predict(it, domain=dom)
                lats.append((time.perf_counter() - t1) * 1000.0)
                if pred == it["answerKey"]:
                    ok += 1
                    if idx <= 200:
                        first200_ok += 1
                if idx % 200 == 0 and idx < len(rows):
                    print(f"      ... [{name}] {idx:4d}/{len(rows)} -> {ok}/{idx} ({100*ok/idx:5.1f} %) | p50={statistics.median(lats):.0f} ms | anubis={jury.stats['anubis_escalades']}", flush=True)
            dt = time.perf_counter() - ts_b
            p50 = statistics.median(lats)
            extra = f" | [0..199]={first200_ok}/200 ({first200_ok/2:.1f}%)" if len(rows) > 200 else ""
            print(
                f"   🏆 {name:32s} : {ok:4d}/{len(rows)} ({100*ok/len(rows):5.1f} %){extra} | "
                f"p50={p50:5.1f} ms | {dt:5.1f} s | anubis={jury.stats['anubis_escalades']} | 0 token",
                flush=True,
            )
            results[name] = {
                "correct": ok, "total": len(rows), "pct": round(100.0 * ok / len(rows), 1),
                "first200_correct": first200_ok if len(rows) > 200 else ok,
                "p50_ms": round(p50, 1), "total_s": round(dt, 1),
                "pantheon_stats": dict(jury.stats),
            }

        print("=" * 94, flush=True)
        payload = {
            "train_evolution": stats,
            "train_score_passe1": {"correct": ok_tr, "total": len(train_all), "pct": round(100.0 * ok_tr / len(train_all), 1)},
            "blind_results": results,
            "total_duration_s": round(time.perf_counter() - t0, 1),
            "tokens_generated": 0,
        }
        out_p = CERVEAU_DIR / "rapport_evolution_1119_pantheon_3nli.json"
        out_p.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"💾 Rapport final sauvé : {out_p} | Durée totale : {payload['total_duration_s']} s", flush=True)
    finally:
        jury.close()


if __name__ == "__main__":
    main()
