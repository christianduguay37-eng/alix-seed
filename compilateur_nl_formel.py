#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  ⚡🧭📐 COMPILATEUR LANGAGE NATUREL -> SOLVEURS FORMELS & CAUSALITÉ SIGNÉE (V17.0)
================================================================================
  Ferme les deux fossés entre la parole humaine (FR / EN) et la rigueur machine,
  100 % hors-ligne CPU (0 LLM, 0 GPU, 0 token) :

  1. COMPILATEUR LANGAGE NATUREL -> SOLVEURS FORMELS (`compiler_probleme_formel_nl`) :
     - Optimisation linéaire en français/anglais -> Poséidon `RevisedSimplex`
       (ex: « Maximiser 40 A + 30 B sous 2 A + 1 B <= 100 et 1 A + 2 B <= 80 »)
     - Ordonnancement temporel + contraintes logiques -> Hadès CDCL(T) + IDL
       (ex: « T1 finit au moins 3h avant T2, échéance max 8h, M1 incompatible avec M2, si M3 alors M2 »)
     - Combinatoire en phrase libre -> Hadès C99 Multi-Cœurs (N-Reines, Sudoku, Coloriage de graphe)
     - Algèbre / analyse / tautologies en phrase libre -> SymPy & Prouveur Propositionnel

  2. MOTEUR DE PROPAGATION CAUSALE SIGNÉE (+/-) & BOUCLES (`analyser_causalite_signee`) :
     - Extrait les arêtes causales orientées et signées (+1 amplification / -1 inhibition/prédation)
       depuis le texte FR/EN + le graphe `alix_think_csr.bin` (1,43M arêtes).
     - Propage les perturbations initiales (`X ↑` / `X ↓`) sur plusieurs sauts :
       ex: `prédateurs (↓) --[-]--> herbivores (↑) --[-]--> jeunes arbres (↓)`.
     - Détecte les cycles orientés et calcule leur produit de signes :
       * Produit = `+1` -> `BOUCLE_EMBALLEMENT` (rétroaction positive / cercle vicieux / effet rebond)
       * Produit = `-1` -> `BOUCLE_REGULATION` (rétroaction négative / homéostasie)
     - Identifie les contradictions causales (chemins opposés) et le nœud levier (`point_de_rupture`).
================================================================================
"""
from __future__ import annotations

import re
import unicodedata
from collections import deque
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple


# ==============================================================================
# PARTIE 1 — PROPAGATION CAUSALE SIGNÉE (+/-) & DÉTECTION DE BOUCLES (V17.0)
# ==============================================================================
@dataclass
class AreteCausaleSignee:
    src: str
    dst: str
    signe: int                    # +1 (même variation) ou -1 (variation inverse / inhibition)
    poids: float = 1.0
    origine: str = "TEXTE_EXPLICITE"


@dataclass
class BoucleRetroaction:
    cycle: List[str]              # ex: ["température", "résistance", "chaleur", "température"]
    produit_signes: int           # +1 ou -1
    type_boucle: str              # BOUCLE_EMBALLEMENT (+1) | BOUCLE_REGULATION (-1)


@dataclass
class AnalyseCausaleSignee:
    perturbations_initiales: Dict[str, int] = field(default_factory=dict)
    aretes: List[AreteCausaleSignee] = field(default_factory=list)
    variations_predites: Dict[str, int] = field(default_factory=dict)   # +1 hausse, -1 baisse, 0 conflit
    chemins_propagation: List[str] = field(default_factory=list)
    boucles_retroaction: List[BoucleRetroaction] = field(default_factory=list)
    contradictions_causales: List[str] = field(default_factory=list)
    point_de_rupture: Optional[str] = None

    @property
    def est_active(self) -> bool:
        return bool(self.aretes or self.perturbations_initiales or self.boucles_retroaction)


_WRAPPER_PREFIX_RE = re.compile(
    r"^(?:si\s+|quand\s+|lorsque\s+|supposons\s+que\s+|admettons\s+que\s+|"
    r"if\s+|when\s+|as\s+|suppose\s+(?:that\s+)?)?"
    r"(?:la\s+|le\s+|les\s+|l['’]|un\s+|une\s+|des\s+|du\s+|de\s+la\s+|de\s+l['’]|de\s+|d['’]|"
    r"the\s+|a\s+|an\s+)?"
    r"(?:(?:population|nombre|quantité|quantite|taux|niveau|volume|concentration|densité|densite|"
    r"pression|number|amount|level|rate|population|quantity|supply)\s+"
    r"(?:de\s+la\s+|de\s+l['’]|des\s+|du\s+|de\s+|d['’]|of\s+(?:the\s+)?)?)?"
    r"(?:la\s+|le\s+|les\s+|l['’]|un\s+|une\s+|des\s+|du\s+|the\s+)?",
    re.I,
)

_DIR_WRAPPER_NEG_RE = re.compile(
    r"^(?:la\s+|le\s+|une\s+|un\s+|the\s+|a\s+)?(?:baisse|diminution|chute|réduction|reduction|"
    r"perte|disparition|effondrement|manque|decrease|drop|decline|loss|reduction|shortage)\s+"
    r"(?:de\s+la\s+|de\s+l['’]|des\s+|du\s+|de\s+|d['’]|of\s+(?:the\s+)?|in\s+(?:the\s+)?)(.+)$",
    re.I,
)
_DIR_WRAPPER_POS_RE = re.compile(
    r"^(?:la\s+|le\s+|une\s+|un\s+|the\s+|a\s+)?(?:hausse|augmentation|croissance|explosion|"
    r"montée|montee|surchauffe|increase|rise|growth|surge)\s+"
    r"(?:de\s+la\s+|de\s+l['’]|des\s+|du\s+|de\s+|d['’]|of\s+(?:the\s+)?|in\s+(?:the\s+)?)(.+)$",
    re.I,
)

_CAUSAL_STOP_NODES = frozenset({
    "que", "qui", "quoi", "cela", "ceci", "ça", "ca", "il", "elle", "ils", "elles", "on",
    "it", "this", "that", "they", "which", "what", "how", "passe", "arrive", "effet",
    "impact", "conséquence", "consequence", "résultat", "resultat", "système", "systeme", "system",
})


def _strip_accents(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


def _singularize_word(w: str) -> str:
    wl = w.lower()
    if len(wl) <= 3:
        return wl
    if wl.endswith("ies") and len(wl) >= 5:
        return wl[:-3] + "y"
    if wl.endswith("ves") and len(wl) >= 5:
        return wl[:-3] + "f"
    if wl.endswith("aux") and len(wl) >= 5:
        return wl[:-3] + "al"
    if wl.endswith("s") and not wl.endswith(("ss", "us", "is", "os", "as")):
        return wl[:-1]
    return wl


def _clean_causal_span(raw: str) -> Tuple[str, int]:
    """
    Nettoie un syntagme nominal causal et retourne `(nom_canonique_affiché, multiplicateur_signe)`.
    Si le syntagme est « la baisse des récoltes », retourne `("récolte", -1)`.
    """
    s = (raw or "").strip(" \t\r\n.,;:!?()[]{}\"'«»")
    # Couper les queues interrogatives ou relatives parasites
    s = re.split(
        r"\b(?:que\s+se\s+passe|quel(?:le)?s?\s+(?:est|sont)|what\s+happens|which\s+causes|et\s+que\b|alors\s+que\b)\b",
        s,
        maxsplit=1,
        flags=re.I,
    )[0].strip(" ,;:!?-")
    mult = 1
    m_neg = _DIR_WRAPPER_NEG_RE.match(s)
    if m_neg:
        mult = -1
        s = m_neg.group(1).strip()
    else:
        m_pos = _DIR_WRAPPER_POS_RE.match(s)
        if m_pos:
            s = m_pos.group(1).strip()

    s = _WRAPPER_PREFIX_RE.sub("", s).strip(" ,;:!?-'’")
    # Retirer adverbes finaux éventuels ("fortement", "rapidement", "beaucoup", "significantly")
    s = re.sub(
        r"\s+\b(?:fortement|rapidement|beaucoup|légèrement|legerement|brutalement|fort|"
        r"rapidly|sharply|strongly|significantly|slightly|dramatically|vite)\b.*$",
        "",
        s,
        flags=re.I,
    ).strip()
    words = [w for w in re.findall(r"[A-Za-zÀ-ÿ0-9_\-]+", s.lower()) if w]
    if not words or len(words) > 4:
        return "", mult
    if len(words) == 1 and words[0] in _CAUSAL_STOP_NODES:
        return "", mult
    norm_words = [_singularize_word(w) for w in words]
    lbl = " ".join(norm_words)
    if len(lbl) < 2 or lbl in _CAUSAL_STOP_NODES:
        return "", mult
    return lbl, mult


def _node_key(lbl: str) -> str:
    return _strip_accents(lbl.lower().strip())


_POS_CHANGE_VERBS = (
    r"augmente(?:nt|r)?|monte(?:nt|r)?|grimpe(?:nt|r)?|croît|croit|croissent|explose(?:nt)?|"
    r"s['’]élève(?:nt)?|s['’]accroît|hausse|increases?|rises?|grows?|climbs?|spikes?|expands?"
)
_NEG_CHANGE_VERBS = (
    r"diminue(?:nt|r)?|baisse(?:nt|r)?|chute(?:nt|r)?|recule(?:nt)?|décline(?:nt)?|decline(?:nt)?|"
    r"disparaît|disparait|disparaissent|s['’]effondre(?:nt)?|manque(?:nt)?|"
    r"decreases?|drops?|falls?|declines?|shrinks?|disappears?|plummets?"
)

_COVAR_RE = re.compile(
    rf"(?:quand|lorsque|si|plus|moins|when|if|as|whenever)\s+"
    rf"([^,;:.!?]{{2,48}}?)\s+({_POS_CHANGE_VERBS}|{_NEG_CHANGE_VERBS})\s*"
    rf"(?:,\s*(?:alors\s+|plus\s+|moins\s+|then\s+)?|\s+alors\s+|\s+then\s+)"
    rf"([^,;:.!?]{{2,48}}?)\s+({_POS_CHANGE_VERBS}|{_NEG_CHANGE_VERBS})",
    re.I,
)

_PLUS_MOINS_RE = re.compile(
    r"\b(plus|moins|more|fewer|less)\s+(?:il\s+y\s+a\s+(?:de|d['’])\s*|de\s+|d['’]|there\s+(?:is|are)\s+)?"
    r"([^,;:.!?]{2,36}?)\s*,\s*(plus|moins|more|fewer|less)\s+"
    r"(?:il\s+y\s+a\s+(?:de|d['’])\s*|de\s+|d['’]|there\s+(?:is|are)\s+)?([^,;:.!?]{2,36})",
    re.I,
)

_POS_CAUSAL_VERB_RE = (
    r"augmente(?:nt)?|accroît|accroit|accroissent|amplifie(?:nt)?|favorise(?:nt)?|stimule(?:nt)?|"
    r"entraîne(?:nt)?|entraine(?:nt)?|provoque(?:nt)?|génère(?:nt)?|genere(?:nt)?|produit|produisent|"
    r"cause(?:nt)?|élève(?:nt)?|eleve(?:nt)?|accélère(?:nt)?|accelere(?:nt)?|réchauffe(?:nt)?|rechauffe(?:nt)?|"
    r"alimente(?:nt)?|fait\s+(?:monter|augmenter|grimper|croître)|"
    r"increases?|raises?|boosts?|amplifies?|promotes?|stimulates?|causes?|leads?\s+to|"
    r"produces?|generates?|accelerates?|triggers?|heats?"
)

_NEG_CAUSAL_VERB_RE = (
    r"diminue(?:nt)?|réduit|reduit|réduisent|reduisent|abaisse(?:nt)?|freine(?:nt)?|bloque(?:nt)?|"
    r"empêche(?:nt)?|empeche(?:nt)?|inhibe(?:nt)?|limite(?:nt)?|consomme(?:nt)?|mange(?:nt)?|"
    r"dévore(?:nt)?|devore(?:nt)?|broute(?:nt)?|chasse(?:nt)?|tue(?:nt)?|détruit|detruit|détruisent|"
    r"absorbe(?:nt)?|refroidit|refroidissent|épuise(?:nt)?|epuise(?:nt)?|affaiblit|affaiblissent|"
    r"fait\s+(?:baisser|diminuer|chuter|reculer)|"
    r"decreases?|reduces?|lowers?|inhibits?|prevents?|blocks?|limits?|consumes?|eats?|"
    r"preys?\s+on|prey\s+on|hunts?|kills?|destroys?|absorbs?|cools?|depletes?|suppresses?|weakens?"
)

_DIRECT_VERB_EDGE_RE = re.compile(
    rf"^([^,;:.!?]{{2,45}}?)\s+({_POS_CAUSAL_VERB_RE}|{_NEG_CAUSAL_VERB_RE})\s+([^,;:.!?]{{2,50}})$",
    re.I,
)

_ARROW_EDGE_RE = re.compile(
    r"([A-Za-zÀ-ÿ0-9_\s]{2,32}?)\s*(?:-\(\+\)->|--\+-->|=>|->|→)\s*([A-Za-zÀ-ÿ0-9_\s]{2,32}?)(\s*[↑↓+\-])?(?=$|[;,.|])"
    r"|([A-Za-zÀ-ÿ0-9_\s]{2,32}?)\s*(?:-\(-\)->|--->-|--\--->)\s*([A-Za-zÀ-ÿ0-9_\s]{2,32})",
    re.I,
)

_PERTURB_IF_RE = re.compile(
    rf"(?:^|[.?!;]\s*|\b(?:si|supposons\s+que|if|suppose)\s+)([^,;:.!?]{{2,42}}?)\s+({_POS_CHANGE_VERBS}|{_NEG_CHANGE_VERBS})\b",
    re.I,
)
_PERTURB_NOUN_RE = re.compile(
    r"\b(baisse|diminution|chute|disparition|effondrement|réduction|reduction|perte|"
    r"decrease|drop|decline|loss|removal|"
    r"hausse|augmentation|explosion|surchauffe|montée|montee|increase|rise|surge)\s+"
    r"(?:de\s+la\s+|de\s+l['’]|des\s+|du\s+|de\s+|d['’]|of\s+(?:the\s+)?|in\s+(?:the\s+)?)([A-Za-zÀ-ÿ][A-Za-zÀ-ÿ\s\-]{1,32}?)(?=$|[,.?!;]|(?:\s+(?:dans|sur|en|au|aux|in|on|at)\b))",
    re.I,
)


def _dir_sign_from_verb(v: str) -> int:
    return -1 if re.fullmatch(_NEG_CHANGE_VERBS, v.strip(), flags=re.I) else +1


def analyser_causalite_signee(
    enonce: str,
    csr: Any = None,
    pont_fr_en: Any = None,
    ancres: Optional[Sequence[str]] = None,
) -> AnalyseCausaleSignee:
    """
    Extrait le graphe causal signé (+/-), propage les perturbations initiales
    et détecte les boucles de rétroaction (`BOUCLE_EMBALLEMENT` vs `BOUCLE_REGULATION`).
    """
    txt = (enonce or "").strip()
    if not txt:
        return AnalyseCausaleSignee()

    key_to_label: Dict[str, str] = {}
    edges_map: Dict[Tuple[str, str], AreteCausaleSignee] = {}
    covar_spans: List[Tuple[int, int]] = []

    def _reg_node(lbl: str) -> str:
        k = _node_key(lbl)
        if k not in key_to_label:
            key_to_label[k] = lbl
        return k

    def _add_edge(u_lbl: str, v_lbl: str, sgn: int, poids: float = 1.0, origine: str = "TEXTE_EXPLICITE") -> None:
        if not u_lbl or not v_lbl or sgn == 0:
            return
        ku, kv = _reg_node(u_lbl), _reg_node(v_lbl)
        if ku == kv:
            return
        prev = edges_map.get((ku, kv))
        if prev is None or (prev.origine != "TEXTE_EXPLICITE" and origine == "TEXTE_EXPLICITE"):
            edges_map[(ku, kv)] = AreteCausaleSignee(
                src=key_to_label[ku],
                dst=key_to_label[kv],
                signe=1 if sgn > 0 else -1,
                poids=poids,
                origine=origine,
            )

    # 1. Règles de co-variation (« Quand X augmente, Y diminue » / « Plus de X, moins de Y »)
    for m in _COVAR_RE.finditer(txt):
        covar_spans.append(m.span())
        u, mu = _clean_causal_span(m.group(1))
        du = _dir_sign_from_verb(m.group(2)) * mu
        v, mv = _clean_causal_span(m.group(3))
        dv = _dir_sign_from_verb(m.group(4)) * mv
        _add_edge(u, v, du * dv, 1.0, "TEXTE_EXPLICITE")

    for m in _PLUS_MOINS_RE.finditer(txt):
        covar_spans.append(m.span())
        q1 = -1 if m.group(1).lower() in ("moins", "fewer", "less") else +1
        u, mu = _clean_causal_span(m.group(2))
        q2 = -1 if m.group(3).lower() in ("moins", "fewer", "less") else +1
        v, mv = _clean_causal_span(m.group(4))
        _add_edge(u, v, (q1 * mu) * (q2 * mv), 1.0, "TEXTE_EXPLICITE")

    # 2. Clauses directes « X [verbe causal +/-] Y » (découpage par phrases / conjonctions)
    #    Supporte aussi les chaînes en cascade « ce qui augmente Z » / « which reduces Z » !
    raw_clauses = re.split(
        r"[.!?;]+|\s*,\s*(?=(?:et|mais|tandis\s+que|alors\s+que|ce\s+qui|and|while|which)\b)|\s+\b(?:et\s+ensuite|puis|tandis\s+que)\b\s+",
        txt,
    )
    last_dst_lbl = ""
    for cl in raw_clauses:
        cl_s = cl.strip(" ,")
        if not cl_s or re.search(r"\b(?:ne\s+\w+\s+pas|n['’]\w+\s+pas|does\s+not|doesn['’]t|do\s+not|cannot)\b", cl_s, re.I):
            continue
        # Ignorer si c'est déjà une règle conditionnelle complète `Quand X augmente, Y ...`
        if _COVAR_RE.search(cl_s) or _PLUS_MOINS_RE.search(cl_s):
            continue
        # Gérer les relatives de chaîne : « ce qui augmente la chaleur » / « which reduces Y »
        m_rel = re.match(
            rf"^(?:et\s+)?(?:ce\s+qui|which|this)\s+({_POS_CAUSAL_VERB_RE}|{_NEG_CAUSAL_VERB_RE})\s+(.+)$",
            cl_s,
            re.I,
        )
        if m_rel and last_dst_lbl:
            v_str = m_rel.group(1)
            vsgn = -1 if re.fullmatch(_NEG_CAUSAL_VERB_RE, v_str.strip(), re.I) else +1
            dst_lbl, mdst = _clean_causal_span(m_rel.group(2))
            if dst_lbl:
                _add_edge(last_dst_lbl, dst_lbl, vsgn * mdst, 1.0, "TEXTE_EXPLICITE")
                last_dst_lbl = dst_lbl
            continue

        cl_clean = re.sub(r"^(?:et|puis|ensuite|donc|ainsi|car|parce\s+que|and|then|because)\s+", "", cl_s, flags=re.I)
        m_dv = _DIRECT_VERB_EDGE_RE.match(cl_clean)
        if m_dv:
            src_lbl, msrc = _clean_causal_span(m_dv.group(1))
            v_str = m_dv.group(2)
            vsgn = -1 if re.fullmatch(_NEG_CAUSAL_VERB_RE, v_str.strip(), re.I) else +1
            dst_lbl, mdst = _clean_causal_span(m_dv.group(3))
            if src_lbl and dst_lbl:
                _add_edge(src_lbl, dst_lbl, msrc * vsgn * mdst, 1.0, "TEXTE_EXPLICITE")
                last_dst_lbl = dst_lbl

    # 3. Notation fléchée explicite (`A -(+)-> B`, `A -(-)-> B`)
    for m in _ARROW_EDGE_RE.finditer(txt):
        if m.group(1) and m.group(2):
            u, mu = _clean_causal_span(m.group(1))
            v, mv = _clean_causal_span(m.group(2))
            tail = (m.group(3) or "").strip()
            sgn = -1 if tail in ("↓", "-") else +1
            _add_edge(u, v, mu * mv * sgn, 1.0, "TEXTE_EXPLICITE")
        elif m.group(4) and m.group(5):
            u, mu = _clean_causal_span(m.group(4))
            v, mv = _clean_causal_span(m.group(5))
            _add_edge(u, v, -1 * mu * mv, 1.0, "TEXTE_EXPLICITE")

    # 4. Perturbations initiales (`Si les prédateurs diminuent...`, `Baisse des prédateurs`, `X ↑`)
    perturb: Dict[str, int] = {}

    def _in_covar(pos: int) -> bool:
        return any(a <= pos < b for a, b in covar_spans)

    for m in _PERTURB_IF_RE.finditer(txt):
        if _in_covar(m.start()):
            continue
        u, mu = _clean_causal_span(m.group(1))
        if u:
            ku = _reg_node(u)
            perturb[ku] = _dir_sign_from_verb(m.group(2)) * mu

    for m in _PERTURB_NOUN_RE.finditer(txt):
        if _in_covar(m.start()):
            continue
        kw = m.group(1).lower()
        sgn = -1 if kw in (
            "baisse", "diminution", "chute", "disparition", "effondrement",
            "réduction", "reduction", "perte", "decrease", "drop", "decline", "loss", "removal",
        ) else +1
        u, mu = _clean_causal_span(m.group(2))
        if u:
            ku = _reg_node(u)
            perturb.setdefault(ku, sgn * mu)

    for m_sym in re.finditer(r"\b([A-Za-zÀ-ÿ][A-Za-zÀ-ÿ0-9_]{1,24})\s*([↑↓])", txt):
        u, _ = _clean_causal_span(m_sym.group(1))
        if u:
            ku = _reg_node(u)
            perturb.setdefault(ku, +1 if m_sym.group(2) == "↑" else -1)

    # 5. Enrichissement secondaire prudent depuis `NavigateurCSR2D` (`alix_think_csr.bin` 1,43M arêtes)
    #    uniquement si le graphe CSR est attaché et sur les ancres focales à haute confiance
    if csr is not None and getattr(csr, "ready", False) and ancres:
        for tok in list(ancres)[:4]:
            tl = tok.lower().strip()
            q_terms = [tl]
            if pont_fr_en is not None:
                trs = pont_fr_en.traduire_mot(tl, max_out=1)
                if trs:
                    q_terms = [trs[0]]
            for qt in q_terms:
                try:
                    caus = csr.explorer_horizontal_causal(qt, max_out=4)
                except Exception:
                    caus = []
                for dst_lbl, rel, conf in caus:
                    if conf < 0.82:
                        continue
                    if rel in ("CAUSE", "IMPLIQUE"):
                        _add_edge(tl, dst_lbl, +1, round(float(conf) * 0.65, 3), "CSR_1.43M")
                    elif rel in ("CONTREDIT", "OPPOSE_AXE", "EXCLUT"):
                        _add_edge(tl, dst_lbl, -1, round(float(conf) * 0.65, 3), "CSR_1.43M")

    aretes = list(edges_map.values())
    if not aretes and not perturb:
        return AnalyseCausaleSignee()

    # Construire liste d'adjacence par clé canonique
    adj: Dict[str, List[Tuple[str, int, str]]] = {}
    deg_map: Dict[str, int] = {}
    for (ku, kv), ar in edges_map.items():
        adj.setdefault(ku, []).append((kv, ar.signe, ar.origine))
        deg_map[ku] = deg_map.get(ku, 0) + 1
        deg_map[kv] = deg_map.get(kv, 0) + 1

    # 6. Détection des boucles de rétroaction (cycles élémentaires dirigés jusqu'à longueur 6)
    seen_cycles: Set[Tuple[str, ...]] = set()
    boucles: List[BoucleRetroaction] = []
    nodes_sorted = sorted(adj.keys())
    for start in nodes_sorted:
        stack: List[Tuple[str, List[str], int]] = [(start, [start], 1)]
        while stack:
            curr, path, prod = stack.pop()
            if len(path) > 6:
                continue
            for nxt, esgn, orig in adj.get(curr, []):
                # Les boucles système sont évaluées sur les arêtes explicites (ou mixtes fortes)
                if orig != "TEXTE_EXPLICITE" and len(edges_map) >= 2:
                    continue
                if nxt == start and len(path) >= 2:
                    # Rotation canonique du cycle pour déduplication
                    min_idx = min(range(len(path)), key=lambda i: path[i])
                    canon = tuple(path[min_idx:] + path[:min_idx])
                    if canon not in seen_cycles:
                        seen_cycles.add(canon)
                        p_tot = prod * esgn
                        cyc_disp = [key_to_label[k] for k in path] + [key_to_label[start]]
                        boucles.append(BoucleRetroaction(
                            cycle=cyc_disp,
                            produit_signes=p_tot,
                            type_boucle="BOUCLE_EMBALLEMENT" if p_tot > 0 else "BOUCLE_REGULATION",
                        ))
                elif nxt not in path and nxt > start:
                    stack.append((nxt, path + [nxt], prod * esgn))

    # Si une boucle existe sans perturbation initiale explicite, simuler une hausse (+1) de l'entrée du cycle
    if not perturb and boucles:
        first_k = _node_key(boucles[0].cycle[0])
        if first_k in key_to_label:
            perturb[first_k] = +1

    # 7. Propagation signée multi-sauts (BFS sur chemins simples) + détection de contradictions causales
    pred_signs: Dict[str, Set[int]] = {k: {s} for k, s in perturb.items()}
    chemins_txt: List[str] = []
    q_bfs = deque()
    for k0, s0 in perturb.items():
        arrow0 = "↑" if s0 > 0 else "↓"
        q_bfs.append((k0, s0, [k0], f"{key_to_label.get(k0, k0)} ({arrow0})"))

    while q_bfs:
        curr, s_curr, visited, trace_s = q_bfs.popleft()
        if len(visited) >= 6:
            continue
        for nxt, esgn, orig in adj.get(curr, []):
            if orig == "CSR_1.43M" and len(visited) >= 3:
                continue
            s_nxt = s_curr * esgn
            op_s = "+" if esgn > 0 else "-"
            arrow_n = "↑" if s_nxt > 0 else "↓"
            step_trace = f"{trace_s} --[{op_s}]--> {key_to_label.get(nxt, nxt)} ({arrow_n})"
            if nxt in visited:
                if nxt == visited[0] and len(visited) >= 2:
                    chemins_txt.append(step_trace + " [BOUCLE]")
                continue
            pred_signs.setdefault(nxt, set()).add(s_nxt)
            chemins_txt.append(step_trace)
            q_bfs.append((nxt, s_nxt, visited + [nxt], step_trace))

    variations_out: Dict[str, int] = {}
    contradictions: List[str] = []
    for k, sset in pred_signs.items():
        lbl = key_to_label.get(k, k)
        if +1 in sset and -1 in sset:
            variations_out[lbl] = 0
            contradictions.append(
                f"Conflit causal sur « {lbl} » : chemins simultanément amplificateur (+1) et inhibiteur (-1)."
            )
        else:
            variations_out[lbl] = next(iter(sset))

    # Garder les chemins maximaux les plus informatifs (sans sous-préfixes redondants)
    chemins_filtres: List[str] = []
    for ch in sorted(chemins_txt, key=len, reverse=True):
        if not any(ch != other and other.startswith(ch) for other in chemins_filtres):
            chemins_filtres.append(ch)
    chemins_filtres.reverse()

    # Point de rupture (nœud levier dans une boucle d'emballement en priorité, sinon nœud de centralité max)
    rupture: Optional[str] = None
    if boucles:
        emb = [b for b in boucles if b.type_boucle == "BOUCLE_EMBALLEMENT"] or boucles
        cyc_keys = [_node_key(x) for x in emb[0].cycle[:-1]]
        best_k = max(cyc_keys, key=lambda k: deg_map.get(k, 0))
        rupture = key_to_label.get(best_k, best_k)
    elif deg_map:
        best_k = max(deg_map.keys(), key=lambda k: deg_map[k])
        rupture = key_to_label.get(best_k, best_k)

    perturb_disp = {key_to_label.get(k, k): v for k, v in perturb.items()}
    return AnalyseCausaleSignee(
        perturbations_initiales=perturb_disp,
        aretes=aretes,
        variations_predites=variations_out,
        chemins_propagation=chemins_filtres[:8],
        boucles_retroaction=boucles,
        contradictions_causales=contradictions,
        point_de_rupture=rupture,
    )


# ==============================================================================
# PARTIE 2 — COMPILATEUR LANGAGE NATUREL (FR / EN) -> SOLVEURS FORMELS (V17.0)
# ==============================================================================
@dataclass
class SpecificationFormelleCompilee:
    """Spécification exécutable produite par le compilateur NL -> Solveurs Formels."""
    famille: str                          # POSEIDON_LP | HADES_CNF_IDL | N_REINES | SUDOKU | COLORIAGE | SYMPY | LOGIQUE
    parametres: Dict[str, Any]
    source_compilee: str


_LP_TERM_RE = re.compile(r"([+\-]?\s*\d+(?:[.,]\d+)?|[+\-])?\s*\*?\s*([A-Za-z][A-Za-z0-9_]{0,15})")
_LP_STOP_VARS = frozenset({
    "max", "min", "maximiser", "minimiser", "maximize", "minimize", "sous", "avec", "et", "ou",
    "and", "or", "with", "subject", "to", "les", "des", "contraintes", "constraints", "profit",
    "cout", "coût", "cost", "objectif", "objective", "fonction", "function", "tel", "que", "such",
    "where", "pour", "par", "heure", "heures", "jours", "kg", "usd", "cad", "eur",
})


def _parse_linear_expr(expr_str: str) -> Dict[str, float]:
    """Parse une combinaison linéaire (`40 A + 30 B`, `2*x1 - 1.5*x2 + y`) -> `{var: coeff}`."""
    s = expr_str.strip()
    coeffs: Dict[str, float] = {}
    for m in _LP_TERM_RE.finditer(s):
        raw_c = (m.group(1) or "").replace(" ", "").replace(",", ".")
        var = m.group(2).strip()
        if var.lower() in _LP_STOP_VARS:
            continue
        if raw_c in ("", "+"):
            val = 1.0
        elif raw_c == "-":
            val = -1.0
        else:
            try:
                val = float(raw_c)
            except ValueError:
                continue
        coeffs[var] = coeffs.get(var, 0.0) + val
    return {k: v for k, v in coeffs.items() if abs(v) > 1e-12}


def _try_compile_lp(txt: str) -> Optional[SpecificationFormelleCompilee]:
    """Détecte et compile un programme d'optimisation linéaire en français ou anglais vers Poséidon Simplexe."""
    m_obj = re.search(
        r"\b(maximiser|maximise[rz]?|maximize|profit\s+maximal\s*(?:de|:|=)|"
        r"minimiser|minimise[rz]?|minimize|co[uû]t\s+minimal\s*(?:de|:|=))\b"
        r"[^0-9A-Za-z+\-]*(?:le\s+profit\s+|le\s+gain\s+|le\s+co[uû]t\s+|la\s+fonction\s+|z\s*=\s*)?"
        r"([+\-]?\s*\d*(?:[.,]\d+)?\s*\*?\s*[A-Za-z][A-Za-z0-9_]*(?:\s*[+\-]\s*\d*(?:[.,]\d+)?\s*\*?\s*[A-Za-z][A-Za-z0-9_]*)+)",
        txt,
        re.I,
    )
    if not m_obj:
        return None

    kw = m_obj.group(1).lower()
    objectif = "min" if kw.startswith(("min", "co")) else "max"
    obj_map = _parse_linear_expr(m_obj.group(2))
    if len(obj_map) < 2:
        return None

    rest = txt[m_obj.end():]
    # Normaliser les tournures françaises/anglaises d'inégalité (« au plus 100 », « ne dépasse pas 80 », « at most 50 »)
    rest_norm = re.sub(
        r"\s+(?:au\s+plus|ne\s+dépasse(?:nt)?\s+pas|maximum(?:\s+de)?|at\s+most|no\s+more\s+than)\s+(-?\d+(?:[.,]\d+)?)",
        r" <= \1",
        rest,
        flags=re.I,
    )
    rest_norm = re.sub(
        r"\s+(?:au\s+moins|minimum(?:\s+de)?|at\s+least)\s+(-?\d+(?:[.,]\d+)?)",
        r" >= \1",
        rest_norm,
        flags=re.I,
    )

    ineq_re = re.compile(
        r"([0-9A-Za-z_.,*+\-\s]{3,80}?)\s*(<=|≤|>=|≥)\s*(-?\d+(?:[.,]\d+)?)"
    )
    var_order: List[str] = list(obj_map.keys())
    raw_rows: List[Tuple[Dict[str, float], float]] = []

    for m_in in ineq_re.finditer(rest_norm):
        lhs_str = m_in.group(1)
        # Couper au dernier séparateur de clause (virgule, point-virgule, 'et', 'and', ':')
        lhs_str = re.split(r"(?:[;:]|,\s*|\b(?:et|and|avec|sous|contraintes?|where|subject\s+to)\b)", lhs_str, flags=re.I)[-1].strip()
        op = m_in.group(2)
        rhs = float(m_in.group(3).replace(",", "."))
        row_map = _parse_linear_expr(lhs_str)
        if not row_map:
            continue
        # Ignorer les bornes triviales de non-négativité `x >= 0` déjà implicites dans le Simplexe
        if op in (">=", "≥") and len(row_map) == 1 and abs(rhs) < 1e-12 and next(iter(row_map.values())) > 0:
            continue
        if op in (">=", "≥"):
            row_map = {k: -v for k, v in row_map.items()}
            rhs = -rhs
        for v in row_map:
            if v not in var_order:
                var_order.append(v)
        raw_rows.append((row_map, rhs))

    if not raw_rows:
        return None
    # Poséidon `RevisedSimplex` opère en base réalisable standard `b >= 0`
    if any(rhs < -1e-9 for _, rhs in raw_rows):
        return None

    c_vec = [float(obj_map.get(v, 0.0)) for v in var_order]
    A_mat = [[float(rm.get(v, 0.0)) for v in var_order] for rm, _ in raw_rows]
    b_vec = [float(rhs) for _, rhs in raw_rows]

    return SpecificationFormelleCompilee(
        famille="POSEIDON_LP",
        parametres={"c": c_vec, "A": A_mat, "b": b_vec, "noms": var_order, "objectif": objectif},
        source_compilee=f"{objectif.upper()}({m_obj.group(2).strip()}) sous {len(A_mat)} contraintes linéaires sur {var_order}",
    )


_BOOL_STOP = frozenset({
    "si", "alors", "et", "ou", "pas", "non", "ne", "peut", "avec", "sont", "est", "une", "un",
    "les", "des", "dans", "pour", "par", "sur", "que", "qui", "au", "moins", "parmi", "entre",
    "if", "then", "and", "or", "not", "cannot", "with", "are", "is", "the", "at", "least", "one", "of",
    "tache", "tâche", "taches", "tâches", "machine", "machines", "module", "modules",
})


def _valid_var_tok(t: str) -> bool:
    tl = t.strip().lower()
    return bool(re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,18}", t.strip())) and tl not in _BOOL_STOP


def _try_compile_cnf_idl(txt: str) -> Optional[SpecificationFormelleCompilee]:
    """
    Compile un problème en français/anglais mêlant ordonnancement temporel (Difference Logic `x - y <= c`)
    et contraintes logiques booléennes (incompatibilités, implications, disjonctions, obligations)
    vers Hadès CDCL(T).
    """
    dures: List[List[str]] = []
    diffs: List[Dict[str, Any]] = []
    idl_vars: Set[str] = set()
    has_nonneg_time = False

    # --- A. CONTRAINTES TEMPORELLES / DIFFERENCE LOGIC (IDL) ---
    # 1. « T1 finit/démarre au moins 3h avant T2 » / « T1 3 heures avant T2 »
    for m in re.finditer(
        r"\b([A-Za-z][A-Za-z0-9_]{0,15})\b\s+"
        r"(?:(?:finit|termine|commence|démarre|demarre|passe|s['’]exécute|est|finishes|starts|runs)\s+)?"
        r"(?:au\s+moins\s+|at\s+least\s+)?(\d+)\s*(?:h|heures?|hours?|min|minutes?|j|jours?|days?|s)\s+"
        r"(avant|après|apres|before|after)\s+\b([A-Za-z][A-Za-z0-9_]{0,15})\b",
        txt,
        re.I,
    ):
        a, k, rel, b = m.group(1), int(m.group(2)), m.group(3).lower(), m.group(4)
        if _valid_var_tok(a) and _valid_var_tok(b):
            idl_vars.update((a, b))
            has_nonneg_time = True
            if rel in ("avant", "before"):
                diffs.append({"x": a, "y": b, "c": -k})
            else:
                diffs.append({"x": b, "y": a, "c": -k})

    # 2. Ordre strict avec ou sans durée entre parenthèses : « A doit finir avant B (3h) », « B avant C (4h) », « T1 précède T2 »
    for m in re.finditer(
        r"\b([A-Za-z][A-Za-z0-9_]{0,15})\b\s+"
        r"(?:précède|precede|(?:doit\s+(?:finir|passer|venir|tourner)\s+)?avant|must\s+(?:precede|finish\s+before)|before)\s+"
        r"\b([A-Za-z][A-Za-z0-9_]{0,15})\b(?:\s*\((\d+)\s*(?:h|heures?|hours?|min|j|s)?\))?",
        txt,
        re.I,
    ):
        a, b = m.group(1), m.group(2)
        k = int(m.group(3)) if m.group(3) else 1
        if _valid_var_tok(a) and _valid_var_tok(b) and a != b:
            idl_vars.update((a, b))
            has_nonneg_time = True
            diffs.append({"x": a, "y": b, "c": -k})

    # 2b. Implications & faits booléens explicites : « A -> B », « C -> non A », « A est vrai »
    for m in re.finditer(
        r"\b([A-Za-z][A-Za-z0-9_]{0,15})\b\s*(?:->|=>|implique)\s*(non\s+|~|!)?\b([A-Za-z][A-Za-z0-9_]{0,15})\b",
        txt,
        re.I,
    ):
        a, neg_b, b = m.group(1), bool(m.group(2)), m.group(3)
        if _valid_var_tok(a) and _valid_var_tok(b):
            dures.append([f"-{a}", f"-{b}" if neg_b else b])
    for m in re.finditer(
        r"\b([A-Za-z][A-Za-z0-9_]{0,15})\b\s+est\s+(vrai|true|faux|false)\b",
        txt,
        re.I,
    ):
        a, val = m.group(1), m.group(2).lower()
        if _valid_var_tok(a):
            dures.append([a if val in ("vrai", "true") else f"-{a}"])

    # 3. Inégalités de différences explicites : `T1 + 3 <= T2`, `T1 - T2 <= -3`, `T3 <= 8`, `T1 >= 1`
    for m in re.finditer(
        r"\b([A-Za-z][A-Za-z0-9_]{0,15})\s*\+\s*(\d+)\s*(?:<=|≤)\s*([A-Za-z][A-Za-z0-9_]{0,15})\b",
        txt,
    ):
        a, k, b = m.group(1), int(m.group(2)), m.group(3)
        if _valid_var_tok(a) and _valid_var_tok(b):
            idl_vars.update((a, b))
            diffs.append({"x": a, "y": b, "c": -k})

    for m in re.finditer(
        r"\b([A-Za-z][A-Za-z0-9_]{0,15})\s*-\s*([A-Za-z][A-Za-z0-9_]{0,15})\s*(?:<=|≤)\s*(-?\d+)\b",
        txt,
    ):
        a, b, c_val = m.group(1), m.group(2), int(m.group(3))
        if _valid_var_tok(a) and _valid_var_tok(b):
            idl_vars.update((a, b))
            diffs.append({"x": a, "y": b, "c": c_val})

    # Bornes individuelles `X <= 8` ou `X >= 2` (seulement si pas précédé d'un `+` ou `*` de LP)
    for m in re.finditer(
        r"(?<![+\-*0-9])\b([A-Za-z][A-Za-z0-9_]{0,15})\s*(<=|≤|>=|≥)\s*(-?\d+)\b",
        txt,
    ):
        v, op, val = m.group(1), m.group(2), int(m.group(3))
        if _valid_var_tok(v):
            idl_vars.add(v)
            if op in ("<= ", "<=", "≤"):
                diffs.append({"x": v, "y": None, "c": val})
            else:
                diffs.append({"x": None, "y": v, "c": -val})

    # 4. Échéance / deadline globale (« échéance max 8h », « deadline 10h », « tout finir en 8 heures max »)
    m_dl = re.search(
        r"\b(?:échéance|echeance|deadline|horizon|fin\s+maximale|durée\s+totale\s+max(?:imale)?)\s*"
        r"(?:max(?:imale)?\s*)?(?:de\s+|=\s*|:\s*|<=?\s*)?(\d+)\s*(?:h|heures?|hours?|min|j|jours?|days?)?\b",
        txt,
        re.I,
    )
    if m_dl and idl_vars:
        dl_val = int(m_dl.group(1))
        has_nonneg_time = True
        for v in sorted(idl_vars):
            diffs.append({"x": v, "y": None, "c": dl_val})

    if has_nonneg_time and idl_vars:
        for v in sorted(idl_vars):
            if not any(d.get("x") is None and d.get("y") == v for d in diffs):
                diffs.append({"x": None, "y": v, "c": 0})

    # --- B. CONTRAINTES LOGIQUES BOOLÉENNES (CNF) ---
    # 1. Incompatibilités / exclusions mutuelles
    for m in re.finditer(
        r"\b([A-Za-z][A-Za-z0-9_]{0,15})\s+(?:et|and|avec|with)\s+([A-Za-z][A-Za-z0-9_]{0,15})\s+"
        r"(?:sont\s+)?(?:incompatibles|mutuellement\s+exclusifs|ne\s+peuvent\s+pas\s+(?:coexister|tourner\s+ensemble)|"
        r"are\s+incompatible|cannot\s+run\s+together)\b",
        txt,
        re.I,
    ):
        a, b = m.group(1), m.group(2)
        if _valid_var_tok(a) and _valid_var_tok(b):
            dures.append([f"-{a}", f"-{b}"])

    for m in re.finditer(
        r"\b([A-Za-z][A-Za-z0-9_]{0,15})\s+"
        r"(?:ne\s+peut\s+pas\s+(?:tourner|fonctionner|coexister|être\s+actif|être\s+choisi|aller)\s+avec|"
        r"est\s+incompatible\s+avec|exclut|cannot\s+(?:run|coexist|work)\s+with|excludes)\s+"
        r"([A-Za-z][A-Za-z0-9_]{0,15})\b",
        txt,
        re.I,
    ):
        a, b = m.group(1), m.group(2)
        if _valid_var_tok(a) and _valid_var_tok(b):
            dures.append([f"-{a}", f"-{b}"])

    for m in re.finditer(
        r"\b(?:pas\s+à\s+la\s+fois|jamais\s+ensemble|not\s+both)\s+([A-Za-z][A-Za-z0-9_]{0,15})\s+(?:et|and)\s+([A-Za-z][A-Za-z0-9_]{0,15})\b",
        txt,
        re.I,
    ):
        a, b = m.group(1), m.group(2)
        if _valid_var_tok(a) and _valid_var_tok(b):
            dures.append([f"-{a}", f"-{b}"])

    # 2. Implications (« si A alors B », « si A alors pas C », « A requiert/implique B »)
    for m in re.finditer(
        r"\b(?:si|if)\s+([A-Za-z][A-Za-z0-9_]{0,15})\s*(?:est\s+(?:actif|choisi|vrai)\s+|tourne\s+|is\s+(?:active|true)\s+)?"
        r"(?:,\s*)?(?:alors|then)\s+(non\s+|pas\s+|not\s+)?([A-Za-z][A-Za-z0-9_]{0,15})\b",
        txt,
        re.I,
    ):
        a, neg_b, b = m.group(1), bool(m.group(2)), m.group(3)
        if _valid_var_tok(a) and _valid_var_tok(b):
            dures.append([f"-{a}", f"-{b}" if neg_b else b])

    for m in re.finditer(
        r"\b([A-Za-z][A-Za-z0-9_]{0,15})\s+(?:implique|requiert|nécessite|necessite|exige|implies|requires)\s+"
        r"(non\s+|pas\s+|not\s+)?([A-Za-z][A-Za-z0-9_]{0,15})\b",
        txt,
        re.I,
    ):
        a, neg_b, b = m.group(1), bool(m.group(2)), m.group(3)
        if _valid_var_tok(a) and _valid_var_tok(b):
            dures.append([f"-{a}", f"-{b}" if neg_b else b])

    # 3. Disjonctions (« au moins un(e) parmi A, B, C », « at least one of A, B, C »)
    for m in re.finditer(
        r"\b(?:au\s+moins\s+un(?:e)?\s+(?:parmi|entre|de|des)|at\s+least\s+one\s+(?:of|among))\s+"
        r"([A-Za-z0-9_]+(?:\s*(?:,|ou|et|or|and)\s*[A-Za-z0-9_]+)+)",
        txt,
        re.I,
    ):
        toks = [t for t in re.findall(r"[A-Za-z][A-Za-z0-9_]{0,15}", m.group(1)) if _valid_var_tok(t)]
        if len(toks) >= 2:
            dures.append(toks)

    # 4. Faits unitaires forcés (« A est obligatoire / actif », « B est interdit / en panne »)
    for m in re.finditer(
        r"\b([A-Za-z][A-Za-z0-9_]{0,15})\s+(?:est\s+(?:obligatoire|requis|imposé|impose|actif|activé|vrai)|"
        r"doit\s+(?:tourner|être\s+actif)|must\s+(?:run|be\s+active|be\s+true)|is\s+(?:mandatory|required|active))\b",
        txt,
        re.I,
    ):
        a = m.group(1)
        if _valid_var_tok(a):
            dures.append([a])

    for m in re.finditer(
        r"\b([A-Za-z][A-Za-z0-9_]{0,15})\s+(?:est\s+(?:interdit|exclu|indisponible|hors\s+service|faux|désactivé)|"
        r"is\s+(?:forbidden|excluded|unavailable|false|disabled))\b",
        txt,
        re.I,
    ):
        a = m.group(1)
        if _valid_var_tok(a):
            dures.append([f"-{a}"])

    # Garde anti-faux-positifs : exiger au moins 2 contraintes formelles (booléennes et/ou temporelles)
    n_meaningful = len(dures) + len([d for d in diffs if d.get("x") is not None and d.get("y") is not None])
    if n_meaningful < 2 and len(dures) + len(diffs) < 3:
        return None

    # Dédupliquer les clauses
    dedup_dures: List[List[str]] = []
    seen_cl: Set[Tuple[str, ...]] = set()
    for cl in dures:
        k = tuple(cl)
        if k not in seen_cl:
            seen_cl.add(k)
            dedup_dures.append(cl)

    return SpecificationFormelleCompilee(
        famille="HADES_CNF_IDL",
        parametres={"dures": dedup_dures, "differences": diffs},
        source_compilee=f"CNF({len(dedup_dures)} clauses) + IDL({len(diffs)} inégalités temporelles/entières)",
    )


def compiler_probleme_formel_nl(requete: str) -> Optional[SpecificationFormelleCompilee]:
    """
    Compilateur universel Langage Naturel (FR / EN) & Préfixes -> Spécification Formelle Exécutable.
    Retourne `None` si l'énoncé est un problème ouvert / écosystémique non réductible à un seul système fermé.
    """
    q = (requete or "").strip()
    if not q:
        return None
    ql = q.lower()

    # 1. Grille Sudoku 81 cases (avec ou sans phrase autour !)
    q_nospace = re.sub(r"\s+", "", q)
    m_sud_exact = re.match(r"^(?:sudoku\s*[:=]\s*)?([0-9.]{81})$", q_nospace, re.I)
    if m_sud_exact:
        return SpecificationFormelleCompilee("SUDOKU", {"grille_81": m_sud_exact.group(1)}, "Sudoku 9×9 (81 cases)")
    m_sud_inline = re.search(r"([0-9.]{81})", q_nospace)
    if m_sud_inline and ("sudoku" in ql or sum(ch.isdigit() for ch in m_sud_inline.group(1)) >= 17):
        return SpecificationFormelleCompilee("SUDOKU", {"grille_81": m_sud_inline.group(1)}, "Sudoku 9×9 extrait du texte")

    # 2. N-Reines (préfixe OU phrase française/anglaise libre : « Place 16 reines sur un échiquier »)
    m_q_pref = re.match(r"^(?:reines?|queens?)\s*[:=\s]\s*(\d+)$", ql)
    if m_q_pref:
        n_q = int(m_q_pref.group(1))
        return SpecificationFormelleCompilee("N_REINES", {"n": n_q}, f"Problème des {n_q}-Reines")
    m_q_nl = re.search(r"\b(\d+)\s*[-\s]?(?:reines|queens)\b", ql)
    if m_q_nl and any(w in ql for w in ("place", "placer", "résous", "resous", "résoudre", "resoudre", "solve", "échiquier", "echiquier", "board", "problème", "probleme")):
        n_q = int(m_q_nl.group(1))
        if 1 <= n_q <= 80:
            return SpecificationFormelleCompilee("N_REINES", {"n": n_q}, f"Problème des {n_q}-Reines (NL)")

    # 3. Coloriage du graphe de Petersen ou graphe explicite en phrase libre
    if "petersen" in ql and any(w in ql for w in ("color", "couleur", "chromatique")):
        m_k = re.search(r"\b(\d+)\s*[-\s]?(?:couleurs?|colors?)\b", ql)
        k_col = int(m_k.group(1)) if m_k else 3
        return SpecificationFormelleCompilee(
            "COLORIAGE_PETERSEN",
            {"k_couleurs": k_col},
            f"{k_col}-coloriage du graphe de Petersen",
        )

    # 3b. Coloriage de graphe complet K_n ou Ramsey R(r,s) sur K_n en phrase libre -> Hadès C99
    m_kn_ram = re.search(r"\bK[_]?(\d+)\b", q)
    if m_kn_ram and any(w in ql for w in ("arête", "arete", "edge", "triangle", "clique", "ramsey", "monochromatique")):
        n_v = int(m_kn_ram.group(1))
        r_c = 3 if "triangle" in ql else 4
        m_cl = re.search(r"clique\s+K[_]?(\d+)", q, re.I)
        if m_cl:
            r_c = int(m_cl.group(1))
        if 3 <= n_v <= 45:
            return SpecificationFormelleCompilee(
                "RAMSEY_KN",
                {"n": n_v, "r": r_c, "s": r_c},
                f"Ramsey R({r_c},{r_c}) sur K_{n_v} (2 couleurs)",
            )
    if m_kn_ram and any(w in ql for w in ("color", "couleur", "chromatique")):
        n_v = int(m_kn_ram.group(1))
        m_k = re.search(r"\b(\d+)\s*[-\s]?(?:couleurs?|colors?)\b", ql)
        k_col = int(m_k.group(1)) if m_k else max(2, n_v - 1)
        if 2 <= n_v <= 30:
            return SpecificationFormelleCompilee(
                "COLORIAGE_KN",
                {"n": n_v, "k_couleurs": k_col},
                f"{k_col}-coloriage du graphe complet K_{n_v}",
            )

    # 3c. Conversions d'unités SI & analyse dimensionnelle : « Convertis 72 km/h en m/s »
    m_unit = re.match(r"^(?:convertis?|convertir|convert)\s+(.+?)\s+(?:en|to|in)\s+([A-Za-z0-9/\^\*\-\s°]+)\??$", q, re.I)
    if m_unit:
        return SpecificationFormelleCompilee(
            "UNITE_SI",
            {"expression": m_unit.group(1).strip(), "vers_unite": m_unit.group(2).strip().rstrip("?. ")},
            f"Conversion SI : {m_unit.group(1).strip()} -> {m_unit.group(2).strip()}",
        )

    # 4. Logique propositionnelle / Tautologies (préfixe OU phrase libre FR/EN)
    m_log = re.match(
        r"^(?:tautologie|logique|prouver|prouve\s+(?:que|la\s+tautologie|la\s+formule)|est[-\s]ce\s+que|prove\s+(?:that|the\s+tautology)?)\s*[:=]?\s*(.+)$",
        q,
        re.I,
    )
    if m_log and any(op in m_log.group(1) for op in ("->", "<->", "&", "|", "~", "=>")):
        expr_l = re.sub(r"\s+est\s+une\s+tautologie\b.*$", "", m_log.group(1), flags=re.I)
        expr_l = re.sub(r"\s+is\s+a\s+tautology\b.*$", "", expr_l, flags=re.I)
        expr_l = re.sub(r"\bet\b", "&", expr_l, flags=re.I)
        expr_l = re.sub(r"\bou\b", "|", expr_l, flags=re.I)
        expr_l = re.sub(r"\bnon\s+", "~", expr_l, flags=re.I)
        expr_l = expr_l.strip().rstrip("?. ")
        return SpecificationFormelleCompilee("LOGIQUE", {"conclusion": expr_l}, f"Tautologie propositionnelle : {expr_l}")

    # 5. Calcul symbolique SymPy (préfixes OU phrases naturelles : « Factorise n^4 + 1024 », « Résous x^2 - 5*x + 6 = 0 »)
    sym_patterns = (
        (r"^(?:peux[-\s]tu\s+)?(?:factoriser?|factor)\s*[:=]?\s*(.+)$", "factoriser"),
        (r"^(?:peux[-\s]tu\s+)?(?:résoudre|resoudre|résous|resous|solve)(?:\s+l['’]équation|\s+the\s+equation)?\s*[:=]?\s*(.+)$", "resoudre"),
        (r"^(?:peux[-\s]tu\s+)?(?:intégrer|integrer|intègre|integre|integrate)\s*[:=]?\s*(.+)$", "integrer"),
        (r"^(?:peux[-\s]tu\s+)?(?:dériver|deriver|dérive|derive|differentiate|diff)\s*[:=]?\s*(.+)$", "deriver"),
        (r"^(?:simplifier?|simplify)\s*[:=]?\s*(.+)$", "simplifier"),
        (r"^(?:développer|developper|développe|expand)\s*[:=]?\s*(.+)$", "developper"),
    )
    for pat, act in sym_patterns:
        m_s = re.match(pat, q, re.I)
        if m_s:
            raw_e = m_s.group(1).strip().rstrip("?. ")
            # S'assurer que l'argument est bien une expression mathématique (pas « résoudre le problème de l'entrepôt » !)
            if re.search(r"[0-9+\-*/^=()]", raw_e) and not re.search(r"\b(?:problème|probleme|problem|entrepôt|système|entreprise)\b", raw_e, re.I):
                expr_py = raw_e.replace("^", "**")
                return SpecificationFormelleCompilee("SYMPY", {"expression": expr_py, "action": act}, f"SymPy {act}({expr_py})")

    # 6. Optimisation linéaire en langage naturel -> Poséidon Simplexe Révisé
    lp_spec = _try_compile_lp(q)
    if lp_spec is not None:
        return lp_spec

    # 7. Ordonnancement temporel + Contraintes logiques en langage naturel -> Hadès CDCL(T) + IDL
    cnf_idl_spec = _try_compile_cnf_idl(q)
    if cnf_idl_spec is not None:
        return cnf_idl_spec

    return None
