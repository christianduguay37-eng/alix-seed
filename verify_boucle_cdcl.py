#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Banc de validation live de la Boucle CDCL Archi-175 sur 80 tâches + paraphrases inédites."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

THIS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(THIS_DIR))

from alix_cortex_v4 import AlixCortexV4
from alix_boucle_cdcl import AlixBoucleCDCL, IMMUNITY_PATH
from bench_horus_realite_v4 import build_suite
from bench_horus_aveugle_20 import TESTS as BLIND_TESTS


def main():
    if IMMUNITY_PATH.exists():
        IMMUNITY_PATH.unlink()

    cortex = AlixCortexV4(THIS_DIR, enable_npu=False)
    boucle = AlixBoucleCDCL(cortex, allow_web_c3=True)

    tasks = [(it.id, it.query, it.check) for it in build_suite()] + [(tid, q, fn) for tid, q, fn in BLIND_TESTS]

    print("=" * 78)
    print("🧬 PASSE 1 : EXÉCUTION + DÉCLENCHEMENT AUTO CDCL SUR ERREURS")
    print("=" * 78)
    p1_ok = 0
    for tid, q, fn in tasks:
        res = cortex.ask(q, include_imaginaire=False)
        ok = False
        try:
            ok = bool(fn(res))
        except Exception:
            ok = False
        if ok:
            p1_ok += 1
        else:
            print(f"  🚨 Erreur détectée sur {tid} : {q}")
            evt = boucle.apprendre_de_l_erreur(q, res, fn, task_id=tid)
            print(
                f"     🧬 CDCL -> classe={evt['classe']} | repaired={evt['repaired']} | "
                f"clause={evt.get('clause', evt.get('detail'))} | {evt['elapsed_ms']} ms"
            )

    print(f"\n   Passe 1 avant réparation : {p1_ok}/{len(tasks)} ({100*p1_ok/len(tasks):.1f} %)")

    print("\n" + "=" * 78)
    print("⚡ PASSE 2 : RE-ÉVALUATION SANS APPRENTISSAGE (0 RÉPÉTITION & 0 RÉGRESSION)")
    print("=" * 78)
    t0 = time.perf_counter()
    p2_ok = 0
    p2_fails = []
    for tid, q, fn in tasks:
        res = cortex.ask(q, include_imaginaire=False)
        if fn(res):
            p2_ok += 1
        else:
            p2_fails.append(tid)
    dt = round(time.perf_counter() - t0, 3)
    print(f"   Passe 2 après CDCL : {p2_ok}/{len(tasks)} ({100*p2_ok/len(tasks):.1f} %) en {dt} s | fails={p2_fails}")

    print("\n" + "=" * 78)
    print("🎯 TEST GÉNÉRALISATION SUR PARAPHRASES INÉDITES (ANTI-PAR-CŒUR)")
    print("=" * 78)
    for pq in (
        "Quelle planète tourne le plus près du Soleil ?",
        "Explique-moi ce que fait l'ADN dans nos cellules",
        "Quelle planète est la plus rapprochée du Soleil ?",
    ):
        r = cortex.ask(pq, include_imaginaire=False)
        ans_clean = str(r.get("answer", "")).replace("\n", " | ")[:170]
        print(f"   Q : {pq}\n     -> [{r['mode']} | {r['elapsed_ms']} ms] {ans_clean}")

    print("\n📋 REGISTRE D'IMMUNITÉ GRAVÉ :")
    print(IMMUNITY_PATH.read_text(encoding="utf-8") if IMMUNITY_PATH.exists() else "VIDE")
    cortex.close()


if __name__ == "__main__":
    main()
