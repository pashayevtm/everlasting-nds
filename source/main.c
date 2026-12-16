// Бесконечное лето NDS. Верхний экран: фон и персонажи. Нижний экран: текст реплик, варианты ответа, меню.
// Игра: A / касание - дальше | варианты: вверх-вниз + A или касание | Y авто | R пропуск прочитанного | X история | START пауза
#include <nds.h>
#include <fat.h>
#include <filesystem.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include "game.h"
#include "text.h"
#include "app.h"
#include "menuview.h"
#include "audio.h"
#include "config.h"

#include "script_bin.h"      /* файлы из embed/ -> script_bin, script_bin_size и т.д. (bin2o) */
#include "font_bin.h"
#include "assets_bin.h"
enum { C_BG = 0, C_TEXT, C_NAME, C_SEL, C_BOX, C_DIM };

static uint8_t fb[256 * 192];
static uint16_t scene[GFX_W * GFX_H], nextScene[GFX_W * GFX_H], mixed[GFX_W * GFX_H];
static Text txt;
static Game game;
static App app;
static Menu gm;                                   /* варианты ответа в игре */
static Event e;
static int subBg, topBg, fatOk;
static FILE *assets, *scriptFile, *audioFile;
static char cfgBuf[16384];
static int16_t profile[VM_PERSIST];                /* persistent-переменные: everlasting.prs */
static uint8_t fontBuf[65536];                    /* шрифт из nitro:/font.bin (если есть) */
static SaveBlob ram[SLOT_COUNT];
static uint8_t used[SLOT_COUNT];
static int autoMode, skipMode, inMenu, need, ended, frames, histMode, histOff;

/* ---------- вывод ---------- */
static void flipTop(void) {
    gfx_render(&game.gfx, nextScene);
    if (game.gfx.bg_changed && app.st.fade) {            /* плавная смена фона: 12 кадров */
        for (int t = 1; t <= 12; t++) { gfx_blend(mixed, scene, nextScene, t, 12); swiWaitForVBlank(); dmaCopy(mixed, bgGetGfxPtr(topBg), sizeof mixed); }
    } else { swiWaitForVBlank(); dmaCopy(nextScene, bgGetGfxPtr(topBg), sizeof nextScene); }
    game.gfx.bg_changed = 0;
    memcpy(scene, nextScene, sizeof scene); game.scene_dirty = 0;
}
static void flip(void) { swiWaitForVBlank(); dmaCopy(fb, bgGetGfxPtr(subBg), sizeof fb); }

static const MenuColors MC = { C_TEXT, C_SEL, C_BOX, C_DIM };
static void drawMenuWidget(const Menu *m) { menu_draw(&txt, m, &MC); }
static void drawAppScreen(void) {
    text_clear(&txt, C_BG);
    if (app.scr == SCR_TITLE) text_draw(&txt, cfg_get("title") ? cfg_get("title") : "БЕСКОНЕЧНОЕ ЛЕТО", 70, 14, 180, C_NAME);
    drawMenuWidget(&app.menu);
    flip(); app.dirty = 0;
}
static void flags(void) { if (autoMode || skipMode) text_draw(&txt, autoMode ? "АВТО" : "ПРОПУСК", 214, 2, 40, C_SEL); }
static void drawSay(const Event *ev) {
    text_clear(&txt, C_BG);
    int y = 6;
    if (ev->a) {
        char key[96]; uint16_t col; snprintf(key, sizeof key, "color.%s", ev->a);       /* цвет имени из config.bin: color.Славя=#ffb400 */
        BG_PALETTE_SUB[C_NAME] = cfg_color(key, &col) ? col : RGB15(31, 26, 8);
        y = text_draw(&txt, ev->a, 8, y, 200, C_NAME) + 4;
    }
    text_draw(&txt, ev->b, 8, y, 240, C_TEXT);
    flags(); flip();
}
static void buildGameMenu(const Event *ev) {
    int h[MENU_MAX];
    menu_init(&gm);
    for (int i = 0; i < ev->n; i++) { menu_add(&gm, ev->choice[i], 1); h[i] = text_height(&txt, ev->choice[i], 228) + 10; }
    menu_layout_h(&gm, 6, h, 4);
}
static void drawGameMenu(void) { text_clear(&txt, C_BG); drawMenuWidget(&gm); flip(); }
static void drawHistory(int off) {
    text_clear(&txt, C_BG);
    int y = 2; HistEntry hs;
    for (int i = off; hist_get(&game, i, &hs) && y < 170; i++) {
        if (hs.has_name) y = text_draw(&txt, hs.name, 4, y, 248, C_NAME);
        y = text_draw(&txt, hs.text, 8, y, 244, C_TEXT) + 3;
    }
    flip();
}
static int bootY = 4;
static void boot(const char *msg) {                      /* строки загрузки на нижнем экране: видно, на каком шаге остановка */
    text_draw(&txt, msg, 4, bootY, 248, C_TEXT); bootY += 14; flip();
}
static void say(const char *s) { Event ev = { .type = EV_SAY, .b = s }; drawSay(&ev); }
static void redrawGame(void) {
    if (inMenu) drawGameMenu(); else if (ended) say("Конец. Нажмите A."); else drawSay(&e);
}

/* ---------- запуск, сохранения, настройки ---------- */
static void showTitleBg(void) {
    GfxSaved s; memset(&s, 0, sizeof s); strcpy(s.bg, "bg title");
    gfx_restore(&game.gfx, &s); flipTop();
}
static int fileRead(void *ctx, uint32_t off, void *dst, uint32_t n) {
    FILE *f = ctx; return fseek(f, (long)off, SEEK_SET) == 0 && fread(dst, 1, n, f) == n;
}
static int memRead(void *ctx, uint32_t off, void *dst, uint32_t n) { memcpy(dst, (const uint8_t *)ctx + off, n); return 1; }
static int initGame(void) {                               /* «прочитанное» переживает новую игру */
    static uint8_t keep[READ_BYTES]; memcpy(keep, game.read, READ_BYTES);
    uint32_t sz = script_bin_size;
    VMRead srd = memRead; void *sctx = (void *)script_bin;
    if (scriptFile) { fseek(scriptFile, 0, SEEK_END); sz = (uint32_t)ftell(scriptFile); srd = fileRead; sctx = scriptFile; }
    int ok = game_init_files(&game, srd, sctx, sz, assets ? fileRead : memRead, assets ? (void *)assets : (void *)assets_bin);
    memcpy(game.read, keep, READ_BYTES);
    for (int i = 0; i < cfg_count(); i++) if (!strncmp(cfg_key(i), "pos.", 4)) gfx_set_pos(&game.gfx, cfg_key(i) + 4, atoi(cfg_val(i)));
    return ok;
}
static void slotPath(char *b, int n) { sprintf(b, "everlasting%d.sav", n + 1); }
static void loadFiles(Settings *st) {
    if (!fatOk) return;
    char p[32]; FILE *f;
    for (int i = 0; i < SLOT_COUNT; i++) {
        slotPath(p, i);
        if ((f = fopen(p, "rb"))) { if (fread(&ram[i], sizeof(SaveBlob), 1, f) == 1 && game_save_valid(&ram[i])) used[i] = 1; fclose(f); }
    }
    if ((f = fopen("everlasting.rd", "rb"))) { if (fread(game.read, 1, READ_BYTES, f) != READ_BYTES) memset(game.read, 0, READ_BYTES); fclose(f); }
    if ((f = fopen("everlasting.prs", "rb"))) { if (fread(profile, sizeof profile, 1, f) != 1) memset(profile, 0, sizeof profile); fclose(f); }
    if ((f = fopen("everlasting.cfg", "rb"))) { Settings t; if (fread(&t, sizeof t, 1, f) == 1 && t.auto_speed < 3) *st = t; fclose(f); }
}
static void saveSlotFile(int n) {
    if (!fatOk) return;
    char p[32]; slotPath(p, n); FILE *f = fopen(p, "wb");
    if (f) { fwrite(&ram[n], sizeof(SaveBlob), 1, f); fclose(f); }
    if ((f = fopen("everlasting.rd", "wb"))) { fwrite(game.read, 1, READ_BYTES, f); fclose(f); }
}
static void saveSettings(void) {
    if (!fatOk) return;
    FILE *f = fopen("everlasting.cfg", "wb"); if (f) { fwrite(&app.st, sizeof app.st, 1, f); fclose(f); }
}
static void saveProfile(void) {
    if (!fatOk) return;
    FILE *f = fopen("everlasting.prs", "wb"); if (f) { fwrite(profile, sizeof profile, 1, f); fclose(f); }
}
static void persistSync(void) { if (game_persist_merge(&game, profile)) saveProfile(); }
static void startPlaying(void) { need = 1; ended = 0; inMenu = 0; autoMode = skipMode = 0; histMode = 0; }

static void doAction(void) {
    switch (app.act) {
    case ACT_NEW_GAME:  initGame(); persistSync(); startPlaying(); break;
    case ACT_LOAD_SLOT: if (game_load(&game, &ram[app.arg])) { persistSync(); startPlaying(); } else app_to_title(&app); break;
    case ACT_SAVE_SLOT: game_save(&game, &ram[app.arg]); used[app.arg] = 1; app_set_slot(&app, app.arg, 1); saveSlotFile(app.arg); break;
    case ACT_TO_TITLE:  showTitleBg(); break;
    case ACT_RESUME:    redrawGame(); break;
    case ACT_SETTINGS_CHANGED: saveSettings(); break;
    default: break;
    }
}

int main(void) {
    videoSetMode(MODE_5_2D | DISPLAY_BG3_ACTIVE); videoSetModeSub(MODE_5_2D | DISPLAY_BG3_ACTIVE);
    vramSetBankA(VRAM_A_MAIN_BG); vramSetBankC(VRAM_C_SUB_BG);
    topBg = bgInit(3, BgType_Bmp16, BgSize_B16_256x256, 0, 0);
    subBg = bgInitSub(3, BgType_Bmp8, BgSize_B8_256x256, 0, 0);
    BG_PALETTE_SUB[C_BG] = RGB15(2, 3, 9);     BG_PALETTE_SUB[C_TEXT] = RGB15(31, 31, 31);
    BG_PALETTE_SUB[C_NAME] = RGB15(31, 26, 8); BG_PALETTE_SUB[C_SEL] = RGB15(12, 31, 20);
    BG_PALETTE_SUB[C_BOX] = RGB15(5, 8, 18);   BG_PALETTE_SUB[C_DIM] = RGB15(13, 13, 13);
    text_init(&txt, font_bin, fb, 256, 192);              /* встроенный шрифт сразу, чтобы показывать ход загрузки */
    text_clear(&txt, C_BG);
    for (int i = 0; i < GFX_W * GFX_H; i++) scene[i] = 0x8000 | RGB15(3, 5, 12);          /* верхний экран не белый */
    dmaCopy(scene, bgGetGfxPtr(topBg), sizeof scene);
    boot("Бесконечное лето: загрузка");
    fatOk = fatInitDefault();
    boot(fatOk ? "FAT: есть" : "FAT: нет (сохранения только в памяти)");
    const uint8_t *fontData = font_bin;
    int nitroOk = nitroFSInit(NULL);
    boot(nitroOk ? "NitroFS: есть" : "NitroFS: нет, встроенные данные");
    if (nitroOk) {            /* всё содержимое игры читается с картриджа: его можно менять в готовом ROM без пересборки */
        assets = fopen("nitro:/assets.bin", "rb"); scriptFile = fopen("nitro:/script.bin", "rb");
        FILE *cf = fopen("nitro:/config.bin", "rb");
        if (cf) { uint32_t n = (uint32_t)fread(cfgBuf, 1, sizeof cfgBuf, cf); fclose(cf); cfg_parse(cfgBuf, n); }
        audioFile = fopen("nitro:/audio.bin", "rb");
        if (audioFile && audio_init(fileRead, audioFile)) audio_enable(cfg_int("audio", 0));
        FILE *ff = fopen("nitro:/font.bin", "rb");
        if (ff) { if (fread(fontBuf, 1, sizeof fontBuf, ff) > 4) fontData = fontBuf; fclose(ff); }
        boot(scriptFile && assets ? "Сценарий и ресурсы: найдены" : "Сценарий/ресурсы: не найдены");
    }
    text_init(&txt, fontData, fb, 256, 192);
    boot("Запуск...");

    if (!initGame()) { say("Ошибка формата данных"); for (;;) swiWaitForVBlank(); }
    Settings st = { 1, (uint8_t)cfg_int("fade", 1) }; loadFiles(&st);
    app_init(&app, used, &st);
    showTitleBg(); drawAppScreen();

    for (;;) {
        scanKeys(); uint32_t k = keysDown();
        int tapY = -1;
        if (k & KEY_TOUCH) { touchPosition tp; touchRead(&tp); tapY = tp.py; }
        uint32_t ak = ((k & KEY_UP) ? APP_K_UP : 0) | ((k & KEY_DOWN) ? APP_K_DOWN : 0) | ((k & KEY_A) ? APP_K_A : 0)
                    | ((k & KEY_B) ? APP_K_B : 0) | ((k & KEY_START) ? APP_K_START : 0);

        if (app.scr != SCR_GAME) {                          /* главное меню / пауза / слоты / настройки */
            app_input(&app, ak, tapY); doAction();
            if (app.scr != SCR_GAME && app.dirty) drawAppScreen();
            swiWaitForVBlank(); continue;
        }
        if (histMode) {                                      /* история */
            if ((k & KEY_UP) && hist_get(&game, histOff + 1, &(HistEntry){0})) drawHistory(++histOff);
            if ((k & KEY_DOWN) && histOff > 0) drawHistory(--histOff);
            if (k & KEY_B) { histMode = 0; redrawGame(); }
            swiWaitForVBlank(); continue;
        }
        while (need && !ended) {                             /* получить события до следующей реплики или выбора */
            if (!game_next(&game, &e)) { ended = 1; say("Конец. Нажмите A."); break; }
            if (e.type == EV_SAY) {
                persistSync();
                if (skipMode && !e.was_read) skipMode = 0;
                if (skipMode) continue;
                drawSay(&e); frames = 0; need = 0;
            } else if (e.type == EV_MUSIC) {
                audio_music(e.a);
            } else if (e.type == EV_SFX) {
                audio_sfx(e.a);
            } else if (e.type == EV_MENU) {
                skipMode = autoMode = 0; inMenu = 1; buildGameMenu(&e); drawGameMenu(); need = 0;
            }
        }
        if (game.scene_dirty) flipTop();
        swiWaitForVBlank();

        if (k & KEY_START) { app_input(&app, APP_K_START, -1); drawAppScreen(); continue; }
        if (ended) { if ((k & KEY_A) || tapY >= 0) { app_to_title(&app); showTitleBg(); drawAppScreen(); } continue; }
        if (k & KEY_Y) { autoMode = !autoMode; skipMode = 0; if (!inMenu) drawSay(&e); }
        if (k & KEY_R) { skipMode = !skipMode; autoMode = 0; if (skipMode && !inMenu) need = 1; }
        if (k & KEY_X) { histMode = 1; histOff = 0; drawHistory(0); continue; }
        if (inMenu) {                                        /* варианты ответа: кнопки или касание */
            int pick = -1;
            if ((k & KEY_DOWN) && menu_move(&gm, +1)) drawGameMenu();
            if ((k & KEY_UP) && menu_move(&gm, -1)) drawGameMenu();
            if (tapY >= 0) { int hi = menu_hit(&gm, tapY); if (hi >= 0) pick = hi; }
            if (k & KEY_A) pick = gm.sel;
            if (pick >= 0) { game_choose(&game, pick); inMenu = 0; need = 1; }
        } else if ((k & KEY_A) || tapY >= 0 || (autoMode && ++frames >= app_auto_frames(&app, game_auto_frames(e.b)))) need = 1;
    }
    return 0;
}
