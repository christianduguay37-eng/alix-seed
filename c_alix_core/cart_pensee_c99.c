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
    /* Anglais — déterminants, prépositions, adverbes, conjonctions, verbes légers */
    "the","and","for","that","with","from","this","are","was","were","have","has","had","having",
    "what","which","who","whom","whose","when","where","why","how","does","did","done","doing",
    "can","could","would","should","will","shall","may","might","must",
    "into","onto","about","between","during","after","before","above","below","under","over",
    "across","around","through","throughout","within","without","against","toward","towards",
    "along","among","amongst","behind","beside","beyond","inside","outside","upon","near",
    "than","then","there","their","they","them","these","those","its","our","your","out","off",
    "some","many","most","more","less","very","much","only","just","also","both","each","other",
    "others","another","every","several","certain","various","different","similar","same","such",
    "own","all","any","few","too","quite","enough","still","often","sometimes","always","never",
    "almost","already","ever","even","here","whether","while","since","until","unless","although",
    "though","because","therefore","however","thus","hence","instead","rather","either","neither",
    "better","worse","best","worst","well","average","generally","usually","actually","really",
    "simply","mainly","mostly","largely","directly","indirectly","often","now","yet","far",
    "being","been","make","makes","made","not","nor","but","yet","you","she","him","her","his","per","via","due","let","etc","doesnt","dont",
    "ensure","ensures","fail","fails","failed","suffer","suffers","help","helps","keep","keeps",
    "give","gives","take","takes","use","uses","used","using","allow","allows","enable","enables",
    "become","becomes","remain","remains","seem","seems","appear","appears","show","shows",
    "get","gets","got","run","runs","put","puts","need","needs","want","wants","try","tries",
    "work","works","create","creates","produce","produces","affect","affects","influence","influences",
    "relationship","relationships",
    /* Français — déterminants, prépositions, adverbes, conjonctions, verbes légers */
    "les","des","une","dans","avec","pour","sur","sous","entre","par","qui","que","quoi","aux",
    "dont","est","sont","etait","etaient","ete","ont","mais","donc","car","comme","plus","moins",
    "tres","tout","tous","toute","toutes","cette","ces","cet","son","ses","leur","leurs","notre",
    "votre","nos","vos","elle","ils","elles","celui","celle","ceux","celles","cela","ceci",
    "lorsqu","lorsque","puisqu","puisque","quoiqu","quoique","jusqu","jusque","pas","non","oui",
    "a-t","y-a-t","va-t","est-ce","hausse","baisse","manque","reduit","reduire","reduisent",
    "augmente","augmenter","augmentent","diminue","diminuer","diminuent","monter","forme","formes",
    "pourquoi","comment","quel","quelle","quels","quelles","selon","peut","peuvent","doit","doivent",
    "fait","font","faut","etre","avoir","faire","parfois","souvent","toujours","jamais","encore",
    "aussi","ainsi","alors","puis","ensuite","enfin","cependant","pourtant","toutefois","neanmoins",
    "malgre","pendant","durant","depuis","avant","apres","autour","travers","vers","chez","contre",
    "sans","hors","pres","loin","mieux","pire","bien","mal","peu","beaucoup","assez","trop","autant",
    "tellement","plutot","environ","presque","seulement","meme","memes","autre","autres","chaque",
    "quelque","quelques","plusieurs","certains","certaine","certaines","divers","diverses",
    "differents","differentes","permet","permettent","rend","rendent","devient","deviennent",
    "reste","restent","passe","passent","donne","donnent","prend","prennent","met","mettent",
    "tient","tiennent","vient","viennent","rapport","maniere","facon", NULL
};

static int think_is_stop(const char *w) {
    for (int i = 0; THINK_STOP[i] != NULL; i++) if (strcmp(w, THINK_STOP[i]) == 0) return 1;
    return 0;
}

/* V11.0 : Whitelist de symboles scientifiques exacts à 2 caractères (pH, UV, AI, IA, CO, Fe...) */
static int think_is_sci2(const char *w) {
    static const char *const SCI2[] = {
        "ph", "uv", "ai", "ia", "co", "o2", "h2", "n2", "fe", "cu", "zn",
        "hg", "pb", "na", "cl", "ir", "dc", "ac", "hz", "ev", "db", "nm", "km", "kg", "pi", NULL
    };
    for (int i = 0; SCI2[i] != NULL; i++) if (strcmp(w, SCI2[i]) == 0) return 1;
    return 0;
}

/* V11.0 : Clôture converse symétrique garantie pour tout masque d'intention (évite d'aveugler rev_e !) */
static inline uint32_t sym_converse_mask(uint32_t m) {
    uint32_t out = m | (1u << AT_EGAL_A);
    for (int a = 0; a < 32; a++) {
        if ((m >> a) & 1u) out |= (1u << ALIX_CONV[a]);
    }
    return out;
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
        return sym_converse_mask(ALIX_IMASK_NORMATIF);
    }
    if (strstr(low, "why") || strstr(low, "pourquoi") || strstr(low, "cause")) {
        strcpy(out, "CAUSE"); if (out_iid) *out_iid = 1;
        return sym_converse_mask(ALIX_IMASK_CAUSAL | (1u << AT_EST_UN) | (1u << AT_PART_OF));
    }
    if (strstr(low, "how") || strstr(low, "comment") || strstr(low, "mechanism")) {
        strcpy(out, "MECANISME"); if (out_iid) *out_iid = 2;
        if (strcmp(scale, "MACRO") == 0 || strcmp(scale, "MESO") == 0) return sym_converse_mask(ALIX_IMASK_SOCIAL | ALIX_IMASK_CAUSAL);
        return sym_converse_mask(ALIX_IMASK_CAUSAL | ALIX_IMASK_TAXON);
    }
    if (strstr(low, "what is") || strstr(low, "define") || strstr(low, "relationship") || strstr(low, "qu'est")) {
        strcpy(out, "DEFINITION"); if (out_iid) *out_iid = 3;
        return sym_converse_mask(ALIX_IMASK_TAXON | (1u << AT_IMPLIQUE) | (1u << AT_CONTREDIT) | (1u << AT_CAUSE));
    }
    strcpy(out, "ANALYSE_OUVERTE"); if (out_iid) *out_iid = 0;
    return sym_converse_mask(ALIX_IMASK_ALL_THINK);
}

typedef struct {
    int      a_idx;
    int      b_idx;
    uint32_t mid_dense;  /* 0xFFFFFFFF si 1 saut */
    uint32_t mid2_dense; /* 0xFFFFFFFF si 1 ou 2 sauts ; 2e relais si 3 sauts */
    uint8_t  r1;
    uint8_t  r2;
    uint8_t  r3;
    uint8_t  comp_atom;
    uint8_t  sh1;
    uint8_t  sh2;
    uint8_t  sh3;
    float    conf;       /* maillon faible escompté : min_e(conf_e * gamma) */
} ValidPath;

/* V12.0 : Résolution transparente jusqu'à 3 équivalents bilingues canoniques (AT_EGAL_A >= 0.97, shard lexique) */
static int csr_find_canon_equivs(const AlixCSRCtx *c, uint32_t d, uint32_t out_eq[3]) {
    if (!c || d >= c->n_dense) return 0;
    int cnt = 0;
    uint32_t f0 = c->fwd_off[d], f1 = c->fwd_off[d + 1];
    for (uint32_t fe = f0; fe < f1 && fe < f0 + 16 && cnt < 3; fe++) {
        if (c->fwd_e[fe].conf < 0.97f) break;
        if (c->fwd_e[fe].atom == AT_EGAL_A && c->fwd_e[fe].nbr != d) {
            uint32_t nb = c->fwd_e[fe].nbr;
            int dup = 0;
            for (int k = 0; k < cnt; k++) if (out_eq[k] == nb) { dup = 1; break; }
            if (!dup) out_eq[cnt++] = nb;
        }
    }
    return cnt;
}

static inline int dense_matches_anc(
    uint32_t m, uint32_t d_main, uint32_t d_alt, const uint32_t d_eq[3], int n_eq
) {
    if (m == d_main) return 1;
    if (d_alt != 0xFFFFFFFFu && m == d_alt) return 1;
    for (int k = 0; k < n_eq; k++) if (m == d_eq[k]) return 1;
    return 0;
}

/* Collecte équilibrée jusqu'à max_out voisins (avant + arrière) sans jamais affamer rev_e ! */
static int gather_bidir_edges(const AlixCSRCtx *c, uint32_t d, uint32_t imask, CSREdge *out, int max_out) {
    int half = max_out / 2;
    uint32_t f0 = c->fwd_off[d], f1 = c->fwd_off[d + 1];
    uint32_t r0 = c->rev_off[d], r1 = c->rev_off[d + 1];

    /* 1. Prendre jusqu'à `half` arêtes sortantes */
    int nf = 0;
    uint32_t fe = f0;
    for (; fe < f1 && nf < half; fe++) {
        uint8_t at = c->fwd_e[fe].atom;
        if (at < 32 && ((imask >> at) & 1u)) out[nf++] = c->fwd_e[fe];
    }
    /* 2. Prendre jusqu'à `max_out - nf` arêtes entrantes (garantit au moins `half` slots à rev_e) */
    int n = nf;
    for (uint32_t re = r0; re < r1 && n < max_out; re++) {
        uint8_t at = c->rev_e[re].atom;
        if (at < 32 && ((imask >> at) & 1u)) out[n++] = c->rev_e[re];
    }
    /* 3. Si rev_e n'a pas consommé tout son budget, compléter avec le reste de fwd_e */
    for (; fe < f1 && n < max_out; fe++) {
        uint8_t at = c->fwd_e[fe].atom;
        if (at < 32 && ((imask >> at) & 1u)) out[n++] = c->fwd_e[fe];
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

    /* Extraction des ancres lexicales + résolution dense multi-équivalents (forme exacte + lemme + jusqu'à 3 ponts FR<->EN) */
    char     raw_anc[ALIX_THINK_MAX_ANCHORS][48];
    uint64_t anc_gid[ALIX_THINK_MAX_ANCHORS];
    uint32_t anc_dense[ALIX_THINK_MAX_ANCHORS];
    uint32_t anc_dense_alt[ALIX_THINK_MAX_ANCHORS];
    uint32_t anc_dense_eq[ALIX_THINK_MAX_ANCHORS][3];
    int      anc_neq[ALIX_THINK_MAX_ANCHORS];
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
                if (c2 == 0xA0 || c2 == 0xA2 || c2 == 0x80 || c2 == 0x82) repl = 'a';
                else if (c2 == 0xA9 || c2 == 0xA8 || c2 == 0xAA || c2 == 0xAB || c2 == 0x89 || c2 == 0x88 || c2 == 0x8A || c2 == 0x8B) repl = 'e';
                else if (c2 == 0xAE || c2 == 0xAF || c2 == 0x8E || c2 == 0x8F) repl = 'i';
                else if (c2 == 0xB4 || c2 == 0x94) repl = 'o';
                else if (c2 == 0xB9 || c2 == 0xBB || c2 == 0x99 || c2 == 0x9B) repl = 'u';
                else if (c2 == 0xA7 || c2 == 0x87) repl = 'c';
                if (repl) w[len++] = repl;
                p += 2; continue;
            }
            if (*p < 128) w[len++] = (char)tolower(*p);
            p++;
        }
        while (*p && (isalnum(*p) || *p == '-' || *p >= 128)) p++;
        w[len] = '\0';
        /* Détacher les enclitiques interrogatifs français (ex: reduit-elle -> reduit, a-t-elle -> a) */
        if (len > 4) {
            const char *suf[] = { "-t-elle", "-t-elles", "-t-il", "-t-ils", "-t-on", "-elles", "-elle", "-ils", "-il", "-on", NULL };
            for (int si = 0; suf[si] != NULL; si++) {
                size_t sl = strlen(suf[si]);
                if (len >= sl + 1 && strcmp(w + len - sl, suf[si]) == 0) {
                    len -= sl;
                    w[len] = '\0';
                    break;
                }
            }
        }
        if ((len < 3 && !think_is_sci2(w)) || think_is_stop(w)) continue;
        int dup = 0;
        for (int k = 0; k < n_anc; k++) if (strcmp(raw_anc[k], w) == 0) { dup = 1; break; }
        if (dup) continue;

        strcpy(raw_anc[n_anc], w);
        strcpy(out_report->anchors[n_anc], w);
        anc_gid[n_anc] = 0ULL;
        anc_dense[n_anc] = 0xFFFFFFFFu;
        anc_dense_alt[n_anc] = 0xFFFFFFFFu;
        anc_dense_eq[n_anc][0] = anc_dense_eq[n_anc][1] = anc_dense_eq[n_anc][2] = 0xFFFFFFFFu;
        anc_neq[n_anc] = 0;
        anc_ok[n_anc] = 0;

        uint64_t g_exact = 0ULL, g_stem = 0ULL;
        g->find_node(g, w, 0, &g_exact);
        /* Résolution morphologique systématique du lemme singulier EN/FR (même si le pluriel existe !) */
        {
            char cand[48];
            if (len > 4 && w[len - 1] == 's') {
                memcpy(cand, w, len - 1); cand[len - 1] = '\0';
                g->find_node(g, cand, 0, &g_stem);
            }
            if (!g_stem && len > 5 && strcmp(w + len - 3, "ies") == 0) {
                memcpy(cand, w, len - 3); cand[len - 3] = 'y'; cand[len - 2] = '\0';
                g->find_node(g, cand, 0, &g_stem);
            }
            if (!g_stem && len > 5 && strcmp(w + len - 2, "es") == 0) {
                memcpy(cand, w, len - 2); cand[len - 2] = '\0';
                g->find_node(g, cand, 0, &g_stem);
            }
            if (!g_stem && len > 5 && strcmp(w + len - 3, "aux") == 0) {
                memcpy(cand, w, len - 3); strcpy(cand + len - 3, "al");
                if (!g->find_node(g, cand, 0, &g_stem)) {
                    memcpy(cand, w, len - 3); strcpy(cand + len - 3, "ail");
                    if (!g->find_node(g, cand, 0, &g_stem)) {
                        memcpy(cand, w, len - 3); strcpy(cand + len - 3, "au");
                        g->find_node(g, cand, 0, &g_stem);
                    }
                }
            }
            if (!g_stem && len > 4 && w[len - 1] == 'x') {
                memcpy(cand, w, len - 1); cand[len - 1] = '\0';
                g->find_node(g, cand, 0, &g_stem);
            }
        }
        uint32_t d_exact = 0xFFFFFFFFu, d_stem = 0xFFFFFFFFu;
        int ok_exact = (g_exact && csr && csr_gid_to_dense(csr, g_exact, &d_exact));
        int ok_stem  = (g_stem  && csr && csr_gid_to_dense(csr, g_stem,  &d_stem));
        if (ok_exact) {
            anc_gid[n_anc]   = g_exact;
            anc_dense[n_anc] = d_exact;
            anc_ok[n_anc]    = 1;
            if (ok_stem && d_stem != d_exact) anc_dense_alt[n_anc] = d_stem;
        } else if (ok_stem) {
            anc_gid[n_anc]   = g_stem;
            anc_dense[n_anc] = d_stem;
            anc_ok[n_anc]    = 1;
        } else if (has_zlog) {
            alix_zlog_append(&zlog, 0xFFFFFFFFu, 0xFFFFFFFFu, ALIX_ABST_NEANT, ALIX_ZSTAGE_ANCHOR,
                             255, 255, 0, intent_id, dom_id, q_hash);
        }
        /* V12.0 : Résolution transparente jusqu'à 3 équivalents bilingues canoniques (AT_EGAL_A >= 0.97) */
        if (anc_ok[n_anc] && csr) {
            uint32_t tmp_eq[3];
            int ne = csr_find_canon_equivs(csr, anc_dense[n_anc], tmp_eq);
            if (ne == 0 && anc_dense_alt[n_anc] != 0xFFFFFFFFu) {
                ne = csr_find_canon_equivs(csr, anc_dense_alt[n_anc], tmp_eq);
            }
            for (int k = 0; k < ne && anc_neq[n_anc] < 3; k++) {
                if (tmp_eq[k] != anc_dense[n_anc] && tmp_eq[k] != anc_dense_alt[n_anc]) {
                    anc_dense_eq[n_anc][anc_neq[n_anc]++] = tmp_eq[k];
                }
            }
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
        /* Pré-collecte équilibrée (max 384 arêtes/ancre = forme exacte + lemme singulier + jusqu'à 3 équivalents bilingues) */
        const int EDGE_CAP = 384;
        CSREdge *anc_e = (CSREdge *)calloc((size_t)n_anc * (size_t)EDGE_CAP, sizeof(CSREdge));
        int anc_ne[ALIX_THINK_MAX_ANCHORS];
        for (int i = 0; i < n_anc; i++) {
            if (!anc_ok[i]) { anc_ne[i] = 0; continue; }
            int n_tot = 0;
            int has_alt = (anc_dense_alt[i] != 0xFFFFFFFFu);
            int neq = anc_neq[i];
            int slots = 1 + (has_alt ? 1 : 0) + neq;
            int cap_main = (slots == 1) ? EDGE_CAP : ((slots == 2) ? 192 : 128);
            n_tot += gather_bidir_edges(csr, anc_dense[i], imask, anc_e + i * EDGE_CAP + n_tot, cap_main);
            if (has_alt && n_tot < EDGE_CAP) {
                int cap_a = (neq > 0) ? 96 : (EDGE_CAP - n_tot);
                if (cap_a > EDGE_CAP - n_tot) cap_a = EDGE_CAP - n_tot;
                n_tot += gather_bidir_edges(csr, anc_dense_alt[i], imask, anc_e + i * EDGE_CAP + n_tot, cap_a);
            }
            for (int k = 0; k < neq && n_tot < EDGE_CAP; k++) {
                int rem_eq = neq - k;
                int cap_e = (EDGE_CAP - n_tot) / rem_eq;
                if (cap_e > 96) cap_e = 96;
                if (cap_e < 16) cap_e = EDGE_CAP - n_tot;
                n_tot += gather_bidir_edges(csr, anc_dense_eq[i][k], imask, anc_e + i * EDGE_CAP + n_tot, cap_e);
            }
            anc_ne[i] = n_tot;
        }

        /* A. Chemins 1-saut, 2-sauts et 3-sauts meet-in-the-middle entre chaque paire d'ancres (i, j) */
        for (int i = 0; i < n_anc; i++) {
            if (!anc_ok[i]) continue;
            const CSREdge *ei = anc_e + i * EDGE_CAP;
            int ni = anc_ne[i];

            for (int j = i + 1; j < n_anc; j++) {
                if (!anc_ok[j]) continue;
                const CSREdge *ej = anc_e + j * EDGE_CAP;
                int nj = anc_ne[j];
                int pair_hits = 0;

                /* 1 saut direct : i --[r1]--> j (inclut les variantes singulier + jusqu'à 3 équivalents bilingues) */
                for (int a = 0; a < ni; a++) {
                    if (dense_matches_anc(ei[a].nbr, anc_dense[j], anc_dense_alt[j], anc_dense_eq[j], anc_neq[j])) {
                        n_proposed++; n_submitted++;
                        float cf = ei[a].conf * ALIX_GAMMA[ei[a].atom];
                        if (n_vpaths < 128) {
                            vpaths[n_vpaths++] = (ValidPath){
                                i, j, 0xFFFFFFFFu, 0xFFFFFFFFu, ei[a].atom, 255, 255, ei[a].atom,
                                ei[a].src_shard, ei[a].src_shard, ei[a].src_shard, cf
                            };
                            pair_hits++;
                        }
                        break;
                    }
                }

                /* 2 sauts meet-in-the-middle : i --[r1]--> M <--[r2_from_j]-- j */
                for (int a = 0; a < ni; a++) {
                    uint32_t m = ei[a].nbr;
                    if (dense_matches_anc(m, anc_dense[i], anc_dense_alt[i], anc_dense_eq[i], anc_neq[i]) ||
                        dense_matches_anc(m, anc_dense[j], anc_dense_alt[j], anc_dense_eq[j], anc_neq[j])) continue;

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
                                i, j, m, 0xFFFFFFFFu, r1, r2, 255, res_atom,
                                ei[a].src_shard, ej[b].src_shard, ej[b].src_shard, cf
                            };
                            pair_hits++;
                        }
                    }
                }

                /* V11.0/V12.0 — 3 sauts meet-in-the-middle ultra-contrôlé */
                if (pair_hits < 2 && n_vpaths < 124) {
                    uint32_t strict_hub = csr->hub_p99 > 0 ? csr->hub_p99 : 25u;
                    int lim_i = ni < 24 ? ni : 24;
                    int lim_j = nj < 24 ? nj : 24;
                    int added3 = 0;
                    CSREdge m1_e[24];

                    for (int a = 0; a < lim_i && added3 < 2 && n_vpaths < 128; a++) {
                        uint32_t m1 = ei[a].nbr;
                        uint8_t r1 = ei[a].atom;
                        if (r1 == AT_EGAL_A) continue;
                        if (dense_matches_anc(m1, anc_dense[i], anc_dense_alt[i], anc_dense_eq[i], anc_neq[i]) ||
                            dense_matches_anc(m1, anc_dense[j], anc_dense_alt[j], anc_dense_eq[j], anc_neq[j])) continue;
                        if (!alix_guard_g6_hub(csr->in_deg[m1], csr->out_deg[m1], strict_hub, 0)) continue;

                        int nm1 = gather_bidir_edges(csr, m1, imask, m1_e, 24);
                        for (int k = 0; k < nm1 && added3 < 2 && n_vpaths < 128; k++) {
                            uint32_t m2 = m1_e[k].nbr;
                            if (m2 == m1 ||
                                dense_matches_anc(m2, anc_dense[i], anc_dense_alt[i], anc_dense_eq[i], anc_neq[i]) ||
                                dense_matches_anc(m2, anc_dense[j], anc_dense_alt[j], anc_dense_eq[j], anc_neq[j])) continue;
                            if (!alix_guard_g6_hub(csr->in_deg[m2], csr->out_deg[m2], strict_hub, 0)) continue;

                            uint8_t r2 = m1_e[k].atom;
                            if (r2 == AT_EGAL_A) continue;
                            uint32_t mask12 = csr->comp[ALIX_CIDX(r1, r2)];
                            if (mask12 == 0u) continue;

                            for (int b = 0; b < lim_j; b++) {
                                if (ej[b].nbr != m2) continue;
                                uint8_t r3 = ALIX_CONV[ej[b].atom];
                                if (r3 == AT_EGAL_A) continue;
                                if (ei[a].src_shard == 2 && m1_e[k].src_shard == 2 && ej[b].src_shard == 2) continue;

                                uint32_t mask123 = alix_compose_mask(csr->comp, mask12, 1u << r3);
                                if (mask123 == 0u) {
                                    blocked_tbl++;
                                    continue;
                                }
                                uint8_t res_atom = (uint8_t)alix_ctz32(mask123);
                                if (ALIX_MAX_HOPS32[res_atom] < 3) continue;

                                float c1 = ei[a].conf * ALIX_GAMMA[r1];
                                float c2 = m1_e[k].conf * ALIX_GAMMA[r2];
                                float c3 = ej[b].conf * ALIX_GAMMA[r3];
                                float cf = c1 < c2 ? c1 : c2;
                                if (c3 < cf) cf = c3;
                                cf *= 0.88f;
                                if (cf < 0.45f) continue;

                                n_proposed++; n_submitted++;
                                vpaths[n_vpaths++] = (ValidPath){
                                    i, j, m1, m2, r1, r2, r3, res_atom,
                                    ei[a].src_shard, m1_e[k].src_shard, ej[b].src_shard, cf
                                };
                                added3++;
                                pair_hits++;
                                break;
                            }
                        }
                    }
                }
            }
        }
        free(anc_e);
    }

    out_report->blocked_table = blocked_tbl;
    out_report->blocked_g6    = blocked_g6;

    /* V12.0 (Garde G10 Anti-Bigrammes) : trier en priorisant les chaînes transversales (`span >= 2`,
     * reliant deux zones distinctes de la question) devant les bigrammes adjacents (`carbon->dioxide`,
     * `magnetic->fields`, `nuclear->energy`) ! */
    for (int i = 0; i < n_vpaths; i++) {
        for (int j = i + 1; j < n_vpaths; j++) {
            int sp_i = vpaths[i].b_idx - vpaths[i].a_idx; if (sp_i < 0) sp_i = -sp_i;
            int sp_j = vpaths[j].b_idx - vpaths[j].a_idx; if (sp_j < 0) sp_j = -sp_j;
            int tr_i = (sp_i >= 2) ? 1 : 0;
            int tr_j = (sp_j >= 2) ? 1 : 0;
            if (tr_j > tr_i || (tr_j == tr_i && vpaths[j].conf > vpaths[i].conf)) {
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
            C->cross_shard  = (vp->sh1 != vp->sh2 || vp->sh2 != vp->sh3) ? 1 : 0;
            C->score        = vp->conf;
            if (vp->mid_dense == 0xFFFFFFFFu) {
                C->hops = 1;
            } else if (vp->mid2_dense == 0xFFFFFFFFu) {
                C->hops = 2;
                char mlbl[128] = {0};
                g->get_label(g, csr->dense_to_gid[vp->mid_dense], mlbl, sizeof(mlbl));
                clean_copy(C->mid_label, sizeof(C->mid_label), mlbl);
                clean_copy(C->rel2_name, sizeof(C->rel2_name), ALIX_ATOM_NAME[vp->r2]);
            } else {
                C->hops = 3;
                char m1l[48] = {0}, m2l[48] = {0}, comb[96] = {0};
                g->get_label(g, csr->dense_to_gid[vp->mid_dense], m1l, sizeof(m1l));
                g->get_label(g, csr->dense_to_gid[vp->mid2_dense], m2l, sizeof(m2l));
                snprintf(comb, sizeof(comb), "%.42s -> %.42s", m1l, m2l);
                clean_copy(C->mid_label, sizeof(C->mid_label), comb);
                clean_copy(C->rel2_name, sizeof(C->rel2_name), ALIX_ATOM_NAME[vp->r3]);
            }
        }

        /* Vérifie l'indépendance (nœuds intermédiaires disjoints !) pour le Noisy-OR */
        int disjoint = 1;
        if (vp->mid_dense != 0xFFFFFFFFu) {
            for (int k = 0; k < n_used_mids; k++) {
                if (used_mids[k] == vp->mid_dense ||
                    (vp->mid2_dense != 0xFFFFFFFFu && used_mids[k] == vp->mid2_dense)) {
                    disjoint = 0; break;
                }
            }
        }
        if (disjoint && n_disjoint < 8) {
            if (vp->mid_dense != 0xFFFFFFFFu && n_used_mids < 32) used_mids[n_used_mids++] = vp->mid_dense;
            if (vp->mid2_dense != 0xFFFFFFFFu && n_used_mids < 32) used_mids[n_used_mids++] = vp->mid2_dense;
            noisy_prod *= (1.0f - vp->conf);
            n_disjoint++;
            if (vp->sh1 != 2 || vp->sh2 != 2 || vp->sh3 != 2) has_non_s02 = 1;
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

    /* Garde G9 Anti-Absurde sans chiffre (Orphelinat du Sujet & Tautologie Bigramme Isolée) :
     * Sur une question riche (>= 4 ancres après filtrage stopwords), un unique chemin isolé
     * (n_disjoint == 1) reliant uniquement 2 ancres (< 50 % du sujet) est REJETÉ si :
     *   (a) le sujet principal (ancre 0) est totalement orphelin (ex: "chaussettes quantiques
     *       ... Neptune" ou "flying spaghetti teapots ... Jupiter's diamond ocean"), OU
     *   (b) les 2 ancres reliées sont un simple bigramme adjacent (span == 1, ex: "purple->unicorn"
     *       ou "cohesion->sociale") qui ne traverse pas la question ! */
    uint32_t cov_mask = 0u;
    int max_span = 0;
    for (int i = 0; i < n_vpaths; i++) {
        if (vpaths[i].a_idx >= 0 && vpaths[i].a_idx < 32) cov_mask |= (1u << (unsigned)vpaths[i].a_idx);
        if (vpaths[i].b_idx >= 0 && vpaths[i].b_idx < 32) cov_mask |= (1u << (unsigned)vpaths[i].b_idx);
        int sp = vpaths[i].b_idx - vpaths[i].a_idx;
        if (sp < 0) sp = -sp;
        if (sp > max_span) max_span = sp;
    }
    int n_cov_anc = 0;
    for (int i = 0; i < n_anc && i < 32; i++) {
        if ((cov_mask >> (unsigned)i) & 1u) n_cov_anc++;
    }
    /* Garde G9c (Îlots Déconnectés) : si les chemins valides ne forment que des îlots séparés
     * de taille 2 sans pont entre eux (ex: {ghosts,vampire} déconnecté de {pay,taxes}), deux
     * paires isolées ne se corroborent PAS en VERDICT ! */
    int uf[ALIX_THINK_MAX_ANCHORS];
    for (int i = 0; i < n_anc; i++) uf[i] = i;
    for (int i = 0; i < n_vpaths; i++) {
        int ra = vpaths[i].a_idx, rb = vpaths[i].b_idx;
        if (ra < 0 || rb < 0 || ra >= n_anc || rb >= n_anc) continue;
        while (uf[ra] != ra) ra = uf[ra];
        while (uf[rb] != rb) rb = uf[rb];
        if (ra != rb) uf[rb] = ra;
    }
    int cc_sz[ALIX_THINK_MAX_ANCHORS] = {0};
    for (int i = 0; i < n_anc; i++) {
        if ((cov_mask >> (unsigned)i) & 1u) {
            int r = i;
            while (uf[r] != r) r = uf[r];
            cc_sz[r]++;
        }
    }
    int n_cc = 0, max_cc = 0;
    for (int i = 0; i < n_anc; i++) {
        if (cc_sz[i] > 0) {
            n_cc++;
            if (cc_sz[i] > max_cc) max_cc = cc_sz[i];
        }
    }
    int disconnected_islands = (n_anc >= 5 && n_cc >= 2 && max_cc <= 2);

    int head0_cov = (cov_mask & 1u) != 0u;
    int lone_taxonomic_on_cause = 0;
    if (intent_id == 1 && n_disjoint == 1 && n_vpaths > 0) {
        uint8_t ca = vpaths[0].comp_atom;
        if (ca == AT_EST_UN || ca == AT_SOUS_TYPE || ca == AT_PART_OF || ca == AT_A_POUR_PART) {
            lone_taxonomic_on_cause = 1;
        }
    }
    int g9_incoherent_leak = disconnected_islands ||
                             (n_anc >= 4 && n_disjoint == 1 && n_cov_anc <= 2 &&
                              (!head0_cov || max_span <= 1 || (n_anc >= 5 && lone_taxonomic_on_cause)));

    /* Garde G10 Anti-Bigrammes Composés (V12.0) : sur une question riche (>= 4 ancres),
     * si AUCUN chemin ne traverse au moins 2 ancres de portée (`max_span <= 1`, ex. uniquement
     * `carbon -- dioxide` ou `magnetic -- fields`), on refuse le VERDICT (plafonné à HYPOTHESE) ! */
    int bigram_only_cap = (n_anc >= 4 && max_span <= 1);

    if (unknown_named_entity || g9_incoherent_leak) {
        out_report->verdict_code   = 0;
        out_report->confidence     = 0.0f;
        out_report->disjoint_paths = 0;
        out_report->chain_count    = 0;
        out_report->zero_kind      = unknown_named_entity ? ALIX_ABST_NEANT :
                                     (n_anc_found < n_anc ? ALIX_ABST_NEANT : ALIX_ABST_COUVERTURE);
        if (has_zlog) {
            alix_zlog_append(&zlog, 0xFFFFFFFFu, 0xFFFFFFFFu, (uint8_t)out_report->zero_kind,
                             ALIX_ZSTAGE_VERDICT, 255, 255, 0, intent_id, dom_id, q_hash);
        }
    } else if (final_conf >= 0.60f && n_disjoint >= 2 && has_non_s02 && !bigram_only_cap) {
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
