/*
 * ==============================================================================
 *  ALIX C-CORE v2.0 — BINAIRE AUTONOME (alix_core.exe, C99 PUR, 0 TOKEN)
 * ==============================================================================
 *  Usage :
 *    alix_core.exe --bench
 *    alix_core.exe --node "Christian Duguay"
 *    alix_core.exe --path "water" "ice"
 *    alix_core.exe --repl
 * ==============================================================================
 */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "alix_kernel.h"

#define DEFAULT_BRAIN_DIR "C:\\Alix\\Cerveau_Alix_V4"

static void print_node_info(AlixCartridge *g, const char *query) {
    LARGE_INTEGER freq, t0, t1;
    QueryPerformanceFrequency(&freq);
    QueryPerformanceCounter(&t0);

    uint64_t gid = 0;
    int ok = g->find_node(g, query, 0, &gid);
    QueryPerformanceCounter(&t1);
    double us = (double)(t1.QuadPart - t0.QuadPart) * 1e6 / (double)freq.QuadPart;

    if (!ok) {
        printf("  [ABSENT] \"%s\" (lookup %.2f us)\n", query, us);
        return;
    }
    char lbl[ALIX_MAX_LABEL_LEN];
    g->get_label(g, gid, lbl, sizeof(lbl));
    printf("  [OK] \"%s\" -> shard=%u, slot=%u | lookup=%.2f us\n",
           lbl, (unsigned)(gid >> 32), (unsigned)(gid & 0xFFFFFFFFU), us);

    AlixEdgeHit hits[12];
    int n = g->get_neighbors(g, gid, hits, 12);
    for (int i = 0; i < n; i++) {
        char dst[ALIX_MAX_LABEL_LEN];
        if (g->get_label(g, hits[i].dst_gid, dst, sizeof(dst)) < 0) strcpy(dst, "?");
        printf("       --[%s (w=%.2f)]--> %s (shard %u)\n",
               alix_rel_name(hits[i].rel), hits[i].weight, dst, (unsigned)(hits[i].dst_gid >> 32));
    }
}

static void print_path_query(AlixCartridge *g, const char *src_q, const char *dst_q, int max_hops) {
    uint64_t sg = 0, dg = 0;
    if (!g->find_node(g, src_q, 0, &sg)) { printf("  [ABSENT] Source \"%s\"\n", src_q); return; }
    if (!g->find_node(g, dst_q, 0, &dg)) { printf("  [ABSENT] Cible \"%s\"\n", dst_q); return; }

    AlixPathResult res;
    g->traverse(g, sg, dg, max_hops, 0, &res);
    if (!res.found) {
        printf("  [AUCUN CHEMIN] \"%s\" -> \"%s\" (max_hops=%d, %.1f us)\n",
               src_q, dst_q, max_hops, res.elapsed_us);
        return;
    }
    printf("  [%s] %d saut(s), score=%.3f, %.1f us :\n    ",
           res.contradicted ? "CONTREDIT" : "PROUVE", res.hop_count, res.score, res.elapsed_us);
    for (int i = 0; i <= res.hop_count; i++) {
        char lbl[ALIX_MAX_LABEL_LEN];
        g->get_label(g, res.nodes[i], lbl, sizeof(lbl));
        printf("%s", lbl);
        if (i < res.hop_count) printf(" --[%s]--> ", alix_rel_name(res.rels[i]));
    }
    printf("\n");
}

static void run_bench(AlixCartridge *g) {
    const char *probes[] = {
        "Christian Duguay", "Memoire_Alix_Active", "water", "ice",
        "photosynthesis", "gravity", "mitosis", "electron",
        "python", "energy", "dna", "cell"
    };
    int np = (int)(sizeof(probes) / sizeof(probes[0]));

    LARGE_INTEGER freq, t0, t1;
    QueryPerformanceFrequency(&freq);

    printf("\n=== BENCHMARK C99 PUR (0 TOKEN, 0 GPU, 0 PYTHON) ===\n");
    /* 1000 lookups O(1) */
    int found_cnt = 0;
    QueryPerformanceCounter(&t0);
    for (int r = 0; r < 1000; r++) {
        uint64_t gid = 0;
        if (g->find_node(g, probes[r % np], 0, &gid)) found_cnt++;
    }
    QueryPerformanceCounter(&t1);
    double total_us = (double)(t1.QuadPart - t0.QuadPart) * 1e6 / (double)freq.QuadPart;
    printf("  1 000 lookups O(1) sur 4,77M noeuds : %.2f us/lookup (total %.2f ms, hits=%d/1000)\n",
           total_us / 1000.0, total_us / 1000.0, found_cnt);

    printf("\n--- Sondes directes ---\n");
    print_node_info(g, "Christian Duguay");
    print_node_info(g, "photosynthesis");
    print_node_info(g, "gravity");

    printf("\n--- Traversee multi-sauts ---\n");
    print_path_query(g, "water", "ice", 3);
    print_path_query(g, "photosynthesis", "oxygen", 3);
    print_path_query(g, "Christian Duguay", "VERALUME", 3);
}

int main(int argc, char **argv) {
    SetConsoleOutputCP(65001);

    const char *brain_dir = DEFAULT_BRAIN_DIR;
    AlixKernel kernel;
    alix_kernel_init(&kernel);

    AlixCartridge *cart_v4 = alix_cart_ksil_v4_create();
    if (alix_kernel_mount(&kernel, cart_v4, brain_dir) != 0) {
        fprintf(stderr, "Erreur: impossible de monter la Cartouche #1 dans %s\n", brain_dir);
        return 1;
    }

    AlixCartStats st;
    cart_v4->stats(cart_v4, &st);
    printf("======================================================================\n");
    printf("  ALIX C-CORE v2.0 (C99 PUR | 0 TOKEN | 0 GPU | 0 PYTHON)\n");
    printf("  Cartouche #1 [%s] : %u shards | %llu noeuds | %llu aretes\n",
           cart_v4->name, st.shard_count,
           (unsigned long long)st.total_nodes,
           (unsigned long long)st.total_edges);
    printf("  Memoire mmap : %.2f Mo | Temps de montage : %.2f ms\n",
           (double)st.mapped_bytes / (1024.0 * 1024.0), st.mount_ms);
    printf("======================================================================\n");

    if (argc >= 2 && strcmp(argv[1], "--bench") == 0) {
        run_bench(cart_v4);
    } else if (argc >= 3 && strcmp(argv[1], "--node") == 0) {
        print_node_info(cart_v4, argv[2]);
    } else if (argc >= 4 && strcmp(argv[1], "--path") == 0) {
        print_path_query(cart_v4, argv[2], argv[3], 3);
    } else if (argc >= 2 && strcmp(argv[1], "--repl") == 0) {
        char line[512];
        printf("Mode REPL C99 (tape un concept, ou 'A -> B', ou 'quit') :\n");
        while (printf("alix-c> "), fflush(stdout), fgets(line, sizeof(line), stdin)) {
            size_t l = strlen(line);
            while (l > 0 && (line[l-1] == '\n' || line[l-1] == '\r')) line[--l] = '\0';
            if (l == 0) continue;
            if (strcmp(line, "quit") == 0 || strcmp(line, "exit") == 0) break;
            char *arrow = strstr(line, "->");
            if (arrow) {
                *arrow = '\0';
                print_path_query(cart_v4, line, arrow + 2, 3);
            } else {
                print_node_info(cart_v4, line);
            }
        }
    } else {
        run_bench(cart_v4);
    }

    alix_kernel_shutdown(&kernel);
    free(cart_v4);
    return 0;
}
