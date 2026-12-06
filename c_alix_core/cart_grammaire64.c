/*
 * ==============================================================================
 *  CARTOUCHE #7 v2.0 — GRAMMAIRE UNIVERSITAIRE 128 BITS, SÉMANTIQUE LEXICALE
 *  & DISCOURS ÉPISTÉMOLOGIQUE (C99 PUR, 0 NEURONE, 0 GPU, 0 TOKEN)
 * ==============================================================================
 *  Chaque mot-sens est un bloc 128 bits (`AlixMot128 = { syntax, discourse }`) :
 *    MOT 1 (`syntax`, 64b) :
 *      [0..3]   POS (NOM, VERBE, ADJ, DET, ADV, PREP, CONJ_C, CONJ_S, PRON, AUX, MODAL)
 *      [4..7]   FN  (SUBJ, PRED, OBJ_DIR, OBJ_IND, COMP_AGENT, LOC, TEMP, CAUSE, ATTR, COMP)
 *      [8..11]  ROLE (AGENT, PATIENT, EXPERIENCER, INSTRUMENT, BENEFICIARY, FRAME, THESIS)
 *      [12..14] VOICE_TENSE (ACT_PRES, ACT_PAST, ACT_FUT, PASS_PRES, PASS_PAST, COND, LAW)
 *      [15..16] DEPTH (profondeur de subordination 0..3)
 *      [17..23] SUB_TYPE (MAIN, RELATIVE, COMPLETIVE, CAUSAL, CONCESSIVE, CONDITIONAL, INTERROG)
 *      [24..63] ROOT40 (racine stemmée BLAKE2b-40)
 *    MOT 2 (`discourse`, 64b) :
 *      [0..3]   SP   (IN, OUT, ABOVE, BELOW, TOWARD, BETWEEN, FROM)
 *      [4..7]   DET  (INDEF, DEF, UNIV, NULL_Q, PARTIAL, DEM)
 *      [8..11]  MOD  (NEUT, MORE, LESS, NEG, COMP, EXTREME, HEDGE, DOUBLE_NEG_POS)
 *      [12..15] LNK  (CAUSE, EFFECT, OPPOS, CONCESS, COND_NEC, COND_SUFF, COMP, OF, AND, OR)
 *      [16..19] MODALITY (EMPIRICAL, EPIST_CERT, EPIST_PROB, DEONT_MUST, DEONT_PERM, AXIO_POS, AXIO_NEG)
 *      [20..23] ATTRIB (DIRECT, AUTHOR_THESIS, CRITIQUE_OF, CONCESSION, MYTH_COMMON)
 *      [24..26] SCALE (NONE, MICRO, MESO, MACRO, UNIVERSAL)
 *      [27..30] FIGURE (LITERAL, METAPHOR_ANALOGY, OXYMORON_ANTITHESIS, HYPERBOLE, LITOTE, IRONY, METONYMY)
 *      [31..63] RESERVED / SEM_FLAGS
 *
 *  Couplé en O(1) (~0.12 µs/lookup) à :
 *    - `alix_semlex64.bin` (561 519 paires : Synonymes, Antonymes, Hyperonymes, Méronymes, Causes)
 *    - `alix_paths64.bin`  (2 000 000 chemins contextuels thématiques orientés)
 * ==============================================================================
 */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <ctype.h>
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

#include "alix_kernel.h"
#include "alix_blake2b.h"

/* --- SYNTAX (MOT 1, 64 bits) --- */
#define S_POS_UNK    0ULL
#define S_POS_NOUN   1ULL
#define S_POS_VERB   2ULL
#define S_POS_ADJ    3ULL
#define S_POS_DET    4ULL
#define S_POS_ADV    5ULL
#define S_POS_PREP   6ULL
#define S_POS_CONJ_C 7ULL
#define S_POS_CONJ_S 8ULL
#define S_POS_PRON   9ULL
#define S_POS_AUX    10ULL
#define S_POS_MODAL  11ULL

#define S_FN_NONE       0ULL
#define S_FN_SUBJ       1ULL
#define S_FN_PRED       2ULL
#define S_FN_OBJ_DIR    3ULL
#define S_FN_OBJ_IND    4ULL
#define S_FN_COMP_AGENT 5ULL
#define S_FN_LOC        6ULL
#define S_FN_TEMP       7ULL
#define S_FN_CAUSE      8ULL
#define S_FN_ATTR       9ULL
#define S_FN_COMP       10ULL

#define S_ROLE_NONE   0ULL
#define S_ROLE_AGENT  1ULL
#define S_ROLE_PAT    2ULL
#define S_ROLE_EXP    3ULL
#define S_ROLE_INSTR  4ULL
#define S_ROLE_BENEF  5ULL
#define S_ROLE_FRAME  6ULL
#define S_ROLE_THESIS 7ULL

#define S_VT_ACT_PRES  0ULL
#define S_VT_ACT_PAST  1ULL
#define S_VT_ACT_FUT   2ULL
#define S_VT_PASS_PRES 3ULL
#define S_VT_PASS_PAST 4ULL
#define S_VT_COND      5ULL
#define S_VT_LAW       6ULL

#define S_SUB_MAIN       0ULL
#define S_SUB_RELATIVE   1ULL
#define S_SUB_COMPLETIVE 2ULL
#define S_SUB_CAUSAL     3ULL
#define S_SUB_CONCESSIVE 4ULL
#define S_SUB_COND       5ULL
#define S_SUB_INTERROG   6ULL

#define GET_POS(m)   (((m).syntax >> 0)  & 0xFULL)
#define GET_FN(m)    (((m).syntax >> 4)  & 0xFULL)
#define GET_ROLE(m)  (((m).syntax >> 8)  & 0xFULL)
#define GET_VT(m)    (((m).syntax >> 12) & 0x7ULL)
#define GET_DEPTH(m) (((m).syntax >> 15) & 0x3ULL)
#define GET_SUB(m)   (((m).syntax >> 17) & 0x7FULL)
#define GET_ROOT(m)  (((m).syntax >> 24) & 0xFFFFFFFFFFULL)

/* --- DISCOURSE (MOT 2, 64 bits) --- */
#define D_SP_NONE    0ULL
#define D_SP_IN      1ULL
#define D_SP_OUT     2ULL
#define D_SP_ABOVE   3ULL
#define D_SP_BELOW   4ULL
#define D_SP_TOWARD  5ULL
#define D_SP_BETWEEN 6ULL
#define D_SP_FROM    7ULL

#define D_DET_NONE    0ULL
#define D_DET_INDEF   1ULL
#define D_DET_DEF     2ULL
#define D_DET_UNIV    3ULL
#define D_DET_NULL    4ULL
#define D_DET_PARTIAL 5ULL
#define D_DET_DEM     6ULL

#define D_MOD_NEUT       0ULL
#define D_MOD_MORE       1ULL
#define D_MOD_LESS       2ULL
#define D_MOD_NEG        3ULL
#define D_MOD_COMP       4ULL
#define D_MOD_EXTREME    5ULL
#define D_MOD_HEDGE      6ULL
#define D_MOD_DBLNEG_POS 7ULL

#define D_LNK_NONE      0ULL
#define D_LNK_CAUSE     1ULL
#define D_LNK_EFFECT    2ULL
#define D_LNK_OPPOS     3ULL
#define D_LNK_CONCESS   4ULL
#define D_LNK_COND_NEC  5ULL
#define D_LNK_COND_SUFF 6ULL
#define D_LNK_COMP      7ULL
#define D_LNK_OF        8ULL
#define D_LNK_AND       9ULL
#define D_LNK_OR        10ULL

#define D_MD_EMPIRICAL  0ULL
#define D_MD_EPIST_CERT 1ULL
#define D_MD_EPIST_PROB 2ULL
#define D_MD_DEONT_MUST 3ULL
#define D_MD_DEONT_PERM 4ULL
#define D_MD_AXIO_POS   5ULL
#define D_MD_AXIO_NEG   6ULL

#define D_ATT_DIRECT    0ULL
#define D_ATT_THESIS    1ULL
#define D_ATT_CRITIQUE  2ULL
#define D_ATT_CONCESS   3ULL
#define D_ATT_MYTH      4ULL

#define D_SC_NONE  0ULL
#define D_SC_MICRO 1ULL
#define D_SC_MESO  2ULL
#define D_SC_MACRO 3ULL
#define D_SC_UNIV  4ULL

#define D_FIG_LITERAL   0ULL
#define D_FIG_METAPHOR  1ULL
#define D_FIG_OXYMORON  2ULL
#define D_FIG_HYPERBOLE 3ULL
#define D_FIG_LITOTE    4ULL
#define D_FIG_IRONY     5ULL
#define D_FIG_METONYMY  6ULL

#define GET_SP(m)    (((m).discourse >> 0)  & 0xFULL)
#define GET_DET(m)   (((m).discourse >> 4)  & 0xFULL)
#define GET_MOD(m)   (((m).discourse >> 8)  & 0xFULL)
#define GET_LNK(m)   (((m).discourse >> 12) & 0xFULL)
#define GET_MD(m)    (((m).discourse >> 16) & 0xFULL)
#define GET_ATT(m)   (((m).discourse >> 20) & 0xFULL)
#define GET_SCALE(m) (((m).discourse >> 24) & 0x7ULL)
#define GET_FIG(m)   (((m).discourse >> 27) & 0xFULL)

/* Bits de relations lexicales dans alix_semlex64.bin */
#define SEM_SYNONYM  (1U << 0)
#define SEM_ANTONYM  (1U << 1)
#define SEM_HYPERNYM (1U << 2)
#define SEM_HYPONYM  (1U << 3)
#define SEM_MERONYM  (1U << 4)
#define SEM_HOLONYM  (1U << 5)
#define SEM_CAUSES   (1U << 6)
#define SEM_FORM_OF  (1U << 7)

/* Types d'arêtes contextuelles dans alix_paths64.bin */
#define P64_EDGE_ADJ     1ULL
#define P64_EDGE_SPO     2ULL
#define P64_EDGE_ATTR    3ULL
#define P64_EDGE_SPATIAL 4ULL
#define P64_EDGE_CLAUSE  5ULL
#define P64_EDGE_SP_PAIR 6ULL

static inline uint64_t pack_syntax(
    uint64_t pos, uint64_t fn, uint64_t role, uint64_t vt,
    uint64_t depth, uint64_t sub, uint64_t root40
) {
    return ((pos    & 0xFULL) << 0)
         | ((fn     & 0xFULL) << 4)
         | ((role   & 0xFULL) << 8)
         | ((vt     & 0x7ULL) << 12)
         | ((depth  & 0x3ULL) << 15)
         | ((sub    & 0x7FULL) << 17)
         | ((root40 & 0xFFFFFFFFFFULL) << 24);
}

static inline uint64_t pack_discourse(
    uint64_t sp, uint64_t det, uint64_t mod, uint64_t lnk,
    uint64_t md, uint64_t att, uint64_t scale, uint64_t fig
) {
    return ((sp    & 0xFULL) << 0)
         | ((det   & 0xFULL) << 4)
         | ((mod   & 0xFULL) << 8)
         | ((lnk   & 0xFULL) << 12)
         | ((md    & 0xFULL) << 16)
         | ((att   & 0xFULL) << 20)
         | ((scale & 0x7ULL) << 24)
         | ((fig   & 0xFULL) << 27);
}

static inline uint64_t g64_rotl(uint64_t x, int r) { return (x << r) | (x >> (64 - r)); }
static inline uint64_t g64_rotr(uint64_t x, int r) { return (x >> r) | (x << (64 - r)); }

static inline uint64_t g64_bind(uint64_t a, uint64_t op, uint64_t b) {
    uint64_t k = (op + 1ULL) * 0x9E3779B97F4A7C15ULL;
    uint64_t h = g64_rotl(a, 13) ^ k ^ g64_rotr(b, 7);
    h ^= (h >> 33);
    h *= 0xFF51AFD7ED558CCDULL;
    h ^= (h >> 33);
    return h ? h : 1ULL;
}

static inline uint64_t g64_bind3(uint64_t a, uint64_t b, uint64_t c, uint64_t op) {
    return g64_bind(g64_bind(a, op, b), op + 17ULL, c);
}

static inline uint64_t sem_pair_key(uint64_t ra, uint64_t rb) {
    uint64_t h = g64_rotl(ra, 17) ^ 0x9E3779B97F4A7C15ULL ^ g64_rotr(rb, 11);
    h ^= (h >> 33);
    h *= 0xFF51AFD7ED558CCDULL;
    h ^= (h >> 33);
    return h ? h : 1ULL;
}

/* --- MMAP #1 : alix_paths64.bin ("ALIXP641") --- */
#pragma pack(push, 1)
typedef struct { char magic[8]; uint64_t n_entries; uint64_t ht_cap; uint8_t pad[40]; } P64Header;
typedef struct { uint64_t key; float weight; uint32_t count; } P64Entry;
typedef struct { char magic[8]; uint64_t n_entries; uint64_t ht_cap; uint8_t pad[40]; } SLHeader;
typedef struct { uint64_t key; uint32_t rel_mask; float weight; } SLEntry;
#pragma pack(pop)

typedef struct {
    HANDLE hFile, hMap; void *view; uint64_t size, n_entries, ht_cap;
    const P64Entry *ht;
} AlixP64Ctx;

typedef struct {
    HANDLE hFile, hMap; void *view; uint64_t size, n_entries, ht_cap;
    const SLEntry *ht;
} AlixSLCtx;

ALIX_API void *alix_g64_paths_open(const char *path) {
    if (!path) return NULL;
    HANDLE hf = CreateFileA(path, GENERIC_READ, FILE_SHARE_READ, NULL, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
    if (hf == INVALID_HANDLE_VALUE) return NULL;
    LARGE_INTEGER sz;
    if (!GetFileSizeEx(hf, &sz) || sz.QuadPart < 64) { CloseHandle(hf); return NULL; }
    HANDLE hm = CreateFileMappingA(hf, NULL, PAGE_READONLY, 0, 0, NULL);
    if (!hm) { CloseHandle(hf); return NULL; }
    void *v = MapViewOfFile(hm, FILE_MAP_READ, 0, 0, 0);
    if (!v) { CloseHandle(hm); CloseHandle(hf); return NULL; }
    const P64Header *hdr = (const P64Header *)v;
    if (memcmp(hdr->magic, "ALIXP641", 8) != 0 || !hdr->ht_cap || (hdr->ht_cap & (hdr->ht_cap - 1))) {
        UnmapViewOfFile(v); CloseHandle(hm); CloseHandle(hf); return NULL;
    }
    AlixP64Ctx *ctx = (AlixP64Ctx *)calloc(1, sizeof(AlixP64Ctx));
    ctx->hFile = hf; ctx->hMap = hm; ctx->view = v; ctx->size = (uint64_t)sz.QuadPart;
    ctx->n_entries = hdr->n_entries; ctx->ht_cap = hdr->ht_cap;
    ctx->ht = (const P64Entry *)((const uint8_t *)v + 64);
    return ctx;
}

ALIX_API void alix_g64_paths_close(void *h) {
    AlixP64Ctx *c = (AlixP64Ctx *)h;
    if (!c) return;
    if (c->view) UnmapViewOfFile(c->view);
    if (c->hMap) CloseHandle(c->hMap);
    if (c->hFile) CloseHandle(c->hFile);
    free(c);
}

ALIX_API void *alix_semlex_open(const char *path) {
    if (!path) return NULL;
    HANDLE hf = CreateFileA(path, GENERIC_READ, FILE_SHARE_READ, NULL, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
    if (hf == INVALID_HANDLE_VALUE) return NULL;
    LARGE_INTEGER sz;
    if (!GetFileSizeEx(hf, &sz) || sz.QuadPart < 64) { CloseHandle(hf); return NULL; }
    HANDLE hm = CreateFileMappingA(hf, NULL, PAGE_READONLY, 0, 0, NULL);
    if (!hm) { CloseHandle(hf); return NULL; }
    void *v = MapViewOfFile(hm, FILE_MAP_READ, 0, 0, 0);
    if (!v) { CloseHandle(hm); CloseHandle(hf); return NULL; }
    const SLHeader *hdr = (const SLHeader *)v;
    if (memcmp(hdr->magic, "ALIXSL64", 8) != 0 || !hdr->ht_cap || (hdr->ht_cap & (hdr->ht_cap - 1))) {
        UnmapViewOfFile(v); CloseHandle(hm); CloseHandle(hf); return NULL;
    }
    AlixSLCtx *ctx = (AlixSLCtx *)calloc(1, sizeof(AlixSLCtx));
    ctx->hFile = hf; ctx->hMap = hm; ctx->view = v; ctx->size = (uint64_t)sz.QuadPart;
    ctx->n_entries = hdr->n_entries; ctx->ht_cap = hdr->ht_cap;
    ctx->ht = (const SLEntry *)((const uint8_t *)v + 64);
    return ctx;
}

ALIX_API void alix_semlex_close(void *h) {
    AlixSLCtx *c = (AlixSLCtx *)h;
    if (!c) return;
    if (c->view) UnmapViewOfFile(c->view);
    if (c->hMap) CloseHandle(c->hMap);
    if (c->hFile) CloseHandle(c->hFile);
    free(c);
}

static inline float p64_lookup(const AlixP64Ctx *ctx, uint64_t key) {
    if (!ctx || !key) return 0.0f;
    uint64_t mask = ctx->ht_cap - 1ULL, slot = key & mask;
    for (uint32_t s = 0; s < 64; s++) {
        const P64Entry *e = &ctx->ht[slot];
        if (e->key == 0ULL) return 0.0f;
        if (e->key == key)  return e->weight;
        slot = (slot + 1ULL) & mask;
    }
    return 0.0f;
}

static inline uint32_t semlex_lookup(const AlixSLCtx *ctx, uint64_t ra, uint64_t rb, float *out_w) {
    if (!ctx || !ra || !rb || ra == rb) return 0U;
    uint64_t key = sem_pair_key(ra, rb);
    uint64_t mask = ctx->ht_cap - 1ULL, slot = key & mask;
    for (uint32_t s = 0; s < 64; s++) {
        const SLEntry *e = &ctx->ht[slot];
        if (e->key == 0ULL) return 0U;
        if (e->key == key) { if (out_w) *out_w = e->weight; return e->rel_mask; }
        slot = (slot + 1ULL) & mask;
    }
    return 0U;
}

/* --- STEMMING IDENTIQUE À forge_semlex64_mmap.py --- */
static size_t g64_stem(const char *w, size_t len, char out[32]) {
    if (len >= 31) len = 30;
    memcpy(out, w, len);
    out[len] = '\0';
    if (len <= 4) return len;
    if (len > 5 && strcmp(out + len - 3, "ing") == 0) { len -= 3; out[len] = '\0'; }
    else if (len > 5 && strcmp(out + len - 3, "ies") == 0) { out[len - 3] = 'y'; len -= 2; out[len] = '\0'; }
    else if (len > 6 && strcmp(out + len - 3, "ent") == 0) { len -= 3; out[len] = '\0'; }
    else if (len > 5 && strcmp(out + len - 2, "ed") == 0) { len -= 2; out[len] = '\0'; }
    else if (len > 5 && strcmp(out + len - 2, "er") == 0) { len -= 2; out[len] = '\0'; }
    else if (len > 6 && strcmp(out + len - 3, "est") == 0) { len -= 3; out[len] = '\0'; }
    else if (len > 5 && strcmp(out + len - 2, "ly") == 0) { len -= 2; out[len] = '\0'; }
    else if (len > 5 && strcmp(out + len - 2, "es") == 0) { len -= 2; out[len] = '\0'; }
    else if (len > 4 && out[len - 1] == 's' && out[len - 2] != 's') { len -= 1; out[len] = '\0'; }
    return len;
}

static uint64_t g64_root40(const char *w, size_t len) {
    char st[32];
    size_t sl = g64_stem(w, len, st);
    return alix_blake2b_64(st, sl) & 0xFFFFFFFFFFULL;
}

ALIX_API uint32_t alix_semlex_query_words(void *semlex_handle, const char *w1, const char *w2) {
    if (!semlex_handle || !w1 || !w2) return 0U;
    char b1[32], b2[32];
    size_t l1 = 0, l2 = 0;
    while (w1[l1] && l1 < 30) { b1[l1] = (char)tolower((unsigned char)w1[l1]); l1++; } b1[l1] = '\0';
    while (w2[l2] && l2 < 30) { b2[l2] = (char)tolower((unsigned char)w2[l2]); l2++; } b2[l2] = '\0';
    return semlex_lookup((const AlixSLCtx *)semlex_handle, g64_root40(b1, l1), g64_root40(b2, l2), NULL);
}

/* --- LEXIQUES UNIVERSITAIRES FR + EN --- */
static int str_in(const char *w, const char *const *list) {
    for (int i = 0; list[i] != NULL; i++) if (strcmp(w, list[i]) == 0) return 1;
    return 0;
}

static const char *const LEX_FR[] = {
    "une","des","les","dans","avec","pour","sur","sous","entre","est","sont","mais","donc",
    "parce","moins","plus","quau","l","d","elle","ils","elles","qui","que","cette","ces",
    "selon","par","bien","quoique","toujours","jamais","doit","peut","sont","etait", NULL
};

static const char *const LEX_DET_UNIV[]    = { "all","every","everyone","everything","everybody","always","universal","entire","tout","tous","toute","toutes","chaque","toujours", NULL };
static const char *const LEX_DET_NULL[]    = { "no","none","nobody","nothing","never","neither","nowhere","aucun","aucune","jamais","rien","personne","nul", NULL };
static const char *const LEX_DET_PARTIAL[] = { "some","several","many","most","few","certain","various","often","sometimes","usually","typically","generally","tend","tends","depends","vary","varies","certains","certaines","plusieurs","quelques","souvent","parfois","plupart", NULL };
static const char *const LEX_DET_DEF[]     = { "the","le","la","les", NULL };
static const char *const LEX_DET_DEM[]     = { "this","that","these","those","ce","cet","cette","ces","latter","former", NULL };
static const char *const LEX_DET_INDEF[]   = { "a","an","un","une","des", NULL };

static const char *const LEX_MOD_NEG[]     = { "not","nt","cannot","cant","wont","dont","doesnt","didnt","isnt","arent","wasnt","werent","without","lack","lacks","lacking","false","incorrect","wrong","untrue","contrary","fails","fail","unlike","deny","denies","absence","ne","pas","non","sans","faux","fausse","contraire","nie","guere", NULL };
static const char *const LEX_MOD_MORE[]    = { "more","greater","higher","larger","bigger","faster","stronger","better","harder","heavier","longer","older","richer","wider","deeper","warmer","hotter","brighter","louder","increase","increases","increased","rise","rises","grow","grows","gain","gains","high","large","strong","big","fast","good","heavy","long","rich","tall","taller","smarter","smart","plus","mieux","meilleur","grand","fort","augmente","hausse", NULL };
static const char *const LEX_MOD_LESS[]    = { "less","fewer","lower","smaller","slower","weaker","worse","easier","lighter","shorter","younger","poorer","narrower","shallower","cooler","colder","dimmer","quieter","decrease","decreases","decreased","drop","drops","fall","falls","lose","loses","low","small","weak","little","slow","bad","light","short","poor","easy","soft","softer","moins","pire","petit","faible","diminue","baisse","lent", NULL };
static const char *const LEX_MOD_EXTREME[] = { "only","solely","exclusively","completely","totally","entirely","absolutely","guaranteed","definitely","certainly","purely","automatically","instantly","impossible","uniquement","seulement","absolument","totalement","impossible", NULL };
static const char *const LEX_MOD_HEDGE[]   = { "may","might","could","would","can","possible","possibly","likely","probably","perhaps","appears","seems","approximately","roughly","partially","relatively","evidence","peut","pourrait","possible","probablement","semble","relativement", NULL };

/* Attribution & Polyphonie universitaire */
static const char *const LEX_ATT_THESIS[]   = { "according","suggests","suggest","argues","argue","argued","claims","claim","claimed","holds","held","proposes","proposed","theorizes","maintains","believes","asserts","posits","contends","selon","soutient","affirme","propose","suggere","postule", NULL };
static const char *const LEX_ATT_CRITIQUE[] = { "critics","criticize","criticizes","rejects","reject","rejected","refutes","refute","challenges","challenge","opposes","oppose","denies","disputes","reproche","refute","rejette","critique","conteste", NULL };
static const char *const LEX_ATT_MYTH[]     = { "myth","myths","popularly","mistakenly","falsely","misconception","rumor","legend","stereotype","mythe","legende","prejuge", NULL };

/* Modalité déontique & axiologique */
static const char *const LEX_MD_DEONT_MUST[] = { "must","ought","should","mandatory","obligatory","required","duty","forbidden","prohibited","doit","doivent","falloir","faut","obligatoire","interdit", NULL };
static const char *const LEX_MD_DEONT_PERM[] = { "allowed","permitted","legitimate","entitled","legal","lawful","permet","permis","legitime","autorise", NULL };
static const char *const LEX_MD_AXIO_POS[]   = { "just","fair","moral","ethical","virtuous","valid","sound","beneficial","juste","equitable","valide","moral", NULL };
static const char *const LEX_MD_AXIO_NEG[]   = { "unjust","unfair","immoral","unethical","biased","oppressive","exploitative","fallacious","injuste","biaise","oppressif","fallacieux", NULL };

/* Échelles d'analyse (Sociologie / Systémique) */
static const char *const LEX_SCALE_MICRO[] = { "individual","individuals","person","actor","actors","self","agent","subject","mind","emotion","behavior","choice","individu","acteur","personne","sujet","comportement", NULL };
static const char *const LEX_SCALE_MESO[]  = { "group","groups","family","school","church","organization","institution","institutions","media","community","workplace","company","bureaucracy","groupe","famille","ecole","organisation","institution","communaute", NULL };
static const char *const LEX_SCALE_MACRO[] = { "society","social","class","classes","state","ideology","capitalism","economy","culture","structure","system","power","hegemony","stratification","inequality","patriarchy","globalization","societe","classe","etat","ideologie","capitalisme","structure","systeme","pouvoir", NULL };

/* Figures de style / Analogie */
static const char *const LEX_FIG_METAPHOR[] = { "like","metaphor","metaphorical","analogous","resembles","symbolizes","represents","comme","pareil","semblable","metaphore","symbole", NULL };

/* Connecteurs & Subordination */
static const char *const LEX_LNK_CAUSE[]    = { "because","since","due","car","puisque", NULL };
static const char *const LEX_LNK_EFFECT[]   = { "so","therefore","thus","hence","consequently","donc","ainsi","alors", NULL };
static const char *const LEX_LNK_OPPOS[]    = { "but","however","yet","whereas","instead","rather","except","actually","mais","cependant","pourtant","sauf","plutot","or", NULL };
static const char *const LEX_LNK_CONCESS[]  = { "although","though","despite","nevertheless","nonetheless","while","bien","quoique","malgre","bienque", NULL };
static const char *const LEX_LNK_COND[]     = { "if","unless","whether","provided","assuming","when","whenever","si","quand", NULL };
static const char *const LEX_LNK_COMP[]     = { "than","versus","vs","compared","qu","quau", NULL };
static const char *const LEX_LNK_COMPLET[]  = { "that","que", NULL };
static const char *const LEX_LNK_REL[]      = { "who","which","whose","whom","where","qui","dont","ou","lequel", NULL };
static const char *const LEX_LNK_OF[]       = { "of","de","du","d", NULL };

/* Spatialisation & Agent/Instrument */
static const char *const LEX_AGENT_PREP[] = { "by","par", NULL };
static const char *const LEX_INSTR_PREP[] = { "with","through","via","using","avec","grace","moyennant", NULL };
static const char *const LEX_SP_IN[]      = { "in","inside","within","into","dans","dedans","au","aux", NULL };
static const char *const LEX_SP_OUT[]     = { "out","outside","beyond","hors","dehors", NULL };
static const char *const LEX_SP_ABOVE[]   = { "on","over","above","upon","onto","sur","dessus", NULL };
static const char *const LEX_SP_BELOW[]   = { "under","below","beneath","sous","dessous", NULL };
static const char *const LEX_SP_TOWARD[]  = { "to","toward","towards","for","vers","pour", NULL };
static const char *const LEX_SP_BETWEEN[] = { "between","among","across","entre","parmi", NULL };
static const char *const LEX_SP_FROM[]    = { "from","off","away","depuis", NULL };

static const char *const LEX_AUX_BE_PRES[] = { "is","are","am","est","sont", NULL };
static const char *const LEX_AUX_BE_PAST[] = { "was","were","been","etait","etaient","fut","ete", NULL };
static const char *const LEX_AUX_HAVE[]    = { "has","have","had","do","does","did","a","ont","avait", NULL };
static const char *const LEX_AUX_FUT[]     = { "will","shall","sera","seront","va","vont", NULL };

static const char *const LEX_VERBS[] = {
    "causes","cause","creates","create","produces","produce","leads","lead","results","result",
    "determines","determine","dominates","dominate","dominated","shapes","shape","shaped",
    "controls","control","controlled","influences","influence","influenced","affects","affect","affected",
    "means","mean","refers","refer","defines","define","defined","involves","involve","requires","require",
    "depends","depend","becomes","become","makes","make","made","takes","take","gives","give","given",
    "uses","use","used","gets","get","got","finds","find","found","occurs","occur","happens","happen",
    "helps","help","allows","allow","prevents","prevent","reduces","reduce","increases","increase",
    "contains","contain","includes","include","consists","consist","deals","deal","shows","show","shown",
    "proves","prove","proved","implies","imply","entails","entail","explains","explain","promotes","promote",
    "reinforces","reinforce","reproduces","reproduce","alienates","alienate","exploits","exploit",
    "bites","bite","grows","grow","moves","move","changes","change","holds","hold",
    "pousse","poussent","mord","mordent","domine","domines","impose","imposent","produit","produisent",
    "explique","reduit","augmente","permet","fait","font","determine","cree", NULL
};

static const char *const LEX_PRON[] = {
    "he","she","it","they","him","her","them","his","their","its","we","us","our","one",
    "il","elle","ils","elles","on","nous","vous","lui","leur", NULL
};

#define G64_MAX_WORDS 64
#define G64_MAX_PATHS 64

typedef struct {
    AlixMot128 words[G64_MAX_WORDS];
    int        n_words;
    uint64_t   paths[G64_MAX_PATHS];
    uint8_t    path_types[G64_MAX_PATHS];
    int        n_paths;
    uint64_t   path_hash;

    int n_univ, n_null, n_partial, n_neg, n_dblneg, n_more, n_less, n_extreme, n_hedge;
    int n_oppos, n_causal, n_passive, n_thesis, n_critique, n_myth, n_oxymoron;
    int oppos_pos;
    uint64_t dom_scale; /* Échelle dominante MICRO/MESO/MACRO */
} G128Sentence;

static inline void g128_add_path(G128Sentence *S, uint64_t key, uint8_t ptype) {
    if (S->n_paths >= G64_MAX_PATHS || key == 0ULL) return;
    for (int i = 0; i < S->n_paths; i++) if (S->paths[i] == key) return;
    S->paths[S->n_paths] = key;
    S->path_types[S->n_paths] = ptype;
    S->n_paths++;
}

static void g128_parse(const AlixSLCtx *sl, const char *text, G128Sentence *S) {
    memset(S, 0, sizeof(*S));
    S->oppos_pos = -1;
    if (!text) return;

    char raw[G64_MAX_WORDS][32];
    int  n_raw = 0, fr_hits = 0;
    const unsigned char *p = (const unsigned char *)text;
    while (*p && n_raw < G64_MAX_WORDS) {
        while (*p && !isalnum(*p) && *p != '_' && *p < 128) p++;
        if (!*p) break;
        if (*p == '_') {
            raw[n_raw][0] = '_'; raw[n_raw][1] = '\0'; n_raw++;
            while (*p == '_') p++;
            continue;
        }
        size_t len = 0;
        while (*p && (isalnum(*p) || *p == '-' || *p >= 128) && len < 30) {
            if (*p == 0xC3 && p[1] != 0) {
                unsigned char c2 = p[1];
                char repl = 0;
                if (c2 == 0xA0 || c2 == 0xA2 || c2 == 0x80) repl = 'a';
                else if (c2 == 0xA9 || c2 == 0xA8 || c2 == 0xAA || c2 == 0x89) repl = 'e';
                else if (c2 == 0xAE || c2 == 0xAF) repl = 'i';
                else if (c2 == 0xB4) repl = 'o';
                else if (c2 == 0xB9 || c2 == 0xBB) repl = 'u';
                else if (c2 == 0xA7) repl = 'c';
                if (repl) { raw[n_raw][len++] = repl; fr_hits += 2; }
                p += 2; continue;
            }
            if (*p < 128) raw[n_raw][len++] = (char)tolower(*p);
            p++;
        }
        while (*p && (isalnum(*p) || *p == '-' || *p >= 128)) p++;
        raw[n_raw][len] = '\0';
        if (len > 0) {
            if (str_in(raw[n_raw], LEX_FR)) fr_hits++;
            n_raw++;
        }
    }
    int is_fr = (fr_hits >= 2) ? 1 : 0;

    uint64_t pend_det = D_DET_NONE, pend_sp = D_SP_NONE, pend_mod = D_MOD_NEUT, pend_lnk = D_LNK_NONE;
    uint64_t cur_vt = S_VT_ACT_PRES, cur_depth = 0, cur_sub = S_SUB_MAIN;
    uint64_t cur_md = D_MD_EMPIRICAL, cur_att = D_ATT_DIRECT, pend_fig = D_FIG_LITERAL;
    int seen_verb = 0, be_aux = 0, is_passive = 0, pend_agent = 0, pend_instr = 0;
    int clause_neg = 0;
    int sc_counts[5] = {0, 0, 0, 0, 0};

    for (int i = 0; i < n_raw; i++) {
        const char *w = raw[i];
        size_t len = strlen(w);

        if (w[0] == '_' && len == 1) {
            uint64_t fn = seen_verb ? S_FN_OBJ_DIR : S_FN_SUBJ;
            uint64_t rl = seen_verb ? S_ROLE_PAT : S_ROLE_AGENT;
            S->words[S->n_words].syntax    = pack_syntax(S_POS_PRON, fn, rl, cur_vt, cur_depth, cur_sub, 0xABCDEFULL);
            S->words[S->n_words].discourse = pack_discourse(pend_sp, pend_det, pend_mod, pend_lnk, cur_md, cur_att, D_SC_NONE, pend_fig);
            S->n_words++;
            pend_det = D_DET_NONE; pend_sp = D_SP_NONE; pend_mod = D_MOD_NEUT; pend_lnk = D_LNK_NONE; pend_fig = D_FIG_LITERAL;
            continue;
        }

        if (is_fr) {
            if (strcmp(w, "l") == 0) { pend_det = D_DET_DEF; continue; }
            if (strcmp(w, "d") == 0) { pend_lnk = D_LNK_OF;  continue; }
            if (strcmp(w, "a") == 0) { pend_sp  = D_SP_IN;   continue; }
        }

        /* 1. Subordination & Connecteurs */
        if (str_in(w, LEX_LNK_CONCESS)) {
            pend_lnk = D_LNK_CONCESS; cur_sub = S_SUB_CONCESSIVE; cur_att = D_ATT_CONCESS;
            if (cur_depth < 3) cur_depth++;
            S->n_oppos++; S->oppos_pos = S->n_words; seen_verb = 0; be_aux = 0; is_passive = 0; clause_neg = 0; continue;
        }
        if (str_in(w, LEX_LNK_OPPOS)) {
            pend_lnk = D_LNK_OPPOS; S->n_oppos++; S->oppos_pos = S->n_words;
            seen_verb = 0; be_aux = 0; is_passive = 0; clause_neg = 0; continue;
        }
        if (str_in(w, LEX_LNK_CAUSE)) {
            pend_lnk = D_LNK_CAUSE; cur_sub = S_SUB_CAUSAL; if (cur_depth < 3) cur_depth++;
            S->n_causal++; seen_verb = 0; be_aux = 0; is_passive = 0; clause_neg = 0; continue;
        }
        if (str_in(w, LEX_LNK_EFFECT)) {
            pend_lnk = D_LNK_EFFECT; S->n_causal++;
            seen_verb = 0; be_aux = 0; is_passive = 0; clause_neg = 0; continue;
        }
        if (str_in(w, LEX_LNK_COND)) {
            pend_lnk = D_LNK_COND_SUFF; cur_sub = S_SUB_COND; cur_vt = S_VT_COND;
            if (cur_depth < 3) cur_depth++;
            seen_verb = 0; be_aux = 0; is_passive = 0; clause_neg = 0; continue;
        }
        if (str_in(w, LEX_LNK_COMPLET)) {
            cur_sub = S_SUB_COMPLETIVE; if (cur_depth < 3) cur_depth++;
            seen_verb = 0; be_aux = 0; is_passive = 0; clause_neg = 0; continue;
        }
        if (str_in(w, LEX_LNK_REL)) {
            cur_sub = S_SUB_RELATIVE; if (cur_depth < 3) cur_depth++;
            seen_verb = 0; be_aux = 0; continue;
        }
        if (str_in(w, LEX_LNK_COMP)) { pend_lnk = D_LNK_COMP; continue; }
        if (str_in(w, LEX_LNK_OF))   { pend_lnk = D_LNK_OF;   continue; }

        /* 2. Prépositions d'Agent (voix passive!) & Instrument */
        if (str_in(w, LEX_AGENT_PREP)) { pend_agent = 1; continue; }
        if (str_in(w, LEX_INSTR_PREP)) { pend_instr = 1; continue; }

        /* 3. Spatialisation */
        if (str_in(w, LEX_SP_IN))      { pend_sp = D_SP_IN;      continue; }
        if (str_in(w, LEX_SP_OUT))     { pend_sp = D_SP_OUT;     continue; }
        if (str_in(w, LEX_SP_ABOVE))   { pend_sp = D_SP_ABOVE;   continue; }
        if (str_in(w, LEX_SP_BELOW))   { pend_sp = D_SP_BELOW;   continue; }
        if (str_in(w, LEX_SP_TOWARD))  { pend_sp = D_SP_TOWARD;  continue; }
        if (str_in(w, LEX_SP_BETWEEN)) { pend_sp = D_SP_BETWEEN; continue; }
        if (str_in(w, LEX_SP_FROM))    { pend_sp = D_SP_FROM;    continue; }

        /* 4. Déterminants */
        if (str_in(w, LEX_DET_UNIV))    { pend_det = D_DET_UNIV; S->n_univ++; continue; }
        if (str_in(w, LEX_DET_NULL))    { pend_det = D_DET_NULL; clause_neg++; pend_mod = (clause_neg >= 2) ? D_MOD_DBLNEG_POS : D_MOD_NEG; S->n_null++; S->n_neg++; continue; }
        if (str_in(w, LEX_DET_PARTIAL)) { pend_det = D_DET_PARTIAL; S->n_partial++; continue; }
        if (str_in(w, LEX_DET_DEM))     { pend_det = D_DET_DEM; continue; }
        if (str_in(w, LEX_DET_DEF))     { if (pend_det == D_DET_NONE) pend_det = D_DET_DEF; continue; }
        if (str_in(w, LEX_DET_INDEF))   { if (pend_det == D_DET_NONE) pend_det = D_DET_INDEF; continue; }

        /* 5. Auxiliaires (préparent la détection de voix passive !) */
        if (str_in(w, LEX_AUX_BE_PRES)) { cur_vt = S_VT_ACT_PRES; be_aux = 1; seen_verb = 1; continue; }
        if (str_in(w, LEX_AUX_BE_PAST)) { cur_vt = S_VT_ACT_PAST; be_aux = 2; seen_verb = 1; continue; }
        if (str_in(w, LEX_AUX_HAVE))    { seen_verb = 1; continue; }
        if (str_in(w, LEX_AUX_FUT))     { cur_vt = S_VT_ACT_FUT; seen_verb = 1; continue; }

        /* 6. Modalités & Attribution / Polyphonie */
        if (str_in(w, LEX_MD_DEONT_MUST)) { cur_md = D_MD_DEONT_MUST; seen_verb = 1; continue; }
        if (str_in(w, LEX_MD_DEONT_PERM)) { cur_md = D_MD_DEONT_PERM; }
        if (str_in(w, LEX_MD_AXIO_POS))   { cur_md = D_MD_AXIO_POS; }
        if (str_in(w, LEX_MD_AXIO_NEG))   { cur_md = D_MD_AXIO_NEG; }
        if (str_in(w, LEX_ATT_THESIS))    { cur_att = D_ATT_THESIS; S->n_thesis++; }
        if (str_in(w, LEX_ATT_CRITIQUE))  { cur_att = D_ATT_CRITIQUE; S->n_critique++; }
        if (str_in(w, LEX_ATT_MYTH))      { cur_att = D_ATT_MYTH; S->n_myth++; }
        if (str_in(w, LEX_FIG_METAPHOR))  { pend_fig = D_FIG_METAPHOR; if (strcmp(w, "like") == 0 || strcmp(w, "comme") == 0) continue; }

        /* 7. Modulateurs & Double négation / Litote */
        uint64_t word_mod = pend_mod;
        int is_pure_mod = 0;
        if (str_in(w, LEX_MOD_NEG)) {
            clause_neg++;
            if (clause_neg >= 2) {
                pend_mod = D_MOD_DBLNEG_POS; pend_fig = D_FIG_LITOTE; S->n_dblneg++;
            } else {
                pend_mod = D_MOD_NEG; S->n_neg++;
            }
            is_pure_mod = 1;
        } else if (str_in(w, LEX_MOD_EXTREME)) {
            pend_mod = D_MOD_EXTREME; pend_fig = D_FIG_HYPERBOLE; cur_md = D_MD_EPIST_CERT; S->n_extreme++; is_pure_mod = 1;
        } else if (str_in(w, LEX_MOD_HEDGE)) {
            pend_mod = D_MOD_HEDGE; cur_md = D_MD_EPIST_PROB; S->n_hedge++; is_pure_mod = 1;
        } else if (str_in(w, LEX_MOD_MORE)) {
            word_mod = D_MOD_MORE; S->n_more++;
            if (strcmp(w, "more") == 0 || strcmp(w, "plus") == 0) { pend_mod = D_MOD_MORE; is_pure_mod = 1; }
        } else if (str_in(w, LEX_MOD_LESS)) {
            word_mod = D_MOD_LESS; S->n_less++;
            if (strcmp(w, "less") == 0 || strcmp(w, "moins") == 0) { pend_mod = D_MOD_LESS; is_pure_mod = 1; }
        }
        if (is_pure_mod) continue;

        /* 8. Échelle d'analyse MICRO / MESO / MACRO */
        uint64_t scale = D_SC_NONE;
        if (str_in(w, LEX_SCALE_MICRO))      { scale = D_SC_MICRO; sc_counts[D_SC_MICRO]++; }
        else if (str_in(w, LEX_SCALE_MESO))  { scale = D_SC_MESO;  sc_counts[D_SC_MESO]++; }
        else if (str_in(w, LEX_SCALE_MACRO)) { scale = D_SC_MACRO; sc_counts[D_SC_MACRO]++; }

        /* 9. Mot porteur de sens : POS, Fonction surface, Rôle thématique profond */
        if (len < 2) continue;
        uint64_t pos = S_POS_NOUN, fn = S_FN_NONE, role = S_ROLE_NONE, vt = cur_vt;

        int is_past_part = (len > 4 && (strcmp(w + len - 2, "ed") == 0 || strcmp(w + len - 2, "en") == 0 ||
                            (is_fr && (strcmp(w + len - 1, "e") == 0 || strcmp(w + len - 2, "es") == 0))));
        if (str_in(w, LEX_PRON)) {
            pos = S_POS_PRON;
            fn  = seen_verb ? S_FN_OBJ_DIR : S_FN_SUBJ;
            role = seen_verb ? S_ROLE_PAT : S_ROLE_AGENT;
        } else if (be_aux && (is_past_part || str_in(w, LEX_VERBS))) {
            /* VOIX PASSIVE DÉTECTÉE ! */
            pos = S_POS_VERB; fn = S_FN_PRED;
            vt = (be_aux == 2) ? S_VT_PASS_PAST : S_VT_PASS_PRES;
            is_passive = 1; seen_verb = 1; be_aux = 0;
            /* Rétro-bascule les sujets de la clause courante de AGENT -> PATIENT ! */
            for (int k = S->n_words - 1; k >= 0; k--) {
                if (GET_DEPTH(S->words[k]) != cur_depth) break;
                if (GET_FN(S->words[k]) == S_FN_SUBJ && GET_ROLE(S->words[k]) == S_ROLE_AGENT) {
                    S->words[k].syntax = (S->words[k].syntax & ~(0xFULL << 8)) | (S_ROLE_PAT << 8);
                }
            }
        } else if (pend_det == D_DET_NONE && (str_in(w, LEX_VERBS) || str_in(w, LEX_ATT_THESIS) || str_in(w, LEX_ATT_CRITIQUE))) {
            pos = S_POS_VERB; fn = S_FN_PRED; seen_verb = 1; be_aux = 0;
        } else if (pend_det == D_DET_NONE && len > 4 && (strcmp(w + len - 2, "ed") == 0 || strcmp(w + len - 3, "ait") == 0)) {
            pos = S_POS_VERB; fn = S_FN_PRED; vt = S_VT_ACT_PAST; seen_verb = 1; be_aux = 0;
        } else if (pend_det == D_DET_NONE && len > 5 && (strcmp(w + len - 3, "ing") == 0 || strcmp(w + len - 3, "ize") == 0 ||
                               strcmp(w + len - 3, "ate") == 0 || strcmp(w + len - 3, "ify") == 0)) {
            pos = S_POS_VERB; fn = S_FN_PRED; seen_verb = 1; be_aux = 0;
        } else if (len > 4 && (strcmp(w + len - 2, "ly") == 0 || (is_fr && len > 6 && strcmp(w + len - 4, "ment") == 0))) {
            pos = S_POS_ADV; fn = S_FN_ATTR;
        } else if (len > 4 && (strcmp(w + len - 3, "ous") == 0 || strcmp(w + len - 3, "ive") == 0 ||
                               strcmp(w + len - 3, "ful") == 0 || strcmp(w + len - 2, "al") == 0 ||
                               strcmp(w + len - 2, "ic") == 0 || word_mod == D_MOD_MORE || word_mod == D_MOD_LESS ||
                               (pend_det != D_DET_NONE && (strcmp(w + len - 3, "ing") == 0 || strcmp(w + len - 3, "ate") == 0 || strcmp(w + len - 2, "ed") == 0)) ||
                               (is_fr && (strcmp(w, "verte") == 0 || strcmp(w, "vert") == 0 || strcmp(w, "vite") == 0)))) {
            pos = S_POS_ADJ; fn = S_FN_ATTR;
        } else {
            pos = S_POS_NOUN;
            if (pend_agent && is_passive)       { fn = S_FN_COMP_AGENT; role = S_ROLE_AGENT; pend_agent = 0; }
            else if (pend_agent)                { fn = S_FN_OBJ_IND;    role = S_ROLE_INSTR; pend_agent = 0; }
            else if (pend_instr)                { fn = S_FN_OBJ_IND;    role = S_ROLE_INSTR; pend_instr = 0; }
            else if (pend_sp != D_SP_NONE)      { fn = S_FN_LOC;        role = S_ROLE_FRAME; }
            else if (pend_lnk == D_LNK_COMP)    { fn = S_FN_COMP;       role = S_ROLE_PAT; }
            else if (pend_lnk == D_LNK_CAUSE)   { fn = S_FN_CAUSE;      role = S_ROLE_AGENT; }
            else if (!seen_verb)                { fn = S_FN_SUBJ;       role = S_ROLE_AGENT; }
            else                                { fn = S_FN_OBJ_DIR;    role = (cur_sub == S_SUB_COMPLETIVE) ? S_ROLE_THESIS : S_ROLE_PAT; }
        }

        uint64_t r40 = g64_root40(w, len);

        /* Détection automatique d'OXYMORE / ANTITHÈSE via alix_semlex64.bin ! */
        uint64_t fig = pend_fig;
        if (sl && S->n_words > 0) {
            int back = S->n_words - 4; if (back < 0) back = 0;
            for (int k = S->n_words - 1; k >= back; k--) {
                uint32_t rm = semlex_lookup(sl, GET_ROOT(S->words[k]), r40, NULL);
                if (rm & SEM_ANTONYM) {
                    fig = D_FIG_OXYMORON;
                    S->n_oxymoron++;
                    break;
                }
            }
        }

        S->words[S->n_words].syntax    = pack_syntax(pos, fn, role, vt, cur_depth, cur_sub, r40);
        S->words[S->n_words].discourse = pack_discourse(pend_sp, pend_det, word_mod, pend_lnk, cur_md, cur_att, scale, fig);
        S->n_words++;

        if (is_passive) S->n_passive = 1;
        pend_det = D_DET_NONE; pend_sp = D_SP_NONE; pend_mod = D_MOD_NEUT; pend_lnk = D_LNK_NONE; pend_fig = D_FIG_LITERAL;
    }

    /* Échelle dominante */
    int best_sc = 0;
    for (int sc = 1; sc <= 3; sc++) if (sc_counts[sc] > best_sc) { best_sc = sc_counts[sc]; S->dom_scale = (uint64_t)sc; }

    /* Étape 3 : Extraction des chemins contextuels thématiques (normalisés VOIX PASSIVE !) */
    uint64_t acc = 0xCBF29CE484222325ULL;
    uint64_t last_agent = 0, last_pred = 0, last_pred_mod = 0, last_pat = 0, last_clause_head = 0;

    for (int i = 0; i < S->n_words; i++) {
        AlixMot128 m = S->words[i];
        uint64_t r  = GET_ROOT(m), fn = GET_FN(m), rl = GET_ROLE(m);
        uint64_t sp = GET_SP(m), md = GET_MOD(m), lk = GET_LNK(m);

        acc = g64_bind(acc, lk ? lk : rl, m.syntax ^ g64_rotl(m.discourse, 19));
        if (!r || r == 0xABCDEFULL) continue;

        if (i + 1 < S->n_words) {
            uint64_t rn = GET_ROOT(S->words[i + 1]);
            if (rn && rn != 0xABCDEFULL) {
                uint64_t lnk_ab = GET_LNK(S->words[i + 1]) ? GET_LNK(S->words[i + 1]) : GET_ROLE(S->words[i + 1]);
                g128_add_path(S, g64_bind((r << 4) | rl, lnk_ab, (rn << 4) | GET_ROLE(S->words[i + 1])), P64_EDGE_ADJ);
            }
        }

        if (lk == D_LNK_CAUSE || lk == D_LNK_EFFECT || lk == D_LNK_OPPOS || lk == D_LNK_CONCESS || lk == D_LNK_COND_SUFF || lk == D_LNK_COMP) {
            if (last_clause_head) g128_add_path(S, g64_bind(last_clause_head, lk + 32ULL, r), P64_EDGE_CLAUSE);
            if (lk != D_LNK_COMP) { last_agent = 0; last_pred = 0; last_pat = 0; }
        }

        if (rl == S_ROLE_AGENT) {
            last_agent = r; last_clause_head = r;
            /* En voix passive, PATIENT précède AGENT : on forge AGENT -> PRED -> PATIENT ! */
            if (last_pat && last_pred) g128_add_path(S, g64_bind3(last_agent, (last_pred << 3) | last_pred_mod, last_pat, P64_EDGE_SPO), P64_EDGE_SPO);
            if (last_pat)              g128_add_path(S, g64_bind(last_agent, P64_EDGE_SP_PAIR, last_pat), P64_EDGE_SP_PAIR);
        } else if (fn == S_FN_PRED) {
            last_pred = r; last_pred_mod = md;
            if (!last_clause_head) last_clause_head = r;
        } else if (rl == S_ROLE_PAT || rl == S_ROLE_THESIS || rl == S_ROLE_INSTR) {
            last_pat = r;
            if (last_agent && last_pred) g128_add_path(S, g64_bind3(last_agent, (last_pred << 3) | last_pred_mod, r, P64_EDGE_SPO), P64_EDGE_SPO);
            if (last_agent)              g128_add_path(S, g64_bind(last_agent, P64_EDGE_SP_PAIR, r), P64_EDGE_SP_PAIR);
        } else if (fn == S_FN_LOC && sp != D_SP_NONE) {
            uint64_t anchor = last_pred ? last_pred : last_agent;
            if (anchor) g128_add_path(S, g64_bind(anchor, (P64_EDGE_SPATIAL << 4) | sp, r), P64_EDGE_SPATIAL);
        } else if (fn == S_FN_ATTR) {
            uint64_t tn = 0;
            if (i + 1 < S->n_words && GET_POS(S->words[i + 1]) == S_POS_NOUN) tn = GET_ROOT(S->words[i + 1]);
            else if (i > 0 && GET_POS(S->words[i - 1]) == S_POS_NOUN)         tn = GET_ROOT(S->words[i - 1]);
            if (tn && tn != 0xABCDEFULL) g128_add_path(S, g64_bind(tn, (P64_EDGE_ATTR << 4) | md, r), P64_EDGE_ATTR);
        }
    }
    S->path_hash = acc;
}

ALIX_API int alix_g64_encode_sentence(const char *text, uint64_t *out_words, int max_words, uint64_t *out_path_hash) {
    G128Sentence S;
    g128_parse(NULL, text, &S);
    int n = S.n_words < max_words ? S.n_words : max_words;
    if (out_words) for (int i = 0; i < n; i++) out_words[i] = S.words[i].syntax;
    if (out_path_hash) *out_path_hash = S.path_hash;
    return n;
}

ALIX_API int alix_g64_encode_sentence_128(void *semlex_handle, const char *text, AlixMot128 *out_words, int max_words, uint64_t *out_path_hash) {
    G128Sentence S;
    g128_parse((const AlixSLCtx *)semlex_handle, text, &S);
    int n = S.n_words < max_words ? S.n_words : max_words;
    if (out_words && n > 0) memcpy(out_words, S.words, (size_t)n * sizeof(AlixMot128));
    if (out_path_hash) *out_path_hash = S.path_hash;
    return n;
}

ALIX_API int alix_g64_extract_paths(const char *text, uint64_t *out_paths, int max_paths) {
    G128Sentence S;
    g128_parse(NULL, text, &S);
    int n = S.n_paths < max_paths ? S.n_paths : max_paths;
    if (out_paths && n > 0) memcpy(out_paths, S.paths, (size_t)n * sizeof(uint64_t));
    return n;
}

static float g128_compare(
    const AlixSLCtx *sl, const G128Sentence *A, const G128Sentence *B,
    int *out_links, float *out_oppos, float *out_sem, int *out_sem_hits
) {
    float score = 0.0f, oppos_delta = 0.0f, sem_delta = 0.0f;
    int links = 0, sh = 0;

    for (int i = 0; i < A->n_paths; i++) {
        for (int j = 0; j < B->n_paths; j++) {
            if (A->paths[i] == B->paths[j]) {
                score += (A->path_types[i] == P64_EDGE_SPO || A->path_types[i] == P64_EDGE_CLAUSE) ? 3.2f : 2.1f;
                links++;
                break;
            }
        }
    }

    int max_a = A->n_words < 24 ? A->n_words : 24;
    int max_b = B->n_words < 28 ? B->n_words : 28;
    for (int i = 0; i < max_a; i++) {
        AlixMot128 ma = A->words[i];
        uint64_t ra = GET_ROOT(ma);
        if (!ra || ra == 0xABCDEFULL) continue;
        uint64_t rla = GET_ROLE(ma), mda = GET_MOD(ma), spa = GET_SP(ma), dta = GET_DET(ma);
        uint64_t sca = GET_SCALE(ma), ata = GET_ATT(ma);
        int neg_a = (mda == D_MOD_NEG);

        for (int j = 0; j < max_b; j++) {
            AlixMot128 mb = B->words[j];
            uint64_t rb = GET_ROOT(mb);
            if (!rb || rb == 0xABCDEFULL) continue;
            uint64_t mdb = GET_MOD(mb);
            int neg_b = (mdb == D_MOD_NEG);

            if (ra == rb) {
                float w_hit = 0.45f;
                if (rla != S_ROLE_NONE && rla == GET_ROLE(mb)) w_hit += 0.40f; /* Même AGENT ou PATIENT ! */
                if (spa != D_SP_NONE   && spa == GET_SP(mb))   w_hit += 0.30f;
                if (dta != D_DET_NONE  && dta == GET_DET(mb))  w_hit += 0.25f;
                if (sca != D_SC_NONE   && sca == GET_SCALE(mb)) w_hit += 0.25f;
                if (ata != D_ATT_DIRECT && ata == GET_ATT(mb)) w_hit += 0.25f;

                if (neg_a != neg_b) oppos_delta -= 0.75f;
                else if ((mda == D_MOD_MORE && mdb == D_MOD_LESS) || (mda == D_MOD_LESS && mdb == D_MOD_MORE)) oppos_delta -= 0.70f;
                else if (mda != D_MOD_NEUT && mda == mdb) oppos_delta += 0.55f;

                if (B->oppos_pos >= 0) oppos_delta += (j >= B->oppos_pos) ? 0.35f : -0.15f;
                score += w_hit;
                break;
            } else if (sl) {
                /* SÉMANTIQUE LEXICALE O(1) : Synonyme, Antonyme, Hyperonyme, Méronyme, Causes ! */
                float sw = 1.0f;
                uint32_t rm = semlex_lookup(sl, ra, rb, &sw);
                if (rm) {
                    float w_norm = fminf(sw, 3.0f) * 0.45f;
                    if (rm & SEM_SYNONYM) {
                        sem_delta += (neg_a != neg_b) ? -0.50f * w_norm : 0.65f * w_norm;
                        sh++;
                    }
                    if (rm & SEM_ANTONYM) {
                        /* Antonyme + négation ("not cold" == "hot") = CONCORDANCE ! Sinon = CONTRADICTION ! */
                        oppos_delta += (neg_a != neg_b) ? +0.75f : -0.80f;
                        sh++;
                    }
                    if (rm & (SEM_HYPERNYM | SEM_HYPONYM | SEM_MERONYM | SEM_HOLONYM)) {
                        sem_delta += 0.40f * w_norm;
                        sh++;
                    }
                    if (rm & SEM_CAUSES) {
                        sem_delta += 0.55f * w_norm;
                        sh++;
                    }
                }
            }
        }
    }

    if (out_links)    *out_links    += links;
    if (out_oppos)    *out_oppos    += oppos_delta;
    if (out_sem)      *out_sem      += sem_delta;
    if (out_sem_hits) *out_sem_hits += sh;
    return score;
}

static float g128_comparative_blank(const G128Sentence *Q, const G128Sentence *C) {
    int blank_idx = -1;
    for (int i = 0; i < Q->n_words; i++) if (GET_ROOT(Q->words[i]) == 0xABCDEFULL) { blank_idx = i; break; }
    if (blank_idx < 0 || C->n_words == 0) return 0.0f;

    uint64_t cr = GET_ROOT(C->words[0]);
    int c_pos = -1;
    for (int i = 0; i < blank_idx; i++) if (GET_ROOT(Q->words[i]) == cr) { c_pos = i; break; }
    if (c_pos < 0) return 0.0f;

    int comp_dir = 0, comp_pos = -1, than_pos = -1;
    for (int i = 0; i < blank_idx; i++) {
        uint64_t m = GET_MOD(Q->words[i]), l = GET_LNK(Q->words[i]);
        if (m == D_MOD_MORE && comp_pos < 0)      { comp_dir = +1; comp_pos = i; }
        else if (m == D_MOD_LESS && comp_pos < 0) { comp_dir = -1; comp_pos = i; }
        if (l == D_LNK_COMP && than_pos < 0)      { than_pos = i; }
    }
    if (comp_dir == 0) return 0.0f;

    int c_side = (than_pos >= 0 && c_pos >= than_pos) ? -1 : +1;
    int c_rank = c_side * comp_dir;

    int link_flip = +1;
    for (int i = (than_pos > 0 ? than_pos : comp_pos); i <= blank_idx; i++) {
        uint64_t l = GET_LNK(Q->words[i]);
        if (l == D_LNK_OPPOS || l == D_LNK_CONCESS) link_flip = -1;
    }

    int after_dir = 0, after_neg = 0;
    for (int i = blank_idx + 1; i < Q->n_words; i++) {
        uint64_t m = GET_MOD(Q->words[i]);
        if (m == D_MOD_MORE)      after_dir += 1;
        else if (m == D_MOD_LESS) after_dir -= 1;
        else if (m == D_MOD_NEG)  after_neg = 1;
    }
    if (after_dir == 0) return 0.0f;
    if (after_neg) after_dir = -after_dir;
    return (c_rank == (after_dir > 0 ? +1 : -1) * link_flip) ? 1.65f : -1.65f;
}

ALIX_API int alix_g64_score_qcm(
    void             *paths_handle,
    void             *semlex_handle,
    const char       *q_text,
    int               n_choices,
    const char      **choice_texts,
    const char      **evidence_sents,
    int               n_sents,
    AlixGram64ScoreC *out_scores
) {
    if (!q_text || n_choices <= 0 || !choice_texts || !out_scores) return -1;
    if (n_choices > 16) n_choices = 16;

    const AlixP64Ctx *pctx = (const AlixP64Ctx *)paths_handle;
    const AlixSLCtx  *sctx = (const AlixSLCtx  *)semlex_handle;

    G128Sentence Q;
    g128_parse(sctx, q_text, &Q);

    int ns = n_sents > 20 ? 20 : (n_sents < 0 ? 0 : n_sents);
    G128Sentence ev_buf[20];
    for (int s = 0; s < ns; s++) g128_parse(sctx, evidence_sents ? evidence_sents[s] : "", &ev_buf[s]);

    float raw_scores[16];
    for (int i = 0; i < n_choices; i++) {
        memset(&out_scores[i], 0, sizeof(AlixGram64ScoreC));
        G128Sentence C;
        g128_parse(sctx, choice_texts[i] ? choice_texts[i] : "", &C);
        out_scores[i].path_signature = g64_bind(Q.path_hash, D_LNK_EFFECT, C.path_hash);

        float best_path = 0.0f, best_oppos = 0.0f, best_sem = 0.0f;
        int total_links = 0, total_sh = 0;

        float q_oppos = 0.0f, q_sem = 0.0f;
        int q_links = 0, q_sh = 0;
        float qc_path = g128_compare(sctx, &Q, &C, &q_links, &q_oppos, &q_sem, &q_sh);
        total_links += q_links; total_sh += q_sh;

        for (int s = 0; s < ns; s++) {
            float op = 0.0f, sm = 0.0f; int lk = 0, sh = 0;
            float sc = g128_compare(sctx, &C, &ev_buf[s], &lk, &op, &sm, &sh);
            float q_ev = g128_compare(NULL, &Q, &ev_buf[s], NULL, NULL, NULL, NULL);
            if (q_ev > 0.4f) sc *= (1.0f + 0.25f * fminf(q_ev, 3.0f));
            if (sc + 0.5f * sm > best_path + 0.5f * best_sem) { best_path = sc; best_oppos = op; best_sem = sm; }
            total_links += lk; total_sh += sh;
        }
        out_scores[i].path_alignment       = best_path + 0.30f * qc_path;
        out_scores[i].polarity_oppos_score = best_oppos + 0.45f * q_oppos;
        out_scores[i].semlex_score         = best_sem + 0.55f * q_sem;
        out_scores[i].matched_links        = total_links;
        out_scores[i].semlex_hits          = total_sh;

        /* Chemins thématiques O(1) dans alix_paths64.bin */
        float mmap_sc = 0.0f;
        int mmap_hits = 0;
        if (pctx) {
            for (int k = 0; k < C.n_paths; k++) {
                float w = p64_lookup(pctx, C.paths[k]);
                if (w > 0.0f) { mmap_sc += 0.40f * w; mmap_hits++; }
            }
            int mq = Q.n_words < 10 ? Q.n_words : 10;
            int mc = C.n_words < 8  ? C.n_words : 8;
            for (int qi = 0; qi < mq; qi++) {
                uint64_t qr = GET_ROOT(Q.words[qi]);
                if (!qr || qr == 0xABCDEFULL) continue;
                for (int ci = 0; ci < mc; ci++) {
                    uint64_t cr = GET_ROOT(C.words[ci]);
                    if (!cr || cr == 0xABCDEFULL || cr == qr) continue;
                    float w1 = p64_lookup(pctx, g64_bind(qr, P64_EDGE_SP_PAIR, cr));
                    float w2 = p64_lookup(pctx, g64_bind(cr, P64_EDGE_SP_PAIR, qr));
                    if (w1 > 0.0f) { mmap_sc += 0.65f * w1; mmap_hits++; }
                    if (w2 > 0.0f) { mmap_sc += 0.50f * w2; mmap_hits++; }
                }
            }
            if (C.n_words > 0) mmap_sc /= (1.0f + 0.15f * (float)C.n_words);
        }
        out_scores[i].mmap_path_score = mmap_sc;
        out_scores[i].mmap_hits = mmap_hits;

        /* Épistémologie, Modalité, Attribution & Échelle MICRO/MESO/MACRO */
        float qm = 0.0f;
        if (C.n_partial > 0 || C.n_hedge > 0) qm += 0.40f;
        if ((C.n_univ > 0 || C.n_extreme > 0) && Q.n_univ == 0 && Q.n_extreme == 0) qm -= 0.30f;
        if (Q.n_univ > 0 && C.n_univ > 0)       qm += 0.40f;
        if (Q.n_partial > 0 && C.n_partial > 0) qm += 0.35f;
        if (C.n_causal > 0) qm += 0.20f;
        if (C.n_oppos > 0)  qm += 0.15f;
        if (Q.dom_scale != D_SC_NONE && Q.dom_scale == C.dom_scale) qm += 0.30f; /* Alignement MICRO/MESO/MACRO ! */
        out_scores[i].quant_modality_score = qm;

        float comp = g128_comparative_blank(&Q, &C);
        out_scores[i].comparative_score = comp;

        raw_scores[i] = out_scores[i].path_alignment
                      + 0.90f * out_scores[i].mmap_path_score
                      + 0.85f * out_scores[i].semlex_score
                      + 0.75f * out_scores[i].quant_modality_score
                      + 0.85f * out_scores[i].polarity_oppos_score
                      + 1.30f * out_scores[i].comparative_score;
    }

    float mean = 0.0f;
    for (int i = 0; i < n_choices; i++) mean += raw_scores[i];
    mean /= (float)n_choices;
    for (int i = 0; i < n_choices; i++) out_scores[i].contrasted_score = raw_scores[i] - mean;
    return 0;
}
