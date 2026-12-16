/*
 * alix_chasseur_turbo.c — Noyau C99 natif AVX2 + POPCNT (100x-250x vs Python)
 * Libere le GIL Python via ctypes -> vrai parallelisme multi-coeurs sur 6 coeurs!
 *
 * Fonctions exportees (64-bit bitmasks + POPCNT materiel 1 cycle) :
 *   1. c_schur_sa       : Schur S(6) N=538 & Weak Schur WS(6) N=647
 *   2. c_vdw_sa         : Van der Waerden W(4,3) N=293 & W(3,5) N=170
 *   3. c_ramsey_3333_sa : Ramsey 4-couleurs R(3,3,3,3) N=51
 *   4. c_ramsey_2col_sa : Ramsey R(4,6) N=36 & R(5,5) N=43
 *   5. c_mols10_sa      : 3-MOLS(10) (3 carres latins mutuellement orthogonaux)
 *   6. c_ising_sa       : Verre de spin d'Ising frustre LxL
 */
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>

#ifdef _WIN32
#define EXPORT __declspec(dllexport)
#else
#define EXPORT
#endif

/* PRNG ultra-rapide xoshiro128++ / splitmix64 */
static inline uint64_t rng_next(uint64_t *s) {
    uint64_t z = (*s += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}

static inline double rng_double(uint64_t *s) {
    return (double)(rng_next(s) >> 11) * (1.0 / 9007199254740992.0);
}

static inline int popcnt64(uint64_t x) {
    return __builtin_popcountll(x);
}

/* ============================================================================
 * 1. SCHUR S(k) & WEAK SCHUR WS(k) — Bitmasks 768 bits (12 x uint64_t)
 * ============================================================================ */
#define SCHUR_WORDS 12
#define SCHUR_MAXN  760

static inline void bs_set(uint64_t *b, int idx) { b[idx >> 6] |= (1ULL << (idx & 63)); }
static inline void bs_clr(uint64_t *b, int idx) { b[idx >> 6] &= ~(1ULL << (idx & 63)); }
static inline int  bs_get(const uint64_t *b, int idx) { return (int)((b[idx >> 6] >> (idx & 63)) & 1ULL); }

/* Compte exact des conflits (a+b=c) impliquant x s'il prend la couleur g */
static int schur_conf_for(const uint64_t M[][SCHUR_WORDS], const uint64_t R[][SCHUR_WORDS],
                          int N, int x, int g, int weak) {
    const uint64_t *mg = M[g];
    const uint64_t *rg = R[g];
    int nwords = (N >> 6) + 1;

    /* 1) Paires a+b = x : bit a dans M[g] et bit (N - (x-a)) = (N-x)+a dans R[g]
     *    Donc on decale R[g] vers la droite de (N - x) bits et on fait & avec M[g] ! */
    int sh = N - x;
    int wsh = sh >> 6;
    int bsh = sh & 63;
    int sum_pairs = 0;
    for (int w = 0; w < nwords; w++) {
        uint64_t m_word = mg[w];
        if (!m_word) continue;
        /* Masquer bit x dans m_word */
        if (w == (x >> 6)) m_word &= ~(1ULL << (x & 63));
        /* Masquer x/2 si weak && x pair */
        if (weak && ((x & 1) == 0) && w == ((x >> 1) >> 6)) {
            m_word &= ~(1ULL << ((x >> 1) & 63));
        }
        uint64_t r_word = 0;
        int rw = w + wsh;
        if (rw < SCHUR_WORDS) {
            r_word = rg[rw] >> bsh;
            if (bsh > 0 && rw + 1 < SCHUR_WORDS) {
                r_word |= rg[rw + 1] << (64 - bsh);
            }
        }
        sum_pairs += popcnt64(m_word & r_word);
    }
    int c_sum = weak ? (sum_pairs >> 1) : ((sum_pairs + 1) >> 1);

    /* 2) Paires b - a = x (i.e. a + x = b) : bit a dans M[g] et bit (a+x) dans M[g]
     *    Equivaut a M[g] & (M[g] >> x) en excluant x lui-meme ! */
    int xw = x >> 6;
    int xb = x & 63;
    int c_diff = 0;
    for (int w = 0; w < nwords; w++) {
        uint64_t a_word = mg[w];
        if (!a_word) continue;
        if (w == (x >> 6)) a_word &= ~(1ULL << (x & 63));
        uint64_t b_word = 0;
        int bw = w + xw;
        if (bw < SCHUR_WORDS) {
            b_word = mg[bw] >> xb;
            if (xb > 0 && bw + 1 < SCHUR_WORDS) {
                b_word |= mg[bw + 1] << (64 - xb);
            }
        }
        /* Exclure b == x (deja impossible car a >= 1 => a+x > x) */
        c_diff += popcnt64(a_word & b_word);
    }

    /* 3) Cas x + x = 2x (seulement si !weak) */
    int c_dbl = 0;
    if (!weak && (2 * x <= N)) {
        c_dbl = bs_get(mg, 2 * x);
    }
    return c_sum + c_diff + c_dbl;
}

static int schur_total_conflicts(const int *col, const uint64_t M[][SCHUR_WORDS],
                                 const uint64_t R[][SCHUR_WORDS], int N, int weak) {
    int total = 0;
    int nwords = (N >> 6) + 1;
    for (int x = 1; x <= N; x++) {
        int g = col[x];
        const uint64_t *mg = M[g];
        const uint64_t *rg = R[g];
        int sh = N - x;
        int wsh = sh >> 6;
        int bsh = sh & 63;
        int sp = 0;
        for (int w = 0; w < nwords; w++) {
            uint64_t m_word = mg[w];
            if (!m_word) continue;
            if (w == (x >> 6)) m_word &= ~(1ULL << (x & 63));
            if (weak && ((x & 1) == 0) && w == ((x >> 1) >> 6)) {
                m_word &= ~(1ULL << ((x >> 1) & 63));
            }
            uint64_t r_word = 0;
            int rw = w + wsh;
            if (rw < SCHUR_WORDS) {
                r_word = rg[rw] >> bsh;
                if (bsh > 0 && rw + 1 < SCHUR_WORDS) r_word |= rg[rw + 1] << (64 - bsh);
            }
            sp += popcnt64(m_word & r_word);
        }
        total += weak ? (sp >> 1) : ((sp + 1) >> 1);
    }
    return total;
}

EXPORT int c_schur_sa(int *col, int N, int k, int iters, uint64_t seed, int weak, double t_start, double t_end) {
    if (N > SCHUR_MAXN || k > 8) return -1;
    uint64_t M[8][SCHUR_WORDS];
    uint64_t R[8][SCHUR_WORDS];
    memset(M, 0, sizeof(M));
    memset(R, 0, sizeof(R));
    for (int x = 1; x <= N; x++) {
        int g = col[x];
        bs_set(M[g], x);
        bs_set(R[g], N - x);
    }
    int cur_E = schur_total_conflicts(col, M, R, N, weak);
    int best_E = cur_E;
    int best_col[SCHUR_MAXN + 2];
    memcpy(best_col, col, (size_t)(N + 1) * sizeof(int));

    uint64_t rs = seed ? seed : 123456789ULL;
    double temp = t_start;
    double decay = pow(t_end / t_start, 1.0 / (double)(iters > 1 ? iters : 1));

    for (int it = 0; it < iters; it++) {
        if (cur_E == 0) break;
        int x = (int)(rng_next(&rs) % (uint64_t)N) + 1;
        int oc = col[x];
        int c_old = schur_conf_for(M, R, N, x, oc, weak);
        if (c_old == 0 && (rng_next(&rs) & 7) != 0) {
            temp *= decay;
            continue;
        }
        int best_c = oc;
        int best_d = 1000000000;
        for (int g = 0; g < k; g++) {
            if (g == oc) continue;
            int d = schur_conf_for(M, R, N, x, g, weak) - c_old;
            if (d < best_d || (d == best_d && (rng_next(&rs) & 1))) {
                best_d = d;
                best_c = g;
            }
        }
        if (best_d <= 0 || rng_double(&rs) < exp(-(double)best_d / temp)) {
            bs_clr(M[oc], x); bs_clr(R[oc], N - x);
            bs_set(M[best_c], x); bs_set(R[best_c], N - x);
            col[x] = best_c;
            cur_E += best_d;
            if (cur_E < best_E) {
                best_E = cur_E;
                memcpy(best_col, col, (size_t)(N + 1) * sizeof(int));
            }
        }
        temp *= decay;
    }
    memcpy(col, best_col, (size_t)(N + 1) * sizeof(int));
    return best_E;
}

/* ============================================================================
 * 1B. MITOSE AVEC MEMOIRE DE LIGNEE + SUCCES (Christian Duguay + TH116/TH118)
 *     - pieges[x * k + c] : pieges rayes par les ancetres (255 = raye UNSAT!)
 *     - succes[x * k + c] : memoire des blocs gagnants (mitose_succes.py!)
 * ============================================================================ */
EXPORT int c_schur_mitose_lignee(
    int *col, uint8_t *pieges, const uint8_t *succes, int N, int k, int iters, uint64_t seed, int weak, int patience
) {
    if (N > SCHUR_MAXN || k > 8) return -1;
    uint64_t M[8][SCHUR_WORDS];
    uint64_t R[8][SCHUR_WORDS];
    memset(M, 0, sizeof(M));
    memset(R, 0, sizeof(R));
    for (int x = 1; x <= N; x++) {
        int g = col[x];
        bs_set(M[g], x);
        bs_set(R[g], N - x);
    }

    int cur_E = schur_total_conflicts(col, M, R, N, weak);
    int best_E = cur_E;
    int best_col[SCHUR_MAXN + 2];
    memcpy(best_col, col, (size_t)(N + 1) * sizeof(int));

    uint64_t rs = seed ? seed : 20261118ULL;
    int since_best = 0;
    double temp = 0.60;
    double decay = pow(0.04 / 0.60, 1.0 / (double)(iters > 1 ? iters : 1));

    for (int it = 0; it < iters; it++) {
        if (cur_E == 0) break;
        int x = (int)(rng_next(&rs) % (uint64_t)N) + 1;
        int oc = col[x];
        int c_old = schur_conf_for(M, R, N, x, oc, weak);
        if (c_old == 0 && (rng_next(&rs) & 7) != 0) {
            temp *= decay;
            continue;
        }

        int best_c = oc;
        double best_score = 1e18;
        int best_d = 0;
        for (int g = 0; g < k; g++) {
            if (g == oc) continue;
            uint8_t pen = pieges[x * k + g];
            if (pen == 255) continue; /* Raye definitivement par Deduction Fractale! */
            int d = schur_conf_for(M, R, N, x, g, weak) - c_old;
            double bon = succes ? (0.08 * (double)succes[x * k + g]) : 0.0;
            /* Penalite stigmergique TH118 - Bonus heritage des reussites (mitose_succes) */
            double sc = (double)d + 0.35 * (double)pen - bon;
            if (sc < best_score || (fabs(sc - best_score) < 1e-9 && (rng_next(&rs) & 1))) {
                best_score = sc;
                best_c = g;
                best_d = d;
            }
        }

        if (best_c != oc && (best_score <= 0.0 || rng_double(&rs) < exp(-best_score / temp))) {
            bs_clr(M[oc], x); bs_clr(R[oc], N - x);
            bs_set(M[best_c], x); bs_set(R[best_c], N - x);
            col[x] = best_c;
            cur_E += best_d;
            if (cur_E < best_E) {
                best_E = cur_E;
                memcpy(best_col, col, (size_t)(N + 1) * sizeof(int));
                since_best = 0;
            } else {
                since_best++;
            }
        } else {
            since_best++;
        }

        /* Apprentissage d'erreur TH116/TH118 : si bloque pendant `patience` pas,
         * rayer les coups responsables des conflits courants dans la memoire de lignee! */
        if (since_best >= patience) {
            since_best = 0;
            for (int pos = 1; pos <= N; pos++) {
                int cp = col[pos];
                if (schur_conf_for(M, R, N, pos, cp, weak) > 0) {
                    if (pieges[pos * k + cp] < 20) {
                        pieges[pos * k + cp]++;
                    }
                    /* Secousse chirurgicale : forcer la sortie du piege vers une couleur moins penalisee */
                    int alt_c = cp;
                    uint8_t min_p = 255;
                    for (int g = 0; g < k; g++) {
                        if (g == cp) continue;
                        if (pieges[pos * k + g] < min_p) {
                            min_p = pieges[pos * k + g];
                            alt_c = g;
                        }
                    }
                    if (alt_c != cp) {
                        int d_alt = schur_conf_for(M, R, N, pos, alt_c, weak) - schur_conf_for(M, R, N, pos, cp, weak);
                        bs_clr(M[cp], pos); bs_clr(R[cp], N - pos);
                        bs_set(M[alt_c], pos); bs_set(R[alt_c], N - pos);
                        col[pos] = alt_c;
                        cur_E += d_alt;
                    }
                }
            }
        }
        temp *= decay;
    }

    memcpy(col, best_col, (size_t)(N + 1) * sizeof(int));
    return best_E;
}

/* ============================================================================
 * 2. VAN DER WAERDEN W(k_ap, r_col) — C99 natif
 * ============================================================================ */
static int vdw_pos_conf(const int *col, int N, int k_ap, int idx, int color) {
    int cnt = 0;
    for (int pos = 0; pos < k_ap; pos++) {
        int max_l = (pos > 0) ? (idx / pos) : N;
        int max_r = (pos < k_ap - 1) ? ((N - 1 - idx) / (k_ap - 1 - pos)) : N;
        int max_d = max_l < max_r ? max_l : max_r;
        for (int d = 1; d <= max_d; d++) {
            int start = idx - pos * d;
            int ok = 1;
            for (int j = 0; j < k_ap; j++) {
                if (j == pos) continue;
                if (col[start + j * d] != color) { ok = 0; break; }
            }
            cnt += ok;
        }
    }
    return cnt;
}

static int vdw_total_conf(const int *col, int N, int k_ap) {
    int cnt = 0;
    int max_d = (N - 1) / (k_ap - 1);
    for (int d = 1; d <= max_d; d++) {
        int lim = N - (k_ap - 1) * d;
        for (int a = 0; a < lim; a++) {
            int c = col[a];
            int ok = 1;
            for (int j = 1; j < k_ap; j++) {
                if (col[a + j * d] != c) { ok = 0; break; }
            }
            cnt += ok;
        }
    }
    return cnt;
}

EXPORT int c_vdw_sa(int *col, int N, int k_ap, int r_col, int iters, uint64_t seed) {
    int cur_E = vdw_total_conf(col, N, k_ap);
    int best_E = cur_E;
    int *best_col = (int *)malloc((size_t)N * sizeof(int));
    memcpy(best_col, col, (size_t)N * sizeof(int));

    uint64_t rs = seed ? seed : 987654321ULL;
    double temp = 0.65;
    double decay = pow(0.04 / 0.65, 1.0 / (double)(iters > 1 ? iters : 1));

    for (int it = 0; it < iters; it++) {
        if (cur_E == 0) break;
        int idx = (int)(rng_next(&rs) % (uint64_t)N);
        int oc = col[idx];
        int c_old = vdw_pos_conf(col, N, k_ap, idx, oc);
        if (c_old == 0 && (rng_next(&rs) & 7) != 0) { temp *= decay; continue; }
        int best_c = oc, best_d = 1000000000;
        for (int g = 0; g < r_col; g++) {
            if (g == oc) continue;
            int d = vdw_pos_conf(col, N, k_ap, idx, g) - c_old;
            if (d < best_d || (d == best_d && (rng_next(&rs) & 1))) { best_d = d; best_c = g; }
        }
        if (best_d <= 0 || rng_double(&rs) < exp(-(double)best_d / temp)) {
            col[idx] = best_c;
            cur_E += best_d;
            if (cur_E < best_E) {
                best_E = cur_E;
                memcpy(best_col, col, (size_t)N * sizeof(int));
            }
        }
        temp *= decay;
    }
    memcpy(col, best_col, (size_t)N * sizeof(int));
    free(best_col);
    return best_E;
}

/* ============================================================================
 * 3. RAMSEY 4-COULEURS R(3,3,3,3) — Bitmasks uint64_t + POPCNT 1-cycle!
 * ============================================================================ */
EXPORT int c_ramsey_3333_sa(int *edges, int N, int k, int iters, uint64_t seed) {
    uint64_t masks[6][64];
    memset(masks, 0, sizeof(masks));
    for (int i = 0; i < N; i++) {
        for (int j = i + 1; j < N; j++) {
            int c = edges[i * N + j];
            masks[c][i] |= (1ULL << j);
            masks[c][j] |= (1ULL << i);
        }
    }
    int cur_E = 0;
    for (int c = 0; c < k; c++) {
        for (int i = 0; i < N; i++) {
            uint64_t m = masks[c][i] & ~((1ULL << (i + 1)) - 1ULL);
            while (m) {
                int j = __builtin_ctzll(m);
                m &= m - 1;
                cur_E += popcnt64(m & masks[c][j]);
            }
        }
    }
    int best_E = cur_E;
    int *best_e = (int *)malloc((size_t)(N * N) * sizeof(int));
    memcpy(best_e, edges, (size_t)(N * N) * sizeof(int));

    uint64_t rs = seed ? seed : 555555555ULL;
    double temp = 0.70;
    double decay = pow(0.04 / 0.70, 1.0 / (double)(iters > 1 ? iters : 1));

    for (int it = 0; it < iters; it++) {
        if (cur_E == 0) break;
        int u = (int)(rng_next(&rs) % (uint64_t)N);
        int v = (int)(rng_next(&rs) % (uint64_t)(N - 1));
        if (v >= u) v++;
        int oc = edges[u * N + v];
        int c_old = popcnt64(masks[oc][u] & masks[oc][v]);
        if (c_old == 0 && (rng_next(&rs) & 7) != 0) { temp *= decay; continue; }
        int best_c = oc, best_d = 1000000000;
        for (int g = 0; g < k; g++) {
            if (g == oc) continue;
            int d = popcnt64(masks[g][u] & masks[g][v]) - c_old;
            if (d < best_d || (d == best_d && (rng_next(&rs) & 1))) { best_d = d; best_c = g; }
        }
        if (best_d <= 0 || rng_double(&rs) < exp(-(double)best_d / temp)) {
            masks[oc][u] ^= (1ULL << v); masks[oc][v] ^= (1ULL << u);
            masks[best_c][u] ^= (1ULL << v); masks[best_c][v] ^= (1ULL << u);
            edges[u * N + v] = edges[v * N + u] = best_c;
            cur_E += best_d;
            if (cur_E < best_E) {
                best_E = cur_E;
                memcpy(best_e, edges, (size_t)(N * N) * sizeof(int));
            }
        }
        temp *= decay;
    }
    memcpy(edges, best_e, (size_t)(N * N) * sizeof(int));
    free(best_e);
    return best_E;
}

/* ============================================================================
 * 4. RAMSEY 2-COULEURS R(4,6) & R(5,5) — Comptage Bitmask C99 + POPCNT!
 * ============================================================================ */
static int count_k4_c(const uint64_t *adj, int n) {
    int tot = 0;
    for (int i = 0; i < n; i++) {
        uint64_t m1 = adj[i] & ~((1ULL << (i + 1)) - 1ULL);
        while (m1) {
            int j = __builtin_ctzll(m1); m1 &= m1 - 1;
            uint64_t m2 = m1 & adj[j];
            while (m2) {
                int u = __builtin_ctzll(m2); m2 &= m2 - 1;
                tot += popcnt64(m2 & adj[u]);
            }
        }
    }
    return tot;
}

static int count_k5_c(const uint64_t *adj, int n) {
    int tot = 0;
    for (int a = 0; a < n; a++) {
        uint64_t m1 = adj[a] & ~((1ULL << (a + 1)) - 1ULL);
        while (m1) {
            int b = __builtin_ctzll(m1); m1 &= m1 - 1;
            uint64_t m2 = m1 & adj[b];
            while (m2) {
                int c = __builtin_ctzll(m2); m2 &= m2 - 1;
                uint64_t m3 = m2 & adj[c];
                while (m3) {
                    int d = __builtin_ctzll(m3); m3 &= m3 - 1;
                    tot += popcnt64(m3 & adj[d]);
                }
            }
        }
    }
    return tot;
}

static int count_k6_c(const uint64_t *adj, int n) {
    int tot = 0;
    for (int a = 0; a < n; a++) {
        uint64_t m1 = adj[a] & ~((1ULL << (a + 1)) - 1ULL);
        if (popcnt64(m1) < 5) continue;
        while (m1) {
            int b = __builtin_ctzll(m1); m1 &= m1 - 1;
            uint64_t m2 = m1 & adj[b];
            if (popcnt64(m2) < 4) continue;
            while (m2) {
                int c = __builtin_ctzll(m2); m2 &= m2 - 1;
                uint64_t m3 = m2 & adj[c];
                if (popcnt64(m3) < 3) continue;
                while (m3) {
                    int d = __builtin_ctzll(m3); m3 &= m3 - 1;
                    uint64_t m4 = m3 & adj[d];
                    if (popcnt64(m4) < 2) continue;
                    while (m4) {
                        int e = __builtin_ctzll(m4); m4 &= m4 - 1;
                        tot += popcnt64(m4 & adj[e]);
                    }
                }
            }
        }
    }
    return tot;
}

static int ramsey_2col_energy(const uint64_t *adj, int n, int s, int t) {
    uint64_t full = (n == 64) ? ~0ULL : ((1ULL << n) - 1ULL);
    uint64_t comp[64];
    for (int i = 0; i < n; i++) comp[i] = (~adj[i]) & full & ~(1ULL << i);
    int e1 = (s == 4) ? count_k4_c(adj, n) : count_k5_c(adj, n);
    int e2 = (t == 6) ? count_k6_c(comp, n) : count_k5_c(comp, n);
    return e1 + e2;
}

EXPORT int c_ramsey_2col_sa(uint64_t *adj, int N, int s, int t, int iters, uint64_t seed) {
    int cur_E = ramsey_2col_energy(adj, N, s, t);
    int best_E = cur_E;
    uint64_t best_adj[64];
    memcpy(best_adj, adj, (size_t)N * sizeof(uint64_t));

    uint64_t rs = seed ? seed : 7777777ULL;
    double temp = 1.5;
    double decay = pow(0.06 / 1.5, 1.0 / (double)(iters > 1 ? iters : 1));

    for (int it = 0; it < iters; it++) {
        if (cur_E == 0) break;
        int u = (int)(rng_next(&rs) % (uint64_t)N);
        int v = (int)(rng_next(&rs) % (uint64_t)(N - 1));
        if (v >= u) v++;
        adj[u] ^= (1ULL << v);
        adj[v] ^= (1ULL << u);
        int new_E = ramsey_2col_energy(adj, N, s, t);
        int d = new_E - cur_E;
        if (d <= 0 || rng_double(&rs) < exp(-(double)d / temp)) {
            cur_E = new_E;
            if (cur_E < best_E) {
                best_E = cur_E;
                memcpy(best_adj, adj, (size_t)N * sizeof(uint64_t));
            }
        } else {
            adj[u] ^= (1ULL << v);
            adj[v] ^= (1ULL << u);
        }
        temp *= decay;
    }
    memcpy(adj, best_adj, (size_t)N * sizeof(uint64_t));
    return best_E;
}

/* ============================================================================
 * 5. 3-MOLS(10) — C99 natif
 * ============================================================================ */
static int mols10_energy_c(const int *sq) {
    int e = 0;
    for (int m = 0; m < 3; m++) {
        const int *L = sq + m * 100;
        for (int c = 0; c < 10; c++) {
            unsigned int seen = 0;
            for (int r = 0; r < 10; r++) seen |= (1U << L[r * 10 + c]);
            e += 10 - __builtin_popcount(seen);
        }
    }
    const int pairs_idx[3][2] = {{0, 1}, {0, 2}, {1, 2}};
    for (int p = 0; p < 3; p++) {
        const int *A = sq + pairs_idx[p][0] * 100;
        const int *B = sq + pairs_idx[p][1] * 100;
        uint8_t seen[100];
        memset(seen, 0, 100);
        int uniq = 0;
        for (int i = 0; i < 100; i++) {
            int code = A[i] * 10 + B[i];
            if (!seen[code]) { seen[code] = 1; uniq++; }
        }
        e += 100 - uniq;
    }
    return e;
}

EXPORT int c_mols10_sa(int *sq, int iters, uint64_t seed) {
    int cur_E = mols10_energy_c(sq);
    int best_E = cur_E;
    int best_sq[300];
    memcpy(best_sq, sq, 300 * sizeof(int));

    uint64_t rs = seed ? seed : 31415926ULL;
    double temp = 0.90;
    double decay = pow(0.05 / 0.90, 1.0 / (double)(iters > 1 ? iters : 1));

    for (int it = 0; it < iters; it++) {
        if (cur_E == 0) break;
        int m = (int)(rng_next(&rs) % 3ULL);
        int r = (int)(rng_next(&rs) % 10ULL);
        int c1 = (int)(rng_next(&rs) % 10ULL);
        int c2 = (int)(rng_next(&rs) % 9ULL);
        if (c2 >= c1) c2++;
        int i1 = m * 100 + r * 10 + c1;
        int i2 = m * 100 + r * 10 + c2;
        int tmp = sq[i1]; sq[i1] = sq[i2]; sq[i2] = tmp;
        int new_E = mols10_energy_c(sq);
        int d = new_E - cur_E;
        if (d <= 0 || rng_double(&rs) < exp(-(double)d / temp)) {
            cur_E = new_E;
            if (cur_E < best_E) {
                best_E = cur_E;
                memcpy(best_sq, sq, 300 * sizeof(int));
            }
        } else {
            tmp = sq[i1]; sq[i1] = sq[i2]; sq[i2] = tmp;
        }
        temp *= decay;
    }
    memcpy(sq, best_sq, 300 * sizeof(int));
    return best_E;
}

/* ============================================================================
 * 6. ISING SPIN-GLASS LxL — C99 natif
 * ============================================================================ */
EXPORT int c_ising_sa(int *spins, const int *J_h, const int *J_v, int L, int iters, uint64_t seed) {
    int N = L * L;
    int cur_E = 0;
    for (int r = 0; r < L; r++) {
        for (int c = 0; c < L; c++) {
            int i = r * L + c;
            int ir = r * L + ((c + 1) % L);
            int idn = ((r + 1) % L) * L + c;
            cur_E -= J_h[i] * spins[i] * spins[ir] + J_v[i] * spins[i] * spins[idn];
        }
    }
    int best_E = cur_E;
    int *best_sp = (int *)malloc((size_t)N * sizeof(int));
    memcpy(best_sp, spins, (size_t)N * sizeof(int));

    uint64_t rs = seed ? seed : 27182818ULL;
    double temp = 2.2;
    double decay = pow(0.05 / 2.2, 1.0 / (double)(iters > 1 ? iters : 1));

    for (int it = 0; it < iters; it++) {
        int i = (int)(rng_next(&rs) % (uint64_t)N);
        int r = i / L, c = i % L;
        int il = r * L + ((c + L - 1) % L);
        int ir = r * L + ((c + 1) % L);
        int iu = ((r + L - 1) % L) * L + c;
        int idn = ((r + 1) % L) * L + c;
        int h_loc = J_h[i] * spins[ir] + J_h[il] * spins[il] + J_v[i] * spins[idn] + J_v[iu] * spins[iu];
        int dE = 2 * spins[i] * h_loc;
        if (dE <= 0 || rng_double(&rs) < exp(-(double)dE / temp)) {
            spins[i] = -spins[i];
            cur_E += dE;
            if (cur_E < best_E) {
                best_E = cur_E;
                memcpy(best_sp, spins, (size_t)N * sizeof(int));
            }
        }
        temp *= decay;
    }
    memcpy(spins, best_sp, (size_t)N * sizeof(int));
    free(best_sp);
    return best_E;
}

/* ============================================================================
 * 7. PROBLEME DES 99 SOMMETS DE CONWAY — SRG(99, 14, 1, 2) (Prix 1 000 $, 1971)
 *    Bitmasks 128-bit (lo: 0..63, hi: 64..98) + POPCNT materiel 1 cycle!
 *    Energie exacte = somme |deg(i)-14| + somme_{i<j} |communs(i,j) - cible|
 *    ou cible = 1 si (i,j) est une arete, 2 sinon. E == 0 <=> CONWAY 99 RESOLU!
 * ============================================================================ */
static inline int conway_bit(const uint64_t *lo, const uint64_t *hi, int u, int v) {
    return (v < 64) ? (int)((lo[u] >> v) & 1ULL) : (int)((hi[u] >> (v - 64)) & 1ULL);
}

static inline void conway_flip(uint64_t *lo, uint64_t *hi, int u, int v) {
    if (v < 64) lo[u] ^= (1ULL << v); else hi[u] ^= (1ULL << (v - 64));
    if (u < 64) lo[v] ^= (1ULL << u); else hi[v] ^= (1ULL << (u - 64));
}

static int conway99_energy(const uint64_t *lo, const uint64_t *hi) {
    int e = 0;
    for (int i = 0; i < 99; i++) {
        int deg = popcnt64(lo[i]) + popcnt64(hi[i]);
        int dd = deg - 14;
        e += (dd < 0 ? -dd : dd) * 4;
    }
    for (int i = 0; i < 99; i++) {
        uint64_t li = lo[i], hi_i = hi[i];
        for (int j = i + 1; j < 99; j++) {
            int cn = popcnt64(li & lo[j]) + popcnt64(hi_i & hi[j]);
            int adj = (j < 64) ? (int)((li >> j) & 1ULL) : (int)((hi_i >> (j - 64)) & 1ULL);
            int target = adj ? 1 : 2;
            int diff = cn - target;
            e += (diff < 0 ? -diff : diff);
        }
    }
    return e;
}

EXPORT int c_conway99_sa(uint64_t *lo, uint64_t *hi, int iters, uint64_t seed) {
    int cur_E = conway99_energy(lo, hi);
    int best_E = cur_E;
    uint64_t best_lo[99], best_hi[99];
    memcpy(best_lo, lo, 99 * sizeof(uint64_t));
    memcpy(best_hi, hi, 99 * sizeof(uint64_t));

    uint64_t rs = seed ? seed : 19710099ULL;
    double temp = 4.0;
    double decay = pow(0.15 / 4.0, 1.0 / (double)(iters > 1 ? iters : 1));

    for (int it = 0; it < iters; it++) {
        if (cur_E == 0) break;
        int u = (int)(rng_next(&rs) % 99ULL);
        int v = (int)(rng_next(&rs) % 98ULL);
        if (v >= u) v++;

        /* Delta d'energie incremental rapide en O(99) au lieu de O(99^2) ! */
        int old_adj = conway_bit(lo, hi, u, v);
        int du_old = popcnt64(lo[u]) + popcnt64(hi[u]);
        int dv_old = popcnt64(lo[v]) + popcnt64(hi[v]);
        int du_new = du_old + (old_adj ? -1 : 1);
        int dv_new = dv_old + (old_adj ? -1 : 1);

        int delta = (abs(du_new - 14) - abs(du_old - 14)) * 4
                  + (abs(dv_new - 14) - abs(dv_old - 14)) * 4;

        /* Paire (u, v) elle-meme : cible change entre 1 et 2 */
        int cn_uv = popcnt64(lo[u] & lo[v]) + popcnt64(hi[u] & hi[v]);
        delta += abs(cn_uv - (old_adj ? 2 : 1)) - abs(cn_uv - (old_adj ? 1 : 2));

        /* Paires (u, w) pour w voisin de v (sauf u, v) et (v, w) pour w voisin de u */
        int d_cn = old_adj ? -1 : 1;
        uint64_t lv = lo[v], hv = hi[v], lu = lo[u], hu = hi[u];
        for (int w = 0; w < 99; w++) {
            if (w == u || w == v) continue;
            int wv = (w < 64) ? (int)((lv >> w) & 1ULL) : (int)((hv >> (w - 64)) & 1ULL);
            int wu = (w < 64) ? (int)((lu >> w) & 1ULL) : (int)((hu >> (w - 64)) & 1ULL);
            if (wv) {
                int cn_uw = popcnt64(lu & lo[w]) + popcnt64(hu & hi[w]);
                int t_uw = wu ? 1 : 2;
                delta += abs(cn_uw + d_cn - t_uw) - abs(cn_uw - t_uw);
            }
            if (wu) {
                int cn_vw = popcnt64(lv & lo[w]) + popcnt64(hv & hi[w]);
                int t_vw = wv ? 1 : 2;
                delta += abs(cn_vw + d_cn - t_vw) - abs(cn_vw - t_vw);
            }
        }

        if (delta <= 0 || rng_double(&rs) < exp(-(double)delta / temp)) {
            conway_flip(lo, hi, u, v);
            cur_E += delta;
            if (cur_E < best_E) {
                best_E = cur_E;
                memcpy(best_lo, lo, 99 * sizeof(uint64_t));
                memcpy(best_hi, hi, 99 * sizeof(uint64_t));
            }
        }
        temp *= decay;
    }

    memcpy(lo, best_lo, 99 * sizeof(uint64_t));
    memcpy(hi, best_hi, 99 * sizeof(uint64_t));
    return conway99_energy(lo, hi);
}

/* ============================================================================
 * 8. L'ONDE DU ZERO (Vide & Tout — Ideation Christian Duguay, C99 natif!)
 *    Couleur -1 = le ZERO : absorbe les conflits (Vide) puis sert de sas
 *    universel de transit par cascades d'ejection (Tout) sur surface E == 0!
 *    Retourne |ZERO| minimal atteint (0 <=> SOLUTION EXACTE E == 0 TROUVEE!).
 * ============================================================================ */
static int onde_collect_victims(
    const uint64_t M[][SCHUR_WORDS], const uint64_t R[][SCHUR_WORDS],
    int N, int x, int g, int weak, uint64_t *rs, int *out_victims, int max_v
) {
    const uint64_t *mg = M[g];
    const uint64_t *rg = R[g];
    int nwords = (N >> 6) + 1;
    uint8_t marked[SCHUR_MAXN + 2];
    memset(marked, 0, (size_t)(N + 1));
    int nv = 0;

    /* 0) Si !weak : verifier 2*x et x/2 (si pair) — victimes forcees uniques! */
    if (!weak) {
        if (2 * x <= N && bs_get(mg, 2 * x)) {
            marked[2 * x] = 1;
            if (nv < max_v) out_victims[nv++] = 2 * x;
        }
        if ((x & 1) == 0 && bs_get(mg, x >> 1)) {
            int h = x >> 1;
            if (!marked[h]) {
                marked[h] = 1;
                if (nv < max_v) out_victims[nv++] = h;
            }
        }
    }

    /* 1) Paires u + v = x (u < v) */
    int sh = N - x;
    int wsh = sh >> 6;
    int bsh = sh & 63;
    for (int w = 0; w < nwords; w++) {
        uint64_t mw = mg[w];
        if (!mw) continue;
        uint64_t rw = 0;
        int rw_idx = w + wsh;
        if (rw_idx < SCHUR_WORDS) {
            rw = rg[rw_idx] >> bsh;
            if (bsh > 0 && rw_idx + 1 < SCHUR_WORDS) rw |= rg[rw_idx + 1] << (64 - bsh);
        }
        uint64_t hits = mw & rw;
        while (hits) {
            int bit = __builtin_ctzll(hits);
            hits &= hits - 1;
            int u = (w << 6) + bit;
            int v = x - u;
            if (u >= 1 && v > u) {
                if (!marked[u] && !marked[v]) {
                    int vic = (rng_next(rs) & 1) ? u : v;
                    marked[vic] = 1;
                    if (nv < max_v) out_victims[nv++] = vic;
                    else return max_v + 1;
                }
            }
        }
    }

    /* 2) Paires u + x = v (v = u + x <= N, u != x si weak) */
    int xw = x >> 6;
    int xb = x & 63;
    for (int w = 0; w < nwords; w++) {
        uint64_t uw = mg[w];
        if (!uw) continue;
        uint64_t vw = 0;
        int vw_idx = w + xw;
        if (vw_idx < SCHUR_WORDS) {
            vw = mg[vw_idx] >> xb;
            if (xb > 0 && vw_idx + 1 < SCHUR_WORDS) vw |= mg[vw_idx + 1] << (64 - xb);
        }
        uint64_t hits = uw & vw;
        while (hits) {
            int bit = __builtin_ctzll(hits);
            hits &= hits - 1;
            int u = (w << 6) + bit;
            int v = u + x;
            if (u >= 1 && v <= N && (!weak || u != x)) {
                if (!marked[u] && !marked[v]) {
                    int vic = (rng_next(rs) & 1) ? u : v;
                    marked[vic] = 1;
                    if (nv < max_v) out_victims[nv++] = vic;
                    else return max_v + 1;
                }
            }
        }
    }
    return nv;
}

EXPORT int c_schur_onde_zero(int *col, int N, int k, int steps, uint64_t seed, int weak, int max_z) {
    if (N > SCHUR_MAXN || k > 8) return -1;
    if (max_z < 20) max_z = 20;
    if (max_z > N) max_z = N;
    uint64_t rs = seed ? seed : 2026121500ULL;

    int loc[SCHUR_MAXN + 2];
    memcpy(loc, col, (size_t)(N + 1) * sizeof(int));

    int zero_pool[SCHUR_MAXN + 2];
    int zlen = 0;

    /* 1) Absorber dans ZERO (-1) les entiers en conflit jusqu'a E == 0 exact sur le reste */
    for (int a = 1; a <= N; a++) {
        int ca = loc[a];
        if (ca < 0) continue;
        int b_start = weak ? (a + 1) : a;
        for (int b = b_start; a + b <= N; b++) {
            if (loc[b] == ca && loc[a + b] == ca) {
                int r3 = (int)(rng_next(&rs) % 3ULL);
                int pick = (r3 == 0) ? a : ((r3 == 1) ? b : (a + b));
                loc[pick] = -1;
                zero_pool[zlen++] = pick;
                if (pick == a) break;
            }
        }
    }

    uint64_t M[8][SCHUR_WORDS];
    uint64_t R[8][SCHUR_WORDS];
    memset(M, 0, sizeof(M));
    memset(R, 0, sizeof(R));
    for (int x = 1; x <= N; x++) {
        int g = loc[x];
        if (g >= 0) { bs_set(M[g], x); bs_set(R[g], N - x); }
    }

    int best_z = zlen;
    int best_loc[SCHUR_MAXN + 2];
    memcpy(best_loc, loc, (size_t)(N + 1) * sizeof(int));

    int tabu[(SCHUR_MAXN + 2) * 8];
    memset(tabu, 0, sizeof(tabu));

    int cur_v[160], best_v[160];

    for (int step = 1; step <= steps; step++) {
        if (zlen == 0) break;

        int pidx = (int)(rng_next(&rs) % (uint64_t)zlen);
        int x = zero_pool[pidx];
        zero_pool[pidx] = zero_pool[--zlen];

        int best_g = -1;
        int best_nv = 999999;

        for (int g = 0; g < k; g++) {
            if (tabu[x * k + g] > step && (rng_next(&rs) & 7) != 0) continue;
            int nv = onde_collect_victims(M, R, N, x, g, weak, &rs, cur_v, 150);
            if (nv < best_nv || (nv == best_nv && (rng_next(&rs) & 1))) {
                best_nv = nv;
                best_g = g;
                if (nv <= 150) memcpy(best_v, cur_v, (size_t)nv * sizeof(int));
            }
        }
        if (best_g < 0 || best_nv > 150) {
            /* Tous tabous ou trop de victimes -> prendre la meilleure sans filtre tabou */
            best_nv = 999999;
            for (int g = 0; g < k; g++) {
                int nv = onde_collect_victims(M, R, N, x, g, weak, &rs, cur_v, 150);
                if (nv < best_nv) {
                    best_nv = nv;
                    best_g = g;
                    if (nv <= 150) memcpy(best_v, cur_v, (size_t)nv * sizeof(int));
                }
            }
        }

        if (best_g < 0 || best_nv > 150) {
            /* Re-mettre x dans ZERO et sauter */
            zero_pool[zlen++] = x;
            continue;
        }

        /* Ejecter les victimes dans ZERO + marquer tabou TH118 */
        for (int i = 0; i < best_nv; i++) {
            int v = best_v[i];
            int vg = loc[v];
            if (vg >= 0) {
                bs_clr(M[vg], v); bs_clr(R[vg], N - v);
                loc[v] = -1;
                zero_pool[zlen++] = v;
                tabu[v * k + vg] = step + 20 + (int)(rng_next(&rs) % 60ULL);
            }
        }

        /* Placer x en best_g (0 conflit garanti!) */
        loc[x] = best_g;
        bs_set(M[best_g], x); bs_set(R[best_g], N - x);

        if (zlen < best_z) {
            best_z = zlen;
            memcpy(best_loc, loc, (size_t)(N + 1) * sizeof(int));
            if (best_z == 0) break;
        }

        /* Retro-navigation seulement si |ZERO| depasse max_z (echelonne 30..320 sur les 6 coeurs!) */
        if (zlen > max_z) {
            memcpy(loc, best_loc, (size_t)(N + 1) * sizeof(int));
            memset(M, 0, sizeof(M));
            memset(R, 0, sizeof(R));
            zlen = 0;
            for (int i = 1; i <= N; i++) {
                if (loc[i] >= 0) { bs_set(M[loc[i]], i); bs_set(R[loc[i]], N - i); }
                else zero_pool[zlen++] = i;
            }
        }
    }

    if (best_z == 0) {
        memcpy(col, best_loc, (size_t)(N + 1) * sizeof(int));
    }
    return best_z;
}
