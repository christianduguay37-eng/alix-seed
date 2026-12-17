import Mathlib.Analysis.SpecialFunctions.Pow.Deriv
import Mathlib.Analysis.SpecialFunctions.Integrals.Basic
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
3. Émergence inévitable dans un espace probabiliste (limite géométrique i.i.d.).
4. Plaque de Chladni (Fokker–Planck multiplicatif) : flux nul exact, maximum
   strict sur les lignes nodales `|u|² = 0`, symétries de modes carrés, et
   normalisation nodale `Z_nodal(ε)` (positivité, masse `1`, seuil `a = 1/2`).
5. Plasticité des bords (`τ_B · ∂_t B = α·ρ − β·B`), seuil de gel vitreux `Π_c`,
   et fermeture auto-cohérente 1D Helmholtz–Robin (`B ↔ k`) avec normalisation
   exacte `ZMode(k)` du mode `u(x) = cos(k·x)`.
6. Résultats négatifs : impossibilité de la « spirale naïve » continue.
7. Amplification chirale hors équilibre (modèle de Frank, 1953) : équation
   exacte de `ee' = ½ k₂ (L + D)·ee·(1 - ee²)`, stationnarité racémique et
   sans annihilation (`k₂ = 0`), amplification stricte dès `L ≠ D`.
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
    dès que `a = 1 + μ/D₀ > 0`, i.e. `-D₀ < μ` (en particulier quand `μ = 0`). -/
theorem rhoEq_decroissante {Z μ D0 ε w1 w2 : ℝ}
    (hZ : 0 < Z) (hμ : -D0 < μ) (hD : 0 < D0) (hε : 0 < ε)
    (hw1 : 0 ≤ w1) (hlt : w1 < w2) :
    rhoEq Z μ D0 ε w2 < rhoEq Z μ D0 ε w1 := by
  unfold rhoEq
  have hpos1 : 0 < w1 + ε := by linarith
  have hlt' : w1 + ε < w2 + ε := by linarith
  have hexp : -(1 + μ / D0) < 0 := by
    have : -1 < μ / D0 := by
      rw [lt_div_iff₀ hD]
      linarith
    linarith
  exact mul_lt_mul_of_pos_left (Real.rpow_lt_rpow_of_neg hpos1 hlt' hexp) (one_div_pos.mpr hZ)

/-- Le maximum global de densité se trouve exactement sur la ligne nodale `w = 0`
    dès que `-D₀ < μ` (`a = 1 + μ/D₀ > 0`). -/
theorem rhoEq_max_sur_noeud {Z μ D0 ε w : ℝ}
    (hZ : 0 < Z) (hμ : -D0 < μ) (hD : 0 < D0) (hε : 0 < ε) (hw : 0 ≤ w) :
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

/-! ## Acte IV bis — Normalisation nodale (profil transversal `w = s²`) -/

section NormalisationNodale

open MeasureTheory Filter
open scoped Topology

/-- Constante de normalisation nodale sur un profil transversal `[-L, L]`
    où `w(s) = s²` (mode réel près d'une ligne nodale simple). -/
noncomputable def ZNodal (L a ε : ℝ) : ℝ :=
  ∫ s in (-L)..L, (s ^ 2 + ε) ^ (-a)

private lemma abs_rpow_mul_two (s r : ℝ) : |s| ^ (2 * r) = (s ^ 2) ^ r := by
  rw [Real.rpow_mul (abs_nonneg s), Real.rpow_two, sq_abs]

private lemma continuous_nodal_integrand (a : ℝ) {ε : ℝ} (hε : 0 < ε) :
    Continuous (fun s : ℝ => (s ^ 2 + ε) ^ (-a)) :=
  Continuous.rpow_const (by fun_prop) (fun _ => Or.inl (by positivity))

/-- `ZNodal L a ε` est strictement positif pour tout `L > 0`, `ε > 0` et tout `a ∈ ℝ`
    (ferme le paramètre libre `Z > 0`). -/
theorem ZNodal_pos {L a ε : ℝ} (hL : 0 < L) (hε : 0 < ε) :
    0 < ZNodal L a ε := by
  unfold ZNodal
  refine intervalIntegral.integral_pos (by linarith)
    (continuous_nodal_integrand a hε).continuousOn
    (fun _ _ => le_of_lt (Real.rpow_pos_of_pos (by positivity) _))
    ⟨0, ⟨by linarith, by linarith⟩, Real.rpow_pos_of_pos (by positivity) _⟩

/-- À `ε > 0` fixé, la densité `ρ_eq(s²)` normalisée par `ZNodal` a une masse totale
    exactement égale à `1` sur `[-L, L]`, pour tout `μ ∈ ℝ`. -/
theorem rhoEq_normalized {L μ D0 ε : ℝ} (hL : 0 < L) (hε : 0 < ε) :
    ∫ s in (-L)..L, rhoEq (ZNodal L (1 + μ / D0) ε) μ D0 ε (s ^ 2) = 1 := by
  unfold rhoEq
  rw [intervalIntegral.integral_const_mul]
  exact one_div_mul_cancel (ne_of_gt (ZNodal_pos hL hε))

private lemma ZNodal_bound_unified {L a ε s : ℝ}
    (hε0 : 0 < ε) (hε1 : ε ≤ 1) (hs : s ∈ Set.Icc (-L) L) (hs0 : s ≠ 0) :
    ‖(s ^ 2 + ε) ^ (-a)‖ ≤ |s| ^ (-2 * a) + (L ^ 2 + 1) ^ (-a) := by
  rw [Real.norm_eq_abs, abs_of_pos (Real.rpow_pos_of_pos (by positivity) _)]
  by_cases ha : 0 ≤ a
  · have h1 : (s ^ 2 + ε) ^ (-a) ≤ |s| ^ (-2 * a) := by
      have heq : |s| ^ (-2 * a) = (s ^ 2) ^ (-a) := by
        rw [show -2 * a = 2 * (-a) by ring, abs_rpow_mul_two]
      rw [heq, Real.rpow_neg (by positivity), Real.rpow_neg (by positivity)]
      exact inv_anti₀ (Real.rpow_pos_of_pos (by positivity) _)
        (Real.rpow_le_rpow (by positivity) (by linarith) ha)
    linarith [Real.rpow_nonneg (show 0 ≤ L ^ 2 + 1 by positivity) (-a)]
  · have hb : 0 ≤ -a := by linarith
    have hsq : s ^ 2 ≤ L ^ 2 := by nlinarith [hs.1, hs.2]
    have h1 : (s ^ 2 + ε) ^ (-a) ≤ (L ^ 2 + 1) ^ (-a) :=
      Real.rpow_le_rpow (by positivity) (by linarith) hb
    linarith [Real.rpow_nonneg (abs_nonneg s) (-2 * a)]

private lemma intervalIntegrable_abs_rpow {L r : ℝ} (hL : 0 < L) (hr : -1 < r) :
    IntervalIntegrable (fun s : ℝ => |s| ^ r) volume (-L) L := by
  have hpos : IntervalIntegrable (fun s : ℝ => s ^ r) volume 0 L :=
    intervalIntegral.intervalIntegrable_rpow' hr
  have hright : IntervalIntegrable (fun s : ℝ => |s| ^ r) volume 0 L :=
    hpos.congr (fun s hs => by
      rw [Set.uIoc_of_le hL.le] at hs
      rw [abs_of_pos hs.1])
  have hleft : IntervalIntegrable (fun s : ℝ => |s| ^ r) volume (-L) 0 := by
    have hneg := (IntervalIntegrable.iff_comp_neg (f := fun s : ℝ => |s| ^ r)).mp hright
    simpa [abs_neg, neg_zero] using IntervalIntegrable.symm hneg
  exact IntervalIntegrable.trans hleft hright

private lemma integral_abs_rpow {L r : ℝ} (hL : 0 < L) (hr : -1 < r) :
    ∫ s in (-L)..L, |s| ^ r = 2 * L ^ (r + 1) / (r + 1) := by
  have hpos : IntervalIntegrable (fun s : ℝ => s ^ r) volume 0 L :=
    intervalIntegral.intervalIntegrable_rpow' hr
  have hright_int : IntervalIntegrable (fun s : ℝ => |s| ^ r) volume 0 L :=
    hpos.congr (fun s hs => by
      rw [Set.uIoc_of_le hL.le] at hs
      rw [abs_of_pos hs.1])
  have hleft_int : IntervalIntegrable (fun s : ℝ => |s| ^ r) volume (-L) 0 := by
    have hneg := (IntervalIntegrable.iff_comp_neg (f := fun s : ℝ => |s| ^ r)).mp hright_int
    simpa [abs_neg, neg_zero] using IntervalIntegrable.symm hneg
  rw [← intervalIntegral.integral_add_adjacent_intervals hleft_int hright_int]
  have hleft_eq : ∫ s in (-L)..0, |s| ^ r = ∫ s in (0 : ℝ)..L, |s| ^ r := by
    have hc := intervalIntegral.integral_comp_neg (f := fun s : ℝ => |s| ^ r) (a := (0 : ℝ)) (b := L)
    simpa [abs_neg, neg_zero] using hc.symm
  have hright_eq : ∫ s in (0 : ℝ)..L, |s| ^ r = ∫ s in (0 : ℝ)..L, s ^ r :=
    intervalIntegral.integral_congr (fun s hs => by
      rw [Set.uIcc_of_le hL.le] at hs
      rw [abs_of_nonneg hs.1])
  rw [hleft_eq, hright_eq, integral_rpow (Or.inl hr), Real.zero_rpow (by linarith)]
  ring

/-- Cas `a < 1/2` (en Itô : `μ < -D₀/2`) : `ZNodal` converge vers une constante finie
    `2·L^(1 - 2a) / (1 - 2a)` quand `ε → 0⁺`. -/
theorem ZNodal_converge {L a : ℝ} (hL : 0 < L) (ha : a < 1 / 2) :
    Tendsto (ZNodal L a) (𝓝[>] 0) (𝓝 (2 * L ^ (1 - 2 * a) / (1 - 2 * a))) := by
  have hr : -1 < -2 * a := by linarith
  have hleL : -L ≤ L := by linarith
  let μL : Measure ℝ := volume.restrict (Set.Ioc (-L) L)
  have hbound_int : Integrable (fun s : ℝ => |s| ^ (-2 * a) + (L ^ 2 + 1) ^ (-a)) μL := by
    refine Integrable.add ?_ (continuousOn_const.integrableOn_Icc.mono_set Set.Ioc_subset_Icc_self)
    exact (intervalIntegrable_iff_integrableOn_Ioc_of_le hleL).mp
      (intervalIntegrable_abs_rpow hL hr)
  have hmeas : ∀ᶠ ε : ℝ in 𝓝[>] 0,
      AEStronglyMeasurable (fun s : ℝ => (s ^ 2 + ε) ^ (-a)) μL := by
    filter_upwards [self_mem_nhdsWithin] with ε (hε : 0 < ε)
    exact (continuous_nodal_integrand a hε).aestronglyMeasurable
  have hae0 : ∀ᵐ s : ℝ ∂volume, s ≠ 0 := by
    simp [ae_iff]
  have hdom : ∀ᶠ ε : ℝ in 𝓝[>] 0, ∀ᵐ s ∂μL,
      ‖(s ^ 2 + ε) ^ (-a)‖ ≤ |s| ^ (-2 * a) + (L ^ 2 + 1) ^ (-a) := by
    filter_upwards [Ioc_mem_nhdsGT (show (0 : ℝ) < 1 by norm_num)] with ε hε
    filter_upwards [ae_restrict_mem measurableSet_Ioc, ae_restrict_of_ae hae0] with s hs hs0
    exact ZNodal_bound_unified hε.1 hε.2 ⟨hs.1.le, hs.2⟩ hs0
  have hconv : ∀ᵐ s ∂μL,
      Tendsto (fun ε : ℝ => (s ^ 2 + ε) ^ (-a)) (𝓝[>] 0) (𝓝 (|s| ^ (-2 * a))) := by
    filter_upwards [ae_restrict_of_ae hae0] with s hs0
    have hcont : ContinuousAt (fun x : ℝ => x ^ (-a)) (s ^ 2) :=
      Real.continuousAt_rpow_const (s ^ 2) (-a) (Or.inl (by positivity))
    have ht : Tendsto (fun ε : ℝ => s ^ 2 + ε) (𝓝[>] 0) (𝓝 (s ^ 2)) := by
      have ht0 : Tendsto (fun ε : ℝ => s ^ 2 + ε) (𝓝[>] (0 : ℝ)) (𝓝 (s ^ 2 + 0)) :=
        tendsto_const_nhds.add (tendsto_id.mono_left nhdsWithin_le_nhds)
      simpa using ht0
    have hlim := hcont.tendsto.comp ht
    have heq : (s ^ 2) ^ (-a) = |s| ^ (-2 * a) := by
      rw [show -2 * a = 2 * (-a) by ring, abs_rpow_mul_two]
    rwa [heq] at hlim
  have hdct := tendsto_integral_filter_of_dominated_convergence
    (fun s : ℝ => |s| ^ (-2 * a) + (L ^ 2 + 1) ^ (-a)) hmeas hdom hbound_int hconv
  have hint : ∫ s, |s| ^ (-2 * a) ∂μL = 2 * L ^ (1 - 2 * a) / (1 - 2 * a) := by
    change ∫ s in Set.Ioc (-L) L, |s| ^ (-2 * a) = _
    rw [← intervalIntegral.integral_of_le hleL, integral_abs_rpow hL hr,
      show -2 * a + 1 = 1 - 2 * a by ring]
  have hfun : (fun ε : ℝ => ∫ s, (s ^ 2 + ε) ^ (-a) ∂μL) = ZNodal L a := by
    ext ε
    unfold ZNodal
    exact (intervalIntegral.integral_of_le hleL).symm
  rwa [hfun, hint] at hdct

/-- Cas `a = 1/2` (seuil critique, en Itô : `μ = -D₀/2`) : `ZNodal` diverge au moins
    logarithmiquement comme `log(1 + L / √ε) → +∞` quand `ε → 0⁺`. -/
theorem ZNodal_diverge_log {L : ℝ} (hL : 0 < L) :
    Tendsto (ZNodal L (1 / 2)) (𝓝[>] 0) atTop := by
  have hlow : ∀ᶠ ε : ℝ in 𝓝[>] 0, Real.log (1 + L / Real.sqrt ε) ≤ ZNodal L (1 / 2) ε := by
    filter_upwards [self_mem_nhdsWithin] with ε (hε : 0 < ε)
    have hsqε : 0 < Real.sqrt ε := Real.sqrt_pos.mpr hε
    have hf := continuous_nodal_integrand (1 / 2) hε
    have hsplit : ZNodal L (1 / 2) ε =
        (∫ s in (-L)..0, (s ^ 2 + ε) ^ (-(1 / 2 : ℝ))) +
        (∫ s in (0 : ℝ)..L, (s ^ 2 + ε) ^ (-(1 / 2 : ℝ))) := by
      unfold ZNodal
      exact (intervalIntegral.integral_add_adjacent_intervals
        (hf.intervalIntegrable _ _) (hf.intervalIntegrable _ _)).symm
    have hleft_nn : 0 ≤ ∫ s in (-L)..0, (s ^ 2 + ε) ^ (-(1 / 2 : ℝ)) :=
      intervalIntegral.integral_nonneg (by linarith)
        (fun _ _ => le_of_lt (Real.rpow_pos_of_pos (by positivity) _))
    have hderiv : ∀ s ∈ Set.uIcc (0 : ℝ) L,
        HasDerivAt (fun x : ℝ => Real.log (x + Real.sqrt ε)) ((s + Real.sqrt ε)⁻¹) s := by
      intro s hs
      rw [Set.uIcc_of_le hL.le] at hs
      have hpos : s + Real.sqrt ε ≠ 0 := ne_of_gt (by linarith [hs.1])
      simpa using ((hasDerivAt_id s).add_const (Real.sqrt ε)).log hpos
    have hcont_g : ContinuousOn (fun s : ℝ => s + Real.sqrt ε) (Set.uIcc 0 L) :=
      continuousOn_id.add continuousOn_const
    have hg_int : IntervalIntegrable (fun s : ℝ => (s + Real.sqrt ε)⁻¹) volume 0 L :=
      (hcont_g.inv₀ (fun s hs => by
        rw [Set.uIcc_of_le hL.le] at hs
        exact ne_of_gt (by linarith [hs.1]))).intervalIntegrable
    have hlog_eq : ∫ s in (0 : ℝ)..L, (s + Real.sqrt ε)⁻¹ = Real.log (1 + L / Real.sqrt ε) := by
      rw [intervalIntegral.integral_eq_sub_of_hasDerivAt hderiv hg_int, zero_add,
        ← Real.log_div (by linarith) (ne_of_gt hsqε)]
      congr 1
      field_simp [ne_of_gt hsqε]
      ring
    have hmono : ∫ s in (0 : ℝ)..L, (s + Real.sqrt ε)⁻¹ ≤
        ∫ s in (0 : ℝ)..L, (s ^ 2 + ε) ^ (-(1 / 2 : ℝ)) := by
      refine intervalIntegral.integral_mono_on hL.le hg_int (hf.intervalIntegrable _ _) ?_
      intro s hs
      rw [Real.rpow_neg (by positivity)]
      refine inv_anti₀ (Real.rpow_pos_of_pos (by positivity) _) ?_
      rw [← Real.sqrt_eq_rpow]
      have hle : s ^ 2 + ε ≤ (s + Real.sqrt ε) ^ 2 := by
        nlinarith [Real.sq_sqrt hε.le, hs.1]
      exact (Real.sqrt_le_sqrt hle).trans_eq (Real.sqrt_sq (by linarith [hs.1]))
    linarith
  have hsqrt : Tendsto Real.sqrt (𝓝[>] 0) (𝓝[>] 0) := by
    refine tendsto_nhdsWithin_of_tendsto_nhds_of_eventually_within _ ?_ ?_
    · simpa using (Real.continuous_sqrt.tendsto 0).mono_left nhdsWithin_le_nhds
    · filter_upwards [self_mem_nhdsWithin] with ε (hε : 0 < ε)
      exact Real.sqrt_pos.mpr hε
  have hdiv : Tendsto (fun ε : ℝ => 1 + L / Real.sqrt ε) (𝓝[>] 0) atTop := by
    have hinv : Tendsto (fun ε : ℝ => L * (Real.sqrt ε)⁻¹) (𝓝[>] 0) atTop :=
      Tendsto.const_mul_atTop hL (tendsto_inv_nhdsGT_zero.comp hsqrt)
    simpa [div_eq_mul_inv] using (tendsto_const_nhds (x := (1 : ℝ))).add_atTop hinv
  exact tendsto_atTop_mono' _ hlow (Real.tendsto_log_atTop.comp hdiv)

/-- Cas `a > 1/2` (en Itô : `μ > -D₀/2`, incluant tout `μ ≥ 0`) : `ZNodal` diverge en loi
    de puissance au moins comme `2^(1 - a)·ε^(1/2 - a) → +∞` quand `ε → 0⁺`. -/
theorem ZNodal_diverge_pow {L a : ℝ} (hL : 0 < L) (ha : 1 / 2 < a) :
    Tendsto (ZNodal L a) (𝓝[>] 0) atTop := by
  have ha0 : 0 ≤ a := by linarith
  have hlow : ∀ᶠ ε : ℝ in 𝓝[>] 0,
      2 ^ (1 - a) * ε ^ (1 / 2 - a) ≤ ZNodal L a ε := by
    filter_upwards [Ioc_mem_nhdsGT (show (0 : ℝ) < L ^ 2 by positivity)] with ε hε
    have hε0 : 0 < ε := hε.1
    have hsq_le : Real.sqrt ε ≤ L := Real.sqrt_le_iff.mpr ⟨hL.le, hε.2⟩
    have hsq_nn : 0 ≤ Real.sqrt ε := Real.sqrt_nonneg ε
    have hf := continuous_nodal_integrand a hε0
    have hs1 : ZNodal L a ε =
        (∫ s in (-L)..(-Real.sqrt ε), (s ^ 2 + ε) ^ (-a)) +
        (∫ s in (-Real.sqrt ε)..L, (s ^ 2 + ε) ^ (-a)) := by
      unfold ZNodal
      exact (intervalIntegral.integral_add_adjacent_intervals
        (hf.intervalIntegrable _ _) (hf.intervalIntegrable _ _)).symm
    have hs2 : ∫ s in (-Real.sqrt ε)..L, (s ^ 2 + ε) ^ (-a) =
        (∫ s in (-Real.sqrt ε)..(Real.sqrt ε), (s ^ 2 + ε) ^ (-a)) +
        (∫ s in (Real.sqrt ε)..L, (s ^ 2 + ε) ^ (-a)) :=
      (intervalIntegral.integral_add_adjacent_intervals
        (hf.intervalIntegrable _ _) (hf.intervalIntegrable _ _)).symm
    have ht1 : 0 ≤ ∫ s in (-L)..(-Real.sqrt ε), (s ^ 2 + ε) ^ (-a) :=
      intervalIntegral.integral_nonneg (by linarith)
        (fun _ _ => le_of_lt (Real.rpow_pos_of_pos (by positivity) _))
    have ht2 : 0 ≤ ∫ s in (Real.sqrt ε)..L, (s ^ 2 + ε) ^ (-a) :=
      intervalIntegral.integral_nonneg hsq_le
        (fun _ _ => le_of_lt (Real.rpow_pos_of_pos (by positivity) _))
    have hmid : ∫ s in (-Real.sqrt ε)..(Real.sqrt ε), (2 * ε) ^ (-a) ≤
        ∫ s in (-Real.sqrt ε)..(Real.sqrt ε), (s ^ 2 + ε) ^ (-a) := by
      refine intervalIntegral.integral_mono_on (by linarith)
        intervalIntegrable_const (hf.intervalIntegrable _ _) ?_
      intro s hs
      have hle : s ^ 2 + ε ≤ 2 * ε := by
        nlinarith [Real.sq_sqrt hε0.le, hs.1, hs.2]
      rw [Real.rpow_neg (by positivity), Real.rpow_neg (by positivity)]
      exact inv_anti₀ (Real.rpow_pos_of_pos (by positivity) _)
        (Real.rpow_le_rpow (by positivity) hle ha0)
    have hval : ∫ s in (-Real.sqrt ε)..(Real.sqrt ε), (2 * ε) ^ (-a) =
        2 ^ (1 - a) * ε ^ (1 / 2 - a) := by
      rw [intervalIntegral.integral_const, smul_eq_mul,
        show Real.sqrt ε - -Real.sqrt ε = 2 * Real.sqrt ε by ring,
        Real.sqrt_eq_rpow, Real.mul_rpow (by norm_num) hε0.le,
        Real.rpow_sub (by norm_num : (0 : ℝ) < 2), Real.rpow_one,
        Real.rpow_sub hε0, Real.rpow_neg (by norm_num : (0 : ℝ) ≤ 2),
        Real.rpow_neg hε0.le]
      ring
    linarith
  have hpow0 : Tendsto (fun ε : ℝ => ε ^ (a - 1 / 2)) (𝓝[>] 0) (𝓝[>] 0) := by
    refine tendsto_nhdsWithin_of_tendsto_nhds_of_eventually_within _ ?_ ?_
    · have hc := (Real.continuousAt_rpow_const (0 : ℝ) (a - 1 / 2) (Or.inr (by linarith))).tendsto
      rw [Real.zero_rpow (by linarith)] at hc
      exact hc.mono_left nhdsWithin_le_nhds
    · filter_upwards [self_mem_nhdsWithin] with ε (hε : 0 < ε)
      exact Real.rpow_pos_of_pos hε _
  have hinv : Tendsto (fun ε : ℝ => ε ^ (1 / 2 - a)) (𝓝[>] 0) atTop := by
    have h := tendsto_inv_nhdsGT_zero.comp hpow0
    refine tendsto_atTop_mono' _ ?_ h
    filter_upwards [self_mem_nhdsWithin] with ε (hε : 0 < ε)
    simp only [Function.comp_apply, show (1 / 2 : ℝ) - a = -(a - 1 / 2) by ring,
      Real.rpow_neg hε.le, le_rfl]
  have hmul : Tendsto (fun ε : ℝ => 2 ^ (1 - a) * ε ^ (1 / 2 - a)) (𝓝[>] 0) atTop :=
    Tendsto.const_mul_atTop (Real.rpow_pos_of_pos (by norm_num) _) hinv
  exact tendsto_atTop_mono' _ hlow hmul

/-- Théorème d'assemblage du seuil nodal `a = 1/2` : positivité et normalisation
    à `ε > 0` fixé, convergence finie pour `a < 1/2`, divergence log en `a = 1/2`,
    et divergence en loi de puissance pour `a > 1/2`. -/
theorem ZNodal_seuil {L μ D0 ε : ℝ} (hL : 0 < L) (hε : 0 < ε) :
    (∀ a : ℝ, 0 < ZNodal L a ε) ∧
    (∫ s in (-L)..L, rhoEq (ZNodal L (1 + μ / D0) ε) μ D0 ε (s ^ 2) = 1) ∧
    (∀ a : ℝ, a < 1 / 2 →
      Tendsto (ZNodal L a) (𝓝[>] 0) (𝓝 (2 * L ^ (1 - 2 * a) / (1 - 2 * a)))) ∧
    Tendsto (ZNodal L (1 / 2)) (𝓝[>] 0) atTop ∧
    (∀ a : ℝ, 1 / 2 < a → Tendsto (ZNodal L a) (𝓝[>] 0) atTop) :=
  ⟨fun _ => ZNodal_pos hL hε, rhoEq_normalized hL hε,
    fun _ ha => ZNodal_converge hL ha, ZNodal_diverge_log hL,
    fun _ ha => ZNodal_diverge_pow hL ha⟩

end NormalisationNodale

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

/-! ## Acte V bis — Fermeture 1D de la boucle `B ↔` bords (Helmholtz–Robin) -/

section FermetureRobin1D

open MeasureTheory Filter
open scoped Topology

/-- Normalisation exacte de `(cos²(k·x) + ε)^(-a)` sur le domaine `[-L, L]`
    pour le mode propre 1D `u(x) = cos(k·x)`. -/
noncomputable def ZMode (L a ε k : ℝ) : ℝ :=
  ∫ x in (-L)..L, (Real.cos (k * x) ^ 2 + ε) ^ (-a)

private lemma continuous_mode_integrand (a ε k : ℝ) (hε : 0 < ε) :
    Continuous (fun x : ℝ => (Real.cos (k * x) ^ 2 + ε) ^ (-a)) :=
  Continuous.rpow_const (by fun_prop) (fun _ => Or.inl (by positivity))

/-- `ZMode L a ε k` est strictement positif pour tout `L > 0`, `ε > 0`, `a, k ∈ ℝ`. -/
theorem ZMode_pos {L a ε : ℝ} (hL : 0 < L) (hε : 0 < ε) (k : ℝ) :
    0 < ZMode L a ε k := by
  unfold ZMode
  refine intervalIntegral.integral_pos (by linarith)
    (continuous_mode_integrand a ε k hε).continuousOn
    (fun _ _ => le_of_lt (Real.rpow_pos_of_pos (by positivity) _))
    ⟨0, ⟨by linarith, by linarith⟩, Real.rpow_pos_of_pos (by positivity) _⟩

/-- La densité `ρ_eq(cos²(k·x))` normalisée par `ZMode` a une masse totale `1` sur `[-L, L]`. -/
theorem rhoEq_mode_normalized {L μ D0 ε : ℝ} (hL : 0 < L) (hε : 0 < ε) (k : ℝ) :
    ∫ x in (-L)..L, rhoEq (ZMode L (1 + μ / D0) ε k) μ D0 ε (Real.cos (k * x) ^ 2) = 1 := by
  unfold rhoEq
  rw [intervalIntegral.integral_const_mul]
  exact one_div_mul_cancel (ne_of_gt (ZMode_pos hL hε k))

private lemma continuous_ZMode {L a ε : ℝ} (hL : 0 < L) (hε : 0 < ε) :
    Continuous (ZMode L a ε) := by
  rw [continuous_iff_continuousAt]
  intro k₀
  have hleL : -L ≤ L := by linarith
  let μL : Measure ℝ := volume.restrict (Set.Ioc (-L) L)
  let M : ℝ := max (ε ^ (-a)) ((1 + ε) ^ (-a))
  have hmeas : ∀ᶠ k : ℝ in 𝓝 k₀,
      AEStronglyMeasurable (fun x : ℝ => (Real.cos (k * x) ^ 2 + ε) ^ (-a)) μL :=
    Eventually.of_forall (fun k => (continuous_mode_integrand a ε k hε).aestronglyMeasurable)
  have hdom : ∀ᶠ k : ℝ in 𝓝 k₀, ∀ᵐ x ∂μL,
      ‖(Real.cos (k * x) ^ 2 + ε) ^ (-a)‖ ≤ M := by
    refine Eventually.of_forall (fun k => Eventually.of_forall (fun x => ?_))
    rw [Real.norm_eq_abs, abs_of_pos (Real.rpow_pos_of_pos (by positivity) _)]
    have hsq_le : Real.cos (k * x) ^ 2 ≤ 1 := Real.cos_sq_le_one (k * x)
    by_cases ha : 0 ≤ a
    · refine le_trans ?_ (le_max_left _ _)
      rw [Real.rpow_neg (by positivity), Real.rpow_neg hε.le]
      exact inv_anti₀ (Real.rpow_pos_of_pos hε _)
        (Real.rpow_le_rpow hε.le (by nlinarith [sq_nonneg (Real.cos (k * x))]) ha)
    · refine le_trans ?_ (le_max_right _ _)
      exact Real.rpow_le_rpow (by positivity) (by linarith) (by linarith)
  have hbound_int : Integrable (fun _ : ℝ => M) μL :=
    continuousOn_const.integrableOn_Icc.mono_set Set.Ioc_subset_Icc_self
  have hconv : ∀ᵐ x ∂μL,
      Tendsto (fun k : ℝ => (Real.cos (k * x) ^ 2 + ε) ^ (-a))
        (𝓝 k₀) (𝓝 ((Real.cos (k₀ * x) ^ 2 + ε) ^ (-a))) := by
    refine Eventually.of_forall (fun x => ?_)
    have hc : Continuous (fun k : ℝ => (Real.cos (k * x) ^ 2 + ε) ^ (-a)) :=
      Continuous.rpow_const (by fun_prop) (fun _ => Or.inl (by positivity))
    exact hc.continuousAt
  have hdct := tendsto_integral_filter_of_dominated_convergence
    (fun _ : ℝ => M) hmeas hdom hbound_int hconv
  have hfun : (fun k : ℝ => ∫ x, (Real.cos (k * x) ^ 2 + ε) ^ (-a) ∂μL) = ZMode L a ε := by
    ext k
    unfold ZMode
    exact (intervalIntegral.integral_of_le hleL).symm
  have hval : ∫ x, (Real.cos (k₀ * x) ^ 2 + ε) ^ (-a) ∂μL = ZMode L a ε k₀ := by
    unfold ZMode
    exact (intervalIntegral.integral_of_le hleL).symm
  change Tendsto (ZMode L a ε) (𝓝 k₀) (𝓝 (ZMode L a ε k₀))
  rwa [hfun, hval] at hdct

/-- Fermeture auto-cohérente 1D de la boucle `B ↔` conditions aux bords :
    pour tous `L, α, β, ε > 0` et tous `μ, D₀ ∈ ℝ`, il existe un couple `(k, B)`
    avec `0 < k < π/(2L)` et `B > 0` tel que `u(x) = cos(k·x)` vérifie simultanément :
    1. Helmholtz 1D (`u'' = -k²·u`),
    2. les conditions de Robin symétriques aux bords `±L` (`u'(L) + B·u(L) = 0`,
       `-u'(-L) + B·u(-L) = 0`, i.e. `B = k·tan(k·L)`),
    3. la loi de plasticité `B = (α/β)·ρ_eq(u(L)²)` avec normalisation exacte `ZMode(k)`,
    4. `∫_{-L}^L ρ_eq(u(x)²) dx = 1`. -/
theorem fermeture_robin_1d {L α β μ D0 ε : ℝ}
    (hL : 0 < L) (hα : 0 < α) (hβ : 0 < β) (hε : 0 < ε) :
    ∃ (k B : ℝ), 0 < k ∧ k < Real.pi / (2 * L) ∧ 0 < B ∧
      B = k * Real.tan (k * L) ∧
      B = (α / β) * rhoEq (ZMode L (1 + μ / D0) ε k) μ D0 ε (Real.cos (k * L) ^ 2) ∧
      (∀ x : ℝ, HasDerivAt (fun t => Real.cos (k * t)) (-k * Real.sin (k * x)) x ∧
                HasDerivAt (fun t => -k * Real.sin (k * t)) (-(k ^ 2) * Real.cos (k * x)) x) ∧
      (-k * Real.sin (k * L) + B * Real.cos (k * L) = 0) ∧
      (-(-k * Real.sin (k * (-L))) + B * Real.cos (k * (-L)) = 0) ∧
      (∫ x in (-L)..L, rhoEq (ZMode L (1 + μ / D0) ε k) μ D0 ε (Real.cos (k * x) ^ 2) = 1) := by
  set a : ℝ := 1 + μ / D0
  let Bfn : ℝ → ℝ := fun k => (α / β) * rhoEq (ZMode L a ε k) μ D0 ε (Real.cos (k * L) ^ 2)
  let G : ℝ → ℝ := fun k => Bfn k * Real.cos (k * L) - k * Real.sin (k * L)
  have hBfn_cont : Continuous Bfn := by
    have h1 : Continuous (fun k : ℝ => (1 : ℝ) / ZMode L a ε k) :=
      continuous_const.div (continuous_ZMode hL hε) (fun k => ne_of_gt (ZMode_pos hL hε k))
    have h2 : Continuous (fun k : ℝ => (Real.cos (k * L) ^ 2 + ε) ^ (-a)) :=
      Continuous.rpow_const (by fun_prop) (fun _ => Or.inl (by positivity))
    exact continuous_const.mul (h1.mul h2)
  have hG_cont : Continuous G :=
    (hBfn_cont.mul (by fun_prop)).sub (by fun_prop)
  have hG0 : 0 < G 0 := by
    have hB0 : 0 < Bfn 0 :=
      mul_pos (div_pos hα hβ) (rhoEq_pos (ZMode_pos hL hε 0) hε (sq_nonneg _))
    simp only [G, zero_mul, Real.cos_zero, mul_one, Real.sin_zero, sub_zero]
    exact hB0
  set K : ℝ := Real.pi / (2 * L)
  have hK_pos : 0 < K := div_pos Real.pi_pos (by linarith)
  have hKL : K * L = Real.pi / 2 := by
    simp only [K]
    field_simp [ne_of_gt hL]
  have hGK : G K < 0 := by
    simp only [G, hKL, Real.cos_pi_div_two, mul_zero, Real.sin_pi_div_two, mul_one, zero_sub]
    linarith
  rcases intermediate_value_Icc' hK_pos.le hG_cont.continuousOn ⟨hGK.le, hG0.le⟩ with
    ⟨k, hk_mem, hGk⟩
  have hk0 : 0 < k := lt_of_le_of_ne hk_mem.1 (by intro heq; rw [← heq] at hGk; linarith)
  have hkK : k < K := lt_of_le_of_ne hk_mem.2 (by intro heq; rw [heq] at hGk; linarith)
  have hkL_pos : 0 < k * L := mul_pos hk0 hL
  have hkL_lt : k * L < Real.pi / 2 := by
    calc k * L < K * L := mul_lt_mul_of_pos_right hkK hL
      _ = Real.pi / 2 := hKL
  have hcos_pos : 0 < Real.cos (k * L) :=
    Real.cos_pos_of_mem_Ioo ⟨by linarith, hkL_lt⟩
  have hB_pos : 0 < Bfn k :=
    mul_pos (div_pos hα hβ) (rhoEq_pos (ZMode_pos hL hε k) hε (sq_nonneg _))
  have hbal : Bfn k * Real.cos (k * L) = k * Real.sin (k * L) := sub_eq_zero.mp hGk
  refine ⟨k, Bfn k, hk0, hkK, hB_pos, ?_, rfl, ?_, ?_, ?_, rhoEq_mode_normalized hL hε k⟩
  · rw [Real.tan_eq_sin_div_cos, ← mul_div_assoc, eq_div_iff (ne_of_gt hcos_pos)]
    exact hbal
  · intro x
    have hkx : HasDerivAt (fun t : ℝ => k * t) k x := by
      simpa using (hasDerivAt_id x).const_mul k
    constructor
    · have hc : HasDerivAt (fun t => Real.cos (k * t)) (-Real.sin (k * x) * k) x :=
        (Real.hasDerivAt_cos (k * x)).comp x hkx
      rwa [show -k * Real.sin (k * x) = -Real.sin (k * x) * k by ring]
    · have hs : HasDerivAt (fun t => -k * Real.sin (k * t)) (-k * (Real.cos (k * x) * k)) x :=
        ((Real.hasDerivAt_sin (k * x)).comp x hkx).const_mul (-k)
      rwa [show -(k ^ 2) * Real.cos (k * x) = -k * (Real.cos (k * x) * k) by ring]
  · linarith
  · rw [mul_neg, Real.sin_neg, Real.cos_neg]
    linarith

/-! ## Acte VI — Résultats négatifs (spirale naïve impossible) -/

/-- Une application `T` continue en `x₀` sur un espace séparé ne peut pas avoir
    une orbite `T^[n] x₀ → x₀` sans que `x₀` soit point fixe (`T x₀ = x₀`). -/
theorem not_spirale_naive_cont_T
    {X : Type*} [TopologicalSpace X] [T2Space X]
    {T : X → X} {x₀ : X}
    (hT_cont : ContinuousAt T x₀)
    (hT_ne : T x₀ ≠ x₀)
    (h_conv : Tendsto (fun n => T^[n] x₀) atTop (𝓝 x₀)) :
    False := by
  have h1 : Tendsto (fun n => T^[n + 1] x₀) atTop (𝓝 (T x₀)) := by
    simp_rw [Function.iterate_succ_apply']
    exact hT_cont.tendsto.comp h_conv
  have h2 : Tendsto (fun n => T^[n + 1] x₀) atTop (𝓝 x₀) :=
    h_conv.comp (tendsto_add_atTop_nat 1)
  exact hT_ne (tendsto_nhds_unique h1 h2)

/-- Même si `T` est discontinue, une altitude `η` continue en `x₀` et strictement
    croissante le long des orbites interdit `T^[n] x₀ → x₀`. -/
theorem not_spirale_naive_cont_eta
    {X : Type*} [TopologicalSpace X]
    {T : X → X} {η : X → ℝ} {x₀ : X}
    (hη_cont : ContinuousAt η x₀)
    (hη_mono : ∀ x, η x < η (T x))
    (h_conv : Tendsto (fun n => T^[n] x₀) atTop (𝓝 x₀)) :
    False := by
  have hge : ∀ n : ℕ, η (T x₀) ≤ η (T^[n + 1] x₀) := by
    intro n
    induction n with
    | zero => exact le_rfl
    | succ k ih =>
      rw [Function.iterate_succ_apply']
      exact ih.trans (hη_mono _).le
  have hlim : Tendsto (fun n => η (T^[n + 1] x₀)) atTop (𝓝 (η x₀)) :=
    hη_cont.tendsto.comp (h_conv.comp (tendsto_add_atTop_nat 1))
  linarith [ge_of_tendsto' hlim hge, hη_mono x₀]

end FermetureRobin1D

/-! ## Acte VII — Amplification chirale hors équilibre (modèle de Frank, 1953) -/

/-- Excès énantiomérique relatif `ee(L, D) = (L - D) / (L + D)`. -/
noncomputable def excesEnantiomerique (L D : ℝ) : ℝ :=
  (L - D) / (L + D)

/-- Loi d'évolution exacte du modèle de Frank (1953) :
    si `L' = k₁·L - k₂·L·D` et `D' = k₁·D - k₂·L·D` avec `L + D ≠ 0`, alors
    `ee' = ½·k₂·(L + D)·ee·(1 - ee²)` (le taux `k₁` disparaît exactement). -/
theorem frank_ee_derivee {L D : ℝ → ℝ} {k₁ k₂ t : ℝ}
    (hS : L t + D t ≠ 0)
    (hL : HasDerivAt L (k₁ * L t - k₂ * L t * D t) t)
    (hD : HasDerivAt D (k₁ * D t - k₂ * L t * D t) t) :
    HasDerivAt (fun τ => excesEnantiomerique (L τ) (D τ))
      ((1 / 2) * k₂ * (L t + D t) * excesEnantiomerique (L t) (D t) *
        (1 - excesEnantiomerique (L t) (D t) ^ 2)) t := by
  have hnum : HasDerivAt (fun τ => L τ - D τ)
      ((k₁ * L t - k₂ * L t * D t) - (k₁ * D t - k₂ * L t * D t)) t := hL.sub hD
  have hden : HasDerivAt (fun τ => L τ + D τ)
      ((k₁ * L t - k₂ * L t * D t) + (k₁ * D t - k₂ * L t * D t)) t := hL.add hD
  have hq := hnum.div hden hS
  have heq :
      (((k₁ * L t - k₂ * L t * D t) - (k₁ * D t - k₂ * L t * D t)) * (L t + D t) -
        (L t - D t) * ((k₁ * L t - k₂ * L t * D t) + (k₁ * D t - k₂ * L t * D t))) /
        (L t + D t) ^ 2 =
      (1 / 2) * k₂ * (L t + D t) * excesEnantiomerique (L t) (D t) *
        (1 - excesEnantiomerique (L t) (D t) ^ 2) := by
    unfold excesEnantiomerique
    field_simp [hS]
    ring
  rw [heq] at hq
  exact hq

/-- Sans annihilation mutuelle (`k₂ = 0`), l'autocatalyse seule n'amplifie pas
    l'excès énantiomérique (`ee' = 0`). -/
theorem frank_ee_derivee_nulle_si_k2_nul {L D : ℝ → ℝ} {k₁ t : ℝ}
    (hS : L t + D t ≠ 0)
    (hL : HasDerivAt L (k₁ * L t) t)
    (hD : HasDerivAt D (k₁ * D t) t) :
    HasDerivAt (fun τ => excesEnantiomerique (L τ) (D τ)) 0 t := by
  have h := frank_ee_derivee (k₁ := k₁) (k₂ := 0) hS
    (by simpa using hL) (by simpa using hD)
  simpa using h

/-- À symétrie racémique exacte (`L = D`), `ee = 0` et `ee' = 0` :
    l'état symétrique reste stationnaire sans perturbation. -/
theorem frank_racemique_stationnaire {L D : ℝ → ℝ} {k₁ k₂ t : ℝ}
    (heq : L t = D t) (hS : L t + D t ≠ 0)
    (hL : HasDerivAt L (k₁ * L t - k₂ * L t * D t) t)
    (hD : HasDerivAt D (k₁ * D t - k₂ * L t * D t) t) :
    excesEnantiomerique (L t) (D t) = 0 ∧
    HasDerivAt (fun τ => excesEnantiomerique (L τ) (D τ)) 0 t := by
  have hee : excesEnantiomerique (L t) (D t) = 0 := by
    simp [excesEnantiomerique, heq]
  refine ⟨hee, ?_⟩
  have h := frank_ee_derivee hS hL hD
  simpa [hee] using h

/-- Amplification chirale stricte : pour `k₂ > 0` et `L, D > 0`, tout excès `D < L`
    donne `ee' > 0` (pousse vers `+1`) et tout excès `L < D` donne `ee' < 0`
    (pousse vers `-1`). -/
theorem frank_amplification_chirale {k₂ L D : ℝ}
    (hk : 0 < k₂) (hL : 0 < L) (hD : 0 < D) :
    (D < L → 0 < (1 / 2) * k₂ * (L + D) * excesEnantiomerique L D *
      (1 - excesEnantiomerique L D ^ 2)) ∧
    (L < D → (1 / 2) * k₂ * (L + D) * excesEnantiomerique L D *
      (1 - excesEnantiomerique L D ^ 2) < 0) := by
  have hS : L + D ≠ 0 := by linarith
  have hfact : (1 / 2) * k₂ * (L + D) * excesEnantiomerique L D *
      (1 - excesEnantiomerique L D ^ 2) =
      2 * k₂ * L * D * (L - D) / (L + D) ^ 2 := by
    unfold excesEnantiomerique
    field_simp [hS]
    ring
  rw [hfact]
  have hden : 0 < (L + D) ^ 2 := by positivity
  constructor
  · intro hgt
    have hdiff : 0 < L - D := by linarith
    have hnum : 0 < 2 * k₂ * L * D * (L - D) := by positivity
    exact div_pos hnum hden
  · intro hlt
    have h1 : 0 < 2 * k₂ * L * D := by positivity
    have hnum : 2 * k₂ * L * D * (L - D) < 0 := by nlinarith
    exact div_neg_of_neg_of_pos hnum hden

/-! ## Synthèse — Chaîne complète cohérente -/

/-- Théorème d'assemblage : pour des paramètres physiques admissibles, la paire
    symétrique conserve `0`, l'asymétrie `η > 0` laisse un résidu strict, la fissure
    tend vers `1`, et la densité nodale atteint son pic strict en `w = 0` avec un
    bord d'équilibre `B* = (α/β)·ρ(0) > 0`. -/
theorem synthese_emergence_nodale
    {x η p Z μ D0 ε α β : ℝ}
    (hη : 0 < η) (hp0 : 0 < p) (hp1 : p ≤ 1)
    (hZ : 0 < Z) (hμ : -D0 < μ) (hD : 0 < D0) (hε : 0 < ε)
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
#print axioms EmergenceNodale.ZNodal_seuil
#print axioms EmergenceNodale.fermeture_robin_1d
#print axioms EmergenceNodale.not_spirale_naive_cont_T
#print axioms EmergenceNodale.not_spirale_naive_cont_eta
#print axioms EmergenceNodale.frank_ee_derivee
#print axioms EmergenceNodale.frank_ee_derivee_nulle_si_k2_nul
#print axioms EmergenceNodale.frank_racemique_stationnaire
#print axioms EmergenceNodale.frank_amplification_chirale
