#!/usr/bin/env python3
"""Работа с файловой системой (NitroFS) внутри готового .nds без пересборки.
  rom_tool.py list rom.nds
  rom_tool.py extract rom.nds путь/в/ROM файл_на_диске
  rom_tool.py replace rom.nds out.nds путь=файл [путь=файл ...]
  rom_tool.py ndsonly rom.nds out.nds    - убрать признак DSi (unitcode=0) и DSi-поля заголовка
Если новый файл не больше старого, он пишется на то же место; иначе дописывается в конец ROM, запись FAT перенаправляется.
Размеры и контрольная сумма заголовка пересчитываются. Код (ARM9/ARM7) не трогается."""
import struct, sys

def crc16(b, c=0xFFFF):
    for x in b:
        c ^= x
        for _ in range(8): c = (c >> 1) ^ 0xA001 if c & 1 else c >> 1
    return c

class Rom:
    def __init__(self, data):
        self.d = bytearray(data)
        self.fnto, self.fnts, self.fato, self.fats = struct.unpack('<4I', self.d[0x40:0x50])
        self.files = {}; self._walk(0xF000, '')
    def _walk(self, did, prefix):
        base = self.fnto + 8 * (did & 0xFFF)
        off, fid, _ = struct.unpack('<IHH', self.d[base:base + 8]); p = self.fnto + off
        while True:
            b = self.d[p]; p += 1
            if b == 0: break
            ln = b & 0x7F; name = self.d[p:p + ln].decode('utf-8', 'replace'); p += ln
            if b & 0x80:
                sub = struct.unpack('<H', self.d[p:p + 2])[0]; p += 2; self._walk(sub, prefix + name + '/')
            else:
                self.files[prefix + name] = fid; fid += 1
    def span(self, path):
        fid = self.files[path]; return struct.unpack('<2I', self.d[self.fato + 8 * fid:self.fato + 8 * fid + 8])
    def read(self, path):
        s, e = self.span(path); return bytes(self.d[s:e])
    def replace(self, path, data):
        if path not in self.files: raise SystemExit(f'в ROM нет файла {path} (список: rom_tool.py list)')
        s, e = self.span(path); fid = self.files[path]; ent = self.fato + 8 * fid
        if len(data) <= e - s:
            self.d[s:s + len(data)] = data; struct.pack_into('<2I', self.d, ent, s, s + len(data))
        else:
            used = max(struct.unpack('<I', self.d[0x80:0x84])[0], len(self.d)); start = (used + 0x1FF) & ~0x1FF
            self.d.extend(b'\xff' * (start - len(self.d))); self.d.extend(data)
            struct.pack_into('<2I', self.d, ent, start, start + len(data))
    def nds_only(self):
        """Сделать из DSi-совместимого ROM обычный NDS: unitcode=0 и очистка DSi-расширения заголовка (0x180..0xFFF).
        Нужно эмуляторам, которые видят unitcode=2 и пытаются загрузиться как DSi (белый экран)."""
        self.d[0x12] = 0
        for i in range(0x180, min(0x1000, len(self.d))): self.d[i] = 0
    def finish(self):
        end = len(self.d); n = 0
        while (0x20000 << n) < end: n += 1
        struct.pack_into('<I', self.d, 0x80, end); self.d[0x14] = n
        struct.pack_into('<H', self.d, 0x15E, crc16(bytes(self.d[:0x15E])))
        return bytes(self.d)

def main():
    a = sys.argv[1:]
    if len(a) < 2: raise SystemExit(__doc__)
    r = Rom(open(a[1], 'rb').read())
    if a[0] == 'list':
        for p, fid in sorted(r.files.items(), key=lambda kv: kv[1]):
            s, e = r.span(p); print(f'{fid:4d}  {e - s:10d}  @{s:#010x}  {p}')
    elif a[0] == 'extract' and len(a) == 4:
        open(a[3], 'wb').write(r.read(a[2])); print('ok', a[2], '->', a[3])
    elif a[0] == 'ndsonly' and len(a) == 3:
        r.nds_only(); open(a[2], 'wb').write(r.finish()); print(a[2], 'готов: обычный NDS (unitcode 0)')
    elif a[0] == 'replace' and len(a) >= 4:
        for kv in a[3:]:
            p, f = kv.split('=', 1); r.replace(p, open(f, 'rb').read()); print('заменён', p)
        open(a[2], 'wb').write(r.finish()); print(a[2], 'готов')
    else: raise SystemExit(__doc__)
if __name__ == '__main__': main()
