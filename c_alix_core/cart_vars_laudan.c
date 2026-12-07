/*
 * ==============================================================================
 *  CARTOUCHE #9 — VARIABLES D'ÉTAT 8o, RÉIFICATION BIPARTIE & SIÈGES LAUDAN
 * ==============================================================================
 *  Implémentation C99 pure (`0` neurone, `0` GPU, `0` token) unifiant :
 *    - `alix_vars.h`   : AlixVarEdge8 (8 o), AlixVarNodeMeta (8 o), I1..I4
 *    - `alix_laudan.h` : Sièges révocables F1/B1/P1/Z1, horloge double-déclenchement,
 *                        réflexivité encadrée ALIX_ATTRIB_EPISTEMIC = 4095
 *    - `alix_zeros.h`  : Journalisation append-only 32 o de chaque rejet / révocation
 *    - Format binaire `ALIXVL01` (`alix_vars_laudan.bin`) pour persistance sub-ms
 * ==============================================================================
 */
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "alix_kernel.h"
#include "alix_vars.h"
#include "alix_laudan.h"
#include "alix_zeros.h"
#include "alix_blake2b.h"

#pragma pack(push, 1)
typedef struct {
    uint32_t     src_id;
    AlixVarEdge8 edge;   /* 8 o exact */
    float        weight;
} VLStoredEdge;          /* 16 o exact */

typedef struct {
    char           name[48];
    AlixFrameTrack track;
} VLFrameSlot;

typedef struct {
    char                  magic[8];  /* "ALIXVL01" */
    uint32_t              node_count;
    uint32_t              edge_count;
    uint32_t              frame_count;
    uint32_t              rejected_edges;
    uint32_t              err_monadic_trap;
    uint32_t              err_bourdieu_sac;
    uint32_t              err_luhmann_closure;
    uint32_t              err_inter_domain;
    uint32_t              err_incidence;
    AlixLaudanCalibration cal;
} VLFileHeader;
#pragma pack(pop)

typedef struct {
    /* Table de nœuds (croissance dynamique) */
    AlixVarNodeMeta *nodes;
    char           (*labels)[ALIX_VL_MAX_LABEL];
    uint32_t        *op_of_sys_id;  /* Système unique assigné (0xFFFFFFFF=aucun) — Invariant I3 Luhmann type vs occurrence */
    uint32_t         node_count;
    uint32_t         node_cap;

    /* Table d'arêtes validées */
    VLStoredEdge    *edges;
    uint32_t         edge_count;
    uint32_t         edge_cap;

    /* Compteurs de rejets (audit de falsification) */
    uint32_t         rejected_edges;
    uint32_t         err_monadic_trap;
    uint32_t         err_bourdieu_sac;
    uint32_t         err_luhmann_closure;
    uint32_t         err_inter_domain;
    uint32_t         err_incidence;

    /* Registre Laudan des cadres théoriques */
    AlixLaudanCalibration cal;
    VLFrameSlot      frames[ALIX_VL_MAX_FRAMES];
    uint32_t         frame_count;
} AlixVLStore;

static void vl_copy_str(char *dst, size_t dst_sz, const char *src) {
    if (!dst || dst_sz == 0) return;
    if (!src) { dst[0] = '\0'; return; }
    size_t n = strlen(src);
    if (n >= dst_sz) n = dst_sz - 1;
    memcpy(dst, src, n);
    dst[n] = '\0';
}

static int vl_find_frame_idx(const AlixVLStore *st, uint16_t attrib_id) {
    for (uint32_t i = 0; i < st->frame_count; i++) {
        if (st->frames[i].track.attrib_id == attrib_id) return (int)i;
    }
    return -1;
}

static int vl_ensure_node_cap(AlixVLStore *st, uint32_t need) {
    if (need <= st->node_cap) return 0;
    uint32_t new_cap = st->node_cap ? st->node_cap * 2u : 256u;
    while (new_cap < need) new_cap *= 2u;

    AlixVarNodeMeta *nn = (AlixVarNodeMeta *)realloc(st->nodes, new_cap * sizeof(AlixVarNodeMeta));
    char (*nl)[ALIX_VL_MAX_LABEL] = (char (*)[ALIX_VL_MAX_LABEL])realloc(st->labels, new_cap * ALIX_VL_MAX_LABEL);
    uint32_t *nc = (uint32_t *)realloc(st->op_of_sys_id, new_cap * sizeof(uint32_t));
    if (!nn || !nl || !nc) return -1;

    st->nodes = nn;
    st->labels = nl;
    st->op_of_sys_id = nc;
    st->node_cap = new_cap;
    return 0;
}

static int vl_ensure_edge_cap(AlixVLStore *st, uint32_t need) {
    if (need <= st->edge_cap) return 0;
    uint32_t new_cap = st->edge_cap ? st->edge_cap * 2u : 512u;
    while (new_cap < need) new_cap *= 2u;

    VLStoredEdge *ne = (VLStoredEdge *)realloc(st->edges, new_cap * sizeof(VLStoredEdge));
    if (!ne) return -1;
    st->edges = ne;
    st->edge_cap = new_cap;
    return 0;
}

static void vl_log_zero(
    const char *zeros_log_path,
    uint32_t src_id,
    uint32_t dst_id,
    uint8_t zero_kind,
    uint8_t stage,
    uint8_t atom_a,
    uint8_t atom_b,
    uint16_t domain_id,
    uint64_t q_hash
) {
    if (!zeros_log_path || !zeros_log_path[0]) return;
    AlixZeroLog zlog;
    if (alix_zlog_open(&zlog, zeros_log_path) == 0) {
        alix_zlog_append(&zlog, src_id, dst_id, zero_kind, stage, atom_a, atom_b, 0u, 0u, domain_id, q_hash);
        alix_zlog_close(&zlog);
    }
}

ALIX_API void *alix_vl_create(float tau_R, float tau_B, float tau_Z, uint32_t window_W) {
    AlixVLStore *st = (AlixVLStore *)calloc(1, sizeof(AlixVLStore));
    if (!st) return NULL;
    st->cal.tau_R = tau_R;
    st->cal.tau_B = tau_B;
    st->cal.tau_Z = tau_Z;
    st->cal.window_W = window_W;
    return st;
}

ALIX_API void alix_vl_close(void *vl_handle) {
    AlixVLStore *st = (AlixVLStore *)vl_handle;
    if (!st) return;
    free(st->nodes);
    free(st->labels);
    free(st->op_of_sys_id);
    free(st->edges);
    free(st);
}

ALIX_API void alix_vl_set_calibration(void *vl_handle, float tau_R, float tau_B, float tau_Z, uint32_t window_W) {
    AlixVLStore *st = (AlixVLStore *)vl_handle;
    if (!st) return;
    st->cal.tau_R = tau_R;
    st->cal.tau_B = tau_B;
    st->cal.tau_Z = tau_Z;
    st->cal.window_W = window_W;
}

ALIX_API int alix_vl_register_frame(void *vl_handle, uint16_t attrib_id, const char *name, int is_meta) {
    AlixVLStore *st = (AlixVLStore *)vl_handle;
    if (!st) return -1;
    int existing = vl_find_frame_idx(st, attrib_id);
    if (existing >= 0) {
        if (name && name[0]) vl_copy_str(st->frames[existing].name, sizeof(st->frames[existing].name), name);
        return existing;
    }
    if (st->frame_count >= ALIX_VL_MAX_FRAMES) return -2;

    uint32_t idx = st->frame_count++;
    VLFrameSlot *slot = &st->frames[idx];
    memset(slot, 0, sizeof(*slot));
    vl_copy_str(slot->name, sizeof(slot->name), name ? name : "unnamed");
    slot->track.attrib_id = attrib_id;
    slot->track.is_meta = (uint16_t)(is_meta ? 1u : 0u);
    slot->track.state = is_meta ? SEAT_ACTIVE : SEAT_OPINION;
    slot->track.ever_active = is_meta ? 1u : 0u;
    return (int)idx;
}

ALIX_API int alix_vl_add_node(
    void       *vl_handle,
    const char *label,
    uint8_t     node_kind,
    uint8_t     rel_type,
    uint8_t     domain_class,
    uint8_t     code_id,
    uint16_t    attrib_id,
    uint32_t   *out_node_id
) {
    AlixVLStore *st = (AlixVLStore *)vl_handle;
    if (!st) return -1;
    if (vl_ensure_node_cap(st, st->node_count + 1u) != 0) return -2;

    uint32_t id = st->node_count++;
    st->nodes[id].node_kind    = node_kind;
    st->nodes[id].rel_type     = rel_type;
    st->nodes[id].domain_class = domain_class;
    st->nodes[id].code_id      = code_id;
    st->nodes[id].attrib_id    = attrib_id;
    st->nodes[id].reserved     = 0u;
    vl_copy_str(st->labels[id], ALIX_VL_MAX_LABEL, label ? label : "");
    st->op_of_sys_id[id]       = 0xFFFFFFFFu;

    if (out_node_id) *out_node_id = id;
    return 0;
}

ALIX_API int alix_vl_add_edge(
    void       *vl_handle,
    uint32_t    src_id,
    uint32_t    dst_id,
    uint8_t     aspect_id,
    uint8_t     arity,
    uint8_t     domain_class,
    uint16_t    flags,
    float       weight,
    const char *zeros_log_path
) {
    AlixVLStore *st = (AlixVLStore *)vl_handle;
    if (!st || src_id >= st->node_count || dst_id >= st->node_count) return -100;

    AlixVarEdge8 e;
    e.target_id = dst_id;
    e.aspect_id = aspect_id;
    e.arity_dom = avar_pack_ad(arity, domain_class);
    e.flags     = flags;

    /* Invariant I3 Luhmann (type vs occurrence) :
     *   - Même dst_id réattesté plusieurs fois -> 1 seul système (valide)
     *   - Autre dst_id système distinct -> 2 systèmes (> 1 -> rejet I3) */
    uint32_t distinct_sys_cnt = 0u;
    if (aspect_id == ASP_OPERATION_OF) {
        if (st->op_of_sys_id[src_id] == 0xFFFFFFFFu || st->op_of_sys_id[src_id] == dst_id) {
            distinct_sys_cnt = 1u;
        } else {
            distinct_sys_cnt = 2u;
        }
    }
    int err = alix_var_validate_edge(&st->nodes[src_id], &st->nodes[dst_id], &e, distinct_sys_cnt);
    if (err != AVAR_OK) {
        st->rejected_edges++;
        switch (err) {
            case AVAR_ERR_MONADIC_SOCIAL_TRAP:   st->err_monadic_trap++;    break;
            case AVAR_ERR_BOURDIEU_FIELD_SAC:    st->err_bourdieu_sac++;    break;
            case AVAR_ERR_LUHMANN_CLOSURE:       st->err_luhmann_closure++; break;
            case AVAR_ERR_INTER_DOMAIN_CONTAM:   st->err_inter_domain++;    break;
            case AVAR_ERR_INCIDENCE_NOT_RELNODE: st->err_incidence++;       break;
            default: break;
        }
        uint64_t qh = alix_blake2b_64((const uint8_t *)st->labels[src_id], strlen(st->labels[src_id]));
        vl_log_zero(
            zeros_log_path,
            src_id, dst_id,
            ALIX_ABST_TYPAGE,
            ALIX_ZSTAGE_COMPOSE,
            aspect_id,
            (uint8_t)err,
            (uint16_t)domain_class,
            qh
        );
        return -err;
    }

    /* Dédoublonnage + renforcement borné si l'arête (src, dst, aspect, arity_dom) existe déjà */
    for (uint32_t i = 0; i < st->edge_count; i++) {
        VLStoredEdge *ex = &st->edges[i];
        if (ex->src_id == src_id && ex->edge.target_id == dst_id &&
            ex->edge.aspect_id == aspect_id && ex->edge.arity_dom == e.arity_dom) {
            float base = ex->weight > weight ? ex->weight : weight;
            float next_w = base + 0.02f * (1.0f - base);
            if (next_w > 0.92f) next_w = 0.92f;
            ex->weight = next_w;
            ex->edge.flags |= flags;
            return 0;
        }
    }

    if (vl_ensure_edge_cap(st, st->edge_count + 1u) != 0) return -101;
    uint32_t eidx = st->edge_count++;
    st->edges[eidx].src_id = src_id;
    st->edges[eidx].edge   = e;
    st->edges[eidx].weight = weight;
    if (aspect_id == ASP_OPERATION_OF && st->op_of_sys_id[src_id] == 0xFFFFFFFFu) {
        st->op_of_sys_id[src_id] = dst_id;
    }
    return 0;
}

ALIX_API int alix_vl_record_frame_event(
    void       *vl_handle,
    uint16_t    attrib_id,
    uint32_t    add_claims,
    uint32_t    add_cm_created,
    uint32_t    add_cm_resolved,
    uint32_t    add_ad_hoc,
    uint32_t    add_ext_bridges,
    uint32_t    add_emp_bridges,
    uint32_t    add_abst_temoin,
    const char *zeros_log_path
) {
    AlixVLStore *st = (AlixVLStore *)vl_handle;
    if (!st) return -1;
    int idx = vl_find_frame_idx(st, attrib_id);
    if (idx < 0) return -2;

    AlixFrameTrack *f = &st->frames[idx].track;
    AlixSeatState prev_state = f->state;

    f->ext_bridges_attested += add_ext_bridges;
    f->emp_bridges          += add_emp_bridges;
    f->abst_temoin_count    += add_abst_temoin;

    AlixSeatState next_state = alix_laudan_record_event(
        f, &st->cal, add_claims, add_cm_created, add_cm_resolved, add_ad_hoc
    );

    if (next_state != prev_state &&
        (next_state == SEAT_PROBATION || next_state == SEAT_REVOKED || next_state == SEAT_META_PROBATION)) {
        uint64_t qh = alix_blake2b_64((const uint8_t *)st->frames[idx].name, strlen(st->frames[idx].name));
        vl_log_zero(
            zeros_log_path,
            (uint32_t)attrib_id,
            (uint32_t)next_state,
            ALIX_ABST_TEMOIN,
            ALIX_ZSTAGE_VERDICT,
            (uint8_t)prev_state,
            (uint8_t)next_state,
            attrib_id,
            qh
        );
    }
    return (int)next_state;
}

ALIX_API int alix_vl_get_stats(void *vl_handle, AlixVLStatsC *out_stats) {
    AlixVLStore *st = (AlixVLStore *)vl_handle;
    if (!st || !out_stats) return -1;
    memset(out_stats, 0, sizeof(*out_stats));
    out_stats->node_count          = st->node_count;
    out_stats->edge_count          = st->edge_count;
    out_stats->rejected_edges      = st->rejected_edges;
    out_stats->err_monadic_trap    = st->err_monadic_trap;
    out_stats->err_bourdieu_sac    = st->err_bourdieu_sac;
    out_stats->err_luhmann_closure = st->err_luhmann_closure;
    out_stats->err_inter_domain    = st->err_inter_domain;
    out_stats->err_incidence       = st->err_incidence;
    out_stats->frame_count         = st->frame_count;

    for (uint32_t i = 0; i < st->frame_count; i++) {
        switch (st->frames[i].track.state) {
            case SEAT_ACTIVE:         out_stats->seats_active++;         break;
            case SEAT_PROBATION:      out_stats->seats_probation++;      break;
            case SEAT_OPINION:        out_stats->seats_opinion++;        break;
            case SEAT_REVOKED:        out_stats->seats_revoked++;        break;
            case SEAT_META_PROBATION: out_stats->seats_meta_probation++; break;
            default: break;
        }
    }
    return 0;
}

ALIX_API int alix_vl_list_frames(void *vl_handle, AlixVLFrameInfoC *out_frames, int max_frames) {
    AlixVLStore *st = (AlixVLStore *)vl_handle;
    if (!st || !out_frames || max_frames <= 0) return 0;
    int n = (int)st->frame_count;
    if (n > max_frames) n = max_frames;
    for (int i = 0; i < n; i++) {
        const VLFrameSlot *sl = &st->frames[i];
        const AlixFrameTrack *t = &sl->track;
        AlixVLFrameInfoC *o = &out_frames[i];
        memset(o, 0, sizeof(*o));
        o->attrib_id               = t->attrib_id;
        o->is_meta                 = t->is_meta;
        o->seat_state              = (int32_t)t->state;
        vl_copy_str(o->name, sizeof(o->name), sl->name);
        vl_copy_str(o->seat_name, sizeof(o->seat_name), alix_seat_name(t->state));
        o->claims_total            = t->claims_total;
        o->counter_models_total    = t->counter_models_total;
        o->counter_models_resolved = t->counter_models_resolved;
        o->ad_hoc_patches          = t->ad_hoc_patches;
        o->ext_bridges_attested    = t->ext_bridges_attested;
        o->emp_bridges             = t->emp_bridges;
        o->abst_temoin_count       = t->abst_temoin_count;
        o->consec_neg_windows      = t->consec_neg_windows;
        o->ever_active             = t->ever_active;
        o->res_ratio        = t->counter_models_total ? (float)t->counter_models_resolved / (float)t->counter_models_total : 0.0f;
        o->ext_bridge_ratio = t->claims_total ? (float)t->ext_bridges_attested / (float)t->claims_total : 0.0f;
        o->abst_temoin_ratio= t->claims_total ? (float)t->abst_temoin_count / (float)t->claims_total : 0.0f;
    }
    return n;
}

/*
 * Requête 2 sauts via RELATION_NODE (Bourdieu FIELD / Luhmann SYSTEM)
 * Applique strictement l'Invariant I4 : plusieurs arêtes traversant le MÊME RELATION_NODE
 * ne sont PAS indépendantes pour le Noisy-OR (on retient le meilleur chemin par RELATION_NODE).
 */
ALIX_API int alix_vl_query_2hop(
    void           *vl_handle,
    uint32_t        src_id,
    AlixVL2HopHitC *out_hits,
    int             max_hits,
    float          *out_noisy_or,
    int            *out_indep_relnodes
) {
    AlixVLStore *st = (AlixVLStore *)vl_handle;
    if (out_noisy_or) *out_noisy_or = 0.0f;
    if (out_indep_relnodes) *out_indep_relnodes = 0;
    if (!st || src_id >= st->node_count || !out_hits || max_hits <= 0) return 0;

    int hit_count = 0;
    uint32_t seen_rnodes[64];
    float    best_rnode_score[64];
    int      n_rnodes = 0;

    for (uint32_t i = 0; i < st->edge_count; i++) {
        const VLStoredEdge *e1 = &st->edges[i];
        if (e1->src_id != src_id) continue;
        uint32_t rn = e1->edge.target_id;
        if (rn >= st->node_count) continue;
        if (st->nodes[rn].node_kind != AVAR_NK_RELATION_NODE) continue;

        /* Chercher tous les pairs reliés au même RELATION_NODE */
        for (uint32_t j = 0; j < st->edge_count; j++) {
            const VLStoredEdge *e2 = &st->edges[j];
            if (e2->edge.target_id != rn || e2->src_id == src_id) continue;

            float w = e1->weight < e2->weight ? e1->weight : e2->weight; /* maillon faible */
            if (w < 0.0f) w = 0.0f;
            if (w > 1.0f) w = 1.0f;

            /* Dédoublonnage I4 par RELATION_NODE pour le Noisy-OR */
            int r_idx = -1;
            for (int r = 0; r < n_rnodes; r++) {
                if (seen_rnodes[r] == rn) { r_idx = r; break; }
            }
            if (r_idx < 0 && n_rnodes < 64) {
                seen_rnodes[n_rnodes] = rn;
                best_rnode_score[n_rnodes] = w;
                n_rnodes++;
            } else if (r_idx >= 0 && w > best_rnode_score[r_idx]) {
                best_rnode_score[r_idx] = w;
            }

            if (hit_count < max_hits) {
                AlixVL2HopHitC *h = &out_hits[hit_count++];
                memset(h, 0, sizeof(*h));
                h->peer_node_id = e2->src_id;
                h->rel_node_id  = rn;
                h->src_aspect   = e1->edge.aspect_id;
                h->peer_aspect  = e2->edge.aspect_id;
                h->rel_type     = st->nodes[rn].rel_type;
                h->domain_class = st->nodes[rn].domain_class;
                h->score        = w;
                vl_copy_str(h->peer_label, ALIX_VL_MAX_LABEL, st->labels[e2->src_id]);
                vl_copy_str(h->rel_label, ALIX_VL_MAX_LABEL, st->labels[rn]);
            }
        }
    }

    float prod = 1.0f;
    for (int r = 0; r < n_rnodes; r++) {
        prod *= (1.0f - best_rnode_score[r]);
    }
    if (out_noisy_or) *out_noisy_or = n_rnodes ? (1.0f - prod) : 0.0f;
    if (out_indep_relnodes) *out_indep_relnodes = n_rnodes;
    return hit_count;
}

/*
 * Évaluation pluraliste gouvernée par les sièges Laudan :
 *   - Seuls SEAT_ACTIVE et SEAT_PROBATION participent au VERDICT[cadre] & CONFLIT_DE_CADRES
 *   - SEAT_OPINION et SEAT_REVOKED restent visibles dans `entries` (zéro censure)
 *     mais sont exclus du calcul de conflit / verdict autorisé (zéro relativisme plat).
 */
ALIX_API int alix_vl_eval_plural(
    void                *vl_handle,
    uint8_t              domain_class,
    const uint16_t      *attrib_ids,
    const int8_t        *stances,
    const float         *confs,
    int                  n_claims,
    AlixVLPluralReportC *out_report
) {
    AlixVLStore *st = (AlixVLStore *)vl_handle;
    if (!st || !out_report) return -1;
    memset(out_report, 0, sizeof(*out_report));
    out_report->is_pluralist = alix_dom_is_pluralist(domain_class);
    if (!attrib_ids || !stances || !confs || n_claims <= 0) return 0;

    AlixPluralVerdict pv;
    memset(&pv, 0, sizeof(pv));
    pv.is_pluralist = out_report->is_pluralist;

    int limit = n_claims < 16 ? n_claims : 16;
    for (int i = 0; i < limit; i++) {
        uint16_t aid = attrib_ids[i];
        int fidx = vl_find_frame_idx(st, aid);
        AlixSeatState seat = (fidx >= 0) ? st->frames[fidx].track.state : SEAT_OPINION;
        const char *fname = (fidx >= 0) ? st->frames[fidx].name : "unregistered";

        AlixVLPluralEntryC *ent = &out_report->entries[out_report->entry_count++];
        ent->attrib_id  = aid;
        ent->stance     = stances[i];
        ent->seat_state = (int32_t)seat;
        ent->confidence = confs[i];
        vl_copy_str(ent->frame_name, sizeof(ent->frame_name), fname);
        vl_copy_str(ent->seat_name, sizeof(ent->seat_name), alix_seat_name(seat));

        if (seat == SEAT_ACTIVE || seat == SEAT_PROBATION) {
            out_report->active_count++;
            if (pv.frame_count < ALIX_MAX_FRAME_VERDICTS) {
                pv.frames[pv.frame_count].attrib_id  = aid;
                pv.frames[pv.frame_count].stance     = stances[i];
                pv.frames[pv.frame_count].confidence = confs[i];
                pv.frame_count++;
            }
        } else {
            out_report->outside_count++;
        }
    }

    alix_plural_eval(&pv);
    out_report->conflict_detected = pv.conflict_detected;
    return 0;
}

ALIX_API int alix_vl_save(void *vl_handle, const char *bin_path) {
    AlixVLStore *st = (AlixVLStore *)vl_handle;
    if (!st || !bin_path || !bin_path[0]) return -1;
    FILE *f = fopen(bin_path, "wb");
    if (!f) return -2;

    VLFileHeader hdr;
    memset(&hdr, 0, sizeof(hdr));
    memcpy(hdr.magic, "ALIXVL01", 8);
    hdr.node_count          = st->node_count;
    hdr.edge_count          = st->edge_count;
    hdr.frame_count         = st->frame_count;
    hdr.rejected_edges      = st->rejected_edges;
    hdr.err_monadic_trap    = st->err_monadic_trap;
    hdr.err_bourdieu_sac    = st->err_bourdieu_sac;
    hdr.err_luhmann_closure = st->err_luhmann_closure;
    hdr.err_inter_domain    = st->err_inter_domain;
    hdr.err_incidence       = st->err_incidence;
    hdr.cal                 = st->cal;

    fwrite(&hdr, sizeof(hdr), 1, f);
    if (st->node_count > 0) {
        fwrite(st->nodes, sizeof(AlixVarNodeMeta), st->node_count, f);
        fwrite(st->labels, ALIX_VL_MAX_LABEL, st->node_count, f);
        fwrite(st->op_of_sys_id, sizeof(uint32_t), st->node_count, f);
    }
    if (st->edge_count > 0) {
        fwrite(st->edges, sizeof(VLStoredEdge), st->edge_count, f);
    }
    if (st->frame_count > 0) {
        fwrite(st->frames, sizeof(VLFrameSlot), st->frame_count, f);
    }
    fclose(f);
    return 0;
}

ALIX_API void *alix_vl_load(const char *bin_path) {
    if (!bin_path || !bin_path[0]) return NULL;
    FILE *f = fopen(bin_path, "rb");
    if (!f) return NULL;

    VLFileHeader hdr;
    if (fread(&hdr, sizeof(hdr), 1, f) != 1 || memcmp(hdr.magic, "ALIXVL01", 8) != 0) {
        fclose(f);
        return NULL;
    }
    if (hdr.frame_count > ALIX_VL_MAX_FRAMES) {
        fclose(f);
        return NULL;
    }

    AlixVLStore *st = (AlixVLStore *)alix_vl_create(hdr.cal.tau_R, hdr.cal.tau_B, hdr.cal.tau_Z, hdr.cal.window_W);
    if (!st) { fclose(f); return NULL; }

    st->rejected_edges      = hdr.rejected_edges;
    st->err_monadic_trap    = hdr.err_monadic_trap;
    st->err_bourdieu_sac    = hdr.err_bourdieu_sac;
    st->err_luhmann_closure = hdr.err_luhmann_closure;
    st->err_inter_domain    = hdr.err_inter_domain;
    st->err_incidence       = hdr.err_incidence;

    if (hdr.node_count > 0) {
        if (vl_ensure_node_cap(st, hdr.node_count) != 0 ||
            fread(st->nodes, sizeof(AlixVarNodeMeta), hdr.node_count, f) != hdr.node_count ||
            fread(st->labels, ALIX_VL_MAX_LABEL, hdr.node_count, f) != hdr.node_count ||
            fread(st->op_of_sys_id, sizeof(uint32_t), hdr.node_count, f) != hdr.node_count) {
            fclose(f);
            alix_vl_close(st);
            return NULL;
        }
        st->node_count = hdr.node_count;
    }
    if (hdr.edge_count > 0) {
        if (vl_ensure_edge_cap(st, hdr.edge_count) != 0 ||
            fread(st->edges, sizeof(VLStoredEdge), hdr.edge_count, f) != hdr.edge_count) {
            fclose(f);
            alix_vl_close(st);
            return NULL;
        }
        st->edge_count = hdr.edge_count;
    }
    if (hdr.frame_count > 0) {
        if (fread(st->frames, sizeof(VLFrameSlot), hdr.frame_count, f) != hdr.frame_count) {
            fclose(f);
            alix_vl_close(st);
            return NULL;
        }
        st->frame_count = hdr.frame_count;
    }

    fclose(f);
    return st;
}
