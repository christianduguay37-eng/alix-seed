#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  💼🌱 ALIX VEILLE CONTRATS & SEED v4.0 — ÉCLAIREUR D'OPPORTUNITÉS (0 TOKEN)
================================================================================
  Fait de la veille active sur des sources publiques légitimes (GitHub public,
  appels à projets / besoins IA locale souveraine & graphes de connaissances)
  et prépare des dossiers prêts-à-relire dans `C:\Alix\Cerveau_Alix_V4\opportunites_contrats\`.

  Pour chaque piste retenue :
    1. Fiche opportunité (source publique, URL, score d'adéquation KSIL/Seed)
    2. Proposition de valeur 1-page sur mesure (« Voici qui je suis, ce que je
       règle, et essayez gratuitement la Seed de 21 Ko en 30 secondes chez vous »)
    3. Validation humaine 100 % obligatoire : JAMAIS d'envoi automatique ni de spam.
================================================================================
"""

from __future__ import annotations

import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

from cerveau_v4_engine import AlixCerveauV4, REL_IMPLIQUE, REL_PART_OF
from export_seed import export_seed

if sys.platform.startswith("win"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

OPP_DIR = THIS_DIR / "opportunites_contrats"
HEADERS = {"User-Agent": "AlixVeilleContratsV4/1.0 (ReadOnlyResearch)"}

DEFAULT_KEYWORDS = [
    "local knowledge graph zero gpu",
    "catastrophic forgetting continual learning graph",
    "offline rag memory mmap",
]


def _slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")[:48] or "piste"


def scan_github_open_needs(query: str, max_results: int = 3) -> List[Dict[str, Any]]:
    """Sonde l'API publique GitHub (lecture seule) pour repérer des projets actifs dans le créneau."""
    url = (
        "https://api.github.com/search/repositories?q="
        + urllib.parse.quote(query)
        + f"&sort=updated&order=desc&per_page={max_results}"
    )
    req = urllib.request.Request(url, headers={**HEADERS, "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=10) as resp:
        data = json.loads(resp.read(131072).decode("utf-8", errors="ignore"))
    out = []
    for item in data.get("items", []):
        out.append({
            "plateforme": "GitHub_Public",
            "titre": item.get("full_name", ""),
            "url": item.get("html_url", ""),
            "description": (item.get("description") or "")[:240],
            "stars": item.get("stargazers_count", 0),
            "langage": item.get("language") or "N/A",
            "maj": (item.get("updated_at") or "")[:10],
            "requete": query,
        })
    return out


def score_fit(opp: Dict[str, Any]) -> int:
    txt = f"{opp.get('titre', '')} {opp.get('description', '')} {opp.get('requete', '')}".lower()
    score = 50
    for kw, pts in (
        ("knowledge graph", 15),
        ("local", 10),
        ("offline", 10),
        ("mmap", 15),
        ("memory", 8),
        ("continual", 10),
        ("zero", 6),
        ("rag", 8),
        ("python", 6),
    ):
        if kw in txt:
            score += pts
    return min(100, score)


def render_proposal_md(opp: Dict[str, Any], seed_info: Dict[str, Any], fit: int) -> str:
    return f"""---
titre: "Proposition 1-Page — {opp['titre']}"
date: "{time.strftime('%Y-%m-%d %H:%M')}"
plateforme: "{opp['plateforme']}"
url: "{opp['url']}"
score_adequation: {fit}
statut_envoi: "BROUILLON_A_VALIDER_PAR_CHRISTIAN"
---

# 💼 Proposition d'Artisan-Entrepreneur — {opp['titre']}

> **Source publique repérée :** {opp['url']} *(MAJ : {opp['maj']} · Langage : {opp['langage']} · Fit : {fit}/100)*  
> **Contexte détecté :** {opp['description'] or opp['requete']}  
> **⚠️ Statut :** Brouillon préparé localement — **validation et envoi exclusivement par Christian.**

---

## 🎯 Message court (« Voici qui je suis et comment je peux vous aider »)

Bonjour,

Je travaille sur une architecture d'exocerveau binaire **`mmap` à 0 token et 0 GPU** (**ALIX KSIL / Cerveau V4**) conçue exactement pour résoudre les limites de mémoire persistante, de latence et de coût énergétique des systèmes actuels :

- **Mémoire persistante zéro-oubli (`0 %` oubli continu)** avec invalidation logique **TMS en $O(k)$** (`0` scan global).
- **Échelle réelle sur simple portable (Intel Core Ultra 7, 0 % GPU) :** `4,42 M` nœuds / `8,85 M` arêtes dans `958 Mo`, ouverture `mmap` en `~10 ms`, débit soutenu **`34 430 QPS`**, plafond mesuré HWiNFO64 **`0,58 mJ / requête`** (`iGPU = 0,014 W`).
- **Preuve de concept sans risque en 30 secondes :** je peux vous transmettre directement notre **Graine portable open-source (`alix_seed_v1.zip` — `{seed_info['size_kb']} Ko` de Python pur, `0` dépendance, SHA-256 `{seed_info['sha256'][:16]}...`)** pour que vous testiez le moteur localement sur vos propres données avant tout engagement.

Si vous cherchez à réduire vos coûts d'inférence ou à bâtir une mémoire structurée 100 % locale et auditable, je serais ravi d'en discuter et de vous faire une démo technique courte.

— **Christian Duguay**  
*Architecture Cognitive Souveraine — ALIX / VERALUME*
"""


def run_veille_contrats(queries: List[str] | None = None, max_per_query: int = 2) -> Dict[str, Any]:
    t0 = time.perf_counter()
    OPP_DIR.mkdir(parents=True, exist_ok=True)
    seed_info = export_seed(THIS_DIR)
    queries = queries or DEFAULT_KEYWORDS

    pistes: List[Dict[str, Any]] = []
    errors: List[str] = []
    for q in queries:
        try:
            pistes.extend(scan_github_open_needs(q, max_results=max_per_query))
        except Exception as e:
            errors.append(f"{q}: {e}")

    # Dédupliquer par URL et trier par score d'adéquation
    seen_urls = set()
    unique: List[Dict[str, Any]] = []
    for p in pistes:
        if p["url"] and p["url"] not in seen_urls:
            seen_urls.add(p["url"])
            p["fit"] = score_fit(p)
            unique.append(p)
    unique.sort(key=lambda x: -x["fit"])

    generated_files: List[str] = []
    cerveau = AlixCerveauV4(THIS_DIR)
    try:
        for opp in unique[:5]:
            fn = f"Proposition_{_slug(opp['titre'])}.md"
            fp = OPP_DIR / fn
            fp.write_text(render_proposal_md(opp, seed_info, opp["fit"]), encoding="utf-8")
            generated_files.append(str(fp))
            # Graver la piste dans shard_05 (Tier 2)
            node = f"Piste_Contrat_{_slug(opp['titre'])}"
            cerveau.learn_fact_live(node, REL_PART_OF, "Veille_Contrats_Alix", weight=0.90)
            cerveau.learn_fact_live(node, REL_IMPLIQUE, "Proposition_Alix_Seed", weight=0.92)
    finally:
        cerveau.close()

    index_path = OPP_DIR / "00_INDEX_OPPORTUNITES.json"
    summary = {
        "horodatage": time.strftime("%Y-%m-%d %H:%M:%S"),
        "status": "VEILLE_OK" if unique else "HORS_LIGNE_OU_VIDE",
        "pistes_trouvees": len(unique),
        "propositions_generees": len(generated_files),
        "fichiers": generated_files,
        "top_pistes": [{"titre": u["titre"], "fit": u["fit"], "url": u["url"]} for u in unique[:5]],
        "errors": errors,
        "seed_kb": seed_info["size_kb"],
        "elapsed_ms": round((time.perf_counter() - t0) * 1e3, 2),
        "tokens_used": 0,
    }
    index_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    return summary


if __name__ == "__main__":
    print(json.dumps(run_veille_contrats(), indent=2, ensure_ascii=False))
