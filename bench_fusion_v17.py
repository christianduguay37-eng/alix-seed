#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  🏛️⚡🌳 BANC REPRODUCTIBLE ALIX V17.0 — COLONNE UNIFIÉE ZÉRO-SILO (9 ÉPREUVES)
================================================================================
  Vérifie de bout en bout les 4 nouveaux organes ET la fusion totale V17.0
  (un seul moteur continu, 0 LLM, 0 GPU, 0 cloud, 0 token généré) :
    1. Langage Naturel FR -> Hadès CDCL(T) + IDL (ordonnancement + incompatibilités)
    2. Langage Naturel FR -> Hadès CDCL(T) Preuve d'impossibilité (`PROUVE_UNSAT`)
    3. Langage Naturel FR -> Poséidon Simplexe Révisé (`OPTIMAL = 2200.0`)
    4. Langage Naturel FR -> SymPy Algèbre exacte sans préfixe (Sophie Germain)
    5. Portfolio C99 Multi-Cœurs (CDCL diversifiés + ProbSAT natif sur 500 vars / 2^500)
    6. Mémoire Permanente des Preuves Certifiées SHA-256 (invariance à l'ordre + rappel < 15 ms)
    7. Propagation Causale Signée Multi-Sauts (+/- : cascade trophique à 3 étages)
    8. Détection de Boucles de Rétroaction (`BOUCLE_EMBALLEMENT` +1 vs `BOUCLE_REGULATION` -1)
    9. Fusion Zéro-Silo : `arborescence.penser()` == `logomate.analyser()` + Entonnoir Shannon
================================================================================
"""
from __future__ import annotations

import itertools
import random
import sys
import tempfile
import time
from pathlib import Path

if sys.platform.startswith("win"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

from alix_arborescence_systemique import AlixPenseeArborescente
from alix_logomate import AlixLogomate
from solveurs_logomate import HadesC99Solver, MemoirePreuvesSouveraine


def run_bench() -> int:
    print("=" * 102)
    print("  🏛️⚡🌳 ALIX V17.0 — VALIDATION COLONNE UNIFIÉE ZÉRO-SILO (SOLVEURS + MÉMOIRE + CAUSALITÉ)")
    print("=" * 102)
    t_all = time.perf_counter()
    passed = 0
    total = 0

    tmp_ledger = Path(tempfile.gettempdir()) / "alix_bench_v17_preuves.jsonl"
    tmp_ledger.unlink(missing_ok=True)

    arbo = AlixPenseeArborescente()
    # Utiliser un registre isolé temporaire pour mesurer proprement résolution froide vs rappel chaud
    arbo.logomate.memoire_preuves = MemoirePreuvesSouveraine(ledger_path=tmp_ledger)

    def check(nom: str, cond: bool, detail: str, ms: float) -> None:
        nonlocal passed, total
        total += 1
        if cond:
            passed += 1
        tag = "PASS" if cond else "FAIL"
        print(f"  [{tag}] {nom:<50s} | {ms:7.2f} ms | {detail}")

    try:
        # 1. Langage naturel FR -> Hadès CDCL(T) + IDL via `arbo.penser()` directement !
        mm1 = arbo.penser(
            "Planifie l'atelier : T1 finit au moins 3h avant T2, T2 finit au moins 2h avant T3, échéance max 8h. "
            "Au moins une parmi M1, M2, M3. M1 ne peut pas tourner avec M2. Si M3 alors M2. M1 est obligatoire."
        )
        pf1 = mm1.preuve_formelle
        inv1 = pf1.donnees.get("invariants_absolus", {}) if pf1 else {}
        tint1 = pf1.donnees.get("valeurs_entieres", {}) if pf1 else {}
        ok_t1 = (
            pf1 is not None
            and pf1.statut == "PROUVE_SAT"
            and inv1 == {"M1": True, "M2": False, "M3": False}
            and tint1.get("T2", 0) - tint1.get("T1", 0) >= 3
            and tint1.get("T3", 0) - tint1.get("T2", 0) >= 2
            and 0 <= tint1.get("T1", -1) and tint1.get("T3", 99) <= 8
        )
        check(
            "1. NL FR -> Hadès CDCL(T) + IDL (via arbo.penser)",
            ok_t1,
            f"mode={mm1.mode} | inv={inv1} | T={tint1}",
            mm1.elapsed_ms,
        )

        # 2. Langage naturel FR -> Preuve d'impossibilité d'échéance (`PROUVE_UNSAT`)
        mm2 = arbo.penser(
            "T1 finit au moins 3h avant T2, T2 finit au moins 2h avant T3, échéance max 4h."
        )
        pf2 = mm2.preuve_formelle
        check(
            "2. NL FR -> Preuve d'échéance impossible (UNSAT)",
            pf2 is not None and pf2.statut == "PROUVE_UNSAT",
            f"statut={pf2.statut if pf2 else None} (3h + 2h = 5h > 4h réfute tout planning)",
            mm2.elapsed_ms,
        )

        # 3. Langage naturel FR -> Poséidon Simplexe Révisé via `arbo.penser()`
        mm3 = arbo.penser(
            "Une usine fabrique deux modèles A et B. Maximiser le profit 40 A + 30 B "
            "sous les contraintes : 2 A + 1 B <= 100 et 1 A + 2 B <= 80."
        )
        pf3 = mm3.preuve_formelle
        sol3 = pf3.donnees.get("solution", {}) if pf3 else {}
        check(
            "3. NL FR -> Poséidon Simplexe (via arbo.penser)",
            pf3 is not None
            and pf3.statut == "OPTIMAL"
            and abs(pf3.donnees.get("valeur", 0.0) - 2200.0) < 1e-4
            and abs(sol3.get("A", 0.0) - 40.0) < 1e-4
            and abs(sol3.get("B", 0.0) - 20.0) < 1e-4,
            f"profit_max={pf3.donnees.get('valeur') if pf3 else None} | allocation={sol3}",
            mm3.elapsed_ms,
        )

        # 4. Langage naturel FR sans préfixe -> SymPy exact (Identité de Sophie Germain)
        mm4 = arbo.penser("Peux-tu factoriser n^4 + 1024 ?")
        pf4 = mm4.preuve_formelle
        res4 = str(pf4.donnees.get("resultat", "")) if pf4 else ""
        check(
            "4. NL FR sans préfixe -> SymPy (Sophie Germain)",
            pf4 is not None and pf4.statut == "PROUVE_VALIDE" and "n^2 - 8*n + 32" in res4,
            f"factorisation={res4}",
            mm4.elapsed_ms,
        )

        # 5. Portfolio C99 Multi-Cœurs (CDCL diversifiés + ProbSAT natif sur 3-SAT N=500, M=2130)
        rng = random.Random(42)
        secret = {v: rng.choice([True, False]) for v in range(1, 501)}
        cl_500 = []
        while len(cl_500) < 2130:
            vs = rng.sample(range(1, 501), 3)
            cl = [v if rng.random() < 0.5 else -v for v in vs]
            if any((secret[abs(l)] if l > 0 else not secret[abs(l)]) for l in cl):
                cl_500.append(cl)
        t5 = time.perf_counter()
        s5 = HadesC99Solver(500)
        for c in cl_500:
            s5.add_clause(c)
        sat5 = s5.solve(n_threads=8, max_flips=10_000_000)
        ms5 = (time.perf_counter() - t5) * 1000.0
        verif5 = bool(sat5) and all(any(s5.model_value(l) for l in c) for c in cl_500)
        check(
            "5. Portfolio C99 8T (3-SAT 500 vars, 2^500 états)",
            verif5,
            f"SAT vérifié | gagnant={s5.last_winner_kind} | 2130 clauses",
            ms5,
        )

        # 6. Mémoire Permanente des Preuves Certifiées SHA-256 (Paley K_17 : froid -> mélangé chaud)
        edges = {}
        vid = 0
        for i in range(17):
            for j in range(i + 1, 17):
                vid += 1
                edges[(i, j)] = vid
        cl_k17 = []
        for quad in itertools.combinations(range(17), 4):
            es = [edges[(quad[a], quad[b])] for a in range(4) for b in range(a + 1, 4)]
            cl_k17.append([-e for e in es])
            cl_k17.append([e for e in es])
        r_cold = arbo.logomate.resoudre_cnf_entier_certifie(cl_k17, nom="Ramsey_R44_Paley_K17")
        cl_shuf = [rng.sample(list(c), len(c)) for c in rng.sample(cl_k17, len(cl_k17))]
        r_warm = arbo.logomate.resoudre_cnf_entier_certifie(cl_shuf, nom="Ramsey_R44_Paley_K17_melange")
        check(
            "6. Mémoire SHA-256 canonique (4760 cl. mélangées)",
            r_cold.statut == "PROUVE_SAT"
            and not r_cold.donnees["hit_memoire"]
            and r_warm.statut == "PROUVE_SAT"
            and r_warm.donnees["hit_memoire"]
            and r_warm.verifie_independant,
            f"froid={r_cold.elapsed_ms:.1f} ms -> rappel mélangé={r_warm.elapsed_ms:.2f} ms (témoin revérifié 100%)",
            r_warm.elapsed_ms,
        )

        # 7. Propagation Causale Signée Multi-Sauts (+/- : cascade trophique)
        mm7 = arbo.penser(
            "Si la population de prédateurs diminue. Les prédateurs chassent les herbivores. "
            "Les herbivores mangent les jeunes arbres."
        )
        ac7 = mm7.analyse_causale
        vp7 = ac7.variations_predites if ac7 else {}
        check(
            "7. Causalité Signée (+/-) : cascade 3 sauts",
            ac7 is not None
            and vp7.get("prédateur") == -1
            and vp7.get("herbivore") == +1
            and vp7.get("jeune arbre") == -1,
            f"variations={vp7}",
            mm7.elapsed_ms,
        )

        # 8. Détection des Boucles de Rétroaction (`BOUCLE_EMBALLEMENT` +1 vs `BOUCLE_REGULATION` -1)
        mm8a = arbo.penser(
            "La température augmente la résistance électrique. "
            "La résistance électrique augmente la chaleur. La chaleur augmente la température."
        )
        mm8b = arbo.penser(
            "La température corporelle augmente la transpiration. "
            "La transpiration diminue la température corporelle."
        )
        b_pos = mm8a.analyse_causale.boucles_retroaction if mm8a.analyse_causale else []
        b_neg = mm8b.analyse_causale.boucles_retroaction if mm8b.analyse_causale else []
        check(
            "8. Boucles de rétroaction (+1 Emballement / -1 Rég.)",
            any(b.type_boucle == "BOUCLE_EMBALLEMENT" and b.produit_signes == +1 for b in b_pos)
            and any(b.type_boucle == "BOUCLE_REGULATION" and b.produit_signes == -1 for b in b_neg),
            f"boucle_pos={b_pos[0].type_boucle if b_pos else None}(+1) | boucle_neg={b_neg[0].type_boucle if b_neg else None}(-1)",
            mm8a.elapsed_ms + mm8b.elapsed_ms,
        )

        # 9. Fusion Zéro-Silo : `arbo.penser()` == `arbo.logomate.analyser()` + Entonnoir Shannon intact
        mm9_vague = arbo.penser("Comment améliorer la performance de mon système ?")
        rl9_lp = arbo.logomate.analyser(
            "Maximiser le profit 40 A + 30 B sous les contraintes : 2 A + 1 B <= 100 et 1 A + 2 B <= 80."
        )
        check(
            "9. Colonne Unique Zéro-Silo (Preuve + Entonnoir)",
            mm9_vague.diagnostic_entonnoir is not None
            and mm9_vague.diagnostic_entonnoir.decision_entonnoir == "BLOQUER_ET_CLARIFIER"
            and rl9_lp.statut == "OPTIMAL"
            and "modele_mental" in rl9_lp.donnees,
            f"vague={mm9_vague.diagnostic_entonnoir.decision_entonnoir} | LP via logomate+arbo={rl9_lp.statut}",
            mm9_vague.elapsed_ms + rl9_lp.elapsed_ms,
        )

    finally:
        arbo.close()
        tmp_ledger.unlink(missing_ok=True)

    tot_ms = (time.perf_counter() - t_all) * 1000.0
    print("=" * 102)
    print(f"  VERDICT FUSION V17.0 : {passed}/{total} PASS | Temps total : {tot_ms:.1f} ms | 0 LLM | 0 GPU | 0 token")
    print("=" * 102)
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(run_bench())
