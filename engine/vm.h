#ifndef VM_H
#define VM_H
#include <stdint.h>
typedef enum { EV_END, EV_SAY, EV_BG, EV_SHOW, EV_HIDE, EV_MUSIC, EV_MENU } EvType;
typedef struct { EvType type; const char *a, *b; int n; const char *choice[8]; uint16_t id; uint8_t was_read; } Event;
typedef struct {
    const uint8_t *d; uint32_t size, stroff, nstr, pc, ev_pc;
    int16_t vars[256]; uint32_t menu_addr[8]; uint32_t stack[16]; int sp, menu_n; uint16_t svars[64];
} VM;
int  vm_init(VM *v, const uint8_t *data, uint32_t size);   /* 0 = ошибка формата */
int  vm_next(VM *v, Event *e);                              /* 0 = скрипт закончен */
const char *vm_svar(const VM *v, int idx);                  /* значение строковой переменной или "" */
void vm_choose(VM *v, int i);                               /* после EV_MENU */
/* Сохранение = pc + vars; см. vm_save/vm_load */
typedef struct { uint32_t pc, sp; int16_t vars[256]; uint32_t stack[16]; uint16_t svars[64]; } VMSave;
void vm_save(const VM *v, VMSave *s);
void vm_load(VM *v, const VMSave *s);
#endif
