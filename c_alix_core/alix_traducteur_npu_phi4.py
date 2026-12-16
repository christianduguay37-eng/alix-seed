#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
alix_traducteur_npu_phi4.py — V26.0 : TRADUCTEUR SÉMANTIQUE PUR EN 2 ÉTAGES SUR NPU
Architecture Souveraine Christian Duguay & Alix :
  Étape 1 (NPU, ~1 s)  : Classifie le domaine Alix-IR parmi les 8 domaines canoniques.
  Étape 2 (NPU, ~4-8 s): Traduit la phrase humaine dans la grammaire Alix-IR DU SEUL
                         domaine choisi (zéro résolution, zéro calcul, zéro algorithme!).
  Étape 3 (CPU, ~1 ms) : Le Moteur Déterministe d'Alix (`alix_langage_ir.executer_alix_ir`)
                         applique les lois mathématiques/physiques/logiques et PROUVE
                         la réponse exacte (0 hallucination).
"""
from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from alix_langage_ir import ALIX_IR_DOMAIN_LIST, ALIX_IR_DOMAIN_SPECS, executer_alix_ir

MODEL_DIR = Path(r"C:\Alix\Modeles_OpenVINO\Phi-4-mini-instruct-int4-gq-ov")
CACHE_DIR = Path(r"C:\Alix\Modeles_OpenVINO\cache_ov")

ROUTER_SYSTEM_PROMPT = (
    "Classify the user's question into EXACTLY ONE ALIX-IR domain name from this list:\n"
    "- ARITHMETIQUE_ALGEBRE : integers, number bases, divisibility, modular arithmetic, sums, algebra equations\n"
    "- GEOMETRIE_2D : triangles, points, lines, segments, reflections, midpoints, polygons, areas, lengths\n"
    "- PHYSIQUE_MECANIQUE : physics, collisions, disks, balls, masses, velocity, energy, forces, friction\n"
    "- OPTIMISATION_LP : maximize or minimize a linear function under linear inequalities\n"
    "- CONTRAINTES_SMT : boolean logic puzzles, scheduling constraints, SAT/incompatibility rules\n"
    "- CAUSALITE_SIGNEE : cause-and-effect chains, ecological/systemic feedback loops\n"
    "- CHIMIE_STOICHIOMETRIE : chemical reactions, balancing molecules and atoms\n"
    "- LOGIQUE_LMH : modal, epistemic, or temporal logic formulas\n"
    "Output ONLY the single uppercase domain name, nothing else."
)

TRANSLATOR_BASE_PROMPT = (
    "You are a pure semantic translator from English/French into ALIX-IR JSON. "
    "NEVER solve, calculate, simplify, or guess the answer. "
    "Transcribe every entity, number, constraint, and goal faithfully into JSON.\n\n"
)

_PIPE = None
_DEVICE_USED = None


def get_npu_pipeline():
    global _PIPE, _DEVICE_USED
    if _PIPE is not None:
        return _PIPE, _DEVICE_USED
    if not MODEL_DIR.exists():
        raise FileNotFoundError(f"Modele NPU introuvable : {MODEL_DIR}")
    import openvino_genai as ovg

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    for dev in ("NPU", "GPU", "CPU"):
        try:
            if dev == "NPU":
                pipe = ovg.LLMPipeline(
                    str(MODEL_DIR),
                    "NPU",
                    CACHE_DIR=str(CACHE_DIR),
                    MAX_PROMPT_LEN=1024,
                    MIN_RESPONSE_LEN=512,
                )
            else:
                pipe = ovg.LLMPipeline(str(MODEL_DIR), dev)
            _PIPE = pipe
            _DEVICE_USED = dev
            return _PIPE, _DEVICE_USED
        except Exception as exc:
            print(f"  [Traducteur] Echec chargement {dev} : {exc}", flush=True)
    raise RuntimeError("Impossible de charger Phi-4-mini sur NPU/GPU/CPU.")


def _extract_json_ir(text: str) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    raw = str(text).strip()
    m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", raw, flags=re.S | re.I)
    cand = m.group(1).strip() if m else raw
    if not cand.startswith("{"):
        start = cand.find("{")
        end = cand.rfind("}")
        if start != -1 and end > start:
            cand = cand[start : end + 1]
    cand = re.sub(r"//[^\n]*", "", cand)
    cand = re.sub(r",\s*([}\]])", r"\1", cand)
    try:
        obj = json.loads(cand)
        if isinstance(obj, dict):
            return obj, None
        return None, "JSON racine non-objet"
    except Exception as exc:
        return None, f"JSONDecodeError: {exc}"


_DOMAIN_KEYWORDS: Dict[str, Tuple[str, ...]] = {
    "PHYSIQUE_MECANIQUE": (
        "velocity", "vitesse", "collision", "collide", "elastic", "elastique", "friction", "frottement",
        "disk", "disks", "disque", "disques", "mass", "masse", "momentum", "kinetic", "force",
        "acceleration", "gravity", "gravite", "pendulum", "spring", "ressort", "projectile",
    ),
    "GEOMETRIE_2D": (
        "triangle", "quadrilateral", "quadrilatere", "polygon", "polygone", "heptagon", "heptagone",
        "hexagon", "pentagon", "rectangle", "square", "carre", "circle", "cercle", "area", "aire",
        "reflection", "reflexion", "midpoint", "milieu", "collinear", "colineaire", "side ", "cote ",
        "angle", "perimeter", "perimetre", "vertex", "vertices", "sommet",
    ),
    "ARITHMETIQUE_ALGEBRE": (
        "integer", "integers", "entier", "entiers", "divisor", "diviseur", "divisible", "divise",
        "base ", "bases ", "modulo", "remainder", "reste", "prime", "premier", "polynomial", "polynome",
        "equation", "sum of all", "somme de", "product of", "produit de", "digit", "chiffre",
    ),
    "OPTIMISATION_LP": (
        "maximize", "maximiser", "minimize", "minimiser", "subject to", "sous contraintes", "linear program",
    ),
    "CHIMIE_STOICHIOMETRIE": (
        "stoichiometr", "moles", "molecule", "chemical reaction", "reaction chimique", "balance the equation",
    ),
    "CAUSALITE_SIGNEE": (
        "causal", "feedback loop", "boucle de retroaction", "ecosystem", "predator", "predateur",
    ),
    "LOGIQUE_LMH": (
        "modal", "epistemic", "epistemique", "necessary", "necessarily", "possible that", "tautolog",
    ),
    "CONTRAINTES_SMT": (
        "schedule", "ordonnancement", "incompatible", "sudoku", "queens", "reines", "coloring", "coloriage",
    ),
}


def _classifier_domaine_npu(pipe, problem: str) -> Tuple[str, float]:
    t0 = time.perf_counter()
    pl = " " + problem.lower() + " "
    # 1. Routeur lexical déterministe sur les 8 domaines scientifiques (0.05 ms, 0 token)
    scores: Dict[str, int] = {}
    for dom, kws in _DOMAIN_KEYWORDS.items():
        sc = sum(1 for kw in kws if kw in pl)
        if sc > 0:
            scores[dom] = sc
    if scores:
        best_dom = max(scores, key=lambda d: scores[d])
        return best_dom, (time.perf_counter() - t0) * 1000.0

    # 2. Repli NPU si aucun mot-clé clair
    import openvino_genai as ovg
    cfg = ovg.GenerationConfig()
    cfg.max_new_tokens = 16
    cfg.do_sample = False

    prompt = f"<|system|>{ROUTER_SYSTEM_PROMPT}<|end|><|user|>{problem.strip()}<|end|><|assistant|>"
    raw = str(pipe.generate(prompt, cfg)).strip().upper()
    dt = (time.perf_counter() - t0) * 1000.0
    for d in ALIX_IR_DOMAIN_LIST:
        if d in raw:
            return d, dt
    return "ARITHMETIQUE_ALGEBRE", dt


def traduire_en_alix_ir_npu(problem: str, max_repairs: int = 1) -> Dict[str, Any]:
    """Traduction sémantique pure en 2 étages (Routeur -> Schéma ciblé) sur NPU."""
    pipe, dev = get_npu_pipeline()
    import openvino_genai as ovg

    # Étage 1 : Domaine Alix-IR
    domaine, dt_route = _classifier_domaine_npu(pipe, problem)
    domain_spec = ALIX_IR_DOMAIN_SPECS.get(domaine, ALIX_IR_DOMAIN_SPECS["ARITHMETIQUE_ALGEBRE"])
    sys_prompt = TRANSLATOR_BASE_PROMPT + domain_spec

    # Étage 2 : Remplissage déclaratif ciblé sur CE seul domaine
    cfg = ovg.GenerationConfig()
    cfg.max_new_tokens = 380
    cfg.do_sample = False

    prompt = f"<|system|>{sys_prompt}<|end|><|user|>{problem.strip()}<|end|><|assistant|>"
    t_gen = time.perf_counter()
    raw_out = str(pipe.generate(prompt, cfg))
    dt_gen = dt_route + (time.perf_counter() - t_gen) * 1000.0

    ir_obj, err = _extract_json_ir(raw_out)
    repairs = 0
    while ir_obj is None and repairs < max_repairs:
        repairs += 1
        repair_prompt = (
            f"<|system|>{sys_prompt}<|end|>"
            f"<|user|>{problem.strip()}\n\n"
            f"JSON error: {err}. Output ONLY one valid ```json ... ``` object.<|end|><|assistant|>"
        )
        t_r = time.perf_counter()
        raw_out = str(pipe.generate(repair_prompt, cfg))
        dt_gen += (time.perf_counter() - t_r) * 1000.0
        ir_obj, err = _extract_json_ir(raw_out)

    if isinstance(ir_obj, dict) and not ir_obj.get("domaine"):
        ir_obj["domaine"] = domaine

    return {
        "device": dev,
        "domaine_route": domaine,
        "translate_ms": round(dt_gen, 1),
        "repairs": repairs,
        "ir": ir_obj,
        "raw_out": raw_out,
        "parse_error": err,
        "sys_prompt": sys_prompt,
    }


def traduire_et_resoudre_npu(problem: str, choices: Optional[List[str]] = None, max_repairs: int = 1) -> Dict[str, Any]:
    """
    Pipeline V26.0 complet :
      1. Phi-4-mini sur NPU classifie le domaine puis traduit en `Alix-IR` JSON pur.
      2. Alix (`executer_alix_ir`) prouve et calcule le résultat exact.
    """
    t0 = time.perf_counter()
    tr = traduire_en_alix_ir_npu(problem, max_repairs=max_repairs)

    if tr["ir"] is None:
        return {
            "device": tr["device"],
            "domaine_route": tr["domaine_route"],
            "translate_ms": tr["translate_ms"],
            "total_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            "repairs": tr["repairs"],
            "ir": None,
            "exec": {"ok": False, "error": tr["parse_error"], "exec_ms": 0.0},
            "status": "ERREUR_TRADUCTION_JSON",
            "result": None,
            "proof": [],
        }

    exec_res = executer_alix_ir(tr["ir"], choices=choices)

    if not exec_res.get("ok") and tr["repairs"] < max_repairs:
        pipe, _ = get_npu_pipeline()
        import openvino_genai as ovg
        cfg = ovg.GenerationConfig()
        cfg.max_new_tokens = 380
        cfg.do_sample = False
        err_msg = str(exec_res.get("error", "Schema error"))[:160]
        repair_prompt = (
            f"<|system|>{tr['sys_prompt']}<|end|>"
            f"<|user|>{problem.strip()}\n\n"
            f"Validator error: {err_msg}. Fix the JSON strictly following the schema above.<|end|><|assistant|>"
        )
        t_r = time.perf_counter()
        raw_r = str(pipe.generate(repair_prompt, cfg))
        tr["translate_ms"] = round(tr["translate_ms"] + (time.perf_counter() - t_r) * 1000.0, 1)
        tr["repairs"] += 1
        ir2, _ = _extract_json_ir(raw_r)
        if ir2 is not None:
            tr["ir"] = ir2
            exec_res = executer_alix_ir(ir2, choices=choices)

    return {
        "device": tr["device"],
        "domaine_route": tr["domaine_route"],
        "translate_ms": tr["translate_ms"],
        "total_ms": round((time.perf_counter() - t0) * 1000.0, 1),
        "repairs": tr["repairs"],
        "ir": tr["ir"],
        "exec": exec_res,
        "status": "VALIDE" if exec_res.get("ok") else "ERREUR_EXECUTION_IR",
        "result": exec_res.get("result"),
        "proof": exec_res.get("proof", []),
    }


if __name__ == "__main__":
    r = traduire_et_resoudre_npu("Find the sum of all integers x between 1 and 100 that are divisible by both 3 and 5.")
    print(f"Device={r['device']} | domaine={r['domaine_route']} | translate={r['translate_ms']} ms | exec={r['exec'].get('exec_ms')} ms | status={r['status']} | RESULT={r['result']}")
    print("--- ALIX-IR TRADUIT ---")
    print(json.dumps(r["ir"], indent=2, ensure_ascii=False))
    for step in r.get("proof", []):
        print(f"  [PREUVE ALIX] {step}")
