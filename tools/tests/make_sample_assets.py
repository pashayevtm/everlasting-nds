# Генерирует синтетические тестовые ассеты (не из игры): python3 tests/make_sample_assets.py data/assets_sample
import os, sys
from PIL import Image, ImageDraw
d = sys.argv[1]; os.makedirs(d, exist_ok=True)
bg = Image.new('RGB', (640, 480)); dr = ImageDraw.Draw(bg)
for y in range(480): dr.line([(0, y), (640, y)], fill=(40 + y // 6, 120 + y // 10, 220 - y // 5))
dr.rectangle([0, 330, 640, 480], fill=(60, 140, 60)); dr.ellipse([480, 40, 560, 120], fill=(255, 230, 120))
bg.save(f'{d}/bg_ext_camp_gates_day.png')
def sprite(name, col, mouth):
    im = Image.new('RGBA', (90, 160), (0, 0, 0, 0)); s = ImageDraw.Draw(im)
    s.rectangle([25, 70, 65, 155], fill=col); s.ellipse([20, 5, 70, 65], fill=(250, 215, 180))
    s.ellipse([34, 28, 40, 34], fill=(0, 0, 0)); s.ellipse([50, 28, 56, 34], fill=(0, 0, 0))
    s.arc([34, 38, 56, 54], 0 if mouth else 180, 180 if mouth else 360, fill=(120, 30, 30), width=2)
    im.save(f'{d}/{name}.png')
sprite('sl_normal', (230, 230, 230), True); sprite('mi_smile', (60, 160, 230), True)
