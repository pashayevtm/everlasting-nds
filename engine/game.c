#include "game.h"
#include <string.h>
#include <stddef.h>
#define SAVE_MAGIC 0x31564153u   /* "SAV1" */
#define SAVE_VERSION 5
int game_init_src(Game *g, const uint8_t *script, uint32_t size, GfxRead rd, void *ctx) {
    memset(g, 0, sizeof *g);
    return vm_init(&g->vm, script, size) && gfx_init_src(&g->gfx, rd, ctx);
}
int game_init_files(Game *g, VMRead srd, void *sctx, uint32_t ssize, GfxRead rd, void *ctx) {
    memset(g, 0, sizeof *g);
    return vm_init_src(&g->vm, srd, sctx, ssize) && gfx_init_src(&g->gfx, rd, ctx);
}
int game_init(Game *g, const uint8_t *script, uint32_t size, const uint8_t *pack) {
    memset(g, 0, sizeof *g);
    return vm_init(&g->vm, script, size) && gfx_init(&g->gfx, pack);
}
static void hist_push(Game *g, const Event *e) {
    HistEntry *h = &g->hist[g->hhead]; memset(h, 0, sizeof *h);
    if (e->a) { strncpy(h->name, e->a, sizeof h->name - 1); h->has_name = 1; }
    strncpy(h->text, e->b ? e->b : "", sizeof h->text - 1);
    g->hhead = (g->hhead + 1) % HIST_N; if (g->hcount < HIST_N) g->hcount++;
}
/* [строковая переменная] хранится в байткоде как 0x01 + 2 символа индекса; разворачиваем в буфер */
static const char *expand(Game *g, const char *s, char *out, int cap) {
    if (!s) return s;
    const char *p = s; while (*p && *p != 1) p++;
    if (!*p) return s;
    int n = 0;
    for (p = s; *p && n < cap - 1; p++) {
        if (*p == 1 && p[1] && p[2]) {
            const char *v = vm_svar(&g->vm, ((p[1] - 0x30) << 4) | (p[2] - 0x30));
            while (*v && n < cap - 1) out[n++] = *v++;
            p += 2;
        } else out[n++] = *p;
    }
    out[n] = 0; return out;
}
int game_next(Game *g, Event *e) {
    while (vm_next(&g->vm, e)) {
        switch (e->type) {
        case EV_BG:   gfx_bg(&g->gfx, e->a); g->scene_dirty = 1; continue;
        case EV_SHOW: gfx_show(&g->gfx, e->a, e->b ? e->b : "", e->c); g->scene_dirty = 1; continue;
        case EV_HIDE: gfx_hide(&g->gfx, e->a); g->scene_dirty = 1; continue;
        case EV_SAY: {
            uint8_t *byte = &g->read[(e->id >> 3) & (READ_BYTES - 1)], bit = (uint8_t)(1u << (e->id & 7));
            e->b = expand(g, e->b, g->tbuf, sizeof g->tbuf);
            e->was_read = (*byte & bit) != 0; *byte |= bit; hist_push(g, e); return 1;
        }
        case EV_MENU: for (int i = 0; i < e->n; i++) e->choice[i] = expand(g, e->choice[i], g->cbuf[i], sizeof g->cbuf[i]); return 1;
        default: return 1;
        }
    }
    return 0;
}
void game_choose(Game *g, int i) { vm_choose(&g->vm, i); }
int hist_get(const Game *g, int back, HistEntry *out) {
    if (back < 0 || back >= g->hcount) return 0;
    *out = g->hist[(g->hhead - 1 - back + 2 * HIST_N) % HIST_N]; return 1;
}
static uint32_t sum_of(const SaveBlob *b) {
    const uint8_t *p = (const uint8_t *)b; uint32_t a = 1, s = 0;
    for (size_t i = 0; i < offsetof(SaveBlob, sum); i++) { a = (a + p[i]) % 65521; s = (s + a) % 65521; }
    return (s << 16) | a;
}
void game_save(const Game *g, SaveBlob *b) {
    memset(b, 0, sizeof *b); b->magic = SAVE_MAGIC; b->version = SAVE_VERSION;
    vm_save(&g->vm, &b->vm); gfx_save(&g->gfx, &b->gfx); b->sum = sum_of(b);
}
int game_save_valid(const SaveBlob *b) { return b->magic == SAVE_MAGIC && b->version == SAVE_VERSION && b->sum == sum_of(b); }
int game_load(Game *g, const SaveBlob *b) {
    if (b->magic != SAVE_MAGIC || b->version != SAVE_VERSION || b->sum != sum_of(b) || b->vm.pc >= g->vm.size) return 0;
    vm_load(&g->vm, &b->vm); gfx_restore(&g->gfx, &b->gfx);
    g->hcount = g->hhead = 0; g->scene_dirty = 1; return 1;
}
int game_auto_frames(const char *text) {
    int n = 0; for (const char *s = text; s && *s; s++) if (((unsigned char)*s & 0xC0) != 0x80) n++;
    return 60 + 3 * n;               /* ~1 с + 3 кадра на символ */
}
int game_persist_merge(Game *g, int16_t profile[VM_PERSIST]) {
    int changed = 0;
    for (int i = 0; i < VM_PERSIST; i++) {
        int16_t m = g->vm.vars[i] > profile[i] ? g->vm.vars[i] : profile[i];
        if (m != profile[i]) { profile[i] = m; changed = 1; }
        g->vm.vars[i] = m;
    }
    return changed;
}
