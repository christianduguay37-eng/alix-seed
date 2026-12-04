#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  🌍⚛️🧠 FORGE SHARD 07 — SAVOIR UNIVERSEL & LOIS NATURELLES EN MMAP (0 NEURONAL)
================================================================================
  Compile TOUT le savoir factuel souverain dans `shard_07_savoir_universel`
  (format CSR mmap `AlixCerveauV4`, montage < 10 ms, traversée < 0,3 ms) :
    1. Pilier 15 Wikipédia (`392 278` articles EN) : définitions de tête + relations
    2. Pilier 16 WordNet (`117k` synsets) : synonymes, hypernymes, méronymes, antonymes
    3. MoteurDeductifCausal v10 (`alix_causal_backend_v10.db`, 32k+ lois causales)
    4. Pilier 17 Massif (`638 230` blocs scientifiques) : extraction étendue + ancres 1-mot
    5. Savoirs Structurés (`cathedrale_savoirs_structures.db`, 186 Mo)
================================================================================
"""

from __future__ import annotations

import json
import math
import re
import sqlite3
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Dict, List, Tuple

CERVEAU_DIR = Path(r"C:\Alix\Cerveau_Alix_V4")
if str(CERVEAU_DIR) not in sys.path:
    sys.path.insert(0, str(CERVEAU_DIR))

from cerveau_v4_engine import (
    FLAG_SHARD_NORMAL,
    FLAG_VALID,
    REL_CAUSE,
    REL_CONTREDIT,
    REL_EGAL_A,
    REL_IMPLIQUE,
    REL_IS_A,
    REL_PART_OF,
    REL_USED_FOR,
    ShardBuilderV4,
    unpack_gid,
)
from forge_shard06_physique_logique import (
    BAD_CONCEPTS,
    STOP_EDGE,
    VERB_RX,
    VERB_TO_REL,
    extract_np,
)

DB_DIR = Path(r"C:\Alix\Modele_KSIL_Sans_Tokens\shards_cathedrale_v4")
WIKI_DB = DB_DIR / "cathedrale_wikipedia_souveraine.db"
MAN_DB = DB_DIR / "cathedrale_manuels_logique.db"
SAV_DB = DB_DIR / "cathedrale_savoirs_structures.db"
CAUSAL_DB = Path(r"C:\Alix\SAUVEGARDE_ALIX\Cerveau Alix\_Unification_Alix\data\alix_causal_backend_v10.db")
MANIFEST_PATH = CERVEAU_DIR / "manifeste_cerveau_v4.json"

WORD_RX = re.compile(r"[a-z][a-z0-9\-]{2,24}")


def _clean_concept(raw: str) -> str:
    s = re.sub(r"\([^)]*\)", "", raw).strip().lower()
    words = WORD_RX.findall(s)
    while words and words[0] in STOP_EDGE:
        words.pop(0)
    while words and words[-1] in STOP_EDGE:
        words.pop()
    if not words or len(words) > 3:
        return ""
    c = " ".join(words)
    if len(c) < 3 or len(c) > 42 or c in BAD_CONCEPTS:
        return ""
    return c


def _ingest_wordnet(triples: Counter) -> int:
    """Ingère les relations exactes WordNet (synonymes, hypernymes, méronymes, antonymes)."""
    added = 0
    try:
        from nltk.corpus import wordnet as wn
        for ss in wn.all_synsets():
            lemmas = [l.name().replace("_", " ").lower() for l in ss.lemmas()]
            lemmas = [_clean_concept(x) for x in lemmas]
            lemmas = [x for x in lemmas if x][:4]
            if not lemmas:
                continue
            head = lemmas[0]
            # Synonymes
            for syn in lemmas[1:]:
                if syn != head:
                    triples[(head, REL_EGAL_A, syn)] += 3
                    triples[(syn, REL_EGAL_A, head)] += 3
                    added += 2
            # Hypernymes (IS_A)
            for hyp in ss.hypernyms()[:3]:
                h_name = _clean_concept(hyp.lemmas()[0].name().replace("_", " "))
                if h_name and h_name != head:
                    triples[(head, REL_IS_A, h_name)] += 3
                    added += 1
            # Méronymes (PART_OF)
            for mer in (ss.part_meronyms() + ss.substance_meronyms())[:3]:
                m_name = _clean_concept(mer.lemmas()[0].name().replace("_", " "))
                if m_name and m_name != head:
                    triples[(m_name, REL_PART_OF, head)] += 3
                    added += 1
            # Antonymes (CONTREDIT)
            for l in ss.lemmas()[:3]:
                src = _clean_concept(l.name().replace("_", " "))
                if not src:
                    continue
                for ant in l.antonyms()[:2]:
                    dst = _clean_concept(ant.name().replace("_", " "))
                    if dst and dst != src:
                        triples[(src, REL_CONTREDIT, dst)] += 4
                        triples[(dst, REL_CONTREDIT, src)] += 4
                        added += 2
    except Exception as exc:
        print(f"   ⚠️ WordNet skip: {exc}", flush=True)
    return added


def _ingest_causal_v10(triples: Counter) -> int:
    """Ingère les lois vérifiées du MoteurDeductifCausal v10."""
    if not CAUSAL_DB.exists():
        return 0
    added = 0
    rel_map = {
        "CAUSE": REL_CAUSE,
        "PROVOQUE": REL_CAUSE,
        "PRODUIT": REL_CAUSE,
        "IMPLIQUE": REL_IMPLIQUE,
        "NECESSITE": REL_IMPLIQUE,
        "EST_UN": REL_IS_A,
        "IS_A": REL_IS_A,
        "PARTIE_DE": REL_PART_OF,
        "CONTIENT": REL_PART_OF,
        "UTILISE_POUR": REL_USED_FOR,
        "EGAL_A": REL_EGAL_A,
        "CONTREDIT": REL_CONTREDIT,
        "INHIBITE": REL_CONTREDIT,
        "OPPOSE": REL_CONTREDIT,
    }
    try:
        con = sqlite3.connect(str(CAUSAL_DB))
        tables = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
        for tbl in tables:
            cols = [c[1].lower() for c in con.execute(f"PRAGMA table_info({tbl})").fetchall()]
            if {"sujet", "relation", "objet"} <= set(cols):
                for s, r, o in con.execute(f"SELECT sujet, relation, objet FROM {tbl}"):
                    sc = _clean_concept(str(s or ""))
                    oc = _clean_concept(str(o or ""))
                    if sc and oc and sc != oc:
                        rid = rel_map.get(str(r or "").upper(), REL_IMPLIQUE)
                        triples[(sc, rid, oc)] += 4
                        added += 1
        con.close()
    except Exception as exc:
        print(f"   ⚠️ Causal v10 skip: {exc}", flush=True)
    return added


def _ingest_wikipedia(triples: Counter) -> int:
    """Ingère les 392 278 articles Wikipédia EN : définition de tête + relations verbales du lead."""
    if not WIKI_DB.exists():
        return 0
    added = 0
    con = sqlite3.connect(str(WIKI_DB))
    cur = con.execute("SELECT title, lead FROM articles WHERE lang = 'en'")
    n = 0
    for title, lead in cur:
        n += 1
        if not title or not lead:
            continue
        t_clean = _clean_concept(str(title))
        lead_s = str(lead)[:500]
        # 1. Définition de tête : "<Title> is a/an ..."
        if t_clean:
            m_def = re.search(r"\b(?:is|are|was|were)\s+(?:an?|the)\s+([a-z][a-z0-9\-\s]{2,45}?)(?:[.,;(]|that|which|who|in\s|of\s|with\s|for\s)", lead_s[:220], re.I)
            if m_def:
                d_clean = _clean_concept(m_def.group(1))
                if d_clean and d_clean != t_clean:
                    triples[(t_clean, REL_IS_A, d_clean)] += 2
                    added += 1
        # 2. Relations verbales causales / taxonomiques dans le lead
        for m in VERB_RX.finditer(lead_s):
            spec = VERB_TO_REL.get(m.group(0).lower())
            if spec is None:
                continue
            rel, rev = spec
            s = extract_np(lead_s[max(0, m.start() - 50):m.start()], take_right=False)
            d = extract_np(lead_s[m.end():min(len(lead_s), m.end() + 50)], take_right=True)
            if rev:
                s, d = d, s
            if s and d and s != d:
                triples[(s, rel, d)] += 1
                added += 1
        if n % 100000 == 0:
            print(f"   ... Wiki {n:,} articles -> {added:,} arêtes extraites", flush=True)
    con.close()
    return added


def _ingest_p17_extended(triples: Counter) -> int:
    """Ingère les 638k blocs Pilier 17 (OpenStax / Open-Phi / SciQ / QASC) avec ancrage 1-mot + syntagmes."""
    if not MAN_DB.exists():
        return 0
    added = 0
    con = sqlite3.connect(str(MAN_DB))
    cur = con.execute("SELECT text FROM facts WHERE source != 'BigBench_Logique'")
    n = 0
    for (txt,) in cur:
        n += 1
        if not txt:
            continue
        t = txt[:1400]
        for m in VERB_RX.finditer(t):
            spec = VERB_TO_REL.get(m.group(0).lower())
            if spec is None:
                continue
            rel, rev = spec
            s = extract_np(t[max(0, m.start() - 55):m.start()], take_right=False)
            d = extract_np(t[m.end():min(len(t), m.end() + 55)], take_right=True)
            if rev:
                s, d = d, s
            if s and d and s != d:
                triples[(s, rel, d)] += 2
                added += 1
                # Ancrage tête-de-syntagme (dernier mot significatif) pour maximiser les connexions 1-mot dans le graphe
                sw = s.split()[-1]
                dw = d.split()[-1]
                if sw != dw and len(sw) >= 4 and len(dw) >= 4 and sw not in BAD_CONCEPTS and dw not in BAD_CONCEPTS:
                    if sw != s or dw != d:
                        triples[(sw, rel, dw)] += 1
                        added += 1
        if n % 200000 == 0:
            print(f"   ... Pilier 17 {n:,} blocs -> {added:,} arêtes extraites", flush=True)
    con.close()
    return added


def main():
    t0 = time.perf_counter()
    print("=" * 84, flush=True)
    print("🌍⚛️🧠 FORGE SHARD 07 — SAVOIR UNIVERSEL EN MMAP (WIKI + WORDNET + CAUSAL + P17)", flush=True)
    print("=" * 84, flush=True)

    triples: Counter = Counter()

    n_wn = _ingest_wordnet(triples)
    print(f"   [1/4] WordNet 117k synsets   : +{n_wn:,} arêtes ({time.perf_counter()-t0:.1f} s)", flush=True)

    n_ca = _ingest_causal_v10(triples)
    print(f"   [2/4] Causal v10             : +{n_ca:,} arêtes ({time.perf_counter()-t0:.1f} s)", flush=True)

    n_wk = _ingest_wikipedia(triples)
    print(f"   [3/4] Wikipédia 392k EN      : +{n_wk:,} arêtes ({time.perf_counter()-t0:.1f} s)", flush=True)

    n_p17 = _ingest_p17_extended(triples)
    print(f"   [4/4] Pilier 17 638k étendu  : +{n_p17:,} arêtes ({time.perf_counter()-t0:.1f} s)", flush=True)

    print(f"   📊 Total brut : {len(triples):,} triplets uniques ({time.perf_counter()-t0:.1f} s)", flush=True)

    # Filtrage qualité : garder tout triplet avec score >= 2 OU connectant deux concepts fréquents
    node_freq: Counter = Counter()
    for (s, _r, d), cnt in triples.items():
        node_freq[s] += cnt
        node_freq[d] += cnt

    by_src: Dict[str, List[Tuple[float, int, str]]] = {}
    kept_cnt = 0
    for (s, rel, d), cnt in triples.items():
        if cnt >= 2 or (node_freq[s] >= 3 and node_freq[d] >= 3):
            w = min(0.99, round(0.78 + 0.05 * math.log1p(cnt), 4))
            by_src.setdefault(s, []).append((w, rel, d))
            kept_cnt += 1

    print(f"   ✅ Triplets conservés : {kept_cnt:,} répartis sur {len(by_src):,} nœuds sources", flush=True)

    builder = ShardBuilderV4(
        shard_id=7,
        name="savoir_universel",
        domain_desc="savoir universel wikipedia wordnet pilier17 lois naturelles causalite taxonomie antonymes",
        shard_flags=FLAG_SHARD_NORMAL,
    )

    for s, lst in by_src.items():
        if len(lst) > 150:
            lst.sort(key=lambda x: x[0], reverse=True)
            lst = lst[:150]
        sgid = builder.get_or_add_node(s)
        _sid, sloc = unpack_gid(sgid)
        for w, rel, d in lst:
            dgid = builder.get_or_add_node(d)
            builder.add_edge(sloc, dgid, rel, weight=w, hops=1, flags=FLAG_VALID)

    meta = builder.write_to_disk(CERVEAU_DIR)
    print(f"   💾 Shard 07 écrit : {meta['nodes']:,} nœuds | {meta['edges']:,} arêtes | {meta['total_mb']:.2f} Mo en {meta['build_s']:.2f} s", flush=True)

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    shards = [sh for sh in manifest["shards"] if sh["shard_id"] != 7]
    shards.append(meta)
    shards.sort(key=lambda x: x["shard_id"])
    manifest["shards"] = shards
    manifest["total_nodes"] = sum(sh["nodes"] for sh in shards)
    manifest["total_edges"] = sum(sh["edges"] for sh in shards)
    manifest["total_mb"] = round(sum(sh.get("total_mb", 0.0) for sh in shards), 2)
    manifest["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    tmp_m = MANIFEST_PATH.with_suffix(".json.tmp")
    tmp_m.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp_m.replace(MANIFEST_PATH)

    print("=" * 84, flush=True)
    print(
        f"✅ SHARD 07 SAVOIR UNIVERSEL SCELLÉ DANS LE MMAP !\n"
        f"   Cerveau Alix V4 total : {manifest['total_nodes']:,} nœuds | {manifest['total_edges']:,} arêtes | {manifest['total_mb']:.2f} Mo\n"
        f"   Durée totale : {time.perf_counter() - t0:.1f} s",
        flush=True,
    )
    print("=" * 84, flush=True)


if __name__ == "__main__":
    main()
