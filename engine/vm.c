#include "vm.h"
#include <string.h>
static uint16_t r16(const uint8_t *p) { return (uint16_t)(p[0] | (p[1] << 8)); }
static uint32_t r32(const uint8_t *p) { return p[0] | (p[1] << 8) | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24); }
static const uint32_t CODE = 20;
static const uint8_t ZEROS[96];
#define SNONE 0xFFFFFFFFu                       /* при ошибке чтения: нули = опкод END */

static int mem_read(void *ctx, uint32_t off, void *dst, uint32_t n) { memcpy(dst, (const uint8_t *)ctx + off, n); return 1; }

/* Указатель на n (<= 96) байт по смещению off; действителен до следующего peek. */
static const uint8_t *peek(VM *v, uint32_t off, uint32_t n) {
    if (off >= v->pg_off && off + n <= v->pg_off + v->pg_len) return v->page + (off - v->pg_off);
    if (off >= v->size) return ZEROS;
    uint32_t len = VM_PAGE; if (off + len > v->size) len = v->size - off;
    if (len < n || !v->rd(v->ctx, off, v->page, len)) { v->pg_len = 0; return ZEROS; }
    v->pg_off = off; v->pg_len = len; return v->page;
}
/* Читает строку по id в буфер dst (VM_STR). Возвращает dst или 0. */
static const char *readstr(VM *v, uint32_t id, char *dst) {
    if (id == SNONE || id >= v->nstr) return 0;
    uint32_t off = r32(peek(v, v->stroff + 4u * id, 4)), n = 0;
    while (n < VM_STR - 1 && off + n < v->size) {
        uint32_t chunk = 64; if (chunk > VM_STR - 1 - n) chunk = VM_STR - 1 - n; if (off + n + chunk > v->size) chunk = v->size - off - n;
        if (!v->rd(v->ctx, off + n, dst + n, chunk)) break;
        const char *z = memchr(dst + n, 0, chunk);
        if (z) { n = (uint32_t)(z - dst); break; }
        n += chunk;
    }
    if (n >= VM_STR - 1) while (n > 0 && ((uint8_t)dst[n - 1] & 0x80)) { n--; if (((uint8_t)dst[n] & 0xC0) != 0x80) break; }   /* не рвать UTF-8 */
    dst[n] = 0; return dst;
}
static const char *S(VM *v, uint32_t id) {
    if (id == SNONE || id >= v->nstr) return 0;
    int s = v->slot < VM_SLOTS - 1 ? v->slot++ : VM_SLOTS - 2;
    return readstr(v, id, v->sbuf[s]);
}
const char *vm_svar(VM *v, int idx) {
    const char *s = readstr(v, v->svars[idx & (VM_MAX_SVARS - 1)], v->sbuf[VM_SLOTS - 1]); return s ? s : "";
}
int vm_init_src(VM *v, VMRead rd, void *ctx, uint32_t size) {
    uint8_t h[20];
    memset(v, 0, sizeof *v); memset(v->svars, 0xFF, sizeof v->svars);
    v->rd = rd; v->ctx = ctx; v->size = size;
    if (size < 20 || !rd(ctx, 0, h, 20) || memcmp(h, "ESN2", 4)) return 0;
    v->nstr = r32(h + 4); v->stroff = r32(h + 8);
    v->pc = r32(h + 12) + r32(h + 16);   /* code_off + entry */
    v->ev_pc = v->pc; return 1;
}
int vm_init(VM *v, const uint8_t *data, uint32_t size) { return vm_init_src(v, mem_read, (void *)data, size); }

int vm_next(VM *v, Event *e) {
    memset(e, 0, sizeof *e); v->slot = 0;
    for (;;) {
        if (v->pc >= v->size) { e->type = EV_END; return 0; }
        const uint8_t *p = peek(v, v->pc, 16);        /* самая длинная команда без MENU - 13 байт */
        v->ev_pc = v->pc;                             /* начало текущей команды: сюда возвращаемся при загрузке */
        switch (p[0]) {
        case 0: e->type = EV_END; return 0;
        case 1: { uint32_t a = r32(p+1), b = r32(p+5), id = r32(p+9); v->pc += 13;
                  e->type = EV_SAY; e->a = S(v, a); e->b = S(v, b); e->id = id; return 1; }
        case 2: { uint32_t a = r32(p+1); v->pc += 5; e->type = EV_BG; e->a = S(v, a); return 1; }
        case 3: { uint32_t a = r32(p+1), b = r32(p+5), pp = r32(p+9); v->pc += 13; e->type = EV_SHOW; e->a = S(v, a); e->b = S(v, b); e->c = S(v, pp); return 1; }
        case 4: { uint32_t a = r32(p+1); v->pc += 5; e->type = EV_HIDE; e->a = S(v, a); return 1; }
        case 5: { uint32_t a = r32(p+1); v->pc += 5; e->type = EV_MUSIC; e->a = S(v, a); return 1; }
        case 6: v->pc = CODE + r32(p+1); break;
        case 7: {
            int n = p[1], cnt = 0;
            uint32_t base = v->pc;
            for (int pass = 0; pass < 2 && !cnt; pass++) {          /* pass 1: если все скрыты - показываем все */
                for (int i = 0; i < n && cnt < 8; i++) {
                    const uint8_t *q = peek(v, base + 2 + 10u * i, 10);
                    uint32_t sid = r32(q), addr = CODE + r32(q + 4); uint16_t vf = r16(q + 8);
                    if (!pass && vf != 0xFFFF && v->vars[vf & (VM_MAX_VARS - 1)] == 0) continue;
                    e->choice[cnt] = S(v, sid); v->menu_addr[cnt] = addr; cnt++;
                }
            }
            e->type = EV_MENU; e->n = cnt; v->menu_n = cnt; v->pc = base + 2 + 10u * n; return 1;
        }
        case 8:  v->vars[r16(p+1) & (VM_MAX_VARS - 1)] = (int16_t)r16(p+3); v->pc += 5; break;
        case 9:  v->vars[r16(p+1) & (VM_MAX_VARS - 1)] += (int16_t)r16(p+3); v->pc += 5; break;
        case 10: {
            int a = v->vars[r16(p+1) & (VM_MAX_VARS - 1)], b = (p[3] & 0x80) ? v->vars[r16(p+4) & (VM_MAX_VARS - 1)] : (int16_t)r16(p+4), ok = 0;
            switch (p[3] & 0x7f) { case 0: ok = a==b; break; case 1: ok = a!=b; break; case 2: ok = a>b; break;
                                   case 3: ok = a<b; break; case 4: ok = a>=b; break; case 5: ok = a<=b; break; }
            v->pc = ok ? v->pc + 10 : CODE + r32(p+6);
            break;
        }
        case 11: if (v->sp < VM_STACK) v->stack[v->sp++] = v->pc + 5; v->pc = CODE + r32(p+1); break;
        case 12: if (v->sp == 0) { e->type = EV_END; return 0; } v->pc = v->stack[--v->sp]; break;
        case 14: { uint32_t a = r32(p+1); v->pc += 5; e->type = EV_SFX; e->a = S(v, a); return 1; }
        case 13: v->svars[r16(p+1) & (VM_MAX_SVARS - 1)] = r32(p+3); v->pc += 7; break;
        default: e->type = EV_END; return 0;
        }
    }
}
void vm_choose(VM *v, int i) { if (i < 0) i = 0; if (i >= v->menu_n) i = v->menu_n - 1; v->pc = v->menu_addr[i]; }
void vm_save(const VM *v, VMSave *s) { s->pc = v->ev_pc; s->sp = (uint32_t)v->sp; memcpy(s->vars, v->vars, sizeof s->vars); memcpy(s->stack, v->stack, sizeof s->stack); memcpy(s->svars, v->svars, sizeof s->svars); }
void vm_load(VM *v, const VMSave *s) { v->pc = v->ev_pc = s->pc; v->sp = s->sp > VM_STACK ? VM_STACK : (int)s->sp; memcpy(v->vars, s->vars, sizeof s->vars); memcpy(v->stack, s->stack, sizeof s->stack); memcpy(v->svars, s->svars, sizeof s->svars); }
