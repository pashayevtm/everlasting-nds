#!/usr/bin/env python3
"""Пакует PNG/JPG из каталога в assets.bin (ESA1) для движка.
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
    is_bg = name.startswith(('bg_', 'cg_'))
    if is_bg:
        im = im.convert('RGB').resize((256, 192), Image.LANCZOS)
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
            if len(base) > 23: raise SystemExit(f'имя слишком длинное: {base}')
            items.append((base, conv(os.path.join(d, f), base, raw)))
    hdr = 8 + 32 * len(items); off = hdr; ent = b''; data = b''
    for name, blob in items:
        ent += name.encode().ljust(24, b'\0') + struct.pack('<II', off + len(data), len(blob)); data += blob
    with open(out, 'wb') as fo: fo.write(b'ESA1' + struct.pack('<I', len(items)) + ent + data)
    print(f'{out}: {hdr + len(data)} байт, ассетов {len(items)}')
main()
