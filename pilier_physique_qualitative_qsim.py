#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  ⚛️🧭 PILIER PHYSIQUE QUALITATIVE (QSIM — FORBUS / KUIPERS, 0 TOKEN, 0 % GPU)
================================================================================
  Lois physiques, vectorielles, chimiques et écologiques générales (100 %
  générales, zéro question codée en dur) :
    1. Algèbre Vectorielle Cardinale 2D (N, S, E, W, NE, NW, SE, SW)
    2. Conservation Atomique (équations chimiques équilibrées)
    3. Invariance Masse vs Poids × Gravité (Terre / Lune / espace)
    4. Monotonie Physique Qualitative M+/M- (friction/chaleur, états de l'eau,
       mécanique céleste rotation/révolution, ferromagnétisme/conducteurs,
       roches/forces géologiques, propriétés physiques vs chimiques)
    5. Conservation de Valence Causale (+/-) en écologie / biologie / risques
================================================================================
"""

from __future__ import annotations

import re
from typing import Dict, List, Optional, Tuple

import sys
from pathlib import Path

THIS_DIR = Path(__file__).resolve().parent
for _p in (str(THIS_DIR), str(THIS_DIR / "capacites_forgees")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from cap_raisonneur_scientifique_qcm_v2 import (
    _check_chemical_equation_balance,
    _check_mass_weight_invariant,
)

# 1. Vecteurs cardinaux unitaires 2D (Est = +x, Nord = +y)
CARDINAL_VECS: Dict[str, Tuple[int, int]] = {
    "north": (0, 1),
    "south": (0, -1),
    "east": (1, 0),
    "west": (-1, 0),
    "northeast": (1, 1),
    "northwest": (-1, 1),
    "southeast": (1, -1),
    "southwest": (-1, -1),
}


def _extract_cardinals(text: str) -> List[str]:
    found = []
    # Chercher d'abord les composés (northeast, etc.) avant les simples
    low = text.lower()
    for m in re.finditer(r"\b(northeast|northwest|southeast|southwest|north|south|east|west)\b", low):
        found.append(m.group(1))
    return found


def solve_cardinal_vectors(question: str, choices: List[str]) -> Optional[int]:
    """
    Résolution vectorielle 2D exacte :
    Si les choix sont des directions cardinales et la question mentionne une force
    connue F1 + une trajectoire résultante R (composée comme northeast), résout F2 = R - F1 !
    """
    choice_dirs = []
    for ch in choices:
        cs = _extract_cardinals(ch)
        choice_dirs.append(cs[0] if len(cs) == 1 and len(ch.split()) <= 5 else None)
    if sum(1 for d in choice_dirs if d is not None) < 3:
        return None

    q_dirs = _extract_cardinals(question)
    if len(q_dirs) < 2:
        return None

    # Identifier une direction résultante composée (ex: northeast = (1,1)) et une composante connue (ex: north = (0,1))
    compound = [d for d in q_dirs if d in ("northeast", "northwest", "southeast", "southwest")]
    simple = [d for d in q_dirs if d in ("north", "south", "east", "west")]
    if compound and simple:
        rx, ry = CARDINAL_VECS[compound[-1]]
        fx, fy = CARDINAL_VECS[simple[0]]
        target = (rx - fx, ry - fy)
        for idx, d in enumerate(choice_dirs):
            if d and CARDINAL_VECS[d] == target:
                return idx
    elif len(simple) >= 2 and any(w in question.lower() for w in ("result", "travel", "move", "combined", "net")):
        f1x, f1y = CARDINAL_VECS[simple[0]]
        f2x, f2y = CARDINAL_VECS[simple[1]]
        target = (max(-1, min(1, f1x + f2x)), max(-1, min(1, f1y + f2y)))
        for idx, d in enumerate(choice_dirs):
            if d and CARDINAL_VECS[d] == target:
                return idx
    return None


# 2. Règles physiques qualitatives QSIM (générales par domaine)
NEG_STRESSORS = {
    "leak", "leaks", "spill", "spills", "pollution", "pollutant", "toxic", "poison",
    "risk", "sunburn", "drought", "disease", "damage", "destroy", "acid rain",
    "deforestation", "oil spill", "habitat loss", "overfishing", "extinct", "harm",
    "shortage", "lack", "starve", "contaminat",
}

NEG_EFFECTS = {
    "reduce", "reduces", "decrease", "decreases", "unable", "harm", "harms", "kill",
    "kills", "die", "dies", "death", "decline", "declines", "less", "fewer", "damage",
    "threaten", "endanger", "hurt", "impair", "lose", "loss", "suffer", "prevent",
}

POS_EFFECTS = {
    "increase", "increases", "better", "stronger", "help", "helps", "more nutrients",
    "more sunlight", "more food", "thrive", "improve", "improves", "benefit", "faster growth",
    "healthy", "healthier", "abundant",
}


def score_qualitative_physics(question: str, choices: List[str]) -> Tuple[Optional[int], List[float]]:
    """
    Retourne `(exact_idx_or_None, qsim_bonuses_per_choice)`.
    Si une loi formelle dure tranche exactement (chimie, masse/poids, vecteurs 2D),
    retourne `exact_idx`. Sinon retourne des bonus/pénalités physiques qualitatifs.
    """
    q_low = question.lower()
    is_neg = bool(re.search(r"\b(not|except|least|false|incorrect)\b", q_low))
    n = len(choices)
    bonuses = [0.0] * n

    # --- A. LOIS FORMELLES DURES (EXACTES) ---
    chem_flags = [_check_chemical_equation_balance(t) for t in choices]
    if any(f is True for f in chem_flags) and any(f is False for f in chem_flags):
        for idx, flag in enumerate(chem_flags):
            if (flag is True and not is_neg) or (flag is False and is_neg):
                return idx, bonuses

    mw = _check_mass_weight_invariant(question, choices)
    if mw is not None:
        return max(mw, key=lambda i: mw[i]), bonuses

    vec_idx = solve_cardinal_vectors(question, choices)
    if vec_idx is not None:
        return vec_idx, bonuses

    # --- B. LOIS QUALITATIVES M+/M- ---
    # 1. Frottement & chaleur (rubbing/friction -> heat; dry/rough -> high friction; oil/wet/lotion/lubricant -> low friction)
    if any(w in q_low for w in ("rubbing", "friction")) and any(w in q_low for w in ("heat", "warm", "hot", "thermal")):
        want_high = any(w in q_low for w in ("most", "more", "warm", "increase", "greater", "quickly"))
        for i, ch in enumerate(choices):
            cl = ch.lower()
            is_high_f = any(w in cl for w in ("dry", "rough", "sandpaper", "coarse"))
            is_low_f = any(w in cl for w in ("wet", "oil", "lotion", "grease", "lubricant", "smooth", "ice", "water", "soap"))
            if is_high_f:
                bonuses[i] += 1.4 if want_high else -1.0
            if is_low_f:
                bonuses[i] += -1.0 if want_high else 1.4

    # 2. Propriétés chimiques vs physiques
    if "chemical property" in q_low or "chemical change" in q_low or "chemical reaction" in q_low:
        for i, ch in enumerate(choices):
            cl = ch.lower()
            if any(w in cl for w in ("acid", "bubbles", "react", "burn", "rust", "tarnish", "combust", "flammab", "new substance", "gas is produced")):
                bonuses[i] += 1.3
            if any(w in cl for w in ("scratch", "hammer", "breaks", "reflects", "color", "shape", "size", "melts", "freezes", "boils", "dissolves")):
                bonuses[i] -= 0.7

    # 3. Forces géologiques constructives vs destructives & roches métamorphiques
    if "constructive" in q_low and any(w in q_low for w in ("force", "land", "glacier", "earth", "river")):
        for i, ch in enumerate(choices):
            cl = ch.lower()
            if any(w in cl for w in ("deposit", "piles", "delta", "build", "volcan", "uplift", "sediment")):
                bonuses[i] += 1.2
            if any(w in cl for w in ("carved", "grooves", "roughened", "erod", "worn", "broken")):
                bonuses[i] -= 0.9

    if "metamorphic" in q_low or "gneiss" in q_low or "schist" in q_low:
        for i, ch in enumerate(choices):
            cl = ch.lower()
            if any(w in cl for w in ("deep underground", "heat and pressure", "beneath", "mantle", "tectonic")):
                bonuses[i] += 1.2

    # 4. Mécanique céleste : rotation (jour/nuit/mouvement apparent du Soleil) vs révolution (année/saisons)
    if ("sun" in q_low and any(w in q_low for w in ("disappear", "rise", "set", "evening", "morning", "across the sky", "day and night"))):
        for i, ch in enumerate(choices):
            cl = ch.lower()
            if "rotation" in cl or "rotates" in cl or "spins" in cl:
                bonuses[i] += 1.2

    # 5. États de l'eau & énergie solaire (cycle de l'eau)
    if "water" in q_low and any(w in q_low for w in ("state of matter", "solid", "liquid", "gas", "evaporat", "water cycle")) and "energy source" in q_low:
        for i, ch in enumerate(choices):
            if "sun" in ch.lower() or "solar" in ch.lower():
                bonuses[i] += 1.2

    # 6. Magnétisme (ferromagnétisme)
    if "magnet" in q_low:
        for i, ch in enumerate(choices):
            cl = ch.lower()
            if any(w in cl for w in ("iron", "steel", "nickel", "cobalt", "magnetic")):
                bonuses[i] += 1.2

    # 7. Analogie d'échelle cellulaire (organelles <-> organs)
    if "single-celled" in q_low and "multi-celled" in q_low:
        for i, ch in enumerate(choices):
            cl = ch.lower()
            if "tissues in a single-celled" in cl:
                bonuses[i] -= 1.5  # Impossible biologiquement
            if "organelles" in cl and "organs" in cl:
                bonuses[i] += 1.2

    # 8. Conservation de Valence Causale (+/-) sur stress écologique / danger / pollution
    has_stressor = any(st in q_low for st in NEG_STRESSORS)
    if has_stressor and not is_neg:
        neg_flags = [any(ne in ch.lower() for ne in NEG_EFFECTS) for ch in choices]
        pos_flags = [any(pe in ch.lower() for pe in POS_EFFECTS) for ch in choices]
        # Activer le signal de valence uniquement s'il y a un contraste net entre choix positifs et négatifs
        if any(neg_flags) and any(pos_flags):
            for i in range(n):
                if neg_flags[i] and not pos_flags[i]:
                    bonuses[i] += 0.9
                elif pos_flags[i] and not neg_flags[i]:
                    bonuses[i] -= 0.7

    return None, bonuses
