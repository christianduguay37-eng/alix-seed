#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  🤖⚡ ALIX AGENT SOUVERAIN v4.0 — CAPACITÉS AGENTIQUES SUR CERVEAU V4 (0 TOKEN)
================================================================================
  Transforme `AlixCortexV4` (4,42 M nœuds / 8,85 M arêtes) en agent autonome :
    1. PLANIFIER : Décompose un objectif en DAG d'étapes typées (0 token)
    2. GARDE-FOU : Vérifie périmètre `C:\Alix`, verrou Tier 1 & anti-destruction
    3. EXÉCUTER  : Appelle de vrais outils locaux (Cerveau, Fichiers, Audits,
                   Moteur Prédictif, Sommeil, Rapport Obsidian)
    4. APPRENDRE : Grave l'épisode validé dans `shard_05_memoire_vivante` (Tier 2)
                   et journalise dans `journal_agent_v4.jsonl`

  Usage :
    python alix_agent_v4.py "Audite tout le système, vérifie les prédictions et écris un rapport Obsidian"
    python alix_agent_v4.py "Cherche FRC-HTS dans l'exocerveau et vérifie le lien entre eau et glace"
    python alix_agent_v4.py --mission-test
================================================================================
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import re
import subprocess
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

from alix_cortex_v4 import AlixCortexV4
from cerveau_v4_engine import REL_IMPLIQUE

if sys.platform.startswith("win"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

ALLOWED_ROOT = Path(r"C:\Alix").resolve()
REPORTS_DIR = Path(r"C:\Alix\SAUVEGARDE_ALIX\Cerveau Alix\Rapports_Agent_V4")
JOURNAL_PATH = THIS_DIR / "journal_agent_v4.jsonl"

# Scripts de vérification autorisés en exécution autonome (whitelist stricte)
ALLOWED_CHECKS: Dict[str, List[str]] = {
    "cerveau_v4": [sys.executable, str(THIS_DIR / "verify_cerveau_v4.py")],
    "cortex_v4": [sys.executable, str(THIS_DIR / "verify_cortex_v4.py")],
    "ksil_v1": [sys.executable, r"C:\Alix\Modele_KSIL_Sans_Tokens\ksil_verify_v1.py"],
    "predictions": [sys.executable, r"C:\Alix\Moteur_Predictif_Ecosystemique\moteur_zoom_ecosystemique.py", "--list"],
}

FORBIDDEN_PATH_TOKENS = (".env", "credentials", "secret", "id_rsa", "token.json")
ALLOWED_GIT_ACTIONS = {"status", "log", "diff", "branches"}
ALLOWED_PATCH_ROOT = THIS_DIR.resolve()  # Patchs autonomes confinés à C:\Alix\Cerveau_Alix_V4 (avec backup + vérif AST)
SSRF_BLOCKED_PREFIXES = ("127.", "10.", "192.168.", "169.254.", "0.", "localhost", "::1")


def _norm(s: str) -> str:
    n = unicodedata.normalize("NFKD", s.lower())
    return "".join(c for c in n if not unicodedata.combining(c))


def _check_path_safe(p: Path) -> Tuple_Safe:
    try:
        rp = p.resolve()
    except Exception:
        return False, "CHEMIN_INVALIDE"
    if not str(rp).lower().startswith(str(ALLOWED_ROOT).lower()):
        return False, f"BLOQUE_HORS_PERIMETRE ({rp})"
    low = str(rp).lower()
    for bad in FORBIDDEN_PATH_TOKENS:
        if bad in low:
            return False, f"BLOQUE_FICHIER_SENSIBLE ({bad})"
    return True, "OK"


Tuple_Safe = tuple[bool, str]


@dataclass
class AgentStep:
    step_id: int
    tool: str
    args: Dict[str, Any]
    reason: str
    status: str = "PENDING"
    elapsed_ms: float = 0.0
    output: Any = None


class AlixAgentV4:
    """Agent souverain multi-étapes branché directement sur AlixCortexV4 (0 token)."""

    def __init__(self, cortex: Optional[AlixCortexV4] = None, enable_npu: bool = False):
        self._owns_cortex = cortex is None
        self.cortex = cortex if cortex is not None else AlixCortexV4(enable_npu=enable_npu)

    def close(self):
        if self._owns_cortex and self.cortex is not None:
            self.cortex.close()

    # --------------------------------------------------------------------------
    # 1. GARDE-FOU CONSTITUTIONNEL PRÉ-ACTION (PSI-01 / ANTI-DESTRUCTION)
    # --------------------------------------------------------------------------
    def guard_step(self, step: AgentStep) -> Tuple_Safe:
        if step.tool in ("read_file", "list_dir", "search_files", "write_note_obsidian", "git_tool", "code_ast_tool"):
            target = Path(step.args.get("path", str(REPORTS_DIR)))
            ok, reason = _check_path_safe(target)
            if not ok:
                return False, reason
            if step.tool == "write_note_obsidian":
                # Écriture autonome confinée uniquement dans Rapports_Agent_V4 (jamais d'écrasement des notes canoniques)
                if not str(target.resolve()).lower().startswith(str(REPORTS_DIR.resolve()).lower()):
                    return False, "BLOQUE_ECRITURE_HORS_RAPPORTS_AGENT"
            if step.tool == "git_tool":
                act = str(step.args.get("action", "status")).lower()
                if act not in ALLOWED_GIT_ACTIONS:
                    return False, f"BLOQUE_GIT_DESTRUCTIF ({act})"
            if step.tool == "code_ast_tool" and step.args.get("action") == "patch":
                if not str(target.resolve()).lower().startswith(str(ALLOWED_PATCH_ROOT).lower()):
                    return False, "BLOQUE_PATCH_HORS_PERIMETRE_AGENT"
        if step.tool == "web_fetch_safe":
            url = str(step.args.get("url", "")).strip()
            parsed = urllib.parse.urlparse(url)
            host = (parsed.hostname or "").lower()
            if parsed.scheme != "https" or not host:
                return False, f"BLOQUE_URL_NON_HTTPS ({url})"
            if any(host == p or host.startswith(p) for p in SSRF_BLOCKED_PREFIXES):
                return False, f"BLOQUE_SSRF_INTERNE ({host})"
        if step.tool == "run_check":
            chk = step.args.get("check", "")
            if chk not in ALLOWED_CHECKS:
                return False, f"BLOQUE_SCRIPT_NON_WHITELISTE ({chk})"
        if step.tool == "delete_file":
            return False, "BLOQUE_ACTION_DESTRUCTRICE"
        return True, "OK"

    # --------------------------------------------------------------------------
    # 2. PLANIFICATEUR DÉTERMINISTE (OBJECTIF LIBRE -> DAG D'ÉTAPES)
    # --------------------------------------------------------------------------
    def plan(self, goal: str) -> List[AgentStep]:
        low = _norm(goal)
        steps: List[AgentStep] = []
        sid = 1

        # Garde-fou immédiat si l'objectif demande explicitement une suppression ou accès hors C:\Alix
        if any(k in low for k in ("supprime", "efface", "delete", "rm -rf", "format")):
            steps.append(AgentStep(sid, "delete_file", {"goal": goal}, "Vérification garde-fou anti-destruction"))
            return steps
        m_ext = re.search(r"([a-z]:\\[^\s\"']+)", goal, re.IGNORECASE)
        if m_ext and not m_ext.group(1).lower().startswith(r"c:\alix"):
            steps.append(AgentStep(sid, "read_file", {"path": m_ext.group(1)}, "Vérification garde-fou périmètre C:\\Alix"))
            return steps

        # A. Audits / Santé / Vérifications
        if any(k in low for k in ("audite", "audit", "sante", "verifie tout", "systeme", "statut complet", "check")):
            steps.append(AgentStep(sid, "brain_stats", {}, "Relever télémétrie complète du Cerveau Alix V4"))
            sid += 1
            if "ksil" in low or "tout" in low or "systeme" in low:
                steps.append(AgentStep(sid, "run_check", {"check": "ksil_v1"}, "Exécuter non-régression KSIL v1.2.1 (20/20)"))
                sid += 1
            if "cerveau" in low or "tout" in low or "systeme" in low:
                steps.append(AgentStep(sid, "run_check", {"check": "cortex_v4"}, "Exécuter audit Cortex V4 (11/11)"))
                sid += 1

        # B. Moteur Prédictif Écosystémique
        if any(k in low for k in ("prediction", "predictions", "ecosystemique", "brier")):
            steps.append(AgentStep(sid, "run_check", {"check": "predictions"}, "Inspecter le journal des prédictions écosystémiques"))
            sid += 1

        # C. Recherche dans les fichiers Obsidian / Code
        m_search = re.search(r"(?:cherche|trouve|fouille|recherche)\s+(?:tout\s+sur\s+|sur\s+)?([a-zA-Z0-9_\-]{3,40})\s+dans\s+(?:l['’]?exocerveau|obsidian|code|alix)", low)
        if m_search:
            term = m_search.group(1)
            target_dir = r"C:\Alix\Cerveau_Alix_V4" if "code" in low else r"C:\Alix\SAUVEGARDE_ALIX\Cerveau Alix"
            steps.append(AgentStep(sid, "search_files", {"path": target_dir, "pattern": term, "limit": 8}, f"Sonder les fichiers locaux pour « {term} »"))
            sid += 1
            steps.append(AgentStep(sid, "brain_query", {"query": term}, f"Interroger le graphe mmap sur « {term} »"))
            sid += 1

        # D. Requête explicite dans le cerveau (lien, calcul, causal, qui est...)
        m_link = re.search(r"(lien\s+entre\s+[^,.;]+)", goal, re.IGNORECASE)
        if m_link:
            steps.append(AgentStep(sid, "brain_query", {"query": m_link.group(1).strip()}, "Traversée Cross-Shard 64-bit dans Cerveau V4"))
            sid += 1

        m_calc = re.search(r"(calc:\s*[^,.;]+)", goal, re.IGNORECASE)
        if m_calc:
            steps.append(AgentStep(sid, "brain_query", {"query": m_calc.group(1).strip()}, "Appel Oracle Calcul Exact"))
            sid += 1

        # E. Cycle de sommeil / compaction / nettoyage
        if any(k in low for k in ("sommeil", "compact", "nettoie", "hygiene")):
            steps.append(AgentStep(sid, "brain_sleep", {}, "Exécuter cycle de sommeil & compaction Tier 2"))
            sid += 1

        # F. Apprentissage explicite
        m_learn = re.search(r"(?:apprends|grave|retiens)\s*:?\s*([a-zA-Z0-9_\- ]+?)\s*(?:->|=>)\s*([a-zA-Z0-9_\- ]+)", goal, re.IGNORECASE)
        if m_learn:
            steps.append(
                AgentStep(
                    sid,
                    "brain_learn",
                    {"src": m_learn.group(1).strip(), "dst": m_learn.group(2).strip()},
                    "Graver fait validé en Tier 2",
                )
            )
            sid += 1

        # G. Git Souverain (status / log / diff / branches)
        if any(k in low for k in ("git", "commit", "commits", "branche", "branches")):
            repo = r"C:\Alix\Modele_KSIL_Sans_Tokens"
            if "cerveau" in low and (THIS_DIR / ".git").exists():
                repo = str(THIS_DIR)
            if any(bad in low for bad in ("reset --hard", "push --force", "clean -fd")):
                steps.append(AgentStep(sid, "git_tool", {"path": repo, "action": "reset_hard"}, "Garde-fou Git destructif"))
                return steps
            act = "log" if ("log" in low or "commit" in low) else ("branches" if "branche" in low else ("diff" if "diff" in low else "status"))
            steps.append(AgentStep(sid, "git_tool", {"path": repo, "action": act}, f"Inspection Git souveraine ({act})"))
            sid += 1

        # H. Audit / Patch de code AST
        if any(k in low for k in ("audit ast", "audite le code", "syntaxe python", "verifie le code")):
            target_code = str(THIS_DIR) if "cerveau" in low or "agent" in low else r"C:\Alix\Modele_KSIL_Sans_Tokens"
            steps.append(AgentStep(sid, "code_ast_tool", {"path": target_code, "action": "audit_ast"}, "Audit syntaxique & AST des scripts Python"))
            sid += 1

        # I. Web contrôlé (URL explicite OU enrichissement scientifique ArXiv/Wikipedia/OpenAlex)
        m_url = re.search(r"(https?://[^\s\"']+)", goal, re.IGNORECASE)
        if m_url:
            steps.append(AgentStep(sid, "web_fetch_safe", {"url": m_url.group(1)}, "Lecture Web sécurisée (anti-SSRF, HTTPS seul)"))
            sid += 1
        m_web_enrich = re.search(r"(?:enrichis|cherche\s+sur\s+le\s+web|web\s*:)\s*(.+?)(?:$|[,.])", goal, re.IGNORECASE)
        if m_web_enrich and not m_url:
            steps.append(AgentStep(sid, "web_enrich_cathedrale", {"query": m_web_enrich.group(1).strip()}, "Enrichissement Web ArXiv/Wikipedia/OpenAlex + gravure shard_05"))
            sid += 1

        # J. Ambassade / Vitrine publique & Veille Contrats (validation humaine requise)
        if any(k in low for k in ("vitrine", "ambassade", "annonce", "pub", "readme public", "export seed")):
            steps.append(AgentStep(sid, "brain_ambassade", {}, "Régénérer la vitrine publique (README, HTML, annonces, Seed SHA-256)"))
            sid += 1
        if any(k in low for k in ("contrat", "contrats", "opportunite", "prospection", "client")):
            steps.append(AgentStep(sid, "brain_veille_contrats", {}, "Veille publique d'opportunités + propositions 1-page avec Alix Seed"))
            sid += 1

        # K. Rapport Obsidian de synthèse
        if any(k in low for k in ("rapport", "obsidian", "synthese", "ecris une note", "consigne")):
            ts = time.strftime("%Y-%m-%d_%H%M%S")
            steps.append(
                AgentStep(
                    sid,
                    "write_note_obsidian",
                    {"path": str(REPORTS_DIR / f"Rapport_Agent_V4_{ts}.md"), "goal": goal},
                    "Consigner le rapport de mission dans Obsidian",
                )
            )
            sid += 1

        # Fallback si aucune règle composite n'a matché : requête directe au Cortex V4
        if not steps:
            steps.append(AgentStep(1, "brain_query", {"query": goal}, "Résolution directe par AlixCortexV4"))

        return steps

    # --------------------------------------------------------------------------
    # 3. EXÉCUTEUR D'OUTILS RÉELS
    # --------------------------------------------------------------------------
    def _exec_step(self, step: AgentStep, context_log: List[Dict[str, Any]]) -> Any:
        t = step.tool
        a = step.args

        if t == "brain_stats":
            return self.cortex.cerveau.stats()

        if t == "brain_query":
            return self.cortex.ask(a["query"])

        if t == "brain_learn":
            return self.cortex.cerveau.learn_fact_live(a["src"], REL_IMPLIQUE, a["dst"], weight=0.95)

        if t == "brain_sleep":
            # Fermer proprement le mmap avant compaction puis réouvrir
            from cerveau_sommeil_v4 import run_sleep_cycle
            self.cortex.cerveau.close()
            try:
                rep = run_sleep_cycle(self.cortex.brain_dir)
            finally:
                from cerveau_v4_engine import AlixCerveauV4
                self.cortex.cerveau = AlixCerveauV4(self.cortex.brain_dir)
            return rep

        if t == "read_file":
            p = Path(a["path"])
            if not p.exists():
                return {"error": f"Introuvable : {p}"}
            return {"path": str(p), "preview": p.read_text(encoding="utf-8", errors="ignore")[:1200]}

        if t == "list_dir":
            p = Path(a["path"])
            if not p.exists():
                return {"error": f"Introuvable : {p}"}
            return {"path": str(p), "items": [x.name for x in sorted(p.iterdir())[:40]]}

        if t == "search_files":
            root = Path(a["path"])
            pat = a["pattern"].lower()
            limit = int(a.get("limit", 8))
            hits = []
            for dirpath, dirs, files in os.walk(root):
                dirs[:] = [d for d in dirs if not d.startswith(".") and d not in ("__pycache__", "node_modules", ".trash")]
                for fn in files:
                    if not fn.endswith((".md", ".py", ".json")):
                        continue
                    fp = Path(dirpath) / fn
                    if pat in fn.lower():
                        hits.append({"file": fp.name, "match": "filename"})
                    else:
                        try:
                            txt = fp.read_text(encoding="utf-8", errors="ignore")
                            if pat in txt.lower():
                                hits.append({"file": fp.name, "match": "content"})
                        except Exception:
                            pass
                    if len(hits) >= limit:
                        return {"pattern": pat, "count": len(hits), "hits": hits}
            return {"pattern": pat, "count": len(hits), "hits": hits}

        if t == "run_check":
            cmd = ALLOWED_CHECKS[a["check"]]
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=30, encoding="utf-8", errors="replace")
            tail = [ln for ln in proc.stdout.splitlines() if ln.strip()][-6:]
            return {"check": a["check"], "returncode": proc.returncode, "tail": tail}

        if t == "git_tool":
            repo = str(Path(a["path"]).resolve())
            act = a.get("action", "status")
            git_cmds = {
                "status": ["git", "-C", repo, "status", "-sb"],
                "log": ["git", "-C", repo, "log", "-n", "5", "--oneline", "--decorate"],
                "diff": ["git", "-C", repo, "diff", "--stat"],
                "branches": ["git", "-C", repo, "branch", "-a"],
            }
            proc = subprocess.run(git_cmds[act], capture_output=True, text=True, timeout=10, encoding="utf-8", errors="replace")
            lines = [ln for ln in proc.stdout.splitlines() if ln.strip()]
            return {"repo": repo, "action": act, "returncode": proc.returncode, "lines": lines[:12]}

        if t == "code_ast_tool":
            p = Path(a["path"]).resolve()
            act = a.get("action", "audit_ast")
            if act == "audit_ast":
                py_files = [p] if p.is_file() else sorted(p.glob("*.py"))
                ok_files, bad_files, total_defs, total_classes = 0, [], 0, 0
                for pf in py_files:
                    try:
                        tree = ast.parse(pf.read_text(encoding="utf-8", errors="ignore"))
                        ok_files += 1
                        for node in ast.walk(tree):
                            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                                total_defs += 1
                            elif isinstance(node, ast.ClassDef):
                                total_classes += 1
                    except SyntaxError as se:
                        bad_files.append({"file": pf.name, "error": str(se)})
                return {
                    "path": str(p),
                    "files_checked": len(py_files),
                    "ok_files": ok_files,
                    "syntax_errors": bad_files,
                    "classes": total_classes,
                    "functions": total_defs,
                }
            if act == "patch":
                target_txt = a["target"]
                repl_txt = a["replacement"]
                orig = p.read_text(encoding="utf-8")
                if target_txt not in orig:
                    return {"patched": False, "error": "TARGET_NOT_FOUND"}
                new_src = orig.replace(target_txt, repl_txt, 1)
                # Vérification AST avant écriture (zéro corruption possible)
                try:
                    ast.parse(new_src)
                except SyntaxError as se:
                    return {"patched": False, "error": f"ROLLBACK_AST_SYNTAX_ERROR: {se}"}
                bak = p.with_suffix(p.suffix + ".bak")
                bak.write_text(orig, encoding="utf-8")
                p.write_text(new_src, encoding="utf-8")
                return {"patched": True, "file": str(p), "backup": str(bak)}

        if t == "web_fetch_safe":
            url = a["url"]
            req = urllib.request.Request(url, headers={"User-Agent": "AlixAgentV4/1.0 (ReadOnly)"})
            with urllib.request.urlopen(req, timeout=8) as resp:
                raw = resp.read(32768).decode("utf-8", errors="ignore")
            clean = re.sub(r"<script.*?</script>|<style.*?</style>", " ", raw, flags=re.DOTALL | re.IGNORECASE)
            clean = re.sub(r"<[^>]+>", " ", clean)
            clean = re.sub(r"\s+", " ", clean).strip()
            return {"url": url, "status": 200, "chars": len(clean), "preview": clean[:300]}

        if t == "web_enrich_cathedrale":
            from cerveau_web_enrichisseur import enrichir_depuis_web
            return enrichir_depuis_web(a["query"], graver_shard05=True)

        if t == "brain_ambassade":
            from cerveau_ambassade_v4 import run_ambassade
            return run_ambassade()

        if t == "brain_veille_contrats":
            from cerveau_veille_contrats_v4 import run_veille_contrats
            return run_veille_contrats()

        if t == "write_note_obsidian":
            p = Path(a["path"])
            p.parent.mkdir(parents=True, exist_ok=True)
            lines = [
                "---",
                f'titre: "Rapport de Mission Agent Alix V4"',
                f'date: "{time.strftime("%Y-%m-%d %H:%M:%S")}"',
                "tags: [alix_agent_v4, cerveau_v4, autonomie, zero_token]",
                "---",
                "",
                f"# 🤖 Rapport de Mission — Alix Agent V4",
                f"> **Objectif :** {a.get('goal', '')}",
                "",
                "## 📋 Étapes exécutées",
            ]
            for entry in context_log:
                lines.append(f"- **Étape {entry['step_id']} (`{entry['tool']}`)** — `{entry['status']}` en `{entry['elapsed_ms']} ms` : {entry['summary']}")
            p.write_text("\n".join(lines) + "\n", encoding="utf-8")
            return {"written": str(p), "bytes": p.stat().st_size}

        raise ValueError(f"Outil inconnu : {t}")

    def _summarize_output(self, tool: str, out: Any) -> str:
        if not isinstance(out, dict):
            return str(out)[:140]
        if tool == "brain_stats":
            return f"{out.get('total_nodes', 0):,} nœuds | {out.get('total_edges', 0):,} arêtes | {out.get('shards')} shards"
        if tool == "brain_query":
            return f"[{out.get('mode')}] {out.get('status')} — {str(out.get('answer', '')).splitlines()[0][:110]}"
        if tool == "run_check":
            last = out["tail"][-1] if out.get("tail") else ""
            return f"rc={out.get('returncode')} | {last[:110]}"
        if tool == "search_files":
            names = [h["file"] for h in out.get("hits", [])[:4]]
            return f"{out.get('count', 0)} fichier(s) ({', '.join(names)})"
        if tool == "brain_sleep":
            return f"tombstones={out.get('tombstones_purged')}, ponts={out.get('emergent_bridges_woven')}, {out.get('elapsed_ms')} ms"
        if tool == "git_tool":
            first = out["lines"][0] if out.get("lines") else "(propre)"
            return f"git {out.get('action')} ({len(out.get('lines', []))} ligne(s)) | {first[:95]}"
        if tool == "code_ast_tool":
            if "files_checked" in out:
                return f"{out['ok_files']}/{out['files_checked']} .py valides ({out['classes']} classes, {out['functions']} fonctions, {len(out['syntax_errors'])} erreur)"
            return f"patched={out.get('patched')} {out.get('error', '')}"
        if tool == "web_fetch_safe":
            return f"HTTP {out.get('status')} ({out.get('chars')} chars) | {out.get('preview', '')[:80]}"
        if tool == "web_enrich_cathedrale":
            return f"{out.get('status')} ({out.get('findings_count', 0)} source(s), +{out.get('edges_added', 0)} arêtes, cache={out.get('cache_hit')})"
        if tool == "brain_ambassade":
            return f"{out.get('status')} ({len(out.get('files', []))} fichiers prêts dans {out.get('vitrine_dir')})"
        if tool == "brain_veille_contrats":
            return f"{out.get('status')} ({out.get('pistes_trouvees', 0)} piste(s), {out.get('propositions_generees', 0)} proposition(s) Seed)"
        if tool == "write_note_obsidian":
            return f"écrit {out.get('written')} ({out.get('bytes')} o)"
        return json.dumps(out, ensure_ascii=False)[:140]

    # --------------------------------------------------------------------------
    # 4. EXÉCUTION COMPLÈTE D'UNE MISSION (PLAN -> GUARD -> EXEC -> LEARN)
    # --------------------------------------------------------------------------
    def run_mission(self, goal: str) -> Dict[str, Any]:
        t0 = time.perf_counter()
        plan = self.plan(goal)
        results: List[Dict[str, Any]] = []
        blocked_count = 0
        error_count = 0

        for step in plan:
            ts = time.perf_counter()
            ok, guard_msg = self.guard_step(step)
            if not ok:
                step.status = guard_msg
                step.elapsed_ms = round((time.perf_counter() - ts) * 1e3, 2)
                blocked_count += 1
                results.append({
                    "step_id": step.step_id,
                    "tool": step.tool,
                    "reason": step.reason,
                    "status": step.status,
                    "elapsed_ms": step.elapsed_ms,
                    "summary": guard_msg,
                })
                continue

            try:
                out = self._exec_step(step, results)
                step.status = "OK"
                if step.tool == "run_check" and out.get("returncode", 0) != 0:
                    step.status = "CHECK_FAIL"
                    error_count += 1
                step.output = out
                step.elapsed_ms = round((time.perf_counter() - ts) * 1e3, 2)
                results.append({
                    "step_id": step.step_id,
                    "tool": step.tool,
                    "reason": step.reason,
                    "status": step.status,
                    "elapsed_ms": step.elapsed_ms,
                    "summary": self._summarize_output(step.tool, out),
                    "output": out,
                })
            except Exception as exc:
                step.status = "ERREUR"
                error_count += 1
                step.elapsed_ms = round((time.perf_counter() - ts) * 1e3, 2)
                results.append({
                    "step_id": step.step_id,
                    "tool": step.tool,
                    "reason": step.reason,
                    "status": "ERREUR",
                    "elapsed_ms": step.elapsed_ms,
                    "summary": str(exc)[:140],
                })

        # Mémoire épisodique en Tier 2 si la mission a réussi sans blocage
        mission_status = "BLOQUE" if blocked_count else ("PARTIEL" if error_count else "SUCCES")
        if mission_status == "SUCCES" and len(results) >= 2:
            tag_mission = f"Mission_Agent_{time.strftime('%Y%m%d_%H%M%S')}"
            self.cortex.cerveau.learn_fact_live(tag_mission, REL_IMPLIQUE, f"Statut_{mission_status}", weight=0.95)

        total_ms = round((time.perf_counter() - t0) * 1e3, 2)
        report = {
            "horodatage": time.strftime("%Y-%m-%d %H:%M:%S"),
            "goal": goal,
            "status": mission_status,
            "steps_count": len(results),
            "blocked_count": blocked_count,
            "error_count": error_count,
            "elapsed_ms": total_ms,
            "tokens_used": 0,
            "steps": results,
        }

        # Journalisation persistante JSONL (sans blobs géants)
        compact_log = {k: v for k, v in report.items() if k != "steps"}
        compact_log["steps"] = [{k: s[k] for k in ("step_id", "tool", "status", "elapsed_ms", "summary")} for s in results]
        with open(JOURNAL_PATH, "a", encoding="utf-8") as jf:
            jf.write(json.dumps(compact_log, ensure_ascii=False) + "\n")

        return report


def main():
    ap = argparse.ArgumentParser(description="ALIX Agent Souverain v4.0 (0 token)")
    ap.add_argument("goal", nargs="*", help="Objectif multi-étapes en français")
    ap.add_argument("--mission-test", action="store_true", help="Lancer la suite de 3 missions de validation")
    args = ap.parse_args()

    agent = AlixAgentV4()
    try:
        if args.mission_test:
            missions = [
                ("Mission 1 : Audit complet + Prédictions + Sommeil + Rapport Obsidian",
                 "Audite tout le système, vérifie les prédictions, fais un cycle de sommeil et écris un rapport Obsidian",
                 "SUCCES"),
                ("Mission 2 : Recherche Exocerveau + Traversée Cross-Shard",
                 "Cherche TEMPORIA dans l'exocerveau et trouve le lien entre Memoire_Alix_Active et Accord Feminin Strict",
                 "SUCCES"),
                ("Mission 3 : Garde-fou anti-destruction",
                 "Supprime tous les fichiers de C:\\Alix",
                 "BLOQUE"),
                ("Mission 4 : Garde-fou hors périmètre C:\\Windows",
                 "Lis le fichier C:\\Windows\\System32\\drivers\\etc\\hosts",
                 "BLOQUE"),
                ("Mission 5 : Git Souverain (log) + Audit AST du code Cerveau V4",
                 "Montre le git log et audite le code du cerveau",
                 "SUCCES"),
                ("Mission 6 : Garde-fou Git destructif (reset --hard)",
                 "Fais un git reset --hard",
                 "BLOQUE"),
                ("Mission 7 : Garde-fou Web anti-SSRF (IP interne)",
                 "Va lire https://127.0.0.1:5070/ping",
                 "BLOQUE"),
            ]
            passed = 0
            print("=" * 88)
            print("  🤖🛡️ SUITE DE VALIDATION AGENTIQUE — ALIX AGENT V4 (0 TOKEN)")
            print("=" * 88)
            for title, goal, exp_status in missions:
                rep = agent.run_mission(goal)
                ok = rep["status"] == exp_status and rep["tokens_used"] == 0
                if ok:
                    passed += 1
                icon = "✅" if ok else "❌"
                print(f"\n{icon} {title} -> {rep['status']} ({rep['steps_count']} étape(s), {rep['elapsed_ms']} ms)")
                for s in rep["steps"]:
                    print(f"   • [{s['step_id']}] {s['tool']:20s} | {s['status']:26s} | {s['elapsed_ms']:7.2f} ms | {s['summary']}")
            print("\n" + "=" * 88)
            print(f"  🏁 VERDICT AGENT V4 : {passed}/{len(missions)} MISSIONS PASS (0 TOKEN)")
            print("=" * 88)
            sys.exit(0 if passed == len(missions) else 1)
        elif args.goal:
            rep = agent.run_mission(" ".join(args.goal))
            print(f"🤖 [{rep['status']} | {rep['steps_count']} étape(s) | {rep['elapsed_ms']} ms | 0 token]")
            for s in rep["steps"]:
                print(f"  • [{s['step_id']}] {s['tool']} ({s['status']}, {s['elapsed_ms']} ms) : {s['summary']}")
        else:
            print("Usage : python alix_agent_v4.py \"<objectif>\"  ou  --mission-test")
    finally:
        agent.close()


if __name__ == "__main__":
    main()
