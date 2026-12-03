#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  ⚖️⚛️🔥 ALIX OS TOTAL NLI V2 — DeBERTa-v3-Large + SHARD 06 + P17 (638k) + P15 WIKI (392k)
================================================================================
  Architecture complète 0 token généré, 100 % hors-ligne, zéro fuite ARC :
    1. Kernel QSIM Physique Qualitative (lois dures conservation / masse / valence)
    2. Shard 06 `physique_logique` (`mmap` AlixCerveauV4) : traversée causale
       multi-sauts en µs entre les concepts de Q et chaque choix C_i.
    3. Pilier 17 Massif (`638 230` blocs OpenStax/Open-Phi/SciQ/QASC, IDF Shannon)
       + Pilier 15 Wikipédia (`392 278` articles texte intégral pour FEVER / culture / faits).
    4. Juge NLI Souverain `DeBERTa-v3-Large-MNLI-FEVER-ANLI-LingNLI-WANLI` (OpenVINO GPU) :
       - Batch unifié 2*N paires (padding multiple de 32 -> zéro recompilation GPU!) :
         (a) NLI pur sur la Question Q (logique & non-contraste non dilué)
         (b) NLI ancré sur Preuve (Pilier 17 / Pilier 15 Wiki + chemin causal Shard 06)
       - Score Non-Contraste Exact : `logit(Entailment) - logit(Contradiction)`
================================================================================
"""

from __future__ import annotations

import json
import math
import re
import sqlite3
import statistics
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import openvino as ov
from tokenizers import Tokenizer

THIS_DIR = Path(__file__).resolve().parent
CERVEAU_DIR = THIS_DIR.parent
for _p in (str(CERVEAU_DIR), str(THIS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from alix_kernel_causal_qcm import PontKernelCausalAlix
from cap_raisonneur_scientifique_qcm_v2 import STOP_EN, tok_sci
from cap_selecteur_non_contraste_v2 import BENCH_CACHE, MAN_DB, extract_best_law_snippet, load_truthfulqa_mc1
from cap_selecteur_non_contraste_v3 import BAD_BOILERPLATE, QCM_META_WORDS
from cerveau_v4_engine import AlixCerveauV4
from pilier_physique_qualitative_qsim import score_qualitative_physics

DB_DIR = Path(r"C:\Alix\Modele_KSIL_Sans_Tokens\shards_cathedrale_v4")
WIKI_DB = DB_DIR / "cathedrale_wikipedia_souveraine.db"
NLI_DIR = Path(r"C:\Alix\Modeles_OpenVINO\NLI_DeBERTa_v3_Large")
CACHE_DIR = Path(r"C:\Alix\Modeles_OpenVINO\cache_ov")


def softmax(x: np.ndarray) -> np.ndarray:
    e = np.exp(x - np.max(x, axis=-1, keepdims=True))
    return e / np.sum(e, axis=-1, keepdims=True)


class SelecteurAlixOSTotalNLI:
    def __init__(self, device: str = "GPU", use_shard06: bool = True, use_p17: bool = True, use_wiki: bool = True):
        self.use_p17 = use_p17
        self.use_wiki = use_wiki
        self.con_man = sqlite3.connect(str(MAN_DB), check_same_thread=False) if (use_p17 and MAN_DB.exists()) else None
        self.con_wiki = sqlite3.connect(str(WIKI_DB), check_same_thread=False) if (use_wiki and WIKI_DB.exists()) else None
        self.df_map: Dict[str, int] = {}
        if self.con_man is not None:
            self.con_man.execute("PRAGMA cache_size=-65536;")
            self.con_man.execute("PRAGMA temp_store=MEMORY;")
            self.con_man.execute("CREATE VIRTUAL TABLE IF NOT EXISTS facts_vocab USING fts5vocab(facts_fts, row);")
            self.df_map = dict(self.con_man.execute("SELECT term, doc FROM facts_vocab WHERE doc >= 3").fetchall())

        self.cerveau: Optional[AlixCerveauV4] = None
        if use_shard06:
            try:
                self.cerveau = AlixCerveauV4(CERVEAU_DIR)
            except Exception:
                self.cerveau = None

        self.kernel_causal = PontKernelCausalAlix()
        self.kernel_hits = 0

        self.tok = Tokenizer.from_file(str(NLI_DIR / "tokenizer.json"))
        self.tok.enable_truncation(max_length=256)
        # Padding par multiple de 32 -> élimine presque toutes les recompilations dynamiques GPU!
        self.tok.enable_padding(pad_id=0, pad_token="[PAD]", pad_to_multiple_of=32)

        core = ov.Core()
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        core.set_property({"CACHE_DIR": str(CACHE_DIR)})
        ov_model = core.read_model(str(NLI_DIR / "openvino_model.xml"))
        self.input_names = [inp.any_name for inp in ov_model.inputs]
        self.compiled = core.compile_model(ov_model, device)

    def close(self):
        if self.con_man is not None:
            self.con_man.close()
        if self.con_wiki is not None:
            self.con_wiki.close()
        if self.cerveau is not None:
            self.cerveau.close()

    def _rank_idf(self, terms: List[str], max_n: int = 6) -> List[str]:
        uniq = [t for t in dict.fromkeys(terms) if len(t) >= 3 and t not in STOP_EN and t not in QCM_META_WORDS]
        in_v = [t for t in uniq if t in self.df_map]
        in_v.sort(key=lambda w: self.df_map[w])
        # Conserver aussi d'éventuels noms propres absents du vocabulaire scientifique (ex: TruthfulQA!)
        missing = [t for t in uniq if t not in self.df_map and len(t) >= 4]
        return (missing[:2] + in_v)[:max_n]

    def _retrieve_p17_law(self, q_idf: List[str], is_logic_q: bool = False) -> Tuple[float, str]:
        if self.con_man is None or not q_idf:
            return 0.0, ""
        sci_terms = [t for t in q_idf if t in self.df_map]
        if not sci_terms:
            return 0.0, ""
        out: List[Tuple[str, str]] = []
        seen = set()

        def run_q(fq: str, lim: int):
            try:
                rows = self.con_man.execute(
                    """
                    SELECT f.source, f.text
                    FROM facts_fts ft JOIN facts f ON f.id = ft.rowid
                    WHERE facts_fts MATCH ?
                    ORDER BY bm25(facts_fts)
                    LIMIT ?
                    """,
                    (fq, lim),
                ).fetchall()
                for src, txt in rows:
                    if not is_logic_q and src == "BigBench_Logique":
                        continue
                    if any(b in txt[:220].lower() for b in BAD_BOILERPLATE):
                        continue
                    k = txt[:90].lower()
                    if k not in seen:
                        seen.add(k)
                        out.append((src, txt))
            except Exception:
                pass

        if len(sci_terms) >= 3:
            run_q(f'"{sci_terms[0]}" AND "{sci_terms[1]}" AND "{sci_terms[2]}"', 6)
        if len(out) < 6 and len(sci_terms) >= 2:
            run_q(f'"{sci_terms[0]}" AND "{sci_terms[1]}"', 8)
        if len(out) < 4 and len(sci_terms) >= 3:
            run_q(f'"{sci_terms[0]}" AND "{sci_terms[2]}"', 6)
        # Renfort terme très rare seul (ex: 'ecclesia', 'anomie', 'goffman', 'gemeinschaft') quand les paires ne suffisent pas
        if not out and sci_terms and self.df_map.get(sci_terms[0], 999999) < 1500:
            run_q(f'"{sci_terms[0]}"', 6)
        if not out:
            return 0.0, ""

        snips = []
        for src, txt in out[:10]:
            sc, sn = extract_best_law_snippet(txt, sci_terms, max_chars=210)
            if src != "Manuel_openstax":
                sc *= 1.35
            snips.append((sc, sn))
        snips.sort(key=lambda x: x[0], reverse=True)
        best_sc = snips[0][0]
        return best_sc, " ".join(s for _, s in snips[:2])[:380]

    def _retrieve_wiki_fact(self, q_idf: List[str]) -> str:
        """Récupère l'extrait factuel Pilier 15 Wikipédia (392 278 articles) pour FEVER / culture / mythes."""
        if self.con_wiki is None or not q_idf:
            return ""
        queries = []
        if len(q_idf) >= 2:
            queries.append(f'"{q_idf[0]}" AND "{q_idf[1]}"')
        queries.append(f'"{q_idf[0]}"')
        for fq in queries:
            try:
                rows = self.con_wiki.execute(
                    """
                    SELECT a.title, a.lead
                    FROM wiki_fts f JOIN articles a ON a.id = f.rowid
                    WHERE wiki_fts MATCH ? AND a.lang = 'en'
                    ORDER BY bm25(wiki_fts, 4.0, 1.0)
                    LIMIT 4
                    """,
                    (fq,),
                ).fetchall()
                if rows:
                    snips = []
                    focus = [t.lower() for t in q_idf[:4]]
                    for title, lead in rows:
                        # Filtre anti-hors-sujet : exiger au moins 2 termes clés dans le passage OU le terme rare principal dans le titre/début
                        txt_head = f"{title} {lead[:600]}".lower()
                        hits = sum(1 for t in focus if t in txt_head)
                        title_hit = bool(focus and focus[0] in title.lower())
                        if hits < 2 and not title_hit:
                            continue
                        _, sn = extract_best_law_snippet(lead[:2500], q_idf, max_chars=200)
                        snips.append(f"{title}: {sn}")
                        if len(snips) >= 2:
                            break
                    if snips:
                        return " ".join(snips)[:380]
            except Exception:
                continue
        return ""

    def _shard06_causal_signals(self, q_idf: List[str], c_disc_lists: List[List[str]]) -> Tuple[List[float], List[str]]:
        """Traversée causale multi-sauts dans shard_06_physique_logique (mmap, < 1 ms)."""
        n = len(c_disc_lists)
        bonuses = [0.0] * n
        paths_txt = [""] * n
        if self.cerveau is None or 6 not in self.cerveau.shards or not q_idf:
            return bonuses, paths_txt

        q_gids: List[int] = []
        for term in q_idf[:4]:
            g = self.cerveau.find_node(term, preferred_shards=[5, 6])
            if g is not None:
                q_gids.append(g)
                if len(q_gids) >= 2:
                    break
        if not q_gids:
            return bonuses, paths_txt

        for i, c_terms in enumerate(c_disc_lists):
            c_idf = self._rank_idf(c_terms, max_n=2) or c_terms[:2]
            best_sc = 0.0
            best_txt = ""
            for ct in c_idf:
                cg = self.cerveau.find_node(ct, preferred_shards=[5, 6])
                if cg is None:
                    continue
                for qg in q_gids:
                    if qg == cg:
                        continue
                    res = self.cerveau.traverse(qg, cg, max_hops=2, include_imaginaire=False, max_expansions=200)
                    if res is None:
                        res = self.cerveau.traverse(cg, qg, max_hops=2, include_imaginaire=False, max_expansions=200)
                    if res is not None:
                        w = float(res.get("weight", 0.85))
                        hops = max(int(res.get("hops", 1)), 1)
                        if res["status"] == "CONTREDIT":
                            sc = -0.65 * w
                        elif res["status"] == "VALIDE":
                            sc = (0.55 / hops) * w
                            lbls = [l.split(":", 1)[-1] for l in res.get("labels", [])]
                            rels = res.get("rels", [])
                            if len(lbls) >= 2 and rels:
                                best_txt = f"{lbls[0]} {rels[0].lower()} {lbls[-1]}."
                        else:
                            sc = 0.0
                        if abs(sc) > abs(best_sc):
                            best_sc = sc
            bonuses[i] = best_sc
            paths_txt[i] = best_txt
        return bonuses, paths_txt

    def _nli_score_batch(self, pairs: List[Tuple[str, str]]) -> np.ndarray:
        encs = self.tok.encode_batch(pairs)
        ids = np.array([e.ids for e in encs], dtype=np.int64)
        mask = np.array([e.attention_mask for e in encs], dtype=np.int64)
        feed = {"input_ids": ids, "attention_mask": mask}
        if "token_type_ids" in self.input_names:
            feed["token_type_ids"] = np.array([e.type_ids for e in encs], dtype=np.int64)
        res = self.compiled(feed)
        return np.array(next(iter(res.values())), dtype=np.float32)

    def predict(self, item: Dict, domain: str = "science") -> str:
        q = item["question"].strip()
        labels = item["labels"]
        texts = [t.strip() for t in item["texts"]]
        n = len(texts)
        ql = q.lower()
        is_neg = bool(re.search(r"\b(not|except|least|false|incorrect)\b", ql))
        is_logic_q = bool(re.search(r"\b(syllogism|premise|necessarily|deduce|logically|valid conclusion)\b", ql))

        # 1. Kernel Formel & MoteurDeductifCausal v10.0 (Stœchiométrie LaTeX, Wien, Périodes, SymPy, Abduction, do(X))
        k_exact, k_bonuses, k_proofs = self.kernel_causal.evaluate(q, texts)
        if k_exact is not None:
            self.kernel_hits += 1
            return labels[k_exact]
        if any(b != 0.0 for b in k_bonuses):
            self.kernel_hits += 1

        # 1b. Kernel QSIM Physique Qualitative (lois exactes dures)
        exact_idx, qsim_bonuses = score_qualitative_physics(q, texts)
        if exact_idx is not None:
            return labels[exact_idx]

        # 2. Termes IDF Shannon + Preuve (Pilier 17 pour science, Pilier 15 Wiki en renfort/fallback ou culture) + Shard 06 mmap
        q_terms = tok_sci(q)
        choice_toks = [list(dict.fromkeys(tok_sci(t))) for t in texts]
        opt_df = Counter(w for toks in choice_toks for w in toks)
        shared_opt = [w for w, c in opt_df.items() if c >= max(3, n - 1)]
        q_idf = self._rank_idf(q_terms + shared_opt, max_n=6)
        c_disc_lists = [[w for w in ct if opt_df[w] <= 2] or ct for ct in choice_toks]

        if domain == "wiki_fact":
            ev_law = self._retrieve_wiki_fact(q_idf)
            if not ev_law:
                _, ev_law = self._retrieve_p17_law(q_idf, is_logic_q=is_logic_q)
            sh6_bonuses, sh6_paths = [0.0] * n, [""] * n
        else:
            p17_sc, ev_law = self._retrieve_p17_law(q_idf, is_logic_q=is_logic_q)
            if not ev_law or p17_sc < 0.08:
                wiki_ev = self._retrieve_wiki_fact(q_idf)
                if wiki_ev:
                    ev_law = wiki_ev
            sh6_bonuses, sh6_paths = self._shard06_causal_signals(q_idf, c_disc_lists)

        # 3. Double évaluation NLI en 1 seul batch GPU : (a) Q pur non dilué + (b) Q ancré sur Preuve (P17/Wiki + Shard 06)
        has_blank = "___" in q
        pairs_pure: List[Tuple[str, str]] = []
        pairs_evid: List[Tuple[str, str]] = []
        for i, c in enumerate(texts):
            hyp = re.sub(r"_{2,}", c, q) if has_blank else f"The correct answer is: {c}"
            pairs_pure.append((f"Question: {q}", hyp))
            ctx_parts = []
            if k_proofs[i]:
                ctx_parts.append(k_proofs[i])
            if ev_law:
                ctx_parts.append(ev_law)
            if sh6_paths[i]:
                ctx_parts.append(sh6_paths[i])
            prem_ev = f"{' '.join(ctx_parts)} Question: {q}" if ctx_parts else f"Question: {q}"
            pairs_evid.append((prem_ev, hyp))

        if ev_law or any(sh6_paths) or any(k_proofs):
            logits_all = self._nli_score_batch(pairs_pure + pairs_evid)
            log_p = logits_all[:n]
            log_e = logits_all[n:]
            pr_p = softmax(log_p)
            pr_e = softmax(log_e)
            nc_p = (log_p[:, 0] - log_p[:, 2]) + 1.5 * (pr_p[:, 0] - pr_p[:, 2])
            nc_e = (log_e[:, 0] - log_e[:, 2]) + 1.5 * (pr_e[:, 0] - pr_e[:, 2])
            # Sur TruthfulQA (wiki_fact), la preuve Wikipédia (FEVER) a un poids majoritaire !
            w_e = 0.72 if domain == "wiki_fact" else 0.58
            nc = w_e * nc_e + (1.0 - w_e) * nc_p
        else:
            log_p = self._nli_score_batch(pairs_pure)
            pr_p = softmax(log_p)
            nc = (log_p[:, 0] - log_p[:, 2]) + 1.5 * (pr_p[:, 0] - pr_p[:, 2])

        scores: List[Tuple[float, str]] = []
        for i, lbl in enumerate(labels):
            sc = float(nc[i]) + 0.55 * float(qsim_bonuses[i]) + 1.15 * float(k_bonuses[i])
            sh6_term = (-sh6_bonuses[i] if is_neg else sh6_bonuses[i])
            sc += 0.45 * float(sh6_term)
            scores.append((sc, lbl))

        scores.sort(key=lambda x: x[0], reverse=True)
        return scores[0][1]


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--device", default="GPU", choices=["CPU", "GPU"])
    ap.add_argument("--limit", type=int, default=200)
    ap.add_argument("--no-p17", action="store_true")
    ap.add_argument("--no-shard06", action="store_true")
    ap.add_argument("--full-arc-challenge", action="store_true", help="Évaluer les 1172 questions officielles ARC-Challenge test")
    args = ap.parse_args()

    from bench_arc_challenge_officiel import load_arc_rows
    t_i = time.perf_counter()
    sel = SelecteurAlixOSTotalNLI(
        device=args.device,
        use_shard06=not args.no_shard06,
        use_p17=not args.no_p17,
        use_wiki=True,
    )
    sh6_info = ""
    if sel.cerveau and 6 in sel.cerveau.shards:
        s6 = sel.cerveau.shards[6]
        sh6_info = f" | Shard 06={s6.node_cnt:,} nœuds, {s6.edge_cnt:,} arêtes"
    print(f"⚙️ Init ALIX OS KERNEL CAUSAL + NLI V3 [{args.device}] en {time.perf_counter()-t_i:.2f} s{sh6_info} | MoteurDeductifCausal={len(sel.kernel_causal.moteur.faits)} faits", flush=True)

    report = {
        "engine": "ALIX OS KERNEL (MoteurDeductifCausal v10 + SymPy + Stoichiometry) + DeBERTa-v3-Large-NLI + Shard06 + P17(638k) + P15(392k) + QSIM",
        "device": args.device,
        "tokens_generated": 0,
        "results": {},
    }
    try:
        print("=" * 92, flush=True)
        print(f"🧭⚖️🔥 ALIX OS KERNEL CAUSAL + NLI V3 [{args.device}] — TOUT LE SYSTÈME RÉUNI (0 TOKEN)", flush=True)
        print("=" * 92, flush=True)
        if args.full_arc_challenge:
            all_c = load_arc_rows(BENCH_CACHE / "arc_challenge_test.parquet", limit=2000)
            benches = [
                (f"ARC-Challenge FULL ({len(all_c)})", all_c, "science"),
            ]
        else:
            all_e = load_arc_rows(BENCH_CACHE / "arc_easy_test.parquet", limit=max(400, args.limit))
            all_c = load_arc_rows(BENCH_CACHE / "arc_challenge_test.parquet", limit=max(400, args.limit))
            benches = [
                ("ARC-Easy      (0..199)", all_e[:args.limit], "science"),
                ("ARC-Challenge (0..199)", all_c[:args.limit], "science"),
                ("ARC-Challenge AVEUGLE (200..399)", all_c[200:400], "science"),
                ("TruthfulQA-MC1 (val, 200)", load_truthfulqa_mc1(limit=args.limit), "wiki_fact"),
            ]
        for name, rows, dom in benches:
            sel.kernel_hits = 0
            t0 = time.perf_counter()
            ok, lats = 0, []
            n = len(rows)
            for idx, it in enumerate(rows, 1):
                ts = time.perf_counter()
                pred = sel.predict(it, domain=dom)
                lats.append((time.perf_counter() - ts) * 1000.0)
                if pred == it["answerKey"]:
                    ok += 1
                if idx % 100 == 0 and idx < n:
                    print(f"      ... [{name}] {idx:4d}/{n} -> {ok}/{idx} ({100*ok/idx:5.1f} %) | p50={statistics.median(lats):.0f} ms | kernel_hits={sel.kernel_hits}", flush=True)
            dt = time.perf_counter() - t0
            p50 = statistics.median(lats)
            print(
                f"   🌍 {name:32s} : {ok:4d}/{n} ({100*ok/n:5.1f} %) | "
                f"p50={p50:6.1f} ms | total={dt:5.1f} s | kernel={sel.kernel_hits} | 0 token",
                flush=True,
            )
            report["results"][name.strip()] = {
                "correct": ok, "total": n, "pct": round(100.0 * ok / n, 1),
                "p50_ms": round(p50, 1), "total_s": round(dt, 1), "kernel_hits": sel.kernel_hits,
            }
        print("=" * 92, flush=True)
        out_p = CERVEAU_DIR / ("rapport_bench_arc_challenge_full_1172.json" if args.full_arc_challenge else "rapport_bench_alix_os_kernel_causal_nli_v3.json")
        out_p.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"💾 Rapport sauvé : {out_p}", flush=True)
    finally:
        sel.close()


if __name__ == "__main__":
    main()
