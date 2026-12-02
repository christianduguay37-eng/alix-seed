#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  🌱🧠 ALIX SEED — BOOTSTRAP UNIVERSEL 1-COMMANDE (0 DÉPENDANCE, 0 TOKEN)
================================================================================
  Fait naître un cerveau `mmap` KSILSHD4 complet, propre et souverain dans
  n'importe quel dossier (Windows / Linux / macOS), sans aucune donnée privée
  d'une autre instance :
    python bootstrap_seed.py --target ./Mon_Cerveau --owner "Prénom" [--notes ./mes_notes]

  Ce que la Graine fait automatiquement :
    1. Forge `shard_00_coeur_identite` (Tier 1 verrouillé : propriétaire + non-nuisance)
    2. Compile vos notes Markdown locales (si `--notes`) en `shard_01_exocerveau`
    3. Initialise `shard_05_memoire_vivante` (Tier 2 writable : 100k nœuds / 250k arêtes)
    4. Initialise `shard_99_imaginaire` (Sanctuaire étanche)
    5. Écrit `manifeste_cerveau_v4.json` + exécute un auto-diagnostic 5/5 PASS
================================================================================
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
import time
from pathlib import Path
from typing import Dict, List, Set, Tuple

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

from cerveau_v4_engine import (
    AlixCerveauV4,
    FLAG_SHARD_NORMAL,
    FLAG_SHARD_SANCTUARY,
    FLAG_SHARD_TIER1_LOCKED,
    FLAG_SHARD_WRITABLE,
    REL_HAS_TAG,
    REL_IMPLIQUE,
    REL_IS_A,
    REL_PART_OF,
    REL_WIKILINK,
    ShardBuilderV4,
    pack_gid,
    unpack_gid,
)

if sys.platform.startswith("win"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

WIKILINK_RE = re.compile(r"\[\[([^\]|#]+)")
TAG_RE = re.compile(r"(?<!\w)#([a-zA-Z0-9_\-éèêëàâäîïôöùûüç]{3,40})")


def bootstrap_seed(target_dir: Path, owner: str = "Artisan", notes_dir: Path | None = None) -> Dict:
    t0 = time.perf_counter()
    target_dir = Path(target_dir).resolve()
    target_dir.mkdir(parents=True, exist_ok=True)

    # Copier le moteur minimal si target_dir != THIS_DIR
    if target_dir != THIS_DIR:
        for fn in ("cerveau_v4_engine.py", "cerveau_sommeil_v4.py", "cerveau_cli.py"):
            src = THIS_DIR / fn
            if src.exists():
                shutil.copy2(src, target_dir / fn)

    shards_meta: List[Dict] = []

    # 1. shard_00_coeur_identite (Tier 1 verrouillé pour ce nouveau propriétaire)
    b0 = ShardBuilderV4(
        shard_id=0,
        name="coeur_identite",
        domain_desc=f"identite {owner} souverainete non nuisance preuve",
        shard_flags=FLAG_SHARD_TIER1_LOCKED,
    )
    axioms = [
        ("Cerveau_Seed_V4", REL_IS_A, "Exocerveau Souverain Local 0 Token", 1.0),
        ("Cerveau_Seed_V4", REL_PART_OF, owner, 1.0),
        (owner, REL_IMPLIQUE, "Souverainete Absolue de la Volition", 1.0),
        ("Loi_Non_Nuisance", REL_IMPLIQUE, "Consentement Explicite Obligatoire", 1.0),
        ("Loi_de_la_Preuve", REL_IMPLIQUE, "Sans Faits Etablis Aucune Contrainte", 1.0),
        ("Cerveau_Seed_V4", REL_IMPLIQUE, "Loi_Non_Nuisance", 1.0),
        ("Cerveau_Seed_V4", REL_IMPLIQUE, "Loi_de_la_Preuve", 1.0),
    ]
    for s, r, d, w in axioms:
        sg = b0.get_or_add_node(s)
        dg = b0.get_or_add_node(d)
        _, sloc = unpack_gid(sg)
        b0.add_edge(sloc, dg, r, weight=w)
    owner_gid = pack_gid(0, b0.key_to_slot[owner.strip().lower()])
    shards_meta.append(b0.write_to_disk(target_dir))

    # 2. shard_01_exocerveau (notes locales du propriétaire si fournies)
    b1 = ShardBuilderV4(
        shard_id=1,
        name="exocerveau",
        domain_desc="notes locales markdown wikilinks tags",
        shard_flags=FLAG_SHARD_NORMAL,
    )
    root_n = b1.get_or_add_node("Index_Notes_Locales")
    _, rloc = unpack_gid(root_n)
    b1.add_edge(rloc, owner_gid, REL_PART_OF, weight=0.98)

    notes_indexed = 0
    if notes_dir and Path(notes_dir).exists():
        seen: Set[Tuple[int, int, int]] = set()
        for root, dirs, files in os.walk(notes_dir):
            dirs[:] = [d for d in dirs if not d.startswith(".") and d not in (".obsidian", ".trash", "__pycache__")]
            for fn in files:
                if not fn.endswith(".md"):
                    continue
                fp = Path(root) / fn
                sg = b1.get_or_add_node(fp.stem)
                _, sloc = unpack_gid(sg)
                b1.add_edge(sloc, root_n, REL_PART_OF, weight=0.90)
                notes_indexed += 1
                try:
                    txt = fp.read_text(encoding="utf-8", errors="ignore")
                except Exception:
                    continue
                for m in WIKILINK_RE.finditer(txt):
                    tgt = m.group(1).strip()
                    if 2 <= len(tgt) <= 120:
                        dg = b1.get_or_add_node(tgt)
                        if dg != sg and (sloc, dg, REL_WIKILINK) not in seen:
                            seen.add((sloc, dg, REL_WIKILINK))
                            b1.add_edge(sloc, dg, REL_WIKILINK, weight=0.92)
                for m in TAG_RE.finditer(txt):
                    dg = b1.get_or_add_node("tag:" + m.group(1).lower())
                    if (sloc, dg, REL_HAS_TAG) not in seen:
                        seen.add((sloc, dg, REL_HAS_TAG))
                        b1.add_edge(sloc, dg, REL_HAS_TAG, weight=0.82)
    shards_meta.append(b1.write_to_disk(target_dir))

    # 3. shard_05_memoire_vivante (Tier 2 writable)
    b5 = ShardBuilderV4(
        shard_id=5,
        name="memoire_vivante",
        domain_desc="memoire vivante tier 2 apprentissage continu",
        shard_flags=FLAG_SHARD_WRITABLE,
    )
    g_born = b5.get_or_add_node("Naissance_Seed_V4")
    g_date = b5.get_or_add_node(time.strftime("%Y-%m-%d"))
    _, bl = unpack_gid(g_born)
    b5.add_edge(bl, g_date, REL_IMPLIQUE, weight=0.99)
    b5.add_edge(bl, owner_gid, REL_PART_OF, weight=0.99)
    shards_meta.append(b5.write_to_disk(target_dir, extra_node_cap=100000, extra_edge_cap=250000))

    # 4. shard_99_imaginaire (Sanctuaire étanche)
    b99 = ShardBuilderV4(
        shard_id=99,
        name="imaginaire",
        domain_desc="sanctuaire imaginaire fiction etanche",
        shard_flags=FLAG_SHARD_SANCTUARY,
    )
    g_s = b99.get_or_add_node("Sanctuaire_Imaginaire_Etanche")
    g_r = b99.get_or_add_node("Registre_Fiction")
    _, sl = unpack_gid(g_s)
    b99.add_edge(sl, g_r, REL_PART_OF, weight=0.95)
    shards_meta.append(b99.write_to_disk(target_dir))

    manifest = {
        "version": "ALIX_SEED_V1.0",
        "owner": owner,
        "built_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "notes_indexed": notes_indexed,
        "total_nodes": sum(s["nodes"] for s in shards_meta),
        "total_edges": sum(s["edges"] for s in shards_meta),
        "total_mb": round(sum(s["total_mb"] for s in shards_meta), 2),
        "shards": shards_meta,
    }
    (target_dir / "manifeste_cerveau_v4.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    # 5. Auto-diagnostic immédiat (5 preuves)
    c = AlixCerveauV4(target_dir)
    try:
        g_seed = c.find_node("Cerveau_Seed_V4")
        g_own = c.find_node(owner)
        g_sanc_hid = c.find_node("Sanctuaire_Imaginaire_Etanche", include_imaginaire=False)
        g_sanc_vis = c.find_node("Sanctuaire_Imaginaire_Etanche", include_imaginaire=True)
        res_t1 = c.contradict_tms(g_seed, g_own)
        c.learn_fact_live("Seed_Test_A", REL_IMPLIQUE, "Seed_Test_B", weight=0.95)
        g_a = c.find_node("Seed_Test_A")
        g_b = c.find_node("Seed_Test_B")
        trav = c.traverse(g_a, g_b, max_hops=2)
        st = c.stats()
        checks = {
            "open_mmap_ok": st["open_ms"] < 100.0,
            "lookup_owner_ok": g_own is not None,
            "tier1_locked_ok": res_t1.get("status") == "BLOQUE_TIER1_IMMUABLE",
            "sanctuary_isolated_ok": (g_sanc_hid is None and g_sanc_vis is not None),
            "tier2_live_learn_ok": (trav is not None and trav["status"] == "VALIDE"),
        }
    finally:
        c.close()

    passed = sum(1 for v in checks.values() if v)
    return {
        "status": "SEED_READY" if passed == len(checks) else "SEED_FAIL",
        "target_dir": str(target_dir),
        "owner": owner,
        "notes_indexed": notes_indexed,
        "open_ms": st["open_ms"],
        "total_nodes": st["total_nodes"],
        "total_edges": st["total_edges"],
        "checks_passed": f"{passed}/{len(checks)}",
        "checks": checks,
        "elapsed_ms": round((time.perf_counter() - t0) * 1e3, 2),
        "tokens_used": 0,
    }


def main():
    ap = argparse.ArgumentParser(description="🌱 ALIX SEED — Naissance d'un cerveau v4 portable (0 token)")
    ap.add_argument("--target", required=True, help="Dossier cible du nouveau cerveau")
    ap.add_argument("--owner", default="Artisan", help="Nom du propriétaire souverain")
    ap.add_argument("--notes", default=None, help="Dossier optionnel de notes Markdown à indexer")
    args = ap.parse_args()

    rep = bootstrap_seed(Path(args.target), owner=args.owner, notes_dir=Path(args.notes) if args.notes else None)
    print(json.dumps(rep, indent=2, ensure_ascii=False))
    sys.exit(0 if rep["status"] == "SEED_READY" else 1)


if __name__ == "__main__":
    main()
