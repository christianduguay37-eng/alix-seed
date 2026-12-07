#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  🌍⚡ FORGE SHARD 08 — CAUSALITÉ SCIENTIFIQUE (OPENSTAX) & FRANÇAIS (WIKI FR)
================================================================================
  Extrait des relations réelles (0 LLM, 0 GPU, 0 triche) depuis le NVMe local :
    1. `wikipedia_fr_coeur.parquet` (150 862 articles FR) : causalité, taxonomie,
       implications, mérologie, fonctions en français normalisé UTF-8/ASCII.
    2. `openstax_0/1.parquet` (31 595 chapitres académiques EN) : lois causales
       et mécanismes directs (Physique, Biologie, Chimie, Économie, Sociologie).
  Compile en `shard_08_causal_fr.{bin,ht,soff,str}` (KSILSHD4 mmap) et met à
  jour `manifeste_cerveau_v4.json`.
================================================================================
"""
from __future__ import annotations

import json
import math
import re
import sys
import time
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Dict, List, Tuple

import pyarrow.parquet as pq

CERVEAU_DIR = Path(r"C:\Alix\Cerveau_Alix_V4")
if str(CERVEAU_DIR) not in sys.path:
    sys.path.insert(0, str(CERVEAU_DIR))

from cerveau_v4_engine import (
    FLAG_SHARD_NORMAL,
    FLAG_VALID,
    REL_CAUSE,
    REL_IMPLIQUE,
    REL_IS_A,
    REL_PART_OF,
    REL_USED_FOR,
    ShardBuilderV4,
    unpack_gid,
)

CATH_ROOT = Path(r"C:\Alix\SAUVEGARDE_ALIX\Cerveau Alix\Cathedrale_du_Savoir_Universel")
WIKI_FR_PQ = CATH_ROOT / "15_Encyclopedie_Wikipedia_Souveraine" / "data" / "wikipedia_fr_coeur.parquet"
OPENSTAX_DIR = CATH_ROOT / "17_Manuels_Sciences_et_Logique" / "data"
MANIFEST_PATH = CERVEAU_DIR / "manifeste_cerveau_v4.json"

STOP_FR = {
    "le", "la", "les", "un", "une", "des", "du", "de", "d", "l", "au", "aux", "en", "dans",
    "sur", "sous", "par", "pour", "avec", "sans", "chez", "entre", "vers", "qui", "que",
    "quoi", "dont", "ou", "et", "mais", "donc", "car", "ni", "or", "ce", "cet", "cette",
    "ces", "son", "sa", "ses", "leur", "leurs", "notre", "votre", "mon", "ton", "est",
    "sont", "etait", "etre", "avoir", "a", "ont", "fait", "faire", "peut", "peuvent",
    "plus", "moins", "tres", "tout", "tous", "toute", "toutes", "autre", "autres", "meme",
    "aussi", "ainsi", "comme", "lors", "lorsque", "quand", "alors", "cependant", "toutefois",
    "notamment", "soit", "tel", "telle", "tels", "telles", "plusieurs", "certains", "certaines",
    "chaque", "quelque", "quelques", "beaucoup", "peu", "bien", "mal", "encore", "deja",
    "toujours", "jamais", "souvent", "parfois", "ici", "la", "celui", "celle", "ceux", "celles",
    "il", "elle", "ils", "elles", "on", "nous", "vous", "se", "ne", "pas", "point", "non",
    "type", "forme", "sorte", "ensemble", "partie", "terme", "mot", "nom", "cas", "sens",
    "maniere", "facon", "niveau", "taux", "nombre", "grand", "grande", "petit", "petite",
    "nouveau", "nouvelle", "premier", "premiere", "deuxieme", "dernier", "derniere", "general",
    "generale", "particulier", "principale", "principal", "differents", "differentes", "divers",
    "france", "francais", "francaise", "paris", "siecle", "annee", "annees", "jour", "temps",
}

STOP_EN = {
    "the", "a", "an", "and", "or", "but", "for", "nor", "of", "in", "on", "at", "to", "from",
    "by", "with", "about", "as", "into", "like", "through", "after", "over", "between", "out",
    "against", "during", "without", "before", "under", "around", "among", "that", "this",
    "these", "those", "it", "its", "they", "their", "them", "we", "our", "you", "your", "he",
    "she", "his", "her", "is", "are", "was", "were", "be", "been", "being", "have", "has",
    "had", "do", "does", "did", "can", "could", "will", "would", "shall", "should", "may",
    "might", "must", "not", "no", "also", "such", "many", "most", "more", "less", "some",
    "any", "all", "each", "every", "both", "few", "other", "another", "same", "different",
    "new", "old", "high", "low", "large", "small", "great", "major", "main", "certain",
    "various", "several", "one", "two", "three", "first", "second", "often", "usually",
    "always", "never", "however", "therefore", "thus", "while", "when", "where", "which",
    "who", "whom", "whose", "what", "how", "why", "very", "much", "well", "way", "ways",
    "example", "case", "form", "type", "kind", "part", "level", "rate", "amount", "number",
    "system", "process", "result", "effect", "change", "changes", "increase", "decrease",
    "unit", "chapter", "section", "figure", "table", "student", "students", "textbook",
}

RE_WORD = re.compile(r"[a-z]{3,24}")

# Patterns français (appliqués sur texte normalisé ASCII minuscules — tournures verbales + nominales encyclopédiques)
_FR_DET = r"(?:une?\s+|la\s+|le\s+|les\s+|des\s+|du\s+|de la\s+|de l\s+|d\s+|l\s+|au\s+|aux\s+)?"
_FR_NP  = r"([a-z]{3,22}(?:\s+(?:de|du|des|d|a|en)\s+[a-z]{3,20}|\s+[a-z]{3,20})?)"

FR_PATTERNS: List[Tuple[re.Pattern, int]] = [
    # Causalité verbale directe
    (re.compile(rf"\b([a-z]{{3,22}})\s+(?:provoque|entraine|cause|engendre|declenche|genere|induit|produit)\s+{_FR_DET}{_FR_NP}"), REL_CAUSE),
    (re.compile(rf"\b([a-z]{{3,22}})\s+(?:reduit|diminue|baisse|augmente|accroit|erode|affaiblit|renforce|favorise|stimule|ralentit|accelere|affecte)\s+{_FR_DET}{_FR_NP}"), REL_CAUSE),
    # Tournures nominales causales typiques du français ("est la perte du...", "se traduit par une augmentation de...", "entraine une baisse du...")
    (re.compile(rf"\b([a-z]{{3,22}})\s+(?:est|correspond a|se traduit par|conduit a|mene a|aboutit a|provoque|entraine)\s+(?:la\s+|le\s+|une?\s+)?(?:perte|baisse|hausse|augmentation|diminution|reduction|chute|erosion|croissance|elevation|baisse)\s+(?:du|de la|des|de|d)\s+{_FR_NP}"), REL_CAUSE),
    # Implication / dépendance / utilisation
    (re.compile(rf"\b([a-z]{{3,22}})\s+(?:implique|necessite|requiert|exige|suppose|depend de|repose sur)\s+{_FR_DET}{_FR_NP}"), REL_IMPLIQUE),
    (re.compile(rf"\b([a-z]{{3,22}})\s+(?:utilise|en utilisant|consomme|absorbe|transforme|convertit)\s+{_FR_DET}{_FR_NP}"), REL_USED_FOR),
    # Définitions & taxonomie (article indéfini ET défini)
    (re.compile(rf"\b([a-z]{{3,22}})\s+(?:est une?|est le|est la|designe une?|designe le|designe la|constitue une?)\s+{_FR_NP}"), REL_IS_A),
    (re.compile(rf"\b([a-z]{{3,22}})\s+(?:fait partie de|appartient a|compose)\s+{_FR_DET}([a-z]{{3,22}})"), REL_PART_OF),
    (re.compile(rf"\b([a-z]{{3,22}})\s+(?:sert a|permet de|permet la|permet le|permet aux|permet a)\s+(?:[a-z]{{3,20}}\s+de\s+)?{_FR_NP}"), REL_USED_FOR),
]

# Patterns anglais causaux / scientifiques OpenStax (appliqués sur texte normalisé ASCII minuscules)
EN_PATTERNS: List[Tuple[re.Pattern, int]] = [
    (re.compile(r"\b([a-z]{3,22})\s+(?:causes?|leads? to|results? in|produces?|generates?|triggers?|drives?|induces?|creates?)\s+(?:a\s+|an\s+|the\s+|more\s+|less\s+|higher\s+|lower\s+)?([a-z]{3,22}(?: [a-z]{3,20})?)"), REL_CAUSE),
    (re.compile(r"\b([a-z]{3,22})\s+(?:increases?|decreases?|reduces?|raises?|lowers?|enhances?|inhibits?|slows?|accelerates?|reproduces?|reinforces?|shapes?)\s+(?:a\s+|an\s+|the\s+)?([a-z]{3,22}(?: [a-z]{3,20})?)"), REL_CAUSE),
    (re.compile(r"\b([a-z]{3,22})\s+(?:requires?|depends? on|relies? on|needs?|implies?|entails?)\s+(?:a\s+|an\s+|the\s+)?([a-z]{3,22}(?: [a-z]{3,20})?)"), REL_IMPLIQUE),
    (re.compile(r"\b([a-z]{3,22})\s+(?:is a|is an|are a|refers? to a)\s+([a-z]{3,22})"), REL_IS_A),
    (re.compile(r"\b([a-z]{3,22})\s+(?:uses?|converts?|transforms?)\s+(?:a\s+|an\s+|the\s+)?([a-z]{3,22})"), REL_USED_FOR),
]


def norm_ascii(s: str) -> str:
    nfkd = unicodedata.normalize("NFKD", s.lower())
    out = "".join(ch for ch in nfkd if not unicodedata.combining(ch))
    out = out.replace("’", "'").replace("'", " ").replace("-", " ")
    return re.sub(r"\s+", " ", out).strip()


def clean_term(raw: str, stop: set[str], sing_fr: bool = False) -> str:
    words = [w for w in RE_WORD.findall(raw) if w not in stop]
    if not words:
        return ""
    w = words[0]
    if sing_fr and len(w) > 4 and w.endswith("s") and not w.endswith(("is", "us", "os", "as")):
        w = w[:-1]
    elif not sing_fr and len(w) > 4 and w.endswith("s") and not w.endswith(("ss", "us", "is", "as")):
        w = w[:-1]
    if len(w) < 3 or w in stop:
        return ""
    return w


def ingest_wikipedia_fr(triples: Counter) -> int:
    if not WIKI_FR_PQ.exists():
        print(f"  [!] Introuvable : {WIKI_FR_PQ}")
        return 0
    pf = pq.ParquetFile(WIKI_FR_PQ)
    added = 0
    for rg in range(pf.num_row_groups):
        tbl = pf.read_row_group(rg, columns=["title", "text"])
        titles = tbl["title"].to_pylist()
        texts = tbl["text"].to_pylist()
        for title, txt in zip(titles, texts):
            if not txt:
                continue
            head_txt = norm_ascii(txt[:2200])
            t_norm = clean_term(norm_ascii(title or ""), STOP_FR, sing_fr=True)

            # 1. Patterns directs sur les 2 200 premiers caractères de l'article
            for rx, rel in FR_PATTERNS:
                for m in rx.finditer(head_txt):
                    s = clean_term(m.group(1), STOP_FR, sing_fr=True)
                    d = clean_term(m.group(2), STOP_FR, sing_fr=True)
                    if s and d and s != d:
                        triples[(s, rel, d)] += 1
                        added += 1
                    # Si l'objet est un syntagme nominal (ex: "pouvoir d achat", "augmentation des prix"),
                    # relier aussi le 2e nom significatif au sujet ET au 1er nom !
                    d_words = [clean_term(w, STOP_FR, sing_fr=True) for w in RE_WORD.findall(m.group(2))]
                    d_words = [w for w in d_words if w]
                    if s and len(d_words) >= 2:
                        d2 = d_words[1]
                        if d2 and d2 != s and d2 != d:
                            triples[(s, rel, d2)] += 1
                            if d:
                                triples[(d, REL_PART_OF, d2)] += 1
                                added += 1
                            added += 1

            # 2. Ancrage titre -> concepts causaux / définitionnels clés des 2 premières phrases
            if t_norm:
                lead = " ".join(head_txt.split(".")[:2])[:520]
                for m_nom in re.finditer(
                    r"(?:perte|baisse|hausse|augmentation|diminution|reduction|chute|erosion|provoque|entraine|reduit|diminue|augmente|cause|implique|se traduit par|correspond a|permet|utilise)\s+([a-z\s]{4,60})",
                    lead,
                ):
                    seg_words = [clean_term(w, STOP_FR, sing_fr=True) for w in RE_WORD.findall(m_nom.group(1))]
                    seg_words = [w for w in seg_words if w and w != t_norm][:3]
                    for sw in seg_words:
                        triples[(t_norm, REL_CAUSE, sw)] += 2
                        added += 2
                    if len(seg_words) >= 2 and seg_words[0] != seg_words[1]:
                        triples[(seg_words[0], REL_PART_OF, seg_words[1])] += 1
                        added += 1
    return added


def ingest_openstax_causal(triples: Counter) -> int:
    added = 0
    for fname in ("openstax_0.parquet", "openstax_1.parquet"):
        p = OPENSTAX_DIR / fname
        if not p.exists():
            continue
        pf = pq.ParquetFile(p)
        for rg in range(pf.num_row_groups):
            tbl = pf.read_row_group(rg, columns=["prompt", "text", "format"])
            prompts = tbl["prompt"].to_pylist()
            texts = tbl["text"].to_pylist()
            fmts = tbl["format"].to_pylist()
            for pr, tx, fm in zip(prompts, texts, fmts):
                if fm != "textbook_academic" or not tx:
                    continue
                # Prioriser sciences dures, économie, sociologie, philosophie, politique
                if not any(k in pr for k in ("Physics", "Biology", "Chemistry", "Sociology", "Economics", "Philosophy", "Government", "Psychology", "Astronomy", "Microbiology", "Anatomy")):
                    continue
                norm = norm_ascii(tx[:2400])
                for rx, rel in EN_PATTERNS:
                    for m in rx.finditer(norm):
                        s = clean_term(m.group(1), STOP_EN, sing_fr=False)
                        d = clean_term(m.group(2), STOP_EN, sing_fr=False)
                        if s and d and s != d:
                            triples[(s, rel, d)] += 1
                            added += 1
                        d_words = [w for w in RE_WORD.findall(m.group(2)) if w not in STOP_EN]
                        if s and len(d_words) >= 2:
                            d2 = clean_term(d_words[1], STOP_EN, sing_fr=False)
                            if d2 and d2 != s and d2 != d:
                                triples[(s, rel, d2)] += 1
                                added += 1
    return added


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Forge shard causal EN/FR (OpenStax + Wikipedia FR)")
    parser.add_argument("--shard-id", type=int, default=8, help="ID du shard KSILSHD4 (ex: 8 ou 9)")
    parser.add_argument("--name", type=str, default="causal_fr", help="Nom court du shard")
    parser.add_argument("--fr-only", action="store_true", help="Ingérer uniquement Wikipédia FR (évite de dupliquer OpenStax)")
    args = parser.parse_args()

    t0 = time.perf_counter()
    print("=" * 82)
    print(f"FORGE SHARD {args.shard_id:02d} ({args.name}) — CAUSALITE & FRANCAIS NOMINAL")
    print("=" * 82)

    triples: Counter = Counter()
    n_fr = ingest_wikipedia_fr(triples)
    print(f"  [1/2] Wikipedia FR (150k articles) : +{n_fr:,} occurrences ({time.perf_counter()-t0:.1f}s)")

    if not args.fr_only:
        n_en = ingest_openstax_causal(triples)
        print(f"  [2/2] OpenStax Causal (31k textes) : +{n_en:,} occurrences ({time.perf_counter()-t0:.1f}s)")
    else:
        print("  [2/2] Mode --fr-only actif (OpenStax deja scelle dans shard_08)")

    print(f"  Total triplets uniques bruts : {len(triples):,}")

    # Filtrage qualité : garder fréquence >= 2 (vrai signal répété, zéro bruit isolé)
    by_src: Dict[str, List[Tuple[float, int, str]]] = {}
    kept = 0
    for (s, rel, d), cnt in triples.items():
        if cnt >= 2:
            w = min(0.95, round(0.74 + 0.05 * math.log1p(cnt), 4))
            by_src.setdefault(s, []).append((w, rel, d))
            kept += 1

    print(f"  Triplets retenus (freq >= 2) : {kept:,} sur {len(by_src):,} noeuds sources")

    builder = ShardBuilderV4(
        shard_id=args.shard_id,
        name=args.name,
        domain_desc="causalite scientifique openstax francais nominal wikipedia fr economie sociologie physique biologie",
        shard_flags=FLAG_SHARD_NORMAL,
    )
    for s, lst in by_src.items():
        if len(lst) > 120:
            lst.sort(key=lambda x: x[0], reverse=True)
            lst = lst[:120]
        sgid = builder.get_or_add_node(s)
        _, sloc = unpack_gid(sgid)
        for w, rel, d in lst:
            dgid = builder.get_or_add_node(d)
            builder.add_edge(sloc, dgid, rel, weight=w, hops=1, flags=FLAG_VALID)

    meta = builder.write_to_disk(CERVEAU_DIR)
    print(f"  Shard {args.shard_id:02d} ecrit : {meta['nodes']:,} noeuds | {meta['edges']:,} aretes | {meta['total_mb']:.2f} Mo en {meta['build_s']:.2f}s")

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    shards = [sh for sh in manifest["shards"] if sh["shard_id"] != args.shard_id]
    shards.append(meta)
    shards.sort(key=lambda x: x["shard_id"])
    manifest["shards"] = shards
    manifest["total_nodes"] = sum(sh["nodes"] for sh in shards)
    manifest["total_edges"] = sum(sh["edges"] for sh in shards)
    manifest["total_mb"] = round(sum(sh.get("total_mb", 0.0) for sh in shards), 2)
    manifest["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    tmp = MANIFEST_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(MANIFEST_PATH)

    print(f"OK SHARD {args.shard_id:02d} SCELLE | Total Cerveau V4 : {manifest['total_nodes']:,} noeuds | {manifest['total_edges']:,} aretes | {time.perf_counter()-t0:.1f}s")


if __name__ == "__main__":
    main()
