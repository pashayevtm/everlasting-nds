#include "gfx.h"
#include <string.h>
static uint32_t r32(const uint8_t *p) { return p[0] | (p[1] << 8) | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24); }
static uint16_t r16(const uint8_t *p) { return (uint16_t)(p[0] | (p[1] << 8)); }

static int mem_read(void *ctx, uint32_t off, void *dst, uint32_t n) { memcpy(dst, (const uint8_t *)ctx + off, n); return 1; }
int gfx_init_src(Gfx *g, GfxRead rd, void *ctx) {
    uint8_t h[8];
    memset(g->slot, 0, sizeof g->slot); g->bg = 0; g->bgname[0] = 0; g->bg_changed = 0;
    g->rd = rd; g->ctx = ctx; g->n = 0;
    if (!rd(ctx, 0, h, 8) || memcmp(h, "ESA1", 4)) return 0;
    g->n = r32(h + 4);
    if (g->n > GFX_MAX_ASSETS) return 0;
    return g->n == 0 || rd(ctx, 8, g->index, 32 * g->n);
}
int gfx_init(Gfx *g, const uint8_t *pack) { return gfx_init_src(g, mem_read, (void *)pack); }

/* PackBits: c<128 -> c+1 литералов; c>=128 -> повтор следующего байта (c-126) раз. 1 = ровно dn байт получено. */
static int unrle(const uint8_t *src, uint32_t sn, uint8_t *dst, uint32_t dn) {
    uint32_t si = 0, di = 0;
    while (si < sn) {
        uint8_t c = src[si++];
        if (c < 128) { uint32_t n = c + 1u; if (si + n > sn || di + n > dn) return 0; memcpy(dst + di, src + si, n); si += n; di += n; }
        else { uint32_t n = c - 126u; if (si >= sn || di + n > dn) return 0; memset(dst + di, src[si++], n); di += n; }
    }
    return di == dn;
}
/* Загружает ассет по ключу в buf; 0 если нет/не влезает/ошибка чтения. */
static const uint8_t *load(Gfx *g, const char *key, uint8_t *buf, uint32_t cap) {
    for (uint32_t i = 0; i < g->n; i++) {
        const uint8_t *e = g->index + 32 * i;
        if (strncmp((const char *)e, key, 24)) continue;
        uint32_t off = r32(e + 24), size = r32(e + 28);
        if (size < 8 || size > GFX_SPR_BYTES || !g->rd(g->ctx, off, g->tmp, size)) return 0;
        const uint8_t *t = g->tmp; uint32_t w = r16(t), h = r16(t + 2), n = r16(t + 4), flags = r16(t + 6);
        uint32_t head = 8 + 2 * n, total = head + w * h;
        if (total > cap) return 0;
        if (flags & 2) {                              /* RLE: заголовок и палитра как есть, пиксели распаковать */
            if (size < head) return 0;
            memcpy(buf, t, head);
            if (!unrle(t + head, size - head, buf + head, w * h)) return 0;
        } else { if (size < total) return 0; memcpy(buf, t, total); }
        return buf;
    }
    return 0;
}
static void key_of(char *dst, const char *a, const char *sep, const char *b) {
    size_t n = 0; const char *s;
    for (s = a; *s && n < 23; s++) dst[n++] = *s == ' ' ? '_' : *s;
    for (s = sep; *s && n < 23; s++) dst[n++] = *s;
    for (s = b; *s && n < 23; s++) dst[n++] = *s == ' ' ? '_' : *s;
    dst[n] = 0;
}
void gfx_bg(Gfx *g, const char *name) {
    char k[24]; strncpy(g->bgname, name, 23); g->bgname[23] = 0; g->bg_changed = 1;
    memset(g->slot, 0, sizeof g->slot);                 /* как в Ren'Py: scene убирает все спрайты */
    key_of(k, name, "", ""); g->bg = load(g, k, g->bgbuf, GFX_BG_BYTES);
}
void gfx_show(Gfx *g, const char *ch, const char *pose) {
    char k[24]; key_of(k, ch, pose[0] ? "_" : "", pose);
    int idx = -1;
    for (int i = 0; i < GFX_SLOTS; i++) {
        if (g->slot[i].ch[0] && !strncmp(g->slot[i].ch, ch, 23)) { idx = i; break; }
        if (!g->slot[i].ch[0] && idx < 0) idx = i;
    }
    if (idx < 0) return;
    GfxSlot *s = &g->slot[idx];
    strncpy(s->ch, ch, 23); strncpy(s->pose, pose, 23);
    s->img = load(g, k, g->sbuf[idx], GFX_SPR_BYTES);
}
void gfx_hide(Gfx *g, const char *ch) {
    for (int i = 0; i < GFX_SLOTS; i++)
        if (!strncmp(g->slot[i].ch, ch, 23)) memset(&g->slot[i], 0, sizeof g->slot[i]);
}
static void blit(uint16_t *dst, const uint8_t *img, int x0, int y0) {
    int w = r16(img), h = r16(img + 2), n = r16(img + 4), tr = r16(img + 6) & 1;
    const uint8_t *pal = img + 8, *px = pal + 2 * n;
    for (int y = 0; y < h; y++) {
        int yy = y0 + y; if (yy < 0 || yy >= GFX_H) continue;
        for (int x = 0; x < w; x++) {
            int xx = x0 + x; uint8_t i = px[y * w + x];
            if (xx < 0 || xx >= GFX_W || (tr && !i)) continue;
            dst[yy * GFX_W + xx] = r16(pal + 2 * i);
        }
    }
}
void gfx_render(const Gfx *g, uint16_t *dst) {
    if (g->bg) blit(dst, g->bg, 0, 0);
    else for (int i = 0; i < GFX_W * GFX_H; i++) dst[i] = 0x8000 | 0x2108;       /* нет фона: серый */
    int cnt = 0, k = 0;
    for (int i = 0; i < GFX_SLOTS; i++) if (g->slot[i].ch[0] && g->slot[i].img) cnt++;
    for (int i = 0; i < GFX_SLOTS; i++) {
        if (!g->slot[i].ch[0] || !g->slot[i].img) continue;
        const uint8_t *im = g->slot[i].img; int w = r16(im), h = r16(im + 2);
        int cx = GFX_W * (++k) / (cnt + 1);
        blit(dst, im, cx - w / 2, GFX_H - h);
    }
}
void gfx_save(const Gfx *g, GfxSaved *s) {
    memset(s, 0, sizeof *s); memcpy(s->bg, g->bgname, 24);
    for (int i = 0; i < GFX_SLOTS; i++) { memcpy(s->ch[i], g->slot[i].ch, 24); memcpy(s->pose[i], g->slot[i].pose, 24); }
}
void gfx_restore(Gfx *g, const GfxSaved *s) {
    memset(g->slot, 0, sizeof g->slot); g->bg = 0; g->bgname[0] = 0;
    if (s->bg[0]) gfx_bg(g, s->bg);
    for (int i = 0; i < GFX_SLOTS; i++) if (s->ch[i][0]) gfx_show(g, s->ch[i], s->pose[i]);
}
void gfx_blend(uint16_t *dst, const uint16_t *a, const uint16_t *b, int t, int max) {
    for (int i = 0; i < GFX_W * GFX_H; i++) {
        uint16_t p = a[i], q = b[i], o = 0x8000;
        for (int sh = 0; sh < 15; sh += 5) {
            int ca = (p >> sh) & 31, cb = (q >> sh) & 31;
            o |= (uint16_t)(((ca * (max - t) + cb * t) / max) << sh);
        }
        dst[i] = o;
    }
}
