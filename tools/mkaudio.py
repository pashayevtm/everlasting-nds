#!/usr/bin/env python3
"""Пакует звуки в audio.bin (ESS1) для движка: IMA-ADPCM (формат NDS) из WAV или любых файлов (через ffmpeg, если он есть).
  mkaudio.py out.bin список.tsv [--music-rate 16000] [--sfx-rate 22050]
список.tsv: имя<TAB>путь<TAB>music|sfx|loop   (имя - то, что ставит компилятор сценария: music_door, sfx_x, file_y ...)
Музыка обрезается до 1 МБ (лимит движка), эффекты до 128 КБ."""
import array, math, os, shutil, struct, subprocess, sys, tempfile, wave
STEP = [7,8,9,10,11,12,13,14,16,17,19,21,23,25,28,31,34,37,41,45,50,55,60,66,73,80,88,97,107,118,130,143,157,173,190,209,230,253,279,307,337,371,408,449,494,544,598,658,724,796,876,963,1060,1166,1282,1411,1552,1707,1878,2066,2272,2499,2749,3024,3327,3660,4026,4428,4871,5358,5894,6484,7132,7845,8630,9493,10442,11487,12635,13899,15289,16818,18500,20350,22385,24623,27086,29794,32767]
IDX = [-1, -1, -1, -1, 2, 4, 6, 8]
MUS_MAX, SFX_MAX = 1 << 20, 128 * 1024

def fnv(n):
    h = 0x811C9DC5
    for c in n.encode(): h = ((h ^ c) * 0x01000193) & 0xFFFFFFFF
    return h

def read_wav(path):
    with wave.open(path, 'rb') as w:
        ch, sw, rate, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes(); raw = w.readframes(n)
    if sw == 2: s = list(array.array('h', raw))
    elif sw == 1: s = [(b - 128) << 8 for b in raw]
    else: raise SystemExit(f'{path}: нужна 8 или 16 бит')
    if ch > 1: s = [sum(s[i:i + ch]) // ch for i in range(0, len(s) - ch + 1, ch)]
    return s, rate

def load_any(path, rate):
    """Возвращает моно-сэмплы s16 с частотой rate."""
    if path.lower().endswith('.wav'):
        try: s, r = read_wav(path); return resample(s, r, rate)
        except wave.Error: pass
    ff = shutil.which('ffmpeg')
    if not ff: raise SystemExit(f'{path}: для не-WAV нужен ffmpeg')
    tmp = tempfile.mktemp(suffix='.wav')
    subprocess.check_call([ff, '-v', 'error', '-y', '-i', path, '-ac', '1', '-ar', str(rate), '-sample_fmt', 's16', tmp])
    s, r = read_wav(tmp); os.remove(tmp); return s

def resample(s, r0, r1):
    if r0 == r1 or not s: return s
    n = int(len(s) * r1 / r0); out = []
    for i in range(n):
        x = i * r0 / r1; k = int(x); f = x - k; a = s[min(k, len(s) - 1)]; b = s[min(k + 1, len(s) - 1)]
        out.append(int(a + (b - a) * f))
    return out

def adpcm_encode(s):
    """IMA ADPCM как в NDS: заголовок s16 предиктор + u16 индекс шага, затем 4-битные отсчёты (младшая половина байта первой)."""
    if not s: s = [0]
    pred, idx = s[0], 0; out = bytearray(struct.pack('<hH', pred, idx)); nib = []
    for x in s[1:]:
        step = STEP[idx]; diff = x - pred; code = 0
        if diff < 0: code = 8; diff = -diff
        if diff >= step: code |= 4; diff -= step
        if diff >= step >> 1: code |= 2; diff -= step >> 1
        if diff >= step >> 2: code |= 1
        d = step >> 3
        if code & 4: d += step
        if code & 2: d += step >> 1
        if code & 1: d += step >> 2
        pred = max(-32768, min(32767, pred - d if code & 8 else pred + d)); idx = max(0, min(88, idx + IDX[code & 7])); nib.append(code)
    if len(nib) % 2: nib.append(0)
    while len(nib) % 8: nib.append(0)                  # данные кратны 4 байтам
    for i in range(0, len(nib), 2): out.append(nib[i] | (nib[i + 1] << 4))
    return bytes(out)

def adpcm_decode(b):
    pred, idx = struct.unpack('<hH', b[:4]); out = [pred]
    for byte in b[4:]:
        for code in (byte & 15, byte >> 4):
            step = STEP[idx]; d = step >> 3
            if code & 4: d += step
            if code & 2: d += step >> 1
            if code & 1: d += step >> 2
            pred = max(-32768, min(32767, pred - d if code & 8 else pred + d)); idx = max(0, min(88, idx + IDX[code & 7])); out.append(pred)
    return out

def build(items, music_rate=16000, sfx_rate=22050):
    ents = []
    for name, path, kind in items:
        music = kind == 'music'; rate = music_rate if music else sfx_rate; cap = MUS_MAX if music else SFX_MAX
        data = adpcm_encode(load_any(path, rate))
        if len(data) > cap: data = data[:cap & ~7]                       # обрезка по лимиту движка
        ents.append((fnv(name), name, data, rate, 1 if kind in ('music', 'loop') else 0))
    hs = {}
    for h, name, *_ in ents:
        if h in hs: raise SystemExit(f'коллизия хэша: {name} и {hs[h]}')
        hs[h] = name
    ents.sort(); hdr = 8 + 16 * len(ents); blob = b''; table = b''
    for h, name, data, rate, flags in ents:
        table += struct.pack('<IIIHBB', h, hdr + len(blob), len(data), rate, 0, flags); blob += data
    return b'ESS1' + struct.pack('<I', len(ents)) + table + blob

def main():
    a = sys.argv[1:]
    if len(a) < 2: raise SystemExit(__doc__)
    mr = int(a[a.index('--music-rate') + 1]) if '--music-rate' in a else 16000; sr = int(a[a.index('--sfx-rate') + 1]) if '--sfx-rate' in a else 22050
    items = []
    for line in open(a[1], encoding='utf-8'):
        p = line.rstrip('\n').split('\t')
        if len(p) >= 2 and p[0] and not p[0].startswith('#'): items.append((p[0], p[1], p[2] if len(p) > 2 else 'sfx'))
    data = build(items, mr, sr); open(a[0], 'wb').write(data); print(f'{a[0]}: {len(data)} байт, звуков {len(items)}')
if __name__ == '__main__': main()
