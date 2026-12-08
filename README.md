# 🧠🌱 ALIX Cerveau Unifié v4 + Seed Portable (`0 Token`, `0 GPU`)

> **Un exocerveau binaire `mmap` souverain qui raisonne en microsecondes sur un simple portable — sans GPU, sans tokens, sans oubli catastrophique.**

## 📊 Chiffres réels mesurés sur le fer (`2026-12-02 02:10`)
| Métrique | Valeur mesurée |
| :--- | :---: |
| **Nœuds / Arêtes compilés (`mmap` zéro-heap)** | **`4,418,114` nœuds / `8,847,179` arêtes** (`7` shards) |
| **Empreinte disque totale** | **`958.13 Mo`** (`~92,57 B/arête` tout compris) |
| **Ouverture à froid `mmap`** | **`10.81 ms`** (zéro heap Python) |
| **Débit soutenu 1 cœur (30 s)** | **`34 430 QPS`** (`1 032 916` requêtes en `30,0 s`, `0 % GPU`) |
| **Plafond énergétique (HWiNFO64, Intel Core Ultra 7 258V)** | **`0,58 mJ / requête`** (`iGPU = 0,014 W`) |
| **Apprentissage continu (`E1..E5`)** | **`0 %` oubli catastrophique**, rétractation **TMS $O(k)$** (`0` arête scannée) |
| **Taille de la Graine portable (`alix_seed_v1.zip`)** | **`21.12 Ko`** (Python pur, `0` dépendance externe) |

## 🚀 Essayer et vérifier chez vous en 30 secondes
```bash
# 1. Décompresser alix_seed_v1.zip (SHA-256: e1a8fb7fe955181a...)
python bootstrap_seed.py --target ./Mon_Cerveau --owner "VotreNom"

# 2. Interroger ou enseigner en direct (0 token)
python cerveau_cli.py --dir ./Mon_Cerveau --stats
python cerveau_cli.py --dir ./Mon_Cerveau --learn "Concept_A" "Concept_B"
python cerveau_cli.py --dir ./Mon_Cerveau --traverse "Concept_A" "Concept_B"
```

## ⚡📐🌳 Alix V17.0 — Colonne Unifiée Zéro-Silo (`0 LLM`, `0 GPU`, `0 token`)

> Un avion ne bat pas des ailes pour imiter un oiseau. Un seul moteur continu relie désormais le langage naturel humain (FR/EN), les solveurs formels multi-cœurs en C99, la mémoire permanente des preuves certifiées, la causalité signée (`+/-` et boucles de rétroaction) et l'arborescence écosystémique 6 couches.

- [`alix_arborescence_systemique.py`](alix_arborescence_systemique.py) & [`alix_logomate.py`](alix_logomate.py) : **colonne vertébrale unique V17.0** — que l'on passe par `arborescence.penser(...)`, `logomate.analyser(...)` ou `exocerveau.penser(...)`, chaque énoncé traverse le même circuit continu sans silos séparés.
- [`compilateur_nl_formel.py`](compilateur_nl_formel.py) :
  1. **Compilateur Langage Naturel (FR/EN) → Solveurs Formels** : traduit sans préfixe rigide un énoncé d'ordonnancement/incompatibilités vers Hadès CDCL(T)+IDL, une optimisation sous contraintes vers Poséidon Simplexe, ou de l'algèbre vers SymPy.
  2. **Propagation Causale Signée (`+ / -`) & Détecteur de Boucles** : propage les hausses/baisses multi-sauts (`prédateurs ↓ ⇒ herbivores ↑ ⇒ jeunes arbres ↓`) et distingue les boucles d'emballement (`produit = +1`) des boucles de régulation (`produit = -1`).
- [`solveurs_logomate/`](solveurs_logomate/) :
  - **Portfolio Multi-Cœurs C99** (`alix_hades_core.c`) : combine sur tous les cœurs CPU des travailleurs **CDCL diversifiés** (`SAT`/`UNSAT`, **36 officiers d'Euler en `2,76 s`**) et **ProbSAT C99 natif** (3-SAT de transition de phase à `500` variables / $2^{500}$ états résolu en **`2,6 ms`**).
  - **Mémoire Permanente des Preuves (`memoire_preuves.py`)** : empreinte SHA-256 canonique invariante à l'ordre des clauses et des littéraux, témoin compressé re-vérifié à 100 % en $O(m)$ au rappel (`< 10 ms`) et gravure synaptique dans `KSILSHD4` (`0 %` oubli).
- [`bench_fusion_v17.py`](bench_fusion_v17.py) : banc reproductible en 9 épreuves couvrant toute la colonne unifiée V17.0.
- [`bench_logomate_v16.py`](bench_logomate_v16.py) : banc des solveurs purs, chaque résultat est **revérifié indépendamment**.
- [`bench_theoremes_c99.py`](bench_theoremes_c99.py) : preuves formelles de théorèmes combinatoires mythiques en C99 (**36 officiers d'Euler `n=6` prouvé `UNSAT` en `2,76 s`**, Ramsey $R(3,3)=6$, $R(3,4)=9$, graphe de Paley $K_{17}$, Schur $S(3)=13$ & $S(4)=44$, Van der Waerden $W(2;4,4)=35$ en `0,76 ms`, triplets pythagoriciens `1..5 000` en `28 ms`).
- [`bench_frontieres_ouvertes_c99.py`](bench_frontieres_ouvertes_c99.py) : expéditions reproductibles sur de vrais problèmes ouverts — réfutation d'Euler **`2 MOLS(10)` construite en `3 ms`**, exclusions formelles `UNSAT` sur **`3 MOLS(10)`** (`Z_8+2`, `Z_5+5`) et **Ramsey $R(5,5)$ sur `K_43`** (`Z_43`, `2×21+1`, `3×14+1`), Hadwiger-Nelson (`Moser Spindle` + graphe dense `715` sommets), et **triplets de Pythagore à 3 couleurs jusqu'à `1..100 000` (`161 436` triplets, `255 468` variables) en `84 ms`**.

```bash
python solveurs_logomate/build_hades_c99.py   # compile le noyau C99 multi-cœurs (CDCL + ProbSAT)
python bench_fusion_v17.py                    # 9 épreuves : colonne unifiée V17.0 (NL->Solveurs + Mémoire + Causalité +/-)
python bench_logomate_v16.py                  # 12 tests, solveurs seuls
python bench_theoremes_c99.py                 # 21 preuves combinatoires (dont 36 officiers d'Euler en ~2,8 s)
python bench_frontieres_ouvertes_c99.py       # 11 preuves & constructions sur frontières ouvertes (~10 s)
```

| Test (mesuré sur Intel Core Ultra 7 258V, 1 cœur) | Résultat | Python pur | **C99 natif (`alix_hades_core.c`)** |
| :--- | :--- | ---: | ---: |
| Sudoku Arto Inkala 2012 (21 indices, 729 vars, 12 009 clauses) | Résolu + **unicité prouvée** | `9,37 ms` | **`0,28 ms` (`33,8×`)** |
| Sudoku minimal 17 indices | Résolu + unicité prouvée | `< 1 ms`* | **`< 1 ms`** |
| 20-Reines (400 vars, 12 560 clauses, espace $2^{400}$) | Solution vérifiée | `16,30 ms` | **`0,43 ms` (`37,5×`)** |
| 32-Reines ($2^{1024}$) / 50-Reines (`2 500` vars, $2^{2500}$) | Solution vérifiée | — | **`0,67 ms` / `1,66 ms`** |
| Principe des tiroirs `PHP(7,6)` / `PHP(8,7)` | Impossibilité prouvée | `49,6 ms` / — | **`2,15 ms` (`23,1×`) / `19,1 ms`** |
| Graphe de Petersen | **χ = 3 prouvé** (2-col UNSAT, 3-col SAT) | `0,27 ms` | **`0,17 ms`** |
| `PHP(4,3)` en MaxSAT | MUS exact + relaxation minimale | `0,51 ms` | **`0,17 ms`** |
| 6 portes auto-référentielles + 8 inégalités entières | **Exactement 2 mondes**, invariants `B=VRAI`, `C=FAUX` | `0,27 ms` | `0,39 ms` (IDL) |
| Simplexe 5 variables × 6 contraintes | Optimum `216,464789` en 5 itérations | `0,20 ms` | `0,20 ms` |
| Circuit SHA-256 complet 64 rondes (`289 465` clauses) | Débit conflits/s (mur cryptographique) | `5,9 c/s` | **`315 c/s` (`53,5×`)** |

\* La propagation unitaire faite à l'insertion des clauses résout l'essentiel de la grille ; le temps `solve` n'inclut pas l'encodage.

## 🛡️ Garanties gravées dans le format binaire (`KSILSHD4`)
- **Tier 1 Immuable (`shard_00`)** : axiomes fondateurs et non-nuisance protégés matériellement contre toute rétractation.
- **Sanctuaire Étanche (`shard_99`)** : séparation physique entre faits vérifiés et registre imaginaire.
- **Évolution filtrée en 6 Paliers (`1` capacité(s) auto-forgée(s) & vérifiée(s) au Jalon 5)**.
- **100 % local, open-source et volontaire** : vos données restent sur votre disque.
