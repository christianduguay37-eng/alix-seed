/*
 * ==============================================================================
 *  ALIX LAUDAN — SIÈGES RÉVOCABLES & TRAJECTOIRE DE RÉSOLUTION (`alix_laudan.h`)
 * ==============================================================================
 *  Pluralisme rigoureux (sans relativisme plat ni censure) :
 *    - 4 états de siège : SEAT_ACTIVE, SEAT_PROBATION, SEAT_OPINION, SEAT_REVOKED
 *    - 4 conditions nécessaires : F1 (falsifiabilité + résolution), B1 (ponts externes),
 *      P1 (ancrage empirique), Z1 (profil de Zeros sain)
 *    - Fenêtre glissante W à DOUBLE DÉCLENCHEMENT :
 *        event_tick = Δ(claims_du_cadre) + Δ(contre_modeles_externes_sur_le_cadre)
 *      (empêche un cadre figé de geler son horloge pour échapper à la réfutation !)
 *    - Réflexivité encadrée (Porte Extérieure / Gödel) :
 *        `ALIX_ATTRIB_EPISTEMIC = 4095` trace la trajectoire de F1/B1/P1/Z1 eux-mêmes ;
 *        peut passer en META_PROBATION et saisir l'arbitre externe, jamais s'auto-annuler.
 * ==============================================================================
 */
#ifndef ALIX_LAUDAN_H
#define ALIX_LAUDAN_H

#include <stdint.h>
#include <string.h>

#define ALIX_ATTRIB_EPISTEMIC 4095u  /* Cadre méta-épistémique (F1/B1/P1/Z1) */

typedef enum {
    SEAT_ACTIVE         = 0, /* Passe F1,B1,P1,Z1 + trajectoire non dégénérante */
    SEAT_PROBATION      = 1, /* Trajectoire dégénérante sur W (d(résol)/dt < 0) */
    SEAT_OPINION        = 2, /* Échoue >=1 condition statique — visible hors verdict */
    SEAT_REVOKED        = 3, /* Anciennement ACTIVE, dégénérant sur 2W — visible + historique */
    SEAT_META_PROBATION = 4  /* Réservé à ALIX_ATTRIB_EPISTEMIC -> ouvre Porte Extérieure */
} AlixSeatState;

static inline const char *alix_seat_name(AlixSeatState s) {
    switch (s) {
        case SEAT_ACTIVE:         return "SEAT_ACTIVE";
        case SEAT_PROBATION:      return "SEAT_PROBATION";
        case SEAT_OPINION:        return "SEAT_OPINION";
        case SEAT_REVOKED:        return "SEAT_REVOKED";
        case SEAT_META_PROBATION: return "SEAT_META_PROBATION";
        default:                  return "UNKNOWN";
    }
}

/* Seuils calibrés par le 1er quartile du corpus (jamais arbitraires ni popularité) */
typedef struct {
    float    tau_R;     /* F1 : ratio minimal de résolution des contre-modèles */
    float    tau_B;     /* B1 : taux minimal de ponts attestés externes / claims */
    float    tau_Z;     /* Z1 : taux maximal toléré d'ABST_TEMOIN / claims */
    uint32_t window_W;  /* Taille fenêtre W (en événements touchant le cadre : claims + contre-modèles) */
} AlixLaudanCalibration;

typedef struct {
    uint16_t      attrib_id;
    uint16_t      is_meta;                /* 1 si ALIX_ATTRIB_EPISTEMIC */
    AlixSeatState state;
    uint32_t      claims_total;           /* Total claims du cadre */
    uint32_t      counter_models_total;   /* F1 : contre-modèles internes >= 1 */
    uint32_t      counter_models_resolved;/* F1 : résolus sans patch ad hoc */
    uint32_t      ad_hoc_patches;         /* Pénalité de dégénérescence */
    uint32_t      ext_bridges_attested;   /* B1 : ponts externes attestés hors cadre */
    uint32_t      emp_bridges;            /* P1 : ponts vers EMP/DATA/OBS >= 1 */
    uint32_t      abst_temoin_count;      /* Z1 : refus ABST_TEMOIN sur claims du cadre */

    /* Horloge propre à double déclenchement (claims + contre-modèles reçus) */
    uint32_t      win_events;
    int32_t       win_delta_resolved;
    int32_t       win_delta_created;
    uint32_t      consec_neg_windows;     /* 1 -> PROBATION, 2 -> REVOKED (ou META_PROBATION) */
    uint32_t      consec_pos_windows;     /* 1 -> remontée possible */
    uint32_t      ever_active;
} AlixFrameTrack;

static inline int alix_laudan_passes_static(const AlixFrameTrack *f, const AlixLaudanCalibration *cal) {
    if (f->claims_total == 0u) return 0;
    /* F1 : falsifiabilité structurelle (cm >= 1) + ratio de résolution >= tau_R */
    if (f->counter_models_total < 1u) return 0;
    float r_res = (float)f->counter_models_resolved / (float)f->counter_models_total;
    if (r_res < cal->tau_R) return 0;
    /* B1 : ponts attestés externes / claims >= tau_B */
    float r_brg = (float)f->ext_bridges_attested / (float)f->claims_total;
    if (r_brg < cal->tau_B) return 0;
    /* P1 : ancrage empirique >= 1 */
    if (f->emp_bridges < 1u) return 0;
    /* Z1 : profil de Zeros sain (ABST_TEMOIN / claims < tau_Z) */
    float r_z = (float)f->abst_temoin_count / (float)f->claims_total;
    if (r_z >= cal->tau_Z) return 0;
    return 1;
}

/* Enregistre un événement sur le cadre et met à jour sa trajectoire Laudan sur fenêtre W */
static inline AlixSeatState alix_laudan_record_event(
    AlixFrameTrack *f,
    const AlixLaudanCalibration *cal,
    uint32_t add_claims,
    uint32_t add_cm_created,
    uint32_t add_cm_resolved,
    uint32_t add_ad_hoc
) {
    f->claims_total            += add_claims;
    f->counter_models_total    += add_cm_created;
    f->counter_models_resolved += add_cm_resolved;
    f->ad_hoc_patches          += add_ad_hoc;

    /* Horloge à double déclenchement : nouveaux claims OU nouveaux contre-modèles reçus ! */
    f->win_events         += (add_claims + add_cm_created);
    f->win_delta_resolved += (int32_t)add_cm_resolved;
    f->win_delta_created  += (int32_t)(add_cm_created + add_ad_hoc);

    int ok_static = f->is_meta ? 1 : alix_laudan_passes_static(f, cal);
    if (!ok_static) {
        f->state = f->ever_active ? SEAT_REVOKED : SEAT_OPINION;
        return f->state;
    }

    if (f->state == SEAT_OPINION) {
        f->state = SEAT_ACTIVE;
        f->ever_active = 1u;
    }

    if (cal->window_W > 0u && f->win_events >= cal->window_W) {
        /* Dégénérescence réelle sur fenêtre W : quand des contre-modèles/ad-hoc arrivent,
         * le taux de résolution de la fenêtre passe sous tau_R (au lieu d'exiger 100 % !). */
        int is_degenerating = 0;
        if (f->win_delta_created > 0) {
            float win_rate = (float)f->win_delta_resolved / (float)f->win_delta_created;
            if (win_rate < cal->tau_R) {
                is_degenerating = 1;
            }
        }
        if (is_degenerating) {
            f->consec_neg_windows++;
            f->consec_pos_windows = 0u;
            if (f->is_meta) {
                /* Réflexivité avec Porte Extérieure : jamais d'auto-annulation en boucle close */
                f->state = SEAT_META_PROBATION;
            } else if (f->consec_neg_windows >= 2u) {
                f->state = SEAT_REVOKED;
            } else {
                f->state = SEAT_PROBATION;
            }
        } else {
            f->consec_pos_windows++;
            f->consec_neg_windows = 0u;
            if (f->state == SEAT_PROBATION || f->state == SEAT_REVOKED || f->state == SEAT_META_PROBATION) {
                f->state = SEAT_ACTIVE;
            }
            f->ever_active = 1u;
        }
        f->win_events = 0u;
        f->win_delta_resolved = 0;
        f->win_delta_created = 0;
    }
    return f->state;
}

#endif /* ALIX_LAUDAN_H */
