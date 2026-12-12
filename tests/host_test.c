// gcc tests/host_test.c engine/game.c engine/vm.c engine/gfx.c -Iengine -o /tmp/ht && /tmp/ht script.bin [выборы через запятую, напр. 0,1]
// Прогон сценария через слой Game (с разворотом [переменных]); печатает журнал событий.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "game.h"
static uint8_t buf[1 << 20]; static Game G;
static const uint8_t EMPTY_PACK[8] = { 'E', 'S', 'A', '2', 0, 0, 0, 0 };
int main(int argc, char **argv) {
    FILE *f = fopen(argv[1], "rb"); if (!f) return 2;
    uint32_t n = (uint32_t)fread(buf, 1, sizeof buf, f); fclose(f);
    const char *p = argc > 2 ? argv[2] : "0";
    if (!game_init(&G, buf, n, EMPTY_PACK)) { puts("bad format"); return 1; }
    Event e;
    while (game_next(&G, &e)) {
        if (G.scene_dirty) {
            printf("SCENE bg=%s slots=", G.gfx.bgname);
            for (int i = 0; i < GFX_SLOTS; i++) if (G.gfx.slot[i].ch[0]) printf("[%s:%s%s%s]", G.gfx.slot[i].ch, G.gfx.slot[i].pose, G.gfx.slot[i].pos[0] ? "@" : "", G.gfx.slot[i].pos);
            puts(""); G.scene_dirty = 0;
        }
        switch (e.type) {
        case EV_SAY: printf("SAY [%s] %s\n", e.a ? e.a : "-", e.b); break;
        case EV_MUSIC: printf("MUSIC %s\n", e.a); break;
        case EV_SFX: printf("SFX %s\n", e.a); break;
        case EV_MENU: {
            for (int i = 0; i < e.n; i++) printf("CHOICE %d: %s\n", i, e.choice[i]);
            char *end; long pick = strtol(p, &end, 10); if (end == p) pick = 0; else { p = end; if (*p == ',') p++; }
            printf("-> pick %ld\n", pick); game_choose(&G, (int)pick); break;
        }
        default: break;
        }
    }
    if (G.scene_dirty) { printf("SCENE bg=%s slots=", G.gfx.bgname); for (int i = 0; i < GFX_SLOTS; i++) if (G.gfx.slot[i].ch[0]) printf("[%s:%s%s%s]", G.gfx.slot[i].ch, G.gfx.slot[i].pose, G.gfx.slot[i].pos[0] ? "@" : "", G.gfx.slot[i].pos); puts(""); }
    puts("END"); return 0;
}
