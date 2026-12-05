/*
 * ==============================================================================
 *  ALIX C-CORE v2.0 — IMPLÉMENTATION DU MICRO-NOYAU UNIVERSEL (C99 PUR)
 * ==============================================================================
 */
#include "alix_kernel.h"
#include <string.h>

ALIX_API void alix_kernel_init(AlixKernel *k) {
    if (!k) return;
    memset(k, 0, sizeof(*k));
}

ALIX_API int alix_kernel_mount(AlixKernel *k, AlixCartridge *cart, const char *path) {
    if (!k || !cart || !cart->open || k->count >= ALIX_MAX_CARTRIDGES) return -1;
    if (cart->open(cart, path) != 0) return -2;
    k->cartridges[k->count++] = cart;
    return 0;
}

ALIX_API void alix_kernel_shutdown(AlixKernel *k) {
    if (!k) return;
    for (int i = 0; i < k->count; i++) {
        AlixCartridge *c = k->cartridges[i];
        if (c && c->close) c->close(c);
        k->cartridges[i] = NULL;
    }
    k->count = 0;
}

ALIX_API AlixCartridge *alix_kernel_get(AlixKernel *k, AlixCartridgeKind kind) {
    if (!k) return NULL;
    for (int i = 0; i < k->count; i++) {
        if (k->cartridges[i] && k->cartridges[i]->kind == kind) {
            return k->cartridges[i];
        }
    }
    return NULL;
}

ALIX_API const char *alix_rel_name(uint8_t rel) {
    switch (rel) {
        case 1:  return "IMPLIQUE";
        case 2:  return "EGAL_A";
        case 3:  return "CAUSE";
        case 4:  return "CONTREDIT";
        case 5:  return "IS_A";
        case 6:  return "PART_OF";
        case 7:  return "USED_FOR";
        case 8:  return "RELATED_TO";
        case 9:  return "WIKILINK";
        case 10: return "CODE_LINK";
        case 11: return "IN_DOMAIN";
        case 12: return "HAS_TAG";
        default: return "INCONNU";
    }
}
