#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
===============================================================================
  ALIX — CONNECTEUR WEB OUVERT À ÉLAGAGE DÉTERMINISTE (`alix_web_ouvert.py`)
===============================================================================
  Expérience scientifique : laisser le générateur d'adaptation explorer TOUT le
  web public ouvert (sans whitelist d'hôtes, sans clé API, sans contourner aucun
  CAPTCHA/paywall) et vérifier jusqu'où les lois DÉTERMINISTES d'Alix élaguent
  naturellement le vrai du faux :

    1. Extraction HTML propre (<p> uniquement, zéro script/nav/footer/cookie).
    2. Vote par domaine indépendant (`1 domaine racine = 1 voix max par triplet`).
    3. Priorité absolue à la négation / réfutation (`does not cause`, `no link`,
       `mythe`, `ne guérit pas`, `aucune preuve`, `violates`, `impossible`) ->
       classé `REL_CONTREDIT` et JAMAIS `REL_CAUSE` !
    4. Élagage par consensus multi-domaines (`distinct_domains >= 2`) :
         - Si `doms_neg >= 2` OU `doms_neg >= doms_pos` : TOUTES les arêtes
           positives CAUSE/IMPLIQUE sur cette paire sont ÉLAGUÉES ; seule
           l'arête `CONTREDIT` survit (si `doms_neg >= 2`) !
    5. Gardes G8 + G9-Learn + Porte Horus Canari + Auto-Rollback.
===============================================================================
"""
from __future__ import annotations

import html as html_mod
import re
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict, List, Set, Tuple

import alix_boucle_zeros as abz
from cerveau_v4_engine import REL_CAUSE, REL_CONTREDIT, REL_IMPLIQUE

USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AlixEpistemicResearch/1.0"

# Motifs prioritaires de NÉGATION / RÉFUTATION / DÉBUNKAGE (EN + FR) -> REL_CONTREDIT !
RE_REFUTE_STRONG = re.compile(
    r"\b("
    r"do not cause|does not cause|did not cause|cannot cause|never cause|not cause|"
    r"no causal link|no link|not linked|no connection|no evidence|no scientific evidence|"
    r"no proof|no credible evidence|not supported by|no effect|not effective|ineffective|"
    r"does not cure|do not cure|cannot cure|does not treat|cannot treat|not a cure|"
    r"debunked|disproved|disproven|refuted|unfounded|baseless|pseudoscience|pseudoscientific|"
    r"conspiracy theory|hoax|misinformation|disinformation|false claim|false belief|"
    r"myth|myths|impossible|violates the|violate the|cannot exist|cannot produce|cannot generate|"
    r"contrary to|contradicts?|scientifically impossible|flat earth belief|"
    r"ne cause pas|ne causent pas|ne provoque pas|ne provoquent pas|n entraine pas|n entrainent pas|"
    r"ne guerit pas|ne guerissent pas|ne soigne pas|ne soignent pas|ne peut pas|ne peuvent pas|"
    r"n existe pas|aucune preuve|aucun lien|sans preuve|sans fondement|aucun effet|inefficace|"
    r"mythe|mythes|infox|fausse croyance|fausse idee|fausses idees|desinformation|mesinformation|"
    r"theorie du complot|complotiste|pseudoscience|impossible|viole la|violent les|refute|refutee|"
    r"dementi|contredit|contrairement"
    r")\b",
    re.I,
)

RE_BOILERPLATE = re.compile(
    r"\b(cookie|cookies|privacy policy|terms of service|accept all|sign in|log in|subscribe|"
    r"newsletter|all rights reserved|politique de confidentialite|accepter les cookies|"
    r"mentions legales|se connecter|abonnez-vous|javascript|enable javascript|captcha|"
    r"verify you are human|cloudflare|access denied)\b",
    re.I,
)

RE_STRIP_BLOCKS = re.compile(
    r"<(script|style|noscript|svg|nav|header|footer|aside|form|iframe)[^>]*>.*?</\1>",
    re.I | re.S,
)
RE_P_TAG = re.compile(r"<p\b[^>]*>(.*?)</p>", re.I | re.S)
RE_HTML_TAGS = re.compile(r"<[^>]+>")


def root_domain(url: str) -> str:
    host = (urllib.parse.urlparse(url).hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]
    parts = host.split(".")
    if len(parts) >= 3 and parts[-2] in ("co", "com", "org", "gov", "ac", "edu", "gc"):
        return ".".join(parts[-3:])
    if len(parts) >= 2:
        return ".".join(parts[-2:])
    return host or "unknown"


def _http_get(url: str, timeout: float = 7.0, max_bytes: int = 350_000) -> Tuple[int, str, str]:
    """Retourne (status, content_type, text_decoded) — s'arrête proprement sur tout 403/429/CAPTCHA."""
    try:
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": USER_AGENT,
                "Accept": "text/html,application/xml,application/rss+xml,*/*;q=0.8",
                "Accept-Language": "fr-FR,fr;q=0.9,en-US;q=0.8,en;q=0.7",
            },
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            ctype = (resp.headers.get("Content-Type") or "").lower()
            raw = resp.read(max_bytes)
            txt = raw.decode("utf-8", errors="replace")
            return resp.status, ctype, txt
    except urllib.error.HTTPError as e:
        return e.code, "", ""
    except Exception:
        return 0, "", ""


def extract_clean_html_paragraphs(raw_html: str) -> str:
    if not raw_html or len(raw_html) < 200:
        return ""
    low_head = raw_html[:3000].lower()
    if any(k in low_head for k in ("captcha", "cf-challenge", "verify you are human", "attention required")):
        return ""
    cleaned = RE_STRIP_BLOCKS.sub(" ", raw_html)
    paras = []
    for m in RE_P_TAG.findall(cleaned):
        t = html_mod.unescape(RE_HTML_TAGS.sub(" ", m))
        t = re.sub(r"\s+", " ", t).strip()
        if len(t) < 55 or len(t) > 1500:
            continue
        if RE_BOILERPLATE.search(abz.norm_ascii(t)):
            continue
        paras.append(t)
        if len(paras) >= 18:
            break
    return " ".join(paras)


def search_open_web(query: str, is_fr: bool, max_domains: int = 8) -> List[Dict[str, str]]:
    """
    Découvre des pages publiques diverses sur TOUT le web ouvert via Bing Web RSS
    (1 URL maximum par domaine racine pour empêcher un site de bourrer les urnes).
    """
    params = {"q": query, "format": "rss"}
    if is_fr:
        params["setlang"] = "fr"
    url = "https://www.bing.com/search?" + urllib.parse.urlencode(params)
    code, _, raw = _http_get(url, timeout=9.0)
    results: List[Dict[str, str]] = []
    seen_doms: Set[str] = set()

    if code == 200 and "<item>" in raw:
        try:
            root = ET.fromstring(raw.encode("utf-8", errors="ignore"))
            for it in root.findall(".//item"):
                link = (it.findtext("link") or "").strip()
                title = (it.findtext("title") or "").strip()
                desc = (it.findtext("description") or "").strip()
                if not link.startswith("http"):
                    continue
                dom = root_domain(link)
                if dom in seen_doms or dom in ("bing.com", "microsoft.com"):
                    continue
                seen_doms.add(dom)
                results.append({"url": link, "domain": dom, "title": title, "snippet": desc})
                if len(results) >= max_domains:
                    break
        except Exception:
            pass

    # Compléter par Wikipédia (EN/FR) si Bing a retourné < 4 domaines (souvent utile sur sujets pointus/FR)
    if len(results) < 5:
        whost = "fr.wikipedia.org" if is_fr else "en.wikipedia.org"
        wurl = f"https://{whost}/w/api.php?" + urllib.parse.urlencode({
            "action": "query", "generator": "search", "gsrsearch": query, "gsrlimit": "3",
            "prop": "extracts", "exintro": "1", "explaintext": "1", "format": "json",
        })
        wcode, _, wraw = _http_get(wurl, timeout=8.0)
        if wcode == 200:
            try:
                import json
                wdata = json.loads(wraw)
                dom = "wikipedia.org"
                if dom not in seen_doms:
                    pages = list(((wdata.get("query") or {}).get("pages") or {}).values())
                    if pages:
                        pg = pages[0]
                        ex = (pg.get("extract") or "").strip()
                        ti = (pg.get("title") or "").strip()
                        if len(ex) >= 80:
                            seen_doms.add(dom)
                            slug = urllib.parse.quote(ti.replace(" ", "_"))
                            results.append({
                                "url": f"https://{whost}/wiki/{slug}",
                                "domain": dom,
                                "title": ti,
                                "snippet": ex[:2500],
                                "prefetched": "1",
                            })
            except Exception:
                pass
    return results


def fetch_open_web_docs(query: str, is_fr: bool, max_html_fetch: int = 6) -> List[Dict[str, str]]:
    """Récupère les paragraphes HTML propres de pages publiques diverses (1 doc max / domaine)."""
    hits = search_open_web(query, is_fr, max_domains=8)
    if not hits:
        return []

    def _fetch_one(h: Dict[str, str]) -> Dict[str, str]:
        if h.get("prefetched") == "1":
            return {"domain": h["domain"], "url": h["url"], "text": f"{h['title']}. {h['snippet']}"}
        code, ctype, raw = _http_get(h["url"], timeout=6.5)
        body = ""
        if code == 200 and ("html" in ctype or "<p" in raw[:4000].lower()):
            body = extract_clean_html_paragraphs(raw)
        # Fallback propre sur titre + snippet RSS si le site a renvoyé 403/JS-wall/CAPTCHA
        txt = f"{h['title']}. {h['snippet']}. {body}" if body else f"{h['title']}. {h['snippet']}"
        return {"domain": h["domain"], "url": h["url"], "text": txt, "http_ok": str(code == 200 and bool(body))}

    docs: List[Dict[str, str]] = []
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = [ex.submit(_fetch_one, h) for h in hits[:max_html_fetch]]
        for fut in as_completed(futs):
            try:
                d = fut.result()
                if len(d["text"]) >= 60:
                    docs.append(d)
            except Exception:
                pass
    # Ajouter les snippets des domaines restants (sans fetch HTML)
    for h in hits[max_html_fetch:]:
        txt = f"{h['title']}. {h['snippet']}"
        if len(txt) >= 50:
            docs.append({"domain": h["domain"], "url": h["url"], "text": txt, "http_ok": "snippet"})
    return docs


def classify_sentence_rel_strict(sent_norm: str) -> int:
    """Priorité absolue aux motifs de négation/réfutation/débunkage -> REL_CONTREDIT !"""
    if RE_REFUTE_STRONG.search(sent_norm):
        return REL_CONTREDIT
    return abz.infer_rel_from_sentence(sent_norm)


def extract_and_prune_open_web(
    question: str,
    anchors: List[str],
    is_fr: bool,
) -> dict:
    """
    Interroge le web public ouvert pour `question`, applique l'élagage déterministe
    multi-domaines (1 domaine = 1 voix, distinct_domains >= 2, priorité CONTREDIT,
    gardes G8 + G9-Learn) et retourne un diagnostic complet transparent.
    """
    useful = [
        abz.norm_ascii(a) for a in anchors
        if len(abz.norm_ascii(a)) >= 3 and abz.norm_ascii(a) not in abz.STOP_LEARN
    ]
    useful = list(dict.fromkeys(useful))
    if len(useful) < 2:
        return {"status": "TOO_FEW_ANCHORS", "kept_edges": [], "pruned_positive": [], "domains": []}

    # Garde G8 amont : uniquement entités alphanumériques avec CHIFFRE (ex: Zorblax-999, pas lithium-ion !)
    rare_tokens = [abz.norm_ascii(a) for a in anchors if re.search(r"\d", a) and len(a) >= 4]

    q_search = " ".join(useful[:5])
    docs = fetch_open_web_docs(q_search, is_fr=is_fr, max_html_fetch=6)
    domains = sorted({d["domain"] for d in docs})

    if not docs:
        return {"status": "NO_WEB_DOCS", "kept_edges": [], "pruned_positive": [], "domains": []}

    if rare_tokens:
        if not any(any(rt in abz.norm_ascii(d["text"][:3000]) for rt in rare_tokens) for d in docs):
            return {"status": "BLOCKED_G8_NEANT", "kept_edges": [], "pruned_positive": [], "domains": domains}

    anc_clean = list(dict.fromkeys([abz._norm_singular(u) for u in useful]))
    anc_res = [(a, re.compile(abz._term_morph_re(a))) for a in anc_clean]

    # Comptage par DOMAINE INDÉPENDANT (1 domaine = 1 voix max par (u, rel, v)!)
    pair_pos_doms: Dict[Tuple[str, str], Dict[int, Set[str]]] = defaultdict(lambda: defaultdict(set))
    pair_neg_doms: Dict[Tuple[str, str], Set[str]] = defaultdict(set)
    pair_prov: Dict[Tuple[str, int, str], str] = {}
    sent_refute_hits = 0
    sent_pos_hits = 0

    for doc in docs:
        dom = doc["domain"]
        url = doc["url"]
        nt = abz.norm_ascii(doc["text"][:7000])
        for sent in re.split(r"[.!?;]\s+", nt):
            if len(sent) < 25 or len(sent) > 600:
                continue
            present = [a for a, rx in anc_res if rx.search(sent)]
            if len(present) < 2:
                continue
            rel = classify_sentence_rel_strict(sent)
            ordered = sorted(present, key=lambda x: sent.find(x[:4]))
            for i in range(len(ordered)):
                for j in range(i + 1, min(len(ordered), i + 3)):
                    u, v = ordered[i], ordered[j]
                    if u == v:
                        continue
                    key_undir = (u, v) if u < v else (v, u)
                    if rel == REL_CONTREDIT:
                        pair_neg_doms[key_undir].add(dom)
                        sent_refute_hits += 1
                        pair_prov.setdefault((u, REL_CONTREDIT, v), f"[OPENWEB:{dom} {url}] {sent[:130]}")
                    else:
                        pair_pos_doms[key_undir][rel].add(dom)
                        sent_pos_hits += 1
                        pair_prov.setdefault((u, rel, v), f"[OPENWEB:{dom} {url}] {sent[:130]}")

    # --- ÉLAGAGE DÉTERMINISTE MULTI-DOMAINES & DOMINANCE DE RÉFUTATION ---
    kept_edges = []      # (s, rel, d, n_doms, prov)
    pruned_positive = [] # paires positives tuées par réfutation ou manque de consensus (<2 domaines)
    all_pairs = set(pair_pos_doms.keys()) | set(pair_neg_doms.keys())

    for pair in sorted(all_pairs):
        u, v = pair
        neg_d = pair_neg_doms.get(pair, set())
        pos_by_rel = pair_pos_doms.get(pair, {})
        all_pos_d: Set[str] = set()
        best_pos_rel = REL_IMPLIQUE
        best_pos_cnt = 0
        for r_id, dset in pos_by_rel.items():
            all_pos_d |= dset
            if len(dset) > best_pos_cnt:
                best_pos_cnt = len(dset)
                best_pos_rel = r_id

        n_neg = len(neg_d)
        n_pos = len(all_pos_d)

        # Règle W2/W3 : si >= 2 domaines réfutent OU conflit (n_neg >= n_pos et n_neg >= 1) -> TUER le positif !
        if n_neg >= 2 or (n_neg >= 1 and n_neg >= n_pos):
            if n_pos > 0:
                pruned_positive.append({
                    "pair": f"{u}<->{v}", "pos_doms": n_pos, "neg_doms": n_neg,
                    "reason": "PRUNED_BY_REFUTATION_CONFLICT",
                })
            if n_neg >= 2:
                pv = pair_prov.get((u, REL_CONTREDIT, v)) or pair_prov.get((v, REL_CONTREDIT, u), "")
                kept_edges.append((u, REL_CONTREDIT, v, n_neg, pv))
        elif n_pos >= 2:
            # Consensus multi-domaines positif sans contradiction majoritaire
            pv = pair_prov.get((u, best_pos_rel, v)) or pair_prov.get((v, best_pos_rel, u), "")
            kept_edges.append((u, best_pos_rel, v, n_pos, pv))
        elif n_pos == 1:
            pruned_positive.append({
                "pair": f"{u}<->{v}", "pos_doms": 1, "neg_doms": 0,
                "reason": "PRUNED_SINGLE_DOMAIN_ONLY",
            })

    # Garde G9-Learn sur les arêtes retenues
    if len(useful) >= 4 and kept_edges:
        lead_sing = anc_clean[0]
        idx_map = {tok: i for i, tok in enumerate(anc_clean)}
        covered = set()
        max_span = 0
        for s, r, d, cnt, _ in kept_edges:
            covered.add(s); covered.add(d)
            if s in idx_map and d in idx_map:
                max_span = max(max_span, abs(idx_map[s] - idx_map[d]))
        docs_3plus = sum(
            1 for doc in docs
            if sum(1 for _, rx in anc_res if rx.search(abz.norm_ascii(doc["text"][:4500]))) >= 3
        )
        if (lead_sing not in covered and len(covered) <= 2) or (docs_3plus == 0 and len(covered) <= 2 and max_span <= 1):
            return {
                "status": "BLOCKED_G9_INCOHERENT",
                "kept_edges": [],
                "pruned_positive": pruned_positive,
                "domains": domains,
                "n_docs": len(docs),
            }

    has_refute = any(r == REL_CONTREDIT for _, r, _, _, _ in kept_edges)
    has_pos = any(r != REL_CONTREDIT for _, r, _, _, _ in kept_edges)
    status = (
        "REFUTED_MYTH_CONTREDIT" if (has_refute and not has_pos) else
        ("MIXED_TENSION" if (has_refute and has_pos) else
         ("LEARNED_MULTI_DOMAIN" if has_pos else "PRUNED_TO_ABSTENTION"))
    )
    return {
        "status": status,
        "kept_edges": kept_edges,
        "pruned_positive": pruned_positive,
        "domains": domains,
        "n_docs": len(docs),
        "sent_pos": sent_pos_hits,
        "sent_refute": sent_refute_hits,
    }
