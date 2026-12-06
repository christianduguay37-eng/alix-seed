#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
FORGE DU GRAPHE CONTEXTUEL BINAIRE MMAP 64 BITS (`alix_paths64.bin`, magic "ALIXP641")
Utilise directement `alix_g64_extract_paths` de `alix_core.dll` (C99 pur) pour garantir
une identité bit-à-bit entre la forge et l'inférence en O(1) (~0,15 µs/lookup).
"""
from __future__ import annotations

import ctypes
import math
import sqlite3
import struct
import time
from collections import Counter
from pathlib import Path

DLL_PATH = Path(r"C:\Alix\C_Alix_Core\alix_core.dll")
DB_DIR = Path(r"C:\Alix\Modele_KSIL_Sans_Tokens\shards_cathedrale_v4")
MAN_DB = DB_DIR / "cathedrale_manuels_logique.db"
WIKI_DB = DB_DIR / "cathedrale_wikipedia_souveraine.db"
OUT_BIN = Path(r"C:\Alix\C_Alix_Core\alix_paths64.bin")


def main():
    t0 = time.perf_counter()
    lib = ctypes.CDLL(str(DLL_PATH))
    lib.alix_g64_extract_paths.argtypes = [
        ctypes.c_char_p,
        ctypes.POINTER(ctypes.c_uint64),
        ctypes.c_int,
    ]
    lib.alix_g64_extract_paths.restype = ctypes.c_int

    buf = (ctypes.c_uint64 * 64)()
    counts: Counter[int] = Counter()
    n_docs = 0

    def feed_text(txt: str):
        nonlocal n_docs
        if not txt:
            return
        # Découpe en phrases courtes pour ne pas saturer la fenêtre 64 mots
        for sent in txt.split(". "):
            if len(sent) < 12:
                continue
            n = lib.alix_g64_extract_paths(sent[:360].encode("utf-8", errors="ignore"), buf, 64)
            for i in range(n):
                counts[buf[i]] += 1
        n_docs += 1

    if MAN_DB.exists():
        con = sqlite3.connect(str(MAN_DB))
        for (txt,) in con.execute("SELECT text FROM facts WHERE source != 'BigBench_Logique' LIMIT 160000"):
            feed_text(txt)
        con.close()
        print(f"  Pilier 17 Manuels : {n_docs:,} docs -> {len(counts):,} chemins bruts ({time.perf_counter()-t0:.1f}s)")

    if WIKI_DB.exists():
        con = sqlite3.connect(str(WIKI_DB))
        for title, lead in con.execute("SELECT title, lead FROM articles WHERE lang IN ('en','fr') LIMIT 120000"):
            feed_text(f"{title}. {lead or ''}")
        con.close()
        print(f"  + Wikipedia EN/FR : {n_docs:,} docs -> {len(counts):,} chemins bruts ({time.perf_counter()-t0:.1f}s)")

    # Filtre count >= 2 pour garder uniquement les chemins contextuels récurrents & fiables
    filtered = [(k, c) for k, c in counts.items() if c >= 2 and k != 0]
    filtered.sort(key=lambda x: x[1], reverse=True)
    # Plafonne à 2 000 000 chemins les plus fréquents (HT cap 4M = 64 Mo propre en RAM)
    if len(filtered) > 2_000_000:
        filtered = filtered[:2_000_000]

    n_entries = len(filtered)
    ht_cap = 1
    while ht_cap < n_entries * 2:
        ht_cap <<= 1

    print(f"  Construction table ouverte : {n_entries:,} chemins retenus | ht_cap={ht_cap:,} ({(64 + ht_cap*16)/1e6:.2f} Mo)")
    raw = bytearray(64 + ht_cap * 16)
    struct.pack_into("<8sQQ40x", raw, 0, b"ALIXP641", n_entries, ht_cap)

    mask = ht_cap - 1
    placed = 0
    for k, c in filtered:
        slot = k & mask
        for _ in range(64):
            off = 64 + slot * 16
            if raw[off] == 0 and raw[off+1] == 0 and raw[off+2] == 0 and raw[off+3] == 0 and raw[off+4] == 0 and raw[off+5] == 0 and raw[off+6] == 0 and raw[off+7] == 0:
                w = float(math.log1p(c))
                struct.pack_into("<QfI", raw, off, k, w, min(c, 0xFFFFFFFF))
                placed += 1
                break
            slot = (slot + 1) & mask

    # Met à jour le nombre exact placé
    struct.pack_into("<8sQQ40x", raw, 0, b"ALIXP641", placed, ht_cap)
    OUT_BIN.write_bytes(raw)
    print(f"OK : {OUT_BIN} scelle ({placed:,} chemins 64-bit, {len(raw)/1e6:.2f} Mo) en {time.perf_counter()-t0:.1f}s")


if __name__ == "__main__":
    main()
