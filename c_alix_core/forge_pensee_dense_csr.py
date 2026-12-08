#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
FORGE DU GRAPHE DE PENSÉE DENSE + CSR BIDIRECTIONNEL UNIFIÉ CROSS-SHARD (`alix_think_csr.bin`, "ALIXCSR1")
========================================================================================================
Architecture invariante d'échelle (v2 — Unification inter-shards par hash canonique `nh`) :
  1. Lit les nœuds (`nh`) et arêtes pensantes (rel 1..7, hors shard_99) de TOUS les shards KSILSHD4.
  2. UNIFIE les nœuds de même label canonique (`nh`) entre shard_01, shard_02, shard_03, shard_06,
     shard_07 et shard_08 sur UN SEUL `dense_id` — tout en mappant TOUS leurs `global_gid` dans `ht`
     et en préservant le vrai `src_shard` sur chaque arête -> active enfin `cross_shard = True` !
  3. Trie les listes d'adjacence CSR par confiance décroissante (shards scientifiques 6/7/8 avant
     ConceptNet plafonné à 0.58) pour ne jamais tronquer la preuve scientifique au plafond de 128 voisins.
  4. Calcule les seuils G6 (`hub_p999`, `hub_p99`) et scelle le checksum algébrique `0x7B52C7B3`.
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import struct
import time
import unicodedata
import numpy as np

BRAIN_DIR = pathlib.Path(r"C:\Alix\Cerveau_Alix_V4")
MANIFEST_PATH = BRAIN_DIR / "manifeste_cerveau_v4.json"
TOMBSTONES_PATH = pathlib.Path(r"C:\Alix\C_Alix_Core\alix_tombstones.json")
BILINGUAL_PATH = pathlib.Path(r"C:\Alix\C_Alix_Core\alix_bilingue_fr_en.json")
OUT_BIN   = pathlib.Path(r"C:\Alix\C_Alix_Core\alix_think_csr.bin")

ALIX_COMP_FNV32 = 0x7B52C7B3

# Atomes 0..31 (identiques à alix_alg32.h)
AT_EGAL_A = 0; AT_EST_UN = 1; AT_SOUS_TYPE = 2; AT_PART_OF = 3; AT_A_POUR_PART = 4
AT_IMPLIQUE = 5; AT_REQUIERT = 6; AT_CAUSE = 7; AT_EFFET_DE = 8; AT_CONTREDIT = 9
AT_OPPOSE_AXE = 10; AT_EXCLUT = 11; AT_SERT_A = 14; AT_USAGE_DE = 15

CONV = [0,2,1,4,3,6,5,8,7,9,10,11,12,13,15,14,17,16,19,18,21,20,23,22,25,24,27,26,29,28,31,30]
REL_TO_ATOM = {1: AT_IMPLIQUE, 2: AT_EGAL_A, 3: AT_CAUSE, 4: AT_CONTREDIT, 5: AT_EST_UN, 6: AT_PART_OF, 7: AT_SERT_A}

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


ATOM_BY_NAME = {
    "EGAL_A": AT_EGAL_A, "EST_UN": AT_EST_UN, "SOUS_TYPE": AT_SOUS_TYPE,
    "PART_OF": AT_PART_OF, "A_POUR_PART": AT_A_POUR_PART, "IMPLIQUE": AT_IMPLIQUE,
    "REQUIERT": AT_REQUIERT, "CAUSE": AT_CAUSE, "EFFET_DE": AT_EFFET_DE,
    "CONTREDIT": AT_CONTREDIT, "OPPOSE_AXE": AT_OPPOSE_AXE, "EXCLUT": AT_EXCLUT,
    "SERT_A": AT_SERT_A, "USAGE_DE": AT_USAGE_DE,
}


def _nh_label(s: str) -> int:
    nfkd = unicodedata.normalize("NFKD", s.strip().lower())
    clean = "".join(ch for ch in nfkd if not unicodedata.combining(ch))
    clean = " ".join(clean.split())
    return struct.unpack("<Q", hashlib.blake2b(clean.encode("utf-8"), digest_size=8).digest())[0]


def _build_tombstone_triples(uniq_keys: np.ndarray) -> tuple[set[tuple[int, int, int]], set[int]]:
    if not TOMBSTONES_PATH.exists():
        return set(), set()
    try:
        data = json.loads(TOMBSTONES_PATH.read_text(encoding="utf-8"))
    except Exception:
        return set(), set()
    n_dense = len(uniq_keys)
    out: set[tuple[int, int, int]] = set()
    for item in data.get("tombstones", []):
        nh_s = _nh_label(item["src"])
        nh_d = _nh_label(item["dst"])
        ps = int(np.searchsorted(uniq_keys, nh_s))
        pd = int(np.searchsorted(uniq_keys, nh_d))
        if ps >= n_dense or pd >= n_dense or int(uniq_keys[ps]) != nh_s or int(uniq_keys[pd]) != nh_d:
            continue
        bidir = bool(item.get("bidirectional", False))
        for aname in item.get("atoms", []):
            at = ATOM_BY_NAME.get(aname)
            if at is None:
                continue
            out.add((ps, at, pd))
            if bidir:
                out.add((pd, at, ps))
                out.add((pd, CONV[at], ps))
                out.add((ps, CONV[at], pd))

    banned_dids: set[int] = set()
    for w in data.get("banned_nodes", []):
        nh_w = _nh_label(w)
        pw = int(np.searchsorted(uniq_keys, nh_w))
        if pw < n_dense and int(uniq_keys[pw]) == nh_w:
            banned_dids.add(pw)
    return out, banned_dids


def _load_bilingual_nh_pairs() -> list[tuple[int, int]]:
    """Charge les paires FR <-> EN vérifiées (`alix_bilingue_fr_en.json`) + cognates scientifiques longs (>=8c) des shards FR."""
    pairs_str: set[tuple[str, str]] = set()
    if BILINGUAL_PATH.exists():
        try:
            bd = json.loads(BILINGUAL_PATH.read_text(encoding="utf-8"))
            for fr, en in bd.get("pairs", []):
                f0, e0 = fr.strip().lower(), en.strip().lower()
                if f0 and e0 and f0 != e0:
                    pairs_str.add((f0, e0))
        except Exception:
            pass

    # Cognates scientifiques morphologiques stricts (>= 8 chars) présents dans les shards FR (s08/s09)
    cog_rules = (
        ("ologie", "ology"),
        ("graphie", "graphy"),
        ("metrie", "metry"),
        ("synthese", "synthesis"),
        ("dynamique", "dynamics"),
        ("magnetisme", "magnetism"),
        ("therapie", "therapy"),
        ("genetique", "genetics"),
        ("physique", "physics"),
        ("chimique", "chemical"),
        ("electrique", "electric"),
        ("biologique", "biological"),
        ("economique", "economic"),
        ("quantique", "quantum"),
        ("tisme", "tism"),
        ("lisme", "lism"),
        ("nisme", "nism"),
    )
    for sp in (BRAIN_DIR / "shard_08_causal_fr.str", BRAIN_DIR / "shard_09_fr_nominal.str"):
        if not sp.exists():
            continue
        try:
            raw_toks = sp.read_bytes().decode("utf-8", errors="ignore").split("\x00")
            for w in raw_toks:
                if len(w) < 8 or " " in w or not w.isascii():
                    continue
                wl = w.lower()
                for suf_fr, suf_en in cog_rules:
                    if wl.endswith(suf_fr) and len(wl) > len(suf_fr) + 2:
                        pairs_str.add((wl, wl[:-len(suf_fr)] + suf_en))
                        break
        except Exception:
            pass

    out: list[tuple[int, int]] = []
    seen_nh: set[tuple[int, int]] = set()
    for fr, en in pairs_str:
        nf, ne = _nh_label(fr), _nh_label(en)
        if nf != ne:
            key = (nf, ne) if nf < ne else (ne, nf)
            if key not in seen_nh:
                seen_nh.add(key)
                out.append((nf, ne))
    return out


def main():
    t0 = time.perf_counter()

    # 0. Lire les stems actifs depuis manifeste_cerveau_v4.json (quarantaine LSM propre sous Windows)
    active_stems = None
    active_sids = None
    if MANIFEST_PATH.exists():
        try:
            mf = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
            active_stems = {str(s["stem"]) for s in mf.get("shards", []) if int(s["shard_id"]) != 99 and s.get("stem")}
            active_sids = {int(s["shard_id"]) for s in mf.get("shards", []) if int(s["shard_id"]) != 99}
        except Exception:
            active_stems = None
            active_sids = None

    # 1. Passe nœuds : construire table global_gid -> nh canonique pour unifier les shards !
    shard_nh: dict[int, np.ndarray] = {}
    src_gids_list = []
    dst_gids_list = []
    atoms_list = []
    shards_list = []
    confs_list = []

    for p in sorted(BRAIN_DIR.glob("shard_*.bin")):
        data = p.read_bytes()
        magic, sid, sflags, ncap, ecap, ncnt, ecnt, htcap = struct.unpack_from("<8sHHIIIII", data, 0)
        if magic != b"KSILSHD4" or sid == 99:
            continue
        is_active = (
            (active_stems is None or p.stem in active_stems)
            and (active_sids is None or sid in active_sids)
        )
        # Ne jamais laisser un shard orphelin/quarantiné écraser `shard_nh[sid]` d'un shard actif !
        nodes = np.frombuffer(data, dtype=NOD_DT, count=ncnt, offset=64)
        if is_active or sid not in shard_nh:
            shard_nh[sid] = nodes["nh"].copy()

        if not is_active:
            continue

        if ecnt == 0:
            continue
        edg_off = 64 + ncap * 32
        edges = np.frombuffer(data, dtype=EDG_DT, count=ecnt, offset=edg_off)

        rel = edges["rel"]
        fl  = edges["flags"]
        valid = ((fl & 1) != 0) | ((rel == 4) & (fl == 2))
        think = valid & (rel >= 1) & (rel <= 7)
        # V12.0 (Faille #4) : purger les EGAL_A (rel==2) trop lâches de ConceptNet s02
        # (`pressure == feeling`, `distance == magnitude`) — le pont bilingue propre est dans shard_97_lexique_fr_en !
        if sid == 2:
            think &= (rel != 2)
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

        at = np.empty(len(rl), dtype=np.uint8)
        for k, v in REL_TO_ATOM.items():
            at[rl == k] = v
        if sid == 2:
            at[rl == 4] = AT_OPPOSE_AXE

        w = e_sub["weight"].astype(np.float32)
        if sid == 2:
            cf = np.full(len(w), 0.58, dtype=np.float32)
        elif sid == 92:
            cf = np.clip(w, 0.20, 0.68)  # ATOMIC-2020 sous les shards scientifiques
        elif sid == 94:
            cf = np.clip(w, 0.20, 0.72)  # WordNet 3.1 taxonomie sous les preuves causales
        elif sid in (90, 93):
            cf = np.clip(w, 0.20, 0.74)  # GenericsKB sous les shards scientifiques directs
        else:
            cf = np.clip(w, 0.20, 0.98)

        src_gids_list.append(sg)
        dst_gids_list.append(dg)
        atoms_list.append(at)
        shards_list.append(np.full(len(sg), sid, dtype=np.uint8))
        confs_list.append(cf)
        print(f"  Shard {sid:02d} ({p.stem:<28s}) : +{len(sg):>9,d} aretes pensantes")

    src_gids = np.concatenate(src_gids_list)
    dst_gids = np.concatenate(dst_gids_list)
    atoms    = np.concatenate(atoms_list)
    sh_ids   = np.concatenate(shards_list)
    confs    = np.concatenate(confs_list)

    # 2. Résolution vectorisée gid -> nh canonique (clé d'unification inter-shards)
    uniq_gids = np.unique(np.concatenate([src_gids, dst_gids]))
    u_sids = (uniq_gids >> np.uint64(32)).astype(np.int64)
    u_locs = (uniq_gids & np.uint64(0xFFFFFFFF)).astype(np.int64)
    u_keys = uniq_gids.copy()  # fallback si nh == 0 ou shard introuvable
    for sid, nh_arr in shard_nh.items():
        m = (u_sids == sid) & (u_locs < len(nh_arr))
        if np.any(m):
            nhs = nh_arr[u_locs[m]]
            nz = nhs != 0
            idx_m = np.nonzero(m)[0][nz]
            u_keys[idx_m] = nhs[nz]

    # Fusion : chaque clé `nh` unique reçoit UN SEUL `dense_id` (0..n_dense-1)
    # `dense_to_gid[dense_id]` pointe sur le premier `gid` (shard_id minimal) pour `get_label()`
    uniq_keys, first_idx, inv_gid_to_dense = np.unique(u_keys, return_index=True, return_inverse=True)
    n_dense = len(uniq_keys)
    dense_to_gid = uniq_gids[first_idx].astype(np.uint64)
    gid_to_dense = inv_gid_to_dense.astype(np.uint32)
    merged_aliases = len(uniq_gids) - n_dense
    print(f"  Unification cross-shard par nh : {len(uniq_gids):,d} gids -> {n_dense:,d} noeuds denses ({merged_aliases:,d} ponts inter-shards fusionnes !)")

    # Remap des arêtes vers les dense_id unifiés (en retirant les auto-boucles triviales + tombstones historiques)
    src_d = gid_to_dense[np.searchsorted(uniq_gids, src_gids)]
    dst_d = gid_to_dense[np.searchsorted(uniq_gids, dst_gids)]
    keep = src_d != dst_d

    tomb_triples, banned_dids = _build_tombstone_triples(uniq_keys)
    n_tomb_purged = 0
    if tomb_triples:
        tomb_arr = np.array([(s, a, d) for (s, a, d) in tomb_triples], dtype=np.int64)
        # Filtre rapide par ensemble des src_d concernés puis comparaison exacte (s, a, d)
        tomb_srcs = np.unique(tomb_arr[:, 0])
        cand_idx = np.nonzero(keep & np.isin(src_d, tomb_srcs))[0]
        for idx in cand_idx:
            if (int(src_d[idx]), int(atoms[idx]), int(dst_d[idx])) in tomb_triples:
                keep[idx] = False
                n_tomb_purged += 1
        print(f"  Tombstones historiques masques : -{n_tomb_purged} aretes toxiques purgees du CSR")

    if banned_dids:
        ban_arr = np.array(sorted(banned_dids), dtype=np.uint32)
        m_ban = keep & (np.isin(src_d, ban_arr) | np.isin(dst_d, ban_arr))
        n_ban_purged = int(np.sum(m_ban))
        keep &= ~m_ban
        print(f"  Noeuds non-concepts/LaTeX masques (V11.1) : -{n_ban_purged:,d} aretes polluantes purgees du CSR")

    src_d  = src_d[keep]
    dst_d  = dst_d[keep]
    atoms  = atoms[keep]
    sh_ids = sh_ids[keep]
    confs  = confs[keep]

    # V11.0 : Injection des ponts bilingues canoniques FR <-> EN (`AT_EGAL_A`, conf=0.98, sh=8)
    biling_nh_pairs = _load_bilingual_nh_pairs()
    b_src, b_dst = [], []
    biling_alias_nh: dict[int, int] = {}  # nh_absent -> dense_id_present (pour désombrage ht)
    for nf, ne in biling_nh_pairs:
        pf = int(np.searchsorted(uniq_keys, nf))
        pe = int(np.searchsorted(uniq_keys, ne))
        ok_f = (pf < n_dense and int(uniq_keys[pf]) == nf)
        ok_e = (pe < n_dense and int(uniq_keys[pe]) == ne)
        if ok_f and ok_e and pf != pe:
            b_src.extend((pf, pe))
            b_dst.extend((pe, pf))
        elif ok_e and not ok_f:
            biling_alias_nh[nf] = pe
        elif ok_f and not ok_e:
            biling_alias_nh[ne] = pf
    if b_src:
        n_bp = len(b_src)
        src_d  = np.concatenate([src_d,  np.array(b_src, dtype=np.uint32)])
        dst_d  = np.concatenate([dst_d,  np.array(b_dst, dtype=np.uint32)])
        atoms  = np.concatenate([atoms,  np.full(n_bp, AT_EGAL_A, dtype=np.uint8)])
        sh_ids = np.concatenate([sh_ids, np.full(n_bp, 8, dtype=np.uint8)])
        confs  = np.concatenate([confs,  np.full(n_bp, 0.98, dtype=np.float32)])
        print(f"  Ponts bilingues FR<->EN (AT_EGAL_A) : +{n_bp // 2:,d} paires actives (+{len(biling_alias_nh)} alias ht)")

    n_edges = len(src_d)

    out_deg = np.bincount(src_d, minlength=n_dense).astype(np.uint32)
    in_deg  = np.bincount(dst_d, minlength=n_dense).astype(np.uint32)
    max_deg = np.maximum(out_deg, in_deg)
    nz_deg  = max_deg[max_deg > 0]
    hub_p99  = int(np.percentile(nz_deg, 99.0))
    hub_p999 = int(np.percentile(nz_deg, 99.9))

    print(f"  Graphe dense unifie : N_dense={n_dense:,d} | E_think={n_edges:,d} | hub_p99={hub_p99} | hub_p999={hub_p999} ({time.perf_counter()-t0:.1f}s)")

    # 3. CSR Avant trié par (src_d ASC, conf DESC) -> shards scientifiques 6/7/8 toujours en tête !
    ord_f = np.lexsort((-confs, src_d))
    fwd_off = np.zeros(n_dense + 1, dtype=np.uint32)
    np.cumsum(out_deg, out=fwd_off[1:])
    fwd_e = np.empty(n_edges, dtype=CSR_EDGE_DT)
    fwd_e["nbr"]       = dst_d[ord_f]
    fwd_e["atom"]      = atoms[ord_f]
    fwd_e["src_shard"] = sh_ids[ord_f]
    fwd_e["attrib_id"] = 0
    fwd_e["conf"]      = confs[ord_f]

    # 4. CSR Inverse trié par (dst_d ASC, conf DESC), atome = CONV[atom]
    conv_arr = np.array(CONV, dtype=np.uint8)
    ord_r = np.lexsort((-confs, dst_d))
    rev_off = np.zeros(n_dense + 1, dtype=np.uint32)
    np.cumsum(in_deg, out=rev_off[1:])
    rev_e = np.empty(n_edges, dtype=CSR_EDGE_DT)
    rev_e["nbr"]       = src_d[ord_r]
    rev_e["atom"]      = conv_arr[atoms[ord_r]]
    rev_e["src_shard"] = sh_ids[ord_r]
    rev_e["attrib_id"] = 0
    rev_e["conf"]      = confs[ord_r]

    # 5. Table de hachage ouverte : TOUS les GIDs de TOUS les shards actifs dont le `nh` est dans `uniq_keys` !
    #    Élimine définitivement l'ombrage cross-shard (ex: `fer`/`eau` dans s2 sans arête pensante qui
    #    masquait leurs vraies arêtes dans s8/s9/s13, ou `table` dans s1 qui masquait s2/s9/s13 !).
    alias_gids_parts = [uniq_gids]
    alias_dids_parts = [gid_to_dense]
    for sid, nh_arr in shard_nh.items():
        if len(nh_arr) == 0:
            continue
        nz = nh_arr != 0
        if not np.any(nz):
            continue
        locs = np.nonzero(nz)[0]
        nhs = nh_arr[locs]
        pos = np.searchsorted(uniq_keys, nhs)
        in_rng = pos < n_dense
        if not np.any(in_rng):
            continue
        locs = locs[in_rng]
        nhs = nhs[in_rng]
        pos = pos[in_rng]
        hit = uniq_keys[pos] == nhs
        if not np.any(hit):
            continue
        s_gids = (np.uint64(sid) << np.uint64(32)) | locs[hit].astype(np.uint64)
        s_dids = pos[hit].astype(np.uint32)
        alias_gids_parts.append(s_gids)
        alias_dids_parts.append(s_dids)
        # V11.0 : Rattacher aussi les nœuds FR/EN sans arête directe vers leur équivalent bilingue dans `uniq_keys` !
        if biling_alias_nh:
            miss_idx = np.nonzero(~hit)[0]
            if len(miss_idx) > 0:
                extra_g, extra_d = [], []
                for mi in miss_idx:
                    did_eq = biling_alias_nh.get(int(nhs[mi]))
                    if did_eq is not None:
                        extra_g.append((int(sid) << 32) | int(locs[mi]))
                        extra_d.append(did_eq)
                if extra_g:
                    alias_gids_parts.append(np.array(extra_g, dtype=np.uint64))
                    alias_dids_parts.append(np.array(extra_d, dtype=np.uint32))

    all_gids_raw = np.concatenate(alias_gids_parts)
    all_dids_raw = np.concatenate(alias_dids_parts)
    all_gids, keep_idx = np.unique(all_gids_raw, return_index=True)
    all_dids = all_dids_raw[keep_idx]
    unshadowed = len(all_gids) - len(uniq_gids)
    print(f"  Desombrage inter-shards : +{unshadowed:,d} GIDs s0..s13 rattaches a leur dense_id unifie (total ht={len(all_gids):,d})")

    n_gids = len(all_gids)
    ht_cap = 1
    while ht_cap < n_gids * 2:
        ht_cap <<= 1
    ht = np.zeros(ht_cap, dtype=HT_DT)
    mask = np.uint64(ht_cap - 1)
    hashes = (all_gids * np.uint64(0x9E3779B97F4A7C15)) >> np.uint64(32)
    slots = (hashes & mask).astype(np.uint64)

    ht_gid = ht["gid"]
    ht_did = ht["dense_id"]
    m_int = ht_cap - 1
    for idx in range(n_gids):
        g = int(all_gids[idx])
        did = int(all_dids[idx])
        s = int(slots[idx])
        while ht_gid[s] != 0:
            s = (s + 1) & m_int
        ht_gid[s] = g + 1
        ht_did[s] = did

    # 6. Écriture binaire plate ALIXCSR1 (100 % rétrocompatible avec cart_pensee_c99.c !)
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
        f.write(dense_to_gid.tobytes())
        f.write(in_deg.astype("<u4").tobytes())
        f.write(out_deg.astype("<u4").tobytes())
        f.write(fwd_off.astype("<u4").tobytes())
        f.write(fwd_e.tobytes())
        f.write(rev_off.astype("<u4").tobytes())
        f.write(rev_e.tobytes())

    sz_mb = OUT_BIN.stat().st_size / 1e6
    print(f"OK : {OUT_BIN} scelle ({sz_mb:.2f} Mo, N_dense={n_dense:,d}, GIDs={n_gids:,d}, E_think={n_edges:,d}) en {time.perf_counter()-t0:.1f}s")


if __name__ == "__main__":
    main()
