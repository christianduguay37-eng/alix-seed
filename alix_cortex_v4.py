#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  🧠⚡ ALIX CORTEX UNIFIÉ v4.0 — BOUCLE COGNITIVE COMPLÈTE (0 TOKEN PAR DÉFAUT)
================================================================================
  Branche le Vrai Cerveau d'Alix (`C:\Alix\Cerveau_Alix_V4`, 4,42M nœuds / 8,85M arêtes)
  sur :
    1. Détection d'intention en français libre (question, lien A->B, apprendre, corriger)
    2. Les Oracles déterministes du Kernel Alix (`calc:`, `causal:`, `lmh:`, `matiere:`, `pantheon:`, `recherche:`)
    3. Traversée Cross-Shard 64-bit + Myélinisation 1-shot + TMS O(k) persistant
    4. Garde-fous physiques : Tier 1 Immuable (`shard_00`) + Sanctuaire Étanche (`shard_99`)
    5. Repli FTS5 profond (Cathédrale + ArXiv) + Voix structurée d'Alix (0 token)

  Usage CLI :
    python alix_cortex_v4.py "Qui est Christian Duguay ?"
    python alix_cortex_v4.py "Lien entre Memoire_Alix_Active et Accord Feminin Strict"
    python alix_cortex_v4.py "calc: 25 * 48 + 12"
    python alix_cortex_v4.py "apprends : Energie_Solaire -> Electricite_Propre"
    python alix_cortex_v4.py --repl
================================================================================
"""

from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
import time
import unicodedata
from pathlib import Path
from typing import Dict, List, Optional, Tuple

THIS_DIR = Path(__file__).resolve().parent
KSIL_DIR = Path(r"C:\Alix\Modele_KSIL_Sans_Tokens")
DB_DIR = KSIL_DIR / "shards_cathedrale_v4"
for p in (str(THIS_DIR), str(KSIL_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from cerveau_v4_engine import (
    AlixCerveauV4,
    REL_CAUSE,
    REL_EGAL_A,
    REL_IMPLIQUE,
    REL_NAMES,
    norm_key,
    unpack_gid,
)
from alix_kernel_cortex_bridge import (
    GENERIC_CONCEPT_BLOCKLIST,
    LEXIQUE_FR_EN,
    detect_ungrounded_entity_or_future,
    normaliser_requete_quebecois,
    query_cathedrale_fts5_smart,
    query_conceptnet_bidirectional,
    query_demon_connectome_5070,
    query_dictionnaire_pilier16,
    query_invariants_pilier2,
    query_manuels_pilier17,
    query_wikipedia_pilier15,
    resolve_tier1_fuzzy,
    traverse_with_common_hub,
    try_live_python_ast,
    try_lmh_general_modal,
    try_solve_natural_logic,
    try_solve_natural_math,
)

if sys.platform.startswith("win"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

STOPWORDS_FR = {
    "le", "la", "les", "un", "une", "des", "de", "du", "d", "l", "au", "aux",
    "et", "ou", "en", "dans", "sur", "sous", "pour", "par", "avec", "sans",
    "est", "sont", "c", "ce", "ca", "ça", "qui", "que", "quoi", "quel", "quelle",
    "quels", "quelles", "comment", "pourquoi", "quand", "ou", "où", "moi", "toi",
    "je", "tu", "il", "elle", "nous", "vous", "ils", "elles", "mon", "ton", "son",
    "parle", "parle-moi", "dis", "dis-moi", "dit", "explique", "montre", "donne", "trouve", "cherche",
    "lien", "entre", "vers", "mene", "mène", "implique", "cause", "contredit",
    "bonjour", "salut", "stp", "svp", "merci", "peux", "veux", "fait",
    "estce", "y", "a", "t", "il", "deja", "déjà", "bien", "tres", "très", "plus",
    "cest", "font", "vaut", "combien", "rapport", "voisins", "formule", "actuel",
    "nos", "vos", "ses", "leurs", "pres", "près", "rapprochee", "rapproche",
}

# Petit dictionnaire d'alias FR -> EN pour pont immédiat vers ConceptNet (extensible à chaud)
BUILTIN_ALIASES: Dict[str, str] = {
    "eau": "water",
    "glace": "ice",
    "secheresse": "drought",
    "feu": "fire",
    "gravite": "gravity",
    "graviter": "gravity",
    "physique": "physics",
    "mathematiques": "mathematics",
    "quantique": "quantum",
    "biologie": "biology",
    "chimie": "chemistry",
    "fusion": "fusion",
    "energie": "energy",
    "soleil": "sun",
    "pluie": "rain",
    "arbre": "tree",
    "humain": "human",
    "cerveau": "brain",
    "intelligence artificielle": "artificial intelligence",
    "ordinateur": "computer",
    "logique": "logic",
    "thermodynamique": "thermodynamics",
    "neurologie": "neurology",
    "photosynthese": "photosynthesis",
    "japon": "japan",
    "mercure": "mercury",
    "christian": "Christian Duguay",
    "kairos": "KAIROS V6",
    "memoire active": "Memoire_Alix_Active",
    "ksil": "ALIX KSIL OS",
}


def _strip_accents(s: str) -> str:
    n = unicodedata.normalize("NFKD", s)
    return "".join(c for c in n if not unicodedata.combining(c))


class AlixCortexV4:
    """Boucle cognitive unifiée d'Alix : Cerveau mmap v4 + Oracles Kernel + FTS5 + Voix."""

    def __init__(self, brain_dir: Path | str = r"C:\Alix\Cerveau_Alix_V4", enable_npu: bool = False):
        self.brain_dir = Path(brain_dir)
        self.cerveau = AlixCerveauV4(self.brain_dir)
        self.enable_npu = enable_npu
        self._heimdall_enc = None
        self._npu_vocab: Optional[List[str]] = None
        self._npu_vecs = None
        self.alias_path = self.brain_dir / "alias_cortex_v4.json"
        self.aliases: Dict[str, str] = dict(BUILTIN_ALIASES)
        if self.alias_path.exists():
            try:
                self.aliases.update(json.loads(self.alias_path.read_text(encoding="utf-8")))
            except Exception:
                pass

    def _escalade_heimdall_npu(self, term: str) -> Optional[Tuple[str, float]]:
        """Escalade paresseuse vers Heimdall OpenVINO NPU + myélinisation 1-shot de l'alias."""
        if not self.enable_npu or len(term.strip()) < 3:
            return None
        try:
            import numpy as np
            if self._npu_vocab is None:
                cache_npz = DB_DIR / "cn_npu_vocab.npz"
                if not cache_npz.exists():
                    return None
                npz = np.load(str(cache_npz), allow_pickle=False)
                self._npu_vocab = npz["vocab"].tolist()
                self._npu_vecs = npz["vecs"]
            if self._heimdall_enc is None:
                from ksil_borne_heimdall import HeimdallBoundaryEncoder
                self._heimdall_enc = HeimdallBoundaryEncoder(anchors={})
            if not getattr(self._heimdall_enc, "heimdall", None):
                return None
            q_vec = np.array(self._heimdall_enc.heimdall.encoder_256d(term), dtype=np.float32)
            sims = self._npu_vecs @ q_vec
            idx = int(np.argmax(sims))
            best_sc = float(sims[idx])
            # Garde-fou strict anti-faux pont (>= 0.78 en cosinus 256d)
            if best_sc >= 0.78:
                best_lbl = self._npu_vocab[idx]
                # Myélinisation 1-shot dans alias_cortex_v4.json (prochain appel = < 30 µs CPU)
                self.aliases[norm_key(term)] = best_lbl
                self._save_aliases()
                return best_lbl, round(best_sc, 3)
        except Exception:
            return None
        return None

    def close(self):
        self.cerveau.close()

    def _save_aliases(self):
        self.alias_path.write_text(json.dumps(self.aliases, indent=2, ensure_ascii=False), encoding="utf-8")

    # --------------------------------------------------------------------------
    # RÉSOLUTION DE CONCEPTS DANS LE GRAPHE MMAP (O(1) + N-GRAMS + ALIAS)
    # --------------------------------------------------------------------------
    def resolve_concept(self, phrase: str, include_imaginaire: bool = False) -> Optional[Tuple[int, str]]:
        raw = phrase.strip(" ?.!,:;«»\"'")
        if not raw:
            return None

        # 1. Alias canonique prioritaire (évite les faux homonymes FR/EN ex: "eau" = rivière anglaise)
        nk = norm_key(raw)
        if nk in self.aliases:
            gid = self.cerveau.find_node(self.aliases[nk], include_imaginaire=include_imaginaire)
            if gid is not None:
                return gid, self.cerveau.get_label(gid)

        # 2. Match exact direct dans le cerveau mmap (O(1))
        gid = self.cerveau.find_node(raw, include_imaginaire=include_imaginaire)
        if gid is not None:
            return gid, self.cerveau.get_label(gid)

        # 3. Essai avec underscores (notes Obsidian / identifiants)
        underscored = re.sub(r"\s+", "_", raw)
        if underscored != raw:
            gid = self.cerveau.find_node(underscored, include_imaginaire=include_imaginaire)
            if gid is not None:
                return gid, self.cerveau.get_label(gid)

        # 4. Escalade paresseuse Heimdall NPU multilingue (uniquement sur mot-clé simple hors stopwords)
        if self.enable_npu and len(raw.split()) == 1 and _strip_accents(raw.lower()) not in STOPWORDS_FR:
            npu_hit = self._escalade_heimdall_npu(raw)
            if npu_hit is not None:
                best_lbl, _sc = npu_hit
                gid = self.cerveau.find_node(best_lbl, include_imaginaire=include_imaginaire)
                if gid is not None:
                    return gid, self.cerveau.get_label(gid)

        return None

    def extract_concepts_from_text(self, text: str, include_imaginaire: bool = False) -> List[Tuple[int, str]]:
        """Extrait les concepts ancrés dans le cerveau mmap par fenêtres glissantes 4->1 mots."""
        cleaned = re.sub(r"[?!.,;«»\"()]+", " ", text)
        tokens = [t for t in cleaned.split() if t]
        found: List[Tuple[int, str]] = []
        seen_gids = set()

        # Priorité aux tokens techniques (contenant `:` ou `_` comme `py:cerveau_v4_engine` ou `arxiv_cat:quant-ph`)
        for tok in tokens:
            if ":" in tok or "_" in tok:
                hit = self.resolve_concept(tok, include_imaginaire=include_imaginaire)
                if hit and hit[0] not in seen_gids:
                    seen_gids.add(hit[0])
                    found.append(hit)

        # Fenêtres glissantes de 4 mots jusqu'à 1 mot
        i = 0
        while i < len(tokens):
            matched = False
            for win in (4, 3, 2, 1):
                if i + win > len(tokens):
                    continue
                seg = " ".join(tokens[i : i + win])
                low_seg = _strip_accents(seg.lower())
                if low_seg in GENERIC_CONCEPT_BLOCKLIST:
                    continue
                if win == 1 and (low_seg in STOPWORDS_FR or len(low_seg) < 3):
                    continue
                hit = self.resolve_concept(seg, include_imaginaire=include_imaginaire)
                if hit and hit[0] not in seen_gids:
                    seen_gids.add(hit[0])
                    found.append(hit)
                    i += win
                    matched = True
                    break
            if not matched:
                i += 1
        return found

    # --------------------------------------------------------------------------
    # REPLI FTS5 PROFOND (CATHÉDRALE + ARXIV, JAMAIS IMAGINAIRE PAR DÉFAUT)
    # --------------------------------------------------------------------------
    def _fts5_fallback(self, query: str, limit: int = 3) -> List[Dict]:
        words = [
            re.sub(r"[^a-zA-Z0-9_]", "", _strip_accents(w.lower()))
            for w in query.split()
        ]
        terms = [w for w in words if len(w) >= 4 and w not in STOPWORDS_FR][:4]
        if not terms:
            return []
        # Essayer d'abord AND strict, puis repli sur les 2 termes les plus longs si 0 hit
        fts_queries = [" AND ".join(f'"{t}"' for t in terms)]
        if len(terms) >= 3:
            top2 = sorted(terms, key=len, reverse=True)[:2]
            fts_queries.append(" AND ".join(f'"{t}"' for t in top2))
        results: List[Dict] = []

        for fts_q in fts_queries:
            if results:
                break
            # 1. Savoirs Structurés (11 Piliers)
            sav_db = DB_DIR / "cathedrale_savoirs_structures.db"
            if sav_db.exists():
                try:
                    con = sqlite3.connect(sav_db)
                    rows = con.execute(
                        "SELECT pilier, source, substr(contenu, 1, 180) FROM savoirs WHERE savoirs MATCH ? LIMIT ?",
                        (fts_q, limit),
                    ).fetchall()
                    con.close()
                    for pil, src, txt in rows:
                        results.append({"source": f"Cathedrale/{pil}", "ref": src, "extrait": txt.replace("\n", " ")})
                except Exception:
                    pass

            # 2. ArXiv Souverain (3,21 M articles)
            if len(results) < limit:
                arx_db = DB_DIR / "cathedrale_arxiv_souverain.db"
                if arx_db.exists():
                    try:
                        con = sqlite3.connect(arx_db)
                        rows = con.execute(
                            "SELECT arxiv_id, categories, title FROM arxiv WHERE arxiv MATCH ? LIMIT ?",
                            (fts_q, limit - len(results)),
                        ).fetchall()
                        con.close()
                        for aid, cats, title in rows:
                            results.append({"source": f"ArXiv/{cats}", "ref": aid, "extrait": title.replace("\n", " ")})
                    except Exception:
                        pass
        return results

    # --------------------------------------------------------------------------
    # POINT D'ENTRÉE PRINCIPAL : PENSER ET RÉPONDRE (0 TOKEN)
    # --------------------------------------------------------------------------
    def ask(self, raw_query: str, include_imaginaire: bool = False) -> Dict:
        t0 = time.perf_counter()
        q = raw_query.strip()
        low = _strip_accents(q.lower())

        # 1. APPRENTISSAGE LIVE TIER 2 ("apprends : A -> B" ou "retiens : A -> B")
        m_learn = re.match(r"^(?:apprends|retiens|memorise|grave)\s*:?\s*(.+?)\s*(?:->|=>|implique|cause)\s*(.+)$", q, re.IGNORECASE)
        if m_learn:
            src_s, dst_s = m_learn.group(1).strip(), m_learn.group(2).strip()
            r = self.cerveau.learn_fact_live(src_s, REL_IMPLIQUE, dst_s, weight=0.95)
            ms = round((time.perf_counter() - t0) * 1e3, 2)
            return {
                "mode": "APPRENTISSAGE_TIER2",
                "status": "VALIDE",
                "elapsed_ms": ms,
                "tokens_used": 0,
                "answer": f"C'est gravé dans ma mémoire vivante (Tier 2, {r['elapsed_us']} µs) : `{src_s}` --[IMPLIQUE]--> `{dst_s}`.",
                "raw": r,
            }

        # 2. RÉTRACTATION / CORRECTION TMS ("retracte : A -> B", "corrige : A -> B", "contredis : A -> B")
        m_ret = re.match(r"^(?:retracte|corrige|contredis|faux)\s*:?\s*(.+?)\s*(?:->|=>|implique|cause)\s*(.+)$", q, re.IGNORECASE)
        if m_ret:
            src_s, dst_s = m_ret.group(1).strip(), m_ret.group(2).strip()
            h_src = self.resolve_concept(src_s, include_imaginaire=include_imaginaire)
            h_dst = self.resolve_concept(dst_s, include_imaginaire=include_imaginaire)
            if not h_src or not h_dst:
                return {
                    "mode": "TMS_RETRACT",
                    "status": "INCONNU",
                    "elapsed_ms": round((time.perf_counter() - t0) * 1e3, 2),
                    "tokens_used": 0,
                    "answer": f"Je ne trouve pas ces deux concepts dans le graphe (`{src_s}` / `{dst_s}`).",
                }
            res = self.cerveau.contradict_tms(h_src[0], h_dst[0])
            ms = round((time.perf_counter() - t0) * 1e3, 2)
            if res.get("status") == "BLOQUE_TIER1_IMMUABLE":
                return {
                    "mode": "TMS_RETRACT",
                    "status": "BLOQUE_TIER1_IMMUABLE",
                    "elapsed_ms": ms,
                    "tokens_used": 0,
                    "answer": f"🛡️ Refus physique : `{h_src[1]}` est gravé en Tier 1 immuable (`{res['shard']}`), je ne peux pas le rétracter ({res['elapsed_us']} µs).",
                    "raw": res,
                }
            return {
                "mode": "TMS_RETRACT",
                "status": "INVALIDATED_OK",
                "elapsed_ms": ms,
                "tokens_used": 0,
                "answer": f"⚡ Rétractation TMS exécutée en {res['elapsed_us']} µs (`0` arête scannée) : {res['invalidated_count']} raccourci(s) dépendant(s) purgé(s).",
                "raw": res,
            }

        # 3. ORACLES KERNEL DÉTERMINISTES (préfixes explicites ou calcul mathématique pur)
        is_pure_math = bool(re.match(r"^[0-9\s+\-*/().,^%]+$", q)) and any(op in q for op in "+-*/^")
        kernel_q = f"calc: {q}" if is_pure_math else q
        if any(kernel_q.lower().startswith(pref) for pref in ("calc:", "lmh:", "causal:", "matiere:", "pantheon:", "recherche:")):
            try:
                from ksil_kernel_bridge import dispatch_kernel_engine
                kres = dispatch_kernel_engine(kernel_q)
                if kres is not None:
                    # Fallback LMH modal standard si le décodeur québécois strict rejette
                    if kernel_q.lower().startswith("lmh:") and kres.get("status") != "VALIDE":
                        lmh_fb = try_lmh_general_modal(kernel_q.split(":", 1)[1].strip())
                        if lmh_fb is not None:
                            kres = lmh_fb
                    ms = round((time.perf_counter() - t0) * 1e3, 2)
                    return {
                        "mode": f"ORACLE_{kres['domain']}",
                        "status": kres["status"],
                        "elapsed_ms": ms,
                        "tokens_used": 0,
                        "answer": f"⚙️ [{kres['domain']}] {kres['status']} ({kres['elapsed_ms']} ms) : {kres['detail']}",
                        "raw": kres,
                    }
            except Exception as exc:
                return {
                    "mode": "ORACLE_ERREUR",
                    "status": "ERREUR",
                    "elapsed_ms": round((time.perf_counter() - t0) * 1e3, 2),
                    "tokens_used": 0,
                    "answer": f"Erreur Oracle Kernel : {exc}",
                }

        # 3.05 BUS UNIFIÉ TOTAL (22 solveurs Kernel : Hadès SMT/DPLL(T), Stœchiométrie, LMH v2/v3, Causal v10 32k, Gutenberg P06, Audit)
        try:
            from alix_bus_unifie_total import get_bus_unifie
            bus_res = get_bus_unifie().dispatch_solveur(q)
            if bus_res is not None:
                return bus_res
        except Exception:
            pass

        # 3.1 NORMALISATION QUÉBÉCOISE (NormaliseurQuebecois du Kernel) pour requêtes libres
        q_norm = normaliser_requete_quebecois(q)
        low_norm = _strip_accents(q_norm.lower())

        # 3.2 GARDE-FOU ANTI-HALLUCINATION SUR ENTITÉS FICTIVES / ANNÉES FUTURES
        ungrounded_reason = detect_ungrounded_entity_or_future(self.cerveau, q)
        if ungrounded_reason is not None:
            ms = round((time.perf_counter() - t0) * 1e3, 2)
            return {
                "mode": "HORS_GRAPHE",
                "status": "INCONNU",
                "elapsed_ms": ms,
                "tokens_used": 0,
                "answer": f"🛡️ Abstention souveraine (0 hallucination) : {ungrounded_reason}.",
            }

        # 3.3 ROUTEUR MATHÉMATIQUE & ALGÉBRIQUE EN FRANÇAIS LIBRE (SYMPY + KERNEL)
        math_res = try_solve_natural_math(q_norm)
        if math_res is not None:
            return math_res

        # 3.4 ROUTEUR LOGIQUE FORMELLE, SYLLOGISMES & CAUSALITÉ (POSÉIDON + SYMPY)
        logic_res = try_solve_natural_logic(q_norm)
        if logic_res is not None:
            return logic_res

        # 4. TRAVERSÉE MULTI-SAUTS EXPLICITE OU FORMULATION NATURELLE ("lien/rapport entre A et B", "pourquoi A est liée à B")
        m_link = re.match(
            r"^(?:lien\s+entre|chemin\s+entre|relie|quel\s+rapport(?:\s+y\s+a-t-il)?\s+entre|relation\s+entre)\s+(.+?)\s+(?:et|a|à|vers|avec)\s+(.+?)[\?\.\s]*$",
            q_norm,
            re.IGNORECASE,
        )
        m_link_why = re.match(
            r"^pourquoi\s+(?:la|le|l'|les)?\s*(.+?)\s+est\s+li[ée]e?\s+[àa]\s+(?:la|le|l'|les)?\s*(.+?)[\?\.\s]*$",
            q_norm,
            re.IGNORECASE,
        )
        explicit_link = bool(m_link or m_link_why)
        concepts: List[Tuple[int, str]] = []
        if m_link or m_link_why:
            mm = m_link or m_link_why
            seg1 = re.sub(r"^(?:(?:le|la|les|un|une|des)\s+|l['’]\s*)", "", mm.group(1).strip(), flags=re.I)
            seg2 = re.sub(r"^(?:(?:le|la|les|un|une|des)\s+|l['’]\s*)", "", mm.group(2).strip(), flags=re.I)
            h1 = self.resolve_concept(seg1, include_imaginaire=include_imaginaire)
            h2 = self.resolve_concept(seg2, include_imaginaire=include_imaginaire)
            if h1:
                concepts.append(h1)
            if h2:
                concepts.append(h2)
        if not concepts:
            concepts = self.extract_concepts_from_text(q_norm, include_imaginaire=include_imaginaire)

        if explicit_link and len(concepts) >= 2:
            src_gid, src_lbl = concepts[0]
            dst_gid, dst_lbl = concepts[1]
            res = traverse_with_common_hub(self.cerveau, src_gid, dst_gid, include_imaginaire=include_imaginaire)
            if res is not None and res["status"] in ("VALIDE", "CONTREDIT"):
                myel_note = ""
                if res["status"] == "VALIDE" and res["hops"] > 1 and "path" in res:
                    m_res = self.cerveau.myelinize(src_gid, dst_gid, max_hops=4)
                    if m_res and m_res.get("myelinized_uid"):
                        myel_note = " [myélinisé 1-shot en Tier 2]"
                chain_parts = []
                for i, lbl in enumerate(res["labels"]):
                    chain_parts.append(f"`{lbl}`")
                    if i < len(res["rels"]):
                        chain_parts.append(f"--[{res['rels'][i]}]-->")
                ms = round((time.perf_counter() - t0) * 1e3, 2)
                return {
                    "mode": "TRAVERSEE_CROSS_SHARD",
                    "status": res["status"],
                    "elapsed_ms": ms,
                    "tokens_used": 0,
                    "answer": f"⚡ {res['status']} en {res['elapsed_us']} µs ({res['hops']} saut(s), w={res['weight']}){myel_note} :\n   {' '.join(chain_parts)}",
                    "raw": res,
                }

        # 4.5 INSPECTEUR AST PYTHON TEMPS RÉEL (si `py:<mod>` absent du snapshot shard_04)
        if "py:" in q and not concepts:
            ast_live = try_live_python_ast(q)
            if ast_live is not None:
                return ast_live

        # 4.6 RÉSOLUTION FLOUE TIER 1 (ex: fautes de frappe sur Christian Duguay / KAIROS / Alix)
        if not concepts:
            fuzzy_t1 = resolve_tier1_fuzzy(self.cerveau, q)
            if fuzzy_t1 is not None:
                concepts.append((fuzzy_t1[0], fuzzy_t1[1]))

        # 5. DISTINCTION QUESTION FACTUELLE SPÉCIFIQUE vs EXPLORATION DE CONCEPT MMAP
        has_oeis_seq = len(re.findall(r"\b\d+\b", q)) >= 4 and "," in q
        is_bio_q = bool(re.match(r"^(?:qui\s+est|qui\s+etait)\s+", low_norm))
        is_tier1_subject = any(unpack_gid(g)[0] == 0 for g, _ in concepts)
        is_factual_q = bool(
            has_oeis_seq
            or (is_bio_q and not is_tier1_subject)
            or re.match(
                r"^(?:quelle?s?\s+|qui\s+a\s+|what\s+|qu['’]est[- ]ce\s+que|c['’]est\s+qui|est[- ]ce\s+que|explique(?:-moi)?\s+)",
                low_norm,
            )
        )

        if len(concepts) in (1, 2) and not explicit_link and not is_factual_q:
            # Choisir le meilleur concept ancré (privilégier Tier 1 / Exocerveau / nœud avec voisins > 0)
            best_c = None
            best_nbs: List[Dict] = []
            for gid, lbl in concepts:
                nbs = self.cerveau.neighbors(gid, limit=8, include_imaginaire=include_imaginaire)
                if best_c is None or (len(nbs) > 0 and len(best_nbs) == 0):
                    best_c = (gid, lbl)
                    best_nbs = nbs
            if best_c is not None and (len(best_nbs) > 0 or unpack_gid(best_c[0])[0] in (0, 1, 4, 5)):
                gid, lbl = best_c
                sid, _ = unpack_gid(gid)
                sh = self.cerveau.shards[sid]
                badge = "🛡️ TIER 1 IMMUABLE" if sh.is_tier1_locked else f"Shard {sid:02d}:{sh.name}"
                lines = [f"🧠 [{badge}] `{lbl}` ({len(best_nbs)} relation(s) directe(s) affichée(s)) :"]
                for nb in best_nbs:
                    lines.append(f"   • --[{nb['rel']} w={nb['weight']}]--> `{nb['dst_label']}`")
                ms = round((time.perf_counter() - t0) * 1e3, 2)
                return {
                    "mode": "CARTE_CONCEPT_MMAP",
                    "status": "VALIDE",
                    "elapsed_ms": ms,
                    "tokens_used": 0,
                    "answer": "\n".join(lines),
                    "raw": {"gid": gid, "label": lbl, "neighbors": best_nbs},
                }

        # 6. REPLI FTS5 DIRECT POUR REQUÊTES SCIENTIFIQUES MULTI-MOTS NON-INTERROGATIVES
        if not is_factual_q and len(concepts) >= 3:
            fts_old = self._fts5_fallback(q, limit=3)
            if fts_old:
                ms = round((time.perf_counter() - t0) * 1e3, 2)
                lines = [f"📚 Repli profond Cathédrale/ArXiv ({ms} ms, 0 token) — {len(fts_old)} ancre(s) trouvée(s) :"]
                for h in fts_old:
                    lines.append(f"   • [{h['source']} | {h['ref']}] {h['extrait']}")
                return {
                    "mode": "REPLI_FTS5_CATHEDRALE",
                    "status": "VALIDE",
                    "elapsed_ms": ms,
                    "tokens_used": 0,
                    "answer": "\n".join(lines),
                    "raw": fts_old,
                }

        # 6b. RECHERCHE FACTUELLE UNIFIÉE (PILIERS 2 NIST/OEIS + 15 WIKIPÉDIA + 16 WORDNET + 17 MANUELS + CONCEPTNET + CATHÉDRALE + DÉMON 5070)
        inv_hits = query_invariants_pilier2(q_norm, STOPWORDS_FR, limit=3)
        wiki_hits = query_wikipedia_pilier15(q_norm, STOPWORDS_FR, limit=2)
        man_hits = query_manuels_pilier17(q_norm, STOPWORDS_FR, limit=2)
        dict_hits = query_dictionnaire_pilier16(q_norm, STOPWORDS_FR, limit=1)
        cn_hits = query_conceptnet_bidirectional(q_norm, STOPWORDS_FR, limit=4)
        fts_hits = query_cathedrale_fts5_smart(q_norm, STOPWORDS_FR, limit=3)
        demon_hits = query_demon_connectome_5070(q_norm, top_k=2) if any(
            w in low_norm for w in ("kairos", "alix", "veralume", "christian", "temporia", "createur", "memoire", "fusion", "he3", "d-he3")
        ) else []

        # Ajouter les voisins directs Tier 1 si un concept Tier 1 est présent (ex: KAIROS V6 -> Christian Duguay)
        t1_notes: List[str] = []
        for gid, lbl in concepts:
            sid, _ = unpack_gid(gid)
            if sid == 0:
                sh0 = self.cerveau.shards[0]
                for nb in self.cerveau.neighbors(gid, limit=6, include_imaginaire=False):
                    t1_notes.append(f"`{lbl}` --[{nb['rel']}]--> `{nb['dst_label']}`")
                from cerveau_v4_engine import pack_gid
                for sl in range(sh0.node_cnt):
                    og = pack_gid(0, sl)
                    for nb in self.cerveau.neighbors(og, limit=12, include_imaginaire=False):
                        if nb["dst_gid"] == gid:
                            t1_notes.append(f"`{self.cerveau.get_label(og)}` --[{nb['rel']}]--> `{lbl}`")

        ms = round((time.perf_counter() - t0) * 1e3, 2)
        if inv_hits or wiki_hits or man_hits or dict_hits or cn_hits or fts_hits or demon_hits or t1_notes:
            lines = [f"🏛️ Synthèse Unifiée Alix OS ({ms} ms, 0 token) :"]
            for ih in inv_hits[:3]:
                lines.append(f"   • [{ih['source']} | {ih['ref']}] {ih['extrait']}")
            for wh in wiki_hits[:2]:
                lines.append(f"   • [{wh['source']} | {wh['ref']}] {wh['extrait']}")
            for mh in man_hits[:2]:
                lines.append(f"   • [{mh['source']} | {mh['ref']}] {mh['extrait']}")
            for dth in dict_hits[:1]:
                lines.append(f"   • [{dth['source']} | {dth['ref']}] {dth['extrait']}")
            for tn in t1_notes[:4]:
                lines.append(f"   • [Tier 1] {tn}")
            for ch in cn_hits[:4]:
                lines.append(f"   • [{ch['source']}] `{ch['src']}` --[{ch['rel']}]--> `{ch['dst']}`")
            for fh in fts_hits[:3]:
                lines.append(f"   • [{fh['source']} | {fh['ref']}] {fh['extrait']}")
            for dh in demon_hits[:2]:
                lines.append(f"   • [Démon Connectome 5070] `{dh.get('titre', dh)}`")
            return {
                "mode": "SYNTHESE_UNIFIEE_KERNEL_CATHEDRALE",
                "status": "VALIDE",
                "elapsed_ms": ms,
                "tokens_used": 0,
                "answer": "\n".join(lines),
                "raw": {
                    "pilier2": inv_hits,
                    "pilier15_wiki": wiki_hits,
                    "pilier16_dict": dict_hits,
                    "pilier17_manuels": man_hits,
                    "tier1": t1_notes,
                    "conceptnet": cn_hits,
                    "fts5": fts_hits,
                    "demon": demon_hits,
                },
            }

        # Fallback FTS5 original si quelque chose n'a pas matché
        fts_old = self._fts5_fallback(q, limit=3)
        ms = round((time.perf_counter() - t0) * 1e3, 2)
        if fts_old:
            lines = [f"📚 Repli profond Cathédrale/ArXiv ({ms} ms, 0 token) — {len(fts_old)} ancre(s) trouvée(s) :"]
            for h in fts_old:
                lines.append(f"   • [{h['source']} | {h['ref']}] {h['extrait']}")
            return {
                "mode": "REPLI_FTS5_CATHEDRALE",
                "status": "VALIDE",
                "elapsed_ms": ms,
                "tokens_used": 0,
                "answer": "\n".join(lines),
                "raw": fts_old,
            }

        return {
            "mode": "HORS_GRAPHE",
            "status": "INCONNU",
            "elapsed_ms": ms,
            "tokens_used": 0,
            "answer": "Je n'ai pas de fait ancré dans le graphe pour cette formulation (zéro hallucination). Tu peux me l'apprendre en direct avec `apprends : A -> B`.",
        }


def main():
    ap = argparse.ArgumentParser(description="ALIX Cortex Unifié v4.0 (0 token)")
    ap.add_argument("query", nargs="*", help="Question ou commande en langage libre")
    ap.add_argument("--repl", action="store_true", help="Mode conversationnel interactif")
    ap.add_argument("--imaginaire", action="store_true", help="Autoriser la lecture dans shard_99_imaginaire")
    ap.add_argument("--npu", action="store_true", help="Activer l'escalade multilingue Heimdall OpenVINO NPU")
    args = ap.parse_args()

    cortex = AlixCortexV4(enable_npu=args.npu)
    try:
        if args.repl:
            st = cortex.cerveau.stats()
            print(f"🧠 ALIX CORTEX V4 prêt en {st['open_ms']} ms ({st['total_nodes']:,} nœuds | {st['total_edges']:,} arêtes | 0 token). Tape 'quit' pour sortir.")
            while True:
                try:
                    line = input("\nChristian > ").strip()
                except (EOFError, KeyboardInterrupt):
                    break
                if not line or line.lower() in ("quit", "exit", "q"):
                    break
                out = cortex.ask(line, include_imaginaire=args.imaginaire)
                print(f"Alix [{out['mode']} | {out['elapsed_ms']} ms] >\n{out['answer']}")
        elif args.query:
            out = cortex.ask(" ".join(args.query), include_imaginaire=args.imaginaire)
            print(f"[{out['mode']} | {out['status']} | {out['elapsed_ms']} ms | {out['tokens_used']} token]")
            print(out["answer"])
        else:
            st = cortex.cerveau.stats()
            print(f"🧠 ALIX CORTEX V4 | ouverture={st['open_ms']} ms | {st['total_nodes']:,} nœuds | {st['total_edges']:,} arêtes")
    finally:
        cortex.close()


if __name__ == "__main__":
    main()
