#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
================================================================================
  FORGE INDEX INVERSÉ BINAIRE MMAP (ALIXINV1) — RÉVEIL DES 3,6M NŒUDS DORMANTS
================================================================================
  Indexe en binaire plat zéro-copie TOUS les mots des labels dans :
    - shard_01_exocerveau       (24 206 nœuds)
    - shard_03_sciences_savoirs (3 215 469 nœuds — ArXiv, PubMed, Brevets, MIT...)
    - shard_04_code_ast         (4 729 nœuds)
    - shard_06_physique_logique (23 093 nœuds)
    - shard_07_savoir_universel (329 199 nœuds)

  Format binaire plat `alix_inv_v4.bin` (lu par MapViewOfFile en C99 < 1 ms) :
    - Header (64B) : magic="ALIXINV1", ht_cap(I), vocab_cnt(I), total_postings(Q), total_docs(Q), pad(32x)
    - Table HT (ht_cap * 16B) : nh64(Q, BLAKE2b-64), offset(I), count(I)
    - Postings (total_postings * 8B) : uint64 gid = (shard_id << 32) | local_slot (triés croissants!)
================================================================================
"""
from __future__ import annotations

import array
import hashlib
import re
import struct
import sys
import time
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, r"C:\Alix\Cerveau_Alix_V4")
from cerveau_v4_engine import AlixCerveauV4

OUT_BIN = Path(r"C:\Alix\C_Alix_Core\alix_inv_v4.bin")
TARGET_SHARDS = (1, 3, 4, 6, 7)
HT_CAP = 262144       # 2^18 slots (jusqu'à ~160k mots distincts)
MAX_POSTINGS_PER_WORD = 4096  # Garde les mots précis rapides en intersection C99

STOP_WORDS = {
    "the","and","for","that","with","from","this","are","was","were","have","has",
    "had","been","which","what","when","where","who","how","why","into","onto",
    "about","between","during","after","before","above","below","under","over",
    "they","them","their","there","these","those","then","than","such","each",
    "some","many","most","more","very","also","only","just","can","will","would",
    "could","should","may","might","must","does","did","done","being","its",
    "one","two","all","any","both","other","same","different","not","but","via",
    "using","based","study","analysis","model","models","method","methods","approach",
    "system","systems","new","data","time","high","low","non","pre","sub","arxiv",
    "pilier","src","train","test","eval","les","des","une","pour","dans","sur",
}

TOK_RE = re.compile(r"[a-z][a-z0-9]{2,22}")


def blake2b_64(word: str) -> int:
    h = struct.unpack("<Q", hashlib.blake2b(word.encode("utf-8"), digest_size=8).digest())[0]
    return h if h != 0 else 1


def main():
    t0 = time.perf_counter()
    c = AlixCerveauV4(r"C:\Alix\Cerveau_Alix_V4")
    postings: dict[str, array.array] = {}
    total_docs = 0

    for sid in TARGET_SHARDS:
        if sid not in c.shards:
            continue
        sh = c.shards[sid]
        n = sh.node_cnt
        sid_hi = (sid & 0xFFFF) << 32
        t_sh = time.perf_counter()
        # Lecture directe sur `.str` + `.soff` via mmap pour vitesse maximale
        import mmap
        f_soff = open(Path(r"C:\Alix\Cerveau_Alix_V4") / f"{sh.stem}.soff", "rb")
        f_str = open(Path(r"C:\Alix\Cerveau_Alix_V4") / f"{sh.stem}.str", "rb")
        soff = mmap.mmap(f_soff.fileno(), 0, access=mmap.ACCESS_READ)
        sraw = mmap.mmap(f_str.fileno(), 0, access=mmap.ACCESS_READ)
        unpack_u64 = struct.Struct("<Q").unpack_from

        # Échantillonnage stride=1 sur tous les shards (3,6M nœuds en ~25s)
        for slot in range(n):
            a = unpack_u64(soff, slot * 8)[0]
            b = unpack_u64(soff, (slot + 1) * 8)[0]
            if b <= a:
                continue
            lbl = sraw[a:b].decode("utf-8", errors="ignore").lower()
            # Retirer préfixe arxiv:YYMM.NNNNN pour ne pas polluer le vocabulaire
            if lbl.startswith("arxiv:"):
                sp = lbl.find(" ")
                if sp > 0:
                    lbl = lbl[sp + 1:]
            words = set(TOK_RE.findall(lbl))
            if not words:
                continue
            gid = sid_hi | slot
            for w in words:
                if w in STOP_WORDS:
                    continue
                arr = postings.get(w)
                if arr is None:
                    if len(postings) < 155000:
                        arr = array.array("Q", [gid])
                        postings[w] = arr
                else:
                    if len(arr) < MAX_POSTINGS_PER_WORD:
                        arr.append(gid)
            total_docs += 1
        soff.close(); sraw.close(); f_soff.close(); f_str.close()
        print(f"  Shard {sid} ({sh.name:18s}) : {n:>9,} noeuds indexes en {time.perf_counter()-t_sh:5.1f}s | vocab={len(postings):,}", flush=True)

    c.close()

    # Filtrer les mots trop rares (< 2 occurrences) sauf s'ils viennent des petits shards (1, 4, 6)
    kept = [(w, arr) for w, arr in postings.items() if len(arr) >= 2]
    print(f"Filtrage vocab : {len(postings):,} -> {len(kept):,} mots (>=2 docs)", flush=True)

    # Construire la table de hachage + flux contigu de postings (déjà triés croissants par sid puis slot !)
    ht_mask = HT_CAP - 1
    ht_bytes = bytearray(HT_CAP * 16)
    pack_ht = struct.Struct("<QII").pack_into
    unpack_u64 = struct.Struct("<Q").unpack_from

    cur_off = 0
    total_postings = sum(len(arr) for _, arr in kept)
    print(f"Ecriture binaire {OUT_BIN} ({total_postings:,} postings)...", flush=True)

    with open(OUT_BIN, "wb") as f:
        # Placeholder header + HT
        f.write(b"\x00" * (64 + HT_CAP * 16))
        for w, arr in kept:
            nh = blake2b_64(w)
            slot = nh & ht_mask
            while unpack_u64(ht_bytes, slot * 16)[0] != 0:
                slot = (slot + 1) & ht_mask
            cnt = len(arr)
            pack_ht(ht_bytes, slot * 16, nh, cur_off, cnt)
            f.write(arr.tobytes())
            cur_off += cnt
        # Revenir écrire Header + HT
        f.seek(0)
        f.write(struct.pack("<8sIIQQ32x", b"ALIXINV1", HT_CAP, len(kept), total_postings, total_docs))
        f.write(ht_bytes)

    sz_mb = OUT_BIN.stat().st_size / (1024 * 1024)
    print(f"OK! {OUT_BIN} ({sz_mb:.2f} Mo, {len(kept):,} mots, {total_postings:,} postings) forge en {time.perf_counter()-t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
