"""Превью для YouTube (3 варианта). python3 art/blind/thumbs/thumbs.py && node art/blind/thumbs/render.js"""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import gen  # noqa: E402
from gen import FONT, W, H, rect, svg, hero, person, building  # noqa: E402

STROKE = 'stroke="#000" stroke-width="14" paint-order="stroke" stroke-linejoin="round"'


def green_city(dark=0.25):
    random.seed(5)
    g = [rect(0, 0, W, H, 'url(#greensky)'), '<ellipse cx="960" cy="820" rx="1200" ry="380" fill="url(#greenglow)"/>']
    x = -30
    while x < W:
        w = random.randint(140, 320)
        h = random.randint(260, 600)
        g.append(building(x, 1080, w, h, '#0c1a13', win='#10241a', lit=0.15, litc='#cdf7c0'))
        x += w + random.randint(0, 30)
    g.append(rect(0, 0, W, H, '#000', extra=f'opacity="{dark}"'))
    return ''.join(g)


def blind_crowd(xs, y, s, reach_to):
    random.seed(8)
    out = []
    for x in xs:
        tx = (reach_to - x) / s
        out.append(gen.blind_person(x, y, s, arms=((tx * 0.9, -560), (tx, -540)), mouth='open', brows='worried'))
    return ''.join(out)


def logo_small():
    return '<g opacity="0.95">' + gen.logo(1800, 30, 110) + '</g>'


def badge(x, y, text, size, rot=-3, w=None):
    w = w or int(len(text) * size * 0.68 + 80)
    return (f'<g transform="translate({x} {y}) rotate({rot})" filter="url(#shadow)">'
            f'<rect x="{-w / 2:.0f}" y="{-size * 0.95:.0f}" width="{w}" height="{size * 1.4:.0f}" rx="18" fill="#e8463c"/>'
            f'<text x="0" y="{size * 0.28:.0f}" {FONT} font-size="{size}" fill="#fff" text-anchor="middle">{text}</text></g>')


# A: текст слева, герой справа, к нему тянутся слепые
def thumb_a():
    g = [green_city(0.3),
         blind_crowd([880, 1080, 1900, 1760], 1180, 0.9, 1480),
         rect(0, 0, W, H, '#000', extra='opacity="0.12"'),
         hero(1480, 1640, 2.1, mouth='o', brows='worried', look=(-16, 0), arms=(8, -8), extras=('zip', 'backpack', 'sweat')),
         rect(0, 0, W, H, 'url(#vig)', extra='opacity="0.8"'),
         f'<g {FONT} {STROKE} fill="#fff"><text x="80" y="300" font-size="170">ВСЕ</text>'
         f'<text x="80" y="480" font-size="170">ОСЛЕПЛИ</text></g>',
         badge(470, 660, 'А ТЫ НЕТ', 130, w=760),
         f'<text x="90" y="900" {FONT} {STROKE} font-size="86" fill="#7dffb0">10 ПРАВИЛ</text>',
         logo_small()]
    return ''.join(g)


# B: крупно глаза героя, вокруг лица слепых
def thumb_b():
    g = [rect(0, 0, W, H, '#0d1210'), '<ellipse cx="960" cy="540" rx="1000" ry="560" fill="url(#greenglow)" opacity="0.45"/>']
    random.seed(4)
    for x, y, sc in [(180, 300, 1.5), (1740, 300, 1.5), (230, 860, 1.6), (1700, 870, 1.6), (560, 1000, 1.2), (1360, 1000, 1.2)]:
        hair, hc = random.choice(gen.HAIRS)
        g.append(person(x, y + 535 * sc, sc, head_only=True, eyes='blind', hair=hair, hair_c=hc, mouth='open', brows='worried',
                        skin=random.choice(gen.SKINS), look=(random.randint(-8, 8), 0)))
    g.append(person(960, 520 + 535 * 4.2, 4.2, head_only=True, eyes='see', look=(14, 0), brows='worried', mouth='o',
                    hair='short', hair_c='#4a3022', extras=('sweat',)))
    g += [rect(0, 0, W, H, 'url(#vig)'),
          f'<text x="960" y="190" {FONT} {STROKE} font-size="130" fill="#fff" text-anchor="middle">ТОЛЬКО ТЫ ВИДИШЬ</text>',
          badge(960, 960, '10 ПРАВИЛ ВЫЖИВАНИЯ', 92, rot=-2),
          logo_small()]
    return ''.join(g)


# C: герой прикрывает рот, слепые тянут руки
def thumb_c():
    g = [green_city(0.2),
         blind_crowd([250, 620, 1300, 1680], 1180, 0.9, 960),
         rect(0, 0, W, H, '#000', extra='opacity="0.3"'),
         hero(960, 1600, 1.9, mouth='line', brows='worried', look=(14, 0), arms=(8, (0, -495)), extras=('zip', 'backpack', 'sweat')),
         rect(0, 0, W, H, 'url(#vig)', extra='opacity="0.8"'),
         f'<text x="960" y="190" {FONT} {STROKE} font-size="132" fill="#fff" text-anchor="middle">НЕ ГОВОРИ,</text>',
         badge(960, 360, 'ЧТО ВИДИШЬ', 120, rot=-3, w=860),
         f'<text x="1880" y="1020" {FONT} {STROKE} font-size="80" fill="#7dffb0" text-anchor="end">10 ПРАВИЛ</text>',
         logo_small()]
    return ''.join(g)


if __name__ == '__main__':
    for name, fn in [('thumb_A', thumb_a), ('thumb_B', thumb_b), ('thumb_C', thumb_c)]:
        with open(os.path.join(HERE, name + '.svg'), 'w') as f:
            f.write(svg(fn()))
    print('ok')
