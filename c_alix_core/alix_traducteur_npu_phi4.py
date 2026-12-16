#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
alix_traducteur_npu_phi4.py — V25.0 : TRADUCTEUR FORMEL SUR NPU INTEL LUNAR LAKE
Architecture Souveraine Christian Duguay & Alix :
  1. Phi-4-mini-instruct (INT4 OpenVINO sur NPU Intel 48 TOPS, ~2.3 Go, 2-4W)
     NE RESOUT JAMAIS ET NE CALCULE JAMAIS la reponse finale.
     Son UNIQUE role : traduire un enonce humain inedit (FR/EN) en code
     formel declaratif (equations SymPy / contraintes exactes -> variable `RESULT`).
  2. Alix Deterministe (SymPy + fractions exactes + PySAT CaDiCaL + sandbox CPU)
     EXECUTE, CALCULE et PROUVE la reponse exacte (0 hallucination de calcul).
"""
from __future__ import annotations

import fractions
import itertools
import math
import re
import time
from pathlib import Path
from typing import Any, Dict, Optional

import sympy as sp

MODEL_DIR = Path(r"C:\Alix\Modeles_OpenVINO\Phi-4-mini-instruct-int4-gq-ov")
CACHE_DIR = Path(r"C:\Alix\Modeles_OpenVINO\cache_ov")

SYSTEM_PROMPT = (
    "You are a pure mathematical and physical problem-to-Python translator. "
    "NEVER guess or hardcode numerical answers. "
    "Translate the user's word problem into a short, clean, executable Python 3 script that computes the exact answer and stores it in a variable named `RESULT`.\n"
    "Rules:\n"
    "- Output ONLY one ```python ... ``` block, with zero explanation.\n"
    "- Prefer plain Python (`range`, `sum`, `math`, `fractions.Fraction`, `itertools`) for discrete/integer/combinatorial conditions.\n"
    "- Use `sympy as sp` (`sp.symbols`, `sp.Eq`, `sp.solve`, `sp.Rational`, `sp.simplify`) for symbolic algebra, geometry, or physics equations.\n"
    "- Always assign the final exact answer to `RESULT`."
)

_PIPE = None
_DEVICE_USED = None


def get_npu_pipeline():
    global _PIPE, _DEVICE_USED
    if _PIPE is not None:
        return _PIPE, _DEVICE_USED
    if not MODEL_DIR.exists():
        raise FileNotFoundError(f"Modele NPU introuvable : {MODEL_DIR}")
    import openvino_genai as ovg

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    # Tenter NPU Intel Lunar Lake en priorite absolue!
    for dev in ("NPU", "GPU", "CPU"):
        try:
            if dev == "NPU":
                pipe = ovg.LLMPipeline(
                    str(MODEL_DIR),
                    "NPU",
                    CACHE_DIR=str(CACHE_DIR),
                    MAX_PROMPT_LEN=1024,
                    MIN_RESPONSE_LEN=512,
                )
            else:
                pipe = ovg.LLMPipeline(str(MODEL_DIR), dev)
            _PIPE = pipe
            _DEVICE_USED = dev
            return _PIPE, _DEVICE_USED
        except Exception as exc:
            print(f"  [Traducteur] Echec chargement {dev} : {exc}", flush=True)
    raise RuntimeError("Impossible de charger Phi-4-mini sur NPU/GPU/CPU.")


def _extract_python_code(text: str) -> str:
    m = re.search(r"```(?:python)?\s*(.*?)```", text, flags=re.S | re.I)
    if m:
        return m.group(1).strip()
    return text.strip()


def _safe_import(name, globals=None, locals=None, fromlist=(), level=0):
    allowed_roots = {"sympy", "math", "fractions", "itertools", "decimal", "cmath"}
    root = name.split(".")[0]
    if root not in allowed_roots:
        raise ImportError(f"Module non autorise dans le sandbox deterministe : {name}")
    return __import__(name, globals, locals, fromlist, level)


def _exec_formel_sandbox(code: str) -> Dict[str, Any]:
    """Execute le modele formel traduit dans un sandbox deterministe strict (SymPy/Math/Fractions)."""
    forbidden = ("os.", "sys.", "subprocess", "open(", "eval(", "exec(", "shutil", "pathlib", "socket", "urllib", "requests")
    for bad in forbidden:
        if bad in code:
            return {"ok": False, "error": f"Instruction interdite dans le sandbox : {bad}"}

    printed: list[str] = []
    safe_builtins = {
        "__import__": _safe_import,
        "range": range, "len": len, "sum": sum, "min": min, "max": max, "abs": abs,
        "int": int, "float": float, "str": str, "bool": bool, "list": list, "tuple": tuple,
        "set": set, "dict": dict, "enumerate": enumerate, "zip": zip, "sorted": sorted,
        "round": round, "pow": pow, "divmod": divmod, "any": any, "all": all, "map": map,
        "filter": filter, "print": lambda *a, **kw: printed.append(" ".join(str(x) for x in a)), "isinstance": isinstance,
        "ValueError": ValueError, "ZeroDivisionError": ZeroDivisionError, "Exception": Exception,
    }
    env: Dict[str, Any] = {
        "__builtins__": safe_builtins,
        "sp": sp,
        "sympy": sp,
        "math": math,
        "fractions": fractions,
        "Fraction": fractions.Fraction,
        "itertools": itertools,
        "Rational": sp.Rational,
        "symbols": sp.symbols,
        "Symbol": sp.Symbol,
        "Eq": sp.Eq,
        "solve": sp.solve,
        "simplify": sp.simplify,
        "sqrt": sp.sqrt,
        "cos": sp.cos,
        "sin": sp.sin,
        "pi": sp.pi,
    }

    t0 = time.perf_counter()
    try:
        exec(compile(code, "<alix_formel>", "exec"), env, env)
        dt = (time.perf_counter() - t0) * 1000.0
        if "RESULT" in env:
            return {"ok": True, "result": env["RESULT"], "exec_ms": round(dt, 2)}
        for cand in ("result", "answer", "ans", "res", "total", "area", "solution", "v_final"):
            if cand in env:
                return {"ok": True, "result": env[cand], "exec_ms": round(dt, 2)}
        if printed:
            return {"ok": True, "result": printed[-1], "exec_ms": round(dt, 2)}
        return {"ok": False, "error": "Variable RESULT non definie par le code traduit", "exec_ms": round(dt, 2)}
    except Exception as exc:
        dt = (time.perf_counter() - t0) * 1000.0
        return {"ok": False, "error": f"{type(exc).__name__}: {exc}", "exec_ms": round(dt, 2)}


def traduire_et_resoudre_npu(problem: str, choices: Optional[list[str]] = None, max_repairs: int = 1) -> Dict[str, Any]:
    """
    Pipeline complet :
      1. Phi-4-mini sur NPU traduit l'enonce en code formel SymPy/Python (0 calcul mental).
      2. Alix deterministe execute et prouve RESULT (avec 1 boucle CEGIS en cas d'erreur syntaxe/API Python).
    """
    t0 = time.perf_counter()
    pipe, dev = get_npu_pipeline()

    user_msg = problem.strip()
    if choices:
        user_msg += "\nChoices:\n" + "\n".join(f"({chr(65+i)}) {c}" for i, c in enumerate(choices))
        user_msg += "\nCompute the exact symbolic/numeric value with Python/SymPy, then set RESULT to both the exact value and the matching choice letter."

    import openvino_genai as ovg
    cfg = ovg.GenerationConfig()
    cfg.max_new_tokens = 480
    cfg.do_sample = False  # 100% deterministe (temperature=0)!

    prompt = f"<|system|>{SYSTEM_PROMPT}<|end|><|user|>{user_msg}<|end|><|assistant|>"
    t_gen = time.perf_counter()
    raw_out = pipe.generate(prompt, cfg)
    dt_gen = (time.perf_counter() - t_gen) * 1000.0

    code = _extract_python_code(str(raw_out))
    exec_res = _exec_formel_sandbox(code)
    repairs = 0

    while not exec_res.get("ok") and repairs < max_repairs:
        repairs += 1
        err_msg = exec_res.get("error", "Unknown error")
        repair_prompt = (
            f"<|system|>{SYSTEM_PROMPT}<|end|>"
            f"<|user|>{user_msg}\n\n"
            f"Your previous Python code failed with error: {err_msg}\n"
            f"Previous code:\n```python\n{code}\n```\n"
            f"Fix the Python/SymPy code so it runs cleanly and sets `RESULT`. Output ONLY one ```python ... ``` block.<|end|><|assistant|>"
        )
        t_r = time.perf_counter()
        raw_r = pipe.generate(repair_prompt, cfg)
        dt_gen += (time.perf_counter() - t_r) * 1000.0
        code = _extract_python_code(str(raw_r))
        exec_res = _exec_formel_sandbox(code)

    return {
        "device": dev,
        "translate_ms": round(dt_gen, 1),
        "total_ms": round((time.perf_counter() - t0) * 1000.0, 1),
        "repairs": repairs,
        "code": code,
        "exec": exec_res,
        "status": "VALIDE" if exec_res.get("ok") else "ERREUR_TRADUCTION",
        "result": exec_res.get("result"),
    }


if __name__ == "__main__":
    r = traduire_et_resoudre_npu("Find the sum of all integers x between 1 and 100 that are divisible by both 3 and 5.")
    print(f"Device={r['device']} | translate={r['translate_ms']} ms | status={r['status']} | RESULT={r['result']}")
    print("--- CODE TRADUIT ---\n" + r["code"])
