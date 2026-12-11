#include "vm.h"
#include <string.h>
static uint16_t r16(const uint8_t *p) { return (uint16_t)(p[0] | (p[1] << 8)); }
static uint32_t r32(const uint8_t *p) { return p[0] | (p[1] << 8) | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24); }
static const char *S(const VM *v, uint16_t id) {
    if (id == 0xFFFF || id >= v->nstr) return 0;
    return (const char *)v->d + r32(v->d + v->stroff + 4u * id);
}
int vm_init(VM *v, const uint8_t *d, uint32_t size) {
    if (size < 20 || memcmp(d, "ESN1", 4)) return 0;
    memset(v, 0, sizeof *v); memset(v->svars, 0xFF, sizeof v->svars);
    v->d = d; v->size = size; v->nstr = r32(d + 4); v->stroff = r32(d + 8);
    v->pc = r32(d + 12) + r32(d + 16);   /* code_off + entry */
    v->ev_pc = v->pc;
    return 1;
}
static const uint32_t CODE = 20;
int vm_next(VM *v, Event *e) {
    const uint8_t *d = v->d;
    memset(e, 0, sizeof *e);
    for (;;) {
        if (v->pc >= v->size) { e->type = EV_END; return 0; }
        const uint8_t *p = d + v->pc;
        v->ev_pc = v->pc;                 /* начало текущей команды: сюда возвращаемся при загрузке */
        switch (p[0]) {
        case 0: e->type = EV_END; return 0;
        case 1: e->type = EV_SAY; e->a = S(v, r16(p+1)); e->b = S(v, r16(p+3)); e->id = r16(p+5); v->pc += 7; return 1;
        case 2: e->type = EV_BG;    e->a = S(v, r16(p+1)); v->pc += 3; return 1;
        case 3: e->type = EV_SHOW;  e->a = S(v, r16(p+1)); e->b = S(v, r16(p+3)); v->pc += 5; return 1;
        case 4: e->type = EV_HIDE;  e->a = S(v, r16(p+1)); v->pc += 3; return 1;
        case 5: e->type = EV_MUSIC; e->a = S(v, r16(p+1)); v->pc += 3; return 1;
        case 6: v->pc = CODE + r32(p+1); break;
        case 7: {
            int n = p[1], cnt = 0, any = 0;
            for (int pass = 0; pass < 2 && !cnt; pass++) {          /* pass 1: если все скрыты - показываем все */
                any = pass;
                for (int i = 0; i < n && cnt < 8; i++) {
                    const uint8_t *q = p + 2 + 8 * i; uint16_t vf = r16(q + 6);
                    if (!any && vf != 0xFFFF && v->vars[vf & 255] == 0) continue;
                    e->choice[cnt] = S(v, r16(q)); v->menu_addr[cnt] = CODE + r32(q + 2); cnt++;
                }
            }
            e->type = EV_MENU; e->n = cnt; v->menu_n = cnt; v->pc += 2 + 8u * n; return 1;
        }
        case 8: v->vars[r16(p+1) & 255] = (int16_t)r16(p+3); v->pc += 5; break;
        case 9: v->vars[r16(p+1) & 255] += (int16_t)r16(p+3); v->pc += 5; break;
        case 10: {
            int a = v->vars[r16(p+1) & 255], b = (p[3] & 0x80) ? v->vars[r16(p+4) & 255] : (int16_t)r16(p+4), ok = 0;
            switch (p[3] & 0x7f) { case 0: ok = a==b; break; case 1: ok = a!=b; break; case 2: ok = a>b; break;
                            case 3: ok = a<b; break; case 4: ok = a>=b; break; case 5: ok = a<=b; break; }
            v->pc = ok ? v->pc + 10 : CODE + r32(p+6);
            break;
        }
        case 13: v->svars[r16(p+1) & 63] = r16(p+3); v->pc += 5; break;
        case 11:
            if (v->sp < 16) v->stack[v->sp++] = v->pc + 5;
            v->pc = CODE + r32(p+1); break;
        case 12:
            if (v->sp == 0) { e->type = EV_END; return 0; }
            v->pc = v->stack[--v->sp]; break;
        default: e->type = EV_END; return 0;
        }
    }
}
const char *vm_svar(const VM *v, int idx) { const char *s = S(v, v->svars[idx & 63]); return s ? s : ""; }
void vm_choose(VM *v, int i) { if (i < 0) i = 0; if (i >= v->menu_n) i = v->menu_n - 1; v->pc = v->menu_addr[i]; }
void vm_save(const VM *v, VMSave *s) { s->pc = v->ev_pc; s->sp = (uint32_t)v->sp; memcpy(s->vars, v->vars, sizeof s->vars); memcpy(s->stack, v->stack, sizeof s->stack); memcpy(s->svars, v->svars, sizeof s->svars); }
void vm_load(VM *v, const VMSave *s) { v->pc = v->ev_pc = s->pc; v->sp = s->sp > 16 ? 16 : (int)s->sp; memcpy(v->vars, s->vars, sizeof s->vars); memcpy(v->stack, s->stack, sizeof s->stack); memcpy(v->svars, s->svars, sizeof s->svars); }
