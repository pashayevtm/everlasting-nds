#ifndef ENGINE_GAME_INCLUDED
#define ENGINE_GAME_INCLUDED
#include "vm.h"
#include "gfx.h"
#define HIST_N 32
#define READ_BYTES 16384           /* 131072 реплик */
typedef struct { char name[32]; char text[VM_STR]; uint8_t has_name; } HistEntry;   /* копия: переживает смену буферов */
typedef struct { uint32_t magic, version; VMSave vm; GfxSaved gfx; uint32_t sum; } SaveBlob;
typedef struct {
    VM vm; Gfx gfx; uint8_t read[READ_BYTES];
    HistEntry hist[HIST_N]; int hcount, hhead; int scene_dirty;
    char tbuf[VM_STR], cbuf[8][256];        /* развёрнутые [переменные] текущей реплики и вариантов */
} Game;
int  game_init(Game *g, const uint8_t *script, uint32_t size, const uint8_t *pack);          /* ассеты в памяти */
int  game_init_src(Game *g, const uint8_t *script, uint32_t size, GfxRead rd, void *ctx);    /* ассеты из файла */
int  game_init_files(Game *g, VMRead srd, void *sctx, uint32_t ssize, GfxRead rd, void *ctx);  /* и сценарий, и ассеты из файлов */
/* Следующее событие для интерфейса: EV_SAY, EV_MENU, EV_MUSIC. Фон и спрайты применяются сами (scene_dirty=1). 0 = конец. */
int  game_next(Game *g, Event *e);
void game_choose(Game *g, int i);
int  hist_get(const Game *g, int back, HistEntry *out);      /* back=0 - последняя реплика */
void game_save(const Game *g, SaveBlob *b);
int  game_load(Game *g, const SaveBlob *b);                  /* 0 = повреждено; затем вызвать game_next - покажет ту же реплику */
int  game_save_valid(const SaveBlob *b);                      /* магия, версия и контрольная сумма совпали */
/* Профиль (persistent): первые VM_PERSIST числовых переменных переживают новую игру. Слияние по максимуму. 1 = профиль изменился. */
#define VM_PERSIST 64
int  game_persist_merge(Game *g, int16_t profile[VM_PERSIST]);
int  game_auto_frames(const char *text);                     /* сколько кадров ждать в авто-режиме */
#endif
