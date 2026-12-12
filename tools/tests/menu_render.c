// Рисует экраны меню на ПК в одну картинку 2x3 (нижний экран консоли): gcc ... && /tmp/mr data/font.bin out.pgm
#include <stdio.h>
#include <string.h>
#include "app.h"
#include "menuview.h"
static uint8_t font[65536], sheet[512 * 576], fb[256 * 192];
static Text T; static const MenuColors MC = { 1, 3, 4, 5 };
static void shot(int ox, int oy) { for (int y = 0; y < 192; y++) memcpy(sheet + (oy + y) * 512 + ox, fb + y * 256, 256); }
static void screen(App *a) {
    text_clear(&T, 0);
    if (a->scr == SCR_TITLE) text_draw(&T, "БЕСКОНЕЧНОЕ ЛЕТО", 70, 14, 180, 2);
    menu_draw(&T, &a->menu, &MC);
}
int main(int argc, char **argv) {
    (void)argc; FILE *f = fopen(argv[1], "rb"); if (!f || !fread(font, 1, sizeof font, f)) return 2; fclose(f);
    text_init(&T, font, fb, 256, 192);
    uint8_t used[3] = { 1, 0, 1 }; App a; app_init(&a, used, 0);
    screen(&a); shot(0, 0);                                         /* заглавное */
    app_input(&a, APP_K_DOWN, -1); app_input(&a, APP_K_A, -1);
    screen(&a); shot(256, 0);                                       /* слоты, загрузка */
    app_input(&a, APP_K_B, -1); app_input(&a, APP_K_DOWN, -1); app_input(&a, APP_K_A, -1);
    screen(&a); shot(0, 192);                                       /* настройки */
    app_input(&a, APP_K_B, -1); app_input(&a, APP_K_UP, -1); app_input(&a, APP_K_UP, -1); app_input(&a, APP_K_A, -1); app_input(&a, APP_K_START, -1);
    screen(&a); shot(256, 192);                                     /* пауза */
    /* варианты ответа в игре, длинный пункт переносится */
    Menu gm; menu_init(&gm); const char *ch[3] = { "Поздороваться со всеми и представиться как положено", "Промолчать", "Уйти" };
    int h[3]; for (int i = 0; i < 3; i++) { menu_add(&gm, ch[i], 1); h[i] = text_height(&T, ch[i], 228) + 10; }
    menu_layout_h(&gm, 6, h, 4); gm.sel = 1; text_clear(&T, 0); menu_draw(&T, &gm, &MC); shot(0, 384);
    FILE *o = fopen(argv[2], "wb"); fprintf(o, "P5\n512 576\n5\n"); fwrite(sheet, 1, sizeof sheet, o); fclose(o);
    puts("ok: меню отрисованы"); return 0;
}
