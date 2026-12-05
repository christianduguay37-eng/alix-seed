/*
 * ==============================================================================
 *  CARTOUCHE #6 — INDEX INVERSÉ BINAIRE MMAP C99 (3,6M NŒUDS : SHARDS 1,3,4,6,7)
 * ==============================================================================
 *  Lit `alix_inv_v4.bin` en MapViewOfFile (zéro copie heap) et exécute des
 *  intersections triées en C99 pur (< 20 µs) sur 3,21M articles ArXiv/PubMed,
 *  24k notes Obsidian, 4,7k nœuds Code AST et 352k concepts multi-mots.
 * ==============================================================================
 */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <math.h>
#include <stdlib.h>
#include <string.h>

#include "alix_kernel.h"
#include "alix_blake2b.h"

#pragma pack(push, 1)
typedef struct {
    char     magic[8];       /* "ALIXINV1" */
    uint32_t ht_cap;
    uint32_t vocab_cnt;
    uint64_t total_postings;
    uint64_t total_docs;
    uint8_t  pad[32];
} InvHeader;

typedef struct {
    uint64_t nh64;
    uint32_t offset;
    uint32_t count;
} InvHtEntry;
#pragma pack(pop)

typedef char _chk_ihdr[sizeof(InvHeader)  == 64 ? 1 : -1];
typedef char _chk_iht [sizeof(InvHtEntry) == 16 ? 1 : -1];

typedef struct {
    HANDLE            hFile;
    HANDLE            hMap;
    void             *view;
    uint64_t          size;
    uint32_t          ht_cap;
    uint32_t          vocab_cnt;
    uint64_t          total_postings;
    uint64_t          total_docs;
    const InvHtEntry *ht;
    const uint64_t   *postings;
} AlixInvCtx;

static inline int inv_lookup(const AlixInvCtx *ctx, const char *word, uint32_t *out_off, uint32_t *out_cnt) {
    char norm[64];
    size_t n = alix_norm_key(word, norm, sizeof(norm));
    if (n < 3) return 0;
    uint64_t nh = alix_blake2b_64(norm, n);
    uint32_t mask = ctx->ht_cap - 1;
    uint32_t slot = (uint32_t)(nh & mask);
    for (uint32_t step = 0; step < ctx->ht_cap; step++) {
        const InvHtEntry *e = &ctx->ht[slot];
        if (e->nh64 == 0) return 0;
        if (e->nh64 == nh) {
            *out_off = e->offset;
            *out_cnt = e->count;
            return 1;
        }
        slot = (slot + 1) & mask;
    }
    return 0;
}

/* Compte l'intersection de deux tableaux uint64 triés (deux pointeurs, 0 allocation) */
static inline int intersect_count(const uint64_t *a, uint32_t na, const uint64_t *b, uint32_t nb) {
    uint32_t i = 0, j = 0;
    int cnt = 0;
    while (i < na && j < nb) {
        if (a[i] == b[j]) { cnt++; i++; j++; }
        else if (a[i] < b[j]) i++;
        else j++;
    }
    return cnt;
}

ALIX_API void *alix_inv_open(const char *inv_bin_path) {
    if (!inv_bin_path) return NULL;
    HANDLE hf = CreateFileA(inv_bin_path, GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE,
                            NULL, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
    if (hf == INVALID_HANDLE_VALUE) return NULL;

    LARGE_INTEGER sz;
    if (!GetFileSizeEx(hf, &sz) || sz.QuadPart < 64) { CloseHandle(hf); return NULL; }
    HANDLE hm = CreateFileMappingA(hf, NULL, PAGE_READONLY, 0, 0, NULL);
    if (!hm) { CloseHandle(hf); return NULL; }
    void *v = MapViewOfFile(hm, FILE_MAP_READ, 0, 0, 0);
    if (!v) { CloseHandle(hm); CloseHandle(hf); return NULL; }

    const InvHeader *hdr = (const InvHeader *)v;
    if (memcmp(hdr->magic, "ALIXINV1", 8) != 0 || hdr->ht_cap == 0) {
        UnmapViewOfFile(v); CloseHandle(hm); CloseHandle(hf);
        return NULL;
    }

    AlixInvCtx *ctx = (AlixInvCtx *)calloc(1, sizeof(AlixInvCtx));
    if (!ctx) { UnmapViewOfFile(v); CloseHandle(hm); CloseHandle(hf); return NULL; }
    ctx->hFile          = hf;
    ctx->hMap           = hm;
    ctx->view           = v;
    ctx->size           = (uint64_t)sz.QuadPart;
    ctx->ht_cap         = hdr->ht_cap;
    ctx->vocab_cnt      = hdr->vocab_cnt;
    ctx->total_postings = hdr->total_postings;
    ctx->total_docs     = hdr->total_docs;
    ctx->ht             = (const InvHtEntry *)((const uint8_t *)v + 64);
    ctx->postings       = (const uint64_t *)((const uint8_t *)v + 64 + (size_t)hdr->ht_cap * sizeof(InvHtEntry));
    return (void *)ctx;
}

ALIX_API void alix_inv_close(void *inv_handle) {
    if (!inv_handle) return;
    AlixInvCtx *ctx = (AlixInvCtx *)inv_handle;
    if (ctx->view)  UnmapViewOfFile(ctx->view);
    if (ctx->hMap)  CloseHandle(ctx->hMap);
    if (ctx->hFile && ctx->hFile != INVALID_HANDLE_VALUE) CloseHandle(ctx->hFile);
    free(ctx);
}

ALIX_API int alix_inv_intersect(
    void        *inv_handle,
    const char **terms,
    int          n_terms,
    uint64_t    *out_gids,
    int          max_out
) {
    if (!inv_handle || !terms || n_terms <= 0 || !out_gids || max_out <= 0) return 0;
    const AlixInvCtx *ctx = (const AlixInvCtx *)inv_handle;
    if (n_terms > 8) n_terms = 8;

    uint32_t offs[8], cnts[8];
    int n_ok = 0;
    for (int i = 0; i < n_terms; i++) {
        if (inv_lookup(ctx, terms[i], &offs[n_ok], &cnts[n_ok])) n_ok++;
    }
    if (n_ok == 0) return 0;

    /* Trouver la liste la plus courte pour démarrer */
    int min_i = 0;
    for (int i = 1; i < n_ok; i++) if (cnts[i] < cnts[min_i]) min_i = i;
    if (min_i != 0) {
        uint32_t to = offs[0], tc = cnts[0];
        offs[0] = offs[min_i]; cnts[0] = cnts[min_i];
        offs[min_i] = to; cnts[min_i] = tc;
    }

    const uint64_t *base = ctx->postings + offs[0];
    uint32_t base_n = cnts[0];
    if (n_ok == 1) {
        int take = (int)base_n < max_out ? (int)base_n : max_out;
        memcpy(out_gids, base, (size_t)take * sizeof(uint64_t));
        return take;
    }

    /* Intersection multi-listes par recherche binaire sur les autres listes */
    int out_n = 0;
    for (uint32_t k = 0; k < base_n && out_n < max_out; k++) {
        uint64_t g = base[k];
        int all_hit = 1;
        for (int t = 1; t < n_ok; t++) {
            const uint64_t *arr = ctx->postings + offs[t];
            uint32_t lo = 0, hi = cnts[t];
            int found = 0;
            while (lo < hi) {
                uint32_t mid = (lo + hi) >> 1;
                if (arr[mid] == g) { found = 1; break; }
                if (arr[mid] < g) lo = mid + 1;
                else hi = mid;
            }
            if (!found) { all_hit = 0; break; }
        }
        if (all_hit) out_gids[out_n++] = g;
    }
    return out_n;
}

ALIX_API int alix_inv_score_qcm(
    void          *inv_handle,
    const char   **q_terms,
    int            n_q,
    int            n_choices,
    const char   **c_terms_flat,
    const int     *c_offsets,
    const int     *c_counts,
    AlixInvScoreC *out_scores
) {
    if (!inv_handle || !out_scores || n_choices <= 0) return -1;
    memset(out_scores, 0, (size_t)n_choices * sizeof(AlixInvScoreC));
    if (!q_terms || n_q <= 0) return 0;

    const AlixInvCtx *ctx = (const AlixInvCtx *)inv_handle;
    if (n_q > 6) n_q = 6;
    if (n_choices > 16) n_choices = 16;

    uint32_t q_off[6], q_cnt[6];
    int nq_ok = 0;
    for (int i = 0; i < n_q; i++) {
        if (inv_lookup(ctx, q_terms[i], &q_off[nq_ok], &q_cnt[nq_ok])) nq_ok++;
    }
    if (nq_ok == 0) return 0;

    float raw[16];
    float log_N = logf((float)ctx->total_docs + 1.0f);

    for (int c = 0; c < n_choices; c++) {
        int off = c_offsets[c];
        int cnt = c_counts[c];
        if (cnt > 5) cnt = 5;

        float sum_ppmi = 0.0f;
        int   tot_docs = 0;

        for (int j = 0; j < cnt; j++) {
            uint32_t c_off = 0, c_cnt = 0;
            if (!inv_lookup(ctx, c_terms_flat[off + j], &c_off, &c_cnt)) continue;
            const uint64_t *c_arr = ctx->postings + c_off;

            for (int i = 0; i < nq_ok; i++) {
                if (q_off[i] == c_off) continue;
                int inter = intersect_count(ctx->postings + q_off[i], q_cnt[i], c_arr, c_cnt);
                if (inter > 0) {
                    tot_docs += inter;
                    float idf_q = log_N - logf((float)q_cnt[i] + 1.0f);
                    float idf_c = log_N - logf((float)c_cnt + 1.0f);
                    sum_ppmi += log1pf((float)inter) * (idf_q + idf_c) / (14.0f + 0.5f * logf((float)c_cnt + 10.0f));
                }
            }
        }
        float norm_c = sqrtf((float)(cnt > 0 ? cnt : 1));
        out_scores[c].cooc_ppmi   = sum_ppmi / norm_c;
        out_scores[c].shared_docs = tot_docs;
        raw[c] = out_scores[c].cooc_ppmi;
    }

    /* Porte de marge anti-bruit */
    float mean = 0.0f, b1 = -1e9f, b2 = -1e9f;
    for (int c = 0; c < n_choices; c++) {
        mean += raw[c];
        if (raw[c] > b1) { b2 = b1; b1 = raw[c]; }
        else if (raw[c] > b2) { b2 = raw[c]; }
    }
    mean /= (float)n_choices;
    float margin = (n_choices >= 2) ? (b1 - b2) : 0.0f;
    float max_abs = 0.0f;
    for (int c = 0; c < n_choices; c++) {
        float d = fabsf(raw[c] - mean);
        if (d > max_abs) max_abs = d;
    }
    if (margin < 0.08f || max_abs < 0.04f) {
        for (int c = 0; c < n_choices; c++) out_scores[c].contrasted_score = 0.0f;
    } else {
        float conf = (margin - 0.08f) / 0.25f;
        if (conf > 1.0f) conf = 1.0f;
        for (int c = 0; c < n_choices; c++) {
            out_scores[c].contrasted_score = conf * (raw[c] - mean) / (max_abs + 0.10f);
        }
    }
    return 0;
}
