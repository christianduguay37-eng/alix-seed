#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  alix_traducteur_sens_pont.py — PONT PRINCIPAL TRADUCTEUR_SENS v1.0 -> ALIX
================================================================================
  Branche le traducteur de sens 100 % déterministe (0 LLM, C:\Alix\Traducteur_Sens)
  directement en tête du Bus Unifié d'Alix et de la Trame Unifiée KSIL×KAIROS×ALIX-IR.

  Pipeline :
    Phrase humaine (QC / FR / EN)
      -> Traducteur_Sens.traduire()       (0 LLM, ~1 ms, contrat OK/AMBIGUOUS/OUT_OF_CORE/PARSE_ERROR)
      -> Traducteur_Sens.vers_trame()     (encapsulation KSIL × KAIROS × ALIX-IR)
      -> normaliser_trame_v2_runtime() + valider_trame_v2()
      -> executer_trame_v2()              (résolution déterministe Alix, 0 LLM)

  Contrat d'honnêteté :
    - Aucun calcul dans le traducteur.
    - Si Traducteur_Sens renvoie AMBIGUOUS, AMBIGUOUS_INPUT, OUT_OF_CORE ou PARSE_ERROR,
      le pont propage exactement ce statut + la clarification sans jamais forcer une lecture.
================================================================================
"""
from __future__ import annotations

import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

ALIX_ROOT = Path(r"C:\Alix")
if str(ALIX_ROOT) not in sys.path:
    sys.path.insert(0, str(ALIX_ROOT))

from Traducteur_Sens.traduire import traduire as traduire_sens, vers_trame
from alix_trame_unifiee import (
    executer_trame_v2,
    normaliser_trame_v2_runtime,
    valider_trame_v2,
)


def traducteur_sens_disponible() -> bool:
    return (ALIX_ROOT / "Traducteur_Sens" / "traduire.py").exists()


def traduire_et_executer_sens(
    problem: str,
    choices: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """
    Traduit une phrase humaine via Traducteur_Sens (0 LLM) puis exécute la Trame V2
    dans les moteurs déterministes d'Alix si la fiche est `OK`.
    """
    t0 = time.perf_counter()
    fiche = traduire_sens(problem)
    dt_trad_ms = (time.perf_counter() - t0) * 1000.0

    if fiche.statut != "OK" or not fiche.ir:
        return {
            "backend": "TRADUCTEUR_SENS_V1_0LLM",
            "device": "CPU_DETERMINISTE",
            "translate_ms": round(dt_trad_ms, 2),
            "exec_ms": 0.0,
            "total_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            "status": fiche.statut,
            "result": None,
            "proof": [],
            "trame": None,
            "fiche": fiche.to_dict(),
            "clarification": fiche.clarification,
            "drapeaux": fiche.drapeaux,
            "error": fiche.erreur or fiche.statut,
        }

    trame = vers_trame(fiche)
    trame, meta_warns = normaliser_trame_v2_runtime(trame)
    ok_v, v_errs = valider_trame_v2(trame)

    te = time.perf_counter()
    exec_res = (
        executer_trame_v2(trame, choices=choices)
        if ok_v
        else {"ok": False, "error": "; ".join(v_errs)}
    )
    dt_exec_ms = (time.perf_counter() - te) * 1000.0

    return {
        "backend": "TRADUCTEUR_SENS_V1_0LLM",
        "device": "CPU_DETERMINISTE",
        "translate_ms": round(dt_trad_ms, 2),
        "exec_ms": round(dt_exec_ms, 2),
        "total_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        "status": "VALIDE" if exec_res.get("ok") else "ERREUR_EXECUTION_TRAME",
        "result": exec_res.get("result"),
        "proof": exec_res.get("proof", []),
        "domaine": (trame.get("ir") or {}).get("dom"),
        "trame": trame,
        "meta_warnings": meta_warns,
        "meta_kairos_ksil": exec_res.get("meta_kairos_ksil"),
        "exec": exec_res,
        "fiche": fiche.to_dict(),
        "drapeaux": fiche.drapeaux,
        "non_dit": fiche.non_dit,
        "error": None if exec_res.get("ok") else exec_res.get("error"),
    }


if __name__ == "__main__":
    import json

    q = " ".join(sys.argv[1:]).strip() or "Trouve la somme des bases entieres b >= 2 telles que 17_b divise 97_b."
    out = traduire_et_executer_sens(q)
    print(json.dumps({k: out[k] for k in ("backend", "status", "domaine", "result", "translate_ms", "exec_ms", "error")}, ensure_ascii=False, indent=2))
