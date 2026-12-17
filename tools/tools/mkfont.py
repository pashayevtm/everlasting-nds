#!/usr/bin/env python3
"""Генерирует data/font.bin (растровый пропорциональный шрифт) из TTF.
Формат: u16 count, u8 height, u8 0 | u16 codepoints[count] (по возрастанию) | записи: u8 width + height*u16 строк (бит15 = левый пиксель).
Шрифт DejaVu Sans Condensed (свободная лицензия Bitstream Vera/DejaVu, встраивание разрешено; приложите LICENSE при распространении)."""
import struct, sys
from PIL import Image, ImageDraw, ImageFont
TTF = sys.argv[2] if len(sys.argv) > 2 else '/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed.ttf'
SIZE = 10
chars = [chr(c) for c in range(32, 127)]
chars += [chr(c) for c in range(0x410, 0x450)] + ['Ё', 'ё']
chars += list('«»—–…№“”„’‘•')
f = ImageFont.truetype(TTF, SIZE)
asc, desc = f.getmetrics(); H = asc + desc
chars = sorted(set(chars), key=ord)
recs = []
for ch in chars:
    w = max(1, round(f.getlength(ch))) + (0 if ch == ' ' else 1)   # +1 пиксель межбуквенного интервала
    if ch == ' ': w = 3
    if w > 15: raise SystemExit(f'глиф {ch!r} шире 15')
    im = Image.new('1', (16, H), 0); d = ImageDraw.Draw(im); d.fontmode = '1'
    d.text((0, 0), ch, font=f, fill=1)
    rows = []
    for y in range(H):
        v = 0
        for x in range(16):
            if im.getpixel((x, y)): v |= 0x8000 >> x
        rows.append(v & (0xFFFF << (16 - w)) & 0xFFFF)
    recs.append((ord(ch), w, rows))
out = struct.pack('<HBB', len(recs), H, 0)
out += b''.join(struct.pack('<H', c) for c, _, _ in recs)
for _, w, rows in recs: out += bytes([w]) + b''.join(struct.pack('<H', r) for r in rows)
open(sys.argv[1], 'wb').write(out)
print(f'{sys.argv[1]}: {len(out)} байт, {len(recs)} глифов, высота {H}')
