# Émergence Nodale — Modèle formel exploratoire (Lean 4)

**Auteurs :** Christian Duguay & Alix · Atelier libre, décembre 2026  
**Fichier Lean vérifié :** [`EmergenceNodale.lean`](./EmergenceNodale.lean) (`32` théorèmes publics + `7` lemmes privés, `807` lignes, `0 sorry`, `0` axiome personnalisé)  

> **Statut épistémique :** Ce document et sa formalisation Lean 4 constituent un **modèle mathématique exploratoire (modèle-jouet)** vérifiant la cohérence interne d'une chaîne d'équations. Ils ne constituent **pas** une théorie physique prouvée de la gravité quantique ni de l'origine de l'univers.

---

## Formule combinée (synthèse des 5 actes)

$$\Omega_0 \xrightarrow{P_n = 1-(1-p)^n \to 1} (x, -x) \xrightarrow{+\eta > 0} Q = \eta > 0 \xrightarrow{w = |u|^2} \rho_{\text{eq}}(w) = \frac{(w + \varepsilon)^{-(1 + \mu/D_0)}}{Z} \xrightarrow{\alpha\rho = \beta B^*} B^*(0) = \frac{\alpha}{\beta Z}\,\varepsilon^{-(1 + \mu/D_0)} > 0$$

---

## Détail des 5 actes formalisés

### 1. Pré-vide et création de paire symétrique
$$\Omega_0 = (0, 0), \qquad Q(E, \bar{E}) = E + \bar{E}, \qquad Q(x, -x) = Q(\Omega_0) = 0$$
$$Q(E, \bar{E}) = 0 \implies E = -\bar{E}$$

### 2. Asymétrie chirale et survie hors équilibre (type Sakharov)
- Résidu d'asymétrie ($\eta > 0$) :
  $$E = -\bar{E} + \eta \implies Q(E, \bar{E}) = \eta > 0$$
- Annihilation discrète par paires ($k, r \in \mathbb{N},\; r > 0$) :
  $$(k + r) - \min(k + r, k) = r > 0, \qquad k - \min(k + r, k) = 0$$
- Séparation hors équilibre :
  $$r_{\text{rec}} < r_{\text{sep}} \implies r_{\text{sep}} - r_{\text{rec}} > 0$$

### 3. Émergence probabiliste (limite géométrique i.i.d.)
Pour tout $p \in (0, 1]$ :
$$P_n = 1 - (1 - p)^n, \qquad P_n \le P_{n+1}, \qquad \lim_{n \to \infty} P_n = 1$$

### 4. Équilibre nodal de Chladni (Fokker–Planck multiplicatif)
Pour $Z > 0,\; D_0 > 0,\; \varepsilon > 0,\; \mu > -D_0$ (soit $a = 1 + \mu / D_0 > 0$ en convention Itô) et $w = |u|^2 \ge 0$ :
$$\rho_{\text{eq}}(w) = \frac{1}{Z}\,(w + \varepsilon)^{-\left(1 + \mu / D_0\right)} > 0$$

- **Flux nul exact** (prouvé via `HasDerivAt`) :
  $$(\mu + D_0)\,\rho_{\text{eq}}(w) + D_0\,(w + \varepsilon)\,\rho_{\text{eq}}'(w) = 0$$
- **Accumulation stricte et maximum sur la ligne nodale $w = 0$** :
  $$0 \le w_1 < w_2 \implies \rho_{\text{eq}}(w_2) < \rho_{\text{eq}}(w_1) \le \rho_{\text{eq}}(0)$$
- **Mode propre carré de Chladni et symétries** :
  $$u_{n,m,s}(x, y) = \cos(n\pi x)\cos(m\pi y) + s\cos(m\pi x)\cos(n\pi y)$$
  $$u_{n,m,-1}(x, x) = 0, \qquad u_{n,m,+1}(x, y) = u_{n,m,+1}(y, x)$$

### 4 bis. Normalisation nodale (profil transversal $w = s^2$)
Pour un mode réel près d'une ligne nodale simple sur $[-L, L]$ ($L > 0$, $\varepsilon > 0$, $a \in \mathbb{R}$) :
$$Z_{\text{nodal}}(L, a, \varepsilon) = \int_{-L}^{L} (s^2 + \varepsilon)^{-a}\,ds$$

- **Positivité (`ZNodal_pos`)** : $Z_{\text{nodal}}(L, a, \varepsilon) > 0$ pour tout $L > 0,\; \varepsilon > 0,\; a \in \mathbb{R}$ (ferme le paramètre libre $Z > 0$).
- **Masse totale exacte (`rhoEq_normalized`)** : à $\varepsilon > 0$ fixé et pour tout $\mu \in \mathbb{R}$,
  $$\int_{-L}^{L} \rho_{\text{eq}}\!\left(Z_{\text{nodal}}(L, 1 + \mu/D_0, \varepsilon),\,\mu,\,D_0,\,\varepsilon,\,s^2\right)\,ds = 1$$
- **Seuil critique $a = \tfrac{1}{2}$ quand $\varepsilon \to 0^+$ (`ZNodal_seuil`)** :
  - $a < \tfrac{1}{2}$ (`ZNodal_converge`, convergence dominée sur filtre $\mathcal{N}_>(0)$) :
    $$\lim_{\varepsilon \to 0^+} Z_{\text{nodal}}(L, a, \varepsilon) = \frac{2 L^{1 - 2a}}{1 - 2a}$$
  - $a = \tfrac{1}{2}$ (`ZNodal_diverge_log`) : $Z_{\text{nodal}}(L, \tfrac{1}{2}, \varepsilon) \ge \log(1 + L / \sqrt{\varepsilon}) \to +\infty$.
  - $a > \tfrac{1}{2}$ (`ZNodal_diverge_pow`, pour $0 < \varepsilon \le L^2$) : $Z_{\text{nodal}}(L, a, \varepsilon) \ge 2^{1 - a}\,\varepsilon^{1/2 - a} \to +\infty$.

*(En convention Itô $a = 1 + \mu/D_0$, la fenêtre combinant pic nodal $a > 0$ et limite finie $a < \tfrac{1}{2}$ est $-D_0 < \mu < -D_0/2$ ; pour tout $\mu \ge 0$, $a \ge 1 > \tfrac{1}{2}$ et $Z_{\text{nodal}}$ diverge quand $\varepsilon \to 0^+$.)*

### 5. Plasticité des bords et seuil de gel vitreux
$$\tau_B\,\partial_t B = \alpha\,\rho - \beta\,B$$
- **Point fixe unique** ($\beta \neq 0$) :
  $$\alpha\,\rho - \beta\,B = 0 \iff B = \frac{\alpha}{\beta}\,\rho$$
- **Renforcement sous le seuil** ($\beta > 0$) :
  $$B < \frac{\alpha}{\beta}\,\rho \implies \alpha\,\rho - \beta\,B > 0$$
- **Critère sans dimension de gel vitreux** ($\tau_B > 0$) :
  $$\Pi := \frac{\tau_\rho}{\tau_B} \ge \Pi_c \iff \Pi_c\,\tau_B \le \tau_\rho$$

### 5 bis. Fermeture auto-cohérente 1D Helmholtz–Robin (`B ↔` bords)
Pour tous $L, \alpha, \beta, \varepsilon > 0$ et tous $\mu, D_0 \in \mathbb{R}$, avec $a = 1 + \mu / D_0$ et la normalisation exacte du mode propre $u(x) = \cos(k x)$ sur $[-L, L]$ :
$$Z_{\text{mode}}(L, a, \varepsilon, k) = \int_{-L}^{L} (\cos^2(k x) + \varepsilon)^{-a}\,dx > 0$$

- **`ZMode_pos` / `rhoEq_mode_normalized`** : positivité stricte et masse totale égale à $1$ pour tout $k \in \mathbb{R}$ ; continuité de $k \mapsto Z_{\text{mode}}(k)$ par convergence dominée.
- **`fermeture_robin_1d`** (via `intermediate_value_Icc'` sur $G(k) = B(k)\cos(kL) - k\sin(kL)$ entre $0$ et $\pi/(2L)$) : il existe $(k, B)$ avec $0 < k < \frac{\pi}{2L}$ et $B > 0$ tel que $u(x) = \cos(k x)$ vérifie simultanément :
  - Helmholtz 1D : $u''(x) = -k^2 u(x)$ pour tout $x \in \mathbb{R}$,
  - Robin symétrique aux bords : $u'(L) + B\,u(L) = 0$ et $-u'(-L) + B\,u(-L) = 0$ (soit $B = k\tan(k L)$),
  - Plasticité couplée : $B = \frac{\alpha}{\beta}\,\rho_{\text{eq}}\!\left(Z_{\text{mode}}(k), \mu, D_0, \varepsilon, \cos^2(k L)\right)$,
  - Normalisation : $\int_{-L}^{L} \rho_{\text{eq}}(\cos^2(k x))\,dx = 1$.

### 6. Résultats négatifs (spirale naïve impossible)
- **`not_spirale_naive_cont_T`** : si $T$ est continue en $x_0$ (espace séparé) et $T(x_0) \neq x_0$, alors $T^{[n]}(x_0) \not\to x_0$.
- **`not_spirale_naive_cont_eta`** : même si $T$ est discontinue, si $\eta : X \to \mathbb{R}$ est continue en $x_0$ et $\forall x,\; \eta(x) < \eta(T x)$, alors $T^{[n]}(x_0) \not\to x_0$.

### 7. Amplification chirale hors équilibre (modèle de Frank, 1953)
Pour deux énantiomères $L' = k_1 L - k_2 L D$ et $D' = k_1 D - k_2 L D$ ($L + D \neq 0$), avec $\mathrm{ee}(L, D) = \frac{L - D}{L + D}$ :
- **`frank_ee_derivee`** :
  $$\mathrm{ee}' = \tfrac{1}{2}\,k_2\,(L + D)\,\mathrm{ee}\,(1 - \mathrm{ee}^2)$$
  *(le taux d'autocatalyse $k_1$ s'élimine exactement).*
- **`frank_ee_derivee_nulle_si_k2_nul`** : si $k_2 = 0$, alors $\mathrm{ee}' = 0$ (aucune amplification sans annihilation mutuelle).
- **`frank_racemique_stationnaire`** : si $L = D$, alors $\mathrm{ee} = 0$ et $\mathrm{ee}' = 0$ (équilibre symétrique stationnaire sans perturbation).
- **`frank_amplification_chirale`** : pour $k_2, L, D > 0$, $D < L \implies \mathrm{ee}' > 0$ (vers $+1$) et $L < D \implies \mathrm{ee}' < 0$ (vers $-1$).

---

## Vérification Lean 4

Vérifié avec **Lean 4.36 + Mathlib/Physlib** (`exit code 0`, `0 sorry`, `0` warning dans le fichier) :

```powershell
lake env lean EmergenceNodale.lean
```

Sortie d'audit des axiomes :

```text
'EmergenceNodale.synthese_emergence_nodale' depends on axioms: [propext, Classical.choice, Quot.sound]
'EmergenceNodale.ZNodal_seuil' depends on axioms: [propext, Classical.choice, Quot.sound]
'EmergenceNodale.fermeture_robin_1d' depends on axioms: [propext, Classical.choice, Quot.sound]
'EmergenceNodale.not_spirale_naive_cont_T' depends on axioms: [propext, Classical.choice, Quot.sound]
'EmergenceNodale.not_spirale_naive_cont_eta' depends on axioms: [propext, Classical.choice, Quot.sound]
'EmergenceNodale.frank_ee_derivee' depends on axioms: [propext, Classical.choice, Quot.sound]
'EmergenceNodale.frank_ee_derivee_nulle_si_k2_nul' depends on axioms: [propext, Classical.choice, Quot.sound]
'EmergenceNodale.frank_racemique_stationnaire' depends on axioms: [propext, Classical.choice, Quot.sound]
'EmergenceNodale.frank_amplification_chirale' depends on axioms: [propext, Classical.choice, Quot.sound]
```
