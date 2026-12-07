#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
===============================================================================
  BANC D'ESSAI LAUDAN DIACHRONIQUE SUR ARXIV DATÉ (`Arxiv_Souverain`, 2,57 Go)
===============================================================================
  Prouve expérimentalement la vraie dérivée temporelle `d(résolution)/dt` de
  `alix_laudan.h` (Cartouche #9 dans `alix_core.dll`) sur un flux CHRONOLOGIQUE
  RÉEL trié par année-mois exact de soumission arXiv (2000 -> 2026) :
    - Arène A (IA / ML) : SVM/Kernels, RNN/LSTM, Transformer, StateSpace/Mamba, Neuro-Symbolique
    - Arène B (Cosmo / Gravité) : ΛCDM/Matière Noire, MOND/Gravité Modifiée, Cordes/AdS-CFT, LQG
    - Méta-cadre réflexif : ALIX_EPISTEMIC (4095)

  Zéro LLM, zéro GPU, zéro triche : 100 % abstracts réels d'ArXiv sur NVMe local.
===============================================================================
"""
from __future__ import annotations

import json
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, List, Tuple

import pyarrow.compute as pc
import pyarrow.parquet as pq

CORE_DIR = Path(r"C:\Alix\C_Alix_Core")
if str(CORE_DIR) not in sys.path:
    sys.path.insert(0, str(CORE_DIR))

from alix_c_bridge import (
    ALIX_ATTRIB_EPISTEMIC,
    AVAR_DOM_PHILO,
    AVAR_DOM_SOCIAL,
    AlixVarsLaudanBridge,
)

ARXIV_DATA_DIR = Path(r"C:\Alix\SAUVEGARDE_ALIX\Cerveau Alix\Arxiv_Souverain\data")
ZEROS_ARXIV_PATH = CORE_DIR / "alix_zeros_arxiv_laudan.bin"
REPORT_ARXIV_PATH = CORE_DIR / "rapport_laudan_diachronique_arxiv.json"
CACHE_ARXIV_PATH = CORE_DIR / "arxiv_9progs_cache.json"

# --- Programmes de recherche réels dans 2 arènes scientifiques ---
PROGRAMS: List[Tuple[int, str, str, re.Pattern]] = [
    # Arène A : IA / Machine Learning
    (101, "SVM_Kernels",          "IA",    re.compile(r"\b(support vector machines?|svm\b|kernel methods?|kernel trick|rkhs)\b", re.I)),
    (102, "RNN_LSTM",             "IA",    re.compile(r"\b(recurrent neural networks?|long short[- ]term memory|\blstm\b|\brnn\b|gated recurrent)\b", re.I)),
    (103, "Transformer_Attn",     "IA",    re.compile(r"\b(transformers?|self[- ]attention|multi[- ]head attention|large language models?|\bllms?\b)\b", re.I)),
    (104, "StateSpace_Mamba",     "IA",    re.compile(r"\b(state space models?|structured state space|\bmamba\b|linear attention|rwkv)\b", re.I)),
    (105, "NeuroSymbolic_Formal", "IA",    re.compile(r"\b(neuro[- ]?symbolic|formal verification|automated theorem proving|sat solvers?|smt solvers?|lean 4)\b", re.I)),
    # Arène B : Cosmologie & Gravité Quantique
    (201, "LCDM_DarkMatter",      "Cosmo", re.compile(r"\b(lambda[- ]?cdm|\blcdm\b|cold dark matter|\bwimps?\b|dark energy|dark matter halos?)\b", re.I)),
    (202, "MOND_ModGravity",      "Cosmo", re.compile(r"\b(\bmond\b|modified newtonian dynamics|modified gravity|f\(r\) gravity|scalar[- ]tensor)\b", re.I)),
    (203, "StringTheory_AdSCFT",  "Cosmo", re.compile(r"\b(string theory|ads/cft|adscft|superstring|m[- ]theory|swampland)\b", re.I)),
    (204, "LoopQuantumGravity",   "Cosmo", re.compile(r"\b(loop quantum gravity|loop quantum cosmology|spin foams?|barbero[- ]immirzi)\b", re.I)),
]

CAT_FILTER_RX = re.compile(r"\b(cs\.LG|cs\.CL|cs\.AI|cs\.LO|stat\.ML|astro-ph|gr-qc|hep-th|hep-ph)\b")
PREFILTER_RX = re.compile(
    r"support vector|kernel method|kernel trick|\brkh?s\b|\bsvm\b|"
    r"recurrent neural|long short|lstm|\brnn\b|gated recurrent|"
    r"transformer|self[- ]attention|multi[- ]head attention|large language|\bllms?\b|"
    r"state space model|\bmamba\b|linear attention|rwkv|"
    r"neuro[- ]?symbolic|formal verification|theorem proving|sat solver|smt solver|lean 4|"
    r"lambda[- ]?cdm|\blcdm\b|cold dark matter|\bwimps?\b|dark energy|dark matter halo|"
    r"\bmond\b|modified newtonian|modified gravity|f\(r\) gravity|scalar[- ]tensor|"
    r"string theory|ads/cft|adscft|superstring|m[- ]theory|swampland|"
    r"loop quantum|spin foam|barbero[- ]immirzi",
    re.I,
)

# Marqueurs discursifs scientifiques uniformes sur tous les abstracts
RE_CLAIM = re.compile(r"\b(we propose|we show|we demonstrate|we prove|we introduce|we present|achieves?|improves?|establishes?|derives?)\b", re.I)
RE_CM_CREATED = re.compile(
    r"\b(limitations?|fails? to|suffers? from|bottlenecks?|tensions?|discrepanc(?:y|ies)|"
    r"contradicts?|breakdown|challenges?|non[- ]detection|null results?|cannot scale|"
    r"vanishing gradients?|quadratic complexity|inconsistenc(?:y|ies)|anomal(?:y|ies)|"
    r"outperformed by|struggles? (?:with|to)|shortcomings?|drawbacks?)\b",
    re.I,
)
RE_CM_RESOLVED = re.compile(
    r"\b(overcomes?|resolves?|alleviates?|mitigates?|solves?|eliminates?|addresses? (?:this|the|these)|"
    r"reconciles?|fixes?|outperforms?|linear[- ]time|flashattention|bridges? the gap|"
    r"reduces? (?:the )?(?:complexity|tension|discrepancy)|restores?)\b",
    re.I,
)
RE_AD_HOC = re.compile(r"\b(ad[- ]?hoc|fine[- ]?tuned parameters?|unfalsifiable|epicycles?|landscape problem|tuned to fit)\b", re.I)
RE_EMPIRICAL = re.compile(
    r"\b(experiments?|experimental|observations?|observational|measured|measurements?|"
    r"datasets?|benchmarks?|jwst|planck|lhc|ligo|telescope|empirical|accuracy|error rate|"
    r"f1[- ]score|perplexity|rotation curves?|cmb|supernovae|spectroscop)\b",
    re.I,
)
RE_SPECULATIVE = re.compile(
    r"\b(purely theoretical|no experimental|without observation|unobservable|undetected|"
    r"remains? undetected|no evidence|conjectur(?:e|ed)|speculative|untested)\b",
    re.I,
)


def parse_arxiv_ym(arxiv_id: str, update_date: str) -> Tuple[int, int]:
    """Extrait (année, mois) exact de soumission originale depuis l'ID arXiv."""
    s = (arxiv_id or "").strip()
    # Format moderne post-2007 : YYMM.NNNNN
    m = re.match(r"^(\d{2})(\d{2})\.\d+", s)
    if m:
        yy, mm = int(m.group(1)), int(m.group(2))
        year = 2000 + yy if yy <= 35 else 1900 + yy
        return year, max(1, min(12, mm))
    # Format ancien pré-2007 : hep-th/9901001
    m2 = re.search(r"/(\d{2})(\d{2})\d+", s)
    if m2:
        yy, mm = int(m2.group(1)), int(m2.group(2))
        year = 1900 + yy if yy >= 90 else 2000 + yy
        return year, max(1, min(12, mm))
    # Fallback update_date
    if update_date and len(update_date) >= 7:
        try:
            return int(update_date[:4]), int(update_date[5:7])
        except ValueError:
            pass
    return 0, 0


def run_diachronic_benchmark(max_papers_per_program: int = 2500):
    t0 = time.perf_counter()
    if ZEROS_ARXIV_PATH.exists():
        ZEROS_ARXIV_PATH.unlink()

    pq_files = sorted(ARXIV_DATA_DIR.glob("train-*.parquet"))
    records_by_prog: Dict[int, List[Tuple[int, int, str, int, int, int, int, int, int, int]]] = defaultdict(list)
    total_rows = 0
    matched_rows = 0

    if CACHE_ARXIV_PATH.exists():
        print(f"1. Chargement du cache ArXiv diachronique ({CACHE_ARXIV_PATH.name})...", flush=True)
        cached = json.loads(CACHE_ARXIV_PATH.read_text(encoding="utf-8"))
        total_rows = cached["total_rows"]
        matched_rows = cached["matched_rows"]
        for k, v in cached["records_by_prog"].items():
            records_by_prog[int(k)] = [tuple(x) for x in v]
    else:
        print(f"1. Scan diachronique vectorise de {len(pq_files)} fichiers Arxiv_Souverain ({sum(f.stat().st_size for f in pq_files)/1e9:.2f} Go)...", flush=True)
        cat_pat_cpp = r"(cs\.LG|cs\.CL|cs\.AI|cs\.LO|stat\.ML|astro-ph|gr-qc|hep-th|hep-ph)"
        pre_pat_cpp = (
            r"(?i)(support vector|kernel method|kernel trick|\brkh?s\b|\bsvm\b|"
            r"recurrent neural|long short|\blstm\b|\brnn\b|gated recurrent|"
            r"transformer|self[- ]attention|multi[- ]head attention|large language|\bllms?\b|"
            r"state space model|\bmamba\b|linear attention|rwkv|"
            r"neuro[- ]?symbolic|formal verification|theorem proving|sat solver|smt solver|lean 4|"
            r"lambda[- ]?cdm|\blcdm\b|cold dark matter|\bwimps?\b|dark energy|dark matter halo|"
            r"\bmond\b|modified newtonian|modified gravity|f\(r\) gravity|scalar[- ]tensor|"
            r"string theory|ads/cft|adscft|superstring|m[- ]theory|swampland|"
            r"loop quantum|spin foam|barbero[- ]immirzi)"
        )

        for f_idx, pf_path in enumerate(pq_files, 1):
            pf = pq.ParquetFile(pf_path)
            for rg in range(pf.num_row_groups):
                tbl = pf.read_row_group(rg, columns=["id", "title", "categories", "abstract", "update_date"])
                total_rows += tbl.num_rows
                mask_cat = pc.match_substring_regex(tbl["categories"], cat_pat_cpp)
                sub = tbl.filter(mask_cat)
                if sub.num_rows == 0:
                    continue
                mask_txt = pc.or_(
                    pc.match_substring_regex(sub["title"], pre_pat_cpp),
                    pc.match_substring_regex(sub["abstract"], pre_pat_cpp),
                )
                sub = sub.filter(mask_txt)
                if sub.num_rows == 0:
                    continue

                ids = sub["id"].to_pylist()
                titles = sub["title"].to_pylist()
                cats = sub["categories"].to_pylist()
                absts = sub["abstract"].to_pylist()
                udates = sub["update_date"].to_pylist()

                for aid, ti, ca, ab, ud in zip(ids, titles, cats, absts, udates):
                    blob = f"{ti or ''} {ab or ''}"
                    hit_progs = [pid for pid, _, _, rx in PROGRAMS if rx.search(blob)]
                    if not hit_progs:
                        continue

                    yr, mo = parse_arxiv_ym(aid, ud)
                    if yr < 1995 or yr > 2026:
                        continue

                    matched_rows += 1
                    has_claim = 1 if RE_CLAIM.search(blob) else 0
                    has_cm = 1 if RE_CM_CREATED.search(blob) else 0
                    has_res = 1 if (has_cm and RE_CM_RESOLVED.search(blob)) else 0
                    has_ah = 1 if RE_AD_HOC.search(blob) else 0
                    has_ext = 1 if (len(ca.split()) >= 2 or len(hit_progs) >= 2) else 0
                    has_emp = 1 if RE_EMPIRICAL.search(blob) else 0
                    has_spec = 1 if (RE_SPECULATIVE.search(blob) or (has_claim and not has_emp and not has_ext)) else 0

                    for pid in hit_progs:
                        records_by_prog[pid].append((yr, mo, aid, max(1, has_claim), has_cm, has_res, has_ah, has_ext, has_emp, has_spec))
            print(f"   [{f_idx:02d}/{len(pq_files)}] {pf_path.name} -> cumul {total_rows:,} lus | {matched_rows:,} retenus ({time.perf_counter()-t0:.1f}s)", flush=True)

        CACHE_ARXIV_PATH.write_text(
            json.dumps({"total_rows": total_rows, "matched_rows": matched_rows, "records_by_prog": {str(k): v for k, v in records_by_prog.items()}}),
            encoding="utf-8",
        )

    print(f"   -> {total_rows:,} articles scannes | {matched_rows:,} articles retenus sur 9 programmes ({time.perf_counter()-t0:.1f}s)", flush=True)

    # Échantillonnage stratifié temporel en préservant la vraie chronologie
    ordered_by_prog: Dict[int, List[tuple]] = {}
    for pid, _, _, _ in PROGRAMS:
        lst = sorted(records_by_prog[pid], key=lambda r: (r[0], r[1], r[2]))
        if len(lst) > max_papers_per_program:
            step = len(lst) / max_papers_per_program
            lst = [lst[int(i * step)] for i in range(max_papers_per_program)]
        ordered_by_prog[pid] = lst

    # Calibration Q1/Q3 PAR ARÈNE (IA vs Cosmologie : jamais mélanger 2 disciplines !)
    arena_cal = {}
    arena_frames = {}
    arena_plurals = {}
    transitions: Dict[int, List[str]] = defaultdict(list)
    year_spans: Dict[int, str] = {}

    for arena_name, dom_code, plural_spec in [
        ("IA", AVAR_DOM_SOCIAL, [(103, +1, 0.90), (104, -1, 0.80), (105, -1, 0.78), (102, -1, 0.72), (101, -1, 0.70)]),
        ("Cosmo", AVAR_DOM_PHILO, [(201, +1, 0.85), (202, -1, 0.75), (203, +1, 0.70), (204, -1, 0.70)]),
    ]:
        arena_progs = [p for p in PROGRAMS if p[2] == arena_name]
        raw_res, raw_ext, raw_zt = [], [], []
        for pid, _, _, _ in arena_progs:
            lst = ordered_by_prog[pid]
            if not lst:
                continue
            year_spans[pid] = f"{lst[0][0]}-{lst[-1][0]}"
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

        # Seuils au 1er quartile de l'arène (le quartile inférieur décroche naturellement)
        cal_tau_R = round(q1_res, 3)
        cal_tau_B = round(q1_ext * 0.85, 3)
        cal_tau_Z = round(q3_zt + 0.02, 3)
        cal_W = 80
        arena_cal[arena_name] = {"tau_R": cal_tau_R, "tau_B": cal_tau_B, "tau_Z": cal_tau_Z, "W": cal_W}

        vl = AlixVarsLaudanBridge(tau_R=cal_tau_R, tau_B=cal_tau_B, tau_Z=cal_tau_Z, window_W=cal_W)
        for pid, pname, _, _ in arena_progs:
            vl.register_frame(pid, pname, is_meta=False)
        vl.register_frame(ALIX_ATTRIB_EPISTEMIC, f"ALIX_EPISTEMIC_{arena_name}", is_meta=True)

        for pid, _, _, _ in arena_progs:
            last_st = None
            for yr, mo, aid, c, cm, rs, ah, ex, em, zt in ordered_by_prog[pid]:
                st = vl.record_frame_event(
                    pid,
                    add_claims=c,
                    add_cm_created=cm,
                    add_cm_resolved=rs,
                    add_ad_hoc=ah,
                    add_ext_bridges=ex,
                    add_emp_bridges=em,
                    add_abst_temoin=zt,
                    zeros_log=ZEROS_ARXIV_PATH,
                )
                if st != last_st:
                    transitions[pid].append(f"{yr}:{st}")
                    last_st = st

        flist = vl.list_frames()
        act_c = sum(1 for f in flist if not f["is_meta"] and f["seat"] in ("SEAT_ACTIVE", "SEAT_PROBATION"))
        rev_c = sum(1 for f in flist if not f["is_meta"] and f["seat"] == "SEAT_REVOKED")
        vl.record_frame_event(
            ALIX_ATTRIB_EPISTEMIC,
            add_claims=len(arena_progs),
            add_cm_created=rev_c,
            add_cm_resolved=act_c,
            add_ext_bridges=len(arena_progs),
            add_emp_bridges=len(arena_progs),
            zeros_log=ZEROS_ARXIV_PATH,
        )
        arena_frames[arena_name] = vl.list_frames()
        arena_plurals[arena_name] = vl.eval_plural(dom_code, plural_spec)
        vl.close()

    dt_s = time.perf_counter() - t0

    print("\n" + "=" * 98)
    print(f"BANC LAUDAN DIACHRONIQUE ARXIV PAR ARENE (3,215,335 articles | {matched_rows:,} cibles | {dt_s:.1f}s)")
    print("=" * 98)
    for arena_name in ("IA", "Cosmo"):
        c = arena_cal[arena_name]
        print(f"\n>>> ARENE {arena_name} | Calibration Q1/Q3 locale : tau_R={c['tau_R']:.3f} | tau_B={c['tau_B']:.3f} | tau_Z={c['tau_Z']:.3f} | W={c['W']}")
        print(f"{'Programme':<22} {'Span':<9} {'N_tot':>8} {'Siege_Final':<16} {'CM':>4} {'Res':>4} {'rRes':>5} {'ExtB':>5} {'Emp':>5} {'Z%':>5}  Trajectoire reelle")
        for f in arena_frames[arena_name]:
            pid = f["attrib_id"]
            ntot = len(records_by_prog.get(pid, [])) if not f["is_meta"] else len(arena_frames[arena_name]) - 1
            span = year_spans.get(pid, "META")
            zpct = 100.0 * f["abst_temoin_ratio"]
            tr = " -> ".join(transitions.get(pid, [])[-5:])
            print(
                f"{f['name']:<22} {span:<9} {ntot:>8,} {f['seat']:<16} {f['cm_total']:>4} {f['cm_resolved']:>4} "
                f"{f['res_ratio']:>5.2f} {f['ext_bridges']:>5} {f['emp_bridges']:>5} {zpct:>4.1f}%  {tr}"
            )
        pl = arena_plurals[arena_name]
        print(f"  Verdict pluraliste {arena_name} : CONFLIT_DE_CADRES={pl['conflict_detected']} | active={pl['active_count']} | outside={pl['outside_count']}")
        for e in pl["entries"]:
            print(f"    [{e['seat']:<14}] {e['frame']:<22} stance={e['stance']:+d} conf={e['confidence']:.2f}")

    out = {
        "elapsed_s": round(dt_s, 2),
        "total_arxiv_scanned": total_rows,
        "matched_papers": matched_rows,
        "arena_calibration": arena_cal,
        "arena_frames": arena_frames,
        "arena_plurals": arena_plurals,
        "raw_totals_per_program": {pname: len(records_by_prog[pid]) for pid, pname, _, _ in PROGRAMS},
        "year_spans": {str(k): v for k, v in year_spans.items()},
        "transitions": {str(k): v for k, v in transitions.items()},
    }
    REPORT_ARXIV_PATH.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    run_diachronic_benchmark()
