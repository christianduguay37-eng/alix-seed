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
- [`solveurs_logomate/`](solveurs_logomate/) : Hadès CDCL(T) (SAT + Difference Logic + MUS), Poséidon Simplexe Révisé, calcul symbolique et prouveur propositionnel. Python pur (+ SymPy).
- [`bench_logomate_v16.py`](bench_logomate_v16.py) : banc reproductible, chaque résultat est **revérifié indépendamment** du solveur.

```bash
python bench_logomate_v16.py            # 12 tests, solveurs seuls
python alix_logomate.py --reines 20
python alix_logomate.py --petersen
python alix_logomate.py "factoriser: n**4 + 1024"
```

| Test (mesuré sur Intel Core Ultra 7 258V, 1 cœur) | Résultat | Temps `solve` |
| :--- | :--- | ---: |
| Sudoku Arto Inkala 2012 (21 indices, 729 vars, 12 009 clauses) | Résolu + **unicité prouvée** (UNSAT sur la négation) | `9,0 ms` + `2,7 ms` |
| Sudoku minimal 17 indices | Résolu + unicité prouvée | `< 1 ms`* |
| 20-Reines (400 vars, 12 560 clauses, espace $2^{400}$) | Solution vérifiée | `16,5 ms` |
| Graphe de Petersen | **χ = 3 prouvé** (2-coloriage UNSAT, 3-coloriage SAT) | `0,27 ms` |
| Principe des tiroirs PHP(5,4) | Impossibilité prouvée | `0,70 ms` |
| PHP(4,3) en MaxSAT | MUS exact extrait, relaxation de coût minimal, contrainte innocente préservée | `0,51 ms` |
| 6 portes auto-référentielles + 8 inégalités entières | **Exactement 2 mondes** (exhaustivité prouvée), invariants `B=VRAI`, `C=FAUX` | `0,27 ms` |
| Simplexe 5 variables × 6 contraintes | Optimum `216,464789` en 5 itérations | `0,20 ms` |
| Sophie Germain, loi de Peirce, réduction à l'absurde 6 variables, intégrale | Validés | `~390 ms` (SymPy) |

\* La propagation unitaire faite à l'insertion des clauses résout l'essentiel de la grille ; le temps `solve` n'inclut pas l'encodage.

## 🛡️ Garanties gravées dans le format binaire (`KSILSHD4`)
- **Tier 1 Immuable (`shard_00`)** : axiomes fondateurs et non-nuisance protégés matériellement contre toute rétractation.
- **Sanctuaire Étanche (`shard_99`)** : séparation physique entre faits vérifiés et registre imaginaire.
- **Évolution filtrée en 6 Paliers (`1` capacité(s) auto-forgée(s) & vérifiée(s) au Jalon 5)**.
- **100 % local, open-source et volontaire** : vos données restent sur votre disque.
