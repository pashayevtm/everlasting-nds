#include "audio.h"
#include <string.h>
static char cur[64];
void audio_music(const char *name) { strncpy(cur, name ? name : "", sizeof cur - 1); cur[sizeof cur - 1] = 0; }
void audio_sfx(const char *name) { (void)name; }
const char *audio_current_music(void) { return cur; }
