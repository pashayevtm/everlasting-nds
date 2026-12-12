// gcc tests/config_test.c engine/config.c -Iengine -o /tmp/ct && /tmp/ct
#include <stdio.h>
#include <string.h>
#include "config.h"
#define CHECK(c, m) do { if (!(c)) { printf("FAIL: %s\n", m); return 1; } else printf("ok: %s\n", m); } while (0)
int main(void) {
    const char *t = "# комментарий\n\ntitle = БЕСКОНЕЧНОЕ ЛЕТО \r\naudio=0\npos.left=40\ncolor.Славя=#ffb400\nbad line\r\n  pos.right=210  \naudio=1";
    CHECK(cfg_parse(t, (uint32_t)strlen(t)) == 6, "разбор: 6 ключей, комментарии и мусор пропущены");
    CHECK(!strcmp(cfg_get("title"), "БЕСКОНЕЧНОЕ ЛЕТО"), "пробелы и \\r обрезаются");
    CHECK(cfg_int("audio", 9) == 1 && cfg_int("pos.left", 0) == 40 && cfg_int("pos.right", 0) == 210 && cfg_int("нет", 7) == 7, "числа, последнее значение побеждает, значение по умолчанию");
    uint16_t c; CHECK(cfg_color("color.Славя", &c) && c == (31 >> 0 | (0xb4 >> 3) << 5), "цвет #rrggbb -> RGB15");
    CHECK(!cfg_color("title", &c) && !cfg_color("нет", &c), "не цвет / нет ключа");
    CHECK(cfg_parse("", 0) == 0 && cfg_get("audio") == 0, "пустой файл сбрасывает старые значения");
    puts("ВСЁ ОК"); return 0;
}
