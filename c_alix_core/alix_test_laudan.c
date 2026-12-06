/*
 * Test C99 complet de `alix_laudan.h` :
 *   1. Cadre idéologique fermé (0 contre-modèle / 0 pont externe) -> SEAT_OPINION
 *   2. Cadre fécond (Weber) -> SEAT_ACTIVE
 *   3. Trajectoire dégénérante sur 1W puis 2W (même sans nouveaux claims : horloge double-déclenchement !)
 *      -> SEAT_ACTIVE -> SEAT_PROBATION -> SEAT_REVOKED -> remontée si résolution positive !
 *   4. Cadre réflexif ALIX_ATTRIB_EPISTEMIC (4095) -> SEAT_META_PROBATION (jamais auto-effacé, ouvre Porte Extérieure)
 */
#include <stdio.h>
#include "alix_laudan.h"

int main(void) {
    int ok = 1;
    AlixLaudanCalibration cal = { 0.40f, 0.15f, 0.30f, 5u };

    /* 1. Cadre idéologique fermé (0 contre-modèle -> non falsifiable -> SEAT_OPINION) */
    AlixFrameTrack ideo = { 99, 0, SEAT_OPINION, 20, 0, 0, 0, 0, 0, 8, 0, 0, 0, 0, 0, 0 };
    AlixSeatState s1 = alix_laudan_record_event(&ideo, &cal, 1, 0, 0, 0);
    ok &= (s1 == SEAT_OPINION);

    /* 2. Weber (cadre fécond : passe F1, B1, P1, Z1 -> SEAT_ACTIVE) */
    AlixFrameTrack weber = { 2, 0, SEAT_OPINION, 20, 4, 3, 0, 6, 3, 1, 0, 0, 0, 0, 0, 0 };
    AlixSeatState s2 = alix_laudan_record_event(&weber, &cal, 1, 0, 1, 0);
    ok &= (s2 == SEAT_ACTIVE);

    /* 3. Cadre figé qui cesse de publier (add_claims=0) mais reçoit 5 contre-modèles externes (1W -> PROBATION) */
    AlixFrameTrack fossil = { 7, 0, SEAT_ACTIVE, 40, 10, 9, 0, 12, 4, 2, 0, 0, 0, 0, 0, 1 };
    AlixSeatState s3a = alix_laudan_record_event(&fossil, &cal, 0, 5, 1, 2); /* 1W négative -> PROBATION */
    AlixSeatState s3b = alix_laudan_record_event(&fossil, &cal, 0, 5, 1, 2); /* 2W négative -> REVOKED */
    /* Remontée possible si résolution réelle sur 1W */
    AlixSeatState s3c = alix_laudan_record_event(&fossil, &cal, 5, 0, 6, 0); /* net = +6 -> SEAT_ACTIVE */
    ok &= (s3a == SEAT_PROBATION && s3b == SEAT_REVOKED && s3c == SEAT_ACTIVE);

    /* 4. Réflexivité ALIX_ATTRIB_EPISTEMIC -> SEAT_META_PROBATION (Porte Extérieure, jamais SEAT_REVOKED silencieux) */
    AlixFrameTrack meta = { ALIX_ATTRIB_EPISTEMIC, 1, SEAT_ACTIVE, 10, 2, 2, 0, 5, 5, 0, 0, 0, 0, 0, 0, 1 };
    AlixSeatState s4 = alix_laudan_record_event(&meta, &cal, 0, 5, 0, 0);
    ok &= (s4 == SEAT_META_PROBATION);

    printf("=== TEST ALIX_LAUDAN (SIEGES REVOCABLES & REFLEXIVITE) ===\n");
    printf("  (1) Cadre ideologique ferme          : %s\n", alix_seat_name(s1));
    printf("  (2) Weber (F1+B1+P1+Z1 OK)           : %s\n", alix_seat_name(s2));
    printf("  (3) Cadre fige sous contre-modeles   : 1W=%s -> 2W=%s -> revision=%s\n",
           alix_seat_name(s3a), alix_seat_name(s3b), alix_seat_name(s3c));
    printf("  (4) Meta ALIX_EPISTEMIC (4095)       : %s (ouvre Porte Exterieure)\n", alix_seat_name(s4));
    printf("  VERDICT SUITE                        : %s\n", ok ? "4/4 OK" : "FAIL");
    return ok ? 0 : 1;
}
