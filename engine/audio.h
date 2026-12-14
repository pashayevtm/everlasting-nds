#ifndef ENGINE_AUDIO_INCLUDED
#define ENGINE_AUDIO_INCLUDED
#include <stdint.h>
/* Звук из пакета nitro:/audio.bin (ESS1): ADPCM/PCM, музыка целиком в ОЗУ (до 1 МБ), эффекты до 128 КБ.
   Включается настройкой audio=1 в config.bin - без пересборки можно выключить, если звук ведёт себя плохо. */
typedef int (*AudioRead)(void *ctx, uint32_t off, void *dst, uint32_t n);
int  audio_init(AudioRead rd, void *ctx);      /* число звуков в пакете, 0 если пакета нет или формат неверный */
void audio_enable(int on);
void audio_music(const char *name);            /* "" - остановить; повтор того же трека не перезапускает */
void audio_sfx(const char *name);              /* "" - остановить эффект */
#endif
