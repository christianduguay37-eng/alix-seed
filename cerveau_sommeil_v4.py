#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  🌙🧠 CYCLE DE SOMMEIL & HYGIÈNE SYNAPTIQUE — ALIX CERVEAU UNIFIÉ v4.0
================================================================================
  Opérations déterministes exécutées en veille (0 token, quelques ms) :
    1. Audit intégrité physique des 7 shards (MAGIC_V4, compteurs, Tier 1, Sanctuaire)
    2. Compaction physique des TOMBSTONES (`FLAG_INVALIDATED_TMS`) dans
       `shard_05_memoire_vivante` + remappage propre de `tms_deps.json`
    3. Tissage de ponts émergents : relie automatiquement tout concept appris en
       Tier 2 (`shard_05`) ayant un homonyme exact dans les shards `00..04`
    4. Consignation du rapport horodaté `rapport_sommeil_v4.json`
================================================================================
"""

from __future__ import annotations

import json
import struct
import sys
import time
from pathlib import Path
from typing import Dict, List, Set, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cerveau_v4_engine import (
    AlixCerveauV4,
    EDGE_FMT,
    FLAG_CONTRADICTED,
    FLAG_INVALIDATED_TMS,
    FLAG_SHARD_WRITABLE,
    FLAG_VALID,
    REL_EGAL_A,
    ShardBuilderV4,
    pack_gid,
    unpack_gid,
)


def run_sleep_cycle(brain_dir: Path | str = r"C:\Alix\Cerveau_Alix_V4") -> Dict:
    t0 = time.perf_counter()
    brain_dir = Path(brain_dir)
    c = AlixCerveauV4(brain_dir)

    # 1. Audit d'intégrité des 7 shards
    audit = []
    for sid, sh in sorted(c.shards.items()):
        audit.append({
            "shard_id": sid,
            "name": sh.name,
            "nodes": sh.node_cnt,
            "edges": sh.edge_cnt,
            "tier1_locked": sh.is_tier1_locked,
            "sanctuary": sh.is_sanctuary,
            "writable": sh.is_writable,
        })

    # 2. Inspection de shard_05_memoire_vivante (arêtes vivantes vs tombstones + ponts émergents)
    sh5 = c.shards[5]
    live_nodes: List[str] = [sh5.get_label(slot) for slot in range(sh5.node_cnt)]
    kept_edges: List[Tuple[int, int, int, int, float, int, int]] = []  # (old_uid, src_loc, dst_g, rel, w, hops, fl)
    tombstones_purged = 0

    for e_idx in range(sh5.edge_cnt):
        e_uid, src_loc, _nxt, dst_g, rel, fl, hops, w, _hits = struct.unpack_from(
            EDGE_FMT, sh5._mm_bin, sh5._edge_off(e_idx)
        )
        if fl == FLAG_INVALIDATED_TMS:
            tombstones_purged += 1
            continue
        if fl in (FLAG_VALID, FLAG_CONTRADICTED):
            kept_edges.append((e_uid, src_loc, dst_g, rel, w, hops, fl))

    # Détecter les ponts émergents vers les shards 00..04 (hors doublons déjà présents)
    existing_pairs: Set[Tuple[int, int]] = {(s_loc, d_g) for (_u, s_loc, d_g, _r, _w, _h, _f) in kept_edges}
    emergent_bridges: List[Tuple[int, int, str]] = []
    for slot, lbl in enumerate(live_nodes):
        if lbl.startswith("Test_"):
            continue
        for target_sid in (0, 1, 2, 3, 4):
            t_slot = c.shards[target_sid].find_slot(lbl)
            if t_slot is not None:
                dst_g = pack_gid(target_sid, t_slot)
                if (slot, dst_g) not in existing_pairs:
                    emergent_bridges.append((slot, dst_g, f"{lbl} -> {c.shards[target_sid].name}:{lbl}"))
                    existing_pairs.add((slot, dst_g))

    # Sauvegarder dep_index avant fermeture pour remapping exact
    old_deps = {k: set(v) for k, v in c.dep_index.items()}
    old_edge_cnt = sh5.edge_cnt
    c.close()

    # 3. Compaction physique de shard_05 si tombstones > 0 ou ponts émergents > 0
    compacted = False
    remapped_deps = 0
    if tombstones_purged > 0 or emergent_bridges:
        b5 = ShardBuilderV4(
            shard_id=5,
            name="memoire_vivante",
            domain_desc="memoire vivante tier 2 apprentissage continu myelinisation faits recents atelier",
            shard_flags=FLAG_SHARD_WRITABLE,
        )
        old_slot_to_new: Dict[int, int] = {}
        for old_slot, lbl in enumerate(live_nodes):
            new_gid = b5.get_or_add_node(lbl)
            _, new_slot = unpack_gid(new_gid)
            old_slot_to_new[old_slot] = new_slot

        uid_remap: Dict[int, int] = {}
        for old_uid, src_loc, dst_g, rel, w, hops, fl in kept_edges:
            new_src = old_slot_to_new[src_loc]
            d_sid, d_loc = unpack_gid(dst_g)
            new_dst_g = pack_gid(5, old_slot_to_new[d_loc]) if d_sid == 5 else dst_g
            new_uid = b5.add_edge(new_src, new_dst_g, rel, weight=w, hops=hops, flags=fl)
            uid_remap[old_uid] = new_uid

        for src_slot, dst_g, _desc in emergent_bridges:
            b5.add_edge(old_slot_to_new[src_slot], dst_g, REL_EGAL_A, weight=0.96, hops=1, flags=FLAG_VALID)

        b5.write_to_disk(brain_dir, extra_node_cap=100000, extra_edge_cap=250000)
        compacted = True

        # Remapper tms_deps.json (supprimer les raccourcis purgés, mettre à jour les UIDs shard 5)
        new_deps: Dict[str, List[int]] = {}
        for dep_e, sc_set in old_deps.items():
            d_sid, _ = unpack_gid(dep_e)
            mapped_dep = uid_remap.get(dep_e) if d_sid == 5 else dep_e
            if mapped_dep is None:
                continue
            mapped_scs = []
            for sc in sc_set:
                sc_sid, _ = unpack_gid(sc)
                m_sc = uid_remap.get(sc) if sc_sid == 5 else sc
                if m_sc is not None:
                    mapped_scs.append(m_sc)
                    remapped_deps += 1
            if mapped_scs:
                new_deps[str(mapped_dep)] = sorted(set(mapped_scs))
        (brain_dir / "tms_deps.json").write_text(json.dumps(new_deps, indent=2), encoding="utf-8")

    elapsed_ms = round((time.perf_counter() - t0) * 1e3, 2)
    report = {
        "horodatage": time.strftime("%Y-%m-%d %H:%M:%S"),
        "elapsed_ms": elapsed_ms,
        "shards_audited": len(audit),
        "tier1_intact": all(a["tier1_locked"] for a in audit if a["shard_id"] == 0),
        "sanctuary_isolated": all(a["sanctuary"] for a in audit if a["shard_id"] == 99),
        "shard05_edges_before": old_edge_cnt,
        "tombstones_purged": tombstones_purged,
        "emergent_bridges_woven": len(emergent_bridges),
        "emergent_bridges_sample": [x[2] for x in emergent_bridges[:10]],
        "compacted": compacted,
        "tms_deps_remapped": remapped_deps,
    }
    (brain_dir / "rapport_sommeil_v4.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return report


if __name__ == "__main__":
    rep = run_sleep_cycle()
    print("=" * 84)
    print(f"🌙 CYCLE DE SOMMEIL ALIX V4 TERMINÉ EN {rep['elapsed_ms']} ms (0 TOKEN)")
    print(f"   • Shards audités      : {rep['shards_audited']} (Tier 1={rep['tier1_intact']}, Sanctuaire={rep['sanctuary_isolated']})")
    print(f"   • Tombstones purgés   : {rep['tombstones_purged']} (shard_05 avant={rep['shard05_edges_before']})")
    print(f"   • Ponts émergents     : {rep['emergent_bridges_woven']}")
    print(f"   • TMS remappés        : {rep['tms_deps_remapped']}")
    print("=" * 84)
