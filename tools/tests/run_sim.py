#!/usr/bin/env python3
"""Запускает НАСТОЯЩИЙ source/main.c на ПК с имитацией libnds и сценарием ввода, сохраняет скриншоты обоих экранов (PNG).
Использование: run_sim.py сценарий.txt папка_выхода   (нужно: make data, gcc, Pillow)"""
import os, subprocess, sys, glob
root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); os.chdir(root)
script, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
gen = os.path.join(out, 'embed_data.c')
with open(gen, 'w') as f:
    f.write('#include <stdint.h>\n')
    for n in ('script', 'font', 'assets'):
        b = open(f'embed/{n}.bin', 'rb').read()
        f.write(f'const uint8_t {n}_bin[] = {{' + ','.join(map(str, b)) + f'}};\nconst uint32_t {n}_bin_size = {len(b)};\n')
exe = os.path.join(out, 'sim')
srcs = ['tests/shim/shim.c', 'source/main.c', gen] + sorted(glob.glob('engine/*.c'))
r = subprocess.run(['gcc', '-O1', '-Wall', '-Itests/shim', '-Iengine', *srcs, '-o', exe], capture_output=True, text=True)
if r.returncode: print(r.stderr); sys.exit(1)
sav = os.path.join(out, 'run'); os.makedirs(sav, exist_ok=True)       # сюда пишутся .sav
env = dict(os.environ, ES_ROOT=os.path.abspath('.'), ES_SCRIPT=os.path.abspath(script), ES_OUT=os.path.abspath(os.path.join(out, 'shot')))
p = subprocess.run([os.path.abspath(exe)], cwd=sav, env=env, capture_output=True, text=True, timeout=120)
print('код выхода', p.returncode, p.stderr.strip()[:300])
from PIL import Image
for ppm in sorted(glob.glob(os.path.join(out, 'shot_*.ppm'))):
    Image.open(ppm).save(ppm[:-4] + '.png'); os.remove(ppm); print(ppm[:-4] + '.png')
