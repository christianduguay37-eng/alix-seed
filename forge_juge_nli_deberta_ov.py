#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  ⚖️🔥 FORGE JUGE NLI SOUVERAIN — DeBERTa-v3-Large (MNLI+FEVER+ANLI+WANLI, 0 TOKEN)
================================================================================
  Incarne exactement la règle Non-Contraste de Christian Duguay :
    Score(P, H) = P(Entailment | P, H) - P(Contradiction | P, H)
  100 % hors-ligne, 0 token généré (classifieur pur à 3 logits), compilé OpenVINO
  dans `C:\Alix\Modeles_OpenVINO\NLI_DeBERTa_v3_Large\`.
================================================================================
"""

from __future__ import annotations

import json
import time
import urllib.request
from pathlib import Path

import numpy as np
import openvino as ov
from tokenizers import Tokenizer

MODEL_DIR = Path(r"C:\Alix\Modeles_OpenVINO\NLI_DeBERTa_v3_Large")
CACHE_DIR = Path(r"C:\Alix\Modeles_OpenVINO\cache_ov")
REPO = "Xenova/deberta-v3-large-mnli-fever-anli-ling-wanli"
BASE_URL = f"https://huggingface.co/{REPO}/resolve/main"

FILES = [
    ("config.json", "config.json"),
    ("tokenizer.json", "tokenizer.json"),
    ("onnx/model_fp16.onnx", "model_fp16.onnx"),
]


def download_file(remote_path: str, dest: Path):
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 1_000:
        print(f"   ✅ Déjà présent : {dest.name} ({dest.stat().st_size / 1e6:.1f} Mo)", flush=True)
        return
    url = f"{BASE_URL}/{remote_path}"
    tmp = dest.with_suffix(dest.suffix + ".tmp")
    t0 = time.perf_counter()
    req = urllib.request.Request(url, headers={"User-Agent": "Alix-NLI/1.0"})
    with urllib.request.urlopen(req, timeout=300) as resp, open(tmp, "wb") as out:
        total = 0
        while True:
            chunk = resp.read(2 * 1024 * 1024)
            if not chunk:
                break
            out.write(chunk)
            total += len(chunk)
    tmp.replace(dest)
    dt = max(time.perf_counter() - t0, 0.1)
    print(f"   ⬇️ Gravé : {dest.name} ({total / 1e6:.1f} Mo en {dt:.1f} s, {(total / 1e6) / dt:.1f} Mo/s)", flush=True)


def softmax(x: np.ndarray) -> np.ndarray:
    e = np.exp(x - np.max(x, axis=-1, keepdims=True))
    return e / np.sum(e, axis=-1, keepdims=True)


def main():
    t0 = time.perf_counter()
    print("=" * 82, flush=True)
    print("⚖️🔥 FORGE JUGE NLI SOUVERAIN — DeBERTa-v3-Large OpenVINO (0 TOKEN)", flush=True)
    print("=" * 82, flush=True)

    for remote, local in FILES:
        download_file(remote, MODEL_DIR / local)

    ir_xml = MODEL_DIR / "openvino_model.xml"
    core = ov.Core()
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    core.set_property({"CACHE_DIR": str(CACHE_DIR)})

    if not ir_xml.exists():
        print("   🔧 Conversion ONNX -> OpenVINO IR (.xml/.bin)...", flush=True)
        t_c = time.perf_counter()
        ov_model = core.read_model(str(MODEL_DIR / "model_fp16.onnx"))
        ov.save_model(ov_model, str(ir_xml), compress_to_fp16=True)
        print(f"   ✅ IR OpenVINO sauvegardé en {time.perf_counter() - t_c:.1f} s", flush=True)
    else:
        print("   ✅ IR OpenVINO déjà présent", flush=True)

    # Smoke test sur GPU (fallback CPU si besoin)
    tok = Tokenizer.from_file(str(MODEL_DIR / "tokenizer.json"))
    tok.enable_truncation(max_length=256)
    tok.enable_padding(pad_id=0, pad_token="[PAD]")

    ov_model = core.read_model(str(ir_xml))
    input_names = [inp.any_name for inp in ov_model.inputs]
    print(f"   📌 Entrées du graphe NLI : {input_names}", flush=True)

    device = "GPU" if "GPU" in core.available_devices else "CPU"
    t_cmp = time.perf_counter()
    compiled = core.compile_model(ov_model, device)
    print(f"   🚀 Compilé sur {device} en {time.perf_counter() - t_cmp:.1f} s", flush=True)

    # Test de vérité physique & logique (0 token généré)
    pairs = [
        ("Photosynthesis converts solar energy into chemical energy in plants.", "Plants use sunlight to make chemical energy."),
        ("Photosynthesis converts solar energy into chemical energy in plants.", "Plants destroy sunlight to make nuclear waste."),
        ("Mass is invariant regardless of gravity, while weight depends on gravitational pull.", "An object's mass changes when taken to the Moon."),
        ("Mass is invariant regardless of gravity, while weight depends on gravitational pull.", "An object's weight decreases on the Moon while its mass stays the same."),
    ]
    encs = tok.encode_batch(pairs)
    ids = np.array([e.ids for e in encs], dtype=np.int64)
    mask = np.array([e.attention_mask for e in encs], dtype=np.int64)
    feed = {"input_ids": ids, "attention_mask": mask}
    if "token_type_ids" in input_names:
        feed["token_type_ids"] = np.array([e.type_ids for e in encs], dtype=np.int64)

    t_inf = time.perf_counter()
    res = compiled(feed)
    logits = next(iter(res.values()))
    probs = softmax(logits)
    dt_ms = (time.perf_counter() - t_inf) * 1000.0
    print(f"   ⚡ Inférence batch 4 paires ({device}) : {dt_ms:.1f} ms | 0 token généré :", flush=True)
    for (p, h), pr in zip(pairs, probs):
        nc = float(pr[0] - pr[2])
        print(f"      P(Ent)={pr[0]:.3f} P(Neu)={pr[1]:.3f} P(Con)={pr[2]:.3f} | Non-Contraste={nc:+.3f} | H: {h[:68]}", flush=True)

    print("=" * 82, flush=True)
    print(f"✅ JUGE NLI DeBERTa-v3-Large OPÉRATIONNEL en {time.perf_counter() - t0:.1f} s", flush=True)
    print("=" * 82, flush=True)


if __name__ == "__main__":
    main()
