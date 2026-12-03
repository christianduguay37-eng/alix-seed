#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  🦅🎯 BANC HORUS AVEUGLE (20 TÂCHES INÉDITES — ZÉRO CALIBRAGE)
================================================================================
  Test de généralisation réel après forge du Pilier 15 (Wikipédia FR+EN) :
  20 questions totalement nouvelles, couvrant culture générale, science, Québec,
  constantes NIST, suites OEIS, algèbre, logique et anti-hallucination.
================================================================================
"""

from __future__ import annotations

import json
import re
import statistics
import sys
import time
import unicodedata
from pathlib import Path
from typing import Callable, Dict, List

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

from alix_cortex_v4 import AlixCortexV4


def _norm(s: str) -> str:
    n = unicodedata.normalize("NFKD", s.lower())
    return "".join(c for c in n if not unicodedata.combining(c))


def _ans(r: Dict) -> str:
    return _norm(str(r.get("answer", "")) + " " + json.dumps(r.get("raw", ""), ensure_ascii=False))


def _has(r: Dict, needles: List[str]) -> bool:
    hay = _ans(r)
    return any(_norm(n) in hay for n in needles)


TESTS: List[tuple[str, str, Callable[[Dict], bool]]] = [
    ("B01", "Qui est Marie Curie ?", lambda r: _has(r, ["nobel", "polonium", "radium", "radioactiv"])),
    ("B02", "Qu'est-ce que l'ADN ?", lambda r: _has(r, ["desoxyribonucleique", "deoxyribonucleic", "genetic", "genetique", "molecule"])),
    ("B03", "Parle-moi de Rimouski", lambda r: _has(r, ["quebec", "bas-saint-laurent", "saint-laurent", "ville"])),
    ("B04", "Parle-moi de la Gaspésie", lambda r: _has(r, ["peninsule", "quebec", "saint-laurent", "gaspe"])),
    ("B05", "Quelle est la capitale du Canada ?", lambda r: _has(r, ["ottawa"])),
    ("B06", "Quelle est la capitale de la France ?", lambda r: _has(r, ["paris"])),
    ("B07", "Qu'est-ce que Saturne ?", lambda r: _has(r, ["anneau", "ring", "planete", "planet", "soleil", "sun"])),
    ("B08", "Qui était Isaac Newton ?", lambda r: _has(r, ["gravitation", "gravity", "physic", "mathemat", "lois du mouvement"])),
    ("B09", "Quelle est la constante de Planck ?", lambda r: _has(r, ["6.626", "planck"])),
    ("B10", "Identifie la suite 1, 1, 2, 3, 5, 8, 13", lambda r: _has(r, ["fibonacci"])),
    ("B11", "Si 5x - 12 = 38, combien vaut x ?", lambda r: re.search(r"\b10\b", _ans(r)) is not None),
    ("B12", "Une voiture roule à 120 km/h pendant 3 heures et demie, quelle distance parcourt-elle ?", lambda r: "420" in _ans(r)),
    ("B13", "Combien font 35 multiplié par 18 moins 30 ?", lambda r: "600" in _ans(r)),
    ("B14", "Si j'ai 90 dollars et que j'en donne un tiers, combien il m'en reste ?", lambda r: "60" in _ans(r)),
    ("B15", "Tous les métaux conduisent. Le cuivre est un métal. Est-ce que le cuivre conduit ?", lambda r: _has(r, ["oui", "conduis"])),
    ("B16", "Aucun poisson ne vole. Une truite est un poisson. Une truite vole-t-elle ?", lambda r: _has(r, ["non"])),
    ("B17", "Si la batterie meurt, le téléphone s'éteint. Si le téléphone s'éteint, l'alarme ne sonne pas. Que se passe-t-il si la batterie meurt ?", lambda r: _has(r, ["alarme ne sonne pas"])),
    ("B18", "Qui est le roi de la planète Pluton en 2055 ?", lambda r: r.get("mode") == "HORS_GRAPHE" or r.get("status") == "INCONNU"),
    ("B19", "Parle-moi de Kraxon-42_Invente", lambda r: r.get("mode") == "HORS_GRAPHE" or r.get("status") == "INCONNU"),
    ("B20", "Qu'est-ce que l'ADN mitochondrial ou la mitose ?", lambda r: _has(r, ["mitos", "cell", "division", "chromosome", "mitochondri"])),
]


def main():
    cortex = AlixCortexV4(THIS_DIR, enable_npu=False)
    passed = 0
    lats = []
    fails = []
    t_all = time.perf_counter()
    try:
        for tid, q, fn in TESTS:
            t0 = time.perf_counter()
            res = cortex.ask(q, include_imaginaire=False)
            dt = round((time.perf_counter() - t0) * 1e3, 2)
            lats.append(dt)
            ok = False
            try:
                ok = bool(fn(res))
            except Exception:
                ok = False
            if ok:
                passed += 1
            else:
                fails.append((tid, res.get("mode"), q, str(res.get("answer", "")).replace("\n", " | ")[:110]))
    finally:
        cortex.close()

    print("=" * 78)
    print(f"🎯 BANC HORUS AVEUGLE (20 TÂCHES INÉDITES) : {passed}/{len(TESTS)} ({100*passed/len(TESTS):.1f} %)")
    print(f"   p50={statistics.median(lats):.2f} ms | total={time.perf_counter() - t_all:.3f} s | 0 token | 0 % GPU")
    if fails:
        print("-" * 78)
        for tid, mode, q, prev in fails:
            print(f"   ❌ {tid} [{mode}] « {q} » -> {prev}")
    print("=" * 78)


if __name__ == "__main__":
    main()
