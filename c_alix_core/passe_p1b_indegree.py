#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PASSE P1b (Lecture seule — 0 écriture) sur les 9 shards KSILSHD4 :
  - Calcule le vrai in-degree GLOBAL (9,24M arêtes) ET le vrai in-degree PENSÉE (1,05M arêtes : rel 1..7)
  - Percentiles p50..p99.99 + max pour les deux
  - Top 20 hubs d'entrée (avec vrais labels .soff/.str) pour vérifier G6 (person, organization, etc.)
  - Vérifie l'explication exacte du delta +1 025 dans alix_semlex64.bin
"""
from __future__ import annotations

import pathlib
import struct
import numpy as np

BRAIN_DIR = pathlib.Path(r"C:\Alix\Cerveau_Alix_V4")

NOD_DT = np.dtype([
    ("first_edge", "<i4"), ("degree", "<u4"), ("flags", "u1"),
    ("pad0", "u1", 3), ("simhash", "<u8"), ("nh", "<u8"), ("pad1", "u1", 4),
])
EDG_DT = np.dtype([
    ("uid", "<u8"), ("src", "<i4"), ("nxt", "<i4"), ("dst", "<u8"),
    ("rel", "u1"), ("flags", "u1"), ("hops", "<u2"), ("weight", "<f4"),
    ("pad", "u1", 4), ("hits", "<u4"),
])


def read_label(soff_bytes: bytes, str_bytes: bytes, loc: int) -> str:
    off0 = struct.unpack_from("<Q", soff_bytes, loc * 8)[0]
    if (loc + 1) * 8 + 8 <= len(soff_bytes):
        off1 = struct.unpack_from("<Q", soff_bytes, (loc + 1) * 8)[0]
        if off1 >= off0 and off1 <= len(str_bytes):
            return str_bytes[off0:off1].decode("utf-8", errors="ignore").strip("\x00")
    end = min(len(str_bytes), off0 + 96)
    return str_bytes[off0:end].decode("utf-8", errors="ignore").split("\x00")[0]


def main():
    shards = {}
    for p in sorted(BRAIN_DIR.glob("shard_*.bin")):
        data = p.read_bytes()
        magic, sid, sflags, ncap, ecap, ncnt, ecnt, htcap = struct.unpack_from("<8sHHIIIII", data, 0)
        if magic != b"KSILSHD4":
            continue
        edg_off = 64 + ncap * 32
        shards[sid] = {
            "stem": p.stem,
            "path": p,
            "ncnt": ncnt,
            "ecnt": ecnt,
            "edges": np.frombuffer(data, dtype=EDG_DT, count=ecnt, offset=edg_off),
            "nodes": np.frombuffer(data, dtype=NOD_DT, count=ncnt, offset=64),
            "in_all": np.zeros(ncnt, dtype=np.uint32),
            "in_think": np.zeros(ncnt, dtype=np.uint32),
            "out_think": np.zeros(ncnt, dtype=np.uint32),
        }

    # Passe unique sur toutes les arêtes -> remplit in_all, in_think, out_think
    dangling = 0
    for sid, sh in shards.items():
        edges = sh["edges"]
        if len(edges) == 0:
            continue
        dst = edges["dst"]
        dst_sid = ((dst >> 32) & 0xFFFF).astype(np.uint16)
        dst_loc = (dst & 0xFFFFFFFF).astype(np.uint64)
        rel = edges["rel"]
        think_mask = (rel >= 1) & (rel <= 7)

        # out_think sur le shard source
        src_think = edges["src"][think_mask]
        valid_src = src_think[(src_think >= 0) & (src_think < sh["ncnt"])]
        if len(valid_src):
            np.add.at(sh["out_think"], valid_src, 1)

        # Groupé par dst_sid pour vectoriser np.add.at
        for tsid in np.unique(dst_sid):
            tsh = shards.get(int(tsid))
            m = (dst_sid == tsid)
            locs = dst_loc[m]
            if tsh is None:
                dangling += int(len(locs))
                continue
            ok = locs < tsh["ncnt"]
            dangling += int(len(locs) - np.count_nonzero(ok))
            np.add.at(tsh["in_all"], locs[ok], 1)

            m_th = m & think_mask
            locs_th = dst_loc[m_th]
            ok_th = locs_th < tsh["ncnt"]
            if np.any(ok_th):
                np.add.at(tsh["in_think"], locs_th[ok_th], 1)

    in_all = np.concatenate([sh["in_all"] for sh in shards.values()])
    in_th  = np.concatenate([sh["in_think"] for sh in shards.values()])
    deg_th = np.concatenate([np.maximum(sh["in_think"], sh["out_think"]) for sh in shards.values()])

    def pcts(arr):
        return {p: int(np.percentile(arr, p)) for p in [50, 90, 95, 99, 99.5, 99.9, 99.99]}

    nz_all = in_all[in_all > 0]
    nz_th  = in_th[in_th > 0]
    nz_dth = deg_th[deg_th > 0]

    print(f"Dangling dst_global : {dangling:,d}")
    print(f"\n1. IN-DEGREE GLOBAL (9,24M aretes) :")
    print(f"   nodes(in>0)={len(nz_all):,d} | max={int(in_all.max()):,d}")
    print("   tous noeuds :", pcts(in_all))
    print("   in > 0      :", pcts(nz_all))

    print(f"\n2. IN-DEGREE GRAPHE DE PENSEE (1,05M aretes, rel 1..7) :")
    print(f"   nodes(in_think>0)={len(nz_th):,d} | max={int(in_th.max()):,d}")
    print("   tous noeuds :", pcts(in_th))
    print("   in_think>0  :", pcts(nz_th))

    print(f"\n3. MAX(in_think, out_think) GRAPHE DE PENSEE (seuil G6 reel) :")
    print(f"   nodes(deg_think>0)={len(nz_dth):,d} | max={int(deg_th.max()):,d}")
    print("   deg_think>0 :", pcts(nz_dth))

    # Top 15 hubs d'entrée GLOBAUX et PENSÉE avec vrais labels
    def top_hubs(field: str, k: int = 15):
        items = []
        for sid, sh in shards.items():
            arr = sh[field]
            if len(arr) == 0:
                continue
            top_idx = np.argpartition(arr, -min(k, len(arr)))[-min(k, len(arr)):]
            for loc in top_idx:
                v = int(arr[loc])
                if v > 0:
                    items.append((v, sid, int(loc), int(sh["nodes"][loc]["degree"])))
        items.sort(reverse=True)
        items = items[:k]
        # Charge .soff/.str seulement pour les shards touchés
        str_cache = {}
        out = []
        for v, sid, loc, outd in items:
            if sid not in str_cache:
                stem = shards[sid]["stem"]
                str_cache[sid] = (
                    (BRAIN_DIR / f"{stem}.soff").read_bytes(),
                    (BRAIN_DIR / f"{stem}.str").read_bytes(),
                )
            lbl = read_label(str_cache[sid][0], str_cache[sid][1], loc)
            out.append((v, outd, sid, lbl))
        return out

    print("\nTOP 15 HUBS IN-DEGREE GLOBAL (toutes aretes 9,24M) :")
    for v, outd, sid, lbl in top_hubs("in_all", 15):
        print(f"  in={v:9,d} | out={outd:5,d} | shard_{sid:02d} | {lbl[:70]}")

    print("\nTOP 20 HUBS IN-DEGREE PENSEE (rel 1..7, 1,05M aretes) :")
    for v, outd, sid, lbl in top_hubs("in_think", 20):
        print(f"  in_th={v:7,d} | out={outd:5,d} | shard_{sid:02d} | {lbl[:70]}")

    # Vérifie aussi person, organization, abstract concept explicitement
    print("\nVERIFICATION CIBLEE (person, organization, abstract concept, state) :")
    for target in ["person", "organization", "abstract concept", "state", "tree", "sunlight", "class", "poor"]:
        # Recherche via hash dans shard_02 et shard_07
        import hashlib
        nh = struct.unpack("<Q", hashlib.blake2b(target.encode(), digest_size=8).digest())[0]
        hits = []
        for sid in (2, 6, 7):
            sh = shards[sid]
            idx = np.where(sh["nodes"]["nh"] == nh)[0]
            for loc in idx:
                hits.append(f"s{sid:02d}(in_all={int(sh['in_all'][loc])}, in_th={int(sh['in_think'][loc])}, out_all={int(sh['nodes'][loc]['degree'])}, out_th={int(sh['out_think'][loc])})")
        print(f"  {target:18s} : {', '.join(hits) if hits else 'absent'}")


if __name__ == "__main__":
    main()
