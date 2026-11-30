"""Превью для ролика «10 правил, если отключили всё сразу». python3 art/blackout/thumbs/thumbs.py"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'video'))
import scenes as S  # noqa: E402
import gen  # noqa: E402
from gen import FONT, W, H, rect, svg  # noqa: E402

STROKE = 'stroke="#000" stroke-width="14" paint-order="stroke" stroke-linejoin="round"'


def badge(x, y, text, size, rot=-3, w=None, fill='#e8463c'):
    w = w or int(len(text) * size * 0.68 + 80)
    return (f'<g transform="translate({x} {y}) rotate({rot})" filter="url(#shadow)">'
            f'<rect x="{-w / 2:.0f}" y="{-size * 0.95:.0f}" width="{w}" height="{size * 1.4:.0f}" rx="18" fill="{fill}"/>'
            f'<text x="0" y="{size * 0.28:.0f}" {FONT} font-size="{size}" fill="#fff" text-anchor="middle">{text}</text></g>')


def icon(kind, x, y, s=1.0):
    """Капля / пламя / лампочка, перечёркнутые красным."""
    g = [f'<g transform="translate({x} {y}) scale({s})" filter="url(#shadow)"><circle r="95" fill="#14161c" stroke="#fff" stroke-width="8"/>']
    if kind == 'water':
        g.append('<path d="M0,-58 C30,-18 44,4 44,22 A44,44 0 0 1 -44,22 C-44,4 -30,-18 0,-58 Z" fill="#4aa8ff"/>')
    elif kind == 'gas':
        g.append('<path d="M0,-60 C34,-20 46,8 40,34 A42,40 0 0 1 -40,34 C-46,8 -20,-6 -6,-30 C2,-12 8,-4 14,2 C16,-20 10,-40 0,-60 Z" fill="#4a8cff"/>'
                 '<path d="M0,-6 C14,10 18,22 14,34 A16,16 0 0 1 -14,34 C-16,22 -8,10 0,-6 Z" fill="#bfe0ff"/>')
    else:
        g.append('<circle cx="0" cy="-12" r="42" fill="#ffd84a"/>' + rect(-20, 26, 40, 30, '#aab0b8', rx=6))
    g.append('<path d="M-70,-70 L70,70" stroke="#e8463c" stroke-width="18" stroke-linecap="round"/></g>')
    return ''.join(g)


def setup():
    gen.ANIM, gen.NOW, gen.FLAGS, gen.TALK = False, 1.0, {}, set()


# A: тёмная квартира, герой при свете телефона, три перечёркнутых значка
def thumb_a():
    setup()
    g = [S.flat_bg('#22211d', '#1e1d1a', '#120f0c'), S.window_night(1150, 120, 700, 520),
         '<circle cx="640" cy="560" r="520" fill="#7fb0ff" opacity="0.18"/>',
         S.hero2(640, 1660, 2.15, mouth='o', brows='worried', look=(14, 2), arms=((-60, -430), (60, -430)), extras=('zip', 'sweat')),
         rect(560, 700, 160, 260, '#16233d', rx=24, extra='stroke="#0d0f14" stroke-width="12"'),
         rect(0, 0, W, H, 'url(#vig)', extra='opacity="0.85"'),
         f'<text x="1360" y="250" {FONT} {STROKE} font-size="124" fill="#fff" text-anchor="middle">ОТКЛЮЧИЛИ</text>',
         badge(1380, 430, 'ВСЁ СРАЗУ', 130, w=820),
         icon('water', 1120, 760, 1.15), icon('gas', 1380, 760, 1.15), icon('light', 1640, 760, 1.15),
         '<g opacity="0.95">' + gen.logo(1840, 960, 90) + '</g>']
    return ''.join(g)


# B: телефон с сообщением + испуганное лицо
def thumb_b():
    setup()
    g = [rect(0, 0, W, H, '#05060a'), '<circle cx="1250" cy="540" r="620" fill="#4a78c8" opacity="0.16"/>',
         gen.person(560, 560 + 535 * 3.2, 3.2, head_only=True, eyes='see', look=(16, 0), brows='worried', mouth='o', hair='short',
                    hair_c='#4a3022', extras=('sweat',)),
         '<g transform="translate(1380 560) rotate(6)">' + rect(-260, -470, 520, 940, '#0d0f14', rx=60) + rect(-236, -446, 472, 892, '#16233d', rx=48)
         + f'<text x="0" y="-270" font-family="Montserrat, Inter, sans-serif" font-weight="300" font-size="150" fill="#e8eefc" text-anchor="middle">05:59</text>'
         + rect(-210, -150, 420, 260, '#e8eefc', rx=28)
         + f'<text x="-180" y="-90" font-family="Montserrat, Inter, sans-serif" font-weight="700" font-size="34" fill="#33415f">Неизвестный номер</text>'
         + f'<text x="-180" y="-10" {FONT} font-size="52" fill="#c0392b">Ваш адрес</text>'
         + f'<text x="-180" y="60" {FONT} font-size="52" fill="#c0392b">исключён.</text></g>',
         rect(0, 0, W, H, 'url(#vig)', extra='opacity="0.8"'),
         f'<text x="960" y="1010" {FONT} {STROKE} font-size="96" fill="#fff" text-anchor="middle">10 ПРАВИЛ ВЫЖИВАНИЯ</text>',
         '<g opacity="0.95">' + gen.logo(1840, 30, 90) + '</g>']
    return ''.join(g)


# C: окно: твой район чёрный, город светится; герой у окна
def thumb_c():
    setup()
    g = [rect(0, 0, W, H, '#0a0b10'), S.window_night(120, 80, 1680, 920),
         S.hero2(1500, 1700, 2.2, mouth='o', brows='worried', look=(-16, -2), arms=(8, -8)),
         rect(0, 0, W, H, 'url(#vig)', extra='opacity="0.75"'),
         f'<text x="640" y="260" {FONT} {STROKE} font-size="130" fill="#fff" text-anchor="middle">НИ СВЕТА.</text>',
         f'<text x="640" y="410" {FONT} {STROKE} font-size="130" fill="#fff" text-anchor="middle">НИ ВОДЫ.</text>',
         badge(640, 590, 'НИ ГАЗА', 120, w=640),
         '<g opacity="0.95">' + gen.logo(100, 30, 90) + '</g>']
    return ''.join(g)


if __name__ == '__main__':
    for name, fn in [('thumb_A', thumb_a), ('thumb_B', thumb_b), ('thumb_C', thumb_c)]:
        open(os.path.join(HERE, name + '.svg'), 'w').write(svg(fn()))
    print('ok')
