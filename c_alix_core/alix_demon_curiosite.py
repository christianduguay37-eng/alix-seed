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
import alix_curiosite_db as cdb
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
    db = cdb.AlixCuriositeDB()
    try:
        st = db.load_state_dict()
        st["seen_hashes_count"] = db.count_seen()
        st["pending_edges"] = db.count_pending_edges()
        st["committed_edges"] = db.count_committed_edges()
        return st
    finally:
        db.close()


def save_state(st: dict) -> None:
    db = cdb.AlixCuriositeDB()
    try:
        db.save_state_dict(st)
    finally:
        db.close()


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
def maybe_compact_learned_shards(max_active_learned: int = 10, db: cdb.AlixCuriositeDB | None = None) -> dict:
    mf = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    # Ne jamais compacter shard_10 (socle V10.0 pré-ledger) : compacter uniquement les shards >= 11 !
    learned_shards = [s for s in mf.get("shards", []) if s.get("name") == "appris_zeros" and int(s["shard_id"]) >= 11]
    if len(learned_shards) <= max_active_learned:
        return {"compacted": False, "active_learned_shards": len(learned_shards)}

    own_db = db is None
    if own_db:
        db = cdb.AlixCuriositeDB()
    try:
        all_triples = db.get_all_committed_triples()
    finally:
        if own_db:
            db.close()
    if not all_triples:
        return {"compacted": False, "active_learned_shards": len(learned_shards)}

    old_ids = {int(s["shard_id"]) for s in learned_shards}
    cdb.reclaim_obsolete_shard_slots()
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

    rec = cdb.reclaim_obsolete_shard_slots()
    subprocess.run([sys.executable, str(CORE_DIR / "forge_pensee_dense_csr.py")], check=True, stdout=subprocess.DEVNULL)
    return {
        "compacted": True,
        "merged_old_shards": sorted(old_ids),
        "new_shard_id": new_id,
        "reclaimed_slots": len(rec["reclaimed_sids"]),
        "edges": meta["edges"],
    }


def flush_pending_to_shard(db: cdb.AlixCuriositeDB, st: dict, verbose: bool = True) -> dict:
    """
    Consolide TOUTES les arêtes accumulées dans le tampon SQLite (`committed=0`)
    en UN seul shard KSIL + 1 seul reforge CSR + Porte Horus Canari + Auto-Rollback !
    Divise par 10-20x l'usure SSD et recycle automatiquement les vieux slots libérés.
    """
    pending = db.get_pending_triples()
    if not pending:
        return {"flushed": False, "edges": 0, "shard_id": None, "rolled_back": False, "canary": run_horus_canary(), "compaction": {"compacted": False}}

    rec = cdb.reclaim_obsolete_shard_slots()
    manifest_backup_text = MANIFEST_PATH.read_text(encoding="utf-8")
    base_canary = run_horus_canary()
    req_witness = max(0, base_canary["witness_verdict"])

    meta = abz.write_shard10_appris(pending)
    shard_id = int(meta["shard_id"])
    subprocess.run([sys.executable, str(CORE_DIR / "forge_pensee_dense_csr.py")], check=True, stdout=subprocess.DEVNULL)

    canary = run_horus_canary(min_witness_verdict=req_witness)
    rolled_back = False
    comp_info: dict = {"compacted": False}

    if not canary["passed"]:
        rolled_back = True
        MANIFEST_PATH.write_text(manifest_backup_text, encoding="utf-8")
        db.drop_pending_edges()
        cdb.reclaim_obsolete_shard_slots()
        subprocess.run([sys.executable, str(CORE_DIR / "forge_pensee_dense_csr.py")], check=True, stdout=subprocess.DEVNULL)
        st["total_rollbacks"] = st.get("total_rollbacks", 0) + 1
        qa_audit = None
    else:
        n_comm = db.mark_pending_committed(shard_id)
        st["total_edges_learned"] = st.get("total_edges_learned", 0) + n_comm
        st["total_flushes"] = st.get("total_flushes", 0) + 1
        qa_audit = db.quality_audit(shard_ids=[shard_id], sample_size=10, rel_names=abz.REL_NAMES)
        comp_info = maybe_compact_learned_shards(max_active_learned=10, db=db)
        if comp_info.get("compacted"):
            st["total_compactions"] = st.get("total_compactions", 0) + 1

    if verbose:
        print(
            f"  [FLUSH -> shard_{shard_id:02d}] {len(pending)} aretes | slots_recycles={len(rec['reclaimed_sids'])} | "
            f"Canari={'PASS' if canary['passed'] else 'FAIL->ROLLBACK'} "
            f"({canary['absurd_blocked']}/12, {canary['fp_refuted']}/10, {canary['witness_verdict']}/12)"
            f"{' [COMPACT->s' + str(comp_info['new_shard_id']) + ']' if comp_info.get('compacted') else ''}"
        )
        if qa_audit and qa_audit["total_edges"] > 0:
            rel_str = " ".join(f"{k}={v}%" for k, v in qa_audit["rel_pct"].items())
            print(f"  [AUDIT QUALITE shard_{shard_id:02d}] {rel_str} | symetrie={qa_audit['symmetry_pct']}% | top={qa_audit['top_nodes'][:5]}")
            for s_ex in qa_audit["random_sample"][:5]:
                print(f"     RAND: {s_ex['edge']} (cnt={s_ex['cnt']}) | {s_ex['prov'][:90]}")

    return {
        "flushed": True,
        "edges": 0 if rolled_back else len(pending),
        "shard_id": None if rolled_back else shard_id,
        "reclaimed_slots": len(rec["reclaimed_sids"]),
        "rolled_back": rolled_back,
        "canary": canary,
        "compaction": comp_info,
        "quality_audit": qa_audit,
    }


def write_dashboard_md(st: dict, journal: list, db: cdb.AlixCuriositeDB | None = None) -> None:
    last = journal[-1] if journal else {}
    own = db is None
    if own:
        db = cdb.AlixCuriositeDB()
    try:
        n_seen = db.count_seen()
        n_comm = db.count_committed_edges()
        n_pend = db.count_pending_edges()
        f_unexp, f_tot = db.count_frontier()
    finally:
        if own:
            db.close()

    lines = [
        "# État du Démon Local de Curiosité Épistémique (Alix V10.9 — Typage Strict + Audit Réel)",
        "",
        f"- **Dernière mise à jour :** {time.strftime('%Y-%m-%d %H:%M:%S')}",
        f"- **Cycles exécutés :** {st['cycle_count']} (flushes consolidés : {st.get('total_flushes', 0)} | rollbacks : {st['total_rollbacks']} | compactions LSM : {st['total_compactions']})",
        f"- **Questions inédites explorées :** {st['total_questions_tested']} (hashes SQLite uniques : {n_seen})",
        f"- **Mémoire SQLite (`alix_curiosite.db`) :** `{n_comm}` arêtes commitées | `{n_pend}` en tampon (avant prochain flush)",
        f"- **Frontière de curiosité organique :** `{f_unexp}` pistes neuves à explorer / `{f_tot}` découvertes",
        "",
    ]
    if last:
        can = last.get("canary") or {}
        lines.extend([
            "## Dernier cycle",
            f"- **Date :** {last.get('timestamp')} ({last.get('elapsed_s')} s | mode `{last.get('mode', 'off')}`)",
            f"- **Questions du lot :** {last.get('batch_size')} ({last.get('sources')})",
            f"- **Passe AVANT -> APRÈS :** VERDICT `{last.get('verdict_before')}` ➔ **`{last.get('verdict_after')}`** (+{last.get('rectified_count')} rectifiées)",
            f"- **Nouvelles arêtes :** `+{last.get('staged_edges', last.get('new_edges'))}` tamponnées | flush=`{last.get('flushed')}` (shard `{last.get('shard_id')}`, G9=`{last.get('blocked_neant')}`, hors-Canari=`{len(last.get('off_canary_rejected', []))}`)",
            f"- **Porte Horus Canari :** `{'PASS' if can.get('passed') else ('DEFERRED_BUFFER' if not can else 'FAIL -> ROLLBACK')}` "
            + (
                f"(Absurdes `{can.get('absurd_blocked')}/{can.get('absurd_total')}` · "
                f"Fausses prémisses `{can.get('fp_refuted')}/{can.get('fp_total')}` · "
                f"Témoins `{can.get('witness_verdict')}/{can.get('witness_total')}` en {can.get('elapsed_ms')} ms)"
                if can else "(en attente du seuil de flush)"
            ),
            "",
            "### Exemples rectifiés dans ce cycle",
        ])
        for ex in last.get("rectified_samples", [])[:10]:
            lines.append(f"- `[{ex['src']}]` {ex['before']} ➔ **{ex['after']}** — *{ex['q']}* (`{ex['top']}`)")

        qa = last.get("quality_audit")
        if qa and qa.get("total_edges", 0) > 0:
            rel_s = " · ".join(f"**{k}** `{v}%` ({qa['rel_counts'].get(k, 0)})" for k, v in qa.get("rel_pct", {}).items())
            lines.extend([
                "",
                f"## Audit Qualité Réel — Dernier Flush (shard `{last.get('shard_id')}`, `{qa['total_edges']}` arêtes, échantillon aléatoire non filtré)",
                f"- **Répartition des relations :** {rel_s}",
                f"- **Symétrie bidirectionnelle (`A→B` & `B→A`) :** `{qa['symmetry_pct']}%`",
                f"- **Top 8 nœuds :** `{qa['top_nodes'][:8]}`",
                "",
                "### 10 arêtes tirées au hasard brut (avec provenance)",
            ])
            for s_ex in qa.get("random_sample", [])[:10]:
                lines.append(f"- `{s_ex['edge']}` (cnt={s_ex['cnt']}) — _{s_ex['prov']}_")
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


def run_one_cycle(
    batch_size: int = 30,
    verbose: bool = True,
    web_mode: str = "off",
    flush_threshold: int = 0,
    force_flush: bool = True,
) -> dict:
    """
    web_mode:
      - "off"      : 100% hors ligne (Cathédrale NVMe locale uniquement)
      - "hybrid"   : 50% web scientifique (16 hôtes HTTP 200) + 50% Cathédrale locale
      - "web_only" : 100% web scientifique ouvert (16 hôtes HTTP 200)
    flush_threshold:
      - 0 (ou force_flush=True) : grave immédiatement un shard + CSR à la fin du cycle
      - > 0 (ex: 1500 en mode --loop) : accumule dans SQLite WAL et ne grave 1 shard + CSR
        que quand le tampon atteint `flush_threshold` arêtes (économise slots & SSD x15 !).
    """
    t0 = time.perf_counter()
    db = cdb.AlixCuriositeDB()
    try:
        st = db.load_state_dict()
        seen = db.load_seen_set()

        # Frontière de curiosité organique : piocher 2 pistes EN + 2 pistes FR découvertes précédemment !
        dyn_en = db.pop_frontier_terms("EN", limit=2) if web_mode in ("hybrid", "web_only") else []
        dyn_fr = db.pop_frontier_terms("FR", limit=2) if web_mode in ("hybrid", "web_only") else []

        fr_source_rgs: List[int] = []
        seed_docs_map: Dict[str, List[Tuple[str, str]]] = {}
        mined: List[Tuple[str, str]] = []

        if web_mode == "web_only":
            if verbose:
                print("=" * 92)
                print(f"CYCLE CURIOSITE #{st['cycle_count'] + 1} [WEB V10.9] — {batch_size} Q (frontiere EN={dyn_en} FR={dyn_fr})...")
                print("=" * 92)
            mined, seed_docs_map = aweb.mine_web_questions(
                st, seen, q_hash, target_total=batch_size,
                dynamic_topics_en=dyn_en, dynamic_topics_fr=dyn_fr,
            )
        elif web_mode == "hybrid":
            n_web = max(6, batch_size // 2)
            n_loc = max(4, batch_size - n_web)
            n_os = max(2, (n_loc * 4) // 10)
            n_fr = max(2, (n_loc * 4) // 10)
            n_ax = max(2, n_loc - n_os - n_fr)
            if verbose:
                print("=" * 92)
                print(f"CYCLE CURIOSITE #{st['cycle_count'] + 1} [HYBRIDE V10.8] — {batch_size} Q ({n_web} Web + {n_loc} Local)...")
                print("=" * 92)
            web_qs, seed_docs_map = aweb.mine_web_questions(
                st, seen, q_hash, target_total=n_web,
                dynamic_topics_en=dyn_en, dynamic_topics_fr=dyn_fr,
            )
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
                print(f"CYCLE CURIOSITE #{st['cycle_count'] + 1} [LOCAL V10.8] — {batch_size} Q ({n_os} OpenStax, {n_fr} WikiFR, {n_ax} ArXiv)...")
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

        # Enregistrer immédiatement les hashes uniques dans SQLite WAL (O(1), 0 doublon)
        db.record_questions([(q_hash(r["q"]), r["src"], r["q"], r["verdict"]) for r in before_rows])

        v_before = sum(1 for x in before_rows if x["verdict"] == "VERDICT")
        h_before = sum(1 for x in before_rows if x["verdict"] == "HYPOTHESE")
        a_before = len(before_rows) - v_before - h_before
        if verbose:
            print(f"  2. Passe AVANT : VERDICT={v_before} | HYPOTHESE={h_before} | ABSTENTION={a_before} ({len(failing)} a explorer)")

        # --- EXTRACTION CIBLÉE ---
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

        # Filtrer freq >= 2 & absentes de SQLite
        new_triples: Counter = Counter()
        for (s_tok, rel, d_tok), cnt in triples.items():
            if cnt < 2:
                continue
            ekey = f"{s_tok}|{rel}|{d_tok}"
            if not db.edge_exists(ekey):
                new_triples[(s_tok, rel, d_tok)] = cnt

        # --- AUDIT DIFFÉRENTIEL HORS-CANARI ---
        new_triples, off_canary_rejected = audit_candidate_edges_off_canary(new_triples)

        # Tamponner dans SQLite WAL (`committed=0`) + alimenter la frontière organique !
        n_staged = db.stage_edges(new_triples, provenance, abz.REL_NAMES)
        frontier_push = []
        for (s_tok, rel, d_tok), cnt in new_triples.most_common(12):
            if len(s_tok) >= 5 and len(d_tok) >= 5 and s_tok != d_tok:
                pk = f"{s_tok}--{abz.REL_NAMES.get(rel, rel)}-->{d_tok}"
                pv = provenance.get(pk, "")
                lang = "FR" if any(t in pv for t in ("WEB:hal:", "WEB:wikifr:", "openalex_fr")) else "EN"
                frontier_push.append((f"{s_tok} {d_tok}", lang, "edge_walk"))
        db.push_frontier_terms(frontier_push)

        pending_now = db.count_pending_edges()
        if verbose:
            extra_w = f" | docs_web={web_docs_fetched}" if web_docs_fetched else ""
            extra_r = f" | hors_canari_rej={len(off_canary_rejected)}" if off_canary_rejected else ""
            print(f"  3. Extraction ({time.perf_counter() - t_ext:.1f}s) : +{n_staged} aretes tamponnees (tampon={pending_now}) | G9={blocked_neant}{extra_w}{extra_r}")

        # --- DÉCISION DE FLUSH VERS SHARD KSIL + CSR ---
        do_flush = (force_flush and pending_now > 0) or (flush_threshold > 0 and pending_now >= flush_threshold)
        quality_audit = None
        if do_flush:
            fres = flush_pending_to_shard(db, st, verbose=verbose)
            flushed = fres["flushed"]
            shard_id = fres["shard_id"]
            rolled_back = fres["rolled_back"]
            canary = fres["canary"]
            comp_info = fres["compaction"]
            committed_now = fres["edges"]
            quality_audit = fres.get("quality_audit")
        else:
            flushed = False
            shard_id = None
            rolled_back = False
            canary = None
            comp_info = {"compacted": False}
            committed_now = 0
            if verbose:
                print(f"  4. Tampon SQLite : {pending_now}/{flush_threshold} aretes (flush differe -> 0 ecriture CSR/SSD !)")

        # --- PASSE APRÈS (uniquement si un flush a mis à jour le CSR !) ---
        rectified = []
        if flushed and not rolled_back:
            b2 = AlixCCoreBridge()
            after_rows = []
            try:
                for row in before_rows:
                    r = b2.think(row["q"], auto_learn=False)
                    top = f"{r['chains'][0]['src']} --[{r['chains'][0]['rel1']}]--> {r['chains'][0]['dst']} ({r['chains'][0]['score']:.2f})" if r["chains"] else ""
                    after_rows.append({"verdict": r["verdict"], "conf": round(r["confidence"], 3), "top": top})
                    if (row["verdict"] != r["verdict"] and r["verdict"] in ("VERDICT", "HYPOTHESE")) or (r["confidence"] > row["conf"] + 0.15):
                        rectified.append({
                            "src": row["src"], "q": row["q"],
                            "before": f"{row['verdict']}({row['conf']:.2f})",
                            "after": f"{r['verdict']}({r['confidence']:.2f})",
                            "top": top,
                        })
            finally:
                b2.close()
            v_after = sum(1 for x in after_rows if x["verdict"] == "VERDICT")
            h_after = sum(1 for x in after_rows if x["verdict"] == "HYPOTHESE")
            a_after = len(after_rows) - v_after - h_after
        else:
            after_rows = [{"verdict": r["verdict"], "conf": r["conf"], "top": r["top"]} for r in before_rows]
            v_after, h_after, a_after = v_before, h_before, a_before

        st["cycle_count"] += 1
        st["total_questions_tested"] = st.get("total_questions_tested", 0) + len(mined)
        db.save_state_dict(st)

        report = {
            "cycle": st["cycle_count"],
            "mode": web_mode,
            "web_docs_fetched": web_docs_fetched,
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "elapsed_s": round(time.perf_counter() - t0, 1),
            "batch_size": len(mined),
            "sources": src_counts,
            "frontier_used": {"EN": dyn_en, "FR": dyn_fr},
            "verdict_before": v_before,
            "hypoth_before": h_before,
            "abst_before": a_before,
            "verdict_after": v_after,
            "hypoth_after": h_after,
            "abst_after": a_after,
            "staged_edges": n_staged,
            "pending_buffer": db.count_pending_edges(),
            "flushed": flushed,
            "new_edges": committed_now if flushed else n_staged,
            "blocked_neant": blocked_neant,
            "off_canary_rejected": off_canary_rejected,
            "shard_id": shard_id,
            "rolled_back": rolled_back,
            "canary": canary,
            "compaction": comp_info,
            "quality_audit": quality_audit,
            "rectified_count": len(rectified),
            "rectified_samples": rectified[:15],
            "questions_sample": [{"src": r["src"], "q": r["q"], "before": r["verdict"], "after": a["verdict"], "top": a["top"]} for r, a in zip(before_rows, after_rows)],
        }

        journal = load_journal()
        journal.append(report)
        save_journal(journal)
        write_dashboard_md(st, journal, db=db)

        if verbose:
            print(f"  5. Bilan cycle #{st['cycle_count']} ({report['elapsed_s']}s) : VERDICT {v_before}->{v_after} | tampon={report['pending_buffer']} | rectifiees={len(rectified)}")
            for ex in rectified[:8]:
                print(f"     [{ex['src']:<15s}] {ex['before']} -> {ex['after']} | {ex['top']} | {ex['q'][:60]}")
        return report
    finally:
        db.close()


def show_status() -> None:
    st = load_state()
    journal = load_journal()
    running = PID_FILE.exists()
    print(f"Demon Curiosite Alix V10.8 (SQLite WAL) : {'ACTIF (PID=' + PID_FILE.read_text().strip() + ')' if running else 'ARRETE'}")
    print(
        f"  Cycles={st['cycle_count']} | Questions={st['total_questions_tested']} (uniques={st.get('seen_hashes_count', 0)}) "
        f"| Aretes SQLite={st.get('committed_edges', 0)} (+{st.get('pending_edges', 0)} en tampon) "
        f"| Flushes={st.get('total_flushes', 0)} | Rollbacks={st['total_rollbacks']} | Compactions={st['total_compactions']}"
    )
    if journal:
        last = journal[-1]
        can = last.get("canary") or {}
        c_tag = "PASS" if can.get("passed") else ("TAMPON" if not can else "ROLLBACK")
        print(f"  Dernier cycle #{last['cycle']} ({last['timestamp']}) : VERDICT {last['verdict_before']}->{last['verdict_after']}/{last['batch_size']} | +{last.get('staged_edges', last['new_edges'])} ar | Canari={c_tag}")


def main() -> None:
    ap = argparse.ArgumentParser(description="Démon local de curiosité épistémique Alix V10.8 (SQLite WAL)")
    ap.add_argument("--once", action="store_true", help="Exécute un seul cycle contrôlé et s'arrête")
    ap.add_argument("--loop", action="store_true", help="Tourne en démon continu (arrêt propre via --stop)")
    ap.add_argument("--web", action="store_true", help="Mode hybride : Cathédrale locale + Web scientifique ouvert (16 hôtes HTTP 200)")
    ap.add_argument("--web-only", action="store_true", help="Mode 100%% Web scientifique ouvert (16 hôtes HTTP 200)")
    ap.add_argument("--batch", type=int, default=60, help="Nombre de questions inédites par cycle (défaut: 60)")
    ap.add_argument("--flush-edges", type=int, default=1500, help="Seuil d'arêtes en tampon SQLite avant 1 gravure shard + CSR en mode --loop (défaut: 1500)")
    ap.add_argument("--flush-now", action="store_true", help="Force le flush immédiat du tampon SQLite vers un shard + CSR puis quitte")
    ap.add_argument("--interval", type=int, default=30, help="Pause en secondes entre deux cycles en mode --loop (défaut: 30s)")
    ap.add_argument("--max-cycles", type=int, default=0, help="Limite optionnelle de cycles en mode --loop (0 = infini)")
    ap.add_argument("--status", action="store_true", help="Affiche l'état du démon et le bilan cumulé")
    ap.add_argument("--audit", type=int, nargs="?", const=15, default=0, help="Lance un audit qualité réel aléatoire (N arêtes brutes, défaut 15) sur la base SQLite")
    ap.add_argument("--stop", action="store_true", help="Demande l'arrêt propre du démon actif (avec flush final)")
    args = ap.parse_args()

    web_mode = "web_only" if args.web_only else ("hybrid" if args.web else "off")

    if args.audit > 0:
        db = cdb.AlixCuriositeDB()
        try:
            qa = db.quality_audit(sample_size=args.audit, rel_names=abz.REL_NAMES)
            print("=" * 92)
            print(f"AUDIT QUALITE REEL ALIX V10.9 ({qa['total_edges']} aretes commitees dans SQLite)")
            print("=" * 92)
            print("  Relations :", qa["rel_pct"], qa["rel_counts"])
            print(f"  Symetrie  : {qa['symmetry_pct']}% | Top 10 noeuds : {qa['top_nodes']}")
            print(f"\n  Echantillon 100% aleatoire ({len(qa['random_sample'])} aretes brutes) :")
            for i, ex in enumerate(qa["random_sample"], 1):
                print(f"   {i:2d}. [s{ex['shard_id']}] {ex['edge']:<46s} (cnt={ex['cnt']}) | {ex['prov'][:80]}")
        finally:
            db.close()
        return

    if args.status:
        show_status()
        return
    if args.stop:
        STOP_FLAG.write_text(f"stop requested at {time.strftime('%Y-%m-%d %H:%M:%S')}\n", encoding="utf-8")
        print(f"Drapeau d'arret cree : {STOP_FLAG}")
        return
    if args.flush_now:
        db = cdb.AlixCuriositeDB()
        try:
            st = db.load_state_dict()
            flush_pending_to_shard(db, st, verbose=True)
            db.save_state_dict(st)
        finally:
            db.close()
        return

    set_low_priority_windows()
    if STOP_FLAG.exists():
        STOP_FLAG.unlink()

    PID_FILE.write_text(str(os.getpid()), encoding="utf-8")
    try:
        if args.once or not args.loop:
            run_one_cycle(batch_size=args.batch, verbose=True, web_mode=web_mode, flush_threshold=0, force_flush=True)
        else:
            done = 0
            while not STOP_FLAG.exists():
                run_one_cycle(
                    batch_size=args.batch, verbose=True, web_mode=web_mode,
                    flush_threshold=args.flush_edges, force_flush=False,
                )
                done += 1
                if args.max_cycles > 0 and done >= args.max_cycles:
                    break
                slept = 0
                while slept < args.interval and not STOP_FLAG.exists():
                    time.sleep(min(5, args.interval - slept))
                    slept += 5
            # Flush final propre à la sortie du mode --loop pour ne rien laisser dans le tampon !
            db = cdb.AlixCuriositeDB()
            try:
                if db.count_pending_edges() > 0:
                    st = db.load_state_dict()
                    flush_pending_to_shard(db, st, verbose=True)
                    db.save_state_dict(st)
            finally:
                db.close()
            print("Arret propre du demon de curiosite V10.8.")
    finally:
        try:
            if PID_FILE.exists():
                PID_FILE.unlink()
        except Exception:
            pass


if __name__ == "__main__":
    main()
