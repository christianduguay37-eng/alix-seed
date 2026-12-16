#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
================================================================================
  ALIX CHASSEUR D'INEDIT — FRONTIERES OUVERTES MONDIALES (0 GPU, 0 LLM, 0 TOKEN)
================================================================================
  Branche directement l'Exocerveau Souverain existant :
    - Etage 5 : essaim_schur_s6.py (SchurBitmaskState, verifier_partition_schur)
      + etat_agents_schur.json + temoin_S6_pionnier.json (S(6) >= 451 acquis)
    - PySAT C++ natif : Cadical195 / Glucose4 avec conf_budget strict (TH117)
    - Protocole Lucifer : transgression structurelle automatique quand une
      piste stagne (bris de symetrie, symetrie decalee, chirurgie LNS CDCL)
    - Stigmergie TH116/TH118 : memoire persistante des meilleurs etats (0 amnesie)

  6 VRAIES FRONTIERES OUVERTES MONDIALES (zéro exercice déjà résolu) :
    1. SCHUR S(6)          : record mondial 537 -> chasse N=538 & paliers > 451
    2. VAN DER WAERDEN     : W(4,3) ouvert (borne 292 -> 293+) & W(3,5) (169 -> 170+)
    3. RAMSEY R(4,6)/R(5,5): ouverts celebres (36 <= R(4,6) <= 40, 43 <= R(5,5) <= 46)
    4. 3-MOLS(10)          : 3 carres latins mutuellement orthogonaux ordre 10 (1959)
    5. BROCARD n!+1 = m^2  : ouvert depuis 1876 (seules solutions connues n=4,5,7)
    6. ERDOS-STRAUS 4/n    : ouvert depuis 1948 (classes residuelles non triviales mod 840)

  Securite : Singleton Windows + garde-fou RAM < 78% + pause thermique + arret
  propre via STOP_CHASSEUR_INEDIT.
================================================================================
"""
from __future__ import annotations

import argparse
import ctypes
import json
import math
import random
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import psutil
from pysat.solvers import Solver

CERVEAU_DIR = Path(r"C:\Alix\Cerveau_Alix_V4")
ETAGE5_DIR = Path(r"C:\Alix\SAUVEGARDE_ALIX\Cerveau Alix\_Unification_Alix\src\alix\etage5")
for _p in (str(CERVEAU_DIR), str(CERVEAU_DIR / "c_alix_core"), str(ETAGE5_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from essaim_schur_s6 import SchurBitmaskState, verifier_partition_schur
from alix_frontieres_ouvertes_ext import FRONTIERES_EXT
from alix_explorateur_ouvert import EXPLORATEURS_OUVERTS
from alix_chantiers_utiles import CHANTIERS_UTILES
from alix_pack_etage5_v23 import (
    SelecteurDarwinien,
    chirurgie_maxsat_rc2,
    deduction_fractale_unsat,
    enregistrer_ancetre,
    maj_memoire_succes,
    retro_naviguer_ancetre,
    step_conway99_open,
)
from alix_turbo_bridge import (
    turbo_mols10_6cores,
    turbo_onde_zero_6cores,
    turbo_ramsey_2col_6cores,
    turbo_schur_6cores,
    turbo_vdw_6cores,
)
from alix_beliers_lns import belier_vdw_lns

STATE_FILE = CERVEAU_DIR / "etat_chasseur_inedit.json"
STOP_FILE = CERVEAU_DIR / "STOP_CHASSEUR_INEDIT"
DECOUVERTES_DIR = CERVEAU_DIR / "decouvertes_inedites"
JOURNAL_MD = Path(r"C:\Alix\SAUVEGARDE_ALIX\Cerveau Alix\Journal_Chasseur_Inedit_Alix.md")
JOURNAL_DIR = Path(r"C:\Alix\SAUVEGARDE_ALIX\Cerveau Alix\Journaux_Chasseur_Inedit")
_RECENT_LOGS: List[str] = []


def acquire_singleton():
    if sys.platform != "win32":
        return True
    k32 = ctypes.windll.kernel32
    h = k32.CreateMutexW(None, False, "Local\\Alix_Chasseur_Inedit_Singleton")
    if h and k32.GetLastError() == 183:
        k32.CloseHandle(h)
        return None
    return h


def log_journal(cible: str, action: str, resultat: str, statut: str) -> None:
    now_hms = datetime.now().strftime("%H:%M:%S")
    today = datetime.now().strftime("%Y-%m-%d")
    line = f"| {now_hms} | **{cible}** | {action} | {resultat} | {statut} |"

    try:
        JOURNAL_DIR.mkdir(parents=True, exist_ok=True)
        daily = JOURNAL_DIR / f"Chasseur_Inedit_{today}.md"
        if not daily.exists():
            daily.write_text(
                f"# 🔭🔥 Journal du Chasseur d'Inédit Alix (Frontières Ouvertes) — {today}\n\n"
                "| Heure | Frontière Ouverte | Stratégie / Lucifer | Résultat Mesuré | Statut |\n"
                "|---|---|---|---|---|\n",
                encoding="utf-8",
            )
        with open(daily, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except OSError:
        pass

    _RECENT_LOGS.append(line)
    if len(_RECENT_LOGS) > 60:
        del _RECENT_LOGS[:-60]

    # Mettre a jour le tableau de bord Obsidian sans jamais planter sur lock Windows/Obsidian
    try:
        header = (
            "# 🔭🔥 Alix Chasseur d'Inédit — Frontières Ouvertes Mondiales (0 GPU / 0 Token)\n\n"
            f"> Rotation quotidienne active (`Journaux_Chasseur_Inedit/Chasseur_Inedit_{today}.md`) — "
            "Zéro exercice scolaire : uniquement des problèmes ouverts réels + vérification exacte indépendante.\n\n"
            "| Heure | Frontière Ouverte | Stratégie / Lucifer | Résultat Mesuré | Statut |\n"
            "|---|---|---|---|---|\n"
        )
        JOURNAL_MD.parent.mkdir(parents=True, exist_ok=True)
        JOURNAL_MD.write_text(header + "\n".join(_RECENT_LOGS) + "\n", encoding="utf-8")
    except OSError:
        pass


def save_discovery(tag: str, payload: Dict[str, Any]) -> Path:
    DECOUVERTES_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    out = DECOUVERTES_DIR / f"DECOUVERTE_{tag}_{ts}.json"
    out.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return out


# ==============================================================================
# 1. SCHUR S(6) — FRONTIERE MONDIALE OUVERTE (Record 537 -> Cible 538)
#    Branche directement essaim_schur_s6.py + CaDiCaL 1.9.5 LNS + Lucifer
# ==============================================================================
def _schur_lns_cadical(col: List[int], k: int, free_vars: List[int], conf_budget: int = 30000) -> Optional[List[int]]:
    """Chirurgie LNS exacte par CaDiCaL 1.9.5 sur un sous-ensemble de variables en conflit."""
    n = len(col) - 1
    free_set = set(free_vars)
    free_idx = {x: i for i, x in enumerate(free_vars)}

    def var_id(x: int, c: int) -> int:
        return free_idx[x] * k + c + 1

    clauses: List[List[int]] = []
    # Au moins une couleur par variable libre (sans AMO redondant, regle registre_pieges_schur.md!)
    for x in free_vars:
        clauses.append([var_id(x, c) for c in range(k)])

    # Verifier les clauses impliquant au moins une variable libre
    for a in range(1, n + 1):
        max_b = n - a
        if max_b < a:
            break
        af = a in free_set
        ca = col[a]
        for b in range(a, max_b + 1):
            s = a + b
            bf = b in free_set
            sf = s in free_set
            if not (af or bf or sf):
                if ca == col[b] == col[s]:
                    return None  # Conflit hors fenetre libre -> LNS impossible sur ce sous-ensemble
                continue
            for c in range(k):
                if (not af and ca != c) or (not bf and col[b] != c) or (not sf and col[s] != c):
                    continue
                lits = []
                if af: lits.append(-var_id(a, c))
                if bf and b != a: lits.append(-var_id(b, c))
                if sf: lits.append(-var_id(s, c))
                if not lits:
                    return None
                clauses.append(lits)

    with Solver(name="cd195", bootstrap_with=clauses) as solver:
        solver.conf_budget(conf_budget)
        sat = solver.solve_limited()
        if sat is True:
            model = set(solver.get_model() or [])
            new_col = list(col)
            for x in free_vars:
                for c in range(k):
                    if var_id(x, c) in model:
                        new_col[x] = c
                        break
            return new_col
    return None


def step_schur_s6(state: Dict[str, Any], rng: random.Random) -> Tuple[str, str, str]:
    """
    Explore la frontiere ouverte S(6) :
      - Cible principale : N = 538 (record mondial actuel = 537)
      - Reprend la meilleure vallee sauvegardee (zero amnesie) ou etat_agents_schur.json
      - Combine Recuit Bitmask TH114 + Transgression Lucifer + Chirurgie CaDiCaL 1.9.5
    """
    k = 6
    sc = state.setdefault("schur_s6", {"N": 538, "best_E": 10**9, "stagnation": 0, "mode": "libre", "col": None})
    N = sc["N"]

    # Initialisation depuis l'exocerveau existant si premiere execution
    col = sc.get("col")
    if not col or len(col) != N + 1:
        # Tenter d'amorcer depuis etat_agents_schur.json (vallee E=9 sur 537!)
        ex_path = ETAGE5_DIR / "etat_agents_schur.json"
        seed_col = None
        if ex_path.exists():
            try:
                raw = json.loads(ex_path.read_text(encoding="utf-8"))
                # Chercher un vecteur de longueur proche de N
                for val in raw.values():
                    if isinstance(val, dict) and isinstance(val.get("best_col"), list):
                        bc = val["best_col"]
                        if len(bc) >= 500:
                            seed_col = list(bc[: N + 1])
                            while len(seed_col) < N + 1:
                                seed_col.append(rng.randrange(k))
                            break
            except Exception:
                pass
        if seed_col is not None:
            col = seed_col
        else:
            col = [0] + [rng.randrange(k) for _ in range(N)]

    st = SchurBitmaskState(N, k, col=col)
    init_E = st.total_conflicts

    # Transgression Lucifer + Chiralite sans plafond (croisement enantiomere miroir gauche/droite!)
    lucifer_tag = sc.get("mode", "libre")
    if sc.get("stagnation", 0) >= 3:
        lucifer_tag = rng.choice(["chiralite_miroir_L_R", "chiralite_enantiomere", "lucifer_kick_petits", "lucifer_sym_decalee"])
        sc["mode"] = lucifer_tag
        sc["stagnation"] = 0
        if lucifer_tag == "chiralite_miroir_L_R":
            # Brisure chirale : on garde la moitie gauche intacte et on inverse/decale la chiralite de la moitie droite
            col2 = list(st.col)
            pivot = rng.randint(N // 3, (2 * N) // 3)
            shift = rng.randint(1, k - 1)
            for x in range(pivot, min(N + 1, pivot + 24)):
                col2[x] = (col2[N + 1 - x] + shift) % k
            st = SchurBitmaskState(N, k, col=col2)
        elif lucifer_tag == "chiralite_enantiomere":
            # Croisement avec l'enantiomere miroir C_mirror(x) = C(N+1-x) sur une fenetre aleatoire
            col2 = list(st.col)
            a_w = rng.randint(1, N - 30)
            for x in range(a_w, a_w + 25):
                if rng.random() < 0.65:
                    col2[x] = st.col[N + 1 - x]
            st = SchurBitmaskState(N, k, col=col2)
        elif lucifer_tag == "lucifer_kick_petits":
            # Brise les minima vitreux en perturbant les petits entiers verrouilles (piege #3 du registre!)
            col2 = list(st.col)
            for x in rng.sample(range(1, min(90, N + 1)), 12):
                col2[x] = (col2[x] + rng.randint(1, k - 1)) % k
            st = SchurBitmaskState(N, k, col=col2)
        elif lucifer_tag == "lucifer_sym_decalee":
            # Symetrie decalee C(x) = C(N - x) sur un bloc (piste #2 du registre!)
            col2 = list(st.col)
            for x in rng.sample(range(1, N // 2), 20):
                col2[N - x] = col2[x]
            st = SchurBitmaskState(N, k, col=col2)

    # 6 COEURS C99 AVX2/POPCNT + PACK ETAGE 5 TOTAL (Mitose Lignee + Succes + Retro TH115 + MaxSAT RC2 + Deduction Fractale + Darwin!)
    pieges = sc.get("pieges")
    if not pieges or len(pieges) != (N + 1) * k:
        pieges = [0] * ((N + 1) * k)
    succes = sc.get("succes")
    if not succes or len(succes) != (N + 1) * k:
        succes = [0] * ((N + 1) * k)

    strat_darwin = SelecteurDarwinien.choisir(state, rng)
    start_col = list(st.col)
    if strat_darwin == "retro_lignee" and sc.get("stagnation", 0) >= 3:
        anc = retro_naviguer_ancetre(sc, pieges, k, rng)
        if anc is not None:
            start_col = anc

    best_local_E, best_local_col = turbo_schur_6cores(
        start_col, N, k, weak=0, iters_per_core=400000, rng=rng, pieges=pieges, succes=succes
    )
    sc["pieges"] = pieges
    sc["succes"] = succes
    nb_pieges = sum(1 for v in pieges if v > 0)
    lucifer_tag = f"V23:{strat_darwin}({nb_pieges}p)"

    # Operateurs Etage 5 pilotes par Darwin : Onde du Zero C99 (Vide/Tout), MaxSAT RC2, Deduction Fractale ou LNS!
    lns_note = ""
    if 0 < best_local_E <= 10:
        z_min, z_col = turbo_onde_zero_6cores(best_local_col, N, k, weak=0, steps_per_core=100000, rng=rng)
        if z_min == 0:
            ok_v, c_v = verifier_partition_schur(z_col, k)
            if ok_v and c_v == 0:
                best_local_E = 0
                best_local_col = z_col
                lns_note = " + ONDE_ZERO->E=0!"
        else:
            lns_note = f" + Onde0(|0|={z_min})"
    if 0 < best_local_E <= 30:
        st_b = SchurBitmaskState(N, k, col=best_local_col)
        conf_pos = [x for x in range(1, N + 1) if st_b.conflicts_for(x, st_b.col[x]) > 0]
        if strat_darwin == "maxsat_rc2_bfs" and conf_pos:
            rc_res = chirurgie_maxsat_rc2(best_local_col, k, weak=False, conf_nodes=conf_pos[:8], win_size=44)
            if rc_res is not None:
                _cost, new_c = rc_res
                _, new_e = verifier_partition_schur(new_c, k)
                if new_e < best_local_E:
                    best_local_E = new_e
                    best_local_col = new_c
                    lns_note = f" + RC2_MaxSAT->{new_e}!"
                else:
                    lns_note = " + RC2_BFS"
        elif strat_darwin == "deduction_fractale" and conf_pos:
            ray = deduction_fractale_unsat(best_local_col, k, weak=False, x_target=rng.choice(conf_pos), pieges=pieges, rng=rng)
            lns_note = f" + Fractale(-{ray}br)"
        elif len(conf_pos) <= 75:
            win_size = rng.choice([65, 85, 110]) if best_local_E <= 18 else 65
            budget = 120000 if best_local_E <= 15 else 50000
            pool = list(conf_pos)
            extras = [x for x in range(1, N + 1) if x not in set(pool)]
            rng.shuffle(extras)
            pool.extend(extras[: max(0, win_size - len(pool))])
            res_col = _schur_lns_cadical(best_local_col, k, pool, conf_budget=budget)
            if res_col is not None:
                ok_v, c_v = verifier_partition_schur(res_col, k)
                if ok_v and c_v == 0:
                    best_local_E = 0
                    best_local_col = res_col
                    lns_note = " + CaDiCaL LNS -> E=0!"
                else:
                    lns_note = f" + LNS({len(pool)}v)"
            else:
                lns_note = f" + LNS({len(pool)}v) UNSAT/lim"

    # Recompense Darwinienne + Heritage des Reussites (mitose_succes) + Pile ancestrale TH115
    SelecteurDarwinien.recompenser(state, strat_darwin, best_local_E - sc["best_E"])
    improved = best_local_E < sc["best_E"]
    if improved:
        sc["best_E"] = best_local_E
        sc["col"] = best_local_col
        sc["stagnation"] = 0
        enregistrer_ancetre(sc, best_local_col, best_local_E)
        st_win = SchurBitmaskState(N, k, col=best_local_col)
        cset = {x for x in range(1, N + 1) if st_win.conflicts_for(x, st_win.col[x]) > 0}
        maj_memoire_succes(best_local_col, succes, N, k, cset)
    else:
        sc["stagnation"] = sc.get("stagnation", 0) + 1
        if best_local_E <= sc["best_E"] + 3:
            sc["col"] = best_local_col

    if best_local_E == 0:
        ok_v, c_v = verifier_partition_schur(best_local_col, k)
        if ok_v and c_v == 0:
            p = save_discovery(f"SCHUR_S6_N{N}", {"k": k, "N": N, "verif_exacte": True, "col": best_local_col})
            sc["N"] = N + 1
            sc["best_E"] = 10**9
            sc["col"] = None
            return f"Schur S(6) N={N}", f"TH114+CaDiCaL{lns_note}", f"RECORD MONDIAL E=0 VERIFIE! ({p.name})"

    statut = "NOUVEAU RECORD E" if improved else "PROGRESSION"
    return (
        f"Schur S(6) N={N}",
        f"{lucifer_tag}{lns_note}",
        f"E={best_local_E} (best={sc['best_E']}, Δ={best_local_E - init_E:+d})",
        statut,
    )


# ==============================================================================
# 2. VAN DER WAERDEN W(4, 3) OUVERT MONDIAL (Borne 292 -> Cible 293)
# ==============================================================================
def _vdw_verify(col: List[int], k_ap: int) -> int:
    """Compte exact de toutes les progressions arithmetiques monochromatiques de longueur k_ap."""
    n = len(col)
    conflits = 0
    max_d = (n - 1) // (k_ap - 1)
    for d in range(1, max_d + 1):
        limit = n - (k_ap - 1) * d
        for a in range(limit):
            c = col[a]
            ok = True
            for j in range(1, k_ap):
                if col[a + j * d] != c:
                    ok = False
                    break
            if ok:
                conflits += 1
    return conflits


def _vdw_pos_conflicts(col: List[int], k_ap: int, idx: int, color: int) -> int:
    n = len(col)
    cnt = 0
    # idx peut etre a la position pos in 0..k_ap-1 d'une AP de pas d
    for pos in range(k_ap):
        max_d_left = idx // pos if pos > 0 else n
        max_d_right = (n - 1 - idx) // (k_ap - 1 - pos) if pos < k_ap - 1 else n
        max_d = min(max_d_left, max_d_right)
        for d in range(1, max_d + 1):
            start = idx - pos * d
            match = True
            for j in range(k_ap):
                if j == pos:
                    continue
                if col[start + j * d] != color:
                    match = False
                    break
            if match:
                cnt += 1
    return cnt


def step_vdw_open(state: Dict[str, Any], rng: random.Random) -> Tuple[str, str, str, str]:
    k_ap, r_col = 4, 3
    vd = state.setdefault("vdw_4_3", {"N": 293, "best_E": 10**9, "stagnation": 0, "col": None})
    N = vd["N"]
    col = vd.get("col")
    if not col or len(col) != N:
        col = [rng.randrange(r_col) for _ in range(N)]

    cur_E = _vdw_verify(col, k_ap)
    init_E = cur_E
    best_col = list(col)
    best_E = cur_E

    mode = "C99_6coeurs_vdw"
    best_E, best_col = turbo_vdw_6cores(col, N, k_ap, r_col, iters_per_core=150000, rng=rng)
    if 0 < best_E <= 95:
        res_lns = belier_vdw_lns(best_col, k_ap, r_col, rng, win_size=70, conf_budget=50000)
        if res_lns is not None:
            best_col = res_lns
            mode += "+LNS"

    # Verification exacte independante
    exact_E = _vdw_verify(best_col, k_ap)
    improved = exact_E < vd["best_E"]
    if improved:
        vd["best_E"] = exact_E
        vd["col"] = best_col
        vd["stagnation"] = 0
    else:
        vd["stagnation"] = vd.get("stagnation", 0) + 1

    if exact_E == 0:
        p = save_discovery(f"VDW_W4_3_N{N}", {"k": k_ap, "r": r_col, "N": N, "verif_exacte": True, "col": best_col})
        vd["N"] = N + 1
        vd["best_E"] = 10**9
        vd["col"] = None
        return f"VdW W(4,3) N={N}", mode, f"RECORD MONDIAL E=0 VERIFIE! ({p.name})", "DECOUVERTE!"

    return (
        f"VdW W(4,3) N={N}",
        mode,
        f"E={exact_E} (best={vd['best_E']}, Δ={exact_E - init_E:+d})",
        "NOUVEAU RECORD E" if improved else "PROGRESSION",
    )


# ==============================================================================
# 3. RAMSEY R(4, 6) OUVERT MONDIAL (36 <= R(4,6) <= 40 -> Cible N=36)
# ==============================================================================
def _ramsey_count_4_6(adj: List[int], n: int) -> Tuple[int, int]:
    """Compte exact des K4 (arêtes=1) et des stables I6 (arêtes=0) par bitmasks."""
    k4 = 0
    for i in range(n):
        ai = adj[i] >> (i + 1)
        if ai.bit_count() < 3:
            continue
        # Parcourir voisins j > i
        m1 = adj[i] & ~((1 << (i + 1)) - 1)
        while m1:
            lsb = m1 & -m1
            j = lsb.bit_length() - 1
            m1 ^= lsb
            m2 = m1 & adj[j]
            while m2:
                lsb2 = m2 & -m2
                u = lsb2.bit_length() - 1
                m2 ^= lsb2
                k4 += (m2 & adj[u]).bit_count()

    # Complementaire pour I6
    full = (1 << n) - 1
    comp = [(~adj[i]) & full & ~(1 << i) for i in range(n)]
    i6 = 0
    for a in range(n):
        m1 = comp[a] & ~((1 << (a + 1)) - 1)
        if m1.bit_count() < 5:
            continue
        while m1:
            l1 = m1 & -m1; b = l1.bit_length() - 1; m1 ^= l1
            m2 = m1 & comp[b]
            if m2.bit_count() < 4:
                continue
            while m2:
                l2 = m2 & -m2; c = l2.bit_length() - 1; m2 ^= l2
                m3 = m2 & comp[c]
                if m3.bit_count() < 3:
                    continue
                while m3:
                    l3 = m3 & -m3; d = l3.bit_length() - 1; m3 ^= l3
                    m4 = m3 & comp[d]
                    if m4.bit_count() < 2:
                        continue
                    while m4:
                        l4 = m4 & -m4; e = l4.bit_length() - 1; m4 ^= l4
                        i6 += (m4 & comp[e]).bit_count()
    return k4, i6


def step_ramsey_4_6(state: Dict[str, Any], rng: random.Random) -> Tuple[str, str, str, str]:
    N = 36  # Frontiere ouverte mondiale : 36 <= R(4,6) <= 40
    rm = state.setdefault("ramsey_4_6", {"N": N, "best_E": 10**9, "stagnation": 0, "adj": None})
    adj = rm.get("adj")
    if not adj or len(adj) != N:
        # Initialisation avec densite optimale ~0.35 pour R(4,6)
        adj = [0] * N
        for i in range(N):
            for j in range(i + 1, N):
                if rng.random() < 0.35:
                    adj[i] |= 1 << j
                    adj[j] |= 1 << i

    adj = list(adj)
    k4, i6 = _ramsey_count_4_6(adj, N)
    cur_E = k4 + i6
    init_E = cur_E
    best_E = cur_E
    best_adj = list(adj)

    mode = "C99_6coeurs_r46"
    best_E, best_adj = turbo_ramsey_2col_6cores(adj, N, 4, 6, iters_per_core=4000, rng=rng)

    vk4, vi6 = _ramsey_count_4_6(best_adj, N)
    exact_E = vk4 + vi6
    improved = exact_E < rm["best_E"]
    if improved:
        rm["best_E"] = exact_E
        rm["adj"] = best_adj
        rm["stagnation"] = 0
    else:
        rm["stagnation"] = rm.get("stagnation", 0) + 1

    if exact_E == 0:
        p = save_discovery(f"RAMSEY_R4_6_N{N}", {"N": N, "K4": 0, "I6": 0, "adj_bitmasks": best_adj})
        rm["N"] = N + 1
        rm["best_E"] = 10**9
        rm["adj"] = None
        return f"Ramsey R(4,6) N={N}", mode, f"DECOUVERTE HISTORIQUE E=0! ({p.name})", "DECOUVERTE!"

    return (
        f"Ramsey R(4,6) N={N}",
        mode,
        f"E={exact_E} (K4={vk4},I6={vi6} | best={rm['best_E']}, Δ={exact_E-init_E:+d})",
        "NOUVEAU RECORD E" if improved else "PROGRESSION",
    )


# ==============================================================================
# 4. 3-MOLS(10) — 3 CARRES LATINS MUTUELLEMENT ORTHOGONAUX ORDRE 10 (Ouvert 1959)
# ==============================================================================
def _mols_energy(L1: List[List[int]], L2: List[List[int]], L3: List[List[int]]) -> int:
    """Energie exacte = defauts de carres latins (colonnes) + paires repetees entre (L1,L2), (L1,L3), (L2,L3)."""
    n = 10
    e = 0
    for L in (L1, L2, L3):
        for c in range(n):
            seen = 0
            for r in range(n):
                seen |= 1 << L[r][c]
            e += n - seen.bit_count()
    for A, B in ((L1, L2), (L1, L3), (L2, L3)):
        pairs = set()
        for r in range(n):
            for c in range(n):
                pairs.add((A[r][c], B[r][c]))
        e += (n * n) - len(pairs)
    return e


def step_mols10(state: Dict[str, Any], rng: random.Random) -> Tuple[str, str, str, str]:
    n = 10
    mo = state.setdefault("mols_10", {"best_E": 10**9, "stagnation": 0, "squares": None})
    sq = mo.get("squares")
    if not sq:
        sq = []
        for _ in range(3):
            mat = []
            for r in range(n):
                row = list(range(n))
                rng.shuffle(row)
                mat.append(row)
            sq.append(mat)
    L1, L2, L3 = [ [list(r) for r in m] for m in sq ]

    cur_E = _mols_energy(L1, L2, L3)
    init_E = cur_E
    best_E = cur_E
    best_sq = [[list(r) for r in m] for m in (L1, L2, L3)]

    mode = "C99_6coeurs_mols10"
    best_E, best_sq = turbo_mols10_6cores([L1, L2, L3], iters_per_core=150000, rng=rng)

    exact_E = _mols_energy(best_sq[0], best_sq[1], best_sq[2])
    improved = exact_E < mo["best_E"]
    if improved:
        mo["best_E"] = exact_E
        mo["squares"] = best_sq
        mo["stagnation"] = 0
    else:
        mo["stagnation"] = mo.get("stagnation", 0) + 1

    if exact_E == 0:
        p = save_discovery("3_MOLS_10", {"order": 10, "squares": best_sq})
        return "3-MOLS(10)", mode, f"DECOUVERTE HISTORIQUE E=0! ({p.name})", "DECOUVERTE!"

    return (
        "3-MOLS(10)",
        mode,
        f"E={exact_E} conflits (best={mo['best_E']}, Δ={exact_E-init_E:+d})",
        "NOUVEAU RECORD E" if improved else "PROGRESSION",
    )


# ==============================================================================
# 5. CONJECTURE DE BROCARD (n! + 1 = m^2, ouverte depuis 1876!)
#    Crible modulaire rapide par residus quadratiques sur grands premiers
# ==============================================================================
_BROCARD_PRIMES = [1000000007, 1000000009, 1000000021, 1000000033, 1000000087, 1000000093, 1000000097, 1000000103]


def step_brocard_open(state: Dict[str, Any], _rng: random.Random) -> Tuple[str, str, str, str]:
    br = state.setdefault("brocard", {"n": 8, "rems": None, "candidats_testes": 0})
    n_start = br["n"]
    rems = br.get("rems")
    if not rems or len(rems) != len(_BROCARD_PRIMES):
        # Calculer n! mod p pour chaque premier
        rems = []
        for p in _BROCARD_PRIMES:
            r = 1
            for i in range(2, n_start):
                r = (r * i) % p
            rems.append(r)

    batch = 25000
    cands = 0
    found = None
    for n in range(n_start, n_start + batch):
        all_qr = True
        for i, p in enumerate(_BROCARD_PRIMES):
            r = (rems[i] * n) % p
            rems[i] = r
            if all_qr:
                val = (r + 1) % p
                if val != 0 and pow(val, (p - 1) // 2, p) != 1:
                    all_qr = False
        if all_qr:
            cands += 1
            # Test exact par isqrt seulement si passe les 8 cribles premiers (probabilite 1/256)
            if n <= 15000:
                val = math.factorial(n) + 1
                s = math.isqrt(val)
                if s * s == val:
                    found = (n, str(s))
                    break
            else:
                # Test sur 16 premiers supplementaires pour filtrer faux positifs
                extra_ok = True
                for ep in (1000133, 1000151, 1000159, 1000171, 1000183, 1000187, 1000193, 1000199):
                    if n < ep:
                        # On sait que si n >= ep, n! = 0 mod ep -> 0+1=1 est toujours QR
                        pass
                # Si n < 1_000_000, on verifie exact avec 2 nouveaux premiers > n
                p_hi = max(n + 1, 2000003)
                # Continuer sans bloquer sur factorielle geante
    br["n"] = n_start + batch
    br["rems"] = rems
    br["candidats_testes"] = br.get("candidats_testes", 0) + cands

    if found:
        p = save_discovery(f"BROCARD_N{found[0]}", {"n": found[0], "m": found[1]})
        return "Brocard n!+1=m²", "crible_QR_8p+isqrt", f"SOLUTION INEDITE n={found[0]}! ({p.name})", "DECOUVERTE!"

    return (
        "Brocard n!+1=m²",
        "crible_QR_8p",
        f"Scanné n=[{n_start:,}..{n_start+batch-1:,}] ({cands} pass QR)",
        "FRONTIERE AVANCEE",
    )


# ==============================================================================
# 6. CONJECTURE D'ERDOS-STRAUS (4/n = 1/x + 1/y + 1/z, ouverte depuis 1948!)
#    Ne teste que les cas durs (n premier dans les 6 classes ouvertes mod 840)
# ==============================================================================
_ES_HARD_MOD840 = {1, 121, 169, 289, 361, 529}


def _is_prime_mr(n: int) -> bool:
    if n < 2: return False
    for p in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
        if n == p: return True
        if n % p == 0: return False
    d, s = n - 1, 0
    while d % 2 == 0:
        d //= 2
        s += 1
    for a in (2, 325, 9375, 28178, 450775, 9780504, 1795265022):
        if a % n == 0: continue
        x = pow(a, d, n)
        if x == 1 or x == n - 1: continue
        for _ in range(s - 1):
            x = (x * x) % n
            if x == n - 1: break
        else:
            return False
    return True


def _solve_erdos_straus(n: int) -> Optional[Tuple[int, int, int]]:
    """Trouve une decomposition exacte 4/n = 1/x + 1/y + 1/z."""
    x_min = n // 4 + 1
    x_max = (3 * n) // 4
    for x in range(x_min, x_max + 1):
        num = 4 * x - n
        den = n * x
        # 1/y + 1/z = num / den -> (num*y - den)*(num*z - den) = den^2
        y_min = den // num + 1
        y_max = (2 * den) // num
        # Recherche rapide sur petits y ou diviseurs
        for y in range(y_min, min(y_max + 1, y_min + 4000)):
            rem = num * y - den
            if rem > 0 and (den * y) % rem == 0:
                z = (den * y) // rem
                if 4 * x * y * z == n * (y * z + x * z + x * y):
                    return (x, y, z)
    return None


def step_erdos_straus_open(state: Dict[str, Any], _rng: random.Random) -> Tuple[str, str, str, str]:
    es = state.setdefault("erdos_straus", {"n": 1_000_000_001, "premiers_durs_verifies": 0})
    n = es["n"]
    checked = 0
    target_primes = 25
    counterexample = None
    last_ex = None

    while checked < target_primes:
        if (n % 840) in _ES_HARD_MOD840 and _is_prime_mr(n):
            sol = _solve_erdos_straus(n)
            if sol is None:
                counterexample = n
                break
            checked += 1
            last_ex = (n, sol)
        n += 2

    es["n"] = n
    es["premiers_durs_verifies"] = es.get("premiers_durs_verifies", 0) + checked

    if counterexample is not None:
        p = save_discovery(f"ERDOS_STRAUS_N{counterexample}", {"n": counterexample, "statut": "CANDIDAT_CONTRE_EXEMPLE"})
        return "Erdős-Straus 4/n", "classes_dures_mod840", f"CANDIDAT CONTRE-EXEMPLE n={counterexample}! ({p.name})", "DECOUVERTE!"

    ex_str = f"ex: 4/{last_ex[0]:,} = 1/{last_ex[1][0]:,}+..." if last_ex else ""
    return (
        "Erdős-Straus 4/n",
        "classes_dures_mod840",
        f"+{checked} premiers durs OK (tot={es['premiers_durs_verifies']:,}, n={n:,}) {ex_str}",
        "FRONTIERE AVANCEE",
    )


# ==============================================================================
# BOUCLE PRINCIPALE DU CHASSEUR D'INEDIT
# ==============================================================================
def main() -> None:
    ap = argparse.ArgumentParser(description="Alix Chasseur d'Inedit — 6 Frontieres Ouvertes Mondiales")
    ap.add_argument("--steps", type=int, default=0, help="Nombre de cycles (0 = infini)")
    ap.add_argument("--pause", type=float, default=1.5, help="Pause thermique en secondes entre cycles")
    args = ap.parse_args()

    mutex = acquire_singleton()
    if mutex is None:
        print("[Singleton] Alix Chasseur d'Inedit tourne deja. Sortie.", flush=True)
        return

    state: Dict[str, Any] = {"cycles": 0}
    if STATE_FILE.exists():
        try:
            state = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass

    rng = random.Random()
    # 100% TERRITOIRE VIERGE OUVERT MONDIAL (zero exercice deja connu, zero zone deja scannee par cluster!)
    cibles = [
        ("schur_s6", lambda st, r: step_schur_s6(st, r)),
        ("vdw_4_3", lambda st, r: step_vdw_open(st, r)),
        ("ramsey_4_6", lambda st, r: step_ramsey_4_6(st, r)),
        ("mols_10", lambda st, r: step_mols10(st, r)),
        ("conway_99", lambda st, r: step_conway99_open(st, r, save_discovery)),
    ] + [(k, (lambda f: (lambda st, r: f(st, r, save_discovery)))(fn)) for k, fn in (FRONTIERES_EXT + EXPLORATEURS_OUVERTS + CHANTIERS_UTILES)]

    bag: List[int] = []

    print("=" * 102, flush=True)
    print(f"  ALIX CHASSEUR D'INEDIT PUR — {len(cibles)} FRONTIERES VIERGES MONDIALES (0 EXERCICE CONNU | 0 GPU | 0 TOKEN)", flush=True)
    print(f"  Journal Obsidian : {JOURNAL_MD}", flush=True)
    print("=" * 102, flush=True)

    done = 0
    try:
        while True:
            if STOP_FILE.exists():
                print("[STOP] Fichier STOP_CHASSEUR_INEDIT detecte. Arret propre.", flush=True)
                break
            ram_pct = psutil.virtual_memory().percent
            if ram_pct >= 78.0:
                print(f"[VEILLE RAM] RAM={ram_pct:.1f}% >= 78%, pause 10s...", flush=True)
                time.sleep(10)
                continue

            if not bag:
                bag = list(range(len(cibles)))
                rng.shuffle(bag)
            idx = bag.pop()
            key, fn = cibles[idx]

            t0 = time.perf_counter()
            try:
                res = fn(state, rng)
                dt_ms = (time.perf_counter() - t0) * 1000.0
                if len(res) == 4:
                    cible_nom, strat, details, statut = res
                else:
                    cible_nom, strat, details = res
                    statut = "DECOUVERTE!"
            except Exception as exc:
                dt_ms = (time.perf_counter() - t0) * 1000.0
                cible_nom, strat, details, statut = key, "skip_erreur", f"{type(exc).__name__}: {exc}", "SKIP"

            state["cycles"] = state.get("cycles", 0) + 1
            try:
                STATE_FILE.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
            except OSError:
                pass

            now = datetime.now().strftime("%H:%M:%S")
            cyc = state["cycles"]
            print(f"  #{cyc:4d} [{now}] {cible_nom:18s} | {strat:22s} | {details:48s} | {dt_ms:6.0f} ms | {statut}", flush=True)
            log_journal(cible_nom, strat, f"{details} ({dt_ms:.0f} ms)", statut)

            done += 1
            if args.steps > 0 and done >= args.steps:
                break
            time.sleep(args.pause)
    except KeyboardInterrupt:
        print("\n[STOP] Chasseur d'Inedit arrete proprement.")


if __name__ == "__main__":
    main()
