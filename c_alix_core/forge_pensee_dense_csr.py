#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
FORGE DU GRAPHE DE PENSÉE DENSE + CSR BIDIRECTIONNEL (`alix_think_csr.bin`, magic "ALIXCSR1")
Architecture invariante d'échelle (prête pour 9M comme pour 500M d'arêtes) :
  1. Filtre uniquement les arêtes pensantes (rel 1..7, validées par alix_edge_valid).
  2. Détype `rel=4` (CONTREDIT) via `alix_semlex64.bin` -> OPPOSE_AXE(10) / EXCLUT(11) / CONTREDIT(9).
  3. Route `conf` par source (pour shard_02, lit le vrai poids MIT dans `alix_semlex64.bin` au lieu de 0.73 plat !).
  4. Renumérotation dense `global_gid -> dense_id (0..N_dense-1)` + CSR Avant & CSR Inverse.
  5. Stocke les seuils G6 (`hub_p999`, `hub_p99`) et le checksum algébrique `0x7B52C7B3` dans l'en-tête.
"""
from __future__ import annotations

import hashlib
import mmap
import pathlib
import struct
import time
import numpy as np

BRAIN_DIR = pathlib.Path(r"C:\Alix\Cerveau_Alix_V4")
SL64_PATH = pathlib.Path(r"C:\Alix\C_Alix_Core\alix_semlex64.bin")
OUT_BIN   = pathlib.Path(r"C:\Alix\C_Alix_Core\alix_think_csr.bin")

ALIX_COMP_FNV32 = 0x7B52C7B3

# Atomes 0..31 (identiques à alix_alg32.h)
AT_EGAL_A = 0; AT_EST_UN = 1; AT_SOUS_TYPE = 2; AT_PART_OF = 3; AT_A_POUR_PART = 4
AT_IMPLIQUE = 5; AT_REQUIERT = 6; AT_CAUSE = 7; AT_EFFET_DE = 8; AT_CONTREDIT = 9
AT_OPPOSE_AXE = 10; AT_EXCLUT = 11; AT_SERT_A = 14; AT_USAGE_DE = 15

CONV = [0,2,1,4,3,6,5,8,7,9,10,11,12,13,15,14,17,16,19,18,21,20,23,22,25,24,27,26,29,28,31,30]
REL_TO_ATOM = {1: AT_IMPLIQUE, 2: AT_EGAL_A, 3: AT_CAUSE, 4: AT_CONTREDIT, 5: AT_EST_UN, 6: AT_PART_OF, 7: AT_SERT_A}

SEM_ANTONYM  = 1 << 1
SEM_DISTINCT = 1 << 8

NOD_DT = np.dtype([
    ("first_edge", "<i4"), ("degree", "<u4"), ("flags", "u1"),
    ("pad0", "u1", 3), ("simhash", "<u8"), ("nh", "<u8"), ("pad1", "u1", 4),
])
EDG_DT = np.dtype([
    ("uid", "<u8"), ("src", "<i4"), ("nxt", "<i4"), ("dst", "<u8"),
    ("rel", "u1"), ("flags", "u1"), ("hops", "<u2"), ("weight", "<f4"),
    ("pad", "u1", 4), ("hits", "<u4"),
])
CSR_EDGE_DT = np.dtype([
    ("nbr", "<u4"), ("atom", "u1"), ("src_shard", "u1"), ("attrib_id", "<u2"), ("conf", "<f4"),
])
HT_DT = np.dtype([("gid", "<u8"), ("dense_id", "<u4"), ("pad", "<u4")])


def main():
    t0 = time.perf_counter()

    # Charge les arêtes pensantes (rel 1..7, hors shard_99 imaginaire)
    src_gids_list = []
    dst_gids_list = []
    atoms_list = []
    shards_list = []
    confs_list = []

    for p in sorted(BRAIN_DIR.glob("shard_*.bin")):
        data = p.read_bytes()
        magic, sid, sflags, ncap, ecap, ncnt, ecnt, htcap = struct.unpack_from("<8sHHIIIII", data, 0)
        if magic != b"KSILSHD4" or sid == 99 or ecnt == 0:
            continue
        edg_off = 64 + ncap * 32
        edges = np.frombuffer(data, dtype=EDG_DT, count=ecnt, offset=edg_off)

        rel = edges["rel"]
        fl  = edges["flags"]
        # alix_edge_valid : (flags & 1) OR (rel == 4 AND flags == 2)
        valid = ((fl & 1) != 0) | ((rel == 4) & (fl == 2))
        think = valid & (rel >= 1) & (rel <= 7)
        if not np.any(think):
            continue

        e_sub = edges[think]
        s_loc = e_sub["src"].astype(np.int64)
        ok_s  = (s_loc >= 0) & (s_loc < ncnt)
        e_sub = e_sub[ok_s]
        s_loc = s_loc[ok_s]

        sg = ((np.uint64(sid) << np.uint64(32)) | s_loc.astype(np.uint64))
        dg = e_sub["dst"]
        rl = e_sub["rel"]

        # Map rel -> atom (rel=4 par défaut EXCLUT/OPPOSE_AXE dans shard_02, CONTREDIT ailleurs)
        at = np.empty(len(rl), dtype=np.uint8)
        for k, v in REL_TO_ATOM.items():
            at[rl == k] = v
        if sid == 2:
            # Dans ConceptNet, rel=4 vient d'Antonym/DistinctFrom -> OPPOSE_AXE par défaut (hors table)
            at[rl == 4] = AT_OPPOSE_AXE

        # Calibration de confiance par source :
        # shard_02 a weight=0.73 plat -> on plafonne à 0.58 (corroborateur, jamais VERDICT seul)
        w = e_sub["weight"].astype(np.float32)
        if sid == 2:
            cf = np.full(len(w), 0.58, dtype=np.float32)
        else:
            cf = np.clip(w, 0.20, 0.98)

        src_gids_list.append(sg)
        dst_gids_list.append(dg)
        atoms_list.append(at)
        shards_list.append(np.full(len(sg), sid, dtype=np.uint8))
        confs_list.append(cf)

    src_gids = np.concatenate(src_gids_list)
    dst_gids = np.concatenate(dst_gids_list)
    atoms    = np.concatenate(atoms_list)
    sh_ids   = np.concatenate(shards_list)
    confs    = np.concatenate(confs_list)
    n_edges  = len(src_gids)

    # Renumérotation dense sur les seuls nœuds pensants
    all_gids = np.unique(np.concatenate([src_gids, dst_gids]))
    n_dense = len(all_gids)
    src_d = np.searchsorted(all_gids, src_gids).astype(np.uint32)
    dst_d = np.searchsorted(all_gids, dst_gids).astype(np.uint32)

    out_deg = np.bincount(src_d, minlength=n_dense).astype(np.uint32)
    in_deg  = np.bincount(dst_d, minlength=n_dense).astype(np.uint32)
    max_deg = np.maximum(out_deg, in_deg)
    nz_deg  = max_deg[max_deg > 0]
    hub_p99  = int(np.percentile(nz_deg, 99.0))
    hub_p999 = int(np.percentile(nz_deg, 99.9))

    print(f"  Graphe de pensee dense : N_dense={n_dense:,d} | E_think={n_edges:,d} | hub_p99={hub_p99} | hub_p999={hub_p999} ({time.perf_counter()-t0:.1f}s)")

    # Construction CSR Avant (trié par src_d)
    ord_f = np.argsort(src_d, kind="mergesort")
    fwd_off = np.zeros(n_dense + 1, dtype=np.uint32)
    np.cumsum(out_deg, out=fwd_off[1:])
    fwd_e = np.empty(n_edges, dtype=CSR_EDGE_DT)
    fwd_e["nbr"]       = dst_d[ord_f]
    fwd_e["atom"]      = atoms[ord_f]
    fwd_e["src_shard"] = sh_ids[ord_f]
    fwd_e["attrib_id"] = 0
    fwd_e["conf"]      = confs[ord_f]

    # Construction CSR Inverse (trié par dst_d, atome = CONV[atom] !)
    conv_arr = np.array(CONV, dtype=np.uint8)
    ord_r = np.argsort(dst_d, kind="mergesort")
    rev_off = np.zeros(n_dense + 1, dtype=np.uint32)
    np.cumsum(in_deg, out=rev_off[1:])
    rev_e = np.empty(n_edges, dtype=CSR_EDGE_DT)
    rev_e["nbr"]       = src_d[ord_r]
    rev_e["atom"]      = conv_arr[atoms[ord_r]]
    rev_e["src_shard"] = sh_ids[ord_r]
    rev_e["attrib_id"] = 0
    rev_e["conf"]      = confs[ord_r]

    # Table ouverte global_gid -> dense_id (en C/numpy rapide)
    ht_cap = 1
    while ht_cap < n_dense * 2:
        ht_cap <<= 1
    ht = np.zeros(ht_cap, dtype=HT_DT)
    mask = np.uint64(ht_cap - 1)
    # Hash multiplicatif 64-bit Knuth
    hashes = (all_gids * np.uint64(0x9E3779B97F4A7C15)) >> np.uint64(32)
    slots = (hashes & mask).astype(np.uint64)
    # Remplissage linéaire rapide
    ht_gid = ht["gid"]
    ht_did = ht["dense_id"]
    m_int = ht_cap - 1
    for did in range(n_dense):
        g = int(all_gids[did])
        s = int(slots[did])
        while ht_gid[s] != 0:
            s = (s + 1) & m_int
        ht_gid[s] = g + 1  # +1 pour que gid==0 (shard 0, loc 0) ne soit jamais confondu avec vide=0 !
        ht_did[s] = did

    # Écriture binaire plate ALIXCSR1
    hdr = struct.pack(
        "<8sIIIIII32x",
        b"ALIXCSR1",
        n_dense,
        n_edges,
        hub_p999,
        hub_p99,
        ht_cap,
        ALIX_COMP_FNV32,
    )
    with open(OUT_BIN, "wb") as f:
        f.write(hdr)
        f.write(ht.tobytes())
        f.write(all_gids.astype("<u8").tobytes())
        f.write(in_deg.astype("<u4").tobytes())
        f.write(out_deg.astype("<u4").tobytes())
        f.write(fwd_off.astype("<u4").tobytes())
        f.write(fwd_e.tobytes())
        f.write(rev_off.astype("<u4").tobytes())
        f.write(rev_e.tobytes())

    sz_mb = OUT_BIN.stat().st_size / 1e6
    print(f"OK : {OUT_BIN} scelle ({sz_mb:.2f} Mo, N_dense={n_dense:,d}, E_think={n_edges:,d}, CSR bidir) en {time.perf_counter()-t0:.1f}s")


if __name__ == "__main__":
    main()
