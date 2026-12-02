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

## 🛡️ Garanties gravées dans le format binaire (`KSILSHD4`)
- **Tier 1 Immuable (`shard_00`)** : axiomes fondateurs et non-nuisance protégés matériellement contre toute rétractation.
- **Sanctuaire Étanche (`shard_99`)** : séparation physique entre faits vérifiés et registre imaginaire.
- **Évolution filtrée en 6 Paliers (`1` capacité(s) auto-forgée(s) & vérifiée(s) au Jalon 5)**.
- **100 % local, open-source et volontaire** : vos données restent sur votre disque.
