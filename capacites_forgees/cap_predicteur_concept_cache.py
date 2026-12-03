#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  🔮🧠 PRÉDICTEUR DE CONCEPT CACHÉ (ABDUCTION LATENTE 0-TOKEN — CHRISTIAN DUGUAY)
================================================================================
  Résout le verrou mis à nu sur `ARC-Challenge` :
  Quand la réponse juste repose sur un concept-pont ABSENT de la question et des
  choix (ex: Q='rubbing hands warm heat' -> concept caché ẑ='friction' -> A='dry'),
  ce moteur :
    1. Prédit les top concepts cachés ẑ par convergence d'activation multi-termes
       dans ConceptNet (3,4M arêtes, amorti par degré log(2+deg)) + titres Wikipédia.
    2. Injecte ẑ comme pont causal/encyclopédique (Q + ẑ -> A/B/C/D) pour scorer
       les choix sur leurs termes discriminants (entropie de Shannon) + lois formelles.
  100 % hors-ligne, 0 token, 0 % GPU.
================================================================================
"""

from __future__ import annotations

import math
import re
import sqlite3
import statistics
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, List, Optional, Tuple

THIS_DIR = Path(__file__).resolve().parent
CERVEAU_DIR = THIS_DIR.parent
DB_DIR = Path(r"C:\Alix\Modele_KSIL_Sans_Tokens\shards_cathedrale_v4")
WIKI_DB = DB_DIR / "cathedrale_wikipedia_souveraine.db"
CN_DB = DB_DIR / "cathedrale_conceptnet_mit.db"

for _p in (str(CERVEAU_DIR), str(THIS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from cap_raisonneur_scientifique_qcm_v2 import (
    STOP_EN,
    _check_chemical_equation_balance,
    _check_mass_weight_invariant,
    tok_sci,
)

# Nœuds ultra-génériques ConceptNet qui ne sont jamais de bons concepts-ponts scientifiques
GENERIC_HUBS = {
    "person", "people", "human", "thing", "object", "place", "time", "part", "way", "type",
    "kind", "something", "someone", "world", "life", "state", "form", "group", "number",
    "work", "action", "event", "process", "system", "body", "area", "side", "end", "point",
    "good", "bad", "big", "small", "new", "old", "high", "low", "long", "short", "fast",
    "slow", "hot", "cold", "water", "earth", "use", "make", "get", "go", "see", "know",
}


class PredicteurConceptCache:
    """Moteur d'abduction latente 0-token : prédit le concept caché ẑ puis infère Q + ẑ -> choix."""

    def __init__(self):
        self.con_wiki = sqlite3.connect(str(WIKI_DB)) if WIKI_DB.exists() else None
        self.con_cn = sqlite3.connect(str(CN_DB)) if CN_DB.exists() else None
        self._deg_cache: Dict[str, int] = {}

    def close(self):
        for c in (self.con_wiki, self.con_cn):
            if c is not None:
                c.close()

    def _cn_degree(self, node: str) -> int:
        if node in self._deg_cache:
            return self._deg_cache[node]
        if self.con_cn is None:
            return 10
        row = self.con_cn.execute("SELECT COUNT(*) FROM edges WHERE src = ?", (node,)).fetchone()
        d = int(row[0]) if row else 1
        self._deg_cache[node] = d
        return d

    def predire_concepts_caches(self, q_terms: List[str], top_k: int = 4) -> List[Tuple[str, float]]:
        """
        Abduction pure : trouve les nœuds z ABSENTS de q_terms qui maximisent la
        convergence d'activation pondérée depuis les termes de Q (ConceptNet + Titres Wikipédia).
        """
        q_set = set(q_terms)
        scores: Dict[str, float] = defaultdict(float)
        sources_hit: Dict[str, set] = defaultdict(set)

        # 1. Convergence d'activation dans ConceptNet (3,4M arêtes)
        if self.con_cn is not None:
            for qt in list(dict.fromkeys(q_terms))[:7]:
                # Sortants
                rows_out = self.con_cn.execute(
                    "SELECT rel, dst, weight FROM edges WHERE src = ? AND rel NOT IN ('Antonym','NotCapableOf','NotDesires') LIMIT 80",
                    (qt,),
                ).fetchall()
                for rel, dst, wt in rows_out:
                    z = dst.strip().lower()
                    if not z or " " in z or len(z) < 4 or z in q_set or z in STOP_EN or z in GENERIC_HUBS:
                        continue
                    rel_w = 1.8 if rel in ("Causes", "UsedFor", "CapableOf", "HasProperty", "DefinedAs", "IsA", "PartOf") else 1.0
                    scores[z] += float(wt) * rel_w
                    sources_hit[z].add(qt)

        # 2. Convergence via titres Wikipédia EN (les titres les plus pertinents pour Q sont des concepts cachés !)
        if self.con_wiki is not None and q_terms:
            fq = " OR ".join(f'"{t}"' for t in list(dict.fromkeys(q_terms))[:8])
            try:
                rows = self.con_wiki.execute(
                    """
                    SELECT a.title, bm25(wiki_fts, 10.0, 1.0)
                    FROM wiki_fts f JOIN articles a ON a.id = f.rowid
                    WHERE wiki_fts MATCH ? AND a.lang = 'en'
                    ORDER BY bm25(wiki_fts, 10.0, 1.0)
                    LIMIT 8
                    """,
                    (fq,),
                ).fetchall()
                for idx, (title, _b) in enumerate(rows):
                    t_low = title.strip().lower()
                    if len(t_low) < 3 or len(t_low) > 40 or t_low.startswith("list of "):
                        continue
                    if t_low not in q_set and t_low not in GENERIC_HUBS:
                        scores[t_low] += 3.5 / (1.0 + 0.35 * idx)
                        sources_hit[t_low].add(f"wiki_rank_{idx}")
            except Exception:
                pass

        # Pondération finale : bonus quadratique de convergence (explique >= 2 indices de Q!) / log(2 + degré)
        ranked: List[Tuple[str, float]] = []
        for z, raw_sc in scores.items():
            n_src = len(sources_hit[z])
            if n_src < 1:
                continue
            conv_boost = float(n_src * n_src) if n_src >= 2 else 0.7
            deg = self._cn_degree(z) if " " not in z else 5
            final_sc = (raw_sc * conv_boost) / math.log(3.0 + deg)
            ranked.append((z, round(final_sc, 3)))

        ranked.sort(key=lambda x: x[1], reverse=True)
        return ranked[:top_k]

    def _wiki_article_text(self, title_norm: str) -> str:
        if self.con_wiki is None:
            return ""
        row = self.con_wiki.execute(
            "SELECT lead FROM articles WHERE title_norm = ? AND lang = 'en' LIMIT 1",
            (title_norm,),
        ).fetchone()
        if row:
            return row[0][:4000].lower()
        return ""

    def predict(self, item: Dict) -> Tuple[str, List[Tuple[str, float]]]:
        q = item["question"]
        labels = item["labels"]
        texts = item["texts"]
        is_neg = bool(re.search(r"\b(not|except|least|false|incorrect)\b", q.lower()))

        # 1. Lois formelles dures (chimie + physique masse/poids)
        chem_flags = [_check_chemical_equation_balance(t) for t in texts]
        if any(f is True for f in chem_flags) and any(f is False for f in chem_flags):
            for lbl, flag in zip(labels, chem_flags):
                if (flag is True and not is_neg) or (flag is False and is_neg):
                    return lbl, [("conservation_atomique", 100.0)]
        mw_bonuses = _check_mass_weight_invariant(q, texts)
        if mw_bonuses is not None:
            best_idx = max(mw_bonuses, key=lambda i: mw_bonuses[i])
            return labels[best_idx], [("invariant_masse_gravite", 100.0)]

        # 2. Entropie de Shannon intra-question : isoler contexte Q + termes discriminants
        q_terms = tok_sci(q)
        choice_toks = [list(dict.fromkeys(tok_sci(t))) for t in texts]
        opt_df = Counter(w for toks in choice_toks for w in toks)
        shared_opt = {w for w, c in opt_df.items() if c >= max(3, len(texts) - 1)}
        q_ctx_terms = list(dict.fromkeys(q_terms + list(shared_opt)))

        # 3. PRÉDICTION DES CONCEPTS CACHÉS ẑ (Abduction)
        hidden_concepts = self.predire_concepts_caches(q_ctx_terms, top_k=4)

        # Charger les articles Wikipédia + voisins ConceptNet des concepts cachés prédits ẑ !
        z_texts: List[Tuple[str, float, str]] = []
        z_cn_neighbors: Dict[str, float] = defaultdict(float)
        for z, z_sc in hidden_concepts:
            txt = self._wiki_article_text(z)
            if txt:
                z_texts.append((z, z_sc, txt))
            if self.con_cn is not None and " " not in z:
                rows = self.con_cn.execute(
                    "SELECT rel, dst, weight FROM edges WHERE src = ? LIMIT 80", (z,)
                ).fetchall()
                for rel, dst, wt in rows:
                    sign = -1.2 if rel in ("Antonym", "NotCapableOf", "NotDesires", "NotHasProperty") else 1.0
                    for dt in tok_sci(dst):
                        z_cn_neighbors[dt] += sign * float(wt) * math.log1p(z_sc)

        # 4. Inférence Q + ẑ -> Choix A/B/C/D (via termes discriminants + 2-sauts ConceptNet via ẑ)
        scores: List[Tuple[float, str]] = []
        for idx, (lbl, txt) in enumerate(zip(labels, texts)):
            c_toks = choice_toks[idx]
            c_disc = [w for w in c_toks if opt_df[w] <= 2] or c_toks
            sc = 0.0

            # A. Lien 2-sauts ConceptNet : Q -> ẑ -> c_disc
            for w in c_disc:
                sc += (1.5 / opt_df[w]) * z_cn_neighbors.get(w, 0.0)
                # Bonus direct si ẑ lui-même apparaît dans le choix !
                for z, z_sc in hidden_concepts:
                    if z in txt.lower():
                        sc += 2.0 * math.log1p(z_sc)

            # B. Preuve dans les articles Wikipédia des concepts cachés ẑ (co-occurrence phrastique avec c_disc)
            for z, z_sc, z_txt in z_texts:
                z_w = math.log1p(z_sc)
                occ = sum((1.0 / opt_df[w]) * math.log1p(z_txt.count(w)) for w in c_disc if w in z_txt)
                sc += z_w * occ / max(math.sqrt(len(c_disc)), 1.0)

            if is_neg:
                sc = -sc
            scores.append((sc, lbl))

        scores.sort(key=lambda x: x[0], reverse=True)
        return scores[0][1], hidden_concepts


def main():
    from bench_arc_challenge_officiel import BENCH_CACHE, load_arc_rows

    pred = PredicteurConceptCache()
    try:
        # 1. Démo transparente sur 5 questions classiques d'ARC-Challenge (montrer les concepts cachés prédits!)
        print("=" * 80)
        print("🔮 DÉMO ABDUCTION : CONCEPTS CACHÉS PRÉDITS SUR ARC-CHALLENGE (0 TOKEN)")
        print("=" * 80)
        demo_rows = load_arc_rows(BENCH_CACHE / "arc_challenge_train.parquet", limit=12)
        for it in demo_rows[:5]:
            ans, hids = pred.predict(it)
            ok = "✅" if ans == it["answerKey"] else "❌"
            print(f"  {ok} Q: {it['question'][:90]}...")
            print(f"     Concepts cachés prédits ẑ : {hids} | Prédit={ans} (Attendu={it['answerKey']})")

        # 2. Mesure complète sur les 200 questions officielles ARC-Challenge `test`
        test_rows = load_arc_rows(BENCH_CACHE / "arc_challenge_test.parquet", limit=200)
        t0 = time.perf_counter()
        ok_c, lats = 0, []
        for it in test_rows:
            ts = time.perf_counter()
            ans, _ = pred.predict(it)
            lats.append((time.perf_counter() - ts) * 1000.0)
            if ans == it["answerKey"]:
                ok_c += 1
        print("=" * 80)
        print(f"🌍 ARC-Challenge `test` (200 Q aveugles, 0 token, 0% GPU) : {ok_c}/200 ({100*ok_c/200:.1f} %) | p50={statistics.median(lats):.1f} ms | {time.perf_counter()-t0:.1f} s")

        # 3. Si ARC-Easy est déjà en cache, évaluer aussi dessus!
        easy_pq = BENCH_CACHE / "arc_easy_test.parquet"
        if easy_pq.exists():
            easy_rows = load_arc_rows(easy_pq, limit=200)
            t1 = time.perf_counter()
            ok_e, lats_e = 0, []
            for it in easy_rows:
                ts = time.perf_counter()
                ans, _ = pred.predict(it)
                lats_e.append((time.perf_counter() - ts) * 1000.0)
                if ans == it["answerKey"]:
                    ok_e += 1
            print(f"🌍 ARC-Easy      `test` (200 Q aveugles, 0 token, 0% GPU) : {ok_e}/200 ({100*ok_e/200:.1f} %) | p50={statistics.median(lats_e):.1f} ms | {time.perf_counter()-t1:.1f} s")
        print("=" * 80)
    finally:
        pred.close()


if __name__ == "__main__":
    main()
