#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  📖🔬 RAISONNEUR PILIER 16 — DÉFINITIONS DICTIONNAIRE (LESK) + GRAMMAIRE FR/EN
================================================================================
  Combine les briques demandées par Christian Duguay (0 token, 0 % GPU) :
    1. Désambiguïsation de Lesk (WordNet EN+FR, 117k sens) guidée par POS
       -> élimine les faux sens polysémiques (era->baseball, fold->poker).
    2. Liaisons grammaticales (Groupes Nominaux Soudés EN/FR + Polarité/Négation).
    3. Alignement Définition <-> Définition (Lesk Croisé Q <-> Choix) :
       ex: définition WordNet de 'magnet' contient littéralement 'iron' !
    4. Pilier 15 Wikipédia interrogé sur les Groupes Nominaux Soudés +
       Lois formelles dures (conservation atomique + invariance masse/gravité).
================================================================================
"""

from __future__ import annotations

import math
import re
import sqlite3
import statistics
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Dict, List, Set, Tuple

THIS_DIR = Path(__file__).resolve().parent
CERVEAU_DIR = THIS_DIR.parent
DB_DIR = Path(r"C:\Alix\Modele_KSIL_Sans_Tokens\shards_cathedrale_v4")
WIKI_DB = DB_DIR / "cathedrale_wikipedia_souveraine.db"
CN_DB = DB_DIR / "cathedrale_conceptnet_mit.db"

for _p in (str(CERVEAU_DIR), str(THIS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from pilier16_dictionnaire_grammaire import (
    STOP_GLOSS,
    lesk_disambiguate_sentence,
)
from cap_raisonneur_scientifique_qcm_v2 import (
    STOP_EN,
    _check_chemical_equation_balance,
    _check_mass_weight_invariant,
    tok_sci,
)


class RaisonneurPilier16Lesk:
    """Raisonneur 0-token fondé sur WordNet (Lesk), grammaire des liaisons et Pilier 15 Wikipédia."""

    def __init__(self):
        self.con_wiki = sqlite3.connect(str(WIKI_DB)) if WIKI_DB.exists() else None
        self.con_cn = sqlite3.connect(str(CN_DB)) if CN_DB.exists() else None

    def close(self):
        for c in (self.con_wiki, self.con_cn):
            if c is not None:
                c.close()

    def _retrieve_wiki_by_grammar(self, noun_phrases: List[str], fallback_terms: List[str], limit: int = 8) -> List[Tuple[str, str]]:
        """Interroge Pilier 15 Wikipédia en priorité sur les Groupes Nominaux Soudés (ex: 'Mesozoic era', 'metamorphic rock')."""
        if self.con_wiki is None:
            return []
        docs: List[Tuple[str, str]] = []
        seen: Set[str] = set()

        # 1. Exact / FTS5 sur les Groupes Nominaux Soudés (haute précision, zéro bruit!)
        for np_str in noun_phrases[:5]:
            if len(docs) >= limit:
                break
            row = self.con_wiki.execute(
                "SELECT title, lead FROM articles WHERE title_norm = ? AND lang = 'en' LIMIT 1",
                (np_str,),
            ).fetchone()
            if row and row[0] not in seen:
                seen.add(row[0])
                docs.append((row[0], row[1]))
                continue
            # Essai singulier si pluriel anglais (ex: 'metamorphic rocks' -> 'metamorphic rock')
            if np_str.endswith("s"):
                row2 = self.con_wiki.execute(
                    "SELECT title, lead FROM articles WHERE title_norm = ? AND lang = 'en' LIMIT 1",
                    (np_str[:-1],),
                ).fetchone()
                if row2 and row2[0] not in seen:
                    seen.add(row2[0])
                    docs.append((row2[0], row2[1]))
                    continue
            # FTS5 phrase exacte sur le groupe nominal
            try:
                rows = self.con_wiki.execute(
                    """
                    SELECT a.title, a.lead
                    FROM wiki_fts f JOIN articles a ON a.id = f.rowid
                    WHERE wiki_fts MATCH ? AND a.lang = 'en'
                    ORDER BY bm25(wiki_fts, 15.0, 1.0)
                    LIMIT 2
                    """,
                    (f'"{np_str}"',),
                ).fetchall()
                for t, txt in rows:
                    if t not in seen and not t.lower().startswith("list of "):
                        seen.add(t)
                        docs.append((t, txt))
            except Exception:
                pass

        # 2. Compléter avec BM25 OR sur les noms/verbes scientifiques désambiguïsés
        if len(docs) < limit and fallback_terms:
            fq = " OR ".join(f'"{t}"' for t in list(dict.fromkeys(fallback_terms))[:8])
            try:
                rows = self.con_wiki.execute(
                    """
                    SELECT a.title, a.lead
                    FROM wiki_fts f JOIN articles a ON a.id = f.rowid
                    WHERE wiki_fts MATCH ? AND a.lang = 'en'
                    ORDER BY bm25(wiki_fts, 15.0, 1.0)
                    LIMIT ?
                    """,
                    (fq, limit - len(docs)),
                ).fetchall()
                for t, txt in rows:
                    if t not in seen and not t.lower().startswith("list of "):
                        seen.add(t)
                        docs.append((t, txt))
            except Exception:
                pass
        return docs[:limit]

    def predict(self, item: Dict) -> Tuple[str, Dict]:
        q = item["question"]
        labels = item["labels"]
        texts = item["texts"]
        is_neg = bool(re.search(r"\b(not|except|least|false|incorrect)\b", q.lower()))

        # 1. Lois formelles dures (chimie + physique masse/poids)
        chem_flags = [_check_chemical_equation_balance(t) for t in texts]
        if any(f is True for f in chem_flags) and any(f is False for f in chem_flags):
            for lbl, flag in zip(labels, chem_flags):
                if (flag is True and not is_neg) or (flag is False and is_neg):
                    return lbl, {"mode": "conservation_atomique"}
        mw_bonuses = _check_mass_weight_invariant(q, texts)
        if mw_bonuses is not None:
            best_idx = max(mw_bonuses, key=lambda i: mw_bonuses[i])
            return labels[best_idx], {"mode": "invariant_masse_gravite"}

        # 2. Analyse Grammaticale + Désambiguïsation de Lesk sur la question Q
        lesk_q = lesk_disambiguate_sentence(q, lang="eng")
        q_nps: List[str] = lesk_q["noun_phrases"]
        q_terms = tok_sci(q)
        q_gloss: Set[str] = set(lesk_q["expanded_gloss_terms"]) - STOP_EN - STOP_GLOSS
        q_core: Set[str] = set(q_terms) | q_gloss
        q_antonyms: Set[str] = set(lesk_q["antonyms"])

        # 3. Entropie de Shannon intra-question sur les choix
        choice_toks = [list(dict.fromkeys(tok_sci(t))) for t in texts]
        opt_df = Counter(w for toks in choice_toks for w in toks)
        shared_opt = {w for w, c in opt_df.items() if c >= max(3, len(texts) - 1)}

        # 4. Récupérer les articles Wikipédia guidés par les Groupes Nominaux Soudés
        wiki_docs = self._retrieve_wiki_by_grammar(q_nps, list(dict.fromkeys(q_terms + list(shared_opt))), limit=8)
        wiki_sentences: List[str] = []
        wiki_blob = ""
        for title, txt in wiki_docs:
            chunk = (title + ". " + txt[:3200]).lower()
            wiki_blob += " " + chunk
            for s in re.split(r"(?<=[.!?])\s+", chunk):
                if 20 <= len(s) <= 360:
                    wiki_sentences.append(s)

        # Phrases Wikipédia qui touchent au moins un terme/groupe de Q
        q_anchor_words = list(dict.fromkeys(q_terms))[:8]
        rel_sents = [s for s in wiki_sentences if any(w in s for w in q_anchor_words)][:100]

        scores: List[Tuple[float, str]] = []
        for idx, (lbl, txt) in enumerate(zip(labels, texts)):
            c_toks = choice_toks[idx]
            c_disc = [w for w in c_toks if opt_df[w] <= 2] or c_toks
            c_disc_set = set(c_disc)

            # Désambiguïser le choix C lui-même dans le contexte de Q (Lesk croisé!)
            lesk_c = lesk_disambiguate_sentence(txt, lang="eng")
            c_gloss = set(lesk_c["expanded_gloss_terms"]) - STOP_EN - STOP_GLOSS

            # A. ALIGNEMENT DÉFINITION <-> DÉFINITION (WORDNET LESK PUR, 0 TOKEN!)
            #    1) Terme discriminant du choix présent directement dans la définition désambiguïsée de Q (ex: magnet -> 'iron'!)
            direct_in_q_def = sum(3.5 / opt_df[w] for w in c_disc_set if w in q_gloss)
            #    2) Terme de Q présent dans la définition désambiguïsée du choix (ex: 'crustal' -> 'crust/plate', 'asteroid' -> 'mesozoic')
            q_in_c_def = sum(2.0 for w in set(q_terms) if w in c_gloss)
            #    3) Chevauchement définition <-> définition (Jaccard pondéré sur mots scientifiques rares)
            shared_defs = (q_gloss & c_gloss) - shared_opt
            def_def_overlap = len(shared_defs) / math.sqrt(max(len(c_gloss), 1) * max(len(q_gloss), 1)) * 12.0

            # B. ALIGNEMENT PHRASTIQUE DANS LES ARTICLES WIKIPÉDIA DES GROUPES NOMINAUX SOUDÉS
            sent_sc = 0.0
            for sent in rel_sents:
                hits_c = sum(1.0 / opt_df[w] for w in c_disc_set if w in sent)
                if hits_c > 0:
                    hits_q = sum(1.0 for qw in q_anchor_words if qw in sent)
                    sent_sc += hits_c * (1.0 + 0.4 * hits_q)
            f_wiki_sent = math.log1p(sent_sc) / max(math.sqrt(len(c_disc_set)), 1.0) * 2.2

            # C. RECOUVREMENT SUR LES DÉFINITIONS DES TERMES DU CHOIX DANS WIKIPÉDIA
            f_wiki_doc = (
                sum((1.0 / opt_df[w]) * math.log1p(wiki_blob.count(w)) for w in c_disc_set if w in wiki_blob)
                / max(math.sqrt(len(c_disc_set)), 1.0)
            ) * 1.1 if wiki_blob and c_disc_set else 0.0

            # D. PÉNALITÉ ANTONYME WORDNET (si le choix contredit directement un terme clé sans négation)
            ant_pen = -1.5 * len(c_disc_set & q_antonyms)

            total = direct_in_q_def + q_in_c_def + def_def_overlap + f_wiki_sent + f_wiki_doc + ant_pen
            if is_neg:
                total = -total
            scores.append((total, lbl))

        scores.sort(key=lambda x: x[0], reverse=True)
        return scores[0][1], {"nps": q_nps, "senses": [(s["term"], s["synset"]) for s in lesk_q["senses"][:4]]}


def main():
    from bench_arc_challenge_officiel import BENCH_CACHE, load_arc_rows

    r = RaisonneurPilier16Lesk()
    try:
        # 1. Démo sur les 5 questions qui faisaient baseball/poker/australia tantôt
        print("=" * 80)
        print("📖 DÉMO PILIER 16 (LESK + GRAMMAIRE) SUR LES 5 CAS POLYSÉMIQUES")
        print("=" * 80)
        demo_rows = load_arc_rows(BENCH_CACHE / "arc_challenge_train.parquet", limit=12)
        for it in demo_rows[:5]:
            pred, info = r.predict(it)
            ok = "✅" if pred == it["answerKey"] else "❌"
            print(f"  {ok} Q: {it['question'][:88]}...")
            print(f"     Liaisons GN={info.get('nps')} | Sens Lesk={info.get('senses')} | Prédit={pred} (Attendu={it['answerKey']})")

        # 2. Mesure complète ARC-Challenge test (200 Q aveugles)
        test_c = load_arc_rows(BENCH_CACHE / "arc_challenge_test.parquet", limit=200)
        t0 = time.perf_counter()
        ok_c, lats_c = 0, []
        for it in test_c:
            ts = time.perf_counter()
            pred, _ = r.predict(it)
            lats_c.append((time.perf_counter() - ts) * 1000.0)
            if pred == it["answerKey"]:
                ok_c += 1
        print("=" * 80)
        print(f"🌍 ARC-Challenge `test` (200 Q, Pilier 16 Lesk+Grammaire, 0 token) : {ok_c}/200 ({100*ok_c/200:.1f} %) | p50={statistics.median(lats_c):.1f} ms | {time.perf_counter()-t0:.1f} s")

        # 3. Mesure complète ARC-Easy test (200 Q aveugles)
        test_e = load_arc_rows(BENCH_CACHE / "arc_easy_test.parquet", limit=200)
        t1 = time.perf_counter()
        ok_e, lats_e = 0, []
        for it in test_e:
            ts = time.perf_counter()
            pred, _ = r.predict(it)
            lats_e.append((time.perf_counter() - ts) * 1000.0)
            if pred == it["answerKey"]:
                ok_e += 1
        print(f"🌍 ARC-Easy      `test` (200 Q, Pilier 16 Lesk+Grammaire, 0 token) : {ok_e}/200 ({100*ok_e/200:.1f} %) | p50={statistics.median(lats_e):.1f} ms | {time.perf_counter()-t1:.1f} s")
        print("=" * 80)
    finally:
        r.close()


if __name__ == "__main__":
    main()
