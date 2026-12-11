#ifndef ENGINE_MENUVIEW_INCLUDED
#define ENGINE_MENUVIEW_INCLUDED
#include "menu.h"
#include "text.h"
typedef struct { uint8_t text, sel, box, dim; } MenuColors;     /* индексы палитры */
/* Рисует пункты меню: подсветка выбранного, недоступные тусклые, текст по центру высоты пункта */
void menu_draw(Text *t, const Menu *m, const MenuColors *c);
#endif
