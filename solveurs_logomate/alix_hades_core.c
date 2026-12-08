/*
 * =============================================================================
 *  ALIX HADES CDCL CORE — C99 NATIF (V16.1, 0 LLM, 0 GPU, 0 TOKEN, 100 % CPU)
 * =============================================================================
 *  Solveur SAT CDCL complet en C99 pur (sans aucune dépendance externe) :
 *    - 2-Watched Literals avec blocker literal en cache (style MiniSat/Glucose)
 *    - Analyse de conflit 1-UIP + calcul LBD (Glue) + minimisation locale
 *    - Tas binaire indexé VSIDS O(log n) + sauvegarde de phase
 *    - Redémarrages de Luby + élagage périodique des clauses apprises (LBD > 2)
 *    - Incrémental (clauses ajoutables après solve) + Assomptions + Noyau UNSAT
 *
 *  Compilation Windows (zig cc) :
 *    zig cc -O3 -std=c99 -shared -o alix_hades_core.dll alix_hades_core.c
 *  Compilation Linux / macOS :
 *    cc -O3 -std=c99 -shared -fPIC -o libalix_hades_core.so alix_hades_core.c
 * =============================================================================
 */

#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
#include <math.h>

#if defined(_WIN32) || defined(_WIN64)
  #ifndef WIN32_LEAN_AND_MEAN
    #define WIN32_LEAN_AND_MEAN
  #endif
  #include <windows.h>
  #define HADES_API __declspec(dllexport)
#else
  #include <pthread.h>
  #define HADES_API __attribute__((visibility("default")))
#endif

#define CREF_NONE  0xFFFFFFFFu
#define VAL_UNDEF  0
#define VAL_TRUE   1
#define VAL_FALSE -1

static inline uint32_t lit_from_ext(int32_t ext) {
    uint32_t v = (uint32_t)(ext > 0 ? ext - 1 : -ext - 1);
    return (v << 1) | (ext < 0 ? 1u : 0u);
}

static inline int32_t lit_to_ext(uint32_t l) {
    int32_t v = (int32_t)(l >> 1) + 1;
    return (l & 1u) ? -v : v;
}

static inline uint32_t lit_neg(uint32_t l)  { return l ^ 1u; }
static inline uint32_t lit_var(uint32_t l)  { return l >> 1; }
static inline uint32_t lit_sign(uint32_t l) { return l & 1u; }

typedef struct {
    uint32_t cref;
    uint32_t blocker;
} Watch;

typedef struct {
    Watch*   data;
    uint32_t len;
    uint32_t cap;
} WatchList;

typedef struct {
    uint32_t off;      /* offset dans lit_pool */
    uint32_t size;
    uint32_t lbd;
    float    act;
    uint8_t  learnt;
    uint8_t  deleted;
} Clause;

typedef struct {
    uint32_t* data;
    uint32_t  len;
    uint32_t  cap;
} U32Vec;

typedef struct HadesC {
    int      ok;
    uint32_t nvars;
    uint32_t vcap;

    /* État par variable (0..nvars-1) */
    int8_t*   val;       /* VAL_UNDEF / VAL_TRUE / VAL_FALSE */
    int8_t*   model;     /* dernier modèle SAT sauvegardé */
    uint8_t*  phase;     /* 0 = positif, 1 = négatif */
    uint32_t* level;
    uint32_t* reason;    /* cref ou CREF_NONE */
    double*   var_act;
    uint32_t* seen;      /* tampon de marquage par stamp */
    uint32_t  stamp;

    /* Tas binaire indexé VSIDS */
    uint32_t* heap;
    uint32_t* heap_pos;  /* position dans heap, ou UINT32_MAX si absent */
    uint32_t  heap_len;
    double    var_inc;
    double    var_decay;

    /* Listes de surveillance : 2 * nvars entrées indexées par lit */
    WatchList* watches;

    /* Piste (trail) */
    uint32_t* trail;
    uint32_t  trail_len;
    uint32_t  qhead;
    uint32_t* trail_lim;
    uint32_t  trail_lim_len;
    uint32_t  trail_lim_cap;

    /* Arène de clauses + pool plat de littéraux */
    Clause*   clauses;
    uint32_t  n_clauses;
    uint32_t  c_cap;
    uint32_t  n_learnts;
    uint32_t  max_learnts;
    float     cla_inc;
    float     cla_decay;

    uint32_t* lit_pool;
    uint32_t  pool_len;
    uint32_t  pool_cap;

    /* Tampons temporaires réutilisables (0 malloc dans la boucle chaude !) */
    U32Vec    tmp_learnt;
    U32Vec    tmp_min;
    U32Vec    tmp_add;
    U32Vec    core;
    uint32_t* lvl_seen;
    uint32_t  lvl_cap;
    uint32_t  lvl_stamp;

    /* Statistiques */
    uint64_t  n_conflicts;
    uint64_t  n_decisions;
    uint64_t  n_props;
    uint64_t  n_restarts;

    /* Paramètres portfolio coopératif (V17.0) */
    uint32_t  luby_base;
    volatile int32_t* ext_stop;
} HadesC;

/* --------------------- Utilitaires vecteurs --------------------- */
static void u32_push(U32Vec* v, uint32_t x) {
    if (v->len == v->cap) {
        uint32_t nc = v->cap ? v->cap * 2u : 64u;
        v->data = (uint32_t*)realloc(v->data, (size_t)nc * sizeof(uint32_t));
        v->cap = nc;
    }
    v->data[v->len++] = x;
}

static inline void watch_push(WatchList* wl, uint32_t cref, uint32_t blocker) {
    if (wl->len == wl->cap) {
        uint32_t nc = wl->cap ? wl->cap * 2u : 8u;
        wl->data = (Watch*)realloc(wl->data, (size_t)nc * sizeof(Watch));
        wl->cap = nc;
    }
    wl->data[wl->len].cref = cref;
    wl->data[wl->len].blocker = blocker;
    wl->len++;
}

static inline int8_t lit_val(const HadesC* S, uint32_t l) {
    int8_t v = S->val[l >> 1];
    return (l & 1u) ? (int8_t)(-v) : v;
}

static inline uint32_t decision_level(const HadesC* S) {
    return S->trail_lim_len;
}

/* --------------------- Tas binaire VSIDS --------------------- */
static inline void heap_sift_up(HadesC* S, uint32_t pos) {
    uint32_t v = S->heap[pos];
    double av = S->var_act[v];
    while (pos > 0) {
        uint32_t p = (pos - 1u) >> 1;
        uint32_t pv = S->heap[p];
        if (av <= S->var_act[pv]) break;
        S->heap[pos] = pv;
        S->heap_pos[pv] = pos;
        pos = p;
    }
    S->heap[pos] = v;
    S->heap_pos[v] = pos;
}

static inline void heap_sift_down(HadesC* S, uint32_t pos) {
    uint32_t n = S->heap_len;
    uint32_t v = S->heap[pos];
    double av = S->var_act[v];
    while (1) {
        uint32_t l = (pos << 1) + 1u;
        if (l >= n) break;
        uint32_t r = l + 1u;
        uint32_t best = (r < n && S->var_act[S->heap[r]] > S->var_act[S->heap[l]]) ? r : l;
        uint32_t bv = S->heap[best];
        if (S->var_act[bv] <= av) break;
        S->heap[pos] = bv;
        S->heap_pos[bv] = pos;
        pos = best;
    }
    S->heap[pos] = v;
    S->heap_pos[v] = pos;
}

static inline void heap_insert(HadesC* S, uint32_t v) {
    if (S->heap_pos[v] != UINT32_MAX) return;
    uint32_t pos = S->heap_len++;
    S->heap[pos] = v;
    S->heap_pos[v] = pos;
    heap_sift_up(S, pos);
}

static inline uint32_t heap_pop(HadesC* S) {
    uint32_t top = S->heap[0];
    S->heap_pos[top] = UINT32_MAX;
    S->heap_len--;
    if (S->heap_len > 0) {
        uint32_t last = S->heap[S->heap_len];
        S->heap[0] = last;
        S->heap_pos[last] = 0;
        heap_sift_down(S, 0);
    }
    return top;
}

static inline void bump_var(HadesC* S, uint32_t v) {
    S->var_act[v] += S->var_inc;
    if (S->var_act[v] > 1e100) {
        for (uint32_t i = 0; i < S->nvars; i++) S->var_act[i] *= 1e-100;
        S->var_inc *= 1e-100;
    }
    if (S->heap_pos[v] != UINT32_MAX) {
        heap_sift_up(S, S->heap_pos[v]);
    }
}

static inline void bump_clause(HadesC* S, uint32_t cref) {
    Clause* c = &S->clauses[cref];
    c->act += S->cla_inc;
    if (c->act > 1e20f) {
        for (uint32_t i = 0; i < S->n_clauses; i++) {
            if (S->clauses[i].learnt && !S->clauses[i].deleted) S->clauses[i].act *= 1e-20f;
        }
        S->cla_inc *= 1e-20f;
    }
}

/* --------------------- Croissance dynamique des variables --------------------- */
static void ensure_vars(HadesC* S, uint32_t need) {
    if (need <= S->nvars) return;
    if (need > S->vcap) {
        uint32_t nc = S->vcap ? S->vcap : 64u;
        while (nc < need) nc *= 2u;
        S->val      = (int8_t*)   realloc(S->val,      (size_t)nc * sizeof(int8_t));
        S->model    = (int8_t*)   realloc(S->model,    (size_t)nc * sizeof(int8_t));
        S->phase    = (uint8_t*)  realloc(S->phase,    (size_t)nc * sizeof(uint8_t));
        S->level    = (uint32_t*) realloc(S->level,    (size_t)nc * sizeof(uint32_t));
        S->reason   = (uint32_t*) realloc(S->reason,   (size_t)nc * sizeof(uint32_t));
        S->var_act  = (double*)   realloc(S->var_act,  (size_t)nc * sizeof(double));
        S->seen     = (uint32_t*) realloc(S->seen,     (size_t)nc * sizeof(uint32_t));
        S->heap     = (uint32_t*) realloc(S->heap,     (size_t)nc * sizeof(uint32_t));
        S->heap_pos = (uint32_t*) realloc(S->heap_pos, (size_t)nc * sizeof(uint32_t));
        S->trail    = (uint32_t*) realloc(S->trail,    (size_t)nc * sizeof(uint32_t));
        S->watches  = (WatchList*)realloc(S->watches,  (size_t)(nc * 2u) * sizeof(WatchList));
        S->vcap = nc;
    }
    for (uint32_t v = S->nvars; v < need; v++) {
        S->val[v] = VAL_UNDEF;
        S->model[v] = VAL_FALSE;
        S->phase[v] = 0;
        S->level[v] = 0;
        S->reason[v] = CREF_NONE;
        S->var_act[v] = 0.0;
        S->seen[v] = 0;
        S->heap_pos[v] = UINT32_MAX;
        S->watches[v << 1].data = NULL;       S->watches[v << 1].len = 0;       S->watches[v << 1].cap = 0;
        S->watches[(v << 1) | 1u].data = NULL; S->watches[(v << 1) | 1u].len = 0; S->watches[(v << 1) | 1u].cap = 0;
        heap_insert(S, v);
    }
    S->nvars = need;
}

static void ensure_lvl_seen(HadesC* S, uint32_t need) {
    if (need <= S->lvl_cap) return;
    uint32_t nc = S->lvl_cap ? S->lvl_cap : 64u;
    while (nc < need) nc *= 2u;
    S->lvl_seen = (uint32_t*)realloc(S->lvl_seen, (size_t)nc * sizeof(uint32_t));
    memset(S->lvl_seen + S->lvl_cap, 0, (size_t)(nc - S->lvl_cap) * sizeof(uint32_t));
    S->lvl_cap = nc;
}

/* --------------------- Allocation & Attachement de Clauses --------------------- */
static uint32_t alloc_clause(HadesC* S, const uint32_t* lits, uint32_t size, uint8_t learnt, uint32_t lbd) {
    if (S->n_clauses == S->c_cap) {
        uint32_t nc = S->c_cap ? S->c_cap * 2u : 256u;
        S->clauses = (Clause*)realloc(S->clauses, (size_t)nc * sizeof(Clause));
        S->c_cap = nc;
    }
    if (S->pool_len + size > S->pool_cap) {
        uint32_t np = S->pool_cap ? S->pool_cap * 2u : 4096u;
        while (np < S->pool_len + size) np *= 2u;
        S->lit_pool = (uint32_t*)realloc(S->lit_pool, (size_t)np * sizeof(uint32_t));
        S->pool_cap = np;
    }
    uint32_t cref = S->n_clauses++;
    uint32_t off = S->pool_len;
    memcpy(S->lit_pool + off, lits, (size_t)size * sizeof(uint32_t));
    S->pool_len += size;

    Clause* c = &S->clauses[cref];
    c->off = off;
    c->size = size;
    c->lbd = lbd;
    c->act = learnt ? S->cla_inc : 0.0f;
    c->learnt = learnt;
    c->deleted = 0;

    if (size >= 2u) {
        watch_push(&S->watches[lit_neg(lits[0])], cref, lits[1]);
        watch_push(&S->watches[lit_neg(lits[1])], cref, lits[0]);
    }
    if (learnt) S->n_learnts++;
    return cref;
}

/* --------------------- Enfilement & Backtrack --------------------- */
static inline void enqueue(HadesC* S, uint32_t l, uint32_t reason_cref) {
    uint32_t v = lit_var(l);
    S->val[v] = lit_sign(l) ? VAL_FALSE : VAL_TRUE;
    S->level[v] = decision_level(S);
    S->reason[v] = reason_cref;
    S->trail[S->trail_len++] = l;
}

static void cancel_until(HadesC* S, uint32_t lvl) {
    if (decision_level(S) <= lvl) return;
    uint32_t target = S->trail_lim[lvl];
    for (uint32_t i = S->trail_len; i > target; i--) {
        uint32_t l = S->trail[i - 1u];
        uint32_t v = lit_var(l);
        S->phase[v] = (uint8_t)lit_sign(l);
        S->val[v] = VAL_UNDEF;
        S->reason[v] = CREF_NONE;
        heap_insert(S, v);
    }
    S->trail_len = target;
    S->qhead = target;
    S->trail_lim_len = lvl;
}

static inline void new_decision_level(HadesC* S) {
    if (S->trail_lim_len == S->trail_lim_cap) {
        uint32_t nc = S->trail_lim_cap ? S->trail_lim_cap * 2u : 64u;
        S->trail_lim = (uint32_t*)realloc(S->trail_lim, (size_t)nc * sizeof(uint32_t));
        S->trail_lim_cap = nc;
    }
    S->trail_lim[S->trail_lim_len++] = S->trail_len;
}

/* --------------------- Propagation Unitaire 2-Watched + Blockers --------------------- */
static uint32_t propagate(HadesC* S) {
    uint32_t confl = CREF_NONE;
    while (S->qhead < S->trail_len) {
        uint32_t p = S->trail[S->qhead++];
        S->n_props++;
        WatchList* wl = &S->watches[p];
        Watch* ws = wl->data;
        uint32_t n = wl->len;
        uint32_t i = 0, j = 0;

        while (i < n) {
            Watch w = ws[i++];
            /* Fast-path blocker check (évite le cache-miss sur la clause !) */
            if (lit_val(S, w.blocker) == VAL_TRUE) {
                ws[j++] = w;
                continue;
            }
            Clause* c = &S->clauses[w.cref];
            if (c->deleted) continue;

            uint32_t* lits = S->lit_pool + c->off;
            uint32_t false_lit = lit_neg(p);
            if (lits[0] == false_lit) {
                lits[0] = lits[1];
                lits[1] = false_lit;
            }
            uint32_t first = lits[0];
            int8_t fval = lit_val(S, first);
            if (fval == VAL_TRUE) {
                w.blocker = first;
                ws[j++] = w;
                continue;
            }

            /* Chercher un littéral de remplacement non-faux dans lits[2..size-1] */
            int found = 0;
            uint32_t csize = c->size;
            for (uint32_t k = 2u; k < csize; k++) {
                uint32_t lk = lits[k];
                if (lit_val(S, lk) != VAL_FALSE) {
                    lits[1] = lk;
                    lits[k] = false_lit;
                    watch_push(&S->watches[lit_neg(lk)], w.cref, first);
                    /* Re-charger ws car watch_push peut réallouer une autre liste (pas wl ici car lk != false_lit) */
                    ws = wl->data;
                    found = 1;
                    break;
                }
            }
            if (found) continue;

            /* Aucun remplacement -> clause unitaire ou conflit ! */
            w.blocker = first;
            ws[j++] = w;
            if (fval == VAL_FALSE) {
                confl = w.cref;
                S->qhead = S->trail_len;
                while (i < n) ws[j++] = ws[i++];
                break;
            } else {
                enqueue(S, first, w.cref);
            }
        }
        wl->len = j;
    }
    return confl;
}

/* --------------------- Analyse de Conflit 1-UIP + LBD + Minimisation --------------------- */
static uint32_t compute_lbd(HadesC* S, const uint32_t* lits, uint32_t n) {
    ensure_lvl_seen(S, decision_level(S) + 2u);
    uint32_t st = ++S->lvl_stamp;
    uint32_t lbd = 0;
    for (uint32_t i = 0; i < n; i++) {
        uint32_t lv = S->level[lit_var(lits[i])];
        if (S->lvl_seen[lv] != st) {
            S->lvl_seen[lv] = st;
            lbd++;
        }
    }
    return lbd;
}

static int lit_redundant(HadesC* S, uint32_t lit, uint32_t seen_st) {
    /* Minimisation locale (1 saut sur la raison) : rapide et très efficace */
    uint32_t r = S->reason[lit_var(lit)];
    if (r == CREF_NONE) return 0;
    Clause* c = &S->clauses[r];
    uint32_t* lits = S->lit_pool + c->off;
    for (uint32_t i = 1u; i < c->size; i++) {
        uint32_t v = lit_var(lits[i]);
        if (S->level[v] > 0 && S->seen[v] != seen_st) return 0;
    }
    return 1;
}

static void analyze(HadesC* S, uint32_t confl, uint32_t* out_bt_level, uint32_t* out_lbd) {
    uint32_t cur_lvl = decision_level(S);
    uint32_t st = ++S->stamp;
    S->tmp_learnt.len = 0;
    u32_push(&S->tmp_learnt, 0u); /* emplacement réservé pour l'UIP */

    uint32_t path_c = 0;
    uint32_t p = UINT32_MAX;
    uint32_t idx = S->trail_len;
    uint32_t c_ref = confl;

    do {
        Clause* c = &S->clauses[c_ref];
        if (c->learnt) {
            bump_clause(S, c_ref);
            uint32_t nlbd = compute_lbd(S, S->lit_pool + c->off, c->size);
            if (nlbd < c->lbd) c->lbd = nlbd;
        }
        uint32_t* lits = S->lit_pool + c->off;
        uint32_t start = (p == UINT32_MAX) ? 0u : 1u;
        for (uint32_t i = start; i < c->size; i++) {
            uint32_t q = lits[i];
            uint32_t v = lit_var(q);
            uint32_t lv = S->level[v];
            if (lv == 0 || S->seen[v] == st) continue;
            S->seen[v] = st;
            bump_var(S, v);
            if (lv == cur_lvl) {
                path_c++;
            } else {
                u32_push(&S->tmp_learnt, q);
            }
        }
        /* Reculer sur la piste jusqu'au prochain littéral marqué */
        do {
            p = S->trail[--idx];
        } while (S->seen[lit_var(p)] != st);
        c_ref = S->reason[lit_var(p)];
        path_c--;
    } while (path_c > 0);

    S->tmp_learnt.data[0] = lit_neg(p);

    /* Minimisation locale des littéraux redondants */
    uint32_t keep = 1u;
    for (uint32_t i = 1u; i < S->tmp_learnt.len; i++) {
        uint32_t q = S->tmp_learnt.data[i];
        if (!lit_redundant(S, q, st)) {
            S->tmp_learnt.data[keep++] = q;
        }
    }
    S->tmp_learnt.len = keep;

    /* Trouver le niveau de backtrack (plus haut niveau dans learnt[1..]) */
    uint32_t bt = 0;
    if (keep > 1u) {
        uint32_t max_i = 1u;
        bt = S->level[lit_var(S->tmp_learnt.data[1])];
        for (uint32_t i = 2u; i < keep; i++) {
            uint32_t lv = S->level[lit_var(S->tmp_learnt.data[i])];
            if (lv > bt) {
                bt = lv;
                max_i = i;
            }
        }
        uint32_t tmp = S->tmp_learnt.data[1];
        S->tmp_learnt.data[1] = S->tmp_learnt.data[max_i];
        S->tmp_learnt.data[max_i] = tmp;
    }

    *out_bt_level = bt;
    *out_lbd = compute_lbd(S, S->tmp_learnt.data, keep);
    S->var_inc /= S->var_decay;
    S->cla_inc /= S->cla_decay;
}

static void analyze_final(HadesC* S, uint32_t p) {
    S->core.len = 0;
    u32_push(&S->core, p);
    if (decision_level(S) == 0) return;

    uint32_t st = ++S->stamp;
    S->seen[lit_var(p)] = st;
    for (int64_t i = (int64_t)S->trail_len - 1; i >= (int64_t)S->trail_lim[0]; i--) {
        uint32_t l = S->trail[i];
        uint32_t v = lit_var(l);
        if (S->seen[v] != st) continue;
        uint32_t r = S->reason[v];
        if (r == CREF_NONE) {
            u32_push(&S->core, lit_neg(l));
        } else {
            Clause* c = &S->clauses[r];
            uint32_t* lits = S->lit_pool + c->off;
            for (uint32_t j = 1u; j < c->size; j++) {
                uint32_t wv = lit_var(lits[j]);
                if (S->level[wv] > 0) S->seen[wv] = st;
            }
        }
    }
}

/* --------------------- Élagage de la base de clauses apprises --------------------- */
typedef struct {
    uint32_t cref;
    uint32_t lbd;
    float    act;
} RedCand;

static int cmp_red_cand(const void* a, const void* b) {
    const RedCand* x = (const RedCand*)a;
    const RedCand* y = (const RedCand*)b;
    if (x->lbd != y->lbd) return (x->lbd > y->lbd) ? -1 : 1; /* plus gros LBD en premier */
    if (x->act < y->act) return -1;
    if (x->act > y->act) return 1;
    return 0;
}

static void reduce_db(HadesC* S) {
    /* Marquer les clauses qui sont raisons actives sur la piste */
    uint32_t cap = S->n_learnts + 1u;
    RedCand* cands = (RedCand*)malloc((size_t)cap * sizeof(RedCand));
    if (!cands) return;
    uint32_t n = 0;

    for (uint32_t i = 0; i < S->n_clauses; i++) {
        Clause* c = &S->clauses[i];
        if (!c->learnt || c->deleted || c->size <= 2u || c->lbd <= 2u) continue;
        /* Protéger si c'est la raison actuelle de son littéral 0 */
        uint32_t v0 = lit_var(S->lit_pool[c->off]);
        if (S->val[v0] != VAL_UNDEF && S->reason[v0] == i) continue;
        cands[n].cref = i;
        cands[n].lbd = c->lbd;
        cands[n].act = c->act;
        n++;
    }
    if (n > 4u) {
        qsort(cands, n, sizeof(RedCand), cmp_red_cand);
        uint32_t to_del = n / 2u;
        for (uint32_t i = 0; i < to_del; i++) {
            S->clauses[cands[i].cref].deleted = 1;
            S->n_learnts--;
        }
    }
    free(cands);
    S->max_learnts = S->n_learnts + 4000u;
}

static uint32_t luby(uint32_t i) {
    uint32_t size = 1u, seq = 0u;
    while (size < i + 1u) {
        seq++;
        size = 2u * size + 1u;
    }
    while (size - 1u != i) {
        size = (size - 1u) >> 1;
        seq--;
        i = i % size;
    }
    return 1u << seq;
}

static uint32_t pick_branch_lit(HadesC* S) {
    while (S->heap_len > 0) {
        uint32_t v = heap_pop(S);
        if (S->val[v] == VAL_UNDEF) {
            return (v << 1) | (uint32_t)S->phase[v];
        }
    }
    return UINT32_MAX;
}

/* ========================= API PUBLIQUE C99 (ABI DLL) ========================= */
HADES_API HadesC* hades_new(int32_t nvars_hint) {
    HadesC* S = (HadesC*)calloc(1, sizeof(HadesC));
    if (!S) return NULL;
    S->ok = 1;
    S->var_inc = 1.0;
    S->var_decay = 0.95;
    S->cla_inc = 1.0f;
    S->cla_decay = 0.999f;
    S->max_learnts = 4000u;
    S->luby_base = 100u;
    S->ext_stop = NULL;
    if (nvars_hint > 0) ensure_vars(S, (uint32_t)nvars_hint);
    return S;
}

HADES_API void hades_free(HadesC* S) {
    if (!S) return;
    if (S->watches) {
        for (uint32_t i = 0; i < S->nvars * 2u; i++) free(S->watches[i].data);
        free(S->watches);
    }
    free(S->val);
    free(S->model);
    free(S->phase);
    free(S->level);
    free(S->reason);
    free(S->var_act);
    free(S->seen);
    free(S->heap);
    free(S->heap_pos);
    free(S->trail);
    free(S->trail_lim);
    free(S->clauses);
    free(S->lit_pool);
    free(S->tmp_learnt.data);
    free(S->tmp_min.data);
    free(S->tmp_add.data);
    free(S->core.data);
    free(S->lvl_seen);
    free(S);
}

HADES_API int32_t hades_new_var(HadesC* S) {
    ensure_vars(S, S->nvars + 1u);
    return (int32_t)S->nvars;
}

HADES_API int32_t hades_add_clause(HadesC* S, const int32_t* lits, int32_t n) {
    if (!S->ok) return 0;
    cancel_until(S, 0);

    uint32_t max_v = S->nvars;
    for (int32_t i = 0; i < n; i++) {
        uint32_t v = (uint32_t)(lits[i] > 0 ? lits[i] : -lits[i]);
        if (v > max_v) max_v = v;
    }
    if (max_v > S->nvars) ensure_vars(S, max_v);

    S->tmp_add.len = 0;
    /* Déduplication + détection tautologie + filtrage littéraux niveau 0 */
    for (int32_t i = 0; i < n; i++) {
        uint32_t l = lit_from_ext(lits[i]);
        int8_t lv = lit_val(S, l);
        if (lv == VAL_TRUE) return 1;
        if (lv == VAL_FALSE) continue;
        int dup = 0;
        for (uint32_t j = 0; j < S->tmp_add.len; j++) {
            if (S->tmp_add.data[j] == l) { dup = 1; break; }
            if (S->tmp_add.data[j] == lit_neg(l)) return 1; /* tautologie */
        }
        if (!dup) u32_push(&S->tmp_add, l);
    }

    if (S->tmp_add.len == 0) {
        S->ok = 0;
        return 0;
    }
    if (S->tmp_add.len == 1) {
        enqueue(S, S->tmp_add.data[0], CREF_NONE);
    } else {
        alloc_clause(S, S->tmp_add.data, S->tmp_add.len, 0, 0);
    }
    if (propagate(S) != CREF_NONE) {
        S->ok = 0;
        return 0;
    }
    return 1;
}

HADES_API int32_t hades_add_clauses_bulk(HadesC* S, const int32_t* flat, int32_t total_len) {
    /* Clauses séparées par 0 : [l1, l2, 0, l3, l4, l5, 0, ...] — 1 seul appel FFI ! */
    int32_t start = 0;
    for (int32_t i = 0; i < total_len; i++) {
        if (flat[i] == 0) {
            if (!hades_add_clause(S, flat + start, i - start)) return 0;
            start = i + 1;
        }
    }
    if (start < total_len) {
        if (!hades_add_clause(S, flat + start, total_len - start)) return 0;
    }
    return S->ok;
}

HADES_API int32_t hades_solve(HadesC* S, const int32_t* assumps, int32_t n_assumps, int64_t max_conflicts) {
    S->core.len = 0;
    if (!S->ok) return 0;

    cancel_until(S, 0);
    if (propagate(S) != CREF_NONE) {
        S->ok = 0;
        return 0;
    }

    /* Assurer l'existence des variables d'assomption */
    for (int32_t i = 0; i < n_assumps; i++) {
        uint32_t v = (uint32_t)(assumps[i] > 0 ? assumps[i] : -assumps[i]);
        if (v > S->nvars) ensure_vars(S, v);
    }

    uint64_t confl_start = S->n_conflicts;
    uint32_t luby_i = 0;
    uint32_t lbase = S->luby_base ? S->luby_base : 100u;
    uint64_t next_restart = S->n_conflicts + (uint64_t)luby(luby_i) * lbase;

    while (1) {
        uint32_t confl = propagate(S);
        if (confl != CREF_NONE) {
            S->n_conflicts++;
            if (decision_level(S) == 0) {
                S->ok = 0;
                return 0;
            }
            if (S->ext_stop && ((S->n_conflicts & 63u) == 0u)) {
                if (__atomic_load_n(S->ext_stop, __ATOMIC_ACQUIRE) != 0) {
                    cancel_until(S, 0);
                    return -1;
                }
            }
            uint32_t bt_lvl = 0, lbd = 0;
            analyze(S, confl, &bt_lvl, &lbd);
            cancel_until(S, bt_lvl);
            if (S->tmp_learnt.len == 1u) {
                enqueue(S, S->tmp_learnt.data[0], CREF_NONE);
            } else {
                uint32_t cr = alloc_clause(S, S->tmp_learnt.data, S->tmp_learnt.len, 1, lbd);
                enqueue(S, S->tmp_learnt.data[0], cr);
            }
            if (max_conflicts >= 0 && (int64_t)(S->n_conflicts - confl_start) >= max_conflicts) {
                cancel_until(S, 0);
                return -1; /* UNKNOWN / budget atteint */
            }
            if (S->n_learnts > S->max_learnts) {
                reduce_db(S);
            }
            if (S->n_conflicts >= next_restart) {
                S->n_restarts++;
                luby_i++;
                next_restart = S->n_conflicts + (uint64_t)luby(luby_i) * lbase;
                cancel_until(S, 0);
            }
        } else {
            /* Appliquer les assomptions en priorité */
            uint32_t nxt = UINT32_MAX;
            while ((int32_t)decision_level(S) < n_assumps) {
                uint32_t a = lit_from_ext(assumps[decision_level(S)]);
                int8_t av = lit_val(S, a);
                if (av == VAL_TRUE) {
                    new_decision_level(S);
                } else if (av == VAL_FALSE) {
                    analyze_final(S, lit_neg(a));
                    cancel_until(S, 0);
                    return 0; /* UNSAT sous assomptions */
                } else {
                    nxt = a;
                    break;
                }
            }
            if (nxt == UINT32_MAX) {
                nxt = pick_branch_lit(S);
                if (nxt == UINT32_MAX) {
                    /* SAT ! Sauvegarder le modèle et revenir au niveau 0 */
                    for (uint32_t v = 0; v < S->nvars; v++) {
                        S->model[v] = (S->val[v] == VAL_TRUE) ? 1 : 0;
                    }
                    cancel_until(S, 0);
                    return 1;
                }
                S->n_decisions++;
            }
            new_decision_level(S);
            enqueue(S, nxt, CREF_NONE);
        }
    }
}

HADES_API void hades_get_model(const HadesC* S, int8_t* out_model, int32_t nvars) {
    uint32_t lim = ((uint32_t)nvars < S->nvars) ? (uint32_t)nvars : S->nvars;
    memcpy(out_model, S->model, (size_t)lim);
}

HADES_API int32_t hades_get_core(const HadesC* S, int32_t* out_core, int32_t max_len) {
    uint32_t lim = ((uint32_t)max_len < S->core.len) ? (uint32_t)max_len : S->core.len;
    for (uint32_t i = 0; i < lim; i++) {
        out_core[i] = lit_to_ext(lit_neg(S->core.data[i]));
    }
    return (int32_t)S->core.len;
}

HADES_API void hades_get_stats(const HadesC* S, uint64_t* out_4) {
    out_4[0] = S->n_conflicts;
    out_4[1] = S->n_decisions;
    out_4[2] = S->n_props;
    out_4[3] = S->n_restarts;
}

/* =============================================================================
 *  V17.0 — PORTFOLIO MULTI-CŒURS C99 : CDCL DIVERSIFIÉ + PROBSAT/WALKSAT NATIF
 * =============================================================================
 */
static inline uint64_t xorshift64(uint64_t* st) {
    uint64_t x = *st;
    x ^= x << 13;
    x ^= x >> 7;
    x ^= x << 17;
    *st = x;
    return x;
}

typedef struct {
    const HadesC*   base;
    volatile int32_t done;         /* 0 = en cours, 1 = terminé (SAT ou UNSAT trouvé) */
    int32_t          win_rc;       /* 1 = SAT, 0 = UNSAT, -1 = UNKNOWN */
    int32_t          win_kind;     /* 1 = CDCL, 2 = ProbSAT */
    int8_t*          win_model;    /* taille base->nvars */
    uint64_t         agg_conflicts;
    uint64_t         agg_flips;
    int64_t          max_conflicts;
    int64_t          max_flips;
} PortfolioShared;

typedef struct {
    PortfolioShared* sh;
    uint32_t         tid;
    int              is_probsat;
} WorkerArg;

/* --- Clone propre d'une instance HadesC (clauses originales + unités niveau 0) --- */
static HadesC* clone_for_cdcl_worker(const HadesC* base, uint32_t tid) {
    HadesC* W = hades_new((int32_t)base->nvars);
    if (!W) return NULL;
    uint64_t rng = 0x9E3779B97F4A7C15ULL ^ ((uint64_t)(tid + 1u) * 0xBF58476D1CE4E5B9ULL);

    /* Copier les assignations forcées au niveau 0 */
    for (uint32_t i = 0; i < base->trail_len; i++) {
        uint32_t l = base->trail[i];
        if (lit_val(W, l) == VAL_UNDEF) {
            enqueue(W, l, CREF_NONE);
        }
    }
    /* Copier toutes les clauses originales non supprimées */
    for (uint32_t ci = 0; ci < base->n_clauses; ci++) {
        const Clause* c = &base->clauses[ci];
        if (c->learnt || c->deleted) continue;
        alloc_clause(W, base->lit_pool + c->off, c->size, 0, 0);
    }
    if (propagate(W) != CREF_NONE) {
        W->ok = 0;
    }

    /* Diversification des paramètres CDCL pour couvrir l'espace différemment sur chaque cœur */
    if (tid > 0) {
        static const double decays[6] = {0.95, 0.93, 0.965, 0.91, 0.975, 0.94};
        static const uint32_t lubys[6] = {100u, 64u, 160u, 32u, 256u, 96u};
        W->var_decay = decays[tid % 6u];
        W->luby_base = lubys[tid % 6u];
        for (uint32_t v = 0; v < W->nvars; v++) {
            W->phase[v] = (tid == 1u) ? 1u : (uint8_t)(xorshift64(&rng) & 1ULL);
            W->var_act[v] = (double)(xorshift64(&rng) & 0xFFFFULL) * 1e-7;
        }
        /* Reconstruire l'ordre du tas selon les activités initiales perturbées */
        W->heap_len = 0;
        for (uint32_t v = 0; v < W->nvars; v++) W->heap_pos[v] = UINT32_MAX;
        for (uint32_t v = 0; v < W->nvars; v++) {
            if (W->val[v] == VAL_UNDEF) heap_insert(W, v);
        }
    }
    return W;
}

/* --- Travailleur ProbSAT / WalkSAT C99 natif (~15M flips/s/cœur) --- */
static void run_probsat_worker(PortfolioShared* sh, uint32_t tid) {
    const HadesC* base = sh->base;
    uint32_t nvars = base->nvars;
    if (nvars == 0 || sh->max_flips <= 0) return;

    /* Compter les clauses originales actives */
    uint32_t m = 0;
    uint32_t total_lits = 0;
    for (uint32_t ci = 0; ci < base->n_clauses; ci++) {
        const Clause* c = &base->clauses[ci];
        if (!c->learnt && !c->deleted && c->size >= 2u) {
            m++;
            total_lits += c->size;
        }
    }
    if (m == 0) return;

    uint8_t* fixed = (uint8_t*)calloc(nvars, 1);
    uint8_t* val   = (uint8_t*)malloc(nvars);
    uint32_t* c_off  = (uint32_t*)malloc((size_t)(m + 1u) * sizeof(uint32_t));
    uint32_t* c_lits = (uint32_t*)malloc((size_t)total_lits * sizeof(uint32_t));
    uint32_t* sat_cnt   = (uint32_t*)malloc((size_t)m * sizeof(uint32_t));
    uint32_t* unsat     = (uint32_t*)malloc((size_t)m * sizeof(uint32_t));
    uint32_t* unsat_pos = (uint32_t*)malloc((size_t)m * sizeof(uint32_t));
    uint32_t* occ_deg   = (uint32_t*)calloc((size_t)nvars * 2u, sizeof(uint32_t));
    uint32_t* occ_off   = (uint32_t*)malloc((size_t)(nvars * 2u + 1u) * sizeof(uint32_t));
    uint32_t* occ_cl    = (uint32_t*)malloc((size_t)total_lits * sizeof(uint32_t));

    if (!fixed || !val || !c_off || !c_lits || !sat_cnt || !unsat || !unsat_pos || !occ_deg || !occ_off || !occ_cl) {
        free(fixed); free(val); free(c_off); free(c_lits); free(sat_cnt);
        free(unsat); free(unsat_pos); free(occ_deg); free(occ_off); free(occ_cl);
        return;
    }

    for (uint32_t i = 0; i < base->trail_len; i++) {
        uint32_t l = base->trail[i];
        uint32_t v = lit_var(l);
        fixed[v] = 1u;
        val[v] = lit_sign(l) ? 0u : 1u;
    }

    uint32_t idx_c = 0, pos_l = 0;
    for (uint32_t ci = 0; ci < base->n_clauses; ci++) {
        const Clause* c = &base->clauses[ci];
        if (c->learnt || c->deleted || c->size < 2u) continue;
        c_off[idx_c] = pos_l;
        const uint32_t* src = base->lit_pool + c->off;
        for (uint32_t k = 0; k < c->size; k++) {
            uint32_t l = src[k];
            c_lits[pos_l++] = l;
            occ_deg[l]++;
        }
        idx_c++;
    }
    c_off[m] = pos_l;

    occ_off[0] = 0;
    for (uint32_t l = 0; l < nvars * 2u; l++) {
        occ_off[l + 1u] = occ_off[l] + occ_deg[l];
        occ_deg[l] = 0;
    }
    for (uint32_t c = 0; c < m; c++) {
        for (uint32_t k = c_off[c]; k < c_off[c + 1u]; k++) {
            uint32_t l = c_lits[k];
            occ_cl[occ_off[l] + occ_deg[l]++] = c;
        }
    }

    /* Table de poids ProbSAT pur (Balint & Schöning) diversifiée par thread */
    double eps = (tid & 1u) ? 1.0 : 0.9;
    double cb  = (tid & 1u) ? 2.30 : 2.06;
    double wtab[65];
    for (int b = 0; b <= 64; b++) {
        wtab[b] = pow(eps + (double)b, -cb);
    }

    uint64_t rng = 0xD1B54A32D192ED03ULL ^ ((uint64_t)(tid + 7u) * 0x94D049BB133111EBULL);
    int64_t flips_done = 0;
    int64_t max_flips = sh->max_flips;
    int64_t epoch_len = 3000000LL * (int64_t)(tid + 1u);

    double cand_w[64];
    uint32_t cand_v[64];

    while (flips_done < max_flips && __atomic_load_n(&sh->done, __ATOMIC_ACQUIRE) == 0) {
        /* Initialisation aléatoire respectant les variables fixées au niveau 0 */
        for (uint32_t v = 0; v < nvars; v++) {
            if (!fixed[v]) val[v] = (uint8_t)(xorshift64(&rng) & 1ULL);
        }
        uint32_t unsat_len = 0;
        for (uint32_t c = 0; c < m; c++) {
            uint32_t sc = 0;
            for (uint32_t k = c_off[c]; k < c_off[c + 1u]; k++) {
                uint32_t l = c_lits[k];
                uint8_t lv = val[l >> 1] ^ (uint8_t)(l & 1u);
                sc += lv;
            }
            sat_cnt[c] = sc;
            if (sc == 0u) {
                unsat_pos[c] = unsat_len;
                unsat[unsat_len++] = c;
            } else {
                unsat_pos[c] = UINT32_MAX;
            }
        }

        int64_t epoch_end = flips_done + epoch_len;
        if (epoch_end > max_flips) epoch_end = max_flips;

        while (flips_done < epoch_end) {
            if (unsat_len == 0u) {
                /* Revérification complète de sécurité avant de réclamer la victoire SAT */
                int all_ok = 1;
                for (uint32_t c = 0; c < m; c++) {
                    int cok = 0;
                    for (uint32_t k = c_off[c]; k < c_off[c + 1u]; k++) {
                        uint32_t l = c_lits[k];
                        if ((val[l >> 1] ^ (uint8_t)(l & 1u)) != 0u) { cok = 1; break; }
                    }
                    if (!cok) { all_ok = 0; break; }
                }
                if (all_ok) {
                    int32_t expected = 0;
                    if (__atomic_compare_exchange_n(&sh->done, &expected, 1, 0, __ATOMIC_ACQ_REL, __ATOMIC_RELAXED)) {
                        for (uint32_t v = 0; v < nvars; v++) sh->win_model[v] = (int8_t)val[v];
                        sh->win_rc = 1;
                        sh->win_kind = 2; /* ProbSAT */
                    }
                    goto cleanup;
                }
            }

            if ((flips_done & 4095LL) == 0LL && __atomic_load_n(&sh->done, __ATOMIC_ACQUIRE) != 0) {
                goto cleanup;
            }

            uint32_t uc = unsat[(uint32_t)(xorshift64(&rng) % (uint64_t)unsat_len)];
            uint32_t nc = 0;
            double sum_w = 0.0;

            for (uint32_t k = c_off[uc]; k < c_off[uc + 1u] && nc < 64u; k++) {
                uint32_t l = c_lits[k]; /* actuellement FAUX */
                uint32_t v = l >> 1;
                if (fixed[v]) continue;
                /* Si on flippe v, lit_neg(l) passe de VRAI à FAUX : compter les clauses où sat_cnt == 1 */
                uint32_t true_lit = l ^ 1u;
                uint32_t brk = 0;
                const uint32_t* ocl = occ_cl + occ_off[true_lit];
                uint32_t olen = occ_off[true_lit + 1u] - occ_off[true_lit];
                for (uint32_t oi = 0; oi < olen; oi++) {
                    if (sat_cnt[ocl[oi]] == 1u) brk++;
                }
                double w = (brk <= 64u) ? wtab[brk] : wtab[64];
                cand_v[nc] = v;
                cand_w[nc] = w;
                sum_w += w;
                nc++;
            }
            if (nc == 0u) break; /* clause bloquée par des unités fixées -> redémarrer */

            /* Tirage polynomial ProbSAT pur (échappe aux cycles locaux de freebies !) */
            double r = ((double)(xorshift64(&rng) >> 11) * (1.0 / 9007199254740992.0)) * sum_w;
            uint32_t flip_v = cand_v[nc - 1u];
            double acc = 0.0;
            for (uint32_t i = 0; i < nc; i++) {
                acc += cand_w[i];
                if (r <= acc) { flip_v = cand_v[i]; break; }
            }

            /* Flipper flip_v : new_lit devient VRAI, old_lit devient FAUX */
            uint8_t old_b = val[flip_v];
            uint8_t new_b = old_b ^ 1u;
            val[flip_v] = new_b;
            uint32_t new_lit = (flip_v << 1) | (new_b ? 0u : 1u);
            uint32_t old_lit = new_lit ^ 1u;

            /* Clauses gagnant un littéral vrai */
            for (uint32_t oi = occ_off[new_lit]; oi < occ_off[new_lit + 1u]; oi++) {
                uint32_t c = occ_cl[oi];
                if (sat_cnt[c] == 0u) {
                    uint32_t pos = unsat_pos[c];
                    uint32_t last = unsat[--unsat_len];
                    unsat[pos] = last;
                    unsat_pos[last] = pos;
                    unsat_pos[c] = UINT32_MAX;
                }
                sat_cnt[c]++;
            }
            /* Clauses perdant un littéral vrai */
            for (uint32_t oi = occ_off[old_lit]; oi < occ_off[old_lit + 1u]; oi++) {
                uint32_t c = occ_cl[oi];
                sat_cnt[c]--;
                if (sat_cnt[c] == 0u) {
                    unsat_pos[c] = unsat_len;
                    unsat[unsat_len++] = c;
                }
            }
            flips_done++;
        }
        epoch_len = (int64_t)((double)epoch_len * 1.5);
    }

cleanup:
    __atomic_fetch_add(&sh->agg_flips, (uint64_t)flips_done, __ATOMIC_RELAXED);
    free(fixed); free(val); free(c_off); free(c_lits); free(sat_cnt);
    free(unsat); free(unsat_pos); free(occ_deg); free(occ_off); free(occ_cl);
}

static void run_cdcl_worker(PortfolioShared* sh, uint32_t tid) {
    HadesC* W = clone_for_cdcl_worker(sh->base, tid);
    if (!W) return;
    W->ext_stop = &sh->done;
    int32_t rc = hades_solve(W, NULL, 0, sh->max_conflicts);
    __atomic_fetch_add(&sh->agg_conflicts, W->n_conflicts, __ATOMIC_RELAXED);
    if (rc == 1 || rc == 0) {
        int32_t expected = 0;
        if (__atomic_compare_exchange_n(&sh->done, &expected, 1, 0, __ATOMIC_ACQ_REL, __ATOMIC_RELAXED)) {
            sh->win_rc = rc;
            sh->win_kind = 1; /* CDCL */
            if (rc == 1) {
                memcpy(sh->win_model, W->model, (size_t)W->nvars);
            }
        }
    }
    hades_free(W);
}

#if defined(_WIN32) || defined(_WIN64)
static DWORD WINAPI portfolio_thread_entry(LPVOID param) {
    WorkerArg* arg = (WorkerArg*)param;
    if (arg->is_probsat) run_probsat_worker(arg->sh, arg->tid);
    else run_cdcl_worker(arg->sh, arg->tid);
    return 0;
}
#else
static void* portfolio_thread_entry(void* param) {
    WorkerArg* arg = (WorkerArg*)param;
    if (arg->is_probsat) run_probsat_worker(arg->sh, arg->tid);
    else run_cdcl_worker(arg->sh, arg->tid);
    return NULL;
}
#endif

HADES_API int32_t hades_solve_parallel(
    HadesC* S,
    int32_t n_threads,
    int64_t max_conflicts,
    int64_t max_flips,
    int32_t* out_winner_kind
) {
    if (out_winner_kind) *out_winner_kind = 0;
    if (!S->ok) return 0;
    cancel_until(S, 0);
    if (propagate(S) != CREF_NONE) {
        S->ok = 0;
        return 0;
    }
    if (n_threads <= 1 || S->nvars < 40u || S->n_clauses < 120u) {
        int32_t rc = hades_solve(S, NULL, 0, max_conflicts);
        if (out_winner_kind && (rc == 0 || rc == 1)) *out_winner_kind = 1;
        return rc;
    }
    if (n_threads > 16) n_threads = 16;

    PortfolioShared sh;
    memset(&sh, 0, sizeof(sh));
    sh.base = S;
    sh.done = 0;
    sh.win_rc = -1;
    sh.win_kind = 0;
    sh.win_model = (int8_t*)calloc(S->nvars ? S->nvars : 1u, 1);
    sh.max_conflicts = max_conflicts;
    sh.max_flips = (max_flips > 0) ? max_flips : 15000000LL;
    if (!sh.win_model) return hades_solve(S, NULL, 0, max_conflicts);

    /* Répartition équilibrée : ~65% cœurs CDCL diversifiés (SAT+UNSAT) + ~35% cœurs ProbSAT (ultra-rapide SAT) */
    int32_t n_prob = (n_threads >= 4) ? (n_threads / 3) : 1;
    int32_t n_cdcl = n_threads - n_prob;

    WorkerArg args[16];
    for (int32_t i = 0; i < n_threads; i++) {
        args[i].sh = &sh;
        if (i < n_cdcl) {
            args[i].tid = (uint32_t)i;
            args[i].is_probsat = 0;
        } else {
            args[i].tid = (uint32_t)(i - n_cdcl);
            args[i].is_probsat = 1;
        }
    }

#if defined(_WIN32) || defined(_WIN64)
    HANDLE ths[16];
    int32_t spawned = 0;
    for (int32_t i = 0; i < n_threads; i++) {
        HANDLE h = CreateThread(NULL, 0, portfolio_thread_entry, &args[i], 0, NULL);
        if (h) ths[spawned++] = h;
    }
    if (spawned > 0) {
        WaitForMultipleObjects((DWORD)spawned, ths, TRUE, INFINITE);
        for (int32_t i = 0; i < spawned; i++) {
            CloseHandle(ths[i]);
        }
    }
#else
    pthread_t ths[16];
    int ok_th[16];
    for (int32_t i = 0; i < n_threads; i++) {
        ok_th[i] = (pthread_create(&ths[i], NULL, portfolio_thread_entry, &args[i]) == 0);
    }
    for (int32_t i = 0; i < n_threads; i++) {
        if (ok_th[i]) pthread_join(ths[i], NULL);
    }
#endif

    S->n_conflicts += sh.agg_conflicts;
    if (sh.win_rc == 1) {
        memcpy(S->model, sh.win_model, (size_t)S->nvars);
    } else if (sh.win_rc == 0) {
        S->ok = 0;
    }
    if (out_winner_kind) *out_winner_kind = sh.win_kind;
    free(sh.win_model);
    return sh.win_rc;
}
