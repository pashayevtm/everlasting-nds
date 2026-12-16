#include "audio.h"
#include <string.h>
#define AUDIO_MAX 1024
#define MUS_BYTES (1u << 20)
#define SFX_BYTES (128u * 1024)
typedef struct { uint32_t hash, off, size; uint16_t rate; uint8_t fmt, flags; } Entry;   /* fmt: 0 ADPCM, 1 PCM16, 2 PCM8; flags&1 - зациклить */
static Entry idx[AUDIO_MAX]; static uint32_t count, cur_music; static AudioRead rd; static void *ctx; static int enabled;
static uint8_t musbuf[MUS_BYTES] __attribute__((aligned(4)));
static uint8_t sfxbuf[SFX_BYTES] __attribute__((aligned(4)));

static uint32_t r32(const uint8_t *p) { return p[0] | (p[1] << 8) | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24); }
static uint32_t fnv1a(const char *s) { uint32_t h = 0x811C9DC5u; for (; *s; s++) h = (h ^ (uint8_t)*s) * 0x01000193u; return h; }

/* ---- «железо»: на консоли libnds, на ПК - заглушка с счётчиками для тестов ---- */
#if defined(ARM9) || defined(__NDS__)
#include <nds.h>
static int mus_id = -1, sfx_id = -1;
static void hw_init(void) { soundEnable(); }
static void hw_stop(int music) {
    int *id = music ? &mus_id : &sfx_id;
    if (*id >= 0) { soundKill(*id); *id = -1; }
}
static void hw_play(const uint8_t *d, uint32_t n, int fmt, int rate, int loop, int music) {
    hw_stop(music);
    SoundFormat f = fmt == 0 ? SoundFormat_ADPCM : (fmt == 1 ? SoundFormat_16Bit : SoundFormat_8Bit);
    DC_FlushRange(d, n);                                     /* ARM7 читает ОЗУ напрямую - сбросить кэш ARM9 */
    int id = soundPlaySample(d, f, n, (u16)rate, music ? 96 : 120, 64, loop != 0, 0);
    if (music) mus_id = id; else sfx_id = id;
}
#else
int audio_dbg_plays, audio_dbg_stops, audio_dbg_rate, audio_dbg_fmt, audio_dbg_loop, audio_dbg_music; uint32_t audio_dbg_size; uint8_t audio_dbg_first;
static void hw_init(void) {}
static void hw_stop(int music) { (void)music; audio_dbg_stops++; }
static void hw_play(const uint8_t *d, uint32_t n, int fmt, int rate, int loop, int music) {
    audio_dbg_plays++; audio_dbg_size = n; audio_dbg_fmt = fmt; audio_dbg_rate = rate; audio_dbg_loop = loop; audio_dbg_music = music; audio_dbg_first = d[0];
}
#endif

int audio_init(AudioRead r, void *c) {
    uint8_t h[8]; count = 0; cur_music = 0; rd = r; ctx = c;
    if (!r || !r(c, 0, h, 8) || memcmp(h, "ESS1", 4)) return 0;
    uint32_t n = r32(h + 4); if (n > AUDIO_MAX) return 0;
    for (uint32_t i = 0; i < n; i++) {
        uint8_t e[16]; if (!r(c, 8 + 16 * i, e, 16)) { count = 0; return 0; }
        idx[i].hash = r32(e); idx[i].off = r32(e + 4); idx[i].size = r32(e + 8);
        idx[i].rate = (uint16_t)(e[12] | (e[13] << 8)); idx[i].fmt = e[14]; idx[i].flags = e[15];
    }
    count = n; return (int)n;
}
void audio_enable(int on) { if (on && !enabled) hw_init(); enabled = on != 0; if (!enabled) { hw_stop(1); hw_stop(0); cur_music = 0; } }
static const Entry *find(const char *name) {
    uint32_t h = fnv1a(name); int lo = 0, hi = (int)count - 1;
    while (lo <= hi) { int m = (lo + hi) / 2; if (idx[m].hash == h) return &idx[m]; if (idx[m].hash < h) lo = m + 1; else hi = m - 1; }
    return 0;
}
static void play(const char *name, int music) {
    if (!enabled || !count || !name) return;
    if (!*name) { hw_stop(music); if (music) cur_music = 0; return; }
    uint32_t h = fnv1a(name);
    if (music && h == cur_music) return;                       /* тот же трек уже играет */
    const Entry *e = find(name); uint8_t *buf = music ? musbuf : sfxbuf; uint32_t cap = music ? MUS_BYTES : SFX_BYTES;
    if (!e || e->size > cap || e->size == 0 || !rd(ctx, e->off, buf, e->size)) return;
    hw_play(buf, e->size, e->fmt, e->rate, music ? 1 : (e->flags & 1), music);
    if (music) cur_music = h;
}
void audio_music(const char *name) { play(name, 1); }
void audio_sfx(const char *name) { play(name, 0); }
