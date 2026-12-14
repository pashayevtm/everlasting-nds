#include "config.h"
#include <stdlib.h>
#include <string.h>
static char keys[CFG_MAX][48], vals[CFG_MAX][64]; static int n;
int cfg_parse(const char *t, uint32_t len) {
    n = 0; uint32_t i = 0;
    while (i < len && n < CFG_MAX) {
        uint32_t e = i; while (e < len && t[e] != '\n') e++;
        uint32_t b = i; while (b < e && (t[b] == ' ' || t[b] == '\t' || t[b] == '\r')) b++;
        uint32_t f = e; while (f > b && (t[f - 1] == '\r' || t[f - 1] == ' ' || t[f - 1] == '\t')) f--;
        if (b < f && t[b] != '#') {
            const char *eq = memchr(t + b, '=', f - b);
            if (eq) {
                uint32_t kl = (uint32_t)(eq - (t + b)); const char *v = eq + 1; uint32_t vl = (uint32_t)((t + f) - v);
                while (kl > 0 && t[b + kl - 1] == ' ') kl--;
                while (vl > 0 && (*v == ' ' || *v == '\t')) { v++; vl--; }
                if (kl > 47) kl = 47;
                if (vl > 63) vl = 63;
                memcpy(keys[n], t + b, kl); keys[n][kl] = 0; memcpy(vals[n], v, vl); vals[n][vl] = 0; n++;
            }
        }
        i = e + 1;
    }
    return n;
}
const char *cfg_get(const char *k) { for (int i = n - 1; i >= 0; i--) if (!strcmp(keys[i], k)) return vals[i]; return 0; }
int cfg_int(const char *k, int def) { const char *v = cfg_get(k); return v && *v ? atoi(v) : def; }
int cfg_color(const char *k, uint16_t *rgb) {
    const char *v = cfg_get(k); if (!v || v[0] != '#' || strlen(v) < 7) return 0;
    char *end; unsigned long x = strtoul(v + 1, &end, 16); if (end != v + 7) return 0;
    *rgb = (uint16_t)((((x >> 16) & 255) >> 3) | ((((x >> 8) & 255) >> 3) << 5) | (((x & 255) >> 3) << 10)); return 1;
}
int cfg_count(void) { return n; }
const char *cfg_key(int i) { return i >= 0 && i < n ? keys[i] : ""; }
const char *cfg_val(int i) { return i >= 0 && i < n ? vals[i] : ""; }
