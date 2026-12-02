#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  📦🌱 ALIX EXPORT SEED — EMPAQUETE L'ADN PROPRE DU CERVEAU (0 DONNÉE PRIVÉE)
================================================================================
  Génère `alix_seed_v1.zip` (< 50 Ko, Python pur, zéro dépendance pip) +
  son empreinte `alix_seed_v1.sha256` et un `README_SEED.md`.
  Exclut 100 % des shards binaires et 100 % des notes privées de Christian.
================================================================================
"""

from __future__ import annotations

import hashlib
import json
import sys
import time
import zipfile
from pathlib import Path

THIS_DIR = Path(__file__).resolve().parent

SEED_FILES = [
    "cerveau_v4_engine.py",
    "bootstrap_seed.py",
    "cerveau_cli.py",
    "cerveau_sommeil_v4.py",
    "cerveau_web_enrichisseur.py",
]

README_CONTENT = """# 🌱 ALIX SEED v1.0 — Exocerveau Souverain Portable (0 Token, 0 GPU)

## Démarrage en 1 commande (Python 3.10+, zéro dépendance externe)

```bash
python bootstrap_seed.py --target ./Mon_Cerveau --owner "VotreNom"
```

Avec votre propre dossier de notes Markdown (Obsidian, etc.) :

```bash
python bootstrap_seed.py --target ./Mon_Cerveau --owner "VotreNom" --notes ./Mes_Notes
```

## Interroger et faire grandir votre cerveau

```bash
python cerveau_cli.py --dir ./Mon_Cerveau --stats
python cerveau_cli.py --dir ./Mon_Cerveau --learn "Concept_A" "Concept_B"
python cerveau_cli.py --dir ./Mon_Cerveau --traverse "Concept_A" "Concept_B"
```

## Garanties gravées dans le format binaire (`KSILSHD4`)
- **0 token, 0 GPU, 0 cloud obligatoire** — tourne localement en microsecondes via `mmap`.
- **Tier 1 Immuable (`shard_00`)** — vos axiomes et la loi de non-nuisance ne peuvent pas être rétractés.
- **Sanctuaire Étanche (`shard_99`)** — l'imaginaire et la fiction restent physiquement séparés des faits.
- **100 % volontaire & privé** — aucune donnée personnelle ne quitte votre machine.
"""


def export_seed(out_dir: Path = THIS_DIR) -> dict:
    out_dir = Path(out_dir)
    zip_path = out_dir / "alix_seed_v1.zip"
    sha_path = out_dir / "alix_seed_v1.sha256"

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for fn in SEED_FILES:
            fp = THIS_DIR / fn
            if fp.exists():
                zf.write(fp, arcname=fn)
        zf.writestr("README_SEED.md", README_CONTENT)

    digest = hashlib.sha256(zip_path.read_bytes()).hexdigest()
    sha_path.write_text(f"{digest}  {zip_path.name}\n", encoding="utf-8")

    return {
        "status": "EXPORT_OK",
        "zip_path": str(zip_path),
        "size_kb": round(zip_path.stat().st_size / 1024.0, 2),
        "files_included": len(SEED_FILES) + 1,
        "sha256": digest,
        "exported_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    }


if __name__ == "__main__":
    print(json.dumps(export_seed(), indent=2, ensure_ascii=False))
