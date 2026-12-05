/*
 * ==============================================================================
 *  CARTOUCHE #5 — MOTEUR VECTORIEL PPMI/SVD EN C99 + SIMD AVX2/FMA (0 NEURONE)
 * ==============================================================================
 *  Lit `alix_ppmi_svd.bin` en MapViewOfFile (zéro copie heap) et calcule les
 *  similarités sémantiques en 128 dimensions via `_mm256_fmadd_ps` (AVX2+FMA).
 * ==============================================================================
 */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <immintrin.h>
#include <ctype.h>
#include <math.h>
#include <stdlib.h>
#include <string.h>

#include "alix_kernel.h"
#include "alix_blake2b.h"

#define VEC_DIM 128

#pragma pack(push, 1)
typedef struct {
    char     magic[8];   /* "ALIXVEC1" */
    uint32_t vocab_size;
    uint32_t dim;
    uint32_t ht_cap;
    uint8_t  pad[44];
} VecHeader;

typedef struct {
    uint64_t nh64;
    uint32_t idx;
    float    idf;
} VecHtEntry;
#pragma pack(pop)

typedef char _chk_vhdr[sizeof(VecHeader)  == 64 ? 1 : -1];
typedef char _chk_vht [sizeof(VecHtEntry) == 16 ? 1 : -1];

typedef struct {
    HANDLE            hFile;
    HANDLE            hMap;
    void             *view;
    uint64_t          size;
    uint32_t          vocab_size;
    uint32_t          dim;
    uint32_t          ht_cap;
    const VecHtEntry *ht;
    const float      *vecs;
} AlixVecCtx;

/* Produit scalaire 128d accéléré AVX2 + FMA (16 opérations 256-bit) */
static inline float dot128_avx2(const float *a, const float *b) {
    __m256 acc0 = _mm256_setzero_ps();
    __m256 acc1 = _mm256_setzero_ps();
    for (int i = 0; i < VEC_DIM; i += 16) {
        __m256 va0 = _mm256_loadu_ps(a + i);
        __m256 vb0 = _mm256_loadu_ps(b + i);
        acc0 = _mm256_fmadd_ps(va0, vb0, acc0);

        __m256 va1 = _mm256_loadu_ps(a + i + 8);
        __m256 vb1 = _mm256_loadu_ps(b + i + 8);
        acc1 = _mm256_fmadd_ps(va1, vb1, acc1);
    }
    __m256 sum = _mm256_add_ps(acc0, acc1);
    __m128 hi  = _mm256_extractf128_ps(sum, 1);
    __m128 lo  = _mm256_castps256_ps128(sum);
    __m128 s4  = _mm_add_ps(lo, hi);
    __m128 s2  = _mm_add_ps(s4, _mm_movehl_ps(s4, s4));
    __m128 s1  = _mm_add_ss(s2, _mm_shuffle_ps(s2, s2, 1));
    return _mm_cvtss_f32(s1);
}

static inline void axpy128_avx2(float *dst, const float *src, float w) {
    __m256 vw = _mm256_set1_ps(w);
    for (int i = 0; i < VEC_DIM; i += 8) {
        __m256 vd = _mm256_loadu_ps(dst + i);
        __m256 vs = _mm256_loadu_ps(src + i);
        _mm256_storeu_ps(dst + i, _mm256_fmadd_ps(vs, vw, vd));
    }
}

static inline int vec_lookup(const AlixVecCtx *ctx, const char *word, size_t len, uint32_t *out_idx, float *out_idf) {
    uint64_t nh = alix_blake2b_64(word, len);
    uint32_t mask = ctx->ht_cap - 1;
    uint32_t slot = (uint32_t)(nh & mask);
    for (uint32_t step = 0; step < ctx->ht_cap; step++) {
        const VecHtEntry *e = &ctx->ht[slot];
        if (e->nh64 == 0) return 0;
        if (e->nh64 == nh) {
            *out_idx = e->idx;
            *out_idf = e->idf;
            return 1;
        }
        slot = (slot + 1) & mask;
    }
    return 0;
}

/* Encode une phrase en vecteur 128d pondéré IDF + normalisé L2 */
static int encode_text_128(const AlixVecCtx *ctx, const char *txt, float out_vec[VEC_DIM]) {
    memset(out_vec, 0, VEC_DIM * sizeof(float));
    if (!txt) return 0;

    int hits = 0;
    const unsigned char *p = (const unsigned char *)txt;
    char w[32];
    while (*p) {
        while (*p && !isalpha(*p)) p++;
        if (!*p) break;
        size_t len = 0;
        while (*p && (isalnum(*p) || *p == '_' || *p == '-') && len < 26) {
            w[len++] = (char)tolower(*p);
            p++;
        }
        while (*p && (isalnum(*p) || *p == '_' || *p == '-')) p++;
        if (len < 3) continue;
        w[len] = '\0';

        uint32_t idx = 0;
        float idf = 1.0f;
        int ok = vec_lookup(ctx, w, len, &idx, &idf);
        /* Fallback singulier simple (chloroplasts -> chloroplast) */
        if (!ok && len >= 5 && w[len - 1] == 's') {
            ok = vec_lookup(ctx, w, len - 1, &idx, &idf);
        }
        if (ok && idx < ctx->vocab_size) {
            axpy128_avx2(out_vec, ctx->vecs + (size_t)idx * VEC_DIM, idf);
            hits++;
        }
    }
    if (hits > 0) {
        float n2 = dot128_avx2(out_vec, out_vec);
        if (n2 > 1e-12f) {
            float inv = 1.0f / sqrtf(n2);
            __m256 vi = _mm256_set1_ps(inv);
            for (int i = 0; i < VEC_DIM; i += 8) {
                _mm256_storeu_ps(out_vec + i, _mm256_mul_ps(_mm256_loadu_ps(out_vec + i), vi));
            }
        }
    }
    return hits;
}

ALIX_API void *alix_vec_open(const char *vec_bin_path) {
    if (!vec_bin_path) return NULL;
    HANDLE hf = CreateFileA(vec_bin_path, GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE,
                            NULL, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
    if (hf == INVALID_HANDLE_VALUE) return NULL;

    LARGE_INTEGER sz;
    if (!GetFileSizeEx(hf, &sz) || sz.QuadPart < 64) { CloseHandle(hf); return NULL; }
    HANDLE hm = CreateFileMappingA(hf, NULL, PAGE_READONLY, 0, 0, NULL);
    if (!hm) { CloseHandle(hf); return NULL; }
    void *v = MapViewOfFile(hm, FILE_MAP_READ, 0, 0, 0);
    if (!v) { CloseHandle(hm); CloseHandle(hf); return NULL; }

    const VecHeader *hdr = (const VecHeader *)v;
    if (memcmp(hdr->magic, "ALIXVEC1", 8) != 0 || hdr->dim != VEC_DIM || hdr->ht_cap == 0) {
        UnmapViewOfFile(v); CloseHandle(hm); CloseHandle(hf);
        return NULL;
    }

    AlixVecCtx *ctx = (AlixVecCtx *)calloc(1, sizeof(AlixVecCtx));
    if (!ctx) { UnmapViewOfFile(v); CloseHandle(hm); CloseHandle(hf); return NULL; }
    ctx->hFile      = hf;
    ctx->hMap       = hm;
    ctx->view       = v;
    ctx->size       = (uint64_t)sz.QuadPart;
    ctx->vocab_size = hdr->vocab_size;
    ctx->dim        = hdr->dim;
    ctx->ht_cap     = hdr->ht_cap;
    ctx->ht         = (const VecHtEntry *)((const uint8_t *)v + 64);
    ctx->vecs       = (const float *)((const uint8_t *)v + 64 + (size_t)hdr->ht_cap * sizeof(VecHtEntry));
    return (void *)ctx;
}

ALIX_API void alix_vec_close(void *vec_handle) {
    if (!vec_handle) return;
    AlixVecCtx *ctx = (AlixVecCtx *)vec_handle;
    if (ctx->view)  UnmapViewOfFile(ctx->view);
    if (ctx->hMap)  CloseHandle(ctx->hMap);
    if (ctx->hFile && ctx->hFile != INVALID_HANDLE_VALUE) CloseHandle(ctx->hFile);
    free(ctx);
}

ALIX_API int alix_vec_score_qcm(
    void          *vec_handle,
    const char    *q_text,
    int            n_choices,
    const char   **choice_texts,
    const char   **evidence_sents,
    int            n_sents,
    AlixVecScoreC *out_scores
) {
    if (!vec_handle || !out_scores || n_choices <= 0) return -1;
    memset(out_scores, 0, (size_t)n_choices * sizeof(AlixVecScoreC));
    if (!q_text || !choice_texts) return 0;

    const AlixVecCtx *ctx = (const AlixVecCtx *)vec_handle;
    if (n_choices > 16) n_choices = 16;
    if (n_sents > 48)   n_sents   = 48;

    float q_vec[VEC_DIM];
    int q_hits = encode_text_128(ctx, q_text, q_vec);
    if (q_hits == 0) return 0;

    /* Pré-encoder les phrases-preuves + leur pertinence cosinus vis-à-vis de Q */
    float s_vecs[48][VEC_DIM];
    float s_qsim[48];
    int   n_s_ok = 0;
    if (evidence_sents && n_sents > 0) {
        for (int s = 0; s < n_sents; s++) {
            if (encode_text_128(ctx, evidence_sents[s], s_vecs[n_s_ok]) > 0) {
                float qs = dot128_avx2(q_vec, s_vecs[n_s_ok]);
                if (qs > 0.12f) {
                    s_qsim[n_s_ok] = qs;
                    n_s_ok++;
                }
            }
        }
    }

    float raw[16];
    float c_vec[VEC_DIM];
    for (int c = 0; c < n_choices; c++) {
        int ch = encode_text_128(ctx, choice_texts[c], c_vec);
        out_scores[c].matched_words = ch;
        if (ch == 0) { raw[c] = 0.0f; continue; }

        float qc = dot128_avx2(q_vec, c_vec);
        out_scores[c].q_choice_cos = qc;

        /* Top-2 phrases-preuves résonant sémantiquement avec Q ET C_i */
        float top1 = 0.0f, top2 = 0.0f;
        for (int s = 0; s < n_s_ok; s++) {
            float cs = dot128_avx2(c_vec, s_vecs[s]);
            float joint = cs * (0.45f + 0.55f * s_qsim[s]);
            if (joint > top1) { top2 = top1; top1 = joint; }
            else if (joint > top2) { top2 = joint; }
        }
        out_scores[c].best_sent_cos = top1;
        raw[c] = 0.85f * qc + 1.15f * (top1 + 0.35f * top2);
    }

    /* Porte de Marge (Gating anti-bruit) : ne vote QUE si l'écart top1-top2 est réel */
    float mean = 0.0f;
    float best1 = -1e9f, best2 = -1e9f;
    for (int c = 0; c < n_choices; c++) {
        mean += raw[c];
        if (raw[c] > best1) { best2 = best1; best1 = raw[c]; }
        else if (raw[c] > best2) { best2 = raw[c]; }
    }
    mean /= (float)n_choices;
    float margin = (n_choices >= 2) ? (best1 - best2) : 0.0f;

    float max_abs = 0.0f;
    for (int c = 0; c < n_choices; c++) {
        float d = fabsf(raw[c] - mean);
        if (d > max_abs) max_abs = d;
    }

    if (margin < 0.040f || max_abs < 0.025f) {
        /* Les 4 choix sont collés (frères ennemis / bruit) -> abstention propre */
        for (int c = 0; c < n_choices; c++) out_scores[c].contrasted_score = 0.0f;
    } else {
        float conf = (margin - 0.040f) / 0.10f;
        if (conf > 1.0f) conf = 1.0f;
        for (int c = 0; c < n_choices; c++) {
            out_scores[c].contrasted_score = conf * (raw[c] - mean) / (max_abs + 0.08f);
        }
    }
    return 0;
}
