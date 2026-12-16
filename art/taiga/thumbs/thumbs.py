"""Обложки для «Правила зимовья в сибирской тайге». python3 art/taiga/thumbs/thumbs.py"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'video'))
import build as B  # noqa: E402
import gen  # noqa: E402
from gen import FONT, W, H, rect, svg  # noqa: E402

STROKE = 'stroke="#000" stroke-width="14" paint-order="stroke" stroke-linejoin="round"'


def badge(x, y, text, size, rot=-3, w=None):
    w = w or int(len(text) * size * 0.68 + 80)
    return (f'<g transform="translate({x} {y}) rotate({rot})" filter="url(#shadow)"><rect x="{-w / 2:.0f}" y="{-size * 0.95:.0f}" width="{w}" height="{size * 1.4:.0f}" rx="18" fill="#e8463c"/>'
            f'<text x="0" y="{size * 0.28:.0f}" {FONT} font-size="{size}" fill="#fff" text-anchor="middle">{text}</text></g>')


def logo(x, y):
    return '<g opacity="0.95">' + gen.logo(x, y, 90) + '</g>'


def thumb_a():  # огромный медведь-шатун над землянкой в метель
    gen.ANIM, gen.NOW = False, 1.0
    g = [rect(0, 0, W, H, 'url(#nightsky)'), B.forest(520), rect(0, 640, W, 440, '#c9d2d8'),
         B.bear(1350, 830, 1.15, rear=True), B.dugout(1350, 860, 0.8, t=1.0),
         B.snowfall(2.0, 160, 300, 400, size=4), rect(0, 0, W, H, 'url(#vig)', extra='opacity="0.8"'),
         f'<text x="560" y="300" {FONT} {STROKE} font-size="150" fill="#fff" text-anchor="middle">ШАТУН</text>',
         badge(560, 480, 'НЕ СПИТ', 130, w=620), logo(70, 960)]
    return ''.join(g)


def thumb_b():  # дверь с когтями, герой с ружьём
    gen.ANIM, gen.NOW = False, 1.0
    g = ['<g transform="translate(960 600) scale(1.5) translate(-960 -560)">' + B.interior(1.0, lamp=0.7, claws=1.0) + '</g>', rect(0, 0, W, H, '#000', extra='opacity="0.25"'),
         B.me(1520, 1500, 1.6, mouth='o', brows='worried', look=(-14, -2), arms=(60, -20), extras=('zip', 'sweat')),
         B.rifle(1380, 860, 1.4, -150), rect(0, 0, W, H, 'url(#vig)', extra='opacity="0.85"'),
         f'<text x="560" y="250" {FONT} {STROKE} font-size="128" fill="#fff" text-anchor="middle">НЕ ОТКРЫВАЙ</text>',
         badge(560, 430, 'ЭТО НЕ ДЕД', 120, w=760), logo(70, 960)]
    return ''.join(g)


if __name__ == '__main__':
    for name, fn in [('thumb_A', thumb_a), ('thumb_B', thumb_b)]:
        open(os.path.join(HERE, name + '.svg'), 'w').write(svg(B.EXTRA + fn()))
    print('ok')
