#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ALIX V13.0 — FORGE DES 4 BASES DE DONNÉES COMPLÈTES EN SHARDS KSILSHD4 + BASE FTS5 PROPOSITIONS
=================================================================================================
Transforme 4 bases complètes (~3,6 millions de faits/articles/synsets, 0 LLM, 0 GPU, 0 censure) :
  1. WordNet 3.1 complet (117 659 synsets NVMe)           -> shard_94_wordnet_rel.bin
  2. GenericsKB-Best complet (1 020 868 faits génériques) -> shard_93_genericskb_svo.bin
  3. ATOMIC-2020 complet (1 162 836 triplets causaux)     -> shard_92_atomic2020_causal.bin
  4. Wikipédia EN 392k + Pilier 17 638k + Savoirs 410k    -> shard_91_wiki_manuels_svo.bin
  5. Base SQLite FTS5 unifiée `cathedrale_generics_atomic.db` (~1,25M propositions atomiques BM25)
  6. Mise à jour atomique de `manifeste_cerveau_v4.json` + audit qualité complet (échantillons bruts).
"""
from __future__ import annotations

import json
import math
import os
import random
import re
import sqlite3
import sys
import time
import unicodedata
import zipfile
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import pyarrow.parquet as pq

CERVEAU_DIR = Path(r"C:\Alix\Cerveau_Alix_V4")
CORE_DIR = Path(r"C:\Alix\C_Alix_Core")
MANIFEST_PATH = CERVEAU_DIR / "manifeste_cerveau_v4.json"
DB_DIR = Path(r"C:\Alix\Modele_KSIL_Sans_Tokens\shards_cathedrale_v4")
BASE18_DIR = Path(r"C:\Alix\SAUVEGARDE_ALIX\Cerveau Alix\Cathedrale_du_Savoir_Universel\18_Bases_Conceptuelles_Narratives")
WORDNET_ZIP = Path(r"C:\Alix\SAUVEGARDE_ALIX\Cerveau Alix\Cathedrale_du_Savoir_Universel\16_Dictionnaire_Grammaire_FR_EN\nltk_data\corpora\wordnet.zip")
PROPS_DB_PATH = DB_DIR / "cathedrale_generics_atomic.db"
REPORT_PATH = CORE_DIR / "rapport_forge_bases_v13.json"

sys.path.insert(0, str(CERVEAU_DIR))
sys.path.insert(0, str(CORE_DIR))

from cerveau_v4_engine import (
    FLAG_SHARD_NORMAL,
    FLAG_VALID,
    REL_CAUSE,
    REL_CONTREDIT,
    REL_IMPLIQUE,
    REL_IS_A,
    REL_PART_OF,
    REL_USED_FOR,
    ShardBuilderV4,
    unpack_gid,
)
from forge_moisson_cathedrale_v12 import (
    STOP_HARVEST,
    _extract_from_text_chunk,
)

REL_NAMES = {
    REL_IMPLIQUE: "IMPLIQUE",
    REL_CAUSE: "CAUSE",
    REL_CONTREDIT: "CONTREDIT",
    REL_IS_A: "EST_UN",
    REL_PART_OF: "PART_OF",
    REL_USED_FOR: "SERT_A",
}

FLAG_CONTRADICTED = 2

STOP_NODE = set(STOP_HARVEST) | {
    "person", "people", "personx", "persony", "personz", "someone", "somebody", "anyone",
    "something", "nothing", "everything", "everyone", "none", "self", "oneself", "himself",
    "herself", "themselves", "being", "having", "doing", "making", "getting", "going",
    "a", "an", "the", "of", "to", "in", "on", "at", "by", "for", "as", "is", "are", "be",
    "and", "or", "not", "no", "it", "its", "he", "she", "we", "you", "they", "his", "her",
    "my", "our", "your", "their", "this", "that", "these", "those", "very", "really",
}


def norm_concept(raw: str, max_words: int = 3) -> str:
    if not raw:
        return ""
    s = raw.replace("_", " ").replace("-", " ")
    s = unicodedata.normalize("NFKD", s.strip().lower())
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = re.sub(r"[^a-z0-9\s]", " ", s)
    toks = [w for w in s.split() if w]
    # Retirer déterminants / pronoms en tête et queue
    while toks and toks[0] in ("a", "an", "the", "to", "be", "of", "in", "on", "for", "with", "his", "her", "their", "its", "my", "your", "some", "any", "personx", "persony", "personz"):
        toks.pop(0)
    while toks and toks[-1] in ("a", "an", "the", "to", "of", "in", "on", "at", "by", "for", "with"):
        toks.pop()
    if not toks or len(toks) > max_words:
        return ""
    if len(toks) == 1:
        w = toks[0]
        if len(w) < 3 or w.isdigit() or w in STOP_NODE:
            return ""
        return w
    if all(w in STOP_NODE or len(w) < 2 or w.isdigit() for w in toks):
        return ""
    out = " ".join(toks)
    if len(out) < 4 or len(out) > 42:
        return ""
    return out


def write_shard_and_audit(
    preferred_sid: int,
    name: str,
    domain_desc: str,
    edges: list[tuple[str, int, str, float]],
    seed: int = 42,
) -> tuple[dict, dict]:
    """Écrit un shard KSILSHD4 propre (mode LSM slot libre) et calcule l'audit qualité complet."""
    chosen_sid = preferred_sid
    # Toujours choisir un slot ID réellement libre (aucun shard_XX_*.bin existant) pour zéro collision !
    for cand_sid in range(preferred_sid, 70, -1):
        if not list(CERVEAU_DIR.glob(f"shard_{cand_sid:02d}_*.bin")):
            chosen_sid = cand_sid
            break

    builder = ShardBuilderV4(
        shard_id=chosen_sid,
        name=name,
        domain_desc=domain_desc,
        shard_flags=FLAG_SHARD_NORMAL,
    )
    for s, rel, d, w in edges:
        sgid = builder.get_or_add_node(s)
        _, sloc = unpack_gid(sgid)
        dgid = builder.get_or_add_node(d)
        fl = FLAG_CONTRADICTED if rel == REL_CONTREDIT else FLAG_VALID
        builder.add_edge(sloc, dgid, rel, weight=round(float(w), 4), hops=1, flags=fl)

    meta = builder.write_to_disk(CERVEAU_DIR)

    rel_c = Counter(REL_NAMES.get(r, str(r)) for _, r, _, _ in edges)
    pairs = {(s, d) for s, _, d, _ in edges}
    sym_n = sum(1 for (s, d) in pairs if (d, s) in pairs)
    sym_pct = round(100.0 * sym_n / max(1, len(pairs)), 1)
    rel_pct = {k: round(100.0 * v / max(1, len(edges)), 1) for k, v in rel_c.most_common()}
    rng = random.Random(seed)
    sample15 = [
        f"{s} --[{REL_NAMES.get(r, r)}]--> {d} (w={w:.2f})"
        for s, r, d, w in rng.sample(edges, min(15, len(edges)))
    ]
    audit = {
        "shard_id": chosen_sid,
        "name": name,
        "nodes": meta["nodes"],
        "edges": meta["edges"],
        "total_mb": meta["total_mb"],
        "rel_pct": rel_pct,
        "symmetry_pct": sym_pct,
        "sample15": sample15,
    }
    print(f"  [SHARD {chosen_sid:02d} {name}] nodes={meta['nodes']:,d} | edges={meta['edges']:,d} | {meta['total_mb']:.2f} Mo | sym={sym_pct}% | {rel_pct}", flush=True)
    for s_ex in sample15[:6]:
        print(f"     ex: {s_ex}", flush=True)
    return meta, audit


# ==============================================================================
# 1. WORDNET 3.1 COMPLET (117 659 SYNSETS : HYPERNYMES, MÉRONYMES, CAUSES, ANTONYMES)
# ==============================================================================
def forge_wordnet_complete() -> tuple[dict, dict]:
    print("\n[1/5] FORGE WORDNET 3.1 COMPLET (117 659 synsets) ...", flush=True)
    t0 = time.perf_counter()
    pos_files = [
        ("n", "wordnet/data.noun"),
        ("v", "wordnet/data.verb"),
        ("a", "wordnet/data.adj"),
        ("r", "wordnet/data.adv"),
    ]
    syn_lemmas: dict[tuple[str, str], list[str]] = {}
    syn_ptrs: dict[tuple[str, str], list[tuple[str, str, str]]] = {}

    with zipfile.ZipFile(WORDNET_ZIP) as zf:
        for pos, entry in pos_files:
            raw = zf.read(entry).decode("utf-8", errors="ignore")
            for line in raw.splitlines():
                if not line or line[0] == " ":
                    continue
                head = line.split(" | ", 1)[0]
                toks = head.split()
                if len(toks) < 6:
                    continue
                off = toks[0]
                w_cnt = int(toks[3], 16)
                lemmas = []
                idx = 4
                for _ in range(w_cnt):
                    if idx >= len(toks):
                        break
                    lem = norm_concept(toks[idx], max_words=3)
                    if lem and lem not in lemmas:
                        lemmas.append(lem)
                    idx += 2
                if not lemmas or idx >= len(toks):
                    continue
                p_cnt = int(toks[idx])
                idx += 1
                ptrs = []
                for _ in range(p_cnt):
                    if idx + 3 >= len(toks):
                        break
                    sym, toff, tpos = toks[idx], toks[idx + 1], toks[idx + 2]
                    if tpos == "s":
                        tpos = "a"
                    ptrs.append((sym, tpos, toff))
                    idx += 4
                key = (pos, off)
                syn_lemmas[key] = lemmas[:2]
                syn_ptrs[key] = ptrs

    # Mapping strict des symboles WordNet vers atomes KSILSHD4
    PTR_MAP = {
        "@": (REL_IS_A, 0.90),       # Hypernym
        "@i": (REL_IS_A, 0.88),      # Instance hypernym
        "#m": (REL_PART_OF, 0.88),   # Member holonym (X part_of Y)
        "#s": (REL_PART_OF, 0.88),   # Substance holonym (X made/part_of Y)
        "#p": (REL_PART_OF, 0.90),   # Part holonym (X part_of Y)
        "*": (REL_IMPLIQUE, 0.86),   # Entailment
        ">": (REL_CAUSE, 0.90),      # Cause
        "!": (REL_CONTREDIT, 0.88),  # Antonym
    }
    edge_map: dict[tuple[str, int, str], float] = {}
    out_cnt: Counter = Counter()

    for key, ptrs in syn_ptrs.items():
        src_lems = syn_lemmas.get(key)
        if not src_lems:
            continue
        s0 = src_lems[0]
        for sym, tpos, toff in ptrs:
            if sym not in PTR_MAP:
                continue
            dst_lems = syn_lemmas.get((tpos, toff))
            if not dst_lems:
                continue
            rel, w = PTR_MAP[sym]
            d0 = dst_lems[0]
            if s0 == d0:
                continue
            if out_cnt[s0] >= 28:
                continue
            k = (s0, rel, d0)
            if k not in edge_map:
                edge_map[k] = w
                out_cnt[s0] += 1
            # Si 2e lemme courant sur un hypernyme / méronyme, relier aussi (couvre synonymes courants!)
            if len(src_lems) >= 2 and sym in ("@", "#p", ">", "!") and out_cnt[src_lems[1]] < 20:
                s1 = src_lems[1]
                if s1 != d0 and (s1, rel, d0) not in edge_map:
                    edge_map[(s1, rel, d0)] = w - 0.03
                    out_cnt[s1] += 1

    edges = [(s, r, d, w) for (s, r, d), w in edge_map.items()]
    print(f"  WordNet 3.1 parse en {time.perf_counter()-t0:.1f}s : {len(syn_lemmas):,d} synsets -> {len(edges):,d} aretes curees")
    return write_shard_and_audit(
        94,
        "wordnet_rel",
        "Graphe relationnel complet WordNet 3.1 (117 659 synsets : hypernymes EST_UN, meronymes PART_OF, causes CAUSE, entailments IMPLIQUE, antonymes CONTREDIT)",
        edges,
        seed=101,
    )


# ==============================================================================
# 2. GENERICSKB-BEST COMPLET (1 020 868 PROPOSITIONS GÉNÉRIQUES SCIENTIFIQUES)
# ==============================================================================
RE_GKB_ISA = re.compile(r"\b(?:isa|is an?|are|is a type of|is a kind of|is a form of|is a part of)\s+([a-z][a-z0-9\s-]{2,36})(?:[.,;]|$|\bthat\b|\bwhich\b|\bwho\b|\bwith\b|\bin\b|\bof\b)", re.I)
RE_GKB_CAUSE = re.compile(r"\b(?:causes?|produces?|creates?|generates?|triggers?|leads? to|results? in|prevents?|inhibits?|increases?|decreases?|reduces?)\s+(?:an?\s+|the\s+)?([a-z][a-z0-9\s-]{2,34})(?:[.,;]|$|\bin\b|\bof\b|\bto\b|\bby\b|\bfor\b)", re.I)
RE_GKB_USED = re.compile(r"\b(?:used (?:to|for)|helps? (?:to )?|serves? (?:to|as)|designed (?:to|for))\s+([a-z][a-z0-9\s-]{2,34})(?:[.,;]|$|\bin\b|\bof\b|\bwith\b)", re.I)
RE_GKB_PART = re.compile(r"\b(?:contains?|consists? of|composed of|made of|made up of)\s+(?:an?\s+|the\s+)?([a-z][a-z0-9\s-]{2,32})(?:[.,;]|$|\bin\b|\bof\b|\band\b|\bthat\b)", re.I)
RE_GKB_NEG = re.compile(r"\b(?:do not|does not|cannot|never|not a|not an|no longer|lack|lacks)\b", re.I)


def forge_genericskb_complete() -> tuple[dict, dict, list[tuple[str, str, float, str]]]:
    print("\n[2/5] FORGE GENERICSKB-BEST COMPLET (1 020 868 faits generiques) ...", flush=True)
    t0 = time.perf_counter()
    p = BASE18_DIR / "generics_kb_best.parquet"
    tbl = pq.read_table(p, columns=["source", "term", "generic_sentence", "score"])
    srcs = tbl["source"].to_pylist()
    terms = tbl["term"].to_pylist()
    sents = tbl["generic_sentence"].to_pylist()
    scores = tbl["score"].to_pylist()

    triple_score: dict[tuple[str, int, str], list[float]] = {}
    fts_rows: list[tuple[str, str, float, str]] = []

    for src, term, sent, sc in zip(srcs, terms, sents, scores):
        if not sent or len(sent) < 12 or len(sent) > 260:
            continue
        scf = float(sc or 0.0)
        # Garder TOUTES les propositions propres pour la base FTS5 BM25 !
        fts_rows.append((str(term or "").strip().lower(), f"GKB:{src}", round(scf, 3), sent.strip()))

        if scf < 0.35:
            continue
        subj = norm_concept(str(term or ""), max_words=3)
        if not subj:
            continue

        is_neg_sent = bool(RE_GKB_NEG.search(sent))
        extracted = False

        # Extraction ancrée directement sur la colonne `term` (sujet déjà curé!)
        m_isa = RE_GKB_ISA.search(sent)
        if m_isa and not is_neg_sent:
            obj = norm_concept(m_isa.group(1), max_words=3)
            if obj and obj != subj:
                rel = REL_PART_OF if "part of" in m_isa.group(0).lower() else REL_IS_A
                k = (subj, rel, obj)
                cur = triple_score.get(k)
                if cur is None:
                    triple_score[k] = [1.0, scf]
                else:
                    cur[0] += 1.0
                    if scf > cur[1]:
                        cur[1] = scf
                extracted = True

        if not extracted:
            m_c = RE_GKB_CAUSE.search(sent)
            if m_c:
                obj = norm_concept(m_c.group(1), max_words=3)
                if obj and obj != subj:
                    rel = REL_CONTREDIT if is_neg_sent else REL_CAUSE
                    k = (subj, rel, obj)
                    cur = triple_score.get(k)
                    if cur is None:
                        triple_score[k] = [1.0, scf]
                    else:
                        cur[0] += 1.0
                        if scf > cur[1]:
                            cur[1] = scf
                    extracted = True

        if not extracted and not is_neg_sent:
            m_u = RE_GKB_USED.search(sent)
            if m_u:
                obj = norm_concept(m_u.group(1), max_words=3)
                if obj and obj != subj:
                    k = (subj, REL_USED_FOR, obj)
                    cur = triple_score.get(k)
                    if cur is None:
                        triple_score[k] = [1.0, scf]
                    else:
                        cur[0] += 1.0
                        if scf > cur[1]:
                            cur[1] = scf
                    extracted = True

        if not extracted and not is_neg_sent:
            m_p = RE_GKB_PART.search(sent)
            if m_p:
                obj = norm_concept(m_p.group(1), max_words=3)
                if obj and obj != subj:
                    # "X contains Y" -> Y PART_OF X
                    k = (obj, REL_PART_OF, subj)
                    cur = triple_score.get(k)
                    if cur is None:
                        triple_score[k] = [1.0, scf]
                    else:
                        cur[0] += 1.0
                        if scf > cur[1]:
                            cur[1] = scf

    # Filtrer haute précision : cnt >= 2 OU score >= 0.85 (exclut les phrases isolées bruitées)
    by_src: dict[str, list[tuple[float, int, str, float]]] = defaultdict(list)
    for (s, rel, d), (cnt, msc) in triple_score.items():
        if cnt >= 2.0 or msc >= 0.85:
            w = min(0.92, 0.72 + 0.14 * msc + 0.03 * math.log1p(cnt))
            by_src[s].append((cnt * 0.5 + msc, rel, d, w))

    edges: list[tuple[str, int, str, float]] = []
    for s, lst in by_src.items():
        lst.sort(key=lambda x: (-x[0], x[1], x[2]))
        for _, rel, d, w in lst[:28]:
            edges.append((s, rel, d, w))

    print(f"  GenericsKB-Best traite en {time.perf_counter()-t0:.1f}s : {len(fts_rows):,d} faits FTS5 | {len(edges):,d} aretes graphe")
    meta, audit = write_shard_and_audit(
        93,
        "genericskb_svo",
        "GenericsKB-Best complet (1 020 868 propositions generiques scientifiques & encyclopediques -> EST_UN, CAUSE, PART_OF, SERT_A)",
        edges,
        seed=202,
    )
    return meta, audit, fts_rows


# ==============================================================================
# 3. ATOMIC-2020 COMPLET (1 162 836 TRIPLETS CAUSAUX, PHYSIQUES & NARRATIFS)
# ==============================================================================
def _clean_atomic_phrase(s: str) -> str:
    s = re.sub(r"\bPerson[XYZ]\b(?:'s)?", "", s, flags=re.I)
    s = s.replace("___", " ")
    s = re.sub(r"\s+", " ", s).strip(" .,:;")
    return s


def forge_atomic2020_complete() -> tuple[dict, dict, list[tuple[str, str, float, str]]]:
    print("\n[3/5] FORGE ATOMIC-2020 COMPLET (causalite physique & narrative) ...", flush=True)
    t0 = time.perf_counter()

    # Relations physiques, causales et narratives propres -> KSILSHD4
    REL_MAP_ATOMIC = {
        "ObjectUse": (REL_USED_FOR, "is used to", 0.84),
        "CapableOf": (REL_USED_FOR, "is capable of", 0.83),
        "MadeUpOf": (REL_PART_OF, "is made up of", 0.86),
        "HasProperty": (REL_IMPLIQUE, "has property", 0.82),
        "AtLocation": (REL_IMPLIQUE, "is located at", 0.80),
        "Causes": (REL_CAUSE, "causes", 0.86),
        "xEffect": (REL_CAUSE, "results in", 0.78),
        "oEffect": (REL_CAUSE, "causes others to", 0.77),
        "xNeed": (REL_IMPLIQUE, "requires", 0.78),
        "HasSubEvent": (REL_IMPLIQUE, "involves", 0.82),
        "HinderedBy": (REL_CONTREDIT, "is hindered by", 0.80),
        "xReason": (REL_CAUSE, "is caused by", 0.84),
    }

    triple_cnt: Counter = Counter()
    fts_atomic: list[tuple[str, str, float, str]] = []
    seen_fts: set[str] = set()

    for fn in ("atomic2020_train_0.parquet", "atomic2020_validation_0.parquet", "atomic2020_test_0.parquet"):
        p = BASE18_DIR / fn
        if not p.exists():
            continue
        tbl = pq.read_table(p, columns=["knowledge_type", "event", "relation", "tail"])
        kts = tbl["knowledge_type"].to_pylist()
        evs = tbl["event"].to_pylist()
        rels = tbl["relation"].to_pylist()
        tls = tbl["tail"].to_pylist()

        for kt, ev, rel, tl in zip(kts, evs, rels, tls):
            if rel not in REL_MAP_ATOMIC or not ev or not tl:
                continue
            tl_s = tl.strip()
            if not tl_s or tl_s.lower() == "none":
                continue
            ksil_rel, verb, base_w = REL_MAP_ATOMIC[rel]
            ev_c = _clean_atomic_phrase(ev)
            tl_c = _clean_atomic_phrase(tl_s)
            if len(ev_c) < 3 or len(tl_c) < 3:
                continue

            # Ajouter les faits physiques & causaux verbalisés dans FTS5 (très riches pour narratif/ARC!)
            if kt in ("physical_entity", "event_centered") or rel in ("Causes", "xReason", "xEffect", "oEffect"):
                sent = f"{ev_c} {verb} {tl_c}."
                if 14 <= len(sent) <= 220:
                    key_s = sent.lower()[:90]
                    if key_s not in seen_fts and len(fts_atomic) < 280_000:
                        seen_fts.add(key_s)
                        fts_atomic.append((ev_c.lower()[:48], f"ATOMIC:{rel}", base_w, sent))

            # Extraire arêtes graphe propres sur concepts/actions (<= 3 mots)
            s_node = norm_concept(ev_c, max_words=3)
            d_node = norm_concept(tl_c, max_words=3)
            if s_node and d_node and s_node != d_node:
                if rel == "MadeUpOf":
                    triple_cnt[(d_node, REL_PART_OF, s_node)] += 1
                elif rel == "xReason":
                    triple_cnt[(d_node, REL_CAUSE, s_node)] += 1
                else:
                    triple_cnt[(s_node, ksil_rel, d_node)] += 1

    # Retenir : relations physiques curées (cnt >= 1 pour ObjectUse/MadeUpOf/HasProperty/Causes) ou cnt >= 2
    by_src: dict[str, list[tuple[int, int, str]]] = defaultdict(list)
    for (s, rel, d), cnt in triple_cnt.items():
        if cnt >= 2 or rel in (REL_USED_FOR, REL_PART_OF, REL_CAUSE):
            by_src[s].append((cnt, rel, d))

    edges: list[tuple[str, int, str, float]] = []
    for s, lst in by_src.items():
        lst.sort(key=lambda x: (-x[0], x[1], x[2]))
        for cnt, rel, d in lst[:24]:
            w = min(0.88, 0.74 + 0.04 * math.log1p(cnt))
            edges.append((s, rel, d, w))

    print(f"  ATOMIC-2020 traite en {time.perf_counter()-t0:.1f}s : {len(fts_atomic):,d} faits FTS5 | {len(edges):,d} aretes graphe")
    meta, audit = write_shard_and_audit(
        92,
        "atomic2020_causal",
        "ATOMIC-2020 complet (causalite physique, fonctionnelle et narrative -> SERT_A, CAUSE, IMPLIQUE, PART_OF, CONTREDIT/HinderedBy)",
        edges,
        seed=303,
    )
    return meta, audit, fts_atomic


# ==============================================================================
# 4. MOISSON MULTICŒUR WIKIPÉDIA EN 392k + PILIER 17 638k + SAVOIRS 410k (SQLite)
# ==============================================================================
def _harvest_sqlite_chunk(args: tuple[str, str, int, int, int]) -> tuple[str, Counter, int, int]:
    db_path, query_tpl, lo_id, hi_id, clim = args
    con = sqlite3.connect(db_path)
    try:
        rows = con.execute(query_tpl, (lo_id, hi_id)).fetchall()
        texts = [" ".join(str(x) for x in row if x) for row in rows]
        triples, _, n_sents = _extract_from_text_chunk(texts, clim)
        return Path(db_path).stem, triples, len(texts), n_sents
    finally:
        con.close()


def forge_wiki_manuels_sqlite() -> tuple[dict, dict]:
    print("\n[4/5] MOISSON MULTICŒUR WIKIPEDIA EN 392k + MANUELS 638k + SAVOIRS 410k ...", flush=True)
    t0 = time.perf_counter()

    specs = [
        (DB_DIR / "cathedrale_wikipedia_souveraine.db", "SELECT title, lead FROM articles WHERE lang='en' AND id >= ? AND id < ?", "SELECT min(id), max(id) FROM articles WHERE lang='en'", 1600, 12000),
        (DB_DIR / "cathedrale_manuels_logique.db", "SELECT text FROM facts WHERE source != 'BigBench_Logique' AND id >= ? AND id < ?", "SELECT min(id), max(id) FROM facts", 1800, 20000),
        (DB_DIR / "cathedrale_savoirs_structures.db", "SELECT contenu FROM savoirs WHERE rowid >= ? AND rowid < ?", "SELECT min(rowid), max(rowid) FROM savoirs", 1400, 18000),
    ]
    tasks = []
    for dbp, q_tpl, rng_q, clim, step in specs:
        if not dbp.exists():
            continue
        con = sqlite3.connect(str(dbp))
        mn, mx = con.execute(rng_q).fetchone()
        con.close()
        if mn is None or mx is None:
            continue
        for lo in range(int(mn), int(mx) + 1, step):
            tasks.append((str(dbp), q_tpl, lo, lo + step, clim))

    n_workers = max(2, min(6, (os.cpu_count() or 4) - 1))
    print(f"  Taches SQLite preparees : {len(tasks)} tranches | Workers CPU : {n_workers}", flush=True)

    global_tr: Counter = Counter()
    tot_docs = 0
    tot_sents = 0
    with ProcessPoolExecutor(max_workers=n_workers) as ex:
        futs = [ex.submit(_harvest_sqlite_chunk, tk) for tk in tasks]
        done = 0
        for fut in as_completed(futs):
            done += 1
            _, tr, nd, ns = fut.result()
            global_tr.update(tr)
            tot_docs += nd
            tot_sents += ns
            if done % 20 == 0 or done == len(tasks):
                print(f"  [{done:3d}/{len(tasks)}] t={time.perf_counter()-t0:5.1f}s | docs={tot_docs:,d} | triplets_bruts={len(global_tr):,d}", flush=True)

    by_src: dict[str, list[tuple[int, int, str]]] = defaultdict(list)
    for (s, rel, d), cnt in global_tr.items():
        if cnt >= 3:
            by_src[s].append((cnt, rel, d))

    edges: list[tuple[str, int, str, float]] = []
    for s, lst in by_src.items():
        lst.sort(key=lambda x: (-x[0], x[1], x[2]))
        for cnt, rel, d in lst[:32]:
            w = min(0.93, 0.76 + 0.04 * math.log1p(cnt))
            edges.append((s, rel, d, w))

    print(f"  SQLite SVO termine en {time.perf_counter()-t0:.1f}s : {tot_docs:,d} docs -> {len(edges):,d} aretes SVO strictes (cnt >= 3)")
    return write_shard_and_audit(
        91,
        "wiki_manuels_svo",
        "Moisson SVO stricte multicœur 100% offline de Wikipedia EN (392k), Pilier 17 Manuels (638k) et Savoirs Structures (410k)",
        edges,
        seed=404,
    )


# ==============================================================================
# 5. BASE FTS5 UNIFIÉE DES PROPOSITIONS ATOMIQUES (1,3M FAITS BM25 < 1.5 ms)
# ==============================================================================
def build_propositions_fts5_db(gkb_rows: list[tuple[str, str, float, str]], atomic_rows: list[tuple[str, str, float, str]]) -> dict:
    print(f"\n[5/5] CONSTRUCTION DE LA BASE FTS5 UNIFIEE ({len(gkb_rows)+len(atomic_rows):,d} propositions atomiques) ...", flush=True)
    t0 = time.perf_counter()
    tmp_db = PROPS_DB_PATH.with_suffix(".db.tmp")
    if tmp_db.exists():
        tmp_db.unlink()

    con = sqlite3.connect(str(tmp_db))
    con.execute("PRAGMA journal_mode=OFF;")
    con.execute("PRAGMA synchronous=OFF;")
    con.execute("PRAGMA temp_store=MEMORY;")
    con.execute("PRAGMA cache_size=-131072;")
    con.execute(
        "CREATE TABLE props (id INTEGER PRIMARY KEY, term TEXT, source TEXT, score REAL, sentence TEXT)"
    )
    con.executemany("INSERT INTO props(term, source, score, sentence) VALUES (?, ?, ?, ?)", gkb_rows)
    con.executemany("INSERT INTO props(term, source, score, sentence) VALUES (?, ?, ?, ?)", atomic_rows)
    con.commit()

    print("  Creation index FTS5 BM25 (porter unicode61) ...", flush=True)
    con.execute(
        "CREATE VIRTUAL TABLE props_fts USING fts5(term, sentence, content='props', content_rowid='id', tokenize='porter unicode61')"
    )
    con.execute("INSERT INTO props_fts(props_fts) VALUES('rebuild')")
    con.execute("CREATE INDEX idx_props_term ON props(term)")
    con.commit()
    total_n = con.execute("SELECT count(*) FROM props").fetchone()[0]
    con.close()

    if PROPS_DB_PATH.exists():
        try:
            PROPS_DB_PATH.unlink()
        except OSError:
            pass
    tmp_db.replace(PROPS_DB_PATH)
    mb = PROPS_DB_PATH.stat().st_size / 1e6
    dt = time.perf_counter() - t0
    print(f"  OK : {PROPS_DB_PATH.name} ({total_n:,d} propositions, {mb:.1f} Mo) en {dt:.1f}s", flush=True)
    return {"path": str(PROPS_DB_PATH), "rows": total_n, "mb": round(mb, 2), "build_s": round(dt, 1)}


def update_manifest(new_metas: list[dict]) -> None:
    mf = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    new_names = {m["name"] for m in new_metas}
    new_sids = {int(m["shard_id"]) for m in new_metas}
    shards = [s for s in mf["shards"] if s.get("name") not in new_names and int(s["shard_id"]) not in new_sids]
    shards.extend(new_metas)
    shards.sort(key=lambda x: int(x["shard_id"]))
    mf["shards"] = shards
    mf["total_nodes"] = sum(int(s["nodes"]) for s in shards)
    mf["total_edges"] = sum(int(s["edges"]) for s in shards)
    mf["total_mb"] = round(sum(float(s.get("total_mb", 0.0)) for s in shards), 2)
    mf["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    tmp = MANIFEST_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(mf, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(MANIFEST_PATH)
    print(f"\nManifeste mis a jour : {len(shards)} shards | {mf['total_nodes']:,d} noeuds | {mf['total_edges']:,d} aretes | {mf['total_mb']:.2f} Mo", flush=True)


def main():
    t_all = time.perf_counter()
    print("=" * 96)
    print("ALIX V13.0 — FORGE DES 4 BASES COMPLETES EN SHARDS KSILSHD4 + BASE PROPOSITIONS FTS5")
    print("=" * 96, flush=True)

    m_wn, a_wn = forge_wordnet_complete()
    m_gkb, a_gkb, gkb_rows = forge_genericskb_complete()
    m_at, a_at, at_rows = forge_atomic2020_complete()
    m_wm, a_wm = forge_wiki_manuels_sqlite()
    fts_info = build_propositions_fts5_db(gkb_rows, at_rows)

    update_manifest([m_wn, m_gkb, m_at, m_wm])

    rep = {
        "elapsed_s": round(time.perf_counter() - t_all, 1),
        "shards": [a_wn, a_gkb, a_at, a_wm],
        "propositions_fts5": fts_info,
    }
    REPORT_PATH.write_text(json.dumps(rep, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nTERMINE EN {rep['elapsed_s']}s ! Rapport : {REPORT_PATH}", flush=True)


if __name__ == "__main__":
    main()
