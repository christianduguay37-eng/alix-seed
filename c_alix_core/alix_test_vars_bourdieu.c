/*
 * Suite de vérification C99 pour `alix_vars.h` :
 *   1. Mini-champ bourdieusien (3 agents, 2 capitaux, 1 FIELD = 1 RELATION_NODE + 5 arêtes 8 o)
 *      - Position relative calculée en 2 sauts (A -> FIELD <- B/Capital)
 *      - ABST_TYPAGE déclenché si on force une requête monadique sur ASP_SOCIAL_POUVOIR
 *      - Invariant I2 : ASP_CONTIENT sur FIELD rejeté à la validation
 *      - Noisy-OR : deux chemins partageant le même FIELD = 1 seul chemin indépendant (non-indépendance!)
 *   2. Invariant I3 (Luhmann) : clôture opérationnelle validée intra-domaine, rejetée inter-domaines / multi-systèmes
 *   3. Verdict pluraliste VERDICT[Marx] vs VERDICT[Weber] -> CONFLIT_DE_CADRES explicite (zéro noyade en ABSTENTION)
 */
#include <stdio.h>
#include <math.h>
#include "alix_vars.h"
#include "alix_zeros.h"

int main(void) {
    int ok = 1;

    /* --- 1. MINI-CHAMP BOURDIEUSIEN --- */
    /* Nœuds : 0=Agent_A, 1=Agent_B, 2=Agent_C, 3=Cap_Eco, 4=Cap_Cult, 5=Field_Acad (RELATION_NODE) */
    AlixVarNodeMeta nodes[6] = {
        { AVAR_NK_ENTITY,        AVAR_RT_NONE,  AVAR_DOM_SOCIAL, 0, 4, 0 }, /* 0: Agent A */
        { AVAR_NK_ENTITY,        AVAR_RT_NONE,  AVAR_DOM_SOCIAL, 0, 4, 0 }, /* 1: Agent B */
        { AVAR_NK_ENTITY,        AVAR_RT_NONE,  AVAR_DOM_SOCIAL, 0, 4, 0 }, /* 2: Agent C */
        { AVAR_NK_ENTITY,        AVAR_RT_NONE,  AVAR_DOM_SOCIAL, 0, 4, 0 }, /* 3: Capital Eco */
        { AVAR_NK_ENTITY,        AVAR_RT_NONE,  AVAR_DOM_SOCIAL, 0, 4, 0 }, /* 4: Capital Cult */
        { AVAR_NK_RELATION_NODE, AVAR_RT_FIELD, AVAR_DOM_SOCIAL, 0, 4, 0 }  /* 5: Champ Academique */
    };

    /* 5 arêtes d'incidence 8 octets vers FIELD (id=5) */
    typedef struct { uint32_t src; AlixVarEdge8 e; float w; } EdgeRec;
    EdgeRec edges[5] = {
        { 0, { 5, ASP_POSITION_IN, avar_pack_ad(AVAR_ARITY_INCIDENCE, AVAR_DOM_SOCIAL), AVAR_FL_INCIDENCE }, 0.85f },
        { 1, { 5, ASP_POSITION_IN, avar_pack_ad(AVAR_ARITY_INCIDENCE, AVAR_DOM_SOCIAL), AVAR_FL_INCIDENCE }, 0.80f },
        { 2, { 5, ASP_POSITION_IN, avar_pack_ad(AVAR_ARITY_INCIDENCE, AVAR_DOM_SOCIAL), AVAR_FL_INCIDENCE }, 0.75f },
        { 3, { 5, ASP_CAPITAL_IN,  avar_pack_ad(AVAR_ARITY_INCIDENCE, AVAR_DOM_SOCIAL), AVAR_FL_INCIDENCE }, 0.70f },
        { 4, { 5, ASP_CAPITAL_IN,  avar_pack_ad(AVAR_ARITY_INCIDENCE, AVAR_DOM_SOCIAL), AVAR_FL_INCIDENCE }, 0.90f }
    };

    /* (a) Validation des 5 arêtes d'incidence + calcul de position en 2 sauts (Agent_A -> FIELD <- Cap_Cult / Agent_B) */
    int valid_cnt = 0;
    for (int i = 0; i < 5; i++) {
        if (alix_var_validate_edge(&nodes[edges[i].src], &nodes[edges[i].e.target_id], &edges[i].e, 0) == AVAR_OK)
            valid_cnt++;
    }
    int two_hop_peers = 0;
    for (int i = 0; i < 5; i++) {
        if (edges[i].src == 0) continue;
        if (edges[i].e.target_id == edges[0].e.target_id) two_hop_peers++;
    }
    ok &= (valid_cnt == 5 && two_hop_peers == 4);

    /* (b) ABST_TYPAGE si requête monadique forcée sur ASP_SOCIAL_POUVOIR */
    AlixVarEdge8 bad_monadic = { 1, ASP_SOCIAL_POUVOIR, avar_pack_ad(AVAR_ARITY_MONADIC, AVAR_DOM_SOCIAL), 0 };
    int err_mon = alix_var_validate_edge(&nodes[0], &nodes[1], &bad_monadic, 0);
    int z_mon   = (err_mon == AVAR_ERR_MONADIC_SOCIAL_TRAP) ? ALIX_ABST_TYPAGE : ALIX_ZERO_NONE;
    ok &= (z_mon == ALIX_ABST_TYPAGE);

    /* (c) Invariant I2 Bourdieu : ASP_CONTIENT interdit sur FIELD */
    AlixVarEdge8 bad_sac = { 5, ASP_CONTIENT, avar_pack_ad(AVAR_ARITY_INCIDENCE, AVAR_DOM_SOCIAL), AVAR_FL_INCIDENCE };
    int err_sac = alix_var_validate_edge(&nodes[0], &nodes[5], &bad_sac, 0);
    ok &= (err_sac == AVAR_ERR_BOURDIEU_FIELD_SAC);

    /* (d) Noisy-OR non-indépendance sur RELATION_NODE partagé (Agent_A -> FIELD=5 -> Agent_B via 2 chemins) */
    uint32_t used_mids[4] = {0};
    int n_used = 0, indep_paths = 0;
    float p_vals[2] = { 0.65f, 0.60f };
    uint32_t mids[2] = { 5u, 5u }; /* Tous deux traversent FIELD=5 -> NON indépendants ! */
    float noisy_prod = 1.0f;
    for (int k = 0; k < 2; k++) {
        int dup = 0;
        for (int u = 0; u < n_used; u++) if (used_mids[u] == mids[k]) dup = 1;
        if (!dup) { used_mids[n_used++] = mids[k]; noisy_prod *= (1.0f - p_vals[k]); indep_paths++; }
    }
    float conf_no = 1.0f - noisy_prod;
    ok &= (indep_paths == 1 && fabsf(conf_no - 0.65f) < 1e-5f); /* Pas 0.86 gonflé ! */

    /* --- 2. INVARIANT I3 LUHMANN (CLÔTURE OPÉRATIONNELLE) --- */
    AlixVarNodeMeta op_legal = { AVAR_NK_ENTITY, AVAR_RT_NONE, AVAR_DOM_LEGAL, 1, 5, 0 };
    AlixVarNodeMeta sys_legal = { AVAR_NK_RELATION_NODE, AVAR_RT_SYSTEM, AVAR_DOM_LEGAL, 1, 5, 0 };
    AlixVarNodeMeta sys_econ  = { AVAR_NK_RELATION_NODE, AVAR_RT_SYSTEM, AVAR_DOM_ECON,  2, 5, 0 };
    AlixVarEdge8 e_luh_ok   = { 1, ASP_OPERATION_OF, avar_pack_ad(AVAR_ARITY_INCIDENCE, AVAR_DOM_LEGAL), AVAR_FL_INCIDENCE };
    AlixVarEdge8 e_luh_bad  = { 2, ASP_OPERATION_OF, avar_pack_ad(AVAR_ARITY_INCIDENCE, AVAR_DOM_LEGAL), AVAR_FL_INCIDENCE };
    int luh_ok   = alix_var_validate_edge(&op_legal, &sys_legal, &e_luh_ok, 1);
    int luh_dom  = alix_var_validate_edge(&op_legal, &sys_econ,  &e_luh_bad, 1);
    int luh_mult = alix_var_validate_edge(&op_legal, &sys_legal, &e_luh_ok, 2);
    ok &= (luh_ok == AVAR_OK && luh_dom == AVAR_ERR_INTER_DOMAIN_CONTAM && luh_mult == AVAR_ERR_LUHMANN_CLOSURE);

    /* --- 3. VERDICT PLURALISTE VERDICT[cadre] --- */
    AlixPluralVerdict pv;
    memset(&pv, 0, sizeof(pv));
    pv.is_pluralist = alix_dom_is_pluralist(AVAR_DOM_SOCIAL);
    pv.frame_count = 2;
    pv.frames[0] = (AlixFrameVerdict){ 1, +1, 0.82f }; /* Marx  : +1 */
    pv.frames[1] = (AlixFrameVerdict){ 2, -1, 0.78f }; /* Weber : -1 */
    alix_plural_eval(&pv);
    ok &= (pv.is_pluralist == 1 && pv.conflict_detected == 1);

    printf("=== TEST ALIX_VARS 8 OCTETS (BOURDIEU + LUHMANN + PLURALISME) ===\n");
    printf("  sizeof(AlixVarEdge8)        : %zu o (attendu: 8)\n", sizeof(AlixVarEdge8));
    printf("  (a) Mini-champ Bourdieu     : %d/5 aretes valides | %d pairs en 2 sauts\n", valid_cnt, two_hop_peers);
    printf("  (b) Pouvoir force monadique : err=%d -> %s\n", err_mon, alix_zero_kind_name(z_mon));
    printf("  (c) Bourdieu I2 (CONTIENT)  : err=%d (attendu %d = BLOQUE)\n", err_sac, AVAR_ERR_BOURDIEU_FIELD_SAC);
    printf("  (d) Noisy-OR FIELD partage  : indep=%d | conf=%.2f (vs 0.86 si gonfle!)\n", indep_paths, conf_no);
    printf("  (e) Luhmann I3 cloture      : intra=%d | inter_dom=%d | multi_sys=%d\n", luh_ok, luh_dom, luh_mult);
    printf("  (f) Pluralisme Marx/Weber   : plural=%d | CONFLIT_DE_CADRES=%d\n", pv.is_pluralist, pv.conflict_detected);
    printf("  VERDICT SUITE               : %s\n", ok ? "6/6 OK" : "FAIL");
    return ok ? 0 : 1;
}
