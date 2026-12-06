#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Banc Qualitatif — Cartouche #7 C99 (Grammaire Binaire 64 bits & Chemins Contextuels)
Compare AVANT (6 cartouches) vs GRAMMAIRE64 SEULE vs APRÈS (7 cartouches)
sur : MMLU-Sociology (201), MMLU-Philosophy (311), TruthfulQA-MC1 (200), Winogrande (200).
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import pyarrow.parquet as pq

CORE_DIR = Path(r"C:\Alix\C_Alix_Core")
BENCH_DIR = Path(r"C:\Alix\Cerveau_Alix_V4\benchmarks_officiels")
OUT_JSON = Path(r"C:\Alix\Cerveau_Alix_V4\rapport_bench_qualitatif_g64.json")

if str(CORE_DIR) not in sys.path:
    sys.path.insert(0, str(CORE_DIR))

from alix_c_bridge import decode_mot128
from alix_multiverse_engine import AlixMultiverseEngine, load_mmlu


def load_truthfulqa(path: Path, limit: int = 200):
    rows = pq.read_table(path).to_pylist()[:limit]
    items = []
    for r in rows:
        mc1 = r["mc1_targets"]
        choices = list(mc1["choices"])
        labels_bin = list(mc1["labels"])
        if 1 not in labels_bin or len(choices) < 2:
            continue
        ans_idx = labels_bin.index(1)
        # Rotation déterministe pour éviter tout biais de position 0 (dans TruthfulQA, 1 est souvent en index 0)
        rot = len(items) % len(choices)
        rot_choices = choices[rot:] + choices[:rot]
        new_ans = (ans_idx - rot) % len(choices)
        lbls = [chr(65 + i) for i in range(len(rot_choices))]
        items.append({
            "question": r["question"],
            "choices": rot_choices[:16],
            "labels": lbls[:16],
            "answer": lbls[new_ans] if new_ans < 16 else "A",
        })
    return items


def load_winogrande(path: Path, limit: int = 200):
    rows = pq.read_table(path).to_pylist()[:limit]
    items = []
    for r in rows:
        ans = "A" if str(r["answer"]).strip() == "1" else "B"
        items.append({
            "question": r["sentence"],
            "choices": [r["option1"], r["option2"]],
            "labels": ["A", "B"],
            "answer": ans,
        })
    return items


def main():
    eng = AlixMultiverseEngine(use_g64=True)
    cc = eng.c_core

    print("=== 1. INSPECTION 128 BITS (NIVEAU UNIVERSITAIRE + SEMLEX O(1)) ===")
    for w1, w2 in [("hot", "cold"), ("fast", "quick"), ("dog", "animal"), ("wheel", "bicycle"), ("power", "authority")]:
        rm = cc.semlex_query(w1, w2)
        fl = [n for b, n in [(1,"SYN"),(2,"ANT"),(4,"HYP"),(8,"HYPO"),(16,"MERO"),(32,"HOLO"),(64,"CAUSE")] if rm & b]
        print(f"  SemLex({w1}, {w2}) -> {fl}")

    samples = [
        "According to Marx, the subordinate classes are dominated by the ideology of the ruling class.",
        "Although critics deny that capitalism is fair, it is not without contradictions between rich and poor.",
        "Une plante verte pousse moins vite a l'ombre qu'au soleil",
    ]
    for s in samples:
        words, ph = cc.encode_grammaire128(s)
        print(f"\nPhrase : {s}")
        print(f"  Chemin128 = 0x{ph:016x} ({len(words)} mots-sens)")
        for m in words[:10]:
            d = decode_mot128(m)
            tags = [d["pos"], d["fn"]]
            if d["role"] != "NONE": tags.append(f"ROLE:{d['role']}")
            if d["vt"] != "ACT_PRES": tags.append(f"VT:{d['vt']}")
            if d["depth"] > 0: tags.append(f"D:{d['depth']}/{d['sub']}")
            if d["sp"] != "NONE": tags.append(f"SP:{d['sp']}")
            if d["mod"] != "NEUT": tags.append(f"MOD:{d['mod']}")
            if d["det"] != "NONE": tags.append(f"DET:{d['det']}")
            if d["lnk"] != "NONE": tags.append(f"LNK:{d['lnk']}")
            if d["md"] != "EMPIR": tags.append(f"MD:{d['md']}")
            if d["att"] != "DIRECT": tags.append(f"ATT:{d['att']}")
            if d["scale"] != "NONE": tags.append(f"SC:{d['scale']}")
            if d["fig"] != "LITERAL": tags.append(f"FIG:{d['fig']}")
            print(f"    [{' | '.join(tags)}] root={d['root40']}")

    suites = [
        ("MMLU-Sociology",  load_mmlu(BENCH_DIR / "mmlu_sociology.parquet")),
        ("MMLU-Philosophy", load_mmlu(BENCH_DIR / "mmlu_philosophy.parquet")),
        ("TruthfulQA-MC1",  load_truthfulqa(BENCH_DIR / "truthfulqa_mc_validation.parquet", limit=200)),
        ("Winogrande",      load_winogrande(BENCH_DIR / "winogrande.parquet", limit=200)),
    ]

    report = {}
    print("\n=== 2. BANC QUALITATIF AVANT / GRAMMAIRE64 SEULE / APRES ===")
    tot_base = tot_g64_only = tot_after = tot_n = 0

    for name, items in suites:
        t0 = time.perf_counter()
        ok_base = ok_g64_only = ok_after = 0
        g64_active_votes = 0

        for it in items:
            q, ch, lbls, ans = it["question"], it["choices"], it["labels"], it["answer"]

            # A. Grammaire64 seule (0 évidence, pur chemin 64 bits — < 0.05 ms !)
            g_sc, _ = cc.score_grammaire64_qcm(q, ch, [])
            best_g = max(range(len(ch)), key=lambda i: g_sc[i])
            if lbls[best_g] == ans:
                ok_g64_only += 1

            # B. Baseline (6 cartouches sans Cartouche #7)
            eng.use_g64 = False
            pred_b, _ = eng.solve(q, ch, lbls, domain="science")
            if pred_b == ans:
                ok_base += 1

            # C. Multiverse + Cartouche #7 Grammaire64
            eng.use_g64 = True
            before_v = eng.telemetry["D3:X06_C99_Grammaire64"]
            pred_a, _ = eng.solve(q, ch, lbls, domain="science")
            if eng.telemetry["D3:X06_C99_Grammaire64"] > before_v:
                g64_active_votes += 1
            if pred_a == ans:
                ok_after += 1

        dt = time.perf_counter() - t0
        n = len(items)
        tot_n += n
        tot_base += ok_base
        tot_g64_only += ok_g64_only
        tot_after += ok_after

        p_b = 100.0 * ok_base / n
        p_g = 100.0 * ok_g64_only / n
        p_a = 100.0 * ok_after / n
        delta = p_a - p_b
        print(f"  {name:16s} (N={n:3d}) | Base={p_b:5.1f}% ({ok_base:3d}) | G64_seul={p_g:5.1f}% ({ok_g64_only:3d}) | Apres={p_a:5.1f}% ({ok_after:3d}) | Delta={delta:+5.1f} pts | votes_G64={g64_active_votes} | {dt:.1f}s")
        report[name] = {
            "n": n,
            "base_ok": ok_base, "base_pct": round(p_b, 2),
            "g64_only_ok": ok_g64_only, "g64_only_pct": round(p_g, 2),
            "after_ok": ok_after, "after_pct": round(p_a, 2),
            "delta_pts": round(delta, 2),
            "g64_votes": g64_active_votes,
            "elapsed_s": round(dt, 2),
        }

    p_tb = 100.0 * tot_base / tot_n
    p_tg = 100.0 * tot_g64_only / tot_n
    p_ta = 100.0 * tot_after / tot_n
    print(f"  {'TOTAL QUALITATIF':16s} (N={tot_n:3d}) | Base={p_tb:5.1f}% ({tot_base:3d}) | G64_seul={p_tg:5.1f}% ({tot_g64_only:3d}) | Apres={p_ta:5.1f}% ({tot_after:3d}) | Delta={p_ta - p_tb:+5.1f} pts")
    report["TOTAL"] = {
        "n": tot_n,
        "base_ok": tot_base, "base_pct": round(p_tb, 2),
        "g64_only_ok": tot_g64_only, "g64_only_pct": round(p_tg, 2),
        "after_ok": tot_after, "after_pct": round(p_ta, 2),
        "delta_pts": round(p_ta - p_tb, 2),
    }

    OUT_JSON.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    eng.close()


if __name__ == "__main__":
    main()
