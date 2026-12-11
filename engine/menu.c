#include "menu.h"
#include <string.h>
void menu_init(Menu *m) { memset(m, 0, sizeof *m); }
void menu_add(Menu *m, const char *l, int en) {
    if (m->n >= MENU_MAX) return;
    m->label[m->n] = l; m->enabled[m->n] = en != 0; m->n++;
}
static void fixsel(Menu *m) {
    if (m->n == 0) { m->sel = 0; return; }
    if (m->sel >= m->n) m->sel = m->n - 1;
    if (!m->enabled[m->sel]) for (int i = 0; i < m->n; i++) if (m->enabled[i]) { m->sel = i; break; }
}
void menu_layout_h(Menu *m, int top, const int *h, int gap) {
    int y = top;
    for (int i = 0; i < m->n; i++) { m->y0[i] = y; m->y1[i] = y + h[i]; y = m->y1[i] + gap; }
    fixsel(m);
}
void menu_layout_fixed(Menu *m, int top, int h, int gap) {
    int hs[MENU_MAX]; for (int i = 0; i < MENU_MAX; i++) hs[i] = h;
    menu_layout_h(m, top, hs, gap);
}
int menu_move(Menu *m, int dir) {
    int s = m->sel;
    for (int k = 0; k < m->n; k++) {
        s = (s + dir + m->n) % m->n;
        if (m->enabled[s]) { int ch = s != m->sel; m->sel = s; return ch; }
    }
    return 0;
}
int menu_hit(const Menu *m, int y) {
    for (int i = 0; i < m->n; i++) if (m->enabled[i] && y >= m->y0[i] && y < m->y1[i]) return i;
    return -1;
}
