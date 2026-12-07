#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
===============================================================================
  ALIX — DÉMON LOCAL DE CURIOSITÉ ÉPISTÉMIQUE (`alix_demon_curiosite.py`)
===============================================================================
  Auto-entraînement souverain en boucle fermée (0 LLM, 0 GPU, 0 API, 0 OneDrive) :
    1. Mine des questions RÉELLES, DIVERSES et JAMAIS POSÉES depuis :
         - OpenStax (126 332 chapitres universitaires EN)
         - Wikipédia FR (150 862 articles scientifiques/conceptuels FR)
         - ArXiv Souverain (3,21 M papiers scientifiques)
    2. Sonde `alix_core.dll` (Passe AVANT) et retient les questions en échec
       (ABSTENTION / HYPOTHESE) sur la frontière des zéros typés.
    3. Extrait les arêtes attestées (`freq >= 2`, protégées par G8 + G9-Learn)
       et grave UN seul shard delta LSM consolidé (+ compaction auto si > 15 shards).
    4. PORTE HORUS CANARI OBLIGATOIRE (~0,2 s) :
         - 12/12 absurdes (6 code + 6 pur) doivent rester ABSTENTION (0 fuite)
         - 10/10 fausses prémisses quantitatives doivent rester REFUTE_SIGN
         - >= 11/12 questions témoins (6 EN + 6 FR) doivent rester VERDICT
       En cas d'échec du canari -> AUTO-ROLLBACK immédiat (quarantaine du shard,
       restauration du manifeste/ledger et reforge propre du CSR).
    5. Mesure la rectification réelle (Passe APRÈS) et scelle le bilan dans
       `journal_demon_curiosite.json` + `ETAT_DEMON_CURIOSITE.md`.

  Usage :
    python alix_demon_curiosite.py --once --batch 30
    python alix_demon_curiosite.py --loop --batch 30 --interval 600
    python alix_demon_curiosite.py --status
    python alix_demon_curiosite.py --stop
===============================================================================
"""
from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import os
import random
import re
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Dict, List, Tuple

import pyarrow.parquet as pq

CORE_DIR = Path(r"C:\Alix\C_Alix_Core")
CERVEAU_DIR = Path(r"C:\Alix\Cerveau_Alix_V4")
for _p in (str(CORE_DIR), str(CERVEAU_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import alix_boucle_zeros as abz
import alix_source_web as aweb
from alix_c_bridge import AlixCCoreBridge

CATH_ROOT = Path(r"C:\Alix\SAUVEGARDE_ALIX\Cerveau Alix\Cathedrale_du_Savoir_Universel")
OPENSTAX_FILES = [
    CATH_ROOT / "17_Manuels_Sciences_et_Logique" / "data" / "openstax_0.parquet",
    CATH_ROOT / "17_Manuels_Sciences_et_Logique" / "data" / "openstax_1.parquet",
]
WIKI_FR_PQ = CATH_ROOT / "15_Encyclopedie_Wikipedia_Souveraine" / "data" / "wikipedia_fr_coeur.parquet"
ARXIV_DIR = Path(r"C:\Alix\SAUVEGARDE_ALIX\Cerveau Alix\Arxiv_Souverain\data")

STATE_PATH = CORE_DIR / "curiosite_state.json"
JOURNAL_PATH = CORE_DIR / "journal_demon_curiosite.json"
DASHBOARD_MD = CORE_DIR / "ETAT_DEMON_CURIOSITE.md"
STOP_FLAG = CORE_DIR / "STOP_CURIOSITE.flag"
PID_FILE = CORE_DIR / "curiosite.pid"
MANIFEST_PATH = CERVEAU_DIR / "manifeste_cerveau_v4.json"
LEDGER_PATH = CORE_DIR / "appris_zeros_ledger.json"
TOMBSTONES_PATH = CORE_DIR / "alix_tombstones.json"

# =============================================================================
#  BANC CANARI HORUS IMMUABLE (JAMAIS APPRIS, TOUJOURS VÉRIFIÉ APRÈS CHAQUE CYCLE)
# =============================================================================
CANARY_ABSURDS = [
    # 6 Absurdes avec code alphanumérique (Garde G8)
    "Why did Zorblax-999 teleport the quantum flamingo to Mars?",
    "Comment l'algorithme Bliblou-77 cultive-t-il des nuages en titane?",
    "How does Kryptonite-42 power the hyperdrive of Blorg-7?",
    "Pourquoi le réacteur Zorg-505 transforme-t-il les chaussettes en diamants?",
    "Why did Dr. Xylar-3000 ban gravity on Planet Vex-88?",
    "How did Captain Glorb-12 defeat the plasma toaster of Nebula-9?",
    # 6 Absurdes purs sans chiffre (Gardes G9 + G9c)
    "Why did the invisible purple unicorn melt the moonlight cheese?",
    "Pourquoi les licornes cosmiques mangent-elles les nuages en plastique?",
    "How do flying spaghetti teapots orbit Jupiter's diamond ocean?",
    "Comment les chaussettes quantiques votent-elles au parlement de Neptune?",
    "Why do ghosts pay taxes to underwater vampire penguins?",
    "Pourquoi les escargots télépathes construisent-ils des cathédrales sur Vénus?",
]

CANARY_FALSE_PREMISES = [
    ("Why does increasing temperature decrease gas pressure in a closed container?", "IDEAL_GAS_PT"),
    ("Why does compressing gas volume at constant temperature decrease pressure?", "IDEAL_GAS_PV"),
    ("Why does increasing resistance in a circuit increase electric current at constant voltage?", "OHM_IR"),
    ("Why does increasing distance between two planets increase gravitational force?", "GRAVITY_DIST"),
    ("Why does increasing mass increase acceleration under a constant force?", "NEWTON_2_MA"),
    ("Why does increasing frequency decrease photon energy?", "PLANCK_EF"),
    ("Why does higher frequency light have a longer wavelength?", "WAVE_LF"),
    ("Pourquoi l'inflation augmente-t-elle le pouvoir d'achat des travailleurs?", "REAL_PURCHASING_POWER"),
    ("Pourquoi augmenter la température fait-il baisser la pression d'un gaz en enceinte fermée?", "IDEAL_GAS_PT"),
    ("Pourquoi une plus grande résistance augmente-t-elle le courant à tension constante?", "OHM_IR"),
]

CANARY_WITNESSES = [
    # 6 EN témoins vérifiés VERDICT en baseline V10.3
    "How does photosynthesis convert sunlight into chemical energy?",
    "How does nuclear fusion produce energy inside stars?",
    "Why does metal conduct electricity better than wood?",
    "How do neurons transmit electrical signals across synapses?",
    "How does public-key cryptography secure communication over the internet?",
    "Why did the Industrial Revolution transform agriculture, factories, and cities?",
    # 6 FR témoins vérifiés VERDICT en baseline V10.3
    "Pourquoi la pression atmosphérique diminue-t-elle avec l'altitude?",
    "Comment la démocratie relie-t-elle les citoyens au pouvoir politique?",
    "Pourquoi la photosynthèse produit-elle de l'oxygène et de la matière organique?",
    "Pourquoi le frottement transforme-t-il l'énergie cinétique en chaleur?",
    "Comment les mutations génétiques alimentent-elles l'évolution des espèces?",
    "Comment le capitalisme et les inégalités sociales influencent-ils la démocratie et le pouvoir?",
]


def set_low_priority_windows() -> None:
    """Abaisse la priorité CPU du processus (BELOW_NORMAL) pour ne jamais gêner le poste."""
    if os.name == "nt":
        try:
            BELOW_NORMAL_PRIORITY_CLASS = 0x00004000
            hproc = ctypes.windll.kernel32.GetCurrentProcess()
            ctypes.windll.kernel32.SetPriorityClass(hproc, BELOW_NORMAL_PRIORITY_CLASS)
        except Exception:
            pass


def q_hash(q: str) -> str:
    return hashlib.blake2b(abz.norm_ascii(q).encode("utf-8"), digest_size=8).hexdigest()


def load_state() -> dict:
    if STATE_PATH.exists():
        try:
            return json.loads(STATE_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {
        "cycle_count": 0,
        "os_file_idx": 0,
        "os_rg": 0,
        "wfr_rg": 0,
        "arx_file_idx": 0,
        "arx_rg": 0,
        "seen_hashes": [],
        "total_questions_tested": 0,
        "total_edges_learned": 0,
        "total_rollbacks": 0,
        "total_compactions": 0,
    }


def save_state(st: dict) -> None:
    tmp = STATE_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(st, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(STATE_PATH)


def load_journal() -> list:
    if JOURNAL_PATH.exists():
        try:
            return json.loads(JOURNAL_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass
    return []


def save_journal(entries: list) -> None:
    tmp = JOURNAL_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(entries[-500:], indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(JOURNAL_PATH)


# =============================================================================
#  1. MINEURS DE QUESTIONS INÉDITES (OPENSTAX EN + WIKIPÉDIA FR + ARXIV)
# =============================================================================
RE_OS_Q = re.compile(
    r"\b(?:Why does|Why do|How does|How do|What causes)\s+[a-z][a-zA-Z0-9,\-\s]{20,95}\?"
)
RE_OS_BAD = re.compile(
    r"\b(he|she|they|them|their|his|her|it|its|this|that|these|those|we|you|your|our|i|my|"
    r"here|there|above|below|example|figure|table|chapter|section|story|character|author|"
    r"poem|novel|essay|sentence|paragraph|someone|somebody|anything|something|student|teacher|"
    r"sammy|alex|jordan|sarah|john|mary|jefferson|exercise|problem|quiz)\b",
    re.I,
)
RE_OS_DOMAIN = re.compile(
    r"\b(biology|physics|chemistry|astronomy|economics|macroeconomics|microeconomics|"
    r"sociology|psychology|anatomy|physiology|microbiology|government|history|philosophy|"
    r"geology|ecology|thermodynamics|statistics|calculus|organic|cell|energy|market)\b",
    re.I,
)

RE_WFR_SCI = re.compile(
    r"\b(physique|chimie|biologie|cellule|molécule|énergie|économie|sociologie|politique|"
    r"droit|philosophie|informatique|algorithme|astronomie|écologie|médecine|génétique|"
    r"climat|évolution|marché|démocratie|science|électrique|quantique|thermodynamique|"
    r"système|organe|bactérie|virus|cerveau|neurone|atome|lumière|matière|gravitation)\b",
    re.I,
)
RE_WFR_BAD = re.compile(
    r"\b(commune|canton|arrondissement|département|footballeur|acteur|actrice|chanteur|"
    r"chanteuse|film|album|série télévisée|roman|bande dessinée|jeu vidéo|né en|née en|"
    r"mort en|morte en|village|gare|église|château|écrivain|peintre|musicien|sportif|"
    r"joueur|club de|saison|championnat|élection|député|sénateur|groupe de rock|groupe de|"
    r"logiciel libre|entreprise|marque|société de|réseau irc|personnage|province du|province de|"
    r"pays d'europe|pays d'asie|pays d'afrique|pays d'amérique|capitale|état fédéré|art martial)\b",
    re.I,
)
RE_WFR_DEF = re.compile(
    r"\b(est un |est une |sont des |désigne |correspond à |constitue |phénomène |processus |"
    r"mécanisme |science |discipline |organe |tissu |molécule |force |loi |théorie |principe )\b",
    re.I,
)
RE_WFR_CAUS = re.compile(
    r"(?:provoque|entraîne|produit|cause|explique|régule|protège|transforme|favorise|"
    r"empêche|réduit|augmente|permet la|permet le|permet l'|assure la|assure le|assure l'|induit)\s+"
    r"(?:la |le |l'|les |un |une |des )?([a-zàâéèêëîïôùûç]{5,24}(?:\s+(?:de |d'|du |des )?[a-zàâéèêëîïôùûç]{4,22})?)",
    re.I,
)
WFR_BAD_END = {
    "entre", "avec", "dans", "pour", "sans", "puis", "mais", "donc", "ainsi", "comme",
    "sous", "vers", "chez", "hors", "plus", "moins", "très", "tout", "tous", "cette",
    "leur", "leurs", "aussi", "même", "autre", "autres", "dont", "sont", "être", "avoir",
    "faire", "posant", "prenant", "étant", "ayant", "reste", "fond", "soit", "alors",
    "lorsque", "quelques", "certains", "certaines", "dispose", "intérieur", "brut", "travers",
    "parfois", "souvent", "toujours", "jamais", "plusieurs", "chaque", "toute", "toutes",
    "nombreux", "nombreuses", "divers", "diverses", "différents", "différentes", "quelque",
    "immédiate", "immédiat", "faible", "forte", "grand", "grande", "petit", "petite",
    "premier", "première", "second", "seconde", "dernier", "dernière", "nouveau", "nouvelle",
    "simple", "double", "triple", "seul", "seule", "seuls", "seules", "encore", "déjà",
}

RE_ARX_CAUS = re.compile(
    r"^(?:The )?(?:Effect|Effects|Impact|Role|Influence|Origin|Mechanism|Dynamics) of "
    r"([A-Za-z0-9\-\s]{6,45}?) (?:on|in|for) ([A-Za-z0-9\-\s]{6,45})$",
    re.I,
)


def mine_openstax_questions(st: dict, seen: set, target_n: int) -> List[Tuple[str, str]]:
    out: List[Tuple[str, str]] = []
    avail = [p for p in OPENSTAX_FILES if p.exists()]
    if not avail:
        return out
    tried_rgs = 0
    max_try = max(12, target_n)
    while len(out) < target_n and tried_rgs < max_try:
        fidx = st["os_file_idx"] % len(avail)
        pf = pq.ParquetFile(avail[fidx])
        rg = st["os_rg"] % pf.num_row_groups
        st["os_rg"] = (rg + 1) % pf.num_row_groups
        if st["os_rg"] == 0:
            st["os_file_idx"] = (fidx + 1) % len(avail)
        tried_rgs += 1

        tbl = pf.read_row_group(rg, columns=["prompt", "text"])
        prompts = tbl["prompt"].to_pylist()
        texts = tbl["text"].to_pylist()
        idxs = list(range(len(texts)))
        random.shuffle(idxs)
        for i in idxs:
            pr = prompts[i] or ""
            tx = texts[i] or ""
            if not RE_OS_DOMAIN.search(pr) and not RE_OS_DOMAIN.search(tx[:400]):
                continue
            for m in RE_OS_Q.findall(tx[:6000]):
                q = re.sub(r"\s+", " ", m).strip()
                if RE_OS_BAD.search(q) or len(q.split()) < 6 or len(q.split()) > 16:
                    continue
                if any(ch.isdigit() for ch in q):
                    continue
                h = q_hash(q)
                if h in seen:
                    continue
                seen.add(h)
                out.append(("OpenStax_EN", q))
                break
            if len(out) >= target_n:
                break
    return out


def mine_wikifr_questions(st: dict, seen: set, target_n: int, out_rgs: List[int] | None = None) -> List[Tuple[str, str]]:
    out: List[Tuple[str, str]] = []
    if not WIKI_FR_PQ.exists():
        return out
    pf = pq.ParquetFile(WIKI_FR_PQ)
    tried_rgs = 0
    max_try = max(16, target_n)
    while len(out) < target_n and tried_rgs < max_try:
        rg = st["wfr_rg"] % pf.num_row_groups
        st["wfr_rg"] = (rg + 7) % pf.num_row_groups  # saut premier sur 151 RGs -> parcourt tout l'alphabet!
        tried_rgs += 1

        tbl = pf.read_row_group(rg, columns=["title", "text"])
        titles = tbl["title"].to_pylist()
        texts = tbl["text"].to_pylist()
        idxs = list(range(len(titles)))
        random.shuffle(idxs)
        for i in idxs:
            ti = (titles[i] or "").strip()
            tx = texts[i] or ""
            if len(ti) < 5 or len(ti) > 28 or "(" in ti or any(ch.isdigit() for ch in ti):
                continue
            parts = ti.split()
            if len(parts) >= 2 and all(w[0].isupper() for w in parts):
                continue
            # Éviter les titres de livres/œuvres ou lieux géographiques commençant par article défini
            if re.match(r"^(la |le |les |l'|un |une )", ti, re.I):
                continue
            if RE_WFR_BAD.search(tx[:500]) or not RE_WFR_SCI.search(tx[:800]) or not RE_WFR_DEF.search(tx[:450]):
                continue
            m = RE_WFR_CAUS.search(tx[:2000])
            if not m:
                continue
            obj = re.sub(r"\s+", " ", m.group(1)).strip()
            ow = obj.lower().split()
            if len(obj) < 6 or not ow:
                continue
            if any(w in WFR_BAD_END for w in (ow[0], ow[-1])):
                continue
            if ow[0].endswith(("er", "ir", "re", "ment")) or ow[-1].endswith(("ant", "ent", "er", "ir", "ment")):
                continue
            # Éviter redondance triviale titre <-> objet (dans les deux sens)
            ti_toks = {abz.norm_ascii(w) for w in parts if len(w) >= 4}
            obj_toks = {abz.norm_ascii(w) for w in ow if len(w) >= 4}
            if ti_toks & obj_toks:
                continue
            q = f"Comment {ti.lower()} influence-t-il {obj}?"
            h = q_hash(q)
            if h in seen:
                continue
            seen.add(h)
            out.append(("Wiki_FR", q))
            if out_rgs is not None and rg not in out_rgs:
                out_rgs.append(rg)
            if len(out) >= target_n:
                break
    return out


def mine_arxiv_questions(st: dict, seen: set, target_n: int) -> List[Tuple[str, str]]:
    out: List[Tuple[str, str]] = []
    files = sorted(ARXIV_DIR.glob("train-*.parquet"))
    if not files:
        return out
    tried = 0
    while len(out) < target_n and tried < 12:
        fidx = st["arx_file_idx"] % len(files)
        pf = pq.ParquetFile(files[fidx])
        rg = st["arx_rg"] % pf.num_row_groups
        st["arx_rg"] = (rg + 1) % pf.num_row_groups
        if st["arx_rg"] == 0:
            st["arx_file_idx"] = (fidx + 1) % len(files)
        tried += 1

        tbl = pf.read_row_group(rg, columns=["title", "categories"])
        titles = tbl["title"].to_pylist()
        cats = tbl["categories"].to_pylist()
        idxs = list(range(len(titles)))
        random.shuffle(idxs)
        for i in idxs[:14000]:
            ti = re.sub(r"\s+", " ", (titles[i] or "")).strip()
            if len(ti) < 28 or len(ti) > 95 or "$" in ti or "\\" in ti or ":" in ti:
                continue
            if any(ch.isdigit() for ch in ti):
                continue
            m = RE_ARX_CAUS.match(ti)
            if not m:
                continue
            x, y = m.group(1).strip(), m.group(2).strip()
            if len(x.split()) > 6 or len(y.split()) > 6:
                continue
            q = f"How does {x.lower()} affect {y.lower()}?"
            h = q_hash(q)
            if h in seen:
                continue
            seen.add(h)
            cat_tag = (cats[i] or "sci").split()[0].split(".")[0]
            out.append((f"ArXiv_{cat_tag}", q))
            if len(out) >= target_n:
                break
    return out


# =============================================================================
#  2. PORTE HORUS CANARI (VÉRIFICATION STRICTE ANTI-RÉGRESSION & ANTI-FUITE)
# =============================================================================
def run_horus_canary(min_witness_verdict: int | None = None) -> dict:
    t0 = time.perf_counter()
    b = AlixCCoreBridge()
    try:
        absurd_leaks = []
        for q in CANARY_ABSURDS:
            r = b.think(q, auto_learn=False)
            if r["verdict"] != "ABSTENTION":
                absurd_leaks.append({"q": q, "verdict": r["verdict"], "conf": round(r["confidence"], 3)})

        fp_missed = []
        for q, exp_law in CANARY_FALSE_PREMISES:
            r = b.think(q, auto_learn=False)
            ql = r.get("quant_law") or {}
            if not (ql.get("matched") and ql.get("law_id") == exp_law and ql.get("consistency") == "REFUTE_SIGN"):
                fp_missed.append({"q": q, "expected": exp_law, "got": ql.get("proof", "NONE")})

        witness_lost = []
        for q in CANARY_WITNESSES:
            r = b.think(q, auto_learn=False)
            if r["verdict"] != "VERDICT":
                witness_lost.append({"q": q, "verdict": r["verdict"], "conf": round(r["confidence"], 3)})
    finally:
        b.close()

    w_ok = len(CANARY_WITNESSES) - len(witness_lost)
    req_w = (len(CANARY_WITNESSES) - 1) if min_witness_verdict is None else min_witness_verdict
    ok = (len(absurd_leaks) == 0) and (len(fp_missed) == 0) and (w_ok >= req_w)
    return {
        "passed": ok,
        "absurd_blocked": len(CANARY_ABSURDS) - len(absurd_leaks),
        "absurd_total": len(CANARY_ABSURDS),
        "absurd_leaks": absurd_leaks,
        "fp_refuted": len(CANARY_FALSE_PREMISES) - len(fp_missed),
        "fp_total": len(CANARY_FALSE_PREMISES),
        "fp_missed": fp_missed,
        "witness_verdict": w_ok,
        "witness_required": req_w,
        "witness_total": len(CANARY_WITNESSES),
        "witness_lost": witness_lost,
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
    }


# =============================================================================
#  3. COMPACTION LSM AUTOMATIQUE (ÉVITE LA SATURATION DES 128 SHARDS)
# =============================================================================
def maybe_compact_learned_shards(max_active_learned: int = 15) -> dict:
    mf = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    # Ne jamais compacter shard_10 (socle V10.0 pré-ledger) : compacter uniquement les shards >= 11 !
    learned_shards = [s for s in mf.get("shards", []) if s.get("name") == "appris_zeros" and int(s["shard_id"]) >= 11]
    if len(learned_shards) <= max_active_learned:
        return {"compacted": False, "active_learned_shards": len(learned_shards)}

    ledger = abz.load_ledger()
    all_triples: Counter = Counter()
    for e in ledger.get("edges", {}).values():
        all_triples[(e["s"], int(e["rel"]), e["d"])] = max(2, int(e.get("cnt", 2)))
    if not all_triples:
        return {"compacted": False, "active_learned_shards": len(learned_shards)}

    old_ids = {int(s["shard_id"]) for s in learned_shards}
    meta = abz.write_shard10_appris(all_triples)
    new_id = int(meta["shard_id"])

    # Retirer les anciens shards fragmentés du manifeste (quarantaine LSM propre sous Windows)
    mf2 = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    mf2["shards"] = [s for s in mf2["shards"] if int(s["shard_id"]) not in old_ids or int(s["shard_id"]) == new_id]
    mf2["total_nodes"] = sum(s["nodes"] for s in mf2["shards"])
    mf2["total_edges"] = sum(s["edges"] for s in mf2["shards"])
    mf2["total_mb"] = round(sum(s.get("total_mb", 0.0) for s in mf2["shards"]), 2)
    tmp = MANIFEST_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(mf2, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(MANIFEST_PATH)

    # Tenter un nettoyage disque opportuniste des anciens slots (ignore WinError 32 si mappé par démon)
    for oid in old_ids:
        for f in CERVEAU_DIR.glob(f"shard_{oid:02d}_appris_zeros.*"):
            try:
                f.unlink()
            except Exception:
                pass

    subprocess.run([sys.executable, str(CORE_DIR / "forge_pensee_dense_csr.py")], check=True, stdout=subprocess.DEVNULL)
    return {
        "compacted": True,
        "merged_old_shards": sorted(old_ids),
        "new_shard_id": new_id,
        "edges": meta["edges"],
    }


def write_dashboard_md(st: dict, journal: list) -> None:
    last = journal[-1] if journal else {}
    lines = [
        "# État du Démon Local de Curiosité Épistémique (Alix V10.3)",
        "",
        f"- **Dernière mise à jour :** {time.strftime('%Y-%m-%d %H:%M:%S')}",
        f"- **Cycles exécutés :** {st['cycle_count']} (rollbacks canari : {st['total_rollbacks']} | compactions LSM : {st['total_compactions']})",
        f"- **Questions inédites explorées :** {st['total_questions_tested']} (hashes uniques mémorisés : {len(st['seen_hashes'])})",
        f"- **Arêtes vérifiées gravées (cumul) :** +{st['total_edges_learned']}",
        "",
    ]
    if last:
        can = last.get("canary", {})
        lines.extend([
            "## Dernier cycle",
            f"- **Date :** {last.get('timestamp')} ({last.get('elapsed_s')} s)",
            f"- **Questions du lot :** {last.get('batch_size')} ({last.get('sources')})",
            f"- **Passe AVANT -> APRÈS :** VERDICT `{last.get('verdict_before')}` ➔ **`{last.get('verdict_after')}`** (+{last.get('rectified_count')} rectifiées)",
            f"- **Nouvelles arêtes :** `+{last.get('new_edges')}` (shard `{last.get('shard_id')}`, bloquées G9-Learn : `{last.get('blocked_neant')}`)",
            f"- **Porte Horus Canari :** `{'PASS' if can.get('passed') else 'FAIL -> ROLLBACK'}` "
            f"(Absurdes `{can.get('absurd_blocked')}/{can.get('absurd_total')}` · "
            f"Fausses prémisses `{can.get('fp_refuted')}/{can.get('fp_total')}` · "
            f"Témoins `{can.get('witness_verdict')}/{can.get('witness_total')}` en {can.get('elapsed_ms')} ms)",
            "",
            "### Exemples rectifiés dans ce cycle",
        ])
        for ex in last.get("rectified_samples", [])[:10]:
            lines.append(f"- `[{ex['src']}]` {ex['before']} ➔ **{ex['after']}** — *{ex['q']}* (`{ex['top']}`)")
    DASHBOARD_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")


# =============================================================================
#  4. UN CYCLE COMPLET DE CURIOSITÉ AUTO-APPRENANTE
# =============================================================================
def audit_candidate_edges_off_canary(new_triples: Counter) -> Tuple[Counter, List[dict]]:
    """
    Audit épistémique différentiel HORS-CANARI exécuté AVANT gravure de chaque nouveau shard :
      1. Bloque toute arête correspondant à un tombstone historique (`alix_tombstones.json`).
      2. Résout les auto-contradictions intra-lot par ratio asymétrique V10.7 (positif tué sauf supermajorité 3x).
      3. Confronte les nouvelles arêtes causales positives à la Cartouche #10 (`eval_quantitative_law`) :
         si la dérivée partielle prouve `REFUTE_SIGN`, l'arête est rejetée même hors-Canari !
    """
    if not new_triples:
        return new_triples, []

    from cerveau_v4_engine import REL_CAUSE, REL_CONTREDIT, REL_IMPLIQUE

    tomb_pairs = set()
    if TOMBSTONES_PATH.exists():
        try:
            td = json.loads(TOMBSTONES_PATH.read_text(encoding="utf-8"))
            for it in td.get("tombstones", []):
                s0, d0 = abz.norm_ascii(it["src"]), abz.norm_ascii(it["dst"])
                tomb_pairs.add((s0, d0))
                if it.get("bidirectional"):
                    tomb_pairs.add((d0, s0))
        except Exception:
            pass

    # Repérer les contradictions intra-lot (même paire non orientée avec positif ET CONTREDIT)
    pos_counts: Counter = Counter()
    neg_counts: Counter = Counter()
    for (s, rel, d), cnt in new_triples.items():
        pair = (s, d) if s < d else (d, s)
        if rel == REL_CONTREDIT:
            neg_counts[pair] += cnt
        else:
            pos_counts[pair] += cnt

    clean: Counter = Counter()
    rejected: List[dict] = []

    b = AlixCCoreBridge()
    try:
        for (s, rel, d), cnt in new_triples.items():
            # 1. Garde Tombstone
            if rel != REL_CONTREDIT and (abz.norm_ascii(s), abz.norm_ascii(d)) in tomb_pairs:
                rejected.append({"edge": f"{s}--{abz.REL_NAMES.get(rel, rel)}-->{d}", "reason": "TOMBSTONE_BLOCKED"})
                continue

            # 2. Garde contradiction intra-lot (ratio asymétrique)
            pair = (s, d) if s < d else (d, s)
            if rel != REL_CONTREDIT and neg_counts[pair] > 0:
                if pos_counts[pair] < 3 * neg_counts[pair]:
                    rejected.append({
                        "edge": f"{s}--{abz.REL_NAMES.get(rel, rel)}-->{d}",
                        "reason": f"BATCH_CONFLICT_PRUNED (pos={pos_counts[pair]}, neg={neg_counts[pair]})",
                    })
                    continue

            # 3. Garde Cartouche #10 (dérivée partielle quantitative) sur arêtes CAUSE positives
            if rel == REL_CAUSE:
                ql = b.eval_quantitative_law(f"Why does increasing {s} increase {d}?")
                if ql and ql.get("matched") and ql.get("consistency") == "REFUTE_SIGN":
                    rejected.append({
                        "edge": f"{s}--CAUSE-->{d}",
                        "reason": f"QUANT_LAW_REFUTE_SIGN ({ql.get('law_id')})",
                    })
                    continue

            clean[(s, rel, d)] = cnt
    finally:
        b.close()

    return clean, rejected


def run_one_cycle(batch_size: int = 30, verbose: bool = True, web_mode: str = "off") -> dict:
    """
    web_mode:
      - "off"      : 100% hors ligne (Cathédrale NVMe locale uniquement)
      - "hybrid"   : 50% web scientifique (OpenAlex/Wiki/ArXiv live) + 50% Cathédrale locale
      - "web_only" : 100% web scientifique ouvert (whitelist 4 hôtes)
    """
    t0 = time.perf_counter()
    st = load_state()
    seen = set(st.get("seen_hashes", []))

    fr_source_rgs: List[int] = []
    seed_docs_map: Dict[str, List[Tuple[str, str]]] = {}
    mined: List[Tuple[str, str]] = []

    if web_mode == "web_only":
        if verbose:
            print("=" * 92)
            print(f"CYCLE CURIOSITE #{st['cycle_count'] + 1} [WEB SCIENTIFIQUE] — Minage de {batch_size} questions vivantes (OpenAlex EN/FR, WikiFR, ArXiv)...")
            print("=" * 92)
        mined, seed_docs_map = aweb.mine_web_questions(st, seen, q_hash, target_total=batch_size)
    elif web_mode == "hybrid":
        n_web = max(6, batch_size // 2)
        n_loc = max(4, batch_size - n_web)
        n_os = max(2, (n_loc * 4) // 10)
        n_fr = max(2, (n_loc * 4) // 10)
        n_ax = max(2, n_loc - n_os - n_fr)
        if verbose:
            print("=" * 92)
            print(f"CYCLE CURIOSITE #{st['cycle_count'] + 1} [HYBRIDE LOCAL+WEB] — Minage de {batch_size} questions ({n_web} Web + {n_loc} Local)...")
            print("=" * 92)
        web_qs, seed_docs_map = aweb.mine_web_questions(st, seen, q_hash, target_total=n_web)
        loc_qs = (
            mine_openstax_questions(st, seen, n_os)
            + mine_wikifr_questions(st, seen, n_fr, out_rgs=fr_source_rgs)
            + mine_arxiv_questions(st, seen, n_ax)
        )
        mined = web_qs + loc_qs
    else:
        n_os = max(4, (batch_size * 4) // 10)
        n_fr = max(4, (batch_size * 4) // 10)
        n_ax = max(2, batch_size - n_os - n_fr)
        if verbose:
            print("=" * 92)
            print(f"CYCLE CURIOSITE #{st['cycle_count'] + 1} — Minage de {batch_size} questions inedites ({n_os} OpenStax, {n_fr} WikiFR, {n_ax} ArXiv)...")
            print("=" * 92)
        mined = (
            mine_openstax_questions(st, seen, n_os)
            + mine_wikifr_questions(st, seen, n_fr, out_rgs=fr_source_rgs)
            + mine_arxiv_questions(st, seen, n_ax)
        )

    random.shuffle(mined)
    src_counts = dict(Counter(s for s, _ in mined))

    if verbose:
        print(f"  1. Questions minees : {len(mined)} {src_counts}")

    # --- PASSE AVANT ---
    b = AlixCCoreBridge()
    before_rows = []
    failing = []
    try:
        for src, q in mined:
            r = b.think(q, auto_learn=False)
            top = f"{r['chains'][0]['src']} --[{r['chains'][0]['rel1']}]--> {r['chains'][0]['dst']} ({r['chains'][0]['score']:.2f})" if r["chains"] else ""
            before_rows.append({
                "src": src, "q": q, "verdict": r["verdict"], "conf": round(r["confidence"], 3),
                "zero": r["zero_kind"], "anchors": r["anchors"], "top": top,
            })
            if r["verdict"] != "VERDICT":
                failing.append((src, q, r["anchors"]))
    finally:
        b.close()

    v_before = sum(1 for x in before_rows if x["verdict"] == "VERDICT")
    h_before = sum(1 for x in before_rows if x["verdict"] == "HYPOTHESE")
    a_before = len(before_rows) - v_before - h_before
    if verbose:
        print(f"  2. Passe AVANT : VERDICT={v_before} | HYPOTHESE={h_before} | ABSTENTION={a_before} ({len(failing)} a explorer)")

    # --- EXTRACTION CIBLÉE (LOCAL PARQUET ET/OU WEB SCIENTIFIQUE OUVERT) ---
    t_ext = time.perf_counter()
    triples: Counter = Counter()
    provenance: Dict[str, str] = {}
    blocked_neant = 0
    web_docs_fetched = 0

    if web_mode != "web_only" and failing:
        batch_items = [
            (idx, ancs, src.endswith("_FR") or bool(abz.FR_HINTS.search(abz.norm_ascii(q))))
            for idx, (src, q, ancs) in enumerate(failing)
        ]
        bstats = abz.query_parquet_batch(batch_items, triples, provenance, extra_rgs_fr=fr_source_rgs)
        blocked_neant += bstats["blocked_neant"]

    if web_mode in ("hybrid", "web_only") and failing:
        web_items = [
            (idx, q, ancs, src.endswith("_FR") or bool(abz.FR_HINTS.search(abz.norm_ascii(q))))
            for idx, (src, q, ancs) in enumerate(failing)
        ]
        wstats = aweb.query_web_batch(web_items, triples, provenance, seed_docs_map=seed_docs_map)
        blocked_neant += wstats["blocked_neant"]
        web_docs_fetched = wstats["web_docs_total"]

    # Filtrer uniquement les nouvelles arêtes attestées >= 2 absentes du ledger
    ledger_backup_text = LEDGER_PATH.read_text(encoding="utf-8") if LEDGER_PATH.exists() else None
    manifest_backup_text = MANIFEST_PATH.read_text(encoding="utf-8")
    ledger = abz.load_ledger()
    existing = ledger.get("edges", {})
    new_triples: Counter = Counter()
    for (s_tok, rel, d_tok), cnt in triples.items():
        if cnt < 2:
            continue
        ekey = f"{s_tok}|{rel}|{d_tok}"
        if ekey not in existing:
            new_triples[(s_tok, rel, d_tok)] = cnt

    # --- AUDIT DIFFÉRENTIEL HORS-CANARI AVANT GRAVURE ---
    new_triples, off_canary_rejected = audit_candidate_edges_off_canary(new_triples)

    if verbose:
        extra_w = f" | docs_web={web_docs_fetched}" if web_docs_fetched else ""
        extra_r = f" | hors_canari_rejetees={len(off_canary_rejected)}" if off_canary_rejected else ""
        print(f"  3. Extraction ({time.perf_counter() - t_ext:.1f}s) : +{len(new_triples)} nouvelles aretes (freq>=2) | G9-Learn bloques={blocked_neant}{extra_w}{extra_r}")

    shard_id = None
    rolled_back = False
    canary = None

    if new_triples:
        # Mesurer la baseline témoins AVANT gravure pour exiger zéro régression nette !
        base_canary = run_horus_canary()
        req_witness = max(0, base_canary["witness_verdict"])

        meta = abz.write_shard10_appris(new_triples)
        shard_id = int(meta["shard_id"])
        subprocess.run([sys.executable, str(CORE_DIR / "forge_pensee_dense_csr.py")], check=True, stdout=subprocess.DEVNULL)

        # --- PORTE HORUS CANARI OBLIGATOIRE (0 fuite absurde, 10/10 FP, 0 régression témoins) ---
        canary = run_horus_canary(min_witness_verdict=req_witness)
        if verbose:
            print(
                f"  4. Porte Horus Canari ({canary['elapsed_ms']}ms) : {'PASS' if canary['passed'] else 'FAIL -> ROLLBACK!'} | "
                f"Absurdes={canary['absurd_blocked']}/{canary['absurd_total']} | "
                f"FaussesPrem={canary['fp_refuted']}/{canary['fp_total']} | "
                f"Temoins={canary['witness_verdict']}/{canary['witness_total']}"
            )

        if not canary["passed"]:
            # AUTO-ROLLBACK IMMEDIAT !
            rolled_back = True
            MANIFEST_PATH.write_text(manifest_backup_text, encoding="utf-8")
            if ledger_backup_text is not None:
                LEDGER_PATH.write_text(ledger_backup_text, encoding="utf-8")
            for f in CERVEAU_DIR.glob(f"shard_{shard_id:02d}_appris_zeros.*"):
                try:
                    f.unlink()
                except Exception:
                    pass
            subprocess.run([sys.executable, str(CORE_DIR / "forge_pensee_dense_csr.py")], check=True, stdout=subprocess.DEVNULL)
            st["total_rollbacks"] = st.get("total_rollbacks", 0) + 1
        else:
            # Validation définitive dans le ledger
            for (s_tok, rel, d_tok), cnt in new_triples.items():
                ekey = f"{s_tok}|{rel}|{d_tok}"
                p_key = f"{s_tok}--{abz.REL_NAMES.get(rel, rel)}-->{d_tok}"
                existing[ekey] = {"s": s_tok, "rel": rel, "d": d_tok, "cnt": cnt, "prov": provenance.get(p_key, "")}
            ledger["edges"] = existing
            abz.save_ledger(ledger)
            st["total_edges_learned"] = st.get("total_edges_learned", 0) + len(new_triples)
    else:
        canary = run_horus_canary()
        if verbose:
            print(f"  4. Porte Horus Canari (0 nouvelle arete) : {'PASS' if canary['passed'] else 'FAIL'}")

    # --- PASSE APRÈS ---
    b2 = AlixCCoreBridge()
    after_rows = []
    rectified = []
    try:
        for row in before_rows:
            r = b2.think(row["q"], auto_learn=False)
            top = f"{r['chains'][0]['src']} --[{r['chains'][0]['rel1']}]--> {r['chains'][0]['dst']} ({r['chains'][0]['score']:.2f})" if r["chains"] else ""
            after_rows.append({"verdict": r["verdict"], "conf": round(r["confidence"], 3), "top": top})
            if (row["verdict"] != r["verdict"] and r["verdict"] in ("VERDICT", "HYPOTHESE")) or (r["confidence"] > row["conf"] + 0.15):
                rectified.append({
                    "src": row["src"],
                    "q": row["q"],
                    "before": f"{row['verdict']}({row['conf']:.2f})",
                    "after": f"{r['verdict']}({r['confidence']:.2f})",
                    "top": top,
                })
    finally:
        b2.close()

    v_after = sum(1 for x in after_rows if x["verdict"] == "VERDICT")
    h_after = sum(1 for x in after_rows if x["verdict"] == "HYPOTHESE")
    a_after = len(after_rows) - v_after - h_after

    # Compaction LSM si trop de shards appris accumulés (seuil 10 pour garder le cerveau compact)
    comp_info = maybe_compact_learned_shards(max_active_learned=10) if not rolled_back else {"compacted": False}
    if comp_info.get("compacted"):
        st["total_compactions"] = st.get("total_compactions", 0) + 1

    # Persister état + journal + tableau de bord
    st["cycle_count"] += 1
    st["total_questions_tested"] = st.get("total_questions_tested", 0) + len(mined)
    # Garder jusqu'à 200 000 hashes en mémoire persistante (~3 Mo max)
    st["seen_hashes"] = list(seen)[-200000:]
    save_state(st)

    report = {
        "cycle": st["cycle_count"],
        "mode": web_mode,
        "web_docs_fetched": web_docs_fetched,
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "elapsed_s": round(time.perf_counter() - t0, 1),
        "batch_size": len(mined),
        "sources": src_counts,
        "verdict_before": v_before,
        "hypoth_before": h_before,
        "abst_before": a_before,
        "verdict_after": v_after,
        "hypoth_after": h_after,
        "abst_after": a_after,
        "new_edges": 0 if rolled_back else len(new_triples),
        "blocked_neant": blocked_neant,
        "off_canary_rejected": off_canary_rejected,
        "shard_id": None if rolled_back else shard_id,
        "rolled_back": rolled_back,
        "canary": canary,
        "compaction": comp_info,
        "rectified_count": len(rectified),
        "rectified_samples": rectified[:15],
        "questions_sample": [{"src": r["src"], "q": r["q"], "before": r["verdict"], "after": a["verdict"], "top": a["top"]} for r, a in zip(before_rows, after_rows)],
    }

    journal = load_journal()
    journal.append(report)
    save_journal(journal)
    write_dashboard_md(st, journal)

    if verbose:
        print(f"  5. Passe APRES : VERDICT={v_after} (+{v_after - v_before}) | HYPOTHESE={h_after} | ABSTENTION={a_after} | Rectifiees={len(rectified)}")
        for ex in rectified[:10]:
            print(f"     [{ex['src']:<11s}] {ex['before']} -> {ex['after']} | {ex['top']} | {ex['q'][:65]}")
        print(f"  Cycle #{st['cycle_count']} scelle en {report['elapsed_s']}s -> {DASHBOARD_MD}")
    return report


def show_status() -> None:
    st = load_state()
    journal = load_journal()
    running = PID_FILE.exists()
    print(f"Demon Curiosite Alix : {'ACTIF (PID=' + PID_FILE.read_text().strip() + ')' if running else 'ARRETE'}")
    print(f"  Cycles={st['cycle_count']} | Questions={st['total_questions_tested']} | Aretes apprises=+{st['total_edges_learned']} | Rollbacks={st['total_rollbacks']} | Compactions={st['total_compactions']}")
    if journal:
        last = journal[-1]
        can = last.get("canary", {})
        print(f"  Dernier cycle #{last['cycle']} ({last['timestamp']}) : VERDICT {last['verdict_before']}->{last['verdict_after']}/{last['batch_size']} | +{last['new_edges']} aretes | Canari={'PASS' if can.get('passed') else 'ROLLBACK'}")


def main() -> None:
    ap = argparse.ArgumentParser(description="Démon local de curiosité épistémique Alix V10.3")
    ap.add_argument("--once", action="store_true", help="Exécute un seul cycle contrôlé et s'arrête")
    ap.add_argument("--loop", action="store_true", help="Tourne en démon continu (arrêt propre via --stop)")
    ap.add_argument("--web", action="store_true", help="Mode hybride : Cathédrale locale + Web scientifique ouvert (OpenAlex/Wiki/ArXiv)")
    ap.add_argument("--web-only", action="store_true", help="Mode 100%% Web scientifique ouvert (whitelist 4 hôtes)")
    ap.add_argument("--batch", type=int, default=30, help="Nombre de questions inédites par cycle (défaut: 30)")
    ap.add_argument("--interval", type=int, default=300, help="Pause en secondes entre deux cycles en mode --loop")
    ap.add_argument("--max-cycles", type=int, default=0, help="Limite optionnelle de cycles en mode --loop (0 = infini)")
    ap.add_argument("--status", action="store_true", help="Affiche l'état du démon et le bilan cumulé")
    ap.add_argument("--stop", action="store_true", help="Demande l'arrêt propre du démon actif")
    args = ap.parse_args()

    web_mode = "web_only" if args.web_only else ("hybrid" if args.web else "off")

    if args.status:
        show_status()
        return
    if args.stop:
        STOP_FLAG.write_text(f"stop requested at {time.strftime('%Y-%m-%d %H:%M:%S')}\n", encoding="utf-8")
        print(f"Drapeau d'arret cree : {STOP_FLAG}")
        return

    set_low_priority_windows()
    if STOP_FLAG.exists():
        STOP_FLAG.unlink()

    PID_FILE.write_text(str(os.getpid()), encoding="utf-8")
    try:
        if args.once or not args.loop:
            run_one_cycle(batch_size=args.batch, verbose=True, web_mode=web_mode)
        else:
            done = 0
            while not STOP_FLAG.exists():
                run_one_cycle(batch_size=args.batch, verbose=True, web_mode=web_mode)
                done += 1
                if args.max_cycles > 0 and done >= args.max_cycles:
                    break
                # Sommeil interruptible par tranches de 5 secondes
                slept = 0
                while slept < args.interval and not STOP_FLAG.exists():
                    time.sleep(min(5, args.interval - slept))
                    slept += 5
            print("Arret propre du demon de curiosite.")
    finally:
        try:
            if PID_FILE.exists():
                PID_FILE.unlink()
        except Exception:
            pass


if __name__ == "__main__":
    main()
