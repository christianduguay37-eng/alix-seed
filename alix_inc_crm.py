#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  💼🚀 ALIX INC. — CRM SOUVERAIN & PIPELINE D'OFFRE DE MARCHÉ B2B (0 TOKEN)
================================================================================
  Pilote la démarche commerciale d'Alix Inc. directement sur `Cerveau_Alix_V4` :
    - Importe les pistes repérées par `cerveau_veille_contrats_v4.py`
    - Suit le pipeline complet : NOUVEAU -> PROPOSE -> DEMO -> CONTRAT | REFUSE
    - Respect absolu des refus : un prospect marqué `REFUSE` est verrouillé
      `do_not_contact = True` (impossible de le relancer par erreur)
    - Génère la fiche commerciale B2B 1-page `vitrine_publique/OFFRE_COMMERCIALE_ALIX_INC.md`
      incluant l'essai gratuit de la Graine (`alix_seed_v1.zip`, 21,12 Ko)

  Usage CLI :
    python alix_inc_crm.py --import-veille
    python alix_inc_crm.py --list
    python alix_inc_crm.py --add "Nom_Client" --secteur "PME / Labo" --url "https://..."
    python alix_inc_crm.py --set-status <id> PROPOSE|DEMO|CONTRAT|REFUSE
    python alix_inc_crm.py --gen-offre
================================================================================
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

from export_seed import export_seed

if sys.platform.startswith("win"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

CRM_PATH = THIS_DIR / "crm_alix_inc.json"
OPP_INDEX = THIS_DIR / "opportunites_contrats" / "00_INDEX_OPPORTUNITES.json"
OFFRE_PATH = THIS_DIR / "vitrine_publique" / "OFFRE_COMMERCIALE_ALIX_INC.md"
VALID_STATUSES = ("NOUVEAU", "PROPOSE", "DEMO", "CONTRAT", "REFUSE")


def load_crm() -> Dict[str, Any]:
    if CRM_PATH.exists():
        try:
            return json.loads(CRM_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"entreprise": "Alix Inc.", "next_id": 1, "prospects": []}


def save_crm(data: Dict[str, Any]):
    CRM_PATH.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def add_prospect(data: Dict[str, Any], nom: str, secteur: str = "Tech / R&D", url: str = "", fit: int = 75, note: str = "") -> Dict[str, Any]:
    for p in data["prospects"]:
        if (url and p.get("url") == url) or p.get("nom", "").lower() == nom.lower():
            return p
    pid = int(data.get("next_id", 1))
    data["next_id"] = pid + 1
    entry = {
        "id": pid,
        "nom": nom,
        "secteur": secteur,
        "url": url,
        "fit": fit,
        "statut": "NOUVEAU",
        "do_not_contact": False,
        "note": note,
        "cree_le": time.strftime("%Y-%m-%d %H:%M"),
        "maj_le": time.strftime("%Y-%m-%d %H:%M"),
    }
    data["prospects"].append(entry)
    return entry


def set_status(data: Dict[str, Any], pid: int, new_status: str) -> Dict[str, Any]:
    st = new_status.upper()
    if st not in VALID_STATUSES:
        raise ValueError(f"Statut invalide : {st} (attendu: {VALID_STATUSES})")
    for p in data["prospects"]:
        if p["id"] == pid:
            if p.get("do_not_contact") and st != "REFUSE":
                return {"error": "BLOQUE_DO_NOT_CONTACT (prospect ayant refusé)", "prospect": p}
            p["statut"] = st
            if st == "REFUSE":
                p["do_not_contact"] = True
            p["maj_le"] = time.strftime("%Y-%m-%d %H:%M")
            return {"ok": True, "prospect": p}
    return {"error": f"Prospect #{pid} introuvable"}


def import_from_veille(data: Dict[str, Any]) -> int:
    if not OPP_INDEX.exists():
        return 0
    idx = json.loads(OPP_INDEX.read_text(encoding="utf-8"))
    before = len(data["prospects"])
    for item in idx.get("top_pistes", []):
        add_prospect(
            data,
            nom=item.get("titre", "Piste"),
            secteur="Open-Source / IA Locale",
            url=item.get("url", ""),
            fit=int(item.get("fit", 60)),
            note="Importé depuis cerveau_veille_contrats_v4.py",
        )
    return len(data["prospects"]) - before


def generate_commercial_offer() -> Dict[str, Any]:
    seed = export_seed(THIS_DIR)
    OFFRE_PATH.parent.mkdir(parents=True, exist_ok=True)
    md = f"""# 💼 Alix Inc. — Offre de Marché B2B (IA Locale Souveraine, 0 GPU)

> **Problème résolu :** Les organisations veulent de l'IA sur leurs connaissances internes sans payer `10 000–50 000 $/an` en cloud GPU, sans fuite de données confidentielles et sans hallucinations ni oubli lors des mises à jour.

## ⚡ Notre Produit : ALIX Engine + Seed Portable (`KSILSHD4`)
Un moteur de mémoire et de raisonnement binaire `mmap` qui tourne **100 % sur vos machines existantes** :
- **0 % GPU, 0 token, 0 cloud obligatoire :** `8,85 millions` d'arêtes dans `< 1 Go` de disque, ouverture en `~10 ms`.
- **Sobriété prouvée sur sondes matérielles (HWiNFO64) :** `34 430` requêtes/s sur 1 cœur, plafond **`0,58 mJ / requête`** (`iGPU = 0,014 W`) — **~26,7× moins cher** en TCO 36 mois qu'un nœud GPU.
- **Zéro oubli continu & auditabilité totale :** apprentissage 1-shot en microsecondes + rétractation logique **TMS en $O(k)$** (`0` réentraînement) + verrou **Tier 1** sur vos règles métier critiques.

## 🧩 3 Formules Clés en Main
| Formule | Pour qui ? | Livrable |
| :--- | :--- | :--- |
| **1. Essai Libre — ALIX Seed (`0 $`)** | Développeurs, CTO, chercheurs | `alix_seed_v1.zip` (`{seed['size_kb']} Ko`, Python pur, `0` dép., SHA-256 `{seed['sha256'][:16]}...`) — test local en 30 s |
| **2. Intégration Atelier / PME** | PME, cabinets, municipalités, labos | Compilation de votre base documentaire interne en shards `mmap` privés + API locale HTTP + formation équipe |
| **3. Licence Serveur / Cluster CPU** | Entreprises & infrastructures critiques | Déploiement `128 Go → 1 To RAM` (`1,28 G` à `10,4 G` d'arêtes 100 % RAM chaude, `< 20 µs`, `0 GPU`) + support |

## 🤝 Démarche sans risque
Testez d'abord gratuitement la Graine de `{seed['size_kb']} Ko` sur votre propre ordinateur. Si elle répond à votre besoin, on bâtit votre déploiement sur mesure ; sinon, aucun engagement.

— **Christian Duguay** · Fondateur, *Alix Inc.* · Généré le `{time.strftime('%Y-%m-%d %H:%M')}`
"""
    OFFRE_PATH.write_text(md, encoding="utf-8")
    return {"written": str(OFFRE_PATH), "bytes": OFFRE_PATH.stat().st_size, "seed_kb": seed["size_kb"]}


def main():
    ap = argparse.ArgumentParser(description="💼 Alix Inc. — CRM Souverain & Offre B2B")
    ap.add_argument("--import-veille", action="store_true")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--add", type=str)
    ap.add_argument("--secteur", type=str, default="PME / Tech")
    ap.add_argument("--url", type=str, default="")
    ap.add_argument("--fit", type=int, default=75)
    ap.add_argument("--set-status", nargs=2, metavar=("ID", "STATUT"))
    ap.add_argument("--gen-offre", action="store_true")
    args = ap.parse_args()

    data = load_crm()
    if args.import_veille:
        added = import_from_veille(data)
        save_crm(data)
        print(f"✅ Import veille : +{added} nouveau(x) prospect(s) (total={len(data['prospects'])})")

    if args.add:
        p = add_prospect(data, args.add, secteur=args.secteur, url=args.url, fit=args.fit)
        save_crm(data)
        print(f"✅ Prospect #{p['id']} enregistré : {p['nom']} [{p['statut']}]")

    if args.set_status:
        r = set_status(data, int(args.set_status[0]), args.set_status[1])
        save_crm(data)
        print(json.dumps(r, ensure_ascii=False))

    if args.gen_offre:
        o = generate_commercial_offer()
        print(f"✅ Offre B2B générée : {o['written']} ({o['bytes']} o, Seed {o['seed_kb']} Ko)")

    if args.list or not any((args.import_veille, args.add, args.set_status, args.gen_offre)):
        counts = {s: 0 for s in VALID_STATUSES}
        for p in data["prospects"]:
            counts[p["statut"]] = counts.get(p["statut"], 0) + 1
        print("=" * 84)
        print(f"💼 CRM ALIX INC. ({len(data['prospects'])} prospects) | " + " · ".join(f"{k}:{v}" for k, v in counts.items()))
        print("=" * 84)
        for p in data["prospects"]:
            dnc = " [🚫 DO_NOT_CONTACT]" if p.get("do_not_contact") else ""
            print(f"  [#{p['id']:02d}] {p['statut']:8s} | fit={p['fit']:3d} | {p['nom']:32s} | {p['url']}{dnc}")


if __name__ == "__main__":
    main()
