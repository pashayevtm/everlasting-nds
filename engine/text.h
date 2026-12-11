#ifndef TEXT_H
#define TEXT_H
#include <stdint.h>
typedef struct { const uint8_t *font; uint8_t *fb; int w, h; uint8_t dry; } Text;
void text_init(Text *t, const uint8_t *font, uint8_t *fb, int w, int h);
void text_clear(Text *t, uint8_t color);
int  text_line_height(const Text *t);
/* Рисует UTF-8 с переносом по словам в области шириной maxw. Возвращает y после последней строки. */
int  text_draw(Text *t, const char *s, int x, int y, int maxw, uint8_t color);
int  text_height(Text *t, const char *s, int maxw);             /* высота блока текста после переноса, без рисования */
void text_fill(Text *t, int x, int y, int w, int h, uint8_t color);   /* залитый прямоугольник (подсветка пункта меню) */
#endif
