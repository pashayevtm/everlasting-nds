#ifndef ENGINE_APP_INCLUDED
#define ENGINE_APP_INCLUDED
#include "menu.h"
/* Экранный автомат: заглавное меню, пауза, слоты сохранений, настройки. Не зависит от libnds - тестируется на ПК.
   main.c вызывает app_input() и выполняет возвращённое действие. */
enum { APP_K_UP = 1, APP_K_DOWN = 2, APP_K_A = 4, APP_K_B = 8, APP_K_START = 16 };
typedef enum { SCR_TITLE, SCR_GAME, SCR_PAUSE, SCR_SLOTS, SCR_SETTINGS } Screen;
typedef enum { ACT_NONE, ACT_NEW_GAME, ACT_LOAD_SLOT, ACT_SAVE_SLOT, ACT_TO_TITLE, ACT_RESUME, ACT_SETTINGS_CHANGED } Action;
#define SLOT_COUNT 3
typedef struct { uint8_t auto_speed; /* 0 медленно, 1 средне, 2 быстро */ uint8_t fade; /* плавные переходы */ } Settings;
typedef struct {
    Screen scr, back; int back_sel; int slots_save;           /* slots_save: 1 = режим сохранения, 0 = загрузки */
    Menu menu; char lbl[MENU_MAX][64]; Settings st; uint8_t slot_used[SLOT_COUNT];
    Action act; int arg; int dirty;                           /* act/arg - результат последнего app_input */
} App;
void app_init(App *a, const uint8_t used[SLOT_COUNT], const Settings *st);   /* начинает с заглавного экрана */
void app_input(App *a, uint32_t keys, int tapY);              /* tapY < 0 - касания нет */
void app_set_slot(App *a, int n, int used);
void app_open_pause(App *a);
void app_to_title(App *a);
int  app_auto_frames(const App *a, int base);                 /* масштаб авто-режима по настройке */
#endif
