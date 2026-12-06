/*
 * ==============================================================================
 *  ALIX ZEROS TYPÉS — JOURNAL BINAIRE APPEND-ONLY 32 OCTETS (`alix_zeros.bin`)
 * ==============================================================================
 *  Ferme la boucle Discret -> Continu : le vide dit POURQUOI il refuse.
 *    1. ABST_NEANT        : référent absent du graphe        -> STOP
 *    2. ABST_COUVERTURE   : nœuds présents, arêtes absentes  -> EXTRAIRE (ex: Philo)
 *    3. ABST_TYPAGE       : arêtes là, ALIX_COMP == 0        -> clustering 33e atome / reformuler
 *    4. ABST_TEMOIN       : compo légale, tiers/garde absent -> chercher témoin / variable
 *    5. TRACE_NON_SOUMISE : proposition non soumise à l'organe -> audite taux_de_saisine
 * ==============================================================================
 */
#ifndef ALIX_ZEROS_H
#define ALIX_ZEROS_H

#include <stdint.h>
#include <stdio.h>
#include <string.h>

#ifdef _WIN32
  #define WIN32_LEAN_AND_MEAN
  #include <windows.h>
#endif

typedef enum {
    ALIX_ZERO_NONE         = 0,
    ALIX_ABST_NEANT        = 1,
    ALIX_ABST_COUVERTURE   = 2,
    ALIX_ABST_TYPAGE       = 3,
    ALIX_ABST_TEMOIN       = 4,
    ALIX_TRACE_NON_SOUMISE = 5
} AlixZeroKind;

typedef enum {
    ALIX_ZSTAGE_ANCHOR  = 1,
    ALIX_ZSTAGE_PIVOT   = 2,
    ALIX_ZSTAGE_COMPOSE = 3,
    ALIX_ZSTAGE_VERDICT = 4
} AlixZeroStage;

#pragma pack(push, 1)
typedef struct {
    uint64_t ts_us;       /* Horodatage microsecondes */
    uint32_t src_dense;   /* Nœud dense A (0xFFFFFFFF si néant) */
    uint32_t dst_dense;   /* Nœud dense B (0xFFFFFFFF si néant) */
    uint8_t  zero_kind;   /* AlixZeroKind (1..5) */
    uint8_t  stage;       /* AlixZeroStage (1..4) */
    uint8_t  atom_a;      /* Atome gauche (0..31, ou 255) */
    uint8_t  atom_b;      /* Atome droit  (0..31, ou 255) */
    uint8_t  sort_pair;   /* (sort_a << 4) | sort_b */
    uint8_t  intent_id;   /* 0=OUVERT, 1=CAUSE, 2=MECANISME, 3=DEF, 4=NORMATIF, 5=SPATIAL */
    uint16_t domain_id;   /* 0=GEN, 1=MICRO, 2=MESO, 3=MACRO (ou domain_id fin) */
    uint64_t q_hash;      /* BLAKE2b-64 de la question */
} AlixZeroRec;
#pragma pack(pop)

typedef char _chk_alix_zero_rec[sizeof(AlixZeroRec) == 32 ? 1 : -1];

static inline const char *alix_zero_kind_name(int k) {
    switch (k) {
        case ALIX_ABST_NEANT:        return "ABST_NEANT";
        case ALIX_ABST_COUVERTURE:   return "ABST_COUVERTURE";
        case ALIX_ABST_TYPAGE:       return "ABST_TYPAGE";
        case ALIX_ABST_TEMOIN:       return "ABST_TEMOIN";
        case ALIX_TRACE_NON_SOUMISE: return "TRACE_NON_SOUMISE";
        default:                     return "NONE";
    }
}

static inline const char *alix_zero_directive(int k) {
    switch (k) {
        case ALIX_ABST_NEANT:        return "STOP (referent absent du graphe)";
        case ALIX_ABST_COUVERTURE:   return "EXTRAIRE (noeuds presents, aretes pensantes manquantes)";
        case ALIX_ABST_TYPAGE:       return "REFORMULER / CANDIDAT_ATOME (aretes presentes, compo vide)";
        case ALIX_ABST_TEMOIN:       return "CHERCHER_TEMOIN (tiers/hub/corroboration manquant)";
        case ALIX_TRACE_NON_SOUMISE: return "ALERTE_SAISINE (proposition contournee en amont)";
        default:                     return "OK";
    }
}

static inline uint64_t alix_now_us(void) {
#ifdef _WIN32
    FILETIME ft;
    GetSystemTimeAsFileTime(&ft);
    uint64_t t = ((uint64_t)ft.dwHighDateTime << 32) | (uint64_t)ft.dwLowDateTime;
    return (t - 116444736000000000ULL) / 10ULL;
#else
    return 0ULL;
#endif
}

typedef struct {
    FILE *fp;
    int   count;
} AlixZeroLog;

static inline int alix_zlog_open(AlixZeroLog *log, const char *path) {
    memset(log, 0, sizeof(*log));
    if (!path || !path[0]) return -1;
    FILE *f = fopen(path, "ab+");
    if (!f) return -1;
    fseek(f, 0, SEEK_END);
    if (ftell(f) == 0) {
        uint8_t hdr[32];
        memset(hdr, 0, sizeof(hdr));
        memcpy(hdr, "ALIXZR01", 8);
        fwrite(hdr, 1, 32, f);
    }
    log->fp = f;
    return 0;
}

static inline void alix_zlog_append(
    AlixZeroLog *log,
    uint32_t src_dense, uint32_t dst_dense,
    uint8_t zero_kind, uint8_t stage,
    uint8_t atom_a, uint8_t atom_b,
    uint8_t sort_pair, uint8_t intent_id,
    uint16_t domain_id, uint64_t q_hash
) {
    if (!log || !log->fp) return;
    AlixZeroRec rec;
    rec.ts_us     = alix_now_us();
    rec.src_dense = src_dense;
    rec.dst_dense = dst_dense;
    rec.zero_kind = zero_kind;
    rec.stage     = stage;
    rec.atom_a    = atom_a;
    rec.atom_b    = atom_b;
    rec.sort_pair = sort_pair;
    rec.intent_id = intent_id;
    rec.domain_id = domain_id;
    rec.q_hash    = q_hash;
    fwrite(&rec, sizeof(AlixZeroRec), 1, log->fp);
    log->count++;
}

static inline void alix_zlog_close(AlixZeroLog *log) {
    if (log && log->fp) {
        fflush(log->fp);
        fclose(log->fp);
        log->fp = NULL;
    }
}

#endif /* ALIX_ZEROS_H */
