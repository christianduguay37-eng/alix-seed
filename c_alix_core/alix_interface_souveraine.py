#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
===============================================================================
  ALIX V11.2 — INTERFACE SOUVERAINE 0-LLM (`alix_interface_souveraine.py`)
===============================================================================
  Console Web locale (`http://127.0.0.1:8787`, 0 CDN externe, 0 LLM, 0 GPU) +
  mode REPL terminal (`--cli`) branchés directement sur les 10 Cartouches C99
  (`alix_core.dll` + `alix_think_csr.bin` + SQLite WAL `alix_curiosite.db`).

  Usages :
    python C:\Alix\C_Alix_Core\alix_interface_souveraine.py            # UI Web locale sur :8787
    python C:\Alix\C_Alix_Core\alix_interface_souveraine.py --port 8790
    python C:\Alix\C_Alix_Core\alix_interface_souveraine.py --cli      # Dialogue terminal pur
===============================================================================
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sqlite3
import subprocess
import sys
import threading
import time
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

CORE_DIR = pathlib.Path(r"C:\Alix\C_Alix_Core")
CERVEAU_DIR = pathlib.Path(r"C:\Alix\Cerveau_Alix_V4")
for _p in (str(CORE_DIR), str(CERVEAU_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import alix_boucle_zeros as abz
import alix_curiosite_db as cdb
import alix_demon_curiosite as dc
import alix_lucifer_sonde as lucifer
import alix_source_web as aweb
from alix_c_bridge import AlixCCoreBridge
from alix_synthese import synth_answer

_ENGINE_LOCK = threading.Lock()
_BRIDGE: AlixCCoreBridge | None = None


def _get_bridge() -> AlixCCoreBridge:
    global _BRIDGE
    if _BRIDGE is None:
        _BRIDGE = AlixCCoreBridge()
    return _BRIDGE


def _reload_bridge() -> AlixCCoreBridge:
    global _BRIDGE
    if _BRIDGE is not None:
        try:
            _BRIDGE.close()
        except Exception:
            pass
    _BRIDGE = AlixCCoreBridge()
    return _BRIDGE


def lookup_chain_provenances(chains: list[dict]) -> list[dict]:
    """Retrouve les provenances exactes (DOI/HAL/DOAJ/Wiki) dans SQLite WAL pour les arêtes apprises."""
    db_path = CORE_DIR / "alix_curiosite.db"
    if not db_path.exists() or not chains:
        return []
    toks = set()
    for c in chains[:8]:
        for k in ("src", "dst"):
            v = abz.norm_ascii(c.get(k, ""))
            if v:
                toks.add(v)
                toks.add(abz._norm_singular(v))
        mid = c.get("mid", "")
        if mid:
            for part in mid.split("->"):
                v = abz.norm_ascii(part)
                if v:
                    toks.add(v)
    if len(toks) < 2:
        return []
    tl = sorted(toks)
    ph = ",".join("?" for _ in tl)
    out = []
    try:
        conn = sqlite3.connect(str(db_path), timeout=5.0)
        rows = conn.execute(
            f"SELECT s, rel, d, cnt, prov, shard_id FROM edges WHERE s IN ({ph}) AND d IN ({ph}) AND prov != '' ORDER BY cnt DESC LIMIT 8",
            [*tl, *tl],
        ).fetchall()
        conn.close()
        for s, rel, d, cnt, prov, sid in rows:
            out.append({
                "edge": f"{s} --[{abz.REL_NAMES.get(int(rel), rel)}]--> {d}",
                "cnt": int(cnt),
                "shard_id": sid,
                "prov": prov[:220],
            })
    except Exception:
        pass
    return out


def answer_question(question: str) -> dict:
    with _ENGINE_LOCK:
        b = _get_bridge()
        r = b.think(question, auto_learn=False)
    provs = lookup_chain_provenances(r.get("chains") or [])
    r["provenances"] = provs
    r["lucifer"] = lucifer.analyze_thought_lucifer(question, r, provs)
    r["synthesis"] = synth_answer(question, r)
    return r


def learn_question_live(question: str, mode: str = "web") -> dict:
    """Apprentissage ciblé live V10.9 (SVO strict + Audit hors-Canari + Porte Horus Canari) sur 1 question."""
    t0 = time.perf_counter()
    with _ENGINE_LOCK:
        b = _get_bridge()
        before = b.think(question, auto_learn=False)
        before["synthesis"] = synth_answer(question, before)

        anchors = before.get("anchors") or []
        is_fr = bool(abz.FR_HINTS.search(abz.norm_ascii(question)))
        triples: Counter = Counter()
        provenance: dict[str, str] = {}

        if mode in ("web", "hybrid"):
            aweb.query_web_batch([(0, question, anchors, is_fr)], triples, provenance)
        if mode in ("local", "hybrid"):
            abz.query_parquet_batch([(0, anchors, is_fr)], triples, provenance)

        db = cdb.AlixCuriositeDB()
        try:
            new_triples: Counter = Counter()
            for (s, rel, d), cnt in triples.items():
                if cnt >= 2 and not db.edge_exists(f"{s}|{rel}|{d}"):
                    new_triples[(s, rel, d)] = cnt

            clean_triples, rejected = dc.audit_candidate_edges_off_canary(new_triples)
            n_staged = db.stage_edges(clean_triples, provenance, abz.REL_NAMES)

            flush_res = None
            if n_staged > 0:
                # Fermer le bridge avant reforge/flush pour ne verrouiller aucun shard
                global _BRIDGE
                if _BRIDGE is not None:
                    _BRIDGE.close()
                    _BRIDGE = None
                st = db.load_state_dict()
                flush_res = dc.flush_pending_to_shard(db, st, verbose=False)
                db.save_state_dict(st)
                b = _reload_bridge()
            after = b.think(question, auto_learn=False)
            provs = lookup_chain_provenances(after.get("chains") or [])
            after["provenances"] = provs
            after["lucifer"] = lucifer.analyze_thought_lucifer(question, after, provs)
            after["synthesis"] = synth_answer(question, after)
        finally:
            db.close()

    return {
        "elapsed_s": round(time.perf_counter() - t0, 2),
        "mode": mode,
        "staged_edges": n_staged,
        "off_canary_rejected": rejected,
        "flushed": bool(flush_res and flush_res.get("flushed")),
        "rolled_back": bool(flush_res and flush_res.get("rolled_back")),
        "shard_id": flush_res.get("shard_id") if flush_res else None,
        "before": before,
        "after": after,
    }


def get_system_status(sample_size: int = 8) -> dict:
    csr_p = CORE_DIR / "alix_think_csr.bin"
    db_p = CORE_DIR / "alix_curiosite.db"
    mf = json.loads((CERVEAU_DIR / "manifeste_cerveau_v4.json").read_text(encoding="utf-8"))
    db = cdb.AlixCuriositeDB()
    try:
        st = db.load_state_dict()
        comm = db.count_committed_edges()
        pend = db.count_pending_edges()
        seen = db.count_seen()
        f_unexp, f_tot = db.count_frontier()
        qa = db.quality_audit(sample_size=sample_size, rel_names=abz.REL_NAMES)
    finally:
        db.close()
    return {
        "version": "Alix V11.2 Souveraine (0 LLM, 0 GPU, C99 10 Cartouches)",
        "csr_mb": round(csr_p.stat().st_size / (1024 * 1024), 2) if csr_p.exists() else 0.0,
        "db_mb": round(db_p.stat().st_size / (1024 * 1024), 2) if db_p.exists() else 0.0,
        "active_shards": len([s for s in mf["shards"] if int(s["shard_id"]) != 99]),
        "total_nodes_shards": mf.get("total_nodes", 0),
        "total_edges_shards": mf.get("total_edges", 0),
        "sqlite_committed": comm,
        "sqlite_pending": pend,
        "sqlite_seen_unique": seen,
        "frontier_unexplored": f_unexp,
        "frontier_total": f_tot,
        "cycles": st.get("cycle_count", 0),
        "rollbacks": st.get("total_rollbacks", 0),
        "quality_audit": qa,
    }


INDEX_HTML = r"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Alix V11.2 — Console Souveraine 0-LLM</title>
<style>
  :root {
    --bg: #0b0f17; --panel: #131a26; --panel2: #192233; --border: #263248;
    --text: #e6edf7; --muted: #93a4bd; --accent: #4cc9f0; --ok: #2dd4bf;
    --warn: #fbbf24; --err: #f87171; --purple: #a78bfa;
  }
  * { box-sizing: border-box; }
  body { margin: 0; font-family: system-ui, -apple-system, Segoe UI, sans-serif; background: var(--bg); color: var(--text); line-height: 1.5; }
  header { padding: 16px 24px; border-bottom: 1px solid var(--border); background: #0e1420; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px; }
  .brand { font-size: 1.15rem; font-weight: 700; letter-spacing: 0.3px; }
  .brand span { color: var(--accent); }
  .pills { display: flex; gap: 8px; flex-wrap: wrap; font-size: 0.8rem; }
  .pill { background: var(--panel2); border: 1px solid var(--border); padding: 4px 10px; border-radius: 999px; color: var(--muted); }
  .pill strong { color: var(--text); }
  main { max-width: 1120px; margin: 24px auto; padding: 0 20px 60px; display: grid; grid-template-columns: 1fr 330px; gap: 20px; }
  @media (max-width: 900px) { main { grid-template-columns: 1fr; } }
  .card { background: var(--panel); border: 1px solid var(--border); border-radius: 12px; padding: 18px; margin-bottom: 16px; }
  .ask-row { display: flex; gap: 10px; }
  input[type=text] { flex: 1; background: #0c121c; border: 1px solid var(--border); color: var(--text); padding: 12px 14px; border-radius: 9px; font-size: 1rem; outline: none; }
  input[type=text]:focus { border-color: var(--accent); }
  button { background: var(--accent); color: #06121b; border: none; padding: 10px 16px; border-radius: 9px; font-weight: 700; cursor: pointer; font-size: 0.92rem; }
  button:hover { filter: brightness(1.08); }
  button.sec { background: var(--panel2); color: var(--text); border: 1px solid var(--border); font-weight: 600; }
  button.learn { background: var(--purple); color: #0b0718; }
  button:disabled { opacity: 0.5; cursor: wait; }
  .examples { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 10px; }
  .ex-btn { background: var(--panel2); color: var(--muted); border: 1px solid var(--border); padding: 5px 10px; border-radius: 7px; font-size: 0.78rem; font-weight: 500; cursor: pointer; }
  .ex-btn:hover { color: var(--text); border-color: var(--accent); }
  .badge { display: inline-block; padding: 3px 10px; border-radius: 6px; font-size: 0.8rem; font-weight: 700; margin-right: 8px; }
  .b-VERDICT { background: rgba(45,212,191,.16); color: var(--ok); border: 1px solid rgba(45,212,191,.4); }
  .b-HYPOTHESE { background: rgba(251,191,36,.15); color: var(--warn); border: 1px solid rgba(251,191,36,.4); }
  .b-ABSTENTION { background: rgba(248,113,113,.15); color: var(--err); border: 1px solid rgba(248,113,113,.4); }
  .b-REFUTE { background: rgba(248,113,113,.22); color: #fca5a5; border: 1px solid var(--err); }
  .meta-line { font-size: 0.84rem; color: var(--muted); margin: 8px 0 12px; display: flex; flex-wrap: wrap; gap: 12px; }
  .synth { white-space: pre-wrap; background: #0d1421; border-left: 3px solid var(--accent); padding: 12px 14px; border-radius: 6px; font-size: 0.94rem; }
  .sec-title { font-size: 0.82rem; text-transform: uppercase; letter-spacing: 0.8px; color: var(--muted); margin: 16px 0 8px; font-weight: 700; }
  .chain { background: #0e1523; border: 1px solid var(--border); padding: 8px 11px; border-radius: 8px; margin-bottom: 6px; font-family: ui-monospace, Consolas, monospace; font-size: 0.83rem; display: flex; justify-content: space-between; gap: 8px; flex-wrap: wrap; }
  .atom { color: var(--accent); font-weight: 700; }
  .score { color: var(--ok); }
  .quant-box { background: rgba(251,191,36,.08); border: 1px solid rgba(251,191,36,.35); border-radius: 8px; padding: 10px 12px; margin-top: 10px; font-size: 0.88rem; }
  .quant-box.refute { background: rgba(248,113,113,.12); border-color: var(--err); }
  .prov-item { font-size: 0.8rem; color: var(--muted); border-bottom: 1px solid #1d2739; padding: 6px 0; word-break: break-word; }
  .prov-item code { color: var(--text); }
  .stat-row { display: flex; justify-content: space-between; font-size: 0.85rem; padding: 5px 0; border-bottom: 1px solid #1b2436; }
  .stat-row span:first-child { color: var(--muted); }
  .rand-edge { font-size: 0.78rem; padding: 6px 0; border-bottom: 1px solid #1b2436; }
  .rand-edge .e { font-family: ui-monospace, Consolas, monospace; color: var(--accent); }
  .rand-edge .p { color: var(--muted); display: block; margin-top: 2px; }
</style>
</head>
<body>
<header>
  <div class="brand">ALIX <span>V11.2</span> — Console Souveraine 0-LLM · C99 10 Cartouches</div>
  <div class="pills" id="top-pills">
    <span class="pill">Chargement état…</span>
  </div>
</header>
<main>
  <section>
    <div class="card">
      <div class="ask-row">
        <input id="q-input" type="text" placeholder="Pose une question en français ou en anglais (0 LLM, 100% C99 local)..." />
        <button id="btn-ask">Penser</button>
        <button id="btn-learn" class="learn" title="Chercher sur les 16 APIs scientifiques HTTP 200 (SVO strict) et apprendre en direct">Apprendre Live</button>
      </div>
      <div class="examples">
        <button class="ex-btn" data-q="Pourquoi la hausse des taux d'intérêt freine-t-elle l'investissement et le crédit?">Taux &amp; Crédit (FR↔EN)</button>
        <button class="ex-btn" data-q="How does pH measure acidity and hydrogen ion concentration?">Chimie pH (2-lettres)</button>
        <button class="ex-btn" data-q="Why does increasing resistance increase electrical current at constant voltage?">Fausse prémisse Ohm</button>
        <button class="ex-btn" data-q="Should modern AI rely on Transformers or State Space Models like Mamba and Neuro-Symbolic verification?">Pluralisme Laudan IA</button>
        <button class="ex-btn" data-q="Why did Zorblax-999 teleport the quantum flamingo to Mars?">Test Absurde (G8)</button>
        <button class="ex-btn" data-q="Does dark matter in LCDM or modified gravity like MOND and String Theory explain cosmic structure?">Sonde LUCIFER Cosmologie</button>
      </div>
    </div>

    <div id="result-area"></div>
  </section>

  <aside>
    <div class="card">
      <div class="sec-title" style="margin-top:0">État du Cerveau C99</div>
      <div id="sys-stats">Chargement…</div>
    </div>
    <div class="card">
      <div style="display:flex;justify-content:space-between;align-items:center">
        <div class="sec-title" style="margin:0">Audit Qualité Aléatoire</div>
        <button id="btn-audit" class="sec" style="padding:4px 9px;font-size:.76rem">Retirer au hasard</button>
      </div>
      <div id="qa-box" style="margin-top:10px;font-size:.82rem;color:var(--muted)">Chargement…</div>
    </div>
  </aside>
</main>
<script>
const $ = id => document.getElementById(id);
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));

async function loadStatus() {
  const res = await fetch('/api/status');
  const d = await res.json();
  $('top-pills').innerHTML = `
    <span class="pill">CSR <strong>${d.csr_mb} Mo</strong></span>
    <span class="pill">Arêtes apprises <strong>${d.sqlite_committed}</strong></span>
    <span class="pill">Questions uniques <strong>${d.sqlite_seen_unique}</strong></span>
    <span class="pill">Rollbacks <strong>${d.rollbacks}</strong></span>
  `;
  $('sys-stats').innerHTML = `
    <div class="stat-row"><span>Shards actifs</span><strong>${d.active_shards}</strong></div>
    <div class="stat-row"><span>Noeuds (shards)</span><strong>${d.total_nodes_shards.toLocaleString()}</strong></div>
    <div class="stat-row"><span>Arêtes (shards)</span><strong>${d.total_edges_shards.toLocaleString()}</strong></div>
    <div class="stat-row"><span>SQLite WAL</span><strong>${d.db_mb} Mo (${d.sqlite_committed} commitées)</strong></div>
    <div class="stat-row"><span>Frontière curiosité</span><strong>${d.frontier_unexplored} / ${d.frontier_total}</strong></div>
  `;
  const qa = d.quality_audit || {};
  const rels = Object.entries(qa.rel_pct || {}).map(([k,v]) => `<strong>${k}</strong> ${v}%`).join(' · ');
  let html = `<div style="margin-bottom:8px">${rels || 'Aucune arête'}<br>Symétrie : <strong>${qa.symmetry_pct ?? 0}%</strong></div>`;
  for (const s of (qa.random_sample || []).slice(0, 6)) {
    html += `<div class="rand-edge"><span class="e">${esc(s.edge)}</span> (×${s.cnt})<span class="p">${esc(s.prov.slice(0,95))}</span></div>`;
  }
  $('qa-box').innerHTML = html;
}

function renderResult(q, r, learnInfo) {
  const ql = r.quant_law || {};
  const isRefute = ql.matched && ql.consistency === 'REFUTE_SIGN';
  let badge = `<span class="badge b-${esc(r.verdict)}">${esc(r.verdict)}</span>`;
  if (isRefute) badge += `<span class="badge b-REFUTE">PRÉMISSE RÉFUTÉE (${esc(ql.law_id)})</span>`;
  if (r.zero_kind && r.zero_kind !== 'NONE') badge += `<span class="badge" style="background:#1e293b;color:#cbd5e1">${esc(r.zero_kind)}</span>`;

  let html = `<div class="card">`;
  if (learnInfo) {
    html += `<div style="margin-bottom:10px;padding:8px 12px;border-radius:8px;background:rgba(167,139,250,.14);border:1px solid rgba(167,139,250,.4);font-size:.86rem">
      <strong>Apprentissage Live (${learnInfo.elapsed_s}s) :</strong> +${learnInfo.staged_edges} arête(s) SVO strict ·
      ${learnInfo.rolled_back ? 'ROLLBACK Canari' : (learnInfo.flushed ? 'Gravé dans shard_' + learnInfo.shard_id : 'Aucune nouvelle arête requise')} ·
      Verdict <strong>${esc(learnInfo.before.verdict)} (${learnInfo.before.confidence.toFixed(2)})</strong> ➔
      <strong>${esc(r.verdict)} (${r.confidence.toFixed(2)})</strong>
    </div>`;
  }
  html += `<div style="font-weight:700;margin-bottom:8px">${esc(q)}</div>`;
  html += `<div>${badge}</div>`;
  html += `<div class="meta-line">
    <span>Confiance Noisy-OR : <strong>${(r.confidence || 0).toFixed(3)}</strong></span>
    <span>Latence C99 : <strong>${(r.elapsed_ms || 0).toFixed(2)} ms</strong></span>
    <span>Chemins disjoints : <strong>${r.disjoint_paths || 0}</strong></span>
    <span>Intention : <strong>${esc(r.intent)}</strong> (${esc(r.scale)})</span>
    <span>Ancres : <strong>${r.anchors_found}/${(r.anchors||[]).length}</strong> [${esc((r.anchors||[]).join(', '))}]</span>
  </div>`;
  html += `<div class="synth">${esc(r.synthesis)}</div>`;

  if (ql.matched) {
    html += `<div class="quant-box ${isRefute ? 'refute' : ''}">
      <strong>Cartouche #10 — ${esc(ql.law_name)}</strong> (${esc(ql.consistency)})<br>
      Formule : <code>${esc(ql.formula)}</code> · Preuve : <code>${esc(ql.proof)}</code> (${esc(ql.ceteris_paribus)})
    </div>`;
  }

  const chains = r.chains || [];
  if (chains.length) {
    html += `<div class="sec-title">Chaînes Algébriques Prouvées (${chains.length})</div>`;
    for (const c of chains) {
      const midPart = c.hops === 1
        ? `—[<span class="atom">${esc(c.rel1)}</span>]→`
        : `—[<span class="atom">${esc(c.rel1)}</span>]→ <strong>${esc(c.mid)}</strong> —[<span class="atom">${esc(c.rel2)}</span>]→`;
      html += `<div class="chain">
        <span>${esc(c.src)} ${midPart} ${esc(c.dst)}</span>
        <span class="score">${c.hops}h · ${esc(c.composed)} · ${c.score.toFixed(3)}${c.cross_shard ? ' · X-SHARD' : ''}</span>
      </div>`;
    }
  }

  const pl = r.plural || {};
  if (pl.is_pluralist) {
    html += `<div class="sec-title">Arbitrage Pluraliste Laudan — ${esc(pl.arena)}</div>`;
    for (const e of (pl.entries || [])) {
      html += `<div class="chain"><span><strong>${esc(e.frame)}</strong> [${esc(e.seat)}]</span><span>stance=${e.stance > 0 ? '+1' : (e.stance < 0 ? '-1' : '0')} · conf=${e.confidence.toFixed(2)}</span></div>`;
    }
  }

  const luc = r.lucifer || {};
  if (luc.epistemic_layer) {
    let dHtml = '';
    for (const s of (luc.node_d_signals || [])) {
      dHtml += `<div style="margin-top:4px;color:var(--warn)">⚠ <strong>${esc(s.code)}</strong> : ${esc(s.label)} [${esc((s.markers||[]).join(', '))}]</div>`;
    }
    let pHtml = '';
    for (const pq of (luc.probe_questions || [])) {
      pHtml += `<div style="margin-top:4px;color:var(--muted)">↳ ${esc(pq)}</div>`;
    }
    html += `<div class="quant-box" style="background:rgba(167,139,250,.10);border-color:rgba(167,139,250,.45)">
      <strong>🕯️ Sonde LUCIFER × Nœud D — ${esc(luc.epistemic_layer)}</strong> (Censure thématique : OFF)<br>
      <span>${esc(luc.layer_note)}</span>${dHtml}${pHtml}
    </div>`;
  }

  const provs = r.provenances || [];
  if (provs.length) {
    html += `<div class="sec-title">Provenances Web / Cathédrale (SQLite WAL)</div>`;
    for (const p of provs) {
      html += `<div class="prov-item"><code>${esc(p.edge)}</code> (×${p.cnt}, s${p.shard_id}) — ${esc(p.prov)}</div>`;
    }
  }

  html += `</div>`;
  $('result-area').innerHTML = html;
}

async function doAsk() {
  const q = $('q-input').value.trim();
  if (!q) return;
  $('btn-ask').disabled = true;
  try {
    const res = await fetch('/api/think', {
      method: 'POST', headers: {'Content-Type':'application/json'},
      body: JSON.stringify({question: q}),
    });
    const r = await res.json();
    renderResult(q, r, null);
  } finally { $('btn-ask').disabled = false; }
}

async function doLearn() {
  const q = $('q-input').value.trim();
  if (!q) return;
  $('btn-learn').disabled = true; $('btn-ask').disabled = true;
  $('btn-learn').textContent = 'Apprentissage SVO…';
  try {
    const res = await fetch('/api/learn', {
      method: 'POST', headers: {'Content-Type':'application/json'},
      body: JSON.stringify({question: q, mode: 'web'}),
    });
    const d = await res.json();
    renderResult(q, d.after, d);
    loadStatus();
  } finally {
    $('btn-learn').disabled = false; $('btn-ask').disabled = false;
    $('btn-learn').textContent = 'Apprendre Live';
  }
}

$('btn-ask').onclick = doAsk;
$('btn-learn').onclick = doLearn;
$('btn-audit').onclick = loadStatus;
$('q-input').addEventListener('keydown', e => { if (e.key === 'Enter') doAsk(); });
document.querySelectorAll('.ex-btn').forEach(b => b.onclick = () => { $('q-input').value = b.dataset.q; doAsk(); });
loadStatus();
</script>
</body>
</html>
"""


class SovereignHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        return  # console propre

    def _send_json(self, obj: dict, code: int = 200):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            body = INDEX_HTML.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif self.path.startswith("/api/status"):
            self._send_json(get_system_status())
        else:
            self._send_json({"error": "not_found"}, 404)

    def do_POST(self):
        n = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(n).decode("utf-8", errors="replace") if n > 0 else "{}"
        try:
            payload = json.loads(raw)
        except Exception:
            self._send_json({"error": "invalid_json"}, 400)
            return

        if self.path == "/api/think":
            q = (payload.get("question") or "").strip()
            if not q:
                self._send_json({"error": "empty_question"}, 400)
                return
            self._send_json(answer_question(q))
        elif self.path == "/api/learn":
            q = (payload.get("question") or "").strip()
            mode = payload.get("mode", "web")
            if not q:
                self._send_json({"error": "empty_question"}, 400)
                return
            self._send_json(learn_question_live(q, mode=mode))
        else:
            self._send_json({"error": "not_found"}, 404)


def run_cli():
    print("=" * 84)
    print("ALIX V11.2 — CONSOLE SOUVERAINE 0-LLM (C99 10 CARTOUCHES) — Tape 'quit' ou '!learn <q>'")
    print("=" * 84)
    _get_bridge()
    while True:
        try:
            q = input("\nAlix> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not q or q.lower() in ("quit", "exit", "q"):
            break
        if q.startswith("!learn "):
            res = learn_question_live(q[7:].strip(), mode="web")
            print(f"[LIVE +{res['staged_edges']} ar, {res['elapsed_s']}s] {res['before']['verdict']} -> {res['after']['verdict']}")
            print(res["after"]["synthesis"])
        else:
            r = answer_question(q)
            print(r["synthesis"])
            for c in (r.get("chains") or [])[:3]:
                m = f" --[{c['rel1']}]--> {c['mid']} --[{c['rel2']}]--> " if c["hops"] > 1 else f" --[{c['rel1']}]--> "
                print(f"   [{c['hops']}h {c['score']:.2f}] {c['src']}{m}{c['dst']}")


def main():
    ap = argparse.ArgumentParser(description="Interface Souveraine Alix V11.2 (0 LLM, 0 GPU, C99 pur)")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8787)
    ap.add_argument("--cli", action="store_true", help="Mode terminal interactif pur")
    ap.add_argument("--self-test", action="store_true", help="Smoke test HTTP complet (/ + /api/status + /api/think) et quitte")
    args = ap.parse_args()

    if args.cli:
        run_cli()
        return

    _get_bridge()  # pré-monter alix_core.dll + CSR en mmap dès le démarrage
    srv = ThreadingHTTPServer((args.host, args.port), SovereignHandler)

    if args.self_test:
        import urllib.request
        th = threading.Thread(target=srv.serve_forever, daemon=True)
        th.start()
        base = f"http://{args.host}:{args.port}"
        try:
            html_sz = len(urllib.request.urlopen(base + "/").read())
            st = json.loads(urllib.request.urlopen(base + "/api/status").read())
            samples = [
                "Pourquoi la hausse des taux d'intérêt freine-t-elle l'investissement et le crédit?",
                "How does pH measure acidity and hydrogen ion concentration?",
                "Why does increasing resistance increase electrical current at constant voltage?",
                "Why did Zorblax-999 teleport the quantum flamingo to Mars?",
                "Does dark matter in LCDM or modified gravity like MOND and String Theory explain cosmic structure?",
            ]
            print(f"UI HTML : {html_sz:,d} octets | CSR={st['csr_mb']} Mo | SQLite={st['sqlite_committed']} ar")
            for q in samples:
                req = urllib.request.Request(
                    base + "/api/think",
                    data=json.dumps({"question": q}).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                )
                r = json.loads(urllib.request.urlopen(req).read())
                ql = r.get("quant_law") or {}
                qtag = f" [QUANT:{ql.get('law_id')} {ql.get('consistency')}]" if ql.get("matched") else ""
                print(f"  [{r['verdict']:<10} {r['confidence']:.2f} {r['elapsed_ms']:.2f}ms]{qtag} {q[:62]}")
                print(f"     -> {r['synthesis'].splitlines()[0][:100]}")
            print("SELF-TEST INTERFACE SOUVERAINE V11.2 : PASS !")
        finally:
            srv.shutdown()
            if _BRIDGE is not None:
                _BRIDGE.close()
        return

    print(f"Alix V11.2 Console Souveraine active sur http://{args.host}:{args.port} (0 LLM, 0 GPU, Ctrl+C pour arrêter)")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
        if _BRIDGE is not None:
            _BRIDGE.close()


if __name__ == "__main__":
    main()
