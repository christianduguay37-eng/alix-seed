#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""Batterie de tests réels sur le Cortex Unifié d'Alix v4.0 (0 token)."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from alix_cortex_v4 import AlixCortexV4


def main():
    c = AlixCortexV4()
    st = c.cerveau.stats()
    print("=" * 88)
    print(f"🧠 TEST LIVE ALIX CORTEX V4 | ouverture={st['open_ms']} ms | {st['total_nodes']:,} nœuds | {st['total_edges']:,} arêtes")
    print("=" * 88)

    tests = [
        ("Qui est Christian Duguay ?", "CARTE_CONCEPT_MMAP", "VALIDE"),
        ("Lien entre Memoire_Alix_Active et Accord Feminin Strict", "TRAVERSEE_CROSS_SHARD", "VALIDE"),
        ("Lien entre arxiv_cat:quant-ph et quantum", "TRAVERSEE_CROSS_SHARD", "VALIDE"),
        ("Lien entre eau et glace", "TRAVERSEE_CROSS_SHARD", "VALIDE"),
        ("25 * 48 + 12", "ORACLE_KERNEL_CALCUL_EXACT", "VALIDE"),
        ("causal: Secheresse -> Baisse_Recolte; Baisse_Recolte -> Hausse_Prix", "ORACLE_KERNEL_CAUSAL_POSEIDON", "VALIDE"),
        ("Parle-moi de py:cerveau_v4_engine", "CARTE_CONCEPT_MMAP", "VALIDE"),
        ("corrige : Alix -> Accord Feminin Strict", "TMS_RETRACT", "BLOQUE_TIER1_IMMUABLE"),
        ("apprends : Cortex_Alix_V4 -> Pensee_Sans_Tokens", "APPRENTISSAGE_TIER2", "VALIDE"),
        ("Lien entre Cortex_Alix_V4 et Pensee_Sans_Tokens", "TRAVERSEE_CROSS_SHARD", "VALIDE"),
        ("superconducting tokamak plasma confinement", "REPLI_FTS5_CATHEDRALE", "VALIDE"),
    ]

    passed = 0
    for q, exp_mode, exp_status in tests:
        r = c.ask(q)
        ok = (r["mode"] == exp_mode and r["status"] == exp_status and r["tokens_used"] == 0)
        if ok:
            passed += 1
        icon = "✅" if ok else "❌"
        print(f"\n{icon} Q: {q}")
        print(f"   [{r['mode']} | {r['status']} | {r['elapsed_ms']} ms | {r['tokens_used']} token]")
        for line in r["answer"].splitlines()[:5]:
            print(f"   {line}")

    print("\n" + "=" * 88)
    print(f"🏁 VERDICT CORTEX V4 : {passed}/{len(tests)} PASS (0 TOKEN)")
    print("=" * 88)
    c.close()
    sys.exit(0 if passed == len(tests) else 1)


if __name__ == "__main__":
    main()
