/*
 * ==============================================================================
 *  ALIX ALGÈBRE 32 ATOMES — SOCLE C99 INVARIANT D'ÉCHELLE (4 Ko, 0 NON-ASSOC.)
 * ==============================================================================
 *  - 32 atomes typés (1 bit = 1 atome dans uint32_t ALIX_COMP[1024])
 *  - 24 règles génératrices -> clôture converse -> purge par 8 sorts (N isolé = Hume)
 *  - 111 cases non vides / 1024 (89,2 % de vide structurant)
 *  - 0 violation de converse / 0 non-associativité sur 32 768 triplets
 *  - Checksum canonique FNV1a32 (little-endian) : 0x7B52C7B3
 *  - 8 Gardes (G1..G8) + Activation par intention + Maillon faible + Noisy-OR
 * ==============================================================================
 */
#ifndef ALIX_ALG32_H
#define ALIX_ALG32_H

#include <stdint.h>
#include <string.h>

#define ALIX_NATOM       32
#define ALIX_CIDX(r, s)  (((r) << 5) | (s))
#define ALIX_COMP_FNV32  0x7B52C7B3u

/* Identifiants des 32 atomes */
enum {
    AT_EGAL_A       = 0,
    AT_EST_UN       = 1,  AT_SOUS_TYPE    = 2,
    AT_PART_OF      = 3,  AT_A_POUR_PART  = 4,
    AT_IMPLIQUE     = 5,  AT_REQUIERT     = 6,
    AT_CAUSE        = 7,  AT_EFFET_DE     = 8,
    AT_CONTREDIT    = 9,
    AT_OPPOSE_AXE   = 10,
    AT_EXCLUT       = 11,
    AT_CORRELE      = 12,
    AT_DERIVE_DE    = 13,
    AT_SERT_A       = 14, AT_USAGE_DE     = 15,
    AT_PREREQUIS    = 16, AT_REQUIS_PAR   = 17,
    AT_PERMET       = 18, AT_PERMIS_PAR   = 19,
    AT_EMPECHE      = 20, AT_EMPECHE_PAR  = 21,
    AT_A_PROPRIETE  = 22, AT_PROPRIETE_DE = 23,
    AT_SITUE_DANS   = 24, AT_CONTIENT_LIEU= 25,
    AT_MOTIVE       = 26, AT_MOTIVE_DE    = 27,
    AT_PRESCRIT     = 28, AT_PRESCRIT_PAR = 29,
    AT_DOMINE       = 30, AT_SOUMIS_A     = 31
};

static const char *const ALIX_ATOM_NAME[32] = {
    "EGAL_A",
    "EST_UN", "SOUS_TYPE", "PART_OF", "A_POUR_PART",
    "IMPLIQUE", "REQUIERT", "CAUSE", "EFFET_DE",
    "CONTREDIT", "OPPOSE_AXE", "EXCLUT", "CORRELE", "DERIVE_DE",
    "SERT_A", "USAGE_DE", "PREREQUIS", "REQUIS_PAR",
    "PERMET", "PERMIS_PAR", "EMPECHE", "EMPECHE_PAR",
    "A_PROPRIETE", "PROPRIETE_DE", "SITUE_DANS", "CONTIENT_LIEU",
    "MOTIVE", "MOTIVE_DE", "PRESCRIT", "PRESCRIT_PAR",
    "DOMINE", "SOUMIS_A"
};

static const uint8_t ALIX_CONV[32] = {
    0, 2, 1, 4, 3, 6, 5, 8, 7, 9, 10, 11, 12, 13, 15, 14,
    17, 16, 19, 18, 21, 20, 23, 22, 25, 24, 27, 26, 29, 28, 31, 30
};

/* 8 sorts : 0=ANY, 1=T, 2=P, 3=E, 4=A, 5=L, 6=N (isolé!), 7=I */
static const uint8_t ALIX_SORT[32] = {
    0, 1, 1, 1, 1, 2, 2, 3, 3, 2, 4, 1, 1, 1, 1, 1,
    3, 3, 3, 3, 3, 3, 1, 1, 5, 5, 3, 3, 6, 6, 7, 7
};

/* Coercions symétriques par masque : T<->L, T<->I, E<->A ; N (bit6=0x40) isolé */
static const uint8_t ALIX_COER[8] = {
    0xFF, 0xA2, 0x04, 0x18, 0x18, 0x22, 0x40, 0x82
};

/* Facteur d'escompte gamma par atome (maillon faible : min_e(conf_e * gamma)) */
static const float ALIX_GAMMA[32] = {
    0.95f,
    0.90f, 0.90f, 0.85f, 0.85f,
    0.88f, 0.88f, 0.70f, 0.70f,
    0.80f, 0.85f, 0.80f, 0.50f, 0.40f,
    0.80f, 0.80f, 0.82f, 0.82f,
    0.75f, 0.75f, 0.72f, 0.72f,
    0.80f, 0.80f, 0.85f, 0.85f,
    0.68f, 0.68f, 0.85f, 0.85f,
    0.78f, 0.78f
};

/* Garde G4 : nombre max de sauts par atome */
static const uint8_t ALIX_MAX_HOPS32[32] = {
    6, 6, 6, 4, 4, 5, 5, 3, 3, 2, 2, 3, 1, 1, 2, 2,
    4, 4, 3, 3, 3, 3, 3, 3, 4, 4, 3, 3, 4, 4, 4, 4
};

/* Correspondance rel KSILSHD4 (1..12) -> atome par défaut (avant atom_override) */
static const uint8_t ALIX_KSIL_REL_FWD[13] = {
    255, AT_IMPLIQUE, AT_EGAL_A, AT_CAUSE, 255, AT_EST_UN, AT_PART_OF,
    AT_SERT_A, AT_CORRELE, AT_CORRELE, AT_CORRELE, AT_CORRELE, AT_CORRELE
};
static const uint8_t ALIX_KSIL_REL_REV[13] = {
    255, AT_REQUIERT, AT_EGAL_A, AT_EFFET_DE, 255, AT_SOUS_TYPE, AT_A_POUR_PART,
    AT_USAGE_DE, AT_CORRELE, AT_CORRELE, AT_CORRELE, AT_CORRELE, AT_CORRELE
};

/* 24 règles génératrices */
static const uint8_t ALIX_RULES24[24][3] = {
    { 1,  1,  1}, { 3,  3,  3}, { 5,  5,  5}, { 7,  7,  7},
    { 1,  3,  3}, { 3,  1,  3}, { 5,  9,  9}, { 1, 11, 11},
    { 1, 14, 14}, { 1, 22, 22}, {22,  1, 22}, {16, 16, 16},
    {18, 18, 18}, {24, 24, 24}, {26, 26, 26}, {28, 28, 28},
    {30, 30, 30}, {20, 20, 18}, {20,  7, 20}, { 7, 20, 20},
    {18,  7, 18}, { 7, 18, 18}, {20, 18, 20}, {18, 20, 20}
};

/* Masques d'activation par intention (un sous-ensemble d'atomes ouvert par requête) */
#define ALIX_IMASK_CAUSAL   ((1u<<AT_EGAL_A)|(1u<<AT_CAUSE)|(1u<<AT_EFFET_DE)|(1u<<AT_IMPLIQUE)|(1u<<AT_REQUIERT)|(1u<<AT_PREREQUIS)|(1u<<AT_REQUIS_PAR)|(1u<<AT_PERMET)|(1u<<AT_PERMIS_PAR)|(1u<<AT_EMPECHE)|(1u<<AT_EMPECHE_PAR)|(1u<<AT_SERT_A)|(1u<<AT_USAGE_DE))
#define ALIX_IMASK_TAXON    ((1u<<AT_EGAL_A)|(1u<<AT_EST_UN)|(1u<<AT_SOUS_TYPE)|(1u<<AT_PART_OF)|(1u<<AT_A_POUR_PART)|(1u<<AT_A_PROPRIETE)|(1u<<AT_PROPRIETE_DE)|(1u<<AT_EXCLUT)|(1u<<AT_SERT_A)|(1u<<AT_USAGE_DE))
#define ALIX_IMASK_SOCIAL   ((1u<<AT_EGAL_A)|(1u<<AT_EST_UN)|(1u<<AT_PART_OF)|(1u<<AT_CAUSE)|(1u<<AT_EFFET_DE)|(1u<<AT_IMPLIQUE)|(1u<<AT_MOTIVE)|(1u<<AT_MOTIVE_DE)|(1u<<AT_DOMINE)|(1u<<AT_SOUMIS_A)|(1u<<AT_PREREQUIS)|(1u<<AT_PERMET)|(1u<<AT_EMPECHE)|(1u<<AT_EXCLUT)|(1u<<AT_CONTREDIT))
#define ALIX_IMASK_NORMATIF ((1u<<AT_EGAL_A)|(1u<<AT_PRESCRIT)|(1u<<AT_PRESCRIT_PAR)|(1u<<AT_IMPLIQUE)|(1u<<AT_CONTREDIT))
#define ALIX_IMASK_SPATIAL  ((1u<<AT_EGAL_A)|(1u<<AT_SITUE_DANS)|(1u<<AT_CONTIENT_LIEU)|(1u<<AT_PART_OF)|(1u<<AT_A_POUR_PART))
#define ALIX_IMASK_ALL_THINK (0xFFFFFFFFu & ~((1u<<AT_CORRELE)|(1u<<AT_DERIVE_DE)))

/* Helpers alignés (zéro UB pack(1)) pour lire node.pad0/pad1 et edge.pad */
static inline uint16_t alix_rd16(const uint8_t *p) {
    return (uint16_t)((uint16_t)p[0] | ((uint16_t)p[1] << 8));
}
static inline uint32_t alix_rd32(const uint8_t *p) {
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

/* Extraction des champs d'un pad32 d'arête (32/32 bits) :
 * b0=signe, b1=mono, b2-3=portee, b4-10=atom_override, b11-18=src_id, b19=disputed, b20-31=attrib_id */
#define ALIX_EPAD_SIGN(p)     ((p) & 1u)
#define ALIX_EPAD_MONO(p)     (((p) >> 1) & 1u)
#define ALIX_EPAD_PORTEE(p)   (((p) >> 2) & 3u)
#define ALIX_EPAD_OVR(p)      (((p) >> 4) & 0x7Fu)
#define ALIX_EPAD_SRC(p)      (((p) >> 11) & 0xFFu)
#define ALIX_EPAD_DISPUTED(p) (((p) >> 19) & 1u)
#define ALIX_EPAD_ATTRIB(p)   (((p) >> 20) & 0xFFFu)

/* Transposition involutive de rel_mask dans alix_semlex64.bin :
 * bits 2<->3 (HYPER/HYPO), 4<->5 (MERO/HOLO), 6<->9 (CAUSES/CAUSED_BY) */
static inline uint32_t alix_sl_transpose(uint32_t m) {
    uint32_t o = m;
    const uint8_t sw[3][2] = {{2, 3}, {4, 5}, {6, 9}};
    for (int i = 0; i < 3; i++) {
        uint32_t a = (m >> sw[i][0]) & 1u, b = (m >> sw[i][1]) & 1u;
        o &= ~((1u << sw[i][0]) | (1u << sw[i][1]));
        o |= (b << sw[i][0]) | (a << sw[i][1]);
    }
    return o;
}

static inline int alix_jun(uint8_t d, uint8_t c) {
    return d == 0 || c == 0 || ((ALIX_COER[d] >> c) & 1);
}

static inline int alix_ctz32(uint32_t x) {
#if defined(_MSC_VER) && !defined(__clang__)
    unsigned long idx = 0; _BitScanForward(&idx, x); return (int)idx;
#else
    return __builtin_ctz(x);
#endif
}

static inline void alix_comp32_init(uint32_t table[1024]) {
    memset(table, 0, 1024 * sizeof(uint32_t));
    for (int r = 0; r < 32; r++) {
        table[ALIX_CIDX(0, r)] = 1u << r;
        table[ALIX_CIDX(r, 0)] = 1u << r;
    }
    for (int i = 0; i < 24; i++) {
        table[ALIX_CIDX(ALIX_RULES24[i][0], ALIX_RULES24[i][1])] |= 1u << ALIX_RULES24[i][2];
    }
    for (int p = 0; p < 10; p++) {
        for (int r = 0; r < 32; r++) {
            for (int s = 0; s < 32; s++) {
                uint32_t m = table[ALIX_CIDX(r, s)];
                while (m) {
                    uint8_t t = (uint8_t)alix_ctz32(m);
                    m &= m - 1u;
                    table[ALIX_CIDX(ALIX_CONV[s], ALIX_CONV[r])] |= 1u << ALIX_CONV[t];
                }
            }
        }
    }
    for (int r = 0; r < 32; r++) {
        for (int s = 0; s < 32; s++) {
            uint32_t m = table[ALIX_CIDX(r, s)], keep = 0;
            if (!alix_jun(ALIX_SORT[r], ALIX_SORT[s])) {
                table[ALIX_CIDX(r, s)] = 0;
                continue;
            }
            while (m) {
                uint8_t t = (uint8_t)alix_ctz32(m);
                m &= m - 1u;
                if (alix_jun(ALIX_SORT[r], ALIX_SORT[t]) && alix_jun(ALIX_SORT[t], ALIX_SORT[s])) {
                    keep |= 1u << t;
                }
            }
            table[ALIX_CIDX(r, s)] = keep;
        }
    }
}

static inline uint32_t alix_comp32_fnv1a(const uint32_t table[1024]) {
    uint32_t h = 2166136261u;
    for (int i = 0; i < 1024; i++) {
        uint32_t v = table[i];
        for (int b = 0; b < 4; b++) {
            h ^= (v >> (b * 8)) & 0xFFu;
            h *= 16777619u;
        }
    }
    return h;
}

/* Composition de deux masques d'atomes (associative sur les 32 768 triplets !) */
static inline uint32_t alix_compose_mask(const uint32_t table[1024], uint32_t mr, uint32_t ms) {
    uint32_t out = 0;
    while (mr) {
        int r = alix_ctz32(mr);
        mr &= mr - 1u;
        uint32_t t = ms;
        while (t) {
            int s = alix_ctz32(t);
            t &= t - 1u;
            out |= table[ALIX_CIDX(r, s)];
        }
    }
    return out;
}

/* Validité brute d'arête KSILSHD4 (corrige le piège flags==2 sur rel==4 !) */
static inline int alix_edge_valid_ksil(uint8_t rel, uint8_t flags, uint32_t epad, int for_verdict) {
    if (for_verdict && ALIX_EPAD_DISPUTED(epad)) return 0;
    if (flags & 1u) return 1;
    if (rel == 4 && flags == 2u) return 1;
    return 0;
}

/* G5 — Portée minimale sur le chemin (0=NULL, 1=PARTIAL, 2=UNIV) */
static inline uint8_t alix_guard_g5_portee(uint8_t acc, uint8_t edge_portee) {
    return edge_portee < acc ? edge_portee : acc;
}

/* G6 — Hub interdit en relais intermédiaire (endpoint toujours autorisé) */
static inline int alix_guard_g6_hub(uint32_t in_deg, uint32_t out_deg, uint32_t hub_thresh, int is_endpoint) {
    if (is_endpoint) return 1;
    uint32_t d = in_deg > out_deg ? in_deg : out_deg;
    return d <= hub_thresh;
}

/* G7 — Cohérence d'attribution (cadre théorique homogène sur le chemin ; 0=neutre compatible) */
static inline int alix_guard_g7_attrib(uint16_t *path_attrib, uint16_t edge_attrib, int *out_mixed) {
    if (edge_attrib == 0) return 1;
    if (*path_attrib == 0) { *path_attrib = edge_attrib; return 1; }
    if (*path_attrib == edge_attrib) return 1;
    if (out_mixed) *out_mixed = 1;
    return 0; /* cadre mixte -> plafonné HYPOTHESE ou veto */
}

#endif /* ALIX_ALG32_H */
