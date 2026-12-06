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
P64_BIN_PATH = Path(r"C:\Alix\C_Alix_Core\alix_paths64.bin")
SL64_BIN_PATH = Path(r"C:\Alix\C_Alix_Core\alix_semlex64.bin")
CSR_BIN_PATH = Path(r"C:\Alix\C_Alix_Core\alix_think_csr.bin")
ZEROS_LOG_PATH = Path(r"C:\Alix\C_Alix_Core\alix_zeros.bin")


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


class AlixMot128(ctypes.Structure):
    _fields_ = [
        ("syntax", ctypes.c_uint64),
        ("discourse", ctypes.c_uint64),
    ]


class AlixThoughtChainC(ctypes.Structure):
    _fields_ = [
        ("src_label", ctypes.c_char * 96),
        ("mid_label", ctypes.c_char * 96),
        ("dst_label", ctypes.c_char * 96),
        ("rel1_name", ctypes.c_char * 24),
        ("rel2_name", ctypes.c_char * 24),
        ("composed_atom", ctypes.c_char * 24),
        ("hops", ctypes.c_int),
        ("contradicted", ctypes.c_int),
        ("cross_shard", ctypes.c_int),
        ("score", ctypes.c_float),
    ]


class AlixThoughtBridgeC(ctypes.Structure):
    _fields_ = [
        ("concept_label", ctypes.c_char * 96),
        ("anchor_hits", ctypes.c_int),
        ("energy", ctypes.c_float),
    ]


class AlixTensionC(ctypes.Structure):
    _fields_ = [
        ("term_a", ctypes.c_char * 64),
        ("term_b", ctypes.c_char * 64),
        ("kind", ctypes.c_char * 32),
    ]


class AlixThoughtReportC(ctypes.Structure):
    _fields_ = [
        ("verdict_code", ctypes.c_int),
        ("intent", ctypes.c_char * 32),
        ("scale", ctypes.c_char * 16),
        ("anchor_count", ctypes.c_int),
        ("anchors", (ctypes.c_char * 48) * 12),
        ("chain_count", ctypes.c_int),
        ("chains", AlixThoughtChainC * 8),
        ("bridge_count", ctypes.c_int),
        ("bridges", AlixThoughtBridgeC * 8),
        ("tension_count", ctypes.c_int),
        ("tensions", AlixTensionC * 6),
        ("inv_doc_hits", ctypes.c_int),
        ("inv_sample_labels", (ctypes.c_char * 128) * 4),
        ("inv_sample_count", ctypes.c_int),
        ("disjoint_paths", ctypes.c_int),
        ("cross_shard_ok", ctypes.c_int),
        ("blocked_table", ctypes.c_int),
        ("blocked_g6", ctypes.c_int),
        ("anchors_found", ctypes.c_int),
        ("zero_kind", ctypes.c_int),
        ("zero_name", ctypes.c_char * 24),
        ("zero_directive", ctypes.c_char * 72),
        ("zeros_logged", ctypes.c_int),
        ("taux_saisine", ctypes.c_float),
        ("confidence", ctypes.c_float),
        ("elapsed_ms", ctypes.c_double),
    ]


class AlixGram64ScoreC(ctypes.Structure):
    _fields_ = [
        ("path_alignment", ctypes.c_float),
        ("quant_modality_score", ctypes.c_float),
        ("polarity_oppos_score", ctypes.c_float),
        ("comparative_score", ctypes.c_float),
        ("mmap_path_score", ctypes.c_float),
        ("semlex_score", ctypes.c_float),
        ("contrasted_score", ctypes.c_float),
        ("path_signature", ctypes.c_uint64),
        ("matched_links", ctypes.c_int),
        ("mmap_hits", ctypes.c_int),
        ("semlex_hits", ctypes.c_int),
    ]


_S_POS   = ["UNK","NOM","VERBE","ADJ","DET","ADV","PREP","CONJ_C","CONJ_S","PRON","AUX","MODAL"]
_S_FN    = ["NONE","SUJET","PRED","OBJ_DIR","OBJ_IND","COMP_AGENT","LIEU","TEMPS","CAUSE","ATTR","COMP"]
_S_ROLE  = ["NONE","AGENT","PATIENT","EXPER","INSTR","BENEF","CADRE","THESE"]
_S_VT    = ["ACT_PRES","ACT_PASSE","ACT_FUT","PASS_PRES","PASS_PASSE","COND","LOI"]
_S_SUB   = ["MAIN","REL","COMPLET","CAUSAL","CONCESS","COND","INTERROG"]
_D_SP    = ["NONE","DEDANS","DEHORS","DESSUS","DESSOUS","VERS","ENTRE","DEPUIS"]
_D_DET   = ["NONE","INDEF","DEF","UNIV","NUL","PARTIEL","DEM"]
_D_MOD   = ["NEUT","PLUS","MOINS","NEG","COMP","EXTREME","NUANCE","DBL_NEG_POS"]
_D_LNK   = ["NONE","CAUSE","EFFET","OPPOS","CONCESS","COND_NEC","COND_SUFF","COMP","DE","ET","OU"]
_D_MD    = ["EMPIR","EPIST_CERT","EPIST_PROB","DEONT_MUST","DEONT_PERM","AXIO_POS","AXIO_NEG"]
_D_ATT   = ["DIRECT","THESE_AUTEUR","CRITIQUE","CONCESSION","MYTHE"]
_D_SCALE = ["NONE","MICRO","MESO","MACRO","UNIV"]
_D_FIG   = ["LITERAL","METAPHORE","OXYMORE","HYPERBOLE","LITOTE","IRONIE","METONYMIE"]


def decode_mot128(m: AlixMot128) -> dict:
    def _n(arr, idx): return arr[idx] if 0 <= idx < len(arr) else str(idx)
    s, d = int(m.syntax), int(m.discourse)
    return {
        "pos": _n(_S_POS, (s >> 0) & 0xF),
        "fn": _n(_S_FN, (s >> 4) & 0xF),
        "role": _n(_S_ROLE, (s >> 8) & 0xF),
        "vt": _n(_S_VT, (s >> 12) & 0x7),
        "depth": (s >> 15) & 0x3,
        "sub": _n(_S_SUB, (s >> 17) & 0x7F),
        "root40": f"0x{(s >> 24) & 0xFFFFFFFFFF:010x}",
        "sp": _n(_D_SP, (d >> 0) & 0xF),
        "det": _n(_D_DET, (d >> 4) & 0xF),
        "mod": _n(_D_MOD, (d >> 8) & 0xF),
        "lnk": _n(_D_LNK, (d >> 12) & 0xF),
        "md": _n(_D_MD, (d >> 16) & 0xF),
        "att": _n(_D_ATT, (d >> 20) & 0xF),
        "scale": _n(_D_SCALE, (d >> 24) & 0x7),
        "fig": _n(_D_FIG, (d >> 27) & 0xF),
    }


def decode_mot64(w: int) -> dict:
    return decode_mot128(AlixMot128(syntax=w, discourse=0))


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

        self._lib.alix_g64_paths_open.argtypes = [ctypes.c_char_p]
        self._lib.alix_g64_paths_open.restype = ctypes.c_void_p
        self._lib.alix_g64_paths_close.argtypes = [ctypes.c_void_p]
        self._lib.alix_g64_paths_close.restype = None
        self._lib.alix_semlex_open.argtypes = [ctypes.c_char_p]
        self._lib.alix_semlex_open.restype = ctypes.c_void_p
        self._lib.alix_semlex_close.argtypes = [ctypes.c_void_p]
        self._lib.alix_semlex_close.restype = None
        self._lib.alix_semlex_query_words.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_char_p]
        self._lib.alix_semlex_query_words.restype = ctypes.c_uint32
        self._lib.alix_g64_encode_sentence.argtypes = [
            ctypes.c_char_p,
            ctypes.POINTER(ctypes.c_uint64),
            ctypes.c_int,
            ctypes.POINTER(ctypes.c_uint64),
        ]
        self._lib.alix_g64_encode_sentence.restype = ctypes.c_int
        self._lib.alix_g64_encode_sentence_128.argtypes = [
            ctypes.c_void_p,
            ctypes.c_char_p,
            ctypes.POINTER(AlixMot128),
            ctypes.c_int,
            ctypes.POINTER(ctypes.c_uint64),
        ]
        self._lib.alix_g64_encode_sentence_128.restype = ctypes.c_int
        self._lib.alix_g64_extract_paths.argtypes = [
            ctypes.c_char_p,
            ctypes.POINTER(ctypes.c_uint64),
            ctypes.c_int,
        ]
        self._lib.alix_g64_extract_paths.restype = ctypes.c_int
        self._lib.alix_g64_score_qcm.argtypes = [
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.c_char_p,
            ctypes.c_int,
            ctypes.POINTER(ctypes.c_char_p),
            ctypes.POINTER(ctypes.c_char_p),
            ctypes.c_int,
            ctypes.POINTER(AlixGram64ScoreC),
        ]
        self._lib.alix_g64_score_qcm.restype = ctypes.c_int

        self._p64_handle = None
        if P64_BIN_PATH.exists():
            self._p64_handle = self._lib.alix_g64_paths_open(str(P64_BIN_PATH).encode("utf-8"))
        self._sl_handle = None
        if SL64_BIN_PATH.exists():
            self._sl_handle = self._lib.alix_semlex_open(str(SL64_BIN_PATH).encode("utf-8"))

        self._lib.alix_csr_open.argtypes = [ctypes.c_char_p]
        self._lib.alix_csr_open.restype = ctypes.c_void_p
        self._lib.alix_csr_close.argtypes = [ctypes.c_void_p]
        self._lib.alix_csr_close.restype = None
        self._csr_handle = None
        if CSR_BIN_PATH.exists():
            self._csr_handle = self._lib.alix_csr_open(str(CSR_BIN_PATH).encode("utf-8"))

        self._lib.alix_engine_think.argtypes = [
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.c_char_p,
            ctypes.c_char_p,
            ctypes.POINTER(AlixThoughtReportC),
        ]
        self._lib.alix_engine_think.restype = ctypes.c_int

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

    def encode_grammaire64(self, text: str, max_words: int = 64) -> Tuple[List[int], int]:
        out = (ctypes.c_uint64 * max_words)()
        ph = ctypes.c_uint64(0)
        n = self._lib.alix_g64_encode_sentence(
            text.encode("utf-8", errors="ignore"), out, max_words, ctypes.byref(ph)
        )
        return [int(out[i]) for i in range(max(0, n))], int(ph.value)

    def extract_paths64(self, text: str, max_paths: int = 64) -> List[int]:
        out = (ctypes.c_uint64 * max_paths)()
        n = self._lib.alix_g64_extract_paths(text.encode("utf-8", errors="ignore"), out, max_paths)
        return [int(out[i]) for i in range(max(0, n))]

    def encode_grammaire128(self, text: str, max_words: int = 64) -> Tuple[List[AlixMot128], int]:
        out = (AlixMot128 * max_words)()
        ph = ctypes.c_uint64(0)
        n = self._lib.alix_g64_encode_sentence_128(
            self._sl_handle, text.encode("utf-8", errors="ignore"), out, max_words, ctypes.byref(ph)
        )
        return [out[i] for i in range(max(0, n))], int(ph.value)

    def semlex_query(self, w1: str, w2: str) -> int:
        if not self._sl_handle:
            return 0
        return int(self._lib.alix_semlex_query_words(
            self._sl_handle, w1.encode("utf-8", errors="ignore"), w2.encode("utf-8", errors="ignore")
        ))

    def score_grammaire64_qcm(
        self,
        q_text: str,
        choice_texts: List[str],
        evidence_sents: List[str] | None = None,
    ) -> Tuple[List[float], List[AlixGram64ScoreC]]:
        n = len(choice_texts)
        if n == 0:
            return [], []
        cb = [c.encode("utf-8", errors="ignore") for c in choice_texts[:16]]
        sb = [s.encode("utf-8", errors="ignore") for s in (evidence_sents or [])[:20] if s]
        c_arr = (ctypes.c_char_p * len(cb))(*cb)
        s_arr = (ctypes.c_char_p * len(sb))(*sb) if sb else None
        out_arr = (AlixGram64ScoreC * len(cb))()
        self._lib.alix_g64_score_qcm(
            self._p64_handle,
            self._sl_handle,
            q_text.encode("utf-8", errors="ignore"),
            len(cb),
            c_arr,
            s_arr,
            len(sb),
            out_arr,
        )
        res_list = [out_arr[i] for i in range(len(cb))]
        return [float(r.contrasted_score) for r in res_list], res_list

    def think(self, question: str, log_zeros: bool = True) -> dict:
        rep = AlixThoughtReportC()
        zpath = str(ZEROS_LOG_PATH).encode("utf-8") if log_zeros else None
        self._lib.alix_engine_think(
            self._handle,
            self._csr_handle,
            self._inv_handle,
            self._sl_handle,
            zpath,
            question.encode("utf-8", errors="ignore"),
            ctypes.byref(rep),
        )
        verdicts = {0: "ABSTENTION", 1: "HYPOTHESE", 2: "VERDICT"}
        def _s(b): return b.decode("utf-8", errors="ignore").strip()
        return {
            "verdict": verdicts.get(int(rep.verdict_code), "INCONNU"),
            "confidence": round(float(rep.confidence), 3),
            "intent": _s(rep.intent),
            "scale": _s(rep.scale),
            "elapsed_ms": round(float(rep.elapsed_ms), 2),
            "disjoint_paths": int(rep.disjoint_paths),
            "cross_shard_ok": bool(rep.cross_shard_ok),
            "blocked_table": int(rep.blocked_table),
            "blocked_g6": int(rep.blocked_g6),
            "anchors_found": int(rep.anchors_found),
            "zero_kind": _s(rep.zero_name),
            "zero_directive": _s(rep.zero_directive),
            "zeros_logged": int(rep.zeros_logged),
            "taux_saisine": round(float(rep.taux_saisine), 3),
            "anchors": [_s(rep.anchors[i].value) for i in range(rep.anchor_count)],
            "chains": [
                {
                    "src": _s(rep.chains[i].src_label),
                    "rel1": _s(rep.chains[i].rel1_name),
                    "mid": _s(rep.chains[i].mid_label),
                    "rel2": _s(rep.chains[i].rel2_name),
                    "composed": _s(rep.chains[i].composed_atom),
                    "dst": _s(rep.chains[i].dst_label),
                    "hops": int(rep.chains[i].hops),
                    "contradicted": bool(rep.chains[i].contradicted),
                    "cross_shard": bool(rep.chains[i].cross_shard),
                    "score": round(float(rep.chains[i].score), 3),
                }
                for i in range(rep.chain_count)
            ],
            "bridges": [
                {
                    "concept": _s(rep.bridges[i].concept_label),
                    "anchor_hits": int(rep.bridges[i].anchor_hits),
                    "energy": round(float(rep.bridges[i].energy), 3),
                }
                for i in range(rep.bridge_count)
            ],
            "tensions": [
                {
                    "a": _s(rep.tensions[i].term_a),
                    "b": _s(rep.tensions[i].term_b),
                    "kind": _s(rep.tensions[i].kind),
                }
                for i in range(rep.tension_count)
            ],
            "inv_doc_hits": int(rep.inv_doc_hits),
            "inv_samples": [_s(rep.inv_sample_labels[i].value) for i in range(rep.inv_sample_count)],
        }

    def close(self):
        if getattr(self, "_csr_handle", None):
            self._lib.alix_csr_close(self._csr_handle)
            self._csr_handle = None
        if getattr(self, "_sl_handle", None):
            self._lib.alix_semlex_close(self._sl_handle)
            self._sl_handle = None
        if getattr(self, "_p64_handle", None):
            self._lib.alix_g64_paths_close(self._p64_handle)
            self._p64_handle = None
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
