#ifndef VM_H
#define VM_H
#include <stdint.h>
typedef enum { EV_END, EV_SAY, EV_BG, EV_SHOW, EV_HIDE, EV_MUSIC, EV_MENU, EV_SFX } EvType;
typedef struct { EvType type; const char *a, *b, *c; int n; const char *choice[8]; uint32_t id; uint8_t was_read; } Event;
/* Источник байткода: читает n байт с позиции off. Возврат 1 = успех. Память, файл NitroFS и т.п. - сценарий читается по частям. */
typedef int (*VMRead)(void *ctx, uint32_t off, void *dst, uint32_t n);
#ifndef VM_PAGE
#define VM_PAGE 512                 /* страница кэша кода (не меньше 96) */
#endif
#define VM_STR 1024                 /* максимум байт в одной строке */
#define VM_MAX_VARS 1024            /* числовые переменные (int16) */
#define VM_MAX_SVARS 256            /* строковые переменные */
#define VM_STACK 32                 /* глубина call */
#define VM_SLOTS 10                 /* буферы строк: до 8 вариантов выбора + запас; живут до следующего vm_next */
typedef struct {
    VMRead rd; void *ctx; uint32_t size, stroff, nstr, pc, ev_pc;
    int16_t vars[VM_MAX_VARS]; uint32_t menu_addr[8]; uint32_t stack[VM_STACK]; int sp, menu_n; uint32_t svars[VM_MAX_SVARS];
    uint8_t page[VM_PAGE]; uint32_t pg_off, pg_len; int slot;
    char sbuf[VM_SLOTS][VM_STR];
} VM;
int  vm_init(VM *v, const uint8_t *data, uint32_t size);                 /* байткод целиком в памяти; 0 = ошибка формата */
int  vm_init_src(VM *v, VMRead rd, void *ctx, uint32_t size);            /* байткод читается по частям */
int  vm_next(VM *v, Event *e);                                           /* 0 = скрипт закончен */
const char *vm_svar(VM *v, int idx);                                     /* значение строковой переменной или "" (до следующего vm_svar) */
void vm_choose(VM *v, int i);                                            /* после EV_MENU */
typedef struct { uint32_t pc, sp; int16_t vars[VM_MAX_VARS]; uint32_t stack[VM_STACK]; uint32_t svars[VM_MAX_SVARS]; } VMSave;
void vm_save(const VM *v, VMSave *s);
void vm_load(VM *v, const VMSave *s);
#endif
