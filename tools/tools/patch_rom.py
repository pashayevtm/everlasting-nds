#!/usr/bin/env python3
"""Правит готовый .nds без пересборки: название/иконка и замена файла в NitroFS (например assets.bin).
  patch_rom.py in.nds out.nds [--title "Строка1\\nСтрока2\\nСтрока3"] [--icon icon.png] [--nitro имя=файл]...
Новый файл дописывается в конец ROM, запись в FAT перенаправляется, размеры и контрольные суммы пересчитываются."""
import struct, sys
from PIL import Image

def crc16(b, c=0xFFFF):
    for x in b:
        c ^= x
        for _ in range(8): c = (c >> 1) ^ 0xA001 if c & 1 else c >> 1
    return c

def icon_tiles(path):
    im = Image.open(path).convert('RGBA').resize((32, 32), Image.NEAREST)
    q = Image.new('RGB', (32, 32)).quantize(1)  # заглушка типа
    rgb = Image.new('RGBA', (32, 32), (0, 0, 0, 0)); rgb.alpha_composite(im)
    pal_img = rgb.convert('RGB').quantize(15, method=Image.MEDIANCUT, dither=Image.NONE)
    pal = pal_img.getpalette()[:45] + [0] * (45 - len(pal_img.getpalette()[:45]))
    idx = list(pal_img.get_flattened_data() if hasattr(pal_img, 'get_flattened_data') else pal_img.getdata())
    al = list(rgb.getchannel('A').get_flattened_data() if hasattr(rgb.getchannel('A'), 'get_flattened_data') else rgb.getchannel('A').getdata())
    px = [0 if a < 128 else i + 1 for i, a in zip(idx, al)]       # 0 - прозрачный
    out = bytearray()
    for ty in range(4):
        for tx in range(4):
            for y in range(8):
                for x in range(0, 8, 2):
                    a = px[(ty * 8 + y) * 32 + tx * 8 + x]; b = px[(ty * 8 + y) * 32 + tx * 8 + x + 1]
                    out.append(a | (b << 4))
    pw = bytearray(32)
    for i in range(15):
        r, g, b = pal[3 * i:3 * i + 3]; struct.pack_into('<H', pw, 2 * (i + 1), (r >> 3) | ((g >> 3) << 5) | ((b >> 3) << 10))
    return bytes(out), bytes(pw)

def find_nitro(d, name):
    fnto, fnts, fato, fats = struct.unpack('<4I', d[0x40:0x50])
    # единственная корневая директория: [u32 off][u16 first_id][u16 parent], дальше записи (len|flag, имя)
    p = fnto + struct.unpack('<I', d[fnto:fnto + 4])[0]; fid = struct.unpack('<H', d[fnto + 4:fnto + 6])[0]
    while d[p]:
        ln = d[p] & 0x7F; isdir = d[p] & 0x80
        n = d[p + 1:p + 1 + ln].decode(); p += 1 + ln + (2 if isdir else 0)
        if not isdir:
            if n == name: return fato + 8 * fid
            fid += 1
    raise SystemExit(f'в NitroFS нет файла {name}')

def main():
    a = sys.argv[1:]
    d = bytearray(open(a[0], 'rb').read()); out = a[1]; i = 2
    title = icon = None; nitro = []
    while i < len(a):
        if a[i] == '--title': title = a[i + 1].replace('\\n', '\n'); i += 2
        elif a[i] == '--icon': icon = a[i + 1]; i += 2
        elif a[i] == '--nitro': k, v = a[i + 1].split('=', 1); nitro.append((k, v)); i += 2
        else: raise SystemExit(__doc__)
    bo = struct.unpack('<I', d[0x68:0x6C])[0]
    if title is not None or icon:
        if not bo: raise SystemExit('в ROM нет баннера')
        if icon:
            t, p = icon_tiles(icon); d[bo + 0x20:bo + 0x220] = t; d[bo + 0x220:bo + 0x240] = p
        if title is not None:
            enc = title.encode('utf-16le')[:0xFE]
            for l in range(6): d[bo + 0x240 + 0x100 * l:bo + 0x340 + 0x100 * l] = enc.ljust(0x100, b'\0')
            d[0:12] = (''.join(c for c in title.split('\n')[0] if ord(c) < 128).strip().upper() or 'EVERLASTING')[:11].encode().ljust(12, b'\0')
        struct.pack_into('<H', d, bo + 2, crc16(bytes(d[bo + 0x20:bo + 0x840])))
    used = struct.unpack('<I', d[0x80:0x84])[0]
    end = max(used, len(d))
    for name, path in nitro:
        data = open(path, 'rb').read(); ent = find_nitro(bytes(d), name)
        start = (end + 0x1FF) & ~0x1FF; d.extend(b'\xff' * (start - len(d))); d.extend(data); end = len(d)
        struct.pack_into('<2I', d, ent, start, start + len(data))
        print(f'{name}: {len(data)} байт -> смещение {start:#x}')
    if nitro:
        struct.pack_into('<I', d, 0x80, end)
        n = 0
        while (0x20000 << n) < end: n += 1
        d[0x14] = n; d.extend(b'\xff' * ((0x20000 << n) - len(d))) if len(d) < (0x20000 << n) else None
    struct.pack_into('<H', d, 0x15E, crc16(bytes(d[:0x15E])))
    open(out, 'wb').write(d); print(f'{out}: {len(d)} байт')
main()
