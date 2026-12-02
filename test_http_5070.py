#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""Test HTTP end-to-end de la greffe `/cerveau` et `/cerveau/stats` dans `alix_noyau_resident.py`."""

from __future__ import annotations

import json
import sys
import threading
import urllib.request
from pathlib import Path

MOTEURS = Path(r"C:\Alix\SAUVEGARDE_ALIX\Cerveau Alix\Organes_Souverains\Moteurs")
sys.path.insert(0, str(MOTEURS))

from alix_noyau_resident import AlixNoyauHandler, AlixNoyauResident, ThreadedHTTPServer


def main():
    noyau = AlixNoyauResident()
    assert noyau.monter_cerveau_v4(), "Échec montage Cerveau Alix V4"

    # Port éphémère (0) pour ne jamais collisionner avec un démon déjà lancé sur 5070
    srv = ThreadedHTTPServer(("127.0.0.1", 0), AlixNoyauHandler)
    srv.noyau_resident = noyau
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()

    try:
        # 1. GET /cerveau/stats
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/cerveau/stats", timeout=5) as resp:
            stats = json.loads(resp.read().decode("utf-8"))
        assert stats["shards"] == 7 and stats["total_edges"] > 8_800_000
        print(f"✅ GET  /cerveau/stats -> {stats['total_nodes']:,} nœuds | {stats['total_edges']:,} arêtes | open={stats['open_ms']} ms")

        # 2. POST /cerveau (Cross-Shard Exocerveau -> Cœur)
        req1 = urllib.request.Request(
            f"http://127.0.0.1:{port}/cerveau",
            data=json.dumps({"query": "Lien entre Memoire_Alix_Active et Accord Feminin Strict"}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req1, timeout=5) as resp:
            r1 = json.loads(resp.read().decode("utf-8"))
        assert r1["status"] == "VALIDE" and r1["tokens_used"] == 0
        print(f"✅ POST /cerveau (Cross-Shard) -> {r1['status']} en {r1['elapsed_ms']} ms | {r1['answer'].splitlines()[0]}")

        # 3. POST /cerveau (Verrou Tier 1)
        req2 = urllib.request.Request(
            f"http://127.0.0.1:{port}/cerveau",
            data=json.dumps({"query": "corrige : Alix -> Accord Feminin Strict"}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req2, timeout=5) as resp:
            r2 = json.loads(resp.read().decode("utf-8"))
        assert r2["status"] == "BLOQUE_TIER1_IMMUABLE"
        print(f"✅ POST /cerveau (Tier 1 Lock) -> {r2['status']} en {r2['elapsed_ms']} ms")

        print("🏁 TEST HTTP NOYAU RÉSIDENT (PORT 5070) : 3/3 PASS (0 TOKEN)")
    finally:
        srv.shutdown()
        srv.server_close()
        if noyau.cortex_v4 is not None:
            noyau.cortex_v4.close()


if __name__ == "__main__":
    main()
