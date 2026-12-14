// Случайные прохождения сценария для проверки охвата и тупиков: gcc ... && /tmp/ex script.bin [запусков] [seed]
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "game.h"
static uint8_t buf[1 << 23]; static Game G; static uint8_t seen[1 << 17];
static const uint8_t EMPTY_PACK[8] = { 'E', 'S', 'A', '2', 0, 0, 0, 0 };
static uint32_t rng = 1; static uint32_t rnd(void) { rng ^= rng << 13; rng ^= rng >> 17; rng ^= rng << 5; return rng; }
int main(int argc, char **argv) {
    FILE *f = fopen(argv[1], "rb"); if (!f) return 2; uint32_t n = (uint32_t)fread(buf, 1, sizeof buf, f); fclose(f);
    int runs = argc > 2 ? atoi(argv[2]) : 100; if (argc > 3) rng = (uint32_t)atoi(argv[3]) | 1;
    int limit_hits = 0, ends = 0, total_say = 0; uint32_t endings[64]; int nend = 0;
    for (int r = 0; r < runs; r++) {
        if (!game_init(&G, buf, n, EMPTY_PACK)) { puts("bad format"); return 1; }
        Event e; long steps = 0; uint32_t last = 0; int hit = 0;
        while (game_next(&G, &e)) {
            if (++steps > 300000) { hit = 1; break; }
            if (e.type == EV_SAY) { last = e.id; total_say++; if (e.id < (1u << 20)) seen[e.id >> 3] |= (uint8_t)(1u << (e.id & 7)); }
            if (e.type == EV_MENU) game_choose(&G, (int)(rnd() % (uint32_t)e.n));
        }
        if (hit) { limit_hits++; printf("LIMIT_AT say=%u pc=%u\n", last, G.vm.ev_pc); } else { ends++; int k; for (k = 0; k < nend; k++) if (endings[k] == last) break; if (k == nend && nend < 64) endings[nend++] = last; }
    }
    int distinct = 0; for (int i = 0; i < (1 << 17); i++) for (int b = 0; b < 8; b++) distinct += (seen[i] >> b) & 1;
    printf("RUNS %d ENDED %d LIMIT %d DISTINCT_SAY %d ENDINGS %d\n", runs, ends, limit_hits, distinct, nend);
    for (int k = 0; k < nend; k++) printf("END_AT %u\n", endings[k]);
    if (argc > 4) { FILE *o = fopen(argv[4], "wb"); if (o) { fwrite(seen, 1, sizeof seen, o); fclose(o); } }
    return 0;
}
