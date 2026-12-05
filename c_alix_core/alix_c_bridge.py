#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Pont Python -> alix_core.dll (C99 pur, 0 token, 0 GPU).
Expose :
  - Cartouche #2 : `score_all_choices` (scoring direct + Adamic-Adar 9 shards)
  - Cartouche #3 : `score_deductive_qcm` (Champ Déductif C99 : 3 couches de
    propagation dirigée + convergence multi-sources + inhibition latérale +
    garde-fou numérique).
"""
from __future__ import annotations

import ctypes
import re
from pathlib import Path
from typing import List, Tuple

DLL_PATH = Path(r"C:\Alix\C_Alix_Core\alix_core.dll")

INTENT_GENERAL = 0
INTENT_CAUSAL = 1
INTENT_TAXONOMIC = 2
INTENT_FUNCTION = 3

_RE_CAUSAL = re.compile(r"\b(cause|causes|caused|leads to|result|results|produce|produces|because|effect|increase|decrease|happen|happens)\b", re.I)
_RE_TAXON = re.compile(r"\b(type of|kind of|example of|part of|composed of|consists of|belongs to|classified|category|organelle|structure)\b", re.I)
_RE_FUNC = re.compile(r"\b(function|used for|role of|purpose|responsible for|main job|helps to|allows)\b", re.I)
_RE_NUMERIC_CHOICE = re.compile(r"^\s*[\$\-\+]?\d[\d,\.\s/%eE\^\-\+\(\)\*\=x×πpi]*\s*$")


class AlixChoiceScoreC(ctypes.Structure):
    _fields_ = [
        ("direct_score", ctypes.c_float),
        ("adamic_adar", ctypes.c_float),
        ("contradiction", ctypes.c_float),
        ("total_score", ctypes.c_float),
        ("matched_shards", ctypes.c_int),
        ("shared_neighbors", ctypes.c_int),
    ]


class AlixDeductiveScoreC(ctypes.Structure):
    _fields_ = [
        ("field_energy", ctypes.c_float),
        ("convergence_mass", ctypes.c_float),
        ("backward_energy", ctypes.c_float),
        ("inhibition", ctypes.c_float),
        ("contrasted_score", ctypes.c_float),
        ("convergent_hits", ctypes.c_int),
        ("active_layers", ctypes.c_int),
    ]


VEC_BIN_PATH = Path(r"C:\Alix\C_Alix_Core\alix_ppmi_svd.bin")
INV_BIN_PATH = Path(r"C:\Alix\C_Alix_Core\alix_inv_v4.bin")


class AlixInvScoreC(ctypes.Structure):
    _fields_ = [
        ("cooc_ppmi", ctypes.c_float),
        ("contrasted_score", ctypes.c_float),
        ("shared_docs", ctypes.c_int),
    ]


class AlixVecScoreC(ctypes.Structure):
    _fields_ = [
        ("q_choice_cos", ctypes.c_float),
        ("best_sent_cos", ctypes.c_float),
        ("contrasted_score", ctypes.c_float),
        ("matched_words", ctypes.c_int),
    ]


class AlixPropScoreC(ctypes.Structure):
    _fields_ = [
        ("role_score", ctypes.c_float),
        ("def_bonus", ctypes.c_float),
        ("polarity_delta", ctypes.c_float),
        ("contrasted_score", ctypes.c_float),
        ("matched_sents", ctypes.c_int),
    ]


class AlixCartStats(ctypes.Structure):
    _fields_ = [
        ("total_nodes", ctypes.c_uint64),
        ("total_edges", ctypes.c_uint64),
        ("mapped_bytes", ctypes.c_uint64),
        ("shard_count", ctypes.c_uint32),
        ("mount_ms", ctypes.c_double),
    ]


def detect_intent(q_text: str) -> int:
    if _RE_CAUSAL.search(q_text):
        return INTENT_CAUSAL
    if _RE_FUNC.search(q_text):
        return INTENT_FUNCTION
    if _RE_TAXON.search(q_text):
        return INTENT_TAXONOMIC
    return INTENT_GENERAL


def is_mostly_numeric_choices(raw_choices: List[str]) -> bool:
    if not raw_choices:
        return False
    num_cnt = sum(1 for c in raw_choices if _RE_NUMERIC_CHOICE.match(c.strip()) or len(re.findall(r"[a-zA-Z]{3,}", c)) == 0)
    return num_cnt >= max(2, (len(raw_choices) + 1) // 2)


class AlixCCoreBridge:
    def __init__(self, brain_dir: str = r"C:\Alix\Cerveau_Alix_V4", dll_path: Path = DLL_PATH):
        self._lib = ctypes.CDLL(str(dll_path))
        self._lib.alix_engine_open.argtypes = [ctypes.c_char_p]
        self._lib.alix_engine_open.restype = ctypes.c_void_p

        self._lib.alix_engine_close.argtypes = [ctypes.c_void_p]
        self._lib.alix_engine_close.restype = None

        self._lib.alix_engine_score_choice.argtypes = [
            ctypes.c_void_p,
            ctypes.POINTER(ctypes.c_char_p),
            ctypes.c_int,
            ctypes.POINTER(ctypes.c_char_p),
            ctypes.c_int,
            ctypes.POINTER(AlixChoiceScoreC),
        ]
        self._lib.alix_engine_score_choice.restype = ctypes.c_int

        self._lib.alix_engine_deductive_qcm.argtypes = [
            ctypes.c_void_p,
            ctypes.POINTER(ctypes.c_char_p),
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.POINTER(ctypes.c_char_p),
            ctypes.POINTER(ctypes.c_int),
            ctypes.POINTER(ctypes.c_int),
            ctypes.POINTER(AlixDeductiveScoreC),
        ]
        self._lib.alix_engine_deductive_qcm.restype = ctypes.c_int

        self._lib.alix_engine_propositional_qcm.argtypes = [
            ctypes.c_char_p,
            ctypes.POINTER(ctypes.c_char_p),
            ctypes.c_int,
            ctypes.c_int,
            ctypes.POINTER(ctypes.c_char_p),
            ctypes.POINTER(ctypes.c_char_p),
            ctypes.c_int,
            ctypes.POINTER(AlixPropScoreC),
        ]
        self._lib.alix_engine_propositional_qcm.restype = ctypes.c_int

        self._lib.alix_vec_open.argtypes = [ctypes.c_char_p]
        self._lib.alix_vec_open.restype = ctypes.c_void_p
        self._lib.alix_vec_close.argtypes = [ctypes.c_void_p]
        self._lib.alix_vec_close.restype = None
        self._lib.alix_vec_score_qcm.argtypes = [
            ctypes.c_void_p,
            ctypes.c_char_p,
            ctypes.c_int,
            ctypes.POINTER(ctypes.c_char_p),
            ctypes.POINTER(ctypes.c_char_p),
            ctypes.c_int,
            ctypes.POINTER(AlixVecScoreC),
        ]
        self._lib.alix_vec_score_qcm.restype = ctypes.c_int

        self._vec_handle = None
        if VEC_BIN_PATH.exists():
            self._vec_handle = self._lib.alix_vec_open(str(VEC_BIN_PATH).encode("utf-8"))

        self._lib.alix_inv_open.argtypes = [ctypes.c_char_p]
        self._lib.alix_inv_open.restype = ctypes.c_void_p
        self._lib.alix_inv_close.argtypes = [ctypes.c_void_p]
        self._lib.alix_inv_close.restype = None
        self._lib.alix_inv_intersect.argtypes = [
            ctypes.c_void_p,
            ctypes.POINTER(ctypes.c_char_p),
            ctypes.c_int,
            ctypes.POINTER(ctypes.c_uint64),
            ctypes.c_int,
        ]
        self._lib.alix_inv_intersect.restype = ctypes.c_int
        self._lib.alix_inv_score_qcm.argtypes = [
            ctypes.c_void_p,
            ctypes.POINTER(ctypes.c_char_p),
            ctypes.c_int,
            ctypes.c_int,
            ctypes.POINTER(ctypes.c_char_p),
            ctypes.POINTER(ctypes.c_int),
            ctypes.POINTER(ctypes.c_int),
            ctypes.POINTER(AlixInvScoreC),
        ]
        self._lib.alix_inv_score_qcm.restype = ctypes.c_int

        self._inv_handle = None
        if INV_BIN_PATH.exists():
            self._inv_handle = self._lib.alix_inv_open(str(INV_BIN_PATH).encode("utf-8"))

        self._lib.alix_engine_stats.argtypes = [ctypes.c_void_p, ctypes.POINTER(AlixCartStats)]
        self._lib.alix_engine_stats.restype = ctypes.c_int

        self._handle = self._lib.alix_engine_open(brain_dir.encode("utf-8"))
        if not self._handle:
            raise RuntimeError(f"Échec montage alix_core.dll sur {brain_dir}")

    def stats(self) -> AlixCartStats:
        st = AlixCartStats()
        self._lib.alix_engine_stats(self._handle, ctypes.byref(st))
        return st

    def score_choice(self, q_terms: List[str], c_terms: List[str]) -> AlixChoiceScoreC:
        out = AlixChoiceScoreC()
        if not q_terms or not c_terms:
            return out
        qb = [t.encode("utf-8") for t in q_terms[:8] if t]
        cb = [t.encode("utf-8") for t in c_terms[:6] if t]
        if not qb or not cb:
            return out
        q_arr = (ctypes.c_char_p * len(qb))(*qb)
        c_arr = (ctypes.c_char_p * len(cb))(*cb)
        self._lib.alix_engine_score_choice(
            self._handle, q_arr, len(qb), c_arr, len(cb), ctypes.byref(out)
        )
        return out

    def score_all_choices(self, q_terms: List[str], c_lists: List[List[str]]) -> List[float]:
        return [float(self.score_choice(q_terms, cl).total_score) for cl in c_lists]

    def score_deductive_qcm(
        self,
        q_text: str,
        q_terms: List[str],
        c_lists: List[List[str]],
        raw_choices: List[str] | None = None,
    ) -> Tuple[List[float], List[AlixDeductiveScoreC]]:
        n = len(c_lists)
        zeros = [0.0] * n
        empty_res = [AlixDeductiveScoreC() for _ in range(n)]
        if n == 0 or not q_terms:
            return zeros, empty_res
        # Garde-fou numérique : ne pas polluer les choix purement numériques / stats
        if raw_choices and is_mostly_numeric_choices(raw_choices):
            return zeros, empty_res

        qb = [t.encode("utf-8") for t in q_terms[:10] if t]
        if not qb:
            return zeros, empty_res

        flat: List[bytes] = []
        offsets: List[int] = []
        counts: List[int] = []
        for cl in c_lists:
            offsets.append(len(flat))
            cb = [t.encode("utf-8") for t in cl[:6] if t]
            flat.extend(cb)
            counts.append(len(cb))

        if not flat:
            return zeros, empty_res

        q_arr = (ctypes.c_char_p * len(qb))(*qb)
        c_arr = (ctypes.c_char_p * len(flat))(*flat)
        off_arr = (ctypes.c_int * n)(*offsets)
        cnt_arr = (ctypes.c_int * n)(*counts)
        out_arr = (AlixDeductiveScoreC * n)()

        intent = detect_intent(q_text)
        self._lib.alix_engine_deductive_qcm(
            self._handle, q_arr, len(qb), intent, n, c_arr, off_arr, cnt_arr, out_arr
        )
        res_list = [out_arr[i] for i in range(n)]
        return [float(r.contrasted_score) for r in res_list], res_list

    def score_propositional_qcm(
        self,
        q_text: str,
        q_terms: List[str],
        choice_texts: List[str],
        evidence_sents: List[str],
    ) -> Tuple[List[float], List[AlixPropScoreC]]:
        n = len(choice_texts)
        zeros = [0.0] * n
        empty = [AlixPropScoreC() for _ in range(n)]
        if n == 0 or not evidence_sents:
            return zeros, empty
        if is_mostly_numeric_choices(choice_texts):
            return zeros, empty
        qb = [t.encode("utf-8", errors="ignore") for t in q_terms[:10] if t]
        cb = [c.encode("utf-8", errors="ignore") for c in choice_texts[:16]]
        sb = [s.encode("utf-8", errors="ignore") for s in evidence_sents[:64] if s]
        if not cb or not sb:
            return zeros, empty
        q_arr = (ctypes.c_char_p * len(qb))(*qb) if qb else None
        c_arr = (ctypes.c_char_p * len(cb))(*cb)
        s_arr = (ctypes.c_char_p * len(sb))(*sb)
        out_arr = (AlixPropScoreC * len(cb))()
        self._lib.alix_engine_propositional_qcm(
            q_text.encode("utf-8", errors="ignore"),
            q_arr,
            len(qb),
            len(cb),
            c_arr,
            s_arr,
            len(sb),
            out_arr,
        )
        res_list = [out_arr[i] for i in range(len(cb))]
        return [float(r.contrasted_score) for r in res_list], res_list

    def score_vec_avx2_qcm(
        self,
        q_text: str,
        choice_texts: List[str],
        evidence_sents: List[str] | None = None,
    ) -> Tuple[List[float], List[AlixVecScoreC]]:
        n = len(choice_texts)
        zeros = [0.0] * n
        empty = [AlixVecScoreC() for _ in range(n)]
        if not getattr(self, "_vec_handle", None) or n == 0:
            return zeros, empty
        if is_mostly_numeric_choices(choice_texts):
            return zeros, empty
        cb = [c.encode("utf-8", errors="ignore") for c in choice_texts[:16]]
        sb = [s.encode("utf-8", errors="ignore") for s in (evidence_sents or [])[:48] if s]
        c_arr = (ctypes.c_char_p * len(cb))(*cb)
        s_arr = (ctypes.c_char_p * len(sb))(*sb) if sb else None
        out_arr = (AlixVecScoreC * len(cb))()
        self._lib.alix_vec_score_qcm(
            self._vec_handle,
            q_text.encode("utf-8", errors="ignore"),
            len(cb),
            c_arr,
            s_arr,
            len(sb),
            out_arr,
        )
        res_list = [out_arr[i] for i in range(len(cb))]
        return [float(r.contrasted_score) for r in res_list], res_list

    def inv_search(self, terms: List[str], max_out: int = 16) -> List[int]:
        if not getattr(self, "_inv_handle", None) or not terms:
            return []
        tb = [t.encode("utf-8", errors="ignore") for t in terms[:8] if t]
        if not tb:
            return []
        t_arr = (ctypes.c_char_p * len(tb))(*tb)
        out = (ctypes.c_uint64 * max_out)()
        n = self._lib.alix_inv_intersect(self._inv_handle, t_arr, len(tb), out, max_out)
        return [int(out[i]) for i in range(n)]

    def score_inv_3m_qcm(
        self,
        q_terms: List[str],
        c_lists: List[List[str]],
        raw_choices: List[str] | None = None,
    ) -> Tuple[List[float], List[AlixInvScoreC]]:
        n = len(c_lists)
        zeros = [0.0] * n
        empty = [AlixInvScoreC() for _ in range(n)]
        if not getattr(self, "_inv_handle", None) or n == 0 or not q_terms:
            return zeros, empty
        if raw_choices and is_mostly_numeric_choices(raw_choices):
            return zeros, empty
        qb = [t.encode("utf-8", errors="ignore") for t in q_terms[:6] if t]
        if not qb:
            return zeros, empty
        flat, offsets, counts = [], [], []
        for cl in c_lists:
            offsets.append(len(flat))
            cb = [t.encode("utf-8", errors="ignore") for t in cl[:5] if t]
            flat.extend(cb)
            counts.append(len(cb))
        if not flat:
            return zeros, empty
        q_arr = (ctypes.c_char_p * len(qb))(*qb)
        c_arr = (ctypes.c_char_p * len(flat))(*flat)
        off_arr = (ctypes.c_int * n)(*offsets)
        cnt_arr = (ctypes.c_int * n)(*counts)
        out_arr = (AlixInvScoreC * n)()
        self._lib.alix_inv_score_qcm(
            self._inv_handle, q_arr, len(qb), n, c_arr, off_arr, cnt_arr, out_arr
        )
        res_list = [out_arr[i] for i in range(n)]
        return [float(r.contrasted_score) for r in res_list], res_list

    def close(self):
        if getattr(self, "_inv_handle", None):
            self._lib.alix_inv_close(self._inv_handle)
            self._inv_handle = None
        if getattr(self, "_vec_handle", None):
            self._lib.alix_vec_close(self._vec_handle)
            self._vec_handle = None
        if getattr(self, "_handle", None):
            self._lib.alix_engine_close(self._handle)
            self._handle = None


if __name__ == "__main__":
    import time
    b = AlixCCoreBridge()
    st = b.stats()
    print(f"C-Core DLL OK : {st.shard_count} shards | {st.total_nodes:,} nœuds | {st.total_edges:,} arêtes | mount={st.mount_ms:.2f} ms")
    q = "Which organelle in plant cells uses sunlight to produce glucose?"
    q_terms = ["organelle", "plant", "cell", "sunlight", "glucose"]
    choices = ["chloroplast", "mitochondria", "ribosome", "nucleus"]
    t0 = time.perf_counter()
    scores, details = b.score_deductive_qcm(q, q_terms, [[c] for c in choices], choices)
    dt_ms = (time.perf_counter() - t0) * 1000.0
    print(f"Champ Deductif C99 ({dt_ms:.2f} ms) :")
    for ch, sc, d in zip(choices, scores, details):
        print(f"  {ch:14s} -> contrasted={sc:+.3f} (fwd={d.field_energy:.3f}, conv={d.convergence_mass:.3f} [hits={d.convergent_hits}], back={d.backward_energy:.3f}, inhib={d.inhibition:.3f})")
    b.close()
