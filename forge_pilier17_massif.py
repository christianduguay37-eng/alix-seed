#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  🏛️⚛️ FORGE PILIER 17 MASSIF — MANUELS DE PHYSIQUE, SCIENCES & LOGIQUE DÉDUCTIVE
================================================================================
  Zéro demi-mesure (commande Christian Duguay, 2026-12-02) :
  Moissonne et grave 100 % hors-ligne dans `cathedrale_manuels_logique.db` :
    1. OpenStax Textbooks (HuggingFaceTB/cosmopedia openstax, 2 shards complets)
    2. Open-Phi Textbooks (open-phi/textbooks, manuels sciences & raisonnement)
    3. ScienceQA (derek-thomas/ScienceQA, cours + solutions étape par étape)
    4. FOLIO First-Order Logic (yale-nlp/FOLIO, prémisses + formules FOL + déductions)
    5. BigBench Syllogisms & Negation (logique formelle & sophismes)
    6. SciQ (manuels sciences) + QASC (déductions 2-sauts) + OpenBookQA (principes)
  Note stricte : ZÉRO donnée ARC-Easy / ARC-Challenge incluse (zéro fuite).
================================================================================
"""

from __future__ import annotations

import json
import re
import sqlite3
import time
import urllib.request
from pathlib import Path
from typing import Iterator, List, Tuple

import pyarrow.parquet as pq

PILIER17_DIR = Path(
    r"C:\Alix\SAUVEGARDE_ALIX\Cerveau Alix\Cathedrale_du_Savoir_Universel\17_Manuels_Sciences_et_Logique\data"
)
DB_PATH = Path(r"C:\Alix\Modele_KSIL_Sans_Tokens\shards_cathedrale_v4\cathedrale_manuels_logique.db")

API_DATASETS = [
    ("openstax", "https://huggingface.co/api/datasets/HuggingFaceTB/cosmopedia/parquet/openstax/train"),
    ("openphi", "https://huggingface.co/api/datasets/open-phi/textbooks/parquet/default/train"),
    ("scienceqa", "https://huggingface.co/api/datasets/derek-thomas/ScienceQA/parquet/default/train"),
    ("folio", "https://huggingface.co/api/datasets/yale-nlp/FOLIO/parquet/default/train"),
    ("syllogisms", "https://huggingface.co/api/datasets/tasksource/bigbench/parquet/formal_fallacies_syllogisms_negation/train"),
    ("sciq", "https://huggingface.co/api/datasets/allenai/sciq/parquet/default/train"),
    ("qasc", "https://huggingface.co/api/datasets/allenai/qasc/parquet/default/train"),
    ("openbookqa", "https://huggingface.co/api/datasets/allenai/openbookqa/parquet/additional/train"),
]


def download_url(url: str, dest: Path) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 10_000:
        print(f"   ✅ Déjà présent : {dest.name} ({dest.stat().st_size / 1e6:.1f} Mo)")
        return dest
    tmp = dest.with_suffix(".tmp")
    t0 = time.perf_counter()
    req = urllib.request.Request(url, headers={"User-Agent": "Alix-Cathedrale/2.0"})
    with urllib.request.urlopen(req, timeout=240) as resp, open(tmp, "wb") as out:
        total = 0
        while True:
            chunk = resp.read(1024 * 1024)
            if not chunk:
                break
            out.write(chunk)
            total += len(chunk)
    tmp.replace(dest)
    dt = max(time.perf_counter() - t0, 0.1)
    print(f"   ⬇️ Gravé : {dest.name} ({total / 1e6:.1f} Mo en {dt:.1f} s, {(total / 1e6) / dt:.1f} Mo/s)")
    return dest


def fetch_all_parquets() -> List[Tuple[str, Path]]:
    downloaded: List[Tuple[str, Path]] = []
    for tag, api_url in API_DATASETS:
        try:
            req = urllib.request.Request(api_url, headers={"User-Agent": "Alix-Cathedrale/2.0"})
            with urllib.request.urlopen(req, timeout=20) as r:
                urls = json.loads(r.read().decode("utf-8"))
            for idx, u in enumerate(urls):
                fname = f"{tag}_{idx}.parquet"
                p = download_url(u, PILIER17_DIR / fname)
                downloaded.append((tag, p))
        except Exception as exc:
            print(f"   ⚠️ Skip {tag} : {exc}")
    return downloaded


def split_paragraphs(text: str, min_len: int = 80, max_len: int = 1100) -> List[str]:
    if not text:
        return []
    raw_paras = [re.sub(r"\s+", " ", p).strip() for p in re.split(r"\n\s*\n+", text)]
    out: List[str] = []
    buf = ""
    for p in raw_paras:
        if len(p) < 25:
            continue
        if len(buf) + len(p) + 1 <= max_len:
            buf = (buf + " " + p).strip()
        else:
            if len(buf) >= min_len:
                out.append(buf)
            buf = p[:max_len]
    if len(buf) >= min_len:
        out.append(buf)
    return out


def iter_records(tag: str, pq_path: Path) -> Iterator[Tuple[str, str, str]]:
    pf = pq.ParquetFile(pq_path)
    cols = set(pf.schema_arrow.names)

    for rg in range(pf.num_row_groups):
        if tag in ("openstax", "openphi"):
            col_txt = "text" if "text" in cols else ("markdown" if "markdown" in cols else None)
            if not col_txt:
                continue
            tbl = pf.read_row_group(rg, columns=[col_txt])
            for raw in tbl.column(col_txt).to_pylist():
                if not raw:
                    continue
                for para in split_paragraphs(str(raw), min_len=90, max_len=1100)[:12]:
                    yield (f"Manuel_{tag}", "manuel_physique_sciences", para)

        elif tag == "scienceqa":
            use_cols = [c for c in ("lecture", "solution", "subject", "topic") if c in cols]
            tbl = pf.read_row_group(rg, columns=use_cols)
            d = tbl.to_pydict()
            n = tbl.num_rows
            for i in range(n):
                lec = (d.get("lecture", [""] * n)[i] or "").strip()
                sol = (d.get("solution", [""] * n)[i] or "").strip()
                subj = (d.get("subject", ["science"] * n)[i] or "science").strip()
                txt = re.sub(r"\s+", " ", f"{lec} {sol}").strip()
                if len(txt) >= 50:
                    yield (f"ScienceQA_{subj}", "cours_explication", txt[:1200])

        elif tag == "folio":
            use_cols = [c for c in ("premises", "premises-FOL", "conclusion", "label") if c in cols]
            tbl = pf.read_row_group(rg, columns=use_cols)
            d = tbl.to_pydict()
            n = tbl.num_rows
            for i in range(n):
                prem = (d.get("premises", [""] * n)[i] or "").strip()
                conc = (d.get("conclusion", [""] * n)[i] or "").strip()
                lbl = (d.get("label", [""] * n)[i] or "").strip()
                txt = re.sub(r"\s+", " ", f"Premises: {prem} | Conclusion ({lbl}): {conc}").strip()
                if len(txt) >= 40:
                    yield ("FOLIO_Logic", "logique_deductive_fol", txt[:1200])

        elif tag == "syllogisms":
            use_cols = [c for c in ("inputs", "targets") if c in cols]
            tbl = pf.read_row_group(rg, columns=use_cols)
            d = tbl.to_pydict()
            n = tbl.num_rows
            for i in range(n):
                inp = str(d.get("inputs", [""] * n)[i] or "").strip()
                tgt = str(d.get("targets", [""] * n)[i] or "").strip()
                txt = re.sub(r"\s+", " ", f"{inp} -> {tgt}").strip()
                if len(txt) >= 30:
                    yield ("BigBench_Logique", "syllogisme_formel", txt[:1000])

        elif tag == "sciq":
            if "support" in cols:
                tbl = pf.read_row_group(rg, columns=["support"])
                for sup in tbl.column("support").to_pylist():
                    t = re.sub(r"\s+", " ", str(sup or "")).strip()
                    if len(t) >= 30:
                        yield ("SciQ_Textbook", "explication_manuel", t[:1200])

        elif tag == "qasc":
            use_cols = [c for c in ("fact1", "fact2", "combinedfact") if c in cols]
            tbl = pf.read_row_group(rg, columns=use_cols)
            d = tbl.to_pydict()
            n = tbl.num_rows
            for col, kind in (("fact1", "principe_elementaire"), ("fact2", "principe_elementaire"), ("combinedfact", "deduction_2_sauts")):
                if col in d:
                    for val in d[col]:
                        t = re.sub(r"\s+", " ", str(val or "")).strip()
                        if len(t) >= 20:
                            yield ("QASC_Science", kind, t[:800])

        elif tag == "openbookqa":
            if "fact1" in cols:
                tbl = pf.read_row_group(rg, columns=["fact1"])
                for val in tbl.column("fact1").to_pylist():
                    t = re.sub(r"\s+", " ", str(val or "")).strip()
                    if len(t) >= 20:
                        yield ("OpenBookQA_Principes", "principe_fondamental", t[:800])


def main():
    t0 = time.perf_counter()
    print("=" * 80)
    print("🏛️⚛️ FORGE PILIER 17 MASSIF — MANUELS PHYSIQUE, SCIENCES & LOGIQUE DÉDUCTIVE")
    print("=" * 80)
    files = fetch_all_parquets()

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = DB_PATH.with_suffix(".db.tmp")
    if tmp.exists():
        tmp.unlink()

    con = sqlite3.connect(str(tmp))
    con.execute("PRAGMA journal_mode=OFF;")
    con.execute("PRAGMA synchronous=OFF;")
    con.execute("PRAGMA temp_store=MEMORY;")
    con.execute("PRAGMA cache_size=-131072;")
    con.execute("CREATE TABLE facts (id INTEGER PRIMARY KEY AUTOINCREMENT, source TEXT, kind TEXT, text TEXT NOT NULL);")

    total = 0
    seen_hashes = set()
    batch: List[Tuple[str, str, str]] = []
    by_tag = {}

    for tag, pq_path in files:
        t_s = time.perf_counter()
        c_tag = 0
        for rec in iter_records(tag, pq_path):
            h = hash(rec[2][:180].lower())
            if h in seen_hashes:
                continue
            seen_hashes.add(h)
            batch.append(rec)
            c_tag += 1
            if len(batch) >= 15000:
                con.executemany("INSERT INTO facts(source, kind, text) VALUES (?, ?, ?)", batch)
                batch.clear()
        if batch:
            con.executemany("INSERT INTO facts(source, kind, text) VALUES (?, ?, ?)", batch)
            batch.clear()
        con.commit()
        by_tag[tag] = by_tag.get(tag, 0) + c_tag
        total += c_tag
        print(f"   📚 [{tag:12s}] {c_tag:7,} blocs gravés depuis {pq_path.name} ({time.perf_counter() - t_s:.1f} s)")

    print("   ⚡ Construction de l'index FTS5 BM25 massif...")
    t_idx = time.perf_counter()
    con.execute(
        """
        CREATE VIRTUAL TABLE facts_fts USING fts5(
            text,
            content='facts',
            content_rowid='id',
            tokenize='unicode61 remove_diacritics 2'
        );
        """
    )
    con.execute("INSERT INTO facts_fts(facts_fts) VALUES('rebuild');")
    con.commit()
    con.execute("PRAGMA journal_mode=WAL;")
    con.close()

    if DB_PATH.exists():
        DB_PATH.unlink()
    tmp.replace(DB_PATH)

    print("=" * 80)
    print(
        f"✅ PILIER 17 MASSIF SCELLÉ : {total:,} blocs de manuels Physique/Sciences/Logique\n"
        f"   Détail : {by_tag}\n"
        f"   Index FTS5 : {time.perf_counter() - t_idx:.1f} s | Total : {time.perf_counter() - t0:.1f} s | "
        f"Taille DB : {DB_PATH.stat().st_size / 1e6:.1f} Mo"
    )
    print("=" * 80)


if __name__ == "__main__":
    main()
