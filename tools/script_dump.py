#!/usr/bin/env python3
"""Читает script.bin (или .nds) и печатает сценарий в человекочитаемом виде + статистику + список нужных ресурсов.
  script_dump.py script.bin|rom.nds [--out дамп.txt] [--needs needs.tsv]
Имена меток и переменных берутся из хвоста ESYM (его пишет rpy2bin)."""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import script_edit, rom_tool
SIZES = {0: 1, 1: 13, 2: 5, 3: 13, 4: 5, 5: 5, 6: 5, 8: 5, 9: 5, 10: 10, 11: 5, 12: 1, 13: 7, 14: 5}
CMPS = ['==', '!=', '>', '<', '>=', '<=']

def load(path):
    b = open(path, 'rb').read()
    if b[:4] != b'ESN2':
        try: b = rom_tool.Rom(b).read('script.bin')
        except Exception: raise SystemExit('нужен script.bin (ESN2) или .nds')
    return b

def read_sym(tail):
    if tail[:4] != b'ESYM': return {}, {}, {}
    p = 4; out = []
    for fmt, sz in (('<I', 4), ('<H', 2), ('<H', 2)):
        n = struct.unpack('<I', tail[p:p + 4])[0]; p += 4; d = {}
        for _ in range(n):
            k = struct.unpack(fmt, tail[p:p + sz])[0]; p += sz; ln = tail[p]; p += 1; d[k] = tail[p:p + ln].decode('utf-8'); p += ln
        out.append(d)
    return out[0], out[1], out[2]

def disasm(b):
    nstr, stroff, code_off, entry, strs = script_edit.parse(b); tail = script_edit.parse.tail
    labels, vnames, snames = read_sym(tail)
    code = b[code_off:stroff]; pc = 0; lines = []; stat = dict(say=0, menu=0, choices=0, jump=0, call=0, ret=0, jf=0, sets=0, music=0, sfx=0)
    needs = {}
    def need(kind, key):
        if key: needs[(kind, key)] = needs.get((kind, key), 0) + 1
    import re
    def S(i):
        if i == 0xFFFFFFFF: return None
        return re.sub(r'\x01(..)', lambda m: '[' + snames.get(((ord(m.group(1)[0]) - 0x30) << 4) | (ord(m.group(1)[1]) - 0x30), '?') + ']', strs[i])
    def L(a): return labels.get(a, f'@{a:04x}')
    def V(i): return vnames.get(i, f'v{i}')
    name = lambda t: t.replace(' ', '_')
    while pc < len(code):
        if pc in labels: lines.append(f'\nlabel {labels[pc]}:')
        op = code[pc]; sz = SIZES.get(op)
        if op == 7: n = code[pc + 1]; sz = 2 + 10 * n
        if sz is None: lines.append(f'  {pc:06x} ??? op={op}'); break
        a = code[pc:pc + sz]; ad = f'  {pc:06x} '
        if op == 0: lines.append(ad + 'END')
        elif op == 1:
            who, txt, sid = struct.unpack('<III', a[1:13]); stat['say'] += 1
            lines.append(ad + f'SAY #{sid} {S(who) or "-"}: {S(txt)}')
        elif op == 2: bg = S(struct.unpack('<I', a[1:5])[0]); lines.append(ad + f'BG {bg}'); need('bg', name(bg or ''))
        elif op == 3:
            ch, at, pos = [S(x) for x in struct.unpack('<III', a[1:13])]; lines.append(ad + f'SHOW {ch} {at or ""} @{pos or "-"}'); need('sprite', name(f'{ch}_{at}' if at else ch))
        elif op == 4: lines.append(ad + f'HIDE {S(struct.unpack("<I", a[1:5])[0])}')
        elif op == 5: m = S(struct.unpack('<I', a[1:5])[0]); lines.append(ad + f'MUSIC {m or "(стоп)"}'); stat['music'] += 1; need('music', m)
        elif op == 14: m = S(struct.unpack('<I', a[1:5])[0]); lines.append(ad + f'SFX {m or "(стоп)"}'); stat['sfx'] += 1; need('sfx', m)
        elif op == 6: lines.append(ad + f'JUMP {L(struct.unpack("<I", a[1:5])[0])}'); stat['jump'] += 1
        elif op == 11: lines.append(ad + f'CALL {L(struct.unpack("<I", a[1:5])[0])}'); stat['call'] += 1
        elif op == 12: lines.append(ad + 'RETURN'); stat['ret'] += 1
        elif op == 8: v, x = struct.unpack('<Hh', a[1:5]); lines.append(ad + f'SET {V(v)} = {x}')
        elif op == 9: v, x = struct.unpack('<Hh', a[1:5]); lines.append(ad + f'ADD {V(v)} += {x}')
        elif op == 13: v, x = struct.unpack('<HI', a[1:7]); lines.append(ad + f'SETS {snames.get(v, f"s{v}")} = {S(x)!r}'); stat['sets'] += 1
        elif op == 10:
            v, c, x, t = struct.unpack('<HBhI', a[1:10]); rhs = V(x & 0xFFFF) if c & 0x80 else x
            lines.append(ad + f'IF NOT ({V(v)} {CMPS[(c & 0x7f) % 6]} {rhs}) GOTO {L(t)}'); stat['jf'] += 1
        elif op == 7:
            stat['menu'] += 1; lines.append(ad + f'MENU ({n} вариантов)')
            for i in range(n):
                sid, t, vf = struct.unpack('<IIH', a[2 + 10 * i:12 + 10 * i]); stat['choices'] += 1
                lines.append(f'        [{i}] {S(sid)}' + (f'  (если {V(vf)})' if vf != 0xFFFF else '') + f' -> {L(t)}')
        pc += sz
    return lines, stat, needs, (nstr, len(code), len(labels), len(vnames), len(snames))

def main():
    a = sys.argv[1:]
    if not a: raise SystemExit(__doc__)
    b = load(a[0]); lines, stat, needs, info = disasm(b)
    head = [f'Строк в таблице: {info[0]}, код: {info[1]} байт, меток: {info[2]}, числовых переменных: {info[3]}, строковых: {info[4]}',
            'Статистика: ' + ', '.join(f'{k}={v}' for k, v in stat.items())]
    text = '\n'.join(head + lines)
    if '--out' in a: open(a[a.index('--out') + 1], 'w', encoding='utf-8').write(text + '\n')
    else: print(text)
    if '--needs' in a:
        with open(a[a.index('--needs') + 1], 'w', encoding='utf-8') as f:
            for (k, key), n in sorted(needs.items()): f.write(f'{k}\t{key}\t{n}\n')
    print('\n'.join(head), file=sys.stderr)
if __name__ == '__main__': main()
