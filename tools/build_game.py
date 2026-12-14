#!/usr/bin/env python3
"""Полная сборка данных из исходников игры (нужен клон WiNE-iNEFF/Everlasting-Source): сценарий -> nitrofs/script.bin,
фоны/CG/анимация -> nitrofs/assets.bin. Спрайты (сборка слоёв по sprites.rpy) пока не обрабатываются.
Использование: build_game.py <папка с клоном> [--text-only] [--images КОРЕНЬ] [--limit N]
  --images     папка, где лежит `images/` с распакованными картинками оригинала: фоны, CG, спрайты (из слоёв) попадут в assets.bin
               (берутся только нужные сценарию; определения читаются из resources.rpy и sprites.rpy)
  --text-only  только сценарий (картинки не трогаются, в ROM остаются прежние ресурсы)
  --limit N    ограничить число картинок для пробного запуска"""
import glob, os, shutil, subprocess, sys, tempfile
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.join(here, '..')
src = sys.argv[1]; text_only = '--text-only' in sys.argv; img_root = sys.argv[sys.argv.index('--images') + 1] if '--images' in sys.argv else None; limit = int(sys.argv[sys.argv.index('--limit') + 1]) if '--limit' in sys.argv else 0
game = os.path.join(src, 'game')
skip = {'screens.rpy', 'sprites.rpy', 'options.rpy', 'pyclasses.rpy'}          # огромные/ненужные для текста
top = [f for f in sorted(glob.glob(os.path.join(game, '*.rpy'))) if os.path.basename(f) not in skip]
order = ['prologue', 'day1', 'day2', 'day3', 'day4', 'day5', 'day6', 'day7', 'endings', 'epilogue', 'epilogue_mi', 'epilogue_uv', 'zhenya']
scen = [os.path.join(game, 'scenario', n + '.rpy') for n in order if os.path.exists(os.path.join(game, 'scenario', n + '.rpy'))]
rest = [f for f in sorted(glob.glob(os.path.join(game, 'scenario', '*.rpy'))) if f not in scen]
files = top + scen + rest
tr = [p for p in (os.path.join(src, 'tl', 'translation.rpy'), os.path.join(src, 'game', 'tl', 'translation.rpy'), os.path.join(src + '2', 'tl', 'translation.rpy')) if os.path.exists(p)]
media = [p for p in (os.path.join(src + '2', 'media.rpy'),) if os.path.exists(p) and os.path.join(game, 'media.rpy') not in files]
files = media + files
print('translation.rpy:', tr or 'не найден (имена персонажей останутся короткими идентификаторами)')
os.makedirs(os.path.join(root, 'nitrofs'), exist_ok=True)
out = tempfile.mkdtemp()                     # результат копируется в nitrofs только если всё получилось
print('сценарий:', len(files), 'файлов')
subprocess.check_call([sys.executable, os.path.join(here, 'rpy2bin.py'), os.path.join(out, 'script.bin')] + files + sum([['--translation', p] for p in tr], []))
if text_only:
    shutil.copy(os.path.join(out, 'script.bin'), os.path.join(root, 'nitrofs', 'script.bin'))
    print('готово (только сценарий): nitrofs/script.bin'); sys.exit(0)
if img_root:
    try:
        needs = os.path.join(out, 'needs.tsv'); png = os.path.join(out, 'pics')
        subprocess.check_call([sys.executable, os.path.join(here, 'script_dump.py'), os.path.join(out, 'script.bin'), '--out', os.path.join(out, 'dump.txt'), '--needs', needs])
        defs = [p for p in [os.path.join(src + '2', 'resources.rpy'), os.path.join(src + '2', 'sprites.rpy'), os.path.join(game, 'resources.rpy'), os.path.join(game, 'sprites.rpy')] if os.path.exists(p)]
        subprocess.check_call([sys.executable, os.path.join(here, 'build_images.py'), '--needs', needs, '--defs'] + defs + ['--root', img_root, '--out', png, '--missing', os.path.join(root, 'images_missing.tsv')])
        subprocess.check_call([sys.executable, os.path.join(here, 'mkassets.py'), os.path.join(out, 'assets.bin'), png])
        shutil.copy(os.path.join(out, 'assets.bin'), os.path.join(root, 'nitrofs', 'assets.bin'))
    except Exception as ex:                       # сценарий уже готов; картинки - по возможности
        print('картинки не обработаны:', ex)
    shutil.copy(os.path.join(out, 'script.bin'), os.path.join(root, 'nitrofs', 'script.bin'))
    print('готово: nitrofs/script.bin' + (', assets.bin' if os.path.exists(os.path.join(out, 'assets.bin')) else '')); sys.exit(0)
imgs = os.path.join(src, 'archive.rpa', 'dir', 'images')
tmp = tempfile.mkdtemp(); n = 0
for sub in ('bg', 'cg', 'anim'):
    for p in sorted(glob.glob(os.path.join(imgs, sub, '**', '*.*'), recursive=True)):
        if os.path.splitext(p)[1].lower() not in ('.jpg', '.jpeg', '.png', '.webp'): continue
        rel = os.path.splitext(os.path.relpath(p, imgs))[0].replace(os.sep, '_').replace(' ', '_')     # bg/x.jpg -> bg_x
        os.symlink(os.path.abspath(p), os.path.join(tmp, rel + os.path.splitext(p)[1])); n += 1
        if limit and n >= limit: break
print('картинок:', n)
subprocess.check_call([sys.executable, os.path.join(here, 'mkassets.py'), os.path.join(out, 'assets.bin'), tmp])
shutil.rmtree(tmp)
if n == 0: raise SystemExit('картинки не найдены (проверьте путь archive.rpa/dir/images)')
for name in ('script.bin', 'assets.bin'): shutil.copy(os.path.join(out, name), os.path.join(root, 'nitrofs', name))
print('готово: nitrofs/script.bin, nitrofs/assets.bin')
