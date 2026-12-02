#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""Vérification complète de la croissance & auto-forge 6 Paliers de Cerveau_Alix_V4 (0 token)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cerveau_evolution_6paliers import (
    CAP_DIR,
    REGISTRY_PATH,
    absorber_nouvelles_notes,
    forger_capacite_6paliers,
)
from cerveau_v4_engine import AlixCerveauV4


def main():
    print("=" * 88)
    print("  🧬🔬 VERIFICATION ÉVOLUTION & AUTO-FORGE 6 PALIERS — CERVEAU ALIX V4 (0 TOKEN)")
    print("=" * 88)
    checks = []

    # 1. Voie A : Absorption filtrée des notes Obsidian récentes (24h)
    r_abs = absorber_nouvelles_notes(max_notes=5, since_hours=24.0)
    ok1 = r_abs["tokens_used"] == 0 and r_abs["mode"] == "ABSORPTION_6PALIERS"
    checks.append((
        "Voie A — Absorption filtrée 6 Paliers (Obsidian -> shard_05)",
        ok1,
        f"scannées={r_abs['scanned']}, absorbées={r_abs['absorbed_count']}, rejetées={r_abs['rejected_count']}, +{r_abs['edges_added']} arêtes en {r_abs['elapsed_ms']} ms",
    ))

    # 2. Voie B (Négatif) : Capacité chimérique (TRL 3) -> DOIT être rejetée au Palier 5 !
    corpus_chimere = [
        {"nom": "Qubit_Magique_Temp_Ambiante", "champ_id": "OP", "domaine": "quantique", "principe_fondateur": "Qubit 300K non prouvé", "critere_falsification": "décohérence > 1 ns", "score_performance": 99.0, "score_anti_friction": 95.0, "trl_maturite": 3.0, "fabricabilite_score": 10.0},
        {"nom": "Bus_Telepathique", "champ_id": "DEB", "domaine": "biologie", "principe_fondateur": "Télépathie sans canal", "critere_falsification": "SNR < 0", "score_performance": 95.0, "score_anti_friction": 90.0, "trl_maturite": 2.0, "fabricabilite_score": 5.0},
        {"nom": "Horloge_Tachyon", "champ_id": "LAT", "domaine": "physique", "principe_fondateur": "Tachyon spéculatif", "critere_falsification": "causalité violée", "score_performance": 99.0, "score_anti_friction": 92.0, "trl_maturite": 1.0, "fabricabilite_score": 5.0},
        {"nom": "Supraconducteur_300K", "champ_id": "FRIC", "domaine": "materiaux", "principe_fondateur": "LK-99 non reproductible", "critere_falsification": "R > 0 à 300K", "score_performance": 98.0, "score_anti_friction": 99.0, "trl_maturite": 3.0, "fabricabilite_score": 10.0},
    ]
    r_rej = forger_capacite_6paliers(
        cap_name="Teleporteur_Chimere",
        problematique="Réduire la latence réseau à zéro absolu par téléportation",
        question_directrice="Comment transférer un état sans support matériel existant ?",
        fausse_piste="Ajouter plus de fibre optique",
        corpus_briques=corpus_chimere,
    )
    ok2 = r_rej["status"].startswith("REJET_") and not (CAP_DIR / "cap_teleporteur_chimere.py").exists()
    checks.append((
        "Voie B (Négatif) — Rejet Palier 5 d'une capacité TRL < 7",
        ok2,
        f"status={r_rej['status']} (0 fichier créé)",
    ))

    # 3. Voie B (Positif) : Capacité réelle haute maturité (>=3 domaines, TRL >= 8, AntiFric >= 85%)
    corpus_reel = [
        {"nom": "Audit_Intrusif_MMAP_O1", "champ_id": "OP", "domaine": "informatique_systeme", "principe_fondateur": "Lecture directe header+liste d'adjacence en mmap O(1)", "critere_falsification": "latence > 10 ms", "score_performance": 94.0, "score_anti_friction": 92.0, "trl_maturite": 9.0, "fabricabilite_score": 95.0},
        {"nom": "Index_Inverse_TMS_Ok", "champ_id": "DEB", "domaine": "logique_formelle", "principe_fondateur": "Propagation inverse BFS en O(k) sans scan global", "critere_falsification": "scan > 0 arête", "score_performance": 92.0, "score_anti_friction": 90.0, "trl_maturite": 8.5, "fabricabilite_score": 92.0},
        {"nom": "Sonde_Page_Fault_SubMs", "champ_id": "LAT", "domaine": "physique_materiel", "principe_fondateur": "Mesure temps réel latence d'accès page NVMe/RAM", "critere_falsification": "p99 > 5 ms", "score_performance": 91.0, "score_anti_friction": 88.0, "trl_maturite": 8.5, "fabricabilite_score": 90.0},
        {"nom": "Homeostasie_Compaction_Cycle", "champ_id": "FRIC", "domaine": "biologie_systemes", "principe_fondateur": "Compaction périodique des tombstones en cycle de sommeil", "critere_falsification": "fuite mémoire > 1%", "score_performance": 90.0, "score_anti_friction": 93.0, "trl_maturite": 8.0, "fabricabilite_score": 92.0},
    ]
    r_ok = forger_capacite_6paliers(
        cap_name="Sentinelle_Coherence_MMAP",
        problematique="Maintenir la cohérence d'un graphe mmap vivant multi-shards sans dérive silencieuse",
        question_directrice="Comment détecter et purger toute dérive d'intégrité en O(k) sans scan global ?",
        fausse_piste="Recompiler tout le graphe de 0.94 Go toutes les heures",
        corpus_briques=corpus_reel,
    )
    cerveau = AlixCerveauV4()
    gid_cap = cerveau.find_node("Capacite_Alix_sentinelle_coherence_mmap")
    cerveau.close()

    ok3 = (
        r_ok.get("status") == "FORGEE_ET_INTEGREE"
        and r_ok.get("jalon5_pass") is True
        and Path(r_ok["fichier"]).exists()
        and gid_cap is not None
    )
    checks.append((
        "Voie B (Positif) — Forge 6 Paliers + Jalon 5 + Gravure shard_05",
        ok3,
        f"Pareto={r_ok.get('score_pareto')}, TRL={r_ok.get('trl_moyen')}, gid={hex(gid_cap) if gid_cap else None} ({r_ok.get('elapsed_ms')} ms)",
    ))

    passed = 0
    for name, ok, det in checks:
        if ok:
            passed += 1
        print(f"  {'✅ PASS' if ok else '❌ FAIL'} | {name:62s} | {det}")
    print("=" * 88)
    print(f"  🏁 VERDICT ÉVOLUTION 6 PALIERS : {passed}/{len(checks)} PASS (0 TOKEN)")
    print("=" * 88)
    sys.exit(0 if passed == len(checks) else 1)


if __name__ == "__main__":
    main()
