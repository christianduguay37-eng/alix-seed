#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
===============================================================================
  ALIX — POOL MULTI-SOURCES WEB SCIENTIFIQUE HTTP 200 (`alix_source_web.py` V10.6)
===============================================================================
  Utilisé UNIQUEMENT par le démon externe (`alix_demon_curiosite.py --web`).
  `C_Alix_Core` (`alix_core.dll`) reste 100 % hors ligne, 0 LLM, 0 GPU, 0 API.

  Pool de 16 hôtes scientifiques/encyclopédiques ouverts vérifiés HTTP 200
  (zéro clé payante, zéro CAPTCHA, zéro spam commercial, cooldown adaptatif anti-429) :
    FR & Bilingue :
      - api.archives-ouvertes.fr (HAL France — CNRS / INRIA / Universités FR)
      - fr.wikipedia.org         (Wikipédia FR live)
      - fr.wikiversity.org       (Wikiversité FR — cours universitaires)
      - fr.wikibooks.org         (Wikilivres FR — manuels)
      - doaj.org                 (Directory of Open Access Journals, FR/EN)
      - api.crossref.org         (CrossRef — 150M+ DOIs & résumés)
      - api.datacite.org         (DataCite — travaux scientifiques)
    EN & Sciences :
      - api.stackexchange.com    (Physics, Biology, Chemistry, Economics, Philosophy, History, CS)
      - export.arxiv.org         (ArXiv live 2025-2026)
      - api.biorxiv.org          (bioRxiv prépublications biologie/médecine)
      - eutils.ncbi.nlm.nih.gov  (PubMed — 37M+ articles biomédicaux)
      - pubchem.ncbi.nlm.nih.gov (PubChem — chimie)
      - en.wikipedia.org         (Wikipédia EN live)
      - en.wikiversity.org       (Wikiversity EN)
      - en.wikibooks.org         (Wikibooks EN)
      - api.openalex.org         (OpenAlex — avec cooldown auto 180s si HTTP 429)
===============================================================================
"""
from __future__ import annotations

import gzip
import html as html_mod
import json
import random
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict, List, Tuple

import alix_boucle_zeros as abz

ALLOWED_HOSTS = {
    "api.archives-ouvertes.fr",
    "doaj.org",
    "api.crossref.org",
    "api.datacite.org",
    "export.arxiv.org",
    "api.biorxiv.org",
    "eutils.ncbi.nlm.nih.gov",
    "pubchem.ncbi.nlm.nih.gov",
    "api.stackexchange.com",
    "fr.wikipedia.org",
    "en.wikipedia.org",
    "fr.wikiversity.org",
    "en.wikiversity.org",
    "fr.wikibooks.org",
    "en.wikibooks.org",
    "api.openalex.org",
}

USER_AGENT = "AlixEpistemicCuriosity/1.2 (https://github.com/christianduguay37-eng/alix-seed; research-adaptation)"
_HOST_LOCKS: Dict[str, threading.Lock] = {h: threading.Lock() for h in ALLOWED_HOSTS}
_HOST_LAST: Dict[str, float] = {h: 0.0 for h in ALLOWED_HOSTS}
_HOST_COOLDOWN_UNTIL: Dict[str, float] = {h: 0.0 for h in ALLOWED_HOSTS}
_HOST_MIN_GAP = {
    "api.archives-ouvertes.fr": 0.25,
    "doaj.org": 0.25,
    "api.crossref.org": 0.25,
    "api.datacite.org": 0.25,
    "export.arxiv.org": 3.00,
    "api.biorxiv.org": 0.30,
    "eutils.ncbi.nlm.nih.gov": 0.35,
    "pubchem.ncbi.nlm.nih.gov": 0.30,
    "api.stackexchange.com": 0.25,
    "fr.wikipedia.org": 0.20,
    "en.wikipedia.org": 0.20,
    "fr.wikiversity.org": 0.25,
    "en.wikiversity.org": 0.25,
    "fr.wikibooks.org": 0.25,
    "en.wikibooks.org": 0.25,
    "api.openalex.org": 0.35,
}

WEB_STATS = {"requests": 0, "http_200": 0, "http_429": 0, "cooldown_skips": 0, "errors": 0}
_STATS_LOCK = threading.Lock()


def reset_web_stats() -> None:
    with _STATS_LOCK:
        for k in WEB_STATS:
            WEB_STATS[k] = 0


def get_web_stats() -> dict:
    with _STATS_LOCK:
        return dict(WEB_STATS)


def _host_in_cooldown(host: str) -> bool:
    return time.monotonic() < _HOST_COOLDOWN_UNTIL.get(host, 0.0)


def _http_get(url: str, timeout: float = 10.0) -> bytes | None:
    parsed = urllib.parse.urlparse(url)
    host = (parsed.hostname or "").lower()
    if host not in ALLOWED_HOSTS:
        raise ValueError(f"Hote interdit par la whitelist epistemique Horus: {host}")

    if _host_in_cooldown(host):
        with _STATS_LOCK:
            WEB_STATS["cooldown_skips"] += 1
        return None

    lock = _HOST_LOCKS[host]
    with lock:
        if _host_in_cooldown(host):
            with _STATS_LOCK:
                WEB_STATS["cooldown_skips"] += 1
            return None
        gap = _HOST_MIN_GAP.get(host, 0.25)
        wait = gap - (time.monotonic() - _HOST_LAST[host])
        if wait > 0:
            time.sleep(wait)
        _HOST_LAST[host] = time.monotonic()

    with _STATS_LOCK:
        WEB_STATS["requests"] += 1
    try:
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": USER_AGENT,
                "Accept": "application/json,application/xml,*/*",
                "Accept-Encoding": "gzip",
            },
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            if (resp.headers.get("Content-Encoding") or "").lower() == "gzip" or raw[:2] == b"\x1f\x8b":
                try:
                    raw = gzip.decompress(raw)
                except Exception:
                    pass
            with _STATS_LOCK:
                WEB_STATS["http_200"] += 1
            return raw
    except urllib.error.HTTPError as e:
        with _STATS_LOCK:
            if e.code == 429:
                WEB_STATS["http_429"] += 1
            else:
                WEB_STATS["errors"] += 1
        if e.code == 429:
            # Cooldown poli de 180s sur l'hôte saturé -> les 15 autres hôtes prennent le relais sans attendre !
            _HOST_COOLDOWN_UNTIL[host] = time.monotonic() + 180.0
        return None
    except Exception:
        with _STATS_LOCK:
            WEB_STATS["errors"] += 1
        return None


def _http_get_json(url: str, timeout: float = 10.0) -> dict | None:
    raw = _http_get(url, timeout=timeout)
    if not raw:
        return None
    try:
        return json.loads(raw.decode("utf-8", errors="replace"))
    except Exception:
        return None


def _strip_html(s: str) -> str:
    s = re.sub(r"<[^>]+>", " ", s or "")
    return re.sub(r"\s+", " ", html_mod.unescape(s)).strip()


def reconstruct_openalex_abstract(inv_idx: dict | None) -> str:
    if not inv_idx or not isinstance(inv_idx, dict):
        return ""
    pairs = []
    for word, positions in inv_idx.items():
        if isinstance(positions, list):
            for pos in positions:
                if isinstance(pos, int) and pos < 600:
                    pairs.append((pos, word))
    if not pairs:
        return ""
    pairs.sort(key=lambda x: x[0])
    return " ".join(w for _, w in pairs)


# =============================================================================
#  1. SUJETS & REQUÊTES MULTI-DISCIPLINAIRES (FR & EN)
# =============================================================================
HAL_TOPICS_FR = [
    "changement climatique biodiversité",
    "physique quantique intrication",
    "neurosciences mémoire sommeil",
    "démocratie inégalités sociales",
    "intelligence artificielle apprentissage",
    "économie inflation banque centrale",
    "biologie cellulaire immunité vaccins",
    "chimie catalyse hydrogène énergie",
    "acidification océans coraux",
    "génétique évolution mutations",
    "sociologie éducation mobilité sociale",
    "philosophie sciences épistémologie",
    "thermodynamique entropie transfert",
    "cryptographie sécurité réseaux",
    "astrophysique matière noire gravitation",
]

DOAJ_TOPICS = [
    ("EN", "climate change ecosystem biodiversity"),
    ("EN", "synaptic plasticity memory neuroscience"),
    ("EN", "antibiotic resistance bacteria"),
    ("EN", "quantum computing entanglement"),
    ("EN", "monetary policy inflation interest rate"),
    ("EN", "CRISPR gene editing mutation"),
    ("EN", "ocean acidification coral reef"),
    ("EN", "solar photovoltaic efficiency silicon"),
    ("EN", "gut microbiome immune system"),
    ("EN", "social inequality democracy"),
    ("FR", "changement climatique biodiversité"),
    ("FR", "démocratie inégalités sociales"),
    ("FR", "intelligence artificielle éthique"),
    ("FR", "énergie renouvelable transition"),
    ("FR", "système immunitaire vaccination"),
]

STACKEX_SITES = [
    ("physics",    "thermodynamics entropy quantum gravity light wave"),
    ("biology",    "evolution genetics immune cell neuron enzyme"),
    ("chemistry",  "catalyst reaction bond acid electron molecule"),
    ("economics",  "inflation interest rate supply demand market"),
    ("philosophy", "epistemology science falsifiability ethics logic"),
    ("history",    "industrial revolution democracy empire trade"),
    ("cs",         "algorithm hash table cryptography neural network"),
    ("astronomy",  "dark matter gravity fusion star orbit"),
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


_LANG_EN_STOP = {"the", "of", "and", "in", "to", "for", "is", "are", "with", "that", "by", "from", "as", "this", "on"}
_LANG_FR_STOP = {"le", "la", "les", "de", "des", "du", "un", "une", "et", "en", "dans", "pour", "par", "sur", "est", "sont", "qui", "que", "avec", "aux"}
_LANG_NON_ENFR = {
    # Indonésien / Malais (fuite DOAJ détectée en autopsie 30 min)
    "yang", "dan", "untuk", "dengan", "pada", "dari", "dalam", "adalah", "penelitian",
    "pengembangan", "perencanaan", "pembelajaran", "terhadap", "melalui", "berdasarkan",
    # Espagnol / Portugais / Allemand / Turc
    "para", "los", "las", "del", "por", "una", "con", "como", "sobre", "tambien", "nao", "com", "uma",
    "und", "der", "die", "das", "mit", "fur", "nicht", "eine", "einem", "einer",
    "bir", "ve", "icin", "ile", "olan", "olarak", "bu",
}


def _doaj_is_lang_ok(bj: dict, text: str, expected_lang: str) -> bool:
    """Filtre langue STRICT EN/FR sur DOAJ (métadonnées journal + détection lexicale anti-indonésien/autres)."""
    exp = expected_lang.upper()
    # 1. Vérifier métadonnées DOAJ (`bibjson.journal.language`) si présentes
    langs = [str(x).strip().lower() for x in ((bj.get("journal") or {}).get("language") or [])]
    if langs:
        ok_codes = {"en", "eng", "english"} if exp == "EN" else {"fr", "fre", "fra", "french", "francais"}
        if not any(lc in ok_codes for lc in langs):
            return False
    # 2. Vérifier la langue réelle du texte (certains journaux déclarent "EN" pour des résumés indonésiens !)
    nt = abz.norm_ascii(text[:1200])
    toks = re.findall(r"[a-z]{2,}", nt)[:90]
    if len(toks) < 12:
        return False
    foreign_hits = sum(1 for w in toks if w in _LANG_NON_ENFR)
    if foreign_hits >= 2:
        return False
    if exp == "EN":
        en_hits = sum(1 for w in toks if w in _LANG_EN_STOP)
        return en_hits >= 4
    fr_hits = sum(1 for w in toks if w in _LANG_FR_STOP)
    return fr_hits >= 4


def _title_to_question_en(title: str) -> str | None:
    ti = _strip_html(title).rstrip(".")
    if len(ti) < 20 or len(ti) > 120 or any(ch.isdigit() for ch in ti) or "$" in ti:
        return None
    m = RE_CAUSAL_EN.match(ti)
    if m:
        x, y = m.group(1).strip(), m.group(2).strip()
        if 1 <= len(x.split()) <= 6 and 1 <= len(y.split()) <= 6 and not _shares_root(x, y):
            return f"How does {x.lower()} affect {y.lower()}?"
    words = [
        w for w in re.findall(r"[a-z]{5,}", ti.lower())
        if w not in abz.STOP_LEARN and w not in GENERIC_META
    ]
    uniq = []
    for w in words:
        if not any(_shares_root(w, u) for u in uniq):
            uniq.append(w)
    if len(uniq) >= 3:
        return f"How do {uniq[0]} and {uniq[1]} affect {uniq[2]}?"
    return None


def _title_to_question_fr(title: str) -> str | None:
    ti = _strip_html(title).rstrip(".")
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


# =============================================================================
#  2. MINAGE MULTI-SOURCES PARALLÈLE (STACKEX + HAL FR + DOAJ + WIKI FR + ARXIV)
# =============================================================================
def mine_web_questions(
    st: dict,
    seen: set,
    q_hash_fn,
    target_total: int = 30,
    dynamic_topics_en: List[str] | None = None,
    dynamic_topics_fr: List[str] | None = None,
) -> Tuple[List[Tuple[str, str]], Dict[str, List[Tuple[str, str]]]]:
    dyn_en = list(dynamic_topics_en or [])
    dyn_fr = list(dynamic_topics_fr or [])
    n_se = max(4, (target_total * 28) // 100)
    n_hal = max(4, (target_total * 24) // 100)
    n_doaj = max(3, (target_total * 20) // 100)
    n_wfr = max(3, (target_total * 14) // 100)
    n_arx = max(2, target_total - n_se - n_hal - n_doaj - n_wfr)

    out: List[Tuple[str, str]] = []
    seed_docs: Dict[str, List[Tuple[str, str]]] = {}

    # 1. StackExchange Sciences (VRAIES questions Why/How posées par des humains + réponses !)
    se_idx = int(st.get("web_se_idx", 0))
    se_got = 0
    for _ in range(max(3, n_se // 4 + 1)):
        if se_got >= n_se:
            break
        site, _ = STACKEX_SITES[se_idx % len(STACKEX_SITES)]
        page = (se_idx // len(STACKEX_SITES)) % 20 + 1
        se_idx += 1
        url = (
            "https://api.stackexchange.com/2.3/questions?"
            + urllib.parse.urlencode({
                "order": "desc", "sort": "votes", "site": site,
                "pagesize": "30", "page": str(page), "filter": "withbody",
            })
        )
        data = _http_get_json(url)
        items = (data or {}).get("items") or []
        random.shuffle(items)
        for it in items:
            if se_got >= n_se:
                break
            q = _strip_html(it.get("title") or "")
            if not re.match(r"^(Why|How|What causes|Does|Do)\s+", q, re.I):
                continue
            if not q.endswith("?"):
                q += "?"
            if len(q) < 22 or len(q) > 110 or any(ch.isdigit() for ch in q) or "$" in q:
                continue
            h = q_hash_fn(q)
            if h in seen:
                continue
            body = _strip_html(it.get("body") or "")[:2500]
            if len(body) < 80:
                continue
            seen.add(h)
            link = it.get("link") or f"https://{site}.stackexchange.com"
            out.append((f"Web_StackEx_{site}", q))
            seed_docs.setdefault(q, []).append((f"{q} {body}", f"WEB:stackex:{link}"))
            se_got += 1
    st["web_se_idx"] = se_idx

    # 2. HAL France (CNRS/INRIA — vrais résumés scientifiques français + frontière organique!)
    hal_idx = int(st.get("web_hal_idx", 0))
    hal_got = 0
    for step_i in range(max(3, n_hal // 3 + 1)):
        if hal_got >= n_hal:
            break
        if step_i < len(dyn_fr):
            topic = dyn_fr[step_i]
            start = 0
        else:
            topic = HAL_TOPICS_FR[hal_idx % len(HAL_TOPICS_FR)]
            start = ((hal_idx // len(HAL_TOPICS_FR)) % 15) * 20
            hal_idx += 1
        url = (
            "https://api.archives-ouvertes.fr/search/?"
            + urllib.parse.urlencode({
                "q": topic, "fq": "language_s:fr AND abstract_s:[* TO *]",
                "wt": "json", "rows": "20", "start": str(start),
                "fl": "title_s,abstract_s,uri_s",
            })
        )
        data = _http_get_json(url)
        docs = ((data or {}).get("response") or {}).get("docs") or []
        random.shuffle(docs)
        for doc in docs:
            if hal_got >= n_hal:
                break
            ti_raw = doc.get("title_s")
            ab_raw = doc.get("abstract_s")
            ti = ti_raw[0] if isinstance(ti_raw, list) and ti_raw else (ti_raw or "")
            ab = ab_raw[0] if isinstance(ab_raw, list) and ab_raw else (ab_raw or "")
            if len(ab) < 100:
                continue
            q = _title_to_question_fr(ti)
            if not q:
                continue
            h = q_hash_fn(q)
            if h in seen:
                continue
            seen.add(h)
            uri = doc.get("uri_s") or "https://hal.science"
            out.append(("Web_HAL_FR", q))
            seed_docs.setdefault(q, []).append((f"{ti}. {ab}", f"WEB:hal:{uri}"))
            hal_got += 1
    st["web_hal_idx"] = hal_idx

    # 3. DOAJ (Directory of Open Access Journals — EN & FR peer-reviewed + frontière organique!)
    doaj_idx = int(st.get("web_doaj_idx", 0))
    doaj_got = 0
    for step_i in range(max(3, n_doaj // 3 + 1)):
        if doaj_got >= n_doaj:
            break
        if step_i < len(dyn_en):
            lang, topic, page = "EN", dyn_en[step_i], 1
        else:
            lang, topic = DOAJ_TOPICS[doaj_idx % len(DOAJ_TOPICS)]
            page = (doaj_idx // len(DOAJ_TOPICS)) % 12 + 1
            doaj_idx += 1
        q_enc = urllib.parse.quote(topic)
        url = f"https://doaj.org/api/search/articles/{q_enc}?page={page}&pageSize=20"
        data = _http_get_json(url)
        res = (data or {}).get("results") or []
        random.shuffle(res)
        for art in res:
            if doaj_got >= n_doaj:
                break
            bj = art.get("bibjson") or {}
            ti = bj.get("title") or ""
            ab = bj.get("abstract") or ""
            if len(ab) < 100:
                continue
            if not _doaj_is_lang_ok(bj, f"{ti}. {ab}", lang):
                continue
            q = _title_to_question_fr(ti) if lang == "FR" else _title_to_question_en(ti)
            if not q:
                continue
            h = q_hash_fn(q)
            if h in seen:
                continue
            seen.add(h)
            links = bj.get("link") or []
            u_src = links[0].get("url", "https://doaj.org") if links else "https://doaj.org"
            out.append((f"Web_DOAJ_{lang}", q))
            seed_docs.setdefault(q, []).append((f"{ti}. {ab}", f"WEB:doaj:{u_src}"))
            doaj_got += 1
    st["web_doaj_idx"] = doaj_idx

    # 4. Wikipédia FR + Wikiversité FR Live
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
    for step_i in range(max(3, n_wfr // 2 + 1)):
        if wfr_got >= n_wfr:
            break
        if step_i == 0 and dyn_fr:
            topic = dyn_fr[-1]
            offset = 0
        else:
            topic = WIKIFR_TOPICS_LIVE[wfr_idx % len(WIKIFR_TOPICS_LIVE)]
            offset = ((wfr_idx // len(WIKIFR_TOPICS_LIVE)) % 8) * 20
            wfr_idx += 1
        url = (
            "https://fr.wikipedia.org/w/api.php?"
            + urllib.parse.urlencode({
                "action": "query", "generator": "search", "gsrsearch": topic,
                "gsrlimit": "25", "gsroffset": str(offset),
                "prop": "extracts", "exintro": "1", "explaintext": "1", "format": "json",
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
            if _shares_root(ti, obj):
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

    # 5. ArXiv Live (papiers récents 2025-2026)
    arx_idx = int(st.get("web_arx_idx", 0))
    arx_got = 0
    for _ in range(max(2, n_arx // 4 + 1)):
        if arx_got >= n_arx:
            break
        cat = ARXIV_CATS_LIVE[arx_idx % len(ARXIV_CATS_LIVE)]
        start = ((arx_idx // len(ARXIV_CATS_LIVE)) % 10) * 25
        arx_idx += 1
        url = (
            "https://export.arxiv.org/api/query?"
            + urllib.parse.urlencode({
                "search_query": f"cat:{cat}", "start": str(start),
                "max_results": "25", "sortBy": "submittedDate", "sortOrder": "descending",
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
            ti = _strip_html(ent.findtext("a:title", "", ns))
            ab = re.sub(r"\s+", " ", (ent.findtext("a:summary", "", ns) or "")).strip()
            aid = (ent.findtext("a:id", "", ns) or "").strip()
            if len(ab) < 100:
                continue
            q = _title_to_question_en(ti)
            if not q:
                continue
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
#  3. CORROBORATION MULTI-SOURCES (HAL FR + DOAJ + CROSSREF + WIKI + OPENALEX)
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

    # 1. Wikipédia FR ou EN (rapide, 0 429)
    wiki_host = "fr.wikipedia.org" if is_fr else "en.wikipedia.org"
    w_data = _http_get_json(
        f"https://{wiki_host}/w/api.php?"
        + urllib.parse.urlencode({
            "action": "query", "generator": "search", "gsrsearch": query_str,
            "gsrlimit": "4", "prop": "extracts", "exintro": "1", "explaintext": "1", "format": "json",
        })
    )
    for pg in (((w_data or {}).get("query") or {}).get("pages") or {}).values():
        ex = (pg.get("extract") or "").strip()
        ti = (pg.get("title") or "").strip()
        if len(ex) >= 60:
            texts.append(f"{ti}. {ex}")
            slug = urllib.parse.quote(ti.replace(" ", "_"))
            provs.append(f"WEB:{'wikifr' if is_fr else 'wikien'}:https://{wiki_host}/wiki/{slug}")

    # 2. Source peer-reviewed principale : HAL France (si FR) ou DOAJ (EN/FR)
    if is_fr:
        h_data = _http_get_json(
            "https://api.archives-ouvertes.fr/search/?"
            + urllib.parse.urlencode({
                "q": query_str, "fq": "language_s:fr AND abstract_s:[* TO *]",
                "wt": "json", "rows": "6", "fl": "title_s,abstract_s,uri_s",
            })
        )
        for doc in ((h_data or {}).get("response") or {}).get("docs") or []:
            ti_r, ab_r = doc.get("title_s"), doc.get("abstract_s")
            ti = ti_r[0] if isinstance(ti_r, list) and ti_r else (ti_r or "")
            ab = ab_r[0] if isinstance(ab_r, list) and ab_r else (ab_r or "")
            if len(ab) >= 60:
                texts.append(f"{ti}. {ab}")
                provs.append(f"WEB:hal:{doc.get('uri_s') or 'hal.science'}")
    else:
        d_data = _http_get_json(f"https://doaj.org/api/search/articles/{urllib.parse.quote(query_str)}?pageSize=6")
        for art in ((d_data or {}).get("results") or []):
            bj = art.get("bibjson") or {}
            ab = bj.get("abstract") or ""
            ti = bj.get("title") or ""
            if len(ab) >= 60 and _doaj_is_lang_ok(bj, f"{ti}. {ab}", "EN"):
                links = bj.get("link") or []
                u_src = links[0].get("url", "https://doaj.org") if links else "https://doaj.org"
                texts.append(f"{ti}. {ab}")
                provs.append(f"WEB:doaj:{u_src}")

    # 3. Corroboration ArXiv-sur-ArXiv pour les requêtes ArXiv ou techniques EN (sort du plafond 38% !)
    is_arx_seed = any("WEB:arxiv:" in pv for _, pv in (extra_seeds or []))
    if not is_fr and (is_arx_seed or len(texts) < 12) and not _host_in_cooldown("export.arxiv.org"):
        arx_q = " AND ".join(f"all:{w}" for w in useful[:3])
        arx_raw = _http_get(
            "https://export.arxiv.org/api/query?"
            + urllib.parse.urlencode({"search_query": arx_q, "max_results": "5"})
        )
        if arx_raw:
            try:
                root = ET.fromstring(arx_raw)
                ns = {"a": "http://www.w3.org/2005/Atom"}
                for ent in root.findall("a:entry", ns):
                    ti = _strip_html(ent.findtext("a:title", "", ns))
                    ab = re.sub(r"\s+", " ", (ent.findtext("a:summary", "", ns) or "")).strip()
                    aid = (ent.findtext("a:id", "", ns) or "").strip()
                    if len(ab) >= 80:
                        texts.append(f"{ti}. {ab}")
                        provs.append(f"WEB:arxiv:{aid}")
            except Exception:
                pass

    # 4. OpenAlex (uniquement si pas en cooldown !) + CrossRef secours
    if len(texts) < 6 and not _host_in_cooldown("api.openalex.org"):
        oa_data = _http_get_json(
            "https://api.openalex.org/works?"
            + urllib.parse.urlencode({
                "search": query_str,
                "filter": f"has_abstract:true,language:{'fr' if is_fr else 'en'}",
                "per-page": "6", "select": "id,doi,title,abstract_inverted_index",
            })
        )
        for w in ((oa_data or {}).get("results") or []):
            ab = reconstruct_openalex_abstract(w.get("abstract_inverted_index"))
            if len(ab) >= 60:
                texts.append(f"{w.get('title', '')}. {ab}")
                provs.append(f"WEB:openalex:{w.get('doi') or w.get('id') or 'work'}")

    if len(texts) < 4:
        cr_data = _http_get_json(
            "https://api.crossref.org/works?"
            + urllib.parse.urlencode({"query": query_str, "filter": "has-abstract:true", "rows": "4"})
        )
        for it in (((cr_data or {}).get("message") or {}).get("items") or []):
            ab = _strip_html(it.get("abstract") or "")
            ti_l = it.get("title") or [""]
            if len(ab) >= 60:
                texts.append(f"{ti_l[0]}. {ab}")
                provs.append(f"WEB:crossref:https://doi.org/{it.get('DOI', '')}")

    return texts, provs


def query_web_batch(
    items: List[Tuple[int, str, List[str], bool]],
    triples: Counter,
    provenance: Dict[str, str],
    seed_docs_map: Dict[str, List[Tuple[str, str]]] | None = None,
    max_workers: int = 5,
) -> Dict[str, int]:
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

        # Garde G8 (uniquement entités à CHIFFRE comme Zorblax-999, pas lithium-ion !)
        rare_tokens = [abz.norm_ascii(a) for a in anchors if re.search(r"\d", a) and len(a) >= 4]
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
