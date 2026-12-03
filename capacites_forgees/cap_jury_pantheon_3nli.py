#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  👑⚖️🔥 JURY SOUVERAIN PANTHÉON (14 SOUVERAINS) × 3 CERVEAUX NLI (0 TOKEN)
================================================================================
  Combine toute l'architecture d'ALIX OS en un seul moteur de raisonnement :
    - Panthéon CPU Natif (`PantheonCPUOrchestrator`, µs) :
        * `OpHorus`   : Falsification & lois formelles dures (0 hallucination)
        * `OpAnubis`  : Pesée de tension (`pesee`) entre top1 et top2 -> décide
                        si l'escalade au Jury complet (RoBERTa + BART) est requise
        * `OpLucifer` : Traque des négations / angles morts (`NOT/EXCEPT/LEAST`)
        * `OpZeus`    : Décision tranchante finale (`trancher`)
        * `OpMunin`   : Gravure atomique SHA-256 des lois apprises en évolution
    - Kernel Causal & Formel (`MoteurDeductifCausal v10` 32k+ faits + SymPy +
      Stœchiométrie LaTeX + QSIM + Shard 05+06 mmap)
    - Cathédrale Multi-Piliers (`Pilier 17` 638k IDF + `Pilier 15` Wiki 392k)
    - Jury NLI 3 Architectures Distinctes OpenVINO FP16 GPU (`0` token généré) :
        1. `DeBERTa-v3-Large` (MNLI + FEVER + ANLI + LingNLI + WANLI)
        2. `RoBERTa-Large-MNLI`
        3. `BART-Large-MNLI`
================================================================================
"""

from __future__ import annotations

import json
import re
import statistics
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import openvino as ov
from tokenizers import Tokenizer

THIS_DIR = Path(__file__).resolve().parent
CERVEAU_DIR = THIS_DIR.parent
UNIF_SRC = Path(r"C:\Alix\SAUVEGARDE_ALIX\Cerveau Alix\_Unification_Alix\src")
for _p in (str(CERVEAU_DIR), str(THIS_DIR), str(UNIF_SRC)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from alix.solveurs.alix_pantheon_cpu_operators import PantheonCPUOrchestrator
from cap_raisonneur_scientifique_qcm_v2 import tok_sci
from cap_selecteur_alix_os_total_nli import SelecteurAlixOSTotalNLI, softmax
from cap_selecteur_non_contraste_v2 import BENCH_CACHE, load_truthfulqa_mc1
from pilier_physique_qualitative_qsim import score_qualitative_physics

OV_ROOT = Path(r"C:\Alix\Modeles_OpenVINO")
CACHE_DIR = OV_ROOT / "cache_ov"


class JugeNLIOpenVINO:
    """Wrapper léger et ultra-rapide pour un classifieur NLI OpenVINO (0 token généré)."""

    def __init__(self, model_dir: Path, ent_idx: int, con_idx: int, device: str = "GPU"):
        self.name = model_dir.name
        self.ent_idx = ent_idx
        self.con_idx = con_idx
        cfg = json.loads((model_dir / "config.json").read_text(encoding="utf-8"))
        pad_id = int(cfg.get("pad_token_id", 1))
        self.tok = Tokenizer.from_file(str(model_dir / "tokenizer.json"))
        self.tok.enable_truncation(max_length=256)
        self.tok.enable_padding(pad_id=pad_id, pad_token="<pad>", pad_to_multiple_of=32)

        core = ov.Core()
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        core.set_property({"CACHE_DIR": str(CACHE_DIR)})
        ov_model = core.read_model(str(model_dir / "openvino_model.xml"))
        self.input_names = [inp.any_name for inp in ov_model.inputs]
        self.compiled = core.compile_model(ov_model, device)

    def score_nc(self, pairs: List[Tuple[str, str]]) -> np.ndarray:
        encs = self.tok.encode_batch(pairs)
        feed = {
            "input_ids": np.array([e.ids for e in encs], dtype=np.int64),
            "attention_mask": np.array([e.attention_mask for e in encs], dtype=np.int64),
        }
        if "token_type_ids" in self.input_names:
            feed["token_type_ids"] = np.array([e.type_ids for e in encs], dtype=np.int64)
        logits = np.array(next(iter(self.compiled(feed).values())), dtype=np.float32)
        probs = softmax(logits)
        return (logits[:, self.ent_idx] - logits[:, self.con_idx]) + 1.5 * (probs[:, self.ent_idx] - probs[:, self.con_idx])


def _zscore(arr: np.ndarray) -> np.ndarray:
    std = float(np.std(arr))
    if std < 1e-6:
        return np.zeros_like(arr, dtype=np.float32)
    return (arr - float(np.mean(arr))) / std


class JuryPantheon3NLI:
    """
    Orchestrateur Souverain : Panthéon 14 Opérateurs CPU + Kernel Causal 32k+ +
    Shard 05/06 mmap + Pilier 17 (638k) + Pilier 15 Wiki (392k) + Jury NLI 3 Cerveaux.
    """

    def __init__(
        self,
        device: str = "GPU",
        anubis_tension_seuil: float = 2.6,
        always_full_jury: bool = False,
        weights: Optional[Tuple[float, float, float]] = None,
    ):
        self.pantheon = PantheonCPUOrchestrator(avec_pont_exocerveau=False)
        self.base = SelecteurAlixOSTotalNLI(device=device, use_shard06=True, use_p17=True, use_wiki=True)
        self.anubis_seuil = anubis_tension_seuil
        self.always_full_jury = always_full_jury
        # Poids du jury (DeBERTa-v3-Large, RoBERTa-Large-MNLI, BART-Large-MNLI)
        self.w_deb, self.w_rob, self.w_bart = weights or (1.00, 0.45, 0.55)

        self.juge_roberta: Optional[JugeNLIOpenVINO] = None
        self.juge_bart: Optional[JugeNLIOpenVINO] = None
        rob_dir = OV_ROOT / "NLI_RoBERTa_Large"
        bart_dir = OV_ROOT / "NLI_BART_Large"
        if (rob_dir / "openvino_model.xml").exists():
            self.juge_roberta = JugeNLIOpenVINO(rob_dir, ent_idx=2, con_idx=0, device=device)
        if (bart_dir / "openvino_model.xml").exists():
            self.juge_bart = JugeNLIOpenVINO(bart_dir, ent_idx=2, con_idx=0, device=device)

        self.stats = {"horus_exact": 0, "anubis_escalades": 0, "lucifer_negations": 0, "kernel_hits": 0}

    def close(self):
        self.base.close()

    def reset_stats(self):
        self.stats = {"horus_exact": 0, "anubis_escalades": 0, "lucifer_negations": 0, "kernel_hits": 0}

    def predict(self, item: Dict, domain: str = "science") -> Tuple[str, Dict[str, Any]]:
        q = item["question"].strip()
        labels = item["labels"]
        texts = [t.strip() for t in item["texts"]]
        n = len(texts)
        ql = q.lower()
        is_neg = bool(re.search(r"\b(not|except|least|false|incorrect)\b", ql))
        is_logic_q = bool(re.search(r"\b(syllogism|premise|necessarily|deduce|logically|valid conclusion)\b", ql))

        # 1. OPÉRATEUR HORUS + KERNEL FORMEL (Stœchiométrie, Wien, Périodes, SymPy, QSIM)
        k_exact, k_bonuses, k_proofs = self.base.kernel_causal.evaluate(q, texts)
        if k_exact is not None:
            self.stats["horus_exact"] += 1
            self.stats["kernel_hits"] += 1
            return labels[k_exact], {"mode": "HORUS_KERNEL_EXACT"}
        if any(b != 0.0 for b in k_bonuses):
            self.stats["kernel_hits"] += 1

        exact_idx, qsim_bonuses = score_qualitative_physics(q, texts)
        if exact_idx is not None:
            self.stats["horus_exact"] += 1
            return labels[exact_idx], {"mode": "HORUS_QSIM_EXACT"}

        # 2. Récupération Multi-Piliers (IDF Shannon Pilier 17 + Pilier 15 Wiki + Shard 05/06 mmap)
        q_terms = tok_sci(q)
        choice_toks = [list(dict.fromkeys(tok_sci(t))) for t in texts]
        opt_df = Counter(w for toks in choice_toks for w in toks)
        shared_opt = [w for w, c in opt_df.items() if c >= max(3, n - 1)]
        q_idf = self.base._rank_idf(q_terms + shared_opt, max_n=6)
        c_disc_lists = [[w for w in ct if opt_df[w] <= 2] or ct for ct in choice_toks]

        if domain == "wiki_fact":
            ev_law = self.base._retrieve_wiki_fact(q_idf)
            if not ev_law:
                _, ev_law = self.base._retrieve_p17_law(q_idf, is_logic_q=is_logic_q)
            sh_bonuses, sh_paths = [0.0] * n, [""] * n
        else:
            p17_sc, ev_law = self.base._retrieve_p17_law(q_idf, is_logic_q=is_logic_q)
            if not ev_law or p17_sc < 0.08:
                wiki_ev = self.base._retrieve_wiki_fact(q_idf)
                if wiki_ev:
                    ev_law = wiki_ev
            sh_bonuses, sh_paths = self.base._shard06_causal_signals(q_idf, c_disc_lists)

        # 3. Construction des paires NLI (pur + preuve)
        has_blank = "___" in q
        pairs_pure, pairs_evid = [], []
        for i, c in enumerate(texts):
            hyp = re.sub(r"_{2,}", c, q) if has_blank else f"The correct answer is: {c}"
            pairs_pure.append((f"Question: {q}", hyp))
            ctx_parts = []
            if k_proofs[i]:
                ctx_parts.append(k_proofs[i])
            if ev_law:
                ctx_parts.append(ev_law)
            if sh_paths[i]:
                ctx_parts.append(sh_paths[i])
            prem_ev = f"{' '.join(ctx_parts)[:460]} Question: {q}" if ctx_parts else f"Question: {q}"
            pairs_evid.append((prem_ev, hyp))

        has_ev = bool(ev_law or any(sh_paths) or any(k_proofs))
        w_e = 0.72 if domain == "wiki_fact" else 0.58

        # 4. JUGE 1 : DeBERTa-v3-Large
        if has_ev:
            log_all = self.base._nli_score_batch(pairs_pure + pairs_evid)
            lp, le = log_all[:n], log_all[n:]
            pp, pe = softmax(lp), softmax(le)
            nc_deb = (1.0 - w_e) * ((lp[:, 0] - lp[:, 2]) + 1.5 * (pp[:, 0] - pp[:, 2])) + w_e * ((le[:, 0] - le[:, 2]) + 1.5 * (pe[:, 0] - pe[:, 2]))
        else:
            lp = self.base._nli_score_batch(pairs_pure)
            pp = softmax(lp)
            nc_deb = (lp[:, 0] - lp[:, 2]) + 1.5 * (pp[:, 0] - pp[:, 2])

        # Bonus symboliques Kernel + QSIM + Shard 05/06
        sym_vec = np.array([
            0.55 * float(qsim_bonuses[i]) + 1.15 * float(k_bonuses[i]) + 0.45 * float(-sh_bonuses[i] if is_neg else sh_bonuses[i])
            for i in range(n)
        ], dtype=np.float32)

        prelim = nc_deb + sym_vec
        ord_p = sorted(range(n), key=lambda i: float(prelim[i]), reverse=True)

        # 5. OPÉRATEUR ANUBIS : Balance de pesée des tensions entre Top 1 et Top 2 !
        pesee = self.pantheon.anubis.pesee(
            float(prelim[ord_p[0]]),
            float(prelim[ord_p[1]]) if n > 1 else -10.0,
            seuil=self.anubis_seuil,
        )
        # OPÉRATEUR LUCIFER : force toujours le Jury complet sur les questions à négation/piège (`NOT/EXCEPT`)
        if is_neg:
            self.stats["lucifer_negations"] += 1

        need_jury = self.always_full_jury or pesee["est_equilibre"] or is_neg

        if need_jury and (self.juge_roberta is not None or self.juge_bart is not None):
            self.stats["anubis_escalades"] += 1
            z_total = self.w_deb * _zscore(nc_deb)
            # Juge 2 : RoBERTa-Large-MNLI
            if self.juge_roberta is not None:
                if has_ev:
                    r_all = self.juge_roberta.score_nc(pairs_pure + pairs_evid)
                    nc_rob = (1.0 - w_e) * r_all[:n] + w_e * r_all[n:]
                else:
                    nc_rob = self.juge_roberta.score_nc(pairs_pure)
                z_total = z_total + self.w_rob * _zscore(nc_rob)
            # Juge 3 : BART-Large-MNLI
            if self.juge_bart is not None:
                if has_ev:
                    b_all = self.juge_bart.score_nc(pairs_pure + pairs_evid)
                    nc_bart = (1.0 - w_e) * b_all[:n] + w_e * b_all[n:]
                else:
                    nc_bart = self.juge_bart.score_nc(pairs_pure)
                z_total = z_total + self.w_bart * _zscore(nc_bart)

            # Fusion calibrée avec le signal symbolique normalisé
            final_scores = z_total + 0.35 * sym_vec
        else:
            final_scores = prelim

        # 6. OPÉRATEUR ZEUS : Décision tranchante finale
        win_lbl, _win_sc = self.pantheon.zeus.trancher([(labels[i], float(final_scores[i])) for i in range(n)])
        return win_lbl, {"anubis_escalade": need_jury, "delta_anubis": pesee["delta"], "ev_law": ev_law}


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--device", default="GPU", choices=["CPU", "GPU"])
    ap.add_argument("--limit", type=int, default=200)
    ap.add_argument("--always-jury", action="store_true")
    ap.add_argument("--full-arc-challenge", action="store_true")
    args = ap.parse_args()

    from bench_arc_challenge_officiel import load_arc_rows
    t_i = time.perf_counter()
    jury = JuryPantheon3NLI(device=args.device, always_full_jury=args.always_jury)
    n_judges = 1 + int(jury.juge_roberta is not None) + int(jury.juge_bart is not None)
    print(f"👑 Init JURY PANTHÉON × {n_judges} NLI [{args.device}] en {time.perf_counter()-t_i:.2f} s | always_jury={args.always_jury}", flush=True)

    report = {
        "engine": f"Pantheon-14 + Kernel-Causal-32k + Shard05/06 + P17(638k) + P15(392k) + Jury-{n_judges}NLI",
        "device": args.device,
        "always_full_jury": args.always_jury,
        "tokens_generated": 0,
        "results": {},
    }
    try:
        print("=" * 94, flush=True)
        print(f"👑⚖️🔥 JURY PANTHÉON × {n_judges} CERVEAUX NLI [{args.device}] — 0 TOKEN GÉNÉRÉ", flush=True)
        print("=" * 94, flush=True)
        if args.full_arc_challenge:
            all_c = load_arc_rows(BENCH_CACHE / "arc_challenge_test.parquet", limit=2000)
            benches = [(f"ARC-Challenge FULL ({len(all_c)})", all_c, "science")]
        else:
            benches = [
                ("ARC-Easy      (test, 200)", load_arc_rows(BENCH_CACHE / "arc_easy_test.parquet", limit=args.limit), "science"),
                ("ARC-Challenge (test, 200)", load_arc_rows(BENCH_CACHE / "arc_challenge_test.parquet", limit=args.limit), "science"),
                ("TruthfulQA-MC1 (val, 200)", load_truthfulqa_mc1(limit=args.limit), "wiki_fact"),
            ]
        for name, rows, dom in benches:
            jury.reset_stats()
            t0 = time.perf_counter()
            ok, lats = 0, []
            n = len(rows)
            for idx, it in enumerate(rows, 1):
                ts = time.perf_counter()
                pred, _ = jury.predict(it, domain=dom)
                lats.append((time.perf_counter() - ts) * 1000.0)
                if pred == it["answerKey"]:
                    ok += 1
                if idx % 100 == 0 and idx < n:
                    print(f"      ... [{name}] {idx:4d}/{n} -> {ok}/{idx} ({100*ok/idx:5.1f} %) | p50={statistics.median(lats):.0f} ms | anubis={jury.stats['anubis_escalades']}", flush=True)
            dt = time.perf_counter() - t0
            p50 = statistics.median(lats)
            print(
                f"   🌍 {name:28s} : {ok:4d}/{n} ({100*ok/n:5.1f} %) | "
                f"p50={p50:6.1f} ms | total={dt:5.1f} s | anubis={jury.stats['anubis_escalades']} | kernel={jury.stats['kernel_hits']} | 0 token",
                flush=True,
            )
            report["results"][name.strip()] = {
                "correct": ok, "total": n, "pct": round(100.0 * ok / n, 1),
                "p50_ms": round(p50, 1), "total_s": round(dt, 1), "pantheon_stats": dict(jury.stats),
            }
        print("=" * 94, flush=True)
        out_p = CERVEAU_DIR / ("rapport_jury_pantheon_3nli_full_1172.json" if args.full_arc_challenge else "rapport_jury_pantheon_3nli_600.json")
        out_p.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"💾 Rapport sauvé : {out_p}", flush=True)
    finally:
        jury.close()


if __name__ == "__main__":
    main()
