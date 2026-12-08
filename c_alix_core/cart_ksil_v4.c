/*
 * ==============================================================================
 *  CARTOUCHE #1 — DRIVER NATIF WIN32 MMAP POUR ALIX CERVEAU V4 (KSILSHD4)
 * ==============================================================================
 *  Monte les shards `.bin`, `.ht`, `.soff`, `.str` directement en mémoire
 *  virtuelle (MapViewOfFile, zéro copie heap, 0 token, 0 GPU).
 *  Compatible bit-à-bit avec `cerveau_v4_engine.py` (4,77M nœuds / 9,24M arêtes).
 * ==============================================================================
 */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "alix_kernel.h"
#include "alix_blake2b.h"

#define KSIL_MAX_SHARDS        128
#define KSIL_FLAG_TIER1_LOCKED 1
#define KSIL_FLAG_SANCTUARY    2
#define KSIL_FLAG_WRITABLE     4

#define KSIL_EDGE_VALID        1
#define KSIL_EDGE_CONTRADICTED 2
#define KSIL_REL_CONTREDIT     4

#pragma pack(push, 1)
typedef struct {
    char     magic[8];     /* "KSILSHD4" */
    uint16_t shard_id;
    uint16_t shard_flags;
    uint32_t node_cap;
    uint32_t edge_cap;
    uint32_t node_cnt;
    uint32_t edge_cnt;
    uint32_t ht_cap;
    uint8_t  reserved[32];
} KsilHeaderV4;

typedef struct {
    int32_t  first_edge;
    uint32_t degree;
    uint8_t  flags;
    uint8_t  pad0[3];
    uint64_t simhash64;
    uint64_t node_hash;
    uint8_t  pad1[4];
} KsilNodeV4;

typedef struct {
    uint64_t edge_uid;
    int32_t  src_local;
    int32_t  next_edge;
    uint64_t dst_global;
    uint8_t  rel;
    uint8_t  flags;
    uint16_t hops;
    float    weight;
    uint8_t  pad[4];
    uint32_t hits;
} KsilEdgeV4;

typedef struct {
    uint64_t nh64;
    uint32_t slot;
    uint32_t flags;
} KsilHtEntryV4;
#pragma pack(pop)

/* Vérifications de taille à la compilation (invariants binaires KSILSHD4) */
typedef char _chk_hdr[sizeof(KsilHeaderV4)  == 64 ? 1 : -1];
typedef char _chk_nod[sizeof(KsilNodeV4)    == 32 ? 1 : -1];
typedef char _chk_edg[sizeof(KsilEdgeV4)    == 40 ? 1 : -1];
typedef char _chk_ht [sizeof(KsilHtEntryV4) == 16 ? 1 : -1];

typedef struct {
    HANDLE   hFile;
    HANDLE   hMap;
    void    *view;
    uint64_t size;
} WinMMap;

typedef struct {
    int            loaded;
    uint16_t       shard_id;
    uint16_t       shard_flags;
    char           stem[128];

    WinMMap        m_bin;
    WinMMap        m_ht;
    WinMMap        m_soff;
    WinMMap        m_str;

    const KsilHeaderV4  *hdr;
    const KsilNodeV4    *nodes;
    const KsilEdgeV4    *edges;
    const KsilHtEntryV4 *ht;
    const uint64_t      *soff;
    const char          *str_base;
} KsilShardV4;

typedef struct {
    KsilShardV4   shards[KSIL_MAX_SHARDS];
    uint16_t      order[KSIL_MAX_SHARDS]; /* ordre de parcours (shard_id croissant) */
    int           shard_count;
    AlixCartStats stats;
    double        qpc_to_us;
} KsilV4Ctx;

static double now_us(const KsilV4Ctx *ctx) {
    LARGE_INTEGER t;
    QueryPerformanceCounter(&t);
    return (double)t.QuadPart * ctx->qpc_to_us;
}

static int win_mmap_ro(const char *path, WinMMap *out) {
    memset(out, 0, sizeof(*out));
    HANDLE hf = CreateFileA(path, GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE,
                            NULL, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
    if (hf == INVALID_HANDLE_VALUE) return -1;

    LARGE_INTEGER sz;
    if (!GetFileSizeEx(hf, &sz) || sz.QuadPart <= 0) {
        CloseHandle(hf);
        return -2;
    }
    HANDLE hm = CreateFileMappingA(hf, NULL, PAGE_READONLY, 0, 0, NULL);
    if (!hm) {
        CloseHandle(hf);
        return -3;
    }
    void *v = MapViewOfFile(hm, FILE_MAP_READ, 0, 0, 0);
    if (!v) {
        CloseHandle(hm);
        CloseHandle(hf);
        return -4;
    }
    out->hFile = hf;
    out->hMap  = hm;
    out->view  = v;
    out->size  = (uint64_t)sz.QuadPart;
    return 0;
}

static void win_munmap(WinMMap *m) {
    if (m->view)  UnmapViewOfFile(m->view);
    if (m->hMap)  CloseHandle(m->hMap);
    if (m->hFile && m->hFile != INVALID_HANDLE_VALUE) CloseHandle(m->hFile);
    memset(m, 0, sizeof(*m));
}

static inline uint64_t pack_gid(uint16_t sid, uint32_t local_idx) {
    return (((uint64_t)sid) << 32) | (uint64_t)local_idx;
}

static inline uint16_t gid_shard(uint64_t gid) {
    return (uint16_t)((gid >> 32) & 0xFFFFU);
}

static inline uint32_t gid_local(uint64_t gid) {
    return (uint32_t)(gid & 0xFFFFFFFFU);
}

static int cmp_u16(const void *a, const void *b) {
    uint16_t x = *(const uint16_t *)a;
    uint16_t y = *(const uint16_t *)b;
    return (x > y) - (x < y);
}

static int ksil_v4_open(AlixCartridge *self, const char *dir_path) {
    KsilV4Ctx *ctx = (KsilV4Ctx *)calloc(1, sizeof(KsilV4Ctx));
    if (!ctx) return -1;

    LARGE_INTEGER freq;
    QueryPerformanceFrequency(&freq);
    ctx->qpc_to_us = 1e6 / (double)freq.QuadPart;
    double t0 = now_us(ctx);

    /* V12.3 : Charger manifeste_cerveau_v4.json s'il existe pour ignorer les vieux shards orphelins */
    char *manifest_buf = NULL;
    {
        char mpath[MAX_PATH];
        snprintf(mpath, sizeof(mpath), "%s\\manifeste_cerveau_v4.json", dir_path);
        FILE *mf = fopen(mpath, "rb");
        if (mf) {
            fseek(mf, 0, SEEK_END);
            long msz = ftell(mf);
            if (msz > 0 && msz < 2 * 1024 * 1024) {
                fseek(mf, 0, SEEK_SET);
                manifest_buf = (char *)malloc((size_t)msz + 1);
                if (manifest_buf) {
                    size_t nr = fread(manifest_buf, 1, (size_t)msz, mf);
                    manifest_buf[nr] = '\0';
                }
            }
            fclose(mf);
        }
    }

    char pattern[MAX_PATH];
    snprintf(pattern, sizeof(pattern), "%s\\shard_*.bin", dir_path);

    WIN32_FIND_DATAA fd;
    HANDLE hFind = FindFirstFileA(pattern, &fd);
    if (hFind == INVALID_HANDLE_VALUE) {
        free(manifest_buf);
        free(ctx);
        return -2;
    }

    do {
        if (fd.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) continue;
        size_t len = strlen(fd.cFileName);
        if (len <= 4 || strcmp(fd.cFileName + len - 4, ".bin") != 0) continue;

        char stem[128];
        if (len - 4 >= sizeof(stem)) continue;
        memcpy(stem, fd.cFileName, len - 4);
        stem[len - 4] = '\0';

        if (manifest_buf) {
            char needle[140];
            snprintf(needle, sizeof(needle), "\"%s\"", stem);
            if (!strstr(manifest_buf, needle)) continue;
        }

        char p_bin[MAX_PATH], p_ht[MAX_PATH], p_soff[MAX_PATH], p_str[MAX_PATH];
        snprintf(p_bin,  sizeof(p_bin),  "%s\\%s.bin",  dir_path, stem);
        snprintf(p_ht,   sizeof(p_ht),   "%s\\%s.ht",   dir_path, stem);
        snprintf(p_soff, sizeof(p_soff), "%s\\%s.soff", dir_path, stem);
        snprintf(p_str,  sizeof(p_str),  "%s\\%s.str",  dir_path, stem);

        WinMMap mb, mht, msoff, mstr;
        if (win_mmap_ro(p_bin, &mb) != 0) continue;
        if (mb.size < sizeof(KsilHeaderV4)) { win_munmap(&mb); continue; }

        const KsilHeaderV4 *hdr = (const KsilHeaderV4 *)mb.view;
        if (memcmp(hdr->magic, "KSILSHD4", 8) != 0 || hdr->shard_id >= KSIL_MAX_SHARDS) {
            win_munmap(&mb);
            continue;
        }
        if (win_mmap_ro(p_ht, &mht) != 0 ||
            win_mmap_ro(p_soff, &msoff) != 0 ||
            win_mmap_ro(p_str, &mstr) != 0) {
            win_munmap(&mb);
            win_munmap(&mht);
            win_munmap(&msoff);
            win_munmap(&mstr);
            continue;
        }

        uint16_t sid = hdr->shard_id;
        KsilShardV4 *sh = &ctx->shards[sid];
        sh->loaded      = 1;
        sh->shard_id    = sid;
        sh->shard_flags = hdr->shard_flags;
        strncpy(sh->stem, stem, sizeof(sh->stem) - 1);
        sh->m_bin       = mb;
        sh->m_ht        = mht;
        sh->m_soff      = msoff;
        sh->m_str       = mstr;
        sh->hdr         = hdr;
        sh->nodes       = (const KsilNodeV4 *)((const uint8_t *)mb.view + 64);
        sh->edges       = (const KsilEdgeV4 *)((const uint8_t *)mb.view + 64 + (size_t)hdr->node_cap * sizeof(KsilNodeV4));
        sh->ht          = (const KsilHtEntryV4 *)mht.view;
        sh->soff        = (const uint64_t *)msoff.view;
        sh->str_base    = (const char *)mstr.view;

        ctx->order[ctx->shard_count++] = sid;
        ctx->stats.total_nodes  += hdr->node_cnt;
        ctx->stats.total_edges  += hdr->edge_cnt;
        ctx->stats.mapped_bytes += mb.size + mht.size + msoff.size + mstr.size;
    } while (FindNextFileA(hFind, &fd));

    FindClose(hFind);
    free(manifest_buf);

    if (ctx->shard_count == 0) {
        free(ctx);
        return -3;
    }
    qsort(ctx->order, (size_t)ctx->shard_count, sizeof(uint16_t), cmp_u16);
    ctx->stats.shard_count = (uint32_t)ctx->shard_count;
    ctx->stats.mount_ms    = (now_us(ctx) - t0) / 1000.0;
    self->ctx = ctx;
    return 0;
}

static void ksil_v4_close(AlixCartridge *self) {
    if (!self || !self->ctx) return;
    KsilV4Ctx *ctx = (KsilV4Ctx *)self->ctx;
    for (int i = 0; i < ctx->shard_count; i++) {
        KsilShardV4 *sh = &ctx->shards[ctx->order[i]];
        win_munmap(&sh->m_bin);
        win_munmap(&sh->m_ht);
        win_munmap(&sh->m_soff);
        win_munmap(&sh->m_str);
    }
    free(ctx);
    self->ctx = NULL;
}

static int ksil_v4_stats(AlixCartridge *self, AlixCartStats *out) {
    if (!self || !self->ctx || !out) return -1;
    *out = ((KsilV4Ctx *)self->ctx)->stats;
    return 0;
}

static int shard_lookup_hash(const KsilShardV4 *sh, uint64_t nh, uint32_t *out_slot) {
    uint32_t cap = sh->hdr->ht_cap;
    if (cap == 0) return 0;
    uint32_t mask = cap - 1;
    uint32_t idx  = (uint32_t)(nh & mask);
    for (uint32_t step = 0; step < cap; step++) {
        const KsilHtEntryV4 *e = &sh->ht[idx];
        if (e->nh64 == 0) return 0;
        if (e->nh64 == nh && e->flags == 1) {
            *out_slot = e->slot;
            return 1;
        }
        idx = (idx + 1) & mask;
    }
    return 0;
}

static int ksil_v4_find_node(AlixCartridge *self, const char *label, int include_sanctuary, uint64_t *out_gid) {
    if (!self || !self->ctx || !label || !out_gid) return 0;
    KsilV4Ctx *ctx = (KsilV4Ctx *)self->ctx;
    uint64_t nh = alix_hash_label(label);

    for (int i = 0; i < ctx->shard_count; i++) {
        const KsilShardV4 *sh = &ctx->shards[ctx->order[i]];
        if (!include_sanctuary && (sh->shard_flags & KSIL_FLAG_SANCTUARY)) continue;
        uint32_t slot = 0;
        if (shard_lookup_hash(sh, nh, &slot)) {
            *out_gid = pack_gid(sh->shard_id, slot);
            return 1;
        }
    }
    return 0;
}

static int ksil_v4_get_label(AlixCartridge *self, uint64_t gid, char *buf, size_t buf_sz) {
    if (!self || !self->ctx || !buf || buf_sz == 0) return -1;
    KsilV4Ctx *ctx = (KsilV4Ctx *)self->ctx;
    uint16_t sid = gid_shard(gid);
    uint32_t loc = gid_local(gid);
    if (sid >= KSIL_MAX_SHARDS || !ctx->shards[sid].loaded) return -2;
    const KsilShardV4 *sh = &ctx->shards[sid];
    if (loc >= sh->hdr->node_cnt) return -3;

    uint64_t a = sh->soff[loc];
    uint64_t b = sh->soff[loc + 1];
    if (b < a || b > sh->m_str.size) return -4;

    size_t n = (size_t)(b - a);
    if (n >= buf_sz) n = buf_sz - 1;
    memcpy(buf, sh->str_base + a, n);
    buf[n] = '\0';
    return (int)n;
}

static int ksil_v4_get_neighbors(AlixCartridge *self, uint64_t gid, AlixEdgeHit *out, int max_out) {
    if (!self || !self->ctx || !out || max_out <= 0) return 0;
    KsilV4Ctx *ctx = (KsilV4Ctx *)self->ctx;
    uint16_t sid = gid_shard(gid);
    uint32_t loc = gid_local(gid);
    if (sid >= KSIL_MAX_SHARDS || !ctx->shards[sid].loaded) return 0;
    const KsilShardV4 *sh = &ctx->shards[sid];
    if (loc >= sh->hdr->node_cnt) return 0;

    int32_t e_idx = sh->nodes[loc].first_edge;
    int count = 0;
    while (e_idx >= 0 && (uint32_t)e_idx < sh->hdr->edge_cnt && count < max_out) {
        const KsilEdgeV4 *e = &sh->edges[e_idx];
        if (e->flags == KSIL_EDGE_VALID || e->flags == KSIL_EDGE_CONTRADICTED) {
            out[count].src_gid = gid;
            out[count].dst_gid = e->dst_global;
            out[count].rel     = e->rel;
            out[count].flags   = e->flags;
            out[count].hops    = e->hops;
            out[count].weight  = e->weight;
            out[count].hits    = e->hits;
            count++;
        }
        e_idx = e->next_edge;
    }
    return count;
}

/* Petit ensemble de hachage rapide sur pile/tas pour éviter les cycles en BFS */
#define BFS_MAX_QUEUE  16384
#define BFS_VIS_CAP    32768
#define BFS_VIS_MASK   (BFS_VIS_CAP - 1)

typedef struct {
    uint64_t gid;
    int      parent;
    uint8_t  rel;
    uint8_t  depth;
    float    score;
} BfsNode;

static int vis_insert(uint64_t *vis, uint64_t gid) {
    uint64_t k = gid + 1; /* 0 = vide */
    uint32_t idx = (uint32_t)((k * 11400714819323198485ULL) >> 49) & BFS_VIS_MASK;
    for (int i = 0; i < 64; i++) {
        if (vis[idx] == 0) { vis[idx] = k; return 1; }
        if (vis[idx] == k) return 0;
        idx = (idx + 1) & BFS_VIS_MASK;
    }
    return 0;
}

static int ksil_v4_traverse(AlixCartridge *self, uint64_t src_gid, uint64_t dst_gid,
                            int max_hops, int include_sanctuary, AlixPathResult *out) {
    if (!self || !self->ctx || !out) return -1;
    memset(out, 0, sizeof(*out));
    KsilV4Ctx *ctx = (KsilV4Ctx *)self->ctx;
    double t0 = now_us(ctx);

    if (max_hops < 1) max_hops = 1;
    if (max_hops > ALIX_MAX_PATH_HOPS) max_hops = ALIX_MAX_PATH_HOPS;

    if (src_gid == dst_gid) {
        out->found      = 1;
        out->hop_count  = 0;
        out->score      = 1.0f;
        out->nodes[0]   = src_gid;
        out->elapsed_us = now_us(ctx) - t0;
        return 1;
    }

    BfsNode  *q   = (BfsNode  *)malloc(BFS_MAX_QUEUE * sizeof(BfsNode));
    uint64_t *vis = (uint64_t *)calloc(BFS_VIS_CAP, sizeof(uint64_t));
    if (!q || !vis) { free(q); free(vis); return -2; }

    int head = 0, tail = 0;
    q[tail++] = (BfsNode){ src_gid, -1, 0, 0, 1.0f };
    vis_insert(vis, src_gid);

    int hit_idx = -1;
    int contradicted = 0;

    while (head < tail) {
        BfsNode cur = q[head];
        int cur_idx = head++;
        if (cur.depth >= max_hops) continue;

        uint16_t sid = gid_shard(cur.gid);
        uint32_t loc = gid_local(cur.gid);
        if (sid >= KSIL_MAX_SHARDS || !ctx->shards[sid].loaded) continue;
        const KsilShardV4 *sh = &ctx->shards[sid];
        if (!include_sanctuary && (sh->shard_flags & KSIL_FLAG_SANCTUARY)) continue;
        if (loc >= sh->hdr->node_cnt) continue;

        int32_t e_idx = sh->nodes[loc].first_edge;
        int deg_guard = 0;
        while (e_idx >= 0 && (uint32_t)e_idx < sh->hdr->edge_cnt && deg_guard < 512) {
            const KsilEdgeV4 *e = &sh->edges[e_idx];
            e_idx = e->next_edge;
            deg_guard++;

            if (e->flags != KSIL_EDGE_VALID && e->flags != KSIL_EDGE_CONTRADICTED) continue;
            uint64_t nxt = e->dst_global;
            uint16_t nsid = gid_shard(nxt);
            if (nsid >= KSIL_MAX_SHARDS || !ctx->shards[nsid].loaded) continue;
            if (!include_sanctuary && (ctx->shards[nsid].shard_flags & KSIL_FLAG_SANCTUARY)) continue;

            if (nxt == dst_gid) {
                if (tail < BFS_MAX_QUEUE) {
                    q[tail] = (BfsNode){ nxt, cur_idx, e->rel, (uint8_t)(cur.depth + 1), cur.score * e->weight };
                    hit_idx = tail;
                    contradicted = (e->flags == KSIL_EDGE_CONTRADICTED || e->rel == KSIL_REL_CONTREDIT);
                }
                goto done;
            }
            if (e->rel == KSIL_REL_CONTREDIT || e->flags == KSIL_EDGE_CONTRADICTED) continue;
            if (cur.depth + 1 < max_hops && tail < BFS_MAX_QUEUE && vis_insert(vis, nxt)) {
                q[tail++] = (BfsNode){ nxt, cur_idx, e->rel, (uint8_t)(cur.depth + 1), cur.score * e->weight };
            }
        }
    }

done:
    if (hit_idx >= 0) {
        int hops = q[hit_idx].depth;
        out->found        = 1;
        out->contradicted = contradicted;
        out->hop_count    = hops;
        out->score        = q[hit_idx].score;
        int k = hit_idx;
        for (int i = hops; i >= 0; i--) {
            out->nodes[i] = q[k].gid;
            if (i > 0) out->rels[i - 1] = q[k].rel;
            k = q[k].parent;
        }
    }
    free(q);
    free(vis);
    out->elapsed_us = now_us(ctx) - t0;
    return out->found;
}

ALIX_API AlixCartridge *alix_cart_ksil_v4_create(void) {
    AlixCartridge *c = (AlixCartridge *)calloc(1, sizeof(AlixCartridge));
    if (!c) return NULL;
    c->name          = "ksil_v4_mmap";
    c->kind          = ALIX_CART_GRAPH;
    c->open          = ksil_v4_open;
    c->close         = ksil_v4_close;
    c->stats         = ksil_v4_stats;
    c->find_node     = ksil_v4_find_node;
    c->get_label     = ksil_v4_get_label;
    c->get_neighbors = ksil_v4_get_neighbors;
    c->traverse      = ksil_v4_traverse;
    return c;
}
