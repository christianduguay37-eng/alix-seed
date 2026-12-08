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

/*
 * Cartouche #7 v2.0 — Grammaire Universitaire 128 bits, Sémantique Lexicale & Discours (C99 pur)
 * Chaque mot-sens est un bloc 128 bits (AlixMot128 = { uint64_t syntax; uint64_t discourse; }) :
 *   - syntax (64b)    : POS, Fonction surface, Rôle thématique profond (AGENT/PATIENT/INSTR/FRAME),
 *                       Voix active/passive + Temps/Mode, Profondeur subordonnée, Type clause, ROOT40.
 *   - discourse (64b) : Espace, Détermination, Modulateur/Scope négation/Double négation,
 *                       Liaison/Subordination, Modalité (Épistémique/Déontique/Axiologique),
 *                       Attribution/Polyphonie, Échelle (MICRO/MESO/MACRO), Figure de style.
 * Couplé en O(1) à :
 *   - `alix_semlex64.bin` (561k paires : Synonymes, Antonymes, Hyperonymes, Méronymes, Causes)
 *   - `alix_paths64.bin`  (2M chemins contextuels thématiques orientés)
 */
typedef struct {
    uint64_t syntax;
    uint64_t discourse;
} AlixMot128;

typedef struct {
    float    path_alignment;       /* Alignement chemins thématiques AGENT->PRED->PATIENT + syn/ant/hyp */
    float    quant_modality_score; /* Modalité épistémique/déontique, attribution, nuance vs absolu */
    float    polarity_oppos_score; /* Négations, double négation, antonymes, oppositions */
    float    comparative_score;    /* Chemins comparatifs/causaux & échelles MICRO/MESO/MACRO */
    float    mmap_path_score;      /* Chemins 64 bits vérifiés dans alix_paths64.bin */
    float    semlex_score;         /* Signal sémantique lexical (synonymes/antonymes/hyperonymes/méronymes) */
    float    contrasted_score;     /* Score final contrasté inter-choix */
    uint64_t path_signature;       /* Hash non-commutatif 64 bits du chemin principal */
    int      matched_links;        /* Nombre de liaisons structurelles alignées */
    int      mmap_hits;            /* Chemins retrouvés en O(1) dans alix_paths64.bin */
    int      semlex_hits;          /* Relations lexicales (syn/ant/hyp/mer) activées */
} AlixGram64ScoreC;

ALIX_API void *alix_g64_paths_open(const char *paths_bin_path);
ALIX_API void  alix_g64_paths_close(void *paths_handle);
ALIX_API void *alix_semlex_open(const char *semlex_bin_path);
ALIX_API void  alix_semlex_close(void *semlex_handle);
ALIX_API uint32_t alix_semlex_query_words(void *semlex_handle, const char *w1, const char *w2);

ALIX_API int alix_g64_encode_sentence(
    const char *text,
    uint64_t   *out_words,
    int         max_words,
    uint64_t   *out_path_hash
);

ALIX_API int alix_g64_encode_sentence_128(
    void       *semlex_handle,
    const char *text,
    AlixMot128 *out_words,
    int         max_words,
    uint64_t   *out_path_hash
);

ALIX_API int alix_g64_extract_paths(
    const char *text,
    uint64_t   *out_paths,
    int         max_paths
);

ALIX_API int alix_g64_score_qcm(
    void             *paths_handle,
    void             *semlex_handle,
    const char       *q_text,
    int               n_choices,
    const char      **choice_texts,
    const char      **evidence_sents,
    int               n_sents,
    AlixGram64ScoreC *out_scores
);

/*
 * Cartouche #8 — Mécanisme de Pensée en Chaîne Multi-Sauts (C99 pur, 0 neurone, 0 token)
 * Raisonnement ouvert (hors QCM) en 5 étapes déterministes :
 *   1. Lecture 128 bits de la question ouverte (rôles AGENT/PATIENT, échelle, intention)
 *   2. Propagation multi-ancres & chaînage 2-3 sauts sur les 9 shards mmap (4,77M nœuds)
 *   3. Ponts convergents (concepts-pivots reliant >= 2 ancres distinctes de la question)
 *   4. Crible critique via alix_semlex64.bin (synonymes, antonymes/tensions dialectiques,
 *      hyperonymes, méronymes) + détection des arêtes CONTREDIT
 *   5. Verdict épistémique honnête (CONVERGENT / HYPOTHESE / LACUNE_MEMOIRE)
 */
#define ALIX_THINK_MAX_CHAINS   8
#define ALIX_THINK_MAX_BRIDGES  8
#define ALIX_THINK_MAX_TENSIONS 6
#define ALIX_THINK_MAX_ANCHORS  12

typedef struct {
    char  src_label[96];
    char  mid_label[96];
    char  dst_label[96];
    char  rel1_name[24];
    char  rel2_name[24];
    char  composed_atom[24]; /* Atome résultant de ALIX_COMP[r1, r2] */
    int   hops;              /* 1 ou 2 sauts explicites A -> M -> B */
    int   contradicted;      /* 1 si atome CONTREDIT/EXCLUT */
    int   cross_shard;       /* 1 si les maillons proviennent de shards distincts */
    float score;             /* Maillon faible escompté min_e(conf_e * gamma) */
} AlixThoughtChainC;

typedef struct {
    char  concept_label[96];
    int   anchor_hits;    /* Nombre d'ancres distinctes de Q convergeant sur ce concept */
    float energy;
} AlixThoughtBridgeC;

typedef struct {
    char  term_a[64];
    char  term_b[64];
    char  kind[32];       /* "OPPOSE_AXE", "EXCLUT_DISTINCT", "CONTREDIT_GRAPHE" */
} AlixTensionC;

typedef struct {
    int                verdict_code;    /* 0=ABSTENTION, 1=HYPOTHESE, 2=VERDICT */
    char               intent[32];      /* CAUSE, MECANISME, DEFINITION, COMPARAISON, NORMATIF, ANALYSE_OUVERTE */
    char               scale[16];       /* MICRO, MESO, MACRO, GENERAL */
    int                anchor_count;
    char               anchors[ALIX_THINK_MAX_ANCHORS][48];
    int                chain_count;
    AlixThoughtChainC  chains[ALIX_THINK_MAX_CHAINS];
    int                bridge_count;
    AlixThoughtBridgeC bridges[ALIX_THINK_MAX_BRIDGES];
    int                tension_count;
    AlixTensionC       tensions[ALIX_THINK_MAX_TENSIONS];
    int                inv_doc_hits;
    char               inv_sample_labels[4][128];
    int                inv_sample_count;
    int                disjoint_paths;  /* Nombre de chemins indépendants (nœuds intermédiaires disjoints) */
    int                cross_shard_ok;  /* 1 si corroboration hors shard_02 */
    int                blocked_table;   /* Candidats tués par le vide de ALIX_COMP[1024] */
    int                blocked_g6;      /* Relais tués par G6 HUB (in_deg/out_deg > hub_p999) */
    int                anchors_found;   /* Nombre d'ancres résolues dans le graphe de pensée dense */
    int                zero_kind;       /* 0=NONE, 1=ABST_NEANT, 2=ABST_COUVERTURE, 3=ABST_TYPAGE, 4=ABST_TEMOIN */
    char               zero_name[24];   /* Nom lisible du zéro typé */
    char               zero_directive[72]; /* Directive de routage Discret -> Continu */
    int                zeros_logged;    /* Nombre d'enregistrements 32B écrits dans alix_zeros.bin */
    float              taux_saisine;    /* soumises / proposees [0..1] (audit anti-contournement) */
    float              confidence;      /* Noisy-OR sur chemins indépendants [0..1] */
    double             elapsed_ms;
} AlixThoughtReportC;

ALIX_API void *alix_csr_open(const char *csr_bin_path);
ALIX_API void  alix_csr_close(void *csr_handle);

ALIX_API int alix_engine_think(
    void               *engine_handle,
    void               *csr_handle,
    void               *inv_handle,
    void               *semlex_handle,
    const char         *zeros_log_path,
    const char         *question,
    AlixThoughtReportC *out_report
);

/*
 * Cartouche #9 — Variables d'État 8o, Réification Bipartie & Sièges Révocables Laudan
 * Câble `alix_vars.h` (Bourdieu FIELD, Luhmann SYSTEM, Latour graphe pur, verdict pluraliste)
 * et `alix_laudan.h` (F1/B1/P1/Z1, fenêtre W double-déclenchement, réflexivité 4095)
 * dans `alix_core.dll` avec persistance binaire `alix_vars_laudan.bin` et journal `alix_zeros.bin`.
 */
#define ALIX_VL_MAX_LABEL  64
#define ALIX_VL_MAX_FRAMES 64

typedef struct {
    uint32_t node_count;
    uint32_t edge_count;
    uint32_t rejected_edges;
    uint32_t err_monadic_trap;
    uint32_t err_bourdieu_sac;
    uint32_t err_luhmann_closure;
    uint32_t err_inter_domain;
    uint32_t err_incidence;
    uint32_t frame_count;
    uint32_t seats_active;
    uint32_t seats_probation;
    uint32_t seats_opinion;
    uint32_t seats_revoked;
    uint32_t seats_meta_probation;
} AlixVLStatsC;

typedef struct {
    uint16_t attrib_id;
    uint16_t is_meta;
    int32_t  seat_state;
    char     name[48];
    char     seat_name[24];
    uint32_t claims_total;
    uint32_t counter_models_total;
    uint32_t counter_models_resolved;
    uint32_t ad_hoc_patches;
    uint32_t ext_bridges_attested;
    uint32_t emp_bridges;
    uint32_t abst_temoin_count;
    uint32_t consec_neg_windows;
    uint32_t ever_active;
    float    res_ratio;
    float    ext_bridge_ratio;
    float    abst_temoin_ratio;
} AlixVLFrameInfoC;

typedef struct {
    uint32_t peer_node_id;
    uint32_t rel_node_id;
    uint8_t  src_aspect;
    uint8_t  peer_aspect;
    uint8_t  rel_type;
    uint8_t  domain_class;
    float    score;
    char     peer_label[ALIX_VL_MAX_LABEL];
    char     rel_label[ALIX_VL_MAX_LABEL];
} AlixVL2HopHitC;

typedef struct {
    uint16_t attrib_id;
    int8_t   stance;
    uint8_t  pad;
    int32_t  seat_state;
    float    confidence;
    char     frame_name[48];
    char     seat_name[24];
} AlixVLPluralEntryC;

typedef struct {
    int32_t            is_pluralist;
    int32_t            conflict_detected;
    int32_t            active_count;
    int32_t            outside_count;
    int32_t            entry_count;
    AlixVLPluralEntryC entries[16];
} AlixVLPluralReportC;

ALIX_API void *alix_vl_create(float tau_R, float tau_B, float tau_Z, uint32_t window_W);
ALIX_API void  alix_vl_close(void *vl_handle);
ALIX_API void  alix_vl_set_calibration(void *vl_handle, float tau_R, float tau_B, float tau_Z, uint32_t window_W);
ALIX_API int   alix_vl_register_frame(void *vl_handle, uint16_t attrib_id, const char *name, int is_meta);
ALIX_API int   alix_vl_add_node(
    void       *vl_handle,
    const char *label,
    uint8_t     node_kind,
    uint8_t     rel_type,
    uint8_t     domain_class,
    uint8_t     code_id,
    uint16_t    attrib_id,
    uint32_t   *out_node_id
);
ALIX_API int   alix_vl_add_edge(
    void       *vl_handle,
    uint32_t    src_id,
    uint32_t    dst_id,
    uint8_t     aspect_id,
    uint8_t     arity,
    uint8_t     domain_class,
    uint16_t    flags,
    float       weight,
    const char *zeros_log_path
);
ALIX_API int   alix_vl_record_frame_event(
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
);
ALIX_API int   alix_vl_get_stats(void *vl_handle, AlixVLStatsC *out_stats);
ALIX_API int   alix_vl_list_frames(void *vl_handle, AlixVLFrameInfoC *out_frames, int max_frames);
ALIX_API int   alix_vl_query_2hop(
    void           *vl_handle,
    uint32_t        src_id,
    AlixVL2HopHitC *out_hits,
    int             max_hits,
    float          *out_noisy_or,
    int            *out_indep_relnodes
);
ALIX_API int   alix_vl_eval_plural(
    void                *vl_handle,
    uint8_t              domain_class,
    const uint16_t      *attrib_ids,
    const int8_t        *stances,
    const float         *confs,
    int                  n_claims,
    AlixVLPluralReportC *out_report
);
ALIX_API int   alix_vl_save(void *vl_handle, const char *bin_path);
ALIX_API void *alix_vl_load(const char *bin_path);

/*
 * Cartouche #10 — Moteur de Lois Quantitatives & Signes de Dérivées Partielles (C99 pur)
 * Vérifie la polarité causale exacte sgn(dy) = sgn(dy/dx) * sgn(dx) sur les lois
 * physiques, biologiques et économiques canoniques (EN + FR), et détecte les
 * prémisses quantitatives fausses (REFUTE_SIGN) en < 50 µs.
 */
typedef struct {
    int32_t matched;           /* 1 si une loi quantitative correspond à la question */
    int32_t partial_sign;      /* sgn(dy/dx) : +1 ou -1 */
    int32_t cause_dir;         /* sgn(dx) détecté dans la question : +1, -1 ou 0 */
    int32_t predicted_dir;     /* sgn(dy) déduit : partial_sign * cause_dir (+1, -1, 0) */
    int32_t claimed_dir;       /* Direction affirmée dans la question pour y (+1, -1, 0) */
    int32_t consistency;       /* 0=NEUTRE, +1=CONFIRME_SIGN, -1=REFUTE_SIGN (fausse prémisse!) */
    uint8_t domain_class;      /* AVAR_DOM_PHYS, BIO, CHEM, ECON... */
    uint8_t pad[3];
    char    law_id[32];
    char    law_name[64];
    char    formula[64];
    char    cause_var[32];
    char    effect_var[32];
    char    ceteris_paribus[48];
    char    proof_str[128];
} AlixQuantLawReportC;

ALIX_API int alix_quant_eval_question(const char *question, AlixQuantLawReportC *out_report);

/*
 * V12.3 — Scoring QCM natif sur CSR V12 (`alix_think_csr.bin` : algèbre 32 atomes ALIX_COMP[1024],
 * G6 hub_p999, résolution lemmatisée + bilingue FR<->EN shard_97, ArXiv shard_95, Cathédrale shard_96).
 */
typedef struct {
    float direct_1hop;      /* Liens directs 1-saut typés Q <-> C_k */
    float comp_2hop;        /* Chemins algébriques 2-sauts Q -> M -> C_k (ALIX_COMP != 0 & G6) */
    float conv_bonus;       /* Bonus porte AND quand >= 2 ancres distinctes de Q convergent sur C_k */
    float contradiction;    /* Inhibition sur CONTREDIT / EXCLUT / OPPOSE_AXE / EMPECHE */
    float contrasted_score; /* Score final après normalisation de degré et contraste latéral */
    int   matched_q_anc;    /* Nombre d'ancres distinctes de Q reliées à C_k */
    int   path_hits;        /* Nombre de liens 1-saut + 2-sauts algébriques valides */
} AlixCSRQcmScoreC;

ALIX_API int alix_csr_score_qcm(
    void             *engine_handle,
    void             *csr_handle,
    const char       *q_text,
    const char      **q_terms,
    int               n_q,
    int               n_choices,
    const char      **c_terms_flat,
    const int        *c_offsets,
    const int        *c_counts,
    AlixCSRQcmScoreC *out_scores
);

/*
 * V12.3 — Cartouche #10 QCM : Évaluation multi-lois quantitatives avec pont strict Q <-> C_k.
 */
typedef struct {
    float net_sign_score;   /* Somme des votes (+1 CONFIRME_SIGN, -1 REFUTE_SIGN) sur lois pont Q<->C_k */
    float contrasted_score; /* Score contrasté inter-choix [-1..+1] */
    int   laws_matched;     /* Nombre de lois quantitatives déclenchées en pont Q<->C_k */
    int   laws_confirmed;   /* Nombre de lois avec CONFIRME_SIGN */
    int   laws_refuted;     /* Nombre de lois avec REFUTE_SIGN */
    char  top_law_id[32];   /* Identifiant de la loi principale déclenchée */
} AlixQuantQcmScoreC;

ALIX_API int alix_quant_score_qcm(
    const char         *question,
    int                 n_choices,
    const char        **choice_texts,
    AlixQuantQcmScoreC *out_scores
);

#endif /* ALIX_KERNEL_H */
