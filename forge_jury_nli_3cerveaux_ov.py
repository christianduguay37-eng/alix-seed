#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  ⚖️🔥 FORGE JURY NLI 3 CERVEAUX OPENVINO (DeBERTa + RoBERTa + BART, 0 TOKEN)
================================================================================
  Télécharge et convertit en OpenVINO IR FP16 les 2 juges complémentaires à
  `DeBERTa-v3-Large` déjà sur disque :
    - Juge 2 : `Xenova/roberta-large-mnli` (711,5 Mo FP16) -> {0: con, 1: neu, 2: ent}
    - Juge 3 : `Xenova/bart-large-mnli`    (815,9 Mo FP16) -> {0: con, 1: neu, 2: ent}
  Puis exécute un smoke test des 3 cerveaux sur GPU Intel Arc (0 token généré).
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

OV_ROOT = Path(r"C:\Alix\Modeles_OpenVINO")
CACHE_DIR = OV_ROOT / "cache_ov"

MODELS = [
    ("NLI_RoBERTa_Large", "Xenova/roberta-large-mnli", 2, 0),  # (dir, repo, ent_idx, con_idx)
    ("NLI_BART_Large", "Xenova/bart-large-mnli", 2, 0),
]


def download_file(repo: str, remote_path: str, dest: Path):
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 1_000:
        print(f"   ✅ Déjà présent : {dest.parent.name}/{dest.name} ({dest.stat().st_size / 1e6:.1f} Mo)", flush=True)
        return
    url = f"https://huggingface.co/{repo}/resolve/main/{remote_path}"
    tmp = dest.with_suffix(dest.suffix + ".tmp")
    t0 = time.perf_counter()
    req = urllib.request.Request(url, headers={"User-Agent": "Alix-NLI-Jury/1.0"})
    with urllib.request.urlopen(req, timeout=360) as resp, open(tmp, "wb") as out:
        total = 0
        while True:
            chunk = resp.read(2 * 1024 * 1024)
            if not chunk:
                break
            out.write(chunk)
            total += len(chunk)
    tmp.replace(dest)
    dt = max(time.perf_counter() - t0, 0.1)
    print(f"   ⬇️ Gravé : {dest.parent.name}/{dest.name} ({total / 1e6:.1f} Mo en {dt:.1f} s, {(total / 1e6) / dt:.1f} Mo/s)", flush=True)


def softmax(x: np.ndarray) -> np.ndarray:
    e = np.exp(x - np.max(x, axis=-1, keepdims=True))
    return e / np.sum(e, axis=-1, keepdims=True)


def main():
    t0 = time.perf_counter()
    print("=" * 86, flush=True)
    print("⚖️🔥 FORGE JURY NLI 3 CERVEAUX OPENVINO — RoBERTa-Large + BART-Large (0 TOKEN)", flush=True)
    print("=" * 86, flush=True)

    core = ov.Core()
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    core.set_property({"CACHE_DIR": str(CACHE_DIR)})
    device = "GPU" if "GPU" in core.available_devices else "CPU"

    pairs = [
        ("Photosynthesis converts solar energy into chemical energy in plants.", "Plants use sunlight to make chemical energy."),
        ("Photosynthesis converts solar energy into chemical energy in plants.", "Plants destroy sunlight to make nuclear waste."),
        ("Mass is invariant regardless of gravity, while weight depends on gravitational pull.", "An object's mass changes when taken to the Moon."),
        ("Mass is invariant regardless of gravity, while weight depends on gravitational pull.", "An object's weight decreases on the Moon while its mass stays the same."),
    ]

    for folder, repo, ent_idx, con_idx in MODELS:
        mdir = OV_ROOT / folder
        print(f"\n🔨 [{folder}] ({repo})", flush=True)
        for remote, local in (("config.json", "config.json"), ("tokenizer.json", "tokenizer.json"), ("onnx/model_fp16.onnx", "model_fp16.onnx")):
            download_file(repo, remote, mdir / local)

        ir_xml = mdir / "openvino_model.xml"
        if not ir_xml.exists():
            t_c = time.perf_counter()
            ov_model = core.read_model(str(mdir / "model_fp16.onnx"))
            ov.save_model(ov_model, str(ir_xml), compress_to_fp16=True)
            print(f"   ✅ IR OpenVINO sauvegardé en {time.perf_counter() - t_c:.1f} s", flush=True)
        else:
            print("   ✅ IR OpenVINO déjà présent", flush=True)

        # Smoke test
        cfg = json.loads((mdir / "config.json").read_text(encoding="utf-8"))
        pad_id = int(cfg.get("pad_token_id", 1))
        tok = Tokenizer.from_file(str(mdir / "tokenizer.json"))
        tok.enable_truncation(max_length=256)
        tok.enable_padding(pad_id=pad_id, pad_token="<pad>", pad_to_multiple_of=32)

        ov_model = core.read_model(str(ir_xml))
        in_names = [inp.any_name for inp in ov_model.inputs]
        t_cmp = time.perf_counter()
        compiled = core.compile_model(ov_model, device)
        print(f"   🚀 Compilé sur {device} en {time.perf_counter() - t_cmp:.1f} s | inputs={in_names}", flush=True)

        encs = tok.encode_batch(pairs)
        feed = {
            "input_ids": np.array([e.ids for e in encs], dtype=np.int64),
            "attention_mask": np.array([e.attention_mask for e in encs], dtype=np.int64),
        }
        if "token_type_ids" in in_names:
            feed["token_type_ids"] = np.array([e.type_ids for e in encs], dtype=np.int64)

        t_inf = time.perf_counter()
        logits = np.array(next(iter(compiled(feed).values())), dtype=np.float32)
        probs = softmax(logits)
        print(f"   ⚡ Inférence 4 paires ({device}) : {(time.perf_counter()-t_inf)*1000:.1f} ms | 0 token :", flush=True)
        for (_, h), pr in zip(pairs, probs):
            nc = float(pr[ent_idx] - pr[con_idx])
            print(f"      P(Ent)={pr[ent_idx]:.3f} P(Con)={pr[con_idx]:.3f} | Non-Contraste={nc:+.3f} | {h[:60]}", flush=True)

    print("\n" + "=" * 86, flush=True)
    print(f"✅ JURY NLI 3 CERVEAUX OPÉRATIONNEL en {time.perf_counter() - t0:.1f} s", flush=True)
    print("=" * 86, flush=True)


if __name__ == "__main__":
    main()
