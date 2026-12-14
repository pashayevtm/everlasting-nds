#!/usr/bin/env python3
"""Пакует PNG/JPG из каталога в assets.bin (ESA2) для движка.
Имя ассета = имя файла без расширения. Фоны (имя начинается с 'bg_' или 'cg_') -> 256x192 без прозрачности;
остальное (спрайты) -> сохраняет размер, альфа<128 = прозрачно (индекс 0).
Пиксели сжимаются RLE (PackBits), если так меньше; --raw отключает сжатие.
Использование: mkassets.py out.bin каталог [--raw]"""
import os, struct, sys
from PIL import Image
def px(im): return list(im.get_flattened_data()) if hasattr(im, 'get_flattened_data') else list(im.getdata())
def c15(r, g, b): return 0x8000 | (r >> 3) | ((g >> 3) << 5) | ((b >> 3) << 10)
def rle(data):
    """c<128: c+1 байт литералов; c>=128: следующий байт повторить c-126 раз (2..129)."""
    out = bytearray(); i = 0; n = len(data)
    while i < n:
        j = i + 1
        while j < n and data[j] == data[i] and j - i < 129: j += 1
        if j - i >= 2: out += bytes([126 + (j - i), data[i]]); i = j; continue
        k = i + 1
        while k < n and k - i < 128 and not (k + 1 < n and data[k] == data[k + 1]): k += 1
        out += bytes([k - i - 1]) + data[i:k]; i = k
    return bytes(out)
def conv(path, name, raw=False):
    im = Image.open(path).convert('RGBA')
    is_bg = name.startswith(('bg_', 'cg_', 'anim_'))
    if is_bg:
        im = im.convert('RGB')
        if name.startswith('bg_'):                      # фон: по высоте 192, обрезка по центру до 256 (тот же масштаб, что у спрайтов)
            k = 192 / im.height; im = im.resize((max(256, round(im.width * k)), 192), Image.LANCZOS); x0 = (im.width - 256) // 2; im = im.crop((x0, 0, x0 + 256, 192))
        else:                                           # CG и анимация: вписать целиком, пустое место чёрное
            k = min(256 / im.width, 192 / im.height)
            im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
            canvas = Image.new('RGB', (256, 192), (0, 0, 0)); canvas.paste(im, ((256 - im.width) // 2, (192 - im.height) // 2)); im = canvas
        q = im.quantize(256, method=Image.MEDIANCUT, dither=Image.FLOYDSTEINBERG)
        pal = q.getpalette()[:768]; pix = bytes(px(q)); n = len(pal) // 3; flags = 0
    else:
        a = im.getchannel('A'); rgb = im.convert('RGB')
        q = rgb.quantize(255, method=Image.MEDIANCUT, dither=Image.NONE)
        p = q.getpalette()[:765]; n = len(p) // 3 + 1; flags = 1
        pal = [0, 0, 0] + p
        pix = bytes(0 if av < 128 else i + 1 for i, av in zip(px(q), px(a)))
    palw = b''.join(struct.pack('<H', c15(pal[3*i], pal[3*i+1], pal[3*i+2])) for i in range(n))
    packed = rle(pix)
    if not raw and len(packed) < len(pix): flags |= 2; pix = packed
    return struct.pack('<HHHH', im.width, im.height, n, flags) + palw + pix
def main():
    out, d = sys.argv[1], sys.argv[2]; raw = '--raw' in sys.argv
    items = []
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        base, ext = os.path.splitext(f)
        if ext.lower() in ('.png', '.jpg', '.jpeg', '.webp', '.bmp'):
            items.append((base, conv(os.path.join(d, f), base, raw)))
    def fnv(n):
        h = 0x811C9DC5
        for c in n.encode(): h = ((h ^ c) * 0x01000193) & 0xFFFFFFFF
        return h
    hs = {}
    for name, _ in items:
        h = fnv(name)
        if h in hs: raise SystemExit(f'коллизия хэша: {name} и {hs[h]}')
        hs[h] = name
    hdr = 8 + 12 * len(items); data = b''; ent = b''
    for name, blob in sorted(items, key=lambda it: fnv(it[0])):      # сортировка по хэшу для двоичного поиска
        ent += struct.pack('<III', fnv(name), hdr + len(data), len(blob)); data += blob
    with open(out, 'wb') as fo: fo.write(b'ESA2' + struct.pack('<I', len(items)) + ent + data)
    print(f'{out}: {hdr + len(data)} байт, ассетов {len(items)}')
main()
