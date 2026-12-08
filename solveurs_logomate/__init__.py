"""Solveurs formels souverains d'Alix Logomate V16.0 (0 LLM, 0 GPU, 0 token, 100 % CPU)."""
from .hades_dpll_t import DifferenceLogic, Solver
from .poseidon_v10 import RevisedSimplex
from .calcul_symbolique import (
    analyser_dimensionnel,
    calculer_exact,
    evaluer_arithmetique_ast,
    resoudre_sympy,
    verifier_logique_propositionnelle,
)

__all__ = [
    "Solver",
    "DifferenceLogic",
    "RevisedSimplex",
    "calculer_exact",
    "evaluer_arithmetique_ast",
    "resoudre_sympy",
    "analyser_dimensionnel",
    "verifier_logique_propositionnelle",
]
