#!/usr/bin/env python3
"""Подготовка картинок: определения image -> файлы, склейка спрайтов из слоёв, масштаб, обрезка, список ненайденного (синтетические данные)."""
import os, struct, subprocess, sys, tempfile
from PIL import Image, ImageDraw
here = os.path.dirname(os.path.abspath(__file__)); T = os.path.join(here, '..', 'tools')
fails = 0
def check(c, m):
    global fails; fails += not c; print(('ok  ' if c else 'FAIL'), m)
def fnv(n):
    h = 0x811C9DC5
    for c in n.encode(): h = ((h ^ c) * 0x01000193) & 0xFFFFFFFF
    return h
tmp = tempfile.mkdtemp(); root = os.path.join(tmp, 'root')
for d in ('images/bg', 'images/cg', 'images/anim', 'images/sprites/normal/t'): os.makedirs(os.path.join(root, d))
Image.new('RGB', (1920, 1080), (30, 90, 200)).save(os.path.join(root, 'images/bg/ext_t_day.jpg'))
Image.new('RGB', (1920, 1080), (200, 30, 90)).save(os.path.join(root, 'images/cg/d1_t.jpg'))
body = Image.new('RGBA', (630, 1080), (0, 0, 0, 0)); ImageDraw.Draw(body).rectangle([200, 300, 430, 1079], fill=(240, 240, 240, 255)); body.save(os.path.join(root, 'images/sprites/normal/t/t_1_body.png'))
face = Image.new('RGBA', (630, 1080), (0, 0, 0, 0)); ImageDraw.Draw(face).ellipse([250, 100, 380, 300], fill=(250, 210, 170, 255)); face.save(os.path.join(root, 'images/sprites/normal/t/t_1_smile.png'))
defs = os.path.join(tmp, 'defs.rpy')
open(defs, 'w').write('''image bg ext_t_day = "images/bg/ext_t_day.jpg"
image cg d1_t = "images/cg/d1_t.jpg"
init:
    image t smile pioneer = ConditionSwitch(
    "persistent.sprite_time=='sunset'",im.MatrixColor( im.Composite((630,1080), (0,0), "images/sprites/normal/t/t_1_body.png",(0,0), "images/sprites/normal/t/t_1_smile.png"), im.matrix.tint(0.9, 0.8, 0.7) ),
    "persistent.sprite_time=='night'",im.MatrixColor( im.Composite((630,1080), (0,0), "images/sprites/normal/t/t_1_body.png",(0,0), "images/sprites/normal/t/t_1_smile.png"), im.matrix.tint(0.5, 0.5, 0.8) ),
    True,im.Composite((630,1080), (0,0), "images/sprites/normal/t/t_1_body.png",(0,0), "images/sprites/normal/t/t_1_smile.png") )
    image t angry pioneer = ConditionSwitch(
    True,im.Composite((630,1080), (0,0), "images/sprites/normal/t/t_9_nothere.png") )
''')
needs = os.path.join(tmp, 'needs.tsv'); open(needs, 'w').write('bg\tbg_ext_t_day\t1\nbg\tcg_d1_t\t1\nsprite\tt_smile_pioneer\t2\nsprite\tt_angry_pioneer\t1\nsprite\tt_ghost\t1\nbg\tbg_unknown\t1\n')
out = os.path.join(tmp, 'out'); mis = os.path.join(tmp, 'missing.tsv')
r = subprocess.run([sys.executable, os.path.join(T, 'build_images.py'), '--needs', needs, '--defs', defs, '--root', root, '--out', out, '--missing', mis], capture_output=True, text=True)
check('подготовлено: 3, не найдено: 3' in r.stdout, 'build_images: 3 готово, 3 не найдено (' + r.stdout.strip() + ')')
sp = Image.open(os.path.join(out, 't_smile_pioneer.png'))
check(sp.height == 192 and 30 < sp.width < 112, f'спрайт собран из слоёв, высота 192, поля обрезаны ({sp.size})')
px = sp.getpixel((sp.width // 2, 120)); check(px[3] == 255 and px[0] > 200, 'тело склеено (непрозрачный светлый пиксель)')
m = open(mis, encoding='utf-8').read(); check('нет слоя' in m and 'нет определения' in m and 'нет файла' in m, 'ненайденное: слой, определение, файл')
ap = os.path.join(tmp, 'a.bin'); subprocess.check_call([sys.executable, os.path.join(T, 'mkassets.py'), ap, out], stdout=subprocess.DEVNULL)
b = open(ap, 'rb').read(); n = struct.unpack('<I', b[4:8])[0]; ent = {struct.unpack('<I', b[8 + 12 * i:12 + 12 * i])[0]: struct.unpack('<II', b[12 + 12 * i:20 + 12 * i]) for i in range(n)}
def dims(name): o, sz = ent[fnv(name)]; return struct.unpack('<HH', b[o:o + 4])
check(dims('bg_ext_t_day') == (256, 192), 'фон: 256x192 (по высоте с обрезкой по центру)')
check(dims('cg_d1_t') == (256, 192), 'CG: 256x192 (вписан целиком)')
check(dims('t_smile_pioneer')[1] == 192, 'спрайт в паке: высота 192')
print('ВСЁ ОК' if not fails else f'ПРОВАЛЕНО {fails}'); sys.exit(1 if fails else 0)
