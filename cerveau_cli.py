#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
CLI direct pour interroger le Vrai Cerveau d'Alix (`C:\Alix\Cerveau_Alix_V4`).
Usage :
  python cerveau_cli.py --stats
  python cerveau_cli.py --find "Christian Duguay"
  python cerveau_cli.py --neighbors "Alix" --limit 15
  python cerveau_cli.py --traverse "Memoire_Alix_Active" "Accord Feminin Strict"
  python cerveau_cli.py --learn "Sujet_A" "Sujet_B"
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cerveau_v4_engine import AlixCerveauV4, REL_IMPLIQUE


def main():
    ap = argparse.ArgumentParser(description="ALIX Cerveau Unifié v4.0 — CLI direct (0 token)")
    ap.add_argument("--dir", default=r"C:\Alix\Cerveau_Alix_V4")
    ap.add_argument("--stats", action="store_true")
    ap.add_argument("--find", type=str)
    ap.add_argument("--neighbors", type=str)
    ap.add_argument("--traverse", nargs=2, metavar=("SRC", "DST"))
    ap.add_argument("--learn", nargs=2, metavar=("SRC", "DST"))
    ap.add_argument("--limit", type=int, default=15)
    ap.add_argument("--imaginaire", action="store_true", help="Autoriser la lecture dans shard_99_imaginaire")
    args = ap.parse_args()

    c = AlixCerveauV4(args.dir)
    try:
        if args.stats or not any((args.find, args.neighbors, args.traverse, args.learn)):
            st = c.stats()
            print(f"🧠 ALIX CERVEAU V4 | ouverture={st['open_ms']} ms | {st['total_nodes']:,} nœuds | {st['total_edges']:,} arêtes | TMS={st['tms_links']}")
            for d in st["detail"]:
                print(f"  • shard_{d['id']:02d}_{d['name']:18s} : {d['nodes']:>10,} nœuds | {d['edges']:>10,} arêtes")

        if args.find:
            hits = c.find_all_nodes(args.find, include_imaginaire=args.imaginaire)
            if not hits:
                print(f"❌ Aucun nœud trouvé pour : {args.find}")
            else:
                for gid in hits:
                    print(f"  ✅ {hex(gid)} -> {c.get_label(gid)}")

        if args.neighbors:
            gid = c.find_node(args.neighbors, include_imaginaire=args.imaginaire)
            if gid is None:
                print(f"❌ Introuvable : {args.neighbors}")
            else:
                print(f"🔗 Voisins de {c.get_label(gid)} ({hex(gid)}) :")
                for nb in c.neighbors(gid, limit=args.limit, include_imaginaire=args.imaginaire):
                    print(f"  --[{nb['rel']} w={nb['weight']}]--> {nb['dst_label']}")

        if args.traverse:
            s_gid = c.find_node(args.traverse[0], include_imaginaire=args.imaginaire)
            d_gid = c.find_node(args.traverse[1], include_imaginaire=args.imaginaire)
            if s_gid is None or d_gid is None:
                print(f"❌ Nœud introuvable : src={s_gid}, dst={d_gid}")
            else:
                res = c.traverse(s_gid, d_gid, max_hops=5, include_imaginaire=args.imaginaire)
                if not res:
                    print("❌ Aucun chemin trouvé (max 5 sauts).")
                else:
                    print(f"⚡ {res['status']} en {res['elapsed_us']} µs | {res.get('hops', 0)} saut(s) | w={res.get('weight')}")
                    if "labels" in res:
                        chain = []
                        for i, lbl in enumerate(res["labels"]):
                            chain.append(lbl)
                            if i < len(res["rels"]):
                                chain.append(f"--[{res['rels'][i]}]-->")
                        print("   " + " ".join(chain))

        if args.learn:
            r = c.learn_fact_live(args.learn[0], REL_IMPLIQUE, args.learn[1])
            print(f"✅ Appris en Tier 2 ({r['elapsed_us']} µs) : {args.learn[0]} --[IMPLIQUE]--> {args.learn[1]}")
    finally:
        c.close()


if __name__ == "__main__":
    main()
