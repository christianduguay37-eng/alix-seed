/*
 * ==============================================================================
 *  CARTOUCHE #10 — MOTEUR DE LOIS QUANTITATIVES & SIGNES DE DÉRIVÉES (C99 PUR)
 * ==============================================================================
 *  0 neurone, 0 GPU, 0 token, < 50 µs par requête.
 *  Prouve algébriquement le sens de variation d'un effet y sous un choc sur x :
 *      sgn(Δy) = sgn(∂y/∂x) × sgn(Δx)
 *  et détecte les prémisses physiques/économiques fausses (REFUTE_SIGN).
 * ==============================================================================
 */
#include <ctype.h>
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "alix_kernel.h"
#include "alix_blake2b.h"
#include "alix_vars.h"

typedef struct {
    const char *law_id;
    const char *law_name;
    const char *formula;
    const char *cause_var;
    const char *effect_var;
    const char *ceteris;
    uint8_t     domain_class;
    int8_t      partial_sign;     /* sgn(dy/dx) : +1 ou -1 */
    const char *cause_aliases;    /* séparés par '|' */
    const char *effect_aliases;   /* séparés par '|' */
    const char *context_hints;    /* optionnel (boost de sélection) */
} QuantLawDef;

static const QuantLawDef QUANT_LAWS[] = {
    /* --- THERMODYNAMIQUE & GAZ PARFAITS --- */
    {
        "IDEAL_GAS_PT", "Loi des gaz parfaits (Gay-Lussac / PV = nRT)", "P = nRT / V",
        "temperature", "pressure", "V, n constants (enceinte fermee)",
        AVAR_DOM_PHYS, +1,
        "temperature|temp|heat|chaleur|chauffe|thermal",
        "pressure|pression",
        "gas|gaz|closed|container|ferme|volume|isocho"
    },
    {
        "IDEAL_GAS_PV", "Loi de Boyle-Mariotte (PV = nRT)", "P = nRT / V",
        "volume", "pressure", "T, n constants (isotherme)",
        AVAR_DOM_PHYS, -1,
        "volume|compression|compress|space|espace",
        "pressure|pression",
        "gas|gaz|isotherm|temperature"
    },
    {
        "IDEAL_GAS_VT", "Loi de Charles (PV = nRT)", "V = nRT / P",
        "temperature", "volume", "P, n constants (isobare)",
        AVAR_DOM_PHYS, +1,
        "temperature|temp|heat|chaleur",
        "volume|expansion|expand",
        "gas|gaz|balloon|ballon|isobar"
    },
    /* --- BIOLOGIE / PHOTOSYNTHÈSE --- */
    {
        "PHOTOSYNTH_LIGHT", "Loi de limitation lumineuse (Photosynthese)", "R_growth = f(I_light, CO2, H2O)",
        "light_intensity", "plant_growth", "CO2, eau, T non saturants",
        AVAR_DOM_BIO, +1,
        "sunlight|light|lumiere|shade|ombre|soleil|photons|photosynthes",
        "grow|growth|croissance|matiere organique|glucose|biomass",
        "plant|plante|shade|ombre|sunlight|photosynth|chlorophyll"
    },
    /* --- MÉCANIQUE & GRAVITATION --- */
    {
        "NEWTON_2_FA", "Deuxieme loi de Newton (F = ma)", "a = F / m",
        "force", "acceleration", "masse m constante",
        AVAR_DOM_PHYS, +1,
        "force|thrust|poussee",
        "acceleration|accelerate|accelerates|accelerating|accelere|speed|vitesse",
        "mass|masse|newton|motion|mouvement"
    },
    {
        "NEWTON_2_MA", "Inertie de Newton (a = F / m)", "a = F / m",
        "mass", "acceleration", "force F constante",
        AVAR_DOM_PHYS, -1,
        "mass|masse|heavier|lighter|lourd|leger",
        "acceleration|accelerate|accelerates|accelerating|accelere",
        "force|newton|inertia|inertie|object|objet"
    },
    {
        "GRAVITY_DIST", "Loi universelle de gravitation (distance)", "F = G*m1*m2 / r^2",
        "distance", "gravitational_force", "masses m1, m2 constantes",
        AVAR_DOM_PHYS, -1,
        "distance|radius|farther|eloigne",
        "gravity|gravitational|gravite|attraction",
        "planet|planete|orbit|orbite|mass|masse"
    },
    {
        "GRAVITY_MASS", "Loi universelle de gravitation (masse)", "F = G*m1*m2 / r^2",
        "mass", "gravitational_force", "distance r constante",
        AVAR_DOM_PHYS, +1,
        "mass|masses|masse",
        "gravitational force|gravity|gravitational|gravite",
        "planet|planete|distance|newton|two|masses"
    },
    {
        "ROTATION_DAY", "Periode de rotation planetaire (T = 2pi / omega)", "T_day = 2*pi / omega",
        "rotation_rate", "day_length", "axe de rotation",
        AVAR_DOM_PHYS, -1,
        "rotation|rotates|rotate|spinning|spin rate",
        "days|day|jours|jour|day length",
        "planet|planetary|earth|axis|faster|slower"
    },
    {
        "PRESSURE_AREA", "Pression mecanique (P = F / A)", "P = F / A",
        "surface_area", "pressure", "force F constante",
        AVAR_DOM_PHYS, -1,
        "surface area|contact area|area",
        "pressure|pression",
        "force|weight|poids|snowshoe|heel|knife"
    },
    {
        "DENSITY_VOL", "Masse volumique (rho = m / V)", "rho = m / V",
        "volume", "density", "masse m constante",
        AVAR_DOM_PHYS, -1,
        "volume|expand|compress",
        "density|densite",
        "mass|masse|same|constant|substance"
    },
    {
        "KINETIC_SPEED", "Energie cinetique (Ek = 1/2 m v^2)", "Ek = 1/2 * m * v^2",
        "speed", "kinetic_energy", "masse m constante",
        AVAR_DOM_PHYS, +1,
        "speed|velocity|vitesse",
        "kinetic energy|energie cinetique",
        "mass|motion|moving|object"
    },
    /* --- ÉLECTRICITÉ & OPTIQUE / QUANTIQUE --- */
    {
        "OHM_IR", "Loi d'Ohm (I = V / R)", "I = V / R",
        "resistance", "current", "tension V constante",
        AVAR_DOM_PHYS, -1,
        "resistance|resistor",
        "intensite du courant|current|courant|amperage|intensite",
        "circuit|voltage|tension|ohm|electrique|electrical"
    },
    {
        "OHM_IV", "Loi d'Ohm (I = V / R, tension)", "I = V / R",
        "voltage", "current", "resistance R constante",
        AVAR_DOM_PHYS, +1,
        "voltage|potential difference|emf|tension",
        "intensite du courant|current|courant|amperage",
        "circuit|resistance|resistor|ohm|electrique|electrical"
    },
    {
        "COULOMB_DIST", "Loi de Coulomb (F = k q1 q2 / r^2)", "F = k*q1*q2 / r^2",
        "distance", "electric_force", "charges q1, q2 constantes",
        AVAR_DOM_PHYS, -1,
        "distance|separation|farther",
        "electric force|electrostatic force|coulomb force",
        "charge|charges|electron|proton"
    },
    {
        "RESISTANCE_LEN", "Resistivite d'un conducteur (R = rho L / A)", "R = rho * L / A",
        "length", "resistance", "section A et rho constants",
        AVAR_DOM_PHYS, +1,
        "length|longer|shorter",
        "resistance",
        "wire|conductor|circuit|ohm"
    },
    /* --- CHIMIE QUANTITATIVE --- */
    {
        "REACTION_TEMP", "Loi d'Arrhenius (vitesse de reaction vs T)", "k = A * exp(-Ea / RT)",
        "temperature", "reaction_rate", "concentrations constantes",
        AVAR_DOM_CHEM, +1,
        "temperature|heat|heating|hotter|warmer",
        "reaction rate|rate of reaction|vitesse de reaction",
        "chemical|collision|catalyst|reactant|molecule"
    },
    {
        "SOLUBILITY_GAS_TEMP", "Loi de Henry (solubilite des gaz vs T)", "S_gas = k_H(T) * P",
        "temperature", "gas_solubility", "pression constante",
        AVAR_DOM_CHEM, -1,
        "temperature|warmer|hotter|heating",
        "dissolved oxygen|gas solubility|solubility of a gas|dissolved gas",
        "water|liquid|ocean|lake|fish"
    },
    {
        "PH_HPLUS", "Definition du pH (pH = -log10[H+])", "pH = -log10([H+])",
        "hydrogen_ion_conc", "pH", "solution aqueuse",
        AVAR_DOM_CHEM, -1,
        "hydrogen ion|hydronium|acidity|acid concentration",
        "ph",
        "solution|acid|base|water|molar"
    },
    {
        "PLANCK_EF", "Relation de Planck-Einstein (E = hf)", "E = h * f",
        "frequency", "photon_energy", "constante de Planck h",
        AVAR_DOM_PHYS, +1,
        "frequency|frequence",
        "energy|energie",
        "photon|light|lumiere|quantum|quantique|wave|onde"
    },
    {
        "PLANCK_EL", "Relation de Planck-Einstein (E = hc / lambda)", "E = h * c / lambda",
        "wavelength", "photon_energy", "constantes h, c",
        AVAR_DOM_PHYS, -1,
        "wavelength|longueur d onde",
        "energy|energie",
        "photon|light|lumiere|lumineuse|quantum|quantique|wave|onde"
    },
    {
        "WAVE_LF", "Dispersion ondulatoire (c = lambda * f)", "lambda = c / f",
        "frequency", "wavelength", "celerite c constante",
        AVAR_DOM_PHYS, -1,
        "frequency|frequence",
        "wavelength|longueur d onde",
        "wave|onde|light|lumiere|electromagnetic"
    },
    /* --- ÉCONOMIE POLITIQUE & MACROÉCONOMIE --- */
    {
        "REAL_PURCHASING_POWER", "Identite du pouvoir d'achat reel (P_achat = W / P)", "P_achat = W / P",
        "price_level_inflation", "purchasing_power", "salaire nominal W fixe a court terme",
        AVAR_DOM_ECON, -1,
        "inflation|price|prix|hausse des prix|cpi",
        "purchasing power|pouvoir d achat|pouvoir|achat|real wage|salaire reel|consommation",
        "worker|travailleur|monnaie|money|wage|salaire|inflation|prix"
    },
    {
        "FISHER_REAL_RATE", "Equation de Fisher (r = i - pi)", "r = i - pi",
        "inflation", "real_interest_rate", "taux nominal i constant",
        AVAR_DOM_ECON, -1,
        "inflation",
        "real interest|taux reel|real rate",
        "interest|interet|central bank|banque centrale|bond"
    },
    {
        "SUPPLY_PRICE", "Loi de l'offre et de la demande (ceteris paribus)", "P = f(D / S)",
        "supply", "market_price", "demande D constante",
        AVAR_DOM_ECON, -1,
        "supply|offre|production|scarcity|penurie",
        "price|prix|cost|cout",
        "market|marche|demand|demande|goods|biens"
    }
};

static const int NUM_QUANT_LAWS = (int)(sizeof(QUANT_LAWS) / sizeof(QUANT_LAWS[0]));

static void q_copy(char *dst, size_t cap, const char *src) {
    if (!dst || cap == 0) return;
    if (!src) { dst[0] = '\0'; return; }
    size_t n = strlen(src);
    if (n >= cap) n = cap - 1;
    memcpy(dst, src, n);
    dst[n] = '\0';
}

/* Cherche un mot ou locution avec frontières de mots (alphanumériques) dans `seg` */
static const char *find_word_bounded(const char *seg, const char *needle) {
    size_t nlen = strlen(needle);
    if (nlen == 0) return NULL;
    const char *p = seg;
    while ((p = strstr(p, needle)) != NULL) {
        int left_ok  = (p == seg) || !isalnum((unsigned char)p[-1]);
        int right_ok = (p[nlen] == '\0') || !isalnum((unsigned char)p[nlen]);
        if (left_ok && right_ok) return p;
        p += 1;
    }
    return NULL;
}

/* Vérifie si la variable à `pos` (longueur `tok_len`) est tenue CONSTANTE (ceteris paribus) :
 *   - EN : "constant <VAR>", "fixed <VAR>", "unchanged <VAR>" (immédiatement AVANT `pos`, sans préposition)
 *   - FR : "<VAR> constant(e)", "<VAR> fixe", "<VAR> invariant(e)" (immédiatement APRÈS `pos+tok_len`) */
static int is_var_held_constant(const char *norm, int pos, int tok_len) {
    if (!norm || pos < 0) return 0;
    int n = (int)strlen(norm);

    /* 1. Immédiatement AVANT `pos` (ex: "constant force", "same applied force", "fixed volume", "meme force") */
    static const char *const PRE_CONST[] = {
        "constant", "constante", "fixed", "unchanged", "invariant", "invariante",
        "same applied", "same", "equal", "meme", NULL
    };
    int p = pos;
    while (p > 0 && norm[p - 1] == ' ') p--;
    for (int i = 0; PRE_CONST[i] != NULL; i++) {
        int mlen = (int)strlen(PRE_CONST[i]);
        if (p >= mlen && memcmp(norm + p - mlen, PRE_CONST[i], (size_t)mlen) == 0) {
            if (p == mlen || !isalnum((unsigned char)norm[p - mlen - 1])) return 1;
        }
    }

    /* 2. Immédiatement APRÈS le mot complet à `pos` (ex: "tension constante", "masse fixe") */
    int q = pos + tok_len;
    while (q < n && isalnum((unsigned char)norm[q])) q++;
    while (q < n && norm[q] == ' ') q++;
    static const char *const POST_CONST[] = {
        "constant", "constante", "constants", "constantes",
        "fixe", "fixes", "fixed", "invariant", "invariante", NULL
    };
    for (int i = 0; POST_CONST[i] != NULL; i++) {
        int mlen = (int)strlen(POST_CONST[i]);
        if (q + mlen <= n && memcmp(norm + q, POST_CONST[i], (size_t)mlen) == 0) {
            if (q + mlen == n || !isalnum((unsigned char)norm[q + mlen])) return 1;
        }
    }
    return 0;
}

/* Cherche si l'un des alias séparés par '|' apparaît dans `norm` (avec frontière de mot à gauche
 * et, pour les alias courts <= 3 chars comme 'ph', frontière exacte à droite aussi !) */
static int find_any_alias_len(const char *norm, const char *aliases, int *out_hits, int *out_len) {
    if (!norm || !aliases || !aliases[0]) return -1;
    int first_pos = -1;
    int first_len = 0;
    int hits = 0;
    const char *p = aliases;
    while (*p) {
        const char *bar = strchr(p, '|');
        size_t len = bar ? (size_t)(bar - p) : strlen(p);
        if (len > 0 && len < 64) {
            char tok[64];
            memcpy(tok, p, len);
            tok[len] = '\0';
            const char *scan = norm;
            const char *f = NULL;
            while ((scan = strstr(scan, tok)) != NULL) {
                int left_ok  = (scan == norm) || !isalnum((unsigned char)scan[-1]);
                int right_ok = (len > 3) ? 1 : (scan[len] == '\0' || !isalnum((unsigned char)scan[len]));
                if (left_ok && right_ok) { f = scan; break; }
                scan += 1;
            }
            if (f) {
                int pos = (int)(f - norm);
                if (first_pos < 0 || pos < first_pos) {
                    first_pos = pos;
                    first_len = (int)len;
                }
                hits++;
            }
        }
        if (!bar) break;
        p = bar + 1;
    }
    if (out_hits) *out_hits = hits;
    if (out_len)  *out_len  = first_len;
    return first_pos;
}

/* Scan d'un segment [a, b) pour trouver le marqueur de polarité (+1 / -1) le plus proche de `ref_pos` */
static int scan_polarity_segment(const char *norm, int a, int b, int ref_pos) {
    if (a < 0) a = 0;
    int n = (int)strlen(norm);
    if (b > n) b = n;
    int slen = b - a;
    if (slen <= 0) return 0;
    char seg[256];
    if (slen >= (int)sizeof(seg)) slen = (int)sizeof(seg) - 1;
    memcpy(seg, norm + a, (size_t)slen);
    seg[slen] = '\0';

    static const char *const NEG_WORDS[] = {
        "plus courte", "plus court", "plus petite", "plus petit", "plus faible", "plus bas", "plus basse",
        "plus lent", "plus lente",
        "decrease", "decreases", "decreasing", "decreased",
        "reduce", "reduces", "reducing", "reduced", "reduit", "reduire", "reduisent",
        "diminue", "diminuer", "diminuent", "baisse", "baisser", "baissent",
        "lower", "lowers", "lowering", "slower", "slow", "slows", "lent", "lente",
        "shade", "ombre", "less", "moins", "drop", "drops", "fall", "falls",
        "erode", "erodes", "perte", "decline", "declines", "diminish", "diminishes",
        "shorter", "narrower", "weaker", "lighter", "smaller", "colder", "cooler",
        "compress", "compresses", "compressing", "compressed", "compression", "comprimer", "comprime",
        "shrink", "shrinks", "scarcity", "penurie", "shortage", "weaken", "weakens", "halving", "halve", "leger", "legere", NULL
    };
    static const char *const POS_WORDS[] = {
        "plus longue", "plus long", "plus grande", "plus grand", "plus fort", "plus forte",
        "plus eleve", "plus elevee", "plus chaud", "plus rapide", "plus lourd", "plus lourde", "grow faster",
        "increase", "increases", "increasing", "increased",
        "raise", "raises", "raising", "higher", "augmente", "augmenter", "augmentent",
        "hausse", "more", "plus", "rise", "rises", "rising", "faster", "boost", "boosts",
        "longer", "wider", "stronger", "strengthen", "strengthens", "heavier", "lourd", "greater", "larger", "bigger",
        "hotter", "warmer", "denser", "heating", "chauffe", "chauffer",
        "expand", "expands", "expanding", "monter", "monte", "doubling", "double", "tripling", NULL
    };

    int center = ref_pos - a;
    int best_dist = 9999;
    int best_len  = 0;
    int best_sign = 0;

    for (int i = 0; NEG_WORDS[i] != NULL; i++) {
        const char *f = find_word_bounded(seg, NEG_WORDS[i]);
        if (f) {
            int wlen = (int)strlen(NEG_WORDS[i]);
            int d = (int)(f - seg) - center;
            if (d < 0) d = -d;
            if (d < best_dist || (d == best_dist && wlen > best_len)) {
                best_dist = d; best_len = wlen; best_sign = -1;
            }
        }
    }
    for (int i = 0; POS_WORDS[i] != NULL; i++) {
        const char *f = find_word_bounded(seg, POS_WORDS[i]);
        if (f) {
            int wlen = (int)strlen(POS_WORDS[i]);
            int d = (int)(f - seg) - center;
            if (d < 0) d = -d;
            /* En cas d'égalité (ex: "plus courte" vs "plus"), la locution la plus longue l'emporte ! */
            if (d < best_dist || (d == best_dist && wlen > best_len)) {
                best_dist = d; best_len = wlen; best_sign = +1;
            }
        }
    }
    return best_sign;
}

/* Détecte la direction (+1/-1) d'une variable à `pos` (longueur `tok_len`), avec priorité GAUCHE + mot lui-même */
static int detect_local_dir_scoped(const char *norm, int pos, int tok_len, int other_pos) {
    int n = (int)strlen(norm);
    /* 1. Fenêtre à GAUCHE de `pos` INCLUANT le token lui-même [l_start, pos + tok_len) (ex: "heavier", "lighter", "augmente ... courant") */
    int l_start = pos - 38;
    if (l_start < 0) l_start = 0;
    if (other_pos >= 0 && other_pos < pos) {
        int cut = other_pos + 4;
        if (cut > l_start) l_start = cut;
    }
    int l_end = pos + (tok_len > 0 ? tok_len : 0);
    if (l_end > n) l_end = n;
    int left_dir = scan_polarity_segment(norm, l_start, l_end, pos);
    if (left_dir != 0) return left_dir;

    /* 2. Repli à DROITE uniquement si aucun marqueur n'a été trouvé à gauche (ex: "accelerate faster", "grow slower", "pression baisse") */
    int r_end = pos + tok_len + 20;
    if (r_end > n) r_end = n;
    if (other_pos >= 0 && pos < other_pos) {
        int mid = pos + (other_pos - pos) / 2;
        if (mid < r_end) r_end = mid;
    }
    return scan_polarity_segment(norm, pos, r_end, pos);
}

ALIX_API int alix_quant_eval_question(const char *question, AlixQuantLawReportC *out_report) {
    if (!question || !out_report) return -1;
    memset(out_report, 0, sizeof(*out_report));

    char norm[1024];
    alix_norm_key(question, norm, sizeof(norm));
    /* Remplacer apostrophes et tirets par espaces pour matcher "d'achat" / "reduit-elle" */
    for (size_t i = 0; norm[i]; i++) {
        if (norm[i] == '\'' || norm[i] == '-' || norm[i] == '?' || norm[i] == ',' || norm[i] == '.') {
            norm[i] = ' ';
        }
    }

    int best_idx = -1;
    int best_score = 0;
    int best_cpos = -1, best_clen = 0;
    int best_epos = -1, best_elen = 0;

    for (int i = 0; i < NUM_QUANT_LAWS; i++) {
        int ch = 0, eh = 0, hh = 0;
        int clen = 0, elen = 0, hlen = 0;
        int cpos = find_any_alias_len(norm, QUANT_LAWS[i].cause_aliases, &ch, &clen);
        int epos = find_any_alias_len(norm, QUANT_LAWS[i].effect_aliases, &eh, &elen);
        if (cpos < 0 || epos < 0) continue;

        /* Garde Ceteris Paribus : une variable explicitement tenue CONSTANTE ne peut être ni cause ni effet ! */
        if (is_var_held_constant(norm, cpos, clen) || is_var_held_constant(norm, epos, elen)) {
            continue;
        }

        int hpos = find_any_alias_len(norm, QUANT_LAWS[i].context_hints, &hh, &hlen);
        int sc = ch * 4 + eh * 4 + hh * 3;
        /* Bonus si une variable de contexte (ceteris paribus) est justement tenue constante ! */
        if (hpos >= 0 && is_var_held_constant(norm, hpos, hlen)) sc += 6;
        if (sc > best_score) {
            best_score = sc;
            best_idx = i;
            best_cpos = cpos; best_clen = clen;
            best_epos = epos; best_elen = elen;
        }
    }

    if (best_idx < 0) return 0;

    const QuantLawDef *L = &QUANT_LAWS[best_idx];
    out_report->matched      = 1;
    out_report->partial_sign = (int32_t)L->partial_sign;
    out_report->domain_class = L->domain_class;

    /* Détecter la direction de la cause (dx) et de l'effet affirmé dans la question (dy_claimed) */
    int cdir = 0;
    /* Cas spécial shade/ombre : l'ombre signifie explicitement baisse de lumière (-1) */
    if (strcmp(L->law_id, "PHOTOSYNTH_LIGHT") == 0 && (strstr(norm, "shade") || strstr(norm, "ombre"))) {
        cdir = -1;
    } else if (strcmp(L->law_id, "REAL_PURCHASING_POWER") == 0 && strstr(norm, "inflation")) {
        /* Cas spécial inflation : "inflation" implique par définition ΔP > 0 (+1) */
        cdir = +1;
    } else {
        cdir = detect_local_dir_scoped(norm, best_cpos, best_clen, best_epos);
    }
    if (cdir == 0) cdir = +1; /* Par défaut : choc positif d'analyse ∂y/∂x */

    int edir = detect_local_dir_scoped(norm, best_epos, best_elen, best_cpos);
    if (strcmp(L->law_id, "PHOTOSYNTH_LIGHT") == 0 && (strstr(norm, "slower") || strstr(norm, "lent"))) {
        edir = -1;
    }

    int pred = (int)L->partial_sign * cdir;
    out_report->cause_dir     = cdir;
    out_report->predicted_dir = pred;
    out_report->claimed_dir   = edir;

    if (edir != 0) {
        out_report->consistency = (edir == pred) ? +1 : -1;
    } else {
        out_report->consistency = 0;
    }

    q_copy(out_report->law_id,          sizeof(out_report->law_id),          L->law_id);
    q_copy(out_report->law_name,        sizeof(out_report->law_name),        L->law_name);
    q_copy(out_report->formula,         sizeof(out_report->formula),         L->formula);
    q_copy(out_report->cause_var,       sizeof(out_report->cause_var),       L->cause_var);
    q_copy(out_report->effect_var,      sizeof(out_report->effect_var),      L->effect_var);
    q_copy(out_report->ceteris_paribus, sizeof(out_report->ceteris_paribus), L->ceteris);

    snprintf(
        out_report->proof_str, sizeof(out_report->proof_str),
        "%s => d(%s)/d(%s) %s 0 ; dx=%+d => dy=%+d [%s]",
        L->formula, L->effect_var, L->cause_var,
        L->partial_sign > 0 ? ">" : "<",
        cdir, pred,
        out_report->consistency > 0 ? "CONFIRME_SIGN" :
        (out_report->consistency < 0 ? "REFUTE_SIGN" : "PROUVE")
    );
    return 1;
}

/* ==============================================================================
 *  V12.3 — CARTOUCHE #10 QCM : MULTI-LOIS AVEC PONT STRICT QUESTION <-> CHOIX
 * ============================================================================== */
static void quant_norm_clean(const char *src, char *dst, size_t cap) {
    alix_norm_key(src ? src : "", dst, cap);
    for (size_t i = 0; dst[i]; i++) {
        if (dst[i] == '\'' || dst[i] == '-' || dst[i] == '?' || dst[i] == ',' || dst[i] == '.' || dst[i] == ';') {
            dst[i] = ' ';
        }
    }
}

ALIX_API int alix_quant_score_qcm(
    const char         *question,
    int                 n_choices,
    const char        **choice_texts,
    AlixQuantQcmScoreC *out_scores
) {
    if (!question || !choice_texts || !out_scores || n_choices <= 0) return -1;
    if (n_choices > 16) n_choices = 16;
    memset(out_scores, 0, (size_t)n_choices * sizeof(AlixQuantQcmScoreC));

    char q_norm[768];
    quant_norm_clean(question, q_norm, sizeof(q_norm));
    if (!q_norm[0]) return 0;

    float nets[16];
    for (int k = 0; k < n_choices; k++) {
        nets[k] = 0.0f;
        char c_norm[512];
        quant_norm_clean(choice_texts[k], c_norm, sizeof(c_norm));
        if (!c_norm[0]) continue;

        /* Polarité globale du choix seul (pour les choix courts comme "increase" / "decrease") */
        int c_only_pol = scan_polarity_segment(c_norm, 0, (int)strlen(c_norm), (int)strlen(c_norm) / 2);

        for (int i = 0; i < NUM_QUANT_LAWS; i++) {
            const QuantLawDef *L = &QUANT_LAWS[i];
            int q_ch = 0, q_eh = 0, q_clen = 0, q_elen = 0;
            int c_ch = 0, c_eh = 0, c_clen = 0, c_elen = 0;

            int q_cpos = find_any_alias_len(q_norm, L->cause_aliases,  &q_ch, &q_clen);
            int q_epos = find_any_alias_len(q_norm, L->effect_aliases, &q_eh, &q_elen);
            int c_cpos = find_any_alias_len(c_norm, L->cause_aliases,  &c_ch, &c_clen);
            int c_epos = find_any_alias_len(c_norm, L->effect_aliases, &c_eh, &c_elen);

            /* PONT STRICT Q <-> C :
             *   1) Au moins une variable (cause ou effet) doit figurer dans Q seul !
             *   2) Les deux variables doivent exister dans Q U C !
             *   3) Le choix C doit porter une variable OU une polarité explicite ! */
            if (q_cpos < 0 && q_epos < 0) continue;
            if ((q_cpos < 0 && c_cpos < 0) || (q_epos < 0 && c_epos < 0)) continue;
            if (c_cpos < 0 && c_epos < 0 && c_only_pol == 0) continue;

            /* Garde Ceteris Paribus : si une variable est tenue constante dans Q ou C, rejeter cette loi */
            if ((q_cpos >= 0 && is_var_held_constant(q_norm, q_cpos, q_clen)) ||
                (q_epos >= 0 && is_var_held_constant(q_norm, q_epos, q_elen)) ||
                (c_cpos >= 0 && is_var_held_constant(c_norm, c_cpos, c_clen)) ||
                (c_epos >= 0 && is_var_held_constant(c_norm, c_epos, c_elen))) {
                continue;
            }

            /* Détection de la direction de cause (priorité à C s'il la modifie explicitement, sinon Q) */
            int cdir = 0;
            if (c_cpos >= 0) {
                if (strcmp(L->law_id, "PHOTOSYNTH_LIGHT") == 0 && (strstr(c_norm, "shade") || strstr(c_norm, "ombre"))) cdir = -1;
                else if (strcmp(L->law_id, "REAL_PURCHASING_POWER") == 0 && strstr(c_norm, "inflation")) cdir = +1;
                else cdir = detect_local_dir_scoped(c_norm, c_cpos, c_clen, c_epos);
            }
            if (cdir == 0 && q_cpos >= 0) {
                if (strcmp(L->law_id, "PHOTOSYNTH_LIGHT") == 0 && (strstr(q_norm, "shade") || strstr(q_norm, "ombre"))) cdir = -1;
                else if (strcmp(L->law_id, "REAL_PURCHASING_POWER") == 0 && strstr(q_norm, "inflation")) cdir = +1;
                else cdir = detect_local_dir_scoped(q_norm, q_cpos, q_clen, q_epos);
            }

            /* Détection de la direction d'effet (priorité à C s'il la modifie explicitement, sinon Q) */
            int edir = 0;
            if (c_epos >= 0) {
                edir = detect_local_dir_scoped(c_norm, c_epos, c_elen, c_cpos);
            }
            if (edir == 0 && q_epos >= 0) {
                edir = detect_local_dir_scoped(q_norm, q_epos, q_elen, q_cpos);
            }

            /* Cas choix purement directionnel ("increase" / "decrease" sans répéter le nom de variable) */
            if (c_cpos < 0 && c_epos < 0 && c_only_pol != 0) {
                if (cdir != 0 && edir == 0 && q_epos >= 0) edir = c_only_pol;
                else if (edir != 0 && cdir == 0 && q_cpos >= 0) cdir = c_only_pol;
            }

            /* En mode QCM : EXIGER les deux polarités explicites (jamais de défaut silencieux!) */
            if (cdir == 0 || edir == 0) continue;

            /* Vérifier aussi que le choix lui-même a fourni au moins l'une des deux polarités */
            int c_contrib = (c_cpos >= 0 && detect_local_dir_scoped(c_norm, c_cpos, c_clen, c_epos) != 0) ||
                            (c_epos >= 0 && detect_local_dir_scoped(c_norm, c_epos, c_elen, c_cpos) != 0) ||
                            (c_cpos < 0 && c_epos < 0 && c_only_pol != 0);
            if (!c_contrib) continue;

            int pred = (int)L->partial_sign * cdir;
            int vote = (edir == pred) ? +1 : -1;
            nets[k] += (float)vote;
            out_scores[k].laws_matched++;
            if (vote > 0) out_scores[k].laws_confirmed++;
            else          out_scores[k].laws_refuted++;
            if (!out_scores[k].top_law_id[0]) {
                q_copy(out_scores[k].top_law_id, sizeof(out_scores[k].top_law_id), L->law_id);
            }
        }
        out_scores[k].net_sign_score = nets[k];
    }

    float mean = 0.0f;
    for (int k = 0; k < n_choices; k++) mean += nets[k];
    mean /= (float)n_choices;

    float max_abs = 0.0f;
    for (int k = 0; k < n_choices; k++) {
        float d = fabsf(nets[k] - mean);
        if (d > max_abs) max_abs = d;
    }
    for (int k = 0; k < n_choices; k++) {
        out_scores[k].contrasted_score = (max_abs > 0.01f) ? ((nets[k] - mean) / max_abs) : 0.0f;
    }
    return 0;
}
