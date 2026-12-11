// gcc tests/game_test.c engine/game.c engine/vm.c engine/gfx.c -Iengine -o /tmp/gm && /tmp/gm script.bin assets.bin
#include <stdio.h>
#include <string.h>
#include "game.h"
static uint8_t S[1 << 20], A[1 << 22]; static Game G, G2;
static int rd(const char *p, uint8_t *b, size_t n) { FILE *f = fopen(p, "rb"); if (!f) return 0; int r = (int)fread(b, 1, n, f); fclose(f); return r; }
static int fails;
#define CHECK(c, m) do { if (!(c)) { printf("FAIL: %s\n", m); fails++; } else printf("ok: %s\n", m); } while (0)
/* прогон до конца, выбор 0; пишет в out все реплики; save_at - после какой реплики сохранить */
static void run(Game *g, char *out, int save_at, SaveBlob *sb) {
    Event e; int n = 0; out[0] = 0;
    while (game_next(g, &e)) {
        if (e.type == EV_SAY) { strcat(out, e.b); strcat(out, "|"); if (++n == save_at) game_save(g, sb); }
        if (e.type == EV_MENU) game_choose(g, 0);
    }
}
int main(int argc, char **argv) {
    (void)argc; int ns = rd(argv[1], S, sizeof S); rd(argv[2], A, sizeof A);
    static char full[8192], tail[8192], again[8192]; SaveBlob sb;
    CHECK(game_init(&G, S, ns, A), "init");
    run(&G, full, 3, &sb);
    CHECK(strlen(full) > 50, "прогон дал реплики");
    CHECK(G.hcount > 0, "история заполнена");
    HistEntry h; CHECK(hist_get(&G, 0, &h) && strstr(h.text, "Конец"), "последняя запись истории");
    /* загрузка на втором экземпляре: должна воспроизвести ту же реплику №3 и остаток */
    CHECK(game_init(&G2, S, ns, A), "init 2");
    CHECK(game_load(&G2, &sb), "load ok");
    run(&G2, again, 0, &sb);
    const char *p = full; for (int i = 0; i < 2; i++) p = strchr(p, '|') + 1;     /* пропустить 2 реплики */
    CHECK(!strcmp(again, p), "после загрузки хвост совпадает (реплика №3 показана снова)");
    /* строковые переменные переживают save/load: сохраняемся на 1-й реплике, где есть [pname] */
    { static Game G3; static char t1[8192], t2[8192]; SaveBlob s1; game_init(&G3, S, ns, A); run(&G3, t1, 1, &s1);
      game_init(&G3, S, ns, A); CHECK(game_load(&G3, &s1), "load (строковые переменные)");
      Event ev; CHECK(game_next(&G3, &ev) && ev.type == EV_SAY && strstr(ev.b, "Семён"), "[pname] восстановлен после загрузки"); (void)t2; }
    /* повреждённое сохранение */
    CHECK(game_save_valid(&sb), "game_save_valid: целый save");
    SaveBlob bad = sb; bad.vm.vars[0] ^= 1; CHECK(!game_load(&G2, &bad) && !game_save_valid(&bad), "битый save отвергнут");
    /* прочитанное: второй проход по тем же репликам */
    Event e; game_init(&G2, S, ns, A); memcpy(G2.read, G.read, sizeof G.read);
    int allread = 1, cnt = 0;
    while (game_next(&G2, &e)) { if (e.type == EV_SAY) { cnt++; if (!e.was_read) allread = 0; } if (e.type == EV_MENU) game_choose(&G2, 0); }
    CHECK(cnt > 0 && allread, "прочитанные реплики помечены");
    CHECK(game_auto_frames("абв") == 69, "авто-таймер");
    (void)tail; printf(fails ? "ПРОВАЛЕНО %d\n" : "ВСЁ ОК\n", fails); return fails != 0;
}
