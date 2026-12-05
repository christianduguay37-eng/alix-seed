/*
 * ==============================================================================
 *  CARTOUCHE #4 — MOTEUR D'ALIGNEMENT PROPOSITIONNEL SVO EN C99 PUR (0 TOKEN)
 * ==============================================================================
 *  Parallèle C99 à l'attention croisée (Cross-Attention) d'un encodeur NLI :
 *    Au lieu de compter un sac de mots, on vérifie dans chaque phrase-preuve :
 *      1. Si le choix C occupe le RÔLE syntaxique (Sujet ou Objet) du prédicat
 *         demandé par Q (proximité token fine + fenêtre SVO).
 *      2. Si la phrase est une DÉFINITION directe de C ("C is/are ...", "... called C").
 *      3. Si la POLARITÉ DIRECTIONNELLE concorde (increase/higher/more vs decrease/lower/less).
 *      4. Si une NÉGATION locale sépare C du prédicat de Q.
 * ==============================================================================
 */
#include <ctype.h>
#include <math.h>
#include <stdlib.h>
#include <string.h>

#include "alix_kernel.h"

#define MAX_TOKS 96
#define MAX_WORD 40

typedef struct {
    char words[MAX_TOKS][MAX_WORD];
    int  count;
} TokSeq;

static int is_stop_en(const char *w) {
    static const char *stops[] = {
        "the","and","for","that","with","from","this","are","was","were","have","has",
        "had","been","which","what","when","where","who","how","why","into","onto",
        "about","between","during","after","before","above","below","under","over",
        "they","them","their","there","these","those","then","than","such","each",
        "some","many","most","more","very","also","only","just","can","will","would",
        "could","should","may","might","must","does","did","done","being","its",
        "one","two","all","any","both","other","same","different","following","statement",
        "best","describes","true","false","correct","incorrect","following","example",
        NULL
    };
    if (strlen(w) < 3) return 1;
    for (int i = 0; stops[i]; i++) {
        if (strcmp(w, stops[i]) == 0) return 1;
    }
    return 0;
}

static int is_neg_word(const char *w) {
    static const char *negs[] = {
        "not","never","neither","nor","cannot","without","unlike","except",
        "lacks","lack","inhibits","inhibit","prevents","prevent","blocks","block",
        "stops","stop","fails","fail","unable","absent","none",
        NULL
    };
    if (strcmp(w, "no") == 0) return 1;
    for (int i = 0; negs[i]; i++) {
        if (strcmp(w, negs[i]) == 0) return 1;
    }
    return 0;
}

static int dir_polarity(const char *w) {
    static const char *up[] = {
        "increase","increases","increased","increasing","higher","high","rise","rises",
        "rising","greater","grow","grows","growth","expand","expands","accelerate",
        "accelerates","gain","gains","more","faster","stronger","warmer","hotter",
        "positively","positive","activate","activates","stimulate","stimulates","produce",
        "produces","synthesizes","synthesize","release","releases","raises","raise",
        NULL
    };
    static const char *dn[] = {
        "decrease","decreases","decreased","decreasing","lower","low","drop","drops",
        "dropping","smaller","shrink","shrinks","contract","contracts","slow","slows",
        "lose","loses","loss","less","slower","weaker","cooler","colder","reduce",
        "reduces","reduced","negatively","negative","inhibit","inhibits","suppress",
        "suppresses","destroy","destroys","absorb","absorbs","consume","consumes",
        NULL
    };
    for (int i = 0; up[i]; i++) if (strcmp(w, up[i]) == 0) return +1;
    for (int i = 0; dn[i]; i++) if (strcmp(w, dn[i]) == 0) return -1;
    return 0;
}

static int is_def_copula(const char *w) {
    return (strcmp(w, "is") == 0 || strcmp(w, "are") == 0 ||
            strcmp(w, "was") == 0 || strcmp(w, "were") == 0 ||
            strcmp(w, "means") == 0 || strcmp(w, "refers") == 0 ||
            strcmp(w, "called") == 0 || strcmp(w, "known") == 0 ||
            strcmp(w, "defined") == 0);
}

static int is_sci_verb(const char *w) {
    size_t l = strlen(w);
    if (l < 4) return 0;
    static const char *verbs[] = {
        "produce","produces","produced","convert","converts","converted","use","uses",
        "used","cause","causes","caused","create","creates","form","forms","formed",
        "make","makes","made","store","stores","stored","carry","carries","carried",
        "transport","transports","break","breaks","digest","digests","control","controls",
        "regulate","regulates","protect","protects","contain","contains","consist",
        "consists","require","requires","need","needs","release","releases","absorb",
        "absorbs","divide","divides","replicate","replicates","transcribe","transcribes",
        "translate","translates","catalyze","catalyzes","bind","binds","pump","pumps",
        "filter","filters","allow","allows","enable","enables","prevent","prevents",
        "inhibit","inhibits","increase","increases","decrease","decreases","reduce",
        "reduces","oxidize","oxidizes","dissolve","dissolves","emit","emits","reflect",
        "reflects","refract","refracts","attract","attracts","repel","repels",
        NULL
    };
    for (int i = 0; verbs[i]; i++) if (strcmp(w, verbs[i]) == 0) return 1;
    return 0;
}

/* Stemming ultra-léger en C99 (pluriels / -ing / -ed pour matcher chloroplast/chloroplasts, convert/converts) */
static int tok_match(const char *a, const char *b) {
    if (strcmp(a, b) == 0) return 1;
    size_t la = strlen(a), lb = strlen(b);
    if (la < 4 || lb < 4) return 0;
    size_t m = la < lb ? la : lb;
    if (m >= 5 && strncmp(a, b, m) == 0 && (int)abs((int)la - (int)lb) <= 3) {
        return 1;
    }
    return 0;
}

static void tokenize_seq(const char *txt, TokSeq *out) {
    out->count = 0;
    if (!txt) return;
    const unsigned char *p = (const unsigned char *)txt;
    while (*p && out->count < MAX_TOKS) {
        while (*p && !isalnum(*p)) p++;
        if (!*p) break;
        int len = 0;
        while (*p && (isalnum(*p) || *p == '_' || *p == '-') && len + 1 < MAX_WORD) {
            out->words[out->count][len++] = (char)tolower(*p);
            p++;
        }
        while (*p && (isalnum(*p) || *p == '_' || *p == '-')) p++;
        out->words[out->count][len] = '\0';
        if (len >= 2) out->count++;
    }
}

ALIX_API int alix_engine_propositional_qcm(
    const char     *q_text,
    const char    **q_terms,
    int             n_q,
    int             n_choices,
    const char    **choice_texts,
    const char    **evidence_sents,
    int             n_sents,
    AlixPropScoreC *out_scores
) {
    if (!out_scores || n_choices <= 0) return -1;
    memset(out_scores, 0, (size_t)n_choices * sizeof(AlixPropScoreC));
    if (!q_text || !choice_texts || !evidence_sents || n_sents <= 0) return 0;

    if (n_choices > 16) n_choices = 16;
    if (n_sents > 64)   n_sents   = 64;
    if (n_q > 10)       n_q       = 10;

    TokSeq q_seq;
    tokenize_seq(q_text, &q_seq);

    /* Extraire les verbes/prédicats de Q et la polarité directionnelle de Q */
    char q_verbs[8][MAX_WORD];
    int  n_qverbs = 0;
    int  q_dir = 0;
    for (int i = 0; i < q_seq.count; i++) {
        int d = dir_polarity(q_seq.words[i]);
        if (d != 0 && q_dir == 0) q_dir = d;
        if (is_sci_verb(q_seq.words[i]) && n_qverbs < 8) {
            strcpy(q_verbs[n_qverbs++], q_seq.words[i]);
        }
    }

    /* Pré-tokeniser les phrases-preuves */
    TokSeq *s_seqs = (TokSeq *)malloc((size_t)n_sents * sizeof(TokSeq));
    if (!s_seqs) return -2;
    for (int s = 0; s < n_sents; s++) {
        tokenize_seq(evidence_sents[s], &s_seqs[s]);
    }

    /* Pré-tokeniser les choix et repérer les mots discriminants (absents des autres choix) */
    TokSeq c_seqs[16];
    int    c_dir[16];
    for (int c = 0; c < n_choices; c++) {
        tokenize_seq(choice_texts[c], &c_seqs[c]);
        c_dir[c] = 0;
        for (int i = 0; i < c_seqs[c].count; i++) {
            int d = dir_polarity(c_seqs[c].words[i]);
            if (d != 0 && c_dir[c] == 0) c_dir[c] = d;
        }
    }

    float raw_totals[16];
    for (int c = 0; c < n_choices; c++) {
        /* Extraire mots-clés discriminants du choix c */
        char c_keys[10][MAX_WORD];
        int  n_ckeys = 0;
        for (int i = 0; i < c_seqs[c].count && n_ckeys < 10; i++) {
            const char *w = c_seqs[c].words[i];
            if (is_stop_en(w)) continue;
            /* Compter dans combien de choix ce mot apparaît */
            int in_others = 0;
            for (int o = 0; o < n_choices; o++) {
                if (o == c) continue;
                for (int j = 0; j < c_seqs[o].count; j++) {
                    if (tok_match(w, c_seqs[o].words[j])) { in_others++; break; }
                }
            }
            if (in_others <= 1) strcpy(c_keys[n_ckeys++], w);
        }
        /* Repli si tous les mots sont partagés */
        if (n_ckeys == 0) {
            for (int i = 0; i < c_seqs[c].count && n_ckeys < 6; i++) {
                if (!is_stop_en(c_seqs[c].words[i])) strcpy(c_keys[n_ckeys++], c_seqs[c].words[i]);
            }
        }
        if (n_ckeys == 0) { raw_totals[c] = 0.0f; continue; }

        float top_s[3] = {0.0f, 0.0f, 0.0f};
        float best_def = 0.0f;
        float sum_pol  = 0.0f;
        int   matched  = 0;

        for (int s = 0; s < n_sents; s++) {
            const TokSeq *sq = &s_seqs[s];
            if (sq->count < 4) continue;

            /* Positions des mots-clés du choix c dans la phrase s */
            int c_pos[16], nc_pos = 0;
            int c_uniq = 0;
            for (int k = 0; k < n_ckeys; k++) {
                int hit_k = 0;
                for (int p = 0; p < sq->count; p++) {
                    if (tok_match(c_keys[k], sq->words[p])) {
                        if (nc_pos < 16) c_pos[nc_pos++] = p;
                        hit_k = 1;
                    }
                }
                if (hit_k) c_uniq++;
            }
            if (nc_pos == 0) continue;

            /* Positions des termes clés de Q + verbes de Q dans la phrase s */
            int q_pos[24], nq_pos = 0;
            int q_uniq = 0;
            for (int k = 0; k < n_q; k++) {
                if (!q_terms[k] || !q_terms[k][0]) continue;
                int hit_q = 0;
                for (int p = 0; p < sq->count; p++) {
                    if (tok_match(q_terms[k], sq->words[p])) {
                        if (nq_pos < 24) q_pos[nq_pos++] = p;
                        hit_q = 1;
                    }
                }
                if (hit_q) q_uniq++;
            }
            int v_pos[8], nv_pos = 0;
            for (int k = 0; k < n_qverbs; k++) {
                for (int p = 0; p < sq->count; p++) {
                    if (tok_match(q_verbs[k], sq->words[p])) {
                        if (nv_pos < 8) v_pos[nv_pos++] = p;
                    }
                }
            }
            if (nq_pos == 0 && nv_pos == 0) continue;
            matched++;

            /* 1. Distance minimale C <-> Q et C <-> Verbe(Q) (alignement SVO fin) */
            int min_cq = 999, best_cp = c_pos[0], best_qp = (nq_pos > 0 ? q_pos[0] : 0);
            for (int a = 0; a < nc_pos; a++) {
                for (int b = 0; b < nq_pos; b++) {
                    int d = abs(c_pos[a] - q_pos[b]);
                    if (d < min_cq) { min_cq = d; best_cp = c_pos[a]; best_qp = q_pos[b]; }
                }
            }
            int min_cv = 999;
            for (int a = 0; a < nc_pos; a++) {
                for (int b = 0; b < nv_pos; b++) {
                    int d = abs(c_pos[a] - v_pos[b]);
                    if (d < min_cv) min_cv = d;
                }
            }

            float prox_q = (min_cq < 999) ? (1.0f / (1.0f + 0.16f * (float)min_cq)) : 0.2f;
            float prox_v = (min_cv <= 6)  ? (0.75f / (1.0f + 0.20f * (float)min_cv)) : 0.0f;

            /* 2. Détection de phrase définitionnelle : "C is/are ... Q" ou "Q ... called/known C" */
            float def_sc = 0.0f;
            if (best_cp <= 4 && best_cp + 1 < sq->count && is_def_copula(sq->words[best_cp + 1]) && q_uniq >= 1) {
                def_sc = 0.65f * (1.0f + 0.25f * (float)q_uniq);
            } else if (best_cp >= 2 && (strcmp(sq->words[best_cp - 1], "called") == 0 ||
                                        strcmp(sq->words[best_cp - 1], "known") == 0 ||
                                        (best_cp >= 3 && strcmp(sq->words[best_cp - 2], "known") == 0))) {
                def_sc = 0.70f;
            }
            if (def_sc > best_def) best_def = def_sc;

            /* 3. Négation locale entre best_cp et best_qp */
            float neg_flip = 1.0f;
            if (min_cq <= 8) {
                int lo = best_cp < best_qp ? best_cp : best_qp;
                int hi = best_cp > best_qp ? best_cp : best_qp;
                int start = lo > 0 ? lo - 1 : 0;
                for (int p = start; p <= hi && p < sq->count; p++) {
                    if (is_neg_word(sq->words[p])) { neg_flip = -0.60f; break; }
                }
            }

            /* 4. Concordance / contradiction de polarité directionnelle (increase vs decrease) */
            float pol_bonus = 0.0f;
            if (c_dir[c] != 0) {
                /* Chercher la polarité dans la phrase près de best_qp */
                int s_dir = 0;
                for (int p = 0; p < sq->count; p++) {
                    if (abs(p - best_qp) <= 7) {
                        int d = dir_polarity(sq->words[p]);
                        if (d != 0) { s_dir = d; break; }
                    }
                }
                if (s_dir != 0) {
                    pol_bonus = (s_dir == c_dir[c]) ? +0.55f : -0.65f;
                    sum_pol += pol_bonus;
                }
            }

            float cov_c = (float)c_uniq / sqrtf((float)n_ckeys);
            float cov_q = 1.0f + 0.35f * (float)(q_uniq > 4 ? 4 : q_uniq);
            float sent_sc = neg_flip * (cov_c * cov_q * (prox_q + prox_v) + def_sc) + pol_bonus;

            if (fabsf(sent_sc) > fabsf(top_s[2])) {
                top_s[2] = sent_sc;
                if (fabsf(top_s[2]) > fabsf(top_s[1])) { float t = top_s[1]; top_s[1] = top_s[2]; top_s[2] = t; }
                if (fabsf(top_s[1]) > fabsf(top_s[0])) { float t = top_s[0]; top_s[0] = top_s[1]; top_s[1] = t; }
            }
        }

        out_scores[c].role_score     = top_s[0] + 0.45f * top_s[1] + 0.20f * top_s[2];
        out_scores[c].def_bonus      = best_def;
        out_scores[c].polarity_delta = tanhf(sum_pol);
        out_scores[c].matched_sents  = matched;
        raw_totals[c] = out_scores[c].role_score + 0.35f * out_scores[c].polarity_delta;
    }

    /* Inhibition latérale inter-choix */
    float mean = 0.0f;
    for (int c = 0; c < n_choices; c++) mean += raw_totals[c];
    mean /= (float)n_choices;

    float max_abs = 0.0f;
    for (int c = 0; c < n_choices; c++) {
        float d = raw_totals[c] - mean;
        if (fabsf(d) > max_abs) max_abs = fabsf(d);
    }
    for (int c = 0; c < n_choices; c++) {
        if (max_abs > 0.05f) {
            out_scores[c].contrasted_score = (raw_totals[c] - mean) / (max_abs + 0.20f);
        } else {
            out_scores[c].contrasted_score = 0.0f;
        }
    }

    free(s_seqs);
    return 0;
}
