#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
================================================================================
  🔥⚡ ALIX BOUCLE ACTIVE DE CONQUÊTE DES FRONTIÈRES (V17.4 — C99 PUR, 0 GPU)
================================================================================
  Grimpe automatiquement et en sécurité sur 5 frontières mathématiques :
    1. N-Reines géantes (Sinz O(N^2))      : 150 -> 200 -> 250 -> 300 ...
    2. Théorème des 4 Couleurs (planaire)  : 10k -> 25k -> 50k -> 100k ...
    3. Discrepance d'Erdős (C=2, <= 1160)  : 800 -> 850 -> 900 -> 950 ...
    4. Schur 5 couleurs (S(5) = 160)       : 130 -> 132 -> 134 -> ...
    5. Pythagore 3 couleurs (ouvert !)     : 2.0M -> 2.5M -> 3.0M ...

  Garde-fous matériels :
    - Mutex singleton Windows (zéro doublon)
    - Contrôle RAM (psutil < 80 %) avant chaque palier
    - Vérification indépendante 100 % obligatoire avant gravure d'un record
    - Journal persistant dans Obsidian (`Journal_Conquetes_Frontiere_Alix.md`)
    - Arrêt propre par Ctrl+C ou fichier `STOP_BOUCLE_FRONTIERE`

  Usage :
    python alix_boucle_frontiere.py --cycles 1      # 1 passe d'escalade
    python alix_boucle_frontiere.py --continu       # Boucle continue souveraine
================================================================================
"""
from __future__ import annotations

import argparse
import ctypes
import json
import sys
import time
from datetime import datetime
from pathlib import Path

import psutil

CERVEAU_DIR = Path(r"C:\Alix\Cerveau_Alix_V4")
CORE_DIR = CERVEAU_DIR / "c_alix_core"
for _p in (str(CERVEAU_DIR), str(CORE_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from expedition_frontiere_v17_2 import build_schur_symbreak, solve_pythagorean_3color
from expedition_frontiere_v17_3 import (
    solve_erdos_discrepancy_c2,
    solve_giant_nqueens,
    solve_planar_4color,
)
from alix_logomate import AlixLogomate

STATE_FILE = CERVEAU_DIR / "etat_boucle_frontiere.json"
STOP_FILE = CERVEAU_DIR / "STOP_BOUCLE_FRONTIERE"
JOURNAL_MD = Path(r"C:\Alix\SAUVEGARDE_ALIX\Cerveau Alix\Journal_Conquetes_Frontiere_Alix.md")

DEFAULT_STATE = {
    "nqueens_best": 150,
    "nqueens_step": 50,
    "planar4c_best": 10000,
    "planar4c_step": 15000,
    "erdos_c2_best": 800,
    "erdos_c2_step": 50,
    "schur5_best": 130,
    "schur5_step": 2,
    "pythagore3_best": 2000000,
    "pythagore3_step": 500000,
    "total_records": 0,
    "history": [],
}


def acquire_singleton():
    if sys.platform != "win32":
        return True
    k32 = ctypes.windll.kernel32
    h = k32.CreateMutexW(None, False, "Local\\Alix_Boucle_Frontiere_Singleton")
    if h and k32.GetLastError() == 183:
        k32.CloseHandle(h)
        return None
    return h


def load_state() -> dict:
    if STATE_FILE.exists():
        try:
            st = json.loads(STATE_FILE.read_text(encoding="utf-8"))
            for k, v in DEFAULT_STATE.items():
                st.setdefault(k, v)
            return st
        except Exception:
            pass
    return dict(DEFAULT_STATE)


def save_state(st: dict) -> None:
    STATE_FILE.write_text(json.dumps(st, indent=2, ensure_ascii=False), encoding="utf-8")


def append_journal(line: str) -> None:
    JOURNAL_MD.parent.mkdir(parents=True, exist_ok=True)
    if not JOURNAL_MD.exists():
        JOURNAL_MD.write_text(
            "# 🔥 Journal des Conquêtes de Frontière — Alix Hadès C99 (0 GPU, 0 Token)\n\n"
            "| Horodatage | Frontière | Nouveau Record | Taille | Temps C99 | Vérifié |\n"
            "|---|---|---|---|---|---|\n",
            encoding="utf-8",
        )
    with open(JOURNAL_MD, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def ram_ok(max_pct: float = 80.0) -> Tuple[bool, float]:
    pct = psutil.virtual_memory().percent
    return pct < max_pct, pct


def run_one_cycle(st: dict, alix: AlixLogomate, allow_heavy_pyth: bool = False) -> int:
    wins = 0
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # 1. N-REINES GÉANTES
    ok_ram, pct = ram_ok(80.0)
    if ok_ram and st["nqueens_best"] < 400:
        target = st["nqueens_best"] + st["nqueens_step"]
        r = solve_giant_nqueens(target)
        if r["sat"] and r["verified"]:
            st["nqueens_best"] = target
            st["total_records"] += 1
            wins += 1
            msg = f"| {now_str} | N-Reines | **{target}-Reines** | {r['vars']:,} vars | {r['solve_ms']:.1f} ms | 100% |"
            append_journal(msg)
            st["history"].append({"ts": now_str, "type": "nqueens", "val": target, "ms": r["solve_ms"]})
            print(f"  [RECORD] {target}-Reines VERIF=True ({r['vars']:,} vars) en {r['solve_ms']:.1f} ms !", flush=True)
        else:
            print(f"  [LIMITE] {target}-Reines non conclu ({r['solve_ms']:.1f} ms)", flush=True)

    # 2. THÉORÈME DES 4 COULEURS (TRIANGULATION PLANAIRE MAXIMALE)
    ok_ram, pct = ram_ok(80.0)
    if ok_ram and st["planar4c_best"] < 150_000:
        target = st["planar4c_best"] + st["planar4c_step"]
        r = solve_planar_4color(target)
        if r["sat"] and r["verified"]:
            st["planar4c_best"] = target
            st["total_records"] += 1
            wins += 1
            msg = f"| {now_str} | 4-Couleurs Planaire | **{target:,} sommets** | {r['edges']:,} arêtes | {r['solve_ms']:.1f} ms | 100% |"
            append_journal(msg)
            st["history"].append({"ts": now_str, "type": "planar4c", "val": target, "ms": r["solve_ms"]})
            print(f"  [RECORD] 4-Couleurs {target:,} sommets ({r['edges']:,} aretes) VERIF=True en {r['solve_ms']:.1f} ms !", flush=True)
        else:
            print(f"  [LIMITE] 4-Couleurs {target:,} non conclu ({r['solve_ms']:.1f} ms)", flush=True)

    # 3. DISCREPANCE D'ERDŐS (C = 2, BORNE ABSOLUE N = 1160)
    ok_ram, pct = ram_ok(80.0)
    if ok_ram and st["erdos_c2_best"] < 1160:
        target = min(1160, st["erdos_c2_best"] + st["erdos_c2_step"])
        r = solve_erdos_discrepancy_c2(target, max_conflicts=200_000)
        if r["sat"] and r["verified"]:
            st["erdos_c2_best"] = target
            st["total_records"] += 1
            wins += 1
            msg = f"| {now_str} | Erdős Discrepancy C=2 | **N = {target}** | {r['vars']:,} vars | {r['solve_ms']:.1f} ms | max_disc=2 |"
            append_journal(msg)
            st["history"].append({"ts": now_str, "type": "erdos_c2", "val": target, "ms": r["solve_ms"]})
            print(f"  [RECORD] Erdos C=2 N={target} VERIF=True (max_disc=2, {r['vars']:,} vars) en {r['solve_ms']:.1f} ms !", flush=True)
        else:
            # Réduire le pas pour s'approcher finement de la frontière réelle
            st["erdos_c2_step"] = max(10, st["erdos_c2_step"] // 2)
            print(f"  [FRONTIERE] Erdos C=2 N={target} budget atteint ({r['solve_ms']:.1f} ms) -> pas ajuste a {st['erdos_c2_step']}", flush=True)

    # 4. SCHUR 5 COULEURS (S(5) = 160)
    ok_ram, pct = ram_ok(80.0)
    if ok_ram and st["schur5_best"] < 160:
        target = min(160, st["schur5_best"] + st["schur5_step"])
        nv, cl = build_schur_symbreak(target, 5)
        res = alix.resoudre_cnf_entier_certifie(
            clauses=cl, nom=f"Schur5_SymBreak_1..{target}", max_conflicts=120_000, max_flips=10_000_000
        )
        if res.statut == "PROUVE_SAT":
            st["schur5_best"] = target
            st["total_records"] += 1
            wins += 1
            msg = f"| {now_str} | Schur 5-couleurs | **1..{target}** | {nv} vars, {len(cl):,} cl | {res.elapsed_ms:.1f} ms | SHA-256 |"
            append_journal(msg)
            st["history"].append({"ts": now_str, "type": "schur5", "val": target, "ms": res.elapsed_ms})
            print(f"  [RECORD] Schur 5-col 1..{target} PROUVE_SAT (SHA-256) en {res.elapsed_ms:.1f} ms !", flush=True)
        else:
            st["schur5_step"] = 1
            print(f"  [FRONTIERE] Schur 5-col 1..{target} : {res.statut} ({res.elapsed_ms:.1f} ms)", flush=True)

    # 5. PYTHAGORE 3 COULEURS (optionnel lourd si RAM < 72 %)
    ok_ram_h, pct = ram_ok(72.0)
    if allow_heavy_pyth and ok_ram_h and st["pythagore3_best"] < 5_000_000:
        target = st["pythagore3_best"] + st["pythagore3_step"]
        r = solve_pythagorean_3color(target)
        if r["sat"] and r["verified"]:
            st["pythagore3_best"] = target
            st["total_records"] += 1
            wins += 1
            msg = f"| {now_str} | Pythagore 3-couleurs | **1..{target:,}** | {r['triples']:,} triplets, {r['vars']:,} vars | {r['solve_ms']:.1f} ms | 100% |"
            append_journal(msg)
            st["history"].append({"ts": now_str, "type": "pythagore3", "val": target, "ms": r["solve_ms"]})
            print(f"  [RECORD] Pythagore 3-col 1..{target:,} ({r['triples']:,} triplets) VERIF=True en {r['solve_ms']:.1f} ms !", flush=True)

    st["history"] = st["history"][-100:]
    save_state(st)
    return wins


def main():
    ap = argparse.ArgumentParser(description="Boucle active de conquête des frontières Alix Hadès C99")
    ap.add_argument("--cycles", type=int, default=1, help="Nombre de cycles d'escalade (défaut: 1)")
    ap.add_argument("--continu", action="store_true", help="Mode continu jusqu'à Ctrl+C ou fichier STOP_BOUCLE_FRONTIERE")
    ap.add_argument("--pause", type=int, default=5, help="Pause en secondes entre cycles en mode continu")
    ap.add_argument("--pythagore", action="store_true", help="Inclure l'escalade lourde Pythagore > 2M")
    args = ap.parse_args()

    mutex = acquire_singleton()
    if mutex is None:
        print("[Singleton] Une boucle frontière tourne déjà. Sortie propre.")
        return

    alix = AlixLogomate()
    st = load_state()
    print("=" * 92)
    print(f"  ALIX BOUCLE FRONTIERE V17.4 | RAM={psutil.virtual_memory().percent:.1f}% | Mode={'CONTINU' if args.continu else f'{args.cycles} cycle(s)'}")
    print(f"  Records actuels : {st['nqueens_best']}-Reines | 4C={st['planar4c_best']:,} | Erdos={st['erdos_c2_best']} | Schur5={st['schur5_best']} | Pyth3={st['pythagore3_best']:,}")
    print("=" * 92, flush=True)

    cycle = 0
    try:
        while True:
            if STOP_FILE.exists():
                print("[STOP] Fichier STOP_BOUCLE_FRONTIERE détecté. Arrêt propre.")
                break
            cycle += 1
            print(f"\n--- Cycle #{cycle} ---", flush=True)
            wins = run_one_cycle(st, alix, allow_heavy_pyth=args.pythagore)
            print(f"--- Fin Cycle #{cycle} : +{wins} nouveau(x) record(s) | Total={st['total_records']} ---", flush=True)
            if not args.continu and cycle >= args.cycles:
                break
            time.sleep(args.pause)
    except KeyboardInterrupt:
        print("\n[STOP] Arrêt propre demandé par l'artisan.")


if __name__ == "__main__":
    main()
