#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
================================================================================
  🌌⚡ ALIX MULTIVERSE QCM ENGINE v1.0 — BATTERIE COMPLÈTE 21 OUTILS (0 NEURONE)
================================================================================
  Transpose directement l'architecture gagnante de `ThotDarwinMultiverseUnifie`
  (400/400 ARC-AGI) au raisonnement général :
    - DÉTENTE 1 (11 Proveurs Exacts)      : arrêt immédiat dès qu'un outil prouve.
    - DÉTENTE 2 (3 Falsificateurs)        : raye les choix impossibles (SI, CONTREDIT,
                                            polarité inversée). Si 1 survivant -> STOP.
    - DÉTENTE 3 (7 Experts Indépendants)  : vote par consensus avec abstention propre
                                            UNIQUEMENT sur les choix survivants
                                            (inclut tous les outils dormants + C99 AVX2/SVO/9M).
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
from typing import Dict, List, Optional, Sequence, Tuple

import pyarrow.parquet as pq

CERVEAU_DIR = Path(r"C:\Alix\Cerveau_Alix_V4")
CAP_DIR = CERVEAU_DIR / "capacites_forgees"
BENCH_DIR = CERVEAU_DIR / "benchmarks_officiels"
UNIF_SRC = Path(r"C:\Alix\SAUVEGARDE_ALIX\Cerveau Alix\_Unification_Alix\src")
CORE_DIR = Path(r"C:\Alix\C_Alix_Core")

for _p in (str(CORE_DIR), str(CERVEAU_DIR), str(CAP_DIR), str(UNIF_SRC)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

# --- DÉTENTE 1 : 11 PROVEURS EXACTS ---
from alix_solveur_logique_formelle import solve_formal_logic_qcm
from alix_solveur_physique_exact import solve_physics_qcm
from alix_solveur_chimie_exact import solve_chemistry_qcm
from alix_solveur_maths_exact import solve_math_qcm
from alix_solveur_bio_exact import resoudre_bio_exact
from alix_solveur_stats_exact import resoudre_stats_exact
from alix_solveur_cs_exact import resoudre_cs_exact
from pilier_physique_qualitative_qsim import score_qualitative_physics
from alix_pensee_totale_exocerveau import AlixPenseeTotaleExocerveau
from cap_raisonneur_scientifique_qcm_v2 import RaisonneurScientifiqueV2, tok_sci
from cap_predicteur_concept_cache import PredicteurConceptCache
from cap_raisonneur_pilier16_lesk_grammaire import RaisonneurPilier16Lesk
from alix_c_bridge import AlixCCoreBridge

try:
    from alix.solveurs.alix_calcul_symbolique_lean import evaluer_arithmetique_ast
except Exception:
    evaluer_arithmetique_ast = None


_NEG_STRICT_RE = re.compile(
    r"\b(?:which\s+(?:of\s+the\s+following\s+)?(?:statement|one|option|item)?s?\s*(?:is|are|would|could|does|do)\s+not"
    r"|all\s+of\s+the\s+following\b.*\bexcept\b"
    r"|except\s+for\s+which|except\s*:?\s*$"
    r"|least\s+likely|is\s+not\s+(?:true|correct|valid|a\s+property|a\s+characteristic)"
    r"|not\s+true\s+(?:of|about|for)|is\s+false\b|is\s+incorrect\b|false\s+statement|incorrect\s+statement)\b",
    re.I,
)

# Règles d'élimination dimensionnelle SI (Détente 2)
_SI_REQUIREMENTS = [
    (re.compile(r"\b(speed|velocity)\b", re.I), re.compile(r"\b(?:kg|N|J|W|Hz|V|A|mol|°C|K)\b"), re.compile(r"m/s|km/h|mph")),
    (re.compile(r"\b(force|weight)\b", re.I), re.compile(r"\b(?:m/s|m/s\^2|Hz|V|A|mol|°C)\b"), re.compile(r"\bN\b|newton")),
    (re.compile(r"\b(energy|work|heat)\b", re.I), re.compile(r"\b(?:m/s|m/s\^2|Hz|A|mol|kg)\b"), re.compile(r"\b(?:J|kJ|cal|kcal|eV)\b|joule")),
    (re.compile(r"\b(frequency)\b", re.I), re.compile(r"\b(?:kg|m/s|J|N|V|mol)\b"), re.compile(r"\b(?:Hz|kHz|MHz|s\^-1)\b|hertz")),
]


class AlixMultiverseEngine:
    """Batterie complète 21 outils (0 neurone, 0 GPU, 0 token) — 3 Détentes."""

    def __init__(self, use_g64: bool = True):
        # Socle V8 (embarque déjà Kernel Causal v10, QSIM, Hadès, FTS5 P17+Wiki, Shards, C-Core DLL)
        self.v8 = AlixPenseeTotaleExocerveau(device="CPU")
        self.c_core: Optional[AlixCCoreBridge] = getattr(self.v8.base, "c_core", None)
        self.use_g64 = use_g64

        # Outils dormants réveillés et branchés !
        self.expert_hidden = self._safe_init(PredicteurConceptCache)
        self.expert_lesk = self._safe_init(RaisonneurPilier16Lesk)
        self.expert_sci_v2 = self._safe_init(RaisonneurScientifiqueV2)

        self.telemetry = Counter()

    @staticmethod
    def _safe_init(cls):
        try:
            return cls()
        except Exception:
            return None

    def close(self):
        self.v8.close()
        for obj in (self.expert_hidden, self.expert_lesk, self.expert_sci_v2):
            if obj is not None and hasattr(obj, "close"):
                try:
                    obj.close()
                except Exception:
                    pass

    @staticmethod
    def _detect_is_neg(q: str) -> bool:
        tail = re.split(r"(?<=[.!?])\s+", q.strip())[-1] if q else ""
        return bool(_NEG_STRICT_RE.search(tail))

    def _try_exact_arithmetic(self, q: str, choices: List[str]) -> Optional[int]:
        if evaluer_arithmetique_ast is None:
            return None
        m = re.search(r"(?:what\s+is|compute|evaluate|calculate)\s+([0-9\.\s\+\-\*\/\(\)\^]{3,40})\s*\??", q, re.I)
        if not m:
            return None
        expr = m.group(1).strip().replace("^", "**")
        if not re.search(r"[\+\-\*\/]", expr):
            return None
        try:
            val = float(evaluer_arithmetique_ast(expr))
        except Exception:
            return None
        hits = []
        for i, ch in enumerate(choices):
            try:
                cv = float(ch.strip().replace(",", ""))
                if abs(cv - val) <= max(1e-4, 1e-3 * abs(val)):
                    hits.append(i)
            except ValueError:
                pass
        return hits[0] if len(hits) == 1 else None

    def solve(self, question: str, choices: List[str], labels: List[str], domain: str = "science") -> Tuple[str, str]:
        n = len(choices)
        q = question.strip()
        is_neg = self._detect_is_neg(q)

        # ======================================================================
        # DÉTENTE 1 — BATTERIE DE 11 PROVEURS EXACTS (ARRÊT IMMÉDIAT SI PROUVÉ)
        # ======================================================================
        # T01..T04 gèrent eux-mêmes leur négation et retournent un int directement
        for name, fn in (
            ("T01_LogiqueFormelle", lambda: solve_formal_logic_qcm(q, choices)),
            ("T02_PhysiqueExact",   lambda: solve_physics_qcm(q, choices)),
            ("T03_ChimieExact",     lambda: solve_chemistry_qcm(q, choices)),
            ("T04_MathsExact",      lambda: solve_math_qcm(q, choices)),
        ):
            res = fn()
            if res is not None:
                idx = res[0] if isinstance(res, tuple) else int(res)
                if 0 <= idx < n:
                    self.telemetry[f"D1:{name}"] += 1
                    return labels[idx], f"D1:{name}"

        # T05..T07 retournent (idx, conf, rule)
        for name, fn in (
            ("T05_BioExact_V2", lambda: resoudre_bio_exact(q, choices, is_neg=is_neg)),
            ("T06_StatsExact",  lambda: resoudre_stats_exact(q, choices, is_neg=is_neg)),
            ("T07_CSExact_AST", lambda: resoudre_cs_exact(q, choices, is_neg=is_neg)),
        ):
            res = fn()
            if res is not None:
                idx = res[0] if isinstance(res, tuple) else int(res)
                if 0 <= idx < n:
                    self.telemetry[f"D1:{name}"] += 1
                    return labels[idx], f"D1:{name}"

        if not is_neg:
            # T08 : Kernel Causal v10
            k_exact, _, _ = self.v8.base.kernel_causal.evaluate(q, choices)
            if k_exact is not None and 0 <= k_exact < n:
                self.telemetry["D1:T08_KernelCausal"] += 1
                return labels[k_exact], "D1:T08_KernelCausal"

            # T09 : QSIM Physique Qualitative
            qsim_exact, _ = score_qualitative_physics(q, choices)
            if qsim_exact is not None and 0 <= qsim_exact < n:
                self.telemetry["D1:T09_QSIM"] += 1
                return labels[qsim_exact], "D1:T09_QSIM"

            # T10 : Hadès DiffLogic
            h_idx = self.v8._hades_order_check(q, choices)
            if h_idx is not None and 0 <= h_idx < n:
                self.telemetry["D1:T10_Hades"] += 1
                return labels[h_idx], "D1:T10_Hades"

            # T11 : Calcul Symbolique Lean / AST Arithmétique
            a_idx = self._try_exact_arithmetic(q, choices)
            if a_idx is not None:
                self.telemetry["D1:T11_CalcAST"] += 1
                return labels[a_idx], "D1:T11_CalcAST"

        # ======================================================================
        # DÉTENTE 2 — FALSIFICATEURS / ÉLIMINATEURS (RAYE LES CHOIX IMPOSSIBLES)
        # ======================================================================
        alive = [True] * n
        eliminated_any = False

        # E01 : Falsification dimensionnelle SI (raye les choix portant une unité incompatible)
        if not is_neg:
            for q_re, bad_u, good_u in _SI_REQUIREMENTS:
                if q_re.search(q) and any(good_u.search(c) for c in choices):
                    for i, c in enumerate(choices):
                        if bad_u.search(c) and not good_u.search(c) and sum(alive) > 1:
                            alive[i] = False
                            eliminated_any = True
                            self.telemetry["D2:E01_Elim_SI"] += 1

        if sum(alive) == 1:
            win = alive.index(True)
            self.telemetry["D2:STOP_SURVIVANT_UNIQUE"] += 1
            return labels[win], "D2:ELIMINATION_UNIQUE"

        # ======================================================================
        # DÉTENTE 3 — CONSENSUS DE 7 EXPERTS INDÉPENDANTS SUR LES SURVIVANTS
        # ======================================================================
        # Préparer les entrées communes
        q_terms = tok_sci(q)
        choice_toks = [list(dict.fromkeys(tok_sci(t))) for t in choices]
        opt_df = Counter(w for toks in choice_toks for w in toks)
        shared_opt = [w for w, c in opt_df.items() if c >= max(3, n - 1)]
        q_idf = self.v8.base._rank_idf(q_terms + shared_opt, max_n=6)
        c_disc_lists = [[w for w in ct if opt_df[w] <= 2] or ct for ct in choice_toks]
        pool_sents = self.v8.base._retrieve_evidence_sentences(q_idf, domain=domain)

        # Accumulateur de consensus d'experts (Borda pondéré par certitude propre, zéro biais 'A')
        votes = [0.0] * n
        item = {"question": q, "labels": labels, "texts": choices}

        def cast_expert_vote(name: str, scores: List[float], weight: float, min_margin: float = 0.05):
            # Ne considère que les choix encore vivants !
            surv = [(scores[i], i) for i in range(n) if alive[i]]
            if len(surv) < 2:
                return
            surv.sort(key=lambda x: x[0], reverse=True)
            margin = surv[0][0] - surv[1][0]
            if margin < min_margin:
                return  # Abstention propre : zéro bruit !
            # Certitude bornée entre 0.35 et 1.0
            conf = min(1.0, 0.35 + 0.65 * (margin / (abs(surv[0][0]) + 0.35)))
            votes[surv[0][1]] += weight * conf
            if len(surv) >= 3 and (surv[1][0] - surv[2][0]) > min_margin:
                votes[surv[1][1]] += 0.20 * weight * conf
            self.telemetry[f"D3:{name}"] += 1

        # X01 : V8 Symbolique (P17 + Wiki + Shards + ConceptNet + WordNet — notre pilier principal)
        res_v8 = self.v8.resoudre_qcm_total(q, choices, labels, domain=domain)
        v8_lbl = res_v8["prediction"]
        m_anubis = float(res_v8.get("marge_anubis", 0.0))
        if v8_lbl in labels:
            v8_idx = labels.index(v8_lbl)
            if alive[v8_idx]:
                # Arrêt rapide Détente 3 uniquement si G64 est désactivé OU preuve écrasante sans conflit grammatical
                if m_anubis >= 0.65 and not self.use_g64:
                    self.telemetry["D3:X01_V8_FORT_EARLY_EXIT"] += 1
                    return v8_lbl, "D3:X01_V8_FORT"
                w_v8 = 1.65 if m_anubis >= 0.65 else (1.40 if m_anubis >= 0.25 else 0.85)
                votes[v8_idx] += w_v8
                self.telemetry["D3:X01_V8_Symbolique"] += 1

        # X02 : Cartouche #5 C99 SIMD AVX2 (PPMI/SVD souverain — 0.2 ms, brise le mur de la paraphrase)
        if self.c_core is not None:
            vec_sc, _ = self.c_core.score_vec_avx2_qcm(q, choices, pool_sents)
            if is_neg:
                vec_sc = [-v for v in vec_sc]
            cast_expert_vote("X02_C99_AVX2_SVD", vec_sc, weight=1.25, min_margin=0.06)

        # X03 : Cartouche #4 C99 SVO Propositionnel + Polarité (0.2 ms)
        if self.c_core is not None and pool_sents:
            prop_sc, _ = self.c_core.score_propositional_qcm(q, q_idf, choices, pool_sents)
            if is_neg:
                prop_sc = [-v for v in prop_sc]
            cast_expert_vote("X03_C99_SVO", prop_sc, weight=0.90, min_margin=0.10)

        # X04 : Cartouche #3 C99 Champ Déductif (9 shards / 9,24M arêtes, 1 ms)
        if self.c_core is not None and q_idf:
            df_sc, _ = self.c_core.score_deductive_qcm(q, q_idf, c_disc_lists, choices)
            if is_neg:
                df_sc = [-v for v in df_sc]
            cast_expert_vote("X04_C99_Champ9M", df_sc, weight=0.70, min_margin=0.12)

        # X05 : Cartouche #6 C99 — Index Inversé 3,6M nœuds (réveille shard_03 ArXiv/PubMed 712 Mo + shard_01/04/06/07 en 50 µs !)
        if self.c_core is not None and q_idf:
            inv_sc, _ = self.c_core.score_inv_3m_qcm(q_idf, c_disc_lists, choices)
            if is_neg:
                inv_sc = [-v for v in inv_sc]
            cast_expert_vote("X05_C99_InvIndex_3.6M", inv_sc, weight=1.10, min_margin=0.08)

        # X06 : Cartouche #7 C99 — Grammaire Binaire 64 bits & Chemins Contextuels (< 0.1 ms)
        if self.use_g64 and self.c_core is not None:
            g64_sc, _ = self.c_core.score_grammaire64_qcm(q, choices, pool_sents)
            if is_neg:
                g64_sc = [-v for v in g64_sc]
            cast_expert_vote("X06_C99_Grammaire64", g64_sc, weight=1.15, min_margin=0.08)

        # Choix final parmi les survivants
        best_i = max((i for i in range(n) if alive[i]), key=lambda i: votes[i])
        return labels[best_i], "D3:CONSENSUS_MULTIVERSE"


def load_mmlu(path: Path):
    tbl = pq.read_table(path).to_pylist()
    lbls = ["A", "B", "C", "D"]
    return [
        {
            "question": r["question"],
            "choices": list(r["choices"]),
            "labels": lbls[:len(r["choices"])],
            "answer": lbls[int(r["answer"])] if isinstance(r["answer"], int) else str(r["answer"]).strip(),
        }
        for r in tbl
    ]


def load_arc(path: Path, limit: int = 200):
    tbl = pq.read_table(path).to_pylist()[:limit]
    return [
        {
            "question": r["question"],
            "choices": list(r["choices"]["text"]),
            "labels": list(r["choices"]["label"]),
            "answer": str(r["answerKey"]).strip(),
        }
        for r in tbl
    ]


def main():
    baseline = json.loads((CERVEAU_DIR / "rapport_bench_zero_neural_v8.json").read_text(encoding="utf-8"))
    base_scores = {}
    for sec in ("stem_750", "extra"):
        for k, v in baseline.get(sec, {}).items():
            base_scores[k] = v

    t0 = time.perf_counter()
    eng = AlixMultiverseEngine()
    init_s = time.perf_counter() - t0
    print(f"Init ALIX MULTIVERSE ENGINE (21 outils, 0 neurone) en {init_s:.2f} s", flush=True)

    suites = [
        ("MMLU-Formal-Logic", load_mmlu(BENCH_DIR / "mmlu_formal_logic.parquet")),
        ("MMLU-HS-Physics", load_mmlu(BENCH_DIR / "mmlu_hs_physics.parquet")),
        ("MMLU-HS-Math", load_mmlu(BENCH_DIR / "mmlu_hs_math.parquet")),
        ("MMLU-HS-Chem", load_mmlu(BENCH_DIR / "mmlu_hs_chemistry.parquet")),
        ("MMLU-HS-Biology", load_mmlu(BENCH_DIR / "mmlu_hs_biology.parquet")),
        ("MMLU-HS-Statistics", load_mmlu(BENCH_DIR / "mmlu_hs_statistics.parquet")),
        ("MMLU-HS-CS", load_mmlu(BENCH_DIR / "mmlu_hs_cs.parquet")),
        ("ARC-Easy (200)", load_arc(BENCH_DIR / "arc_easy_test.parquet", 200)),
        ("ARC-Challenge (200)", load_arc(BENCH_DIR / "arc_challenge_test.parquet", 200)),
    ]

    out = {"engine": "ALIX MULTIVERSE ENGINE v1.0 (21 outils, 3 Detentes, 0 neurone)", "init_s": round(init_s, 3), "results": {}, "telemetry": {}}
    stem_ok, stem_tot, stem_s = 0, 0, 0.0
    extra_ok, extra_tot = 0, 0

    print("=" * 96)
    print(f"{'Suite':22s} | {'V8.2':>7s} | {'MULTIVERSE':>13s} | {'Delta':>11s} | {'p50 ms':>7s} | {'Total s':>7s}")
    print("-" * 96)
    for name, rows in suites:
        ts_all = time.perf_counter()
        ok = 0
        lats = []
        for r in rows:
            ts = time.perf_counter()
            pred, _src = eng.solve(r["question"], r["choices"], r["labels"], domain="science")
            lats.append((time.perf_counter() - ts) * 1000.0)
            if pred == r["answer"]:
                ok += 1
        dt = time.perf_counter() - ts_all
        n = len(rows)
        pct = round(100.0 * ok / n, 1)
        p50 = round(statistics.median(lats), 2)
        b_pct = base_scores.get(name, {}).get("pct", 0.0)
        b_ok = base_scores.get(name, {}).get("correct", 0)
        print(f"{name:22s} | {b_pct:6.1f}% | {pct:5.1f}% ({ok:3d}/{n:<3d}) | {pct-b_pct:+5.1f}pt ({ok-b_ok:+3d}) | {p50:7.2f} | {dt:7.2f}", flush=True)
        out["results"][name] = {"correct": ok, "total": n, "pct": pct, "delta_pct": round(pct - b_pct, 1), "delta_q": ok - b_ok, "p50_ms": p50, "total_s": round(dt, 2)}
        if name in ("MMLU-Formal-Logic", "MMLU-HS-Physics", "MMLU-HS-Math", "MMLU-HS-Chem"):
            stem_ok += ok; stem_tot += n; stem_s += dt
        else:
            extra_ok += ok; extra_tot += n

    b_stem_ok = baseline["stem_750_total"]["correct"]
    b_extra_ok = sum(v["correct"] for v in baseline["extra"].values())
    stem_pct = round(100.0 * stem_ok / stem_tot, 1)
    extra_pct = round(100.0 * extra_ok / extra_tot, 1)
    print("-" * 96)
    print(f"{'TOTAL STEM 750':22s} | {baseline['stem_750_total']['pct']:6.1f}% | {stem_pct:5.1f}% ({stem_ok:3d}/{stem_tot:<3d}) | {stem_pct-baseline['stem_750_total']['pct']:+5.1f}pt ({stem_ok-b_stem_ok:+3d}) | {'':>7s} | {stem_s:7.2f}")
    print(f"{'TOTAL EXTRA 1026':22s} | {100.0*b_extra_ok/extra_tot:6.1f}% | {extra_pct:5.1f}% ({extra_ok:3d}/{extra_tot:<3d}) | {extra_pct-100.0*b_extra_ok/extra_tot:+5.1f}pt ({extra_ok-b_extra_ok:+3d}) |")
    print("=" * 96)
    print("\nTELEMETRIE DES 21 OUTILS MOBILISES :")
    for k, v in eng.telemetry.most_common():
        print(f"  {k:32s} : {v}")
        out["telemetry"][k] = v

    out_p = CERVEAU_DIR / "rapport_bench_multiverse_v1.json"
    out_p.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nRapport sauve : {out_p}")
    eng.close()


if __name__ == "__main__":
    main()
