#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  ⚖️⚡ TEST DIRECT DE L'IDÉE DE CHRISTIAN : « PRENDRE CE QUI N'EST PAS UN CONTRASTE »
================================================================================
  Formule différentielle pure (0 token généré, Qwen3-Embedding-0.6B déjà sur disque) :
    - v_coher = embed("Scientifically true and consistent answer for: " + Q + P17)
    - v_contr = embed("Scientifically false, contradictory, or opposite answer for: " + Q + P17)
    - Score(i) = [cos(H_i, v_coher) - cos(H_i, v_contr)]
               + [cos(C_i, v_coher) - cos(C_i, v_contr)]
               + pénalité antonyme/contraste WordNet + lois formelles (chimie/masse)
  Le bruit thématique commun aux 4 choix s'annule (thème - thème = 0), il ne reste
  que l'axe Cohérent vs Contraste !
================================================================================
"""

from __future__ import annotations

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
from cap_raisonneur_scientifique_qcm_v2 import tok_sci
from pilier16_dictionnaire_grammaire import lesk_disambiguate_sentence
from pilier_physique_qualitative_qsim import score_qualitative_physics


class SelecteurNonContraste:
    def __init__(self, device: str = "CPU"):
        self.orch = AlixOrchestrateurTotal0Token(use_heimdall=False)
        import openvino_genai as ov_genai
        emb_dir = Path(r"C:\Alix\Modeles_OpenVINO\Heimdall\Qwen3-Embedding-0.6B-int8-ov")
        cache_dir = Path(r"C:\Alix\Modeles_OpenVINO\cache_ov")
        cfg = ov_genai.TextEmbeddingPipeline.Config()
        cfg.normalize = True
        cfg.pooling_type = ov_genai.TextEmbeddingPipeline.PoolingType.LAST_TOKEN
        self.embedder = ov_genai.TextEmbeddingPipeline(str(emb_dir), device, cfg, CACHE_DIR=str(cache_dir))

    def close(self):
        self.orch.close()

    def _embed_q(self, texts: List[str]) -> np.ndarray:
        arr = np.array([self.embedder.embed_query(t[:900]) for t in texts], dtype=np.float32)
        norms = np.linalg.norm(arr, axis=1, keepdims=True)
        return np.where(norms > 1e-9, arr / norms, arr)

    def _embed_d(self, texts: List[str]) -> np.ndarray:
        arr = np.array(self.embedder.embed_documents([t[:900] for t in texts]), dtype=np.float32)
        norms = np.linalg.norm(arr, axis=1, keepdims=True)
        return np.where(norms > 1e-9, arr / norms, arr)

    def predict(self, item: Dict) -> str:
        q = item["question"]
        labels = item["labels"]
        texts = item["texts"]
        is_neg = bool(re.search(r"\b(not|except|least|false|incorrect)\b", q.lower()))

        # 1. Pilier Physique Qualitative QSIM (lois formelles dures + monotonie M+/M- + valence +/-)
        exact_idx, qsim_bonuses = score_qualitative_physics(q, texts)
        if exact_idx is not None:
            return labels[exact_idx]

        # 2. Principes Pilier 17 + Antonymes WordNet Pilier 16
        q_terms = tok_sci(q)
        p17 = " ".join(self.orch._retrieve_pilier17_context(q_terms, limit=4)[:2])[:420]
        antonyms = set(lesk_disambiguate_sentence(q, lang="eng").get("antonyms", set()))

        # 3. Axe Différentiel Pur : Cohérent (+) vs Contraste (-)
        q_coher = f"Instruct: Select the scientifically true, consistent answer that agrees with the statement.\nQuery: {q} Context: {p17}"
        q_contr = f"Instruct: Select the scientifically false, contradictory, or opposite answer that contrasts with the statement.\nQuery: {q} Context: {p17}"
        v_poles = self._embed_q([q_coher, q_contr])
        v_coher, v_contr = v_poles[0], v_poles[1]
        v_axis = v_coher - v_contr  # Le bruit thématique commun s'annule!

        v_c = self._embed_d(texts)
        v_h = self._embed_d([f"Statement: {q} Conclusion: {t}" for t in texts])

        diff_c = v_c @ v_axis
        diff_h = v_h @ v_axis
        base_c = v_c @ v_coher

        # 4. Intrus géométrique entre les 4 choix (très fort sur questions NOT / EXCEPT : 3 vrais dans le même cluster + 1 intrus!)
        sim_cc = v_c @ v_c.T
        n = len(texts)
        mean_sim_others = np.array([(float(np.sum(sim_cc[i])) - 1.0) / max(n - 1, 1) for i in range(n)])
        outlier_sig = -(mean_sim_others - float(np.mean(mean_sim_others)))

        scores: List[Tuple[float, str]] = []
        for i, (lbl, txt) in enumerate(zip(labels, texts)):
            c_toks = set(tok_sci(txt))
            ant_pen = -0.15 * len(c_toks & antonyms)
            # Mélange : non-contraste pur + alignement cohérent + QSIM physique/valence + intrus sur NOT
            sc = 4.0 * float(diff_h[i]) + 2.5 * float(diff_c[i]) + 1.0 * float(base_c[i]) + ant_pen
            if is_neg:
                sc = -sc + 2.2 * float(outlier_sig[i]) + 0.6 * float(qsim_bonuses[i])
            else:
                sc = sc + 0.65 * float(qsim_bonuses[i]) + 0.25 * float(outlier_sig[i])
            scores.append((sc, lbl))

        scores.sort(key=lambda x: x[0], reverse=True)
        return scores[0][1]


def main():
    from bench_arc_challenge_officiel import BENCH_CACHE, load_arc_rows
    sel = SelecteurNonContraste(device="CPU")
    try:
        print("=" * 80)
        print("⚖️⚡ SÉLECTEUR NON-CONTRASTE (v_cohérent - v_contraste + Pilier 17/16, 0 TOKEN)")
        print("=" * 80)
        for name, fname in (("ARC-Easy      (test)", "arc_easy_test.parquet"), ("ARC-Challenge (test)", "arc_challenge_test.parquet")):
            rows = load_arc_rows(BENCH_CACHE / fname, limit=200)
            t0 = time.perf_counter()
            ok, lats = 0, []
            for it in rows:
                ts = time.perf_counter()
                pred = sel.predict(it)
                lats.append((time.perf_counter() - ts) * 1000.0)
                if pred == it["answerKey"]:
                    ok += 1
            print(f"   🌍 {name} : {ok:3d}/200 ({100*ok/200:5.1f} %) | p50={statistics.median(lats):6.1f} ms | total={time.perf_counter()-t0:5.1f} s | 0 token généré")
        print("=" * 80)
    finally:
        sel.close()


if __name__ == "__main__":
    main()
