#!/usr/bin/env python3
"""Сквозные тесты на ПК: .rpy -> байткод -> VM -> сравнение с эталонным журналом событий."""
import subprocess, sys, os
os.chdir(os.path.join(os.path.dirname(__file__), '..'))
def sh(*a, **k): return subprocess.run(a, capture_output=True, text=True, **k)
r = sh('gcc', 'tests/host_test.c', 'engine/game.c', 'engine/vm.c', 'engine/gfx.c', '-Iengine', '-o', '/tmp/ht'); assert r.returncode == 0, r.stderr
cases = [('data/sample.rpy', '0', 'sample_0'), ('data/sample.rpy', '1', 'sample_1'),
         ('tests/realistic.rpy', '0,0', 'realistic_a'), ('tests/realistic.rpy', '0,1', 'realistic_b'), ('tests/realistic.rpy', '1,2', 'realistic_clamp'), ('tests/prologue_excerpt.rpy', '0', 'prologue')]
fails = 0
for rpy, picks, g in cases:
    c = sh('python3', 'tools/rpy2bin.py', '/tmp/t.bin', rpy); assert c.returncode == 0, c.stderr
    out = sh('/tmp/ht', '/tmp/t.bin', picks).stdout
    want = open(f'tests/golden_{g}.txt', encoding='utf-8').read()
    ok = out == want; fails += not ok
    print(('ok  ' if ok else 'FAIL'), g)
    if not ok:
        import difflib; print(''.join(difflib.unified_diff(want.splitlines(1), out.splitlines(1))))
c = sh('python3', 'tools/rpy2bin.py', '/tmp/t.bin', 'tests/realistic.rpy')
ok = 'недостижимых меток отброшено: 1' in c.stdout; fails += not ok
print(('ok  ' if ok else 'FAIL'), 'отбрасывание недостижимых меток')
print('ВСЁ ОК' if not fails else f'ПРОВАЛЕНО {fails}'); sys.exit(1 if fails else 0)
