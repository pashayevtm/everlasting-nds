#ifndef ENGINE_MENU_INCLUDED
#define ENGINE_MENU_INCLUDED
#include <stdint.h>
#define MENU_MAX 8
typedef struct { const char *label[MENU_MAX]; uint8_t enabled[MENU_MAX]; int n, sel; int y0[MENU_MAX], y1[MENU_MAX]; } Menu;
void menu_init(Menu *m);
void menu_add(Menu *m, const char *label, int enabled);
void menu_layout_fixed(Menu *m, int top, int h, int gap);
void menu_layout_h(Menu *m, int top, const int *h, int gap);
int menu_move(Menu *m, int dir);
int menu_hit(const Menu *m, int y);
#endif
