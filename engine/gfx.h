#ifndef ENGINE_GFX_INCLUDED
#define ENGINE_GFX_INCLUDED
#include <stdint.h>
#define GFX_W 256
#define GFX_H 192
#define GFX_SLOTS 6
#define GFX_MAX_ASSETS 4096            /* записей в индексе ассет-пака (по 12 байт) */
#define GFX_NAME       48              /* максимальная длина имени персонажа/позы/фона */
#define GFX_BG_BYTES   49800           /* 8 + 512 палитры + 256*192 */
#define GFX_TMP_BYTES  51200           /* буфер чтения сжатого/сырого блока (>= фон 49 800 байт) */
#define GFX_SPR_BYTES  49152           /* максимум на один спрайт после распаковки (48 КБ) */
/* Источник данных: читает n байт с позиции off. Возврат 1 = успех. Может быть память, файл NitroFS, SD. */
typedef int (*GfxRead)(void *ctx, uint32_t off, void *dst, uint32_t n);
typedef struct { char ch[GFX_NAME]; char pose[GFX_NAME]; char pos[16]; uint16_t order; const uint8_t *img; } GfxSlot;
typedef struct { char bg[GFX_NAME]; char ch[GFX_SLOTS][GFX_NAME]; char pose[GFX_SLOTS][GFX_NAME]; char pos[GFX_SLOTS][16]; uint16_t order[GFX_SLOTS]; } GfxSaved;
typedef struct {
    GfxRead rd; void *ctx; uint32_t n;
    uint8_t index[12 * GFX_MAX_ASSETS];
    uint8_t tmp[GFX_TMP_BYTES];                 /* сюда читается сжатый блок перед распаковкой */
    uint8_t bgbuf[GFX_BG_BYTES]; uint8_t sbuf[GFX_SLOTS][GFX_SPR_BYTES];
    const uint8_t *bg; char bgname[GFX_NAME]; uint8_t bg_changed; GfxSlot slot[GFX_SLOTS];
    uint16_t order_ctr; struct { char name[16]; int16_t x; } pos[16]; int npos;      /* именованные позиции (центр спрайта по X) */
} Gfx;
int  gfx_init(Gfx *g, const uint8_t *pack);               /* пак целиком в памяти */
int  gfx_init_src(Gfx *g, GfxRead rd, void *ctx);         /* пак читается по частям (файл) */
void gfx_bg(Gfx *g, const char *name);                    /* "bg ext_x" -> ассет "bg_ext_x" */
void gfx_show(Gfx *g, const char *ch, const char *pose, const char *pos);  /* ассет "ch_pose" (пробелы -> '_'); pos: left/center/... или пусто */
void gfx_set_pos(Gfx *g, const char *name, int x);       /* задать/изменить позицию; по умолчанию left=64 cleft=90 center=128 cright=166 right=192 fleft=40 fright=216 */
void gfx_hide(Gfx *g, const char *ch);
void gfx_save(const Gfx *g, GfxSaved *s);
void gfx_restore(Gfx *g, const GfxSaved *s);
/* Смешивание двух кадров: t=0 -> a, t=max -> b (для fade/dissolve) */
void gfx_blend(uint16_t *dst, const uint16_t *a, const uint16_t *b, int t, int max);
void gfx_render(const Gfx *g, uint16_t *dst);             /* dst: GFX_W*GFX_H, ABGR1555 */
#endif
