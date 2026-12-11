#ifndef ENGINE_GFX_INCLUDED
#define ENGINE_GFX_INCLUDED
#include <stdint.h>
#define GFX_W 256
#define GFX_H 192
#define GFX_SLOTS 4
#define GFX_MAX_ASSETS 2048            /* записей в индексе ассет-пака */
#define GFX_BG_BYTES   49800           /* 8 + 512 палитры + 256*192 */
#define GFX_SPR_BYTES  65536           /* максимум на один спрайт */
/* Источник данных: читает n байт с позиции off. Возврат 1 = успех. Может быть память, файл NitroFS, SD. */
typedef int (*GfxRead)(void *ctx, uint32_t off, void *dst, uint32_t n);
typedef struct { char ch[24]; char pose[24]; const uint8_t *img; } GfxSlot;
typedef struct { char bg[24]; char ch[GFX_SLOTS][24]; char pose[GFX_SLOTS][24]; } GfxSaved;
typedef struct {
    GfxRead rd; void *ctx; uint32_t n;
    uint8_t index[32 * GFX_MAX_ASSETS];
    uint8_t tmp[GFX_SPR_BYTES];                 /* сюда читается сжатый блок перед распаковкой */
    uint8_t bgbuf[GFX_BG_BYTES]; uint8_t sbuf[GFX_SLOTS][GFX_SPR_BYTES];
    const uint8_t *bg; char bgname[24]; uint8_t bg_changed; GfxSlot slot[GFX_SLOTS];
} Gfx;
int  gfx_init(Gfx *g, const uint8_t *pack);               /* пак целиком в памяти */
int  gfx_init_src(Gfx *g, GfxRead rd, void *ctx);         /* пак читается по частям (файл) */
void gfx_bg(Gfx *g, const char *name);                    /* "bg ext_x" -> ассет "bg_ext_x" */
void gfx_show(Gfx *g, const char *ch, const char *pose);  /* ассет "ch_pose" (пробелы -> '_') */
void gfx_hide(Gfx *g, const char *ch);
void gfx_save(const Gfx *g, GfxSaved *s);
void gfx_restore(Gfx *g, const GfxSaved *s);
/* Смешивание двух кадров: t=0 -> a, t=max -> b (для fade/dissolve) */
void gfx_blend(uint16_t *dst, const uint16_t *a, const uint16_t *b, int t, int max);
void gfx_render(const Gfx *g, uint16_t *dst);             /* dst: GFX_W*GFX_H, ABGR1555 */
#endif
