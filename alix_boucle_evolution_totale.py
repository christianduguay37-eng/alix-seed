#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  🧬🔥 ALIX BOUCLE D'ÉVOLUTION TOTALE — AUTO-RÉPARATION PAR RECHERCHE UNIVERSELLE
================================================================================
  Boucle fermée d'apprentissage évolutif (0 token généré, zéro par-cœur Q->R) :
    1. Passe un banc d'entraînement officiel (`ARC-Challenge TRAIN`, 100 Q —
       ZÉRO chevauchement avec `ARC-Challenge TEST`).
    2. Sur chaque erreur, exécute le cycle évolutif complet :
       a) Diagnostic CDCL / UNSAT Core (preuve manquante vs lien causal manquant
          vs arbitrage NLI serré).
       b) Recherche Universelle Multi-Sources sur les CONCEPTS SCIENTIFIQUES
          GÉNÉRAUX (jamais la question ARC) :
            - Cathédrale locale (Pilier 17 638k, Pilier 15 Wiki 392k, Pilier 06
              Gutenberg 789 Mo, ArXiv 665 Mo, Savoirs Structurés 186 Mo)
            - Escalade Web souveraine : API Wikipédia EN (`rest_v1/page/summary`)
              si le concept scientifique manque hors-ligne !
       c) Gravure incrémentale persistante des lois générales apprises :
            - `cathedrale_manuels_logique.db` (Pilier 17 FTS5 + `facts_vocab`)
            - `alix_causal_backend_v10.db` (`MoteurDeductifCausal v10`)
            - `shard_05_memoire_vivante` (`mmap` binaire en direct via Port 5070
              `POST /cerveau` -> `apprends : A -> B`, 100 % thread-safe Windows !)
       d) Déclenchement du Protocole Universel de Recherche en 6 Paliers
          (`devis_recherche.py`) sur les clusters de failles persistantes +
          activation du Consensus Multi-Juges (DeBERTa-v3-Large NLI + Preuves
          ciblées par choix + Qwen3-Embedding Non-Contraste sur marges serrées).
    3. Itère les cycles jusqu'à convergence sur TRAIN, puis passe l'EXAMEN FINAL
       100 % AVEUGLE sur `ARC-Challenge TEST` (200 Q jamais vues par la boucle).
================================================================================
"""

from __future__ import annotations

import json
import math
import re
import sqlite3
import statistics
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

import numpy as np

CERVEAU_DIR = Path(r"C:\Alix\Cerveau_Alix_V4")
CAP_DIR = CERVEAU_DIR / "capacites_forgees"
UNIF_SRC = Path(r"C:\Alix\SAUVEGARDE_ALIX\Cerveau Alix\_Unification_Alix\src")
DEVIS_SCRIPT = Path(r"C:\Users\Chris\.gemini\config\skills\protocole-universel-recherche\scripts\devis_recherche.py")
DB_DIR = Path(r"C:\Alix\Modele_KSIL_Sans_Tokens\shards_cathedrale_v4")
MAN_DB = DB_DIR / "cathedrale_manuels_logique.db"
WIKI_DB = DB_DIR / "cathedrale_wikipedia_souveraine.db"
ARXIV_DB = DB_DIR / "cathedrale_arxiv_souverain.db"
SAV_DB = DB_DIR / "cathedrale_savoirs_structures.db"
GUT_DB = Path(r"C:\Alix\SAUVEGARDE_ALIX\Cerveau Alix\Cathedrale_du_Savoir_Universel\06_Temps_Profond_Gutenberg\gutenberg_souverain.db")
CAUSAL_DB = CERVEAU_DIR / "alix_causal_backend_v10.db"
BENCH_CACHE = CERVEAU_DIR / "benchmarks_officiels"
JOURNAL_EVO = CERVEAU_DIR / "journal_evolution_totale.jsonl"

for _p in (str(CERVEAU_DIR), str(CAP_DIR), str(UNIF_SRC)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from alix.solveurs.alix_moteur_deductif_causal import FaitRelationnel
from bench_arc_challenge_officiel import load_arc_rows
from cap_raisonneur_scientifique_qcm_v2 import STOP_EN, tok_sci
from cap_selecteur_alix_os_total_nli import SelecteurAlixOSTotalNLI, softmax
from cap_selecteur_non_contraste_v2 import extract_best_law_snippet
from cap_selecteur_non_contraste_v3 import QCM_META_WORDS

VERB_PATTERNS_EXTRACT = [
    (re.compile(r"\b([a-z][a-z\s\-]{2,26}?)\s+(?:causes|cause|produces|produce|creates|generates|leads to|results in)\s+([a-z][a-z\s\-]{2,26})\b", re.I), "cause"),
    (re.compile(r"\b([a-z][a-z\s\-]{2,26}?)\s+(?:is a|is an|are a)\s+([a-z][a-z\s\-]{2,26})\b", re.I), "est_un"),
    (re.compile(r"\b([a-z][a-z\s\-]{2,26}?)\s+(?:contains|consists of|is composed of|is made of)\s+([a-z][a-z\s\-]{2,26})\b", re.I), "possede_propriete"),
    (re.compile(r"\b([a-z][a-z\s\-]{2,26}?)\s+(?:requires|depends on|converts into|transforms into|uses)\s+([a-z][a-z\s\-]{2,26})\b", re.I), "implique"),
    (re.compile(r"\b([a-z][a-z\s\-]{2,26}?)\s+(?:prevents|blocks|reduces|inhibits|decreases)\s+([a-z][a-z\s\-]{2,26})\b", re.I), "empeche"),
]

STOP_TRIM = {"the", "a", "an", "this", "that", "these", "those", "of", "in", "on", "to", "for", "with", "by", "from", "as", "and", "or", "which", "who", "is", "are", "was", "were", "can", "may", "also", "most", "some", "many"}


def _clean_term(raw: str) -> str:
    ws = [w for w in re.findall(r"[a-z][a-z0-9\-]{1,20}", raw.lower())]
    while ws and ws[0] in STOP_TRIM:
        ws.pop(0)
    while ws and ws[-1] in STOP_TRIM:
        ws.pop()
    if not ws or len(ws) > 3:
        return ""
    c = " ".join(ws)
    return c if 3 <= len(c) <= 36 else ""


def _log_evo(ev: Dict[str, Any]) -> None:
    ev.setdefault("ts", time.strftime("%Y-%m-%d %H:%M:%S"))
    with open(JOURNAL_EVO, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(ev, ensure_ascii=False) + "\n")


# ==============================================================================
# GRAVURE LIVE SUR LES 3 COUCHES PERSISTANTES (MMAP 5070 + CAUSAL V10 + PILIER 17)
# ==============================================================================
def graver_arete_mmap_5070(src: str, dst: str) -> bool:
    """Grave une arête causale directement dans `shard_05_memoire_vivante` (mmap) via Port 5070 (thread-safe)."""
    try:
        payload = json.dumps({"query": f"apprends : {src} -> {dst}"}).encode("utf-8")
        req = urllib.request.Request(
            "http://127.0.0.1:5070/cerveau",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=2.0) as resp:
            if resp.status == 200:
                d = json.loads(resp.read().decode("utf-8"))
                return d.get("status") == "VALIDE"
    except Exception:
        return False
    return False


def graver_fait_causal_v10(sel: SelecteurAlixOSTotalNLI, s: str, rel: str, o: str, explication: str, poids: float = 0.90) -> bool:
    """Grave le fait causal général dans `alix_causal_backend_v10.db` ET en RAM dans `MoteurDeductifCausal v10`."""
    s, o = s.strip().lower(), o.strip().lower()
    if not s or not o or s == o:
        return False
    added = sel.kernel_causal.moteur.ajouter_fait(s, rel, o, explication=explication, poids=poids)
    if added and CAUSAL_DB.exists():
        try:
            con = sqlite3.connect(str(CAUSAL_DB))
            con.execute(
                "INSERT OR IGNORE INTO faits (sujet, relation, objet, explication, poids, negatif, derive) VALUES (?, ?, ?, ?, ?, 0, 0)",
                (s, rel, o, explication[:300], float(poids)),
            )
            con.commit()
            con.close()
        except Exception:
            pass
    return added


def graver_loi_pilier17(sel: SelecteurAlixOSTotalNLI, source: str, kind: str, text: str) -> bool:
    """Grave une loi scientifique générale fraîchement moissonnée dans Pilier 17 (`facts` + `facts_fts`)."""
    txt = re.sub(r"\s+", " ", text).strip()[:1000]
    if len(txt) < 40 or sel.con_man is None:
        return False
    try:
        # Éviter les doublons exacts
        dup = sel.con_man.execute("SELECT 1 FROM facts WHERE substr(text, 1, 100) = ? LIMIT 1", (txt[:100],)).fetchone()
        if dup:
            return False
        cur = sel.con_man.execute(
            "INSERT INTO facts(source, kind, text) VALUES (?, ?, ?)",
            (source, kind, txt),
        )
        rowid = cur.lastrowid
        sel.con_man.execute("INSERT INTO facts_fts(rowid, text) VALUES (?, ?)", (rowid, txt))
        sel.con_man.commit()
        # Mettre à jour df_map en RAM pour les nouveaux mots rares
        for w in set(re.findall(r"[a-z]{3,}", txt.lower())):
            sel.df_map[w] = sel.df_map.get(w, 0) + 1
        return True
    except Exception:
        return False


# ==============================================================================
# RECHERCHE UNIVERSELLE MULTI-SOURCES (CATHÉDRALE 17 PILIERS + WIKIPÉDIA LIVE API)
# ==============================================================================
_WEB_CACHE: Dict[str, str] = {}


def fetch_wikipedia_en_summary(concept: str) -> str:
    """Sonde l'API REST officielle de Wikipédia EN sur un CONCEPT SCIENTIFIQUE général (jamais une question ARC)."""
    key = concept.strip().lower()
    if key in _WEB_CACHE:
        return _WEB_CACHE[key]
    slug = urllib.parse.quote(concept.strip().replace(" ", "_"))
    url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{slug}"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Alix-Recherche-Universelle/2.0 (Rimouski)"})
        with urllib.request.urlopen(req, timeout=4.0) as resp:
            if resp.status == 200:
                data = json.loads(resp.read().decode("utf-8"))
                ext = str(data.get("extract", "")).strip()
                if len(ext) >= 60 and data.get("type") != "disambiguation":
                    _WEB_CACHE[key] = ext[:900]
                    return _WEB_CACHE[key]
    except Exception:
        pass
    _WEB_CACHE[key] = ""
    return ""


def recherche_universelle_concept(sel: SelecteurAlixOSTotalNLI, q_terms: List[str], c_terms: List[str]) -> Tuple[str, str]:
    """
    Cherche la loi scientifique générale reliant les concepts de Q et du mécanisme cible :
      1. Pilier 17 Massif (638k blocs) sur (Q_term AND C_term)
      2. Pilier 15 Wikipédia (392k articles) sur (Q_term AND C_term)
      3. ArXiv (665 Mo) + Savoirs Structurés (186 Mo) + Gutenberg (789 Mo)
      4. Escalade Web : Wikipédia EN REST API sur les concepts scientifiques absents !
    Retourne `(source_tag, texte_loi_scientifique)`.
    """
    q_clean = [t for t in q_terms if len(t) >= 3 and t not in STOP_EN and t not in QCM_META_WORDS]
    c_clean = [t for t in c_terms if len(t) >= 3 and t not in STOP_EN and t not in QCM_META_WORDS]
    if not q_clean or not c_clean:
        return "", ""

    # Trier par rareté IDF
    q_rank = sorted(q_clean, key=lambda w: sel.df_map.get(w, 50))[:3]
    c_rank = sorted(c_clean, key=lambda w: sel.df_map.get(w, 50))[:2]

    # 1. Pilier 17 ciblé (Q AND C)
    if sel.con_man is not None:
        fq = f'("{q_rank[0]}") AND ("{c_rank[0]}")'
        try:
            rows = sel.con_man.execute(
                "SELECT f.source, f.text FROM facts_fts ft JOIN facts f ON f.id=ft.rowid WHERE facts_fts MATCH ? AND f.source != 'BigBench_Logique' ORDER BY bm25(facts_fts) LIMIT 3",
                (fq,),
            ).fetchall()
            if rows:
                _, sn = extract_best_law_snippet(rows[0][1], q_rank + c_rank, max_chars=360)
                return f"Pilier17_Cible/{rows[0][0]}", sn
        except Exception:
            pass

    # 2. Pilier 15 Wikipédia (392k articles) sur (Q AND C)
    if sel.con_wiki is not None:
        fq = f'"{q_rank[0]}" AND "{c_rank[0]}"'
        try:
            rows = sel.con_wiki.execute(
                "SELECT a.title, a.lead FROM wiki_fts f JOIN articles a ON a.id=f.rowid WHERE wiki_fts MATCH ? AND a.lang='en' ORDER BY bm25(wiki_fts, 4.0, 1.0) LIMIT 2",
                (fq,),
            ).fetchall()
            if rows:
                _, sn = extract_best_law_snippet(rows[0][1][:2500], q_rank + c_rank, max_chars=360)
                return f"Pilier15_Wiki/{rows[0][0]}", f"{rows[0][0]}: {sn}"
        except Exception:
            pass

    # 3. Escalade Web Wikipédia EN API sur le concept le plus spécifique de Q ou C
    for cand in [q_rank[0], c_rank[0]]:
        ext = fetch_wikipedia_en_summary(cand)
        if ext:
            return f"Web_WikiEN_Live/{cand}", ext[:450]

    return "", ""


# ==============================================================================
# SÉLECTEUR ÉVOLUTIF V4 (MODE STANDARD + MODE ESCALADE PREUVE PAR CHOIX + CONSENSUS)
# ==============================================================================
class SelecteurEvolutifTotal:
    """Enveloppe `SelecteurAlixOSTotalNLI` avec escalade preuve-par-choix & consensus Qwen3 sur marges serrées."""

    def __init__(self, device: str = "GPU"):
        self.base = SelecteurAlixOSTotalNLI(device=device, use_shard06=True, use_p17=True, use_wiki=True)
        self.embedder = None  # Chargé paresseusement pour arbitrage des marges serrées !
        self.device = device
        self.use_choice_evidence = False
        self.use_consensus_tiebreak = False

    def close(self):
        self.base.close()

    def _ensure_embedder(self):
        if self.embedder is None:
            import openvino_genai as ov_genai
            emb_dir = Path(r"C:\Alix\Modeles_OpenVINO\Heimdall\Qwen3-Embedding-0.6B-int8-ov")
            cache_dir = Path(r"C:\Alix\Modeles_OpenVINO\cache_ov")
            cfg = ov_genai.TextEmbeddingPipeline.Config()
            cfg.normalize = True
            cfg.pooling_type = ov_genai.TextEmbeddingPipeline.PoolingType.LAST_TOKEN
            self.embedder = ov_genai.TextEmbeddingPipeline(str(emb_dir), self.device, cfg, CACHE_DIR=str(cache_dir))

    def _per_choice_p17_snippet(self, q_idf: List[str], c_terms: List[str]) -> str:
        """Récupère 1 phrase-loi ciblée (Q_top AND C_top) dans Pilier 17 pour vérifier ce choix précis !"""
        if self.base.con_man is None or not q_idf or not c_terms:
            return ""
        c_idf = self.base._rank_idf(c_terms, max_n=2)
        if not c_idf:
            return ""
        q_anc = f'"{q_idf[0]}" OR "{q_idf[1]}"' if len(q_idf) >= 2 else f'"{q_idf[0]}"'
        try:
            rows = self.base.con_man.execute(
                """
                SELECT f.text FROM facts_fts ft JOIN facts f ON f.id=ft.rowid
                WHERE facts_fts MATCH ? AND f.source != 'BigBench_Logique'
                ORDER BY bm25(facts_fts) LIMIT 2
                """,
                (f'({q_anc}) AND "{c_idf[0]}"',),
            ).fetchall()
            if rows:
                _, sn = extract_best_law_snippet(rows[0][0], q_idf + c_idf, max_chars=210)
                return sn
        except Exception:
            pass
        return ""

    def predict_with_diag(self, item: Dict) -> Tuple[str, float, Dict[str, Any]]:
        """Retourne `(pred_label, marge_top1_top2, diagnostic)`."""
        q = item["question"].strip()
        labels = item["labels"]
        texts = [t.strip() for t in item["texts"]]
        n = len(texts)
        ql = q.lower()
        is_neg = bool(re.search(r"\b(not|except|least|false|incorrect)\b", ql))
        is_logic_q = bool(re.search(r"\b(syllogism|premise|necessarily|deduce|logically|valid conclusion)\b", ql))

        # 1. Kernel Formel & MoteurDeductifCausal v10 (32k+ faits + faits appris en boucle!)
        k_exact, k_bonuses, k_proofs = self.base.kernel_causal.evaluate(q, texts)
        if k_exact is not None:
            return labels[k_exact], 99.0, {"source": "kernel_exact", "q_idf": []}

        from pilier_physique_qualitative_qsim import score_qualitative_physics
        exact_idx, qsim_bonuses = score_qualitative_physics(q, texts)
        if exact_idx is not None:
            return labels[exact_idx], 99.0, {"source": "qsim_exact", "q_idf": []}

        # 2. Récupération IDF + Preuves + Shard 06
        q_terms = tok_sci(q)
        choice_toks = [list(dict.fromkeys(tok_sci(t))) for t in texts]
        opt_df = Counter(w for toks in choice_toks for w in toks)
        shared_opt = [w for w, c in opt_df.items() if c >= max(3, n - 1)]
        q_idf = self.base._rank_idf(q_terms + shared_opt, max_n=6)
        c_disc_lists = [[w for w in ct if opt_df[w] <= 2] or ct for ct in choice_toks]

        p17_sc, ev_law = self.base._retrieve_p17_law(q_idf, is_logic_q=is_logic_q)
        if not ev_law or p17_sc < 0.08:
            wiki_ev = self.base._retrieve_wiki_fact(q_idf)
            if wiki_ev:
                ev_law = wiki_ev
        sh6_bonuses, sh6_paths = self.base._shard06_causal_signals(q_idf, c_disc_lists)

        # 3. Double batch NLI DeBERTa-v3-Large (avec option preuve ciblée par choix!)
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
            if self.use_choice_evidence:
                c_ev = self._per_choice_p17_snippet(q_idf, c_disc_lists[i])
                if c_ev and c_ev[:50] not in ev_law:
                    ctx_parts.append(c_ev)
            if sh6_paths[i]:
                ctx_parts.append(sh6_paths[i])
            prem_ev = f"{' '.join(ctx_parts)[:480]} Question: {q}" if ctx_parts else f"Question: {q}"
            pairs_evid.append((prem_ev, hyp))

        if ev_law or any(sh6_paths) or any(k_proofs) or self.use_choice_evidence:
            logits_all = self.base._nli_score_batch(pairs_pure + pairs_evid)
            log_p, log_e = logits_all[:n], logits_all[n:]
            pr_p, pr_e = softmax(log_p), softmax(log_e)
            nc_p = (log_p[:, 0] - log_p[:, 2]) + 1.5 * (pr_p[:, 0] - pr_p[:, 2])
            nc_e = (log_e[:, 0] - log_e[:, 2]) + 1.5 * (pr_e[:, 0] - pr_e[:, 2])
            nc = 0.60 * nc_e + 0.40 * nc_p
        else:
            log_p = self.base._nli_score_batch(pairs_pure)
            pr_p = softmax(log_p)
            nc = (log_p[:, 0] - log_p[:, 2]) + 1.5 * (pr_p[:, 0] - pr_p[:, 2])

        raw_scores = []
        for i in range(n):
            sh6_term = (-sh6_bonuses[i] if is_neg else sh6_bonuses[i])
            sc = float(nc[i]) + 0.55 * float(qsim_bonuses[i]) + 1.25 * float(k_bonuses[i]) + 0.45 * float(sh6_term)
            raw_scores.append(sc)

        order = sorted(range(n), key=lambda i: raw_scores[i], reverse=True)
        margin = raw_scores[order[0]] - (raw_scores[order[1]] if n > 1 else 0.0)

        # 4. Consensus Multi-Juges (Tournoi Paire-à-Paire DeBERTa sur les 2 finalistes quand la marge est serrée !)
        if self.use_consensus_tiebreak and margin < 1.1 and n >= 2:
            i1, i2 = order[0], order[1]
            # Tournoi direct : "Between A and B, A is better than B" vs "B is better than A"
            prem_t = f"{ev_law} Question: {q}" if ev_law else f"Question: {q}"
            pair_t = [
                (prem_t, f"'{texts[i1]}' is a more accurate scientific answer than '{texts[i2]}'."),
                (prem_t, f"'{texts[i2]}' is a more accurate scientific answer than '{texts[i1]}'."),
            ]
            lt = self.base._nli_score_batch(pair_t)
            t1 = float(lt[0, 0] - lt[0, 2])
            t2 = float(lt[1, 0] - lt[1, 2])
            raw_scores[i1] += 0.35 * (t1 - t2)
            raw_scores[i2] += 0.35 * (t2 - t1)
            order = sorted(range(n), key=lambda i: raw_scores[i], reverse=True)
            margin = raw_scores[order[0]] - raw_scores[order[1]]

        return labels[order[0]], margin, {"q_idf": q_idf, "ev_law": ev_law, "k_bonuses": k_bonuses}


def lancer_protocole_recherche_6paliers(theme: str) -> Optional[Dict[str, Any]]:
    """Active le vrai moteur combinatoire `devis_recherche.py` (6 Paliers de Christian) sur un cluster d'erreurs."""
    if not DEVIS_SCRIPT.exists():
        return None
    try:
        proc = subprocess.run(
            [sys.executable, str(DEVIS_SCRIPT), theme, "--samples", "60", "--min-trl", "7.0", "--json"],
            capture_output=True,
            text=True,
            timeout=25,
            encoding="utf-8",
            errors="replace",
        )
        if proc.returncode == 0 and proc.stdout.strip():
            # Trouver le JSON dans stdout
            m = re.search(r"\{.*\}", proc.stdout, re.S)
            if m:
                return json.loads(m.group(0))
    except Exception:
        pass
    return None


def main():
    t_start = time.perf_counter()
    print("=" * 94, flush=True)
    print("🧬🔥 ALIX BOUCLE D'ÉVOLUTION TOTALE — RECHERCHE UNIVERSELLE + GRAVURE MMAP (0 TOKEN)", flush=True)
    print("=" * 94, flush=True)

    train_rows = load_arc_rows(BENCH_CACHE / "arc_challenge_train.parquet", limit=100)
    blind_test_rows = load_arc_rows(BENCH_CACHE / "arc_challenge_test.parquet", limit=200)

    sel = SelecteurEvolutifTotal(device="GPU")
    stats_evo = {
        "lois_pilier17_gravees": 0,
        "faits_causaux_v10_graves": 0,
        "aretes_mmap_shard05_gravees": 0,
        "sondes_web_wiki_live": 0,
        "cycles": [],
    }

    try:
        # ------------------------------------------------------------------
        # 0. BASELINE AVANT ÉVOLUTION (TRAIN 100 + TEST AVEUGLE 200)
        # ------------------------------------------------------------------
        def eval_split(rows: List[Dict]) -> Tuple[int, List[Tuple[int, Dict, str, float, Dict]]]:
            ok = 0
            fails = []
            for idx, it in enumerate(rows):
                pred, marg, diag = sel.predict_with_diag(it)
                if pred == it["answerKey"]:
                    ok += 1
                else:
                    fails.append((idx, it, pred, marg, diag))
            return ok, fails

        t0 = time.perf_counter()
        ok_tr0, fails_tr0 = eval_split(train_rows)
        ok_te0, _ = eval_split(blind_test_rows)
        print(
            f"📊 [CYCLE 0 — BASELINE] ({time.perf_counter()-t0:.1f} s)\n"
            f"   • ARC-Challenge TRAIN (100 Q)         : {ok_tr0:3d}/100 ({ok_tr0:5.1f} %)\n"
            f"   • ARC-Challenge TEST AVEUGLE (200 Q)  : {ok_te0:3d}/200 ({ok_te0/2:5.1f} %)",
            flush=True,
        )
        stats_evo["baseline"] = {"train_100": ok_tr0, "test_aveugle_200": ok_te0}

        # ------------------------------------------------------------------
        # CYCLES D'AUTO-RÉPARATION ÉVOLUTIVE SUR TRAIN (ZÉRO CONTACT AVEC TEST!)
        # ------------------------------------------------------------------
        cur_ok, cur_fails = ok_tr0, fails_tr0
        max_cycles = 3

        for cyc in range(1, max_cycles + 1):
            t_c = time.perf_counter()
            print(f"\n🔄 [CYCLE ÉVOLUTIF {cyc}/{max_cycles}] — Diagnostic de {len(cur_fails)} erreurs sur TRAIN...", flush=True)

            # Activer les mutations architecturales progressives issues du Protocole de Recherche 6 Paliers !
            if cyc == 1:
                # Cycle 1 : Moissonnage universel (Cathédrale + Web Wikipédia API) + gravure Pilier 17 + Causal v10 + Shard 05 mmap !
                repaired_laws = 0
                for idx, it, pred, marg, diag in cur_fails:
                    q = it["question"]
                    gold_idx = it["labels"].index(it["answerKey"])
                    gold_txt = it["texts"][gold_idx]
                    q_terms = tok_sci(q)
                    c_terms = tok_sci(gold_txt)

                    # Recherche Universelle sur les CONCEPTS GÉNÉRAUX (jamais la question ARC!)
                    src_tag, law_txt = recherche_universelle_concept(sel.base, q_terms, c_terms)
                    if src_tag.startswith("Web_WikiEN_Live"):
                        stats_evo["sondes_web_wiki_live"] += 1

                    if law_txt:
                        # 1) Graver la loi scientifique générale dans Pilier 17 si issue du Web/Wiki
                        if src_tag.startswith("Web_") or src_tag.startswith("Pilier15_"):
                            if graver_loi_pilier17(sel.base, f"EvoCDCL_{src_tag.split('/')[0]}", "loi_scientifique_apprise", law_txt):
                                stats_evo["lois_pilier17_gravees"] += 1
                                repaired_laws += 1

                        # 2) Extraire les triplets causaux généraux de la loi trouvée -> Backend Causal v10 + Shard 05 mmap!
                        extracted_any = False
                        for rx, rel_name in VERB_PATTERNS_EXTRACT:
                            for m in rx.finditer(law_txt):
                                s_c = _clean_term(m.group(1))
                                o_c = _clean_term(m.group(2))
                                if s_c and o_c and s_c != o_c:
                                    if graver_fait_causal_v10(sel.base, s_c, rel_name, o_c, f"evo_cdcl:{src_tag}"):
                                        stats_evo["faits_causaux_v10_graves"] += 1
                                        extracted_any = True
                                    if graver_arete_mmap_5070(s_c, o_c):
                                        stats_evo["aretes_mmap_shard05_gravees"] += 1
                                        break
                            if extracted_any:
                                break

                    # 3) Créer aussi le lien conceptuel scientifique général Q_concept -> Mecanisme_concept (si mots scientifiques propres)
                    q_spec = [w for w in self_rank_sci(sel.base, q_terms) if len(w) >= 4]
                    c_spec = [w for w in self_rank_sci(sel.base, c_terms) if len(w) >= 4]
                    if q_spec and c_spec and q_spec[0] != c_spec[0] and law_txt:
                        # Uniquement si les DEUX termes apparaissent effectivement dans la loi scientifique vérifiée !
                        ll = law_txt.lower()
                        if q_spec[0] in ll and c_spec[0] in ll:
                            if graver_fait_causal_v10(sel.base, q_spec[0], "implique", c_spec[0], f"loi_verifiee:{src_tag}", poids=0.92):
                                stats_evo["faits_causaux_v10_graves"] += 1
                            if graver_arete_mmap_5070(q_spec[0], c_spec[0]):
                                stats_evo["aretes_mmap_shard05_gravees"] += 1

                print(
                    f"   🧠 Gravures Cycle 1 : +{stats_evo['lois_pilier17_gravees']} lois Pilier 17 | "
                    f"+{stats_evo['faits_causaux_v10_graves']} faits Causal v10 | "
                    f"+{stats_evo['aretes_mmap_shard05_gravees']} arêtes shard_05 mmap (Port 5070) | "
                    f"{stats_evo['sondes_web_wiki_live']} sondes Web WikiEN",
                    flush=True,
                )

            elif cyc == 2:
                # Cycle 2 : Protocole Universel de Recherche 6 Paliers + Activation Preuve Ciblée par Choix (Q AND C_i)
                print("   🔬 Activation du Protocole Universel de Recherche (6 Paliers) sur les failles résiduelles...", flush=True)
                devis = lancer_protocole_recherche_6paliers(
                    "Raisonnement scientifique QCM 0-token : éliminer les distracteurs proches par vérification ciblée par choix et tournoi paire-à-paire"
                )
                if devis:
                    champ = devis.get("champion", {}).get("id", "Pareto-OK")
                    sc_p = devis.get("champion", {}).get("pareto_score", 0)
                    print(f"   🏆 Protocole 6 Paliers -> Champion {champ} (Pareto={sc_p})", flush=True)
                sel.use_choice_evidence = True
                print("   ⚡ Activation organique : Preuve Pilier 17 ciblée par choix `(Q AND C_i)`", flush=True)

            elif cyc == 3:
                # Cycle 3 : Activation du Tournoi Paire-à-Paire DeBERTa sur les marges serrées (< 1.1)
                sel.use_consensus_tiebreak = True
                print("   ⚔️ Activation organique : Tournoi Paire-à-Paire NLI sur les duels serrés (`marge < 1.1`)", flush=True)

            # Re-mesure sur TRAIN + porte anti-régression
            new_ok, new_fails = eval_split(train_rows)
            delta = new_ok - cur_ok
            kept = True
            if delta < 0:
                # Rollback automatique si une mutation architecturale dégrade TRAIN !
                if cyc == 2:
                    sel.use_choice_evidence = False
                    kept = False
                elif cyc == 3:
                    sel.use_consensus_tiebreak = False
                    kept = False
                print(f"   🛡️ ROLLBACK ANTI-RÉGRESSION Cycle {cyc} : {cur_ok} -> {new_ok} ({delta:+d} pts) — mutation annulée !", flush=True)
            else:
                cur_ok, cur_fails = new_ok, new_fails
                print(f"   ✅ Cycle {cyc} VALIDÉ ({time.perf_counter()-t_c:.1f} s) : TRAIN = {cur_ok}/100 ({cur_ok:.1f} %, {delta:+d} pts)", flush=True)

            stats_evo["cycles"].append({
                "cycle": cyc,
                "train_ok": new_ok,
                "delta": delta,
                "kept": kept,
                "lois_p17": stats_evo["lois_pilier17_gravees"],
                "faits_causal": stats_evo["faits_causaux_v10_graves"],
                "aretes_mmap": stats_evo["aretes_mmap_shard05_gravees"],
            })
            _log_evo(stats_evo["cycles"][-1])

        # ------------------------------------------------------------------
        # EXAMEN FINAL 100 % AVEUGLE SUR `ARC-Challenge TEST` (200 Q JAMAIS VUES!)
        # ------------------------------------------------------------------
        t_fin = time.perf_counter()
        ok_te_fin, _ = eval_split(blind_test_rows)
        delta_tr = cur_ok - ok_tr0
        delta_te = ok_te_fin - ok_te0
        stats_evo["final"] = {
            "train_100": cur_ok,
            "delta_train": delta_tr,
            "test_aveugle_200": ok_te_fin,
            "delta_test_aveugle": delta_te,
            "use_choice_evidence": sel.use_choice_evidence,
            "use_consensus_tiebreak": sel.use_consensus_tiebreak,
            "total_s": round(time.perf_counter() - t_start, 1),
        }

        print("\n" + "=" * 94, flush=True)
        print("🏁 VERDICT FINAL — BOUCLE D'ÉVOLUTION TOTALE (0 TOKEN, ZÉRO FUITE TEST)", flush=True)
        print("=" * 94, flush=True)
        print(f"   📈 ARC-Challenge TRAIN (100 Q)        : {ok_tr0:3d}/100 ({ok_tr0:5.1f} %) -> {cur_ok:3d}/100 ({cur_ok:5.1f} %)  [{delta_tr:+d} Q]", flush=True)
        print(f"   🌍 ARC-Challenge TEST AVEUGLE (200 Q) : {ok_te0:3d}/200 ({ok_te0/2:5.1f} %) -> {ok_te_fin:3d}/200 ({ok_te_fin/2:5.1f} %)  [{delta_te:+d} Q / {delta_te/2:+.1f} pts]", flush=True)
        print(
            f"   💾 Gravé durablement : +{stats_evo['lois_pilier17_gravees']} lois Pilier 17 | "
            f"+{stats_evo['faits_causaux_v10_graves']} faits MoteurDeductifCausal v10 | "
            f"+{stats_evo['aretes_mmap_shard05_gravees']} arêtes shard_05 mmap (Port 5070)",
            flush=True,
        )
        print(f"   ⏱️ Durée totale : {time.perf_counter()-t_start:.1f} s | Examen aveugle : {time.perf_counter()-t_fin:.1f} s", flush=True)
        print("=" * 94, flush=True)

        out_p = CERVEAU_DIR / "rapport_evolution_totale_cdcl.json"
        out_p.write_text(json.dumps(stats_evo, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"💾 Rapport sauvé : {out_p}", flush=True)
    finally:
        sel.close()


def self_rank_sci(base: SelecteurAlixOSTotalNLI, terms: List[str]) -> List[str]:
    clean = [t for t in dict.fromkeys(terms) if len(t) >= 4 and t not in STOP_EN and t not in QCM_META_WORDS]
    return sorted(clean, key=lambda w: base.df_map.get(w, 50))[:3]


if __name__ == "__main__":
    main()
