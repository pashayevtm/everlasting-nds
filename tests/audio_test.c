// Сгенерировано audio_test.py: ядро audio.c на ПК
#include <stdio.h>
#include <string.h>
#include "audio.h"
extern int audio_dbg_plays, audio_dbg_stops, audio_dbg_rate, audio_dbg_fmt, audio_dbg_loop, audio_dbg_music; extern uint32_t audio_dbg_size;
static int frd(void *c, uint32_t o, void *d, uint32_t n) { FILE *f = c; return fseek(f, (long)o, SEEK_SET) == 0 && fread(d, 1, n, f) == n; }
#define CHECK(c, m) do { if (!(c)) { printf("FAIL %s\n", m); return 1; } else printf("ok   %s\n", m); } while (0)
int main(int argc, char **argv) {
    if (argc < 2) return 2; FILE *f = fopen(argv[1], "rb"); if (!f) return 2;
    CHECK(audio_init(frd, f) == 3, "audio_init: 3 звука");
    audio_music("music_theme"); CHECK(audio_dbg_plays == 0, "выключено по умолчанию: ничего не играет");
    audio_enable(1);
    audio_music("music_theme"); CHECK(audio_dbg_plays == 1 && audio_dbg_music == 1 && audio_dbg_loop == 1 && audio_dbg_rate == 16000 && audio_dbg_fmt == 0, "музыка: ADPCM 16 кГц, зациклена");
    audio_music("music_theme"); CHECK(audio_dbg_plays == 1, "тот же трек не перезапускается");
    audio_sfx("sfx_beep"); CHECK(audio_dbg_plays == 2 && audio_dbg_music == 0 && audio_dbg_loop == 0 && audio_dbg_rate == 22050, "эффект: 22 кГц, без цикла");
    audio_sfx("sfx_hum"); CHECK(audio_dbg_plays == 3 && audio_dbg_loop == 1, "эффект с флагом loop зациклен");
    audio_sfx("нет_такого"); CHECK(audio_dbg_plays == 3, "неизвестный звук игнорируется");
    int st = audio_dbg_stops; audio_music(""); CHECK(audio_dbg_stops == st + 1, "пустое имя останавливает музыку");
    audio_music("music_theme"); CHECK(audio_dbg_plays == 4, "после остановки трек снова запускается");
    audio_enable(0); audio_sfx("sfx_beep"); CHECK(audio_dbg_plays == 4, "после выключения звуки не играют");
    puts("ВСЁ ОК"); return 0;
}
