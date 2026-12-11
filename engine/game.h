#ifndef ENGINE_GAME_INCLUDED
#define ENGINE_GAME_INCLUDED
#include "vm.h"
#include "gfx.h"
#define HIST_N 32
#define READ_BYTES 8192
typedef struct { char name[32]; char text[384]; uint8_t has_name; } HistEntry;
typedef struct { uint32_t magic, version; VMSave vm; GfxSaved gfx; uint32_t sum; } SaveBlob;
typedef struct {
    VM vm; Gfx gfx; uint8_t read[READ_BYTES];
    HistEntry hist[HIST_N]; int hcount, hhead; int scene_dirty;
    char tbuf[512], cbuf[8][160];
} Game;
int game_init(Game *g, const uint8_t *script, uint32_t size, const uint8_t *pack);
int game_init_src(Game *g, const uint8_t *script, uint32_t size, GfxRead rd, void *ctx);
int game_next(Game *g, Event *e);
void game_choose(Game *g, int i);
int hist_get(const Game *g, int back, HistEntry *out);
void game_save(const Game *g, SaveBlob *b);
int game_load(Game *g, const SaveBlob *b);
int game_save_valid(const SaveBlob *b);
int game_auto_frames(const char *text);
#endif
