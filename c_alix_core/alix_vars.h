/*
 * ==============================================================================
 *  ALIX VARS & RÉIFICATION BIPARTIE 8 OCTETS (`alix_vars.h` / `alix_vars.bin`)
 * ==============================================================================
 *  Synthèse du Tétraèdre (Alix × Qwen4-Max × Pair #2, 2026) :
 *    - Arête variable d'état strictement 8 octets (`AlixVarEdge8`) :
 *        target_id    : uint32_t (4 o) — nœud cible (ENTITY ou RELATION_NODE)
 *        aspect_id    : uint8_t  (1 o) — ~50 aspects physiques/bio + SOCIAL_REL_* + rôles d'incidence
 *        arity_dom    : uint8_t  (1 o) — bits[0..1] arity (1=monadique, 2=dyade, 3=incidence)
 *                                        bits[2..7] domain_class (6 bits -> barrière G1/G8 intacte!)
 *        flags        : uint16_t (2 o) — bit0=ORDERED, bit1=MONO, bit2=SIGN_NEG, bit3=INCIDENCE
 *    - Métadonnée nœud (`AlixVarNodeMeta`, 8 octets) :
 *        node_kind    : uint8_t  (0=ENTITY, 1=RELATION_NODE, 2=ATTRIB)
 *        rel_type     : uint8_t  (0=NONE, 1=FIELD [Bourdieu], 2=SYSTEM [Luhmann], 3=COLLECTIVE)
 *        domain_class : uint8_t  (barrière inter-domaines)
 *        code_id      : uint8_t  (code binaire Luhmann si SYSTEM)
 *        attrib_id    : uint16_t (cadre théorique par défaut)
 *        reserved     : uint16_t
 *    - Invariants vérifiés statiquement au build :
 *        I1 (Incidence) : arity==3 => src==ENTITY && dst==RELATION_NODE
 *        I2 (Bourdieu)  : dst==FIELD => aspect_id != ASP_CONTIENT (repère, jamais un sac!)
 *        I3 (Luhmann)   : aspect_id==ASP_OPERATION_OF => out_deg(op, OPERATION_OF)<=1 && dom(op)==dom(sys)
 *        I4 (Noisy-OR)  : chemins partageant un RELATION_NODE ne sont PAS indépendants.
 *    - Verdict dual :
 *        Domaine MONISTE (physique/logique)    -> VERDICT cross-shard unanime
 *        Domaine PLURALISTE (socio/philo/norm) -> VERDICT[attrib_id] + CONFLIT_DE_CADRES explicite
 * ==============================================================================
 */
#ifndef ALIX_VARS_H
#define ALIX_VARS_H

#include <stdint.h>
#include <string.h>

/* Arity (2 bits) */
#define AVAR_ARITY_MONADIC   1u
#define AVAR_ARITY_DYADIC    2u
#define AVAR_ARITY_INCIDENCE 3u

/* Domain classes (6 bits, 0..63) — séparation moniste vs pluraliste */
#define AVAR_DOM_UNKNOWN     0u
#define AVAR_DOM_PHYS        1u  /* moniste */
#define AVAR_DOM_BIO         2u  /* moniste */
#define AVAR_DOM_CHEM        3u  /* moniste */
#define AVAR_DOM_LOGIC       4u  /* moniste */
#define AVAR_DOM_SOCIAL      16u /* pluraliste */
#define AVAR_DOM_ECON        17u /* pluraliste */
#define AVAR_DOM_LEGAL       18u /* pluraliste */
#define AVAR_DOM_PHILO       19u /* pluraliste */
#define AVAR_DOM_POLITICAL   20u /* pluraliste */

static inline int alix_dom_is_pluralist(uint8_t dom) {
    return (dom >= 16u && dom <= 31u) ? 1 : 0;
}

/* Node kinds & relation-node subtypes */
#define AVAR_NK_ENTITY        0u
#define AVAR_NK_RELATION_NODE 1u
#define AVAR_NK_ATTRIB        2u

#define AVAR_RT_NONE          0u
#define AVAR_RT_FIELD         1u /* Bourdieu : espace de positions (repère, jamais sac!) */
#define AVAR_RT_SYSTEM        2u /* Luhmann  : clôture opérationnelle par code binaire */
#define AVAR_RT_COLLECTIVE    3u /* Latour   : cas dégénéré (graphe pur recommandé) */

/* Lexique fermé d'aspects (physique/bio 1..39, social/relationnel 40..63, incidence 64..79) */
enum {
    ASP_NONE              = 0,
    /* Physique / Biologie (monadiques ordonnés) */
    ASP_QUANTITE          = 1,
    ASP_CONCENTRATION     = 2,
    ASP_TAUX              = 3,
    ASP_EXPRESSION        = 4,
    ASP_INTENSITE         = 5,
    ASP_TEMPERATURE       = 6,
    ASP_PRESSION          = 7,
    ASP_DENSITE           = 8,
    ASP_FREQUENCE         = 9,
    ASP_ACTIVITE          = 10,
    ASP_CROISSANCE        = 11,
    /* Social relationnel (exige arity >= 2 ; refusé en monadique -> ABST_TYPAGE !) */
    ASP_SOCIAL_POUVOIR    = 40,
    ASP_SOCIAL_LEGITIMITE = 41,
    ASP_SOCIAL_DOMINATION = 42,
    ASP_SOCIAL_INEGALITE  = 43,
    ASP_SOCIAL_CAPITAL    = 44,
    ASP_SOCIAL_RECONNAIS  = 45,
    ASP_SOCIAL_COHESION   = 46,
    ASP_SOCIAL_ALIENATION = 47,
    /* Rôles d'incidence (arity == 3 -> vers RELATION_NODE) */
    ASP_POSITION_IN       = 64, /* Bourdieu : agent -> FIELD */
    ASP_CAPITAL_IN        = 65, /* Bourdieu : capital -> FIELD */
    ASP_LUTTE_IN          = 66, /* Bourdieu : enjeu/lutte -> FIELD */
    ASP_OPERATION_OF      = 67, /* Luhmann  : operation -> SYSTEM */
    ASP_CONTIENT          = 68  /* INTERDIT sur FIELD (invariant I2 Bourdieu!) */
};

static inline int alix_aspect_requires_relational(uint8_t asp) {
    return (asp >= 40u && asp <= 63u) ? 1 : 0;
}

/* Edge flags (16 bits) */
#define AVAR_FL_ORDERED   (1u << 0)
#define AVAR_FL_MONO      (1u << 1)
#define AVAR_FL_SIGN_NEG  (1u << 2)
#define AVAR_FL_INCIDENCE (1u << 3)

#pragma pack(push, 1)
typedef struct {
    uint32_t target_id;  /* 4 o */
    uint8_t  aspect_id;  /* 1 o */
    uint8_t  arity_dom;  /* 1 o : [0..1] arity, [2..7] domain_class */
    uint16_t flags;      /* 2 o */
} AlixVarEdge8;          /* EXACTEMENT 8 OCTETS */

typedef struct {
    uint8_t  node_kind;
    uint8_t  rel_type;
    uint8_t  domain_class;
    uint8_t  code_id;
    uint16_t attrib_id;
    uint16_t reserved;
} AlixVarNodeMeta;       /* EXACTEMENT 8 OCTETS */
#pragma pack(pop)

typedef char _chk_avar_edge8[sizeof(AlixVarEdge8)   == 8 ? 1 : -1];
typedef char _chk_avar_meta8[sizeof(AlixVarNodeMeta) == 8 ? 1 : -1];

static inline uint8_t avar_pack_ad(uint8_t arity, uint8_t dom) {
    return (uint8_t)((arity & 0x03u) | ((dom & 0x3Fu) << 2));
}
static inline uint8_t avar_get_arity(const AlixVarEdge8 *e) { return (uint8_t)(e->arity_dom & 0x03u); }
static inline uint8_t avar_get_dom(const AlixVarEdge8 *e)   { return (uint8_t)((e->arity_dom >> 2) & 0x3Fu); }

/* Codes de validation statique / runtime */
enum {
    AVAR_OK                        = 0,
    AVAR_ERR_INCIDENCE_NOT_RELNODE = 1, /* I1: arity=3 doit viser un RELATION_NODE depuis ENTITY */
    AVAR_ERR_BOURDIEU_FIELD_SAC    = 2, /* I2: ASP_CONTIENT interdit sur FIELD */
    AVAR_ERR_LUHMANN_CLOSURE       = 3, /* I3: domaine incompatible ou multi-systeme */
    AVAR_ERR_MONADIC_SOCIAL_TRAP   = 4, /* ABST_TYPAGE : variable sociale forcée en monadique */
    AVAR_ERR_INTER_DOMAIN_CONTAM   = 5  /* G1/G8 : contamination inter-domaines */
};

/* Vérification complète d'une arête (build-time + query-time) */
static inline int alix_var_validate_edge(
    const AlixVarNodeMeta *src_m,
    const AlixVarNodeMeta *dst_m,
    const AlixVarEdge8    *e,
    uint32_t               src_op_of_count
) {
    uint8_t ar  = avar_get_arity(e);
    uint8_t dom = avar_get_dom(e);

    /* Interdiction du moule monadique sur un aspect social relationnel -> ABST_TYPAGE ! */
    if (ar == AVAR_ARITY_MONADIC && alix_aspect_requires_relational(e->aspect_id)) {
        return AVAR_ERR_MONADIC_SOCIAL_TRAP;
    }

    /* Barrière inter-domaines (G1/G8 conservée + couplage structurel intra-pluraliste) :
     *   - Moniste <-> Pluraliste : TOUJOURS interdit (ex: Bio <-> Social = darwinisme social)
     *   - ASP_OPERATION_OF (Luhmann I3) : clôture stricte au même sous-domaine exact
     *   - Intra-pluraliste (SOCIAL <-> ECON <-> LEGAL <-> POLITICAL) hors OPERATION_OF : couplage autorisé */
    if (src_m->domain_class != AVAR_DOM_UNKNOWN && dst_m->domain_class != AVAR_DOM_UNKNOWN &&
        src_m->domain_class != dst_m->domain_class) {
        int both_plural = alix_dom_is_pluralist(src_m->domain_class) && alix_dom_is_pluralist(dst_m->domain_class);
        if (!both_plural || e->aspect_id == ASP_OPERATION_OF) {
            return AVAR_ERR_INTER_DOMAIN_CONTAM;
        }
    }

    /* Invariant I1 : arity=3 => ENTITY -> RELATION_NODE */
    if (ar == AVAR_ARITY_INCIDENCE) {
        if (src_m->node_kind != AVAR_NK_ENTITY || dst_m->node_kind != AVAR_NK_RELATION_NODE) {
            return AVAR_ERR_INCIDENCE_NOT_RELNODE;
        }
    }

    /* Invariant I2 (Bourdieu) : le champ est un repère, jamais un sac CONTIENT */
    if (dst_m->node_kind == AVAR_NK_RELATION_NODE && dst_m->rel_type == AVAR_RT_FIELD &&
        e->aspect_id == ASP_CONTIENT) {
        return AVAR_ERR_BOURDIEU_FIELD_SAC;
    }

    /* Invariant I3 (Luhmann) : clôture opérationnelle stricte */
    if (e->aspect_id == ASP_OPERATION_OF) {
        if (dst_m->node_kind != AVAR_NK_RELATION_NODE || dst_m->rel_type != AVAR_RT_SYSTEM ||
            src_m->domain_class != dst_m->domain_class || dom != dst_m->domain_class ||
            src_op_of_count > 1u) {
            return AVAR_ERR_LUHMANN_CLOSURE;
        }
    }

    return AVAR_OK;
}

/* --- VERDICT PLURALISTE INDEXÉ PAR CADRE (`VERDICT[attrib_id]`) --- */
#define ALIX_MAX_FRAME_VERDICTS 8

typedef struct {
    uint16_t attrib_id;   /* Cadre théorique (ex: 1=Marx, 2=Weber, 3=Durkheim, 4=Bourdieu) */
    int8_t   stance;      /* +1=CONFIRME, -1=REFUTE, 0=ABSTENTION */
    float    confidence;
} AlixFrameVerdict;

typedef struct {
    int              is_pluralist;
    int              conflict_detected; /* 1 si >=2 cadres ont des stances opposées (+1 vs -1) */
    int              frame_count;
    AlixFrameVerdict frames[ALIX_MAX_FRAME_VERDICTS];
} AlixPluralVerdict;

static inline void alix_plural_eval(AlixPluralVerdict *pv) {
    int has_pos = 0, has_neg = 0;
    for (int i = 0; i < pv->frame_count; i++) {
        if (pv->frames[i].stance > 0 && pv->frames[i].confidence >= 0.50f) has_pos = 1;
        if (pv->frames[i].stance < 0 && pv->frames[i].confidence >= 0.50f) has_neg = 1;
    }
    pv->conflict_detected = (has_pos && has_neg) ? 1 : 0;
}

#endif /* ALIX_VARS_H */
