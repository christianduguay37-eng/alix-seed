#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
  alix_sonde_traducteur_sens.py — DÉMON-SONDE EN LECTURE SEULE POUR TRADUCTEUR_SENS
================================================================================
  Pose en continu des questions variées (FR / EN / QC) tirées :
    1. Des bases locales en lecture seule (manuels de logique, generics/atomic,
       Wikipedia FR/EN, notes de l'exocerveau)
    2. D'un générateur de questions variées (maths, physique, géométrie, finance,
       conversions, logique, chimie, bio, québécois quotidien, questions ouvertes)

  Ne modifie JAMAIS `Traducteur_Sens`, ni `memoire_sens.json`, ni `constructions.json`.
  Produit un rapport vivant dans :
    - C:\Alix\Etat_Vivant\sonde_traducteur_sens_rapport.json
    - C:\Alix\Etat_Vivant\sonde_traducteur_sens_rapport.md
================================================================================
"""
from __future__ import annotations

import argparse
import json
import random
import re
import sqlite3
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, Iterator, List, Tuple

ALIX_ROOT = Path(r"C:\Alix")
CORE_DIR = ALIX_ROOT / "Cerveau_Alix_V4" / "c_alix_core"
SHARDS_DB_DIR = ALIX_ROOT / "Modele_KSIL_Sans_Tokens" / "shards_cathedrale_v4"
NOTES_DIR = ALIX_ROOT / "SAUVEGARDE_ALIX" / "Cerveau Alix"
ETAT_DIR = ALIX_ROOT / "Etat_Vivant"

for p in (str(ALIX_ROOT), str(CORE_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from alix_traducteur_sens_pont import traduire_et_executer_sens  # noqa: E402

STOPWORDS = {
    "the", "and", "for", "that", "with", "from", "this", "are", "was", "were", "have",
    "has", "had", "not", "but", "what", "which", "who", "how", "why", "when", "where",
    "can", "will", "into", "than", "then", "also", "been", "being", "their", "there",
    "les", "des", "une", "dans", "pour", "avec", "que", "qui", "est", "sont", "sur",
    "par", "pas", "plus", "mais", "comme", "tout", "tous", "cette", "cet", "ces",
    "son", "ses", "leur", "leurs", "nous", "vous", "ils", "elles", "elle", "etre",
    "avoir", "fait", "peut", "quel", "quelle", "quels", "quelles", "combien", "trouve",
    "calcule", "find", "compute", "what", "does", "dont", "aux", "du", "au", "de", "la",
    "le", "un", "en", "et", "ou", "si", "ne", "se", "ce", "sa", "of", "in", "to", "is",
    "it", "on", "at", "by", "an", "as", "or", "be", "if", "so", "no", "my", "its",
}

RE_SENT_SPLIT = re.compile(r"(?<=[.!?])\s+")
RE_TOKEN = re.compile(r"[a-zA-ZÀ-ÿ_]{3,24}")


def _clean_sentence(s: str) -> str:
    s = re.sub(r"\s+", " ", (s or "").strip())
    s = re.sub(r"\[[^\]]*\]", "", s).strip()
    return s


def _good_sentence(s: str) -> bool:
    if not (18 <= len(s) <= 185):
        return False
    if any(ch in s for ch in ("{", "}", "http://", "https://", "```", "|--", "###")):
        return False
    letters = sum(c.isalpha() for c in s)
    return letters >= 12


def _charger_pool_sqlite(rng: random.Random) -> Dict[str, List[str]]:
    pools: Dict[str, List[str]] = defaultdict(list)

    # 1. Manuels de logique
    p_log = SHARDS_DB_DIR / "cathedrale_manuels_logique.db"
    if p_log.exists():
        con = sqlite3.connect(f"file:{p_log}?mode=ro", uri=True)
        try:
            max_id = con.execute("SELECT MAX(id) FROM facts").fetchone()[0] or 1
            ids = [rng.randint(1, max_id) for _ in range(1800)]
            for i in ids:
                row = con.execute("SELECT text FROM facts WHERE id >= ? LIMIT 1", (i,)).fetchone()
                if row:
                    for seg in RE_SENT_SPLIT.split(row[0]):
                        c = _clean_sentence(seg)
                        if _good_sentence(c):
                            pools["manuels_logique"].append(c)
                            break
        finally:
            con.close()

    # 2. Generics / Atomic (phrases courtes de sens commun)
    p_gen = SHARDS_DB_DIR / "cathedrale_generics_atomic.db"
    if p_gen.exists():
        con = sqlite3.connect(f"file:{p_gen}?mode=ro", uri=True)
        try:
            max_id = con.execute("SELECT MAX(id) FROM props").fetchone()[0] or 1
            ids = [rng.randint(1, max_id) for _ in range(1800)]
            for i in ids:
                row = con.execute("SELECT sentence FROM props WHERE id >= ? LIMIT 1", (i,)).fetchone()
                if row:
                    c = _clean_sentence(row[0])
                    if _good_sentence(c):
                        pools["generics_atomic"].append(c)
        finally:
            con.close()

    # 3. Wikipedia FR & EN (transformées en questions ou phrases d'entrée)
    p_wiki = SHARDS_DB_DIR / "cathedrale_wikipedia_souveraine.db"
    if p_wiki.exists():
        con = sqlite3.connect(f"file:{p_wiki}?mode=ro", uri=True)
        try:
            max_id = con.execute("SELECT MAX(id) FROM articles").fetchone()[0] or 1
            ids = [rng.randint(1, max_id) for _ in range(1800)]
            for i in ids:
                row = con.execute("SELECT lang, title, lead FROM articles WHERE id >= ? LIMIT 1", (i,)).fetchone()
                if row:
                    lang, title, lead = row
                    k = "wikipedia_fr" if str(lang).lower().startswith("fr") else "wikipedia_en"
                    seg = RE_SENT_SPLIT.split(lead or "")[0]
                    c = _clean_sentence(seg)
                    if _good_sentence(c):
                        pools[k].append(c)
                    elif title and 3 <= len(title) <= 60:
                        q = f"Qu'est-ce que {title} ?" if k == "wikipedia_fr" else f"What is {title}?"
                        pools[k].append(q)
        finally:
            con.close()

    # 4. Notes locales de l'exocerveau
    if NOTES_DIR.exists():
        md_files = list(NOTES_DIR.glob("*.md"))
        rng.shuffle(md_files)
        for fp in md_files[:180]:
            try:
                txt = fp.read_text(encoding="utf-8", errors="ignore")[:4000]
                txt = re.sub(r"\A---.*?---\s*", "", txt, flags=re.S)
                for line in txt.splitlines():
                    line = line.strip().lstrip("-*#> ")
                    if _good_sentence(line) and ("?" in line or len(line) < 130):
                        pools["exocerveau_notes"].append(line)
                        if len(pools["exocerveau_notes"]) >= 800:
                            break
            except Exception:
                continue
            if len(pools["exocerveau_notes"]) >= 800:
                break

    return pools


def _generer_question_variee(rng: random.Random) -> Tuple[str, str]:
    """Génère une question réaliste et variée (FR / EN / QC) couvrant des champs multiples."""
    cat = rng.choice([
        "geo_2d_3d", "physique_elec_thermo", "finance_pourcent", "conversions",
        "algebre_prose", "proba_comb", "calcul_analyse", "logique_syllogisme",
        "chimie_bio", "quebecois_quotidien", "question_ouverte_science",
    ])

    if cat == "geo_2d_3d":
        a, b, h, r = rng.randint(2, 25), rng.randint(2, 25), rng.randint(2, 20), rng.randint(2, 15)
        q = rng.choice([
            f"Un carre a un cote de {a} cm. Trouve son aire.",
            f"Un triangle a une base de {a} cm et une hauteur de {h} cm. Calcule son aire.",
            f"Quel est le perimetre d'un cercle de rayon {r} m ?",
            f"Un cylindre a un rayon de {r} cm et une hauteur de {h} cm. Trouve son volume.",
            f"Un rectangle mesure {a} m par {b} m. Quel est son perimetre ?",
            f"Find the area of a circle with radius {r} cm.",
            f"A cube has edge length {a} cm. What is its volume?",
            f"Un triangle rectangle a des cotes de {a} et {b}. Trouve l'hypotenuse.",
        ])
        return "gen_geo_2d_3d", q

    if cat == "physique_elec_thermo":
        m, v, h, R, I, d, t = (
            rng.randint(1, 20), rng.randint(2, 40), rng.randint(5, 80),
            rng.randint(2, 50), rng.randint(1, 12), rng.randint(10, 500), rng.randint(2, 30),
        )
        q = rng.choice([
            f"Une masse de {m} kg avance a {v} m/s. Calcule son energie cinetique.",
            f"Une voiture parcourt {d} km en {t} heures. Quelle est sa vitesse moyenne ?",
            f"Une resistance de {R} ohms recoit un courant de {I} amperes. Calcule la puissance P = R * I^2.",
            f"Un objet tombe en chute libre d'une hauteur de {h} m. Quelle est sa vitesse a l'impact ?",
            f"A force of {m * 5} N acts on a {m} kg block. Find its acceleration.",
            f"Convertis {rng.randint(0, 100)} degres Celsius en Kelvin.",
            f"Un ressort de raideur k = {R} N/m est comprime de 0.5 m. Calcule la force de rappel.",
        ])
        return "gen_physique", q

    if cat == "finance_pourcent":
        p, pct, ans = rng.randint(20, 500), rng.choice([5, 10, 15, 20, 25, 30]), rng.randint(2, 10)
        q = rng.choice([
            f"Un velo coute {p} dollars avec {pct} % de rabais. Combien coute-t-il apres rabais ?",
            f"Un repas coute {p} $ avant taxes. Avec 15 % de taxes, quel est le total ?",
            f"Tu places {p * 10} dollars a {pct} % d'interet simple pendant {ans} ans. Quel est l'interet ?",
            f"Un salaire passe de {p * 10} a {p * 12}. Quel est le pourcentage d'augmentation ?",
            f"A jacket costs {p} dollars and is {pct}% off. What is the sale price?",
        ])
        return "gen_finance", q

    if cat == "conversions":
        n = rng.randint(2, 500)
        q = rng.choice([
            f"Convertis {n} kilometres en metres.",
            f"Combien de secondes y a-t-il dans {rng.randint(2, 24)} heures ?",
            f"Convert {n} in base 10 to base 2.",
            f"Combien vaut {n} kg en grammes ?",
            f"Convert {rng.randint(10, 120)} km/h to m/s.",
        ])
        return "gen_conversions", q

    if cat == "algebre_prose":
        a, b = rng.randint(2, 9), rng.randint(10, 80)
        q = rng.choice([
            f"Le double d'un nombre augmente de {a} vaut {b}. Quel est ce nombre ?",
            f"La somme de deux entiers consecutifs vaut {2 * b + 1}. Trouve le plus petit.",
            f"Resous le systeme : x + y = {b} et x - y = {a}.",
            f"Trouve les racines de x^2 - {a + 3}*x + {a * 3} = 0.",
            f"Trouve la somme des bases entieres b >= 10 telles que 14_b divise 96_b.",
            f"Find the smallest integer n between 10 and 150 such that n mod 7 = {rng.randint(1, 6)} and n mod 5 = {rng.randint(1, 4)}.",
        ])
        return "gen_algebre", q

    if cat == "proba_comb":
        r, bl = rng.randint(3, 8), rng.randint(2, 7)
        q = rng.choice([
            f"Dans une urne de {r} billes rouges et {bl} bleues, quelle est la probabilite de tirer 2 rouges sans remise ?",
            f"A bag has {r} red balls and {bl} blue balls. What is the probability of drawing 2 red balls without replacement?",
            f"Combien de facons de choisir 3 personnes parmi {r + bl} sans ordre ?",
            f"On lance deux des equilibres. Quelle est la probabilite d'obtenir une somme de 7 ?",
            f"Quelle est la moyenne de {r}, {bl}, {r + 4} et {bl + 6} ?",
        ])
        return "gen_proba", q

    if cat == "calcul_analyse":
        a, b = rng.randint(2, 7), rng.randint(1, 9)
        q = rng.choice([
            f"Calcule la derivee de {a}*x**3 - {b}*x**2 + 2*x par rapport a x.",
            f"Compute the derivative of {a}*x**2 + {b}*x - 1 with respect to x.",
            f"Calcule l'integrale de 0 a {a} de 3*x**2 dx.",
            f"Quelle est la limite de (x**2 - {a*a}) / (x - {a}) quand x tend vers {a} ?",
        ])
        return "gen_calcul", q

    if cat == "logique_syllogisme":
        q = rng.choice([
            "Tous les chats sont des mammiferes. Aucun mammifere n'est un poisson. Un chat est-il un poisson ?",
            "All eagles are birds. No birds are reptiles. Is an eagle a reptile?",
            "Verifie si (P -> Q) | (Q -> P) est une tautologie.",
            "Si il pleut alors la route est mouillee. La route n'est pas mouillee. Pleut-il ?",
            "Tous les A sont B. Tous les B sont C. Certains C sont D. Un A est-il forcement D ?",
        ])
        return "gen_logique", q

    if cat == "chimie_bio":
        a = rng.randint(15, 34)
        q = rng.choice([
            "Verifie si l'equation chimique 2 H2 + O2 -> 2 H2O est equilibree.",
            "Verifie si l'equation chimique CH4 + 2 O2 -> CO2 + 2 H2O est equilibree.",
            "Calcule la masse molaire de C6H12O6.",
            "Transcris le brin d'ADN TACGGCAT en ARNm.",
            f"Dans un ADN double brin, l'adenine vaut {a}%. Quel est le pourcentage de guanine ?",
        ])
        return "gen_chimie_bio", q

    if cat == "quebecois_quotidien":
        q = rng.choice([
            "Chus pas mal fatigue a soir.",
            "J'ai ben la chienne de manquer mon coup.",
            "Checke ben sa, c'est pas mal complique.",
            "Peux-tu me dire combien de minutes y'a dans 3 heures pis demie ?",
            "Y'a tu moyen de savoir si 144 est divisible par 12 ?",
            "Paul appelle Marc. Il arrive dans dix minutes.",
            "Marie parle a Paul. Elle part demain.",
            "Ouais ben c'est sur que c'est une super bonne idee de conduire les yeux fermes.",
        ])
        return "gen_qc", q

    q = rng.choice([
        "Pourquoi le ciel est-il bleu ?",
        "Comment fonctionne la photosynthese ?",
        "Pourquoi la glace flotte-t-elle sur l'eau liquide ?",
        "Quelle est la difference entre vitesse et acceleration ?",
        "Why do seasons change on Earth?",
        "How does a lithium-ion battery work?",
    ])
    return "gen_ouvert", q


def _ecrire_rapport(stats: dict, elapsed_s: float, out_json: Path, out_md: Path) -> None:
    total = stats["total"]
    par_statut = dict(stats["par_statut"])
    par_source = {k: dict(v) for k, v in stats["par_source"].items()}
    par_domaine = dict(stats["par_domaine"].most_common(25))
    top_mots_trous = stats["mots_parse_error"].most_common(30)
    top_bigrams_trous = stats["bigrams_parse_error"].most_common(20)
    top_drapeaux = stats["drapeaux"].most_common(20)

    payload = {
        "elapsed_s": round(elapsed_s, 1),
        "total_questions": total,
        "debit_q_par_s": round(total / max(elapsed_s, 0.001), 1),
        "par_statut": par_statut,
        "par_source": par_source,
        "par_domaine_valide": par_domaine,
        "top_drapeaux": top_drapeaux,
        "top_mots_dans_trous": top_mots_trous,
        "top_bigrams_dans_trous": top_bigrams_trous,
        "echantillons_erreur_exec": stats["err_exec_samples"][:20],
        "echantillons_trous_par_source": {k: v[:8] for k, v in stats["trous_samples"].items()},
        "echantillons_valides": stats["valide_samples"][:15],
    }
    ETAT_DIR.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = [
        "# Rapport Sonde Traducteur_Sens (lecture seule)",
        "",
        f"- **Durée :** `{elapsed_s:.1f} s` | **Questions testées :** `{total}` | **Débit :** `{payload['debit_q_par_s']} q/s`",
        "",
        "## Répartition par statut",
        "| Statut | Nombre | % |",
        "| :--- | ---: | ---: |",
    ]
    for st, cnt in sorted(par_statut.items(), key=lambda x: -x[1]):
        pct = 100.0 * cnt / max(total, 1)
        lines.append(f"| `{st}` | {cnt} | {pct:.1f}% |")

    lines += ["", "## Répartition par source", "| Source | Total | VALIDE | AMBIG/OOC | PARSE_ERROR | ERR_EXEC |", "| :--- | ---: | ---: | ---: | ---: | ---: |"]
    for src, d in sorted(par_source.items()):
        tot_s = sum(d.values())
        val = d.get("VALIDE", 0)
        amb = d.get("AMBIGUOUS", 0) + d.get("AMBIGUOUS_INPUT", 0) + d.get("OUT_OF_CORE", 0)
        pe = d.get("PARSE_ERROR", 0)
        ee = d.get("ERREUR_EXECUTION_TRAME", 0)
        lines.append(f"| `{src}` | {tot_s} | {val} | {amb} | {pe} | {ee} |")

    lines += ["", "## Top mots présents dans les trous (`PARSE_ERROR`)"]
    lines.append(", ".join(f"`{w}` ({c})" for w, c in top_mots_trous[:20]))

    if stats["err_exec_samples"]:
        lines += ["", "## Échantillons `ERREUR_EXECUTION_TRAME` (traduit mais Alix a échoué)"]
        for item in stats["err_exec_samples"][:10]:
            lines.append(f"- **[{item['source']} | {item['domaine']}]** `{item['question']}` -> `{item['error']}`")

    lines += ["", "## Exemples de trous (`PARSE_ERROR`) sur questions variées"]
    for src, lst in sorted(stats["trous_samples"].items()):
        if src.startswith("gen_"):
            for q in lst[:3]:
                lines.append(f"- **[{src}]** {q}")

    out_md.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description="Démon-sonde en lecture seule pour Traducteur_Sens")
    ap.add_argument("--duree", type=int, default=300, help="Durée en secondes (défaut: 300 = 5 min)")
    ap.add_argument("--seed", type=int, default=20261216)
    args = ap.parse_args()

    rng = random.Random(args.seed)
    t_start = time.perf_counter()
    print(f"[SONDE] Chargement des pools de questions locales (durée cible = {args.duree} s)...", flush=True)
    pools = _charger_pool_sqlite(rng)
    print("[SONDE] Pools chargés :", {k: len(v) for k, v in pools.items()}, flush=True)

    pool_keys = [k for k, v in pools.items() if v]
    stats = {
        "total": 0,
        "par_statut": Counter(),
        "par_source": defaultdict(Counter),
        "par_domaine": Counter(),
        "drapeaux": Counter(),
        "mots_parse_error": Counter(),
        "bigrams_parse_error": Counter(),
        "err_exec_samples": [],
        "trous_samples": defaultdict(list),
        "valide_samples": [],
    }
    seen_err_exec = set()
    seen_trous = set()

    out_json = ETAT_DIR / "sonde_traducteur_sens_rapport.json"
    out_md = ETAT_DIR / "sonde_traducteur_sens_rapport.md"
    last_flush = t_start

    while True:
        now = time.perf_counter()
        if now - t_start >= args.duree:
            break

        # 50% questions variées générées (tous domaines), 50% vraies phrases des bases locales
        if not pool_keys or rng.random() < 0.50:
            src, question = _generer_question_variee(rng)
        else:
            src = rng.choice(pool_keys)
            question = rng.choice(pools[src])

        try:
            res = traduire_et_executer_sens(question)
            st = res.get("status") or "PARSE_ERROR"
            dom = res.get("domaine")
            err = res.get("error")
            flags = res.get("drapeaux") or []
        except Exception as exc:
            st = "EXCEPTION"
            dom = None
            err = f"{type(exc).__name__}: {exc}"
            flags = []

        stats["total"] += 1
        stats["par_statut"][st] += 1
        stats["par_source"][src][st] += 1
        for fl in flags:
            stats["drapeaux"][str(fl).split(":")[0]] += 1

        if st == "VALIDE":
            if dom:
                stats["par_domaine"][dom] += 1
            if len(stats["valide_samples"]) < 30:
                stats["valide_samples"].append({"source": src, "domaine": dom, "question": question, "result": str(res.get("result"))[:100]})
        elif st == "ERREUR_EXECUTION_TRAME" or st == "EXCEPTION":
            key = (dom, str(err)[:80])
            if key not in seen_err_exec and len(stats["err_exec_samples"]) < 40:
                seen_err_exec.add(key)
                stats["err_exec_samples"].append({"source": src, "domaine": dom, "question": question, "error": str(err)[:180]})
        elif st == "PARSE_ERROR":
            toks = [w.lower() for w in RE_TOKEN.findall(question) if w.lower() not in STOPWORDS]
            for w in set(toks):
                stats["mots_parse_error"][w] += 1
            for a, b in zip(toks, toks[1:]):
                stats["bigrams_parse_error"][f"{a} {b}"] += 1
            sig = question[:70].lower()
            if sig not in seen_trous and len(stats["trous_samples"][src]) < 15:
                seen_trous.add(sig)
                stats["trous_samples"][src].append(question)

        if now - last_flush >= 30.0:
            _ecrire_rapport(stats, now - t_start, out_json, out_md)
            print(
                f"[SONDE t={now - t_start:5.1f}s] total={stats['total']} | "
                f"VALIDE={stats['par_statut']['VALIDE']} | "
                f"AMBIG/OOC={stats['par_statut']['AMBIGUOUS'] + stats['par_statut']['AMBIGUOUS_INPUT'] + stats['par_statut']['OUT_OF_CORE']} | "
                f"PARSE_ERR={stats['par_statut']['PARSE_ERROR']} | "
                f"ERR_EXEC={stats['par_statut']['ERREUR_EXECUTION_TRAME']}",
                flush=True,
            )
            last_flush = now

    elapsed = time.perf_counter() - t_start
    _ecrire_rapport(stats, elapsed, out_json, out_md)
    print(f"[SONDE FINIE] {stats['total']} questions en {elapsed:.1f} s -> {out_md}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
