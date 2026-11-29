"""Правка исходной шапки: новая подпись + красное свечение по углам.
python3 art/blind/banner/edit_original.py "ТЕКСТ ПОДПИСИ" """
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
TAG = sys.argv[1] if len(sys.argv) > 1 else 'ВЫЖИВАНИЕ • ЧТО ЕСЛИ…? • АНИМАЦИЯ'
FONT = os.path.expanduser('~/.fonts/Montserrat-ExtraBold.ttf')

im = Image.open(os.path.join(HERE, 'original.png')).convert('RGB')
W, H = im.size
A = np.array(im).astype(float)

# 1) стереть старую подпись: фон со сдвигом на шаг сетки точек (80px) вниз
y0, y1, x0, x1 = 772, 834, 930, 1890
patch = A[y0 + 80:y1 + 80, x0:x1].copy()
# подогнать яркость градиента фона
patch *= A[y0 - 6:y0, x0:x1].mean() / max(1e-6, A[y0 + 74:y0 + 80, x0:x1].mean())
mask = np.ones((y1 - y0, x1 - x0, 1))
f = 12
for i in range(f):  # мягкие края
    k = (i + 1) / (f + 1)
    mask[i, :] *= k; mask[-1 - i, :] *= k; mask[:, i] *= k; mask[:, -1 - i] *= k
A[y0:y1, x0:x1] = A[y0:y1, x0:x1] * (1 - mask) + patch * mask
im = Image.fromarray(np.clip(A, 0, 255).astype('uint8'))

# 2) новая подпись (цвет и размер как у старой: серый #999, высота заглавных 32px, разрядка)
d = ImageDraw.Draw(im)
font = ImageFont.truetype(FONT, 45)
track = 6
while True:
    widths = [d.textlength(ch, font=font) for ch in TAG]
    if sum(widths) + track * (len(TAG) - 1) <= 1009 or font.size <= 30:
        break
    font = ImageFont.truetype(FONT, font.size - 1)
widths = [d.textlength(ch, font=font) for ch in TAG]
total = sum(widths) + track * (len(TAG) - 1)
x = 1407 - total / 2
for ch, w in zip(TAG, widths):
    d.text((x, 818), ch, font=font, fill=(153, 153, 153), anchor='ls')
    x += w + track

# 3) красное свечение и мерцающие огоньки в углах
glow = Image.new('RGB', (W, H), (0, 0, 0))
gd = ImageDraw.Draw(glow)
for cx, cy, r, c in [(0, 0, 330, (120, 12, 16)), (W, 0, 330, (120, 12, 16)), (0, H, 360, (135, 14, 18)), (W, H, 360, (135, 14, 18))]:
    gd.ellipse([cx - r, cy - r, cx + r, cy + r], fill=c)
glow = glow.filter(ImageFilter.GaussianBlur(150))
sp = Image.new('RGB', (W, H), (0, 0, 0))
sd = ImageDraw.Draw(sp)
rng = np.random.default_rng(3)
for cx, cy in [(0, 0), (W, 0), (0, H), (W, H)]:
    for _ in range(18):
        ang = rng.uniform(0, 2 * np.pi)
        dist = abs(rng.normal(0, 170))
        px, py = cx + np.cos(ang) * dist, cy + np.sin(ang) * dist
        if not (0 <= px < W and 0 <= py < H):
            continue
        r = rng.uniform(2, 6)
        sd.ellipse([px - r, py - r, px + r, py + r], fill=(255, 70, 60))
sp = Image.blend(sp.filter(ImageFilter.GaussianBlur(6)), sp, 0.5)
out = np.clip(np.array(im).astype(int) + np.array(glow).astype(int) + np.array(sp).astype(int) * 0.9, 0, 255).astype('uint8')
res = Image.fromarray(out)
res.save(os.path.join(HERE, 'AI_PROTOCOL_banner_red.png'))
res.save(os.path.join(HERE, 'AI_PROTOCOL_banner_red.jpg'), quality=94)
print('ok', total)
