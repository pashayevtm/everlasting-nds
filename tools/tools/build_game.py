#!/usr/bin/env python3
"""Полная сборка данных из исходников игры (нужен клон WiNE-iNEFF/Everlasting-Source): сценарий -> nitrofs/script.bin,
фоны/CG/анимация -> nitrofs/assets.bin. Спрайты (сборка слоёв по sprites.rpy) пока не обрабатываются.
Использование: build_game.py <папка с клоном> [--limit N]   (N - ограничить число картинок для пробного запуска)"""
import glob, os, shutil, subprocess, sys, tempfile
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.join(here, '..')
src = sys.argv[1]; limit = int(sys.argv[sys.argv.index('--limit') + 1]) if '--limit' in sys.argv else 0
game = os.path.join(src, 'game')
skip = {'screens.rpy', 'sprites.rpy', 'options.rpy', 'pyclasses.rpy'}          # огромные/ненужные для текста
top = [f for f in sorted(glob.glob(os.path.join(game, '*.rpy'))) if os.path.basename(f) not in skip]
order = ['prologue', 'day1', 'day2', 'day3', 'day4', 'day5', 'day6', 'day7', 'endings', 'epilogue', 'epilogue_mi', 'epilogue_uv', 'zhenya']
scen = [os.path.join(game, 'scenario', n + '.rpy') for n in order if os.path.exists(os.path.join(game, 'scenario', n + '.rpy'))]
rest = [f for f in sorted(glob.glob(os.path.join(game, 'scenario', '*.rpy'))) if f not in scen]
files = top + scen + rest
os.makedirs(os.path.join(root, 'nitrofs'), exist_ok=True)
print('сценарий:', len(files), 'файлов')
subprocess.check_call([sys.executable, os.path.join(here, 'rpy2bin.py'), os.path.join(root, 'nitrofs', 'script.bin')] + files)
imgs = os.path.join(src, 'archive.rpa', 'dir', 'images')
tmp = tempfile.mkdtemp(); n = 0
for sub in ('bg', 'cg', 'anim'):
    for p in sorted(glob.glob(os.path.join(imgs, sub, '**', '*.*'), recursive=True)):
        if os.path.splitext(p)[1].lower() not in ('.jpg', '.jpeg', '.png', '.webp'): continue
        rel = os.path.splitext(os.path.relpath(p, imgs))[0].replace(os.sep, '_').replace(' ', '_')     # bg/x.jpg -> bg_x
        os.symlink(os.path.abspath(p), os.path.join(tmp, rel + os.path.splitext(p)[1])); n += 1
        if limit and n >= limit: break
print('картинок:', n)
subprocess.check_call([sys.executable, os.path.join(here, 'mkassets.py'), os.path.join(root, 'nitrofs', 'assets.bin'), tmp])
shutil.rmtree(tmp)
