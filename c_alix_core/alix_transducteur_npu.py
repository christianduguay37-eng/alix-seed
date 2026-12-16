#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  alix_transducteur_npu.py — V27.0 : RUNTIME NPU ALIX-TRANSDUCTEUR (QWEN2.5-3B)
================================================================================
  Charge automatiquement le modèle maison entraîné sur Colab dès qu'il est posé
  dans :
    C:\Alix\Modeles_OpenVINO\Alix-Transducteur-Qwen2.5-3B-int4-npu-ov
  Format OpenVINO NPU Intel Core Ultra 200V (INT4_SYM, ratio=1.0, group_size=128).

  En une seule passe NPU (prompt système de 25 tokens, format ChatML) :
    Phrase humaine (QC / FR / EN) -> Trame JSON `KSIL × KAIROS × ALIX-IR` v2.0
    -> Validation stricte `valider_trame_v2()`
    -> Exécution déterministe 18 domaines `executer_trame_v2()` (0 LLM).

  Tant que le modèle Colab n'est pas encore téléchargé sur le disque, bascule
  proprement (et de façon transparente) sur `alix_traducteur_npu_phi4.py`
  (`Phi-4-mini-instruct-int4-gq-ov`, déjà validé 5/5 sur NPU).
================================================================================
"""
from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from alix_trame_unifiee import (
    SYSTEM_PROMPT_TRANSDUCTEUR_V2,
    executer_trame_v2,
    valider_trame_v2,
)

QWEN_TRANSDUCTEUR_DIR = Path(r"C:\Alix\Modeles_OpenVINO\Alix-Transducteur-Qwen2.5-3B-int4-npu-ov")
CACHE_DIR = Path(r"C:\Alix\Modeles_OpenVINO\cache_ov_qwen_transducteur")

_QWEN_PIPE = None
_QWEN_DEVICE = None


def qwen_transducteur_disponible() -> bool:
    return (QWEN_TRANSDUCTEUR_DIR / "openvino_model.xml").exists() and (QWEN_TRANSDUCTEUR_DIR / "openvino_model.bin").exists()


def _get_qwen_pipeline():
    global _QWEN_PIPE, _QWEN_DEVICE
    if _QWEN_PIPE is not None:
        return _QWEN_PIPE, _QWEN_DEVICE
    import openvino_genai as ovg

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    for dev in ("NPU", "GPU", "CPU"):
        try:
            if dev == "NPU":
                pipe = ovg.LLMPipeline(
                    str(QWEN_TRANSDUCTEUR_DIR),
                    "NPU",
                    CACHE_DIR=str(CACHE_DIR),
                    MAX_PROMPT_LEN=512,
                    MIN_RESPONSE_LEN=512,
                )
            else:
                pipe = ovg.LLMPipeline(str(QWEN_TRANSDUCTEUR_DIR), dev)
            _QWEN_PIPE = pipe
            _QWEN_DEVICE = dev
            return _QWEN_PIPE, _QWEN_DEVICE
        except Exception as exc:
            print(f"  [Alix-Transducteur Qwen2.5-3B] Echec {dev} : {exc}", flush=True)
    raise RuntimeError("Impossible de charger Alix-Transducteur-Qwen2.5-3B sur NPU/GPU/CPU.")


def _extract_json(text: str) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    raw = str(text).strip()
    m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", raw, flags=re.S | re.I)
    cand = m.group(1).strip() if m else raw
    if not cand.startswith("{"):
        s, e = cand.find("{"), cand.rfind("}")
        if s != -1 and e > s:
            cand = cand[s : e + 1]
    cand = re.sub(r",\s*([}\]])", r"\1", cand)
    try:
        obj = json.loads(cand)
        return (obj, None) if isinstance(obj, dict) else (None, "JSON racine non-objet")
    except Exception as exc:
        return None, f"JSONDecodeError: {exc}"


def transduire_et_executer(problem: str, choices: Optional[List[str]] = None) -> Dict[str, Any]:
    """
    Point d'entrée unique V27.0 :
      - Si Alix-Transducteur-Qwen2.5-3B (Colab) est présent -> 1 passe NPU -> Trame V2 -> Alix 18 domaines.
      - Sinon -> repli transparent sur Phi-4-mini (NPU, 2 étages Alix-IR v1.0).
    """
    if not qwen_transducteur_disponible():
        from alix_traducteur_npu_phi4 import traduire_et_resoudre_npu
        r = traduire_et_resoudre_npu(problem, choices=choices)
        r["backend"] = "PHI4_MINI_FALLBACK (Qwen2.5-3B Colab non encore installe)"
        return r

    t0 = time.perf_counter()
    pipe, dev = _get_qwen_pipeline()
    import openvino_genai as ovg

    cfg = ovg.GenerationConfig()
    cfg.max_new_tokens = 480
    cfg.do_sample = False

    # Format ChatML exact de Qwen2.5-3B-Instruct (identique au notebook Colab!)
    prompt = (
        f"<|im_start|>system\n{SYSTEM_PROMPT_TRANSDUCTEUR_V2}<|im_end|>\n"
        f"<|im_start|>user\n{problem.strip()}<|im_end|>\n"
        f"<|im_start|>assistant\n"
    )
    tg = time.perf_counter()
    raw_out = str(pipe.generate(prompt, cfg))
    dt_gen = (time.perf_counter() - tg) * 1000.0

    trame, err = _extract_json(raw_out)
    if trame is None:
        return {
            "backend": "ALIX_TRANSDUCTEUR_QWEN25_3B_NPU",
            "device": dev,
            "translate_ms": round(dt_gen, 1),
            "total_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            "trame": None,
            "raw_out": raw_out,
            "status": "ERREUR_JSON",
            "result": None,
            "error": err,
        }

    ok_v, v_errs = valider_trame_v2(trame)
    exec_res = executer_trame_v2(trame, choices=choices) if ok_v else {"ok": False, "error": "; ".join(v_errs)}

    return {
        "backend": "ALIX_TRANSDUCTEUR_QWEN25_3B_NPU",
        "device": dev,
        "translate_ms": round(dt_gen, 1),
        "total_ms": round((time.perf_counter() - t0) * 1000.0, 1),
        "trame": trame,
        "exec": exec_res,
        "meta_kairos_ksil": exec_res.get("meta_kairos_ksil"),
        "status": "VALIDE" if exec_res.get("ok") else "ERREUR_EXECUTION_TRAME",
        "result": exec_res.get("result"),
        "proof": exec_res.get("proof", []),
    }


def banc_holdout_olympiades():
    """Teste le transducteur NPU sur les 10 cas hors-entraînement (dont les 3 Olympiades 2025)."""
    hp = Path(r"C:\Alix\Cerveau_Alix_V4\datasets_transducteur\alix_transducteur_holdout_olympiades.json")
    cases = json.loads(hp.read_text(encoding="utf-8"))
    print("=" * 84)
    print(f"BANC HOLD-OUT (10 CAS) | Qwen2.5-3B installe = {qwen_transducteur_disponible()}")
    print("=" * 84)
    for c in cases:
        r = transduire_et_executer(c["prompt"], choices=c.get("choices"))
        print(f"\n>>> [{c['id']}] Attendu={c['expected_answer']} ({c['expected_dom']})")
        print(f"    backend={r['backend']} | dev={r.get('device')} | {r.get('translate_ms')} ms | status={r['status']} | RESULT={r.get('result')!r}")
        if r.get("meta_kairos_ksil"):
            m = r["meta_kairos_ksil"]
            print(f"    KAIROS={m['registre']} {''.join(m['silhouettes'])} | KSIL={m['puce_ksil']} | OPS={m['pantheon_ops']}")
            print(f"    CART={m['cartouche_stric']}")


if __name__ == "__main__":
    print("Qwen2.5-3B Colab present :", qwen_transducteur_disponible(), "->", QWEN_TRANSDUCTEUR_DIR)
    if "--bench" in __import__("sys").argv:
        banc_holdout_olympiades()
