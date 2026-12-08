#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  ⚡📐 BANC REPRODUCTIBLE ALIX LOGOMATE V16.0 (0 LLM, 0 GPU, 0 TOKEN, 100 % CPU)
================================================================================
  Exécution autonome en 1 commande (même après un simple `git clone`) :
      python bench_logomate_v16.py
      python bench_logomate_v16.py --avec-cerveau   (inclut aussi le pont Entonnoir V15.2)

  Prouve et vérifie indépendamment 7 familles de murs logiques/mathématiques :
    1. Arto Inkala 2012 (World's Hardest Sudoku, 21 indices, 2^729 états) + Preuve d'unicité
    2. Sudoku Minimal 17 indices (plancher théorique de McGuire 2012, 2^729 états) + Unicité
    3. Explosion combinatoire N-Reines : N = 8, 12, 16, 20 (jusqu'à 2^400 ≈ 2,6e120 états)
    4. Nombre chromatique du Graphe de Petersen (χ = 3 : 2-col UNSAT + 3-col SAT)
       + Principe des Tiroirs PHP(5,4) UNSAT + PHP(4,3) MaxSAT & Cœur Contradictoire Minimal (MUS)
    5. Les 6 Portes Auto-Référentielles + Ordonnancement Difference Logic :
       énumération exhaustive (EXACTEMENT 2 mondes) + invariants absolus (B=VRAI, C=FAUX)
    6. Poséidon Simplexe Révisé 5D×6 + Algèbre d'Olympiade (Sophie Germain) + Preuves Formelles
    7. Route unifiée `AlixLogomate.analyser()` (+ pont Mode Ouvert V15.2 si `--avec-cerveau`)
================================================================================
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

from alix_logomate import AlixLogomate, graphe_petersen


def run_bench(avec_cerveau: bool = False) -> int:
    if sys.platform.startswith("win"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass

    t_global = time.perf_counter()
    lm = AlixLogomate()
    passed = 0
    total = 0

    def check(label: str, cond: bool, detail: str, ms: float) -> None:
        nonlocal passed, total
        total += 1
        tag = "PASS" if cond else "FAIL"
        if cond:
            passed += 1
        print(f"  [{tag}] {label:<48s} | {ms:7.2f} ms | {detail}")

    print("=" * 102)
    print("  ⚡📐 ALIX LOGOMATE V16.0 — BANC DE PREUVES PURES (0 LLM, 0 GPU, 0 TOKEN, 100 % CPU)")
    print("=" * 102)

    # 1. Arto Inkala 2012 — World's Hardest Sudoku (21 indices, 729 vars, 12 009 clauses, 2^729 états)
    inkala = "800000000003600000070090200050007000000045700000100030001000068008500010090000400"
    r1 = lm.resoudre_sudoku(inkala, prouver_unicite=True, nom="Arto Inkala 2012")
    check(
        "1. Sudoku Arto Inkala 2012 (2^729 + unicité)",
        r1.statut == "PROUVE_SAT" and r1.verifie_independant and r1.donnees.get("est_unique") is True,
        f"solve={r1.donnees['solve_ms']:.2f} ms, unicité_UNSAT={r1.donnees['unicite_ms']:.2f} ms, clauses={r1.donnees['clauses']}",
        r1.donnees["solve_ms"] + r1.donnees["unicite_ms"],
    )

    # 2. Sudoku Minimal 17 indices (minimum théorique absolu prouvé par McGuire et al., 2012)
    min17 = "000000010400000000020000000000050407008000300001090000300400200050100000000806000"
    r2 = lm.resoudre_sudoku(min17, prouver_unicite=True, nom="Sudoku Minimal 17 indices")
    check(
        "2. Sudoku Minimal 17 indices (2^729 + unicité)",
        r2.statut == "PROUVE_SAT" and r2.verifie_independant and r2.donnees.get("est_unique") is True,
        f"solve={r2.donnees['solve_ms']:.2f} ms, unicité_UNSAT={r2.donnees['unicite_ms']:.2f} ms",
        r2.donnees["solve_ms"] + r2.donnees["unicite_ms"],
    )

    # 3. N-Reines jusqu'à N=20 (espace 2^400 ≈ 2,58e120 états !)
    for nq in (8, 12, 16, 20):
        rq = lm.resoudre_n_reines(nq)
        check(
            f"3. {nq:2d}-Reines (vars={nq*nq:3d}, espace=2^{nq*nq})",
            rq.statut == "PROUVE_SAT" and rq.verifie_independant,
            f"solve={rq.donnees['solve_ms']:.2f} ms, clauses={rq.donnees['clauses']}, conflits={rq.donnees['conflits']}",
            rq.donnees["solve_ms"],
        )

    # 4a. Graphe de Petersen : preuve exacte du nombre chromatique χ = 3
    V, E = graphe_petersen()
    rp2 = lm.resoudre_coloriage_graphe(V, E, 2, nom="Petersen")
    rp3 = lm.resoudre_coloriage_graphe(V, E, 3, nom="Petersen")
    check(
        "4a. Graphe de Petersen : preuve χ = 3",
        rp2.statut == "PROUVE_UNSAT" and rp3.statut == "PROUVE_SAT" and rp3.verifie_independant,
        f"2-col=UNSAT ({rp2.elapsed_ms:.2f} ms), 3-col=SAT vérifié ({rp3.elapsed_ms:.2f} ms)",
        rp2.elapsed_ms + rp3.elapsed_ms,
    )

    # 4b. Principe des Tiroirs PHP(5,4) UNSAT + PHP(4,3) MaxSAT & Cœur Contradictoire Minimal (MUS)
    php54 = [[f"p{i}_{h}" for h in range(4)] for i in range(5)]
    for h in range(4):
        for i in range(5):
            for j in range(i + 1, 5):
                php54.append([f"-p{i}_{h}", f"-p{j}_{h}"])
    r_php54 = lm.resoudre_contraintes(dures=php54)
    check(
        "4b. Principe des Tiroirs PHP(5,4) (UNSAT)",
        r_php54.statut == "PROUVE_UNSAT",
        f"Impossibilité prouvée (conflits={r_php54.donnees.get('conflits')})",
        r_php54.elapsed_ms,
    )

    php43_hard = []
    for h in range(1, 4):
        for i in range(1, 5):
            for j in range(i + 1, 5):
                php43_hard.append([f"-p{i}{h}", f"-p{j}{h}"])
    php43_soft = [
        {"clause": ["p11", "p12", "p13"], "poids": 10, "nom": "Pigeon_1"},
        {"clause": ["p21", "p22", "p23"], "poids": 8, "nom": "Pigeon_2"},
        {"clause": ["p31", "p32", "p33"], "poids": 6, "nom": "Pigeon_3"},
        {"clause": ["p41", "p42", "p43"], "poids": 3, "nom": "Pigeon_4"},
        {"clause": ["extra_ok"], "poids": 1, "nom": "Contrainte_innocente"},
    ]
    r_mus = lm.resoudre_contraintes(dures=php43_hard, souples=php43_soft)
    mus_set = set(r_mus.donnees.get("mus", []))
    check(
        "4c. PHP(4,3) MaxSAT + Extraction MUS exact",
        mus_set == {"Pigeon_1", "Pigeon_2", "Pigeon_3", "Pigeon_4"}
        and r_mus.donnees.get("contraintes_relachees") == ["Pigeon_4"]
        and r_mus.donnees.get("booleens", {}).get("extra_ok") is True,
        f"MUS={sorted(mus_set)} | relâché={r_mus.donnees.get('contraintes_relachees')} | extra_ok=VRAI",
        r_mus.elapsed_ms,
    )

    # 5. Les 6 Portes Auto-Référentielles + Difference Logic Couplé (énumération exhaustive + invariants)
    portes_dures = [
        ["-A", "-B", "-C"], ["-A", "-B", "D"], ["A", "B"], ["A", "C", "-D"],
        ["-B", "A", "E", "-F"], ["-B", "-A", "-E", "-F"], ["F", "B"], ["A", "-E", "B"], ["-A", "E", "B"],
        ["-C", "-D", "F"], ["-C", "D", "-F"], ["-C", "-A"], ["C", "-A", "D", "F"], ["C", "-A", "-D", "-F"],
        ["-D", "-E", "-B"], ["D", "E"], ["D", "B"],
        ["-E", "A", "B", "C"], ["-E", "F"], ["E", "-A", "-F"], ["E", "-B", "-F"], ["E", "-C", "-F"],
        ["-F", "-D", "A"], ["-F", "-D", "E"], ["F", "D"], ["F", "-A", "-E"],
    ]
    portes_idl = [
        {"x": "T1", "y": "T2", "c": -3}, {"x": "T2", "y": "T3", "c": -2},
        {"x": "T3", "y": "T4", "c": -4}, {"x": "T4", "y": "T1", "c": 12},
        {"x": "T2", "y": "T5", "c": -1}, {"x": "T5", "y": "T6", "c": -3},
        {"x": "T6", "y": "T2", "c": 7}, {"x": "T1", "y": "T6", "c": 2},
    ]
    r5 = lm.resoudre_contraintes(dures=portes_dures, differences=portes_idl, max_modeles=8)
    inv = r5.donnees.get("invariants_absolus", {})
    check(
        "5. 6 Portes Auto-Référentielles + IDL (invariants)",
        r5.statut == "PROUVE_SAT" and r5.donnees.get("exhaustif") is True
        and r5.donnees.get("nb_modeles") == 2 and inv == {"B": True, "C": False},
        f"EXACTEMENT {r5.donnees.get('nb_modeles')} mondes | Invariants={inv} | T={r5.donnees.get('valeurs_entieres')}",
        r5.elapsed_ms,
    )

    # 6a. Poséidon Simplexe Révisé 5D × 6 contraintes couplées
    r6a = lm.optimiser_lineaire(
        c=[7, 11, 9, 13, 8],
        A=[[2, 1, 3, 1, 2], [1, 3, 1, 2, 1], [3, 2, 2, 4, 1], [1, 1, 4, 2, 3], [2, 4, 1, 1, 2], [0, 1, 2, 3, 4]],
        b=[40, 35, 55, 48, 42, 50],
        noms=["x1", "x2", "x3", "x4", "x5"],
        objectif="max",
    )
    check(
        "6a. Poséidon Simplexe 5D × 6 contraintes",
        r6a.statut == "OPTIMAL" and r6a.verifie_independant and abs(r6a.donnees["valeur"] - 216.464789) < 1e-4,
        f"max={r6a.donnees['valeur']:.6f} en {r6a.donnees['iterations']} itérations",
        r6a.elapsed_ms,
    )

    # 6b. Algèbre d'Olympiade & Preuves Formelles (Sophie Germain, Peirce, Reductio 6 vars, Intégrale)
    r_sg = lm.analyser("factoriser: n**4 + 1024")
    r_peirce = lm.analyser("tautologie: ((P -> Q) -> P) -> P")
    r_red = lm.calculer_ou_prouver(
        mode="logique",
        premisses=["(A & B) -> C", "C -> (D | E)", "~D", "E -> (F & ~A)", "B"],
        conclusion="~A",
    )
    r_int = lm.analyser("integrer: x**3 * exp(-x)")
    check(
        "6b. Sophie Germain + Peirce + Reductio 6v + Int",
        r_sg.statut == "PROUVE_VALIDE" and "n^2 - 8*n + 32" in str(r_sg.donnees.get("resultat", ""))
        and r_peirce.statut == "PROUVE_VALIDE"
        and r_red.statut == "PROUVE_VALIDE"
        and r_int.statut == "PROUVE_VALIDE",
        f"SG={r_sg.donnees.get('resultat')} | Peirce=OK | Reductio6v=OK | Int=OK",
        r_sg.elapsed_ms + r_peirce.elapsed_ms + r_red.elapsed_ms + r_int.elapsed_ms,
    )

    # 7. Pont optionnel avec le Cerveau Arborescent V15.2 (Entonnoir Stochastique + Clarification 2-tours)
    if avec_cerveau:
        from alix_pensee_totale_exocerveau import AlixPenseeTotaleExocerveau
        eng = AlixPenseeTotaleExocerveau(device="CPU")
        try:
            lm_full = AlixLogomate(arborescence=eng.arborescence)
            rv = lm_full.analyser("Comment améliorer la performance de mon système ?")
            cl = eng.clarifier_arborescence(
                "Une batterie se vide trop vite.",
                "Batterie lithium-ion d'un capteur solaire extérieur à -20°C en hiver, sans changer le panneau solaire.",
            )
            check(
                "7. Pont Logomate <-> Entonnoir V15.2 (2-tours)",
                rv.statut == "OUVERT_V15_2:BLOQUER_ET_CLARIFIER"
                and cl["decision_avant"] == "BLOQUER_ET_CLARIFIER"
                and cl["decision_apres"] == "TRANCHER"
                and cl["delta_ambiguite"] < -0.5,
                f"Vague=BLOQUE(amb=1.0) | Clarif={cl['ambiguite_avant']}->{cl['ambiguite_apres']} (Δ={cl['delta_ambiguite']})",
                rv.elapsed_ms,
            )
        finally:
            eng.close()

    tot_ms = (time.perf_counter() - t_global) * 1000.0
    print("=" * 102)
    print(f"  VERDICT LOGOMATE V16.0 : {passed}/{total} PASS | Temps total : {tot_ms:.1f} ms | 0 LLM | 0 GPU | 0 token")
    print("=" * 102)
    return 0 if passed == total else 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Banc reproductible Alix Logomate V16.0")
    ap.add_argument("--avec-cerveau", action="store_true", help="Inclut le test du pont avec AlixPenseeArborescente V15.2")
    args = ap.parse_args()
    sys.exit(run_bench(avec_cerveau=args.avec_cerveau))
