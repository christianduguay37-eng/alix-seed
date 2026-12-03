#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  🏛️🌍 FORGE PILIER 15 — ENCYCLOPÉDIE WIKIPÉDIA SOUVERAINE (FR + EN, HORS-LIGNE)
================================================================================
  Télécharge les shards Parquet officiels Wikimedia (`wikimedia/wikipedia`) :
    1. `20231101.simple` (100 % de Simple English Wikipedia — ~241k articles)
    2. `20231101.fr` shard 0 (~150k articles fondateurs de Wikipédia Français)
  Puis grave :
    - Les Parquet dans `Cathedrale_du_Savoir_Universel\15_Encyclopedie_Wikipedia_Souveraine\data\`
    - L'index SQLite FTS5 + B-Tree titre exact dans
      `C:\Alix\Modele_KSIL_Sans_Tokens\shards_cathedrale_v4\cathedrale_wikipedia_souveraine.db`
      (requête O(log N) sur titre < 0,5 ms + FTS5 BM25 < 5 ms, 0 token, 100 % hors-ligne).
================================================================================
"""

from __future__ import annotations

import re
import sqlite3
import sys
import time
import unicodedata
import urllib.request
from pathlib import Path

import pyarrow.parquet as pq

PILIER15_DIR = Path(
    r"C:\Alix\SAUVEGARDE_ALIX\Cerveau Alix\Cathedrale_du_Savoir_Universel\15_Encyclopedie_Wikipedia_Souveraine\data"
)
DB_PATH = Path(r"C:\Alix\Modele_KSIL_Sans_Tokens\shards_cathedrale_v4\cathedrale_wikipedia_souveraine.db")

SOURCES = [
    (
        "en",
        "wikipedia_simple_en.parquet",
        "https://huggingface.co/api/datasets/wikimedia/wikipedia/parquet/20231101.simple/train/0.parquet",
    ),
    (
        "fr",
        "wikipedia_fr_coeur.parquet",
        "https://huggingface.co/api/datasets/wikimedia/wikipedia/parquet/20231101.fr/train/0.parquet",
    ),
]


def norm_title(s: str) -> str:
    n = unicodedata.normalize("NFKD", s.lower())
    n = "".join(c for c in n if not unicodedata.combining(c))
    n = re.sub(r"[^a-z0-9\s-]", " ", n)
    return re.sub(r"\s+", " ", n).strip()


def clean_full_text(text: str) -> str:
    if not text:
        return ""
    return re.sub(r"\s+", " ", text).strip()


def download_file(url: str, dest: Path) -> None:
    if dest.exists() and dest.stat().st_size > 10_000_000:
        print(f"   ✅ Déjà présent : {dest.name} ({dest.stat().st_size / 1e6:.1f} Mo)")
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(".tmp")
    t0 = time.perf_counter()
    print(f"   ⬇️ Téléchargement {dest.name} depuis HuggingFace/Wikimedia...")
    req = urllib.request.Request(url, headers={"User-Agent": "Alix-Cathedrale/1.0"})
    with urllib.request.urlopen(req, timeout=180) as resp, open(tmp, "wb") as out:
        total = 0
        while True:
            chunk = resp.read(1024 * 1024)
            if not chunk:
                break
            out.write(chunk)
            total += len(chunk)
    tmp.replace(dest)
    dt = time.perf_counter() - t0
    print(f"   ✅ Gravé : {dest.name} ({total / 1e6:.1f} Mo en {dt:.1f} s, {(total / 1e6) / max(dt, 0.1):.1f} Mo/s)")


def build_sqlite_index() -> None:
    t0 = time.perf_counter()
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp_db = DB_PATH.with_suffix(".db.tmp")
    if tmp_db.exists():
        tmp_db.unlink()

    con = sqlite3.connect(str(tmp_db))
    con.execute("PRAGMA journal_mode=OFF;")
    con.execute("PRAGMA synchronous=OFF;")
    con.execute("PRAGMA temp_store=MEMORY;")
    con.execute("PRAGMA cache_size=-131072;")

    con.execute(
        """
        CREATE TABLE articles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            lang TEXT NOT NULL,
            title TEXT NOT NULL,
            title_norm TEXT NOT NULL,
            lead TEXT NOT NULL
        );
        """
    )

    total_rows = 0
    for lang, fname, _url in SOURCES:
        p = PILIER15_DIR / fname
        if not p.exists():
            continue
        t_src = time.perf_counter()
        pf = pq.ParquetFile(p)
        src_cnt = 0
        batch = []
        for rg_idx in range(pf.num_row_groups):
            tbl = pf.read_row_group(rg_idx, columns=["title", "text"])
            titles = tbl.column("title").to_pylist()
            texts = tbl.column("text").to_pylist()
            for title, txt in zip(titles, texts):
                if not title or not txt:
                    continue
                lead = clean_full_text(txt)
                if len(lead) < 60:
                    continue
                tn = norm_title(title)
                if not tn:
                    continue
                batch.append((lang, title, tn, lead))
                src_cnt += 1
                if len(batch) >= 10000:
                    con.executemany(
                        "INSERT INTO articles(lang, title, title_norm, lead) VALUES (?, ?, ?, ?)",
                        batch,
                    )
                    batch.clear()
        if batch:
            con.executemany(
                "INSERT INTO articles(lang, title, title_norm, lead) VALUES (?, ?, ?, ?)",
                batch,
            )
            batch.clear()
        con.commit()
        total_rows += src_cnt
        print(f"   📚 [{lang.upper()}] {src_cnt:,} articles insérés depuis {fname} ({time.perf_counter() - t_src:.1f} s)")

    print("   ⚡ Construction de l'index B-Tree titre exact + index FTS5 BM25...")
    t_idx = time.perf_counter()
    con.execute("CREATE INDEX idx_articles_title_norm ON articles(title_norm, lang);")
    con.execute(
        """
        CREATE VIRTUAL TABLE wiki_fts USING fts5(
            title,
            lead,
            content='articles',
            content_rowid='id',
            tokenize='unicode61 remove_diacritics 2'
        );
        """
    )
    con.execute("INSERT INTO wiki_fts(wiki_fts) VALUES('rebuild');")
    con.commit()
    con.execute("PRAGMA journal_mode=WAL;")
    con.close()

    if DB_PATH.exists():
        DB_PATH.unlink()
    tmp_db.replace(DB_PATH)
    dt = time.perf_counter() - t0
    print(
        f"✅ PILIER 15 SCELLÉ : {total_rows:,} articles Wikipédia (FR+EN) | "
        f"Index FTS5={time.perf_counter() - t_idx:.1f} s | Total={dt:.1f} s | "
        f"Taille DB={DB_PATH.stat().st_size / 1e6:.1f} Mo"
    )


def sanity_check() -> None:
    con = sqlite3.connect(str(DB_PATH))
    print("\n🔍 SANITY CHECK PILIER 15 (HORS-LIGNE, 0 TOKEN) :")
    for q in ("eau", "mercure", "relativite generale", "recherche binaire", "great wall of china", "tokyo"):
        t0 = time.perf_counter()
        row = con.execute(
            "SELECT lang, title, substr(lead, 1, 140) FROM articles WHERE title_norm = ? LIMIT 1",
            (norm_title(q),),
        ).fetchone()
        if row is None:
            row = con.execute(
                "SELECT a.lang, a.title, substr(a.lead, 1, 140) FROM wiki_fts f JOIN articles a ON a.id = f.rowid WHERE wiki_fts MATCH ? ORDER BY bm25(wiki_fts, 10.0, 1.0) LIMIT 1",
                (f'"{q}"',),
            ).fetchone()
        ms = round((time.perf_counter() - t0) * 1e3, 2)
        print(f"   • {q:22s} ({ms:5.2f} ms) -> {row}")
    con.close()


def main():
    print("=" * 78)
    print("🏛️🌍 FORGE PILIER 15 — ENCYCLOPÉDIE WIKIPÉDIA SOUVERAINE (FR + EN)")
    print("=" * 78)
    for _lang, fname, url in SOURCES:
        download_file(url, PILIER15_DIR / fname)
    build_sqlite_index()
    sanity_check()


if __name__ == "__main__":
    main()
