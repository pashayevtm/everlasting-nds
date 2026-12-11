#ifndef TEXT_H
#define TEXT_H
#include <stdint.h>
typedef struct { const uint8_t *font; uint8_t *fb; int w, h; uint8_t dry; } Text;
void text_init(Text *t, const uint8_t *font, uint8_t *fb, int w, int h);
void text_clear(Text *t, uint8_t color);
int text_line_height(const Text *t);
int text_draw(Text *t, const char *s, int x, int y, int maxw, uint8_t color);
int text_height(Text *t, const char *s, int maxw);
void text_fill(Text *t, int x, int y, int w, int h, uint8_t color);
#endif
