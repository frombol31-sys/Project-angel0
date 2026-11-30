"""Обложки для роликов «Ночной обходчик» и «Ночной поезд». python3 art/thumbs2.py -> art/office/thumbs/, art/train/thumbs/"""
import os
import sys

ART = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ART, 'blind'))
sys.path.insert(0, os.path.join(ART, 'office'))
sys.path.insert(0, os.path.join(ART, 'train'))
import gen  # noqa: E402
from gen import FONT, W, H, rect, svg, hero  # noqa: E402
import subject0 as S0  # noqa: E402
import entities as TE  # noqa: E402  (train)

STROKE = 'stroke="#000" stroke-width="14" paint-order="stroke" stroke-linejoin="round"'


def badge(x, y, text, size, rot=-3, w=None):
    w = w or int(len(text) * size * 0.68 + 80)
    return (f'<g transform="translate({x} {y}) rotate({rot})" filter="url(#shadow)">'
            f'<rect x="{-w / 2:.0f}" y="{-size * 0.95:.0f}" width="{w}" height="{size * 1.4:.0f}" rx="18" fill="#e8463c"/>'
            f'<text x="0" y="{size * 0.28:.0f}" {FONT} font-size="{size}" fill="#fff" text-anchor="middle">{text}</text></g>')


def logo(x=1800, y=30):
    return '<g opacity="0.95">' + gen.logo(x, y, 90) + '</g>'


def scared(x, y, s, look=(-14, 0)):
    return hero(x, y, s, top='#2f4a6b', pants='#22252b', extras=('zip', 'sweat'), mouth='o', brows='worried', look=look, arms=(8, -8))


def party_bg():
    g = [rect(0, 0, W, H, '#2a1c1a')]
    for x in range(0, W, 120):
        for y in range(40, 1080, 120):
            g.append(f'<circle cx="{x + 60 + (y // 120 % 2) * 60}" cy="{y}" r="10" fill="#3e2a24"/>')
    g.append('<circle cx="1200" cy="560" r="620" fill="#ff7a2a" opacity="0.14"/>')
    return ''.join(g)


# ---- офис A: Именинник приподнимает маску, «НЕ ЕШЬ ТОРТ»
def office_a():
    return ''.join([party_bg(), S0.subject0(1250, 2280, 2.5, mask='lift', lift=1.0, hat=True),
                    scared(330, 1500, 1.25, look=(16, -2)), rect(0, 0, W, H, 'url(#vig)', extra='opacity="0.8"'),
                    f'<text x="560" y="220" {FONT} {STROKE} font-size="140" fill="#fff" text-anchor="middle">НЕ ЕШЬ</text>',
                    badge(560, 400, 'ТОРТ', 130, w=480), logo(70, 960)])


# ---- офис B: «300 000 ₽ за одну ночь» + Именинник в маске в дверях
def office_b():
    g = [rect(0, 0, W, H, '#1a1c22'), rect(1150, 160, 600, 920, '#0c0b0a'), '<circle cx="1450" cy="600" r="420" fill="url(#glow)" opacity="0.35"/>',
         S0.subject0(1450, 1860, 1.9, mask='on', hat=True, arms=(-12, -40)), rect(1120, 140, 660, 30, '#4a3a2e'),
         rect(0, 0, W, H, 'url(#vig)', extra='opacity="0.85"'),
         f'<text x="560" y="300" {FONT} {STROKE} font-size="150" fill="#7dffb0" text-anchor="middle">300 000 ₽</text>',
         f'<text x="560" y="460" {FONT} {STROKE} font-size="96" fill="#fff" text-anchor="middle">ЗА ОДНУ НОЧЬ</text>',
         badge(560, 640, 'ЕСТЬ ПРАВИЛА', 80, w=700), logo()]
    return ''.join(g)


# ---- поезд A: мимик-сестра с жуткой улыбкой, «ЭТО НЕ ТВОЯ СЕСТРА»
def train_a():
    g = [rect(0, 0, W, H, '#5a4234'), ''.join(rect(x, 0, 6, H, '#4a3628') for x in range(80, W, 160)),
         rect(1000, 80, 860, 560, '#2b2520', rx=20), rect(1020, 100, 820, 520, '#070a14', rx=14),
         TE.mimic(1320, 2150, 3.0, reveal=1.0), rect(0, 0, W, H, 'url(#vig)', extra='opacity="0.85"'),
         f'<text x="480" y="260" {FONT} {STROKE} font-size="120" fill="#fff" text-anchor="middle">ЭТО НЕ</text>',
         f'<text x="480" y="400" {FONT} {STROKE} font-size="120" fill="#fff" text-anchor="middle">ТВОЯ</text>',
         badge(480, 560, 'СЕСТРА', 120, w=560), logo(70, 960)]
    return ''.join(g)


# ---- поезд B: клоун в дверях купе, «НЕ СМЕЙСЯ»
def train_b():
    g = [rect(0, 0, W, H, '#5a4234'), rect(980, 0, 940, H, '#22262f'), rect(940, 0, 60, H, '#3a2c22'),
         TE.clown(1420, 1700, 2.3), rect(0, 0, W, H, 'url(#vig)', extra='opacity="0.85"'),
         scared(330, 1500, 1.25, look=(16, -2)),
         f'<text x="560" y="230" {FONT} {STROKE} font-size="150" fill="#fff" text-anchor="middle">НЕ</text>',
         badge(560, 420, 'СМЕЙСЯ', 130, w=640), logo(1800, 30)]
    return ''.join(g)


if __name__ == '__main__':
    for d, items in [('office', [('thumb_A', office_a), ('thumb_B', office_b)]), ('train', [('thumb_A', train_a), ('thumb_B', train_b)])]:
        out = os.path.join(ART, d, 'thumbs')
        os.makedirs(out, exist_ok=True)
        for name, fn in items:
            open(os.path.join(out, name + '.svg'), 'w').write(svg(fn()))
    print('ok')
