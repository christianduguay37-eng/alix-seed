/*
 * ==============================================================================
 *  ALIX C-CORE — BLAKE2b-64 (RFC 7693) & Normalisation UTF-8 (compatible Python)
 * ==============================================================================
 *  Produit exactement le même hash64(norm_key(label)) que `cerveau_v4_engine.py`
 *  afin d'interroger les tables `.ht` existantes de `AlixCerveauV4` en O(1).
 * ==============================================================================
 */
#ifndef ALIX_BLAKE2B_H
#define ALIX_BLAKE2B_H

#include <stdint.h>
#include <stddef.h>
#include <string.h>

static const uint64_t B2B_IV[8] = {
    0x6a09e667f3bcc908ULL, 0xbb67ae8584caa73bULL,
    0x3c6ef372fe94f82bULL, 0xa54ff53a5f1d36f1ULL,
    0x510e527fade682d1ULL, 0x9b05688c2b3e6c1fULL,
    0x1f83d9abfb41bd6bULL, 0x5be0cd19137e2179ULL
};

static const uint8_t B2B_SIGMA[12][16] = {
    { 0, 1, 2, 3, 4, 5, 6, 7, 8, 9,10,11,12,13,14,15},
    {14,10, 4, 8, 9,15,13, 6, 1,12, 0, 2,11, 7, 5, 3},
    {11, 8,12, 0, 5, 2,15,13,10,14, 3, 6, 7, 1, 9, 4},
    { 7, 9, 3, 1,13,12,11,14, 2, 6, 5,10, 4, 0,15, 8},
    { 9, 0, 5, 7, 2, 4,10,15,14, 1,11,12, 6, 8, 3,13},
    { 2,12, 6,10, 0,11, 8, 3, 4,13, 7, 5,15,14, 1, 9},
    {12, 5, 1,15,14,13, 4,10, 0, 7, 6, 3, 9, 2, 8,11},
    {13,11, 7,14,12, 1, 3, 9, 5, 0,15, 4, 8, 6, 2,10},
    { 6,15,14, 9,11, 3, 0, 8,12, 2,13, 7, 1, 4,10, 5},
    {10, 2, 8, 4, 7, 6, 1, 5,15,11, 9,14, 3,12,13, 0},
    { 0, 1, 2, 3, 4, 5, 6, 7, 8, 9,10,11,12,13,14,15},
    {14,10, 4, 8, 9,15,13, 6, 1,12, 0, 2,11, 7, 5, 3}
};

static inline uint64_t b2b_rotr64(uint64_t w, unsigned c) {
    return (w >> c) | (w << (64U - c));
}

#define B2B_G(v, a, b, c, d, x, y) do { \
    v[a] = v[a] + v[b] + (x);           \
    v[d] = b2b_rotr64(v[d] ^ v[a], 32); \
    v[c] = v[c] + v[d];                 \
    v[b] = b2b_rotr64(v[b] ^ v[c], 24); \
    v[a] = v[a] + v[b] + (y);           \
    v[d] = b2b_rotr64(v[d] ^ v[a], 16); \
    v[c] = v[c] + v[d];                 \
    v[b] = b2b_rotr64(v[b] ^ v[c], 63); \
} while (0)

static void b2b_compress(uint64_t h[8], const uint8_t block[128], uint64_t t, int last) {
    uint64_t v[16];
    uint64_t m[16];
    for (int i = 0; i < 8; i++) v[i] = h[i];
    for (int i = 0; i < 8; i++) v[i + 8] = B2B_IV[i];
    v[12] ^= t;
    if (last) v[14] = ~v[14];
    memcpy(m, block, 128);
    for (int r = 0; r < 12; r++) {
        const uint8_t *s = B2B_SIGMA[r];
        B2B_G(v, 0, 4,  8, 12, m[s[ 0]], m[s[ 1]]);
        B2B_G(v, 1, 5,  9, 13, m[s[ 2]], m[s[ 3]]);
        B2B_G(v, 2, 6, 10, 14, m[s[ 4]], m[s[ 5]]);
        B2B_G(v, 3, 7, 11, 15, m[s[ 6]], m[s[ 7]]);
        B2B_G(v, 0, 5, 10, 15, m[s[ 8]], m[s[ 9]]);
        B2B_G(v, 1, 6, 11, 12, m[s[10]], m[s[11]]);
        B2B_G(v, 2, 7,  8, 13, m[s[12]], m[s[13]]);
        B2B_G(v, 3, 4,  9, 14, m[s[14]], m[s[15]]);
    }
    for (int i = 0; i < 8; i++) h[i] ^= v[i] ^ v[i + 8];
}

/* BLAKE2b(data, digest_size=8) -> uint64 little-endian (0 mappé à 1) */
static inline uint64_t alix_blake2b_64(const void *data, size_t len) {
    const uint8_t *p = (const uint8_t *)data;
    uint64_t h[8];
    memcpy(h, B2B_IV, sizeof(h));
    /* Param block: digest_length=8, key_length=0, fanout=1, depth=1 */
    h[0] ^= 0x01010008ULL;

    uint64_t t = 0;
    uint8_t block[128];
    while (len > 128) {
        t += 128;
        b2b_compress(h, p, t, 0);
        p += 128;
        len -= 128;
    }
    memset(block, 0, 128);
    if (len > 0) memcpy(block, p, len);
    t += (uint64_t)len;
    b2b_compress(h, block, t, 1);
    return h[0] != 0 ? h[0] : 1ULL;
}

/* Normalisation UTF-8 légère (minuscules, retrait accents FR/Latin-1, espaces condensés) */
static size_t alix_norm_key(const char *src, char *dst, size_t dst_cap) {
    if (!src || !dst || dst_cap < 2) return 0;
    const unsigned char *s = (const unsigned char *)src;
    size_t out = 0;
    int prev_space = 1; /* trim début */

    while (*s && out + 1 < dst_cap) {
        unsigned char c = *s;
        char mapped = 0;

        if (c < 0x80) {
            if (c >= 'A' && c <= 'Z') mapped = (char)(c + 32);
            else if (c == ' ' || c == '\t' || c == '\r' || c == '\n') mapped = ' ';
            else mapped = (char)c;
            s++;
        } else if (c == 0xC3 && s[1]) {
            /* Bloc Latin-1 Supplement UTF-8 (accents français courants) */
            unsigned char c2 = s[1];
            switch (c2) {
                case 0x80: case 0x81: case 0x82: case 0x83: case 0x84: case 0x85:
                case 0xA0: case 0xA1: case 0xA2: case 0xA3: case 0xA4: case 0xA5: mapped = 'a'; break;
                case 0x87: case 0xA7: mapped = 'c'; break;
                case 0x88: case 0x89: case 0x8A: case 0x8B:
                case 0xA8: case 0xA9: case 0xAA: case 0xAB: mapped = 'e'; break;
                case 0x8C: case 0x8D: case 0x8E: case 0x8F:
                case 0xAC: case 0xAD: case 0xAE: case 0xAF: mapped = 'i'; break;
                case 0x91: case 0xB1: mapped = 'n'; break;
                case 0x92: case 0x93: case 0x94: case 0x95: case 0x96:
                case 0xB2: case 0xB3: case 0xB4: case 0xB5: case 0xB6: mapped = 'o'; break;
                case 0x99: case 0x9A: case 0x9B: case 0x9C:
                case 0xB9: case 0xBA: case 0xBB: case 0xBC: mapped = 'u'; break;
                case 0x9D: case 0xBD: case 0xBF: mapped = 'y'; break;
                default:
                    if (out + 2 < dst_cap) { dst[out++] = (char)c; dst[out++] = (char)c2; }
                    prev_space = 0;
                    s += 2;
                    continue;
            }
            s += 2;
        } else {
            /* Autre caractère UTF-8 conservé tel quel */
            dst[out++] = (char)c;
            prev_space = 0;
            s++;
            continue;
        }

        if (mapped == ' ') {
            if (!prev_space) {
                dst[out++] = ' ';
                prev_space = 1;
            }
        } else {
            dst[out++] = mapped;
            prev_space = 0;
        }
    }
    while (out > 0 && dst[out - 1] == ' ') out--;
    dst[out] = '\0';
    return out;
}

static inline uint64_t alix_hash_label(const char *label) {
    char norm[512];
    size_t n = alix_norm_key(label, norm, sizeof(norm));
    return alix_blake2b_64(norm, n);
}

#endif /* ALIX_BLAKE2B_H */
