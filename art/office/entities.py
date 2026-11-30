"""Сущности офиса в блочном стиле. python3 art/office/entities.py -> entities_sheet.svg"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'blind'))
from gen import FONT, FAM, W, H, rect, svg, shade  # noqa: E402
import subject0  # noqa: E402


def block_body(top, legs, arms=(-10, 10), leg_len=300, torso_h=330, width=240, arm_col=None, extra=''):
    """Блочное тело: ноги стоят в (0,0), верх туловища на y = -(leg_len+torso_h)."""
    arm_col = arm_col or top
    y_t = -(leg_len + torso_h)
    hw = width / 2
    la, ra = arms
    return (rect(-78, -leg_len, 74, leg_len, legs, rx=6) + rect(4, -leg_len, 74, leg_len, shade(legs, .88), rx=6)
            + rect(-hw, y_t, width, torso_h, top, rx=8) + rect(hw - 60, y_t, 60, torso_h, shade(top, .9), rx=8)
            + f'<g transform="rotate({la} {-hw - 5} {y_t + 10})">' + rect(-hw - 85, y_t + 5, 82, torso_h - 30, shade(arm_col, .9), rx=8) + '</g>'
            + f'<g transform="rotate({ra} {hw + 5} {y_t + 10})">' + rect(hw + 3, y_t + 5, 82, torso_h - 30, arm_col, rx=8) + '</g>'
            + extra)


def head_box(y_t, fill, w=184, h=190):
    return rect(-w / 2, y_t - h - 20, w, h, fill, rx=46) + rect(w / 2 - 40, y_t - h - 20, 40, h, shade(fill, .9), rx=20)


# subject_1 «Копировальщик»: голова — крышка сканера с зелёной полосой
def copier(x, y, s=1.0):
    y_t = -630
    g = [block_body('#3a3d44', '#2b2d33', arms=(-6, 6))]
    g.append(rect(-110, y_t - 200, 220, 170, '#cfd2d6', rx=14) + rect(-110, y_t - 200, 220, 40, '#aeb2b8', rx=14)
             + rect(-90, y_t - 140, 180, 18, '#7dffb0') + '<circle cx="0" cy="-761" r="90" fill="#7dffb0" opacity="0.18"/>'
             + rect(-96, y_t - 42, 192, 14, '#8a8f96'))
    # листы, торчащие из груди
    for k in range(3):
        g.append(rect(-60 + k * 8, y_t + 40 + k * 22, 120, 90, '#f2f2ee', rx=4, extra=f'transform="rotate({-6 + k * 5} 0 {y_t + 80})"'))
    g.append(f'<rect x="-30" y="{y_t + 70}" width="60" height="50" fill="#111" transform="rotate(4 0 {y_t + 80})"/>')
    return f'<g transform="translate({x} {y}) scale({s})">' + ''.join(g) + '</g>'


# subject_2 «Коллега»: серый костюм, галстук, улыбка через всю голову
def colleague(x, y, s=1.0):
    y_t = -630
    g = [block_body('#5b6270', '#3a3f48', arms=(-4, 4)),
         '<polygon points="-34,-630 34,-630 0,-560" fill="#f2f2ee"/>',
         '<polygon points="-10,-628 10,-628 14,-520 0,-500 -14,-520" fill="#8a1f24"/>',
         head_box(y_t, '#e9dcc8'),
         '<circle cx="-36" cy="-760" r="6" fill="#111"/><circle cx="36" cy="-760" r="6" fill="#111"/>',
         '<path d="M-88,-722 Q0,-650 88,-722" stroke="#111" stroke-width="7" fill="none"/>',
         ''.join(f'<path d="M{-70 + i * 20},{-712 + abs(i - 3.5) * -4 + 18} l0,10" stroke="#111" stroke-width="3"/>' for i in range(8)),
         rect(-92, -840, 184, 40, '#2b2b2b', rx=18)]
    return f'<g transform="translate({x} {y}) scale({s})">' + ''.join(g) + '</g>'


# subject_3 «Лифтёр»: охранник в фуражке, лицо в тени, жёлтые глаза
def liftman(x, y, s=1.0):
    y_t = -630
    g = [block_body('#26324a', '#1c2436', arms=(-4, 4)),
         rect(-40, y_t + 40, 80, 50, '#c9a43a', rx=6),
         head_box(y_t, '#1a1a1e'),
         '<circle cx="-34" cy="-748" r="9" fill="#ffd84a"/><circle cx="34" cy="-748" r="9" fill="#ffd84a"/>',
         '<circle cx="-34" cy="-748" r="30" fill="#ffd84a" opacity="0.15"/><circle cx="34" cy="-748" r="30" fill="#ffd84a" opacity="0.15"/>',
         rect(-104, -862, 208, 60, '#1c2436', rx=16), rect(-118, -812, 236, 20, '#11161f', rx=8), rect(-22, -852, 44, 30, '#c9a43a', rx=4),
         # панель лифта рядом
         rect(170, -700, 90, 150, '#8a8f96', rx=8), rect(182, -690, 66, 44, '#111', rx=4),
         f'<text x="215" y="-656" {FONT} font-size="34" fill="#ff4a3a" text-anchor="middle">∞</text>']
    return f'<g transform="translate({x} {y}) scale({s})">' + ''.join(g) + '</g>'


# subject_4 «Тень у кулера»: высокий худой чёрный силуэт
def shadow(x, y, s=1.0):
    g = ['<g opacity="0.96">',
         rect(-40, -420, 34, 420, '#050508', rx=8), rect(6, -420, 34, 420, '#050508', rx=8),
         rect(-70, -900, 140, 490, '#050508', rx=10),
         '<g transform="rotate(4 -75 -890)">' + rect(-115, -890, 40, 520, '#050508', rx=10) + '</g>',
         '<g transform="rotate(-4 75 -890)">' + rect(75, -890, 40, 520, '#050508', rx=10) + '</g>',
         rect(-60, -1060, 120, 150, '#050508', rx=36), '</g>',
         rect(-74, -1066, 148, 166, 'none', rx=40, extra='stroke="#7f8cff" stroke-width="3" opacity="0.4"'),
         rect(-74, -906, 148, 500, 'none', rx=12, extra='stroke="#7f8cff" stroke-width="3" opacity="0.25"'),
         # кулер рядом
         rect(-300, -520, 150, 360, '#d9d6cf', rx=12), rect(-290, -720, 130, 200, '#9fd3ff', rx=30, extra='opacity="0.8"'),
         rect(-300, -160, 150, 160, '#bfbbb2', rx=8)]
    return f'<g transform="translate({x} {y}) scale({s})">' + ''.join(g) + '</g>'


# subject_5 «Уборщица»: добрая, синий халат, косынка, швабра и тележка
def cleaner(x, y, s=1.0):
    y_t = -600
    g = [rect(150, -300, 230, 230, '#e2c35c', rx=10), rect(160, -420, 210, 120, '#3d7cc0', rx=10),
         '<circle cx="190" cy="-40" r="34" fill="#2b2b2b"/><circle cx="340" cy="-40" r="34" fill="#2b2b2b"/>',
         block_body('#3d6fb0', '#3a3a40', arms=(-8, -26), leg_len=270, extra=rect(-90, -560, 180, 230, '#e9e3d3', rx=8)),
         head_box(y_t, '#efc7a4'),
         '<path d="M-100,-760 Q0,-860 100,-760 L92,-700 L-92,-700 Z" fill="#c0392b"/>',
         '<circle cx="-34" cy="-700" r="8" fill="#111"/><circle cx="34" cy="-700" r="8" fill="#111"/>',
         '<path d="M-26,-662 Q0,-646 26,-662" stroke="#111" stroke-width="6" fill="none" stroke-linecap="round"/>',
         '<circle cx="-56" cy="-670" r="12" fill="#e58e7a" opacity="0.6"/><circle cx="56" cy="-670" r="12" fill="#e58e7a" opacity="0.6"/>',
         '<path d="M150,-860 L210,-20" stroke="#8a5a2b" stroke-width="14"/>' + rect(150, -40, 130, 40, '#bfbfbf', rx=10)]
    return f'<g transform="translate({x} {y}) scale({s})">' + ''.join(g) + '</g>'


# subject_6 «Звонящий»: вместо головы — старый телефон, провод тянется к полу
def caller(x, y, s=1.0):
    y_t = -630
    g = [block_body('#5a2a2e', '#2b2d33', arms=(-6, 6)),
         rect(-110, y_t - 170, 220, 150, '#1c1c1c', rx=30),
         '<circle cx="0" cy="-725" r="50" fill="#2e2e2e"/><circle cx="0" cy="-725" r="16" fill="#e8463c"/>',
         ''.join(f'<circle cx="{38 * __import__("math").cos(a / 10 * 6.28):.0f}" cy="{-725 + 38 * __import__("math").sin(a / 10 * 6.28):.0f}" r="8" fill="#bdbdbd"/>' for a in range(10)),
         '<path d="M-130,-830 Q0,-900 130,-830 L130,-800 Q0,-860 -130,-800 Z" fill="#2b2b2b"/>',
         rect(-150, -840, 50, 50, '#2b2b2b', rx=14) + rect(100, -840, 50, 50, '#2b2b2b', rx=14),
         '<path d="M110,-640 C200,-560 120,-480 210,-420 C300,-360 220,-260 300,-180 C360,-120 300,-40 340,0" stroke="#1c1c1c" stroke-width="7" fill="none"/>',
         # пульсация звонка
         '<path d="M-170,-860 q-30,40 0,80 M-200,-880 q-40,60 0,120" stroke="#e8463c" stroke-width="6" fill="none" opacity="0.7"/>',
         '<path d="M170,-860 q30,40 0,80 M200,-880 q40,60 0,120" stroke="#e8463c" stroke-width="6" fill="none" opacity="0.7"/>']
    return f'<g transform="translate({x} {y}) scale({s})">' + ''.join(g) + '</g>'


CARDS = [
    ('SUBJECT_1', 'КОПИРОВАЛЬЩИК', 'не бери распечатки', copier),
    ('SUBJECT_2', 'КОЛЛЕГА', 'не называй имя', colleague),
    ('SUBJECT_3', 'ЛИФТЁР', 'только лестница', liftman),
    ('SUBJECT_4', 'ТЕНЬ У КУЛЕРА', 'мигает свет — замри', shadow),
    ('SUBJECT_5', 'УБОРЩИЦА', 'союзница: «прячься!»', cleaner),
    ('SUBJECT_6', 'ЗВОНЯЩИЙ', 'не бери трубку', caller),
]


def sheet():
    g = [rect(0, 0, W, H, '#211e26'), ''.join(rect(i, 0, 26, H, '#1d1a22') for i in range(0, W, 90))]
    cw = W / 6
    for i, (code, name, rule, fn) in enumerate(CARDS):
        cx = cw * i + cw / 2
        g.append(f'<circle cx="{cx:.0f}" cy="560" r="230" fill="url(#glow)" opacity="0.25"/>')
        sc = 0.55 if fn is not shadow else 0.5
        g.append(fn(cx - (40 if fn in (cleaner,) else 0) + (40 if fn is shadow else 0), 830, sc))
        g.append(f'<text x="{cx:.0f}" y="900" {FONT} font-size="26" fill="#9aa39e" text-anchor="middle">{code}</text>'
                 f'<text x="{cx:.0f}" y="944" {FONT} font-size="29" fill="#fff" text-anchor="middle">{name}</text>'
                 f'<text x="{cx:.0f}" y="984" {FAM} font-weight="700" font-size="24" fill="#e9a23b" text-anchor="middle">{rule}</text>')
    g.append(f'<text x="70" y="100" {FONT} font-size="54" fill="#fff">СУЩНОСТИ ОФИСА</text>')
    g.append(rect(0, 0, W, H, 'url(#vig)', extra='opacity="0.5"'))
    return ''.join(g)


if __name__ == '__main__':
    open(os.path.join(HERE, 'entities_sheet.svg'), 'w').write(svg(sheet()))
    print('ok')
