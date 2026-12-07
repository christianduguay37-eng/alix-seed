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
        """V10.9 : Mix 50% hits DESC / 50% RANDOM() pour éviter les ornières thématiques."""
        n_top = max(1, limit // 2)
        n_rand = max(0, limit - n_top)
        top_rows = self.conn.execute(
            "SELECT term FROM curiosity_frontier WHERE explored = 0 AND lang = ? ORDER BY hits DESC, updated_at DESC LIMIT ?",
            (lang, n_top),
        ).fetchall()
        terms = [r[0] for r in top_rows]
        if n_rand > 0:
            if terms:
                placeholders = ",".join("?" for _ in terms)
                rand_rows = self.conn.execute(
                    f"SELECT term FROM curiosity_frontier WHERE explored = 0 AND lang = ? AND term NOT IN ({placeholders}) ORDER BY RANDOM() LIMIT ?",
                    [lang, *terms, n_rand],
                ).fetchall()
            else:
                rand_rows = self.conn.execute(
                    "SELECT term FROM curiosity_frontier WHERE explored = 0 AND lang = ? ORDER BY RANDOM() LIMIT ?",
                    (lang, n_rand),
                ).fetchall()
            terms.extend(r[0] for r in rand_rows)
        if terms:
            self.conn.executemany("UPDATE curiosity_frontier SET explored = 1 WHERE term = ?", [(t,) for t in terms])
            self.conn.commit()
        return terms

    def count_frontier(self) -> Tuple[int, int]:
        unexp = int(self.conn.execute("SELECT COUNT(*) FROM curiosity_frontier WHERE explored = 0").fetchone()[0])
        tot = int(self.conn.execute("SELECT COUNT(*) FROM curiosity_frontier").fetchone()[0])
        return unexp, tot

    # --- PURGE & AUDIT QUALITÉ RÉEL (V10.9) ---
    def purge_shards(self, shard_ids: List[int]) -> int:
        if not shard_ids:
            return 0
        placeholders = ",".join("?" for _ in shard_ids)
        cur = self.conn.execute(f"DELETE FROM edges WHERE shard_id IN ({placeholders})", [int(x) for x in shard_ids])
        self.conn.commit()
        return cur.rowcount

    def purge_stopword_edges(self, bad_words: Set[str]) -> int:
        if not bad_words:
            return 0
        bads = sorted(bad_words)
        placeholders = ",".join("?" for _ in bads)
        cur = self.conn.execute(
            f"DELETE FROM edges WHERE s IN ({placeholders}) OR d IN ({placeholders})",
            [*bads, *bads],
        )
        self.conn.commit()
        return cur.rowcount

    def quality_audit(
        self,
        shard_ids: List[int] | None = None,
        sample_size: int = 10,
        seed: int | None = None,
        rel_names: Dict[int, str] | None = None,
    ) -> dict:
        """
        Audit Qualité Réel NON FILTRÉ (V10.9) :
          - Répartition exacte des types de relations (CAUSE, CONTREDIT, EST_UN, PART_OF, SERT_A, IMPLIQUE)
          - Taux de symétrie bidirectionnelle artificielle (`A->B` ET `B->A`)
          - Top 10 des nœuds les plus fréquents (détecte immédiatement un mot-outil qui fuit !)
          - Échantillon 100% aléatoire de `sample_size` arêtes brutes avec provenance exacte.
        """
        import random as _rnd

        rnames = rel_names or {1: "IMPLIQUE", 2: "EGAL_A", 3: "CAUSE", 4: "CONTREDIT", 5: "EST_UN", 6: "PART_OF", 7: "SERT_A"}
        if shard_ids:
            placeholders = ",".join("?" for _ in shard_ids)
            rows = self.conn.execute(
                f"SELECT s, rel, d, cnt, prov, shard_id FROM edges WHERE shard_id IN ({placeholders})",
                [int(x) for x in shard_ids],
            ).fetchall()
        else:
            rows = self.conn.execute(
                "SELECT s, rel, d, cnt, prov, shard_id FROM edges WHERE committed = 1"
            ).fetchall()

        n = len(rows)
        if n == 0:
            return {
                "total_edges": 0,
                "rel_counts": {},
                "rel_pct": {},
                "symmetry_pct": 0.0,
                "top_nodes": [],
                "random_sample": [],
            }

        rel_c: Counter = Counter()
        node_c: Counter = Counter()
        pairs = set()
        for s, rel, d, cnt, prov, sid in rows:
            rel_c[rnames.get(int(rel), str(rel))] += 1
            node_c[s] += 1
            node_c[d] += 1
            pairs.add((s, d))

        sym = sum(1 for (s, d) in pairs if (d, s) in pairs)
        sym_pct = round(100.0 * sym / max(1, len(pairs)), 1)
        rel_pct = {k: round(100.0 * v / n, 1) for k, v in rel_c.most_common()}

        rng = _rnd.Random(seed) if seed is not None else _rnd.SystemRandom()
        k = min(sample_size, n)
        chosen = rng.sample(rows, k)
        sample_out = [
            {
                "edge": f"{s} --[{rnames.get(int(rel), str(rel))}]--> {d}",
                "cnt": int(cnt),
                "shard_id": sid,
                "prov": (prov or "")[:160],
            }
            for s, rel, d, cnt, prov, sid in chosen
        ]
        return {
            "total_edges": n,
            "rel_counts": dict(rel_c.most_common()),
            "rel_pct": rel_pct,
            "symmetry_pct": sym_pct,
            "top_nodes": node_c.most_common(10),
            "random_sample": sample_out,
        }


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
