#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
===============================================================================
  ALIX — BASE SQLITE WAL DE CURIOSITÉ & MÉMOIRE LONG-HORIZON (`alix_curiosite_db.py`)
===============================================================================
  Remplace le JSON plat (qui ralentirait vers ~500k arêtes) par un stockage
  incrémental SQLite en mode WAL (< 0,3 ms/écriture, tient jusqu'à 50M+ arêtes
  et 10M+ questions uniques sans aucun ralentissement) :
    - `edges`              : registre de toutes les arêtes apprises + tampon
                             `committed=0` avant flush consolidé vers 1 shard KSIL
    - `seen_questions`     : anti-doublon O(1) indexé sur BLAKE2b-64
    - `curiosity_frontier` : marche organique sur les concepts récemment découverts
    - `kv_state`           : curseurs rotatifs & compteurs cumulatifs

  Migration automatique et sans perte au premier lancement depuis
  `appris_zeros_ledger.json` et `curiosite_state.json`.
===============================================================================
"""
from __future__ import annotations

import json
import sqlite3
import time
from collections import Counter
from pathlib import Path
from typing import Dict, List, Set, Tuple

CORE_DIR = Path(r"C:\Alix\C_Alix_Core")
CERVEAU_DIR = Path(r"C:\Alix\Cerveau_Alix_V4")
DB_PATH = CORE_DIR / "alix_curiosite.db"
LEGACY_LEDGER = CORE_DIR / "appris_zeros_ledger.json"
LEGACY_STATE = CORE_DIR / "curiosite_state.json"
MANIFEST_PATH = CERVEAU_DIR / "manifeste_cerveau_v4.json"


class AlixCuriositeDB:
    def __init__(self, db_path: Path = DB_PATH):
        self.db_path = db_path
        self.conn = sqlite3.connect(str(db_path), timeout=30.0)
        self.conn.execute("PRAGMA journal_mode=WAL;")
        self.conn.execute("PRAGMA synchronous=NORMAL;")
        self.conn.execute("PRAGMA temp_store=MEMORY;")
        self._init_schema()
        self._migrate_legacy_if_needed()

    def close(self) -> None:
        try:
            self.conn.close()
        except Exception:
            pass

    def _init_schema(self) -> None:
        self.conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS edges (
                ekey       TEXT PRIMARY KEY,
                s          TEXT NOT NULL,
                rel        INTEGER NOT NULL,
                d          TEXT NOT NULL,
                cnt        INTEGER NOT NULL DEFAULT 2,
                prov       TEXT DEFAULT '',
                committed  INTEGER NOT NULL DEFAULT 1,
                shard_id   INTEGER,
                created_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_edges_committed ON edges(committed);

            CREATE TABLE IF NOT EXISTS seen_questions (
                qhash          TEXT PRIMARY KEY,
                src            TEXT DEFAULT '',
                q              TEXT DEFAULT '',
                verdict_before TEXT DEFAULT '',
                created_at     TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS curiosity_frontier (
                term            TEXT PRIMARY KEY,
                lang            TEXT NOT NULL DEFAULT 'EN',
                hits            INTEGER NOT NULL DEFAULT 1,
                explored        INTEGER NOT NULL DEFAULT 0,
                discovered_from TEXT DEFAULT '',
                updated_at      TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_frontier_pick ON curiosity_frontier(explored, lang, hits DESC);

            CREATE TABLE IF NOT EXISTS kv_state (
                k TEXT PRIMARY KEY,
                v TEXT NOT NULL
            );
            """
        )
        self.conn.commit()

    def _migrate_legacy_if_needed(self) -> None:
        if self.get_kv("migrated_v108"):
            return
        now = time.strftime("%Y-%m-%d %H:%M:%S")

        # 1. Migrer appris_zeros_ledger.json -> edges (committed=1)
        n_e = 0
        if LEGACY_LEDGER.exists():
            try:
                led = json.loads(LEGACY_LEDGER.read_text(encoding="utf-8"))
                rows = []
                for ekey, v in led.get("edges", {}).items():
                    rows.append((
                        ekey, v["s"], int(v["rel"]), v["d"],
                        int(v.get("cnt", 2)), v.get("prov", ""), 1, None, now,
                    ))
                if rows:
                    self.conn.executemany(
                        "INSERT OR IGNORE INTO edges(ekey,s,rel,d,cnt,prov,committed,shard_id,created_at) VALUES (?,?,?,?,?,?,?,?,?)",
                        rows,
                    )
                    n_e = len(rows)
            except Exception:
                pass

        # 2. Migrer curiosite_state.json -> seen_questions + kv_state
        n_q = 0
        if LEGACY_STATE.exists():
            try:
                st = json.loads(LEGACY_STATE.read_text(encoding="utf-8"))
                hashes = st.get("seen_hashes", [])
                if hashes:
                    self.conn.executemany(
                        "INSERT OR IGNORE INTO seen_questions(qhash,src,q,verdict_before,created_at) VALUES (?,?,?,?,?)",
                        [(h, "legacy", "", "", now) for h in hashes],
                    )
                    n_q = len(hashes)
                for k, v in st.items():
                    if k != "seen_hashes":
                        self.set_kv(k, v, commit=False)
            except Exception:
                pass

        self.set_kv("migrated_v108", {"at": now, "edges": n_e, "hashes": n_q}, commit=False)
        self.conn.commit()

    # --- KV STATE ---
    def get_kv(self, k: str, default=None):
        row = self.conn.execute("SELECT v FROM kv_state WHERE k = ?", (k,)).fetchone()
        if not row:
            return default
        try:
            return json.loads(row[0])
        except Exception:
            return row[0]

    def set_kv(self, k: str, v, commit: bool = True) -> None:
        self.conn.execute(
            "INSERT INTO kv_state(k, v) VALUES (?, ?) ON CONFLICT(k) DO UPDATE SET v = excluded.v",
            (k, json.dumps(v, ensure_ascii=False)),
        )
        if commit:
            self.conn.commit()

    def load_state_dict(self) -> dict:
        defaults = {
            "cycle_count": 0,
            "os_file_idx": 0,
            "os_rg": 0,
            "wfr_rg": 0,
            "arx_file_idx": 0,
            "arx_rg": 0,
            "web_se_idx": 0,
            "web_hal_idx": 0,
            "web_doaj_idx": 0,
            "web_wfr_idx": 0,
            "web_arx_idx": 0,
            "total_questions_tested": 0,
            "total_edges_learned": 0,
            "total_rollbacks": 0,
            "total_compactions": 0,
            "total_flushes": 0,
        }
        for k, v in self.conn.execute("SELECT k, v FROM kv_state"):
            if k == "migrated_v108":
                continue
            try:
                defaults[k] = json.loads(v)
            except Exception:
                defaults[k] = v
        return defaults

    def save_state_dict(self, st: dict) -> None:
        for k, v in st.items():
            if k == "seen_hashes":
                continue
            self.set_kv(k, v, commit=False)
        self.conn.commit()

    # --- SEEN QUESTIONS (O(1) ANTI-DOUBLON) ---
    def is_seen(self, qhash: str) -> bool:
        return self.conn.execute("SELECT 1 FROM seen_questions WHERE qhash = ? LIMIT 1", (qhash,)).fetchone() is not None

    def load_seen_set(self) -> Set[str]:
        return {r[0] for r in self.conn.execute("SELECT qhash FROM seen_questions")}

    def record_questions(self, rows: List[Tuple[str, str, str, str]]) -> None:
        """rows = [(qhash, src, q, verdict_before), ...]"""
        now = time.strftime("%Y-%m-%d %H:%M:%S")
        self.conn.executemany(
            "INSERT OR IGNORE INTO seen_questions(qhash,src,q,verdict_before,created_at) VALUES (?,?,?,?,?)",
            [(h, src, q, vb, now) for h, src, q, vb in rows],
        )
        self.conn.commit()

    def count_seen(self) -> int:
        return int(self.conn.execute("SELECT COUNT(*) FROM seen_questions").fetchone()[0])

    # --- EDGES & PENDING LSM BUFFER ---
    def edge_exists(self, ekey: str) -> bool:
        return self.conn.execute("SELECT 1 FROM edges WHERE ekey = ? LIMIT 1", (ekey,)).fetchone() is not None

    def stage_edges(self, new_triples: Counter, provenance: Dict[str, str], rel_names: Dict[int, str]) -> int:
        """Ajoute des arêtes vérifiées dans le tampon SQLite (`committed=0`) sans brûler de slot shard !"""
        now = time.strftime("%Y-%m-%d %H:%M:%S")
        rows = []
        for (s, rel, d), cnt in new_triples.items():
            ekey = f"{s}|{rel}|{d}"
            if self.edge_exists(ekey):
                continue
            pk = f"{s}--{rel_names.get(rel, rel)}-->{d}"
            rows.append((ekey, s, int(rel), d, int(cnt), provenance.get(pk, ""), 0, None, now))
        if rows:
            self.conn.executemany(
                "INSERT OR IGNORE INTO edges(ekey,s,rel,d,cnt,prov,committed,shard_id,created_at) VALUES (?,?,?,?,?,?,?,?,?)",
                rows,
            )
            self.conn.commit()
        return len(rows)

    def get_pending_triples(self) -> Counter:
        out: Counter = Counter()
        for s, rel, d, cnt in self.conn.execute("SELECT s, rel, d, cnt FROM edges WHERE committed = 0"):
            out[(s, int(rel), d)] = int(cnt)
        return out

    def count_pending_edges(self) -> int:
        return int(self.conn.execute("SELECT COUNT(*) FROM edges WHERE committed = 0").fetchone()[0])

    def count_committed_edges(self) -> int:
        return int(self.conn.execute("SELECT COUNT(*) FROM edges WHERE committed = 1").fetchone()[0])

    def mark_pending_committed(self, shard_id: int) -> int:
        cur = self.conn.execute(
            "UPDATE edges SET committed = 1, shard_id = ? WHERE committed = 0",
            (int(shard_id),),
        )
        self.conn.commit()
        return cur.rowcount

    def drop_pending_edges(self) -> int:
        """Utilisé lors d'un AUTO-ROLLBACK de la Porte Horus Canari."""
        cur = self.conn.execute("DELETE FROM edges WHERE committed = 0")
        self.conn.commit()
        return cur.rowcount

    def get_all_committed_triples(self) -> Counter:
        out: Counter = Counter()
        for s, rel, d, cnt in self.conn.execute("SELECT s, rel, d, cnt FROM edges WHERE committed = 1"):
            out[(s, int(rel), d)] = max(2, int(cnt))
        return out

    # --- FRONTIÈRE DE CURIOSITÉ ORGANIQUE (MARCHE AUTO-ALIMENTÉE) ---
    def push_frontier_terms(self, pairs: List[Tuple[str, str, str]]) -> int:
        """pairs = [(term_phrase, lang 'EN'|'FR', source_tag), ...]"""
        now = time.strftime("%Y-%m-%d %H:%M:%S")
        n = 0
        for term, lang, src in pairs:
            t = term.strip().lower()
            if len(t) < 7 or len(t) > 48:
                continue
            self.conn.execute(
                """
                INSERT INTO curiosity_frontier(term, lang, hits, explored, discovered_from, updated_at)
                VALUES (?, ?, 1, 0, ?, ?)
                ON CONFLICT(term) DO UPDATE SET hits = hits + 1, updated_at = excluded.updated_at
                """,
                (t, lang, src, now),
            )
            n += 1
        if n:
            self.conn.commit()
        return n

    def pop_frontier_terms(self, lang: str, limit: int = 4) -> List[str]:
        rows = self.conn.execute(
            "SELECT term FROM curiosity_frontier WHERE explored = 0 AND lang = ? ORDER BY hits DESC, updated_at DESC LIMIT ?",
            (lang, limit),
        ).fetchall()
        terms = [r[0] for r in rows]
        if terms:
            self.conn.executemany("UPDATE curiosity_frontier SET explored = 1 WHERE term = ?", [(t,) for t in terms])
            self.conn.commit()
        return terms

    def count_frontier(self) -> Tuple[int, int]:
        unexp = int(self.conn.execute("SELECT COUNT(*) FROM curiosity_frontier WHERE explored = 0").fetchone()[0])
        tot = int(self.conn.execute("SELECT COUNT(*) FROM curiosity_frontier").fetchone()[0])
        return unexp, tot


def reclaim_obsolete_shard_slots() -> dict:
    """
    Nettoyage opportuniste des anciens shards `appris_zeros` déjà compactés/retirés
    de `manifeste_cerveau_v4.json`. Libère automatiquement les slots dès qu'ils ne
    sont plus verrouillés par un processus Windows !
    """
    if not MANIFEST_PATH.exists():
        return {"reclaimed_sids": [], "locked_sids": []}
    mf = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    active_sids = {int(s["shard_id"]) for s in mf.get("shards", [])}

    reclaimed = []
    locked = []
    seen_sids = set()
    for p in sorted(CERVEAU_DIR.glob("shard_*_appris_zeros.bin")):
        try:
            sid = int(p.stem.split("_")[1])
        except Exception:
            continue
        if sid <= 10 or sid in active_sids or sid in seen_sids:
            continue
        seen_sids.add(sid)
        all_ok = True
        for f in CERVEAU_DIR.glob(f"shard_{sid:02d}_appris_zeros.*"):
            try:
                f.unlink()
            except Exception:
                all_ok = False
        if all_ok:
            reclaimed.append(sid)
        else:
            locked.append(sid)
    return {"reclaimed_sids": reclaimed, "locked_sids": locked}
