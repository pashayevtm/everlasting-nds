#!/usr/bin/env python3
"""Правка текстов в готовом script.bin без пересборки (код и ветвления не меняются, меняются только строки).
  script_edit.py export script.bin строки.tsv            - все строки: номер<TAB>текст  (\\n, \\t, \\\\ экранированы)
  script_edit.py import script.bin правки.tsv out.bin    - применить правки (достаточно строк, которые изменились)
Подстановки переменных [имя] хранятся как \\x01NN - их менять не нужно."""
import struct, sys

def parse(b):
    if b[:4] != b'ESN2': raise SystemExit('не script.bin')
    nstr, stroff, code_off, entry = struct.unpack('<IIII', b[4:20])
    offs = [struct.unpack('<I', b[stroff + 4 * i:stroff + 4 * i + 4])[0] for i in range(nstr)]
    strs, end = [], stroff + 4 * nstr
    for o in offs:
        e = b.index(b'\0', o); strs.append(b[o:e].decode('utf-8')); end = max(end, e + 1)
    parse.tail = b[end:]                       # хвост ESYM (имена меток и переменных) сохраняется при пересборке
    return nstr, stroff, code_off, entry, strs
def esc(s):
    out = []
    for c in s:
        if c == '\\': out.append('\\\\')
        elif c == '\n': out.append('\\n')
        elif c == '\t': out.append('\\t')
        elif ord(c) < 32: out.append('\\x%02x' % ord(c))
        else: out.append(c)
    return ''.join(out)
def unesc(s):
    out, i = [], 0
    while i < len(s):
        c = s[i]
        if c == '\\' and i + 1 < len(s):
            n = s[i + 1]
            if n == 'n': out.append('\n'); i += 2; continue
            if n == 't': out.append('\t'); i += 2; continue
            if n == '\\': out.append('\\'); i += 2; continue
            if n == 'x': out.append(chr(int(s[i + 2:i + 4], 16))); i += 4; continue
        out.append(c); i += 1
    return ''.join(out)
def build(b, strs):
    nstr, stroff, code_off, entry, _ = parse(b)
    base = stroff + 4 * nstr; blob = bytearray(); offs = []
    for s in strs: offs.append(base + len(blob)); blob += s.encode('utf-8') + b'\0'
    return b[:stroff] + b''.join(struct.pack('<I', o) for o in offs) + bytes(blob) + parse.tail

def main():
    a = sys.argv[1:]
    if len(a) < 3: raise SystemExit(__doc__)
    b = open(a[1], 'rb').read(); nstr, stroff, code_off, entry, strs = parse(b)
    if a[0] == 'export':
        with open(a[2], 'w', encoding='utf-8') as f:
            for i, s in enumerate(strs): f.write(f'{i}\t{esc(s)}\n')
        print(f'{nstr} строк -> {a[2]}')
    elif a[0] == 'import' and len(a) == 4:
        n = 0
        for line in open(a[2], encoding='utf-8'):
            line = line.rstrip('\n')
            if not line.strip(): continue
            i, _, t = line.partition('\t'); i = int(i)
            if i >= nstr: raise SystemExit(f'нет строки {i}')
            t = unesc(t)
            if strs[i] != t: strs[i] = t; n += 1
        open(a[3], 'wb').write(build(b, strs)); print(f'изменено строк: {n} -> {a[3]}')
    else: raise SystemExit(__doc__)
if __name__ == '__main__': main()
