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
_RE_NUM_RANGE_UNIT = re.compile(
    r"^\s*(?:about\s+|approximately\s+|less\s+than\s+|more\s+than\s+|between\s+)?"
    r"[\$\-\+]?\d[\d,\.\s/\-eE\^×x\*%]*"
    r"(?:\s*(?:to|and|or|\-|±)\s*[\$\-\+]?\d[\d,\.\s/\-eE\^×x\*%]*)?"
    r"(?:\s*[a-zA-Z°/%²³\^\-\d]{1,12}){0,2}\s*$",
    re.I,
)


def is_mostly_numeric_choices(raw_choices: List[str]) -> bool:
    if not raw_choices:
        return False
    num_cnt = sum(
        1 for c in raw_choices
        if _RE_NUMERIC_CHOICE.match(c.strip())
        or _RE_NUM_RANGE_UNIT.match(c.strip())
        or len(re.findall(r"[a-zA-Z]{3,}", c)) == 0
    )
    return num_cnt >= max(2, (len(raw_choices) + 1) // 2)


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
VL_BIN_PATH = Path(r"C:\Alix\C_Alix_Core\alix_vars_laudan.bin")

# Constantes Cartouche #9 (`alix_vars.h` + `alix_laudan.h`)
AVAR_ARITY_MONADIC = 1
AVAR_ARITY_DYADIC = 2
AVAR_ARITY_INCIDENCE = 3

AVAR_DOM_UNKNOWN = 0
AVAR_DOM_PHYS = 1
AVAR_DOM_BIO = 2
AVAR_DOM_CHEM = 3
AVAR_DOM_LOGIC = 4
AVAR_DOM_SOCIAL = 16
AVAR_DOM_ECON = 17
AVAR_DOM_LEGAL = 18
AVAR_DOM_PHILO = 19
AVAR_DOM_POLITICAL = 20

AVAR_NK_ENTITY = 0
AVAR_NK_RELATION_NODE = 1
AVAR_NK_ATTRIB = 2

AVAR_RT_NONE = 0
AVAR_RT_FIELD = 1
AVAR_RT_SYSTEM = 2
AVAR_RT_COLLECTIVE = 3

ASP_QUANTITE = 1
ASP_CONCENTRATION = 2
ASP_TAUX = 3
ASP_INTENSITE = 5
ASP_TEMPERATURE = 6
ASP_CROISSANCE = 11
ASP_SOCIAL_POUVOIR = 40
ASP_SOCIAL_LEGITIMITE = 41
ASP_SOCIAL_DOMINATION = 42
ASP_SOCIAL_INEGALITE = 43
ASP_SOCIAL_CAPITAL = 44
ASP_SOCIAL_RECONNAIS = 45
ASP_SOCIAL_COHESION = 46
ASP_SOCIAL_ALIENATION = 47
ASP_POSITION_IN = 64
ASP_CAPITAL_IN = 65
ASP_LUTTE_IN = 66
ASP_OPERATION_OF = 67
ASP_CONTIENT = 68

AVAR_FL_ORDERED = 1 << 0
AVAR_FL_MONO = 1 << 1
AVAR_FL_SIGN_NEG = 1 << 2
AVAR_FL_INCIDENCE = 1 << 3

ALIX_ATTRIB_EPISTEMIC = 4095
SEAT_NAMES = {
    0: "SEAT_ACTIVE",
    1: "SEAT_PROBATION",
    2: "SEAT_OPINION",
    3: "SEAT_REVOKED",
    4: "SEAT_META_PROBATION",
}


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


class AlixVLStatsC(ctypes.Structure):
    _fields_ = [
        ("node_count", ctypes.c_uint32),
        ("edge_count", ctypes.c_uint32),
        ("rejected_edges", ctypes.c_uint32),
        ("err_monadic_trap", ctypes.c_uint32),
        ("err_bourdieu_sac", ctypes.c_uint32),
        ("err_luhmann_closure", ctypes.c_uint32),
        ("err_inter_domain", ctypes.c_uint32),
        ("err_incidence", ctypes.c_uint32),
        ("frame_count", ctypes.c_uint32),
        ("seats_active", ctypes.c_uint32),
        ("seats_probation", ctypes.c_uint32),
        ("seats_opinion", ctypes.c_uint32),
        ("seats_revoked", ctypes.c_uint32),
        ("seats_meta_probation", ctypes.c_uint32),
    ]


class AlixVLFrameInfoC(ctypes.Structure):
    _fields_ = [
        ("attrib_id", ctypes.c_uint16),
        ("is_meta", ctypes.c_uint16),
        ("seat_state", ctypes.c_int32),
        ("name", ctypes.c_char * 48),
        ("seat_name", ctypes.c_char * 24),
        ("claims_total", ctypes.c_uint32),
        ("counter_models_total", ctypes.c_uint32),
        ("counter_models_resolved", ctypes.c_uint32),
        ("ad_hoc_patches", ctypes.c_uint32),
        ("ext_bridges_attested", ctypes.c_uint32),
        ("emp_bridges", ctypes.c_uint32),
        ("abst_temoin_count", ctypes.c_uint32),
        ("consec_neg_windows", ctypes.c_uint32),
        ("ever_active", ctypes.c_uint32),
        ("res_ratio", ctypes.c_float),
        ("ext_bridge_ratio", ctypes.c_float),
        ("abst_temoin_ratio", ctypes.c_float),
    ]


class AlixVL2HopHitC(ctypes.Structure):
    _fields_ = [
        ("peer_node_id", ctypes.c_uint32),
        ("rel_node_id", ctypes.c_uint32),
        ("src_aspect", ctypes.c_uint8),
        ("peer_aspect", ctypes.c_uint8),
        ("rel_type", ctypes.c_uint8),
        ("domain_class", ctypes.c_uint8),
        ("score", ctypes.c_float),
        ("peer_label", ctypes.c_char * 64),
        ("rel_label", ctypes.c_char * 64),
    ]


class AlixVLPluralEntryC(ctypes.Structure):
    _fields_ = [
        ("attrib_id", ctypes.c_uint16),
        ("stance", ctypes.c_int8),
        ("pad", ctypes.c_uint8),
        ("seat_state", ctypes.c_int32),
        ("confidence", ctypes.c_float),
        ("frame_name", ctypes.c_char * 48),
        ("seat_name", ctypes.c_char * 24),
    ]


class AlixVLPluralReportC(ctypes.Structure):
    _fields_ = [
        ("is_pluralist", ctypes.c_int32),
        ("conflict_detected", ctypes.c_int32),
        ("active_count", ctypes.c_int32),
        ("outside_count", ctypes.c_int32),
        ("entry_count", ctypes.c_int32),
        ("entries", AlixVLPluralEntryC * 16),
    ]


class AlixQuantLawReportC(ctypes.Structure):
    _fields_ = [
        ("matched", ctypes.c_int32),
        ("partial_sign", ctypes.c_int32),
        ("cause_dir", ctypes.c_int32),
        ("predicted_dir", ctypes.c_int32),
        ("claimed_dir", ctypes.c_int32),
        ("consistency", ctypes.c_int32),
        ("domain_class", ctypes.c_uint8),
        ("pad", ctypes.c_uint8 * 3),
        ("law_id", ctypes.c_char * 32),
        ("law_name", ctypes.c_char * 64),
        ("formula", ctypes.c_char * 64),
        ("cause_var", ctypes.c_char * 32),
        ("effect_var", ctypes.c_char * 32),
        ("ceteris_paribus", ctypes.c_char * 48),
        ("proof_str", ctypes.c_char * 128),
    ]


class AlixCSRQcmScoreC(ctypes.Structure):
    _fields_ = [
        ("direct_1hop", ctypes.c_float),
        ("comp_2hop", ctypes.c_float),
        ("conv_bonus", ctypes.c_float),
        ("contradiction", ctypes.c_float),
        ("contrasted_score", ctypes.c_float),
        ("matched_q_anc", ctypes.c_int),
        ("path_hits", ctypes.c_int),
    ]


class AlixQuantQcmScoreC(ctypes.Structure):
    _fields_ = [
        ("net_sign_score", ctypes.c_float),
        ("contrasted_score", ctypes.c_float),
        ("laws_matched", ctypes.c_int),
        ("laws_confirmed", ctypes.c_int),
        ("laws_refuted", ctypes.c_int),
        ("top_law_id", ctypes.c_char * 32),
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

        self._lib.alix_quant_eval_question.argtypes = [ctypes.c_char_p, ctypes.POINTER(AlixQuantLawReportC)]
        self._lib.alix_quant_eval_question.restype = ctypes.c_int

        self._lib.alix_csr_score_qcm.argtypes = [
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.c_char_p,
            ctypes.POINTER(ctypes.c_char_p),
            ctypes.c_int,
            ctypes.c_int,
            ctypes.POINTER(ctypes.c_char_p),
            ctypes.POINTER(ctypes.c_int),
            ctypes.POINTER(ctypes.c_int),
            ctypes.POINTER(AlixCSRQcmScoreC),
        ]
        self._lib.alix_csr_score_qcm.restype = ctypes.c_int

        self._lib.alix_quant_score_qcm.argtypes = [
            ctypes.c_char_p,
            ctypes.c_int,
            ctypes.POINTER(ctypes.c_char_p),
            ctypes.POINTER(AlixQuantQcmScoreC),
        ]
        self._lib.alix_quant_score_qcm.restype = ctypes.c_int

        self._brain_dir = brain_dir
        self._handle = self._lib.alix_engine_open(brain_dir.encode("utf-8"))
        if not self._handle:
            raise RuntimeError(f"Échec montage alix_core.dll sur {brain_dir}")

        self.vl = AlixVarsLaudanBridge(dll_path=dll_path, lib=self._lib, load_path=VL_BIN_PATH if VL_BIN_PATH.exists() else None)
        self._vl_frames_cache = {f["attrib_id"]: f for f in self.vl.list_frames()} if self.vl else {}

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

    def _release_graph_mmap(self):
        """Libère temporairement les handles mmap du graphe & CSR pour permettre une reforge à chaud sous Windows."""
        if getattr(self, "_csr_handle", None):
            self._lib.alix_csr_close(self._csr_handle)
            self._csr_handle = None
        if getattr(self, "_handle", None):
            self._lib.alix_engine_close(self._handle)
            self._handle = None

    def _reload_graph_mmap(self):
        """Remonte le cerveau mmap + alix_think_csr.bin à chaud (~2 ms)."""
        self._handle = self._lib.alix_engine_open(self._brain_dir.encode("utf-8"))
        if not self._handle:
            raise RuntimeError(f"Échec remontage à chaud alix_core.dll sur {self._brain_dir}")
        if CSR_BIN_PATH.exists():
            self._csr_handle = self._lib.alix_csr_open(str(CSR_BIN_PATH).encode("utf-8"))

    def _think_once(self, question: str, log_zeros: bool = True) -> dict:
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
        res_dict = {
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
        res_dict["plural"] = self.eval_question_plural(question, res_dict)
        res_dict["quant_law"] = self.eval_quantitative_law(question)
        return res_dict

    def think(self, question: str, log_zeros: bool = True, auto_learn: bool = True) -> dict:
        res = self._think_once(question, log_zeros=log_zeros)
        res["auto_learned"] = None

        # Boucle Discret -> Continu AUTOMATIQUE :
        # Si la question n'atteint pas VERDICT (et n'est pas un référent absurde à chiffres type Zorblax-999),
        # extraire automatiquement depuis la Cathédrale Parquet, graver les nouvelles arêtes et recharger à chaud !
        if auto_learn and res["verdict"] != "VERDICT":
            has_rare_missing = (
                res["zero_kind"] == "ABST_NEANT"
                and any(re.search(r"\d", a) for a in res.get("anchors", []))
            )
            if not has_rare_missing and len(res.get("anchors", [])) >= 2:
                try:
                    import alix_boucle_zeros as abz
                    before_v, before_c = res["verdict"], res["confidence"]
                    # Libérer le CSR mmap pendant la reforge si des arêtes neuves sont trouvées
                    self._release_graph_mmap()
                    try:
                        info = abz.rectify_question_live(question, res["anchors"], reforge_csr=True)
                    finally:
                        self._reload_graph_mmap()
                    if info.get("new_edges", 0) > 0:
                        res2 = self._think_once(question, log_zeros=log_zeros)
                        res2["auto_learned"] = {
                            "new_edges": info["new_edges"],
                            "shard_id": info.get("shard_id"),
                            "samples": info.get("samples", []),
                            "before_verdict": before_v,
                            "before_conf": before_c,
                            "after_verdict": res2["verdict"],
                            "after_conf": res2["confidence"],
                            "elapsed_s": info.get("elapsed_s", 0.0),
                        }
                        return res2
                except Exception as exc:
                    import sys as _sys
                    print(f"[auto_learn] avertissement: {exc}", file=_sys.stderr)
                    if not getattr(self, "_handle", None):
                        self._reload_graph_mmap()
        return res

    def eval_quantitative_law(self, question: str) -> dict:
        rep = AlixQuantLawReportC()
        self._lib.alix_quant_eval_question(question.encode("utf-8", "ignore"), ctypes.byref(rep))
        if not rep.matched:
            return {"matched": False}
        cons_map = {1: "CONFIRME_SIGN", -1: "REFUTE_SIGN", 0: "PROUVE"}
        return {
            "matched": True,
            "law_id": rep.law_id.decode("utf-8", "ignore"),
            "law_name": rep.law_name.decode("utf-8", "ignore"),
            "formula": rep.formula.decode("utf-8", "ignore"),
            "cause_var": rep.cause_var.decode("utf-8", "ignore"),
            "effect_var": rep.effect_var.decode("utf-8", "ignore"),
            "ceteris_paribus": rep.ceteris_paribus.decode("utf-8", "ignore"),
            "partial_sign": int(rep.partial_sign),
            "cause_dir": int(rep.cause_dir),
            "predicted_dir": int(rep.predicted_dir),
            "claimed_dir": int(rep.claimed_dir),
            "consistency": cons_map.get(int(rep.consistency), "PROUVE"),
            "proof": rep.proof_str.decode("utf-8", "ignore"),
        }

    def score_csr_v12_qcm(
        self,
        q_text: str,
        q_terms: List[str],
        c_lists: List[List[str]],
        raw_choices: List[str] | None = None,
    ) -> Tuple[List[float], List[AlixCSRQcmScoreC]]:
        """Scoring QCM natif C99 sur CSR V12 (32 atomes ALIX_COMP, G6, shard_95 ArXiv, shard_96 Cathedrale, shard_97 FR<->EN)."""
        n = len(c_lists)
        zeros = [0.0] * n
        empty = [AlixCSRQcmScoreC() for _ in range(n)]
        if n == 0 or not q_terms or not getattr(self, "_csr_handle", None):
            return zeros, empty
        if raw_choices and is_mostly_numeric_choices(raw_choices):
            return zeros, empty
        qb = [t.encode("utf-8", "ignore") for t in q_terms[:10] if t]
        if not qb:
            return zeros, empty
        flat: List[bytes] = []
        offsets: List[int] = []
        counts: List[int] = []
        for cl in c_lists:
            offsets.append(len(flat))
            cb = [t.encode("utf-8", "ignore") for t in cl[:6] if t]
            flat.extend(cb)
            counts.append(len(cb))
        if not flat:
            return zeros, empty
        q_arr = (ctypes.c_char_p * len(qb))(*qb)
        c_arr = (ctypes.c_char_p * len(flat))(*flat)
        off_arr = (ctypes.c_int * n)(*offsets)
        cnt_arr = (ctypes.c_int * n)(*counts)
        out_arr = (AlixCSRQcmScoreC * n)()
        self._lib.alix_csr_score_qcm(
            self._handle,
            self._csr_handle,
            q_text.encode("utf-8", "ignore"),
            q_arr,
            len(qb),
            n,
            c_arr,
            off_arr,
            cnt_arr,
            out_arr,
        )
        res_list = [out_arr[i] for i in range(n)]
        return [float(r.contrasted_score) for r in res_list], res_list

    def score_quant_qcm(
        self,
        q_text: str,
        choice_texts: List[str],
    ) -> Tuple[List[float], List[AlixQuantQcmScoreC]]:
        """Cartouche #10 QCM : multi-lois quantitatives avec pont strict Q <-> C_k (< 0.1 ms)."""
        n = len(choice_texts)
        zeros = [0.0] * n
        empty = [AlixQuantQcmScoreC() for _ in range(n)]
        if n == 0 or not q_text:
            return zeros, empty
        cb = [c.encode("utf-8", "ignore") for c in choice_texts[:16]]
        c_arr = (ctypes.c_char_p * len(cb))(*cb)
        out_arr = (AlixQuantQcmScoreC * len(cb))()
        self._lib.alix_quant_score_qcm(
            q_text.encode("utf-8", "ignore"),
            len(cb),
            c_arr,
            out_arr,
        )
        res_list = [out_arr[i] for i in range(len(cb))]
        return [float(r.contrasted_score) for r in res_list], res_list

    def eval_question_plural(self, question: str, think_res: dict) -> dict:
        """Route automatiquement la question vers Cartouche #9 (moniste vs arène pluraliste + Bourdieu 2-hop)."""
        empty = {"is_pluralist": False, "arena": "MONISTE", "conflict_detected": False, "active_count": 0, "outside_count": 0, "entries": [], "bourdieu_2hop": None}
        if not getattr(self, "vl", None) or not self._vl_frames_cache:
            return empty
        if think_res.get("zero_kind") == "ABST_NEANT" or think_res.get("anchors_found", 0) == 0:
            empty["arena"] = "NEANT"
            return empty

        ql = question.lower()
        # Détecter l'arène pluraliste (sinon domaine moniste physique/bio/chimie)
        is_cosmo = bool(re.search(r"\b(dark matter|matiere noire|matière noire|dark energy|energie noire|lcdm|lambda-cdm|mond|modified gravity|string theory|theorie des cordes|théorie des cordes|quantum gravity|gravite quantique|gravité quantique|loop quantum|hubble tension|cosmolog|ads/cft)\b", ql))
        is_ia = bool(re.search(r"\b(transformer|transformers|self-attention|attention|llm|llms|mamba|state space|lstm|rnn|svm|kernel|neuro-symbolic|neurosymbolic|deep learning|neural network|reseau de neurones|architecture ia|sequence model)\b", ql))
        is_soc = bool(re.search(r"\b(ideolog|social class|classe sociale|inequalit|inegalit|inégalit|stratification|society|societe|société|bourgeoisie|proletariat|power|pouvoir|travailleur|workers?|inflation|capitalis|democrac|democratie|démocratie|patriarch|gender|racism|marx|weber|durkheim|bourdieu|habitus|freedom|justice|rich|poor)\b", ql))

        if not (is_cosmo or is_ia or is_soc):
            return empty

        def _conf(aid: int, floor: float = 0.55) -> float:
            f = self._vl_frames_cache.get(aid)
            if not f:
                return floor
            # Confiance dérivée des vraies métriques du corpus (résolution + ancrage empirique)
            emp_bonus = min(0.25, 0.05 * (1.0 if f["emp_bridges"] > 0 else 0.0) + 0.04 * min(5, f["emp_bridges"] // 10))
            return round(min(0.95, max(floor, 0.45 + 0.35 * f["res_ratio"] + emp_bonus)), 3)

        bourdieu_2hop = None
        if is_cosmo:
            arena = "Cosmologie_Gravite (ArXiv 1995-2026)"
            dom = AVAR_DOM_PHILO
            # Axe : modèle standard géométrique/matière noire (+1) vs alternatives modifiées/quantiques (-1)
            claims = [
                (201, +1, _conf(201, 0.62)),
                (204, -1, _conf(204, 0.60)),
                (202, -1, _conf(202, 0.58)),
                (203, +1, _conf(203, 0.55)),
            ]
        elif is_ia:
            arena = "Architectures_IA (ArXiv 1995-2026)"
            dom = AVAR_DOM_SOCIAL
            # Axe : attention quadratique dense (+1) vs alternatives linéaires/récurrentes/symboliques (-1)
            claims = [
                (103, +1, _conf(103, 0.65)),
                (104, -1, _conf(104, 0.65)),
                (102, -1, _conf(102, 0.62)),
                (105, -1, _conf(105, 0.58)),
                (101, -1, _conf(101, 0.55)),
            ]
        else:
            arena = "Sociologie_Structure (OpenStax 426 ch)"
            dom = AVAR_DOM_SOCIAL
            # Axe : stabilisation/cohésion fonctionnelle (+1) vs reproduction de conflits/inégalités (-1)
            claims = [
                (3, +1, _conf(3, 0.62)),  # Functionalism_Durkheim
                (1, -1, _conf(1, 0.65)),  # Conflict_Marx
                (2, -1, _conf(2, 0.65)),  # Weberian
                (6, -1, _conf(6, 0.60)),  # Bourdieu_Field
                (5, -1, _conf(5, 0.65)),  # Feminist_Theory
                (9, +1, _conf(9, 0.52)),  # Social_Darwinism_Spencer (hors verdict OPINION)
            ]
            # Sonde 2-hop Bourdieu (Invariant I4) sur le nœud social pertinent (IDs 0..5 dans alix_vars_laudan.bin)
            entity_match = [
                (0, r"\b(worker|workers|travailleur|proletariat|working class|poor)\b"),
                (1, r"\b(elite|bourgeoisie|rich|upper class|ruling)\b"),
                (3, r"\b(minorities|women|marginalized|inequalit|inegalit|inégalit)\b"),
                (4, r"\b(institution|ideolog|state|democracy|democratie|démocratie|bureaucrac)\b"),
                (5, r"\b(capital|wealth|achat|pouvoir|inflation)\b"),
                (2, r"\b(society|societe|société|individual|citizen|citoyen)\b"),
            ]
            for nid, pat in entity_match:
                if re.search(pat, ql):
                    q2 = self.vl.query_2hop(nid, max_hits=6)
                    if q2["indep_relnodes"] > 0:
                        bourdieu_2hop = q2
                    break

        rep_pl = self.vl.eval_plural(dom, claims)
        rep_pl["arena"] = arena
        rep_pl["bourdieu_2hop"] = bourdieu_2hop
        return rep_pl

    def close(self):
        if getattr(self, "vl", None):
            self.vl.close()
            self.vl = None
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


class AlixVarsLaudanBridge:
    """Pont Python léger vers Cartouche #9 (`alix_vars.h` + `alix_laudan.h` dans `alix_core.dll`)."""

    def __init__(
        self,
        tau_R: float = 0.40,
        tau_B: float = 0.15,
        tau_Z: float = 0.30,
        window_W: int = 10,
        dll_path: Path = DLL_PATH,
        lib: ctypes.CDLL | None = None,
        load_path: Path | str | None = None,
    ):
        self._lib = lib if lib is not None else ctypes.CDLL(str(dll_path))
        self._bind_api()
        self._h = None
        if load_path and Path(load_path).exists():
            self._h = self._lib.alix_vl_load(str(load_path).encode("utf-8"))
        if not self._h:
            self._h = self._lib.alix_vl_create(
                ctypes.c_float(tau_R),
                ctypes.c_float(tau_B),
                ctypes.c_float(tau_Z),
                ctypes.c_uint32(window_W),
            )
        if not self._h:
            raise RuntimeError("Échec initialisation Cartouche #9 (alix_vl_create)")

    def _bind_api(self):
        L = self._lib
        L.alix_vl_create.argtypes = [ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_uint32]
        L.alix_vl_create.restype = ctypes.c_void_p
        L.alix_vl_close.argtypes = [ctypes.c_void_p]
        L.alix_vl_close.restype = None
        L.alix_vl_set_calibration.argtypes = [ctypes.c_void_p, ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_uint32]
        L.alix_vl_set_calibration.restype = None
        L.alix_vl_register_frame.argtypes = [ctypes.c_void_p, ctypes.c_uint16, ctypes.c_char_p, ctypes.c_int]
        L.alix_vl_register_frame.restype = ctypes.c_int
        L.alix_vl_add_node.argtypes = [
            ctypes.c_void_p, ctypes.c_char_p, ctypes.c_uint8, ctypes.c_uint8,
            ctypes.c_uint8, ctypes.c_uint8, ctypes.c_uint16, ctypes.POINTER(ctypes.c_uint32),
        ]
        L.alix_vl_add_node.restype = ctypes.c_int
        L.alix_vl_add_edge.argtypes = [
            ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint8,
            ctypes.c_uint8, ctypes.c_uint8, ctypes.c_uint16, ctypes.c_float, ctypes.c_char_p,
        ]
        L.alix_vl_add_edge.restype = ctypes.c_int
        L.alix_vl_record_frame_event.argtypes = [
            ctypes.c_void_p, ctypes.c_uint16, ctypes.c_uint32, ctypes.c_uint32,
            ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32,
            ctypes.c_uint32, ctypes.c_char_p,
        ]
        L.alix_vl_record_frame_event.restype = ctypes.c_int
        L.alix_vl_get_stats.argtypes = [ctypes.c_void_p, ctypes.POINTER(AlixVLStatsC)]
        L.alix_vl_get_stats.restype = ctypes.c_int
        L.alix_vl_list_frames.argtypes = [ctypes.c_void_p, ctypes.POINTER(AlixVLFrameInfoC), ctypes.c_int]
        L.alix_vl_list_frames.restype = ctypes.c_int
        L.alix_vl_query_2hop.argtypes = [
            ctypes.c_void_p, ctypes.c_uint32, ctypes.POINTER(AlixVL2HopHitC),
            ctypes.c_int, ctypes.POINTER(ctypes.c_float), ctypes.POINTER(ctypes.c_int),
        ]
        L.alix_vl_query_2hop.restype = ctypes.c_int
        L.alix_vl_eval_plural.argtypes = [
            ctypes.c_void_p, ctypes.c_uint8, ctypes.POINTER(ctypes.c_uint16),
            ctypes.POINTER(ctypes.c_int8), ctypes.POINTER(ctypes.c_float),
            ctypes.c_int, ctypes.POINTER(AlixVLPluralReportC),
        ]
        L.alix_vl_eval_plural.restype = ctypes.c_int
        L.alix_vl_save.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
        L.alix_vl_save.restype = ctypes.c_int
        L.alix_vl_load.argtypes = [ctypes.c_char_p]
        L.alix_vl_load.restype = ctypes.c_void_p

    def set_calibration(self, tau_R: float, tau_B: float, tau_Z: float, window_W: int):
        self._lib.alix_vl_set_calibration(self._h, tau_R, tau_B, tau_Z, window_W)

    def register_frame(self, attrib_id: int, name: str, is_meta: bool = False) -> int:
        return int(self._lib.alix_vl_register_frame(self._h, attrib_id, name.encode("utf-8", "ignore"), 1 if is_meta else 0))

    def add_node(
        self,
        label: str,
        node_kind: int = AVAR_NK_ENTITY,
        rel_type: int = AVAR_RT_NONE,
        domain_class: int = AVAR_DOM_SOCIAL,
        code_id: int = 0,
        attrib_id: int = 0,
    ) -> int:
        out_id = ctypes.c_uint32(0)
        rc = self._lib.alix_vl_add_node(
            self._h, label.encode("utf-8", "ignore"), node_kind, rel_type,
            domain_class, code_id, attrib_id, ctypes.byref(out_id),
        )
        if rc != 0:
            raise RuntimeError(f"alix_vl_add_node failed: rc={rc}")
        return int(out_id.value)

    def add_edge(
        self,
        src_id: int,
        dst_id: int,
        aspect_id: int,
        arity: int,
        domain_class: int,
        flags: int = 0,
        weight: float = 0.8,
        zeros_log: Path | str | None = None,
    ) -> int:
        zp = str(zeros_log).encode("utf-8") if zeros_log else None
        return int(self._lib.alix_vl_add_edge(
            self._h, src_id, dst_id, aspect_id, arity, domain_class, flags, weight, zp
        ))

    def record_frame_event(
        self,
        attrib_id: int,
        add_claims: int = 0,
        add_cm_created: int = 0,
        add_cm_resolved: int = 0,
        add_ad_hoc: int = 0,
        add_ext_bridges: int = 0,
        add_emp_bridges: int = 0,
        add_abst_temoin: int = 0,
        zeros_log: Path | str | None = None,
    ) -> str:
        zp = str(zeros_log).encode("utf-8") if zeros_log else None
        st = int(self._lib.alix_vl_record_frame_event(
            self._h, attrib_id, add_claims, add_cm_created, add_cm_resolved,
            add_ad_hoc, add_ext_bridges, add_emp_bridges, add_abst_temoin, zp,
        ))
        return SEAT_NAMES.get(st, f"ERR({st})")

    def stats(self) -> dict:
        s = AlixVLStatsC()
        self._lib.alix_vl_get_stats(self._h, ctypes.byref(s))
        return {k: int(getattr(s, k)) for k, _ in AlixVLStatsC._fields_}

    def list_frames(self) -> List[dict]:
        arr = (AlixVLFrameInfoC * 64)()
        n = int(self._lib.alix_vl_list_frames(self._h, arr, 64))
        out = []
        for i in range(n):
            f = arr[i]
            out.append({
                "attrib_id": int(f.attrib_id),
                "is_meta": bool(f.is_meta),
                "name": f.name.decode("utf-8", "ignore"),
                "seat": f.seat_name.decode("utf-8", "ignore"),
                "claims": int(f.claims_total),
                "cm_total": int(f.counter_models_total),
                "cm_resolved": int(f.counter_models_resolved),
                "ad_hoc": int(f.ad_hoc_patches),
                "ext_bridges": int(f.ext_bridges_attested),
                "emp_bridges": int(f.emp_bridges),
                "abst_temoin": int(f.abst_temoin_count),
                "res_ratio": round(float(f.res_ratio), 3),
                "ext_bridge_ratio": round(float(f.ext_bridge_ratio), 3),
                "abst_temoin_ratio": round(float(f.abst_temoin_ratio), 3),
            })
        return out

    def query_2hop(self, src_id: int, max_hits: int = 32) -> dict:
        arr = (AlixVL2HopHitC * max_hits)()
        noisy = ctypes.c_float(0.0)
        indep = ctypes.c_int(0)
        n = int(self._lib.alix_vl_query_2hop(self._h, src_id, arr, max_hits, ctypes.byref(noisy), ctypes.byref(indep)))
        return {
            "noisy_or": round(float(noisy.value), 4),
            "indep_relnodes": int(indep.value),
            "hits": [
                {
                    "peer_id": int(arr[i].peer_node_id),
                    "peer": arr[i].peer_label.decode("utf-8", "ignore"),
                    "rel_id": int(arr[i].rel_node_id),
                    "rel": arr[i].rel_label.decode("utf-8", "ignore"),
                    "src_aspect": int(arr[i].src_aspect),
                    "peer_aspect": int(arr[i].peer_aspect),
                    "score": round(float(arr[i].score), 3),
                }
                for i in range(n)
            ],
        }

    def eval_plural(self, domain_class: int, claims: List[Tuple[int, int, float]]) -> dict:
        n = min(len(claims), 16)
        aids = (ctypes.c_uint16 * n)(*[c[0] for c in claims[:n]])
        sts = (ctypes.c_int8 * n)(*[c[1] for c in claims[:n]])
        cfs = (ctypes.c_float * n)(*[c[2] for c in claims[:n]])
        rep = AlixVLPluralReportC()
        self._lib.alix_vl_eval_plural(self._h, domain_class, aids, sts, cfs, n, ctypes.byref(rep))
        return {
            "is_pluralist": bool(rep.is_pluralist),
            "conflict_detected": bool(rep.conflict_detected),
            "active_count": int(rep.active_count),
            "outside_count": int(rep.outside_count),
            "entries": [
                {
                    "attrib_id": int(rep.entries[i].attrib_id),
                    "frame": rep.entries[i].frame_name.decode("utf-8", "ignore"),
                    "seat": rep.entries[i].seat_name.decode("utf-8", "ignore"),
                    "stance": int(rep.entries[i].stance),
                    "confidence": round(float(rep.entries[i].confidence), 3),
                }
                for i in range(rep.entry_count)
            ],
        }

    def save(self, bin_path: Path | str = VL_BIN_PATH) -> int:
        return int(self._lib.alix_vl_save(self._h, str(bin_path).encode("utf-8")))

    def close(self):
        if getattr(self, "_h", None):
            self._lib.alix_vl_close(self._h)
            self._h = None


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
