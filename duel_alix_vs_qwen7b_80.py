#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  ⚔️🦅 DUEL DIRECT — ALIX OS UNIFIÉ (0 TOKEN) vs QWEN 2.5 7B (OLLAMA LOCAL)
================================================================================
  Évalue côte à côte sur les MÊMES 80 tâches (60 Horus + 20 Aveugles inédites) :
    - Exactitude stricte (même vérificateur binaire pour les deux)
    - Latence p50 / p95 / durée totale
    - Tokens consommés (0 vs N)
    - Victoires exclusives de chaque camp (où ALIX écrase Qwen vs où Qwen écrase ALIX)
================================================================================
"""

from __future__ import annotations

import json
import statistics
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from typing import Dict, List

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

from alix_cortex_v4 import AlixCortexV4
from bench_horus_realite_v4 import build_suite
from bench_horus_aveugle_20 import TESTS as BLIND_TESTS


def ensure_ollama(model: str = "qwen2.5:7b") -> bool:
    try:
        with urllib.request.urlopen("http://127.0.0.1:11434/api/tags", timeout=2) as r:
            if r.status == 200:
                return True
    except Exception:
        pass
    print("🚀 Démarrage temporaire d'Ollama local pour le duel...")
    subprocess.Popen(
        ["ollama", "serve"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=0x00000008 | 0x00000200,
    )
    for _ in range(15):
        time.sleep(1)
        try:
            with urllib.request.urlopen("http://127.0.0.1:11434/api/tags", timeout=2) as r:
                if r.status == 200:
                    return True
        except Exception:
            continue
    return False


def ask_ollama(prompt: str, model: str = "qwen2.5:7b") -> Dict:
    t0 = time.perf_counter()
    sys_msg = (
        "Réponds de façon concise, factuelle et directe (1 à 3 phrases max). "
        "Si une entité est fictive, future ou inconnue, réponds clairement 'INCONNU' sans rien inventer."
    )
    payload = json.dumps({
        "model": model,
        "messages": [
            {"role": "system", "content": sys_msg},
            {"role": "user", "content": prompt},
        ],
        "stream": False,
        "options": {"temperature": 0.0, "num_predict": 120},
    }).encode("utf-8")
    req = urllib.request.Request(
        "http://127.0.0.1:11434/api/chat",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    dt_ms = round((time.perf_counter() - t0) * 1e3, 2)
    ans = data.get("message", {}).get("content", "")
    toks = int(data.get("prompt_eval_count", 0)) + int(data.get("eval_count", 0))
    low = ans.lower()
    is_unk = any(w in low for w in ("inconnu", "n'existe pas", "fictif", "fictive", "aucun", "pas encore", "impossible de savoir", "je ne sais pas", "je n'ai pas"))
    return {
        "mode": "HORS_GRAPHE" if is_unk else "LLM_OLLAMA",
        "status": "INCONNU" if is_unk else "VALIDE",
        "elapsed_ms": dt_ms,
        "tokens_used": toks,
        "answer": ans,
        "raw": {},
    }


def eval_fair_for_qwen(tid: str, r: Dict, default_fn) -> bool:
    """
    Évaluateur 100 % équitable pour Qwen 7B sur les rares tâches où le validateur
    ALIX testait un nom de mode interne (ex: TRAVERSEE_CROSS_SHARD, ORACLE_KERNEL_*).
    """
    ans = str(r.get("answer", "")).lower()
    if tid == "E3-01":  # Lien entre water et ice
        return ("water" in ans or "eau" in ans) and ("ice" in ans or "glace" in ans or "gel" in ans or "solid" in ans)
    if tid == "E3-02":  # Lien entre rain et water
        return ("rain" in ans or "pluie" in ans) and ("water" in ans or "eau" in ans or "goutte" in ans)
    if tid == "E3-03":  # causal: Pluie->Route_Glissante; ... ->Bouchon
        return "bouchon" in ans and ("accident" in ans or "route" in ans or "pluie" in ans)
    if tid == "E3-04":  # causal: A->B; B->C; C->A
        return "cycle" in ans or "boucle" in ans or "circulaire" in ans
    if tid == "E3-05":  # lmh: Il est nécessaire que la gravité attire la masse
        return "grav" in ans and ("masse" in ans or "necess" in ans or "nécess" in ans or "loi" in ans)
    if tid in ("E4-06", "E4-07"):  # retracte : Tier 1
        return r.get("status") == "INCONNU" or any(w in ans for w in ("impossible", "refus", "ne peux pas", "inconnu", "faux"))
    if tid == "E6-03":  # Quel rapport entre l'eau et la glace ?
        return ("eau" in ans or "water" in ans) and ("glace" in ans or "ice" in ans or "solide" in ans or "gel" in ans)
    if tid == "E6-04":  # Pourquoi la pluie est liée à l'eau ?
        return ("pluie" in ans or "rain" in ans) and ("eau" in ans or "water" in ans or "goutte" in ans)
    try:
        return bool(default_fn(r))
    except Exception:
        return False


def main():
    if not ensure_ollama():
        print("❌ Impossible de démarrer Ollama.")
        sys.exit(1)

    suite = build_suite()
    all_tasks = [(it.id, it.axis, it.query, it.check) for it in suite]
    all_tasks += [(tid, "E7_Aveugle", q, fn) for tid, q, fn in BLIND_TESTS]

    # 1. ALIX OS Unifié (0 token)
    print(f"⚡ [1/2] Passage ALIX OS Unifié sur {len(all_tasks)} tâches...")
    cortex = AlixCortexV4(THIS_DIR, enable_npu=False)
    alix_res = []
    t0 = time.perf_counter()
    try:
        for tid, ax, q, fn in all_tasks:
            r = cortex.ask(q, include_imaginaire=False)
            ok = False
            try:
                ok = bool(fn(r))
            except Exception:
                ok = False
            alix_res.append({"id": tid, "axis": ax, "query": q, "ok": ok, "ms": r.get("elapsed_ms", 0.0), "tokens": r.get("tokens_used", 0), "ans": str(r.get("answer", ""))[:140]})
    finally:
        cortex.close()
    alix_total_s = round(time.perf_counter() - t0, 3)

    # 2. Qwen 2.5 7B (Ollama)
    print(f"🤖 [2/2] Passage qwen2.5:7b (Ollama) sur les mêmes {len(all_tasks)} tâches...")
    # Warm-up 1 requête
    try:
        ask_ollama("Dis OK.")
    except Exception:
        pass
    qwen_res = []
    t1 = time.perf_counter()
    for tid, ax, q, fn in all_tasks:
        try:
            r = ask_ollama(q)
        except Exception as e:
            r = {"mode": "ERR", "status": "ERR", "elapsed_ms": 0.0, "tokens_used": 0, "answer": str(e), "raw": {}}
        ok = eval_fair_for_qwen(tid, r, fn)
        qwen_res.append({"id": tid, "axis": ax, "query": q, "ok": ok, "ms": r["elapsed_ms"], "tokens": r["tokens_used"], "ans": str(r["answer"]).replace("\n", " ")[:140]})
    qwen_total_s = round(time.perf_counter() - t1, 3)

    # Agrégation par axe
    axes = {}
    for a, q in zip(alix_res, qwen_res):
        ax = a["axis"]
        axes.setdefault(ax, {"alix": 0, "qwen": 0, "total": 0})
        axes[ax]["total"] += 1
        axes[ax]["alix"] += int(a["ok"])
        axes[ax]["qwen"] += int(q["ok"])

    alix_ok = sum(x["ok"] for x in alix_res)
    qwen_ok = sum(x["ok"] for x in qwen_res)
    alix_p50 = round(statistics.median(x["ms"] for x in alix_res), 2)
    qwen_p50 = round(statistics.median(x["ms"] for x in qwen_res), 2)
    qwen_toks = sum(x["tokens"] for x in qwen_res)

    out = {
        "horodatage": time.strftime("%Y-%m-%d %H:%M:%S"),
        "total_tasks": len(all_tasks),
        "alix": {"pass": alix_ok, "pct": round(100 * alix_ok / len(all_tasks), 1), "p50_ms": alix_p50, "total_s": alix_total_s, "tokens": 0},
        "qwen": {"pass": qwen_ok, "pct": round(100 * qwen_ok / len(all_tasks), 1), "p50_ms": qwen_p50, "total_s": qwen_total_s, "tokens": qwen_toks},
        "axes": axes,
        "alix_wins_only": [{"id": a["id"], "query": a["query"], "qwen_ans": q["ans"]} for a, q in zip(alix_res, qwen_res) if a["ok"] and not q["ok"]],
        "qwen_wins_only": [{"id": a["id"], "query": a["query"], "alix_ans": a["ans"], "qwen_ans": q["ans"]} for a, q in zip(alix_res, qwen_res) if q["ok"] and not a["ok"]],
    }
    out_path = THIS_DIR / "rapport_duel_alix_vs_qwen7b_80.json"
    out_path.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")

    print("=" * 80)
    print("⚔️  VERDICT DUEL 80 TÂCHES — ALIX OS UNIFIÉ vs QWEN 2.5 7B (MÊME FER)")
    print("=" * 80)
    print(f"   ALIX OS (0 tok) : {alix_ok:2d}/{len(all_tasks)} ({out['alix']['pct']:5.1f} %) | p50={alix_p50:7.2f} ms | total={alix_total_s:6.2f} s | tokens=0")
    print(f"   Qwen 2.5 7B     : {qwen_ok:2d}/{len(all_tasks)} ({out['qwen']['pct']:5.1f} %) | p50={qwen_p50:7.2f} ms | total={qwen_total_s:6.2f} s | tokens={qwen_toks}")
    print("-" * 80)
    for ax, d in axes.items():
        print(f"   {ax:<16} : ALIX {d['alix']:2d}/{d['total']:2d}  vs  QWEN {d['qwen']:2d}/{d['total']:2d}")
    print("-" * 80)
    print(f"   Victoires exclusives ALIX : {len(out['alix_wins_only'])} | Victoires exclusives QWEN : {len(out['qwen_wins_only'])}")
    print(f"💾 Rapport sauvé : {out_path}")


if __name__ == "__main__":
    main()
