#!/usr/bin/env python3
"""Распаковка архивов Ren'Py (.rpa, форматы 2.0 и 3.0) без установки программ.
  rpa_extract.py архив.rpa папка_вывода [--list] [--only подстрока]
Индекс читается безопасным разборщиком pickle (глобальные объекты запрещены)."""
import io, os, pickle, sys, zlib

class Safe(pickle.Unpickler):
    def find_class(self, module, name): raise SystemExit('в индексе архива недопустимые объекты (файл подозрителен)')

def open_rpa(path):
    f = open(path, 'rb'); head = f.readline().decode('latin1').split()
    if head[0] not in ('RPA-3.0', 'RPA-2.0'): raise SystemExit(f'не RPA-архив: {head[:1]}')
    off = int(head[1], 16); key = int(head[2], 16) if head[0] == 'RPA-3.0' else 0
    f.seek(off); idx = Safe(io.BytesIO(zlib.decompress(f.read())), encoding='latin1').load()
    files = {}
    for name, parts in idx.items():
        if isinstance(name, bytes): name = name.decode('utf-8', 'replace')
        segs = []
        for p in parts:
            o, ln = p[0] ^ key, p[1] ^ key; pre = p[2] if len(p) > 2 else b''
            if isinstance(pre, str): pre = pre.encode('latin1')
            segs.append((o, ln, pre))
        files[name] = segs
    return f, files

def read(f, segs):
    out = b''
    for o, ln, pre in segs:
        f.seek(o); out += pre + f.read(ln - len(pre))
    return out

def main():
    a = sys.argv[1:]
    if len(a) < 1: raise SystemExit(__doc__)
    f, files = open_rpa(a[0]); only = a[a.index('--only') + 1] if '--only' in a else ''
    names = sorted(n for n in files if only in n)
    if '--list' in a or len(a) < 2:
        for n in names: print(n, sum(s[1] for s in files[n])); return
    n = 0
    for name in names:
        dst = os.path.join(a[1], *name.split('/'))
        if os.path.commonpath([os.path.abspath(a[1]), os.path.abspath(dst)]) != os.path.abspath(a[1]): continue   # защита от ../
        os.makedirs(os.path.dirname(dst), exist_ok=True); open(dst, 'wb').write(read(f, files[name])); n += 1
    print(f'извлечено файлов: {n}')
if __name__ == '__main__': main()
