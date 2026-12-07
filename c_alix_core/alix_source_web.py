#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
===============================================================================
  ALIX — CONNECTEUR WEB SCIENTIFIQUE OUVERT (`alix_source_web.py`)
===============================================================================
  Utilisé UNIQUEMENT par le démon externe (`alix_demon_curiosite.py --web`).
  `C_Alix_Core` (`alix_core.dll`) reste 100 % hors ligne, 0 LLM, 0 GPU, 0 API.

  Whitelist épistémique stricte (zéro crawl sauvage, zéro clé payante) :
    1. api.openalex.org   (250M+ articles scientifiques peer-reviewed, EN & FR)
    2. fr.wikipedia.org   (2.6M articles encyclopédiques FR vivants)
    3. en.wikipedia.org   (6.9M articles encyclopédiques EN vivants)
    4. export.arxiv.org   (papiers de recherche ArXiv récents 2025-2026)

  Chaque arête apprise via le web porte sa provenance exacte (DOI / URL / ArXiv ID)
  et passe obligatoirement les gardes G8 + G9-Learn + freq>=2 + Porte Horus Canari.
===============================================================================
"""
from __future__ import annotations

import json
import random
import re
import threading
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict, List, Tuple

import alix_boucle_zeros as abz

ALLOWED_HOSTS = {
    "api.openalex.org",
    "fr.wikipedia.org",
    "en.wikipedia.org",
    "export.arxiv.org",
}

USER_AGENT = "AlixEpistemicCuriosity/1.0 (https://github.com/christianduguay37-eng/alix-seed; research-adaptation)"
_HOST_LOCKS: Dict[str, threading.Lock] = {h: threading.Lock() for h in ALLOWED_HOSTS}
_HOST_LAST: Dict[str, float] = {h: 0.0 for h in ALLOWED_HOSTS}
_HOST_MIN_GAP = {
    "api.openalex.org": 0.15,
    "fr.wikipedia.org": 0.15,
    "en.wikipedia.org": 0.15,
    "export.arxiv.org": 0.50,
}


def _http_get(url: str, timeout: float = 12.0) -> bytes | None:
    parsed = urllib.parse.urlparse(url)
    host = (parsed.hostname or "").lower()
    if host not in ALLOWED_HOSTS:
        raise ValueError(f"Hote interdit par la whitelist epistemique Horus: {host}")

    lock = _HOST_LOCKS[host]
    with lock:
        gap = _HOST_MIN_GAP.get(host, 0.2)
        wait = gap - (time.monotonic() - _HOST_LAST[host])
        if wait > 0:
            time.sleep(wait)
        _HOST_LAST[host] = time.monotonic()

    try:
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json,application/xml,*/*"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.read()
    except Exception:
        return None


def _http_get_json(url: str, timeout: float = 12.0) -> dict | None:
    raw = _http_get(url, timeout=timeout)
    if not raw:
        return None
    try:
        return json.loads(raw.decode("utf-8", errors="replace"))
    except Exception:
        return None


def reconstruct_openalex_abstract(inv_idx: dict | None) -> str:
    if not inv_idx or not isinstance(inv_idx, dict):
        return ""
    pairs = []
    for word, positions in inv_idx.items():
        if not isinstance(positions, list):
            continue
        for pos in positions:
            if isinstance(pos, int) and pos < 600:
                pairs.append((pos, word))
    if not pairs:
        return ""
    pairs.sort(key=lambda x: x[0])
    return " ".join(w for _, w in pairs)


# =============================================================================
#  1. GISEMENTS DE QUESTIONS VIVANTES (OPENALEX EN/FR + WIKI FR + ARXIV LIVE)
# =============================================================================
OPENALEX_TOPICS_EN = [
    "effect of climate change on ecosystems",
    "impact of artificial intelligence on labor",
    "role of synaptic plasticity in memory",
    "effect of quantum entanglement on computing",
    "impact of gut microbiome on immunity",
    "mechanism of antibiotic resistance in bacteria",
    "effect of monetary policy on inflation",
    "role of CRISPR gene editing in therapy",
    "impact of ocean acidification on coral reefs",
    "effect of sleep deprivation on cognition",
    "role of superconductivity in energy",
    "impact of social inequality on democracy",
    "mechanism of photosynthesis in plants",
    "effect of dark matter on galaxy formation",
    "role of epigenetics in cellular aging",
    "impact of post-quantum cryptography on security",
    "effect of catalysis on hydrogen production",
    "role of nuclear fusion plasma confinement",
    "impact of urbanization on biodiversity",
    "effect of state space models on sequence learning",
]

OPENALEX_TOPICS_FR = [
    "impact changement climatique biodiversité",
    "rôle démocratie inégalités sociales",
    "effet intelligence artificielle travail",
    "mécanisme mémoire neurosciences cerveau",
    "influence inflation pouvoir achat économie",
    "rôle système immunitaire vaccins virus",
    "impact pollution océans coraux acidification",
    "effet physique quantique intrication calcul",
    "rôle éducation mobilité sociale sociologie",
    "mécanisme évolution mutations génétiques",
    "impact énergie renouvelable transition écologique",
    "rôle catalyse réaction chimique hydrogène",
    "influence sommeil attention cognition",
    "effet mondialisation emploi industrie",
    "rôle philosophie science falsifiabilité",
]

WIKIFR_TOPICS_LIVE = [
    "physique quantique", "thermodynamique", "biologie cellulaire", "génétique",
    "neurosciences", "immunologie", "écologie", "climatologie", "macroéconomie",
    "sociologie", "philosophie des sciences", "cryptographie", "algorithmique",
    "chimie organique", "astrophysique", "électromagnétisme", "épigénétique",
    "évolution biologique", "géopolitique", "droit constitutionnel",
]

ARXIV_CATS_LIVE = [
    "cs.AI", "quant-ph", "physics.optics", "q-bio.NC",
    "astro-ph.CO", "cond-mat.mtrl-sci", "econ.GN", "cs.CR",
]

RE_CAUSAL_EN = re.compile(
    r"^(?:The )?(?:Effect|Effects|Impact|Impacts|Role|Influence|Mechanism|Dynamics|Regulation) of "
    r"([A-Za-z\-\s]{5,48}?) (?:on|in|for|of) ([A-Za-z\-\s]{5,48})$",
    re.I,
)
RE_CAUSAL_FR = re.compile(
    r"^(?:L'|Les |Le |La )?(?:Effet|Effets|Impact|Impacts|Rôle|Influence|Mécanisme|Relation) (?:de |d'|du |des |entre )"
    r"([A-Za-zÀ-ÿ'\-\s]{5,48}?) (?:sur|dans|et|en) ([A-Za-zÀ-ÿ'\-\s]{5,48})$",
    re.I,
)


def _clean_title(t: str) -> str:
    t = re.sub(r"<[^>]+>", " ", t or "")
    t = re.sub(r"\s+", " ", t).strip().rstrip(".")
    return t


GENERIC_META = {
    "impact", "impacts", "effect", "effects", "effet", "effets", "role", "roles",
    "influence", "study", "etude", "analysis", "analyse", "method", "methode",
    "approach", "approche", "model", "models", "modele", "modeles", "framework",
    "system", "systeme", "process", "processus", "gestion", "management", "review",
    "survey", "task", "tasks", "compact", "learned", "novel", "efficient", "fast",
    "towards", "toward", "evaluation", "assessment", "overview", "case", "new",
    "medicine", "biology", "physics", "chemistry", "computer science", "mathematics",
    "psychology", "economics", "sociology", "engineering", "science", "geography",
    "environmental science", "political science", "materials science", "geology",
}


def _shares_root(a: str, b: str) -> bool:
    ta = {abz.norm_ascii(w)[:5] for w in a.split() if len(w) >= 4}
    tb = {abz.norm_ascii(w)[:5] for w in b.split() if len(w) >= 4}
    return bool(ta & tb)


def _title_to_question_en(title: str, concepts: List[str]) -> str | None:
    ti = _clean_title(title)
    if len(ti) < 20 or len(ti) > 120 or any(ch.isdigit() for ch in ti) or "$" in ti:
        return None
    m = RE_CAUSAL_EN.match(ti)
    if m:
        x, y = m.group(1).strip(), m.group(2).strip()
        if 1 <= len(x.split()) <= 6 and 1 <= len(y.split()) <= 6 and not _shares_root(x, y):
            return f"How does {x.lower()} affect {y.lower()}?"
    # Fallback propre : 2 concepts scientifiques OpenAlex distincts et sans racine partagée
    good_c = [
        c.lower() for c in concepts
        if 4 <= len(c) <= 28 and not any(ch.isdigit() for ch in c)
        and abz.norm_ascii(c.split()[0]) not in abz.STOP_LEARN
        and c.lower() not in GENERIC_META
    ]
    for i in range(len(good_c)):
        for j in range(i + 1, len(good_c)):
            if not _shares_root(good_c[i], good_c[j]):
                return f"How does {good_c[i]} influence {good_c[j]}?"
    return None


def _title_to_question_fr(title: str, concepts: List[str]) -> str | None:
    ti = _clean_title(title)
    if len(ti) < 18 or len(ti) > 120 or any(ch.isdigit() for ch in ti) or "$" in ti:
        return None
    m = RE_CAUSAL_FR.match(ti)
    if m:
        x, y = m.group(1).strip(), m.group(2).strip()
        if 1 <= len(x.split()) <= 6 and 1 <= len(y.split()) <= 6 and not _shares_root(x, y):
            return f"Comment {x.lower()} influence-t-il {y.lower()}?"
    words = [
        w for w in re.findall(r"[a-zàâéèêëîïôùûç]{5,}", ti.lower())
        if abz.norm_ascii(w) not in abz.STOP_LEARN and abz.norm_ascii(w) not in GENERIC_META
    ]
    uniq = []
    for w in words:
        if not any(_shares_root(w, u) for u in uniq):
            uniq.append(w)
    if len(uniq) >= 3:
        return f"Comment {uniq[0]} et {uniq[1]} influencent-ils {uniq[2]}?"
    return None


def mine_web_questions(
    st: dict,
    seen: set,
    q_hash_fn,
    target_total: int = 30,
) -> Tuple[List[Tuple[str, str]], Dict[str, List[Tuple[str, str]]]]:
    """
    Mine `target_total` questions vivantes et 100% inédites depuis les 4 APIs scientifiques.
    Retourne `(questions, seed_docs)` où `seed_docs[q]` contient `[(text, provenance_tag), ...]`.
    """
    n_oa_en = max(4, (target_total * 35) // 100)
    n_oa_fr = max(3, (target_total * 25) // 100)
    n_wfr = max(3, (target_total * 20) // 100)
    n_arx = max(2, target_total - n_oa_en - n_oa_fr - n_wfr)

    out: List[Tuple[str, str]] = []
    seed_docs: Dict[str, List[Tuple[str, str]]] = {}

    # 1. OpenAlex EN (peer-reviewed multi-disciplinaire)
    oa_en_idx = int(st.get("web_oa_en_idx", 0))
    oa_en_got = 0
    for _ in range(4):
        if oa_en_got >= n_oa_en:
            break
        topic = OPENALEX_TOPICS_EN[oa_en_idx % len(OPENALEX_TOPICS_EN)]
        page = (oa_en_idx // len(OPENALEX_TOPICS_EN)) % 15 + 1
        oa_en_idx += 1
        url = (
            "https://api.openalex.org/works?"
            + urllib.parse.urlencode({
                "search": topic,
                "filter": "has_abstract:true,language:en",
                "per-page": "25",
                "page": str(page),
                "select": "id,doi,title,publication_year,abstract_inverted_index,concepts",
            })
        )
        data = _http_get_json(url)
        if not data:
            continue
        results = data.get("results") or []
        random.shuffle(results)
        for w in results:
            if oa_en_got >= n_oa_en:
                break
            concepts = [c.get("display_name", "") for c in (w.get("concepts") or []) if c.get("score", 0) >= 0.45]
            q = _title_to_question_en(w.get("title") or "", concepts)
            if not q:
                continue
            h = q_hash_fn(q)
            if h in seen:
                continue
            abs_txt = reconstruct_openalex_abstract(w.get("abstract_inverted_index"))
            if len(abs_txt) < 80:
                continue
            seen.add(h)
            doi = w.get("doi") or w.get("id") or "openalex"
            out.append(("Web_OpenAlex_EN", q))
            seed_docs.setdefault(q, []).append((f"{w.get('title', '')}. {abs_txt}", f"WEB:openalex:{doi}"))
            oa_en_got += 1
    st["web_oa_en_idx"] = oa_en_idx

    # 2. OpenAlex FR (articles scientifiques francophones HAL / revues)
    oa_fr_idx = int(st.get("web_oa_fr_idx", 0))
    oa_fr_got = 0
    for _ in range(4):
        if oa_fr_got >= n_oa_fr:
            break
        topic = OPENALEX_TOPICS_FR[oa_fr_idx % len(OPENALEX_TOPICS_FR)]
        page = (oa_fr_idx // len(OPENALEX_TOPICS_FR)) % 12 + 1
        oa_fr_idx += 1
        url = (
            "https://api.openalex.org/works?"
            + urllib.parse.urlencode({
                "search": topic,
                "filter": "has_abstract:true,language:fr",
                "per-page": "25",
                "page": str(page),
                "select": "id,doi,title,publication_year,abstract_inverted_index,concepts",
            })
        )
        data = _http_get_json(url)
        if not data:
            continue
        results = data.get("results") or []
        random.shuffle(results)
        for w in results:
            if oa_fr_got >= n_oa_fr:
                break
            concepts = [c.get("display_name", "") for c in (w.get("concepts") or []) if c.get("score", 0) >= 0.45]
            q = _title_to_question_fr(w.get("title") or "", concepts)
            if not q:
                continue
            h = q_hash_fn(q)
            if h in seen:
                continue
            abs_txt = reconstruct_openalex_abstract(w.get("abstract_inverted_index"))
            if len(abs_txt) < 80:
                continue
            seen.add(h)
            doi = w.get("doi") or w.get("id") or "openalex-fr"
            out.append(("Web_OpenAlex_FR", q))
            seed_docs.setdefault(q, []).append((f"{w.get('title', '')}. {abs_txt}", f"WEB:openalex_fr:{doi}"))
            oa_fr_got += 1
    st["web_oa_fr_idx"] = oa_fr_idx

    # 3. Wikipédia FR Live (articles récents/scientifiques)
    wfr_idx = int(st.get("web_wfr_idx", 0))
    wfr_got = 0
    RE_WFR_CAUS = re.compile(
        r"(?:provoque|entraîne|produit|cause|explique|régule|protège|transforme|favorise|"
        r"empêche|réduit|augmente|permet la|permet le|permet l'|induit)\s+"
        r"(?:la |le |l'|les |un |une |des )?([a-zàâéèêëîïôùûç]{5,24}(?:\s+(?:de |d'|du |des )?[a-zàâéèêëîïôùûç]{4,22})?)",
        re.I,
    )
    BAD_END = {
        "entre", "avec", "dans", "pour", "sans", "puis", "mais", "donc", "ainsi", "comme",
        "plus", "moins", "très", "tout", "tous", "cette", "leur", "leurs", "aussi", "même",
        "parfois", "souvent", "plusieurs", "chaque", "toute", "toutes", "divers", "certains",
        "être", "avoir", "faire", "sont", "dont", "alors", "lorsque", "quelques",
    }
    for _ in range(4):
        if wfr_got >= n_wfr:
            break
        topic = WIKIFR_TOPICS_LIVE[wfr_idx % len(WIKIFR_TOPICS_LIVE)]
        offset = ((wfr_idx // len(WIKIFR_TOPICS_LIVE)) % 8) * 15
        wfr_idx += 1
        url = (
            "https://fr.wikipedia.org/w/api.php?"
            + urllib.parse.urlencode({
                "action": "query",
                "generator": "search",
                "gsrsearch": topic,
                "gsrlimit": "25",
                "gsroffset": str(offset),
                "prop": "extracts",
                "exintro": "1",
                "explaintext": "1",
                "format": "json",
            })
        )
        data = _http_get_json(url)
        pages = list(((data or {}).get("query") or {}).get("pages", {}).values())
        random.shuffle(pages)
        for pg in pages:
            if wfr_got >= n_wfr:
                break
            ti = (pg.get("title") or "").strip()
            ex = (pg.get("extract") or "").strip()
            if len(ti) < 5 or len(ti) > 30 or "(" in ti or any(ch.isdigit() for ch in ti) or len(ex) < 120:
                continue
            if re.match(r"^(la |le |les |l'|liste )", ti, re.I):
                continue
            m = RE_WFR_CAUS.search(ex[:1800])
            if not m:
                continue
            obj = re.sub(r"\s+", " ", m.group(1)).strip()
            ow = obj.lower().split()
            if len(obj) < 6 or not ow or ow[0] in BAD_END or ow[-1] in BAD_END:
                continue
            if ow[0].endswith(("er", "ir", "re", "ment")) or ow[-1].endswith(("ant", "ent", "er", "ir", "ment")):
                continue
            if abz.norm_ascii(ti.split()[0]) in abz.norm_ascii(obj):
                continue
            q = f"Comment {ti.lower()} influence-t-il {obj}?"
            h = q_hash_fn(q)
            if h in seen:
                continue
            seen.add(h)
            slug = urllib.parse.quote(ti.replace(" ", "_"))
            out.append(("Web_Wiki_FR", q))
            seed_docs.setdefault(q, []).append((f"{ti}. {ex}", f"WEB:wikifr:https://fr.wikipedia.org/wiki/{slug}"))
            wfr_got += 1
    st["web_wfr_idx"] = wfr_idx

    # 4. ArXiv Live (papiers récents 2025-2026)
    arx_idx = int(st.get("web_arx_idx", 0))
    arx_got = 0
    for _ in range(3):
        if arx_got >= n_arx:
            break
        cat = ARXIV_CATS_LIVE[arx_idx % len(ARXIV_CATS_LIVE)]
        start = ((arx_idx // len(ARXIV_CATS_LIVE)) % 10) * 25
        arx_idx += 1
        url = (
            "https://export.arxiv.org/api/query?"
            + urllib.parse.urlencode({
                "search_query": f"cat:{cat}",
                "start": str(start),
                "max_results": "25",
                "sortBy": "submittedDate",
                "sortOrder": "descending",
            })
        )
        raw = _http_get(url)
        if not raw:
            continue
        try:
            root = ET.fromstring(raw)
        except Exception:
            continue
        ns = {"a": "http://www.w3.org/2005/Atom"}
        entries = root.findall("a:entry", ns)
        random.shuffle(entries)
        for ent in entries:
            if arx_got >= n_arx:
                break
            ti = _clean_title(ent.findtext("a:title", "", ns))
            ab = re.sub(r"\s+", " ", (ent.findtext("a:summary", "", ns) or "")).strip()
            aid = (ent.findtext("a:id", "", ns) or "").strip()
            if len(ti) < 22 or len(ti) > 110 or any(ch.isdigit() for ch in ti) or "$" in ti or len(ab) < 100:
                continue
            m = RE_CAUSAL_EN.match(ti)
            if m:
                x, y = m.group(1).strip(), m.group(2).strip()
                q = f"How does {x.lower()} affect {y.lower()}?"
            else:
                words = [
                    w for w in re.findall(r"[a-z]{5,}", ti.lower())
                    if w not in abz.STOP_LEARN and w not in GENERIC_META
                ]
                uniq = []
                for w in words:
                    if not any(_shares_root(w, u) for u in uniq):
                        uniq.append(w)
                if len(uniq) < 3:
                    continue
                q = f"How do {uniq[0]} and {uniq[1]} affect {uniq[2]}?"
            h = q_hash_fn(q)
            if h in seen:
                continue
            seen.add(h)
            out.append((f"Web_ArXiv_{cat.split('.')[0]}", q))
            seed_docs.setdefault(q, []).append((f"{ti}. {ab}", f"WEB:arxiv:{aid}"))
            arx_got += 1
    st["web_arx_idx"] = arx_idx

    return out, seed_docs


# =============================================================================
#  2. RÉCUPÉRATION DE PREUVES CORROBORÉES WEB (OPENALEX + WIKIPÉDIA)
# =============================================================================
def _fetch_one_question_evidence(
    anchors: List[str],
    is_fr: bool,
    extra_seeds: List[Tuple[str, str]] | None = None,
) -> Tuple[List[str], List[str]]:
    useful = [
        abz.norm_ascii(a) for a in anchors
        if len(abz.norm_ascii(a)) >= 3 and abz.norm_ascii(a) not in abz.STOP_LEARN
    ]
    useful = list(dict.fromkeys(useful))
    if len(useful) < 2:
        return [], []

    query_str = " ".join(useful[:4])
    texts: List[str] = []
    provs: List[str] = []

    for tx, pv in (extra_seeds or []):
        texts.append(tx)
        provs.append(pv)

    # 1. OpenAlex peer-reviewed search (jusqu'à 10 résumés corroborants)
    oa_params = {
        "search": query_str,
        "filter": f"has_abstract:true,language:{'fr' if is_fr else 'en'}",
        "per-page": "10",
        "select": "id,doi,title,abstract_inverted_index",
    }
    oa_data = _http_get_json("https://api.openalex.org/works?" + urllib.parse.urlencode(oa_params))
    for w in ((oa_data or {}).get("results") or []):
        ab = reconstruct_openalex_abstract(w.get("abstract_inverted_index"))
        if len(ab) >= 60:
            texts.append(f"{w.get('title', '')}. {ab}")
            provs.append(f"WEB:openalex:{w.get('doi') or w.get('id') or 'work'}")

    # 2. Wikipédia FR ou EN (jusqu'à 4 extraits encyclopédiques corroborants)
    wiki_host = "fr.wikipedia.org" if is_fr else "en.wikipedia.org"
    w_params = {
        "action": "query",
        "generator": "search",
        "gsrsearch": query_str,
        "gsrlimit": "4",
        "prop": "extracts",
        "exintro": "1",
        "explaintext": "1",
        "format": "json",
    }
    w_data = _http_get_json(f"https://{wiki_host}/w/api.php?" + urllib.parse.urlencode(w_params))
    for pg in (((w_data or {}).get("query") or {}).get("pages") or {}).values():
        ex = (pg.get("extract") or "").strip()
        ti = (pg.get("title") or "").strip()
        if len(ex) >= 60:
            texts.append(f"{ti}. {ex}")
            slug = urllib.parse.quote(ti.replace(" ", "_"))
            provs.append(f"WEB:{'wikifr' if is_fr else 'wikien'}:https://{wiki_host}/wiki/{slug}")

    return texts, provs


def query_web_batch(
    items: List[Tuple[int, str, List[str], bool]],
    triples: Counter,
    provenance: Dict[str, str],
    seed_docs_map: Dict[str, List[Tuple[str, str]]] | None = None,
    max_workers: int = 4,
) -> Dict[str, int]:
    """
    Récupère en parallèle poli (4 threads max, whitelist 4 hôtes) les textes scientifiques
    corroborants pour un lot de questions, puis applique STRICTEMENT G8 + G9-Learn + freq>=2 !
    """
    fetched: Dict[int, Tuple[str, List[str], List[str], List[str]]] = {}
    with ThreadPoolExecutor(max_workers=max_workers) as ex:
        futs = {}
        for qid, q_text, ancs, is_fr in items:
            seeds = (seed_docs_map or {}).get(q_text, [])
            futs[ex.submit(_fetch_one_question_evidence, ancs, is_fr, seeds)] = (qid, q_text, ancs)
        for fut in as_completed(futs):
            qid, q_text, ancs = futs[fut]
            try:
                txs, pvs = fut.result()
            except Exception:
                txs, pvs = [], []
            fetched[qid] = (q_text, ancs, txs, pvs)

    blocked_neant = 0
    total_occ = 0
    accepted_qs = 0
    web_docs_total = 0

    for qid, (q_text, anchors, matched_texts, provs) in fetched.items():
        if not matched_texts:
            continue
        web_docs_total += len(matched_texts)
        useful = [
            abz.norm_ascii(a) for a in anchors
            if len(abz.norm_ascii(a)) >= 3 and abz.norm_ascii(a) not in abz.STOP_LEARN
        ]
        useful = list(dict.fromkeys(useful))
        if len(useful) < 2:
            continue

        # Garde G8 (CONFIRMED_NEANT)
        rare_tokens = [abz.norm_ascii(a) for a in anchors if re.search(r"[\d\-]", a) and len(a) >= 4]
        if rare_tokens:
            if not any(any(rt in abz.norm_ascii(tx[:2500]) for rt in rare_tokens) for tx in matched_texts):
                blocked_neant += 1
                continue

        local_triples: Counter = Counter()
        local_prov: Dict[str, str] = {}
        n_occ = abz.extract_edges_from_texts(matched_texts, useful, local_triples, local_prov)

        # Garde G9-Learn stricte
        if len(useful) >= 4:
            useful_sings = [abz._norm_singular(u) for u in useful]
            lead_sing = useful_sings[0]
            idx_map = {tok: i for i, tok in enumerate(useful_sings)}
            docs_3plus = 0
            rx_list = [re.compile(abz._term_morph_re(u)) for u in useful_sings]
            for txt in matched_texts[:40]:
                nt = abz.norm_ascii(txt[:4500])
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

        # Préfixer chaque provenance par la source web vérifiée (DOI / URL)
        src_tag = provs[0] if provs else "WEB:open"
        for k, v in local_prov.items():
            if k not in provenance:
                provenance[k] = f"[{src_tag}] {v}"

        triples.update(local_triples)
        total_occ += n_occ
        if local_triples:
            accepted_qs += 1

    return {
        "total_occ": total_occ,
        "blocked_neant": blocked_neant,
        "accepted_qs": accepted_qs,
        "web_docs_total": web_docs_total,
    }
