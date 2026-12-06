#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PASSE P1 (Lecture seule — 0 écriture) sur les 9 shards KSILSHD4 (AlixCerveauV4) :
  - Histogramme exact de `rel` (1..12) et part composable réelle
  - Percentiles de `degree` (seuil exact G6 HUB)
  - Distribution de `edge.hops`, `edge.flags`, `edge.weight` par shard (`src_id`)
  - Confirmation de la sentinelle `first_edge` / `next_edge` (-1)
"""
from __future__ import annotations

import pathlib
import struct
from collections import Counter
import numpy as np

BRAIN_DIR = pathlib.Path(r"C:\Alix\Cerveau_Alix_V4")
REL_NAMES = {
    1: "IMPLIQUE", 2: "EGAL_A", 3: "CAUSE", 4: "CONTREDIT",
    5: "IS_A", 6: "PART_OF", 7: "USED_FOR", 8: "RELATED_TO",
    9: "WIKILINK", 10: "CODE_LINK", 11: "IN_DOMAIN", 12: "HAS_TAG",
}

NOD_DT = np.dtype([
    ("first_edge", "<i4"), ("degree", "<u4"), ("flags", "u1"),
    ("pad0", "u1", 3), ("simhash", "<u8"), ("nh", "<u8"), ("pad1", "u1", 4),
])
EDG_DT = np.dtype([
    ("uid", "<u8"), ("src", "<i4"), ("nxt", "<i4"), ("dst", "<u8"),
    ("rel", "u1"), ("flags", "u1"), ("hops", "<u2"), ("weight", "<f4"),
    ("pad", "u1", 4), ("hits", "<u4"),
])


def main():
    rel_tot = Counter()
    hops_tot = Counter()
    flags_tot = Counter()
    all_degs = []
    total_nodes = total_edges = 0
    fe_min_g = 0
    ne_min_g = 0

    for p in sorted(BRAIN_DIR.glob("shard_*.bin")):
        data = p.read_bytes()
        magic, sid, sflags, ncap, ecap, ncnt, ecnt, htcap = struct.unpack_from("<8sHHIIIII", data, 0)
        if magic != b"KSILSHD4":
            continue
        total_nodes += ncnt
        total_edges += ecnt

        nodes = np.frombuffer(data, dtype=NOD_DT, count=ncnt, offset=64)
        degs = nodes["degree"]
        all_degs.append(degs)
        fe_min = int(nodes["first_edge"].min()) if ncnt else 0
        fe_min_g = min(fe_min_g, fe_min)

        edg_off = 64 + ncap * 32
        edges = np.frombuffer(data, dtype=EDG_DT, count=ecnt, offset=edg_off)
        ne_min = int(edges["nxt"].min()) if ecnt else 0
        ne_min_g = min(ne_min_g, ne_min)

        rc = Counter(edges["rel"].tolist())
        hc = Counter(edges["hops"].tolist())
        fc = Counter(edges["flags"].tolist())
        rel_tot.update(rc)
        hops_tot.update(hc)
        flags_tot.update(fc)

        w = edges["weight"]
        w_min, w_med, w_max = (float(w.min()), float(np.median(w)), float(w.max())) if ecnt else (0.0, 0.0, 0.0)
        comp_cnt = sum(rc[k] for k in (1, 2, 3, 5, 6))
        print(
            f"shard_{sid:02d} ({p.stem:26s}) | N={ncnt:9,d} E={ecnt:9,d} | "
            f"comp={comp_cnt:7,d} ({100*comp_cnt/max(1,ecnt):5.1f}%) | rel4={rc[4]:6,d} | "
            f"w=[{w_min:.2f}, {w_med:.2f}, {w_max:.2f}] | fe_min={fe_min} ne_min={ne_min}"
        )

    degs_all = np.concatenate(all_degs)
    nz = degs_all[degs_all > 0]
    print(f"\nTOTAL : N={total_nodes:,d} | E={total_edges:,d} | nodes(deg>0)={len(nz):,d}")
    print(f"SENTINELLES : first_edge.min={fe_min_g} | next_edge.min={ne_min_g}")
    print("DEGREE percentiles (tous noeuds) :", {p: int(np.percentile(degs_all, p)) for p in [50, 90, 95, 99, 99.5, 99.9, 99.99]})
    print("DEGREE percentiles (deg > 0)     :", {p: int(np.percentile(nz, p)) for p in [50, 90, 95, 99, 99.5, 99.9, 99.99]})
    print(f"MAX degree : {int(degs_all.max()):,d}")

    print("\nHISTOGRAMME REL (9,24M aretes) :")
    comp_sum = 0
    for k in sorted(rel_tot):
        v = rel_tot[k]
        tag = "COMPOSABLE" if k in (1, 2, 3, 5, 6) else ("A_DETYPER" if k == 4 else ("TELEOLOGIQUE" if k == 7 else "CORRELE/ABSORBANT"))
        if k in (1, 2, 3, 5, 6):
            comp_sum += v
        print(f"  rel={k:2d} ({REL_NAMES.get(k, '?'):10s}) : {v:9,d} ({100*v/total_edges:5.2f}%)  [{tag}]")
    print(f"PART COMPOSABLE PURE (1,2,3,5,6) : {comp_sum:,d} / {total_edges:,d} ({100*comp_sum/total_edges:.2f}%)")
    print("HISTOGRAMME edge.hops  :", dict(hops_tot.most_common(12)))
    print("HISTOGRAMME edge.flags :", dict(flags_tot.most_common(12)))


if __name__ == "__main__":
    main()
