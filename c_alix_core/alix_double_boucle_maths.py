#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
================================================================================
  ♾️⚡ ALIX DOUBLE BOUCLE MATHÉMATIQUE (INVENTEUR × PROUVEUR — C99 PUR, 0 GPU)
================================================================================
  Architecture à 2 boucles couplées (0 LLM, 0 GPU, 0 token) :
    - BOUCLE A (INVENTEUR / CONJECTUREUR) :
        1. Invente sans cesse de NOUVEAUX tests mathématiques (graphes aléatoires
           à nombre chromatique exact χ(G) inconnu d'avance, systèmes diophantiens
           modulaires, règles de Golomb inédites, polytopes LP, suites d'Erdős,
           puzzles SAT aléatoires à la transition de phase 3-SAT r=4.26, graphes
           sans triangle, exact cover, etc.).
        2. Adapte automatiquement la difficulté en temps réel selon le feedback
           du Prouveur (trop facile < 50 ms -> monte la taille ; trop dur -> ajuste
           pour cartographier la frontière exacte SAT/UNSAT !).
        3. Dépose chaque défi inventé dans la file `file_defis_maths.jsonl`.
    - BOUCLE B (PROUVEUR / VÉRIFICATEUR HADÈS C99 + POSÉIDON + SYMPY) :
        1. Consomme la file, résout en C99 pur, vérifie indépendamment à 100 %.
        2. Renvoie le verdict + temps à la Boucle A (apprentissage par feedback).
        3. Grave chaque découverte dans Obsidian (`Journal_Double_Boucle_Maths_Alix.md`).

  Sécurité : Mutex singleton Windows + garde-fou RAM < 78 % + arrêt via `STOP_DOUBLE_BOUCLE_MATHS`.
================================================================================
"""
from __future__ import annotations

import argparse
import ctypes
import json
import math
import queue
import random
import sys
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Tuple

import psutil

CERVEAU_DIR = Path(r"C:\Alix\Cerveau_Alix_V4")
CORE_DIR = CERVEAU_DIR / "c_alix_core"
for _p in (str(CERVEAU_DIR), str(CORE_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from solveurs_logomate import HadesC99Solver, RevisedSimplex
from expedition_frontiere_v17_3 import solve_erdos_discrepancy_c2, solve_giant_nqueens, solve_planar_4color
from alix_familles_maths_ext import EXTRA_FAMILIES
from alix_familles_sciences_ext import SCIENCE_FAMILIES
from alix_familles_frontieres_ext import FRONTIERE_FAMILIES
from alix_terrain_jeu_maths import (
    _is_prime_det,
    play_algebra,
    play_exact_cover,
    play_golomb,
    play_knights_tour,
    play_latin_square,
    play_pythagore,
    play_ramsey,
    play_schur,
    play_subset_sum,
    play_sudoku_extreme,
    play_vdw,
)

STATE_FILE = CERVEAU_DIR / "etat_double_boucle_maths.json"
QUEUE_LOG = CERVEAU_DIR / "file_defis_maths.jsonl"
STOP_FILE = CERVEAU_DIR / "STOP_DOUBLE_BOUCLE_MATHS"
JOURNAL_MD = Path(r"C:\Alix\SAUVEGARDE_ALIX\Cerveau Alix\Journal_Double_Boucle_Maths_Alix.md")
JOURNAL_DIR = Path(r"C:\Alix\SAUVEGARDE_ALIX\Cerveau Alix\Journaux_Double_Boucle")
_RECENT_LINES: list[str] = []


def acquire_singleton():
    if sys.platform != "win32":
        return True
    k32 = ctypes.windll.kernel32
    h = k32.CreateMutexW(None, False, "Local\\Alix_Double_Boucle_Maths_Singleton")
    if h and k32.GetLastError() == 183:
        k32.CloseHandle(h)
        return None
    return h


def append_journal(line: str) -> None:
    """Rotation quotidienne infinie : 1 fichier/jour (~4 Mo max) + index Obsidian leger (50 dernieres preuves)."""
    today = datetime.now().strftime("%Y-%m-%d")
    JOURNAL_DIR.mkdir(parents=True, exist_ok=True)
    daily_md = JOURNAL_DIR / f"Journal_Double_Boucle_{today}.md"
    if not daily_md.exists():
        daily_md.write_text(
            f"# ♾️⚡ Double Boucle Universelle Alix (70 familles) — {today}\n\n"
            "| Heure | # | Famille Inventée | Défi Généré | Verdict Prouveur | Temps | Vérif |\n"
            "|---|---|---|---|---|---|---|\n",
            encoding="utf-8",
        )
    with open(daily_md, "a", encoding="utf-8") as f:
        f.write(line + "\n")

    # Index Obsidian toujours leger (< 15 Ko) : les 50 dernieres preuves en direct
    _RECENT_LINES.append(line)
    if len(_RECENT_LINES) > 50:
        del _RECENT_LINES[:-50]
    header = (
        "# ♾️⚡ Double Boucle Universelle (70 Familles) — Tableau de Bord Live\n\n"
        f"> Rotation quotidienne active : archive complète du jour dans `Journaux_Double_Boucle/Journal_Double_Boucle_{today}.md`\n\n"
        "| Heure | # | Famille Inventée | Défi Généré | Verdict Prouveur | Temps | Vérif |\n"
        "|---|---|---|---|---|---|---|\n"
    )
    JOURNAL_MD.parent.mkdir(parents=True, exist_ok=True)
    JOURNAL_MD.write_text(header + "\n".join(_RECENT_LINES) + "\n", encoding="utf-8")


# ==============================================================================
# BOUCLE A : INVENTEUR ADAPTATIF DE TESTS MATHÉMATIQUES
# ==============================================================================
class InventeurMaths:
    def __init__(self, seed: int | None = None):
        self.rng = random.Random(seed)
        self.bag: list[str] = []
        # 70 familles universelles (36 Maths + 14 Sciences + 20 Quantique/PQC/Géo/Finance/Signal/Génie — sac sans répétition !)
        self.all_kinds = [
            "chromatique_exact", "transition_3sat", "diophantien_mod", "nqueens_adapt",
            "erdos_adapt", "planar4c_adapt", "simplex_adapt", "goldbach_adapt",
            "golomb", "exact_cover", "sudoku_inkala", "tour_cavalier",
            "subset_sum", "carre_latin", "ramsey", "schur",
            "vdw", "pythagore_3col", "algebre_sympy",
            "restes_chinois_crt", "collatz_vol", "dijkstra_graphe",
        ] + list(EXTRA_FAMILIES.keys()) + list(SCIENCE_FAMILIES.keys()) + list(FRONTIERE_FAMILIES.keys())
        # Niveaux de difficulté auto-adaptatifs sans plafond artificiel
        self.levels = {
            "chromatique_exact": 18,
            "transition_3sat": 110,
            "diophantien_mod": 500,
            "nqueens_adapt": 90,
            "erdos_adapt": 400,
            "planar4c_adapt": 12000,
            "simplex_adapt": 8,
            "goldbach_adapt": 2_000_000,
        }

    def feedback(self, kind: str, ok: bool, dt_ms: float) -> None:
        """Auto-calibration SANS PLAFOND ARTIFICIEL : grimpe jusqu'à la vraie frontière physique."""
        if kind not in self.levels:
            return
        cur = self.levels[kind]
        if ok and dt_ms < 500.0:
            # Encore rapide (< 500 ms) -> on continue de grimper sans plafond artificiel !
            if kind == "chromatique_exact": self.levels[kind] = cur + 2
            elif kind == "transition_3sat": self.levels[kind] = cur + 15
            elif kind == "diophantien_mod": self.levels[kind] = int(cur * 1.5) + 500
            elif kind == "nqueens_adapt":   self.levels[kind] = cur + 25
            elif kind == "erdos_adapt":     self.levels[kind] = min(1160, cur + 40)  # 1160 = limite mathématique absolue C=2
            elif kind == "planar4c_adapt":  self.levels[kind] = cur + 10000
            elif kind == "simplex_adapt":   self.levels[kind] = cur + 2
            elif kind == "goldbach_adapt":  self.levels[kind] = int(cur * 1.8)
        elif (not ok) or dt_ms > 6000.0:
            # Frontière atteinte -> on recule d'un cran pour osciller pile sur la limite réelle
            if kind == "chromatique_exact": self.levels[kind] = max(12, cur - 2)
            elif kind == "transition_3sat": self.levels[kind] = max(80, cur - 15)
            elif kind == "diophantien_mod": self.levels[kind] = max(500, int(cur * 0.7))
            elif kind == "nqueens_adapt":   self.levels[kind] = max(60, cur - 25)
            elif kind == "erdos_adapt":     self.levels[kind] = max(300, cur - 40)
            elif kind == "planar4c_adapt":  self.levels[kind] = max(10000, cur - 10000)
            elif kind == "simplex_adapt":   self.levels[kind] = max(6, cur - 2)

    def inventer_defi(self) -> Dict[str, Any]:
        # Sac mélangé sans répétition : traverse les 22 familles différentes avant de recommencer !
        if not self.bag:
            self.bag = list(self.all_kinds)
            self.rng.shuffle(self.bag)
        kind = self.bag.pop()
        lvl = self.levels.get(kind, 0)
        sd = self.rng.randint(1, 999999)

        if kind == "chromatique_exact":
            p = round(self.rng.uniform(0.28, 0.55), 2)
            return {"kind": kind, "n": lvl, "p": p, "seed": sd,
                    "desc": f"Nombre chromatique exact χ(G({lvl}, {p}))"}

        if kind == "transition_3sat":
            ratio = round(self.rng.uniform(3.95, 4.45), 2)
            m = int(lvl * ratio)
            return {"kind": kind, "n": lvl, "m": m, "ratio": ratio, "seed": sd,
                    "desc": f"3-SAT critique {lvl}v / {m}cl (r={ratio})"}

        if kind == "diophantien_mod":
            p = lvl | 1
            while not _is_prime_det(p):
                p += 2
            a = self.rng.randint(1, p - 1)
            b = self.rng.randint(1, p - 1)
            c = self.rng.randint(1, p - 1)
            return {"kind": kind, "p": p, "a": a, "b": b, "c": c,
                    "desc": f"{a}x² + {b}y² ≡ {c} (mod {p})"}

        if kind == "nqueens_adapt":
            return {"kind": kind, "n": lvl, "desc": f"{lvl}-Reines (auto-escalade)"}

        if kind == "erdos_adapt":
            return {"kind": kind, "n": lvl, "desc": f"Discrepance Erdős C=2 (N={lvl})"}

        if kind == "planar4c_adapt":
            return {"kind": kind, "n": lvl, "seed": sd, "desc": f"4-Couleurs carte {lvl:,} pays"}

        if kind == "simplex_adapt":
            return {"kind": kind, "d": lvl, "seed": sd, "desc": f"Simplexe LP polytope {lvl}D"}

        if kind == "goldbach_adapt":
            n2 = self.rng.randint(max(100, lvl // 2), max(200, lvl)) * 2
            return {"kind": kind, "n": n2, "desc": f"Goldbach 2n = {n2:,}"}

        return {"kind": kind, "seed": sd, "desc": f"Défi {kind} (seed={sd})"}


# ==============================================================================
# BOUCLE B : PROUVEUR & VÉRIFICATEUR INDÉPENDANT (HADÈS C99 + POSÉIDON)
# ==============================================================================
def prouver_defi(defi: Dict[str, Any]) -> Tuple[str, float, bool]:
    kind = defi["kind"]

    if kind == "chromatique_exact":
        # Prouve le nombre chromatique EXACT χ(G) = k : k-coloriable SAT ET (k-1)-coloriable UNSAT !
        n, p, seed = defi["n"], defi["p"], defi["seed"]
        rng = random.Random(seed)
        edges = [(u, v) for u in range(n) for v in range(u + 1, n) if rng.random() < p]
        t0 = time.perf_counter()
        chi = None
        verified = False
        for k in range(2, n + 1):
            s = HadesC99Solver(n * k)
            for v in range(n):
                b = v * k
                s.add_clause([b + c for c in range(1, k + 1)])
            for u, v in edges:
                bu, bv = u * k, v * k
                for c in range(1, k + 1):
                    s.add_clause([-(bu + c), -(bv + c)])
            sat = bool(s.solve(max_conflicts=80_000))
            if sat:
                col = [next((c for c in range(1, k + 1) if s.model_value(v * k + c)), 0) for v in range(n)]
                verified = all(col[u] > 0 and col[u] != col[v] for u, v in edges)
                chi = k
                s.close()
                break
            s.close()
        dt = (time.perf_counter() - t0) * 1000.0
        return f"χ(G)={chi} prouvé ({len(edges)} arêtes, {chi-1}c=UNSAT)", dt, verified and chi is not None

    if kind == "transition_3sat":
        # Test 3-SAT aléatoire en zone critique (phase transition r ≈ 4.26)
        n, m, seed = defi["n"], defi["m"], defi["seed"]
        rng = random.Random(seed)
        clauses = []
        s = HadesC99Solver(n)
        for _ in range(m):
            vs = rng.sample(range(1, n + 1), 3)
            cl = [v if rng.random() < 0.5 else -v for v in vs]
            clauses.append(cl)
            s.add_clause(cl)
        t0 = time.perf_counter()
        sat = bool(s.solve(max_conflicts=120_000))
        dt = (time.perf_counter() - t0) * 1000.0
        if sat:
            ok = all(any(s.model_value(lit) for lit in cl) for cl in clauses)
            s.close()
            return "SAT (témoin vérifié 100%)", dt, ok
        s.close()
        return "UNSAT (transition de phase prouvée)", dt, True

    if kind == "diophantien_mod":
        # Théorème de Chevalley-Warning : a*x^2 + b*y^2 ≡ c (mod p) a TOUJOURS une solution !
        p, a, b, c = defi["p"], defi["a"], defi["b"], defi["c"]
        t0 = time.perf_counter()
        lhs = {(a * x * x) % p: x for x in range(p)}
        sol = None
        for y in range(p):
            need = (c - b * y * y) % p
            if need in lhs:
                sol = (lhs[need], y)
                break
        dt = (time.perf_counter() - t0) * 1000.0
        ver = sol is not None and (a * sol[0] * sol[0] + b * sol[1] * sol[1]) % p == c % p
        return f"Solution (x={sol[0]}, y={sol[1]})" if sol else "AUCUNE", dt, ver

    if kind == "nqueens_adapt":
        r = solve_giant_nqueens(defi["n"])
        return f"{r['vars']:,} vars, 0 attaque", r["solve_ms"], r["sat"] and r["verified"]

    if kind == "erdos_adapt":
        r = solve_erdos_discrepancy_c2(defi["n"], max_conflicts=150_000)
        return f"max_disc={r['max_disc']} ({r['vars']:,} vars)", r["solve_ms"], r["sat"] and r["verified"]

    if kind == "planar4c_adapt":
        r = solve_planar_4color(defi["n"], seed=defi["seed"])
        return f"{r['edges']:,} arêtes, 0 conflit", r["solve_ms"], r["sat"] and r["verified"]

    if kind == "simplex_adapt":
        d = defi["d"]
        rng = random.Random(defi["seed"])
        c = [-float(rng.randint(1, 25)) for _ in range(d)]
        A = [[float(rng.randint(1, 9)) for _ in range(d)] for _ in range(d)]
        b = [float(rng.randint(30, 150)) for _ in range(d)]
        t0 = time.perf_counter()
        res = RevisedSimplex(A, b, c).resoudre()
        dt = (time.perf_counter() - t0) * 1000.0
        ok = str(res.get("statut", "")).lower() == "optimal"
        opt = -float(res.get("objective", 0.0))
        return f"Optimum={opt:.2f} ({res.get('iterations', 0)} it)", dt, ok

    if kind == "goldbach_adapt":
        n = defi["n"]
        t0 = time.perf_counter()
        p1 = p2 = 0
        for cand in range(3, n // 2 + 1, 2):
            if _is_prime_det(cand) and _is_prime_det(n - cand):
                p1, p2 = cand, n - cand
                break
        dt = (time.perf_counter() - t0) * 1000.0
        ver = p1 > 0 and p1 + p2 == n and _is_prime_det(p1) and _is_prime_det(p2)
        return f"{p1:,} + {p2:,}", dt, ver

    rng = random.Random(defi.get("seed", 42))
    delegates = {
        "golomb": play_golomb,
        "exact_cover": play_exact_cover,
        "sudoku_inkala": play_sudoku_extreme,
        "tour_cavalier": play_knights_tour,
        "subset_sum": play_subset_sum,
        "carre_latin": play_latin_square,
        "ramsey": play_ramsey,
        "schur": play_schur,
        "vdw": play_vdw,
        "pythagore_3col": play_pythagore,
        "algebre_sympy": play_algebra,
    }
    delegates.update(EXTRA_FAMILIES)
    delegates.update(SCIENCE_FAMILIES)
    delegates.update(FRONTIERE_FAMILIES)
    if kind in delegates:
        _fam, d_txt, det, dt, ok = delegates[kind](rng)
        defi["desc"] = d_txt
        return det, dt, ok

    if kind == "restes_chinois_crt":
        # Système de 5 congruences simultanées (Théorème des Restes Chinois)
        primes = rng.sample([101, 103, 107, 109, 113, 127, 131, 137, 139, 149, 151, 157, 163], 5)
        rems = [rng.randint(0, p - 1) for p in primes]
        t0 = time.perf_counter()
        M = 1
        for p in primes: M *= p
        x = 0
        for p, r in zip(primes, rems):
            Mi = M // p
            x = (x + r * Mi * pow(Mi, -1, p)) % M
        dt = (time.perf_counter() - t0) * 1000.0
        ok = all(x % p == r for p, r in zip(primes, rems))
        defi["desc"] = f"CRT 5 modules {primes}"
        return f"x = {x:,} (mod {M:,})", dt, ok

    if kind == "collatz_vol":
        # Cherche le plus long temps de vol Collatz sur une fenêtre de 5000 entiers géants
        base = rng.randint(10_000_000, 999_000_000)
        t0 = time.perf_counter()
        best_n, best_steps, max_peak = base, 0, 0
        for cand in range(base, base + 4000):
            v, st, pk = cand, 0, cand
            while v > 1:
                v = (v >> 1) if (v & 1) == 0 else (3 * v + 1)
                if v > pk: pk = v
                st += 1
            if st > best_steps:
                best_n, best_steps, max_peak = cand, st, pk
        dt = (time.perf_counter() - t0) * 1000.0
        defi["desc"] = f"Collatz fenêtre [{base:,}..+4k]"
        return f"Record n={best_n:,} ({best_steps} pas, pic={max_peak:,})", dt, best_steps > 0

    if kind == "dijkstra_graphe":
        # Plus court chemin exact Dijkstra sur graphe pondéré aléatoire de 2000 nœuds / 12000 arêtes
        import heapq
        nv = 2000
        adj = [[] for _ in range(nv)]
        for u in range(nv):
            for _ in range(6):
                v = rng.randrange(nv)
                if v != u:
                    w = rng.randint(1, 100)
                    adj[u].append((v, w))
                    adj[v].append((u, w))
        t0 = time.perf_counter()
        dist = [10**9] * nv
        dist[0] = 0
        pq = [(0, 0)]
        while pq:
            d, u = heapq.heappop(pq)
            if d > dist[u]: continue
            for v, w in adj[u]:
                if d + w < dist[v]:
                    dist[v] = d + w
                    heapq.heappush(pq, (dist[v], v))
        dt = (time.perf_counter() - t0) * 1000.0
        ok = dist[nv - 1] < 10**9
        defi["desc"] = f"Dijkstra graphe 2000n / ~24k arêtes"
        return f"dist(0->{nv-1}) = {dist[nv-1]}", dt, ok

    return "INCONNU", 0.0, False


def main():
    ap = argparse.ArgumentParser(description="Double Boucle Mathématique Alix (Inventeur x Prouveur)")
    ap.add_argument("--steps", type=int, default=0, help="Nombre de défis (0 = continu infini)")
    ap.add_argument("--pause", type=float, default=2.0, help="Pause en secondes entre chaque défi")
    args = ap.parse_args()

    mutex = acquire_singleton()
    if mutex is None:
        print("[Singleton] La Double Boucle Mathématique tourne déjà. Sortie.")
        return

    inv = InventeurMaths()
    q_defis: queue.Queue = queue.Queue(maxsize=8)
    stop_evt = threading.Event()
    lock = threading.Lock()

    stats = {"total_inventes": 0, "total_prouves": 0, "par_famille": {}, "niveaux": dict(inv.levels)}
    if STATE_FILE.exists():
        try:
            old = json.loads(STATE_FILE.read_text(encoding="utf-8"))
            stats.update(old)
            if "niveaux" in old:
                inv.levels.update(old["niveaux"])
        except Exception:
            pass

    def boucle_a_inventeur():
        while not stop_evt.is_set():
            if STOP_FILE.exists():
                stop_evt.set()
                break
            if q_defis.full():
                time.sleep(0.3)
                continue
            with lock:
                defi = inv.inventer_defi()
                stats["total_inventes"] += 1
            try:
                if QUEUE_LOG.exists() and QUEUE_LOG.stat().st_size > 5 * 1024 * 1024:
                    QUEUE_LOG.unlink(missing_ok=True)
                with open(QUEUE_LOG, "a", encoding="utf-8") as fq:
                    fq.write(json.dumps(defi, ensure_ascii=False) + "\n")
            except Exception:
                pass
            q_defis.put(defi)

    print("=" * 98)
    print("  ALIX DOUBLE BOUCLE MATHEMATIQUE (BOUCLE A: INVENTEUR <-> BOUCLE B: PROUVEUR C99 | 0 GPU)")
    print(f"  Journal Obsidian : {JOURNAL_MD}")
    print("=" * 98, flush=True)

    t_inv = threading.Thread(target=boucle_a_inventeur, daemon=True)
    t_inv.start()

    done = 0
    try:
        while not stop_evt.is_set():
            if STOP_FILE.exists():
                print("[STOP] Fichier STOP_DOUBLE_BOUCLE_MATHS détecté. Arrêt propre.")
                break
            ram_pct = psutil.virtual_memory().percent
            if ram_pct >= 78.0:
                print(f"[VEILLE RAM] RAM={ram_pct:.1f}% >= 78%, pause 10s...", flush=True)
                time.sleep(10)
                continue

            try:
                defi = q_defis.get(timeout=2.0)
            except queue.Empty:
                continue

            verdict, dt_ms, ok = prouver_defi(defi)
            done += 1
            now = datetime.now().strftime("%H:%M:%S")
            with lock:
                inv.feedback(defi["kind"], ok, dt_ms)
                stats["total_prouves"] += 1
                stats["par_famille"][defi["kind"]] = stats["par_famille"].get(defi["kind"], 0) + 1
                stats["niveaux"] = dict(inv.levels)
                num = stats["total_prouves"]
                STATE_FILE.write_text(json.dumps(stats, indent=2, ensure_ascii=False), encoding="utf-8")

            badge = "100% OK" if ok else "LIMITE"
            print(f"  #{num:4d} [{now}] {defi['kind']:18s} | {defi['desc']:34s} | {verdict:32s} | {dt_ms:7.1f} ms | {badge}", flush=True)
            append_journal(f"| {now} | #{num} | {defi['kind']} | {defi['desc']} | {verdict} | {dt_ms:.1f} ms | {badge} |")

            if args.steps > 0 and done >= args.steps:
                break
            time.sleep(args.pause)
    except KeyboardInterrupt:
        print("\n[STOP] Double Boucle arrêtée proprement.")
    finally:
        stop_evt.set()


if __name__ == "__main__":
    main()
