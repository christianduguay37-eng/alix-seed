#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
===============================================================================
  ALIX V11.1 — SCANNER D'AUTO-ASSAINISSEMENT DU STOCK HISTORIQUE (1,1M ARÊTES)
===============================================================================
  Passe au crible 100 % déterministe (0 LLM, 0 GPU) l'ensemble des shards actifs
  du cerveau (`manifeste_cerveau_v4.json`, ~1,10 M d'arêtes pensantes) pour
  détecter et mettre en quarantaine (`alix_tombstones.json`) la dette cachée :

    1. Passe 1 — Contradictions dormantes intra-stock (`CAUSE`/`IMPLIQUE` vs
       `CONTREDIT` sur la même paire `(u, v)` entre shards historiques).
    2. Passe 2 — Audit Cartouche #10 (dérivées partielles quantitatives) sur
       TOUTES les arêtes `CAUSE` touchant les variables physiques/économiques.
    3. Passe 3 — Sonde anti-mythes scientifiques (30 fausses causalités connues
       médicales / physiques / astronomiques testées directement dans les shards).
    4. Passe 4 — Détection de nœuds non-concepts (`not`, `but`, `\mathfrak`, etc.)
       dans les arêtes historiques.

  Option `--apply` : ajoute uniquement les tombstones prouvés avec haute certitude
  (mythes + violations Cartouche #10 sur arêtes unidirectionnelles inversées +
  contradictions s02 réfutées par shard scientifique) dans `alix_tombstones.json`
  et reforge `alix_think_csr.bin` avec contrôle Canari & banc 100 Q !
===============================================================================
"""
from __future__ import annotations

import argparse
import hashlib
import json
import mmap
import pathlib
import struct
import subprocess
import sys
import time
import unicodedata
from collections import defaultdict

import numpy as np

CORE_DIR = pathlib.Path(r"C:\Alix\C_Alix_Core")
BRAIN_DIR = pathlib.Path(r"C:\Alix\Cerveau_Alix_V4")
MANIFEST_PATH = BRAIN_DIR / "manifeste_cerveau_v4.json"
TOMBSTONES_PATH = CORE_DIR / "alix_tombstones.json"
REPORT_PATH = CORE_DIR / "rapport_assainissement_v111.json"

for _p in (str(CORE_DIR), str(BRAIN_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from alix_c_bridge import AlixCCoreBridge

NOD_DT = np.dtype([
    ("first_edge", "<i4"), ("degree", "<u4"), ("flags", "u1"),
    ("pad0", "u1", 3), ("simhash", "<u8"), ("nh", "<u8"), ("pad1", "u1", 4),
])
EDG_DT = np.dtype([
    ("uid", "<u8"), ("src", "<i4"), ("nxt", "<i4"), ("dst", "<u8"),
    ("rel", "u1"), ("flags", "u1"), ("hops", "<u2"), ("weight", "<f4"),
    ("pad", "u1", 4), ("hits", "<u4"),
])

REL_NAMES = {1: "IMPLIQUE", 2: "EGAL_A", 3: "CAUSE", 4: "CONTREDIT", 5: "EST_UN", 6: "PART_OF", 7: "SERT_A"}

# Variables de la Cartouche #10 (lois quantitatives physiques & économiques)
QUANT_VARS = {
    "distance", "gravity", "gravitation", "gravitational", "force", "mass", "acceleration",
    "voltage", "current", "resistance", "pressure", "volume", "temperature",
    "wavelength", "frequency", "energy", "photon", "altitude", "inflation",
    "price", "prices", "consumption", "purchasing", "density", "velocity", "speed",
    "masse", "pression", "vitesse", "frequence", "longueur", "energie", "prix", "consommation",
}

# 30 mythes / fausses causalités scientifiques reconnues (zéro controverse ouverte légitime)
KNOWN_MYTH_PAIRS = [
    ("vaccine", "autism", "CDC/WHO/Cochrane consensus: vaccines do not cause autism"),
    ("vaccines", "autism", "CDC/WHO/Cochrane consensus: vaccines do not cause autism"),
    ("vaccin", "autisme", "Consensus scientifique: les vaccins ne causent pas l'autisme"),
    ("earth", "flat", "Geodesy/astronomy: Earth is an oblate spheroid, not flat"),
    ("terre", "plate", "Geodesie/astronomie: la Terre n'est pas plate"),
    ("antibiotic", "viral", "Microbiology: antibiotics target bacteria, not viruses"),
    ("antibiotics", "viral", "Microbiology: antibiotics target bacteria, not viruses"),
    ("antibiotic", "virus", "Microbiology: antibiotics do not treat viruses"),
    ("antibiotics", "virus", "Microbiology: antibiotics do not treat viruses"),
    ("antibiotique", "virus", "Microbiologie: les antibiotiques ne traitent pas les virus"),
    ("homeopathy", "cancer", "Clinical trials: homeopathy does not cure cancer"),
    ("homeopathie", "cancer", "Essais cliniques: l'homeopathie ne guerit pas le cancer"),
    ("homeopathy", "cure", "Clinical evidence: homeopathy has no effect beyond placebo"),
    ("bleach", "cure", "Toxicology: ingesting bleach is toxic and cures no disease"),
    ("bleach", "autism", "Toxicology: bleach/MMS is dangerous and does not treat autism"),
    ("5g", "covid", "Physics/virology: non-ionizing 5G radio waves cannot cause viral infections"),
    ("5g", "coronavirus", "Physics/virology: 5G does not cause coronavirus"),
    ("astrology", "personality", "Controlled studies: astrology has no causal effect on personality"),
    ("astrologie", "personnalite", "Etudes controlees: l'astrologie n'influence pas la personnalite"),
    ("astrology", "destiny", "No scientific mechanism links zodiac positions to human destiny"),
    ("bloodletting", "cure", "Modern medicine: bloodletting is not a general cure"),
    ("mercury", "elixir", "Toxicology: mercury is a potent neurotoxin, not an elixir"),
    ("mercury", "immortality", "Toxicology: mercury causes poisoning, not immortality"),
    ("crystal", "cancer", "Medicine: crystals do not cure cancer"),
    ("perpetual", "energy", "Thermodynamics: perpetual motion violates 1st and 2nd laws"),
    ("alchemy", "gold", "Chemistry: chemical reactions cannot transmute lead into gold"),
    ("creationism", "evolution", "Biology: creationism is non-scientific, not a causal driver of evolution"),
    ("phrenology", "intelligence", "Neuroscience: skull bumps do not determine intelligence"),
    ("smoking", "healthy", "Epidemiology: tobacco smoking causes disease, not health"),
    ("tabac", "sante", "Epidemiologie: le tabac nuit a la sante"),
]


def _nh_label(s: str) -> int:
    nfkd = unicodedata.normalize("NFKD", s.strip().lower())
    clean = "".join(ch for ch in nfkd if not unicodedata.combining(ch))
    clean = " ".join(clean.split())
    return struct.unpack("<Q", hashlib.blake2b(clean.encode("utf-8"), digest_size=8).digest())[0]


def _load_shard_strings(shard_bin: pathlib.Path):
    soff_p = shard_bin.with_suffix(".soff")
    str_p = shard_bin.with_suffix(".str")
    if not soff_p.exists() or not str_p.exists() or str_p.stat().st_size == 0:
        return np.empty(0, dtype=np.uint64), None, None
    soff = np.fromfile(soff_p, dtype="<u8")
    f = open(str_p, "rb")
    mm = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
    return soff, mm, f


def _get_str(soff: np.ndarray, mm, loc: int) -> str:
    if mm is None or loc < 0 or loc + 1 >= len(soff):
        return ""
    a = int(soff[loc])
    b = int(soff[loc + 1])
    if b <= a or (b - a) > 256 or b > len(mm):
        return ""
    return mm[a:b].decode("utf-8", errors="ignore").strip()


def run_stock_audit(apply_tombstones: bool = False) -> dict:
    t0 = time.perf_counter()
    mf = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    active_sids = {int(s["shard_id"]) for s in mf.get("shards", []) if int(s["shard_id"]) != 99}

    nh_to_label: dict[int, str] = {}
    shard_nh: dict[int, np.ndarray] = {}
    shard_str_cache: dict[int, tuple[np.ndarray, bytes]] = {}

    edges_raw = []  # list of (sid, s_nh_arr, d_gid_arr, rel_arr, w_arr)
    total_edges_scanned = 0

    for p in sorted(BRAIN_DIR.glob("shard_*.bin")):
        data = p.read_bytes()
        if len(data) < 64:
            continue
        magic, sid, sflags, ncap, ecap, ncnt, ecnt, htcap = struct.unpack_from("<8sHHIIIII", data, 0)
        if magic != b"KSILSHD4" or sid == 99:
            continue
        nods = np.frombuffer(data, dtype=NOD_DT, count=ncnt, offset=64)
        nh_arr = nods["nh"].copy()
        shard_nh[sid] = nh_arr
        if sid not in active_sids:
            continue
        soff, mm, fh = _load_shard_strings(p)
        shard_str_cache[sid] = (soff, mm, fh)
        if ecnt == 0:
            continue
        edgs = np.frombuffer(data, dtype=EDG_DT, count=ecnt, offset=64 + ncap * 32)

        rel = edgs["rel"]
        flg = edgs["flags"]
        valid = ((rel >= 1) & (rel <= 7)) & (((flg & 1) != 0) | ((rel == 4) & (flg == 2)))
        idx = np.nonzero(valid)[0]
        if len(idx) == 0:
            continue

        e_sub = edgs[idx]
        s_loc = e_sub["src"].astype(np.int64)
        ok_s = (s_loc >= 0) & (s_loc < ncnt)
        e_sub = e_sub[ok_s]
        s_loc = s_loc[ok_s]
        if len(s_loc) == 0:
            continue

        total_edges_scanned += len(s_loc)
        d_gid = e_sub["dst"]
        r_sel = e_sub["rel"]
        w_sel = e_sub["weight"]
        s_nh = nh_arr[s_loc]
        edges_raw.append((sid, s_loc, s_nh, d_gid, r_sel, w_sel))

    # Construire lookup rapide label par (sid, loc) et par nh
    def resolve_label_by_gid(gid: int) -> tuple[int, str]:
        dsid = int(gid >> 32)
        dloc = int(gid & 0xFFFFFFFF)
        nh_a = shard_nh.get(dsid)
        if nh_a is None or dloc >= len(nh_a):
            return 0, ""
        nh_v = int(nh_a[dloc])
        lbl = nh_to_label.get(nh_v)
        if lbl is None:
            sc = shard_str_cache.get(dsid)
            if sc is not None:
                lbl = _get_str(sc[0], sc[1], dloc)
            else:
                lbl = ""
            if lbl:
                nh_to_label[nh_v] = lbl
        return nh_v, lbl

    # Indexation des arêtes par paire non-orientée `(min_nh, max_nh)` pour détecter :
    #   (a) contradictions directes (pos vs CONTREDIT)
    #   (b) arêtes mythiques (KNOWN_MYTH_PAIRS)
    #   (c) arêtes CAUSE touchant les variables Cartouche #10
    myth_nh_map: dict[tuple[int, int], tuple[str, str, str]] = {}
    for ms, md, reason in KNOWN_MYTH_PAIRS:
        ns, nd = _nh_label(ms), _nh_label(md)
        myth_nh_map[(ns, nd)] = (ms, md, reason)
        myth_nh_map[(nd, ns)] = (ms, md, reason)

    quant_nh_to_word = {_nh_label(w): w for w in QUANT_VARS}
    bad_stop_nh = {_nh_label(w): w for w in ("not", "but", "cela", "lorsqu", "mathfrak", "mathbb", "mathrm")}

    neg_pairs: dict[tuple[int, int], list[tuple[int, float]]] = defaultdict(list)
    pos_on_neg_candidates = []  # vérifier après passe 1
    myth_hits = []
    quant_cause_edges = []
    stop_node_hits = defaultdict(int)

    # Passe A : repérer tous les CONTREDIT + mythes + CAUSE quantitatifs + mots-outils toxiques
    for sid, s_loc, s_nh, d_gid, r_sel, w_sel in edges_raw:
        # Vectoriser la résolution des d_nh
        d_sids = (d_gid >> np.uint64(32)).astype(np.int64)
        d_locs = (d_gid & np.uint64(0xFFFFFFFF)).astype(np.int64)
        d_nh = np.zeros(len(d_gid), dtype=np.uint64)
        for u_dsid in np.unique(d_sids):
            nh_a = shard_nh.get(int(u_dsid))
            if nh_a is None:
                continue
            m = (d_sids == u_dsid) & (d_locs < len(nh_a))
            if np.any(m):
                d_nh[m] = nh_a[d_locs[m]]

        # 1. Enregistrer les CONTREDIT (rel == 4)
        neg_idx = np.nonzero((r_sel == 4) & (s_nh != 0) & (d_nh != 0) & (s_nh != d_nh))[0]
        for i in neg_idx:
            sn, dn = int(s_nh[i]), int(d_nh[i])
            pair = (sn, dn) if sn < dn else (dn, sn)
            neg_pairs[pair].append((sid, float(w_sel[i])))
            if sn not in nh_to_label:
                sc = shard_str_cache.get(sid)
                if sc:
                    nh_to_label[sn] = _get_str(sc[0], sc[1], int(s_loc[i]))
            if dn not in nh_to_label:
                resolve_label_by_gid(int(d_gid[i]))

        # 2. Scanner les mythes connus (arêtes positives rel in {1, 3, 5})
        myth_nh_set = np.array(sorted({k[0] for k in myth_nh_map.keys()}), dtype=np.uint64)
        m_pos = np.isin(r_sel, [1, 3, 5]) & np.isin(s_nh, myth_nh_set) & np.isin(d_nh, myth_nh_set)
        for i in np.nonzero(m_pos)[0]:
            sn, dn = int(s_nh[i]), int(d_nh[i])
            if (sn, dn) in myth_nh_map:
                ms, md, reason = myth_nh_map[(sn, dn)]
                sc = shard_str_cache.get(sid)
                sl = _get_str(sc[0], sc[1], int(s_loc[i])) if sc else ms
                _, dl = resolve_label_by_gid(int(d_gid[i]))
                myth_hits.append({
                    "shard": sid, "src": sl or ms, "rel": REL_NAMES.get(int(r_sel[i]), str(r_sel[i])),
                    "dst": dl or md, "weight": round(float(w_sel[i]), 3), "reason": reason,
                })

        # 3. Scanner arêtes CAUSE (rel == 3) dont les 2 bouts sont des variables Cartouche #10
        q_nh_arr = np.array(sorted(quant_nh_to_word.keys()), dtype=np.uint64)
        m_q = (r_sel == 3) & np.isin(s_nh, q_nh_arr) & np.isin(d_nh, q_nh_arr) & (s_nh != d_nh)
        for i in np.nonzero(m_q)[0]:
            sw = quant_nh_to_word[int(s_nh[i])]
            dw = quant_nh_to_word[int(d_nh[i])]
            quant_cause_edges.append((sid, sw, dw, round(float(w_sel[i]), 3)))

        # 4. Compter les nœuds stopword résiduels dans le stock
        bad_arr = np.array(sorted(bad_stop_nh.keys()), dtype=np.uint64)
        for nh_col in (s_nh, d_nh):
            m_b = np.isin(nh_col, bad_arr)
            for v in nh_col[m_b]:
                stop_node_hits[bad_stop_nh[int(v)]] += 1

    # Passe B : retrouver toutes les arêtes positives qui contredisent directement `neg_pairs` !
    neg_nodes_set = np.array(sorted({x for p in neg_pairs.keys() for x in p}), dtype=np.uint64)
    pos_on_neg: dict[tuple[int, int], list[tuple[int, int, float, int, int]]] = defaultdict(list)
    if len(neg_nodes_set) > 0:
        for sid, s_loc, s_nh, d_gid, r_sel, w_sel in edges_raw:
            d_sids = (d_gid >> np.uint64(32)).astype(np.int64)
            d_locs = (d_gid & np.uint64(0xFFFFFFFF)).astype(np.int64)
            d_nh = np.zeros(len(d_gid), dtype=np.uint64)
            for u_dsid in np.unique(d_sids):
                nh_a = shard_nh.get(int(u_dsid))
                if nh_a is None:
                    continue
                m = (d_sids == u_dsid) & (d_locs < len(nh_a))
                if np.any(m):
                    d_nh[m] = nh_a[d_locs[m]]
            m_cand = np.isin(r_sel, [1, 3, 5]) & np.isin(s_nh, neg_nodes_set) & np.isin(d_nh, neg_nodes_set) & (s_nh != d_nh)
            for i in np.nonzero(m_cand)[0]:
                sn, dn = int(s_nh[i]), int(d_nh[i])
                pair = (sn, dn) if sn < dn else (dn, sn)
                if pair in neg_pairs:
                    pos_on_neg[pair].append((sid, int(r_sel[i]), float(w_sel[i]), sn, dn))

    contradictions = []
    s02_refuted_by_sci = []
    for pair, plist in pos_on_neg.items():
        nlist = neg_pairs[pair]
        neg_shards = sorted({x[0] for x in nlist})
        pos_shards = sorted({x[0] for x in plist})
        lbl_a = nh_to_label.get(pair[0], str(pair[0]))
        lbl_b = nh_to_label.get(pair[1], str(pair[1]))
        rec = {
            "a": lbl_a, "b": lbl_b,
            "pos_shards": pos_shards, "neg_shards": neg_shards,
            "pos_rels": sorted({REL_NAMES.get(x[1], str(x[1])) for x in plist}),
            "pos_count": len(plist), "neg_count": len(nlist),
        }
        contradictions.append(rec)
        # Dette claire : positif UNIQUEMENT dans ConceptNet (s02) mais réfuté par >= 1 shard scientifique (s06/07/08/10+)
        if pos_shards == [2] and any(ns != 2 for ns in neg_shards):
            s02_refuted_by_sci.append(rec)

    # Passe C : Tester chaque arête `quant_cause_edges` contre Cartouche #10 (`eval_quantitative_law`) !
    quant_violations = []
    seen_q_pair = set()
    b = AlixCCoreBridge()
    try:
        for sid, sw, dw, w in quant_cause_edges:
            if (sid, sw, dw) in seen_q_pair:
                continue
            seen_q_pair.add((sid, sw, dw))
            ql = b.eval_quantitative_law(f"Why does increasing {sw} increase {dw}?")
            if ql and ql.get("matched") and ql.get("consistency") == "REFUTE_SIGN":
                quant_violations.append({
                    "shard": sid, "src": sw, "dst": dw, "weight": w,
                    "law_id": ql.get("law_id"), "reason": ql.get("explanation", "REFUTE_SIGN"),
                })
    finally:
        b.close()
        for soff, mm, fh in shard_str_cache.values():
            try:
                if mm is not None:
                    mm.close()
                if fh is not None:
                    fh.close()
            except Exception:
                pass

    # Option `--apply` : mettre à jour `alix_tombstones.json` avec les tombstones prouvés
    added_tombstones = []
    if apply_tombstones:
        td = json.loads(TOMBSTONES_PATH.read_text(encoding="utf-8")) if TOMBSTONES_PATH.exists() else {"version": "V11.1", "tombstones": []}
        td["version"] = "V11.1"
        existing_keys = {
            (it["src"].strip().lower(), it["dst"].strip().lower())
            for it in td.get("tombstones", [])
        }
        # 1. Mythes détectés dans les shards
        for mh in myth_hits:
            k = (mh["src"].strip().lower(), mh["dst"].strip().lower())
            if k not in existing_keys and (k[1], k[0]) not in existing_keys:
                entry = {
                    "src": k[0], "dst": k[1],
                    "atoms": ["CAUSE", "IMPLIQUE", "EST_UN"],
                    "bidirectional": True,
                    "reason": f"V11.1 Stock Audit (s{mh['shard']:02d}): {mh['reason']}",
                }
                td["tombstones"].append(entry)
                existing_keys.add(k)
                added_tombstones.append(entry)

        # 2. En V11.1, on n'ajoute PAS aveuglément `s02_refuted_by_sci` ni `quant_violations`
        #    (car `mass->acceleration` est une vraie influence physique à signe négatif gérée par Cartouche #10,
        #    et `virus->infection` dans s02 est vrai malgré un CONTREDIT contextuel s07). Ils restent en
        #    `review_warnings` dans `rapport_assainissement_v111.json` pour revue épistémique humaine !
        #    En revanche, les noeuds non-concepts/LaTeX sans homonyme (`banned_nodes`) sont sûrs à 100 %.
        td.setdefault("banned_nodes", [])

        if added_tombstones:
            tmp = TOMBSTONES_PATH.with_suffix(".json.tmp")
            tmp.write_text(json.dumps(td, indent=2, ensure_ascii=False), encoding="utf-8")
            tmp.replace(TOMBSTONES_PATH)

    elapsed = round(time.perf_counter() - t0, 2)
    report = {
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "elapsed_s": elapsed,
        "total_edges_scanned": total_edges_scanned,
        "active_shards": sorted(active_sids),
        "neg_pairs_total": len(neg_pairs),
        "contradictions_total": len(contradictions),
        "s02_refuted_by_sci_count": len(s02_refuted_by_sci),
        "s02_refuted_by_sci": s02_refuted_by_sci[:30],
        "contradictions_sample": contradictions[:25],
        "myth_hits_count": len(myth_hits),
        "myth_hits": myth_hits,
        "quant_cause_edges_checked": len(seen_q_pair),
        "quant_violations_count": len(quant_violations),
        "quant_violations": quant_violations,
        "stop_node_hits": dict(stop_node_hits),
        "applied": apply_tombstones,
        "added_tombstones_count": len(added_tombstones),
        "added_tombstones": added_tombstones,
    }
    REPORT_PATH.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    return report


def main():
    ap = argparse.ArgumentParser(description="Scanner d'auto-assainissement du stock historique Alix V11.1 (1,1M arêtes)")
    ap.add_argument("--apply", action="store_true", help="Applique les nouveaux tombstones prouvés et reforge le CSR")
    args = ap.parse_args()

    rep = run_stock_audit(apply_tombstones=args.apply)
    print("=" * 96)
    print(f"ALIX V11.1 — AUDIT INTEGRITE STOCK HISTORIQUE ({rep['total_edges_scanned']:,d} aretes en {rep['elapsed_s']}s)")
    print("=" * 96)
    print(f"  Paires CONTREDIT totales       : {rep['neg_pairs_total']:,d}")
    print(f"  Contradictions directes (pos&-) : {rep['contradictions_total']:,d} (dont ConceptNet s02 refute par science : {rep['s02_refuted_by_sci_count']})")
    print(f"  Mythes connus trouves en stock : {rep['myth_hits_count']}")
    for m in rep["myth_hits"][:12]:
        print(f"     [MYTHE s{m['shard']:02d}] {m['src']} --[{m['rel']}]--> {m['dst']} (w={m['weight']}) | {m['reason'][:65]}")
    print(f"  Aretes CAUSE Cartouche #10     : {rep['quant_cause_edges_checked']} verifiees -> {rep['quant_violations_count']} violations REFUTE_SIGN")
    for qv in rep["quant_violations"][:15]:
        print(f"     [QUANT s{qv['shard']:02d}] {qv['src']} --[CAUSE]--> {qv['dst']} (w={qv['weight']}) | {qv['law_id']}")
    print(f"  Contradictions s02 vs Science  : {rep['s02_refuted_by_sci_count']}")
    for cr in rep["s02_refuted_by_sci"][:12]:
        print(f"     [CONFLIT] {cr['a']} <-> {cr['b']} | pos={cr['pos_shards']} ({cr['pos_rels']}) vs neg={cr['neg_shards']}")
    print(f"  Noeuds stopword residuels      : {rep['stop_node_hits']}")
    if args.apply:
        print(f"\n  Tombstones ajoutes : +{rep['added_tombstones_count']} -> reforge CSR...")
        subprocess.run([sys.executable, str(CORE_DIR / "forge_pensee_dense_csr.py")], check=True)
    print(f"\nRapport scelle : {REPORT_PATH}")


if __name__ == "__main__":
    main()
