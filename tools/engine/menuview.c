#include "menuview.h"
void menu_draw(Text *t, const Menu *m, const MenuColors *c) {
    for (int i = 0; i < m->n; i++) {
        int h = m->y1[i] - m->y0[i], th = text_height(t, m->label[i], 228);
        if (i == m->sel) text_fill(t, 4, m->y0[i], 248, h, c->box);
        uint8_t col = !m->enabled[i] ? c->dim : (i == m->sel ? c->sel : c->text);
        text_draw(t, m->label[i], 12, m->y0[i] + (h - th) / 2, 228, col);
    }
}
