#!/usr/bin/env python3
"""Аудит готового ROM: что в сценарии, какие ресурсы он требует и каких в ROM не хватает.
  audit_rom.py rom.nds [--missing missing.tsv]"""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rom_tool, script_dump

def fnv(n):
    h = 0x811C9DC5
    for c in n.encode(): h = ((h ^ c) * 0x01000193) & 0xFFFFFFFF
    return h
def hashes(b, magic, esize, hoff):
    if b[:4] != magic: return set()
    n = struct.unpack('<I', b[4:8])[0]; return {struct.unpack('<I', b[8 + esize * i + hoff:12 + esize * i + hoff])[0] for i in range(n)}

def main():
    a = sys.argv[1:]
    if not a: raise SystemExit(__doc__)
    r = rom_tool.Rom(open(a[0], 'rb').read()); print(f'ROM: {len(r.d)} байт; файлы: ' + ', '.join(f'{n} ({len(r.read(n))})' for n in r.files))
    sb = r.read('script.bin'); lines, stat, needs, info = script_dump.disasm(sb)
    print(f'Сценарий: реплик {stat["say"]}, меню {stat["menu"]} (вариантов {stat["choices"]}), переходов {stat["jump"]}, вызовов {stat["call"]}, условий {stat["jf"]}, музыки {stat["music"]}, звуков {stat["sfx"]}, меток {info[2]}, переменных {info[3]}+{info[4]}')
    have_a = hashes(r.read('assets.bin'), b'ESA2', 12, 0); have_s = hashes(r.read('audio.bin'), b'ESS1', 16, 0) if 'audio.bin' in r.files else set()
    missing = {}
    for (kind, key), cnt in needs.items():
        ok = fnv(key) in (have_s if kind in ('music', 'sfx') else have_a)
        if not ok: missing[(kind, key)] = cnt
    for kind in ('bg', 'sprite', 'music', 'sfx'):
        tot = sum(1 for (k, _) in needs if k == kind); mis = sum(1 for (k, _) in missing if k == kind)
        print(f'  {kind:7s} нужно уникальных: {tot:5d}, есть в ROM: {tot - mis:5d}, не хватает: {mis:5d}')
    if '--missing' in a:
        with open(a[a.index('--missing') + 1], 'w', encoding='utf-8') as f:
            for (k, key), n in sorted(missing.items(), key=lambda kv: (-kv[1], kv[0])): f.write(f'{k}\t{key}\t{n}\n')
        print('список недостающего ->', a[a.index('--missing') + 1])
if __name__ == '__main__': main()
