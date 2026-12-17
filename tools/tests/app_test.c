// gcc tests/app_test.c engine/app.c engine/menu.c -Iengine -o /tmp/at && /tmp/at
#include <stdio.h>
#include <string.h>
#include "app.h"
static int fails;
#define CHECK(c, m) do { if (!(c)) { printf("FAIL: %s\n", m); fails++; } else printf("ok: %s\n", m); } while (0)
int main(void) {
    App a; uint8_t used[3] = { 1, 0, 1 };
    app_init(&a, used, 0);
    CHECK(a.scr == SCR_TITLE && a.menu.n == 3 && a.menu.sel == 0, "старт: заглавное меню, 3 пункта");
    /* касание по пункту "Загрузить" (y0..y1) */
    int y = (a.menu.y0[1] + a.menu.y1[1]) / 2;
    app_input(&a, 0, y);
    CHECK(a.scr == SCR_SLOTS && !a.slots_save && a.menu.n == 4, "тап -> экран слотов (загрузка)");
    CHECK(a.menu.enabled[0] && !a.menu.enabled[1] && a.menu.enabled[2], "в загрузке пустой слот недоступен");
    app_input(&a, 0, (a.menu.y0[1] + a.menu.y1[1]) / 2);
    CHECK(a.act == ACT_NONE && a.scr == SCR_SLOTS, "тап по пустому слоту ничего не делает");
    app_input(&a, APP_K_DOWN, -1);
    CHECK(a.menu.sel == 2, "вниз пропускает недоступный слот");
    app_input(&a, APP_K_A, -1);
    CHECK(a.act == ACT_LOAD_SLOT && a.arg == 2 && a.scr == SCR_GAME, "A -> загрузка слота 3, экран игры");
    app_input(&a, APP_K_START, -1);
    CHECK(a.scr == SCR_PAUSE && a.menu.n == 5, "START в игре -> пауза");
    app_input(&a, APP_K_DOWN, -1); app_input(&a, APP_K_A, -1);
    CHECK(a.scr == SCR_SLOTS && a.slots_save && a.menu.enabled[1], "пауза -> сохранить: пустые слоты доступны");
    app_input(&a, APP_K_DOWN, -1); app_input(&a, APP_K_A, -1);
    CHECK(a.act == ACT_SAVE_SLOT && a.arg == 1 && a.scr == SCR_SLOTS, "сохранение в слот 2, остаёмся в списке");
    app_set_slot(&a, 1, 1);
    CHECK(strstr(a.lbl[1], "сохранено") != 0, "подпись слота обновилась");
    app_input(&a, APP_K_B, -1);
    CHECK(a.scr == SCR_PAUSE && a.menu.sel == 1, "B -> назад в паузу, выбор на «Сохранить»");
    app_input(&a, APP_K_DOWN, -1); app_input(&a, APP_K_DOWN, -1); app_input(&a, APP_K_A, -1);
    CHECK(a.scr == SCR_SETTINGS, "пауза -> настройки");
    app_input(&a, APP_K_A, -1);
    CHECK(a.act == ACT_SETTINGS_CHANGED && a.st.auto_speed == 2 && strstr(a.lbl[0], "быстро"), "авто-режим: средне -> быстро");
    CHECK(app_auto_frames(&a, 100) == 50, "быстрый авто-режим x0.5");
    app_input(&a, APP_K_DOWN, -1); app_input(&a, APP_K_A, -1);
    CHECK(a.st.fade == 0 && strstr(a.lbl[1], "выкл"), "плавные переходы выключены");
    app_input(&a, APP_K_B, -1);
    CHECK(a.scr == SCR_PAUSE, "B из настроек -> пауза");
    app_input(&a, APP_K_B, -1);
    CHECK(a.act == ACT_RESUME && a.scr == SCR_GAME, "B в паузе -> продолжить игру");
    app_input(&a, APP_K_START, -1);
    for (int i = 0; i < 4; i++) app_input(&a, APP_K_DOWN, -1);
    app_input(&a, APP_K_A, -1);
    CHECK(a.act == ACT_TO_TITLE && a.scr == SCR_TITLE, "пауза -> в главное меню");
    app_input(&a, APP_K_A, -1);
    CHECK(a.act == ACT_NEW_GAME && a.scr == SCR_GAME, "новая игра");
    /* без сохранений «Загрузить» недоступно */
    uint8_t none[3] = { 0, 0, 0 }; app_init(&a, none, 0);
    CHECK(!a.menu.enabled[1], "нет сохранений: «Загрузить» недоступно");
    app_input(&a, APP_K_DOWN, -1);
    CHECK(a.menu.sel == 2, "вниз пропускает недоступное «Загрузить»");
    /* меню с разной высотой пунктов (варианты ответов в игре) */
    Menu m; menu_init(&m); int h[3] = { 20, 36, 20 };
    menu_add(&m, "a", 1); menu_add(&m, "b", 1); menu_add(&m, "c", 1); menu_layout_h(&m, 6, h, 4);
    CHECK(m.y0[1] == 30 && m.y1[1] == 66 && menu_hit(&m, 40) == 1 && menu_hit(&m, 68) == -1 && menu_hit(&m, 70) == 2, "раскладка и касания для вариантов разной высоты");
    printf(fails ? "ПРОВАЛЕНО %d\n" : "ВСЁ ОК\n", fails); return fails != 0;
}
