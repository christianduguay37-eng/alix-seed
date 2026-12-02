#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  🧠⚡ ALIX CERVEAU UNIFIÉ v4.0 — MOTEUR BINAIRE MMAP PERSISTANT (0 TOKEN)
================================================================================
  Architecture zéro-heap sur disque (`C:\Alix\Cerveau_Alix_V4\`) :
    - `shard_XX_<nom>.bin`  : Graphe KSILSHD4 (Header 64B + Nœuds 32B + Arêtes 40B)
    - `shard_XX_<nom>.str`  : Table contiguë UTF-8 des labels (mmap O(1))
    - `shard_XX_<nom>.soff` : Offsets uint64 [N+1] dans `.str` (mmap O(1))
    - `shard_XX_<nom>.ht`   : Table de hachage open-addressing (nh64:Q, slot:I, pad:I)
                              en mmap pour lookup O(1) (< 5 µs, 0 Mo de heap Python)

  Invariants constitutionnels gravés dans le fer :
    - FLAG_SHARD_TIER1_LOCKED (1) : Shard immuable (Cœur Identitaire, Lois PSI).
                                    Toute tentative de rétractation TMS est bloquée.
    - FLAG_SHARD_SANCTUARY    (2) : Sanctuaire Imaginaire étanche (Temporia / fictions).
                                    Exclu par défaut de toute traversée factuelle.
    - Cross-Shard 64-bit          : `(shard_id << 32) | local_idx`
    - TMS O(k) persistant         : Invalidation récursive sans scan global.
================================================================================
"""

from __future__ import annotations

import hashlib
import heapq
import json
import math
import mmap
import os
import re
import struct
import sys
import time
import unicodedata
from collections import defaultdict
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Set, Tuple

if sys.platform.startswith("win"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

# ==============================================================================
# CONSTANTES BINAIRES KSILSHD4 PERSISTANT
# ==============================================================================
MAGIC_V4 = b"KSILSHD4"
HEADER_SIZE = 64
NODE_SIZE = 32   # first_edge(4i), degree(4I), flags(1B), pad(3x), simhash64(8Q), node_hash(8Q), pad(4x)
EDGE_SIZE = 40   # edge_uid(8Q), src_local(4i), next_edge(4i), dst_global(8Q), rel(1B), flags(1B), hops(2H), weight(4f), pad(4x), hits(4I)
HT_ENTRY_SIZE = 16  # nh64(8Q), slot(4I), flags(4I)

# Header: magic(8s), shard_id(H), shard_flags(H), node_cap(I), edge_cap(I), node_cnt(I), edge_cnt(I), ht_cap(I), reserved(32x)
HEADER_FMT = "<8sHHIIIII32x"
NODE_FMT = "<iIB3xQQ4x"
EDGE_FMT = "<QiiQBBHf4xI"
HT_FMT = "<QII"

assert struct.calcsize(HEADER_FMT) == HEADER_SIZE
assert struct.calcsize(NODE_FMT) == NODE_SIZE
assert struct.calcsize(EDGE_FMT) == EDGE_SIZE
assert struct.calcsize(HT_FMT) == HT_ENTRY_SIZE

# Flags de shard (gravés dans le header)
FLAG_SHARD_NORMAL = 0
FLAG_SHARD_TIER1_LOCKED = 1   # Immuable (6 Chambres, 27 Lois PSI, ancres fondatrices)
FLAG_SHARD_SANCTUARY = 2      # Etanche (Imaginaire / Temporia)
FLAG_SHARD_WRITABLE = 4       # Tier 2 vivant (apprentissage continu en temps réel)

# Flags d'arête / nœud
FLAG_EMPTY = 0
FLAG_VALID = 1
FLAG_CONTRADICTED = 2
FLAG_INVALIDATED_TMS = 3

# Types de relations (compatibles KSIL v4 + extensions sémantiques)
REL_IMPLIQUE = 1
REL_EGAL_A = 2
REL_CAUSE = 3
REL_CONTREDIT = 4
REL_IS_A = 5
REL_PART_OF = 6
REL_USED_FOR = 7
REL_RELATED_TO = 8
REL_WIKILINK = 9
REL_CODE_LINK = 10
REL_IN_DOMAIN = 11
REL_HAS_TAG = 12

REL_NAMES = {
    1: "IMPLIQUE",
    2: "EGAL_A",
    3: "CAUSE",
    4: "CONTREDIT",
    5: "IS_A",
    6: "PART_OF",
    7: "USED_FOR",
    8: "RELATED_TO",
    9: "WIKILINK",
    10: "CODE_LINK",
    11: "IN_DOMAIN",
    12: "HAS_TAG",
}

TRAVERSABLE_RELS = {
    REL_IMPLIQUE,
    REL_EGAL_A,
    REL_CAUSE,
    REL_IS_A,
    REL_PART_OF,
    REL_USED_FOR,
    REL_RELATED_TO,
    REL_WIKILINK,
    REL_CODE_LINK,
    REL_IN_DOMAIN,
    REL_HAS_TAG,
}


def pack_gid(shard_id: int, local_idx: int) -> int:
    return ((shard_id & 0xFFFF) << 32) | (local_idx & 0xFFFFFFFF)


def unpack_gid(gid: int) -> Tuple[int, int]:
    return (gid >> 32) & 0xFFFF, gid & 0xFFFFFFFF


def norm_key(label: str) -> str:
    s = unicodedata.normalize("NFKD", label.strip().lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r"\s+", " ", s).strip()
    return s


def hash64(key: str) -> int:
    h = struct.unpack("<Q", hashlib.blake2b(key.encode("utf-8"), digest_size=8).digest())[0]
    return h if h != 0 else 1  # 0 réservé pour slot vide dans la table de hachage


def next_pow2(n: int) -> int:
    p = 1
    while p < n:
        p <<= 1
    return p


# ==============================================================================
# CONSTRUCTEUR RAPIDE DE SHARD (BATCH -> ÉCRITURE SÉQUENTIELLE MMAP)
# ==============================================================================
class ShardBuilderV4:
    """Construit un shard binaire complet en mémoire compacte puis l'écrit en 1 passe disque."""

    def __init__(self, shard_id: int, name: str, domain_desc: str, shard_flags: int = FLAG_SHARD_NORMAL):
        self.shard_id = shard_id
        self.name = name
        self.domain_desc = domain_desc
        self.shard_flags = shard_flags

        self.key_to_slot: Dict[str, int] = {}
        self.labels: List[str] = []
        self.node_hashes: List[int] = []
        # Arêtes accumulées : (src_local, dst_global, rel, weight, hops, flags)
        self.edges: List[Tuple[int, int, int, float, int, int]] = []

    def get_or_add_node(self, label: str) -> int:
        k = norm_key(label)
        if not k:
            k = "_"
            label = "_"
        slot = self.key_to_slot.get(k)
        if slot is not None:
            return pack_gid(self.shard_id, slot)
        slot = len(self.labels)
        self.key_to_slot[k] = slot
        self.labels.append(label.strip())
        self.node_hashes.append(hash64(k))
        return pack_gid(self.shard_id, slot)

    def add_edge(
        self,
        src_local: int,
        dst_global: int,
        rel: int,
        weight: float = 0.90,
        hops: int = 1,
        flags: int = FLAG_VALID,
    ) -> int:
        e_idx = len(self.edges)
        self.edges.append((src_local, dst_global, rel, float(weight), min(65535, hops), flags))
        return pack_gid(self.shard_id, e_idx)

    def write_to_disk(
        self,
        out_dir: Path,
        extra_node_cap: int = 0,
        extra_edge_cap: int = 0,
    ) -> Dict:
        """Écrit `.bin`, `.str`, `.soff`, `.ht` de manière atomique et ultra-rapide."""
        t0 = time.perf_counter()
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        stem = f"shard_{self.shard_id:02d}_{self.name}"
        bin_path = out_dir / f"{stem}.bin"
        str_path = out_dir / f"{stem}.str"
        soff_path = out_dir / f"{stem}.soff"
        ht_path = out_dir / f"{stem}.ht"

        n_cnt = len(self.labels)
        e_cnt = len(self.edges)
        node_cap = max(n_cnt + extra_node_cap, 64)
        edge_cap = max(e_cnt + extra_edge_cap, 128)
        ht_cap = next_pow2(max(int(node_cap * 1.55) + 16, 128))
        ht_mask = ht_cap - 1

        # 1. Construire listes d'adjacence intrusives en mémoire (arrays Python compacts)
        first_edge = [-1] * n_cnt
        degrees = [0] * n_cnt
        next_edges = [-1] * e_cnt

        for e_idx, (src_loc, _dst_g, _rel, _w, _hops, _fl) in enumerate(self.edges):
            next_edges[e_idx] = first_edge[src_loc]
            first_edge[src_loc] = e_idx
            degrees[src_loc] += 1

        # 2. Écrire `.bin` (Header + Nodes + Edges)
        with open(bin_path, "wb") as f:
            f.write(
                struct.pack(
                    HEADER_FMT,
                    MAGIC_V4,
                    self.shard_id,
                    self.shard_flags,
                    node_cap,
                    edge_cap,
                    n_cnt,
                    e_cnt,
                    ht_cap,
                )
            )
            # Nœuds écrits par blocs de 8192 pour la vitesse
            buf = bytearray()
            pack_node = struct.Struct(NODE_FMT).pack
            for slot in range(n_cnt):
                buf.extend(pack_node(first_edge[slot], degrees[slot], FLAG_VALID, 0, self.node_hashes[slot]))
                if len(buf) >= 262144:
                    f.write(buf)
                    buf.clear()
            if buf:
                f.write(buf)
                buf.clear()
            # Padding capacité nœuds (utile pour shard_05_memoire_vivante)
            pad_nodes = node_cap - n_cnt
            if pad_nodes > 0:
                zero_chunk = b"\x00" * (NODE_SIZE * 4096)
                rem = pad_nodes
                while rem > 0:
                    take = min(rem, 4096)
                    f.write(zero_chunk[: take * NODE_SIZE])
                    rem -= take

            # Arêtes écrites par blocs
            pack_edge = struct.Struct(EDGE_FMT).pack
            sid_shift = (self.shard_id & 0xFFFF) << 32
            for e_idx, (src_loc, dst_g, rel, w, hops, fl) in enumerate(self.edges):
                e_uid = sid_shift | (e_idx & 0xFFFFFFFF)
                buf.extend(pack_edge(e_uid, src_loc, next_edges[e_idx], dst_g, rel, fl, hops, w, 1))
                if len(buf) >= 262144:
                    f.write(buf)
                    buf.clear()
            if buf:
                f.write(buf)
                buf.clear()
            pad_edges = edge_cap - e_cnt
            if pad_edges > 0:
                zero_chunk = b"\x00" * (EDGE_SIZE * 4096)
                rem = pad_edges
                while rem > 0:
                    take = min(rem, 4096)
                    f.write(zero_chunk[: take * EDGE_SIZE])
                    rem -= take

        # 3. Écrire `.str` + `.soff` (uint64 offsets)
        cur_off = 0
        soff_buf = bytearray()
        str_buf = bytearray()
        pack_u64 = struct.Struct("<Q").pack
        with open(str_path, "wb") as fs, open(soff_path, "wb") as fo:
            for lbl in self.labels:
                soff_buf.extend(pack_u64(cur_off))
                b = lbl.encode("utf-8")
                str_buf.extend(b)
                cur_off += len(b)
                if len(str_buf) >= 262144:
                    fs.write(str_buf)
                    str_buf.clear()
                    fo.write(soff_buf)
                    soff_buf.clear()
            soff_buf.extend(pack_u64(cur_off))
            if str_buf:
                fs.write(str_buf)
            if soff_buf:
                fo.write(soff_buf)
            # Pré-allouer `.soff` si writable
            if extra_node_cap > 0:
                fo.write(b"\x00" * (extra_node_cap * 8))

        # 4. Écrire `.ht` (Table de hachage open-addressing mmap O(1))
        ht_bytes = bytearray(ht_cap * HT_ENTRY_SIZE)
        pack_ht_into = struct.Struct(HT_FMT).pack_into
        unpack_u64_from = struct.Struct("<Q").unpack_from
        for slot, nh in enumerate(self.node_hashes):
            idx = nh & ht_mask
            while True:
                off = idx * HT_ENTRY_SIZE
                if unpack_u64_from(ht_bytes, off)[0] == 0:
                    pack_ht_into(ht_bytes, off, nh, slot, 1)
                    break
                idx = (idx + 1) & ht_mask
        with open(ht_path, "wb") as fh:
            fh.write(ht_bytes)

        elapsed_s = time.perf_counter() - t0
        total_bytes = (
            bin_path.stat().st_size
            + str_path.stat().st_size
            + soff_path.stat().st_size
            + ht_path.stat().st_size
        )
        return {
            "shard_id": self.shard_id,
            "name": self.name,
            "domain_desc": self.domain_desc,
            "shard_flags": self.shard_flags,
            "stem": stem,
            "nodes": n_cnt,
            "edges": e_cnt,
            "node_cap": node_cap,
            "edge_cap": edge_cap,
            "ht_cap": ht_cap,
            "total_mb": round(total_bytes / (1024 * 1024), 2),
            "build_s": round(elapsed_s, 2),
        }


# ==============================================================================
# LECTEUR / MOTEUR PERSISTANT MMAP ZÉRO-HEAP
# ==============================================================================
class PersistentShardV4:
    """Ouvre un shard binaire en < 2 ms via mmap, sans charger les labels en heap Python."""

    def __init__(self, base_dir: Path, stem: str, name: str, domain_desc: str = ""):
        self.base_dir = Path(base_dir)
        self.stem = stem
        self.name = name
        self.domain_desc = domain_desc

        self.bin_path = self.base_dir / f"{stem}.bin"
        self.str_path = self.base_dir / f"{stem}.str"
        self.soff_path = self.base_dir / f"{stem}.soff"
        self.ht_path = self.base_dir / f"{stem}.ht"

        self._f_bin = open(self.bin_path, "r+b")
        self._mm_bin = mmap.mmap(self._f_bin.fileno(), 0)

        magic, self.shard_id, self.shard_flags, self.node_cap, self.edge_cap, self.node_cnt, self.edge_cnt, self.ht_cap = (
            struct.unpack_from(HEADER_FMT, self._mm_bin, 0)
        )
        if magic != MAGIC_V4:
            raise ValueError(f"Magic invalide dans {self.bin_path}: {magic!r}")
        self.ht_mask = self.ht_cap - 1

        self._f_soff = open(self.soff_path, "r+b")
        self._mm_soff = mmap.mmap(self._f_soff.fileno(), 0)

        self._f_ht = open(self.ht_path, "r+b")
        self._mm_ht = mmap.mmap(self._f_ht.fileno(), 0)

        # `.str` peut être vide pour un shard Tier 2 neuf avant la première écriture
        self._f_str = open(self.str_path, "a+b")
        self._str_size = self.str_path.stat().st_size
        self._mm_str: Optional[mmap.mmap] = None
        if self._str_size > 0:
            self._f_str.seek(0)
            self._mm_str = mmap.mmap(self._f_str.fileno(), 0, access=mmap.ACCESS_READ)

        # Cache léger uniquement pour les nœuds ajoutés à chaud sur un shard writable
        self._live_labels: Dict[int, str] = {}

    @property
    def is_tier1_locked(self) -> bool:
        return bool(self.shard_flags & FLAG_SHARD_TIER1_LOCKED)

    @property
    def is_sanctuary(self) -> bool:
        return bool(self.shard_flags & FLAG_SHARD_SANCTUARY)

    @property
    def is_writable(self) -> bool:
        return bool(self.shard_flags & FLAG_SHARD_WRITABLE)

    def close(self):
        for mm in (self._mm_bin, self._mm_soff, self._mm_ht, self._mm_str):
            if mm is not None:
                try:
                    mm.flush()
                except Exception:
                    pass
                mm.close()
        for fh in (self._f_bin, self._f_soff, self._f_ht, self._f_str):
            if fh is not None:
                fh.close()

    def _node_off(self, slot: int) -> int:
        return HEADER_SIZE + slot * NODE_SIZE

    def _edge_off(self, e_idx: int) -> int:
        return HEADER_SIZE + self.node_cap * NODE_SIZE + e_idx * EDGE_SIZE

    def _sync_header(self):
        struct.pack_into(
            HEADER_FMT,
            self._mm_bin,
            0,
            MAGIC_V4,
            self.shard_id,
            self.shard_flags,
            self.node_cap,
            self.edge_cap,
            self.node_cnt,
            self.edge_cnt,
            self.ht_cap,
        )

    def get_label(self, slot: int) -> str:
        if slot in self._live_labels:
            return self._live_labels[slot]
        if self._mm_str is None or slot < 0 or slot >= self.node_cnt:
            return f"#{slot}"
        s_off, e_off = struct.unpack_from("<QQ", self._mm_soff, slot * 8)
        if e_off <= self._str_size and e_off >= s_off:
            return self._mm_str[s_off:e_off].decode("utf-8", errors="replace")
        return f"#{slot}"

    def find_slot(self, label: str) -> Optional[int]:
        """Lookup O(1) directement dans `.ht` en mmap (< 3 µs, 0 heap)."""
        k = norm_key(label)
        if not k:
            return None
        nh = hash64(k)
        idx = nh & self.ht_mask
        mm_ht = self._mm_ht
        unpack_ht = struct.unpack_from
        probes = 0
        while probes < 64:
            cur_nh, slot, fl = unpack_ht(HT_FMT, mm_ht, idx * HT_ENTRY_SIZE)
            if cur_nh == 0:
                return None
            if cur_nh == nh and fl == 1:
                if norm_key(self.get_label(slot)) == k:
                    return slot
            idx = (idx + 1) & self.ht_mask
            probes += 1
        return None

    def add_node_live(self, label: str) -> int:
        """Ajoute un nœud à chaud dans un shard writable (Tier 2 Mémoire Vivante)."""
        existing = self.find_slot(label)
        if existing is not None:
            return pack_gid(self.shard_id, existing)
        if self.node_cnt >= self.node_cap:
            raise RuntimeError(f"Shard {self.name} plein (node_cap={self.node_cap}).")

        slot = self.node_cnt
        self.node_cnt += 1
        k = norm_key(label)
        nh = hash64(k)

        # Écrire nœud dans `.bin`
        struct.pack_into(NODE_FMT, self._mm_bin, self._node_off(slot), -1, 0, FLAG_VALID, 0, nh)

        # Ajouter label dans `.str` + `.soff`
        b = label.strip().encode("utf-8")
        start_off = self._str_size
        self._f_str.seek(0, os.SEEK_END)
        self._f_str.write(b)
        self._f_str.flush()
        self._str_size += len(b)
        struct.pack_into("<QQ", self._mm_soff, slot * 8, start_off, self._str_size)
        self._live_labels[slot] = label.strip()

        # Insérer dans `.ht`
        idx = nh & self.ht_mask
        while True:
            cur_nh = struct.unpack_from("<Q", self._mm_ht, idx * HT_ENTRY_SIZE)[0]
            if cur_nh == 0:
                struct.pack_into(HT_FMT, self._mm_ht, idx * HT_ENTRY_SIZE, nh, slot, 1)
                break
            idx = (idx + 1) & self.ht_mask

        self._sync_header()
        return pack_gid(self.shard_id, slot)

    def add_edge_live(
        self,
        src_local: int,
        dst_global: int,
        rel_type: int,
        weight: float = 0.95,
        hops: int = 1,
        flags: int = FLAG_VALID,
    ) -> int:
        """Ajoute une arête à chaud (myélinisation 1-shot ou fait appris en Tier 2)."""
        if self.edge_cnt >= self.edge_cap:
            raise RuntimeError(f"Shard {self.name} plein (edge_cap={self.edge_cap}).")
        e_idx = self.edge_cnt
        self.edge_cnt += 1
        e_uid = pack_gid(self.shard_id, e_idx)

        noff = self._node_off(src_local)
        first_e, deg = struct.unpack_from("<iI", self._mm_bin, noff)
        struct.pack_into(
            EDGE_FMT,
            self._mm_bin,
            self._edge_off(e_idx),
            e_uid,
            src_local,
            first_e,
            dst_global,
            rel_type,
            flags,
            min(65535, hops),
            float(weight),
            1,
        )
        struct.pack_into("<iI", self._mm_bin, noff, e_idx, deg + 1)
        self._sync_header()
        return e_uid

    def set_edge_flag(self, e_idx: int, new_flag: int):
        if self.is_tier1_locked:
            raise PermissionError(f"BLOCKED_TIER1_IMMUTABLE: shard {self.name} verrouillé Tier 1.")
        struct.pack_into("<B", self._mm_bin, self._edge_off(e_idx) + 25, new_flag)

    def get_edge_flag(self, e_idx: int) -> int:
        return struct.unpack_from("<B", self._mm_bin, self._edge_off(e_idx) + 25)[0]

    def iter_outgoing(self, src_local: int, limit: int = 512):
        mm = self._mm_bin
        cur = struct.unpack_from("<i", mm, self._node_off(src_local))[0]
        out = []
        n = 0
        while cur != -1 and n < limit:
            e_uid, _s_loc, nxt, dst_g, rel, fl, hops, w, _hits = struct.unpack_from(
                EDGE_FMT, mm, self._edge_off(cur)
            )
            if fl in (FLAG_VALID, FLAG_CONTRADICTED):
                out.append((e_uid, dst_g, rel, fl, hops, w))
            cur = nxt
            n += 1
        return out


# ==============================================================================
# CERVEAU UNIFIÉ D'ALIX v4 (MULTI-SHARDS + CROSS-SHARD + TMS PERSISTANT)
# ==============================================================================
class AlixCerveauV4:
    """Charge le cerveau complet d'Alix en < 20 ms via mmap."""

    def __init__(self, base_dir: Path | str = r"C:\Alix\Cerveau_Alix_V4"):
        t0 = time.perf_counter()
        self.base_dir = Path(base_dir)
        self.manifest_path = self.base_dir / "manifeste_cerveau_v4.json"
        self.tms_path = self.base_dir / "tms_deps.json"
        if not self.manifest_path.exists():
            raise FileNotFoundError(f"Manifeste introuvable : {self.manifest_path}")

        self.manifest = json.loads(self.manifest_path.read_text(encoding="utf-8"))
        self.shards: Dict[int, PersistentShardV4] = {}
        for info in self.manifest["shards"]:
            sh = PersistentShardV4(
                self.base_dir,
                stem=info["stem"],
                name=info["name"],
                domain_desc=info.get("domain_desc", ""),
            )
            self.shards[sh.shard_id] = sh

        # Index TMS persistant : dep_index[edge_uid_int] -> set(shortcut_uid_int)
        self.dep_index: Dict[int, Set[int]] = defaultdict(set)
        if self.tms_path.exists():
            raw = json.loads(self.tms_path.read_text(encoding="utf-8"))
            for k, vals in raw.items():
                self.dep_index[int(k)] = {int(v) for v in vals}

        self.open_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    def close(self):
        self._save_tms()
        for sh in self.shards.values():
            sh.close()

    def _save_tms(self):
        payload = {str(k): sorted(v) for k, v in self.dep_index.items() if v}
        self.tms_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def stats(self) -> Dict:
        total_n = sum(sh.node_cnt for sh in self.shards.values())
        total_e = sum(sh.edge_cnt for sh in self.shards.values())
        return {
            "open_ms": self.open_ms,
            "shards": len(self.shards),
            "total_nodes": total_n,
            "total_edges": total_e,
            "tms_links": sum(len(v) for v in self.dep_index.values()),
            "detail": [
                {
                    "id": sid,
                    "name": sh.name,
                    "nodes": sh.node_cnt,
                    "edges": sh.edge_cnt,
                    "tier1_locked": sh.is_tier1_locked,
                    "sanctuary": sh.is_sanctuary,
                    "writable": sh.is_writable,
                }
                for sid, sh in sorted(self.shards.items())
            ],
        }

    def get_label(self, gid: int) -> str:
        sid, loc = unpack_gid(gid)
        sh = self.shards.get(sid)
        if sh is None:
            return f"shard{sid}:#{loc}"
        return f"{sh.name}:{sh.get_label(loc)}"

    def find_node(self, label: str, include_imaginaire: bool = False, preferred_shards: Optional[List[int]] = None) -> Optional[int]:
        """Cherche un concept en O(1) par shard via table de hachage mmap."""
        order = preferred_shards if preferred_shards is not None else sorted(self.shards.keys())
        for sid in order:
            sh = self.shards.get(sid)
            if sh is None:
                continue
            if sh.is_sanctuary and not include_imaginaire:
                continue
            slot = sh.find_slot(label)
            if slot is not None:
                return pack_gid(sid, slot)
        return None

    def find_all_nodes(self, label: str, include_imaginaire: bool = False) -> List[int]:
        hits = []
        for sid, sh in sorted(self.shards.items()):
            if sh.is_sanctuary and not include_imaginaire:
                continue
            slot = sh.find_slot(label)
            if slot is not None:
                hits.append(pack_gid(sid, slot))
        return hits

    def neighbors(self, gid: int, limit: int = 20, include_imaginaire: bool = False) -> List[Dict]:
        sid, loc = unpack_gid(gid)
        sh = self.shards[sid]
        res = []
        for e_uid, dst_g, rel, fl, hops, w in sh.iter_outgoing(loc, limit=limit * 2):
            d_sid, _ = unpack_gid(dst_g)
            if self.shards[d_sid].is_sanctuary and not include_imaginaire:
                continue
            res.append(
                {
                    "edge_uid": e_uid,
                    "dst_gid": dst_g,
                    "dst_label": self.get_label(dst_g),
                    "rel": REL_NAMES.get(rel, str(rel)),
                    "flag": fl,
                    "hops": hops,
                    "weight": round(w, 4),
                }
            )
            if len(res) >= limit:
                break
        return res

    def traverse(
        self,
        src_gid: int,
        dst_gid: int,
        max_hops: int = 5,
        include_imaginaire: bool = False,
        max_expansions: int = 12000,
    ) -> Optional[Dict]:
        """Traversée Dijkstra inter-shards 64 bits directement en mmap."""
        t0 = time.perf_counter()
        d_sid0, _ = unpack_gid(dst_gid)
        if self.shards[d_sid0].is_sanctuary and not include_imaginaire:
            return {"status": "BLOQUE_SANCTUAIRE", "elapsed_us": round((time.perf_counter() - t0) * 1e6, 2)}

        pq: List[Tuple[float, int, int, List[Tuple[int, int, int, int]]]] = [(0.0, 0, src_gid, [])]
        best: Dict[int, float] = {src_gid: 0.0}
        expansions = 0

        while pq and expansions < max_expansions:
            cost, hops, cur_gid, path = heapq.heappop(pq)
            if cur_gid == dst_gid and path:
                elapsed_us = (time.perf_counter() - t0) * 1e6
                return {
                    "status": "VALIDE",
                    "hops": len(path),
                    "weight": round(math.exp(-cost), 4),
                    "path": path,
                    "labels": [self.get_label(p[1]) for p in path] + [self.get_label(path[-1][2])],
                    "rels": [REL_NAMES.get(p[3], str(p[3])) for p in path],
                    "elapsed_us": round(elapsed_us, 2),
                }
            if hops >= max_hops:
                continue

            expansions += 1
            cur_sid, cur_loc = unpack_gid(cur_gid)
            cur_sh = self.shards[cur_sid]
            if cur_sh.is_sanctuary and not include_imaginaire:
                continue

            for e_uid, nxt_gid, rel, fl, _e_hops, w in cur_sh.iter_outgoing(cur_loc, limit=256):
                nxt_sid, _ = unpack_gid(nxt_gid)
                if self.shards[nxt_sid].is_sanctuary and not include_imaginaire:
                    continue
                if nxt_gid == dst_gid and (rel == REL_CONTREDIT or fl == FLAG_CONTRADICTED):
                    elapsed_us = (time.perf_counter() - t0) * 1e6
                    return {
                        "status": "CONTREDIT",
                        "hops": len(path) + 1,
                        "weight": round(math.exp(-(cost - math.log(max(w, 1e-4)))), 4),
                        "path": path + [(e_uid, cur_gid, nxt_gid, rel)],
                        "labels": [self.get_label(p[1]) for p in path] + [self.get_label(cur_gid), self.get_label(nxt_gid)],
                        "rels": [REL_NAMES.get(p[3], str(p[3])) for p in path] + [REL_NAMES.get(rel, str(rel))],
                        "elapsed_us": round(elapsed_us, 2),
                    }
                if fl != FLAG_VALID or rel not in TRAVERSABLE_RELS:
                    continue
                nc = cost - math.log(max(w, 1e-4))
                if nc < best.get(nxt_gid, float("inf")):
                    best[nxt_gid] = nc
                    heapq.heappush(pq, (nc, hops + 1, nxt_gid, path + [(e_uid, cur_gid, nxt_gid, rel)]))
        return None

    def learn_fact_live(self, src_label: str, rel_type: int, dst_label: str, weight: float = 0.92, shard_id: int = 5) -> Dict:
        """Apprentissage continu 1-shot dans shard_05_memoire_vivante (Tier 2)."""
        t0 = time.perf_counter()
        sh = self.shards[shard_id]
        if not sh.is_writable:
            raise PermissionError(f"Shard {sh.name} n'est pas writable.")
        src_gid = sh.add_node_live(src_label)
        dst_gid = sh.add_node_live(dst_label)
        _, src_loc = unpack_gid(src_gid)
        e_uid = sh.add_edge_live(src_loc, dst_gid, rel_type, weight=weight, hops=1, flags=FLAG_VALID)
        return {
            "edge_uid": e_uid,
            "src_gid": src_gid,
            "dst_gid": dst_gid,
            "elapsed_us": round((time.perf_counter() - t0) * 1e6, 2),
        }

    def myelinize(self, src_gid: int, dst_gid: int, max_hops: int = 5) -> Optional[Dict]:
        """Déduit un chemin multi-sauts, grave le raccourci 1-saut dans shard_05 (ou src si writable) + TMS."""
        res = self.traverse(src_gid, dst_gid, max_hops=max_hops)
        if res is None or res["status"] != "VALIDE" or res["hops"] <= 1:
            return res
        dep_edges = [step[0] for step in res["path"]]
        s_sid, s_loc = unpack_gid(src_gid)
        src_sh = self.shards[s_sid]
        if src_sh.is_writable:
            sc_uid = src_sh.add_edge_live(s_loc, dst_gid, REL_IMPLIQUE, weight=res["weight"], hops=res["hops"])
        else:
            # Si src est en shard lecture seule, ancrer le pont dans shard_05_memoire_vivante
            live_sh = self.shards[5]
            lbl = src_sh.get_label(s_loc)
            live_src_gid = live_sh.add_node_live(lbl)
            _, live_loc = unpack_gid(live_src_gid)
            sc_uid = live_sh.add_edge_live(live_loc, dst_gid, REL_IMPLIQUE, weight=res["weight"], hops=res["hops"])
        for dep_e in dep_edges:
            self.dep_index[dep_e].add(sc_uid)
        self._save_tms()
        res["myelinized_uid"] = sc_uid
        res["dep_edges"] = dep_edges
        return res

    def contradict_tms(self, src_gid: int, dst_gid: int) -> Dict:
        """Rétractation TMS O(k) avec verrou physique Tier 1 immuable."""
        t0 = time.perf_counter()
        s_sid, s_loc = unpack_gid(src_gid)
        src_sh = self.shards[s_sid]
        if src_sh.is_tier1_locked:
            return {
                "status": "BLOQUE_TIER1_IMMUABLE",
                "shard": src_sh.name,
                "elapsed_us": round((time.perf_counter() - t0) * 1e6, 2),
            }

        # Trouver arêtes directes (src_gid -> dst_gid) et les invalider
        queue: List[int] = []
        for e_uid, d_g, _rel, fl, _h, _w in src_sh.iter_outgoing(s_loc, limit=1024):
            if d_g == dst_gid and fl == FLAG_VALID:
                e_sid, e_idx = unpack_gid(e_uid)
                self.shards[e_sid].set_edge_flag(e_idx, FLAG_INVALIDATED_TMS)
                queue.append(e_uid)

        # Graver arête CONTREDIT si writable
        neg_uid = None
        if src_sh.is_writable:
            neg_uid = src_sh.add_edge_live(s_loc, dst_gid, REL_CONTREDIT, weight=0.98, flags=FLAG_CONTRADICTED)

        # Propagation BFS O(k) sur dep_index (zéro scan global)
        invalidated: List[int] = []
        visited: Set[int] = set(queue)
        while queue:
            broken = queue.pop(0)
            for sc_uid in list(self.dep_index.get(broken, ())):
                if sc_uid in visited:
                    continue
                visited.add(sc_uid)
                sc_sid, sc_idx = unpack_gid(sc_uid)
                if not self.shards[sc_sid].is_tier1_locked:
                    self.shards[sc_sid].set_edge_flag(sc_idx, FLAG_INVALIDATED_TMS)
                    invalidated.append(sc_uid)
                    queue.append(sc_uid)

        self._save_tms()
        return {
            "status": "INVALIDATED_OK",
            "neg_edge_uid": neg_uid,
            "invalidated_shortcuts": invalidated,
            "invalidated_count": len(invalidated),
            "scanned_edges": 0,
            "elapsed_us": round((time.perf_counter() - t0) * 1e6, 2),
        }
