// Сценарий и ассеты читаются из файлов (по частям, страница кода маленькая) - журнал событий совпадает с чтением из памяти.
// gcc -DVM_PAGE=96 tests/stream_test.c engine/game.c engine/vm.c engine/gfx.c -Iengine -o /tmp/st && /tmp/st script.bin assets.bin
#include <stdio.h>
#include <string.h>
#include "game.h"
static int frd(void *ctx, uint32_t off, void *dst, uint32_t n) { FILE *f = ctx; return fseek(f, (long)off, SEEK_SET) == 0 && fread(dst, 1, n, f) == n; }
static uint8_t SB[1 << 20], AB[1 << 22]; static Game GM, GF; static char a[1 << 16], b[1 << 16];
static void run(Game *g, char *out) {
    Event e; out[0] = 0;
    while (game_next(g, &e)) {
        if (e.type == EV_SAY) { strcat(out, e.a ? e.a : "-"); strcat(out, ":"); strcat(out, e.b); strcat(out, "|"); }
        if (e.type == EV_MENU) { for (int i = 0; i < e.n; i++) { strcat(out, "#"); strcat(out, e.choice[i]); } game_choose(g, e.n - 1); }
    }
}
int main(int argc, char **argv) {
    if (argc < 3) return 2;
    FILE *fs = fopen(argv[1], "rb"), *fa = fopen(argv[2], "rb"); if (!fs || !fa) return 2;
    uint32_t ns = (uint32_t)fread(SB, 1, sizeof SB, fs); fread(AB, 1, sizeof AB, fa);
    if (!game_init(&GM, SB, ns, AB)) { puts("FAIL init память"); return 1; }
    if (!game_init_files(&GF, frd, fs, ns, frd, fa)) { puts("FAIL init файлы"); return 1; }
    run(&GM, a); run(&GF, b);
    if (strlen(a) < 100 || strcmp(a, b)) { printf("FAIL: потоковое чтение отличается (%zu vs %zu)\n", strlen(a), strlen(b)); return 1; }
    printf("ok: потоковое чтение (страница %d байт) совпадает с памятью, %zu байт журнала\n", VM_PAGE, strlen(a)); return 0;
}
