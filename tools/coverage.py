#!/usr/bin/env python3
"""Случайные прохождения сценария (выборы наугад): охват реплик, тупики/зацикливания, число разных финалов.
  coverage.py script.bin|rom.nds [запусков=200] [seed=1]"""
import os, subprocess, sys, tempfile
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.join(here, '..'); sys.path.insert(0, here)
import script_dump
a = sys.argv[1:]
if not a: raise SystemExit(__doc__)
runs = a[1] if len(a) > 1 else '200'; seed = a[2] if len(a) > 2 else '1'
b = script_dump.load(a[0]); tmp = tempfile.mkdtemp(); sp = os.path.join(tmp, 's.bin'); open(sp, 'wb').write(b)
exe = os.path.join(tmp, 'ex')
subprocess.check_call(['gcc', '-O2', '-I' + os.path.join(root, 'engine'), os.path.join(root, 'tests', 'explore.c'), *[os.path.join(root, 'engine', f) for f in ('game.c', 'vm.c', 'gfx.c')], '-o', exe], stderr=subprocess.DEVNULL)
out = subprocess.run([exe, sp, runs, seed], capture_output=True, text=True).stdout.split('\n')
total = script_dump.disasm(b)[1]['say']; w = out[0].split()
distinct = int(w[7]); print(out[0]); print(f'Охват: {distinct} из {total} реплик ({100 * distinct / max(total, 1):.1f}%). Достижимость остальных зависит от выборов и переменных.')
if int(w[5]): print(f'ВНИМАНИЕ: {w[5]} прохождений не закончились (зацикливание или слишком длинный путь)')
