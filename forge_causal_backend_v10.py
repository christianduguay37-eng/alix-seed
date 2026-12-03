#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  🧭💾 FORGE BACKEND SQLITE — MoteurDeductifCausal v10.0 MASSIF (SHARD 06 + LOIS)
================================================================================
  Charge les 31 962 arêtes causales/physiques/logiques de `shard_06_physique_logique`
  + les 68 lois causales universelles dans le vrai `BackendSQLite` natif de
  `alix_moteur_deductif_causal.py` (`C:\Alix\Cerveau_Alix_V4\alix_causal_backend_v10.db`),
  avec indexation SQLite optimale pour requêtes Dijkstra / Abduction / do(X) < 1 ms.
================================================================================
"""

from __future__ import annotations

import sqlite3
import sys
import time
from pathlib import Path

CERVEAU_DIR = Path(r"C:\Alix\Cerveau_Alix_V4")
UNIF_SRC = Path(r"C:\Alix\SAUVEGARDE_ALIX\Cerveau Alix\_Unification_Alix\src")
for _p in (str(CERVEAU_DIR), str(CERVEAU_DIR / "capacites_forgees"), str(UNIF_SRC)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from alix.solveurs.alix_moteur_deductif_causal import BackendSQLite, FaitRelationnel
from alix_kernel_causal_qcm import LOIS_CAUSALES_UNIVERSELLES
from cerveau_v4_engine import (
    AlixCerveauV4,
    REL_CAUSE,
    REL_CONTREDIT,
    REL_EGAL_A,
    REL_IMPLIQUE,
    REL_IS_A,
    REL_PART_OF,
    REL_USED_FOR,
    unpack_gid,
)

OUT_DB = CERVEAU_DIR / "alix_causal_backend_v10.db"

REL_KSIL_TO_CAUSAL = {
    REL_CAUSE: "cause",
    REL_IMPLIQUE: "implique",
    REL_IS_A: "est_un",
    REL_PART_OF: "possede_propriete",
    REL_USED_FOR: "permet",
    REL_EGAL_A: "est",
    REL_CONTREDIT: "empeche",
}


def main():
    t0 = time.perf_counter()
    print("=" * 82, flush=True)
    print("🧭💾 FORGE BACKEND SQLITE — MoteurDeductifCausal v10.0 MASSIF", flush=True)
    print("=" * 82, flush=True)

    tmp = OUT_DB.with_suffix(".db.tmp")
    if tmp.exists():
        tmp.unlink()

    # Initialiser le schéma exact de BackendSQLite
    be = BackendSQLite(str(tmp))
    conn = be.conn
    conn.execute("PRAGMA synchronous=OFF;")
    conn.execute("PRAGMA journal_mode=OFF;")

    rows = []
    seen = set()

    # 1. Lois causales universelles (haute confiance)
    for s, r, o, w, ex in LOIS_CAUSALES_UNIVERSELLES:
        k = (s.lower(), r, o.lower(), 0)
        if k not in seen:
            seen.add(k)
            rows.append((s.lower(), r, o.lower(), ex, float(w), 0, 0))

    # 2. Toutes les arêtes causales de shard_06_physique_logique (OpenStax + Open-Phi + SciQ + QASC + OpenBookQA)
    cerveau = AlixCerveauV4(CERVEAU_DIR)
    sh6 = cerveau.shards.get(6)
    if sh6 is None:
        cerveau.close()
        raise RuntimeError("shard_06_physique_logique introuvable dans AlixCerveauV4 !")

    for slot in range(sh6.node_cnt):
        s_lbl = sh6.get_label(slot).strip().lower()
        for _euid, dst_g, rel, _fl, _hops, w in sh6.iter_outgoing(slot, limit=120):
            r_name = REL_KSIL_TO_CAUSAL.get(rel, "implique")
            _dsid, dloc = unpack_gid(dst_g)
            d_lbl = sh6.get_label(dloc).strip().lower() if _dsid == 6 else cerveau.get_label(dst_g).split(":", 1)[-1].lower()
            k = (s_lbl, r_name, d_lbl, 0)
            if s_lbl and d_lbl and s_lbl != d_lbl and k not in seen:
                seen.add(k)
                rows.append((s_lbl, r_name, d_lbl, f"shard_06:{s_lbl} {r_name} {d_lbl}", float(w), 0, 0))
    cerveau.close()

    conn.executemany(
        "INSERT OR IGNORE INTO faits (sujet, relation, objet, explication, poids, negatif, derive) VALUES (?, ?, ?, ?, ?, ?, ?)",
        rows,
    )
    conn.execute("CREATE INDEX IF NOT EXISTS idx_faits_sujet ON faits(sujet);")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_faits_objet ON faits(objet);")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_faits_rel ON faits(relation);")
    conn.commit()
    total_cnt = conn.execute("SELECT COUNT(*) FROM faits").fetchone()[0]
    conn.execute("PRAGMA journal_mode=WAL;")
    be.fermer()

    if OUT_DB.exists():
        OUT_DB.unlink()
    tmp.replace(OUT_DB)

    print(
        f"✅ BACKEND SQLITE CAUSAL v10 SCELLÉ : {total_cnt:,} faits causaux/physiques\n"
        f"   Fichier : {OUT_DB} ({OUT_DB.stat().st_size / 1e6:.2f} Mo) en {time.perf_counter() - t0:.2f} s",
        flush=True,
    )
    print("=" * 82, flush=True)


if __name__ == "__main__":
    main()
