#include "text.h"
#include <string.h>
static uint32_t u16(const uint8_t *p) { return p[0] | (p[1] << 8); }
void text_init(Text *t, const uint8_t *font, uint8_t *fb, int w, int h) { t->font = font; t->fb = fb; t->w = w; t->h = h; t->dry = 0; }
void text_clear(Text *t, uint8_t c) { memset(t->fb, c, (size_t)t->w * t->h); }
int text_line_height(const Text *t) { return t->font[2] + 1; }

static uint32_t next_cp(const char **ps) {
    const uint8_t *s = (const uint8_t *)*ps; uint32_t c = *s++;
    if (c >= 0xF0 && s[0]) { c = ((c & 7) << 18) | ((s[0] & 63) << 12) | ((s[1] & 63) << 6) | (s[2] & 63); s += 3; }
    else if (c >= 0xE0 && s[0]) { c = ((c & 15) << 12) | ((s[0] & 63) << 6) | (s[1] & 63); s += 2; }
    else if (c >= 0xC0 && s[0]) { c = ((c & 31) << 6) | (s[0] & 63); s += 1; }
    *ps = (const char *)s; return c;
}
/* возвращает указатель на запись глифа (ширина + строки) или 0 */
static const uint8_t *glyph(const Text *t, uint32_t cp) {
    int n = u16(t->font), H = t->font[2], lo = 0, hi = n - 1;
    const uint8_t *cps = t->font + 4, *recs = cps + 2 * n;
    while (lo <= hi) {
        int m = (lo + hi) / 2; uint32_t c = u16(cps + 2 * m);
        if (c == cp) return recs + (size_t)m * (1 + 2 * H);
        if (c < cp) lo = m + 1; else hi = m - 1;
    }
    return cp == '?' ? 0 : glyph(t, '?');
}
static int adv(const Text *t, uint32_t cp) { const uint8_t *g = glyph(t, cp); return g ? g[0] : 4; }
static int span_w(const Text *t, const char *s, const char *e) {
    int w = 0; while (s < e) w += adv(t, next_cp(&s)); return w;
}
static void put(Text *t, uint32_t cp, int x, int y, uint8_t col) {
    if (t->dry) return;
    const uint8_t *g = glyph(t, cp); if (!g) return;
    int H = t->font[2], w = g[0];
    for (int r = 0; r < H; r++) {
        int yy = y + r; if (yy < 0 || yy >= t->h) continue;
        uint32_t bits = u16(g + 1 + 2 * r);
        for (int c = 0; c < w; c++) {
            int xx = x + c;
            if ((bits & (0x8000u >> c)) && xx >= 0 && xx < t->w) t->fb[yy * t->w + xx] = col;
        }
    }
}
static void draw_span(Text *t, const char *s, const char *e, int x, int y, uint8_t col) {
    while (s < e) { uint32_t cp = next_cp(&s); put(t, cp, x, y, col); x += adv(t, cp); }
}
int text_draw(Text *t, const char *s, int x, int y, int maxw, uint8_t col) {
    int lh = text_line_height(t), cx = 0, sp = adv(t, ' ');
    while (*s) {
        if (*s == '\n') { y += lh; cx = 0; s++; continue; }
        if (*s == ' ') { cx += sp; s++; continue; }
        const char *e = s; while (*e && *e != ' ' && *e != '\n') e++;
        int ww = span_w(t, s, e);
        if (cx > 0 && cx + ww > maxw) { y += lh; cx = 0; }
        while (ww > maxw) {                      /* слово длиннее строки: рвём по символам */
            const char *p = s; int acc = 0;
            while (p < e) { const char *q = p; uint32_t cp = next_cp(&q); int a = adv(t, cp); if (acc + a > maxw) break; acc += a; p = q; }
            if (p == s) break;
            draw_span(t, s, p, x + cx, y, col); y += lh; cx = 0; s = p; ww = span_w(t, s, e);
        }
        draw_span(t, s, e, x + cx, y, col); cx += ww; s = e;
    }
    return y + lh;
}
int text_height(Text *t, const char *s, int maxw) {
    t->dry = 1; int y = text_draw(t, s, 0, 0, maxw, 0); t->dry = 0; return y;
}
void text_fill(Text *t, int x, int y, int w, int h, uint8_t col) {
    for (int yy = y < 0 ? 0 : y; yy < y + h && yy < t->h; yy++)
        for (int xx = x < 0 ? 0 : x; xx < x + w && xx < t->w; xx++) t->fb[yy * t->w + xx] = col;
}
