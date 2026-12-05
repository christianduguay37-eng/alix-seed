#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
================================================================================
  FORGE PPMI/SVD SOUVERAINE (100 % ALGÈBRE LINÉAIRE, 0 NEURONE, 0 POIDS EXTERNE)
================================================================================
  Calcule une matrice SPPMI (Shifted Positive Pointwise Mutual Information) sur
  la Cathédrale locale (Pilier 17 Manuels/OpenStax + Pilier 15 Wikipédia), puis
  extrait les 128 composantes principales par SVD creuse (Levy & Goldberg 2014).

  Sortie binaire plate pour Cartouche #5 C99 SIMD AVX2 (`alix_ppmi_svd.bin`) :
    - Header 64 octets : magic="ALIXVEC1", vocab_size(I), dim(I), ht_cap(I), pad(44x)
    - Table HT (ht_cap * 16B) : nh64(Q), idx(I), idf(f)  [BLAKE2b-64 identique à C-Core]
    - Matrice vecteurs (vocab_size * 128 * 4B) : float32 normalisés L2 (alignés 32B AVX2)
================================================================================
"""
from __future__ import annotations

import hashlib
import math
import re
import sqlite3
import struct
import time
from collections import Counter
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import svds

DB_DIR = Path(r"C:\Alix\Modele_KSIL_Sans_Tokens\shards_cathedrale_v4")
MAN_DB = DB_DIR / "cathedrale_manuels_logique.db"
WIKI_DB = DB_DIR / "cathedrale_wikipedia_souveraine.db"
OUT_BIN = Path(r"C:\Alix\C_Alix_Core\alix_ppmi_svd.bin")

VOCAB_MAX = 32768
HT_CAP = 65536  # puissance de 2 > 1.5 * VOCAB_MAX
DIM = 128
WINDOW = 5

STOP_EN = {
    "the","and","for","that","with","from","this","are","was","were","have","has",
    "had","been","which","what","when","where","who","how","why","into","onto",
    "about","between","during","after","before","above","below","under","over",
    "they","them","their","there","these","those","then","than","such","each",
    "some","many","most","more","very","also","only","just","can","will","would",
    "could","should","may","might","must","does","did","done","being","its",
    "one","two","all","any","both","other","same","different","not","but","you",
    "your","our","his","her","she","him","who","whom","whose","while","because",
    "through","since","until","although","though","however","therefore","thus",
    "within","without","across","against","among","around","behind","beside",
    "beyond","near","toward","towards","upon","via","per","etc","use","used",
    "using","make","made","like","well","way","even","much","first","new","now",
}

TOK_RE = re.compile(r"[a-z][a-z0-9_-]{2,24}")


def blake2b_64(word: str) -> int:
    h = struct.unpack("<Q", hashlib.blake2b(word.encode("utf-8"), digest_size=8).digest())[0]
    return h if h != 0 else 1


def iter_texts():
    if MAN_DB.exists():
        con = sqlite3.connect(str(MAN_DB))
        cur = con.execute("SELECT text FROM facts WHERE source != 'BigBench_Logique' LIMIT 160000")
        for (txt,) in cur:
            if txt and len(txt) > 30:
                yield txt[:800]
        con.close()
    if WIKI_DB.exists():
        con = sqlite3.connect(str(WIKI_DB))
        cur = con.execute("SELECT title, lead FROM articles WHERE lang = 'en' LIMIT 70000")
        for title, lead in cur:
            if lead and len(lead) > 40:
                yield f"{title} {lead[:650]}"
        con.close()


def main():
    t0 = time.perf_counter()
    print("1/4 Collecte du vocabulaire sur la Cathedrale (P17 + Wiki)...", flush=True)
    df = Counter()
    docs_toks = []
    n_docs = 0
    for txt in iter_texts():
        toks = [w for w in TOK_RE.findall(txt.lower()) if w not in STOP_EN]
        if len(toks) < 5:
            continue
        docs_toks.append(toks[:80])
        for w in set(toks[:80]):
            df[w] += 1
        n_docs += 1

    vocab = [w for w, c in df.most_common(VOCAB_MAX) if c >= 8]
    v_size = len(vocab)
    w2i = {w: i for i, w in enumerate(vocab)}
    idfs = np.array([math.log((n_docs + 1.0) / (df[w] + 1.0)) for w in vocab], dtype=np.float32)
    print(f"    {n_docs:,} blocs -> vocab={v_size:,} mots en {time.perf_counter()-t0:.1f}s", flush=True)

    print("2/4 Construction matrice de co-occurrence creuse (fenetre +/-5)...", flush=True)
    t1 = time.perf_counter()
    rows, cols, vals = [], [], []
    # Accumulation par lots pour garder la RAM basse
    pair_counts = Counter()
    for d_idx, toks in enumerate(docs_toks):
        ids = [w2i[w] for w in toks if w in w2i]
        L = len(ids)
        for i in range(L):
            wi = ids[i]
            end = min(L, i + WINDOW + 1)
            for j in range(i + 1, end):
                wj = ids[j]
                if wi != wj:
                    a, b = (wi, wj) if wi < wj else (wj, wi)
                    pair_counts[(a, b)] += 1
        if (d_idx + 1) % 60000 == 0:
            # Pruning léger des paires uniques pour rester rapide et propre
            if len(pair_counts) > 12_000_000:
                pair_counts = Counter({k: v for k, v in pair_counts.items() if v >= 2})

    # Filtrer paires >= 3 pour la netteté statistique
    r_list, c_list, v_list = [], [], []
    for (a, b), cnt in pair_counts.items():
        if cnt >= 3:
            r_list.append(a); c_list.append(b); v_list.append(float(cnt))
            r_list.append(b); c_list.append(a); v_list.append(float(cnt))
    del pair_counts, docs_toks

    mat = coo_matrix((np.array(v_list, dtype=np.float32), (np.array(r_list, dtype=np.int32), np.array(c_list, dtype=np.int32))), shape=(v_size, v_size)).tocsr()
    del r_list, c_list, v_list
    print(f"    Matrice CSR : {mat.nnz:,} co-occurrences non-nulles en {time.perf_counter()-t1:.1f}s", flush=True)

    print("3/4 Calcul SPPMI + SVD creuse (k=128, 0 neurone)...", flush=True)
    t2 = time.perf_counter()
    row_sum = np.asarray(mat.sum(axis=1)).ravel() + 1e-9
    total = float(row_sum.sum())
    # SPPMI sur les entrées non-nulles uniquement
    coo = mat.tocoo()
    pmi = np.log((coo.data * total) / (row_sum[coo.row] * row_sum[coo.col])) - math.log(2.0)
    mask = pmi > 0.0
    sppmi = coo_matrix((pmi[mask].astype(np.float32), (coo.row[mask], coo.col[mask])), shape=(v_size, v_size)).tocsr()
    del mat, coo, pmi, mask

    u, s, _ = svds(sppmi, k=DIM)
    # Trier par valeur singulière décroissante et pondérer par sqrt(s)
    order = np.argsort(s)[::-1]
    u = u[:, order]
    s = s[order]
    vecs = (u * np.sqrt(np.maximum(s, 1e-9))).astype(np.float32)
    norms = np.linalg.norm(vecs, axis=1, keepdims=True)
    norms[norms < 1e-9] = 1.0
    vecs /= norms
    print(f"    SVD 128d terminee en {time.perf_counter()-t2:.1f}s", flush=True)

    print(f"4/4 Ecriture binaire plat mmap -> {OUT_BIN}...", flush=True)
    ht_mask = HT_CAP - 1
    ht_bytes = bytearray(HT_CAP * 16)
    pack_ht = struct.Struct("<QIf").pack_into
    unpack_u64 = struct.Struct("<Q").unpack_from
    for idx, w in enumerate(vocab):
        nh = blake2b_64(w)
        slot = nh & ht_mask
        while unpack_u64(ht_bytes, slot * 16)[0] != 0:
            slot = (slot + 1) & ht_mask
        pack_ht(ht_bytes, slot * 16, nh, idx, float(idfs[idx]))

    with open(OUT_BIN, "wb") as f:
        f.write(struct.pack("<8sIII44x", b"ALIXVEC1", v_size, DIM, HT_CAP))
        f.write(ht_bytes)
        f.write(np.ascontiguousarray(vecs, dtype=np.float32).tobytes())

    sz_mb = OUT_BIN.stat().st_size / (1024 * 1024)
    print(f"OK! {OUT_BIN} ({sz_mb:.2f} Mo) forge en {time.perf_counter()-t0:.1f}s", flush=True)

    # Mini test de contrôle qualité sémantique (paraphrases pures!)
    for probe in ("chloroplast", "glucose", "photosynthesis", "mitochondria", "variance", "algorithm"):
        if probe in w2i:
            sims = vecs @ vecs[w2i[probe]]
            top = np.argsort(sims)[::-1][1:7]
            nn = ", ".join(f"{vocab[i]}({sims[i]:.2f})" for i in top)
            print(f"  [{probe:14s}] -> {nn}")


if __name__ == "__main__":
    main()
