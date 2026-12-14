#!/usr/bin/env python3
"""Одной командой обновляет содержимое готового ROM (без пересборки движка): сценарий, картинки, звуки, настройки, шрифт.
  update_rom.py base.nds out.nds [--rpy a.rpy b.rpy ...] [--assets папка_с_картинками] [--audio список.tsv] [--config config.cfg] [--font font.bin] [--translation translation.rpy]
Берутся только указанные части; остальное в ROM остаётся как было."""
import os, subprocess, sys, tempfile
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here)
import rom_tool

def main():
    a = sys.argv[1:]
    if len(a) < 2: raise SystemExit(__doc__)
    base, out = a[0], a[1]; opts = {}; cur = None
    for x in a[2:]:
        if x.startswith('--'): cur = x[2:]; opts[cur] = []
        elif cur: opts[cur].append(x)
    tmp = tempfile.mkdtemp(); rep = {}; py = sys.executable
    if 'rpy' in opts:
        p = os.path.join(tmp, 'script.bin'); subprocess.check_call([py, os.path.join(here, 'rpy2bin.py'), p] + opts['rpy'] + sum([['--translation', t] for t in opts.get('translation', [])], [])); rep['script.bin'] = p
    if 'assets' in opts:
        p = os.path.join(tmp, 'assets.bin'); subprocess.check_call([py, os.path.join(here, 'mkassets.py'), p, opts['assets'][0]]); rep['assets.bin'] = p
    if 'audio' in opts:
        p = os.path.join(tmp, 'audio.bin'); subprocess.check_call([py, os.path.join(here, 'mkaudio.py'), p, opts['audio'][0]]); rep['audio.bin'] = p
    if 'config' in opts: rep['config.bin'] = opts['config'][0]
    if 'font' in opts: rep['font.bin'] = opts['font'][0]
    r = rom_tool.Rom(open(base, 'rb').read()); magic = {'script.bin': b'ESN2', 'assets.bin': b'ESA2', 'audio.bin': b'ESS1'}
    for name, path in rep.items():
        data = open(path, 'rb').read()
        if name in magic and data[:4] != magic[name]: raise SystemExit(f'{name}: неверный формат')
        r.replace(name, data); print(f'{name}: {len(data)} байт')
    open(out, 'wb').write(r.finish()); print(out, 'готов')
if __name__ == '__main__': main()
