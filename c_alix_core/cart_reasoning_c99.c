/*
 * ==============================================================================
 *  CARTOUCHE #2 — MOTEUR COMPLET DE RAISONNEMENT MULTI-SHARDS EN C99 PUR
 * ==============================================================================
 *  Exploite 100 % des shards factuels de AlixCerveauV4 (4,77M nœuds / 9,24M arêtes) :
 *    - Shard 0 : Coeur Identite (Tier 1)
 *    - Shard 1 : Exocerveau Obsidian (24k nœuds)
 *    - Shard 2 : ConceptNet 5.5 (1,16M nœuds, 3,37M arêtes)
 *    - Shard 3 : Sciences / ArXiv / PubMed / GitHub (3,21M nœuds, 5,34M arêtes)
 *    - Shard 4 : Code AST (4,7k nœuds)
 *    - Shard 5 : Memoire Vivante Tier 2
 *    - Shard 6 : Physique & Logique (23k nœuds)
 *    - Shard 7 : Savoir Universel Wiki+P17 (329k nœuds)
 *
 *  Anti-bruit natif C99 :
 *    1. Pondération forte des relations causales/taxonomiques vs RELATED_TO.
 *    2. Amortissement logarithmique des hubs (Adamic-Adar : 1 / log2(3 + deg)).
 *    3. Traversée 1-saut + 2-sauts filtrée + voisins rares partagés en < 100 µs.
 * ==============================================================================
 */
#include <math.h>
#include <stdlib.h>
#include <string.h>

#include "alix_kernel.h"
#include "alix_blake2b.h"

/* Accès interne rapide aux structures KSILSHD4 de cart_ksil_v4.c */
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
} _HdrV4;

typedef struct {
    int32_t  first_edge;
    uint32_t degree;
    uint8_t  flags;
    uint8_t  pad0[3];
    uint64_t simhash64;
    uint64_t node_hash;
    uint8_t  pad1[4];
} _NodeV4;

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
} _EdgeV4;

typedef struct {
    uint64_t nh64;
    uint32_t slot;
    uint32_t flags;
} _HtV4;
#pragma pack(pop)

typedef struct {
    void    *hFile;
    void    *hMap;
    void    *view;
    uint64_t size;
} _WinMMap;

typedef struct {
    int             loaded;
    uint16_t        shard_id;
    uint16_t        shard_flags;
    char            stem[128];
    _WinMMap        m_bin, m_ht, m_soff, m_str;
    const _HdrV4   *hdr;
    const _NodeV4  *nodes;
    const _EdgeV4  *edges;
    const _HtV4    *ht;
    const uint64_t *soff;
    const char     *str_base;
} _ShardV4;

typedef struct {
    _ShardV4      shards[KSIL_MAX_SHARDS];
    uint16_t      order[KSIL_MAX_SHARDS];
    int           shard_count;
    AlixCartStats stats;
    double        qpc_to_us;
} _KsilCtx;

static inline float rel_strength(uint8_t rel) {
    switch (rel) {
        case 1:  return 1.15f; /* IMPLIQUE */
        case 2:  return 1.05f; /* EGAL_A */
        case 3:  return 1.25f; /* CAUSE */
        case 4:  return -1.20f;/* CONTREDIT */
        case 5:  return 1.05f; /* IS_A */
        case 6:  return 1.00f; /* PART_OF */
        case 7:  return 1.00f; /* USED_FOR */
        case 8:  return 0.42f; /* RELATED_TO (amorti anti-bruit) */
        case 9:  return 0.65f; /* WIKILINK */
        case 10: return 0.85f; /* CODE_LINK */
        case 11: return 0.70f; /* IN_DOMAIN */
        case 12: return 0.45f; /* HAS_TAG */
        default: return 0.30f;
    }
}

static inline float shard_trust(uint16_t sid) {
    switch (sid) {
        case 0:  return 1.10f; /* Coeur Identite */
        case 5:  return 1.05f; /* Memoire Vivante */
        case 6:  return 1.15f; /* Physique & Logique */
        case 7:  return 1.10f; /* Savoir Universel (Wiki + P17) */
        case 1:  return 0.85f; /* Exocerveau */
        case 4:  return 0.90f; /* Code AST */
        case 3:  return 0.78f; /* Sciences / ArXiv / PubMed */
        case 2:  return 0.72f; /* ConceptNet */
        default: return 0.60f;
    }
}

static inline int _ht_lookup(const _ShardV4 *sh, uint64_t nh, uint32_t *out_slot) {
    uint32_t cap = sh->hdr->ht_cap;
    if (cap == 0) return 0;
    uint32_t mask = cap - 1;
    uint32_t idx  = (uint32_t)(nh & mask);
    for (uint32_t step = 0; step < cap; step++) {
        const _HtV4 *e = &sh->ht[idx];
        if (e->nh64 == 0) return 0;
        if (e->nh64 == nh && e->flags == 1) {
            *out_slot = e->slot;
            return 1;
        }
        idx = (idx + 1) & mask;
    }
    return 0;
}

static inline uint32_t _node_degree(const _KsilCtx *ctx, uint64_t gid) {
    uint16_t sid = (uint16_t)((gid >> 32) & 0xFFFFU);
    uint32_t loc = (uint32_t)(gid & 0xFFFFFFFFU);
    if (sid >= KSIL_MAX_SHARDS || !ctx->shards[sid].loaded) return 100;
    const _ShardV4 *sh = &ctx->shards[sid];
    if (loc >= sh->hdr->node_cnt) return 100;
    return sh->nodes[loc].degree;
}

/* Petite table de hachage sur la pile pour les voisins de Q (zéro malloc !) */
#define NB_HT_CAP  2048
#define NB_HT_MASK (NB_HT_CAP - 1)

typedef struct {
    uint64_t gid;   /* 0 = vide (on stocke gid+1) */
    float    w;     /* poids Adamic-Adar */
    uint8_t  rel;
} NbSlot;

static inline void nb_put(NbSlot *tbl, uint64_t gid, float w, uint8_t rel) {
    uint64_t k = gid + 1;
    uint32_t idx = (uint32_t)((k * 11400714819323198485ULL) >> 53) & NB_HT_MASK;
    for (int i = 0; i < 32; i++) {
        if (tbl[idx].gid == 0) {
            tbl[idx].gid = k;
            tbl[idx].w   = w;
            tbl[idx].rel = rel;
            return;
        }
        if (tbl[idx].gid == k) {
            if (w > tbl[idx].w) { tbl[idx].w = w; tbl[idx].rel = rel; }
            return;
        }
        idx = (idx + 1) & NB_HT_MASK;
    }
}

static inline const NbSlot *nb_get(const NbSlot *tbl, uint64_t gid) {
    uint64_t k = gid + 1;
    uint32_t idx = (uint32_t)((k * 11400714819323198485ULL) >> 53) & NB_HT_MASK;
    for (int i = 0; i < 32; i++) {
        if (tbl[idx].gid == 0) return NULL;
        if (tbl[idx].gid == k) return &tbl[idx];
        idx = (idx + 1) & NB_HT_MASK;
    }
    return NULL;
}

ALIX_API int alix_score_qcm_all_shards(
    AlixCartridge    *graph_cart,
    const char      **q_terms,
    int               n_q,
    const char      **c_terms,
    int               n_c,
    AlixChoiceScoreC *out_score
) {
    if (!graph_cart || !graph_cart->ctx || !out_score) return -1;
    memset(out_score, 0, sizeof(*out_score));
    if (n_q <= 0 || n_c <= 0) return 0;

    const _KsilCtx *ctx = (const _KsilCtx *)graph_cart->ctx;

    if (n_q > 8) n_q = 8;
    if (n_c > 6) n_c = 6;

    uint64_t q_hashes[8];
    uint64_t c_hashes[6];
    for (int i = 0; i < n_q; i++) q_hashes[i] = alix_hash_label(q_terms[i]);
    for (int j = 0; j < n_c; j++) c_hashes[j] = alix_hash_label(c_terms[j]);

    float best_direct = 0.0f;
    float sum_aa      = 0.0f;
    float max_contra  = 0.0f;
    int   shard_mask  = 0;
    int   shared_cnt  = 0;

    NbSlot q_nbs[NB_HT_CAP];

    /* Parcourt TOUS les shards factuels montés (0..7, hors sanctuaire imaginaire) */
    for (int s = 0; s < ctx->shard_count; s++) {
        uint16_t sid = ctx->order[s];
        const _ShardV4 *sh = &ctx->shards[sid];
        if (!sh->loaded || (sh->shard_flags & KSIL_FLAG_SANCTUARY)) continue;

        uint32_t q_slots[8];
        int nq_found = 0;
        for (int i = 0; i < n_q; i++) {
            uint32_t sl = 0;
            if (_ht_lookup(sh, q_hashes[i], &sl)) {
                q_slots[nq_found++] = sl;
            }
        }
        if (nq_found == 0) continue;

        uint32_t c_slots[6];
        int nc_found = 0;
        for (int j = 0; j < n_c; j++) {
            uint32_t sl = 0;
            if (_ht_lookup(sh, c_hashes[j], &sl)) {
                c_slots[nc_found++] = sl;
            }
        }
        if (nc_found == 0) continue;

        float sw = shard_trust(sid);
        int shard_hit = 0;
        memset(q_nbs, 0, sizeof(q_nbs));

        /* 1. Collecter les voisins sortants de Q dans ce shard + détecter 1-saut direct Q -> C */
        for (int i = 0; i < nq_found; i++) {
            uint32_t qs = q_slots[i];
            uint32_t q_deg = sh->nodes[qs].degree;
            float q_damp = 1.0f / log2f(4.0f + (float)q_deg);

            int32_t e_idx = sh->nodes[qs].first_edge;
            int guard = 0;
            while (e_idx >= 0 && (uint32_t)e_idx < sh->hdr->edge_cnt && guard < 160) {
                const _EdgeV4 *e = &sh->edges[e_idx];
                e_idx = e->next_edge;
                guard++;
                if (e->flags != KSIL_EDGE_VALID && e->flags != KSIL_EDGE_CONTRADICTED) continue;

                uint64_t dst = e->dst_global;
                uint16_t dsid = (uint16_t)((dst >> 32) & 0xFFFFU);
                uint32_t dloc = (uint32_t)(dst & 0xFFFFFFFFU);
                float rw = rel_strength(e->rel);

                /* 1-saut direct Q -> C ? */
                if (dsid == sid) {
                    for (int j = 0; j < nc_found; j++) {
                        if (dloc == c_slots[j] && qs != dloc) {
                            shard_hit = 1;
                            if (e->flags == KSIL_EDGE_CONTRADICTED || e->rel == KSIL_REL_CONTREDIT) {
                                float pen = sw * e->weight * 0.90f;
                                if (pen > max_contra) max_contra = pen;
                            } else {
                                float sc = sw * rw * e->weight * (0.65f + 1.20f * q_damp);
                                if (sc > best_direct) best_direct = sc;
                            }
                        }
                    }
                }

                /* Enregistrer voisin spécifique de Q pour Adamic-Adar + 2-sauts */
                if (e->flags == KSIL_EDGE_VALID && e->rel != KSIL_REL_CONTREDIT) {
                    uint32_t ndeg = _node_degree(ctx, dst);
                    if (ndeg <= 500) {
                        float aa_w = (sw * rw * e->weight) / log2f(3.0f + (float)ndeg);
                        nb_put(q_nbs, dst, aa_w, e->rel);
                    }
                }
            }
        }

        /* 2. Scanner les voisins sortants de C : 1-saut inverse C -> Q + Adamic-Adar (voisins partagés) */
        for (int j = 0; j < nc_found; j++) {
            uint32_t cs = c_slots[j];
            uint32_t c_deg = sh->nodes[cs].degree;
            float c_damp = 1.0f / log2f(4.0f + (float)c_deg);

            int32_t e_idx = sh->nodes[cs].first_edge;
            int guard = 0;
            while (e_idx >= 0 && (uint32_t)e_idx < sh->hdr->edge_cnt && guard < 160) {
                const _EdgeV4 *e = &sh->edges[e_idx];
                e_idx = e->next_edge;
                guard++;
                if (e->flags != KSIL_EDGE_VALID && e->flags != KSIL_EDGE_CONTRADICTED) continue;

                uint64_t dst = e->dst_global;
                uint16_t dsid = (uint16_t)((dst >> 32) & 0xFFFFU);
                uint32_t dloc = (uint32_t)(dst & 0xFFFFFFFFU);
                float rw = rel_strength(e->rel);

                /* 1-saut inverse C -> Q ? */
                if (dsid == sid) {
                    for (int i = 0; i < nq_found; i++) {
                        if (dloc == q_slots[i] && cs != dloc) {
                            shard_hit = 1;
                            if (e->flags == KSIL_EDGE_CONTRADICTED || e->rel == KSIL_REL_CONTREDIT) {
                                float pen = sw * e->weight * 0.90f;
                                if (pen > max_contra) max_contra = pen;
                            } else {
                                float sc = sw * rw * e->weight * (0.65f + 1.20f * c_damp);
                                if (sc > best_direct) best_direct = sc;
                            }
                        }
                    }
                }

                /* Voisin spécifique partagé (Adamic-Adar C99 sur tous les shards) */
                if (e->flags == KSIL_EDGE_VALID && e->rel != KSIL_REL_CONTREDIT) {
                    const NbSlot *hit = nb_get(q_nbs, dst);
                    if (hit) {
                        shard_hit = 1;
                        shared_cnt++;
                        float c_w = (sw * rw * e->weight) / log2f(3.0f + (float)c_deg);
                        sum_aa += hit->w * c_w;
                    }
                }
            }
        }

        if (shard_hit && sid < 31) shard_mask |= (1 << sid);
    }

    int m_shards = 0;
    for (int b = 0; b < 31; b++) if (shard_mask & (1 << b)) m_shards++;

    /* Compression douce d'Adamic-Adar pour qu'un nœud bavard n'écrase jamais la preuve directe */
    float aa_capped = log1pf(sum_aa * 4.5f) * 0.42f;
    float multi_bonus = (m_shards >= 2) ? 0.12f * (float)(m_shards - 1) : 0.0f;

    out_score->direct_score     = best_direct;
    out_score->adamic_adar      = aa_capped;
    out_score->contradiction    = max_contra;
    out_score->matched_shards   = m_shards;
    out_score->shared_neighbors = shared_cnt;
    out_score->total_score      = best_direct + aa_capped + multi_bonus - max_contra;
    return 0;
}

/* ==============================================================================
 *  API DE HAUT NIVEAU POUR PYTHON (ctypes) / APPLICATIONS EXTERNES
 * ==============================================================================
 */
typedef struct {
    AlixKernel     kernel;
    AlixCartridge *graph_cart;
} AlixEngineHandle;

ALIX_API void *alix_engine_open(const char *brain_dir) {
    AlixEngineHandle *h = (AlixEngineHandle *)calloc(1, sizeof(AlixEngineHandle));
    if (!h) return NULL;
    alix_kernel_init(&h->kernel);
    h->graph_cart = alix_cart_ksil_v4_create();
    if (!h->graph_cart || alix_kernel_mount(&h->kernel, h->graph_cart, brain_dir) != 0) {
        free(h->graph_cart);
        free(h);
        return NULL;
    }
    return (void *)h;
}

ALIX_API void alix_engine_close(void *handle) {
    if (!handle) return;
    AlixEngineHandle *h = (AlixEngineHandle *)handle;
    alix_kernel_shutdown(&h->kernel);
    free(h->graph_cart);
    free(h);
}

ALIX_API int alix_engine_score_choice(
    void             *handle,
    const char      **q_terms,
    int               n_q,
    const char      **c_terms,
    int               n_c,
    AlixChoiceScoreC *out_score
) {
    if (!handle) return -1;
    AlixEngineHandle *h = (AlixEngineHandle *)handle;
    return alix_score_qcm_all_shards(h->graph_cart, q_terms, n_q, c_terms, n_c, out_score);
}

ALIX_API int alix_engine_stats(void *handle, AlixCartStats *out) {
    if (!handle || !out) return -1;
    AlixEngineHandle *h = (AlixEngineHandle *)handle;
    return h->graph_cart->stats(h->graph_cart, out);
}
