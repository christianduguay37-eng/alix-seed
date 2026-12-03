#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  🧭⚡ DÉDUCTEUR ASSOCIATIF & CONTRASTE GÉOMÉTRIQUE — ALIX OS (0 TOKEN GÉNÉRÉ)
================================================================================
  Applique directement l'observation de Christian Duguay :
  Une question QCM scientifique non-directe est de la **déduction associative**
  combinée au **contraste entre les 4 choix** :
    1. Kernel Alix : Lois formelles dures (conservation atomique, masse/gravité)
    2. Pilier 17 (26 118 principes SciQ + QASC 2-sauts + OpenBookQA) + Pilier 15
       Wikipédia : extrait les 3 principes scientifiques explicatifs de la question
    3. Géométrie Associative 1024D (`Qwen3-Embedding-0.6B-int8-ov` déjà sur disque,
       0 token généré) :
       - Alignement `cos(embed(Q + Principes Pilier 17), embed(Choix_i))`
       - Alignement `cos(embed(Principes Pilier 17), embed(Q + Choix_i))`
       - Détection d'Intrus / Contraste entre les 4 choix (quand 3 choix forment
         un cluster de distracteurs serré ex: wet/oil/lotion vs dry !)
    4. Fusion avec le score symbolique des 17 Piliers + gestion des négations.
  100 % hors-ligne, 0 token généré, zéro téléchargement.
================================================================================
"""

from __future__ import annotations

import math
import re
import statistics
import sys
import time
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np

THIS_DIR = Path(__file__).resolve().parent
CERVEAU_DIR = THIS_DIR.parent
for _p in (str(CERVEAU_DIR), str(THIS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from alix_os_orchestrateur_total import AlixOrchestrateurTotal0Token
from cap_raisonneur_scientifique_qcm_v2 import (
    _check_chemical_equation_balance,
    _check_mass_weight_invariant,
    tok_sci,
)


class DeducteurAssociatifContraste:
    def __init__(self, device: str = "CPU"):
        self.orch = AlixOrchestrateurTotal0Token(use_heimdall=False)
        import openvino_genai as ov_genai
        emb_dir = Path(r"C:\Alix\Modeles_OpenVINO\Heimdall\Qwen3-Embedding-0.6B-int8-ov")
        cache_dir = Path(r"C:\Alix\Modeles_OpenVINO\cache_ov")
        cache_dir.mkdir(parents=True, exist_ok=True)
        cfg = ov_genai.TextEmbeddingPipeline.Config()
        cfg.normalize = True
        cfg.pooling_type = ov_genai.TextEmbeddingPipeline.PoolingType.LAST_TOKEN
        self.embedder = ov_genai.TextEmbeddingPipeline(str(emb_dir), device, cfg, CACHE_DIR=str(cache_dir))

    def close(self):
        self.orch.close()

    def _embed(self, text: str) -> np.ndarray:
        v = np.array(self.embedder.embed_query(text[:900]), dtype=np.float32)
        n = float(np.linalg.norm(v))
        return v / n if n > 1e-9 else v

    def _embed_docs(self, texts: List[str]) -> np.ndarray:
        vecs = self.embedder.embed_documents([t[:900] for t in texts])
        arr = np.array(vecs, dtype=np.float32)
        norms = np.linalg.norm(arr, axis=1, keepdims=True)
        return np.where(norms > 1e-9, arr / norms, arr)

    def predict(self, item: Dict) -> Tuple[str, Dict]:
        q = item["question"]
        labels = item["labels"]
        texts = item["texts"]
        is_neg = bool(re.search(r"\b(not|except|least|false|incorrect)\b", q.lower()))

        # 1. Kernel Alix : lois formelles dures
        chem_flags = [_check_chemical_equation_balance(t) for t in texts]
        if any(f is True for f in chem_flags) and any(f is False for f in chem_flags):
            for lbl, flag in zip(labels, chem_flags):
                if (flag is True and not is_neg) or (flag is False and is_neg):
                    return lbl, {"mode": "formal_chem"}
        mw = _check_mass_weight_invariant(q, texts)
        if mw is not None:
            best_i = max(mw, key=lambda i: mw[i])
            return labels[best_i], {"mode": "formal_phys"}

        # 2. Extraire les principes scientifiques du Pilier 17 pour Q
        q_terms = tok_sci(q)
        p17_passages = self.orch._retrieve_pilier17_context(q_terms, limit=5)
        p17_text = " ".join(p17_passages[:3])[:550]

        # 3. Géométrie Associative 1024D (`Qwen3-Embedding-0.6B`, 0 token généré!)
        #    - v_q   : vecteur de la question seule (avec instruction retrieval)
        #    - v_p17 : vecteur des principes scientifiques Pilier 17 pertinents
        #    - v_c   : vecteurs des 4 choix
        #    - v_qc  : vecteurs des 4 hypothèses complètes (Q + choix)
        v_q = self._embed(f"Instruct: Given a science question, retrieve the scientifically correct answer.\nQuery: {q}")
        v_p17 = self._embed(f"Science principles: {p17_text}") if p17_text else v_q
        v_choices = self._embed_docs(texts)
        v_hyps = self._embed_docs([f"{q} {t}" for t in texts])

        # Alignements cosinus
        sim_q_c = v_choices @ v_q          # (4,) alignement direct Q -> choix
        sim_p17_c = v_choices @ v_p17      # (4,) alignement Principes Pilier 17 -> choix
        sim_p17_h = v_hyps @ v_p17         # (4,) alignement Principes Pilier 17 -> (Q + choix)

        # Contraste / Intrus géométrique entre les 4 choix (matrice 4x4)
        # Si 3 choix sont très proches entre eux (cluster distracteur) et 1 est isolé, son score d'isolation monte!
        sim_cc = v_choices @ v_choices.T
        n = len(texts)
        mean_sim_others = np.array([
            (float(np.sum(sim_cc[i])) - 1.0) / max(n - 1, 1) for i in range(n)
        ])
        # Contraste positif uniquement quand il y a un vrai troupeau de distracteurs (écart-type > 0.04)
        spread = float(np.std(mean_sim_others))
        outlier_bonus = -(mean_sim_others - float(np.mean(mean_sim_others))) if spread > 0.035 else np.zeros(n)

        # Fusion associative + principes Pilier 17 + contraste
        final_scores: List[Tuple[float, str]] = []
        for i, lbl in enumerate(labels):
            sc = (
                2.6 * float(sim_q_c[i])
                + 1.6 * float(sim_p17_c[i])
                + 1.4 * float(sim_p17_h[i])
                + 0.45 * float(outlier_bonus[i])
            )
            if is_neg:
                sc = -sc
            final_scores.append((sc, lbl))

        final_scores.sort(key=lambda x: x[0], reverse=True)
        return final_scores[0][1], {
            "sim_q_c": [round(float(x), 3) for x in sim_q_c],
            "sim_p17_c": [round(float(x), 3) for x in sim_p17_c],
            "outlier": [round(float(x), 3) for x in outlier_bonus],
        }


def main():
    from bench_arc_challenge_officiel import BENCH_CACHE, load_arc_rows
    ded = DeducteurAssociatifContraste(device="CPU")
    try:
        print("=" * 80)
        print("🧭⚡ DÉDUCTEUR ASSOCIATIF & CONTRASTE (17 PILIERS + QWEN3-EMB 1024D, 0 TOKEN GÉNÉRÉ)")
        print("=" * 80)
        for name, fname in (("ARC-Easy      (test)", "arc_easy_test.parquet"), ("ARC-Challenge (test)", "arc_challenge_test.parquet")):
            rows = load_arc_rows(BENCH_CACHE / fname, limit=200)
            t0 = time.perf_counter()
            ok, lats = 0, []
            for it in rows:
                ts = time.perf_counter()
                pred, _ = ded.predict(it)
                lats.append((time.perf_counter() - ts) * 1000.0)
                if pred == it["answerKey"]:
                    ok += 1
            print(f"   🌍 {name} : {ok:3d}/200 ({100*ok/200:5.1f} %) | p50={statistics.median(lats):6.1f} ms | total={time.perf_counter()-t0:5.1f} s | 0 token généré")
        print("=" * 80)
    finally:
        ded.close()


if __name__ == "__main__":
    main()
