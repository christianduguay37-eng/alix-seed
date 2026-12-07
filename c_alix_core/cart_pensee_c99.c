/*
 * ==============================================================================
 *  CARTOUCHE #8 v2.0 — MÉCANISME DE PENSÉE ALGÉBRIQUE 32 ATOMES + CSR DENSE
 * ==============================================================================
 *  Socle invariant d'échelle (9M comme 500M d'arêtes, 0 neurone, 0 GPU, 0 token) :
 *    - Table 32 atomes (ALIX_COMP[1024] = 4 Ko, FNV1a32 = 0x7B52C7B3, 0 non-assoc.)
 *    - Graphe de pensée dense bidirectionnel en mmap (`alix_think_csr.bin` ALIXCSR1)
 *    - Activation par intention (seul le sous-ensemble d'atomes pertinents est ouvert)
 *    - Gardes G1..G7 (dont G6 HUB sur in_deg/out_deg mesuré par build dans l'en-tête)
 *    - Confiance par maillon faible escompté : min_e(conf_e * gamma_atom)
 *    - Agrégation Noisy-OR sur chemins à nœuds intermédiaires DISJOINTS
 *    - Verdict strictement cross-shard : VERDICT (>=0.60 & >=2 disjoints & hors s02 seul)
 *      | HYPOTHESE (0.35..0.60 ou mono-shard) | ABSTENTION (<0.35 ou 0 chaîne légale)
 * ==============================================================================
 */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <ctype.h>
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "alix_kernel.h"
#include "alix_alg32.h"
#include "alix_zeros.h"
#include "alix_blake2b.h"

typedef struct {
    AlixKernel     kernel;
    AlixCartridge *graph_cart;
} _ThinkEngineHandle;

/* --- FORMAT BINAIRE ALIXCSR1 (`alix_think_csr.bin`) --- */
#pragma pack(push, 1)
typedef struct {
    char     magic[8];    /* "ALIXCSR1" */
    uint32_t n_dense;
    uint32_t n_edges;
    uint32_t hub_p999;
    uint32_t hub_p99;
    uint32_t ht_cap;
    uint32_t alg32_fnv;
    uint8_t  pad[32];
} CSRHeader;

typedef struct {
    uint64_t gid_p1;      /* gid + 1 (0 = vide) */
    uint32_t dense_id;
    uint32_t pad;
} CSRHtEntry;

typedef struct {
    uint32_t nbr;
    uint8_t  atom;
    uint8_t  src_shard;
    uint16_t attrib_id;
    float    conf;
} CSREdge;
#pragma pack(pop)

typedef struct {
    HANDLE            hFile, hMap;
    void             *view;
    uint64_t          size;
    uint32_t          n_dense, n_edges, hub_p999, hub_p99, ht_cap;
    const CSRHtEntry *ht;
    const uint64_t   *dense_to_gid;
    const uint32_t   *in_deg;
    const uint32_t   *out_deg;
    const uint32_t   *fwd_off;
    const CSREdge    *fwd_e;
    const uint32_t   *rev_off;
    const CSREdge    *rev_e;
    uint32_t          comp[1024];
} AlixCSRCtx;

ALIX_API void *alix_csr_open(const char *path) {
    if (!path) return NULL;
    HANDLE hf = CreateFileA(path, GENERIC_READ, FILE_SHARE_READ, NULL, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
    if (hf == INVALID_HANDLE_VALUE) return NULL;
    LARGE_INTEGER sz;
    if (!GetFileSizeEx(hf, &sz) || sz.QuadPart < 64) { CloseHandle(hf); return NULL; }
    HANDLE hm = CreateFileMappingA(hf, NULL, PAGE_READONLY, 0, 0, NULL);
    if (!hm) { CloseHandle(hf); return NULL; }
    void *v = MapViewOfFile(hm, FILE_MAP_READ, 0, 0, 0);
    if (!v) { CloseHandle(hm); CloseHandle(hf); return NULL; }

    const CSRHeader *hdr = (const CSRHeader *)v;
    if (memcmp(hdr->magic, "ALIXCSR1", 8) != 0 || hdr->alg32_fnv != ALIX_COMP_FNV32 || !hdr->ht_cap) {
        UnmapViewOfFile(v); CloseHandle(hm); CloseHandle(hf); return NULL;
    }

    AlixCSRCtx *ctx = (AlixCSRCtx *)calloc(1, sizeof(AlixCSRCtx));
    ctx->hFile    = hf; ctx->hMap = hm; ctx->view = v; ctx->size = (uint64_t)sz.QuadPart;
    ctx->n_dense  = hdr->n_dense;
    ctx->n_edges  = hdr->n_edges;
    ctx->hub_p999 = hdr->hub_p999;
    ctx->hub_p99  = hdr->hub_p99;
    ctx->ht_cap   = hdr->ht_cap;

    const uint8_t *ptr = (const uint8_t *)v + 64;
    ctx->ht           = (const CSRHtEntry *)ptr; ptr += (uint64_t)ctx->ht_cap * sizeof(CSRHtEntry);
    ctx->dense_to_gid = (const uint64_t *)ptr;   ptr += (uint64_t)ctx->n_dense * sizeof(uint64_t);
    ctx->in_deg       = (const uint32_t *)ptr;   ptr += (uint64_t)ctx->n_dense * sizeof(uint32_t);
    ctx->out_deg      = (const uint32_t *)ptr;   ptr += (uint64_t)ctx->n_dense * sizeof(uint32_t);
    ctx->fwd_off      = (const uint32_t *)ptr;   ptr += (uint64_t)(ctx->n_dense + 1) * sizeof(uint32_t);
    ctx->fwd_e        = (const CSREdge *)ptr;    ptr += (uint64_t)ctx->n_edges * sizeof(CSREdge);
    ctx->rev_off      = (const uint32_t *)ptr;   ptr += (uint64_t)(ctx->n_dense + 1) * sizeof(uint32_t);
    ctx->rev_e        = (const CSREdge *)ptr;

    alix_comp32_init(ctx->comp);
    if (alix_comp32_fnv1a(ctx->comp) != ALIX_COMP_FNV32) {
        alix_csr_close(ctx);
        return NULL;
    }
    return ctx;
}

ALIX_API void alix_csr_close(void *h) {
    AlixCSRCtx *c = (AlixCSRCtx *)h;
    if (!c) return;
    if (c->view) UnmapViewOfFile(c->view);
    if (c->hMap) CloseHandle(c->hMap);
    if (c->hFile) CloseHandle(c->hFile);
    free(c);
}

static inline int csr_gid_to_dense(const AlixCSRCtx *c, uint64_t gid, uint32_t *out_d) {
    if (!c) return 0;
    uint64_t target = gid + 1ULL;
    uint32_t mask = c->ht_cap - 1u;
    uint32_t s = (uint32_t)(((gid * 0x9E3779B97F4A7C15ULL) >> 32) & mask);
    for (uint32_t step = 0; step < 64; step++) {
        if (c->ht[s].gid_p1 == 0ULL) return 0;
        if (c->ht[s].gid_p1 == target) { *out_d = c->ht[s].dense_id; return 1; }
        s = (s + 1u) & mask;
    }
    return 0;
}

#define SEM_SYNONYM   (1U << 0)
#define SEM_ANTONYM   (1U << 1)
#define SEM_CAUSES    (1U << 6)
#define SEM_DISTINCT  (1U << 8)

static const char *const THINK_STOP[] = {
    "the","and","for","that","with","from","this","are","was","were","have","has","had",
    "what","which","who","whom","whose","when","where","why","how","does","did","can","could",
    "would","should","will","shall","may","might","into","onto","about","between","during",
    "after","before","above","below","under","over","than","then","there","their","they",
    "them","these","those","some","many","most","more","less","very","much","only","just",
    "also","both","each","other","such","being","been","make","makes","made","doesnt","dont",
    "les","des","une","dans","avec","pour","sur","sous","entre","par","qui","que","quoi",
    "dont","est","sont","etait","mais","donc","car","comme","plus","moins","tres","tout",
    "tous","toute","toutes","cette","ces","son","ses","leur","leurs","elle","ils","elles",
    "pourquoi","comment","quel","quelle","quels","quelles","selon","peut","doit","fait", NULL
};

static int think_is_stop(const char *w) {
    for (int i = 0; THINK_STOP[i] != NULL; i++) if (strcmp(w, THINK_STOP[i]) == 0) return 1;
    return 0;
}

static void clean_copy(char *dst, size_t dst_sz, const char *src) {
    if (!dst || dst_sz == 0) return;
    if (!src) { dst[0] = '\0'; return; }
    size_t i = 0;
    while (src[i] && i + 1 < dst_sz) {
        unsigned char c = (unsigned char)src[i];
        dst[i] = (c < 32) ? ' ' : (char)c;
        i++;
    }
    dst[i] = '\0';
}

static uint32_t detect_intent_and_mask(const char *q, const char *scale, char out[32], uint8_t *out_iid) {
    char low[512];
    size_t i = 0;
    while (q && q[i] && i < 511) { low[i] = (char)tolower((unsigned char)q[i]); i++; }
    low[i] = '\0';

    if (strstr(low, "should") || strstr(low, "ought") || strstr(low, "doit") || strstr(low, "faut")) {
        strcpy(out, "NORMATIF"); if (out_iid) *out_iid = 4;
        return ALIX_IMASK_NORMATIF;
    }
    if (strstr(low, "why") || strstr(low, "pourquoi") || strstr(low, "cause")) {
        strcpy(out, "CAUSE"); if (out_iid) *out_iid = 1;
        return ALIX_IMASK_CAUSAL | (1u << AT_EST_UN) | (1u << AT_PART_OF);
    }
    if (strstr(low, "how") || strstr(low, "comment") || strstr(low, "mechanism")) {
        strcpy(out, "MECANISME"); if (out_iid) *out_iid = 2;
        if (strcmp(scale, "MACRO") == 0 || strcmp(scale, "MESO") == 0) return ALIX_IMASK_SOCIAL | ALIX_IMASK_CAUSAL;
        return ALIX_IMASK_CAUSAL | ALIX_IMASK_TAXON;
    }
    if (strstr(low, "what is") || strstr(low, "define") || strstr(low, "relationship") || strstr(low, "qu'est")) {
        strcpy(out, "DEFINITION"); if (out_iid) *out_iid = 3;
        return ALIX_IMASK_TAXON | (1u << AT_IMPLIQUE) | (1u << AT_CONTREDIT) | (1u << AT_CAUSE);
    }
    strcpy(out, "ANALYSE_OUVERTE"); if (out_iid) *out_iid = 0;
    return ALIX_IMASK_ALL_THINK;
}

typedef struct {
    int      a_idx;
    int      b_idx;
    uint32_t mid_dense; /* 0xFFFFFFFF si 1 saut */
    uint8_t  r1;
    uint8_t  r2;
    uint8_t  comp_atom;
    uint8_t  sh1;
    uint8_t  sh2;
    float    conf;      /* maillon faible escompté : min(conf_e * gamma) */
} ValidPath;

/* Collecte jusqu'à max_out voisins sortants+entrants d'un nœud dense (filtrés par imask) */
static int gather_bidir_edges(const AlixCSRCtx *c, uint32_t d, uint32_t imask, CSREdge *out, int max_out) {
    int n = 0;
    uint32_t f0 = c->fwd_off[d], f1 = c->fwd_off[d + 1];
    for (uint32_t e = f0; e < f1 && n < max_out; e++) {
        uint8_t at = c->fwd_e[e].atom;
        if (at < 32 && ((imask >> at) & 1u)) out[n++] = c->fwd_e[e];
    }
    uint32_t r0 = c->rev_off[d], r1 = c->rev_off[d + 1];
    for (uint32_t e = r0; e < r1 && n < max_out; e++) {
        uint8_t at = c->rev_e[e].atom;
        if (at < 32 && ((imask >> at) & 1u)) out[n++] = c->rev_e[e];
    }
    return n;
}

ALIX_API int alix_engine_think(
    void               *engine_handle,
    void               *csr_handle,
    void               *inv_handle,
    void               *semlex_handle,
    const char         *zeros_log_path,
    const char         *question,
    AlixThoughtReportC *out_report
) {
    if (!engine_handle || !question || !out_report) return -1;
    memset(out_report, 0, sizeof(*out_report));

    LARGE_INTEGER freq, t0, t1;
    QueryPerformanceFrequency(&freq);
    QueryPerformanceCounter(&t0);

    _ThinkEngineHandle *eh = (_ThinkEngineHandle *)engine_handle;
    AlixCartridge *g = eh->graph_cart;
    const AlixCSRCtx *csr = (const AlixCSRCtx *)csr_handle;
    if (!g) return -1;

    AlixZeroLog zlog;
    int has_zlog = (zeros_log_path && zeros_log_path[0] && alix_zlog_open(&zlog, zeros_log_path) == 0);
    uint64_t q_hash = alix_blake2b_64(question, strlen(question));

    /* --- 1. LECTURE 128 BITS : ÉCHELLE, INTENTION, MASQUE D'ATOMES --- */
    AlixMot128 m128[64];
    uint64_t ph = 0;
    int n_m128 = alix_g64_encode_sentence_128(semlex_handle, question, m128, 64, &ph);
    int sc_cnt[5] = {0, 0, 0, 0, 0};
    for (int i = 0; i < n_m128; i++) {
        uint64_t sc = (m128[i].discourse >> 24) & 0x7ULL;
        if (sc >= 1 && sc <= 3) sc_cnt[sc]++;
    }
    uint16_t dom_id = 0;
    if (sc_cnt[3] >= sc_cnt[2] && sc_cnt[3] >= sc_cnt[1] && sc_cnt[3] > 0) { strcpy(out_report->scale, "MACRO"); dom_id = 3; }
    else if (sc_cnt[2] >= sc_cnt[1] && sc_cnt[2] > 0)                      { strcpy(out_report->scale, "MESO");  dom_id = 2; }
    else if (sc_cnt[1] > 0)                                                { strcpy(out_report->scale, "MICRO"); dom_id = 1; }
    else                                                                   { strcpy(out_report->scale, "GENERAL"); dom_id = 0; }

    uint8_t intent_id = 0;
    uint32_t imask = detect_intent_and_mask(question, out_report->scale, out_report->intent, &intent_id);

    /* Extraction des ancres lexicales + résolution dense */
    char     raw_anc[ALIX_THINK_MAX_ANCHORS][48];
    uint64_t anc_gid[ALIX_THINK_MAX_ANCHORS];
    uint32_t anc_dense[ALIX_THINK_MAX_ANCHORS];
    int      anc_ok[ALIX_THINK_MAX_ANCHORS];
    int      n_anc = 0;

    const unsigned char *p = (const unsigned char *)question;
    while (*p && n_anc < ALIX_THINK_MAX_ANCHORS) {
        while (*p && !isalpha(*p) && *p < 128) p++;
        if (!*p) break;
        char w[48]; size_t len = 0;
        while (*p && (isalnum(*p) || *p == '-' || *p >= 128) && len < 44) {
            if (*p == 0xC3 && p[1] != 0) {
                unsigned char c2 = p[1]; char repl = 0;
                if (c2 == 0xA0 || c2 == 0xA2) repl = 'a';
                else if (c2 == 0xA9 || c2 == 0xA8 || c2 == 0xAA) repl = 'e';
                else if (c2 == 0xAE || c2 == 0xAF) repl = 'i';
                else if (c2 == 0xB4) repl = 'o';
                else if (c2 == 0xB9 || c2 == 0xBB) repl = 'u';
                else if (c2 == 0xA7) repl = 'c';
                if (repl) w[len++] = repl;
                p += 2; continue;
            }
            if (*p < 128) w[len++] = (char)tolower(*p);
            p++;
        }
        while (*p && (isalnum(*p) || *p == '-' || *p >= 128)) p++;
        w[len] = '\0';
        /* Détacher les enclitiques interrogatifs français (ex: reduit-elle -> reduit, cause-t-il -> cause) */
        if (len > 5) {
            const char *suf[] = { "-t-elle", "-t-elles", "-t-il", "-t-ils", "-t-on", "-elles", "-elle", "-ils", "-il", "-on", NULL };
            for (int si = 0; suf[si] != NULL; si++) {
                size_t sl = strlen(suf[si]);
                if (len > sl + 2 && strcmp(w + len - sl, suf[si]) == 0) {
                    len -= sl;
                    w[len] = '\0';
                    break;
                }
            }
        }
        if (len < 3 || think_is_stop(w)) continue;
        int dup = 0;
        for (int k = 0; k < n_anc; k++) if (strcmp(raw_anc[k], w) == 0) { dup = 1; break; }
        if (dup) continue;

        strcpy(raw_anc[n_anc], w);
        strcpy(out_report->anchors[n_anc], w);
        anc_gid[n_anc] = 0ULL;
        anc_dense[n_anc] = 0xFFFFFFFFu;
        anc_ok[n_anc] = 0;
        if (!g->find_node(g, w, 0, &anc_gid[n_anc]) && len > 4 && w[len - 1] == 's') {
            char sing[48]; memcpy(sing, w, len - 1); sing[len - 1] = '\0';
            g->find_node(g, sing, 0, &anc_gid[n_anc]);
        }
        if (anc_gid[n_anc] && csr && csr_gid_to_dense(csr, anc_gid[n_anc], &anc_dense[n_anc])) {
            anc_ok[n_anc] = 1;
        } else if (has_zlog) {
            alix_zlog_append(&zlog, 0xFFFFFFFFu, 0xFFFFFFFFu, ALIX_ABST_NEANT, ALIX_ZSTAGE_ANCHOR,
                             255, 255, 0, intent_id, dom_id, q_hash);
        }
        n_anc++;
    }
    out_report->anchor_count = n_anc;
    int n_anc_found = 0;
    for (int i = 0; i < n_anc; i++) if (anc_ok[i]) n_anc_found++;
    out_report->anchors_found = n_anc_found;

    /* --- 2. TENSIONS SÉMANTIQUES & AXES VIA alix_semlex64.bin (OPPOSE_AXE vs EXCLUT) --- */
    if (semlex_handle) {
        for (int i = 0; i < n_anc; i++) {
            for (int j = i + 1; j < n_anc; j++) {
                uint32_t rm = alix_semlex_query_words(semlex_handle, raw_anc[i], raw_anc[j]);
                if ((rm & SEM_ANTONYM) && out_report->tension_count < ALIX_THINK_MAX_TENSIONS) {
                    AlixTensionC *T = &out_report->tensions[out_report->tension_count++];
                    clean_copy(T->term_a, sizeof(T->term_a), raw_anc[i]);
                    clean_copy(T->term_b, sizeof(T->term_b), raw_anc[j]);
                    strcpy(T->kind, "OPPOSE_AXE");
                } else if ((rm & SEM_DISTINCT) && out_report->tension_count < ALIX_THINK_MAX_TENSIONS) {
                    AlixTensionC *T = &out_report->tensions[out_report->tension_count++];
                    clean_copy(T->term_a, sizeof(T->term_a), raw_anc[i]);
                    clean_copy(T->term_b, sizeof(T->term_b), raw_anc[j]);
                    strcpy(T->kind, "EXCLUT_DISTINCT");
                }
            }
        }
    }

    /* --- 3. RECHERCHE BIDIRECTIONNELLE MEET-IN-THE-MIDDLE + ALGÈBRE 32 ATOMES + G6 HUB --- */
    ValidPath vpaths[128];
    int n_vpaths = 0;
    int blocked_tbl = 0, blocked_g6 = 0;
    int n_proposed = 0, n_submitted = 0;

    if (csr && n_anc >= 2) {
        /* Pré-collecte les arêtes pensantes (avant+arrière) de chaque ancre */
        CSREdge *anc_e = (CSREdge *)calloc((size_t)n_anc * 128, sizeof(CSREdge));
        int anc_ne[ALIX_THINK_MAX_ANCHORS];
        for (int i = 0; i < n_anc; i++) {
            anc_ne[i] = anc_ok[i] ? gather_bidir_edges(csr, anc_dense[i], imask, anc_e + i * 128, 128) : 0;
        }

        /* A. Chemins 1-saut et 2-sauts meet-in-the-middle entre chaque paire d'ancres (i, j) */
        for (int i = 0; i < n_anc; i++) {
            if (!anc_ok[i]) continue;
            const CSREdge *ei = anc_e + i * 128;
            int ni = anc_ne[i];

            for (int j = i + 1; j < n_anc; j++) {
                if (!anc_ok[j]) continue;
                const CSREdge *ej = anc_e + j * 128;
                int nj = anc_ne[j];

                /* 1 saut direct : i --[r1]--> j */
                for (int a = 0; a < ni; a++) {
                    if (ei[a].nbr == anc_dense[j]) {
                        n_proposed++; n_submitted++;
                        float cf = ei[a].conf * ALIX_GAMMA[ei[a].atom];
                        if (n_vpaths < 128) {
                            vpaths[n_vpaths++] = (ValidPath){
                                i, j, 0xFFFFFFFFu, ei[a].atom, 255, ei[a].atom,
                                ei[a].src_shard, ei[a].src_shard, cf
                            };
                        }
                        break;
                    }
                }

                /* 2 sauts meet-in-the-middle : i --[r1]--> M <--[r2_from_j]-- j */
                for (int a = 0; a < ni; a++) {
                    uint32_t m = ei[a].nbr;
                    if (m == anc_dense[i] || m == anc_dense[j]) continue;

                    /* Garde G6 HUB sur le relais intermédiaire M ! */
                    if (!alix_guard_g6_hub(csr->in_deg[m], csr->out_deg[m], csr->hub_p999, 0)) {
                        blocked_g6++;
                        if (has_zlog && blocked_g6 <= 16) {
                            alix_zlog_append(&zlog, anc_dense[i], m, ALIX_ABST_TEMOIN, ALIX_ZSTAGE_PIVOT,
                                             ei[a].atom, 255, (uint8_t)(ALIX_SORT[ei[a].atom] << 4),
                                             intent_id, dom_id, q_hash);
                        }
                        continue;
                    }

                    for (int b = 0; b < nj; b++) {
                        if (ej[b].nbr != m) continue;
                        n_proposed++; n_submitted++;

                        uint8_t r1 = ei[a].atom;
                        uint8_t r2 = ALIX_CONV[ej[b].atom]; /* Orientation M -> j */

                        /* Garde G7 Attribution */
                        uint16_t att = ei[a].attrib_id;
                        int mixed = 0;
                        alix_guard_g7_attrib(&att, ej[b].attrib_id, &mixed);

                        /* Composition algébrique stricte dans ALIX_COMP[1024] ! */
                        uint32_t comp_mask = csr->comp[ALIX_CIDX(r1, r2)];
                        if (comp_mask == 0u) {
                            blocked_tbl++;
                            if (has_zlog) {
                                uint8_t spair = (uint8_t)((ALIX_SORT[r1] << 4) | (ALIX_SORT[r2] & 0x0Fu));
                                alix_zlog_append(&zlog, anc_dense[i], anc_dense[j],
                                                 ALIX_ABST_TYPAGE, ALIX_ZSTAGE_COMPOSE,
                                                 r1, r2, spair, intent_id, dom_id, q_hash);
                            }
                            continue; /* LE VIDE TUE LA FAUSSE INFÉRENCE ! */
                        }

                        uint8_t res_atom = (uint8_t)alix_ctz32(comp_mask);
                        /* Maillon faible escompté : min(conf_e * gamma_atom) */
                        float c1 = ei[a].conf * ALIX_GAMMA[r1];
                        float c2 = ej[b].conf * ALIX_GAMMA[r2];
                        float cf = c1 < c2 ? c1 : c2;
                        if (mixed && cf > 0.50f) cf = 0.50f;

                        if (n_vpaths < 128) {
                            vpaths[n_vpaths++] = (ValidPath){
                                i, j, m, r1, r2, res_atom, ei[a].src_shard, ej[b].src_shard, cf
                            };
                        }
                    }
                }
            }
        }
        free(anc_e);
    }

    out_report->blocked_table = blocked_tbl;
    out_report->blocked_g6    = blocked_g6;

    /* Tri décroissant des chemins légaux par confiance (maillon faible) */
    for (int i = 0; i < n_vpaths; i++) {
        for (int j = i + 1; j < n_vpaths; j++) {
            if (vpaths[j].conf > vpaths[i].conf) {
                ValidPath tmp = vpaths[i]; vpaths[i] = vpaths[j]; vpaths[j] = tmp;
            }
        }
    }

    /* --- 4. SÉLECTION DE CHEMINS INDÉPENDANTS (NŒUDS INTERMÉDIAIRES DISJOINTS) + NOISY-OR --- */
    uint32_t used_mids[32];
    int n_used_mids = 0;
    int n_disjoint = 0;
    int has_non_s02 = 0;
    float noisy_prod = 1.0f;

    for (int i = 0; i < n_vpaths; i++) {
        ValidPath *vp = &vpaths[i];

        /* Remplit les chaînes du rapport (max ALIX_THINK_MAX_CHAINS) */
        if (out_report->chain_count < ALIX_THINK_MAX_CHAINS) {
            AlixThoughtChainC *C = &out_report->chains[out_report->chain_count++];
            clean_copy(C->src_label, sizeof(C->src_label), raw_anc[vp->a_idx]);
            clean_copy(C->dst_label, sizeof(C->dst_label), raw_anc[vp->b_idx]);
            clean_copy(C->rel1_name, sizeof(C->rel1_name), ALIX_ATOM_NAME[vp->r1]);
            clean_copy(C->composed_atom, sizeof(C->composed_atom), ALIX_ATOM_NAME[vp->comp_atom]);
            C->contradicted = (vp->comp_atom == AT_CONTREDIT || vp->comp_atom == AT_EXCLUT) ? 1 : 0;
            C->cross_shard  = (vp->sh1 != vp->sh2) ? 1 : 0;
            C->score        = vp->conf;
            if (vp->mid_dense == 0xFFFFFFFFu) {
                C->hops = 1;
            } else {
                C->hops = 2;
                char mlbl[128] = {0};
                g->get_label(g, csr->dense_to_gid[vp->mid_dense], mlbl, sizeof(mlbl));
                clean_copy(C->mid_label, sizeof(C->mid_label), mlbl);
                clean_copy(C->rel2_name, sizeof(C->rel2_name), ALIX_ATOM_NAME[vp->r2]);
            }
        }

        /* Vérifie l'indépendance (nœud intermédiaire disjoint !) pour le Noisy-OR */
        int disjoint = 1;
        if (vp->mid_dense != 0xFFFFFFFFu) {
            for (int k = 0; k < n_used_mids; k++) {
                if (used_mids[k] == vp->mid_dense) { disjoint = 0; break; }
            }
        }
        if (disjoint && n_disjoint < 8) {
            if (vp->mid_dense != 0xFFFFFFFFu && n_used_mids < 32) used_mids[n_used_mids++] = vp->mid_dense;
            noisy_prod *= (1.0f - vp->conf);
            n_disjoint++;
            if (vp->sh1 != 2 || vp->sh2 != 2) has_non_s02 = 1;
        }
    }

    float final_conf = (n_disjoint > 0) ? (1.0f - noisy_prod) : 0.0f;
    out_report->disjoint_paths = n_disjoint;
    out_report->cross_shard_ok = has_non_s02;
    out_report->confidence     = final_conf;

    /* --- 5. INDEX INVERSÉ 3,6M (BIBLIOTHÈQUE SÉPARÉE — JAMAIS COMPTÉE COMME PREUVE !) --- */
    if (inv_handle && n_anc >= 2) {
        uint64_t gids[16];
        int total_inv = 0;
        for (int i = 0; i < n_anc && i < 5; i++) {
            for (int j = i + 1; j < n_anc && j < 6; j++) {
                const char *pair[2] = { raw_anc[i], raw_anc[j] };
                int nh = alix_inv_intersect(inv_handle, pair, 2, gids, 16);
                total_inv += nh;
                for (int k = 0; k < nh && out_report->inv_sample_count < 4; k++) {
                    char lbl[160] = {0};
                    if (g->get_label(g, gids[k], lbl, sizeof(lbl)) && strlen(lbl) > 4) {
                        int dup = 0;
                        for (int m = 0; m < out_report->inv_sample_count; m++)
                            if (strcmp(out_report->inv_sample_labels[m], lbl) == 0) { dup = 1; break; }
                        if (!dup) clean_copy(out_report->inv_sample_labels[out_report->inv_sample_count++], 128, lbl);
                    }
                }
            }
        }
        out_report->inv_doc_hits = total_inv;
    }

    /* --- 6. VERDICT ÉPISTÉMIQUE STRICT + CLASSIFICATION DES 5 ZÉROS TYPÉS --- */
    out_report->taux_saisine = (n_proposed > 0) ? ((float)n_submitted / (float)n_proposed) : 1.0f;

    /* Garde G8 Anti-Contagion par Référent Inconnu :
     * Si une ancre identifiante contenant un chiffre (ex: Zorblax-999) est absente du graphe,
     * interdiction de promouvoir la question en HYPOTHESE/VERDICT via une sous-chaîne collatérale. */
    int unknown_named_entity = 0;
    for (int i = 0; i < n_anc; i++) {
        if (!anc_ok[i]) {
            for (const char *qc = raw_anc[i]; *qc; qc++) {
                if (isdigit((unsigned char)*qc)) { unknown_named_entity = 1; break; }
            }
            if (unknown_named_entity) break;
        }
    }

    if (unknown_named_entity) {
        out_report->verdict_code   = 0;
        out_report->confidence     = 0.0f;
        out_report->disjoint_paths = 0;
        out_report->chain_count    = 0;
        out_report->zero_kind      = ALIX_ABST_NEANT;
        if (has_zlog) {
            alix_zlog_append(&zlog, 0xFFFFFFFFu, 0xFFFFFFFFu, ALIX_ABST_NEANT,
                             ALIX_ZSTAGE_VERDICT, 255, 255, 0, intent_id, dom_id, q_hash);
        }
    } else if (final_conf >= 0.60f && n_disjoint >= 2 && has_non_s02) {
        out_report->verdict_code = 2; /* VERDICT */
        out_report->zero_kind = ALIX_ZERO_NONE;
    } else if (final_conf >= 0.35f) {
        out_report->verdict_code = 1; /* HYPOTHESE (inclut mono-shard s02 plafonné!) */
        /* Si plafonné faute de corroboration cross-shard -> signale ABST_TEMOIN */
        if (final_conf >= 0.60f && !has_non_s02) {
            out_report->zero_kind = ALIX_ABST_TEMOIN;
            if (has_zlog) alix_zlog_append(&zlog, 0xFFFFFFFFu, 0xFFFFFFFFu, ALIX_ABST_TEMOIN,
                                           ALIX_ZSTAGE_VERDICT, 255, 255, 0, intent_id, dom_id, q_hash);
        } else {
            out_report->zero_kind = ALIX_ZERO_NONE;
        }
    } else {
        out_report->verdict_code = 0; /* ABSTENTION -> TYPE LE ZÉRO ! */
        int zkind = ALIX_ABST_COUVERTURE;
        /* Si < 2 ancres connues OU une ancre majeure absente (ex: Zorblax-999) sans aucun candidat */
        if (n_anc_found < 2 || (n_anc_found < n_anc && n_proposed == 0 && blocked_tbl == 0 && blocked_g6 <= 4)) {
            zkind = ALIX_ABST_NEANT;
        } else if (blocked_tbl > 0 && n_proposed > 0) {
            zkind = ALIX_ABST_TYPAGE;
        } else if (n_proposed == 0 && blocked_g6 > 0) {
            zkind = ALIX_ABST_COUVERTURE; /* Nœuds là, pas d'arêtes hors hubs -> couverture à extraire ! */
        } else {
            zkind = ALIX_ABST_COUVERTURE;
        }
        out_report->zero_kind = zkind;
        if (has_zlog) {
            alix_zlog_append(&zlog,
                             n_anc_found > 0 ? anc_dense[0] : 0xFFFFFFFFu,
                             n_anc_found > 1 ? anc_dense[1] : 0xFFFFFFFFu,
                             (uint8_t)zkind, ALIX_ZSTAGE_VERDICT, 255, 255, 0, intent_id, dom_id, q_hash);
        }
    }

    clean_copy(out_report->zero_name, sizeof(out_report->zero_name), alix_zero_kind_name(out_report->zero_kind));
    clean_copy(out_report->zero_directive, sizeof(out_report->zero_directive), alix_zero_directive(out_report->zero_kind));
    if (has_zlog) {
        out_report->zeros_logged = zlog.count;
        alix_zlog_close(&zlog);
    }

    QueryPerformanceCounter(&t1);
    out_report->elapsed_ms = (double)(t1.QuadPart - t0.QuadPart) * 1000.0 / (double)freq.QuadPart;
    return 0;
}
