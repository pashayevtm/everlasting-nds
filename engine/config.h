#ifndef ENGINE_CONFIG_INCLUDED
#define ENGINE_CONFIG_INCLUDED
#include <stdint.h>
/* Настройки из nitro:/config.bin (текст UTF-8, строки key=value, # - комментарий). Меняются в готовом ROM без пересборки.
   Ключи: title=текст заглавия | audio=1/0 | fade=1/0 по умолчанию | pos.<имя>=x (пиксели, 0..255) | color.<имя персонажа>=#rrggbb ... */
#define CFG_MAX 192
int         cfg_parse(const char *text, uint32_t len);     /* возвращает число прочитанных ключей, старые значения сбрасываются */
const char *cfg_get(const char *key);                      /* 0 если нет */
int         cfg_count(void);                               /* перебор: cfg_key(i)/cfg_val(i), i < cfg_count() */
const char *cfg_key(int i);
const char *cfg_val(int i);
int         cfg_int(const char *key, int def);
int         cfg_color(const char *key, uint16_t *rgb15);   /* "#rrggbb" -> RGB15; 1 = найдено */
#endif
