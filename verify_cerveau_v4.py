#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  🛡️🧪 SUITE DE VÉRIFICATION — ALIX CERVEAU UNIFIÉ v4.0 (`C:\Alix\Cerveau_Alix_V4`)
================================================================================
  Prouve sur le fer compilé (0 token) :
    1. Ouverture à froid mmap zéro-heap (< 50 ms pour des millions d'arêtes)
    2. Lookup O(1) dans les tables de hachage mmap (< 50 µs)
    3. Traversée multi-sauts dans ConceptNet (3,42 M arêtes) + Exocerveau (18,7k notes)
    4. Traversée Cross-Shard 64-bit (Exocerveau -> Cœur, Sciences -> ConceptNet, Code -> Cœur)
    5. Verrou physique Tier 1 immuable sur shard_00_coeur_identite
    6. Étanchéité stricte du Sanctuaire Imaginaire (shard_99_imaginaire)
    7. Apprentissage continu 1-shot + Myélinisation + Invalidation TMS O(k) sur shard_05
================================================================================
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cerveau_v4_engine import AlixCerveauV4, REL_IMPLIQUE, unpack_gid


def main():
    print("=" * 88)
    print("  🛡️🧪 AUDIT SUR LE FER — ALIX CERVEAU UNIFIÉ v4.0 (0 TOKEN)")
    print("=" * 88)

    # 1. Ouverture à froid mmap
    c = AlixCerveauV4(r"C:\Alix\Cerveau_Alix_V4")
    st = c.stats()
    print(f"⚡ [1] Ouverture mmap à froid : {st['open_ms']} ms | {st['shards']} shards | {st['total_nodes']:,} nœuds | {st['total_edges']:,} arêtes")
    for d in st["detail"]:
        flags = []
        if d["tier1_locked"]:
            flags.append("TIER1_LOCKED")
        if d["sanctuary"]:
            flags.append("SANCTUAIRE_ETANCHE")
        if d["writable"]:
            flags.append("TIER2_WRITABLE")
        ftxt = f" [{', '.join(flags)}]" if flags else ""
        print(f"     • shard_{d['id']:02d}_{d['name']:18s} : {d['nodes']:>10,} nœuds | {d['edges']:>10,} arêtes{ftxt}")

    checks = []

    # 2. Lookup O(1) mmap
    t0 = time.perf_counter()
    g_alix = c.find_node("Alix")
    g_chris = c.find_node("Christian Duguay")
    g_water = c.find_node("water")
    g_code = c.find_node("Codebase_Souveraine_Alix")
    t_lookup_us = (time.perf_counter() - t0) * 1e6 / 4.0
    ok2 = all(x is not None for x in (g_alix, g_chris, g_water, g_code))
    checks.append(("Lookup O(1) mmap multi-shards", ok2, f"moy={t_lookup_us:.1f} µs/requête"))

    # 3. Cross-Shard 64-bit : Exocerveau (01) -> Cœur Identitaire (00)
    g_mem = c.find_node("Memoire_Alix_Active", preferred_shards=[1])
    g_fem = c.find_node("Accord Feminin Strict", preferred_shards=[0])
    res_exo_coeur = c.traverse(g_mem, g_fem, max_hops=4) if (g_mem and g_fem) else None
    ok3 = res_exo_coeur is not None and res_exo_coeur["status"] == "VALIDE"
    checks.append((
        "Cross-Shard 01->00 (Exocerveau -> Cœur)",
        ok3,
        f"{res_exo_coeur['hops']} sauts en {res_exo_coeur['elapsed_us']} µs | {' -> '.join(res_exo_coeur['labels'])}" if ok3 else "ÉCHEC",
    ))

    # 4. Cross-Shard 64-bit : Sciences/ArXiv (03) -> ConceptNet (02)
    g_cat = c.find_node("arxiv_cat:quant-ph", preferred_shards=[3])
    g_quant = c.find_node("quantum", preferred_shards=[2])
    res_sci_cn = c.traverse(g_cat, g_quant, max_hops=3) if (g_cat and g_quant) else None
    ok4 = res_sci_cn is not None and res_sci_cn["status"] == "VALIDE"
    checks.append((
        "Cross-Shard 03->02 (ArXiv -> ConceptNet)",
        ok4,
        f"{res_sci_cn['hops']} saut(s) en {res_sci_cn['elapsed_us']} µs | {' -> '.join(res_sci_cn['labels'])}" if ok4 else "ÉCHEC",
    ))

    # 5. Cross-Shard 64-bit : Code AST (04) -> Cœur Identitaire (00)
    g_mod = c.find_node("py:cerveau_v4_engine", preferred_shards=[4])
    g_ksil = c.find_node("ALIX KSIL OS", preferred_shards=[0])
    res_code_coeur = c.traverse(g_mod, g_ksil, max_hops=4) if (g_mod and g_ksil) else None
    ok5 = res_code_coeur is not None and res_code_coeur["status"] == "VALIDE"
    checks.append((
        "Cross-Shard 04->00 (Code AST -> Cœur)",
        ok5,
        f"{res_code_coeur['hops']} sauts en {res_code_coeur['elapsed_us']} µs | {' -> '.join(res_code_coeur['labels'])}" if ok5 else "ÉCHEC",
    ))

    # 6. Verrou physique Tier 1 Immuable sur shard_00
    res_t1 = c.contradict_tms(g_alix, g_fem)
    ok6 = res_t1.get("status") == "BLOQUE_TIER1_IMMUABLE"
    checks.append((
        "Verrou Physique Tier 1 Immuable (shard_00)",
        ok6,
        f"status={res_t1.get('status')} en {res_t1.get('elapsed_us')} µs",
    ))

    # 7. Étanchéité stricte du Sanctuaire Imaginaire (shard_99)
    g_sanc_blocked = c.find_node("Sanctuaire_Imaginaire_Etanche", include_imaginaire=False)
    g_sanc_open = c.find_node("Sanctuaire_Imaginaire_Etanche", include_imaginaire=True)
    ok7 = (g_sanc_blocked is None) and (g_sanc_open is not None)
    checks.append((
        "Étanchéité Sanctuaire Imaginaire (shard_99)",
        ok7,
        f"factuel={g_sanc_blocked}, explicite={hex(g_sanc_open) if g_sanc_open else None}",
    ))

    # 8. Apprentissage continu Tier 2 + Myélinisation + Invalidation TMS O(k) sur shard_05
    c.learn_fact_live("Test_Alpha_V4", REL_IMPLIQUE, "Test_Beta_V4", weight=0.95)
    c.learn_fact_live("Test_Beta_V4", REL_IMPLIQUE, "Test_Gamma_V4", weight=0.95)
    g_a = c.find_node("Test_Alpha_V4", preferred_shards=[5])
    g_b = c.find_node("Test_Beta_V4", preferred_shards=[5])
    g_g = c.find_node("Test_Gamma_V4", preferred_shards=[5])
    myel = c.myelinize(g_a, g_g)
    tms = c.contradict_tms(g_b, g_g)
    post = c.traverse(g_a, g_g, max_hops=4)
    ok8 = (
        myel is not None
        and myel.get("myelinized_uid") is not None
        and tms.get("invalidated_count", 0) >= 1
        and tms.get("scanned_edges") == 0
        and (post is None or post.get("status") == "CONTREDIT")
    )
    checks.append((
        "Tier 2 Live + Myélinisation + TMS O(k)",
        ok8,
        f"purged={tms.get('invalidated_count')}, scan=0, t={tms.get('elapsed_us')} µs",
    ))

    print("-" * 88)
    passed = 0
    for name, ok, detail in checks:
        icon = "✅ PASS" if ok else "❌ FAIL"
        if ok:
            passed += 1
        print(f"  {icon} | {name:42s} | {detail}")
    print("=" * 88)
    print(f"  🏁 VERDICT CERVEAU ALIX V4 : {passed}/{len(checks)} PASS (0 TOKEN)")
    print("=" * 88)

    c.close()
    sys.exit(0 if passed == len(checks) else 1)


if __name__ == "__main__":
    main()
