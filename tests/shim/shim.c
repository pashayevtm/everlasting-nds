#include "nds.h"
#include <stdlib.h>
#include <string.h>
#include <ctype.h>
#undef fopen            /* ниже нужен настоящий fopen, иначе рекурсия */
/* Переменные окружения: ES_ROOT (корень проекта, для nitro:/), ES_SCRIPT (файл сценария ввода), ES_OUT (префикс файлов скриншотов) */
uint16_t BG_PALETTE_SUB[256];
static uint16_t topfb[256 * 192]; static uint8_t subfb[256 * 192];
static uint32_t cur_keys; static touchPosition cur_touch; static int wait_n; static FILE *scr; static int calls;

void videoSetMode(int m) { (void)m; } void videoSetModeSub(int m) { (void)m; }
void vramSetBankA(int b) { (void)b; } void vramSetBankC(int b) { (void)b; }
int bgInit(int l, BgType t, BgSize s, int a, int b) { (void)l; (void)t; (void)s; (void)a; (void)b; return 0; }
int bgInitSub(int l, BgType t, BgSize s, int a, int b) { (void)l; (void)t; (void)s; (void)a; (void)b; return 1; }
void *bgGetGfxPtr(int id) { return id == 0 ? (void *)topfb : (void *)subfb; }
void dmaCopy(const void *s, void *d, uint32_t n) { memcpy(d, s, n); }
void swiWaitForVBlank(void) {}
int fatInitDefault(void) { return 1; }
int nitroFSInit(const char *p) { (void)p; return 1; }
FILE *shim_fopen(const char *path, const char *mode) {
    if (!strncmp(path, "nitro:/", 7)) { char b[512]; const char *r = getenv("ES_ROOT"); snprintf(b, sizeof b, "%s/nitrofs/%s", r ? r : ".", path + 7); return fopen(b, mode); }
    return fopen(path, mode);
}
static void shot(const char *name) {
    const char *o = getenv("ES_OUT"); char p[512]; snprintf(p, sizeof p, "%s_%s.ppm", o ? o : "shot", name);
    FILE *f = fopen(p, "wb"); if (!f) return;
    fprintf(f, "P6\n256 384\n255\n");
    for (int i = 0; i < 256 * 192; i++) { int c = topfb[i]; fputc((c & 31) << 3, f); fputc(((c >> 5) & 31) << 3, f); fputc(((c >> 10) & 31) << 3, f); }
    for (int i = 0; i < 256 * 192; i++) { int c = BG_PALETTE_SUB[subfb[i]]; fputc((c & 31) << 3, f); fputc(((c >> 5) & 31) << 3, f); fputc(((c >> 10) & 31) << 3, f); }
    fclose(f);
}
static uint32_t keyname(const char *k) {
    static const struct { const char *n; uint32_t v; } t[] = { {"A",1},{"B",2},{"SELECT",4},{"START",8},{"UP",64},{"DOWN",128},{"R",256},{"X",1024},{"Y",2048} };
    for (unsigned i = 0; i < sizeof t / sizeof *t; i++) if (!strcmp(t[i].n, k)) return t[i].v;
    fprintf(stderr, "неизвестная клавиша %s\n", k); exit(2);
}
/* Сценарий ввода (по одной команде на строку): key A | tap X Y | wait N | shot имя | end */
void scanKeys(void) {
    cur_keys = 0;
    if (++calls > 5000) { fprintf(stderr, "превышен лимит итераций\n"); exit(3); }
    if (wait_n > 0) { wait_n--; return; }
    if (!scr) { const char *s = getenv("ES_SCRIPT"); scr = s ? fopen(s, "r") : 0; if (!scr) { fprintf(stderr, "нет ES_SCRIPT\n"); exit(2); } }
    char line[256], a[64], b[64]; int x, y;
    while (fgets(line, sizeof line, scr)) {
        if (sscanf(line, "key %63s", a) == 1) { cur_keys = keyname(a); return; }
        if (sscanf(line, "tap %d %d", &x, &y) == 2) { cur_keys = KEY_TOUCH; cur_touch.px = x; cur_touch.py = y; return; }
        if (sscanf(line, "wait %d", &x) == 1) { wait_n = x; return; }
        if (sscanf(line, "shot %63s", b) == 1) { shot(b); continue; }
        if (!strncmp(line, "end", 3)) exit(0);
    }
    exit(0);
}
uint32_t keysDown(void) { return cur_keys; }
void touchRead(touchPosition *t) { *t = cur_touch; }
