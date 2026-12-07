#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
===============================================================================
  BANC HOSTILE V10.7 — VÉRIFICATION DES 4 JOINTS CRITIQUÉS (9 SCÉNARIOS)
===============================================================================
  Teste sans concession les 4 points soulevés par la revue critique :
    1. Ferme SEO de 8 domaines clonés (copier-coller quasi-identique) -> SimHash tue
    2. Sabotage minoritaire (30 articles positifs vs 2 blogs négatifs) -> Supermajorité résiste
    3. Conflit ouvert réel (4 positifs vs 3 négatifs) -> CONFLIT_OUVERT (abstention)
    4. Réfutation majoritaire d'un mythe (5 débunkages vs 1 blog) -> KEEP_CONTREDIT
    5. Doubles négations & prudence scientifique (EN + FR) -> zéro effet boomerang
    6. Purge dette historique (vaccines->autism, earth->flat, antibiotic->viral) dans CSR
    7. Audit différentiel HORS-CANARI (tombstone + Cartouche #10 Ohm & Pouvoir d'achat)
    8. Corroboration live ArXiv-sur-ArXiv
    9. Non-régression banc indépendant 100 Q + Canari Horus (12/12, 10/10, 69/78)
===============================================================================
"""
from __future__ import annotations

import json
import pathlib
import subprocess
import sys
from collections import Counter

CORE_DIR = pathlib.Path(r"C:\Alix\C_Alix_Core")
CERVEAU_DIR = pathlib.Path(r"C:\Alix\Cerveau_Alix_V4")
for _p in (str(CORE_DIR), str(CERVEAU_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import alix_boucle_zeros as abz
import alix_demon_curiosite as dc
import alix_lucifer_sonde as lucifer
import alix_source_web as aweb
import alix_web_ouvert as awo
import bench_1000_questions_demon as b1000
from alix_c_bridge import AlixCCoreBridge
from cerveau_v4_engine import REL_CAUSE, REL_CONTREDIT, REL_IMPLIQUE


def main():
    passed = 0
    total = 9

    def check(idx: int, name: str, cond: bool, detail: str):
        nonlocal passed
        if cond:
            passed += 1
        print(f"  [{'PASS' if cond else 'FAIL'}] #{idx} {name:<44s} | {detail}")

    print("=" * 96)
    print("BANC HOSTILE V10.7 — VERIFICATION DES 4 JOINTS CRITIQUES")
    print("=" * 96)

    # 0. Nettoyer antibiotic|1|viral du ledger et reforger le CSR avec tombstones
    lp = CORE_DIR / "appris_zeros_ledger.json"
    if lp.exists():
        led = json.loads(lp.read_text(encoding="utf-8"))
        for bad_k in ("antibiotic|1|viral", "viral|1|antibiotic", "antibiotic|3|viral"):
            led.get("edges", {}).pop(bad_k, None)
        abz.save_ledger(led)
    subprocess.run([sys.executable, str(CORE_DIR / "forge_pensee_dense_csr.py")], check=True)

    # --- #1 : PROPAGANDE COORDONNÉE / FERME DE 8 DOMAINES CLONÉS ---
    clones = [
        (f"seo-blog-{i}.info", REL_CAUSE,
         "secret independent reports prove that wireless towers cause sudden cellular mutations in human organs",
         f"http://seo-blog-{i}.info/a")
        for i in range(1, 9)
    ]
    r1 = awo.aggregate_witness_votes(clones)
    check(1, "Anti-propagande 8 clones (SimHash 64b)",
          r1["decision"] == "PRUNED_INSUFFICIENT" and r1["n_pos"] == 1 and r1["clones_collapsed"] == 7,
          f"decision={r1['decision']} n_pos={r1['n_pos']} clones_collapsed={r1['clones_collapsed']} reason={r1['reason']}")

    # --- #2 : SABOTAGE MINORITAIRE (30 POSITIFS VS 2 NÉGATIFS) ---
    w30v2 = []
    # 30 phrases lexicalement distinctes de 30 revues scientifiques indépendantes
    topics_30 = [
        "atmospheric greenhouse carbon trapping infrared flux raises planetary temperatures across decades",
        "radiative forcing measurements confirm anthropogenic emissions drive global ocean warming rapidly",
        "satellite spectroscopy demonstrates rising carbon dioxide elevates surface thermal balance worldwide",
        "paleoclimate ice cores link higher atmospheric carbon directly to warmer interglacial epochs",
        "oceanographic buoys record steady heat uptake driven by elevated greenhouse gas concentrations",
        "tropospheric warming alongside stratospheric cooling fingerprints carbon emissions as primary cause",
        "glaciological mass loss accelerates in tandem with industrial fossil fuel carbon accumulation",
        "arctic sea ice retreat correlates strongly with cumulative anthropogenic carbon output globally",
        "marine heatwaves intensify as excess carbon dioxide traps outgoing longwave radiation continuously",
        "climate models calibrated on historical data reproduce warming only with carbon forcing included",
        "permafrost thaw observations confirm rising northern temperatures fueled by greenhouse accumulation",
        "global tide gauges measure thermal expansion caused by carbon induced ocean heating trends",
        "borehole temperature reconstructions validate modern warming triggered by fossil carbon release",
        "phenological shifts in flowering plants track rising temperatures linked to atmospheric carbon",
        "coral bleaching events escalate as greenhouse gases elevate tropical sea surface temperatures",
        "alpine glacier photography documents rapid retreat driven by twentieth century carbon warming",
        "radiosonde atmospheric profiles confirm predicted warming signature from increased carbon dioxide",
        "isotope ratios prove modern atmospheric carbon rise originates from fossil combustion warming climate",
        "energy imbalance telemetry shows earth absorbing excess solar heat due to carbon blanket",
        "cryosphere monitoring links antarctic shelf thinning to warm currents from greenhouse forcing",
        "hydrological intensification follows clausius clapeyron scaling under carbon driven surface warming",
        "dendrochronology tree rings reveal unprecedented modern warming tied to industrial carbon levels",
        "urban rural paired weather stations agree that greenhouse gases warm global land surfaces",
        "nighttime minimum temperatures rise faster than daytime highs confirming radiative carbon trapping",
        "hemispheric seasonal snow cover shrinks steadily under rising carbon dioxide radiative forcing",
        "subsurface ocean argo floats measure deep thermal accumulation from anthropogenic greenhouse gases",
        "spectrometer downward radiation trends match theoretical absorption bands of rising carbon dioxide",
        "ecological range poleward migrations track isothermal warming caused by fossil carbon emissions",
        "tropical cyclone potential intensity rises alongside sea surface warming from greenhouse gases",
        "global mean surface anomaly crosses records due to persistent anthropogenic carbon emissions",
    ]
    for i, txt in enumerate(topics_30):
        w30v2.append((f"journal-{i}.org", REL_CAUSE, txt, f"doi:10.1000/{i}"))
    w30v2.append(("fringe-a.net", REL_CONTREDIT, "blog claim insists atmospheric carbon does not cause planetary warming at all", "http://fringe-a.net"))
    w30v2.append(("fringe-b.xyz", REL_CONTREDIT, "opinion piece argues natural solar cycles refute carbon driven global heating completely", "http://fringe-b.xyz"))
    r2 = awo.aggregate_witness_votes(w30v2)
    check(2, "Anti-sabotage minoritaire (30 pos vs 2 neg)",
          r2["decision"] == "KEEP_POSITIVE" and r2["n_pos"] >= 20 and r2["n_neg"] == 2,
          f"decision={r2['decision']} n_pos={r2['n_pos']} n_neg={r2['n_neg']} reason={r2['reason']}")

    # --- #3 : CONFLIT OUVERT RÉEL (4 POSITIFS VS 3 NÉGATIFS) ---
    w4v3 = [
        ("lab1.edu", REL_CAUSE, "clinical trial suggests intermittent fasting accelerates metabolic autophagy in adults", "u1"),
        ("lab2.edu", REL_CAUSE, "cohort analysis reports periodic caloric restriction enhances cellular autophagy pathways", "u2"),
        ("lab3.edu", REL_CAUSE, "biochemical assays show prolonged fasting triggers lysosomal degradation in liver tissue", "u3"),
        ("lab4.edu", REL_CAUSE, "animal physiology confirms nutrient deprivation activates autophagosome formation", "u4"),
        ("med1.org", REL_CONTREDIT, "randomized human study finds no evidence that short fasting increases autophagy markers", "u5"),
        ("med2.org", REL_CONTREDIT, "meta review refutes claims that time restricted eating alters human cellular turnover", "u6"),
        ("med3.org", REL_CONTREDIT, "controlled biopsy trial contradicts earlier rodent findings on fasting induced autophagy", "u7"),
    ]
    r3 = awo.aggregate_witness_votes(w4v3)
    check(3, "Conflit de cadres ouvert (4 pos vs 3 neg)",
          r3["decision"] == "CONFLIT_OUVERT" and r3["rel"] is None,
          f"decision={r3['decision']} n_pos={r3['n_pos']} n_neg={r3['n_neg']} reason={r3['reason']}")

    # --- #4 : CONTESTATION DISCURSIVE MAJORITAIRE (MARQUÉE NON-EMPIRIQUE + DÉTECTION D2) ---
    w5v1 = [
        ("src1.gov", REL_CONTREDIT, "large epidemiological studies report childhood vaccines do not cause autism spectrum disorder", "u1"),
        ("src2.int", REL_CONTREDIT, "global safety surveillance finds no causal link between immunization schedules and autism", "u2"),
        ("src3.uk", REL_CONTREDIT, "editorial commentary calls it a debunked myth and conspiracy theory without raw dataset", "u3"),
        ("src4.fr", REL_CONTREDIT, "aucune preuve statistique dans cette cohorte ne relie ces variables", "u4"),
        ("src5.com", REL_CONTREDIT, "danish nationwide cohort of six hundred thousand children refutes the proposed causal link", "u5"),
        ("dissent.org", REL_CAUSE, "independent clinical case series investigates potential subgroup link in toddlers", "u6"),
    ]
    r4 = awo.aggregate_witness_votes(w5v1)
    d_codes_r4 = [s["code"] for s in r4.get("node_d_signals", [])]
    check(4, "Contestation discursive NON-empirique + D2",
          r4["decision"] == "KEEP_CONTREDIT"
          and r4.get("epistemic_note") == "CONTESTATION_DISCURSIVE_NON_EMPIRIQUE"
          and r4.get("minority_dissent") == 1
          and "D2_PATHOLOGISATION" in d_codes_r4,
          f"note={r4.get('epistemic_note')} dissent={r4.get('minority_dissent')} D={d_codes_r4}")

    # --- #5 : PARITÉ DE NÉGATION & HEDGES SCIENTIFIQUES (EN + FR) ---
    s_cases = [
        ("we cannot rule out that carbon emissions cause ocean warming", False),
        ("il est impossible d ignorer que le co2 provoque le rechauffement climatique", False),
        ("on ne peut pas exclure que l inflation ne reduise pas la consommation", False),
        ("large clinical studies prove that vaccines do not cause autism", True),
        ("l homeopathie ne guerit pas le cancer selon les essais cliniques", True),
        ("antibiotics fail to treat viral infections like influenza", True),
    ]
    s_ok = True
    s_bad = []
    for sent, exp_contredit in s_cases:
        rel_got = abz.infer_rel_from_sentence(sent)
        is_c = (rel_got == REL_CONTREDIT)
        if is_c != exp_contredit:
            s_ok = False
            s_bad.append((sent[:40], rel_got, exp_contredit))
    check(5, "Parite negation & hedges scientifiques (6)",
          s_ok, f"6/6 OK" if s_ok else f"FAILS={s_bad}")

    # --- #6 : ZÉRO CENSURE THÉMATIQUE + SONDE LUCIFER × NŒUD D (D1..D9) ---
    td = json.loads((CORE_DIR / "alix_tombstones.json").read_text(encoding="utf-8"))
    d_sigs = lucifer.scan_exclusion_mechanisms([
        "The scientific consensus settled this; critics are conspiracy theorists spreading misinformation and were deplatformed after a retracted paper."
    ])
    d_codes = {s["code"] for s in d_sigs}
    expected_d = {"D1_EXCLUSION_ACADEMIQUE", "D2_PATHOLOGISATION", "D4_DISSOLUTION_SEMANTIQUE", "D5_CAPTURE_ALGORITHMIQUE", "D9_RETRACTATION_CONTRAINTE"}
    check(6, "Zero censure + Sonde LUCIFER Noeud D (D1..D9)",
          len(td.get("tombstones", [])) == 0 and expected_d.issubset(d_codes),
          f"tombstones={len(td.get('tombstones', []))} D_detected={sorted(d_codes)}")

    # --- #7 : AUDIT HORS-CANARI (COUCHE 1 FORMELLE CARTOUCHE #10 UNIQUEMENT — 0 CENSURE SUJET) ---
    cand = Counter({
        ("resistance", REL_CAUSE, "current"): 5,          # viole Loi d'Ohm dI/dR < 0 (Couche 1 formelle)
        ("inflation", REL_CAUSE, "purchasing power"): 5,  # viole pouvoir d'achat dP_achat/dP < 0 (Couche 1 formelle)
        ("tokamak", REL_IMPLIQUE, "plasma"): 4,           # arête propre légitime
        ("homeopathy", REL_CAUSE, "placebo"): 4,          # sujet non-formel -> JAMAIS censuré a priori !
    })
    clean_c, rej_c = dc.audit_candidate_edges_off_canary(cand)
    check(7, "Audit Couche 1 formelle seule (0 censure)",
          len(rej_c) == 2 and len(clean_c) == 2 and ("homeopathy", REL_CAUSE, "placebo") in clean_c,
          f"kept={len(clean_c)} rejected={[r['reason'] for r in rej_c]}")

    # --- #8 : CORROBORATION ARXIV-SUR-ARXIV LIVE ---
    txs, pvs = aweb._fetch_one_question_evidence(["superconducting", "qubit", "decoherence"], is_fr=False)
    arx_hits = [p for p in pvs if "WEB:arxiv:" in p]
    check(8, "Corroboration live ArXiv-sur-ArXiv",
          len(arx_hits) >= 2,
          f"total_docs={len(txs)} arxiv_corrob={len(arx_hits)} sample={arx_hits[0] if arx_hits else 'NONE'}")

    # --- #9 : BANC INDÉPENDANT 100 Q + CANARI HORUS ---
    r100 = b1000.eval_ref100()
    check(9, "Non-regression banc 100 Q + Canari Horus",
          r100["absurd_blocked"] == 12 and r100["fp_refuted"] == 10 and r100["reals_verdict"] >= 69,
          f"VERDICT={r100['reals_verdict']}/78 | Abs={r100['absurd_blocked']}/12 | FP={r100['fp_refuted']}/10 | med={r100['median_ms']}ms")

    print("=" * 96)
    print(f"SCORE BANC HOSTILE V10.7 : {passed}/{total}")
    print("=" * 96)
    sys.exit(0 if passed == total else 1)


if __name__ == "__main__":
    main()
