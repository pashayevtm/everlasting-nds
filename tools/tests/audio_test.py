#!/usr/bin/env python3
"""Звук: кодер ADPCM (проверка по декодеру), пакет ESS1 и ядро engine/audio.c на ПК (с заглушкой железа)."""
import math, os, struct, subprocess, sys, tempfile, wave
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.join(here, '..'); sys.path.insert(0, os.path.join(root, 'tools'))
import mkaudio
fails = 0
def check(c, m):
    global fails; fails += not c; print(('ok  ' if c else 'FAIL'), m)
tmp = tempfile.mkdtemp()
def wav(name, rate, secs, f):
    p = os.path.join(tmp, name)
    with wave.open(p, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
        w.writeframes(b''.join(struct.pack('<h', int(12000 * math.sin(2 * math.pi * f * i / rate))) for i in range(int(rate * secs))))
    return p
m = wav('m.wav', 22050, 1.0, 440); s = wav('s.wav', 22050, 0.2, 880)
samples = mkaudio.load_any(m, 16000)
enc = mkaudio.adpcm_encode(samples); dec = mkaudio.adpcm_decode(enc)[:len(samples)]
num = sum(x * x for x in samples); den = sum((a - b) ** 2 for a, b in zip(samples, dec)) or 1
snr = 10 * math.log10(num / den)
check(len(enc) % 4 == 0 and len(enc) < len(samples) * 2 // 3, f'ADPCM: размер кратен 4, сжатие в ~4 раза ({len(enc)} байт)')
check(snr > 20, f'ADPCM: отношение сигнал/шум {snr:.1f} дБ > 20')
tsv = os.path.join(tmp, 'l.tsv'); open(tsv, 'w').write(f'music_theme\t{m}\tmusic\nsfx_beep\t{s}\tsfx\nsfx_hum\t{s}\tloop\n')
pk = os.path.join(tmp, 'a.bin'); subprocess.check_call([sys.executable, os.path.join(root, 'tools', 'mkaudio.py'), pk, tsv], stdout=subprocess.DEVNULL)
b = open(pk, 'rb').read(); n = struct.unpack('<I', b[4:8])[0]
check(b[:4] == b'ESS1' and n == 3, 'пакет ESS1: заголовок и число звуков')
hs = [struct.unpack('<I', b[8 + 16 * i:12 + 16 * i])[0] for i in range(n)]; check(hs == sorted(hs), 'индекс отсортирован по хэшу')
exe = os.path.join(tmp, 'at'); src = open(os.path.join(here, 'audio_test.c'), 'w')
src.write(r'''// Сгенерировано audio_test.py: ядро audio.c на ПК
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
''') ; src.close()
subprocess.check_call(['gcc', '-Wall', '-Wextra', '-I' + os.path.join(root, 'engine'), os.path.join(here, 'audio_test.c'), os.path.join(root, 'engine', 'audio.c'), '-o', exe])
o = subprocess.run([exe, pk], capture_output=True, text=True); print(o.stdout, end=''); fails += o.returncode != 0
print('ВСЁ ОК' if not fails else f'ПРОВАЛЕНО {fails}'); sys.exit(1 if fails else 0)
