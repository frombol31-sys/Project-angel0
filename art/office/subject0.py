"""Концепт subject_0 «Именинник» — блочный белый манекен (оригинальный дизайн). python3 art/office/subject0.py"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'blind'))
from gen import FONT, W, H, rect, svg  # noqa: E402

BODY, SIDE, SHADOW = '#eeeeea', '#d9d9d3', '#c4c4bd'


def subject0(x, y, s=1.0, mask=True, hat=True, arms=(-12, 12)):
    """Ноги стоят в (x, y). mask=False — маска снята (лицо не показываем: только тень)."""
    la, ra = arms
    g = [f'<g transform="translate({x} {y}) scale({s})">',
         # ноги — два блока с щелью
         rect(-78, -300, 74, 300, BODY, rx=6), rect(4, -300, 74, 300, SIDE, rx=6),
         # туловище — широкий блок, плечи чуть шире ног
         rect(-120, -620, 240, 330, BODY, rx=8), rect(60, -620, 60, 330, SIDE, rx=8),
         rect(-120, -320, 240, 26, SHADOW, rx=4),
         # руки — блоки, слегка разведены
         f'<g transform="rotate({la} -125 -610)">' + rect(-205, -615, 82, 300, SIDE, rx=8) + '</g>',
         f'<g transform="rotate({ra} 125 -610)">' + rect(123, -615, 82, 300, BODY, rx=8) + '</g>',
         # шея и голова — скруглённый куб
         rect(-40, -650, 80, 40, SIDE, rx=6),
         rect(-92, -830, 184, 190, BODY, rx=46), rect(52, -830, 40, 190, SIDE, rx=20)]
    if mask:
        g += ['<circle cx="-30" cy="-752" r="10" fill="#111"/><circle cx="30" cy="-752" r="10" fill="#111"/>',
              '<path d="M-44,-712 Q0,-682 44,-712" stroke="#111" stroke-width="8" fill="none" stroke-linecap="round"/>',
              # край маски — тонкая линия по контуру лица и ремешок
              '<rect x="-80" y="-818" width="150" height="165" rx="38" fill="none" stroke="#bdbdb6" stroke-width="4"/>',
              '<path d="M70,-760 L92,-760" stroke="#8a8a84" stroke-width="6"/>']
    else:
        g += ['<rect x="-92" y="-830" width="184" height="190" rx="46" fill="#000" opacity="0.92"/>']
    if hat:
        g += ['<polygon points="-50,-822 50,-822 0,-960" fill="#e8463c"/>',
              '<polygon points="-34,-860 34,-860 22,-890 -22,-890" fill="#f2c94c"/>',
              '<circle cx="0" cy="-962" r="16" fill="#f2c94c"/>']
    g.append('</g>')
    return ''.join(g)


def sheet():
    g = [rect(0, 0, W, H, '#2a2530'), ''.join(rect(i, 0, 26, H, '#262130') for i in range(0, W, 90)),
         '<circle cx="960" cy="560" r="620" fill="url(#glow)" opacity="0.35"/>',
         subject0(560, 960, 0.95, mask=True),
         subject0(1360, 960, 0.95, mask=False, arms=(35, -8)),
         f'<text x="560" y="1040" {FONT} font-size="40" fill="#fff" text-anchor="middle">SUBJECT_0 — В МАСКЕ</text>',
         f'<text x="1360" y="1040" {FONT} font-size="40" fill="#e8463c" text-anchor="middle">БЕЗ МАСКИ — НЕ СМОТРИ</text>',
         f'<text x="80" y="110" {FONT} font-size="56" fill="#fff">ИМЕННИНИК</text>',
         rect(0, 0, W, H, 'url(#vig)', extra='opacity="0.6"')]
    return ''.join(g)


if __name__ == '__main__':
    open(os.path.join(HERE, 'subject0_concept.svg'), 'w').write(svg(sheet()))
    print('ok')
