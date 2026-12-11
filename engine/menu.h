#ifndef ENGINE_MENU_INCLUDED
#define ENGINE_MENU_INCLUDED
#include <stdint.h>
/* Вертикальное меню на нижнем экране: выбор кнопками (вверх/вниз) или касанием. Одна и та же раскладка
   (y0/y1) используется и для рисования, и для проверки касаний, поэтому они не расходятся. */
#define MENU_MAX 8
typedef struct { const char *label[MENU_MAX]; uint8_t enabled[MENU_MAX]; int n, sel; int y0[MENU_MAX], y1[MENU_MAX]; } Menu;
void menu_init(Menu *m);
void menu_add(Menu *m, const char *label, int enabled);
void menu_layout_fixed(Menu *m, int top, int h, int gap);
void menu_layout_h(Menu *m, int top, const int *h, int gap);   /* h[i] - высота каждого пункта */
int  menu_move(Menu *m, int dir);                               /* dir = +1/-1, пропускает недоступные; 1 если выбор сменился */
int  menu_hit(const Menu *m, int y);                            /* пункт под касанием или -1 (недоступные игнорируются) */
#endif
