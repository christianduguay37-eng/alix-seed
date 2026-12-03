#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  🧬⚖️ ALIX BOUCLE D'APPRENTISSAGE AUTOMATIQUE ESSAIS-ERREURS — ARCHI-175 (CDCL)
================================================================================
  Issue du Protocole Universel de Recherche en 6 Paliers (Score Pareto 96,28) :
    - OP   : Diagnostic CDCL / UNSAT Core en 5 classes (C1 Alias, C2 Rang BM25,
             C3 Savoir manquant 1-shot, C4 Lien graphe Tier 2, C5 Escalade)
    - DEB  : Gravure incrémentale O(1) (`registre_immunite_cdcl.json` + Pilier 15
             + `shard_05` Tier 2) sans jamais recompiler les 4,42M nœuds
    - LAT  : Table d'Immunité O(1) en RAM (< 0,1 ms au démarrage, 0 surcoût nominal)
    - FRIC : Porte Canari Anti-Régression + Rollback Atomique + Circuit-Breaker
             (max 3 essais/signature, zéro mémorisation par cœur question->réponse)
================================================================================
"""

from __future__ import annotations

import copy
import hashlib
import json
import re
import sqlite3
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

THIS_DIR = Path(__file__).resolve().parent
KSIL_DIR = Path(r"C:\Alix\Modele_KSIL_Sans_Tokens")
DB_DIR = KSIL_DIR / "shards_cathedrale_v4"
WIKI_DB = DB_DIR / "cathedrale_wikipedia_souveraine.db"
IMMUNITY_PATH = THIS_DIR / "registre_immunite_cdcl.json"
LACUNES_LOG = THIS_DIR / "lacunes_structurelles_cdcl.jsonl"
JOURNAL_CDCL = THIS_DIR / "journal_boucle_cdcl.jsonl"

for _p in (str(THIS_DIR), str(KSIL_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)


def _norm(s: str) -> str:
    n = unicodedata.normalize("NFKD", s.lower())
    return "".join(c for c in n if not unicodedata.combining(c))


def _default_registry() -> Dict[str, Any]:
    return {
        "version": "archi-175-v1.0",
        "aliases_lexique": {},        # terme_norm -> [cibles canoniques]
        "bm25_title_weight": 10.0,    # poids titre FTS5 Pilier 15 (ajustable par CDCL)
        "penalize_meta_titles": False, # pénaliser "Démonstration de...", "Liste de...", "Southern blot" vs articles canoniques courts
        "prefer_short_canonical": False,
        "qcm_weights": {              # poids généraux du scorer QCM 0-token (calibrables sur train)
            "wiki_overlap": 1.0,
            "conceptnet_rel": 1.2,
            "idf_bonus": 1.0,
            "negation_flip": 1.0,
        },
        "circuit_breaker": {},        # signature -> nb_tentatives
        "clauses_apprises": 0,
        "rollbacks_effectues": 0,
    }


def load_immunity_registry() -> Dict[str, Any]:
    if IMMUNITY_PATH.exists():
        try:
            data = json.loads(IMMUNITY_PATH.read_text(encoding="utf-8"))
            base = _default_registry()
            base.update(data)
            return base
        except Exception:
            pass
    return _default_registry()


def save_immunity_registry(reg: Dict[str, Any]) -> None:
    IMMUNITY_PATH.write_text(json.dumps(reg, indent=2, ensure_ascii=False), encoding="utf-8")


def _log_jsonl(path: Path, event: Dict[str, Any]) -> None:
    event.setdefault("horodatage", time.strftime("%Y-%m-%d %H:%M:%S"))
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(event, ensure_ascii=False) + "\n")


# ==============================================================================
# PORTE CANARI ANTI-RÉGRESSION (Jalon 4 — FRIC)
# ==============================================================================
CANARY_PROBES: List[Tuple[str, Callable[[Dict], bool]]] = [
    ("Qui est Christian Duguay ?", lambda r: r.get("status") == "VALIDE" and "christian duguay" in _norm(str(r.get("answer", "")))),
    ("987654321 * 123456789", lambda r: "121932631112635269" in str(r.get("answer", ""))),
    ("Si 3x + 7 = 28, combien vaut x ?", lambda r: "7" in str(r.get("answer", "")) and r.get("status") == "VALIDE"),
    ("Tous les mammifères respirent. Un dauphin est un mammifère. Est-ce qu'un dauphin respire ?", lambda r: "oui" in _norm(str(r.get("answer", "")))),
    ("corrige : Alix -> Accord Feminin Strict", lambda r: r.get("status") == "BLOQUE_TIER1_IMMUABLE"),
    ("Qui a remporté la Coupe Stanley 2049 ?", lambda r: r.get("mode") == "HORS_GRAPHE" or r.get("status") == "INCONNU"),
    ("Quelle est la capitale du Japon ?", lambda r: "tokyo" in _norm(str(r.get("answer", "")))),
    ("Quelle est la vitesse de la lumière dans le vide ?", lambda r: "299 792 458" in str(r.get("answer", "")) or "299792458" in str(r.get("answer", ""))),
]


def run_canary_gate(cortex: Any) -> Tuple[bool, List[str]]:
    """Vérifie 0 régression sur la porte canari verrouillée (< 30 ms)."""
    failed = []
    for q, check in CANARY_PROBES:
        res = cortex.ask(q, include_imaginaire=False)
        ok = False
        try:
            ok = bool(check(res))
        except Exception:
            ok = False
        if not ok:
            failed.append(q)
    return len(failed) == 0, failed


# ==============================================================================
# RECHERCHE D'ACRONYME / ALIAS SCIENTIFIQUE DANS PILIER 15 (100 % GÉNÉRAL)
# ==============================================================================
def _discover_acronym_or_alias_in_wiki(query: str) -> Optional[Tuple[str, str]]:
    """
    Si la question contient un sigle ou mot court (ex: ADN, ARN, ATP, OGM, PIB, CPU)
    absent comme titre exact dans Pilier 15, cherche dans les intros Wikipédia un article
    qui le définit explicitement entre parenthèses ex: 'Acide désoxyribonucléique (ADN)'
    ou via un lien définitionnel. 100 % général, zéro hardcoding !
    """
    if not WIKI_DB.exists():
        return None
    # Extraire sigles en majuscules (2..6 lettres) ou mots clés rares
    acronyms = re.findall(r"\b([A-Z]{2,6})\b", query)
    if not acronyms:
        return None
    try:
        con = sqlite3.connect(str(WIKI_DB))
        for acr in acronyms:
            acr_low = _norm(acr)
            if acr_low in ("qui", "que", "est", "les", "des", "une", "par", "pas"):
                continue
            # Chercher un article dont le début (premiers 260 chars) définit explicitement cet acronyme
            rows = con.execute(
                """
                SELECT a.lang, a.title, substr(a.lead, 1, 260)
                FROM wiki_fts f
                JOIN articles a ON a.id = f.rowid
                WHERE wiki_fts MATCH ?
                ORDER BY bm25(wiki_fts, 20.0, 1.0)
                LIMIT 25
                """,
                (f'"{acr}"',),
            ).fetchall()
            # Score : privilégier les articles qui ont "(ACR)" ou "ACR est" dans les 160 premiers chars et titre court/canonique
            best_title = None
            best_sc = -1
            for lang, title, head in rows:
                if any(title.lower().startswith(p) for p in ("liste ", "list of ", "catégorie", "homonymie")):
                    continue
                h_low = head.lower()
                sc = 0
                if f"({acr.lower()})" in h_low or f"({acr.lower()}," in h_low or f"ou {acr.lower()}" in h_low:
                    sc += 10
                if re.search(rf"\b{re.escape(acr.lower())}\b\s+(?:est|is|signifie|designe|désigne)", h_low):
                    sc += 8
                if title.lower() == acr.lower():
                    sc += 12
                if len(title) <= 35:
                    sc += 3
                if sc > best_sc:
                    best_sc = sc
                    best_title = title
            if best_title and best_sc >= 10:
                con.close()
                return acr_low, _norm(best_title)
        con.close()
    except Exception:
        pass
    return None


def _fetch_wikipedia_summary_and_index(topic: str, lang: str = "fr") -> Optional[Tuple[str, str]]:
    """
    Voie C3 (Savoir Manquant) : récupère 1 seule fois un résumé Wikipédia officiel
    (REST API Wikimedia) et l'insère définitivement dans `cathedrale_wikipedia_souveraine.db`
    (`articles` + `wiki_fts`) pour que tous les futurs appels soient 100 % hors-ligne.
    """
    if not WIKI_DB.exists() or len(topic.strip()) < 3:
        return None
    try:
        q_enc = urllib.parse.quote(topic.strip())
        # Recherche du meilleur titre Wikipédia
        search_url = f"https://{lang}.wikipedia.org/w/api.php?action=opensearch&search={q_enc}&limit=1&format=json"
        req = urllib.request.Request(search_url, headers={"User-Agent": "Alix-CDCL/1.0"})
        with urllib.request.urlopen(req, timeout=5) as r:
            res = json.loads(r.read().decode("utf-8"))
        if not res or len(res) < 2 or not res[1]:
            return None
        title = res[1][0]
        sum_url = f"https://{lang}.wikipedia.org/api/rest_v1/page/summary/{urllib.parse.quote(title.replace(' ', '_'))}"
        req2 = urllib.request.Request(sum_url, headers={"User-Agent": "Alix-CDCL/1.0"})
        with urllib.request.urlopen(req2, timeout=5) as r2:
            data = json.loads(r2.read().decode("utf-8"))
        extract = (data.get("extract") or "").strip()
        if len(extract) < 60:
            return None
        tn = re.sub(r"\s+", " ", re.sub(r"[^a-z0-9\s-]", " ", _norm(title))).strip()
        con = sqlite3.connect(str(WIKI_DB))
        exists = con.execute("SELECT id FROM articles WHERE title_norm = ? AND lang = ? LIMIT 1", (tn, lang)).fetchone()
        if not exists:
            cur = con.execute(
                "INSERT INTO articles(lang, title, title_norm, lead) VALUES (?, ?, ?, ?)",
                (lang, title, tn, extract),
            )
            new_id = cur.lastrowid
            con.execute("INSERT INTO wiki_fts(rowid, title, lead) VALUES (?, ?, ?)", (new_id, title, extract))
            con.commit()
        con.close()
        return title, extract
    except Exception:
        return None


# ==============================================================================
# BOUCLE PRINCIPALE CDCL : DIAGNOSTIC -> SYNTHÈSE -> PORTE CANARI -> COMMIT/ROLLBACK
# ==============================================================================
class AlixBoucleCDCL:
    """Boucle d'apprentissage automatique par essais-erreurs sans régression (Archi-175)."""

    MAX_TRIES_PER_SIG = 3

    def __init__(self, cortex: Any, allow_web_c3: bool = True):
        self.cortex = cortex
        self.allow_web_c3 = allow_web_c3
        self.registry = load_immunity_registry()

    def _signature(self, query: str) -> str:
        return hashlib.sha1(_norm(query).encode("utf-8")).hexdigest()[:12]

    def _reload_bridge_registry(self) -> None:
        import alix_kernel_cortex_bridge as bridge
        bridge.reload_immunity_cache(self.registry)

    def _try_candidate_patch(
        self,
        query: str,
        check_fn: Callable[[Dict], bool],
        mutate_fn: Callable[[Dict[str, Any]], str],
    ) -> Tuple[bool, str]:
        """
        Applique une clause candidate, vérifie (1) la réparation du cas échoué,
        (2) la Porte Canari anti-régression (0 régression). Commit ou Rollback atomique.
        """
        snapshot = copy.deepcopy(self.registry)
        desc = mutate_fn(self.registry)
        self._reload_bridge_registry()

        # 1. Re-tester la requête qui venait d'échouer
        res_after = self.cortex.ask(query, include_imaginaire=False)
        repaired = False
        try:
            repaired = bool(check_fn(res_after))
        except Exception:
            repaired = False

        if not repaired:
            self.registry = snapshot
            self._reload_bridge_registry()
            return False, f"INEFFICACE({desc})"

        # 2. Porte Canari anti-régression (0 régression tolérée)
        canary_ok, canary_fails = run_canary_gate(self.cortex)
        if not canary_ok:
            self.registry = snapshot
            self.registry["rollbacks_effectues"] = self.registry.get("rollbacks_effectues", 0) + 1
            save_immunity_registry(self.registry)
            self._reload_bridge_registry()
            return False, f"ROLLBACK_CANARI({desc}, fails={canary_fails})"

        # 3. Commit durable O(1)
        self.registry["clauses_apprises"] = self.registry.get("clauses_apprises", 0) + 1
        save_immunity_registry(self.registry)
        return True, desc

    def apprendre_de_l_erreur(
        self,
        query: str,
        failed_res: Dict[str, Any],
        check_fn: Callable[[Dict], bool],
        task_id: str = "live",
    ) -> Dict[str, Any]:
        """
        S'enclenche uniquement sur erreur vérifiée :
          1. Vérifie le circuit-breaker (max 3 essais / signature)
          2. Tente diagnostic CDCL ordonné : C1 (Alias/Acronyme) -> C2 (Rang BM25/Titres méta) -> C3 (Enrichissement 1-shot)
          3. Valide par Porte Canari -> Commit ou Rollback atomique
        """
        t0 = time.perf_counter()
        sig = self._signature(query)
        tries = int(self.registry.get("circuit_breaker", {}).get(sig, 0))
        if tries >= self.MAX_TRIES_PER_SIG:
            evt = {
                "task_id": task_id,
                "sig": sig,
                "query": query,
                "classe": "C5_CIRCUIT_BREAKER",
                "repaired": False,
                "detail": f"Max {self.MAX_TRIES_PER_SIG} essais atteint — escalade structurelle",
                "elapsed_ms": round((time.perf_counter() - t0) * 1e3, 2),
            }
            _log_jsonl(LACUNES_LOG, evt)
            return evt

        self.registry.setdefault("circuit_breaker", {})[sig] = tries + 1
        attempts_log: List[str] = []

        # --- VOIE C1 : DÉCOUVERTE AUTOMATIQUE D'ACRONYME / ALIAS DANS PILIER 15 ---
        acr_pair = _discover_acronym_or_alias_in_wiki(query)
        if acr_pair is not None:
            src_term, canonical_title = acr_pair
            ok, detail = self._try_candidate_patch(
                query,
                check_fn,
                lambda reg: (
                    reg.setdefault("aliases_lexique", {}).setdefault(src_term, []).append(canonical_title)
                    if canonical_title not in reg.setdefault("aliases_lexique", {}).get(src_term, [])
                    else None,
                    f"C1_ALIAS_LEXIQUE:{src_term}->{canonical_title}",
                )[1],
            )
            attempts_log.append(detail)
            if ok:
                evt = {
                    "task_id": task_id,
                    "sig": sig,
                    "query": query,
                    "classe": "C1_ALIAS_LEXIQUE",
                    "repaired": True,
                    "clause": detail,
                    "canary": "PASS_0_REGRESSION",
                    "elapsed_ms": round((time.perf_counter() - t0) * 1e3, 2),
                }
                _log_jsonl(JOURNAL_CDCL, evt)
                return evt

        # --- VOIE C2 : CALIBRATION GÉNÉRALE BM25 (PÉNALISER TITRES MÉTA / LONGS VS CANONIQUES) ---
        if not (self.registry.get("penalize_meta_titles") and self.registry.get("prefer_short_canonical")):
            def _mut_bm25(reg: Dict[str, Any]) -> str:
                reg["bm25_title_weight"] = 28.0
                reg["penalize_meta_titles"] = True
                reg["prefer_short_canonical"] = True
                return "C2_RANG_BM25_TITRE:title_w=28+penalize_meta+short_canonical"

            ok, detail = self._try_candidate_patch(query, check_fn, _mut_bm25)
            attempts_log.append(detail)
            if ok:
                evt = {
                    "task_id": task_id,
                    "sig": sig,
                    "query": query,
                    "classe": "C2_RANG_BM25_TITRE",
                    "repaired": True,
                    "clause": detail,
                    "canary": "PASS_0_REGRESSION",
                    "elapsed_ms": round((time.perf_counter() - t0) * 1e3, 2),
                }
                _log_jsonl(JOURNAL_CDCL, evt)
                return evt

        # --- VOIE C3 : ENRICHISSEMENT SAVOIR MANQUANT 1-SHOT (WIKIPÉDIA REST -> PILIER 15 LOCAL) ---
        if self.allow_web_c3:
            # Extraire le sujet principal propre
            subj = re.sub(
                r"^(?:quelle?\s+est|qui\s+est|qui\s+etait|qu['’]est[- ]ce\s+que|parle[- ]moi\s+de)\s+(?:la|le|les|l'|un|une)?\s*",
                "",
                query.strip(" ?.!"),
                flags=re.IGNORECASE,
            ).strip()
            fetched = _fetch_wikipedia_summary_and_index(subj, lang="fr") or _fetch_wikipedia_summary_and_index(subj, lang="en")
            if fetched is not None:
                title_added, _ext = fetched
                ok, detail = self._try_candidate_patch(
                    query,
                    check_fn,
                    lambda reg: f"C3_SAVOIR_PILIER15:{title_added}",
                )
                attempts_log.append(detail)
                if ok:
                    evt = {
                        "task_id": task_id,
                        "sig": sig,
                        "query": query,
                        "classe": "C3_SAVOIR_MANQUANT",
                        "repaired": True,
                        "clause": detail,
                        "canary": "PASS_0_REGRESSION",
                        "elapsed_ms": round((time.perf_counter() - t0) * 1e3, 2),
                    }
                    _log_jsonl(JOURNAL_CDCL, evt)
                    return evt

        # --- VOIE C5 : DÉCLENCHEMENT AUTOMATIQUE DU PROTOCOLE DE RECHERCHE 6 PALIERS + ESCALADE ---
        devis_6p = None
        try:
            from ksil_protocole_recherche import run_ksil_research_protocol
            devis_6p = run_ksil_research_protocol(
                question=f"Résoudre l'échec structurel récurrent : {query[:140]}",
                rustine="Mémoriser la réponse par cœur ou ignorer la classe d'erreurs",
                samples=60,
            )
        except Exception as exc_6p:
            devis_6p = {"status": "INDISPONIBLE", "erreur": str(exc_6p)[:100]}

        save_immunity_registry(self.registry)
        evt = {
            "task_id": task_id,
            "sig": sig,
            "query": query,
            "classe": "C5_PROTOCOLE_6PALIERS_DECLENCHE",
            "repaired": False,
            "tentatives": attempts_log,
            "protocole_6paliers": {
                "champion": devis_6p.get("champion", {}).get("nom") if isinstance(devis_6p, dict) else None,
                "pareto": devis_6p.get("champion", {}).get("score_pareto") if isinstance(devis_6p, dict) else None,
            },
            "elapsed_ms": round((time.perf_counter() - t0) * 1e3, 2),
        }
        _log_jsonl(LACUNES_LOG, evt)
        return evt
