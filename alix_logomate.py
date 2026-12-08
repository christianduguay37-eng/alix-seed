#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  ⚡📐🧠 ALIX LOGOMATE V16.0 — AUTOMATE DE LOGOS SOUVERAIN (0 LLM, 0 GPU, 0 TOKEN)
================================================================================
  Un avion ne bat pas des ailes pour imiter un oiseau : un Logomate ne cherche
  pas à singer la conversation humaine, il opère directement là où le cerveau
  biologique frappe son plafond (dimensionnalité, explosion combinatoire,
  preuves d'unicité/impossibilité, optimisation multi-contraintes, entonnoir
  probabiliste sans biais d'ego).

  ARCHITECTURE EN 2 ÉTAGES UNIFIÉS :
    ÉTAGE 0 — ORGANES LOGOMATE EXACTS (100 % déterministes, 0 token) :
      1. Hadès CDCL(T) (`solveurs_logomate/hades_dpll_t.py`) :
         - SAT/CNF pur + Difference Logic entière `x - y <= c` (ordonnancement disjonctif)
         - Énumération de mondes + Preuve d'unicité / exhaustivité (`UNSAT`)
         - Extraction d'invariants absolus (vrais/faux dans TOUS les mondes cohérents)
         - Extraction du Cœur Minimal Contradictoire (MUS) & relaxation de coût minimal
         - Encodeurs natifs : Sudoku 9×9 (729 vars, 2^729 états), N-Reines (2^(N^2)),
           Coloriage de graphe (k-chromatique), Principe des Tiroirs PHP(P, H)
      2. Poséidon Simplexe Révisé (`solveurs_logomate/poseidon_v10.py`) :
         - Optimisation linéaire exacte multi-contraintes (`max/min c·x, A·x <= b`)
      3. Calcul Symbolique & Preuve Formelle (`solveurs_logomate/calcul_symbolique.py`) :
         - SymPy (factorisation, équations, dérivées, intégrales, égalités)
         - Prouveur propositionnel exact (tautologies, réduction à l'absurde)
         - Analyse dimensionnelle SI & arithmétique rationnelle exacte

    ÉTAGE 1 — COLONNE VERTÉBRALE ARBORESCENCE SYSTÉMIQUE V15.2 :
      - Compilateur Humain -> Machine (Action focale vs Sujet de fond + Cohérence CSR)
      - Détecteur d'Ambiguïté par Entropie de Shannon + Questions de Coupe
      - Zoom Écosystémique 6 couches (`PHYSIQUE`..`ONTO`) + Tiers Exclu dur
================================================================================
"""

from __future__ import annotations

import itertools
import re
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

from solveurs_logomate import (
    HadesC99Solver,
    RevisedSimplex,
    Solver,
    calculer_exact,
    create_sat_solver,
    hades_c99_available,
    verifier_logique_propositionnelle,
)


@dataclass
class ResultatLogomate:
    """Résultat formel, vérifié et traçable produit par Alix Logomate (0 token)."""
    organe: str
    statut: str                               # PROUVE_SAT | PROUVE_UNSAT | OPTIMAL | PROUVE_VALIDE | OUVERT_V15_2 | ERREUR
    resume: str
    donnees: Dict[str, Any] = field(default_factory=dict)
    verifie_independant: bool = True
    elapsed_ms: float = 0.0
    tokens_used: int = 0

    def formater(self) -> str:
        lines = [
            "=" * 86,
            f"  ALIX LOGOMATE V16.0 [{self.organe}] — {self.statut} ({self.elapsed_ms:.2f} ms | 0 token)",
            "=" * 86,
            f"  {self.resume}",
        ]
        if "grille_texte" in self.donnees:
            lines.append("")
            lines.extend("  " + ln for ln in self.donnees["grille_texte"].splitlines())
        if "invariants_absolus" in self.donnees and self.donnees["invariants_absolus"]:
            inv_s = ", ".join(f"{k}={'VRAI' if v else 'FAUX'}" for k, v in self.donnees["invariants_absolus"].items())
            lines.append(f"  Invariants absolus (tous les mondes) : {inv_s}")
        if "mus" in self.donnees and self.donnees["mus"]:
            lines.append(f"  Cœur contradictoire minimal (MUS)    : {self.donnees['mus']}")
        if "arbre_texte" in self.donnees:
            lines.append("")
            lines.append(self.donnees["arbre_texte"])
        lines.append("=" * 86)
        return "\n".join(lines)


class AlixLogomate:
    """
    Moteur Logomate unifié d'Alix (V16.0) :
    combine solveurs formels exacts (Hadès CDCL(T), Poséidon Simplexe, SymPy/Logique)
    et colonne vertébrale Arborescence Systémique V15.2 (Mode Ouvert + Entonnoir).
    """

    def __init__(self, arborescence: Any = None):
        self.arborescence = arborescence

    # ------------------------------------------------------------------
    # 1. HADÈS CDCL(T) : LOGIQUE PURE, DIFFERENCE LOGIC, UNICITÉ, INVARIANTS & MUS
    # ------------------------------------------------------------------
    def resoudre_contraintes(
        self,
        dures: Sequence[Sequence[str]],
        differences: Optional[Sequence[Dict[str, Any]]] = None,
        souples: Optional[Sequence[Dict[str, Any]]] = None,
        max_modeles: int = 8,
    ) -> ResultatLogomate:
        """
        Résout un système logique (clauses CNF dures + inégalités entières `x - y <= c`
        + clauses souples pondérées optionnelles).
        - Sans clauses souples : énumère jusqu'à `max_modeles` mondes cohérents,
          prouve l'unicité / l'exhaustivité par blocage (`UNSAT`) et extrait les
          `invariants_absolus` (variables identiques dans TOUS les mondes).
        - Avec clauses souples contradictoires : extrait le Cœur Minimal Contradictoire (MUS)
          et la relaxation optimale minimale.
        """
        t0 = time.perf_counter()
        use_idl = bool(differences)
        s = create_sat_solver("idl" if use_idl else None)
        backend = "C99" if isinstance(s, HadesC99Solver) else "Python"
        name_to_var: Dict[str, int] = {}

        def _lit(tok: str) -> int:
            tok = tok.strip()
            neg = tok.startswith("-") or tok.startswith("~")
            nm = tok[1:].strip() if neg else tok
            if nm not in name_to_var:
                name_to_var[nm] = s.new_var()
            return -name_to_var[nm] if neg else name_to_var[nm]

        for cl in dures:
            s.add_clause([_lit(tok) for tok in cl])

        diff_specs = list(differences or [])
        for d in diff_specs:
            x, y, c = str(d["x"]), (None if d.get("y") is None else str(d["y"])), int(d["c"])
            s.add_clause([s.le(x, y, c)])

        # Mode A : Clauses souples pondérées -> détection MUS + relaxation optimale
        if souples:
            soft_items = []
            for idx, sp in enumerate(souples):
                sel = s.add_soft([_lit(tok) for tok in sp["clause"]])
                soft_items.append({
                    "sel": sel,
                    "nom": sp.get("nom", f"soft_{idx+1}"),
                    "poids": float(sp.get("poids", 1.0)),
                    "clause": list(sp["clause"]),
                })
            all_sels = [it["sel"] for it in soft_items]
            sel_to_item = {it["sel"]: it for it in soft_items}

            if s.solve(all_sels):
                env = {nm: s.model_value(v) for nm, v in name_to_var.items()}
                ms = round((time.perf_counter() - t0) * 1000.0, 2)
                return ResultatLogomate(
                    organe="Hades_CDCL_T",
                    statut="OPTIMAL",
                    resume=f"Toutes les contraintes dures et souples ({len(soft_items)}) sont simultanément satisfaites.",
                    donnees={"booleens": env, "valeurs_entieres": dict(getattr(s, "int_model", {}) or {}), "mus": []},
                    elapsed_ms=ms,
                )

            mus_sels = s.minimal_unsat_subset(all_sels) or []
            mus_names = [sel_to_item[sel]["nom"] for sel in mus_sels if sel in sel_to_item]
            # Relaxation minimale exacte par sous-ensembles de coût croissant sur le MUS
            best_cost = float("inf")
            best_relaxed: List[str] = []
            best_env: Dict[str, bool] = {}
            best_int: Dict[str, int] = {}
            if len(soft_items) <= 18:
                n_s = len(soft_items)
                # Trier les candidats de relâchement par coût total croissant
                candidates = []
                for k in range(1, min(n_s, 5) + 1):
                    for comb in itertools.combinations(range(n_s), k):
                        cost = sum(soft_items[i]["poids"] for i in comb)
                        candidates.append((cost, comb))
                candidates.sort(key=lambda x: x[0])
                for cost, comb in candidates:
                    if cost >= best_cost:
                        break
                    keep = [soft_items[i]["sel"] for i in range(n_s) if i not in comb]
                    if s.solve(keep):
                        best_cost = cost
                        best_relaxed = [soft_items[i]["nom"] for i in comb]
                        best_env = {nm: s.model_value(v) for nm, v in name_to_var.items()}
                        best_int = dict(getattr(s, "int_model", {}) or {})
                        break
            ms = round((time.perf_counter() - t0) * 1000.0, 2)
            return ResultatLogomate(
                organe="Hades_CDCL_T_MUS",
                statut="OPTIMAL_AVEC_RELAXATION" if best_relaxed else "PROUVE_UNSAT",
                resume=(
                    f"Contradiction prouvée : MUS={mus_names} | Relaxation minimale={best_relaxed} (coût={best_cost:.1f})"
                    if best_relaxed else f"Contradiction dure : MUS={mus_names}"
                ),
                donnees={
                    "mus": mus_names,
                    "contraintes_relachees": best_relaxed,
                    "cout_relaxation": best_cost if best_relaxed else None,
                    "booleens": best_env,
                    "valeurs_entieres": best_int,
                    "conflits": s.n_conflicts,
                },
                elapsed_ms=ms,
            )

        # Mode B : Clauses dures pures (+ Difference Logic) -> énumération + preuve d'unicité + invariants absolus
        modeles: List[Dict[str, bool]] = []
        int_modeles: List[Dict[str, int]] = []
        exhaustif = False
        while len(modeles) < max_modeles:
            if not s.solve():
                exhaustif = True
                break
            env = {nm: s.model_value(v) for nm, v in name_to_var.items()}
            # Vérification indépendante des clauses dures
            ok_cnf = all(
                any((not env[t[1:]] if t.startswith(("-", "~")) else env[t]) for t in cl)
                for cl in dures
            )
            int_env = dict(getattr(s, "int_model", {}) or {})
            ok_idl = all(
                int_env.get(str(d["x"]), 0) - (0 if d.get("y") is None else int_env.get(str(d["y"]), 0)) <= int(d["c"])
                for d in diff_specs
            ) if use_idl else True
            if not (ok_cnf and ok_idl):
                raise AssertionError("Modèle Hadès invalide lors de la vérification indépendante.")
            modeles.append(env)
            if use_idl:
                int_modeles.append(int_env)
            if not name_to_var:
                exhaustif = True
                break
            # Clause de blocage sur les variables booléennes pour chercher le monde suivant
            s.add_clause([(-v if env[nm] else v) for nm, v in name_to_var.items()])

        if not exhaustif and name_to_var and len(modeles) == max_modeles:
            exhaustif = not s.solve()

        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        if not modeles:
            return ResultatLogomate(
                organe="Hades_CDCL_T",
                statut="PROUVE_UNSAT",
                resume=f"Contradiction formelle prouvée (0 monde cohérent, {s.n_conflicts} conflits).",
                donnees={"nb_modeles": 0, "exhaustif": True, "conflits": s.n_conflicts},
                elapsed_ms=ms,
            )

        # Extraire les INVARIANTS ABSOLUS (vrais ou faux dans TOUS les mondes trouvés si exhaustif)
        invariants: Dict[str, bool] = {}
        if exhaustif:
            for nm in sorted(name_to_var):
                vals = {m[nm] for m in modeles}
                if len(vals) == 1:
                    invariants[nm] = next(iter(vals))

        est_unique = exhaustif and (len(modeles) == 1)
        desc_u = "UNIQUE (unicité prouvée)" if est_unique else (
            f"EXACTEMENT {len(modeles)} mondes cohérents (exhaustivité prouvée)"
            if exhaustif else f"Au moins {len(modeles)} mondes cohérents"
        )
        return ResultatLogomate(
            organe="Hades_CDCL_T",
            statut="PROUVE_SAT",
            resume=f"{desc_u} | {len(name_to_var)} vars, {len(dures)} clauses, {len(diff_specs)} inégalités IDL.",
            donnees={
                "nb_modeles": len(modeles),
                "exhaustif": exhaustif,
                "est_unique": est_unique,
                "modeles": modeles,
                "valeurs_entieres": int_modeles[0] if int_modeles else {},
                "invariants_absolus": invariants,
                "conflits": s.n_conflicts,
            },
            elapsed_ms=ms,
        )

    # ------------------------------------------------------------------
    # 2. ENCODEURS COMBINATOIRES EXTRÊMES (N-REINES, SUDOKU, GRAPHES, TIROIRS)
    # ------------------------------------------------------------------
    def resoudre_n_reines(self, n: int) -> ResultatLogomate:
        """Résout le problème des N-Reines (espace 2^(N^2)) par Hadès CDCL(T) + vérification indépendante."""
        t0 = time.perf_counter()
        s = create_sat_solver()
        backend = "C99" if isinstance(s, HadesC99Solver) else "Python"
        v = {(r, c): s.new_var() for r in range(n) for c in range(n)}
        n_cl = 0
        for r in range(n):
            s.add_clause([v[(r, c)] for c in range(n)])
            n_cl += 1
            for c1 in range(n):
                for c2 in range(c1 + 1, n):
                    s.add_clause([-v[(r, c1)], -v[(r, c2)]])
                    n_cl += 1
        for c in range(n):
            for r1 in range(n):
                for r2 in range(r1 + 1, n):
                    s.add_clause([-v[(r1, c)], -v[(r2, c)]])
                    n_cl += 1
        for r1 in range(n):
            for c1 in range(n):
                for r2 in range(r1 + 1, n):
                    for c2 in range(n):
                        if abs(r1 - r2) == abs(c1 - c2):
                            s.add_clause([-v[(r1, c1)], -v[(r2, c2)]])
                            n_cl += 1

        t_solve = time.perf_counter()
        sat = s.solve()
        ms_solve = round((time.perf_counter() - t_solve) * 1000.0, 2)
        ms_tot = round((time.perf_counter() - t0) * 1000.0, 2)
        queens = [(r, c) for r in range(n) for c in range(n) if sat and s.model_value(v[(r, c)])]
        valid = (
            sat
            and len(queens) == n
            and len({r for r, _ in queens}) == n
            and len({c for _, c in queens}) == n
            and len({r - c for r, c in queens}) == n
            and len({r + c for r, c in queens}) == n
        )
        board = "\n".join(" ".join("Q" if (r, c) in queens else "." for c in range(n)) for r in range(n)) if (valid and n <= 20) else ""
        return ResultatLogomate(
            organe="Hades_N_Reines",
            statut="PROUVE_SAT" if valid else ("PROUVE_UNSAT" if not sat else "ERREUR"),
            resume=(
                f"{n}-Reines ({n*n} vars, {n_cl} clauses, espace 2^{n*n}) résolu en {ms_solve:.2f} ms "
                f"(encodage+solve={ms_tot:.2f} ms, conflits={s.n_conflicts})."
            ),
            donnees={
                "n": n,
                "vars": n * n,
                "clauses": n_cl,
                "solve_ms": ms_solve,
                "reines": queens,
                "grille_texte": board,
                "conflits": s.n_conflicts,
            },
            verifie_independant=valid or (not sat),
            elapsed_ms=ms_tot,
        )

    def resoudre_sudoku(self, grille_81: str, prouver_unicite: bool = True, nom: str = "Sudoku 9×9") -> ResultatLogomate:
        """Résout un Sudoku 9×9 (729 vars, ~12 000 clauses, espace 2^729) et prouve formellement son unicité."""
        clean = re.sub(r"[^0-9.]", "", grille_81).replace(".", "0")
        if len(clean) != 81:
            return ResultatLogomate("Hades_Sudoku", "ERREUR", f"Grille invalide ({len(clean)} cases au lieu de 81).", verifie_independant=False)

        t0 = time.perf_counter()
        s = create_sat_solver()
        backend = "C99" if isinstance(s, HadesC99Solver) else "Python"
        v = {(r, c, d): s.new_var() for r in range(9) for c in range(9) for d in range(1, 10)}
        n_cl = 0
        for r in range(9):
            for c in range(9):
                s.add_clause([v[(r, c, d)] for d in range(1, 10)]); n_cl += 1
                for d1 in range(1, 10):
                    for d2 in range(d1 + 1, 10):
                        s.add_clause([-v[(r, c, d1)], -v[(r, c, d2)]]); n_cl += 1
        for r in range(9):
            for d in range(1, 10):
                s.add_clause([v[(r, c, d)] for c in range(9)]); n_cl += 1
                for c1 in range(9):
                    for c2 in range(c1 + 1, 9):
                        s.add_clause([-v[(r, c1, d)], -v[(r, c2, d)]]); n_cl += 1
        for c in range(9):
            for d in range(1, 10):
                s.add_clause([v[(r, c, d)] for r in range(9)]); n_cl += 1
                for r1 in range(9):
                    for r2 in range(r1 + 1, 9):
                        s.add_clause([-v[(r1, c, d)], -v[(r2, c, d)]]); n_cl += 1
        for br in range(3):
            for bc in range(3):
                cells = [(br * 3 + dr, bc * 3 + dc) for dr in range(3) for dc in range(3)]
                for d in range(1, 10):
                    s.add_clause([v[(r, c, d)] for r, c in cells]); n_cl += 1
                    for i in range(9):
                        for j in range(i + 1, 9):
                            s.add_clause([-v[(cells[i][0], cells[i][1], d)], -v[(cells[j][0], cells[j][1], d)]]); n_cl += 1
        clues = 0
        for idx, ch in enumerate(clean):
            if ch in "123456789":
                r, c = divmod(idx, 9)
                s.add_clause([v[(r, c, int(ch))]]); n_cl += 1
                clues += 1

        t_solve = time.perf_counter()
        sat = s.solve()
        ms_solve = round((time.perf_counter() - t_solve) * 1000.0, 2)
        if not sat:
            return ResultatLogomate(
                "Hades_Sudoku", "PROUVE_UNSAT",
                f"{nom} ({clues} indices) : aucune solution possible ({ms_solve:.2f} ms).",
                donnees={"indices": clues, "clauses": n_cl, "solve_ms": ms_solve},
                elapsed_ms=round((time.perf_counter() - t0) * 1000.0, 2),
            )

        grid = [[0] * 9 for _ in range(9)]
        block_cl = []
        for r in range(9):
            for c in range(9):
                for d in range(1, 10):
                    if s.model_value(v[(r, c, d)]):
                        grid[r][c] = d
                        block_cl.append(-v[(r, c, d)])

        ok = (
            all(sorted(grid[r]) == list(range(1, 10)) for r in range(9))
            and all(sorted(grid[r][c] for r in range(9)) == list(range(1, 10)) for c in range(9))
            and all(sorted(grid[br * 3 + dr][bc * 3 + dc] for dr in range(3) for dc in range(3)) == list(range(1, 10)) for br in range(3) for bc in range(3))
            and all(grid[i // 9][i % 9] == int(ch) for i, ch in enumerate(clean) if ch in "123456789")
        )

        est_unique = None
        ms_uniq = 0.0
        if prouver_unicite:
            t_u = time.perf_counter()
            s.add_clause(block_cl)
            est_unique = not s.solve()
            ms_uniq = round((time.perf_counter() - t_u) * 1000.0, 2)

        rows_txt = []
        for r in range(9):
            rows_txt.append(" ".join(str(grid[r][c]) + (" |" if c in (2, 5) else "") for c in range(9)))
            if r in (2, 5):
                rows_txt.append("------+-------+------")
        uniq_txt = f" | Unicité={'PROUVÉE' if est_unique else 'MULTIPLE'} ({ms_uniq:.2f} ms)" if prouver_unicite else ""
        return ResultatLogomate(
            organe="Hades_Sudoku_729",
            statut="PROUVE_SAT" if ok else "ERREUR",
            resume=f"{nom} ({clues} indices, 729 vars, {n_cl} clauses, espace 2^729) résolu en {ms_solve:.2f} ms{uniq_txt}.",
            donnees={
                "indices": clues,
                "clauses": n_cl,
                "solve_ms": ms_solve,
                "unicite_ms": ms_uniq,
                "est_unique": est_unique,
                "grille": grid,
                "grille_texte": "\n".join(rows_txt),
                "conflits": s.n_conflicts,
            },
            verifie_independant=ok,
            elapsed_ms=round((time.perf_counter() - t0) * 1000.0, 2),
        )

    def resoudre_coloriage_graphe(
        self,
        sommets: Sequence[Any],
        aretes: Sequence[Tuple[Any, Any]],
        k_couleurs: int,
        nom: str = "Graphe",
    ) -> ResultatLogomate:
        """Décide et prouve le k-coloriage exact d'un graphe arbitraire par Hadès CDCL(T)."""
        t0 = time.perf_counter()
        s = create_sat_solver()
        backend = "C99" if isinstance(s, HadesC99Solver) else "Python"
        v = {(u, c): s.new_var() for u in sommets for c in range(k_couleurs)}
        n_cl = 0
        for u in sommets:
            s.add_clause([v[(u, c)] for c in range(k_couleurs)]); n_cl += 1
            for c1 in range(k_couleurs):
                for c2 in range(c1 + 1, k_couleurs):
                    s.add_clause([-v[(u, c1)], -v[(u, c2)]]); n_cl += 1
        for a, b in aretes:
            for c in range(k_couleurs):
                s.add_clause([-v[(a, c)], -v[(b, c)]]); n_cl += 1
        sat = s.solve()
        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        if not sat:
            return ResultatLogomate(
                organe="Hades_Coloriage",
                statut="PROUVE_UNSAT",
                resume=f"{nom} ({len(sommets)} sommets, {len(aretes)} arêtes) : {k_couleurs}-coloriage IMPOSSIBLE prouvé (χ > {k_couleurs}, {s.n_conflicts} conflits).",
                donnees={"k": k_couleurs, "clauses": n_cl, "conflits": s.n_conflicts},
                elapsed_ms=ms,
            )
        col = {u: next(c for c in range(k_couleurs) if s.model_value(v[(u, c)])) for u in sommets}
        ok = all(col[a] != col[b] for a, b in aretes)
        return ResultatLogomate(
            organe="Hades_Coloriage",
            statut="PROUVE_SAT" if ok else "ERREUR",
            resume=f"{nom} ({len(sommets)} sommets, {len(aretes)} arêtes) : {k_couleurs}-coloriage VALIDE prouvé (0 arête monochromatique).",
            donnees={"k": k_couleurs, "clauses": n_cl, "coloriage": col, "conflits": s.n_conflicts},
            verifie_independant=ok,
            elapsed_ms=ms,
        )

    # ------------------------------------------------------------------
    # 3. POSÉIDON SIMPLEXE RÉVISÉ (OPTIMISATION LINÉAIRE EXACTE)
    # ------------------------------------------------------------------
    def optimiser_lineaire(
        self,
        c: Sequence[float],
        A: Sequence[Sequence[float]],
        b: Sequence[float],
        noms: Optional[Sequence[str]] = None,
        objectif: str = "max",
    ) -> ResultatLogomate:
        t0 = time.perf_counter()
        # Poséidon `RevisedSimplex` MINIMISE c·x : on inverse le signe pour un objectif `max`.
        c_eff = [-float(x) for x in c] if objectif == "max" else [float(x) for x in c]
        rs = RevisedSimplex([list(r) for r in A], list(b), c_eff)
        res = rs.resoudre()
        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        statut = str(res.get("statut", "INCONNU")).upper()
        if statut != "OPTIMAL":
            return ResultatLogomate("Poseidon_Simplex", statut, f"Optimisation linéaire : {statut}", donnees=res, elapsed_ms=ms)
        val = float(res["objective"]) * (-1.0 if objectif == "max" else 1.0)
        xs = list(res["x"])
        var_names = list(noms) if noms else [f"x{i+1}" for i in range(len(xs))]
        sol_map = {var_names[i]: round(float(xs[i]), 6) for i in range(len(xs))}
        marges = [round(float(b[r]) - sum(float(A[r][j]) * float(xs[j]) for j in range(len(xs))), 6) for r in range(len(b))]
        ok = all(x >= -1e-7 for x in xs) and all(m >= -1e-6 for m in marges)
        return ResultatLogomate(
            organe="Poseidon_Simplex",
            statut="OPTIMAL" if ok else "ERREUR",
            resume=f"Optimum {objectif} = {val:.6f} en {res.get('iterations')} itérations | {sol_map}",
            donnees={"valeur": round(val, 6), "solution": sol_map, "marges": marges, "iterations": res.get("iterations")},
            verifie_independant=ok,
            elapsed_ms=ms,
        )

    # ------------------------------------------------------------------
    # 4. CALCUL SYMBOLIQUE & PROUVEUR LOGIQUE PROPOSITIONNEL
    # ------------------------------------------------------------------
    def calculer_ou_prouver(
        self,
        expression: Optional[str] = None,
        mode: str = "auto",
        action: str = "auto",
        variable: Optional[str] = None,
        premisses: Optional[Sequence[str]] = None,
        conclusion: Optional[str] = None,
    ) -> ResultatLogomate:
        t0 = time.perf_counter()
        if mode == "logique" or conclusion is not None:
            res = verifier_logique_propositionnelle(
                formule=expression or "",
                premisses=list(premisses) if premisses else None,
                conclusion=conclusion,
            )
            ms = round((time.perf_counter() - t0) * 1000.0, 2)
            ok = bool(res.get("tautologie"))
            return ResultatLogomate(
                organe="Prouveur_Logique_Exact",
                statut="PROUVE_VALIDE" if ok else "REFUTE_CONTRE_EXEMPLE",
                resume=f"{res.get('enonce')} -> {res.get('resultat')}" + (f" (contre-exemple={res.get('contre_exemple')})" if res.get("contre_exemple") else ""),
                donnees=res,
                elapsed_ms=ms,
            )
        res = calculer_exact(expression=expression or "", mode=mode, action=action, variable=variable)
        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        ok = res.get("statut") == "OK"
        return ResultatLogomate(
            organe="Calculateur_Symbolique_Exact",
            statut="PROUVE_VALIDE" if ok else "ERREUR",
            resume=f"{res.get('action', mode)}({expression}) = {res.get('resultat')}",
            donnees=res,
            verifie_independant=ok,
            elapsed_ms=ms,
        )

    # ------------------------------------------------------------------
    # 5. ROUTE UNIFIÉE : LOGOMATE FORMEL -> ARBORESCENCE SYSTÉMIQUE V15.2
    # ------------------------------------------------------------------
    def analyser(self, requete: str) -> ResultatLogomate:
        """
        Point d'entrée unique Logomate V16.0 :
          - Détecte automatiquement les requêtes formelles/combinatoires/mathématiques
            (`sudoku:...`, `reines:N`, `tautologie:...`, `factoriser:...`, `resoudre:...`,
             `integrer:...`, `deriver:...`, équations symboliques) -> exécution exacte 0 ambiguïté.
          - Sinon bascule sur la colonne vertébrale Arborescence Systémique V15.2
            (Compilateur Humain->Machine + Entonnoir Shannon + Questions de Coupe + Zoom 6 couches).
        """
        q = (requete or "").strip()
        ql = q.lower()

        m_sud = re.match(r"^(?:sudoku\s*[:=]\s*)?([0-9.]{81})$", re.sub(r"\s+", "", q), re.I)
        if m_sud:
            return self.resoudre_sudoku(m_sud.group(1), prouver_unicite=True)

        m_q = re.match(r"^(?:reines?|queens?)\s*[:=\s]\s*(\d+)$", ql)
        if m_q:
            return self.resoudre_n_reines(int(m_q.group(1)))

        m_log = re.match(r"^(?:tautologie|logique|prouver)\s*[:=]\s*(.+)$", q, re.I)
        if m_log:
            return self.calculer_ou_prouver(mode="logique", conclusion=m_log.group(1).strip())

        for pref, act in (
            ("factoriser", "factoriser"), ("factor", "factoriser"),
            ("resoudre", "resoudre"), ("résoudre", "resoudre"), ("solve", "resoudre"),
            ("integrer", "integrer"), ("intégrer", "integrer"), ("integrate", "integrer"),
            ("deriver", "deriver"), ("dériver", "deriver"), ("diff", "deriver"),
            ("simplifier", "simplifier"), ("developper", "developper"),
        ):
            m_sym = re.match(rf"^{pref}\s*[:=]\s*(.+)$", q, re.I)
            if m_sym:
                return self.calculer_ou_prouver(expression=m_sym.group(1).strip(), mode="sympy", action=act)

        if self.arborescence is not None:
            mm = self.arborescence.penser(q)
            diag = mm.diagnostic_entonnoir
            stat = (
                f"OUVERT_V15_2:{diag.decision_entonnoir}"
                if diag is not None else "OUVERT_V15_2"
            )
            resume = (
                f"Entonnoir {diag.niveau_ambiguite} (amb={diag.ambiguite_score:.2f}, H_norm={diag.entropie_normalisee:.2f})"
                if diag is not None else mm.question_directrice
            )
            return ResultatLogomate(
                organe="Arborescence_Systemique_V15_2",
                statut=stat,
                resume=resume,
                donnees={
                    "arbre_texte": mm.formater_arbre_lisible(),
                    "modele_mental": mm,
                    "compilation": mm.compilation,
                    "diagnostic_entonnoir": diag,
                },
                elapsed_ms=mm.elapsed_ms,
            )

        return ResultatLogomate(
            organe="Alix_Logomate",
            statut="NON_ROUTE",
            resume="Requête en langage naturel reçue sans `arborescence` V15.2 attachée (passez `arborescence=AlixPenseeArborescente(...)` ou un préfixe formel `sudoku:`, `reines:`, `factoriser:`, `resoudre:`, `tautologie:`).",
            verifie_independant=False,
        )


def graphe_petersen() -> Tuple[List[int], List[Tuple[int, int]]]:
    """Graphe de Petersen canonique (10 sommets, 15 arêtes, nombre chromatique exact χ = 3)."""
    sommets = list(range(10))
    aretes = [
        (0, 1), (1, 2), (2, 3), (3, 4), (4, 0),
        (5, 7), (7, 9), (9, 6), (6, 8), (8, 5),
        (0, 5), (1, 6), (2, 7), (3, 8), (4, 9),
    ]
    return sommets, aretes


if __name__ == "__main__":
    import argparse
    if sys.platform.startswith("win"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass

    ap = argparse.ArgumentParser(description="Alix Logomate V16.0 — Automate de Logos Souverain (0 LLM, 0 GPU, 0 token)")
    ap.add_argument("requete", nargs="?", default=None, help="Requête formelle (`reines:16`, `sudoku:...`, `factoriser:n**4+1024`, `tautologie:((P->Q)->P)->P`)")
    ap.add_argument("--reines", type=int, default=None, help="Résoudre N-Reines")
    ap.add_argument("--sudoku", type=str, default=None, help="Résoudre un Sudoku 81 caractères (+ preuve d'unicité)")
    ap.add_argument("--petersen", action="store_true", help="Prouver χ(Petersen) = 3 (2-coloriage UNSAT + 3-coloriage SAT)")
    args = ap.parse_args()

    lm = AlixLogomate()
    if args.reines is not None:
        print(lm.resoudre_n_reines(args.reines).formater())
    elif args.sudoku is not None:
        print(lm.resoudre_sudoku(args.sudoku, prouver_unicite=True).formater())
    elif args.petersen:
        V, E = graphe_petersen()
        print(lm.resoudre_coloriage_graphe(V, E, 2, nom="Graphe de Petersen").formater())
        print(lm.resoudre_coloriage_graphe(V, E, 3, nom="Graphe de Petersen").formater())
    elif args.requete:
        print(lm.analyser(args.requete).formater())
    else:
        inkala = "800000000003600000070090200050007000000045700000100030001000068008500010090000400"
        print(lm.resoudre_sudoku(inkala, prouver_unicite=True, nom="Arto Inkala 2012 (World's Hardest Sudoku)").formater())
