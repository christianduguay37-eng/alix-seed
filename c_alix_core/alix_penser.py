#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
ALIX PENSER v2.1 — Pensée Algébrique 32 Atomes + 5 Zéros Typés (`alix_zeros.bin`)
Usage :
  python C:\Alix\C_Alix_Core\alix_penser.py "Why does a plant grow slower in shade than in sunlight?"
"""
from __future__ import annotations

import struct
import sys
from collections import Counter
from pathlib import Path

CORE_DIR = Path(r"C:\Alix\C_Alix_Core")
if str(CORE_DIR) not in sys.path:
    sys.path.insert(0, str(CORE_DIR))

from alix_c_bridge import AlixCCoreBridge, ZEROS_LOG_PATH
from alix_synthese import synth_answer

ATOM_NAMES = [
    "EGAL_A","EST_UN","SOUS_TYPE","PART_OF","A_POUR_PART","IMPLIQUE","REQUIERT",
    "CAUSE","EFFET_DE","CONTREDIT","OPPOSE_AXE","EXCLUT","CORRELE","DERIVE_DE",
    "SERT_A","USAGE_DE","PREREQUIS","REQUIS_PAR","PERMET","PERMIS_PAR","EMPECHE",
    "EMPECHE_PAR","A_PROPRIETE","PROPRIETE_DE","SITUE_DANS","CONTIENT_LIEU",
    "MOTIVE","MOTIVE_DE","PRESCRIT","PRESCRIT_PAR","DOMINE","SOUMIS_A",
]
ZKIND_NAMES = {1: "ABST_NEANT", 2: "ABST_COUVERTURE", 3: "ABST_TYPAGE", 4: "ABST_TEMOIN", 5: "TRACE_NON_SOUMISE"}


def print_thought(q: str, r: dict, short: bool = False):
    print("=" * 80)
    print(f"QUESTION  : {q}")
    al = r.get("auto_learned")
    if al and al.get("new_edges", 0) > 0:
        print(
            f"🔁 AUTO-APPRENTISSAGE LIVE (shard_{al['shard_id']:02d}, {al['elapsed_s']:.1f}s) : "
            f"+{al['new_edges']} aretes extraites de la Cathedrale | "
            f"{al['before_verdict']} ({al['before_conf']:.3f}) -> {al['after_verdict']} ({al['after_conf']:.3f})"
        )
        if al.get("samples"):
            print("   Nouvelles aretes : " + " | ".join(al["samples"][:4]))
    print("REPONSE DETERMINISTE (0 LLM, 0 neurone, 10 Cartouches C99) :")
    print(synth_answer(q, r))
    if short:
        return
    print("-" * 80)
    ztag = f" -> [{r['zero_kind']}] {r['zero_directive']}" if r["zero_kind"] != "NONE" else ""
    print(
        f"VERDICT   : {r['verdict']}{ztag}\n"
        f"            Noisy-OR={r['confidence']:.3f} | disjoints={r['disjoint_paths']} | cross_shard={r['cross_shard_ok']} | "
        f"saisine={r['taux_saisine']:.2f} | Intention={r['intent']} | Echelle={r['scale']} | {r['elapsed_ms']:.2f} ms"
    )
    ql = r.get("quant_law")
    if ql and ql.get("matched"):
        print(f"LOI QUANT : [{ql['law_id']}] {ql['proof']} ({ql['ceteris_paribus']})")
    print(f"GARDES    : ancres_trouvees={r['anchors_found']}/{len(r['anchors'])} | bloques_table={r['blocked_table']} | bloques_G6={r['blocked_g6']} | zeros_logges={r['zeros_logged']}")

    if r["chains"]:
        print("CHAINES ALGEBRIQUES VALIDES (ALIX_COMP[1024] != 0, maillon faible escompte) :")
        for c in r["chains"][:6]:
            cs = " [CROSS-SHARD]" if c["cross_shard"] else ""
            if c["hops"] == 1:
                print(f"  - {c['src']} --[{c['rel1']}]--> {c['dst']}  => {c['composed']} (conf={c['score']:.3f}){cs}")
            else:
                print(f"  - {c['src']} --[{c['rel1']}]--> ({c['mid']}) --[{c['rel2']}]--> {c['dst']}  => {c['composed']} (conf={c['score']:.3f}){cs}")

    if r["tensions"]:
        print("AXES / OPPOSITIONS (alix_semlex64.bin) :")
        for t in r["tensions"]:
            print(f"  ! {t['a']} <-> {t['b']}  [{t['kind']}]")

    pl = r.get("plural")
    if pl and pl.get("is_pluralist"):
        conf_lbl = "OUI (CONFLIT_DE_CADRES)" if pl["conflict_detected"] else "NON (consensus actif)"
        print(f"PLURALISME LAUDAN (Cartouche #9 | {pl['arena']}) :")
        print(f"  Conflit={conf_lbl} | sieges_actifs={pl['active_count']} | hors_verdict_visibles={pl['outside_count']}")
        for e in pl["entries"]:
            tag = "VOTE" if e["seat"] in ("SEAT_ACTIVE", "SEAT_PROBATION") else "HORS_VERDICT"
            st_lbl = "+1" if e["stance"] > 0 else ("-1" if e["stance"] < 0 else " 0")
            print(f"  * [{e['seat']:<14} | {tag:<12}] {e['frame']:<25} stance={st_lbl} conf={e['confidence']:.2f}")
        b2 = pl.get("bourdieu_2hop")
        if b2 and b2.get("hits"):
            print(f"  CHAMP BOURDIEU 2-HOP (Invariant I4 : {b2['indep_relnodes']} champs independants | Noisy-OR={b2['noisy_or']:.3f}) :")
            for h in b2["hits"][:3]:
                print(f"    -> ({h['rel']}) <-> {h['peer']} (w={h['score']:.3f})")
    elif pl and pl.get("arena") == "MONISTE" and r["verdict"] != "ABSTENTION":
        print("REGIME    : DOMAINE MONISTE (verdict unanime cross-shard, hors pluralisme de cadres)")


def print_zeros_summary():
    if not ZEROS_LOG_PATH.exists():
        return
    raw = ZEROS_LOG_PATH.read_bytes()
    n = (len(raw) - 32) // 32
    by_kind = Counter()
    typage_pairs = Counter()
    for i in range(n):
        ts, s, d, zk, st, aa, ab, sp, iid, dom, qh = struct.unpack_from("<QIIBBBBBBHQ", raw, 32 + i * 32)
        by_kind[ZKIND_NAMES.get(zk, str(zk))] += 1
        if zk == 3 and aa < 32 and ab < 32:
            typage_pairs[(ATOM_NAMES[aa], ATOM_NAMES[ab])] += 1
    print("=" * 80)
    print(f"JOURNAL DES ZEROS TYPES (`alix_zeros.bin` : {n} records x 32 octets = {len(raw)} octets)")
    print("  Histogramme :", dict(by_kind))
    if typage_pairs:
        print("  Clusters ABST_TYPAGE (candidats Porte 0b/A/B) :", dict(typage_pairs.most_common(8)))


def main():
    args = sys.argv[1:]
    short = False
    auto_learn = True
    if "--court" in args:
        short = True
        args = [a for a in args if a != "--court"]
    if "--no-learn" in args:
        auto_learn = False
        args = [a for a in args if a != "--no-learn"]

    # Repart d'un journal propre pour la démo par défaut
    if not args and ZEROS_LOG_PATH.exists():
        ZEROS_LOG_PATH.unlink()

    b = AlixCCoreBridge()
    if args:
        qs = [" ".join(args)]
    else:
        qs = [
            "Why does a green plant grow slower in the shade than in sunlight?",
            "Why does increasing temperature decrease gas pressure in a closed container?",
            "Pourquoi l'inflation réduit-elle le pouvoir d'achat des travailleurs?",
            "Comment la démocratie relie-t-elle les citoyens au pouvoir politique?",
            "How does ideology reproduce social class inequality between rich and poor in society?",
            "Should modern AI rely on Transformers or State Space Models like Mamba and Neuro-Symbolic verification?",
            "Does dark matter in LCDM or modified gravity like MOND and String Theory explain cosmic structure?",
            "Why did Zorblax-999 teleport the quantum flamingo to Mars?",
        ]
    for q in qs:
        res = b.think(q, auto_learn=auto_learn)
        print_thought(q, res, short=short)
    b.close()
    if not short:
        print_zeros_summary()


if __name__ == "__main__":
    main()
