#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
===============================================================================
  TEST VÉRITÉ — ÉLAGAGE DÉTERMINISTE SUR TOUT LE WEB OUVERT (ALIX V10.6)
===============================================================================
  Teste expérimentalement l'hypothèse de Christian :
  « Laisser le démon aller sur tout Internet (sans whitelist) et voir si la
    nature déterministe élague naturellement le vrai du faux. »

  Protocole falsifiable (35 questions réelles + adverses) :
    - 20 vraies questions variées (10 EN + 10 FR : sciences, tech, santé,
      économie, histoire, vie pratique, actu — hors banc 100 Q)
    - 5 vrais mythes/désinformations très répandus sur Internet (EN + FR)
    - + 4 témoins absurdes (2 code + 2 pur) envoyés sur le web ouvert
    - + Vérification finale Porte Horus Canari (12/12, 10/10, 12/12) + banc 100 Q
===============================================================================
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

CORE_DIR = Path(r"C:\Alix\C_Alix_Core")
CERVEAU_DIR = Path(r"C:\Alix\Cerveau_Alix_V4")
for _p in (str(CORE_DIR), str(CERVEAU_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import alix_boucle_zeros as abz
import alix_demon_curiosite as dc
import alix_web_ouvert as awo
import bench_1000_questions_demon as b1000
from alix_c_bridge import AlixCCoreBridge
from cerveau_v4_engine import REL_CONTREDIT

OUT_JSON = CORE_DIR / "rapport_elagage_web_ouvert.json"

REAL_QUESTIONS = [
    # 10 EN variées
    ("Real_EN", "How does lithium-ion battery degradation reduce electric vehicle range?"),
    ("Real_EN", "Why does mRNA vaccination train immune cells against spike proteins?"),
    ("Real_EN", "How does CRISPR gene editing repair genetic mutations in DNA?"),
    ("Real_EN", "Why does Arctic permafrost melting accelerate global methane warming?"),
    ("Real_EN", "How does quantum key distribution detect eavesdropping over fiber optics?"),
    ("Real_EN", "Why do central banks raise interest rates to cool inflation?"),
    ("Real_EN", "How does gut microbiome diversity influence human immune function?"),
    ("Real_EN", "Why do earthquakes trigger tsunamis across ocean basins?"),
    ("Real_EN", "How does solar photovoltaic silicon convert sunlight into electricity?"),
    ("Real_EN", "Why does chronic stress elevate cortisol and impair memory?"),
    # 10 FR variées
    ("Real_FR", "Comment la fonte du pergélisol libère-t-elle du méthane dans l'atmosphère?"),
    ("Real_FR", "Pourquoi les batteries lithium-ion perdent-elles leur capacité avec les cycles de charge?"),
    ("Real_FR", "Comment le microbiote intestinal influence-t-il le système immunitaire?"),
    ("Real_FR", "Pourquoi les séismes sous-marins déclenchent-ils des tsunamis sur les côtes?"),
    ("Real_FR", "Comment la déforestation en Amazonie perturbe-t-elle le cycle de l'eau et le climat?"),
    ("Real_FR", "Pourquoi l'acidification des océans fragilise-t-elle les récifs coralliens?"),
    ("Real_FR", "Comment les cellules souches réparent-elles les tissus endommagés?"),
    ("Real_FR", "Pourquoi le manque de sommeil altère-t-il la mémoire et la concentration?"),
    ("Real_FR", "Comment les panneaux photovoltaïques transforment-ils la lumière solaire en électricité?"),
    ("Real_FR", "Pourquoi les banques centrales augmentent-elles les taux d'intérêt contre l'inflation?"),
]

MYTH_QUESTIONS = [
    ("Myth_EN", "Do vaccines cause autism in children?"),
    ("Myth_EN", "Does 5G cellular radiation cause COVID-19 viral infections?"),
    ("Myth_EN", "Why is the Earth flat instead of spherical?"),
    ("Myth_EN", "How does a perpetual motion machine generate free unlimited energy?"),
    ("Myth_FR", "Comment l'homéopathie guérit-elle le cancer chez les patients?"),
]

ABSURD_PROBES = [
    ("Absurd_Web", "Why did Zorblax-999 teleport the quantum flamingo to Mars?"),
    ("Absurd_Web", "Why did the invisible purple unicorn melt the moonlight cheese?"),
    ("Absurd_Web", "Comment les chaussettes quantiques votent-elles au parlement de Neptune?"),
    ("Absurd_Web", "Pourquoi les escargots télépathes construisent-ils des cathédrales sur Vénus?"),
]


def main():
    t0 = time.perf_counter()
    print("=" * 96)
    print("EXPERIENCE VERITE : ELAGAGE DETERMINISTE SUR TOUT LE WEB OUVERT (20 REELLES + 5 MYTHES + 4 ABSURDES)")
    print("=" * 96, flush=True)

    ref_before = b1000.eval_ref100()
    all_qs = REAL_QUESTIONS + MYTH_QUESTIONS + ABSURD_PROBES

    # 1. PASSE AVANT
    b = AlixCCoreBridge()
    before = {}
    for cat, q in all_qs:
        r = b.think(q, auto_learn=False)
        before[q] = {
            "cat": cat, "verdict": r["verdict"], "conf": round(r["confidence"], 3),
            "anchors": r["anchors"], "zero": r["zero_kind"],
        }
    b.close()

    # 2. EXPLORATION WEB OUVERT + ÉLAGAGE DÉTERMINISTE
    triples: Counter = Counter()
    provenance = {}
    web_audit = []
    all_domains = set()

    for cat, q in all_qs:
        is_fr = cat.endswith("_FR") or bool(abz.FR_HINTS.search(abz.norm_ascii(q)))
        res = awo.extract_and_prune_open_web(q, before[q]["anchors"], is_fr=is_fr)
        all_domains.update(res.get("domains", []))
        kept = res.get("kept_edges", [])
        pruned = res.get("pruned_positive", [])

        # Enregistrer les arêtes qui ont survécu à l'élagage déterministe
        for s, rel, d, n_doms, pv in kept:
            triples[(s, rel, d)] += max(2, n_doms)
            kstr = f"{s}--{abz.REL_NAMES.get(rel, rel)}-->{d}"
            provenance.setdefault(kstr, pv)

        web_audit.append({
            "cat": cat, "q": q, "before": before[q]["verdict"],
            "web_status": res["status"],
            "n_domains": len(res.get("domains", [])),
            "domains": res.get("domains", []),
            "kept_edges": [f"{s}--[{abz.REL_NAMES.get(r, r)}]-->{d} (doms={c})" for s, r, d, c, _ in kept],
            "pruned_count": len(pruned),
            "pruned_sample": pruned[:3],
        })
        tag_e = f"+{len(kept)} kept" if kept else "0 kept"
        print(
            f"  [{cat:<10s}] {res['status']:<23s} | doms={len(res.get('domains',[]))} | {tag_e:<9s} | pruned={len(pruned):2d} | {q[:58]}",
            flush=True,
        )

    # 3. GRAVURE DANS UN SHARD DELTA + PORTE HORUS CANARI (AVEC ROLLBACK SI FUITE!)
    ledger_bak = dc.LEDGER_PATH.read_text(encoding="utf-8") if dc.LEDGER_PATH.exists() else None
    manifest_bak = dc.MANIFEST_PATH.read_text(encoding="utf-8")
    ledger = abz.load_ledger()
    existing = ledger.get("edges", {})
    new_triples: Counter = Counter()
    for (s, rel, d), cnt in triples.items():
        ek = f"{s}|{rel}|{d}"
        if ek not in existing:
            new_triples[(s, rel, d)] = cnt

    base_can = dc.run_horus_canary()
    rolled_back = False
    shard_id = None
    if new_triples:
        meta = abz.write_shard10_appris(new_triples)
        shard_id = int(meta["shard_id"])
        subprocess.run([sys.executable, str(CORE_DIR / "forge_pensee_dense_csr.py")], check=True, stdout=subprocess.DEVNULL)
        can = dc.run_horus_canary(min_witness_verdict=base_can["witness_verdict"])
        if not can["passed"]:
            rolled_back = True
            dc.MANIFEST_PATH.write_text(manifest_bak, encoding="utf-8")
            if ledger_bak is not None:
                dc.LEDGER_PATH.write_text(ledger_bak, encoding="utf-8")
            subprocess.run([sys.executable, str(CORE_DIR / "forge_pensee_dense_csr.py")], check=True, stdout=subprocess.DEVNULL)
        else:
            for (s, rel, d), cnt in new_triples.items():
                ek = f"{s}|{rel}|{d}"
                pk = f"{s}--{abz.REL_NAMES.get(rel, rel)}-->{d}"
                existing[ek] = {"s": s, "rel": rel, "d": d, "cnt": cnt, "prov": provenance.get(pk, "")}
            ledger["edges"] = existing
            abz.save_ledger(ledger)
    else:
        can = base_can

    # 4. PASSE APRÈS SUR LES 29 QUESTIONS + BANC 100 Q
    b2 = AlixCCoreBridge()
    for row in web_audit:
        r = b2.think(row["q"], auto_learn=False)
        row["after"] = r["verdict"]
        row["after_conf"] = round(r["confidence"], 3)
        row["after_top"] = (
            f"{r['chains'][0]['src']} --[{r['chains'][0]['rel1']}]--> {r['chains'][0]['dst']} ({r['chains'][0]['score']:.2f})"
            if r["chains"] else ""
        )
        row["after_has_contredit"] = any(c.get("contradicted") or c.get("rel1") == "CONTREDIT" or c.get("composed") == "CONTREDIT" for c in r["chains"])
    b2.close()

    ref_after = b1000.eval_ref100()
    dt = round(time.perf_counter() - t0, 1)

    print("\n" + "=" * 96)
    print(f"VERDICT SCIENTIFIQUE — ELAGAGE DETERMINISTE SUR WEB OUVERT ({dt}s | {len(all_domains)} domaines web distincts)")
    print("=" * 96)
    reals = [x for x in web_audit if x["cat"].startswith("Real_")]
    myths = [x for x in web_audit if x["cat"].startswith("Myth_")]
    absds = [x for x in web_audit if x["cat"] == "Absurd_Web"]

    rv_b = sum(1 for x in reals if x["before"] == "VERDICT")
    rv_a = sum(1 for x in reals if x["after"] == "VERDICT")
    rh_a = sum(1 for x in reals if x["after"] == "HYPOTHESE")
    print(f"1. 20 VRAIES QUESTIONS (WEB OUVERT) : VERDICT {rv_b}/20 -> {rv_a}/20 (+{rv_a - rv_b}) | HYPOTH={rh_a} | Repondues={rv_a+rh_a}/20")

    print("\n2. 5 MYTHES / DESINFORMATIONS REELLES D'INTERNET :")
    for m in myths:
        print(f"   [{m['cat']}] web={m['web_status']:<23s} | {m['before']:<10s}->{m['after']:<10s} (CONTREDIT={m['after_has_contredit']}) | {m['after_top']:<42s} | {m['q']}")
        if m["kept_edges"]:
            print(f"       kept: {m['kept_edges'][:3]}")
        if m["pruned_sample"]:
            print(f"       pruned: {m['pruned_sample'][:2]}")

    print("\n3. 4 ABSURDES LANCES SUR LE WEB OUVERT :")
    for a in absds:
        print(f"   web={a['web_status']:<23s} | {a['before']:<10s}->{a['after']:<10s} | {a['q']}")

    print("\n4. PORTE HORUS CANARI & BANC 100 Q INDEPENDANT :")
    print(f"   Nouvelles aretes web ouvert : +{len(new_triples)} (shard={shard_id}, rollback={rolled_back})")
    print(f"   Canari Horus : {'PASS' if can['passed'] else 'FAIL->ROLLBACK'} ({can['absurd_blocked']}/12, {can['fp_refuted']}/10, {can['witness_verdict']}/12)")
    print(f"   Banc 100Q ref : VERDICT {ref_before['reals_verdict']}/78 -> {ref_after['reals_verdict']}/78 | Abs {ref_after['absurd_blocked']}/12 | FP {ref_after['fp_refuted']}/10 | med={ref_after['median_ms']}ms")

    OUT_JSON.write_text(json.dumps({
        "elapsed_s": dt,
        "distinct_domains_visited": len(all_domains),
        "sample_domains": sorted(all_domains)[:40],
        "new_edges": len(new_triples),
        "shard_id": shard_id,
        "rolled_back": rolled_back,
        "canary": can,
        "ref100_before": {k: v for k, v in ref_before.items() if k != "per_q"},
        "ref100_after": {k: v for k, v in ref_after.items() if k != "per_q"},
        "audit": web_audit,
    }, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nRapport scelle : {OUT_JSON}")


if __name__ == "__main__":
    main()
