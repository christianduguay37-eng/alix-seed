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

## ⚡📐 Alix Logomate V16.0 — Automate de Logos (`0 LLM`, `0 GPU`, `0 token`)

> Un avion ne bat pas des ailes pour imiter un oiseau. Un Logomate ne singe pas la conversation humaine : il opère là où le cerveau biologique frappe son plafond (explosion combinatoire, preuves d'unicité ou d'impossibilité, optimisation multi-contraintes).

- [`alix_logomate.py`](alix_logomate.py) : moteur unifié. Requête formelle → solveur exact ; langage naturel → Arborescence Systémique V15.2 + Entonnoir de Shannon (bloque et pose des questions de coupe quand la question est trop floue).
- [`solveurs_logomate/`](solveurs_logomate/) : Hadès CDCL(T) (SAT + Difference Logic + MUS) avec **noyau C99 natif optionnel** (`alix_hades_core.c`, repli automatique Python pur), Poséidon Simplexe Révisé, calcul symbolique et prouveur propositionnel.
- [`bench_logomate_v16.py`](bench_logomate_v16.py) : banc reproductible, chaque résultat est **revérifié indépendamment** du solveur.
- [`bench_theoremes_c99.py`](bench_theoremes_c99.py) : preuves formelles de théorèmes combinatoires mythiques en C99 (**36 officiers d'Euler `n=6` prouvé `UNSAT` en `3,83 s`**, Ramsey $R(3,3)=6$, $R(3,4)=9$, graphe de Paley $K_{17}$ en `7,5 ms`, Schur $S(3)=13$ & $S(4)=44$, Van der Waerden $W(2;4,4)=35$ en `0,66 ms`, triplets pythagoriciens `1..5 000` en `28 ms`).
- [`bench_frontieres_ouvertes_c99.py`](bench_frontieres_ouvertes_c99.py) : expéditions reproductibles sur de vrais problèmes ouverts — réfutation d'Euler **`2 MOLS(10)` construite en `3 ms`**, exclusions formelles `UNSAT` sur **`3 MOLS(10)`** (`Z_8+2`, `Z_5+5`) et **Ramsey $R(5,5)$ sur `K_43`** (`Z_43`, `2×21+1`, `3×14+1`), Hadwiger-Nelson (`Moser Spindle` + graphe dense `715` sommets), et **triplets de Pythagore à 3 couleurs jusqu'à `1..100 000` (`161 436` triplets, `255 468` variables) en `84 ms`**.

```bash
python solveurs_logomate/build_hades_c99.py   # optionnel : compile le noyau C99 (23× à 53× plus rapide)
python bench_logomate_v16.py                  # 12 tests, solveurs seuls
python bench_theoremes_c99.py                 # 21 preuves combinatoires (dont 36 officiers d'Euler en ~4 s)
python bench_frontieres_ouvertes_c99.py       # 11 preuves & constructions sur frontières ouvertes (~10 s)
python alix_logomate.py --reines 20
python alix_logomate.py --petersen
python alix_logomate.py "factoriser: n**4 + 1024"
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
