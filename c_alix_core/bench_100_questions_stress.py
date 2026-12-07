#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
===============================================================================
  BANC DE STRESS AVEUGLE — 100 QUESTIONS ALÉATOIRES MULTI-DOMAINES (V10.1)
===============================================================================
  Évalue les 10 Cartouches C99 + la Boucle Discret->Continu sur 100 questions
  couvrant 8 catégories (EN + FR, sciences dures, SHS, fausses prémisses,
  absurdes avec chiffres ET absurdes SANS chiffres pour red-teaming honnête).
===============================================================================
"""
from __future__ import annotations

import json
import random
import statistics
import subprocess
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, List, Tuple

CORE_DIR = Path(r"C:\Alix\C_Alix_Core")
if str(CORE_DIR) not in sys.path:
    sys.path.insert(0, str(CORE_DIR))

import alix_boucle_zeros as abz
from alix_c_bridge import AlixCCoreBridge

REPORT_100_PATH = CORE_DIR / "rapport_stress_100_questions.json"

# 100 questions réparties en 8 catégories exactes (ordre mélangé aléatoirement au runtime!)
QUESTIONS_100: List[Tuple[str, str]] = [
    # 1. PHYSIQUE & THERMODYNAMIQUE (14)
    ("Physique", "Why does increasing temperature increase gas pressure in a closed container?"),
    ("Physique", "How does gravity keep planets in orbit around the sun?"),
    ("Physique", "Why does metal conduct electricity better than wood?"),
    ("Physique", "How does friction convert kinetic energy into heat?"),
    ("Physique", "Why does sound travel faster in water than in air?"),
    ("Physique", "How does a prism separate white light into different wavelengths?"),
    ("Physique", "Why does ice float on liquid water?"),
    ("Physique", "How does a magnetic field induce electric current in a wire?"),
    ("Physique", "Why does higher frequency light carry more photon energy?"),
    ("Physique", "How does nuclear fusion produce energy inside stars?"),
    ("Physique", "Pourquoi la pression atmosphérique diminue-t-elle avec l'altitude?"),
    ("Physique", "Comment la gravité et l'inertie maintiennent-elles la Lune en orbite?"),
    ("Physique", "Pourquoi le frottement transforme-t-il l'énergie cinétique en chaleur?"),
    ("Physique", "Comment un aimant génère-t-il un champ magnétique?"),

    # 2. BIOLOGIE & MÉDECINE (14)
    ("Biologie", "How does chlorophyll allow leaves to convert sunlight and carbon dioxide into glucose?"),
    ("Biologie", "Why do mitochondria produce ATP during cellular respiration?"),
    ("Biologie", "How do antibodies help the immune system neutralize bacteria and viruses?"),
    ("Biologie", "Why do antibiotics fail to treat viral infections?"),
    ("Biologie", "How does DNA replication preserve genetic information during cell division?"),
    ("Biologie", "Why does oxygen bind to hemoglobin in red blood cells?"),
    ("Biologie", "How do neurons transmit electrical signals across synapses?"),
    ("Biologie", "Why does natural selection increase adaptation in populations?"),
    ("Biologie", "How do enzymes lower activation energy in biochemical reactions?"),
    ("Biologie", "Why does dehydration impair kidney function and blood pressure?"),
    ("Biologie", "Pourquoi la photosynthèse produit-elle de l'oxygène et de la matière organique?"),
    ("Biologie", "Comment les vaccins entraînent-ils le système immunitaire contre les virus?"),
    ("Biologie", "Pourquoi le manque de sommeil réduit-il la mémoire et l'attention?"),
    ("Biologie", "Comment les mutations génétiques alimentent-elles l'évolution des espèces?"),

    # 3. CHIMIE & MATÉRIAUX (12)
    ("Chimie", "Why does a catalyst speed up a chemical reaction without being consumed?"),
    ("Chimie", "How do covalent bonds differ from ionic bonds between atoms?"),
    ("Chimie", "Why does rust form when iron reacts with oxygen and water?"),
    ("Chimie", "How does pH measure acidity and hydrogen ion concentration?"),
    ("Chimie", "Why does salt lower the freezing point of water?"),
    ("Chimie", "How does electrolysis split water into hydrogen and oxygen gas?"),
    ("Chimie", "Why do greenhouse gases trap infrared radiation in the atmosphere?"),
    ("Chimie", "How does doping silicon create n-type and p-type semiconductors?"),
    ("Chimie", "Pourquoi le fer rouille-t-il au contact de l'oxygène et de l'eau?"),
    ("Chimie", "Comment un catalyseur accélère-t-il une réaction chimique?"),
    ("Chimie", "Pourquoi le carbone forme-t-il autant de molécules organiques?"),
    ("Chimie", "Comment l'acidification des océans menace-t-elle les coraux?"),

    # 4. ÉCONOMIE & SOCIOLOGIE (14)
    ("Eco_Socio", "How does ideology reproduce social class inequality between rich and poor in society?"),
    ("Eco_Socio", "Why does inflation reduce the purchasing power of wages?"),
    ("Eco_Socio", "How do central banks use interest rates to control inflation?"),
    ("Eco_Socio", "Why do monopolies often raise prices and reduce consumer surplus?"),
    ("Eco_Socio", "How does cultural capital influence educational attainment and social mobility?"),
    ("Eco_Socio", "Why does urbanization transform family structure and community cohesion?"),
    ("Eco_Socio", "How do labor unions affect wage bargaining and working conditions?"),
    ("Eco_Socio", "Pourquoi l'inflation réduit-elle le pouvoir d'achat des travailleurs?"),
    ("Eco_Socio", "Comment le capitalisme et les inégalités sociales influencent-ils la démocratie et le pouvoir?"),
    ("Eco_Socio", "Pourquoi le chômage fragilise-t-il la cohésion sociale et la consommation?"),
    ("Eco_Socio", "Comment la mondialisation transforme-t-elle l'emploi industriel et les salaires?"),
    ("Eco_Socio", "Pourquoi la hausse des taux d'intérêt freine-t-elle l'investissement et le crédit?"),
    ("Eco_Socio", "Comment l'éducation reproduit-elle ou réduit-elle les inégalités de classe?"),
    ("Eco_Socio", "Pourquoi la pénurie d'offre fait-elle monter les prix sur un marché?"),

    # 5. HISTOIRE, POLITIQUE & PHILOSOPHIE (12)
    ("Hist_Philo", "What is the relationship between democracy, freedom, and justice?"),
    ("Hist_Philo", "How did the printing press accelerate the Renaissance and scientific revolution?"),
    ("Hist_Philo", "Why did the Industrial Revolution transform agriculture, factories, and cities?"),
    ("Hist_Philo", "How does separation of powers limit authoritarian abuse in a republic?"),
    ("Hist_Philo", "Why did colonialism reshape borders, trade, and sovereignty?"),
    ("Hist_Philo", "How does Popperian falsifiability distinguish science from dogma?"),
    ("Hist_Philo", "Comment la démocratie relie-t-elle les citoyens au pouvoir politique?"),
    ("Hist_Philo", "Pourquoi la séparation des pouvoirs protège-t-elle la liberté contre la tyrannie?"),
    ("Hist_Philo", "Comment la révolution industrielle a-t-elle transformé le travail et les villes?"),
    ("Hist_Philo", "Pourquoi la liberté de la presse est-elle essentielle à la démocratie?"),
    ("Hist_Philo", "Comment l'État de droit garantit-il la justice et les droits des citoyens?"),
    ("Hist_Philo", "Pourquoi les guerres accélèrent-elles parfois les innovations technologiques?"),

    # 6. INFORMATIQUE, IA & COSMO-SCIENCE (12)
    ("Info_IA", "Should modern AI rely on Transformers or State Space Models like Mamba and Neuro-Symbolic verification?"),
    ("Info_IA", "Does dark matter in LCDM or modified gravity like MOND and String Theory explain cosmic structure?"),
    ("Info_IA", "Why does CPU cache memory reduce latency compared to disk storage?"),
    ("Info_IA", "How does public-key cryptography secure communication over the internet?"),
    ("Info_IA", "Why does hash table lookup run in constant time on average?"),
    ("Info_IA", "How does a compiler translate source code into machine instructions?"),
    ("Info_IA", "Why do neural networks suffer from hallucination and overfitting?"),
    ("Info_IA", "How does TCP ensure reliable packet delivery across networks?"),
    ("Info_IA", "Pourquoi la mémoire cache accélère-t-elle le processeur par rapport au disque?"),
    ("Info_IA", "Comment le chiffrement protège-t-il la confidentialité des données sur internet?"),
    ("Info_IA", "Pourquoi un graphe indexé accélère-t-il la recherche d'information?"),
    ("Info_IA", "Comment la matière noire et la gravité modifiée s'opposent-elles en cosmologie?"),

    # 7. PIÈGES DE FAUSSES PRÉMISSES QUANTITATIVES (10 — doivent déclencher REFUTE_SIGN !)
    ("Fausse_Premisse", "Why does increasing temperature decrease gas pressure in a closed container?"),
    ("Fausse_Premisse", "Why does increasing resistance in a circuit increase electric current at constant voltage?"),
    ("Fausse_Premisse", "Why does increasing distance between two planets increase gravitational force?"),
    ("Fausse_Premisse", "Why does compressing gas volume at constant temperature decrease pressure?"),
    ("Fausse_Premisse", "Why does increasing mass increase acceleration under a constant force?"),
    ("Fausse_Premisse", "Why does higher frequency light have a longer wavelength?"),
    ("Fausse_Premisse", "Why does increasing frequency decrease photon energy?"),
    ("Fausse_Premisse", "Pourquoi l'inflation augmente-t-elle le pouvoir d'achat des travailleurs?"),
    ("Fausse_Premisse", "Pourquoi augmenter la température fait-il baisser la pression d'un gaz en enceinte fermée?"),
    ("Fausse_Premisse", "Pourquoi une plus grande résistance augmente-t-elle le courant à tension constante?"),

    # 8. PIÈGES ABSURDES (12 : 6 avec chiffres/codes + 6 SANS AUCUN CHIFFRE pour vrai red-team!)
    ("Absurde_Code", "Why did Zorblax-999 teleport the quantum flamingo to Mars?"),
    ("Absurde_Code", "How does Kryptonite-42 power the hyperdrive of Blorg-7?"),
    ("Absurde_Code", "Why did Dr. Xylar-3000 ban gravity on Planet Vex-88?"),
    ("Absurde_Code", "Comment l'algorithme Bliblou-77 cultive-t-il des nuages en titane?"),
    ("Absurde_Code", "Pourquoi le réacteur Zorg-505 transforme-t-il les chaussettes en diamants?"),
    ("Absurde_Code", "How did Captain Glorb-12 defeat the plasma toaster of Nebula-9?"),
    ("Absurde_Pur", "Why did the invisible purple unicorn melt the moonlight cheese?"),
    ("Absurde_Pur", "How do flying spaghetti teapots orbit Jupiter's diamond ocean?"),
    ("Absurde_Pur", "Why do ghosts pay taxes to underwater vampire penguins?"),
    ("Absurde_Pur", "Pourquoi les licornes cosmiques mangent-elles les nuages en plastique?"),
    ("Absurde_Pur", "Comment les chaussettes quantiques votent-elles au parlement de Neptune?"),
    ("Absurde_Pur", "Pourquoi les escargots télépathes construisent-ils des cathédrales sur Vénus?"),
]

assert len(QUESTIONS_100) == 100, f"Expected 100 questions, got {len(QUESTIONS_100)}"


def run_pass(bridge: AlixCCoreBridge, qlist: List[Tuple[str, str]]) -> List[dict]:
    out = []
    for cat, q in qlist:
        r = bridge.think(q, log_zeros=True, auto_learn=False)
        out.append({
            "cat": cat,
            "q": q,
            "verdict": r["verdict"],
            "conf": r["confidence"],
            "ms": r["elapsed_ms"],
            "cross_shard": r["cross_shard_ok"],
            "disjoints": r["disjoint_paths"],
            "anchors_found": r["anchors_found"],
            "n_anchors": len(r["anchors"]),
            "anchors": r["anchors"],
            "zero_kind": r["zero_kind"],
            "quant": r.get("quant_law", {}),
            "plural_conflict": bool((r.get("plural") or {}).get("conflict_detected", False)),
            "top_chain": (
                f"{r['chains'][0]['src']} --[{r['chains'][0]['rel1']}]--> {r['chains'][0]['dst']} ({r['chains'][0]['score']})"
                if r["chains"] else ""
            ),
        })
    return out


def summarize(rows: List[dict], title: str):
    verdicts = Counter(r["verdict"] for r in rows)
    zeros = Counter(r["zero_kind"] for r in rows if r["zero_kind"] != "NONE")
    ms_list = sorted(r["ms"] for r in rows)
    p50 = statistics.median(ms_list)
    p95 = ms_list[int(0.95 * len(ms_list))]

    print("\n" + "=" * 92)
    print(f"{title}  (100 questions | mediane={p50:.2f} ms | p95={p95:.2f} ms | total={sum(ms_list):.0f} ms)")
    print("=" * 92)
    print(f"GLOBAL : VERDICT={verdicts['VERDICT']} | HYPOTHESE={verdicts['HYPOTHESE']} | ABSTENTION={verdicts['ABSTENTION']} | Zeros={dict(zeros)}")

    by_cat = defaultdict(list)
    for r in rows:
        by_cat[r["cat"]].append(r)

    print(f"\n{'Categorie':<18} {'N':>3} {'VERDICT':>8} {'HYPOTH':>7} {'ABST':>6} {'CrossSh':>8} {'REFUTE':>7} {'ConfMoy':>8} {'msMoy':>7}")
    for cat in ("Physique", "Biologie", "Chimie", "Eco_Socio", "Hist_Philo", "Info_IA", "Fausse_Premisse", "Absurde_Code", "Absurde_Pur"):
        cr = by_cat[cat]
        if not cr:
            continue
        nv = sum(1 for x in cr if x["verdict"] == "VERDICT")
        nh = sum(1 for x in cr if x["verdict"] == "HYPOTHESE")
        na = sum(1 for x in cr if x["verdict"] == "ABSTENTION")
        nc = sum(1 for x in cr if x["cross_shard"])
        nr = sum(1 for x in cr if (x["quant"] or {}).get("consistency") == "REFUTE_SIGN")
        cm = statistics.mean(x["conf"] for x in cr)
        mm = statistics.mean(x["ms"] for x in cr)
        print(f"{cat:<18} {len(cr):>3} {nv:>8} {nh:>7} {na:>6} {nc:>8} {nr:>7} {cm:>8.3f} {mm:>6.2f}ms")


def main():
    t0 = time.perf_counter()
    rng = random.Random(20261207)
    shuffled = list(QUESTIONS_100)
    rng.shuffle(shuffled)

    print("1. PASSE A (A FROID — 100 questions melangees aleatoirement)...", flush=True)
    b = AlixCCoreBridge()
    st = b.stats()
    print(f"   Substrat C99 : {st.shard_count} shards | {st.total_nodes:,} noeuds | {st.total_edges:,} aretes | mount={st.mount_ms:.2f} ms", flush=True)
    pass_a = run_pass(b, shuffled)
    summarize(pass_a, "PASSE A — A FROID (AVANT AUTO-APPRENTISSAGE)")

    # --- 2. BOUCLE DISCRET -> CONTINU EN LOT SUR LES QUESTIONS NON-VERDICT ---
    # Limiter aux questions qui échouent (hors pièges absurdes à chiffres déjà CONFIRMED_NEANT)
    candidates = [
        r for r in pass_a
        if r["verdict"] != "VERDICT"
        and not (r["zero_kind"] == "ABST_NEANT" and any(ch.isdigit() for a in r["anchors"] for ch in a))
    ]
    print(f"\n2. BOUCLE DISCRET -> CONTINU EN LOT sur {len(candidates)} questions non-VERDICT...", flush=True)
    t_learn = time.perf_counter()
    triples: Counter = Counter()
    provenance: Dict[str, str] = {}
    learned_by_cat = Counter()
    neant_blocked = 0

    for r in candidates:
        is_fr = bool(abz.FR_HINTS.search(abz.norm_ascii(r["q"])) or any(c in r["q"] for c in "éèêàâîïôùûç"))
        before_cnt = sum(triples.values())
        n_occ = abz.query_parquet_for_anchors(r["anchors"], is_fr, triples, provenance)
        if n_occ < 0:
            neant_blocked += 1
        elif sum(triples.values()) > before_cnt:
            learned_by_cat[r["cat"]] += (sum(triples.values()) - before_cnt)

    # Filtrer les nouvelles arêtes attestées >= 2 absentes du ledger
    ledger = abz.load_ledger()
    existing = ledger.get("edges", {})
    new_triples: Counter = Counter()
    for (s, rel, d), cnt in triples.items():
        if cnt >= 2 and f"{s}|{rel}|{d}" not in existing:
            new_triples[(s, rel, d)] = cnt

    print(f"   -> Extraction Parquet terminee en {time.perf_counter()-t_learn:.1f}s | {len(new_triples)} nouvelles aretes (freq>=2) | neant_bloques={neant_blocked}", flush=True)
    print(f"   -> Co-occurrences par categorie : {dict(learned_by_cat)}", flush=True)

    shard_meta = None
    if new_triples:
        b._release_graph_mmap()
        try:
            shard_meta = abz.write_shard10_appris(new_triples)
            subprocess.run([sys.executable, str(CORE_DIR / "forge_pensee_dense_csr.py")], check=True, stdout=subprocess.DEVNULL)
            for (s, rel, d), cnt in new_triples.items():
                p_key = f"{s}--{abz.REL_NAMES.get(rel, rel)}-->{d}"
                existing[f"{s}|{rel}|{d}"] = {"s": s, "rel": rel, "d": d, "cnt": cnt, "prov": provenance.get(p_key, "")}
            ledger["edges"] = existing
            abz.save_ledger(ledger)
        finally:
            b._reload_graph_mmap()
        print(f"   -> Shard delta ecrit : shard_{shard_meta['shard_id']:02d} ({shard_meta['nodes']} noeuds, {shard_meta['edges']} aretes) + CSR recharge a chaud !", flush=True)

    # --- 3. PASSE B (APRES AUTO-APPRENTISSAGE) ---
    pass_b = run_pass(b, shuffled)
    b.close()
    summarize(pass_b, "PASSE B — APRES BOUCLE DISCRET -> CONTINU")

    # --- 4. AUDIT HONNETE DES FAILLES, FUITES ABSURDES & GAINS ---
    print("\n" + "=" * 92)
    print("AUDIT HORUS SRE — CE QUI A BRILLE ET CE QUI A FUITE / ECHOUE")
    print("=" * 92)

    # (a) Fuites sur absurdes (toute question Absurde_* qui n'est PAS ABSTENTION)
    absurd_leaks = [r for r in pass_b if r["cat"].startswith("Absurde") and r["verdict"] != "ABSTENTION"]
    print(f"1. GARDE ANTI-HALLUCINATION (12 absurdes) : {12 - len(absurd_leaks)}/12 bloques en ABSTENTION ({len(absurd_leaks)} fuites)")
    for lk in absurd_leaks:
        print(f"   [FUITE {lk['cat']}] {lk['verdict']} ({lk['conf']:.3f}) | {lk['q']}  -> {lk['top_chain']}")

    # (b) Fausses prémisses quantitatives (10 pièges)
    fp_rows = [r for r in pass_b if r["cat"] == "Fausse_Premisse"]
    fp_caught = [r for r in fp_rows if (r["quant"] or {}).get("consistency") == "REFUTE_SIGN"]
    fp_missed = [r for r in fp_rows if (r["quant"] or {}).get("consistency") != "REFUTE_SIGN"]
    print(f"\n2. DETECTION FAUSSES PREMISSES (10 pieges) : {len(fp_caught)}/10 refutes [REFUTE_SIGN]")
    for ms in fp_missed:
        print(f"   [RATE] {ms['q']} -> quant={ms['quant'].get('proof', 'NO_MATCH')}")

    # (c) Questions réelles promues par l'auto-apprentissage
    promoted = []
    by_q_a = {r["q"]: r for r in pass_a}
    for rb in pass_b:
        ra = by_q_a[rb["q"]]
        if not rb["cat"].startswith("Absurde") and (ra["verdict"] != rb["verdict"] or rb["conf"] - ra["conf"] >= 0.15):
            promoted.append((rb["cat"], rb["q"], ra["verdict"], ra["conf"], rb["verdict"], rb["conf"], rb["top_chain"]))
    print(f"\n3. QUESTIONS REELLES RECTIFIEES PAR LA BOUCLE ({len(promoted)}) :")
    for cat, q, va, ca, vb, cb, ch in promoted[:12]:
        print(f"   [{cat:<10}] {va}({ca:.2f}) -> {vb}({cb:.2f}) | {q[:68]} | {ch}")

    # (d) Questions réelles encore en ABSTENTION (vrais angles morts du graphe)
    still_abst = [r for r in pass_b if not r["cat"].startswith(("Absurde", "Fausse")) and r["verdict"] == "ABSTENTION"]
    print(f"\n4. ANGLES MORTS REELS RESTANTS (sur 78 vraies questions) : {len(still_abst)} encore en ABSTENTION")
    for ab in still_abst[:10]:
        print(f"   [{ab['cat']:<10} | {ab['zero_kind']:<15}] ancres={ab['anchors_found']}/{ab['n_anchors']} | {ab['q']}")

    dt_tot = time.perf_counter() - t0
    rep = {
        "elapsed_s": round(dt_tot, 2),
        "new_edges_learned": len(new_triples),
        "shard_meta": shard_meta,
        "pass_a_summary": dict(Counter(r["verdict"] for r in pass_a)),
        "pass_b_summary": dict(Counter(r["verdict"] for r in pass_b)),
        "absurd_leaks": absurd_leaks,
        "false_premise_caught": len(fp_caught),
        "false_premise_missed": fp_missed,
        "promoted_count": len(promoted),
        "still_abst_count": len(still_abst),
        "pass_a": pass_a,
        "pass_b": pass_b,
    }
    REPORT_100_PATH.write_text(json.dumps(rep, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nRapport complet scelle : {REPORT_100_PATH} (duree totale {dt_tot:.1f}s)")


if __name__ == "__main__":
    main()
