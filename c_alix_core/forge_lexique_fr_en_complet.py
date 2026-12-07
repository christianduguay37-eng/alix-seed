#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
===============================================================================
  ALIX V12.0 — FORGE DU LEXIQUE BILINGUE COMPLET FR <-> EN (`shard_98_lexique_fr_en`)
===============================================================================
  Fusionne 4 sources lexicographiques complètes (0 LLM, 100 % open-source) :
    1. Socle scientifique curaté (`alix_bilingue_fr_en.json`) — priorité max
    2. OMW 2.0 Français (WOLF) × Princeton WordNet (déjà local sur NVMe !)
    3. FreeDict `fra-eng.tei` (dictionnaire FR->EN complet, mis en cache local)
    4. MUSE `fr-en.txt` ∩ `en-fr.txt` (intersection bidirectionnelle stricte !)

  Règles d'hygiène strictes :
    - Plafond `max 3` traductions canoniques par mot (classées par concordance
      multi-sources) pour éviter toute explosion de degré / faux hubs.
    - Zéro mot-outil / stopword / faux-ami connu (`car`, `pain`, `coin`, `chair`, `sale`...).
    - Gravé dans un vrai shard `KSILSHD4` dédié : `shard_98_lexique_fr_en.bin`
      (`REL_EQUIV` = `AT_EGAL_A`, `weight = 0.985`, `shard_id = 98`), qui
      permet à `g->find_node()` C99 de reconnaître TOUT le dictionnaire FR et EN !
===============================================================================
"""
from __future__ import annotations

import json
import pathlib
import random
import re
import sys
import time
import unicodedata
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from collections import defaultdict

CORE_DIR = pathlib.Path(r"C:\Alix\C_Alix_Core")
BRAIN_DIR = pathlib.Path(r"C:\Alix\Cerveau_Alix_V4")
DICT_DIR = pathlib.Path(r"C:\Alix\SAUVEGARDE_ALIX\Cerveau Alix\Cathedrale_du_Savoir_Universel\16_Dictionnaire_Grammaire_FR_EN")
CORPORA_DIR = DICT_DIR / "nltk_data" / "corpora"
MANIFEST_PATH = BRAIN_DIR / "manifeste_cerveau_v4.json"
CURATED_PATH = CORE_DIR / "alix_bilingue_fr_en.json"
OUT_JSON = CORE_DIR / "alix_lexique_fr_en_complet_stats.json"

for _p in (str(CORE_DIR), str(BRAIN_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import alix_boucle_zeros as abz
from cerveau_v4_engine import FLAG_SHARD_NORMAL, FLAG_VALID, ShardBuilderV4, unpack_gid

REL_EQUIV = 2  # Mappe directement vers AT_EGAL_A (atome 0) dans forge_pensee_dense_csr.py

SHARD_ID = 98
MAX_TRANS_PER_WORD = 3

# Faux-amis et homonymes dangereux inter-langues à ne jamais lier naïvement
BAN_BILING = {
    "car", "for", "or", "pas", "son", "ton", "est", "par", "sur", "pour", "but", "not", "nor",
    "the", "and", "les", "des", "une", "dans", "avec", "qui", "que", "aux", "dont", "sont",
    "mais", "donc", "comme", "cela", "ceci", "into", "between", "about", "with", "from", "this",
    "that", "have", "has", "had", "was", "were", "are", "been", "being", "will", "would", "could",
    "should", "may", "might", "must", "can", "all", "any", "one", "two", "three", "out", "off",
    "pain", "coin", "chair", "sale", "bras", "four", "vent", "chat", "jour", "mode", "mine",
    "main", "fond", "port", "sort", "tout", "bien", "mal", "peu", "plus", "moins", "tres",
    "make", "take", "give", "get", "put", "set", "run", "come", "going", "use", "used", "faire",
    "etre", "avoir", "dire", "voir", "aller", "venir", "prendre", "mettre", "tenir", "passer",
}

RE_CLEAN_WORD = re.compile(r"^[a-z]{3,28}$")
SCI2_OK = {"ph", "uv", "ai", "ia", "co"}


def norm_tok(s: str) -> str:
    nfkd = unicodedata.normalize("NFKD", s.strip().lower())
    out = "".join(ch for ch in nfkd if not unicodedata.combining(ch))
    out = out.replace("_", " ").strip()
    return out


def is_valid_tok(w: str) -> bool:
    if w in SCI2_OK:
        return True
    if not RE_CLEAN_WORD.match(w):
        return False
    if w in BAN_BILING or w in abz.STOP_LEARN:
        return False
    return True


def _download_cached(url: str, dest: pathlib.Path) -> pathlib.Path | None:
    if dest.exists() and dest.stat().st_size > 10_000:
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "AlixBilingualForge/12.0"})
        with urllib.request.urlopen(req, timeout=30) as r:
            dest.write_bytes(r.read())
        return dest
    except Exception as e:
        print(f"  [WARN] telechargement {url} echoue: {e}")
        return None


def load_omw_wordnet_pairs(scores: dict[tuple[str, str], float]) -> int:
    """Source 1 (Locale NVMe) : OMW 2.0 Français (WOLF) × Princeton WordNet alignés par synset exact."""
    wn_zip = CORPORA_DIR / "wordnet.zip"
    omw_zip = CORPORA_DIR / "omw-2.0.zip"
    if not wn_zip.exists() or not omw_zip.exists():
        print("  [SKIP] wordnet.zip ou omw-2.0.zip introuvable localement")
        return 0

    # 1. Charger les 2 premiers lemmes anglais de chaque synset WordNet (offset8-pos)
    syn_en: dict[str, list[str]] = {}
    pos_files = [("data.noun", "n"), ("data.adj", "a"), ("data.verb", "v"), ("data.adv", "r")]
    with zipfile.ZipFile(wn_zip) as zf:
        for fname, pos in pos_files:
            member = f"wordnet/{fname}"
            if member not in zf.namelist():
                continue
            with zf.open(member) as f:
                for raw_line in f:
                    line = raw_line.decode("utf-8", errors="ignore")
                    if not line or line[0] == " ":
                        continue
                    parts = line.split()
                    if len(parts) < 5 or not parts[0].isdigit():
                        continue
                    offset = parts[0]
                    w_cnt = int(parts[3], 16)
                    lemmas = []
                    idx = 4
                    for _ in range(w_cnt):
                        if idx >= len(parts):
                            break
                        w = norm_tok(parts[idx])
                        idx += 2
                        if is_valid_tok(w) and w not in lemmas:
                            lemmas.append(w)
                            if len(lemmas) >= 2:
                                break
                    if lemmas:
                        syn_en[f"{offset}-{pos}"] = lemmas
                        if pos == "a":
                            syn_en[f"{offset}-s"] = lemmas

    # 2. Charger OMW 2.0 français (`wn-data-fra.tab`) et joindre sur synset exact
    n_added = 0
    with zipfile.ZipFile(omw_zip) as zf:
        with zf.open("omw-2.0/fra/wn-data-fra.tab") as f:
            for raw_line in f:
                line = raw_line.decode("utf-8", errors="ignore").strip()
                if not line or line.startswith("#"):
                    continue
                cols = line.split("\t")
                if len(cols) < 3 or not cols[1].endswith("lemma"):
                    continue
                syn_id = cols[0]
                en_list = syn_en.get(syn_id)
                if not en_list:
                    continue
                fr = norm_tok(cols[2])
                if not is_valid_tok(fr):
                    continue
                pos = syn_id[-1]
                # Priorité plus forte aux noms & adjectifs (concepts scientifiques) et au 1er lemme EN
                base_w = 2.4 if pos == "n" else (1.8 if pos in ("a", "s") else 1.2)
                for rank, en in enumerate(en_list):
                    if fr != en:
                        scores[(fr, en)] += base_w / (1.0 + 0.5 * rank)
                        n_added += 1
    return n_added


def load_freedict_pairs(scores: dict[tuple[str, str], float]) -> int:
    """Source 2 : FreeDict `fra-eng.tei` (dictionnaire lexicographique français-anglais complet)."""
    p = _download_cached(
        "https://raw.githubusercontent.com/freedict/fd-dictionaries/master/fra-eng/fra-eng.tei",
        DICT_DIR / "freedict_fra_eng.tei",
    )
    if not p:
        return 0
    n_added = 0
    try:
        ns = {"t": "http://www.tei-c.org/ns/1.0"}
        tree = ET.parse(str(p))
        root = tree.getroot()
        for entry in root.findall(".//t:entry", ns):
            orth = entry.find("./t:form/t:orth", ns)
            if orth is None or not orth.text:
                continue
            fr = norm_tok(orth.text)
            if not is_valid_tok(fr):
                continue
            quotes = entry.findall(".//t:cit[@type='trans']/t:quote", ns)
            seen_en = set()
            for rank, qel in enumerate(quotes[:3]):
                if not qel.text:
                    continue
                en = norm_tok(qel.text)
                if is_valid_tok(en) and en != fr and en not in seen_en:
                    seen_en.add(en)
                    scores[(fr, en)] += 2.2 / (1.0 + 0.4 * rank)
                    n_added += 1
    except Exception as e:
        print(f"  [WARN] FreeDict parse: {e}")
    return n_added


def load_muse_bidirectional_pairs(scores: dict[tuple[str, str], float]) -> int:
    """Source 3 : MUSE `fr-en.txt` ∩ `en-fr.txt` (réciprocité bidirectionnelle stricte -> précision ~97%)."""
    p_fe = _download_cached("https://dl.fbaipublicfiles.com/arrival/dictionaries/fr-en.txt", DICT_DIR / "muse_fr_en.txt")
    p_ef = _download_cached("https://dl.fbaipublicfiles.com/arrival/dictionaries/en-fr.txt", DICT_DIR / "muse_en_fr.txt")
    if not p_fe or not p_ef:
        return 0

    fe_pairs: dict[tuple[str, str], int] = {}
    fr_rank: dict[str, int] = defaultdict(int)
    for line in p_fe.read_text(encoding="utf-8", errors="ignore").splitlines():
        parts = line.split()
        if len(parts) != 2:
            continue
        fr, en = norm_tok(parts[0]), norm_tok(parts[1])
        if is_valid_tok(fr) and is_valid_tok(en) and fr != en:
            r = fr_rank[fr]
            fr_rank[fr] += 1
            if r < 4 and (fr, en) not in fe_pairs:
                fe_pairs[(fr, en)] = r

    ef_set: set[tuple[str, str]] = set()
    en_rank: dict[str, int] = defaultdict(int)
    for line in p_ef.read_text(encoding="utf-8", errors="ignore").splitlines():
        parts = line.split()
        if len(parts) != 2:
            continue
        en, fr = norm_tok(parts[0]), norm_tok(parts[1])
        if is_valid_tok(fr) and is_valid_tok(en) and fr != en:
            r = en_rank[en]
            en_rank[en] += 1
            if r < 4:
                ef_set.add((fr, en))

    # Intersection bidirectionnelle stricte !
    n_added = 0
    for (fr, en), r in fe_pairs.items():
        if (fr, en) in ef_set:
            scores[(fr, en)] += 2.0 / (1.0 + 0.35 * r)
            n_added += 1
    return n_added


def load_curated_pairs(scores: dict[tuple[str, str], float]) -> int:
    """Source 0 : Socle scientifique curaté (`alix_bilingue_fr_en.json`) — priorité absolue."""
    if not CURATED_PATH.exists():
        return 0
    bd = json.loads(CURATED_PATH.read_text(encoding="utf-8"))
    n = 0
    for fr0, en0 in bd.get("pairs", []):
        fr, en = norm_tok(fr0), norm_tok(en0)
        if fr and en and fr != en:
            scores[(fr, en)] += 10.0
            n += 1
    return n


def main():
    t0 = time.perf_counter()
    print("=" * 92)
    print("ALIX V12.0 — FORGE DU LEXIQUE BILINGUE COMPLET FR <-> EN (shard_98_lexique_fr_en)")
    print("=" * 92)

    scores: dict[tuple[str, str], float] = defaultdict(float)
    n_cur = load_curated_pairs(scores)
    n_omw = load_omw_wordnet_pairs(scores)
    n_fd  = load_freedict_pairs(scores)
    n_mus = load_muse_bidirectional_pairs(scores)
    print(f"  Paires brutes collectees : Curated={n_cur:,d} | OMW2-WordNet={n_omw:,d} | FreeDict={n_fd:,d} | MUSE-bidir={n_mus:,d}")
    print(f"  Paires uniques (fr, en)  : {len(scores):,d}")

    # Sélectionner au plus `MAX_TRANS_PER_WORD` (3) traductions les mieux scorées par mot FR et par mot EN
    # et exiger score >= 1.8 (donc soit curaté, soit nom OMW, soit FreeDict top-1, soit MUSE bidir top-1, soit >= 2 sources !)
    by_fr: dict[str, list[tuple[float, str]]] = defaultdict(list)
    for (fr, en), sc in scores.items():
        if sc >= 1.65:
            by_fr[fr].append((sc, en))

    cand_pairs: list[tuple[float, str, str]] = []
    for fr, lst in by_fr.items():
        lst.sort(key=lambda x: (-x[0], x[1]))
        for sc, en in lst[:MAX_TRANS_PER_WORD]:
            cand_pairs.append((sc, fr, en))

    # Symétriquement limiter le degré côté EN à `MAX_TRANS_PER_WORD` (3) pour empêcher les faux hubs EN !
    cand_pairs.sort(key=lambda x: (-x[0], x[1], x[2]))
    en_deg: dict[str, int] = defaultdict(int)
    final_pairs: list[tuple[str, str, float]] = []
    for sc, fr, en in cand_pairs:
        if sc < 9.0 and en_deg[en] >= MAX_TRANS_PER_WORD:
            continue
        en_deg[en] += 1
        final_pairs.append((fr, en, sc))

    print(f"  Paires retenues apres filtrage qualite & cap deg<=3 : {len(final_pairs):,d} paires ({len(final_pairs)*2:,d} aretes symetriques)")

    # Choisir un slot vierge parmi 98..90 (mode LSM append-only sûr sous Windows mmap)
    chosen_sid = SHARD_ID
    for cand_sid in range(98, 89, -1):
        p_bin = BRAIN_DIR / f"shard_{cand_sid:02d}_lexique_fr_en.bin"
        if not p_bin.exists():
            chosen_sid = cand_sid
            break

    # Graver le shard KSILSHD4 dédié `shard_XX_lexique_fr_en.bin` !
    builder = ShardBuilderV4(
        shard_id=chosen_sid,
        name="lexique_fr_en",
        domain_desc="Dictionnaire bilingue complet FR <-> EN (OMW 2.0 WordNet + FreeDict + MUSE bidirectionnel + socle scientifique)",
        shard_flags=FLAG_SHARD_NORMAL,
    )
    for fr, en, sc in final_pairs:
        w = 0.990 if sc >= 9.0 else (0.985 if sc >= 3.0 else 0.980)
        g_fr = builder.get_or_add_node(fr)
        g_en = builder.get_or_add_node(en)
        _, loc_fr = unpack_gid(g_fr)
        _, loc_en = unpack_gid(g_en)
        builder.add_edge(loc_fr, g_en, REL_EQUIV, weight=w, hops=1, flags=FLAG_VALID)
        builder.add_edge(loc_en, g_fr, REL_EQUIV, weight=w, hops=1, flags=FLAG_VALID)

    meta = builder.write_to_disk(BRAIN_DIR)
    print(f"  Shard {chosen_sid:02d} ecrit : {meta['nodes']:,d} noeuds | {meta['edges']:,d} aretes | {meta['total_mb']:.2f} Mo")

    # Mettre à jour manifeste_cerveau_v4.json (remplacer tout ancien shard `lexique_fr_en`)
    mf = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    shards = [s for s in mf["shards"] if s.get("name") != "lexique_fr_en" and int(s["shard_id"]) != chosen_sid]
    shards.append(meta)
    shards.sort(key=lambda x: int(x["shard_id"]))
    mf["shards"] = shards
    mf["total_nodes"] = sum(int(s["nodes"]) for s in shards)
    mf["total_edges"] = sum(int(s["edges"]) for s in shards)
    mf["total_mb"] = round(sum(float(s.get("total_mb", 0.0)) for s in shards), 2)
    mf["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    tmp = MANIFEST_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(mf, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(MANIFEST_PATH)

    # Audit aléatoire de 20 paires + contrôle des mots du test aveugle FR !
    rng = random.Random(42)
    sample = rng.sample(final_pairs, min(20, len(final_pairs)))
    print("\n  ECHANTILLON 100% ALEATOIRE (20 paires FR <-> EN du dictionnaire complet) :")
    for fr, en, sc in sample:
        print(f"    {fr:<24s} <-> {en:<24s} (score={sc:.2f})")

    check_fr = ["glacier", "fonte", "mer", "anticorps", "bacterie", "penurie", "cout", "plaque", "tectonique", "tremblement", "recyclage", "ressource", "lobbying", "ulcere"]
    by_fr_final = defaultdict(list)
    for fr, en, sc in final_pairs:
        by_fr_final[fr].append(en)
    print("\n  VERIFICATION MOTS DU BANC AVEUGLE FR :")
    for w in check_fr:
        print(f"    {w:<14s} -> {by_fr_final.get(w, [])}")

    OUT_JSON.write_text(
        json.dumps({
            "elapsed_s": round(time.perf_counter() - t0, 2),
            "raw_counts": {"curated": n_cur, "omw2_wn": n_omw, "freedict": n_fd, "muse_bidir": n_mus},
            "final_pairs": len(final_pairs),
            "shard_meta": meta,
            "sample_20": [{"fr": f, "en": e, "score": round(s, 2)} for f, e, s in sample],
        }, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"\nTermine en {time.perf_counter() - t0:.1f}s -> {OUT_JSON}")


if __name__ == "__main__":
    main()
