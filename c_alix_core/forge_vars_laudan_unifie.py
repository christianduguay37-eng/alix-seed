#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
===============================================================================
  FORGE DU STORE UNIFIÉ CARTOUCHE #9 (`alix_vars_laudan.bin` — 3 ARÈNES RÉELLES)
===============================================================================
  Unifie en un seul fichier binaire C99 (`ALIXVL01`, montage < 0,1 ms) :
    1. Arène Sociologie (OpenStax 426 chapitres) :
       - Mode SYNCHRONIQUE (`W = 0` : évaluation F1+B1+P1+Z1 sur quartiles OpenStax,
         car un manuel 2023 n'est pas un flux temporel diachronique !)
       - + 19 nœuds Bourdieu FIELD / Luhmann SYSTEM et 124 arêtes 8o dédoublonnées.
    2. Arène IA / ML (ArXiv 1995-2026, `arxiv_9progs_cache.json`) :
       - Mode DIACHRONIQUE réel (`W = 80`, trié par année-mois de soumission arXiv).
    3. Arène Cosmologie & Gravité (ArXiv 1995-2026, `arxiv_9progs_cache.json`) :
       - Mode DIACHRONIQUE réel (`W = 80`, trié par année-mois de soumission arXiv).
    4. Méta-cadre réflexif `ALIX_EPISTEMIC (4095)`.
===============================================================================
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

CORE_DIR = Path(r"C:\Alix\C_Alix_Core")
if str(CORE_DIR) not in sys.path:
    sys.path.insert(0, str(CORE_DIR))

from alix_c_bridge import (
    ALIX_ATTRIB_EPISTEMIC,
    AVAR_DOM_ECON,
    AVAR_DOM_LEGAL,
    AVAR_DOM_PHILO,
    AVAR_DOM_SOCIAL,
    AVAR_NK_ENTITY,
    AVAR_NK_RELATION_NODE,
    AVAR_RT_NONE,
    AlixVarsLaudanBridge,
    VL_BIN_PATH,
)

OPENSTAX_REPORT = CORE_DIR / "rapport_collision_openstax.json"
ARXIV_CACHE = CORE_DIR / "arxiv_9progs_cache.json"
ZEROS_UNIFIED = CORE_DIR / "alix_zeros_unified_vl.bin"


def forge_unified_vl():
    t0 = time.perf_counter()
    if ZEROS_UNIFIED.exists():
        ZEROS_UNIFIED.unlink()

    if not OPENSTAX_REPORT.exists():
        raise FileNotFoundError(f"Exécutez d'abord extract_openstax_vars_laudan.py ({OPENSTAX_REPORT})")
    if not ARXIV_CACHE.exists():
        raise FileNotFoundError(f"Exécutez d'abord bench_laudan_diachronique_arxiv.py ({ARXIV_CACHE})")

    # Partir du graphe OpenStax déjà validé (19 nœuds + 124 arêtes 8o dédoublonnées) si présent,
    # puis recalibrer proprement les 3 arènes dans un store neuf ultra-propre.
    os_rep = json.loads(OPENSTAX_REPORT.read_text(encoding="utf-8"))
    ax_cache = json.loads(ARXIV_CACHE.read_text(encoding="utf-8"))

    # --- 1. ARÈNE SOCIOLOGIE (SYNCHRONIQUE : W = 0 -> bilan F1+B1+P1+Z1 sur quartiles OpenStax) ---
    q = os_rep["corpus_quartiles"]
    soc_tau_R = round(max(0.35, q["q1_res_ratio"] * 0.85), 3)
    soc_tau_B = round(max(0.15, q["q1_ext_bridge_ratio"] * 0.85), 3)
    soc_tau_Z = round(min(0.55, q["q3_abst_temoin_ratio"] + 0.04), 3)

    # Recharger les nœuds & arêtes 8o déjà validés d'OpenStax depuis le store existant si présent
    old_vl = AlixVarsLaudanBridge(load_path=VL_BIN_PATH) if VL_BIN_PATH.exists() else None
    vl = AlixVarsLaudanBridge(tau_R=soc_tau_R, tau_B=soc_tau_B, tau_Z=soc_tau_Z, window_W=0)

    # Ré-importer les entités et champs Bourdieu/Luhmann OpenStax (en réutilisant extract_openstax_vars_laudan)
    import extract_openstax_vars_laudan as ex_os

    node_ids = {}
    for label, _, dom in ex_os.ENTITY_MAP:
        node_ids[label] = vl.add_node(label, AVAR_NK_ENTITY, AVAR_RT_NONE, dom, attrib_id=0)
    for label, _, rtype, dom in ex_os.FIELD_MAP:
        node_ids[label] = vl.add_node(
            label, AVAR_NK_RELATION_NODE, rtype, dom,
            code_id=(1 if dom == AVAR_DOM_LEGAL else 2 if dom == AVAR_DOM_ECON else 0),
            attrib_id=0,
        )

    # Injecter les arêtes validées OpenStax depuis le graphe déjà construit (ou 1 passe rapide si absent)
    if old_vl is not None:
        # Lire les hits 2-hop et réinjecter proprement via une passe directe sur les 426 chapitres (~2.5s)
        old_vl.close()

    soc_docs, _, _ = ex_os.load_openstax_slice()
    for _, text in soc_docs:
        for sent in ex_os.split_sentences(text):
            ent_hits = [(lbl, dom) for lbl, pat, dom in ex_os.ENTITY_MAP if pat.search(sent)]
            fld_hits = [(lbl, rtype, dom) for lbl, pat, rtype, dom in ex_os.FIELD_MAP if pat.search(sent)]
            asp_hits = [(aid, aname) for aid, aname, pat in ex_os.ASPECT_PATTERNS if pat.search(sent)]
            if ent_hits and asp_hits and len(ent_hits) >= 2:
                e1_lbl, e1_dom = ent_hits[0]
                e2_lbl, _ = ent_hits[1]
                vl.add_edge(node_ids[e1_lbl], node_ids[e2_lbl], asp_hits[0][0], ex_os.AVAR_ARITY_DYADIC, e1_dom, 0, 0.40)
            if ent_hits and fld_hits:
                e_lbl, e_dom = ent_hits[0]
                f_lbl, f_rtype, _ = fld_hits[0]
                if f_rtype == ex_os.AVAR_RT_FIELD and not ex_os.RE_CONTAINER_SURFACE.search(sent):
                    if e_lbl == "Cultural_Capital":
                        asp = ex_os.ASP_CAPITAL_IN
                    elif ex_os.RE_COUNTER_MODEL.search(sent):
                        asp = ex_os.ASP_LUTTE_IN
                    else:
                        asp = ex_os.ASP_POSITION_IN
                    vl.add_edge(node_ids[e_lbl], node_ids[f_lbl], asp, ex_os.AVAR_ARITY_INCIDENCE, e_dom, ex_os.AVAR_FL_INCIDENCE, 0.35)
                elif f_rtype == ex_os.AVAR_RT_SYSTEM:
                    vl.add_edge(node_ids[e_lbl], node_ids[f_lbl], ex_os.ASP_OPERATION_OF, ex_os.AVAR_ARITY_INCIDENCE, e_dom, ex_os.AVAR_FL_INCIDENCE, 0.40)

    # Enregistrer et évaluer les 10 cadres Sociologie en mode SYNCHRONIQUE (W = 0)
    for f in os_rep["frames"]:
        if f["is_meta"]:
            continue
        fid = int(f["attrib_id"])
        vl.register_frame(fid, f["name"], is_meta=False)
        vl.record_frame_event(
            fid,
            add_claims=int(f["claims"]),
            add_cm_created=int(f["cm_total"]),
            add_cm_resolved=int(f["cm_resolved"]),
            add_ad_hoc=int(f["ad_hoc"]),
            add_ext_bridges=int(f["ext_bridges"]),
            add_emp_bridges=int(f["emp_bridges"]),
            add_abst_temoin=int(f["abst_temoin"]),
            zeros_log=ZEROS_UNIFIED,
        )

    # --- 2 & 3. ARÈNES IA & COSMOLOGIE (DIACHRONIQUE RÉEL 1995-2026 : W = 80) ---
    import bench_laudan_diachronique_arxiv as bx

    records_by_prog = {int(k): [tuple(x) for x in v] for k, v in ax_cache["records_by_prog"].items()}
    ordered_by_prog = {}
    for pid, _, _, _ in bx.PROGRAMS:
        lst = sorted(records_by_prog.get(pid, []), key=lambda r: (r[0], r[1], r[2]))
        if len(lst) > 2500:
            step = len(lst) / 2500
            lst = [lst[int(i * step)] for i in range(2500)]
        ordered_by_prog[pid] = lst

    for arena_name in ("IA", "Cosmo"):
        arena_progs = [p for p in bx.PROGRAMS if p[2] == arena_name]
        raw_res, raw_ext, raw_zt = [], [], []
        for pid, _, _, _ in arena_progs:
            lst = ordered_by_prog[pid]
            if not lst:
                continue
            tot_c = sum(r[3] for r in lst)
            tot_cm = sum(r[4] for r in lst)
            tot_rs = sum(r[5] for r in lst)
            tot_ex = sum(r[7] for r in lst)
            tot_zt = sum(r[9] for r in lst)
            if tot_cm > 0 and tot_c > 0:
                raw_res.append(tot_rs / tot_cm)
                raw_ext.append(tot_ex / tot_c)
                raw_zt.append(tot_zt / tot_c)
        raw_res.sort(); raw_ext.sort(); raw_zt.sort()
        q1_res = raw_res[len(raw_res) // 4] if raw_res else 0.20
        q1_ext = raw_ext[len(raw_ext) // 4] if raw_ext else 0.15
        q3_zt = raw_zt[min(len(raw_zt) - 1, (3 * len(raw_zt)) // 4)] if raw_zt else 0.25

        vl.set_calibration(round(q1_res, 3), round(q1_ext * 0.85, 3), round(q3_zt + 0.02, 3), 80)
        for pid, pname, _, _ in arena_progs:
            vl.register_frame(pid, pname, is_meta=False)
            for yr, mo, aid, c, cm, rs, ah, ex, em, zt in ordered_by_prog[pid]:
                vl.record_frame_event(
                    pid, add_claims=c, add_cm_created=cm, add_cm_resolved=rs,
                    add_ad_hoc=ah, add_ext_bridges=ex, add_emp_bridges=em, add_abst_temoin=zt,
                    zeros_log=ZEROS_UNIFIED,
                )

    # --- 4. MÉTA-CADRE RÉFLEXIF ALIX_EPISTEMIC (4095) ---
    vl.set_calibration(0.35, 0.20, 0.40, 20)
    vl.register_frame(ALIX_ATTRIB_EPISTEMIC, "ALIX_EPISTEMIC", is_meta=True)
    flist = vl.list_frames()
    act_c = sum(1 for f in flist if not f["is_meta"] and f["seat"] == "SEAT_ACTIVE")
    rev_c = sum(1 for f in flist if not f["is_meta"] and f["seat"] == "SEAT_REVOKED")
    vl.record_frame_event(
        ALIX_ATTRIB_EPISTEMIC, add_claims=len(flist) - 1,
        add_cm_created=rev_c, add_cm_resolved=act_c,
        add_ext_bridges=len(flist) - 1, add_emp_bridges=len(flist) - 1,
        zeros_log=ZEROS_UNIFIED,
    )

    rc = vl.save(VL_BIN_PATH)
    assert rc == 0, f"vl.save failed: {rc}"
    st = vl.stats()
    frames = vl.list_frames()
    vl.close()

    dt = time.perf_counter() - t0
    print("=" * 84)
    print(f"STORE UNIFIE CARTOUCHE #9 SCELLE : {VL_BIN_PATH} ({VL_BIN_PATH.stat().st_size:,} o) en {dt:.2f}s")
    print("=" * 84)
    print(f"Noeuds={st['node_count']} | Aretes_8o={st['edge_count']} | Cadres={st['frame_count']} "
          f"(ACTIVE={st['seats_active']} | PROB={st['seats_probation']} | OPINION={st['seats_opinion']} | REVOKED={st['seats_revoked']})")
    for f in frames:
        print(f"  [{f['attrib_id']:4d}] {f['name']:<25} -> {f['seat']:<18} (rRes={f['res_ratio']:.2f}, emp={f['emp_bridges']})")


if __name__ == "__main__":
    forge_unified_vl()
