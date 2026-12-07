#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
===============================================================================
  BOUCLE DISCRET -> CONTINU (`alix_boucle_zeros.py`) — APPRENTISSAGE PAR ERREUR
===============================================================================
  Implémente l'axiome d'atelier : « récompense sur la rectification des erreurs ».
    1. Passe AVANT : sonde `alix_core.dll` sur un lot de questions et relève les
       zéros typés (`ABST_NEANT`, `ABST_COUVERTURE`, `ABST_TYPAGE`, `ABST_TEMOIN`).
    2. Extraction ciblée 100 % réelle (0 LLM, 0 GPU, 0 fait inventé) :
       interroge en C++ RE2 PyArrow les Parquet locaux (`wikipedia_fr_coeur`,
       `openstax_0/1`, `Arxiv_Souverain`) pour extraire les relations attestées
       (`freq >= 2`) entre les ancres manquantes des questions en échec.
    3. Gravure dans `shard_10_appris_zeros` (`KSILSHD4`, Tier 2 appris) +
       reforge unifiée cross-shard d'`alix_think_csr.bin` (`~1,9 s`).
    4. Passe APRÈS : relance les MÊMES questions (dont un témoin absurde
       `Zorblax-999` qui DOIT rester `ABSTENTION 0.000` !) et publie le bilan
       Avant -> Après dans `journal_boucle_zeros.json`.
===============================================================================
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import struct
import subprocess
import sys
import time
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Dict, List, Tuple

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

CORE_DIR = Path(r"C:\Alix\C_Alix_Core")
CERVEAU_DIR = Path(r"C:\Alix\Cerveau_Alix_V4")
for p in (str(CORE_DIR), str(CERVEAU_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from alix_c_bridge import AlixCCoreBridge
from cerveau_v4_engine import (
    FLAG_SHARD_NORMAL,
    FLAG_VALID,
    REL_CAUSE,
    REL_CONTREDIT,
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
ARXIV_DATA_DIR = Path(r"C:\Alix\SAUVEGARDE_ALIX\Cerveau Alix\Arxiv_Souverain\data")
MANIFEST_PATH = CERVEAU_DIR / "manifeste_cerveau_v4.json"
JOURNAL_PATH = CORE_DIR / "journal_boucle_zeros.json"
LEDGER_PATH = CORE_DIR / "appris_zeros_ledger.json"

REL_NAMES = {
    REL_IMPLIQUE: "IMPLIQUE",
    REL_CAUSE: "CAUSE",
    REL_CONTREDIT: "CONTREDIT",
    REL_IS_A: "EST_UN",
    REL_PART_OF: "PART_OF",
    REL_USED_FOR: "SERT_A",
}

RE_CAUSAL_CUE = re.compile(
    r"\b(cause|causes|caused|leads? to|results? in|produces?|reduces?|increases?|decreases?|"
    r"explains?|accounts? for|replaces?|outperforms?|entraine|provoque|reduit|diminue|"
    r"augmente|baisse|hausse|perte|exerce|confere|donne)\b",
    re.I,
)
RE_HEDGE_DOUBLE_NEG = re.compile(
    r"\b("
    r"cannot rule out|can not rule out|cannot exclude|cannot ignore|cannot deny|"
    r"impossible to ignore|impossible to deny|impossible to rule out|impossible to exclude|"
    r"not without effect|not without impact|not without consequence|does not exclude|"
    r"do not exclude|do not rule out|does not rule out|fail to exclude|not unlikely|"
    r"hardly unlikely|no doubt that|undeniable|"
    r"ne peut pas exclure|ne pouvons pas exclure|ne saurait exclure|on ne peut exclure|"
    r"impossible d ignorer|impossible de nier|impossible d exclure|pas sans effet|"
    r"pas sans impact|pas sans consequence|ne remet pas en cause|sans aucun doute|incontestable"
    r")\b",
    re.I,
)

RE_NEG_COUNT = re.compile(
    r"\b(not|never|cannot|impossible|no|neither|nor|without|fail|fails|failed|"
    r"ne|pas|jamais|aucun|aucune|sans|ni|nullement)\b",
    re.I,
)

RE_CONTRAST_CUE = re.compile(
    r"\b("
    r"do not cause|does not cause|did not cause|cannot cause|never cause|not cause|"
    r"no causal link|no link|not linked|no connection|no evidence|no scientific evidence|"
    r"no proof|no effect|not effective|ineffective|does not cure|cannot cure|does not treat|"
    r"cannot treat|fail to treat|fails to treat|failed to treat|ineffective against|"
    r"debunked|disproved|disproven|refuted|unfounded|pseudoscience|conspiracy theory|hoax|"
    r"misinformation|disinformation|false claim|myth|myths|impossible|violates the|cannot exist|"
    r"alternative to|rather than|instead of|versus|\bvs\.?\b|contrary to|contradicts?|challenges?|"
    r"ne cause pas|ne causent pas|ne provoque pas|n entraine pas|ne guerit pas|ne soigne pas|"
    r"ne peut pas|n existe pas|aucune preuve|aucun lien|sans preuve|sans fondement|inefficace|"
    r"mythe|mythes|infox|fausse croyance|desinformation|theorie du complot|viole la|refute|"
    r"dementi|contredit|oppose|contre|contrairement"
    r")\b",
    re.I,
)
RE_IMPL_CUE = re.compile(
    r"\b(requires?|depends? on|relies? on|uses?|based on|implies?|necessite|repose sur|"
    r"depend de|implique|participe|appartient|designe|est une?|est le|est la|relie)\b",
    re.I,
)

FR_HINTS = re.compile(
    r"(\b(pourquoi|comment|quel|quelle|quels|quelles|democratie|citoyen|pouvoir|politique|"
    r"consommation|hausse|prix|reduit|inflation|capitalisme|inegalite|inegalites|sociale|"
    r"sociales|societe|travailleur|liberte|justice|etat|une|des|les|dans|avec|pour|entre)\b|"
    r"[éèêëàâîïôùûç])",
    re.I,
)

# Liste unifiée de mots-outils / verbes légers (miroir de THINK_STOP C99) à ne JAMAIS graver comme concepts !
STOP_LEARN = {
    "the", "and", "for", "that", "with", "from", "this", "are", "was", "were", "have", "has", "had",
    "having", "what", "which", "who", "whom", "whose", "when", "where", "why", "how", "does", "did",
    "done", "doing", "can", "could", "would", "should", "will", "shall", "may", "might", "must",
    "into", "onto", "about", "between", "during", "after", "before", "above", "below", "under", "over",
    "across", "around", "through", "throughout", "within", "without", "against", "toward", "towards",
    "along", "among", "amongst", "behind", "beside", "beyond", "inside", "outside", "upon", "near",
    "than", "then", "there", "their", "they", "them", "these", "those", "its", "our", "your", "out", "off",
    "some", "many", "most", "more", "less", "very", "much", "only", "just", "also", "both", "each",
    "other", "others", "another", "every", "several", "certain", "various", "different", "similar",
    "same", "such", "own", "all", "any", "few", "too", "quite", "enough", "still", "often", "sometimes",
    "always", "never", "almost", "already", "ever", "even", "here", "whether", "while", "since", "until",
    "unless", "although", "though", "because", "therefore", "however", "thus", "hence", "instead",
    "rather", "either", "neither", "better", "worse", "best", "worst", "well", "average", "generally",
    "usually", "actually", "really", "simply", "mainly", "mostly", "largely", "directly", "indirectly",
    "now", "yet", "far", "being", "been", "make", "makes", "made", "doesnt", "dont", "modern", "like",
    "explain", "rely", "ensure", "ensures", "fail", "fails", "failed", "suffer", "suffers", "help",
    "helps", "keep", "keeps", "give", "gives", "take", "takes", "use", "uses", "used", "using", "allow",
    "allows", "enable", "enables", "become", "becomes", "remain", "remains", "seem", "seems", "appear",
    "appears", "show", "shows", "get", "gets", "got", "run", "runs", "put", "puts", "need", "needs",
    "want", "wants", "try", "tries", "work", "works", "create", "creates", "produce", "produces",
    "affect", "affects", "influence", "influences", "influencent",
    "les", "des", "une", "dans", "avec", "pour", "sur", "sous", "entre", "par", "qui", "que", "quoi",
    "aux", "dont", "est", "sont", "etait", "etaient", "ete", "ont", "mais", "donc", "car", "comme",
    "plus", "moins", "tres", "tout", "tous", "toute", "toutes", "cette", "ces", "cet", "son", "ses",
    "leur", "leurs", "notre", "votre", "nos", "vos", "elle", "ils", "elles", "celui", "celle", "ceux",
    "celles", "pas", "non", "oui", "pourquoi", "comment", "quel", "quelle", "quels", "quelles", "selon",
    "peut", "peuvent", "doit", "doivent", "fait", "font", "faut", "etre", "avoir", "faire", "parfois",
    "souvent", "toujours", "jamais", "encore", "aussi", "ainsi", "alors", "puis", "ensuite", "enfin",
    "cependant", "pourtant", "toutefois", "neanmoins", "malgre", "pendant", "durant", "depuis", "avant",
    "apres", "autour", "travers", "vers", "chez", "contre", "sans", "hors", "pres", "loin", "mieux",
    "pire", "bien", "mal", "peu", "beaucoup", "assez", "trop", "autant", "tellement", "plutot",
    "environ", "presque", "seulement", "meme", "memes", "autre", "autres", "chaque", "quelque",
    "quelques", "plusieurs", "certains", "certaine", "certaines", "divers", "diverses", "differents",
    "differentes", "permet", "permettent", "rend", "rendent", "devient", "deviennent", "reste",
    "restent", "passe", "passent", "donne", "donnent", "prend", "prennent", "met", "mettent", "tient",
    "tiennent", "vient", "viennent", "rapport", "maniere", "facon", "relie", "reduit", "hausse",
    "baisse", "manque", "a-t", "y-a-t", "va-t", "est-ce", "relationship", "relationships",
    "augmente", "augmenter", "diminue", "diminuer", "monter", "forme", "formes",
    "one", "two", "three", "come", "comes", "came", "back", "away", "way", "ways",
    "thing", "things", "say", "says", "said", "tell", "ask", "called", "known", "given",
    "based", "seen", "found", "taken", "went", "going", "goes", "practically", "especially",
    "particularly", "often", "really", "actually",
}


def norm_ascii(s: str) -> str:
    nfkd = unicodedata.normalize("NFKD", s.lower())
    out = "".join(ch for ch in nfkd if not unicodedata.combining(ch))
    out = out.replace("’", " ").replace("'", " ")
    return re.sub(r"\s+", " ", out).strip()


def simhash64_text(text: str) -> int:
    """Empreinte SimHash 64 bits déterministe (shingles de mots) pour détecter le copier-coller SEO inter-domaines."""
    nt = norm_ascii(text)
    toks = [w for w in re.findall(r"[a-z0-9]{3,}", nt) if w not in STOP_LEARN]
    if not toks:
        return 0
    shingles = [f"{toks[i]}_{toks[i+1]}" for i in range(len(toks) - 1)] if len(toks) >= 2 else toks
    acc = [0] * 64
    for sh in shingles:
        hv = struct.unpack("<Q", hashlib.blake2b(sh.encode("utf-8"), digest_size=8).digest())[0]
        for bit in range(64):
            acc[bit] += 1 if ((hv >> bit) & 1) else -1
    out = 0
    for bit in range(64):
        if acc[bit] >= 0:
            out |= (1 << bit)
    return out


def hamming64(a: int, b: int) -> int:
    return (a ^ b).bit_count()


def infer_rel_from_sentence(sent_norm: str) -> int:
    # 1. Neutraliser les tournures de prudence / double négation scientifique avant le test de réfutation
    #    (ex: "impossible d'ignorer que X cause Y", "we cannot rule out that X causes Y")
    had_hedge = bool(RE_HEDGE_DOUBLE_NEG.search(sent_norm))
    cleaned = RE_HEDGE_DOUBLE_NEG.sub(" ", sent_norm) if had_hedge else sent_norm

    # 2. Détecter les doubles négations imbriquées (ex: "on ne peut pas exclure que X ne reduise pas Y",
    #    "it is not impossible that X does not fail") -> prudence neutre (REL_IMPLIQUE), jamais retournement aveugle !
    #    (Note: en français "ne ... pas" compte comme 1 seule négation, donc compter les clauses "ne ... pas" / "not")
    fr_ne_pas = len(re.findall(r"\bne\b[^.!?;]{1,32}\b(pas|jamais|plus|guere|rien)\b", cleaned))
    en_negs = len(re.findall(r"\b(not|never|cannot|impossible|neither|nor|fail to|fails to|failed to)\b", cleaned))
    total_neg_clauses = fr_ne_pas + en_negs
    if total_neg_clauses >= 2 and not re.search(r"\b(debunked|myth|myths|mythe|hoax|pseudoscience|conspiracy|complot|infox|refuted|disproved)\b", cleaned):
        return REL_IMPLIQUE

    if RE_CONTRAST_CUE.search(cleaned):
        return REL_CONTREDIT
    if RE_CAUSAL_CUE.search(cleaned):
        return REL_CAUSE
    if RE_IMPL_CUE.search(cleaned):
        return REL_IMPLIQUE
    return REL_IMPLIQUE


def _norm_singular(al: str) -> str:
    if len(al) > 5 and al.endswith("aux"):
        return al  # garder intact pour matcher coraux/corail, animaux/animal via regex morphologique
    if len(al) > 5 and al.endswith("ies"):
        return al[:-3] + "y"
    if len(al) > 5 and al.endswith("s") and not al.endswith(("is", "us", "ss")):
        return al[:-1]
    return al


def _term_morph_re(a: str) -> str:
    if len(a) > 5 and a.endswith("aux"):
        return rf"\b{re.escape(a[:-3])}(?:aux|al|ail|au)\b"
    return rf"\b{re.escape(a)}(?:es|s|e|x)?\b"


def extract_edges_from_texts(
    texts: List[str],
    anchors: List[str],
    triples: Counter,
    provenance: Dict[str, str],
) -> int:
    """Extrait uniquement les relations attestées dans des phrases co-mentionnant >= 2 ancres."""
    anc_clean = []
    for a in anchors:
        al = norm_ascii(a)
        if len(al) >= 3 and al not in STOP_LEARN:
            anc_clean.append(_norm_singular(al))
    anc_clean = list(dict.fromkeys(anc_clean))
    if len(anc_clean) < 2:
        return 0

    anc_res = [(a, re.compile(_term_morph_re(a))) for a in anc_clean]
    added = 0
    for txt in texts:
        if not txt:
            continue
        nt = norm_ascii(txt[:4500])
        for sent in re.split(r"[.!?;]\s+", nt):
            if len(sent) < 20 or len(sent) > 550:
                continue
            present = []
            for a, rx in anc_res:
                if rx.search(sent):
                    present.append(a)
            if len(present) < 2:
                continue
            rel = infer_rel_from_sentence(sent)
            ordered = sorted(present, key=lambda x: sent.find(x[:4]))
            for i in range(len(ordered)):
                for j in range(i + 1, min(len(ordered), i + 3)):
                    s_tok, d_tok = ordered[i], ordered[j]
                    if s_tok != d_tok:
                        triples[(s_tok, rel, d_tok)] += 1
                        key_str = f"{s_tok}--{REL_NAMES.get(rel, rel)}-->{d_tok}"
                        if key_str not in provenance:
                            provenance[key_str] = sent[:150]
                        added += 1
    return added


def load_ledger() -> Dict:
    if LEDGER_PATH.exists():
        try:
            return json.loads(LEDGER_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"edges": {}, "exhausted_queries": []}


def save_ledger(ledger: Dict) -> None:
    tmp = LEDGER_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(ledger, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(LEDGER_PATH)


def rectify_question_live(question: str, anchors: List[str], reforge_csr: bool = True) -> dict:
    """
    Appelé automatiquement par AlixCCoreBridge.think(auto_learn=True) quand une question
    réelle plafonne en HYPOTHESE/ABSTENTION.
    Retourne un dict de bilan (new_edges, shard_id, confirmed_neant, elapsed_s).
    """
    t0 = time.perf_counter()
    ledger = load_ledger()
    q_key = norm_ascii(question)
    if q_key in ledger.get("exhausted_queries", []):
        return {"triggered": False, "reason": "already_exhausted", "new_edges": 0, "elapsed_s": 0.0}

    is_fr = bool(FR_HINTS.search(q_key))
    triples: Counter = Counter()
    provenance: Dict[str, str] = {}
    n_occ = query_parquet_for_anchors(anchors, is_fr, triples, provenance)

    if n_occ < 0:
        return {"triggered": True, "confirmed_neant": True, "new_edges": 0, "elapsed_s": round(time.perf_counter() - t0, 2)}

    # Filtrer uniquement les NOUVELLES arêtes attestées >= 2 absentes du registre
    existing = ledger.get("edges", {})
    new_triples: Counter = Counter()
    for (s, rel, d), cnt in triples.items():
        if cnt < 2:
            continue
        ekey = f"{s}|{rel}|{d}"
        if ekey not in existing:
            new_triples[(s, rel, d)] = cnt

    if not new_triples:
        ex_list = ledger.setdefault("exhausted_queries", [])
        if q_key not in ex_list:
            ex_list.append(q_key)
        save_ledger(ledger)
        return {"triggered": True, "confirmed_neant": False, "new_edges": 0, "elapsed_s": round(time.perf_counter() - t0, 2)}

    # Écrire le nouveau shard delta + reforger le CSR AVANT de valider le registre (atomicité)
    meta = write_shard10_appris(new_triples)
    if reforge_csr:
        subprocess.run(
            [sys.executable, str(CORE_DIR / "forge_pensee_dense_csr.py")],
            check=True,
            stdout=subprocess.DEVNULL,
        )

    for (s, rel, d), cnt in new_triples.items():
        ekey = f"{s}|{rel}|{d}"
        p_key = f"{s}--{REL_NAMES.get(rel, rel)}-->{d}"
        existing[ekey] = {"s": s, "rel": rel, "d": d, "cnt": cnt, "prov": provenance.get(p_key, "")}
    ledger["edges"] = existing
    save_ledger(ledger)

    sample_new = [f"{s} --[{REL_NAMES.get(r, r)}]--> {d}" for (s, r, d) in list(new_triples.keys())[:5]]
    return {
        "triggered": True,
        "confirmed_neant": False,
        "new_edges": len(new_triples),
        "shard_id": meta["shard_id"],
        "samples": sample_new,
        "elapsed_s": round(time.perf_counter() - t0, 2),
    }


def _accent_tolerant_re2(term: str) -> str:
    """Rend une racine ASCII tolérante aux accents français et pluriels -aux/-al/-ail dans RE2 C++."""
    tr = {
        "a": "[aàâ]", "e": "[eéèêë]", "i": "[iîï]",
        "o": "[oô]", "u": "[uùû]", "c": "[cç]",
    }
    if len(term) > 5 and term.endswith("aux"):
        stem = "".join(tr.get(ch, re.escape(ch)) for ch in term[:-3])
        return stem + "(?:aux|al|ail|au)"
    root = term[:-1] if (len(term) > 5 and term.endswith("s") and not term.endswith(("is", "us", "ss"))) else term
    return "".join(tr.get(ch, re.escape(ch)) for ch in root)


def query_parquet_for_anchors(
    anchors: List[str],
    is_fr: bool,
    triples: Counter,
    provenance: Dict[str, str],
) -> int:
    # Sélectionner les ancres utiles (>= 3 chars hors stopwords unifiés -> garde fer, eau, gaz, adn, tcp, sun!)
    useful = [
        norm_ascii(a) for a in anchors
        if len(norm_ascii(a)) >= 3 and norm_ascii(a) not in STOP_LEARN
    ]
    useful = list(dict.fromkeys(useful))
    if len(useful) < 2:
        return 0

    # Toujours inclure l'ancre sujet #0 dans le filtre + les 4 autres plus discriminantes !
    lead_subj = useful[0]
    rest = sorted(useful[1:], key=len, reverse=True)[:4]
    disc = [lead_subj] + rest

    def _make_pat(x: str) -> str:
        core = _accent_tolerant_re2(x) if is_fr else re.escape(x)
        # Frontières de mots pour mots courts (3-4 lettres) afin d'éviter fer/eau/air en sous-chaînes
        if len(x) <= 4:
            return r"(?i)\b" + core + r"\b"
        return "(?i)" + core

    pats_cpp = [_make_pat(x) for x in disc]
    matched_texts: List[str] = []

    def _filter_multi_anchor(tbl, col_name: str):
        hit_sum = None
        for pat in pats_cpp:
            m = pc.cast(pc.fill_null(pc.match_substring_regex(tbl[col_name], pat), False), pa.int8())
            hit_sum = m if hit_sum is None else pc.add(hit_sum, m)
        return tbl.filter(pc.greater_equal(hit_sum, 2))

    if is_fr and WIKI_FR_PQ.exists():
        pf = pq.ParquetFile(WIKI_FR_PQ)
        for rg in range(pf.num_row_groups):
            tbl = pf.read_row_group(rg, columns=["text"])
            sub = _filter_multi_anchor(tbl, "text")
            if sub.num_rows > 0:
                matched_texts.extend(sub["text"].to_pylist()[:120])
            if len(matched_texts) >= 400:
                break
    else:
        for fname in ("openstax_0.parquet", "openstax_1.parquet"):
            p = OPENSTAX_DIR / fname
            if not p.exists():
                continue
            pf = pq.ParquetFile(p)
            for rg in range(pf.num_row_groups):
                tbl = pf.read_row_group(rg, columns=["text"])
                sub = _filter_multi_anchor(tbl, "text")
                if sub.num_rows > 0:
                    matched_texts.extend(sub["text"].to_pylist()[:80])
                if len(matched_texts) >= 250:
                    break
        for pf_path in sorted(ARXIV_DATA_DIR.glob("train-*.parquet"))[:3]:
            pf = pq.ParquetFile(pf_path)
            for rg in range(pf.num_row_groups):
                tbl = pf.read_row_group(rg, columns=["title", "abstract"])
                sub = _filter_multi_anchor(tbl, "abstract")
                if sub.num_rows > 0:
                    for ti, ab in zip(sub["title"].to_pylist()[:80], sub["abstract"].to_pylist()[:80]):
                        matched_texts.append(f"{ti or ''}. {ab or ''}")
                if len(matched_texts) >= 450:
                    break

    # Garde G8 (CONFIRMED_NEANT) : référent alphanumérique à CHIFFRE (ex: Zorblax-999) absent -> STOP !
    # (N'inclut plus le simple tiret lexical afin de ne jamais bloquer lithium-ion, sous-marins, post-quantum.)
    rare_tokens = [norm_ascii(a) for a in anchors if re.search(r"\d", a) and len(a) >= 4]
    if rare_tokens:
        found_rare = False
        for txt in matched_texts:
            nt = norm_ascii(txt[:2500])
            if any(rt in nt for rt in rare_tokens):
                found_rare = True
                break
        if not found_rare:
            return -1  # CONFIRMED_NEANT

    # Extraction locale pour CETTE question avant validation de cohérence (Garde G9-Learn)
    local_triples: Counter = Counter()
    local_prov: Dict[str, str] = {}
    n_occ = extract_edges_from_texts(matched_texts, useful, local_triples, local_prov)

    # Garde G9-Learn Anti-Contagion sur Absurdes Sans Chiffre :
    # Sur une question riche (>= 4 ancres utiles), on interdit de graver des arêtes latérales
    # si le sujet principal (useful[0]) est absent de TOUTE arête attestée (freq>=2) ET qu'aucun
    # document ne converge sur >= 3 ancres, OU si toutes les arêtes attestées se réduisent à un
    # unique bigramme adjacent (ex: "purple->unicorn") sans convergence >= 3 ancres.
    if len(useful) >= 4:
        useful_sings = [_norm_singular(u) for u in useful]
        lead_sing = useful_sings[0]
        idx_map = {tok: i for i, tok in enumerate(useful_sings)}

        # Compter les documents qui réunissent >= 3 ancres distinctes
        docs_3plus = 0
        rx_list = [re.compile(_term_morph_re(u)) for u in useful_sings]
        for txt in matched_texts[:250]:
            nt = norm_ascii(txt[:4500])
            hits = sum(1 for rx in rx_list if rx.search(nt))
            if hits >= 3:
                docs_3plus += 1
                if docs_3plus >= 2:
                    break

        kept_local = [(s, r, d, c) for (s, r, d), c in local_triples.items() if c >= 2]
        covered = set()
        max_span = 0
        for s, r, d, c in kept_local:
            covered.add(s)
            covered.add(d)
            if s in idx_map and d in idx_map:
                sp = abs(idx_map[s] - idx_map[d])
                if sp > max_span:
                    max_span = sp

        lead_connected = lead_sing in covered
        # Rejet strict anti-empoisonnement : si le sujet principal est totalement orphelin avec <=2 ancres
        # couvertes (ex: "ghosts ... pay -> taxes" via underwater mortgages !), OU aucune convergence >=3 ancres
        # et simple bigramme isolé -> NE RIEN GRAVER !
        if (not lead_connected and len(covered) <= 2) or (docs_3plus == 0 and len(covered) <= 2 and max_span <= 1):
            return -1  # CONFIRMED_NEANT_COHERENCE : juxtaposition incohérente -> ne rien graver !

    triples.update(local_triples)
    provenance.update(local_prov)
    return n_occ


def query_parquet_batch(
    items: List[Tuple[int, List[str], bool]],
    triples: Counter,
    provenance: Dict[str, str],
    cap_per_q: int = 45,
    max_rgs_fr: int = 55,
    max_rgs_os: int = 36,
    max_arx_files: int = 2,
    extra_rgs_fr: List[int] | None = None,
) -> Dict[str, int]:
    """
    Extracteur batch 1-passe C++ PyArrow (20x plus rapide sur 100..1000 questions) :
    Lit chaque row-group Parquet UNE SEULE FOIS et évalue tous les tokens uniques
    des questions actives en parallèle vectorisée NumPy, tout en appliquant exactement
    les mêmes gardes G8 + G9-Learn par question avant de commiter les arêtes !
    """
    import numpy as np

    # Préparer les questions valides
    q_meta = {}
    for qid, anchors, is_fr in items:
        useful = [
            norm_ascii(a) for a in anchors
            if len(norm_ascii(a)) >= 3 and norm_ascii(a) not in STOP_LEARN
        ]
        useful = list(dict.fromkeys(useful))
        if len(useful) < 2:
            continue
        lead_subj = useful[0]
        rest = sorted(useful[1:], key=len, reverse=True)[:4]
        disc = [lead_subj] + rest
        q_meta[qid] = {
            "anchors": anchors,
            "useful": useful,
            "disc": disc,
            "is_fr": is_fr,
            "texts": [],
        }

    def _make_pat(x: str, is_fr: bool) -> str:
        core = _accent_tolerant_re2(x) if is_fr else re.escape(x)
        if len(x) <= 4:
            return r"(?i)\b" + core + r"\b"
        return "(?i)" + core

    def _scan_parquet_file(pf_path: Path, col_names: List[str], target_qids: List[int], is_fr: bool, max_rgs: int, title_col: str | None = None, priority_rgs: List[int] | None = None):
        if not pf_path.exists() or not target_qids:
            return
        pf = pq.ParquetFile(pf_path)
        n_rgs = min(pf.num_row_groups, max_rgs)
        # Échantillonner des row groups uniformément répartis + inclure en priorité les RGs sources (Wiki FR alphabétique!)
        if n_rgs < pf.num_row_groups:
            step = max(1, pf.num_row_groups // n_rgs)
            base_rgs = list(range(0, pf.num_row_groups, step))[:n_rgs]
        else:
            base_rgs = list(range(n_rgs))
        rg_list = []
        seen_rg = set()
        for r in (priority_rgs or []) + base_rgs:
            if 0 <= r < pf.num_row_groups and r not in seen_rg:
                seen_rg.add(r)
                rg_list.append(r)

        text_col = col_names[-1]
        for rg in rg_list:
            active = [q for q in target_qids if len(q_meta[q]["texts"]) < cap_per_q]
            if not active:
                break
            tbl = pf.read_row_group(rg, columns=col_names)
            col_arr = tbl[text_col]
            n_rows = tbl.num_rows
            if n_rows == 0:
                continue

            # Calculer les masques binaires C++ RE2 UNE SEULE FOIS par token unique actif
            uniq_toks = set()
            for q in active:
                for tok in q_meta[q]["disc"]:
                    uniq_toks.add(tok)

            tok_masks: Dict[str, np.ndarray] = {}
            for tok in uniq_toks:
                pat = _make_pat(tok, is_fr)
                m = pc.fill_null(pc.match_substring_regex(col_arr, pat), False)
                tok_masks[tok] = m.to_numpy(zero_copy_only=False).astype(np.uint8)

            texts_py = None
            titles_py = None
            for q in active:
                disc = q_meta[q]["disc"]
                hit_sum = np.zeros(n_rows, dtype=np.uint8)
                for tok in disc:
                    hit_sum += tok_masks[tok]
                rows = np.nonzero(hit_sum >= 2)[0]
                if len(rows) == 0:
                    continue
                if texts_py is None:
                    texts_py = col_arr.to_pylist()
                    if title_col:
                        titles_py = tbl[title_col].to_pylist()
                need = cap_per_q - len(q_meta[q]["texts"])
                for r_idx in rows[:need]:
                    tx = texts_py[int(r_idx)] or ""
                    if titles_py is not None:
                        ti = titles_py[int(r_idx)] or ""
                        q_meta[q]["texts"].append(f"{ti}. {tx}")
                    else:
                        q_meta[q]["texts"].append(tx)

    fr_qids = [q for q, m in q_meta.items() if m["is_fr"]]
    en_qids = [q for q, m in q_meta.items() if not m["is_fr"]]

    if fr_qids and WIKI_FR_PQ.exists():
        _scan_parquet_file(WIKI_FR_PQ, ["text"], fr_qids, is_fr=True, max_rgs=max_rgs_fr, priority_rgs=extra_rgs_fr)

    if en_qids:
        for fname in ("openstax_0.parquet", "openstax_1.parquet"):
            _scan_parquet_file(OPENSTAX_DIR / fname, ["text"], en_qids, is_fr=False, max_rgs=max_rgs_os // 2)
        for pf_path in sorted(ARXIV_DATA_DIR.glob("train-*.parquet"))[:max_arx_files]:
            _scan_parquet_file(pf_path, ["title", "abstract"], en_qids, is_fr=False, max_rgs=5, title_col="title")

    # Valider G8 + G9-Learn INDIVIDUELLEMENT par question avant de commiter dans `triples` !
    blocked_neant = 0
    total_occ = 0
    accepted_qs = 0
    for qid, m in q_meta.items():
        anchors = m["anchors"]
        useful = m["useful"]
        matched_texts = m["texts"]
        if not matched_texts:
            continue

        # Garde G8 (CONFIRMED_NEANT) : uniquement tokens contenant un chiffre (ex: Zorblax-999)
        rare_tokens = [norm_ascii(a) for a in anchors if re.search(r"\d", a) and len(a) >= 4]
        if rare_tokens:
            if not any(any(rt in norm_ascii(tx[:2500]) for rt in rare_tokens) for tx in matched_texts):
                blocked_neant += 1
                continue

        local_triples: Counter = Counter()
        local_prov: Dict[str, str] = {}
        n_occ = extract_edges_from_texts(matched_texts, useful, local_triples, local_prov)

        # Garde G9-Learn stricte
        if len(useful) >= 4:
            useful_sings = [_norm_singular(u) for u in useful]
            lead_sing = useful_sings[0]
            idx_map = {tok: i for i, tok in enumerate(useful_sings)}
            docs_3plus = 0
            rx_list = [re.compile(_term_morph_re(u)) for u in useful_sings]
            for txt in matched_texts[:80]:
                nt = norm_ascii(txt[:4500])
                if sum(1 for rx in rx_list if rx.search(nt)) >= 3:
                    docs_3plus += 1
                    if docs_3plus >= 2:
                        break
            kept_local = [(s, r, d, c) for (s, r, d), c in local_triples.items() if c >= 2]
            covered = set()
            max_span = 0
            for s, r, d, c in kept_local:
                covered.add(s)
                covered.add(d)
                if s in idx_map and d in idx_map:
                    sp = abs(idx_map[s] - idx_map[d])
                    if sp > max_span:
                        max_span = sp
            lead_connected = lead_sing in covered
            if (not lead_connected and len(covered) <= 2) or (docs_3plus == 0 and len(covered) <= 2 and max_span <= 1):
                blocked_neant += 1
                continue

        triples.update(local_triples)
        provenance.update(local_prov)
        total_occ += n_occ
        if local_triples:
            accepted_qs += 1

    return {"total_occ": total_occ, "blocked_neant": blocked_neant, "accepted_qs": accepted_qs}


def write_shard10_appris(triples: Counter) -> dict:
    # Filtrer uniquement les arêtes attestées >= 2 fois dans de vrais documents
    kept = [(s, rel, d, cnt) for (s, rel, d), cnt in triples.items() if cnt >= 2]
    # Mode LSM append-only : toujours prendre le premier slot vierge (10..120) pour ne jamais
    # heurter un fichier déjà mappé en lecture par un démon Windows (`Errno 22` sur "wb").
    chosen_id = 10
    for sid in range(10, 120):
        cand = CERVEAU_DIR / f"shard_{sid:02d}_appris_zeros.bin"
        if not cand.exists():
            chosen_id = sid
            break

    builder = ShardBuilderV4(
        shard_id=chosen_id,
        name="appris_zeros",
        domain_desc="aretes apprises par la boucle discret vers continu depuis alix_zeros.bin sur parquet locaux",
        shard_flags=FLAG_SHARD_NORMAL,
    )
    for s, rel, d, cnt in kept:
        w = min(0.92, round(0.74 + 0.04 * math.log1p(cnt), 4))
        sgid = builder.get_or_add_node(s)
        _, sloc = unpack_gid(sgid)
        dgid = builder.get_or_add_node(d)
        builder.add_edge(sloc, dgid, rel, weight=w, hops=1, flags=FLAG_VALID)

    meta = builder.write_to_disk(CERVEAU_DIR)

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    shards = [sh for sh in manifest["shards"] if sh["shard_id"] != chosen_id]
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
    return meta


def main():
    t0 = time.perf_counter()
    test_questions = [
        "Comment la démocratie relie-t-elle les citoyens au pouvoir politique?",
        "Pourquoi la hausse des prix réduit-elle la consommation et le pouvoir d'achat?",
        "Should modern AI rely on Transformers or State Space Models like Mamba and Neuro-Symbolic verification?",
        "Does dark matter in LCDM or modified gravity like MOND and String Theory explain cosmic structure?",
        "Why did Zorblax-999 teleport the quantum flamingo to Mars?",
    ]

    print("=" * 88)
    print("BOUCLE DISCRET -> CONTINU (RECTIFICATION AUTOMATIQUE DES ZEROS TYPES)")
    print("=" * 88)

    # --- 1. PASSE AVANT ---
    b = AlixCCoreBridge()
    before = {}
    failing = []
    for q in test_questions:
        r = b.think(q)
        before[q] = {"verdict": r["verdict"], "zero": r["zero_kind"], "conf": r["confidence"], "anchors_found": r["anchors_found"], "n_anchors": len(r["anchors"]), "chains": len(r["chains"])}
        if r["verdict"] != "VERDICT":
            failing.append((q, r["anchors"], r["zero_kind"]))
    b.close()

    print(f"1. Passe AVANT : {len(failing)}/{len(test_questions)} questions non-VERDICT soumises a la boucle de rectification.")

    # --- 2. EXTRACTION CIBLÉE SUR PARQUET LOCAUX ---
    triples: Counter = Counter()
    provenance: Dict[str, str] = {}
    for q, anchors, zkind in failing:
        is_fr = bool(FR_HINTS.search(norm_ascii(q)))
        n_occ = query_parquet_for_anchors(anchors, is_fr, triples, provenance)
        if n_occ < 0:
            print(f"   [{zkind:<15}] ({'FR' if is_fr else 'EN'}) ancres={anchors[:5]} -> STOP [CONFIRMED_NEANT: referent absent du corpus!]")
        else:
            print(f"   [{zkind:<15}] ({'FR' if is_fr else 'EN'}) ancres={anchors[:5]} -> +{n_occ} co-occurrences attestees")

    kept_triples = {f"{s}--{REL_NAMES.get(r, r)}-->{d}": c for (s, r, d), c in triples.items() if c >= 2}
    print(f"\n2. Triplets valides retenus (freq >= 2) : {len(kept_triples)} aretes reelles (0 fait invente)")

    # --- 3. GRAVURE SHARD 10 + REFORGE CSR ---
    meta10 = write_shard10_appris(triples)
    print(f"   Shard 10 ecrit : {meta10['nodes']} noeuds | {meta10['edges']} aretes | {meta10['total_mb']:.3f} Mo")
    print("3. Reforge cross-shard d'alix_think_csr.bin...")
    subprocess.run([sys.executable, str(CORE_DIR / "forge_pensee_dense_csr.py")], check=True)

    # --- 4. PASSE APRÈS ---
    b2 = AlixCCoreBridge()
    after = {}
    for q in test_questions:
        r = b2.think(q)
        after[q] = {
            "verdict": r["verdict"],
            "zero": r["zero_kind"],
            "conf": r["confidence"],
            "anchors_found": r["anchors_found"],
            "n_anchors": len(r["anchors"]),
            "chains": len(r["chains"]),
            "sample_chain": (
                f"{r['chains'][0]['src']} --[{r['chains'][0]['rel1']}]--> {r['chains'][0]['dst']} ({r['chains'][0]['score']})"
                if r["chains"] else ""
            ),
        }
    b2.close()

    dt = time.perf_counter() - t0
    print("\n" + "=" * 88)
    print(f"BILAN AVANT -> APRES (BOUCLE DISCRET -> CONTINU EN {dt:.1f}s)")
    print("=" * 88)
    for q in test_questions:
        b0 = before[q]
        a0 = after[q]
        print(f"Q: {q}")
        print(f"   AVANT : {b0['verdict']:<10} [{b0['zero']:<15}] conf={b0['conf']:.3f} ancres={b0['anchors_found']}/{b0['n_anchors']} chaines={b0['chains']}")
        print(f"   APRES : {a0['verdict']:<10} [{a0['zero']:<15}] conf={a0['conf']:.3f} ancres={a0['anchors_found']}/{a0['n_anchors']} chaines={a0['chains']}  {a0['sample_chain']}")

    journal = {
        "elapsed_s": round(dt, 2),
        "shard_10_meta": meta10,
        "learned_edges_count": len(kept_triples),
        "sample_provenance": {k: provenance[k] for k in list(kept_triples.keys())[:15] if k in provenance},
        "before_after": [{"question": q, "before": before[q], "after": after[q]} for q in test_questions],
    }
    JOURNAL_PATH.write_text(json.dumps(journal, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nJournal scelle : {JOURNAL_PATH}")


if __name__ == "__main__":
    main()
