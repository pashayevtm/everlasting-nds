/* Заглушка libnds ТОЛЬКО для проверки синтаксиса/типов source/main.c на ПК (gcc -fsyntax-only). Не настоящий API. */
#ifndef STUB_NDS_H
#define STUB_NDS_H
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
enum { MODE_5_2D = 5, DISPLAY_BG3_ACTIVE = 0x800 };
enum { VRAM_A_MAIN_BG = 1, VRAM_C_SUB_BG = 4 };
typedef enum { BgType_Bmp8 = 1, BgType_Bmp16 = 2 } BgType;
typedef enum { BgSize_B8_256x256 = 1, BgSize_B16_256x256 = 2 } BgSize;
enum { KEY_A = 1, KEY_B = 2, KEY_SELECT = 4, KEY_START = 8, KEY_UP = 64, KEY_DOWN = 128, KEY_R = 256, KEY_X = 1024, KEY_Y = 2048, KEY_TOUCH = 4096 };
typedef struct { int px, py; } touchPosition;
void touchRead(touchPosition *);
extern uint16_t BG_PALETTE_SUB[256];
#define RGB15(r, g, b) ((r) | ((g) << 5) | ((b) << 10))
void videoSetMode(int); void videoSetModeSub(int); void vramSetBankA(int); void vramSetBankC(int);
int bgInit(int, BgType, BgSize, int, int); int bgInitSub(int, BgType, BgSize, int, int);
void *bgGetGfxPtr(int); void dmaCopy(const void *, void *, uint32_t);
void swiWaitForVBlank(void); void scanKeys(void); uint32_t keysDown(void); int pmMainLoop(void);
#endif
