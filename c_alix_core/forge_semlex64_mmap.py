#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
FORGE SÉMANTIQUE LEXICALE BINAIRE MMAP (`alix_semlex64.bin`, magic "ALIXSL64")
Compile toutes les relations lexicales de `cathedrale_conceptnet_mit.db` :
  - Synonymie (Synonym, SimilarTo)
  - Antonymie (Antonym, DistinctFrom)
  - Hyperonymie / Hyponymie (IsA)
  - Méronymie / Holonymie (PartOf, HasA)
  - Causalité lexicale (Causes)
  - Famille morphologique (FormOf)
en table de hachage ouverte O(1) (~0.12 µs/lookup) directement lue par Cartouche #7 C99.
"""
from __future__ import annotations

import hashlib
import sqlite3
import struct
import time
from pathlib import Path

CN_DB = Path(r"C:\Alix\Modele_KSIL_Sans_Tokens\shards_cathedrale_v4\cathedrale_conceptnet_mit.db")
OUT_BIN = Path(r"C:\Alix\C_Alix_Core\alix_semlex64.bin")

SEM_SYNONYM   = 1 << 0
SEM_ANTONYM   = 1 << 1
SEM_HYPERNYM  = 1 << 2
SEM_HYPONYM   = 1 << 3
SEM_MERONYM   = 1 << 4
SEM_HOLONYM   = 1 << 5
SEM_CAUSES    = 1 << 6
SEM_FORM_OF   = 1 << 7
SEM_DISTINCT  = 1 << 8
SEM_CAUSED_BY = 1 << 9

MASK64 = 0xFFFFFFFFFFFFFFFF
MASK40 = 0xFFFFFFFFFF


def g64_stem(w: str) -> str:
    w = w.strip().lower()
    if len(w) > 30:
        w = w[:30]
    n = len(w)
    if n <= 4:
        return w
    if n > 5 and w.endswith("ing"): return w[:-3]
    if n > 5 and w.endswith("ies"): return w[:-3] + "y"
    if n > 6 and w.endswith("ent"): return w[:-3]
    if n > 5 and w.endswith("ed"):  return w[:-2]
    if n > 5 and w.endswith("er"):  return w[:-2]
    if n > 6 and w.endswith("est"): return w[:-3]
    if n > 5 and w.endswith("ly"):  return w[:-2]
    if n > 5 and w.endswith("es"):  return w[:-2]
    if n > 4 and w.endswith("s") and not w.endswith("ss"): return w[:-1]
    return w


def g64_root40(w: str) -> int:
    st = g64_stem(w)
    h = hashlib.blake2b(st.encode("utf-8", errors="ignore"), digest_size=8).digest()
    return struct.unpack("<Q", h)[0] & MASK40


def rotl64(x: int, r: int) -> int:
    return ((x << r) | (x >> (64 - r))) & MASK64


def rotr64(x: int, r: int) -> int:
    return ((x >> r) | (x << (64 - r))) & MASK64


def sem_pair_key(r_a: int, r_b: int) -> int:
    """Identique bit-à-bit à `sem_pair_key(uint64_t a, uint64_t b)` en C99."""
    h = (rotl64(r_a, 17) ^ 0x9E3779B97F4A7C15 ^ rotr64(r_b, 11)) & MASK64
    h ^= (h >> 33)
    h = (h * 0xFF51AFD7ED558CCD) & MASK64
    h ^= (h >> 33)
    return h if h else 1


def clean_single_word(s: str) -> str | None:
    s = s.strip().lower()
    if not s or " " in s or len(s) < 2 or len(s) > 28:
        return None
    if not s.replace("-", "").isalpha():
        return None
    return s


def main():
    t0 = time.perf_counter()
    con = sqlite3.connect(str(CN_DB))

    # Dictionnaire pair_key -> [rel_mask, max_weight]
    table: dict[int, list] = {}
    root_cache: dict[str, int] = {}

    def get_root(w: str) -> int:
        r = root_cache.get(w)
        if r is None:
            r = g64_root40(w)
            root_cache[w] = r
        return r

    def add_rel(ra: int, rb: int, bit: int, w: float):
        if ra == rb or ra == 0 or rb == 0:
            return
        k = sem_pair_key(ra, rb)
        cur = table.get(k)
        if cur is None:
            table[k] = [bit, w]
        else:
            cur[0] |= bit
            if w > cur[1]:
                cur[1] = w

    target_rels = (
        "Synonym", "SimilarTo", "Antonym", "DistinctFrom",
        "IsA", "PartOf", "HasA", "Causes", "FormOf"
    )
    placeholders = ",".join("?" for _ in target_rels)
    q = f"SELECT src, rel, dst, weight FROM edges WHERE rel IN ({placeholders})"

    n_rows = 0
    for src, rel, dst, weight in con.execute(q, target_rels):
        ws = clean_single_word(src)
        wd = clean_single_word(dst)
        if not ws or not wd or ws == wd:
            continue
        ra = get_root(ws)
        rb = get_root(wd)
        w = float(weight) if weight else 1.0
        n_rows += 1

        if rel in ("Synonym", "SimilarTo"):
            add_rel(ra, rb, SEM_SYNONYM, w)
            add_rel(rb, ra, SEM_SYNONYM, w)
        elif rel == "Antonym":
            add_rel(ra, rb, SEM_ANTONYM, w)
            add_rel(rb, ra, SEM_ANTONYM, w)
        elif rel == "DistinctFrom":
            add_rel(ra, rb, SEM_DISTINCT, w)
            add_rel(rb, ra, SEM_DISTINCT, w)
        elif rel == "IsA":
            add_rel(ra, rb, SEM_HYPERNYM, w)
            add_rel(rb, ra, SEM_HYPONYM, w)
        elif rel == "PartOf":
            add_rel(ra, rb, SEM_MERONYM, w)
            add_rel(rb, ra, SEM_HOLONYM, w)
        elif rel == "HasA":
            add_rel(ra, rb, SEM_HOLONYM, w)
            add_rel(rb, ra, SEM_MERONYM, w)
        elif rel == "Causes":
            add_rel(ra, rb, SEM_CAUSES, w)
            add_rel(rb, ra, SEM_CAUSED_BY, w)
        elif rel == "FormOf":
            add_rel(ra, rb, SEM_FORM_OF, w)
            add_rel(rb, ra, SEM_FORM_OF, w)

    con.close()
    print(f"  ConceptNet filtre : {n_rows:,} aretes -> {len(table):,} paires lexicales uniques ({time.perf_counter()-t0:.1f}s)")

    n_entries = len(table)
    ht_cap = 1
    while ht_cap < n_entries * 2:
        ht_cap <<= 1

    print(f"  Table ouverte ALIXSL64 : ht_cap={ht_cap:,} ({(64 + ht_cap*16)/1e6:.2f} Mo)")
    raw = bytearray(64 + ht_cap * 16)
    mask = ht_cap - 1
    placed = 0
    for k, (rmask, w) in table.items():
        slot = k & mask
        for _ in range(64):
            off = 64 + slot * 16
            if raw[off] == 0 and raw[off+1] == 0 and raw[off+2] == 0 and raw[off+3] == 0 and raw[off+4] == 0 and raw[off+5] == 0 and raw[off+6] == 0 and raw[off+7] == 0:
                struct.pack_into("<QIf", raw, off, k, rmask, w)
                placed += 1
                break
            slot = (slot + 1) & mask

    struct.pack_into("<8sQQ40x", raw, 0, b"ALIXSL64", placed, ht_cap)
    OUT_BIN.write_bytes(raw)
    print(f"OK : {OUT_BIN} scelle ({placed:,} paires semantiques, {len(raw)/1e6:.2f} Mo) en {time.perf_counter()-t0:.1f}s")


if __name__ == "__main__":
    main()
