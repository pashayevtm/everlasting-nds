// gcc tests/text_test.c engine/text.c -Iengine -o /tmp/tt && /tmp/tt data/font.bin /tmp/out.pgm
#include <stdio.h>
#include <string.h>
#include "text.h"
int main(int argc, char **argv) {
    static uint8_t font[65536], fb[256 * 192];
    FILE *f = fopen(argv[1], "rb"); fread(font, 1, sizeof font, f); fclose(f);
    Text t; text_init(&t, font, fb, 256, 192); text_clear(&t, 0);
    int y = text_draw(&t, "Семён", 8, 4, 240, 2);
    y = text_draw(&t, "Привет! Добро пожаловать в лагерь «Совёнок»! Ёжик съел щи — и ещё Supercalifragilisticexpialidocious-слово-длиннее-строки, №5…\nНовая строка.", 8, y + 2, 240, 1);
    const char *s = "Привет! Добро пожаловать в лагерь «Совёнок»! Ёжик съел щи.";
    int hd = text_height(&t, s, 120);
    static uint8_t before[256 * 192]; memcpy(before, fb, sizeof fb);
    int hr = text_draw(&t, s, 0, 150, 120, 1) - 150;
    if (hd != hr || hd <= text_line_height(&t)) { printf("FAIL text_height %d vs %d\n", hd, hr); return 1; }
    memcpy(fb, before, sizeof fb); text_height(&t, s, 120);
    if (memcmp(fb, before, sizeof fb)) { puts("FAIL text_height рисует"); return 1; }
    text_fill(&t, 10, 100, 20, 5, 3); if (fb[102 * 256 + 15] != 3 || fb[99 * 256 + 15] == 3) { puts("FAIL text_fill"); return 1; }
    FILE *o = fopen(argv[2], "wb"); fprintf(o, "P5\n256 192\n3\n"); fwrite(fb, 1, sizeof fb, o); fclose(o);
    printf("конец текста y=%d\n", y); return 0;
}
