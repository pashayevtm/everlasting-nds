#!/usr/bin/env python3
"""Готовит картинки для assets.bin по списку нужного (needs.tsv из script_dump): фоны, CG, анимацию копирует по определениям
`image bg x = "images/bg/x.jpg"`, спрайты склеивает из слоёв по определениям im.Composite (день, без вечернего/ночного оттенка) и
уменьшает до высоты 192. Результат: папка PNG/JPG с именами-ключами для mkassets.py и список ненайденного.
  build_images.py --needs needs.tsv --defs resources.rpy sprites.rpy ... --root папка_где_лежит_images --out папка [--missing missing.tsv]"""
import os, re, sys, shutil
from PIL import Image

def read(p): return open(p, encoding='utf-8-sig', errors='replace').read()

def simple_defs(text):
    d = {}
    for m in re.finditer(r'^\s*image\s+([\w ]+?)\s*=\s*"(images/[^"]+)"\s*$', text, re.M): d['_'.join(m.group(1).split())] = m.group(2)
    return d

def composites(text):
    """image <имя> = [ConditionSwitch(...True, ]im.Composite((W,H), (x,y), "файл", ...)  ->  имя -> (W, H, [(x, y, файл)])"""
    out = {}; parts = re.split(r'^\s*image\s+', text, flags=re.M)[1:]
    for p in parts:
        m = re.match(r'([\w ]+?)\s*=\s*(.*)', p, re.S)
        if not m or 'Composite' not in m.group(2): continue
        body = m.group(2); i = body.rfind('True,')            # последняя ветка ConditionSwitch - дневная
        if i >= 0: body = body[i:]
        c = re.search(r'Composite\(\s*\((\d+)\s*,\s*(\d+)\)(.*?)\)\s*\)?\s*$', body.strip(), re.S) or re.search(r'Composite\(\s*\((\d+)\s*,\s*(\d+)\)(.*)', body, re.S)
        if not c: continue
        layers = [(int(a), int(b), f) for a, b, f in re.findall(r'\(\s*(-?\d+)\s*,\s*(-?\d+)\s*\)\s*,\s*"(images/[^"]+)"', c.group(3))]
        if layers: out['_'.join(m.group(1).split())] = (int(c.group(1)), int(c.group(2)), layers)
    return out

def main():
    a = sys.argv[1:]
    def opt(n, many=False):
        if n not in a: return [] if many else None
        i = a.index(n) + 1; vals = []
        while i < len(a) and not a[i].startswith('--'): vals.append(a[i]); i += 1
        return vals if many else vals[0]
    needs = [l.rstrip('\n').split('\t') for l in open(opt('--needs'), encoding='utf-8') if l.strip()]
    defs = {}; comps = {}
    for p in opt('--defs', True):
        t = read(p); defs.update(simple_defs(t)); comps.update(composites(t))
    solids = {}
    for p in opt('--defs', True):
        for mm in re.finditer(r'^\s*image\s+([\w ]+?)\s*=\s*(?:Solid\(\s*)?["\']#([0-9a-fA-F]{6})["\']\s*\)?\s*$', read(p), re.M):
            solids['_'.join(mm.group(1).split())] = tuple(int(mm.group(2)[i:i + 2], 16) for i in (0, 2, 4))
    root, out = opt('--root'), opt('--out'); os.makedirs(out, exist_ok=True); missing = []; n_ok = 0
    for kind, key, *_ in needs:
        if kind == 'sprite':
            if key not in comps: missing.append((kind, key, 'нет определения')); continue
            W, H, layers = comps[key]; canvas = Image.new('RGBA', (W, H), (0, 0, 0, 0)); bad = None
            for x, y, f in layers:
                fp = os.path.join(root, f)
                if not os.path.exists(fp): bad = f; break
                canvas.alpha_composite(Image.open(fp).convert('RGBA'), (x, y))
            if bad: missing.append((kind, key, 'нет слоя ' + bad)); continue
            k = 192 / H; canvas = canvas.resize((max(1, round(W * k)), 192), Image.LANCZOS)
            bb = canvas.getbbox()                                   # обрезать пустые поля по бокам, высота остаётся 192
            if bb: canvas = canvas.crop((bb[0], 0, bb[2], 192))
            canvas.save(os.path.join(out, key + '.png')); n_ok += 1
        elif kind == 'bg':
            src = defs.get(key)
            if not src and key.startswith(('bg_', 'cg_', 'anim_')):
                src = defs.get(key)
            fp = os.path.join(root, src) if src else None
            if not fp or not os.path.exists(fp): missing.append((kind, key, 'нет файла')); continue
            shutil.copy(fp, os.path.join(out, key + os.path.splitext(fp)[1])); n_ok += 1
    for nm, col in (('bg_black', (0, 0, 0)), ('black', (0, 0, 0)), ('black_long', (0, 0, 0)), ('white', (255, 255, 255))):   # однотонные экраны
        Image.new('RGB', (256, 192), col).save(os.path.join(out, nm + '.png'))
    for key, col in solids.items():                                       # image x = "#rrggbb" / Solid("#rrggbb")
        Image.new('RGB', (256, 192), col).save(os.path.join(out, key + '.png'))
    mp = opt('--missing')
    if mp:
        with open(mp, 'w', encoding='utf-8') as f:
            for k in missing: f.write('\t'.join(k) + '\n')
    print(f'картинок подготовлено: {n_ok}, не найдено: {len(missing)}')
if __name__ == '__main__': main()
