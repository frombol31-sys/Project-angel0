"""Шапка AI Light Protocol 2560x1440 (безопасная зона 1546x423 по центру).
python3 art/light/banner.py"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import logo  # noqa: E402

W, H = 2560, 1440
FONT = os.path.expanduser('~/.fonts/Montserrat-ExtraBold.ttf')
TAG = sys.argv[1] if len(sys.argv) > 1 else 'ЧТО ЕСЛИ…? • КАК ЭТО УСТРОЕНО • АНИМАЦИЯ'

# фон: зелёный градиент + светлое пятно в центре
yy, xx = np.mgrid[0:H, 0:W]
t = (xx / W * 0.6 + yy / H * 0.4)
c1, c2 = np.array([22, 122, 62]), np.array([58, 186, 96])
bg = c1 * (1 - t[..., None]) + c2 * t[..., None]
r = np.hypot((xx - W / 2) / W, (yy - H / 2) / H)
bg += (np.clip(0.38 - r, 0, None) / 0.38)[..., None] * 38
im = Image.fromarray(np.clip(bg, 0, 255).astype('uint8')).convert('RGBA')

# крупные полупрозрачные знаки по бокам (как на тёмной шапке)
for x, y, s in [(-560, 70, 1300), (W - 740, 70, 1300)]:
    ic = logo.colored_icon(s, {'arm': (255, 255, 255), 'corner': (255, 230, 120), 'center': (255, 255, 255)})
    a = np.array(ic)
    a[..., 3] = (a[..., 3] * 0.13).astype('uint8')
    im.alpha_composite(Image.fromarray(a), (x, y))

ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
d = ImageDraw.Draw(ov)
# сетка точек
for gy in range(30, H, 80):
    for gx in range(30, W, 80):
        d.ellipse([gx - 2, gy - 2, gx + 2, gy + 2], fill=(255, 255, 255, 45))
# пунктирные линии
for ly in (458, 980):
    for lx in range(500, 2060, 26):
        d.line([(lx, ly), (lx + 14, ly)], fill=(255, 255, 255, 80), width=3)
im.alpha_composite(ov)

# тёплое жёлтое свечение и искорки в углах
glow = Image.new('RGB', (W, H), (0, 0, 0))
gd = ImageDraw.Draw(glow)
for cx, cy, rr in [(0, 0, 340), (W, 0, 340), (0, H, 380), (W, H, 380)]:
    gd.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=(150, 95, 0))
glow = glow.filter(ImageFilter.GaussianBlur(150))
sp = Image.new('RGB', (W, H), (0, 0, 0))
sd = ImageDraw.Draw(sp)
rng = np.random.default_rng(5)
for cx, cy in [(0, 0), (W, 0), (0, H), (W, H)]:
    for _ in range(18):
        ang = rng.uniform(0, 2 * np.pi)
        dist = abs(rng.normal(0, 170))
        px, py = cx + np.cos(ang) * dist, cy + np.sin(ang) * dist
        if 0 <= px < W and 0 <= py < H:
            rr = rng.uniform(2, 6)
            sd.ellipse([px - rr, py - rr, px + rr, py + rr], fill=(255, 236, 140))
sp = Image.blend(sp.filter(ImageFilter.GaussianBlur(6)), sp, 0.5)
base = np.array(im.convert('RGB')).astype(int) + np.array(glow).astype(int) + (np.array(sp) * 0.9).astype(int)
im = Image.fromarray(np.clip(base, 0, 255).astype('uint8')).convert('RGBA')
d = ImageDraw.Draw(im)

# логотип в строку: знак + надпись, всё внутри безопасной зоны
font = ImageFont.truetype(FONT, 104)
parts = [('AI ', (255, 255, 255)), ('LIGHT ', (255, 214, 51)), ('PROTOCOL', (255, 255, 255))]
track = 3
chars = [(ch, col) for txt, col in parts for ch in txt]
widths = [d.textlength(ch, font=font) for ch, _ in chars]
tw = sum(widths) + track * (len(chars) - 1)
ih = 170
gap = 40
total = ih + gap + tw
x0 = W / 2 - total / 2
icon = logo.colored_icon(ih, {'arm': (255, 255, 255), 'corner': (255, 214, 51), 'center': (255, 214, 51)})
im.alpha_composite(icon, (int(x0), int(700 - ih / 2 - 12)))
x = x0 + ih + gap
for (ch, col), w in zip(chars, widths):
    d.text((x, 738), ch, font=font, fill=col, anchor='ls')
    x += w + track
# подпись
f2 = ImageFont.truetype(FONT, 38)
tr2 = 7
w2 = [d.textlength(ch, font=f2) for ch in TAG]
x = W / 2 + (ih + gap) / 2 - (sum(w2) + tr2 * (len(TAG) - 1)) / 2
for ch, w in zip(TAG, w2):
    d.text((x, 822), ch, font=f2, fill=(232, 248, 232), anchor='ls')
    x += w + tr2
print('lockup width', round(total), '(safe 1546)')

out = im.convert('RGB')
out.save(os.path.join(HERE, 'AI_LIGHT_banner_2560x1440.png'))
out.save(os.path.join(HERE, 'AI_LIGHT_banner_2560x1440.jpg'), quality=94)
prev = out.copy()
pd = ImageDraw.Draw(prev)
pd.rectangle([507, 508, 2053, 931], outline=(255, 60, 60), width=4)
prev.resize((1280, 720)).save(os.path.join(HERE, 'banner_safe_preview.jpg'), quality=90)
