import Mathlib.Analysis.SpecialFunctions.Pow.Deriv
import Mathlib.Analysis.SpecificLimits.Basic
import Mathlib.Tactic

/-!
# EmergenceNodale — Modèle formel exploratoire (Atelier libre, déc. 2026)

Auteurs : Christian Duguay & Alix
Statut épistémique : **Squelette mathématique / modèle-jouet formel**, vérifié
par le noyau Lean 4 (`0 sorry`, `0 axiom`). Ce fichier prouve la cohérence
interne des équations combinées pendant la discussion — il ne constitue **pas**
une théorie physique prouvée de la gravité quantique ni du Big Bang.

Contenu (5 actes) :
1. Pré-vide `Ω₀` et création de paire symétrique `(E, Ē)` à charge conservée.
2. Asymétrie chirale (type Sakharov) et survie stricte après annihilation.
3. Émergence inévitable dans un espace probabiliste (Borel–Cantelli élémentaire).
4. Plaque de Chladni (Fokker–Planck multiplicatif) : flux nul exact, maximum
   strict sur les lignes nodales `|u|² = 0`, et symétries de modes carrés.
5. Plasticité des bords (`τ_B · ∂_t B = α·ρ − β·B`) et seuil de gel vitreux `Π_c`.
-/

namespace EmergenceNodale

/-! ## Acte I — Pré-vide et création de paire symétrique -/

/-- Paire duale `(E, Ē)` émergeant de l'état neutre préalable `Ω₀`. -/
structure Paire where
  E : ℝ
  E_bar : ℝ

/-- L'état préalable (pré-vide) : neutre, non polarisé. -/
def previde : Paire := ⟨0, 0⟩

/-- Invariant global porté par la paire. -/
def chargeNette (p : Paire) : ℝ := p.E + p.E_bar

/-- Création d'une paire symétrique depuis le pré-vide : l'invariant reste nul. -/
theorem creation_paire_conserve_charge (x : ℝ) :
    chargeNette ⟨x, -x⟩ = chargeNette previde := by
  simp [chargeNette, previde]

/-- Sans asymétrie (charge nette nulle), existence et reflet sont exactement opposés. -/
theorem recombinaison_si_symetrique (p : Paire) (h : chargeNette p = 0) :
    p.E = -p.E_bar := by
  unfold chargeNette at h
  linarith

/-! ## Acte II — Asymétrie chirale et survie après annihilation -/

/-- Une asymétrie stricte `η > 0` laisse un résidu net exactement égal à `η`. -/
theorem survie_par_asymetrie (p : Paire) (η : ℝ)
    (hη : 0 < η) (h : p.E = -p.E_bar + η) :
    chargeNette p = η ∧ 0 < chargeNette p := by
  unfold chargeNette
  constructor <;> linarith

/-- Annihilation par paires discrètes : `k + r` particules contre `k` antiparticules
    laissent exactement `r > 0` survivantes et `0` antiparticule. -/
theorem annihilation_paires_survivant (k r : ℕ) (hr : 0 < r) :
    (k + r) - min (k + r) k = r ∧ k - min (k + r) k = 0 ∧ 0 < (k + r) - min (k + r) k := by
  have hmin : min (k + r) k = k := min_eq_right (Nat.le_add_right k r)
  rw [hmin]
  omega

/-- Sortie d'équilibre : si le taux de séparation dépasse le taux de recombinaison,
    l'excès net croît strictement. -/
theorem separation_hors_equilibre (r_sep r_rec : ℝ) (h : r_rec < r_sep) :
    0 < r_sep - r_rec := sub_pos.mpr h

/-! ## Acte III — Émergence inévitable (Borel–Cantelli élémentaire) -/

/-- La probabilité `1 - (1 - p)^n` d'au moins une fissure croît avec `n`. -/
theorem proba_emergence_monotone (p : ℝ) (hp0 : 0 ≤ p) (hp1 : p ≤ 1) (n : ℕ) :
    1 - (1 - p) ^ n ≤ 1 - (1 - p) ^ (n + 1) := by
  have hq0 : 0 ≤ 1 - p := by linarith
  have hq1 : 1 - p ≤ 1 := by linarith
  have hpow : (1 - p) ^ (n + 1) ≤ (1 - p) ^ n := by
    rw [pow_succ]
    exact mul_le_of_le_one_right (pow_nonneg hq0 n) hq1
  linarith

/-- Pour toute probabilité élémentaire strictement positive `p ∈ (0, 1]`,
    la probabilité qu'une fissure survienne tend exactement vers `1`. -/
theorem proba_emergence_inevitable (p : ℝ) (hp0 : 0 < p) (hp1 : p ≤ 1) :
    Filter.Tendsto (fun n : ℕ => 1 - (1 - p) ^ n) Filter.atTop (nhds 1) := by
  have h0 : 0 ≤ 1 - p := by linarith
  have h1 : 1 - p < 1 := by linarith
  have hlim : Filter.Tendsto (fun n : ℕ => (1 - p) ^ n) Filter.atTop (nhds 0) :=
    tendsto_pow_atTop_nhds_zero_of_lt_one h0 h1
  simpa using (tendsto_const_nhds.sub hlim)

/-! ## Acte IV — Équilibre nodal de Chladni (Fokker–Planck multiplicatif) -/

/-- Densité d'équilibre `ρ_eq(w) = (1/Z) · (w + ε)^(-(1 + μ/D₀))` avec `w = |u|²`. -/
noncomputable def rhoEq (Z μ D0 ε w : ℝ) : ℝ :=
  (1 / Z) * (w + ε) ^ (-(1 + μ / D0))

/-- La densité d'équilibre est strictement positive partout. -/
theorem rhoEq_pos {Z μ D0 ε w : ℝ} (hZ : 0 < Z) (hε : 0 < ε) (hw : 0 ≤ w) :
    0 < rhoEq Z μ D0 ε w := by
  unfold rhoEq
  exact mul_pos (one_div_pos.mpr hZ) (Real.rpow_pos_of_pos (by linarith) _)

/-- Équation exacte de flux nul de Fokker–Planck multiplicatif :
    `(μ + D₀)·ρ(w) + D₀·(w + ε)·ρ'(w) = 0`. -/
theorem rhoEq_flux_nul {Z μ D0 ε w : ℝ}
    (hD : D0 ≠ 0) (hε : 0 < ε) (hw : 0 ≤ w) :
    ∃ d : ℝ,
      HasDerivAt (rhoEq Z μ D0 ε) d w ∧
      (μ + D0) * rhoEq Z μ D0 ε w + D0 * (w + ε) * d = 0 := by
  set r : ℝ := -(1 + μ / D0)
  have hpos : 0 < w + ε := by linarith
  have hne : w + ε ≠ 0 := ne_of_gt hpos
  have h_inner : HasDerivAt (fun x : ℝ => x + ε) 1 w := (hasDerivAt_id w).add_const ε
  have h_outer : HasDerivAt (fun y : ℝ => y ^ r) (r * (w + ε) ^ (r - 1)) (w + ε) :=
    Real.hasDerivAt_rpow_const (Or.inl hne)
  have h_pow : HasDerivAt (fun x : ℝ => (x + ε) ^ r) (r * (w + ε) ^ (r - 1) * 1) w := by
    have hc := HasDerivAt.comp w h_outer h_inner
    exact hc
  have h_rho : HasDerivAt (rhoEq Z μ D0 ε) ((1 / Z) * (r * (w + ε) ^ (r - 1) * 1)) w :=
    h_pow.const_mul (1 / Z)
  refine ⟨(1 / Z) * (r * (w + ε) ^ (r - 1) * 1), h_rho, ?_⟩
  have hsplit : (w + ε) ^ (r - 1) = (w + ε) ^ r / (w + ε) := by
    rw [Real.rpow_sub hpos, Real.rpow_one]
  unfold rhoEq
  change (μ + D0) * ((1 / Z) * (w + ε) ^ r) +
      D0 * (w + ε) * ((1 / Z) * (r * (w + ε) ^ (r - 1) * 1)) = 0
  rw [hsplit]
  have hDr : D0 * r = -(μ + D0) := by
    simp only [r]
    field_simp [hD]
    ring
  calc
    (μ + D0) * ((1 / Z) * (w + ε) ^ r) +
        D0 * (w + ε) * ((1 / Z) * (r * ((w + ε) ^ r / (w + ε)) * 1))
      = (1 / Z) * (w + ε) ^ r * (μ + D0 + D0 * r) := by
          field_simp [hne]
    _ = (1 / Z) * (w + ε) ^ r * (μ + D0 + -(μ + D0)) := by rw [hDr]
    _ = 0 := by ring

/-- Plus la vibration `w = |u|²` est faible, plus la densité d'équilibre est élevée
    (même sans force d'attraction, quand `μ = 0`). -/
theorem rhoEq_decroissante {Z μ D0 ε w1 w2 : ℝ}
    (hZ : 0 < Z) (hμ : 0 ≤ μ) (hD : 0 < D0) (hε : 0 < ε)
    (hw1 : 0 ≤ w1) (hlt : w1 < w2) :
    rhoEq Z μ D0 ε w2 < rhoEq Z μ D0 ε w1 := by
  unfold rhoEq
  have hpos1 : 0 < w1 + ε := by linarith
  have hlt' : w1 + ε < w2 + ε := by linarith
  have hexp : -(1 + μ / D0) < 0 := by
    have : 0 ≤ μ / D0 := div_nonneg hμ hD.le
    linarith
  exact mul_lt_mul_of_pos_left (Real.rpow_lt_rpow_of_neg hpos1 hlt' hexp) (one_div_pos.mpr hZ)

/-- Le maximum global de densité se trouve exactement sur la ligne nodale `w = 0`. -/
theorem rhoEq_max_sur_noeud {Z μ D0 ε w : ℝ}
    (hZ : 0 < Z) (hμ : 0 ≤ μ) (hD : 0 < D0) (hε : 0 < ε) (hw : 0 ≤ w) :
    rhoEq Z μ D0 ε w ≤ rhoEq Z μ D0 ε 0 := by
  rcases eq_or_lt_of_le hw with rfl | hpos
  · exact le_rfl
  · exact le_of_lt (rhoEq_decroissante hZ hμ hD hε le_rfl hpos)

/-- Mode propre d'une plaque carrée de Chladni. -/
noncomputable def modeCarre (n m s x y : ℝ) : ℝ :=
  Real.cos (n * Real.pi * x) * Real.cos (m * Real.pi * y) +
    s * Real.cos (m * Real.pi * x) * Real.cos (n * Real.pi * y)

/-- Pour tout couple `(n, m)`, le mode antisymétrique (`s = -1`) s'annule toujours
    sur toute la diagonale `x = y` (ligne nodale exacte). -/
theorem diagonale_nodale_antisymetrique (n m x : ℝ) :
    modeCarre n m (-1) x x = 0 := by
  unfold modeCarre
  ring

/-- Le mode symétrique (`s = 1`) est invariant par échange `x ↔ y`. -/
theorem symetrie_mode_carre (n m x y : ℝ) :
    modeCarre n m 1 x y = modeCarre n m 1 y x := by
  unfold modeCarre
  ring

/-! ## Acte V — Plasticité des bords (boucle fermée) et seuil de gel vitreux -/

/-- Point fixe unique de la dynamique des bords `τ_B · ∂_t B = α·ρ − β·B`. -/
theorem point_fixe_bord_unique (α β ρ B : ℝ) (hβ : β ≠ 0) :
    α * ρ - β * B = 0 ↔ B = (α / β) * ρ := by
  constructor
  · intro h
    have : β * B = α * ρ := by linarith
    field_simp [hβ]
    linarith
  · intro h
    rw [h]
    field_simp [hβ]
    ring

/-- Si la paroi est encore sous sa rigidité d'équilibre, elle se renforce (`∂_t B > 0`). -/
theorem renforcement_bord (α β ρ B : ℝ) (hβ : 0 < β) (h : B < (α / β) * ρ) :
    0 < α * ρ - β * B := by
  have hmul : β * B < β * ((α / β) * ρ) := mul_lt_mul_of_pos_left h hβ
  have hsimp : β * ((α / β) * ρ) = α * ρ := by field_simp [ne_of_gt hβ]
  linarith

/-- Condition de gel vitreux `Π = τ_ρ / τ_B ≥ Π_c` : le durcissement des bords est
    trop rapide par rapport au temps de migration `τ_ρ` des grains. -/
theorem seuil_gel_vitreux (τ_ρ τ_B Pi_c : ℝ) (hB : 0 < τ_B) :
    Pi_c ≤ τ_ρ / τ_B ↔ Pi_c * τ_B ≤ τ_ρ :=
  le_div_iff₀ hB

/-! ## Synthèse — Chaîne complète cohérente -/

/-- Théorème d'assemblage : pour des paramètres physiques admissibles, la paire
    symétrique conserve `0`, l'asymétrie `η > 0` laisse un résidu strict, la fissure
    tend vers `1`, et la densité nodale atteint son pic strict en `w = 0` avec un
    bord d'équilibre `B* = (α/β)·ρ(0) > 0`. -/
theorem synthese_emergence_nodale
    {x η p Z μ D0 ε α β : ℝ}
    (hη : 0 < η) (hp0 : 0 < p) (hp1 : p ≤ 1)
    (hZ : 0 < Z) (hμ : 0 ≤ μ) (hD : 0 < D0) (hε : 0 < ε)
    (hα : 0 < α) (hβ : 0 < β) :
    chargeNette ⟨x, -x⟩ = 0 ∧
    0 < chargeNette ⟨x + η, -x⟩ ∧
    Filter.Tendsto (fun n : ℕ => 1 - (1 - p) ^ n) Filter.atTop (nhds 1) ∧
    (∃ d : ℝ, HasDerivAt (rhoEq Z μ D0 ε) d 0 ∧
      (μ + D0) * rhoEq Z μ D0 ε 0 + D0 * (0 + ε) * d = 0) ∧
    (∀ w : ℝ, 0 < w → rhoEq Z μ D0 ε w < rhoEq Z μ D0 ε 0) ∧
    0 < (α / β) * rhoEq Z μ D0 ε 0 := by
  refine ⟨?_, ?_, ?_, ?_, ?_, ?_⟩
  · simp [chargeNette]
  · exact (survie_par_asymetrie ⟨x + η, -x⟩ η hη (by ring)).2
  · exact proba_emergence_inevitable p hp0 hp1
  · exact rhoEq_flux_nul (ne_of_gt hD) hε le_rfl
  · intro w hw
    exact rhoEq_decroissante hZ hμ hD hε le_rfl hw
  · exact mul_pos (div_pos hα hβ) (rhoEq_pos hZ hε le_rfl)

end EmergenceNodale

#print axioms EmergenceNodale.synthese_emergence_nodale
