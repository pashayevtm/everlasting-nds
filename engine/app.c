#include "app.h"
#include <stdio.h>
#include <string.h>
static const char *SPD[3] = { "медленно", "средне", "быстро" };
static int any_used(const App *a) { for (int i = 0; i < SLOT_COUNT; i++) if (a->slot_used[i]) return 1; return 0; }
static void build(App *a, int sel) {
    Menu *m = &a->menu; int top = 10;
    menu_init(m);
    switch (a->scr) {
    case SCR_TITLE: top = 44; menu_add(m, "Новая игра", 1); menu_add(m, "Загрузить", any_used(a)); menu_add(m, "Настройки", 1); break;
    case SCR_PAUSE: menu_add(m, "Продолжить", 1); menu_add(m, "Сохранить", 1); menu_add(m, "Загрузить", any_used(a));
                    menu_add(m, "Настройки", 1); menu_add(m, "В главное меню", 1); break;
    case SCR_SLOTS:
        for (int i = 0; i < SLOT_COUNT; i++) {
            snprintf(a->lbl[i], 64, "Слот %d: %s", i + 1, a->slot_used[i] ? "сохранено" : "пусто");
            menu_add(m, a->lbl[i], a->slots_save || a->slot_used[i]);
        }
        menu_add(m, "Назад", 1); break;
    case SCR_SETTINGS:
        snprintf(a->lbl[0], 64, "Авто-режим: %s", SPD[a->st.auto_speed % 3]);
        snprintf(a->lbl[1], 64, "Плавные переходы: %s", a->st.fade ? "вкл" : "выкл");
        menu_add(m, a->lbl[0], 1); menu_add(m, a->lbl[1], 1); menu_add(m, "Назад", 1); break;
    default: break;
    }
    menu_layout_fixed(m, top, 22, 4);
    if (sel >= 0 && sel < m->n && m->enabled[sel]) m->sel = sel;
    a->dirty = 1;
}
void app_init(App *a, const uint8_t used[SLOT_COUNT], const Settings *st) {
    memset(a, 0, sizeof *a);
    memcpy(a->slot_used, used, SLOT_COUNT);
    if (st) a->st = *st; else { a->st.auto_speed = 1; a->st.fade = 1; }
    a->scr = SCR_TITLE; build(a, 0);
}
static void go(App *a, Screen to, int save_mode, int from_sel) {
    a->back = a->scr; a->back_sel = from_sel; a->slots_save = save_mode; a->scr = to; build(a, 0);
}
static void go_back(App *a) { a->scr = a->back; build(a, a->back_sel); }
void app_open_pause(App *a) { a->scr = SCR_PAUSE; build(a, 0); }
void app_to_title(App *a) { a->scr = SCR_TITLE; build(a, 0); }
void app_set_slot(App *a, int n, int used) {
    if (n < 0 || n >= SLOT_COUNT) return;
    a->slot_used[n] = used != 0;
    if (a->scr == SCR_SLOTS) build(a, a->menu.sel);
}
static void activate(App *a, int i) {
    switch (a->scr) {
    case SCR_TITLE:
        if (i == 0) { a->act = ACT_NEW_GAME; a->scr = SCR_GAME; }
        else if (i == 1) go(a, SCR_SLOTS, 0, 1);
        else go(a, SCR_SETTINGS, 0, 2);
        break;
    case SCR_PAUSE:
        if (i == 0) { a->act = ACT_RESUME; a->scr = SCR_GAME; }
        else if (i == 1) go(a, SCR_SLOTS, 1, 1);
        else if (i == 2) go(a, SCR_SLOTS, 0, 2);
        else if (i == 3) go(a, SCR_SETTINGS, 0, 3);
        else { a->act = ACT_TO_TITLE; app_to_title(a); }
        break;
    case SCR_SLOTS:
        if (i < SLOT_COUNT) {
            a->arg = i;
            if (a->slots_save) a->act = ACT_SAVE_SLOT;
            else { a->act = ACT_LOAD_SLOT; a->scr = SCR_GAME; }
        } else go_back(a);
        break;
    case SCR_SETTINGS:
        if (i == 0) { a->st.auto_speed = (a->st.auto_speed + 1) % 3; a->act = ACT_SETTINGS_CHANGED; build(a, 0); }
        else if (i == 1) { a->st.fade ^= 1; a->act = ACT_SETTINGS_CHANGED; build(a, 1); }
        else go_back(a);
        break;
    default: break;
    }
}
void app_input(App *a, uint32_t keys, int tapY) {
    a->act = ACT_NONE;
    if (a->scr == SCR_GAME) { if (keys & APP_K_START) app_open_pause(a); return; }
    int chosen = -1;
    if (keys & APP_K_UP)   { if (menu_move(&a->menu, -1)) a->dirty = 1; }
    if (keys & APP_K_DOWN) { if (menu_move(&a->menu, +1)) a->dirty = 1; }
    if (tapY >= 0) { int h = menu_hit(&a->menu, tapY); if (h >= 0) { a->menu.sel = h; a->dirty = 1; chosen = h; } }
    if (keys & APP_K_A) chosen = a->menu.sel;
    if (keys & APP_K_B) {
        if (a->scr == SCR_PAUSE) { a->act = ACT_RESUME; a->scr = SCR_GAME; return; }
        if (a->scr == SCR_SLOTS || a->scr == SCR_SETTINGS) { go_back(a); return; }
    }
    if (chosen >= 0 && a->menu.n > 0) activate(a, chosen);
}
int app_auto_frames(const App *a, int base) {
    static const int num[3] = { 3, 2, 1 }, den[3] = { 2, 2, 2 };       /* x1.5, x1.0, x0.5 */
    return base * num[a->st.auto_speed % 3] / den[a->st.auto_speed % 3];
}
