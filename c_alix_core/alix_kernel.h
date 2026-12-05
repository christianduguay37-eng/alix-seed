/*
 * ==============================================================================
 *  ALIX C-CORE v2.0 — MICRO-NOYAU C99 UNIVERSEL & INTERFACE CARTOUCHES (0 TOKEN)
 * ==============================================================================
 *  Architecture :
 *    - Micro-noyau C99 pur (Win32 API native, zéro dépendance, zéro GPU, 0 token).
 *    - Système de Cartouches enfichables (drivers mmap / texte / solveurs / cortex).
 *    - Compilable en exécutable autonome (alix_core.exe) ET en DLL (alix_core.dll).
 * ==============================================================================
 */
#ifndef ALIX_KERNEL_H
#define ALIX_KERNEL_H

#include <stdint.h>
#include <stddef.h>

#ifdef _WIN32
  #ifdef ALIX_BUILD_DLL
    #define ALIX_API __declspec(dllexport)
  #else
    #define ALIX_API
  #endif
#else
  #define ALIX_API
#endif

#define ALIX_MAX_CARTRIDGES 32
#define ALIX_MAX_PATH_HOPS  8
#define ALIX_MAX_LABEL_LEN  256

/* Types de Cartouches supportés par le Micro-Noyau */
typedef enum {
    ALIX_CART_GRAPH  = 1, /* Graphe binaire mmap (ex: AlixCerveauV4 KSILSHD4) */
    ALIX_CART_TEXT   = 2, /* Index texte / Markdown / FTS / NEAR-12 */
    ALIX_CART_SOLVER = 3, /* Solveur déterministe (CDCL/SAT, Algèbre, SI) */
    ALIX_CART_CORTEX = 4  /* Optionnel : lecteur chirurgical GGUF (C-Alix V1) */
} AlixCartridgeKind;

/* Résultat d'une arête / voisin */
typedef struct {
    uint64_t src_gid;
    uint64_t dst_gid;
    uint8_t  rel;
    uint8_t  flags;
    uint16_t hops;
    float    weight;
    uint32_t hits;
} AlixEdgeHit;

/* Résultat d'une traversée multi-sauts */
typedef struct {
    int      found;                       /* 1 = chemin trouvé, 0 = absent */
    int      contradicted;                /* 1 = arête CONTREDIT rencontrée */
    int      hop_count;                   /* Nombre de sauts (1..ALIX_MAX_PATH_HOPS) */
    float    score;                       /* Produit des poids */
    uint64_t nodes[ALIX_MAX_PATH_HOPS + 1];
    uint8_t  rels[ALIX_MAX_PATH_HOPS];
    double   elapsed_us;                  /* Latence mesurée en microsecondes */
} AlixPathResult;

/* Statistiques d'une Cartouche */
typedef struct {
    uint64_t total_nodes;
    uint64_t total_edges;
    uint64_t mapped_bytes;
    uint32_t shard_count;
    double   mount_ms;
} AlixCartStats;

/* Interface universelle d'une Cartouche (vtable C99) */
typedef struct AlixCartridge {
    const char       *name;
    AlixCartridgeKind kind;
    void             *ctx;

    int  (*open)(struct AlixCartridge *self, const char *path);
    void (*close)(struct AlixCartridge *self);
    int  (*stats)(struct AlixCartridge *self, AlixCartStats *out);

    /* Opérations cognitives de base (peuvent être NULL si non applicables à la cartouche) */
    int  (*find_node)(struct AlixCartridge *self, const char *label, int include_sanctuary, uint64_t *out_gid);
    int  (*get_label)(struct AlixCartridge *self, uint64_t gid, char *buf, size_t buf_sz);
    int  (*get_neighbors)(struct AlixCartridge *self, uint64_t gid, AlixEdgeHit *out, int max_out);
    int  (*traverse)(struct AlixCartridge *self, uint64_t src_gid, uint64_t dst_gid,
                     int max_hops, int include_sanctuary, AlixPathResult *out);
} AlixCartridge;

/* Micro-Noyau Alix : registre des Cartouches montées */
typedef struct {
    AlixCartridge *cartridges[ALIX_MAX_CARTRIDGES];
    int            count;
} AlixKernel;

/* API du Micro-Noyau */
ALIX_API void           alix_kernel_init(AlixKernel *k);
ALIX_API int            alix_kernel_mount(AlixKernel *k, AlixCartridge *cart, const char *path);
ALIX_API void           alix_kernel_shutdown(AlixKernel *k);
ALIX_API AlixCartridge *alix_kernel_get(AlixKernel *k, AlixCartridgeKind kind);

/* Noms des relations KSILSHD4 */
ALIX_API const char    *alix_rel_name(uint8_t rel);

/* Fabrique de la Cartouche #1 : AlixCerveauV4 KSILSHD4 mmap natif */
ALIX_API AlixCartridge *alix_cart_ksil_v4_create(void);

/*
 * Cartouche #2 — Moteur de Scoring Multi-Shards C99 (TOUS les shards factuels 0..7)
 * Lit l'ensemble du cerveau (4,77M nœuds / 9,24M arêtes : Exocerveau, ConceptNet,
 * Sciences/ArXiv, Code AST, Mémoire Vivante, Physique/Logique, Savoir Universel)
 * avec amortissement des hubs (Adamic-Adar + pondération causale/taxonomique).
 */
typedef struct {
    float direct_score;     /* Liens 1-saut & 2-sauts filtrés sur tous les shards */
    float adamic_adar;      /* Recouvrement de voisins rares partagés (tous shards) */
    float contradiction;    /* Pénalité si arête CONTREDIT détectée */
    float total_score;      /* Score fusionné prêt pour l'arbitre */
    int   matched_shards;   /* Nombre de shards ayant contribué au signal */
    int   shared_neighbors; /* Nombre de voisins spécifiques partagés */
} AlixChoiceScoreC;

ALIX_API int alix_score_qcm_all_shards(
    AlixCartridge    *graph_cart,
    const char      **q_terms,
    int               n_q,
    const char      **c_terms,
    int               n_c,
    AlixChoiceScoreC *out_score
);

/* Aides simples pour appel ctypes depuis Python (lifecycle géré en C99) */
ALIX_API void *alix_engine_open(const char *brain_dir);
ALIX_API void  alix_engine_close(void *handle);
ALIX_API int   alix_engine_score_choice(
    void             *handle,
    const char      **q_terms,
    int               n_q,
    const char      **c_terms,
    int               n_c,
    AlixChoiceScoreC *out_score
);
ALIX_API int   alix_engine_stats(void *handle, AlixCartStats *out);

/*
 * Cartouche #3 — Moteur de Champ Déductif & Propagation d'Activation (C99 pur)
 * Parallèle non-neuronal aux couches d'attention/propagation d'un réseau :
 *   - 3 couches de propagation dirigée sur les 9 shards mmap (4,77M nœuds / 9,24M arêtes)
 *   - Convergence multi-sources (bonus non-linéaire quand 2+ concepts de Q convergent sur C)
 *   - Inhibition logique (arêtes CONTREDIT -> potentiel négatif)
 *   - Alignement d'intention (causal, taxonomique, fonctionnel, négation)
 *   - Contraste compétitif inter-choix (soustraction du bruit de fond commun)
 */
#define ALIX_INTENT_GENERAL   0
#define ALIX_INTENT_CAUSAL    1 /* cause / leads to / results in / produces */
#define ALIX_INTENT_TAXONOMIC 2 /* is a / type of / example of / part of */
#define ALIX_INTENT_FUNCTION  3 /* used for / function / role / purpose */

typedef struct {
    float field_energy;     /* Énergie d'activation reçue de Q (après 3 couches) */
    float convergence_mass; /* Bonus de convergence multi-sources (porte AND) */
    float backward_energy;  /* Rétro-activation C -> Q (cohérence réciproque) */
    float inhibition;       /* Potentiel inhibiteur (contradictions) */
    float contrasted_score; /* Score final après inhibition latérale inter-choix */
    int   convergent_hits;  /* Nombre de nœuds touchés par >=2 sources distinctes de Q */
    int   active_layers;    /* Profondeur max ayant résonné (1..3) */
} AlixDeductiveScoreC;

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
);

/*
 * Cartouche #4 — Moteur d'Alignement Propositionnel SVO & Polarité (C99 pur)
 * Analyse les phrases-preuves de la Cathédrale en C99 pur (< 0.2 ms) :
 *   - Alignement Sujet-Prédicat-Objet (ordre + proximité au verbe/prédicat de Q)
 *   - Détection de définitions ("C is/are ... Q", "Q is called C")
 *   - Concordance / Contradiction de polarité directionnelle (increase vs decrease)
 *   - Négation locale entre C et le prédicat de Q
 */
typedef struct {
    float role_score;       /* Alignement SVO / proximité au prédicat de Q */
    float def_bonus;        /* Bonus phrase définitionnelle directe */
    float polarity_delta;   /* + si direction concordante, - si opposée */
    float contrasted_score; /* Score final après contraste inter-choix */
    int   matched_sents;    /* Nombre de phrases-preuves alignées */
} AlixPropScoreC;

ALIX_API int alix_engine_propositional_qcm(
    const char     *q_text,
    const char    **q_terms,
    int             n_q,
    int             n_choices,
    const char    **choice_texts,
    const char    **evidence_sents,
    int             n_sents,
    AlixPropScoreC *out_scores
);

/*
 * Cartouche #5 — Moteur Vectoriel Statique PPMI/SVD en C99 + SIMD AVX2/FMA
 * (0 neurone, 0 Transformer, 100 % algèbre linéaire sur la Cathédrale locale)
 *   - Monte `alix_ppmi_svd.bin` (32 768 mots × 128d float32, ~17 Mo) en MapViewOfFile
 *   - Produit scalaire 128d en 16 instructions AVX2 (_mm256_fmadd_ps)
 *   - Casse le mur de la paraphrase (food/energy <-> glucose/ATP) en < 50 µs
 */
typedef struct {
    float q_choice_cos;     /* Similarité cosinus directe vec(Q) . vec(C_i) */
    float best_sent_cos;    /* Résonance sémantique sur la meilleure phrase-preuve */
    float contrasted_score; /* Score final après inhibition latérale inter-choix */
    int   matched_words;    /* Mots du choix trouvés dans la table PPMI/SVD */
} AlixVecScoreC;

ALIX_API void *alix_vec_open(const char *vec_bin_path);
ALIX_API void  alix_vec_close(void *vec_handle);
ALIX_API int   alix_vec_score_qcm(
    void          *vec_handle,
    const char    *q_text,
    int            n_choices,
    const char   **choice_texts,
    const char   **evidence_sents,
    int            n_sents,
    AlixVecScoreC *out_scores
);

/*
 * Cartouche #6 — Index Inversé Binaire mmap C99 sur les 3,6M nœuds (shards 1,3,4,6,7)
 * Réveille les 720 Mo dormants de shard_03 (ArXiv/PubMed/Brevets), shard_01 (Obsidian),
 * shard_04 (Code AST) et les concepts multi-mots de shard_06/07 en < 30 µs !
 */
typedef struct {
    float cooc_ppmi;        /* Co-occurrence PPMI exacte dans les 3,6M nœuds */
    float contrasted_score; /* Score final après porte de marge inter-choix */
    int   shared_docs;      /* Nombre de nœuds (ArXiv/Obsidian/Wiki) contenant Q ET C */
} AlixInvScoreC;

ALIX_API void *alix_inv_open(const char *inv_bin_path);
ALIX_API void  alix_inv_close(void *inv_handle);
ALIX_API int   alix_inv_intersect(
    void        *inv_handle,
    const char **terms,
    int          n_terms,
    uint64_t    *out_gids,
    int          max_out
);
ALIX_API int   alix_inv_score_qcm(
    void          *inv_handle,
    const char   **q_terms,
    int            n_q,
    int            n_choices,
    const char   **c_terms_flat,
    const int     *c_offsets,
    const int     *c_counts,
    AlixInvScoreC *out_scores
);

#endif /* ALIX_KERNEL_H */
