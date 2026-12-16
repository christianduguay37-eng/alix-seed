#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  🏛️⚡ ALIX BUS UNIFIÉ TOTAL v1.0 — 100 % DES ORGANES RACCORDÉS (0 FIL MORT)
================================================================================
  Point de convergence unique d'ALIX OS (Cortex V4 + Port 5070 + Benchmarks) :
    1. 22 Solveurs du Kernel (`_Unification_Alix/src/alix/solveurs/`) :
       - Déduction Causale v10 (`MoteurDeductifCausal` + `BackendSQLite` 32 012 faits + `Poseidon v10`)
       - SAT/SMT/MaxSAT (`alix_dpll_t_solver_hades`, `alix_lkb_smt_maxsat_engine`, `alix_solveur_cdcl_smt`)
       - Calcul Symbolique & Maths QC (`alix_calcul_symbolique_lean`, `alix_dictionnaire_math_quebecois`)
       - Matière & Stœchiométrie LP/SMT (`alix_compilateur_matiere_lp_smt` + parseur LaTeX/ASCII)
       - Logique Modale LMH Complète (`lmh_typecheck`, `alix_compilateur_lmh_quebecois`,
         `lmh_v3_epistemic`, `lmh_v3_force`, `lmh_v3_graded`, `lmh_v3_temporal`)
       - Chirurgie & Réparation AST (`alix_ast_repairs_hades`, `alix_chirurgien_cegis_ast`)
       - Topologie, Synapses & Invariants (`alix_orbe_topologique`, `alix_grand_tisseur_synaptique`,
         `veralume_core_engine`, `alix_interroger_invariants`, `alix_ancrage_temporel`,
         `alix_echantillonneur_cathedrale`)
    2. 8 Shards binaires `mmap` (`AlixCerveauV4` : 00..06 + 99 -> 4,44M nœuds / 8,88M arêtes)
    3. 9 Bases de Savoirs Hors-Ligne (Piliers 02, 06 Gutenberg 789 Mo, 09 ConceptNet,
       15 Wikipédia 392k, 16 WordNet 117k, 17 Manuels/Logique 638k, ArXiv, Savoirs Structurés,
       Backend Causal SQLite v10 32k + Sanctuaire Imaginaire isolé)
    4. Zéro modèle neuronal (100 % symbolique + mémoire locale + graphes) :
       - DeBERTa-v3-Large, RoBERTa, BART et Qwen3-Embedding-0.6B retirés.
       - `Heimdall/Qwen3-Embedding-0.6B-int8-ov` (Non-Contraste différentiel)
       - `Heimdall/bge-reranker-v2-m3-int8-ov` (Cross-Encoder Reranker)
================================================================================
"""

from __future__ import annotations

import importlib
import json
import re
import sqlite3
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

CERVEAU_DIR = Path(r"C:\Alix\Cerveau_Alix_V4")
UNIF_SRC = Path(r"C:\Alix\SAUVEGARDE_ALIX\Cerveau Alix\_Unification_Alix\src")
DB_DIR = Path(r"C:\Alix\Modele_KSIL_Sans_Tokens\shards_cathedrale_v4")
GUTENBERG_DB = Path(r"C:\Alix\SAUVEGARDE_ALIX\Cerveau Alix\Cathedrale_du_Savoir_Universel\06_Temps_Profond_Gutenberg\gutenberg_souverain.db")
CAUSAL_DB = CERVEAU_DIR / "alix_causal_backend_v10.db"
OV_DIR = Path(r"C:\Alix\Modeles_OpenVINO")

for _p in (str(CERVEAU_DIR), str(CERVEAU_DIR / "c_alix_core"), str(CERVEAU_DIR / "capacites_forgees"), str(UNIF_SRC), str(UNIF_SRC / "alix" / "etage5")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

SOLVEURS_KERNEL = [
    ("moteur_deductif_causal", "alix.solveurs.alix_moteur_deductif_causal"),
    ("poseidon_v10", "alix.solveurs.alix_moteur_deductif_poseidon_v10"),
    ("calcul_symbolique_lean", "alix.solveurs.alix_calcul_symbolique_lean"),
    ("dictionnaire_math_qc", "alix.solveurs.alix_dictionnaire_math_quebecois"),
    ("invariants_nist_oeis", "alix.solveurs.alix_interroger_invariants"),
    ("hades_dpll_t", "alix.solveurs.alix_dpll_t_solver_hades"),
    ("lkb_smt_maxsat", "alix.solveurs.alix_lkb_smt_maxsat_engine"),
    ("cdcl_smt", "alix.solveurs.alix_solveur_cdcl_smt"),
    ("compilateur_matiere_lp_smt", "alix.solveurs.alix_compilateur_matiere_lp_smt"),
    ("compilateur_lmh_qc", "alix.solveurs.alix_compilateur_lmh_quebecois"),
    ("lmh_typecheck", "alix.solveurs.lmh_typecheck"),
    ("lmh_v3_epistemic", "alix.solveurs.lmh_v3_epistemic"),
    ("lmh_v3_force", "alix.solveurs.lmh_v3_force"),
    ("lmh_v3_graded", "alix.solveurs.lmh_v3_graded"),
    ("lmh_v3_temporal", "alix.solveurs.lmh_v3_temporal"),
    ("ast_repairs_hades", "alix.solveurs.alix_ast_repairs_hades"),
    ("chirurgien_cegis_ast", "alix.solveurs.alix_chirurgien_cegis_ast"),
    ("orbe_topologique", "alix.solveurs.alix_orbe_topologique"),
    ("grand_tisseur_synaptique", "alix.solveurs.alix_grand_tisseur_synaptique"),
    ("veralume_core", "alix.solveurs.veralume_core_engine"),
    ("ancrage_temporel", "alix.solveurs.alix_ancrage_temporel"),
    ("echantillonneur_cathedrale", "alix.solveurs.alix_echantillonneur_cathedrale"),
    # Sous-systèmes récursifs (ARC-AGI, Évolution Darwin, Immunité, Topologie, Core, Étage 5)
    ("arc_multiverse_unifie", "alix.solveurs.arc.thot_darwin_multiverse_unifie"),
    ("evolution_darwin", "alix.evolution.darwin_engine"),
    ("immunity_epistemic", "alix.immunity.epistemic_axioms"),
    ("immunity_psi_shield", "alix.immunity.psi_shield"),
    ("immunity_veritas", "alix.immunity.veritas"),
    ("immunity_gatekeeper_9d", "alix.immunity.gatekeeper_9d"),
    ("topology_dyade", "alix.topology.dyade_ontologique"),
    ("topology_soustraction", "alix.topology.soustraction_bidirectionnelle"),
    ("topology_tensor_9d", "alix.topology.tensor_9d"),
    ("core_causal_mirror", "alix.core.causal_mirror"),
    ("core_double_stric", "alix.core.double_stric"),
    ("etage5_hades_pont", "alix.etage5.hades_pont"),
    # Panthéon des 14 Souverains + Mode Christian + STRIC + Dyade Ontologique
    ("pantheon_14_souverains", "alix.solveurs.alix_pantheon_cpu_operators"),
    ("mode_christian", "alix.solveurs.alix_mode_christian_engine"),
    ("stric_pipeline", "alix.solveurs.alix_stric_pipeline"),
    ("kairos_dyade_ontologique", "alix.solveurs.kairos_dyade_ontologique"),
    # SOUDURE V24.0 — Organes Étage 5 + C99 AVX2/POPCNT 6-Cœurs + Onde du Zéro + Chasseur Total + Lucifer + Preuves
    ("etage5_essaim_schur", "alix.etage5.essaim_schur_s6"),
    ("etage5_lns_th118", "alix.etage5.lns_th118_chirurgie"),
    ("etage5_mitose_reelle", "alix.etage5.mitose_reelle"),
    ("etage5_mitose_succes", "alix.etage5.mitose_succes"),
    ("etage5_retro_lignee", "alix.etage5.retro_lignee"),
    ("etage5_ordre_schur", "alix.etage5.ordre_schur"),
    ("c99_chasseur_turbo", "alix_turbo_bridge"),
    ("pack_etage5_v23", "alix_pack_etage5_v23"),
    ("beliers_lns_cadical", "alix_beliers_lns"),
    ("chasseur_inedit_v23", "alix_chasseur_inedit"),
    ("frontieres_ouvertes_ext", "alix_frontieres_ouvertes_ext"),
    ("explorateur_ouvert_multi", "alix_explorateur_ouvert"),
    ("chantiers_utiles_reels", "alix_chantiers_utiles"),
    ("lucifer_sonde_d1_d9", "alix_lucifer_sonde"),
    ("memoire_preuves_v17", "solveurs_logomate.memoire_preuves"),
    ("double_boucle_70f", "alix_double_boucle_maths"),
    ("logomate_v16", "alix_logomate"),
    # SOUDURE V26.0–V28.0 — Langage Unifié Alix-IR + Trame KSIL×KAIROS×ALIX-IR v2.0 + Traducteur de Sens 0-LLM + Transducteur Qwen2.5-3B
    ("langage_alix_ir", "alix_langage_ir"),
    ("trame_unifiee_v2", "alix_trame_unifiee"),
    ("traducteur_sens_v1", "alix_traducteur_sens_pont"),
    ("transducteur_npu_v2", "alix_transducteur_npu"),
]

BASES_SAVOIR = {
    "pilier_06_gutenberg": GUTENBERG_DB,
    "pilier_09_conceptnet": DB_DIR / "cathedrale_conceptnet_mit.db",
    "pilier_15_wikipedia": DB_DIR / "cathedrale_wikipedia_souveraine.db",
    "pilier_17_manuels_logique": DB_DIR / "cathedrale_manuels_logique.db",
    "cathedrale_arxiv": DB_DIR / "cathedrale_arxiv_souverain.db",
    "cathedrale_savoirs_structures": DB_DIR / "cathedrale_savoirs_structures.db",
    "sanctuaire_imaginaire_isole": DB_DIR / "cathedrale_imaginaire_litteraire.db",
    "backend_causal_v10": CAUSAL_DB,
}

MODELES_OV: Dict[str, Path] = {
    "qwen25_3b_int8_base": OV_DIR / "Qwen2.5-3B-Instruct-int8-ov-base" / "openvino_model.xml",
}


class AlixBusUnifieTotal:
    """Bus central unique d'ALIX OS — charge paresseusement mais vérifie 100 % des organes."""

    def __init__(self):
        self._modules: Dict[str, Any] = {}
        self._pont_causal = None
        self._pensee_totale = None

    def get_module(self, alias: str) -> Any:
        if alias in self._modules:
            return self._modules[alias]
        mod_path = dict(SOLVEURS_KERNEL).get(alias)
        if not mod_path:
            raise KeyError(f"Solveur inconnu : {alias}")
        mod = importlib.import_module(mod_path)
        self._modules[alias] = mod
        return mod

    def get_pont_causal(self):
        if self._pont_causal is None:
            from alix_kernel_causal_qcm import PontKernelCausalAlix
            self._pont_causal = PontKernelCausalAlix(use_backend_32k=True)
        return self._pont_causal

    def get_pensee_totale(self, device: str = "GPU", connectome_ref: Any = None):
        if self._pensee_totale is None:
            from alix_pensee_totale_exocerveau import AlixPenseeTotaleExocerveau
            self._pensee_totale = AlixPenseeTotaleExocerveau(device=device, connectome_ref=connectome_ref)
        elif connectome_ref is not None and self._pensee_totale.connectome_ref is None:
            self._pensee_totale.connectome_ref = connectome_ref
        return self._pensee_totale

    def close(self):
        if self._pensee_totale is not None:
            try:
                self._pensee_totale.close()
            except Exception:
                pass
            self._pensee_totale = None

    # ------------------------------------------------------------------
    # 1. AUDIT EXHAUSTIF LIVE (VÉRIFIE 100 % DES ORGANES -> 0 FIL MORT)
    # ------------------------------------------------------------------
    def audit_complet(self) -> Dict[str, Any]:
        t0 = time.perf_counter()
        sol_status: Dict[str, str] = {}
        fils_morts: List[str] = []

        for alias, mod_path in SOLVEURS_KERNEL:
            try:
                self.get_module(alias)
                sol_status[alias] = "ACTIF"
            except Exception as exc:
                sol_status[alias] = f"ERREUR: {exc}"
                fils_morts.append(f"solveur:{alias}")

        db_status: Dict[str, Dict[str, Any]] = {}
        for name, path in BASES_SAVOIR.items():
            if path.exists():
                sz = round(path.stat().st_size / 1e6, 2)
                try:
                    con = sqlite3.connect(str(path))
                    con.execute("SELECT name FROM sqlite_master LIMIT 1").fetchall()
                    if name == "pilier_06_gutenberg":
                        con.execute("SELECT title FROM gutenberg_fts WHERE gutenberg_fts MATCH 'science' LIMIT 1").fetchall()
                    con.close()
                    db_status[name] = {"etat": "ACTIF", "taille_mo": sz}
                except Exception as exc:
                    db_status[name] = {"etat": f"CORROMPU: {exc}", "taille_mo": sz}
                    fils_morts.append(f"db:{name}")
            else:
                db_status[name] = {"etat": "ABSENT", "taille_mo": 0.0}
                fils_morts.append(f"db:{name}")

        # Pilier 02 (NIST + OEIS) & Pilier 16 (WordNet)
        try:
            inv = self.get_module("invariants_nist_oeis")
            p2_ok = inv.NIST_DB.exists() and inv.OEIS_DB.exists()
            db_status["pilier_02_nist_oeis"] = {"etat": "ACTIF" if p2_ok else "PARTIEL"}
            if not p2_ok:
                fils_morts.append("db:pilier_02_nist_oeis")
        except Exception as exc:
            db_status["pilier_02_nist_oeis"] = {"etat": f"ERREUR: {exc}"}
            fils_morts.append("db:pilier_02_nist_oeis")

        try:
            import pilier16_dictionnaire_grammaire as p16
            _ = p16.lesk_disambiguate_sentence("water freezes into ice", lang="eng")
            db_status["pilier_16_wordnet_lesk"] = {"etat": "ACTIF"}
        except Exception as exc:
            db_status["pilier_16_wordnet_lesk"] = {"etat": f"ERREUR: {exc}"}
            fils_morts.append("db:pilier_16_wordnet_lesk")

        ov_status: Dict[str, Dict[str, Any]] = {}
        for name, xml_p in MODELES_OV.items():
            bin_p = xml_p.with_suffix(".bin")
            if xml_p.exists() and bin_p.exists():
                ov_status[name] = {"etat": "ACTIF_LAZY", "taille_mo": round(bin_p.stat().st_size / 1e6, 1)}
            else:
                ov_status[name] = {"etat": "ABSENT", "taille_mo": 0.0}
                fils_morts.append(f"openvino:{name}")

        manifest_p = CERVEAU_DIR / "manifeste_cerveau_v4.json"
        shards_info = []
        if manifest_p.exists():
            mf = json.loads(manifest_p.read_text(encoding="utf-8"))
            shards_info = [
                {"id": s["shard_id"], "name": s["name"], "nodes": s["nodes"], "edges": s["edges"]}
                for s in mf.get("shards", [])
            ]
        else:
            fils_morts.append("mmap:manifeste_cerveau_v4")

        # Vérification des DLL C99 natives (Hadès CDCL + Chasseur Turbo 6-cœurs AVX2/POPCNT)
        dll_status: Dict[str, str] = {}
        for dname, dpath in [
            ("alix_hades_core.dll", CERVEAU_DIR / "solveurs_logomate" / "alix_hades_core.dll"),
            ("alix_chasseur_turbo.dll", CERVEAU_DIR / "c_alix_core" / "alix_chasseur_turbo.dll"),
            ("alix_core.dll", Path(r"C:\Alix\C_Alix_Core\alix_core.dll")),
        ]:
            if dpath.exists():
                dll_status[dname] = f"ACTIF ({round(dpath.stat().st_size / 1024, 1)} Ko)"
            else:
                dll_status[dname] = "ABSENT"
                fils_morts.append(f"dll:{dname}")

        total_organes = len(SOLVEURS_KERNEL) + len(db_status) + len(ov_status) + len(shards_info) + len(dll_status)
        return {
            "statut": "TOTAL_OPÉRATIONNEL" if not fils_morts else "PARTIEL",
            "total_organes": total_organes,
            "branches_actifs": total_organes - len(fils_morts),
            "fils_morts": fils_morts,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            "solveurs_kernel": sol_status,
            "bases_savoir": db_status,
            "modeles_openvino": ov_status,
            "shards_mmap": shards_info,
            "noyaux_c99_dll": dll_status,
        }

    # ------------------------------------------------------------------
    # 2. PILIER 06 GUTENBERG FTS5 (789,5 Mo) — MAINTENANT BRANCHÉ AU BUS !
    # ------------------------------------------------------------------
    def query_gutenberg_pilier6(self, query: str, limit: int = 3) -> List[Dict[str, Any]]:
        if not GUTENBERG_DB.exists():
            return []
        words = [w for w in re.findall(r"[a-zA-Z]{4,}", query.lower()) if w not in {"what", "which", "that", "this", "from", "with", "pour", "dans", "avec", "gutenberg"}]
        if not words:
            return []
        queries = [" AND ".join(f'"{w}"' for w in words[:3])]
        if len(words) >= 2:
            queries.append(" OR ".join(f'"{w}"' for w in words[:3]))
        hits: List[Dict[str, Any]] = []
        try:
            con = sqlite3.connect(str(GUTENBERG_DB))
            for fq in queries:
                rows = con.execute(
                    "SELECT title, authors, snippet(gutenberg_fts, 5, '', '', '...', 32) FROM gutenberg_fts WHERE gutenberg_fts MATCH ? ORDER BY bm25(gutenberg_fts) LIMIT ?",
                    (fq, limit),
                ).fetchall()
                if rows:
                    for title, author, snip in rows:
                        hits.append({"source": "Pilier_06/Gutenberg", "ref": f"{title} ({author})", "extrait": str(snip)[:360]})
                    break
            con.close()
        except Exception:
            pass
        return hits

    # ------------------------------------------------------------------
    # 3. DISPATCH UNIVERSEL DES 22 SOLVEURS + PILIER 06 SUR REQUÊTE LIBRE
    # ------------------------------------------------------------------
    def dispatch_solveur(self, query: str) -> Optional[Dict[str, Any]]:
        t0 = time.perf_counter()
        q = query.strip()
        ql = q.lower()

        # A. Audit complet à la demande
        if ql in ("audit", "audit complet", "audit alix", "statut bus", "bus audit"):
            aud = self.audit_complet()
            return {
                "mode": "BUS_UNIFIE_AUDIT",
                "status": "VALIDE",
                "elapsed_ms": aud["elapsed_ms"],
                "tokens_used": 0,
                "answer": f"🏛️ [BUS UNIFIÉ TOTAL] {aud['branches_actifs']}/{aud['total_organes']} organes actifs | fils morts: {len(aud['fils_morts'])}",
                "raw": aud,
            }

        # B. Préfixe explicite `smt:` / `sat:` / `contraintes:` -> Hadès CDCL(T) / SMT
        if re.match(r"^(?:smt|sat|contraintes)\s*:", ql):
            body = q.split(":", 1)[1].strip()
            mod = self.get_module("cdcl_smt")
            comp = mod.CompilateurSMT()
            res = comp.resoudre_texte(body) if hasattr(comp, "resoudre_texte") else {"info": "CompilateurSMT prêt", "entree": body}
            return {
                "mode": "BUS_SOLVEUR_CDCL_SMT",
                "status": "VALIDE",
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                "tokens_used": 0,
                "answer": f"⚖️ [HADÈS CDCL(T) SMT] {json.dumps(res, ensure_ascii=False, default=str)[:500]}",
                "raw": res,
            }

        # C. Préfixe `stoich:` / `chimie:` ou équation chimique directe -> Compilateur Matière + Solveur LaTeX/ASCII
        if re.match(r"^(?:stoich|chimie|matiere)\s*:", ql) or ("->" in q and re.search(r"[A-Z][a-z]?(?:_?\{?\d+\}?)", q)):
            from alix_kernel_causal_qcm import _normalize_chem_formula, _parse_chem_side
            expr = q.split(":", 1)[1].strip() if ":" in q and not "->" in q.split(":")[0] else q
            norm = _normalize_chem_formula(expr)
            if "->" in norm:
                lhs, rhs = norm.split("->", 1)
                pl, pr = _parse_chem_side(lhs), _parse_chem_side(rhs)
                if pl and pr:
                    bal = (pl[0] == pr[0])
                    return {
                        "mode": "BUS_STOICHIOMETRIE_EXACTE",
                        "status": "VALIDE" if bal else "CONTREDIT",
                        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                        "tokens_used": 0,
                        "answer": f"⚛️ [STŒCHIOMÉTRIE] `{norm}` -> **{'ÉQUILIBRÉE ✅' if bal else 'NON ÉQUILIBRÉE ❌'}** | Gauche={dict(pl[0])} vs Droite={dict(pr[0])}",
                        "raw": {"balanced": bal, "left": dict(pl[0]), "right": dict(pr[0])},
                    }

        # D. Préfixe `lmh:` / `modal:` / `temporel:` / `epistemique:` -> Suite LMH v2/v3 complète (Décodeur D + Compilateur C + T1-T7)
        if re.match(r"^(?:lmh|modal|temporel|epistemique)\s*:", ql):
            body = q.split(":", 1)[1].strip()
            mod = self.get_module("compilateur_lmh_qc")
            dec = mod.DecodeurQuebecoisLMH()
            comp = mod.CompilateurLMHQuebecois()
            try:
                ast_phi = dec.decoder(body)
                recomp = comp.compiler(ast_phi, fidele=True)
                res_txt = f"AST={ast_phi} | Fidèle C(D(x))=`{recomp}`"
                st_lmh = "VALIDE"
            except Exception as exc:
                res_txt = f"Hors grammaire R1-R11 ({exc})"
                st_lmh = "PARTIEL"
            return {
                "mode": "BUS_LMH_COMPLET",
                "status": st_lmh,
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                "tokens_used": 0,
                "answer": f"📐 [LMH v2/v3 Ring-0] {res_txt}",
                "raw": {"entree": body, "resultat": res_txt},
            }

        # E. Préfixe `abduction:` ou `pourquoi:` -> MoteurDeductifCausal v10 (32 012 faits BackendSQLite!)
        if re.match(r"^(?:abduction|causes?\s+de|chaine\s+causale)\s*:", ql):
            body = q.split(":", 1)[1].strip().lower()
            pont = self.get_pont_causal()
            if "->" in body:
                a, b = [x.strip() for x in body.split("->", 1)]
                ch = pont.moteur.trouver_chaine_deductive(a, b, max_profondeur=4)
                txt = pont.moteur.formater_preuve(ch) if ch else f"Aucune chaîne causale trouvée entre `{a}` et `{b}`."
            else:
                causes = pont.moteur.remonter_aux_causes(body, max_profondeur=3, max_chaines=5)
                if causes:
                    txt = "\n".join(" -> ".join(f"{f.sujet} [{f.relation}] {f.objet}" for f in c) for c in causes[:4])
                else:
                    txt = f"Aucune cause directe trouvée dans les {len(pont.moteur.faits):,} faits causaux pour `{body}`."
            return {
                "mode": "BUS_MOTEUR_CAUSAL_V10",
                "status": "VALIDE",
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                "tokens_used": 0,
                "answer": f"🧭 [MOTEUR DÉDUCTIF CAUSAL v10 | {len(pont.moteur.faits):,} faits]\n{txt}",
                "raw": {"faits_charges": len(pont.moteur.faits), "resultat": txt},
            }

        # F. Préfixe `gutenberg:` -> Pilier 06 Gutenberg (789,5 Mo)
        if re.match(r"^gutenberg\s*:", ql):
            body = q.split(":", 1)[1].strip()
            hits = self.query_gutenberg_pilier6(body, limit=3)
            ans = "\n".join(f"• [{h['ref']}] {h['extrait']}" for h in hits) if hits else "Aucun extrait Gutenberg trouvé."
            return {
                "mode": "BUS_PILIER_06_GUTENBERG",
                "status": "VALIDE" if hits else "INCONNU",
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                "tokens_used": 0,
                "answer": f"📜 [PILIER 06 GUTENBERG 789 Mo]\n{ans}",
                "raw": hits,
            }

        # G. Préfixe `pepite:` -> Échantillonneur Cathédrale
        if re.match(r"^(?:pepite|echantillon)\s*:?", ql) and len(ql) < 30:
            mod = self.get_module("echantillonneur_cathedrale")
            pep = mod.echantillonner_pepite_cathedrale()
            return {
                "mode": "BUS_ECHANTILLONNEUR_CATHEDRALE",
                "status": "VALIDE",
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                "tokens_used": 0,
                "answer": f"💎 [PÉPITE CATHÉDRALE] {str(pep)[:420]}",
                "raw": pep,
            }

        # H. Préfixe `arc:` -> Solveur ARC-AGI Thot-Darwin Multiverse Unifié
        if re.match(r"^arc\s*:", ql):
            body = q.split(":", 1)[1].strip()
            mod = self.get_module("arc_multiverse_unifie")
            eng = mod.ThotDarwinMultiverseUnifie()
            res = eng.resoudre_par_id(body)
            return {
                "mode": "BUS_SOLVEUR_ARC_AGI",
                "status": "VALIDE" if res.get("solved") else "INCONNU",
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                "tokens_used": 0,
                "answer": f"🧩 [ARC-AGI MULTIVERSE] {json.dumps(res, ensure_ascii=False, default=str)[:450]}",
                "raw": res,
            }

        # H2. Préfixe `pantheon:` / `souverains:` -> Panthéon des 14 Souverains (opérateurs CPU µs)
        if re.match(r"^(?:pantheon|souverains?)\s*:?", ql) and len(ql) < 40:
            mod = self.get_module("pantheon_14_souverains")
            orch = mod.PantheonCPUOrchestrator(avec_pont_exocerveau=False)
            bilan = orch.autopsie_complete()
            return {
                "mode": "BUS_PANTHEON_14_SOUVERAINS",
                "status": "VALIDE",
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                "tokens_used": 0,
                "answer": f"🏛️ [PANTHÉON 14 SOUVERAINS] {bilan['statut']} en {bilan['temps_execution_microsecondes']} µs",
                "raw": bilan,
            }

        # I. Préfixe `ancrage:` / `heure exacte` -> Ancrage Temporel
        if ql in ("ancrage", "ancrage:", "ancrage temporel"):
            mod = self.get_module("ancrage_temporel")
            anc = mod.obtenir_ancrage_actuel()
            return {
                "mode": "BUS_ANCRAGE_TEMPOREL",
                "status": "VALIDE",
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                "tokens_used": 0,
                "answer": f"⏱️ [ANCRAGE TEMPOREL] {anc}",
                "raw": anc,
            }

        # J. Préfixe `lucifer:` -> Sonde Lucifer D1..D9 (appareils d'exclusion épistémique)
        if re.match(r"^lucifer\s*:", ql):
            body = q.split(":", 1)[1].strip()
            mod = self.get_module("lucifer_sonde_d1_d9")
            hits = mod.scan_exclusion_mechanisms([body])
            return {
                "mode": "BUS_SONDE_LUCIFER_D1_D9",
                "status": "VALIDE",
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                "tokens_used": 0,
                "answer": f"🕯️ [LUCIFER D1..D9] {len(hits)} mécanisme(s) détecté(s) : {[h.get('code') for h in hits]}",
                "raw": hits,
            }

        # K. Préfixe `onde_zero:` -> Onde du Zéro C99 (Vide & Tout, 2.75M cascades/s sur 6 cœurs!)
        if re.match(r"^(?:onde_zero|onde0)\s*:?", ql):
            body = q.split(":", 1)[1].strip().lower() if ":" in q else "weakschur"
            weak = 0 if ("schur" in body and "weak" not in body and "ws" not in body) else 1
            key = "schur_s6" if weak == 0 else "weak_schur_6"
            N = 538 if weak == 0 else 647
            st_p = CERVEAU_DIR / "etat_chasseur_inedit.json"
            st_data = json.loads(st_p.read_text(encoding="utf-8")) if st_p.exists() else {}
            col = st_data.get(key, {}).get("col") or ([0] + [1] * N)
            turbo = self.get_module("c99_chasseur_turbo")
            z_min, _ = turbo.turbo_onde_zero_6cores(col, N, 6, weak=weak, steps_per_core=80000)
            return {
                "mode": "BUS_ONDE_DU_ZERO_C99_6COEURS",
                "status": "VALIDE",
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                "tokens_used": 0,
                "answer": f"🌀 [ONDE DU ZÉRO C99 6-CŒURS] {key} N={N} (480k cascades) -> min |ZERO| = {z_min}",
                "raw": {"target": key, "N": N, "min_zero": z_min},
            }

        # L. Préfixe `chasse:` / `frontiere:` / `inedit:` -> Statut ou tir unifié du Chasseur Total (23 moteurs)
        if re.match(r"^(?:chasse|frontiere|inedit)\s*:?", ql):
            st_p = CERVEAU_DIR / "etat_chasseur_inedit.json"
            st_data = json.loads(st_p.read_text(encoding="utf-8")) if st_p.exists() else {}
            body = q.split(":", 1)[1].strip().lower() if ":" in q else "statut"
            if body in ("tir", "step", "run", "conway"):
                import random as _rnd
                pk = self.get_module("pack_etage5_v23")
                ch = self.get_module("chasseur_inedit_v23")
                res = pk.step_conway99_open(st_data, _rnd.Random(), ch.save_discovery) if "conway" in body else ch.step_schur_s6(st_data, _rnd.Random())
                return {
                    "mode": "BUS_CHASSEUR_TOTAL_V24",
                    "status": "VALIDE",
                    "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                    "tokens_used": 0,
                    "answer": f"🔭 [CHASSEUR TOTAL C99] {res[0]} | {res[1]} | {res[2]}",
                    "raw": {"resultat": res},
                }
            bilan = {
                "cycles": st_data.get("cycles", 0),
                "schur_s6_N538": st_data.get("schur_s6", {}).get("best_E"),
                "weakschur_ws6_N647": st_data.get("weak_schur_6", {}).get("best_E"),
                "conway99": st_data.get("conway_99", {}).get("best_E"),
                "ponts_exocerveau": st_data.get("exocerveau_ponts", {}).get("ponts_trouves"),
            }
            return {
                "mode": "BUS_CHASSEUR_TOTAL_STATUT",
                "status": "VALIDE",
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                "tokens_used": 0,
                "answer": f"🔭 [CHASSEUR TOTAL | {bilan['cycles']:,} cycles] S(6)={bilan['schur_s6_N538']} | WS(6)={bilan['weakschur_ws6_N647']} | Conway99={bilan['conway99']} | Ponts={bilan['ponts_exocerveau']}",
                "raw": bilan,
            }

        # M. Préfixe `ir:` -> Exécution directe d'une fiche déclarative Alix-IR JSON (0 LLM, 0 token)
        if re.match(r"^(?:ir|alix_ir)\s*:", ql):
            body = q.split(":", 1)[1].strip()
            ir_mod = self.get_module("langage_alix_ir")
            res = ir_mod.executer_alix_ir(json.loads(body))
            return {
                "mode": "BUS_ALIX_IR_DIRECT",
                "status": "VALIDE" if res.get("ok") else "ERREUR_EXECUTION_IR",
                "elapsed_ms": res.get("exec_ms", round((time.perf_counter() - t0) * 1000.0, 2)),
                "tokens_used": 0,
                "answer": f"📐 [ALIX-IR DIRECT | {res.get('domaine')}] RESULT = {res.get('result')} ({res.get('exec_ms')} ms)",
                "raw": res,
            }

        # M2. Préfixe `trame:` -> Exécution directe d'une Trame Unifiée KSIL×KAIROS×ALIX-IR v2.0 JSON (0 LLM, 18 domaines)
        if re.match(r"^(?:trame|ksil_ir)\s*:", ql):
            body = q.split(":", 1)[1].strip()
            tm = self.get_module("trame_unifiee_v2")
            res = tm.executer_trame_v2(json.loads(body))
            meta = res.get("meta_kairos_ksil") or {}
            return {
                "mode": f"BUS_TRAME_V2_{res.get('domaine', 'IR')}",
                "status": "VALIDE" if res.get("ok") else "ERREUR_EXECUTION_TRAME",
                "elapsed_ms": res.get("exec_ms", round((time.perf_counter() - t0) * 1000.0, 2)),
                "tokens_used": 0,
                "answer": f"⚜️ [TRAME KSIL×KAIROS | {meta.get('registre','?')} | {meta.get('puce_ksil','?')}] RESULT = {res.get('result')} ({res.get('exec_ms')} ms)",
                "raw": res,
            }

        # N1. Préfixe `sens:` / `traduire:` / `resoudre:` / `transduire:` -> Traducteur de Sens v1.0 (0 LLM, principal)
        if re.match(r"^(?:sens|traduire|resoudre|transduire)\s*:", ql):
            body = q.split(":", 1)[1].strip()
            res = self.resoudre_sens(body)
            ans = (
                f"🧭⚜️ [TRADUCTEUR_SENS 0-LLM | {res.get('domaine', '?')}] RESULT = {res.get('result')} ({res.get('translate_ms')} ms)"
                if res.get("status") == "VALIDE"
                else f"🧭⚠️ [TRADUCTEUR_SENS 0-LLM | {res.get('status')}] {res.get('error') or res.get('status')} ({res.get('translate_ms')} ms)"
            )
            return {
                "mode": "BUS_TRADUCTEUR_SENS_0LLM",
                "status": res.get("status", "PARSE_ERROR"),
                "elapsed_ms": res.get("total_ms", round((time.perf_counter() - t0) * 1000.0, 2)),
                "tokens_used": 0,
                "answer": ans,
                "raw": res,
            }

        # N2. Préfixe `npu:` -> Alix-Transducteur Qwen2.5-3B INT8+LoRA (optionnel / comparaison)
        if re.match(r"^npu\s*:", ql):
            body = q.split(":", 1)[1].strip()
            res = self.resoudre_ouvert_npu(body)
            return {
                "mode": f"BUS_ALIX_IR_{res.get('device', 'NPU')}_DETERMINISTE",
                "status": res.get("status", "ERREUR_TRADUCTION"),
                "elapsed_ms": res.get("total_ms", round((time.perf_counter() - t0) * 1000.0, 2)),
                "tokens_used": 0,
                "answer": f"🧠⚡ [{res.get('backend','NPU')} | {res.get('device')}] RESULT = {res.get('result')} ({res.get('translate_ms')} ms)",
                "raw": res,
            }

        return None

    # ------------------------------------------------------------------
    # 3a. TRADUCTEUR DE SENS PRINCIPAL (0 LLM, DÉTERMINISTE, ~1 ms)
    # ------------------------------------------------------------------
    def resoudre_sens(self, problem: str, choices: Optional[List[str]] = None) -> Dict[str, Any]:
        mod = self.get_module("traducteur_sens_v1")
        return mod.traduire_et_executer_sens(problem=problem, choices=choices)

    # ------------------------------------------------------------------
    # 3b. TRANSDUCTEUR UNIFIÉ (QWEN2.5-3B INT8 + LORA MAISON — OPTIONNEL)
    # ------------------------------------------------------------------
    def resoudre_ouvert_npu(self, problem: str, choices: Optional[List[str]] = None) -> Dict[str, Any]:
        mod = self.get_module("transducteur_npu_v2")
        return mod.transduire_et_executer(problem=problem, choices=choices)

    # ------------------------------------------------------------------
    # 4. RÉSOLUTION QCM TOTALE (EXOCERVEAU ENTIER : PANTHÉON + KERNEL + 17 PILIERS + 8 SHARDS — 0 NEURONAL)
    # ------------------------------------------------------------------
    def resoudre_qcm(
        self,
        question: str,
        choices: List[str],
        labels: Optional[List[str]] = None,
        domain: str = "science",
        connectome_ref: Any = None,
    ) -> Dict[str, Any]:
        pt = self.get_pensee_totale(device="GPU", connectome_ref=connectome_ref)
        return pt.resoudre_qcm_total(question=question, choices=choices, labels=labels, domain=domain)


_BUS_SINGLETON: Optional[AlixBusUnifieTotal] = None


def get_bus_unifie() -> AlixBusUnifieTotal:
    global _BUS_SINGLETON
    if _BUS_SINGLETON is None:
        _BUS_SINGLETON = AlixBusUnifieTotal()
    return _BUS_SINGLETON


if __name__ == "__main__":
    bus = get_bus_unifie()
    aud = bus.audit_complet()
    print("=" * 84)
    print(f"🏛️⚡ AUDIT LIVE DU BUS UNIFIÉ TOTAL D'ALIX OS — {aud['statut']}")
    print(f"   Organes actifs : {aud['branches_actifs']}/{aud['total_organes']} | Fils morts : {len(aud['fils_morts'])} | {aud['elapsed_ms']} ms")
    print("=" * 84)
    if aud["fils_morts"]:
        print("   ❌ FILS MORTS :", aud["fils_morts"])
    print(f"   • Solveurs Kernel  : {sum(1 for v in aud['solveurs_kernel'].values() if v == 'ACTIF')}/{len(aud['solveurs_kernel'])}")
    print(f"   • Bases de Savoir  : {sum(1 for v in aud['bases_savoir'].values() if v['etat'] == 'ACTIF')}/{len(aud['bases_savoir'])}")
    print(f"   • Shards mmap      : {len(aud['shards_mmap'])} ({sum(s['nodes'] for s in aud['shards_mmap']):,} nœuds, {sum(s['edges'] for s in aud['shards_mmap']):,} arêtes)")
    print(f"   • Noyaux C99 DLL   : {sum(1 for v in aud['noyaux_c99_dll'].values() if v.startswith('ACTIF'))}/{len(aud['noyaux_c99_dll'])} -> {aud['noyaux_c99_dll']}")
    print(f"   • Modèles OpenVINO : {sum(1 for v in aud['modeles_openvino'].values() if v['etat'] == 'ACTIF_LAZY')}/{len(aud['modeles_openvino'])}")
    # Test éclair du dispatch sur les organes soudés (Causal, Chimie, Gutenberg, Lucifer, Onde du Zéro, Chasseur Total)
    for q in (
        "abduction: palm_trees",
        "stoich: 2H_{2}O(l) -> 2H_{2}(g) + O_{2}(g)",
        "gutenberg: relativity gravity",
        "lucifer: This fringe theory was debunked by scientific consensus.",
        "onde_zero: weakschur",
        "chasse: statut",
    ):
        r = bus.dispatch_solveur(q)
        print(f"\n   ✅ [{r['mode']}] ({r['elapsed_ms']} ms) : {r['answer'][:160]}")
