/*
 * ==============================================================================
 *  CARTOUCHE #3 — MOTEUR DE CHAMP DÉDUCTIF EN C99 PUR (v2 — FUSION PAR HASH64)
 * ==============================================================================
 *  Parallèle non-neuronal aux couches d'attention/propagation d'un réseau :
 *    - Tous les 9 shards factuels (4,77M nœuds / 9,24M arêtes) sont FUSIONNÉS
 *      dans un seul Champ Déductif indexé par `node_hash` (nh64), donc
 *      `sunlight` (shard 6) + `plant` (shard 2) + `glucose` (shard 7) convergent
 *      sur la MÊME cellule de champ (`src_mask` porte AND multi-sources !).
 *    - Propagation dirigée typée (Couche 0 -> Couche 1 -> Couche 2) avec
 *      inhibition sur CONTREDIT et amortissement IDF-degré des hubs.
 *    - Rétro-cohérence C -> Q (top-k liens les plus forts, anti-biais degré).
 *    - Inhibition latérale inter-choix (contraste net entre C_0..C_3).
 * ==============================================================================
 */
#include <math.h>
#include <stdlib.h>
#include <string.h>

#include "alix_kernel.h"
#include "alix_blake2b.h"

#define KSIL_MAX_SHARDS        128
#define KSIL_FLAG_SANCTUARY    2
#define KSIL_EDGE_VALID        1
#define KSIL_EDGE_CONTRADICTED 2
#define KSIL_REL_CONTREDIT     4

#pragma pack(push, 1)
typedef struct {
    char     magic[8];
    uint16_t shard_id;
    uint16_t shard_flags;
    uint32_t node_cap;
    uint32_t edge_cap;
    uint32_t node_cnt;
    uint32_t edge_cnt;
    uint32_t ht_cap;
    uint8_t  reserved[32];
} _DFHdrV4;

typedef struct {
    int32_t  first_edge;
    uint32_t degree;
    uint8_t  flags;
    uint8_t  pad0[3];
    uint64_t simhash64;
    uint64_t node_hash;
    uint8_t  pad1[4];
} _DFNodeV4;

typedef struct {
    uint64_t edge_uid;
    int32_t  src_local;
    int32_t  next_edge;
    uint64_t dst_global;
    uint8_t  rel;
    uint8_t  flags;
    uint16_t hops;
    float    weight;
    uint8_t  pad[4];
    uint32_t hits;
} _DFEdgeV4;

typedef struct {
    uint64_t nh64;
    uint32_t slot;
    uint32_t flags;
} _DFHtV4;
#pragma pack(pop)

typedef struct {
    void    *hFile;
    void    *hMap;
    void    *view;
    uint64_t size;
} _DFWinMMap;

typedef struct {
    int               loaded;
    uint16_t          shard_id;
    uint16_t          shard_flags;
    char              stem[128];
    _DFWinMMap        m_bin, m_ht, m_soff, m_str;
    const _DFHdrV4   *hdr;
    const _DFNodeV4  *nodes;
    const _DFEdgeV4  *edges;
    const _DFHtV4    *ht;
    const uint64_t   *soff;
    const char       *str_base;
} _DFShardV4;

typedef struct {
    _DFShardV4    shards[KSIL_MAX_SHARDS];
    uint16_t      order[KSIL_MAX_SHARDS];
    int           shard_count;
    AlixCartStats stats;
    double        qpc_to_us;
} _DFKsilCtx;

typedef struct {
    AlixKernel     kernel;
    AlixCartridge *graph_cart;
} _DFEngineHandle;

/* Champ unifié indexé par `node_hash` (nh64) : fusionne les 9 shards en un seul espace */
#define FIELD_CAP  16384
#define FIELD_MASK (FIELD_CAP - 1)

typedef struct {
    uint64_t nh64;      /* 0 = vide */
    float    energy;    /* activation positive cumulée */
    float    inhib;     /* inhibition cumulée (CONTREDIT) */
    uint16_t src_mask;  /* bitmask des concepts sources distincts de Q */
    uint8_t  min_layer; /* couche minimale d'atteinte (0..2) */
    uint8_t  pad;
} FieldCell;

static inline int popcount16(uint16_t x) {
    int c = 0;
    while (x) { x &= (uint16_t)(x - 1); c++; }
    return c;
}

static inline int df_ht_lookup(const _DFShardV4 *sh, uint64_t nh, uint32_t *out_slot) {
    uint32_t cap = sh->hdr->ht_cap;
    if (cap == 0) return 0;
    uint32_t mask = cap - 1;
    uint32_t idx  = (uint32_t)(nh & mask);
    for (uint32_t step = 0; step < cap; step++) {
        const _DFHtV4 *e = &sh->ht[idx];
        if (e->nh64 == 0) return 0;
        if (e->nh64 == nh && e->flags == 1) {
            *out_slot = e->slot;
            return 1;
        }
        idx = (idx + 1) & mask;
    }
    return 0;
}

static inline const _DFNodeV4 *df_get_node(const _DFKsilCtx *ctx, uint64_t gid, uint16_t *out_sid) {
    uint16_t sid = (uint16_t)((gid >> 32) & 0xFFFFU);
    uint32_t loc = (uint32_t)(gid & 0xFFFFFFFFU);
    if (sid >= KSIL_MAX_SHARDS || !ctx->shards[sid].loaded) return NULL;
    const _DFShardV4 *sh = &ctx->shards[sid];
    if ((sh->shard_flags & KSIL_FLAG_SANCTUARY) || loc >= sh->hdr->node_cnt) return NULL;
    if (out_sid) *out_sid = sid;
    return &sh->nodes[loc];
}

static inline float df_rel_weight(uint8_t rel, int intent) {
    float base = 0.35f;
    switch (rel) {
        case 1:  base = 1.25f; break; /* IMPLIQUE */
        case 2:  base = 1.05f; break; /* EGAL_A */
        case 3:  base = 1.35f; break; /* CAUSE */
        case 4:  return -1.40f;       /* CONTREDIT */
        case 5:  base = 1.15f; break; /* IS_A */
        case 6:  base = 1.10f; break; /* PART_OF */
        case 7:  base = 1.15f; break; /* USED_FOR */
        case 8:  base = 0.35f; break; /* RELATED_TO */
        case 9:  base = 0.65f; break; /* WIKILINK */
        case 10: base = 0.90f; break; /* CODE_LINK */
        case 11: base = 0.70f; break; /* IN_DOMAIN */
        case 12: base = 0.35f; break; /* HAS_TAG */
        default: base = 0.25f; break;
    }
    if (intent == ALIX_INTENT_CAUSAL    && (rel == 1 || rel == 3)) base *= 1.45f;
    if (intent == ALIX_INTENT_TAXONOMIC && (rel == 5 || rel == 6 || rel == 2)) base *= 1.40f;
    if (intent == ALIX_INTENT_FUNCTION  && (rel == 7 || rel == 3)) base *= 1.40f;
    return base;
}

static inline float df_shard_gain(uint16_t sid) {
    switch (sid) {
        case 6:  return 1.25f; /* Physique & Logique */
        case 90: return 1.28f; /* V13.0 GenericsKB-Best */
        case 91: return 1.25f; /* V13.0 Wiki + Manuels SVO */
        case 92: return 1.20f; /* V13.0 ATOMIC-2020 Causal */
        case 93: return 1.28f; /* V13.0 GenericsKB-Best */
        case 94: return 1.28f; /* V13.0 WordNet 3.1 complet */
        case 95: return 1.25f; /* V12.2 ArXiv SVO (31.6k) */
        case 96: return 1.25f; /* V12.1 Cathedrale SVO (9.3k) */
        case 7:  return 1.20f; /* Savoir Universel */
        case 17: return 1.18f; /* Appris Zeros propre */
        case 5:  return 1.10f; /* Memoire Vivante */
        case 0:  return 1.05f; /* Coeur Identite */
        case 8:  return 1.05f; /* Causal FR */
        case 9:  return 1.00f; /* Nominal FR */
        case 4:  return 0.95f; /* Code AST */
        case 1:  return 0.85f; /* Exocerveau */
        case 3:  return 0.78f; /* Sciences / ArXiv / PubMed */
        case 2:  return 0.72f; /* ConceptNet */
        case 97: return 0.00f; /* Lexique bilingue : réservé au CSR V12 */
        case 98: return 0.00f; /* Ancien lexique bilingue */
        default: return 0.60f;
    }
}

static FieldCell *field_upsert(FieldCell *tbl, uint64_t nh, float d_energy, float d_inhib,
                               uint16_t src_mask, uint8_t layer) {
    if (nh == 0) return NULL;
    uint32_t idx = (uint32_t)(nh & FIELD_MASK);
    for (int i = 0; i < 48; i++) {
        if (tbl[idx].nh64 == 0) {
            tbl[idx].nh64      = nh;
            tbl[idx].energy    = d_energy;
            tbl[idx].inhib     = d_inhib;
            tbl[idx].src_mask  = src_mask;
            tbl[idx].min_layer = layer;
            return &tbl[idx];
        }
        if (tbl[idx].nh64 == nh) {
            tbl[idx].energy   += d_energy;
            tbl[idx].inhib    += d_inhib;
            tbl[idx].src_mask |= src_mask;
            if (layer < tbl[idx].min_layer) tbl[idx].min_layer = layer;
            return &tbl[idx];
        }
        idx = (idx + 1) & FIELD_MASK;
    }
    return NULL;
}

static const FieldCell *field_find(const FieldCell *tbl, uint64_t nh) {
    if (nh == 0) return NULL;
    uint32_t idx = (uint32_t)(nh & FIELD_MASK);
    for (int i = 0; i < 48; i++) {
        if (tbl[idx].nh64 == 0) return NULL;
        if (tbl[idx].nh64 == nh) return &tbl[idx];
        idx = (idx + 1) & FIELD_MASK;
    }
    return NULL;
}

/* Propage une couche à partir des `gid` de la frontière vers le champ fusionné par `nh64` */
static void propagate_layer(const _DFKsilCtx *ctx, FieldCell *field,
                            const uint64_t *frontier_gids, int n_frontier,
                            uint8_t next_layer, float decay, int intent,
                            uint64_t *next_gids, int *out_n_next, int max_next) {
    int n_next = 0;
    for (int f = 0; f < n_frontier; f++) {
        uint16_t sid = 0;
        const _DFNodeV4 *un = df_get_node(ctx, frontier_gids[f], &sid);
        if (!un) continue;
        const _DFShardV4 *sh = &ctx->shards[sid];

        const FieldCell *uc = field_find(field, un->node_hash);
        if (!uc || uc->energy < 0.04f) continue;

        uint32_t u_deg = un->degree;
        if (next_layer >= 2 && u_deg > 220) continue;

        float sg = df_shard_gain(sid);
        float u_base = uc->energy * decay * sg / log2f(3.0f + (float)u_deg);
        uint16_t umask = uc->src_mask;

        int32_t e_idx = un->first_edge;
        int guard = 0;
        int max_fanout = (next_layer == 1) ? 140 : 40;
        while (e_idx >= 0 && (uint32_t)e_idx < sh->hdr->edge_cnt && guard < max_fanout) {
            const _DFEdgeV4 *e = &sh->edges[e_idx];
            e_idx = e->next_edge;
            guard++;
            if (e->flags != KSIL_EDGE_VALID && e->flags != KSIL_EDGE_CONTRADICTED) continue;

            uint16_t vsid = 0;
            const _DFNodeV4 *vn = df_get_node(ctx, e->dst_global, &vsid);
            if (!vn || vn->node_hash == 0) continue;

            float rw = df_rel_weight(e->rel, intent);
            if (e->flags == KSIL_EDGE_CONTRADICTED || rw < 0.0f) {
                float inh = u_base * fabsf(rw) * e->weight;
                field_upsert(field, vn->node_hash, 0.0f, inh, umask, next_layer);
                continue;
            }

            float delta = u_base * rw * e->weight * (1.25f / log2f(3.5f + (float)vn->degree));
            if (delta < 0.012f) continue;

            FieldCell *vc = field_upsert(field, vn->node_hash, delta, 0.0f, umask, next_layer);
            if (vc && next_gids && n_next < max_next && vc->min_layer == next_layer && vn->degree <= 220) {
                next_gids[n_next++] = e->dst_global;
            }
        }
    }
    if (out_n_next) *out_n_next = n_next;
}

ALIX_API int alix_engine_deductive_qcm(
    void                 *handle,
    const char          **q_terms,
    int                   n_q,
    int                   intent_flags,
    int                   n_choices,
    const char          **c_terms_flat,
    const int            *c_offsets,
    const int            *c_counts,
    AlixDeductiveScoreC  *out_scores
) {
    if (!handle || !out_scores || n_choices <= 0) return -1;
    memset(out_scores, 0, (size_t)n_choices * sizeof(AlixDeductiveScoreC));
    if (n_q <= 0 || !q_terms) return 0;

    _DFEngineHandle *eh = (_DFEngineHandle *)handle;
    const _DFKsilCtx *ctx = (const _DFKsilCtx *)eh->graph_cart->ctx;
    if (!ctx) return -2;

    if (n_q > 10) n_q = 10;
    uint64_t q_hashes[10];
    uint32_t q_tot_deg[10];
    for (int i = 0; i < n_q; i++) {
        q_hashes[i]  = alix_hash_label(q_terms[i]);
        q_tot_deg[i] = 0;
    }

    FieldCell *field = (FieldCell *)calloc(FIELD_CAP, sizeof(FieldCell));
    uint64_t  *f0    = (uint64_t  *)malloc(256 * sizeof(uint64_t));
    uint64_t  *f1    = (uint64_t  *)malloc(2048 * sizeof(uint64_t));
    if (!field || !f0 || !f1) { free(field); free(f0); free(f1); return -3; }

    /* Calcul du degré global par terme de Q (pour donner plus d'énergie aux termes rares) */
    for (int s = 0; s < ctx->shard_count; s++) {
        uint16_t sid = ctx->order[s];
        const _DFShardV4 *sh = &ctx->shards[sid];
        if (!sh->loaded || (sh->shard_flags & KSIL_FLAG_SANCTUARY)) continue;
        for (int i = 0; i < n_q; i++) {
            uint32_t sl = 0;
            if (df_ht_lookup(sh, q_hashes[i], &sl)) q_tot_deg[i] += sh->nodes[sl].degree;
        }
    }

    /* COUCHE 0 : Injection d'énergie pondérée par rareté (1 / log2(4 + total_deg)) */
    int n_f0 = 0;
    for (int i = 0; i < n_q; i++) {
        float rarity = 3.2f / log2f(4.0f + (float)q_tot_deg[i]);
        uint16_t smask = (uint16_t)(1U << i);
        field_upsert(field, q_hashes[i], rarity, 0.0f, smask, 0);
    }
    for (int s = 0; s < ctx->shard_count; s++) {
        uint16_t sid = ctx->order[s];
        const _DFShardV4 *sh = &ctx->shards[sid];
        if (!sh->loaded || (sh->shard_flags & KSIL_FLAG_SANCTUARY)) continue;
        for (int i = 0; i < n_q; i++) {
            uint32_t sl = 0;
            if (df_ht_lookup(sh, q_hashes[i], &sl)) {
                if (n_f0 < 256) f0[n_f0++] = (((uint64_t)sid) << 32) | (uint64_t)sl;
            }
        }
    }

    if (n_f0 == 0) {
        free(field); free(f0); free(f1);
        return 0;
    }

    /* COUCHE 1 : Propagation directe 1-saut */
    int n_f1 = 0;
    propagate_layer(ctx, field, f0, n_f0, 1, 1.00f, intent_flags, f1, &n_f1, 2048);

    /* COUCHE 2 : Propagation déductive 2-sauts (via nœuds spécifiques uniquement) */
    if (n_f1 > 0) {
        propagate_layer(ctx, field, f1, n_f1, 2, 0.50f, intent_flags, NULL, NULL, 0);
    }

    /* COUCHE DE SORTIE : Lecture du champ fusionné + rétro-cohérence anti-biais de degré */
    float raw_totals[16];
    if (n_choices > 16) n_choices = 16;

    for (int c = 0; c < n_choices; c++) {
        int off = c_offsets[c];
        int cnt = c_counts[c];
        if (cnt > 6) cnt = 6;

        float e_fwd   = 0.0f;
        float e_conv  = 0.0f;
        float e_back  = 0.0f;
        float e_inhib = 0.0f;
        int   conv_hits = 0;
        int   max_layer = 0;

        for (int j = 0; j < cnt; j++) {
            uint64_t ch = alix_hash_label(c_terms_flat[off + j]);

            /* 1. Résonance directe dans le champ FUSIONNÉ de Q (tous shards réunis !) */
            const FieldCell *cell = field_find(field, ch);
            if (cell && cell->min_layer >= 1) {
                int n_src = popcount16(cell->src_mask);
                float local_e = tanhf(cell->energy * 1.40f);
                e_fwd   += local_e;
                e_inhib += cell->inhib;
                if (cell->min_layer > max_layer) max_layer = cell->min_layer;
                if (n_src >= 2) {
                    conv_hits++;
                    e_conv += local_e * (0.65f * (float)(n_src - 1));
                }
            }

            /* 2. Rétro-cohérence C -> Q (top-3 liens les plus forts + sources distinctes de Q touchées) */
            float top_b[3] = {0.0f, 0.0f, 0.0f};
            uint16_t back_q_mask = 0;

            for (int s = 0; s < ctx->shard_count; s++) {
                uint16_t sid = ctx->order[s];
                const _DFShardV4 *sh = &ctx->shards[sid];
                if (!sh->loaded || (sh->shard_flags & KSIL_FLAG_SANCTUARY)) continue;

                uint32_t sl = 0;
                if (!df_ht_lookup(sh, ch, &sl)) continue;

                uint32_t c_deg = sh->nodes[sl].degree;
                float sg = df_shard_gain(sid);
                /* Fort amortissement du degré du choix pour empêcher les méga-hubs (ex: nucleus) de gagner au volume */
                float c_damp = sg / log2f(4.0f + (float)c_deg);

                int32_t e_idx = sh->nodes[sl].first_edge;
                int guard = 0;
                while (e_idx >= 0 && (uint32_t)e_idx < sh->hdr->edge_cnt && guard < 120) {
                    const _DFEdgeV4 *e = &sh->edges[e_idx];
                    e_idx = e->next_edge;
                    guard++;
                    if (e->flags != KSIL_EDGE_VALID && e->flags != KSIL_EDGE_CONTRADICTED) continue;

                    const _DFNodeV4 *dn = df_get_node(ctx, e->dst_global, NULL);
                    if (!dn) continue;
                    const FieldCell *target = field_find(field, dn->node_hash);
                    if (!target) continue;

                    float rw = df_rel_weight(e->rel, intent_flags);
                    if (e->flags == KSIL_EDGE_CONTRADICTED || rw < 0.0f) {
                        if (target->min_layer == 0) e_inhib += c_damp * fabsf(rw) * e->weight;
                        continue;
                    }

                    float sig = 0.0f;
                    if (target->min_layer == 0) {
                        /* Lien direct C -> terme de Q, pondéré par la rareté du terme de Q ! */
                        sig = c_damp * rw * e->weight * target->energy * 0.95f;
                        back_q_mask |= target->src_mask;
                    } else if (target->min_layer == 1 && target->energy > 0.06f) {
                        int n_src = popcount16(target->src_mask);
                        float mult = (n_src >= 2) ? 1.80f : 0.70f;
                        sig = c_damp * rw * e->weight * tanhf(target->energy) * 0.30f * mult;
                        if (n_src >= 2) back_q_mask |= target->src_mask;
                    }

                    if (sig > top_b[2]) {
                        top_b[2] = sig;
                        if (top_b[2] > top_b[1]) { float tmp = top_b[1]; top_b[1] = top_b[2]; top_b[2] = tmp; }
                        if (top_b[1] > top_b[0]) { float tmp = top_b[0]; top_b[0] = top_b[1]; top_b[1] = tmp; }
                    }
                }
            }
            int b_src = popcount16(back_q_mask);
            float b_sum = top_b[0] + 0.65f * top_b[1] + 0.40f * top_b[2];
            if (b_src >= 2) {
                conv_hits++;
                e_conv += 0.35f * (float)(b_src - 1) * tanhf(b_sum);
            }
            e_back += tanhf(b_sum);
        }

        float norm_c = sqrtf((float)(cnt > 0 ? cnt : 1));
        out_scores[c].field_energy     = e_fwd / norm_c;
        out_scores[c].convergence_mass = e_conv / norm_c;
        out_scores[c].backward_energy  = e_back / norm_c;
        out_scores[c].inhibition       = e_inhib / norm_c;
        out_scores[c].convergent_hits  = conv_hits;
        out_scores[c].active_layers    = max_layer;

        raw_totals[c] = (1.15f * out_scores[c].field_energy)
                      + (1.40f * out_scores[c].convergence_mass)
                      + (0.95f * out_scores[c].backward_energy)
                      - (1.25f * out_scores[c].inhibition);
    }

    /* INHIBITION LATÉRALE INTER-CHOIX */
    float mean = 0.0f;
    for (int c = 0; c < n_choices; c++) mean += raw_totals[c];
    mean /= (float)n_choices;

    float max_abs = 0.0f;
    for (int c = 0; c < n_choices; c++) {
        float d = raw_totals[c] - mean;
        if (fabsf(d) > max_abs) max_abs = fabsf(d);
    }
    for (int c = 0; c < n_choices; c++) {
        if (max_abs > 0.04f) {
            out_scores[c].contrasted_score = (raw_totals[c] - mean) / (max_abs + 0.15f);
        } else {
            out_scores[c].contrasted_score = 0.0f;
        }
    }

    free(field);
    free(f0);
    free(f1);
    return 0;
}
