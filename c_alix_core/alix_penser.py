#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
ALIX PENSER v2.0 — Interface CLI du Mécanisme de Pensée Algébrique 32 Atomes (C99 pur)
Usage :
  python C:\Alix\C_Alix_Core\alix_penser.py "Why does a plant grow slower in shade than in sunlight?"
"""
from __future__ import annotations

import sys
from pathlib import Path

CORE_DIR = Path(r"C:\Alix\C_Alix_Core")
if str(CORE_DIR) not in sys.path:
    sys.path.insert(0, str(CORE_DIR))

from alix_c_bridge import AlixCCoreBridge


def print_thought(q: str, r: dict):
    print("=" * 80)
    print(f"QUESTION  : {q}")
    print(
        f"VERDICT   : {r['verdict']} (Noisy-OR={r['confidence']:.3f}, disjoints={r['disjoint_paths']}, "
        f"cross_shard={r['cross_shard_ok']}) | Intention={r['intent']} | Echelle={r['scale']} | {r['elapsed_ms']:.2f} ms"
    )
    print(f"GARDES    : bloques_table(vide)={r['blocked_table']} | bloques_G6(hubs)={r['blocked_g6']}")
    print(f"ANCRES    : {', '.join(r['anchors'])}")

    if r["chains"]:
        print("CHAINES ALGEBRIQUES VALIDES (ALIX_COMP[1024] != 0, maillon faible escompte) :")
        for c in r["chains"][:6]:
            cs = " [CROSS-SHARD]" if c["cross_shard"] else ""
            if c["hops"] == 1:
                print(f"  - {c['src']} --[{c['rel1']}]--> {c['dst']}  => {c['composed']} (conf={c['score']:.3f}){cs}")
            else:
                print(f"  - {c['src']} --[{c['rel1']}]--> ({c['mid']}) --[{c['rel2']}]--> {c['dst']}  => {c['composed']} (conf={c['score']:.3f}){cs}")
    else:
        print("CHAINES   : aucune chaine legale n'a franchi la table 32 atomes + G6 (zero hallucination).")

    if r["tensions"]:
        print("AXES / OPPOSITIONS (alix_semlex64.bin) :")
        for t in r["tensions"]:
            print(f"  ! {t['a']} <-> {t['b']}  [{t['kind']}]")

    if r["inv_samples"]:
        print(f"BIBLIOTHEQUE (Index Inverse 3,6M, separe du verdict : {r['inv_doc_hits']} croisements) :")
        for s in r["inv_samples"][:2]:
            print(f"  > {s}")


def main():
    b = AlixCCoreBridge()
    if len(sys.argv) > 1:
        qs = [" ".join(sys.argv[1:])]
    else:
        qs = [
            "Why does a green plant grow slower in the shade than in sunlight?",
            "How does ideology reproduce social class inequality between rich and poor in society?",
            "What is the relationship between democracy, freedom, and justice?",
            "Why did Zorblax-999 teleport the quantum flamingo to Mars?",
        ]
    for q in qs:
        res = b.think(q)
        print_thought(q, res)
    b.close()


if __name__ == "__main__":
    main()
