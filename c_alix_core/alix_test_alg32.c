/*
 * Vérificateur exhaustif du socle ALIX ALGÈBRE 32 ATOMES (`alix_alg32.h`)
 * Contrôle : FNV1a32 == 0x7B52C7B3, 0 violation converse, 0/32768 non-associativité,
 *            élément neutre 32/32, involution alix_sl_transpose 1024/1024, 12 régressions.
 */
#include <stdio.h>
#include <stdint.h>
#include "alix_alg32.h"

int main(void) {
    uint32_t T[1024];
    alix_comp32_init(T);

    uint32_t fnv = alix_comp32_fnv1a(T);
    int non_empty = 0;
    for (int i = 0; i < 1024; i++) if (T[i]) non_empty++;

    int conv_err = 0;
    for (int r = 0; r < 32; r++) {
        for (int s = 0; s < 32; s++) {
            uint32_t m = T[ALIX_CIDX(r, s)];
            uint32_t mc = T[ALIX_CIDX(ALIX_CONV[s], ALIX_CONV[r])];
            uint32_t exp = 0;
            while (m) { int t = alix_ctz32(m); m &= m - 1u; exp |= 1u << ALIX_CONV[t]; }
            if (exp != mc) conv_err++;
        }
    }

    int neut_err = 0;
    for (int r = 0; r < 32; r++) {
        if (T[ALIX_CIDX(0, r)] != (1u << r) || T[ALIX_CIDX(r, 0)] != (1u << r)) neut_err++;
    }

    int assoc_err = 0;
    for (int a = 0; a < 32; a++) {
        for (int b = 0; b < 32; b++) {
            uint32_t ab = T[ALIX_CIDX(a, b)];
            for (int c = 0; c < 32; c++) {
                uint32_t lhs = alix_compose_mask(T, ab, 1u << c);
                uint32_t rhs = alix_compose_mask(T, 1u << a, T[ALIX_CIDX(b, c)]);
                if (lhs != rhs) assoc_err++;
            }
        }
    }

    int tr_err = 0;
    for (uint32_t m = 0; m < 1024; m++) {
        if (alix_sl_transpose(alix_sl_transpose(m)) != m) tr_err++;
    }

    /* 12 tests de régression exacts */
    int reg_ok = 1;
    reg_ok &= (T[ALIX_CIDX(AT_EST_UN, AT_A_PROPRIETE)] == (1u << AT_A_PROPRIETE));
    reg_ok &= (T[ALIX_CIDX(AT_PART_OF, AT_A_PROPRIETE)] == 0);
    reg_ok &= (T[ALIX_CIDX(AT_EMPECHE, AT_EMPECHE)] == (1u << AT_PERMET));
    reg_ok &= (alix_compose_mask(T, T[ALIX_CIDX(AT_EMPECHE, AT_EMPECHE)], 1u << AT_EMPECHE) == (1u << AT_EMPECHE));
    reg_ok &= (T[ALIX_CIDX(AT_PREREQUIS, AT_PERMET)] == 0);
    reg_ok &= (T[ALIX_CIDX(AT_PRESCRIT, AT_CAUSE)] == 0);
    reg_ok &= (T[ALIX_CIDX(AT_MOTIVE, AT_CAUSE)] == 0);
    reg_ok &= (T[ALIX_CIDX(AT_DOMINE, AT_DOMINE)] == (1u << AT_DOMINE));
    reg_ok &= (T[ALIX_CIDX(AT_CONTREDIT, AT_CONTREDIT)] == 0);
    reg_ok &= (T[ALIX_CIDX(AT_IMPLIQUE, AT_CONTREDIT)] == (1u << AT_CONTREDIT));
    reg_ok &= (T[ALIX_CIDX(AT_CONTREDIT, AT_IMPLIQUE)] == 0);
    reg_ok &= (T[ALIX_CIDX(AT_OPPOSE_AXE, AT_CAUSE)] == 0);

    printf("=== VERIFICATION ALIX_ALG32 ===\n");
    printf("  Non-vides       : %d / 1024 (attendu: 111)\n", non_empty);
    printf("  FNV1a32         : 0x%08X (attendu: 0x%08X) -> %s\n", fnv, ALIX_COMP_FNV32, fnv == ALIX_COMP_FNV32 ? "MATCH EXACT!" : "MISMATCH!");
    printf("  Converse errs   : %d / 1024\n", conv_err);
    printf("  Neutre errs     : %d / 32\n", neut_err);
    printf("  Assoc errs      : %d / 32768\n", assoc_err);
    printf("  Transpose errs  : %d / 1024\n", tr_err);
    printf("  Regressions 12  : %s\n", reg_ok ? "12/12 OK" : "FAIL");

    return (fnv == ALIX_COMP_FNV32 && non_empty == 111 && !conv_err && !neut_err && !assoc_err && !tr_err && reg_ok) ? 0 : 1;
}
