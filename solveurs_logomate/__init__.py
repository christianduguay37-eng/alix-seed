"""Solveurs formels souverains d'Alix Logomate V17.0 (0 LLM, 0 GPU, 0 token, 100 % CPU)."""
from .hades_dpll_t import DifferenceLogic, Solver
from .hades_c99 import HadesC99Solver, hades_c99_available
from .poseidon_v10 import RevisedSimplex
from .memoire_preuves import (
    MemoirePreuvesSouveraine,
    canonicaliser_cnf_int,
    verifier_temoin_cnf_int,
)
from .calcul_symbolique import (
    analyser_dimensionnel,
    calculer_exact,
    evaluer_arithmetique_ast,
    resoudre_sympy,
    verifier_logique_propositionnelle,
)


def create_sat_solver(theory=None, use_c99: bool = True):
    """Retourne le noyau CDCL C99 natif si disponible en SAT pur, sinon repli automatique Python pur."""
    if theory is None and use_c99 and hades_c99_available():
        return HadesC99Solver()
    return Solver(theory)


__all__ = [
    "Solver",
    "HadesC99Solver",
    "hades_c99_available",
    "create_sat_solver",
    "DifferenceLogic",
    "RevisedSimplex",
    "MemoirePreuvesSouveraine",
    "canonicaliser_cnf_int",
    "verifier_temoin_cnf_int",
    "calculer_exact",
    "evaluer_arithmetique_ast",
    "resoudre_sympy",
    "analyser_dimensionnel",
    "verifier_logique_propositionnelle",
]
