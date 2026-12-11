#ifndef ENGINE_AUDIO_INCLUDED
#define ENGINE_AUDIO_INCLUDED
/* Интерфейс звука. Сейчас реализация-заглушка (engine/audio_null.c). Настоящую (maxmod/soundbank) подключить вместо неё,
   не меняя остальной код. name - строка из сценария, напр. music_list["door"]; пустая строка = остановить музыку. */
void audio_music(const char *name);
void audio_sfx(const char *name);
const char *audio_current_music(void);   /* для тестов и отладки */
#endif
