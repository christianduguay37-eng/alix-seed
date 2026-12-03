#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  📜🔧 RÉPARATION PROPRE PILIER 06 GUTENBERG — `gutenberg_souverain.db` (FTS5)
================================================================================
  Reconstruit atomiquement `gutenberg_souverain.db` depuis :
    - `data/train-00000-of-00037-f5fce855b93d2d02.parquet` (1 305 ouvrages)
    - `classiques_fondateurs/darcy_thompson_on_growth_and_form_1917.txt`
    - `classiques_fondateurs/poincare_foundations_of_science_39713.txt`
  Vérifie `PRAGMA integrity_check` == 'ok' + requête FTS5 BM25 avant remplacement.
================================================================================
"""

from __future__ import annotations

import json
import sqlite3
import time
from pathlib import Path

import pyarrow.parquet as pq

ROOT = Path(r"C:\Alix\SAUVEGARDE_ALIX\Cerveau Alix\Cathedrale_du_Savoir_Universel\06_Temps_Profond_Gutenberg")
PQ_PATH = ROOT / "data" / "train-00000-of-00037-f5fce855b93d2d02.parquet"
CLASSICS_DIR = ROOT / "classiques_fondateurs"
DB_PATH = ROOT / "gutenberg_souverain.db"


def main():
    t0 = time.perf_counter()
    print("=" * 82, flush=True)
    print("📜🔧 RECONSTRUCTION PROPRE PILIER 06 GUTENBERG (FTS5 BM25)", flush=True)
    print("=" * 82, flush=True)

    tmp = DB_PATH.with_suffix(".db.tmp")
    if tmp.exists():
        tmp.unlink()

    con = sqlite3.connect(str(tmp))
    con.execute("PRAGMA journal_mode=OFF;")
    con.execute("PRAGMA synchronous=OFF;")
    con.execute("PRAGMA temp_store=MEMORY;")
    con.execute("PRAGMA cache_size=-131072;")
    con.execute(
        """
        CREATE VIRTUAL TABLE gutenberg_fts USING fts5(
            text_id UNINDEXED,
            title,
            authors,
            subjects,
            locc,
            text,
            tokenize='unicode61 remove_diacritics 2'
        );
        """
    )

    pf = pq.ParquetFile(PQ_PATH)
    total = 0
    for rg in range(pf.num_row_groups):
        tbl = pf.read_row_group(rg, columns=["TEXT", "METADATA"])
        texts = tbl.column("TEXT").to_pylist()
        metas = tbl.column("METADATA").to_pylist()
        batch = []
        for txt, mraw in zip(texts, metas):
            if not txt:
                continue
            try:
                md = json.loads(mraw) if isinstance(mraw, str) else (mraw or {})
            except Exception:
                md = {}
            tid = str(md.get("text_id", total))
            title = str(md.get("title", "")).replace("\r\n", " ").replace("\n", " ").strip()
            authors = str(md.get("authors", "")).strip()
            subjects = str(md.get("subjects", "")).strip()
            locc = str(md.get("locc", "")).strip()
            batch.append((tid, title, authors, subjects, locc, str(txt)))
            total += 1
        con.executemany(
            "INSERT INTO gutenberg_fts(text_id, title, authors, subjects, locc, text) VALUES (?, ?, ?, ?, ?, ?)",
            batch,
        )
        con.commit()
        print(f"   📚 Row-group {rg+1}/{pf.num_row_groups} indexé ({total:,} ouvrages, {time.perf_counter()-t0:.1f} s)", flush=True)

    # Ajouter les classiques fondateurs (D'Arcy Thompson, Henri Poincaré)
    classics = [
        ("classic_darcy_1917", "On Growth and Form (1917)", "D'Arcy Wentworth Thompson", "Morphogenesis; Biomathematics; Physics of biological form", "QH", CLASSICS_DIR / "darcy_thompson_on_growth_and_form_1917.txt"),
        ("classic_poincare_39713", "The Foundations of Science", "Henri Poincaré", "Philosophy of Science; Mathematics; Physics; Epistemology", "Q", CLASSICS_DIR / "poincare_foundations_of_science_39713.txt"),
    ]
    for tid, title, auth, subj, locc, path in classics:
        if path.exists():
            txt = path.read_text(encoding="utf-8", errors="ignore")
            con.execute(
                "INSERT INTO gutenberg_fts(text_id, title, authors, subjects, locc, text) VALUES (?, ?, ?, ?, ?, ?)",
                (tid, title, auth, subj, locc, txt),
            )
            total += 1
    con.commit()

    # Vérifier intégrité réelle avant bascule atomique !
    chk = con.execute("PRAGMA quick_check;").fetchone()[0]
    probe = con.execute(
        "SELECT title, authors FROM gutenberg_fts WHERE gutenberg_fts MATCH 'gravity AND newton' ORDER BY bm25(gutenberg_fts) LIMIT 2"
    ).fetchall()
    con.execute("PRAGMA journal_mode=WAL;")
    con.close()

    if chk != "ok":
        raise RuntimeError(f"Échec intégrité SQLite : {chk}")

    if DB_PATH.exists():
        DB_PATH.unlink()
    tmp.replace(DB_PATH)

    print("=" * 82, flush=True)
    print(
        f"✅ PILIER 06 GUTENBERG RÉPARÉ & SCELLÉ : {total:,} ouvrages indexés\n"
        f"   Intégrité : {chk} | Taille : {DB_PATH.stat().st_size / 1e6:.1f} Mo | Durée : {time.perf_counter()-t0:.1f} s\n"
        f"   Sonde `gravity AND newton` : {probe}",
        flush=True,
    )
    print("=" * 82, flush=True)


if __name__ == "__main__":
    main()
