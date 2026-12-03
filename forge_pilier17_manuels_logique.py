#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  📚⚡ FORGE PILIER 17 — MANUELS DE SCIENCES, LOIS CAUSALES & RAISONNEMENT 2-SAUTS
================================================================================
  Applique directement le principe de Christian Duguay :
  Quand une compétence manque, on ajoute les vrais livres/principes explicatifs
  dans la Cathédrale du Savoir Universel (0 token, 100 % hors-ligne) :
    1. `SciQ` (allenai/sciq)          : extraits explicatifs de manuels de sciences
    2. `QASC` (allenai/qasc)          : faits explicatifs + chaînes causales 2-sauts (fact1 + fact2 -> combinedfact)
    3. `OpenBookQA` (allenai/openbookqa) : faits scientifiques fondamentaux (principes)
  Gravé dans :
    - `Cathedrale_du_Savoir_Universel\17_Manuels_Sciences_et_Logique\data\`
    - `C:\Alix\Modele_KSIL_Sans_Tokens\shards_cathedrale_v4\cathedrale_manuels_logique.db` (FTS5 BM25)
  Note stricte anti-fuite : AUCUNE question d'ARC-Challenge / ARC-Easy n'est incluse —
  uniquement les textes explicatifs et faits généraux issus de SciQ, QASC et OpenBookQA.
================================================================================
"""

from __future__ import annotations

import re
import sqlite3
import time
import urllib.request
from pathlib import Path
from typing import List, Set, Tuple

import pyarrow.parquet as pq

PILIER17_DIR = Path(
    r"C:\Alix\SAUVEGARDE_ALIX\Cerveau Alix\Cathedrale_du_Savoir_Universel\17_Manuels_Sciences_et_Logique\data"
)
DB_PATH = Path(r"C:\Alix\Modele_KSIL_Sans_Tokens\shards_cathedrale_v4\cathedrale_manuels_logique.db")

SOURCES = [
    ("sciq_train.parquet", "https://huggingface.co/api/datasets/allenai/sciq/parquet/default/train/0.parquet"),
    ("qasc_train.parquet", "https://huggingface.co/api/datasets/allenai/qasc/parquet/default/train/0.parquet"),
    ("openbookqa_train.parquet", "https://huggingface.co/api/datasets/allenai/openbookqa/parquet/additional/train/0.parquet"),
]


def download(fname: str, url: str) -> Path:
    PILIER17_DIR.mkdir(parents=True, exist_ok=True)
    dest = PILIER17_DIR / fname
    if dest.exists() and dest.stat().st_size > 100_000:
        print(f"   ✅ Déjà présent : {fname} ({dest.stat().st_size / 1e6:.2f} Mo)")
        return dest
    req = urllib.request.Request(url, headers={"User-Agent": "Alix-Cathedrale/1.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
    dest.write_bytes(data)
    print(f"   ⬇️ Gravé : {fname} ({len(data) / 1e6:.2f} Mo)")
    return dest


def clean(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "")).strip()


def build_db() -> None:
    t0 = time.perf_counter()
    p_sciq = download(*SOURCES[0])
    p_qasc = download(*SOURCES[1])
    p_obqa = download(*SOURCES[2])

    entries: List[Tuple[str, str, str]] = []  # (source, kind, text)
    seen: Set[str] = set()

    def add(src: str, kind: str, txt: str):
        t = clean(txt)
        if len(t) < 20:
            return
        k = t.lower()
        if k in seen:
            return
        seen.add(k)
        entries.append((src, kind, t))

    # 1. SciQ : textes explicatifs de manuels de sciences (`support`)
    tbl_s = pq.read_table(p_sciq)
    if "support" in tbl_s.column_names:
        for sup in tbl_s["support"].to_pylist():
            add("SciQ_Textbook", "explication_manuel", sup)

    # 2. QASC : faits unitaires (`fact1`, `fact2`) + synthèses causales 2-sauts (`combinedfact`)
    tbl_q = pq.read_table(p_qasc)
    cols_q = set(tbl_q.column_names)
    for col, kind in (("fact1", "principe_elementaire"), ("fact2", "principe_elementaire"), ("combinedfact", "deduction_2_sauts")):
        if col in cols_q:
            for val in tbl_q[col].to_pylist():
                add("QASC_Science", kind, val)

    # 3. OpenBookQA : principes scientifiques fondamentaux (`fact1`)
    tbl_o = pq.read_table(p_obqa)
    if "fact1" in tbl_o.column_names:
        for val in tbl_o["fact1"].to_pylist():
            add("OpenBookQA_Principes", "principe_fondamental", val)

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = DB_PATH.with_suffix(".db.tmp")
    if tmp.exists():
        tmp.unlink()

    con = sqlite3.connect(str(tmp))
    con.execute("PRAGMA journal_mode=OFF;")
    con.execute("PRAGMA synchronous=OFF;")
    con.execute("CREATE TABLE facts (id INTEGER PRIMARY KEY AUTOINCREMENT, source TEXT, kind TEXT, text TEXT NOT NULL);")
    con.executemany("INSERT INTO facts(source, kind, text) VALUES (?, ?, ?)", entries)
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
    dt = time.perf_counter() - t0
    print(f"✅ PILIER 17 SCELLÉ : {len(entries):,} principes, manuels & déductions 2-sauts | {DB_PATH.stat().st_size / 1e6:.2f} Mo | {dt:.2f} s")

    # Sanity check rapide sur les principes qui nous manquaient!
    con = sqlite3.connect(str(DB_PATH))
    for q in ('friction AND heat', 'magnet AND iron', 'plates AND fold OR rock', 'asteroid AND extinction', 'earth AND rotation AND sun'):
        rows = con.execute(
            "SELECT f.source, f.text FROM facts_fts ft JOIN facts f ON f.id = ft.rowid WHERE facts_fts MATCH ? ORDER BY bm25(facts_fts) LIMIT 1",
            (q,),
        ).fetchall()
        print(f"   • {q:28s} -> {rows[0] if rows else 'NONE'}")
    con.close()


if __name__ == "__main__":
    build_db()
