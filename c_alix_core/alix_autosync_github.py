#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
alix_autosync_github.py — Auto-push GitHub toutes les 30 minutes (0 token, 0 GPU).
Sauvegarde automatiquement l'etat et le journal de la Double Boucle Universelle
dans https://github.com/christianduguay37-eng/alix-seed.git (branche main).
Arret propre : creer le fichier C:\\Alix\\Cerveau_Alix_V4\\STOP_AUTOSYNC_GITHUB
"""
from __future__ import annotations

import argparse
import ctypes
import json
import shutil
import subprocess
import time
from datetime import datetime
from pathlib import Path

REPO_DIR = Path(r"C:\Alix\Cerveau_Alix_V4")
STATE_FILE = REPO_DIR / "etat_double_boucle_maths.json"
JOURNAL_SRC = Path(r"C:\Alix\SAUVEGARDE_ALIX\Cerveau Alix\Journal_Double_Boucle_Maths_Alix.md")
JOURNAL_DIR_SRC = Path(r"C:\Alix\SAUVEGARDE_ALIX\Cerveau Alix\Journaux_Double_Boucle")
JOURNAL_DST = REPO_DIR / "journal_double_boucle_maths.md"
JOURNAL_DIR_DST = REPO_DIR / "journaux_double_boucle"
STOP_FILE = REPO_DIR / "STOP_AUTOSYNC_GITHUB"


def acquire_singleton():
    k32 = ctypes.windll.kernel32
    h = k32.CreateMutexW(None, False, "Global\\AlixAutoSyncGitHubSingleton")
    if k32.GetLastError() == 183:  # ERROR_ALREADY_EXISTS
        k32.CloseHandle(h)
        return None
    return h


def run_git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args],
        cwd=str(REPO_DIR),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
    )


def sync_once() -> None:
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    if JOURNAL_SRC.exists():
        shutil.copy2(JOURNAL_SRC, JOURNAL_DST)

    to_add = []
    if STATE_FILE.exists():
        to_add.append("etat_double_boucle_maths.json")
    if JOURNAL_DST.exists():
        to_add.append("journal_double_boucle_maths.md")
    if JOURNAL_DIR_SRC.exists():
        JOURNAL_DIR_DST.mkdir(parents=True, exist_ok=True)
        for jf in JOURNAL_DIR_SRC.glob("Journal_Double_Boucle_*.md"):
            # Ne jamais pousser un fichier > 80 Mo par securite GitHub
            if jf.stat().st_size < 80 * 1024 * 1024:
                shutil.copy2(jf, JOURNAL_DIR_DST / jf.name)
        to_add.append("journaux_double_boucle")

    if not to_add:
        print(f"[{now}] Rien a synchroniser.", flush=True)
        return

    run_git("add", *to_add)
    diff = run_git("diff", "--cached", "--quiet")
    if diff.returncode == 0:
        print(f"[{now}] Aucun changement depuis le dernier push.", flush=True)
        return

    total = "?"
    nb_fam = "?"
    try:
        st = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        total = f"{st.get('total_prouves', 0):,}"
        nb_fam = str(len(st.get("par_famille", {})))
    except Exception:
        pass

    msg = f"Auto-sync Double Boucle: #{total} preuves verifiees ({nb_fam} familles)"
    c = run_git("commit", "-m", msg)
    if c.returncode != 0:
        print(f"[{now}] Commit ignore/erreur: {c.stderr.strip() or c.stdout.strip()}", flush=True)
        return

    p = run_git("push", "origin", "main")
    if p.returncode == 0:
        h = run_git("rev-parse", "--short", "HEAD").stdout.strip()
        print(f"[{now}] PUSH OK ({h}) -> {msg}", flush=True)
    else:
        print(f"[{now}] PUSH ERREUR: {p.stderr.strip()}", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser(description="Auto-sync GitHub Alix toutes les 30 minutes")
    ap.add_argument("--interval", type=int, default=1800, help="Intervalle en secondes (defaut: 1800 = 30 min)")
    ap.add_argument("--once", action="store_true", help="Faire un seul push puis quitter")
    args = ap.parse_args()

    if args.once:
        sync_once()
        return

    mutex = acquire_singleton()
    if mutex is None:
        print("[Singleton] alix_autosync_github tourne deja. Sortie.", flush=True)
        return

    print(f"======================================================================", flush=True)
    print(f"  ALIX AUTO-SYNC GITHUB (intervalle = {args.interval // 60} min | 0 token)", flush=True)
    print(f"  Depot : {REPO_DIR} -> origin/main", flush=True)
    print(f"======================================================================", flush=True)

    while True:
        if STOP_FILE.exists():
            print("[STOP] Fichier STOP_AUTOSYNC_GITHUB detecte. Arret propre.", flush=True)
            break
        try:
            sync_once()
        except Exception as e:
            print(f"[ERREUR] {e}", flush=True)
        # Dormir par tranches de 10s pour reagir vite a STOP_AUTOSYNC_GITHUB
        slept = 0
        while slept < args.interval:
            if STOP_FILE.exists():
                break
            step = min(10, args.interval - slept)
            time.sleep(step)
            slept += step


if __name__ == "__main__":
    main()
