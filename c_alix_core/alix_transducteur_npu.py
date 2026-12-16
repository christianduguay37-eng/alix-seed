#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  alix_transducteur_npu.py — V27.1 : RUNTIME ALIX-TRANSDUCTEUR (QWEN2.5-3B INT8 + LORA)
================================================================================
  Charge nativement la base OpenVINO INT8 (`Qwen2.5-3B-Instruct-int8-ov-base`, 3.15 Go)
  et y greffe en mémoire l'adaptateur LoRA maison entraîné sur Colab
  (`Alix-Transducteur-Qwen2.5-3B-LoRA/adapter_model.safetensors`, 240 Mo, r=32, lora_alpha=64)
  via `openvino_genai.Adapter` (alpha calibré = 2.5 sur INT8).

  Pourquoi INT8 + LoRA sur GPU Intel Arc 140V (priorité GPU -> CPU -> NPU) :
    - Mesuré en direct sur Lunar Lake 258V : l'INT4_SYM naïf (RTN) écrasait le
      delta LoRA (`std ≈ 0.00011`), alors que INT8 + LoRA (alpha=2.5) restitue
      la trame `KSIL × KAIROS × ALIX-IR` v2.0 au caractère près.
    - Latence mesurée sur Intel Arc 140V Xe2 : ~12-13 s (vs ~20 s CPU et ~138 s NPU
      en LoRA dynamique INT8).

  En une seule passe (prompt système de 25 tokens, format ChatML) :
    Phrase humaine (QC / FR / EN) -> Trame JSON `KSIL × KAIROS × ALIX-IR` v2.0
    -> Validation stricte `valider_trame_v2()`
    -> Exécution déterministe 18 domaines `executer_trame_v2()` (0 LLM).

  Retourne une erreur propre `MODELE_ABSENT` si les fichiers INT8 ou LoRA manquent.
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
    normaliser_trame_v2_runtime,
    valider_trame_v2,
)

QWEN_INT8_BASE_DIR = Path(r"C:\Alix\Modeles_OpenVINO\Qwen2.5-3B-Instruct-int8-ov-base")
QWEN_LORA_SAFETENSORS = Path(r"C:\Alix\Modeles_OpenVINO\Alix-Transducteur-Qwen2.5-3B-LoRA\adapter_model.safetensors")
CACHE_DIR_GPU = Path(r"C:\Alix\Modeles_OpenVINO\cache_ov_qwen_int8_gpu")
LORA_ALPHA_INT8 = 2.5

_QWEN_PIPE = None
_QWEN_ADAPTER = None
_QWEN_DEVICE = None


def qwen_transducteur_disponible() -> bool:
    return (
        (QWEN_INT8_BASE_DIR / "openvino_model.xml").exists()
        and (QWEN_INT8_BASE_DIR / "openvino_model.bin").exists()
        and QWEN_LORA_SAFETENSORS.exists()
    )


def _get_qwen_pipeline():
    global _QWEN_PIPE, _QWEN_ADAPTER, _QWEN_DEVICE
    if _QWEN_PIPE is not None:
        return _QWEN_PIPE, _QWEN_ADAPTER, _QWEN_DEVICE
    import openvino_genai as ovg

    CACHE_DIR_GPU.mkdir(parents=True, exist_ok=True)
    ad = ovg.Adapter(str(QWEN_LORA_SAFETENSORS))

    # Priorité : GPU Intel Arc 140V (~12 s) -> CPU (~20 s) -> NPU (MODE_DYNAMIC préserve exactement alpha=2.5!)
    for dev in ("GPU", "CPU", "NPU"):
        for mode in (ovg.AdapterConfig.Mode.MODE_DYNAMIC, ovg.AdapterConfig.Mode.MODE_AUTO):
            try:
                acfg = ovg.AdapterConfig(ad, LORA_ALPHA_INT8, mode)
                if dev == "NPU":
                    pipe = ovg.LLMPipeline(
                        str(QWEN_INT8_BASE_DIR),
                        "NPU",
                        adapters=acfg,
                        CACHE_DIR=str(CACHE_DIR_GPU.with_name("cache_ov_qwen_int8_npu")),
                        MAX_PROMPT_LEN=512,
                        MIN_RESPONSE_LEN=512,
                    )
                else:
                    pipe = ovg.LLMPipeline(
                        str(QWEN_INT8_BASE_DIR),
                        dev,
                        adapters=acfg,
                        CACHE_DIR=str(CACHE_DIR_GPU),
                    )
                _QWEN_PIPE = pipe
                _QWEN_ADAPTER = ad
                _QWEN_DEVICE = f"{dev} ({mode.name})"
                return _QWEN_PIPE, _QWEN_ADAPTER, _QWEN_DEVICE
            except Exception:
                continue
    raise RuntimeError("Impossible de charger Qwen2.5-3B INT8 + LoRA sur GPU/CPU/NPU.")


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
    Point d'entrée unique V27.2 :
      Qwen2.5-3B INT8 + LoRA maison -> 1 passe GPU/CPU/NPU -> Trame V2 -> Alix 18 domaines.
    """
    if not qwen_transducteur_disponible():
        return {
            "backend": "ALIX_TRANSDUCTEUR_QWEN25_3B_INT8_LORA",
            "device": None,
            "translate_ms": 0.0,
            "total_ms": 0.0,
            "trame": None,
            "status": "MODELE_ABSENT",
            "result": None,
            "error": f"Base INT8 ou LoRA introuvable ({QWEN_INT8_BASE_DIR} / {QWEN_LORA_SAFETENSORS})",
        }

    t0 = time.perf_counter()
    pipe, ad, dev = _get_qwen_pipeline()
    import openvino_genai as ovg

    cfg = ovg.GenerationConfig()
    cfg.max_new_tokens = 480
    cfg.do_sample = False
    cfg.repetition_penalty = 1.0
    cfg.adapters = ovg.AdapterConfig(ad, LORA_ALPHA_INT8)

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
            "backend": "ALIX_TRANSDUCTEUR_QWEN25_3B_INT8_LORA",
            "device": dev,
            "translate_ms": round(dt_gen, 1),
            "total_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            "trame": None,
            "raw_out": raw_out,
            "status": "ERREUR_JSON",
            "result": None,
            "error": err,
        }

    trame, meta_warns = normaliser_trame_v2_runtime(trame)
    ok_v, v_errs = valider_trame_v2(trame)
    exec_res = executer_trame_v2(trame, choices=choices) if ok_v else {"ok": False, "error": "; ".join(v_errs)}

    return {
        "backend": "ALIX_TRANSDUCTEUR_QWEN25_3B_INT8_LORA",
        "device": dev,
        "translate_ms": round(dt_gen, 1),
        "total_ms": round((time.perf_counter() - t0) * 1000.0, 1),
        "trame": trame,
        "meta_warnings": meta_warns,
        "exec": exec_res,
        "meta_kairos_ksil": exec_res.get("meta_kairos_ksil"),
        "status": "VALIDE" if exec_res.get("ok") else "ERREUR_EXECUTION_TRAME",
        "result": exec_res.get("result"),
        "proof": exec_res.get("proof", []),
    }


def banc_holdout_olympiades():
    """Teste le transducteur sur les 10 cas hors-entraînement (dont les 3 Olympiades 2025)."""
    hp = Path(r"C:\Alix\Cerveau_Alix_V4\datasets_transducteur\alix_transducteur_holdout_olympiades.json")
    cases = json.loads(hp.read_text(encoding="utf-8"))
    print("=" * 84, flush=True)
    print(f"BANC HOLD-OUT (10 CAS) | Qwen2.5-3B INT8+LoRA installe = {qwen_transducteur_disponible()}", flush=True)
    print("=" * 84, flush=True)
    t_all = time.perf_counter()
    for c in cases:
        r = transduire_et_executer(c["prompt"], choices=c.get("choices"))
        print(f"\n>>> [{c['id']}] Attendu={c['expected_answer']} ({c['expected_dom']})", flush=True)
        print(f"    backend={r['backend']} | dev={r.get('device')} | {r.get('translate_ms')} ms | status={r['status']} | RESULT={r.get('result')!r}", flush=True)
        if r["status"] != "VALIDE":
            print(f"    ERR={r.get('error') or (r.get('exec') or {}).get('error')} | RAW={str(r.get('raw_out') or r.get('trame'))[:260]}", flush=True)
        if r.get("meta_warnings"):
            print(f"    SAN_META={r['meta_warnings']}", flush=True)
        if r.get("meta_kairos_ksil"):
            m = r["meta_kairos_ksil"]
            print(f"    KAIROS={m['registre']} {''.join(m['silhouettes'])} | KSIL={m['puce_ksil']} | OPS={m['pantheon_ops']}", flush=True)
            print(f"    CART={m['cartouche_stric']}", flush=True)
    print(f"\nTemps total des 10 cas : {time.perf_counter() - t_all:.1f} s", flush=True)


if __name__ == "__main__":
    print("Qwen2.5-3B INT8+LoRA present :", qwen_transducteur_disponible(), "->", QWEN_INT8_BASE_DIR, flush=True)
    if "--bench" in __import__("sys").argv:
        banc_holdout_olympiades()
