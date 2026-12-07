#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
===============================================================================
  ALIX V12.2 — MOISSON MULTICŒUR SVO STRICT D'ARXIV SOUVERAIN (3,21M ABSTRACTS)
===============================================================================
  Moissonne 100 % HORS LIGNE (0 LLM, 0 GPU, 0 API, 0 censure) les 12 fichiers
  Parquet d'`Arxiv_Souverain` (`2,56 Go` · `3 215 395` abstracts de recherche :
  physique, astrophysique, quantique, maths, IA, biologie quantitative, éco).

  Pipeline strict V12.2 :
    - Nettoyage LaTeX (`$...$`, `\cmd{...}`) + normalisation ASCII.
    - SVO strict collé au connecteur (`left <= 28c`, `right <= 34c`, zéro virgule
      traversée) + inversion voix passive + parité double négation.
    - Seuil haute précision sur 3,2M documents : `cnt >= 4` (attesté dans >= 4
      articles ArXiv distincts !) + cap anti-hub `<= 32` sortantes/nœud.
    - Gravure dans `shard_95_arxiv_svo.bin` (`KSILSHD4`, slot rotatif 95..80),
      audit aléatoire 30 arêtes brutes, et rapport JSON scellé.
===============================================================================
"""
from __future__ import annotations

import json
import math
import os
import pathlib
import random
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed

import pyarrow.parquet as pq

CORE_DIR = pathlib.Path(r"C:\Alix\C_Alix_Core")
BRAIN_DIR = pathlib.Path(r"C:\Alix\Cerveau_Alix_V4")
ARXIV_DIR = pathlib.Path(r"C:\Alix\SAUVEGARDE_ALIX\Cerveau Alix\Arxiv_Souverain\data")
MANIFEST_PATH = BRAIN_DIR / "manifeste_cerveau_v4.json"
REPORT_PATH = CORE_DIR / "rapport_moisson_arxiv_v122.json"

for _p in (str(CORE_DIR), str(BRAIN_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import forge_moisson_cathedrale_v12 as fmc
from cerveau_v4_engine import FLAG_SHARD_NORMAL, FLAG_VALID, ShardBuilderV4, unpack_gid

# Mots purement méta-académiques ArXiv à ne jamais graver comme nœuds-concepts
ARXIV_EXTRA_STOPS = {
    "cannot", "crucial", "essential", "robust", "diverse", "slight", "note", "follow", "theoretical",
    "framework", "approach", "approaches", "technique", "techniques", "baseline", "baselines",
    "proposed", "propose", "proposes", "present", "presents", "presented", "novel", "recent",
    "previous", "existing", "various", "specific", "standard", "simple", "complex", "higher",
    "lower", "further", "finally", "overall", "total", "single", "double", "multiple", "four",
    "five", "six", "seven", "eight", "nine", "zero", "benchmark", "benchmarks", "performance",
    "accuracy", "scheme", "schemes", "comparison", "evaluation", "application", "applications",
    "experiment", "experiments", "author", "authors", "work", "works", "letter", "review",
    "survey", "analysis", "analyses", "investigate", "investigates", "demonstrate", "demonstrates",
    "achieve", "achieves", "achieved", "obtain", "obtains", "obtained", "consider", "considers",
    "considered", "assume", "assumes", "assumed", "derive", "derives", "derived", "prove",
    "proves", "proved", "proven", "construct", "constructs", "introduce", "introduces",
    "introduced", "develop", "develops", "developed", "design", "designs", "designed",
    "improve", "improves", "improved", "outperform", "outperforms", "provide", "provides",
    "provided", "reveal", "reveals", "revealed", "suggest", "suggests", "suggested",
    "indicate", "indicates", "indicated", "confirm", "confirms", "confirmed", "observe",
    "observes", "observed", "measure", "measures", "measured", "estimate", "estimates",
    "estimated", "predict", "predicts", "predicted", "compute", "computes", "computed",
    "solve", "solves", "solved", "compare", "compares", "compared", "evaluate", "evaluates",
    "evaluated", "validate", "validates", "validated", "describe", "describes", "described",
    "define", "defines", "defined", "characterize", "characterizes", "represent", "represents",
    "case", "cases", "regime", "regimes", "limit", "limits", "setting", "settings", "context",
    "scenario", "scenarios", "task", "tasks", "problem", "problems", "solution", "solutions",
    "behavior", "behaviour", "dynamics", "structure", "structures", "feature", "features",
    "parameter", "parameters", "variable", "variables", "condition", "conditions",
    "distribution", "function", "functions", "equation", "equations", "operator", "operators",
    "matrix", "matrices", "vector", "vectors", "space", "spaces", "bound", "bounds",
    "theorem", "lemma", "proof", "conjecture", "corollary", "proposition", "remark",
}


def _worker_arxiv_slice(args: tuple[str, int, int]) -> tuple[str, Counter, dict[str, str], int, int]:
    """Worker CPU pur : extrait les triplets SVO stricts d'un slice de row groups ArXiv."""
    fmc.STOP_HARVEST.update(ARXIV_EXTRA_STOPS)
    pq_path_s, rg_start, rg_end = args
    pf = pq.ParquetFile(pq_path_s)
    texts = []
    for rg in range(rg_start, min(rg_end, pf.num_row_groups)):
        tbl = pf.read_row_group(rg, columns=["title", "abstract"])
        t_list = tbl["title"].to_pylist()
        a_list = tbl["abstract"].to_pylist()
        for ti, ab in zip(t_list, a_list):
            if ab:
                s = f"{ti}. {ab}" if ti else ab
                texts.append(s)
    triples, prov, n_sents = fmc._extract_from_text_chunk(texts, 1800)
    # Garder dans prov uniquement un petit échantillon pour économiser la RAM IPC
    small_prov = dict(list(prov.items())[:1500])
    return pathlib.Path(pq_path_s).name, triples, small_prov, len(texts), n_sents


def main():
    t0 = time.perf_counter()
    print("=" * 96)
    print("ALIX V12.2 — MOISSON MULTICŒUR SVO STRICT D'ARXIV SOUVERAIN (3,21M ABSTRACTS, 0 LLM, 0 API)")
    print("=" * 96)

    pq_files = sorted(ARXIV_DIR.glob("train-*.parquet"))
    if not pq_files:
        print(f"ERREUR : aucun fichier Parquet trouve dans {ARXIV_DIR}")
        sys.exit(1)

    tasks = []
    for p in pq_files:
        pf = pq.ParquetFile(p)
        # 2 row groups par tâche pour une parallélisation fluide et peu de RAM par worker
        step = max(1, min(2, pf.num_row_groups))
        for rg in range(0, pf.num_row_groups, step):
            tasks.append((str(p), rg, rg + step))

    n_workers = max(2, min(6, (os.cpu_count() or 4) - 1))
    print(f"  Fichiers ArXiv : {len(pq_files)} | Tranches : {len(tasks)} | Workers CPU : {n_workers}")

    global_triples: Counter = Counter()
    global_prov: dict[str, str] = {}
    total_docs = 0
    total_sents = 0

    with ProcessPoolExecutor(max_workers=n_workers) as ex:
        futs = [ex.submit(_worker_arxiv_slice, tk) for tk in tasks]
        done_n = 0
        for fut in as_completed(futs):
            done_n += 1
            fname, tr, pv, nd, ns = fut.result()
            global_triples.update(tr)
            if len(global_prov) < 80_000:
                for k, v in pv.items():
                    if k not in global_prov:
                        global_prov[k] = f"[ArXiv:{fname}] {v}"
            total_docs += nd
            total_sents += ns
            # Élagage léger en mémoire si la table brute grossit trop (> 3M clés)
            if len(global_triples) > 3_500_000 and done_n < len(tasks):
                global_triples = Counter({k: v for k, v in global_triples.items() if v >= 2})
            if done_n % 10 == 0 or done_n == len(tasks):
                print(
                    f"  [{done_n:3d}/{len(tasks)}] t={time.perf_counter()-t0:6.1f}s | "
                    f"abstracts={total_docs:,d} | sents={total_sents:,d} | triplets_actifs={len(global_triples):,d}",
                    flush=True,
                )

    # Haute précision sur 3,2M d'abstracts : cnt >= 4 + cap anti-hub <= 32 sortantes / nœud
    MIN_CNT = 4
    MAX_OUT_PER_NODE = 32
    by_src: dict[str, list[tuple[int, int, str]]] = defaultdict(list)
    for (s, rel, d), cnt in global_triples.items():
        if cnt >= MIN_CNT and s not in ARXIV_EXTRA_STOPS and d not in ARXIV_EXTRA_STOPS:
            by_src[s].append((cnt, rel, d))

    kept: list[tuple[str, int, str, int]] = []
    for s, lst in by_src.items():
        lst.sort(key=lambda x: (-x[0], x[1], x[2]))
        for cnt, rel, d in lst[:MAX_OUT_PER_NODE]:
            kept.append((s, rel, d, cnt))

    print(f"\n  Retenus (cnt >= {MIN_CNT}, out <= {MAX_OUT_PER_NODE}) : {len(kept):,d} aretes scientifiques ArXiv SVO strictes !")

    rel_c = Counter(fmc.REL_NAMES.get(r, str(r)) for _, r, _, _ in kept)
    node_c = Counter()
    pairs_set = set()
    for s, r, d, cnt in kept:
        node_c[s] += 1
        node_c[d] += 1
        pairs_set.add((s, d))
    sym_n = sum(1 for (s, d) in pairs_set if (d, s) in pairs_set)
    sym_pct = round(100.0 * sym_n / max(1, len(pairs_set)), 1)
    rel_pct = {k: round(100.0 * v / max(1, len(kept)), 1) for k, v in rel_c.most_common()}

    print(f"  AUDIT QUALITE ARXIV V12.2 : {rel_pct} | symetrie={sym_pct}%")
    print(f"  Top 15 noeuds : {node_c.most_common(15)}")

    # Choisir slot libre 95..80 (mode LSM append-only sûr sous Windows mmap)
    chosen_sid = 95
    for cand_sid in range(95, 79, -1):
        if not (BRAIN_DIR / f"shard_{cand_sid:02d}_arxiv_svo.bin").exists():
            chosen_sid = cand_sid
            break

    builder = ShardBuilderV4(
        shard_id=chosen_sid,
        name="arxiv_svo",
        domain_desc="Moisson SVO stricte multicœur 100% offline des 3.21M abstracts Arxiv_Souverain",
        shard_flags=FLAG_SHARD_NORMAL,
    )
    for s, rel, d, cnt in kept:
        w = min(0.94, round(0.76 + 0.035 * math.log1p(cnt), 4))
        sgid = builder.get_or_add_node(s)
        _, sloc = unpack_gid(sgid)
        dgid = builder.get_or_add_node(d)
        builder.add_edge(sloc, dgid, rel, weight=w, hops=1, flags=FLAG_VALID)

    meta = builder.write_to_disk(BRAIN_DIR)
    print(f"\n  Shard {chosen_sid:02d} ecrit : {meta['nodes']:,d} noeuds | {meta['edges']:,d} aretes | {meta['total_mb']:.2f} Mo")

    mf = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    shards = [s for s in mf["shards"] if s.get("name") != "arxiv_svo" and int(s["shard_id"]) != chosen_sid]
    shards.append(meta)
    shards.sort(key=lambda x: int(x["shard_id"]))
    mf["shards"] = shards
    mf["total_nodes"] = sum(int(s["nodes"]) for s in shards)
    mf["total_edges"] = sum(int(s["edges"]) for s in shards)
    mf["total_mb"] = round(sum(float(s.get("total_mb", 0.0)) for s in shards), 2)
    mf["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    tmp = MANIFEST_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(mf, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(MANIFEST_PATH)

    rng = random.Random(42)
    sample30 = rng.sample(kept, min(30, len(kept)))
    print("\n  ECHANTILLON 100% ALEATOIRE (seed=42, 30 aretes brutes ArXiv V12.2) :")
    sample_out = []
    for i, (s, rel, d, cnt) in enumerate(sample30, 1):
        pv = global_prov.get(f"{s}|{rel}|{d}", "")
        edge_s = f"{s} --[{fmc.REL_NAMES.get(rel, rel)}]--> {d}"
        print(f"   {i:2d}. {edge_s:<44s} (cnt={cnt:4d}) | {pv[:78]}")
        sample_out.append({"edge": edge_s, "cnt": cnt, "prov": pv})

    report = {
        "elapsed_s": round(time.perf_counter() - t0, 1),
        "total_abstracts": total_docs,
        "total_sents": total_sents,
        "kept_edges": len(kept),
        "shard_id": chosen_sid,
        "shard_meta": meta,
        "rel_pct": rel_pct,
        "rel_counts": dict(rel_c),
        "symmetry_pct": sym_pct,
        "top_nodes": node_c.most_common(15),
        "random_sample_30": sample_out,
    }
    REPORT_PATH.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nRapport scelle : {REPORT_PATH} (total {report['elapsed_s']}s)")


if __name__ == "__main__":
    main()
