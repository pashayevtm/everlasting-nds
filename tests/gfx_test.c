// gcc tests/gfx_test.c engine/gfx.c -Iengine -o /tmp/gt && /tmp/gt assets_raw.bin assets_rle.bin out.ppm
#include <stdio.h>
#include <string.h>
#include "gfx.h"
static int file_read(void *ctx, uint32_t off, void *dst, uint32_t n) { FILE *f = ctx; return fseek(f, off, SEEK_SET) == 0 && fread(dst, 1, n, f) == n; }
static Gfx GM, GF;                       /* память / файл */
static uint8_t pack[1 << 22];
static uint16_t fbm[GFX_W * GFX_H], fbf[GFX_W * GFX_H];
static void scene(Gfx *g) { gfx_bg(g, "bg ext_camp_gates_day"); gfx_show(g, "sl", "normal"); gfx_show(g, "mi", "smile"); gfx_show(g, "xx", "none"); }
#define FAIL(m) do { puts("FAIL " m); return 1; } while (0)
int main(int argc, char **argv) {
    if (argc < 4) return 2;
    FILE *r = fopen(argv[1], "rb"), *f = fopen(argv[2], "rb"); if (!r || !f || !fread(pack, 1, sizeof pack, r)) return 2;
    fseek(r, 0, SEEK_END); fseek(f, 0, SEEK_END); long szr = ftell(r), szf = ftell(f); rewind(f);
    if (szf >= szr) FAIL("RLE-пак не меньше сырого");
    if (!gfx_init(&GM, pack)) FAIL("init память");
    if (!gfx_init_src(&GF, file_read, f)) FAIL("init файл");
    scene(&GM); scene(&GF); gfx_render(&GM, fbm); gfx_render(&GF, fbf);
    if (memcmp(fbm, fbf, sizeof fbm)) FAIL("RLE через файл даёт другую картинку, чем сырой пак в памяти");
    /* scene (смена фона) убирает спрайты, как в Ren'Py */
    gfx_bg(&GF, "bg ext_camp_gates_day"); { int n = 0; for (int i = 0; i < GFX_SLOTS; i++) n += GF.slot[i].ch[0] != 0; if (n) FAIL("gfx_bg не очистил спрайты"); }
    scene(&GF); gfx_render(&GF, fbf);
    /* save/restore сцены */
    GfxSaved sv; gfx_save(&GF, &sv); gfx_restore(&GF, &sv); gfx_render(&GF, fbf);
    if (memcmp(fbm, fbf, sizeof fbm)) FAIL("restore меняет картинку");
    gfx_hide(&GF, "sl"); gfx_render(&GF, fbf);
    if (!memcmp(fbm, fbf, sizeof fbm)) FAIL("hide не убрал спрайт");
    FILE *o = fopen(argv[3], "wb"); fprintf(o, "P6\n256 192\n255\n");
    for (int i = 0; i < GFX_W * GFX_H; i++) { int c = fbm[i]; fputc((c & 31) << 3, o); fputc(((c >> 5) & 31) << 3, o); fputc(((c >> 10) & 31) << 3, o); }
    fclose(o);
    static uint16_t A[GFX_W * GFX_H], B[GFX_W * GFX_H], D[GFX_W * GFX_H];
    for (int i = 0; i < GFX_W * GFX_H; i++) { A[i] = 0x8000 | 31; B[i] = 0x8000; }
    gfx_blend(D, A, B, 0, 16);  if (D[5] != A[5]) FAIL("blend t=0");
    gfx_blend(D, A, B, 16, 16); if (D[5] != B[5]) FAIL("blend t=max");
    gfx_blend(D, A, B, 8, 16);  if ((D[5] & 31) != 15 || (D[5] >> 5 & 31) != 0 || !(D[5] & 0x8000)) FAIL("blend mid");
    printf("ok, ассетов %u: raw=%ld байт, rle=%ld байт, картинки совпали, scene чистит спрайты, save/restore, blend\n", GM.n, szr, szf); return 0;
}
