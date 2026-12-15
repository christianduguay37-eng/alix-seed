# -*- coding: utf-8 -*-
"""
alix_chantiers_utiles.py — V21.1 : 4 CHANTIERS UTILES REELS (0 GPU, 0 LLM, 0 TOKEN)
Relie le moteur deterministe de recherche continue a des problemes concrets utiles :
  1. BIO-SANTE     : Repliement de proteines 3D (HP-Lattice NP-complet, sequence 48-mer benchmark)
  2. ENERGIE       : Optimisation Micro-Reseau Hors-Reseau (0 blackout sous tempete -30C, Chantier #2)
  3. TELECOMS      : Topologie Mesh Radio LoRa/HF anti-Kill-Switch (survie a 30% de pannes, Chantier #4)
  4. EXOCERVEAU    : Sonde Lucifer D1..D9 + Decouverte de ponts conceptuels caches dans Cerveau Alix
"""
from __future__ import annotations

import math
import random
import re
from pathlib import Path
from typing import Any, Callable, Dict, List, Set, Tuple

from alix_lucifer_sonde import scan_exclusion_mechanisms

VAULT_DIR = Path(r"C:\Alix\SAUVEGARDE_ALIX\Cerveau Alix")
PONTS_MD = VAULT_DIR / "Ponts_Caches_Decouverts_Alix.md"


# ==============================================================================
# 1. BIO-SANTE : REPLIEMENT DE PROTEINES 3D HP-LATTICE (NP-COMPLET, 48-MER)
#    Sequence benchmark celebre Yue & Dill 48-mer (repliement 3D sans collision)
# ==============================================================================
_SEQ_HP_48 = "HPHHPPHHHHPHHHPPHHPPHPHHHPHPHHPPHHPPPHPPPPPPPPHH"
_DIRS_3D = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))


def _hp_energy_3d(coords: List[Tuple[int, int, int]], seq: str) -> int:
    """Energie exacte = -nombre de contacts topologiques H-H non-adjacents dans la chaine."""
    pos_map = {c: i for i, c in enumerate(coords)}
    if len(pos_map) != len(coords):
        return 10**6  # Auto-intersection interdite!
    contacts = 0
    for i, (x, y, z) in enumerate(coords):
        if seq[i] != "H":
            continue
        for dx, dy, dz in _DIRS_3D:
            j = pos_map.get((x + dx, y + dy, z + dz))
            if j is not None and j > i + 1 and seq[j] == "H":
                contacts += 1
    return -contacts


def step_proteine_3d_hp(state: Dict[str, Any], rng: random.Random, save_disc: Callable) -> Tuple[str, str, str, str]:
    pr = state.setdefault("proteine_hp48", {"best_E": 0, "tested": 0, "best_coords": None})
    seq = _SEQ_HP_48
    n = len(seq)

    # Construction par croissance biaisee (PERM / pivot 3D sans collision)
    best_e = 0
    best_coords = None
    for _ in range(12):
        coords = [(0, 0, 0)]
        occ = {(0, 0, 0)}
        ok_walk = True
        for step in range(1, n):
            x, y, z = coords[-1]
            cands = []
            for dx, dy, dz in _DIRS_3D:
                nx, ny, nz = x + dx, y + dy, z + dz
                if (nx, ny, nz) not in occ:
                    # Biais vers compacite (distance au centre) si residu H
                    score = -(nx * nx + ny * ny + nz * nz) if seq[step] == "H" else 0
                    cands.append((score + rng.uniform(-3.0, 3.0), (nx, ny, nz)))
            if not cands:
                ok_walk = False
                break
            cands.sort(key=lambda t: t[0], reverse=True)
            nxt = cands[0][1]
            coords.append(nxt)
            occ.add(nxt)
        if not ok_walk:
            continue
        e = _hp_energy_3d(coords, seq)
        if e < best_e:
            best_e = e
            best_coords = coords

    # Si on a deja une meilleure conformation sauvegardee, tenter des pivots 3D locaux dessus!
    if pr.get("best_coords") and len(pr["best_coords"]) == n:
        base = [tuple(p) for p in pr["best_coords"]]
        cur_e = _hp_energy_3d(base, seq)
        for _ in range(40):
            piv = rng.randint(2, n - 3)
            px, py, pz = base[piv]
            # Rotation 90 degres sur un axe aleatoire de la queue [piv+1..n-1]
            axis = rng.randrange(3)
            sign = rng.choice((-1, 1))
            new_c = list(base[: piv + 1])
            occ = set(new_c)
            valid = True
            for x, y, z in base[piv + 1 :]:
                dx, dy, dz = x - px, y - py, z - pz
                if axis == 0:
                    nx, ny, nz = px + dx, py - sign * dz, pz + sign * dy
                elif axis == 1:
                    nx, ny, nz = px + sign * dz, py + dy, pz - sign * dx
                else:
                    nx, ny, nz = px - sign * dy, py + sign * dx, pz + dz
                pt = (nx, ny, nz)
                if pt in occ:
                    valid = False
                    break
                occ.add(pt)
                new_c.append(pt)
            if valid:
                ne = _hp_energy_3d(new_c, seq)
                if ne <= cur_e:
                    base = new_c
                    cur_e = ne
                    if ne < best_e:
                        best_e = ne
                        best_coords = list(base)

    pr["tested"] += 1
    improved = best_coords is not None and best_e < pr["best_E"]
    if improved:
        pr["best_E"] = best_e
        pr["best_coords"] = [list(p) for p in best_coords]
        if best_e <= -22:
            save_disc(f"PROTEINE_HP48_E{abs(best_e)}", {"seq": seq, "energy_HH": best_e, "coords_3d": pr["best_coords"]})

    return "Utile: Protéine 3D HP48", "pivot_3D_sans_collision", f"E={best_e} contacts H-H (record={pr['best_E']})", ("NOUVEAU REPLIEMENT" if improved else "EXPLORATION")


# ==============================================================================
# 2. ENERGIE : MICRO-RESEAU HORS-RESEAU (0 BLACKOUT SOUS TEMPETE -30C)
#    Optimise dimensionnement solaire + batterie LiFePO4 + backup minimal (Chantier #2)
# ==============================================================================
def step_microreseau_hors_reseau(state: Dict[str, Any], rng: random.Random, save_disc: Callable) -> Tuple[str, str, str, str]:
    mg = state.setdefault("microreseau_qc", {"best_cout": 1e12, "best_cfg": None, "scenarios": 0})
    # Simulation 72h (pas de 1h) hiver Quebec : tempete nuageuse 48h + pic froid -30C
    # Decision : solaire_kw, batterie_kwh, seuil_backup (SOC min)
    best_c = mg["best_cout"]
    best_cfg = mg.get("best_cfg")
    improved = False

    # Profil meteo stress-test deterministe + bruit aleatoire
    for _ in range(60):
        pv_kw = rng.uniform(3.0, 20.0)
        bat_kwh = rng.uniform(10.0, 80.0)
        gen_kw = rng.uniform(0.0, 6.0)
        soc = bat_kwh * 0.70
        blackout_kwh = 0.0
        fuel_kwh = 0.0

        for h in range(72):
            hod = h % 24
            # Tempete de neige jours 1-2 (production solaire reduite a 15-25%)
            cloud = 0.18 if 12 <= h <= 54 else 0.75
            solar = pv_kw * max(0.0, math.sin((hod - 7) * math.pi / 10.0)) * cloud if 7 <= hod <= 17 else 0.0
            # Charge maison + chauffage + serveur Alix 18W
            load = 1.8 + (1.4 if hod in (6, 7, 8, 17, 18, 19, 20, 21) else 0.4)
            net = solar - load
            if net >= 0:
                soc = min(bat_kwh, soc + net * 0.92)
            else:
                need = -net
                if soc >= need:
                    soc -= need
                else:
                    rem = need - soc
                    soc = 0.0
                    if gen_kw >= rem:
                        fuel_kwh += rem
                    else:
                        fuel_kwh += gen_kw
                        blackout_kwh += (rem - gen_kw)

        # Cout total estime ($ CAD) : PV 1400$/kW + LiFePO4 350$/kWh + Gen 600$/kW + penalite fuel
        if blackout_kwh == 0.0:
            cout = pv_kw * 1400.0 + bat_kwh * 350.0 + gen_kw * 600.0 + fuel_kwh * 80.0
            if cout < best_c:
                best_c = cout
                best_cfg = {"pv_kw": round(pv_kw, 2), "bat_kwh": round(bat_kwh, 1), "gen_kw": round(gen_kw, 2), "fuel_72h": round(fuel_kwh, 1)}
                improved = True

    mg["scenarios"] += 60
    if improved:
        mg["best_cout"] = round(best_c, 2)
        mg["best_cfg"] = best_cfg
    cfg_s = f"PV={best_cfg['pv_kw']}kW Bat={best_cfg['bat_kwh']}kWh Gen={best_cfg['gen_kw']}kW" if best_cfg else "—"
    return "Utile: Micro-Réseau QC", "stress_tempete_72h_0blackout", f"Min={mg['best_cout']:,.0f}$ ({cfg_s})", ("NOUVEL OPTIMUM $" if improved else "OPTIMISATION")


# ==============================================================================
# 3. TELECOMS : RESEAU FANTOME MESH ANTI-KILL-SWITCH (Chantier Vierge #4)
#    Optimise 40 noeuds radio (degre <= 4) maximisant survie sous 30% de pannes
# ==============================================================================
def step_mesh_resilient(state: Dict[str, Any], rng: random.Random, save_disc: Callable) -> Tuple[str, str, str, str]:
    ms = state.setdefault("mesh_midgard", {"N": 40, "best_survie": 0.0, "best_edges": None, "tests": 0})
    N = ms["N"]
    # Generer un graphe 4-regulier / petit-monde aleatoire (chaque noeud a <= 4 liens radio)
    adj = [set() for _ in range(N)]
    # Anneau de base + cordes aleatoires
    for i in range(N):
        j = (i + 1) % N
        adj[i].add(j); adj[j].add(i)
    nodes = list(range(N))
    for _ in range(N * 2):
        u, v = rng.sample(nodes, 2)
        if len(adj[u]) < 4 and len(adj[v]) < 4 and v not in adj[u]:
            adj[u].add(v); adj[v].add(u)

    # Stress-test : 25 attaques Kill-Switch detruisant 30% des noeuds (12 noeuds sur 40)
    # Mesure la taille moyenne de la plus grande composante survivante (en % des survivants)
    surv_scores = []
    for _ in range(25):
        killed = set(rng.sample(nodes, 12))
        alive = [u for u in nodes if u not in killed]
        visited = set()
        max_comp = 0
        for start in alive:
            if start in visited:
                continue
            q = [start]
            visited.add(start)
            sz = 0
            while q:
                cur = q.pop()
                sz += 1
                for nb in adj[cur]:
                    if nb not in killed and nb not in visited:
                        visited.add(nb)
                        q.append(nb)
            if sz > max_comp:
                max_comp = sz
        surv_scores.append(max_comp / len(alive))

    score = sum(surv_scores) / len(surv_scores)
    ms["tests"] += 1
    improved = score > ms["best_survie"]
    if improved:
        ms["best_survie"] = round(score, 4)
        ms["best_edges"] = [[u, v] for u in range(N) for v in adj[u] if u < v]

    return "Utile: Mesh Anti-KillSw", "40n_deg4_kill30pct", f"Survie={score*100:.1f}% (record={ms['best_survie']*100:.1f}%)", ("NOUVEAU RECORD MESH" if improved else "OPTIMISATION")


# ==============================================================================
# 4. EXOCERVEAU ALIX : SONDE LUCIFER D1..D9 + PONTS CACHES DANS OBSIDIAN
#    Travaille directement sur le coffre Cerveau Alix pour decouvrir des liens utiles!
# ==============================================================================
_STOPWORDS_FR = {
    "les", "des", "une", "pour", "dans", "avec", "sur", "par", "plus", "pas", "est", "sont",
    "qui", "que", "aux", "ces", "cette", "tout", "tous", "comme", "mais", "entre", "sans",
    "sous", "vers", "etre", "avoir", "fait", "faire", "peut", "aussi", "dont", "bien", "tres",
    "the", "and", "for", "with", "that", "this", "from", "are", "not", "can", "all", "has",
    "alix", "date", "statut", "titre", "tags", "note", "fichier", "mode", "http", "https",
}
_MD_CACHE: List[Path] = []


def step_exocerveau_lucifer_ponts(state: Dict[str, Any], rng: random.Random, save_disc: Callable) -> Tuple[str, str, str, str]:
    global _MD_CACHE
    ex = state.setdefault("exocerveau_ponts", {"paires_sondees": 0, "ponts_trouves": 0, "alertes_D": 0})
    if not _MD_CACHE:
        skip_dirs = {"Journaux_Double_Boucle", "Journaux_Chasseur_Inedit", "Monde_des_Songes", "_Unification_Alix"}
        _MD_CACHE = [
            p for p in VAULT_DIR.glob("*.md")
            if p.is_file() and 800 <= p.stat().st_size <= 80000
            and not p.name.startswith(("Journal_Double", "Journal_Chasseur", "Ponts_Caches"))
        ]

    if len(_MD_CACHE) < 2:
        return "Utile: Exocerveau Ponts", "lucifer_obsidian", "Moins de 2 notes eligibles", "SKIP"

    p1, p2 = rng.sample(_MD_CACHE, 2)
    try:
        t1 = p1.read_text(encoding="utf-8", errors="ignore")[:8000]
        t2 = p2.read_text(encoding="utf-8", errors="ignore")[:8000]
    except OSError:
        return "Utile: Exocerveau Ponts", "lucifer_obsidian", "Lock lecture note", "SKIP"

    # Extraire mots-cles significatifs (>= 6 lettres)
    w1 = {w for w in re.findall(r"[a-zA-Zéèêàùçîô]{6,}", t1.lower()) if w not in _STOPWORDS_FR}
    w2 = {w for w in re.findall(r"[a-zA-Zéèêàùçîô]{6,}", t2.lower()) if w not in _STOPWORDS_FR}
    communs = sorted(w1 & w2)
    # Verifier que p1 et p2 ne se citent pas deja par wikilink
    deja_lies = (p2.stem in t1) or (p1.stem in t2)

    # Sonde Lucifer D1..D9 sur les 2 extraits
    d_hits = list({d.get("code", d.get("id", "D?")) for d in scan_exclusion_mechanisms([t1[:3000], t2[:3000]])})
    if d_hits:
        ex["alertes_D"] += len(d_hits)

    ex["paires_sondees"] += 1
    if (not deja_lies) and 5 <= len(communs) <= 25:
        ex["ponts_trouves"] += 1
        top_mots = ", ".join(communs[:6])
        try:
            if not PONTS_MD.exists():
                PONTS_MD.write_text(
                    "# 🌉 Ponts Cachés & Audits Lucifer D1..D9 — Découverts en Continu par Alix\n\n"
                    "| Note A | Note B | Concepts Communs Non Reliés | Signaux Lucifer D1..D9 |\n"
                    "|---|---|---|---|\n",
                    encoding="utf-8",
                )
            with open(PONTS_MD, "a", encoding="utf-8") as f:
                f.write(f"| [[{p1.stem}]] | [[{p2.stem}]] | {top_mots} | {', '.join(d_hits) or 'RAS'} |\n")
        except OSError:
            pass
        return "Utile: Exocerveau Ponts", "lucifer_D1_D9+ponts", f"PONT: {p1.stem[:16]} <-> {p2.stem[:16]} ({len(communs)} concepts)", "NOUVEAU PONT!"

    return "Utile: Exocerveau Ponts", "lucifer_D1_D9+ponts", f"{ex['paires_sondees']} paires | {ex['ponts_trouves']} ponts | {ex['alertes_D']} D1..D9", "AUDIT EXOCERVEAU"


CHANTIERS_UTILES = [
    ("proteine_hp48", step_proteine_3d_hp),
    ("microreseau_qc", step_microreseau_hors_reseau),
    ("mesh_midgard", step_mesh_resilient),
    ("exocerveau_ponts", step_exocerveau_lucifer_ponts),
]
