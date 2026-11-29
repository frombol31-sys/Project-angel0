"""Шапка YouTube-канала 2560x1440 (безопасная зона 1546x423 по центру).
python3 art/blind/banner/banner.py && node art/blind/banner/render.js"""
import base64
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import gen  # noqa: E402
from gen import rect, person, hero, artem  # noqa: E402

BW, BH = 2560, 1440
SAFE = (507, 508, 1546, 423)
MONT = 'font-family="Montserrat, Inter, sans-serif"'


def icon(x, y, h):
    data = base64.b64encode(open(os.path.join(HERE, 'icon_white.png'), 'rb').read()).decode()
    from PIL import Image
    iw, ih = Image.open(os.path.join(HERE, 'icon_white.png')).size
    return f'<image x="{x}" y="{y}" width="{h * iw / ih:.0f}" height="{h}" href="data:image/png;base64,{data}"/>'


def banner(show_safe=False):
    random.seed(21)
    g = ['<defs><linearGradient id="bsky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#04070a"/>'
         '<stop offset="0.45" stop-color="#0b2618"/><stop offset="0.66" stop-color="#2a8a57"/><stop offset="1" stop-color="#0a1a12"/></linearGradient>'
         '<radialGradient id="center" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="#05080a" stop-opacity="0.92"/>'
         '<stop offset="0.6" stop-color="#05080a" stop-opacity="0.55"/><stop offset="1" stop-color="#05080a" stop-opacity="0"/></radialGradient>'
         '<pattern id="dots" width="40" height="40" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="2" fill="#fff" opacity="0.07"/></pattern>'
         '</defs>',
         rect(0, 0, BW, BH, 'url(#bsky)'),
         f'<ellipse cx="{BW / 2}" cy="900" rx="1500" ry="260" fill="url(#greenglow)" opacity="0.8"/>']
    # город
    x = -40
    while x < BW:
        w = random.randint(150, 330)
        h = random.randint(300, 640)
        g.append(gen.building(x, 1440, w, h, '#0a1610', win='#0f2219', lit=0.14, litc='#bff5cf'))
        x += w + random.randint(0, 25)
    g.append(rect(0, 0, BW, BH, 'url(#dots)'))
    # слева: слепые тянутся к центру
    for px, py, s in [(150, 1530, 1.3), (420, 1480, 1.2), (640, 1520, 1.1)]:
        tx = (1000 - px) / s
        g.append(gen.blind_person(px, py, s, arms=((tx * 0.7, -560), (tx * 0.8, -520)), mouth='open', brows='worried'))
    # справа: герой и Артём в тени
    g.append(artem(2440, 1500, 1.2, look=(-12, 0), arms=(8, -8)))
    g.append(rect(2200, 500, 360, 940, '#000', extra='opacity="0.35"'))
    g.append(hero(2170, 1550, 1.3, mouth='o', brows='worried', look=(-16, 0), arms=(8, (0, -495)), extras=('zip', 'backpack', 'sweat')))
    # затемнение под логотипом
    g.append(f'<ellipse cx="{BW / 2}" cy="{BH / 2}" rx="980" ry="330" fill="url(#center)"/>')
    g.append(rect(0, 0, BW, BH, 'url(#vig)', extra='opacity="0.55"'))
    # логотип
    ih = 160
    g.append(icon(640, 695 - ih / 2, ih))
    g.append(f'<text x="1340" y="742" {MONT} font-weight="800" font-size="134" fill="#fff" letter-spacing="2" text-anchor="middle">AI PROTOCOL</text>')
    g.append(f'<text x="1280" y="840" {MONT} font-weight="800" font-size="40" fill="#9aa39e" letter-spacing="8" text-anchor="middle">'
             f'ЧТО ЕСЛИ…? • АНИМАЦИЯ • ФАКТЫ</text>')
    g.append('<path d="M620,590 L1940,590 M620,880 L1940,880" stroke="#7dffb0" stroke-opacity="0.25" stroke-width="3" stroke-dasharray="14 12"/>')
    if show_safe:
        x0, y0, w, h = SAFE
        g.append(f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" fill="none" stroke="#ff3b3b" stroke-width="4"/>'
                 '<rect x="0" y="508" width="2560" height="423" fill="none" stroke="#ffd23b" stroke-width="3" stroke-dasharray="20 10"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{BW}" height="{BH}" viewBox="0 0 {BW} {BH}">'
            + gen.DEFS + ''.join(g) + '</svg>')


if __name__ == '__main__':
    open(os.path.join(HERE, 'banner.svg'), 'w').write(banner())
    open(os.path.join(HERE, 'banner_safe.svg'), 'w').write(banner(True))
    print('ok')
