"""Концепт subject_0 «Именинник» — блочный белый манекен (оригинальный дизайн). python3 art/office/subject0.py"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'blind'))
from gen import FONT, W, H, rect, svg  # noqa: E402

BODY, SIDE, SHADOW = '#eeeeea', '#d9d9d3', '#c4c4bd'


def true_face(cx=0, cy=-735, w=184, h=190):
    """Лицо под маской: белая голова, глаза-точки, огромный рот с дёснами и двумя рядами зубов."""
    sx, sy = w / 184, h / 190
    mouth = 'M-74,8 Q-74,-2 -60,-2 L60,-2 Q74,-2 74,8 Q70,62 0,66 Q-70,62 -74,8 Z'
    teeth = []
    for i in range(10):
        x = -63 + i * 14
        dy = abs(i - 4.5) * 2.2
        teeth.append(f'<rect x="{x:.0f}" y="{4 + dy:.0f}" width="12" height="{22 - dy:.0f}" rx="3" fill="#f3e6c8"/>')
        teeth.append(f'<rect x="{x + 1:.0f}" y="{36 + dy * 0.2:.0f}" width="11" height="{20 - dy * 1.4:.0f}" rx="3" fill="#e9d6ae"/>')
    return (f'<g transform="translate({cx} {cy}) scale({sx:.3f} {sy:.3f})">'
            '<circle cx="-34" cy="-40" r="11" fill="#111"/><circle cx="34" cy="-40" r="11" fill="#111"/>'
            f'<clipPath id="mclip0"><path d="{mouth}"/></clipPath>'
            f'<path d="{mouth}" fill="#4a0b0b"/>'
            '<g clip-path="url(#mclip0)">'
            '<rect x="-80" y="-6" width="160" height="16" fill="#b8323a"/>'   # верхняя десна
            '<rect x="-80" y="50" width="160" height="20" fill="#a52830"/>'   # нижняя десна
            + ''.join(teeth) +
            '<rect x="-80" y="28" width="160" height="6" fill="#2a0505"/></g>'
            f'<path d="{mouth}" fill="none" stroke="#7a1418" stroke-width="5"/>'
            '</g>')


def mask_disc(x, y, rot=0, r=86, smile=0.55):
    """Маска: круглый белый диск с глазами-точками и улыбкой."""
    return (f'<g transform="translate({x} {y}) rotate({rot})">'
            f'<circle r="{r + 4}" fill="#c9c9c2"/><circle r="{r}" fill="#f6f6f2"/>'
            f'<circle cx="{r * 0.22}" cy="{-r * 0.05}" r="{r * 0.9}" fill="#ffffff" opacity="0.35"/>'
            f'<circle cx="{-r * 0.3:.0f}" cy="{-r * 0.2:.0f}" r="{r * 0.09:.0f}" fill="#111"/>'
            f'<circle cx="{r * 0.3:.0f}" cy="{-r * 0.2:.0f}" r="{r * 0.09:.0f}" fill="#111"/>'
            f'<path d="M{-r * 0.42:.0f},{r * 0.18:.0f} Q0,{r * smile:.0f} {r * 0.42:.0f},{r * 0.18:.0f}" stroke="#111" stroke-width="{r * 0.07:.0f}" '
            'fill="none" stroke-linecap="round"/></g>')


def subject0(x, y, s=1.0, mask='on', hat=True, arms=(-12, 12), knife=False, mrot=0, smile=0.55, lift=1.0):
    """Ноги стоят в (x, y). mask: 'on' — диск на лице, 'lift' — приподнят рукой, 'hand' — снят и в руке."""
    la, ra = arms
    if mask == 'lift':
        la = -12 + 180 * lift
    if mask == 'hand':
        la = 60
    g = [f'<g transform="translate({x} {y}) scale({s})">',
         rect(-78, -300, 74, 300, BODY, rx=6), rect(4, -300, 74, 300, SIDE, rx=6),
         rect(-120, -620, 240, 330, BODY, rx=8), rect(60, -620, 60, 330, SIDE, rx=8),
         rect(-120, -320, 240, 26, SHADOW, rx=4),
         f'<g transform="rotate({ra} 125 -610)">' + rect(123, -615, 82, 300, BODY, rx=8) + '</g>']
    if knife:
        g.append(f'<g transform="rotate({ra} 125 -610)"><path d="M164,-318 L164,-180 L150,-318 Z" fill="#b9bdc2"/>'
                 + rect(152, -340, 26, 34, '#5a3c26', rx=4) + '</g>')
    g += [rect(-40, -650, 80, 40, SIDE, rx=6),
          rect(-92, -830, 184, 190, BODY, rx=46), rect(52, -830, 40, 190, SIDE, rx=20)]
    if mask == 'on':
        g.append(mask_disc(0, -735, mrot, smile=smile))
    else:
        g.append(true_face())
    if hat:
        g += ['<polygon points="-50,-822 50,-822 0,-960" fill="#e8463c"/>',
              '<polygon points="-34,-860 34,-860 22,-890 -22,-890" fill="#f2c94c"/>',
              '<circle cx="0" cy="-962" r="16" fill="#f2c94c"/>']
    # левая рука рисуется поверх головы, чтобы держать маску
    g.append(f'<g transform="rotate({la} -125 -610)">' + rect(-205, -615, 82, 300, SIDE, rx=8) + '</g>')
    if mask == 'lift':
        g.append(mask_disc(-66 * lift, -735 - 77 * lift, -26 * lift, smile=smile))
    if mask == 'hand':
        g.append(mask_disc(-415, -450, -20, r=70))
    g.append('</g>')
    return ''.join(g)


def sheet():
    g = [rect(0, 0, W, H, '#2a2530'), ''.join(rect(i, 0, 26, H, '#262130') for i in range(0, W, 90)),
         '<circle cx="960" cy="560" r="620" fill="url(#glow)" opacity="0.35"/>',
         subject0(380, 960, 0.85, mask='on'),
         subject0(980, 960, 0.85, mask='lift', knife=True, arms=(0, -4)),
         subject0(1600, 960, 0.85, mask='hand', arms=(0, -6)),
         f'<text x="380" y="1040" {FONT} font-size="36" fill="#fff" text-anchor="middle">В МАСКЕ</text>',
         f'<text x="980" y="1040" {FONT} font-size="36" fill="#e9a23b" text-anchor="middle">ПРИПОДНИМАЕТ МАСКУ</text>',
         f'<text x="1600" y="1040" {FONT} font-size="36" fill="#e8463c" text-anchor="middle">БЕЗ МАСКИ — НЕ СМОТРИ</text>',
         f'<text x="80" y="110" {FONT} font-size="56" fill="#fff">ИМЕННИНИК</text>',
         rect(0, 0, W, H, 'url(#vig)', extra='opacity="0.6"')]
    return ''.join(g)


if __name__ == '__main__':
    open(os.path.join(HERE, 'subject0_concept.svg'), 'w').write(svg(sheet()))
    print('ok')
