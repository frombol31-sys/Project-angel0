"""Сцены ролика «Правила ночного обходчика». Функции читают gen.NOW / gen.FLAGS."""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OFFICE = os.path.dirname(HERE)
ART = os.path.dirname(OFFICE)
sys.path.insert(0, os.path.join(ART, 'blind'))
sys.path.insert(0, os.path.join(ART, 'blind', 'video'))
sys.path.insert(0, OFFICE)
import gen  # noqa: E402
from gen import FONT, FAM, W, H, rect, person, hero, stairwell_bg, finish, shade  # noqa: E402
import entities as E  # noqa: E402
import subject0 as S0  # noqa: E402


def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def caption(text, x=960, y=170, size=64):
    w = int(len(text) * size * 0.68 + 90)
    return (f'<g filter="url(#shadow)"><rect x="{x - w / 2:.0f}" y="{y - size}" width="{w}" height="{size * 1.5:.0f}" rx="16" '
            f'fill="#111" stroke="#e9b43a" stroke-width="5"/>'
            f'<polygon points="{x - 20},{y + size * 0.5:.0f} {x + 20},{y + size * 0.5:.0f} {x},{y + size * 0.5 + 26:.0f}" fill="#e9b43a"/>'
            f'<text x="{x}" y="{y + size * 0.22:.0f}" {FONT} font-size="{size}" fill="#fff" text-anchor="middle">{text}</text></g>')


def T():
    return gen.NOW


def F(k, d=None):
    return gen.FLAGS.get(k, d)


def alive(svg_str, ph=0.0, amp=4.0):
    """Лёгкое «дыхание» для блочных сущностей."""
    t = T()
    return f'<g transform="translate({math.sin(t * 1.3 + ph) * 1.5:.1f} {math.sin(t * 1.9 + ph) * amp:.1f})">{svg_str}</g>'


def obhod(x, y, s=1, **kw):
    b = dict(top='#2f4a6b', pants='#22252b', hair='short', hair_c='#4a3022', extras=('zip',), role='hero')
    b.update(kw)
    return hero(x, y, s, **b)


def bday(x, y, s=1, **kw):
    return alive(S0.subject0(x, y, s, **kw), x * 0.01)


def guest(x, y, s, i):
    random.seed(200 + i)
    return alive(S0.subject0(x, y, s, mask='on', hat=random.random() < 0.4, mrot=random.uniform(-14, 14),
                             smile=random.choice([0.25, 0.4, 0.7, 0.85]), arms=(random.uniform(-14, 4), random.uniform(-4, 14))), i)


# ---------------------------------------------------------------- фоны

def office_bg(wall='#3a3f48', floor='#2b2e35', lit=0.6):
    g = [rect(0, 0, W, H, wall), rect(0, 0, W, 90, shade(wall, .8)), rect(0, 820, W, 260, floor)]
    for x in range(160, W, 420):
        g.append(rect(x, 30, 260, 36, '#e9f0ff' if lit else '#555b66', rx=6))
        if lit:
            g.append(f'<polygon points="{x},{66} {x + 260},{66} {x + 360},{820} {x - 100},{820}" fill="#e9f0ff" opacity="{0.06 * lit:.2f}"/>')
    g.append(''.join(rect(x, 830, 4, 250, shade(floor, .85)) for x in range(0, W, 140)))
    return ''.join(g)


def desk(x, y, s=1.0, monitor=True, phone=False, ring=0):
    g = [f'<g transform="translate({x} {y}) scale({s})">', rect(-180, -20, 360, 26, '#6b5a48'), rect(-170, 6, 20, 160, '#4a3f35'),
         rect(150, 6, 20, 160, '#4a3f35')]
    if monitor:
        g.append(rect(-80, -150, 160, 110, '#1a1d22', rx=8) + rect(-70, -140, 140, 90, '#0c0e12', rx=4) + rect(-14, -40, 28, 22, '#2b2e35'))
    if phone:
        sh = 4 * math.sin(T() * 60) if ring else 0
        g.append(f'<g transform="translate({120 + sh:.1f} -40)">' + rect(-40, -30, 80, 34, '#1c1c1c', rx=10)
                 + rect(-46, -50, 92, 22, '#2b2b2b', rx=10) + '</g>')
        if ring:
            g.append('<path d="M60,-90 q-14,18 0,36 M180,-90 q14,18 0,36" stroke="#e8463c" stroke-width="5" fill="none"/>')
    g.append('</g>')
    return ''.join(g)


def flyer(x, y, lines, w=640, h=820, rot=-2):
    g = [f'<g transform="translate({x} {y}) rotate({rot})" filter="url(#shadow)">', rect(-w / 2, -h / 2, w, h, '#f2ead8', rx=6),
         '<circle cx="0" cy="{}" r="12" fill="#c0392b"/>'.format(-h / 2 + 30)]
    yy = -h / 2 + 110
    for txt, size, col in lines:
        g.append(f'<text x="0" y="{yy:.0f}" {FONT} font-size="{size}" fill="{col}" text-anchor="middle">{txt}</text>')
        yy += size * 1.45
    g.append('</g>')
    return ''.join(g)


AD = [('ТРЕБУЕТСЯ', 64, '#c0392b'), ('ОБХОДЧИК ОФИСА', 48, '#111'), ('', 20, '#111'), ('СЕКТОР A-01 → Z-50', 36, '#333'),
      ('ОДНА НОЧЬ', 36, '#333'), ('', 20, '#111'), ('300 000 ₽', 76, '#1f7a3c'), ('НАЛИЧНЫМИ', 32, '#333'), ('', 20, '#111'),
      ('ОПЫТ НЕ НУЖЕН', 30, '#777')]
AD2 = [('ТРЕБУЕТСЯ', 64, '#c0392b'), ('ОБХОДЧИК ОФИСА', 48, '#111'), ('', 20, '#111'), ('СЕКТОР A-01 → Z-50', 36, '#333'),
       ('', 20, '#111'), ('600 000 ₽', 76, '#1f7a3c'), ('', 20, '#111'), ('ПРЕДЫДУЩИЙ', 32, '#555'), ('СОТРУДНИК:', 32, '#555'),
       ('SUBJECT_7', 52, '#c0392b')]


# ---------------------------------------------------------------- холодное начало: день рождения

def house_bg(dark=0.0):
    g = [rect(0, 0, W, H, '#7a5a4a'), rect(0, 860, W, 220, '#4a3226')]
    for x in range(0, W, 120):
        for y in range(40, 860, 120):
            g.append(f'<circle cx="{x + 60 + (y // 120 % 2) * 60}" cy="{y}" r="10" fill="#9a7060"/>')
    for k in range(14):  # гирлянда
        x = 60 + k * 140
        on = (int(T() * 2) + k) % 3 != 0
        g.append(f'<circle cx="{x}" cy="{120 + 30 * math.sin(k)}" r="12" fill="{["#e8463c", "#f2c94c", "#7dffb0"][k % 3] if on else "#3a2a22"}"/>')
    g.append('<path d="M0,110 ' + ' '.join(f'Q{70 + k * 140},{150} {140 + k * 140},{110}' for k in range(14)) + '" stroke="#2b2b2b" stroke-width="3" fill="none"/>')
    if dark:
        g.append(rect(0, 0, W, H, '#05040a', extra=f'opacity="{dark}"'))
    return ''.join(g)


def cake(x, y, s=1.0, lit=True):
    t = T()
    g = [f'<g transform="translate({x} {y}) scale({s})">',
         rect(-300, -260, 600, 260, '#f2ead8', rx=20), rect(-300, -260, 600, 40, '#e8a0b4', rx=20),
         rect(-230, -480, 460, 230, '#f6efe0', rx=20), rect(-230, -480, 460, 36, '#e8a0b4', rx=18),
         rect(-160, -660, 320, 190, '#f2ead8', rx=20), rect(-160, -660, 320, 30, '#e8a0b4', rx=14)]
    for k in range(5):
        cx = -120 + k * 60
        g.append(rect(cx - 7, -740, 14, 80, ['#7dffb0', '#f2c94c', '#e8463c'][k % 3], rx=4))
        if lit:
            fl = 1 + 0.15 * math.sin(t * 13 + k)
            g.append(f'<ellipse cx="{cx}" cy="-760" rx="{9 * fl:.1f}" ry="{20 * fl:.1f}" fill="#ffb341"/>'
                     f'<circle cx="{cx}" cy="-760" r="60" fill="url(#glow)" opacity="0.8"/>')
        else:
            for j in range(3):
                d = (t * 60 + j * 40 + k * 15) % 140
                g.append(f'<circle cx="{cx + 10 * math.sin(t * 2 + j + k):.0f}" cy="{-760 - d:.0f}" r="{6 + d * 0.08:.0f}" fill="#bbb" opacity="{0.5 * (1 - d / 140):.2f}"/>')
    g.append('</g>')
    return ''.join(g)


def s_candles():
    t = T()
    mask = F('mask', 'on')
    lift = ease(t / 0.6) if mask == 'lift' else (1 if mask == 'off' else 0)
    g = [house_bg(0.55), bday(960, 1040, 0.95, mask='lift' if lift else 'on', lift=max(lift, 0.001)),
         cake(960, 1060, 0.8, lit=not F('out'))]
    for i, (x, s) in enumerate([(260, 0.7), (520, 0.75), (1400, 0.75), (1660, 0.7)]):
        g.append(guest(x, 1060, s, i))
    if F('out'):
        g.append(rect(0, 0, W, H, '#000', extra='opacity="0.6"'))
    if F('whisper') and t > 0.5:
        g.append(f'<text x="960" y="200" {FAM} font-style="italic" font-weight="700" font-size="56" fill="#ddd" text-anchor="middle" '
                 f'opacity="{0.5 + 0.3 * math.sin(t * 4):.2f}">«посмотри… посмотри на именинника…»</text>')
    g.append(rect(0, 0, W, H, 'url(#vig)'))
    return ''.join(g)


def s_smoke():
    t = T()
    g = [rect(0, 0, W, H, '#0b0908'), f'<g transform="translate(0 260)">{cake(960, 1300, 1.6, lit=False)}</g>']
    n = F('count')
    if n:
        k = min(10, int(t / max(0.1, F('step', 0.6))) + 1)
        g.append(f'<text x="960" y="300" {FONT} font-size="170" fill="#fff" opacity="0.85" text-anchor="middle" filter="url(#shadow)">{k}</text>')
    g.append(rect(0, 0, W, H, 'url(#vig)'))
    return ''.join(g)


def s_mask_close():
    t = T()
    lift = ease((t - 0.3) / 0.5) if F('lift') else 0
    if F('drop'):
        lift = 1 - ease(t / 0.4)
    if F('held'):
        lift = 1
    g = [house_bg(0.75), '<circle cx="960" cy="600" r="600" fill="#ffb341" opacity="0.08"/>',
         S0.subject0(960, 640 + 535 * 2.3 + 300, 2.3, mask='lift', lift=max(lift, 0.001), hat=True),
         rect(0, 0, W, H, 'url(#vig)')]
    return ''.join(g)


def s_title():
    t = T()
    g = [rect(0, 0, W, H, '#07080b'), office_bg('#15171c', '#0f1014', 0.2), rect(0, 0, W, H, '#000', extra='opacity="0.6"')]
    k1, k2 = ease((t - 0.05) / 0.25), ease((t - 0.5) / 0.25)
    if k1 > 0:
        g.append(f'<g transform="translate(960 470) scale({1.4 - 0.4 * k1:.3f})" opacity="{k1:.2f}"><text {FONT} font-size="120" fill="#fff" '
                 f'text-anchor="middle" filter="url(#shadow)">ПРАВИЛА</text></g>')
    if k2 > 0:
        g.append(f'<g transform="translate(960 600) rotate(-3) scale({1.8 - 0.8 * k2:.3f})" opacity="{k2:.2f}" filter="url(#shadow)">'
                 f'<rect x="-480" y="-70" width="960" height="116" rx="14" fill="#e8463c"/>'
                 f'<text y="16" {FONT} font-size="66" fill="#fff" text-anchor="middle">НОЧНОГО ОБХОДЧИКА</text></g>')
    g.append(rect(0, 0, W, H, 'url(#vig)'))
    return ''.join(g)


# ---------------------------------------------------------------- вступление

def s_adboard():
    t = T()
    g = [rect(0, 0, W, H, '#0b1226'), rect(0, 820, W, 260, '#1a1d24'),
         rect(500, 60, 920, 30, '#3a3f48'), '<circle cx="960" cy="90" r="380" fill="url(#glow)" opacity="0.55"/>',
         rect(480, 160, 960, 780, '#5a4636', rx=10), rect(500, 180, 920, 740, '#7a5f46', rx=6),
         flyer(960, 560, AD, 560, 700, -2)]
    if (t % 3.1) < 0.08:
        g.append(rect(0, 0, W, H, '#000', extra='opacity="0.5"'))
    g.append(rect(0, 0, W, H, 'url(#vig)'))
    return ''.join(g)


def s_adnew():
    return (rect(0, 0, W, H, '#c99a7a') + rect(0, 0, W, 500, '#e2b48c') + rect(480, 160, 960, 780, '#5a4636', rx=10)
            + rect(500, 180, 920, 740, '#7a5f46', rx=6) + flyer(960, 560, AD2, 560, 700, 2) + rect(0, 0, W, H, 'url(#vig)', extra='opacity="0.6"'))


def s_building():
    random.seed(4)
    g = [rect(0, 0, W, H, 'url(#night)'), rect(460, 60, 1000, 900, '#1a2030')]
    for r in range(9):
        for c in range(9):
            g.append(rect(500 + c * 104, 100 + r * 80, 80, 54, '#ffd27a' if random.random() < 0.04 else '#0e1420'))
    g += [rect(800, 760, 320, 200, '#9fd3ff', extra='opacity="0.25"'), rect(800, 760, 320, 200, 'none', extra='stroke="#cfe3f2" stroke-width="6"'),
          rect(958, 760, 4, 200, '#cfe3f2'), rect(0, 960, W, 120, '#14161e'),
          obhod(560, 1040, 0.5, mouth='line', brows='worried', look=(14, -4)), rect(0, 0, W, H, 'url(#vig)')]
    return ''.join(g)


def s_reception():
    t = T()
    g = [office_bg('#2b2f36', '#202329', 0.3), rect(360, 600, 1200, 300, '#4a3f35'), rect(340, 580, 1240, 40, '#6b5a48'),
         # рация
         rect(560, 420, 110, 170, '#1c1c1c', rx=16), rect(590, 360, 16, 70, '#1c1c1c', rx=6), rect(578, 450, 74, 50, '#7dffb0', rx=6, extra='opacity="0.7"'),
         # фонарь
         rect(760, 520, 200, 56, '#3a3a3a', rx=20), rect(940, 506, 60, 84, '#555', rx=10),
         # бейдж
         rect(1060, 470, 170, 110, '#f2f2ee', rx=10) + rect(1060, 470, 170, 28, '#3d7cc0', rx=10)
         + f'<text x="1145" y="550" {FONT} font-size="22" fill="#111" text-anchor="middle">ОБХОДЧИК</text>',
         # правила
         f'<g transform="translate(1380 520) rotate(4)">' + rect(-110, -90, 220, 150, '#f2ead8', rx=4)
         + f'<text x="0" y="-50" {FONT} font-size="26" fill="#c0392b" text-anchor="middle">ПРАВИЛА</text>'
         + ''.join(rect(-90, -30 + k * 18, 180 - (k % 2) * 40, 6, '#999', rx=2) for k in range(5)) + '</g>',
         f'<circle cx="615" cy="475" r="{80 + 10 * math.sin(t * 6):.0f}" fill="#7dffb0" opacity="0.12"/>',
         rect(0, 0, W, H, 'url(#vig)')]
    return ''.join(g)


def s_radio():
    t = T()
    g = [rect(0, 0, W, H, '#0d0f12'), '<circle cx="960" cy="540" r="460" fill="#7dffb0" opacity="0.06"/>',
         rect(780, 200, 360, 700, '#1c1c1c', rx=40), rect(830, 90, 50, 140, '#1c1c1c', rx=14),
         rect(830, 300, 260, 160, '#0b2016', rx=10), rect(830, 300, 260, 160, '#7dffb0', rx=10, extra=f'opacity="{0.35 + 0.2 * math.sin(t * 9):.2f}"'),
         f'<text x="960" y="400" {FONT} font-size="40" fill="#0b2016" text-anchor="middle">ДИСПЕТЧЕР</text>',
         ''.join(rect(840, 520 + k * 34, 240, 12, '#2b2b2b', rx=6) for k in range(8))]
    for k in range(3):
        r = 80 + k * 70 + (t * 120 % 70)
        g.append(f'<circle cx="960" cy="380" r="{r + 200:.0f}" fill="none" stroke="#7dffb0" stroke-width="5" opacity="{0.3 - k * 0.08:.2f}"/>')
    g.append(rect(0, 0, W, H, 'url(#vig)'))
    return ''.join(g)


# ---------------------------------------------------------------- 1. копир

def copier_machine(x, y, t, active=True):
    g = [rect(x, y, 420, 300, '#cfd2d6', rx=14), rect(x, y - 40, 420, 50, '#aeb2b8', rx=12), rect(x + 300, y + 30, 90, 40, '#1c1c1c', rx=6),
         rect(x + 40, y + 120, 340, 140, '#bfc3c8', rx=8), rect(x - 120, y + 120, 140, 18, '#9aa0a8')]
    if active:
        bx = x + 30 + (t * 260 % 360)
        g.append(rect(bx, y - 36, 18, 42, '#7dffb0') + f'<circle cx="{bx + 9:.0f}" cy="{y - 15}" r="80" fill="#7dffb0" opacity="0.15"/>')
        slide = (t * 70) % 140
        g.append(rect(x - 110 - slide, y + 100, 150, 20, '#f2f2ee'))
    return ''.join(g)


def s_copier_room():
    t = T()
    return (office_bg('#33373e', '#24262b', 0.35) + copier_machine(760, 560, t)
            + f'<g opacity="0.55">{alive(E.copier(1600, 1000, 0.75), 2)}</g>' + rect(1400, 0, 520, H, '#000', extra='opacity="0.35"')
            + obhod(420, 1040, 0.85, mouth='line', brows='worried', look=(14, 0)) + finish(0.2))


def printout(stage):
    """Лист: фото героя со спины и силуэт, который ближе с каждым этапом."""
    g = [rect(560, 90, 800, 900, '#f2f2ee', rx=6), rect(620, 150, 680, 620, '#c9c9c4')]
    g.append(rect(620, 150, 680, 620, '#8a8f96', extra='opacity="0.5"'))
    # герой со спины
    g.append(f'<g transform="translate(960 770) scale(0.95)">' + rect(-90, -430, 180, 240, '#2f4a6b', rx=30) + '<ellipse cx="0" cy="-520" rx="70" ry="80" fill="#4a3022"/>'
             + rect(-55, -200, 50, 200, '#22252b', rx=8) + rect(5, -200, 50, 200, '#22252b', rx=8) + '</g>')
    if stage > 0:
        sx = 960 + 300 - stage * 70
        sc = 0.5 + stage * 0.15
        g.append(f'<g transform="translate({sx} 770) scale({sc})" opacity="0.92">' + rect(-60, -900, 120, 520, '#050508', rx=10)
                 + rect(-50, -1050, 100, 140, '#050508', rx=30) + rect(-40, -380, 30, 380, '#050508') + rect(10, -380, 30, 380, '#050508') + '</g>')
    if stage >= 4:
        g.append('<path d="M1020,380 L1090,330" stroke="#050508" stroke-width="40" stroke-linecap="round"/>')
    g.append(f'<text x="960" y="860" {FAM} font-weight="700" font-size="34" fill="#555" text-anchor="middle">СЕКТОР A-01 · 00:1{min(9, stage + 2)}</text>')
    return ''.join(g)


def s_printouts():
    t = T()
    stage = min(4, int(t / max(0.3, F('step', 1.2))) + F('s0', 0))
    return rect(0, 0, W, H, '#1a1c20') + printout(stage) + rect(0, 0, W, H, 'url(#vig)')


def s_reach():
    t = T()
    k = ease(t / 0.8) if not F('pull') else 1 - ease(t / 0.3)
    return (office_bg('#33373e', '#24262b', 0.35) + copier_machine(1050, 560, t)
            + obhod(700, 1040, 0.95, mouth='o', brows='worried', look=(14, 2), arms=(10, (80 + 140 * k, -400)))
            + finish(0.2))


# ---------------------------------------------------------------- 2. коллега

def s_openspace():
    t = T()
    g = [office_bg('#2f343c', '#22252b', 0.4)]
    for r, (y, s) in enumerate([(700, 0.55), (820, 0.75), (960, 0.95)]):
        for c in range(6):
            x = 160 + c * 330 + (r % 2) * 120
            if r == 1 and c == 3:
                g.append(alive(E.colleague(x, y + 20, s * 0.9), 1) + desk(x, y, s))
            else:
                g.append(desk(x, y, s))
    g.append(finish(0.25))
    return ''.join(g)


def s_colleague_close():
    t = T()
    return (office_bg('#2f343c', '#22252b', 0.4) + f'<g filter="url(#blur2)">{desk(500, 900, 1.2)}{desk(1500, 900, 1.2)}</g>'
            + alive(E.colleague(960, 1700, 1.6), 0, 6) + rect(0, 0, W, H, 'url(#vig)', extra='opacity="0.8"'))


def s_chair():
    t = T()
    k = ease(t / 1.2)
    return (office_bg('#2f343c', '#22252b', 0.4) + alive(E.colleague(1300, 1000, 0.8), 1) + desk(1300, 980, 0.9)
            + f'<g transform="translate({700 + 200 * k:.0f} 0)">' + rect(-90, 700, 180, 30, '#2b2b2b', rx=10) + rect(-80, 520, 160, 190, '#3a3a3a', rx=20)
            + rect(-10, 730, 20, 130, '#2b2b2b') + rect(-80, 860, 160, 16, '#2b2b2b', rx=8) + '</g>'
            + obhod(300, 1040, 0.85, mouth='line', brows='worried', look=(14, 0)) + finish(0.25))


def s_monitor():
    t = T()
    cur = '▌' if int(t * 3) % 2 else ''
    return (rect(0, 0, W, H, '#07080a') + rect(360, 140, 1200, 760, '#1a1d22', rx=30) + rect(400, 180, 1120, 680, '#06090c', rx=10)
            + f'<text x="460" y="420" {FAM} font-weight="700" font-size="60" fill="#7dffb0">НОВЕНЬКИЙ.</text>'
            + f'<text x="460" y="540" {FAM} font-weight="700" font-size="60" fill="#7dffb0">ИМЯ: {cur}</text>'
            + ''.join(rect(400, y, 1120, 3, '#000', extra='opacity="0.3"') for y in range(180, 860, 8)) + rect(0, 0, W, H, 'url(#vig)'))


# ---------------------------------------------------------------- 3. именинник

def s_door22():
    g = [office_bg('#2b2f36', '#202329', 0.3), rect(760, 260, 400, 640, '#1a140f'), rect(740, 240, 440, 30, '#4a3a2e'),
         rect(740, 240, 30, 660, '#4a3a2e'), rect(1150, 240, 30, 660, '#4a3a2e'), '<circle cx="960" cy="560" r="260" fill="url(#glow)" opacity="0.35"/>',
         rect(1220, 300, 160, 60, '#d9d6cf', rx=6), f'<text x="1300" y="344" {FONT} font-size="38" fill="#111" text-anchor="middle">H-22</text>',
         bday(960, 900, 0.75, mask='on', arms=(-12, -40)), obhod(380, 1040, 0.85, mouth='o', brows='worried', look=(14, -2)), finish(0.2)]
    return ''.join(g)


def s_corridor():
    t = T()
    g = [rect(0, 0, W, H, '#1c1f25'),
         '<polygon points="0,0 1920,0 1160,420 760,420" fill="#2b2f36"/>', '<polygon points="0,1080 1920,1080 1160,620 760,620" fill="#17191e"/>',
         '<polygon points="0,0 760,420 760,620 0,1080" fill="#23262d"/>', '<polygon points="1920,0 1160,420 1160,620 1920,1080" fill="#23262d"/>',
         rect(760, 420, 400, 200, '#0b0c0f')]
    for k in range(6):
        d = ((k * 0.17 + t * 0.06) % 1)
        z = 1 - d
        g.append(rect(960 - 300 * z, 420 - 380 * z - 20, 600 * z, 12 * z + 2, '#e9f0ff', extra=f'opacity="{0.3 + 0.5 * z:.2f}"'))
    g.append(bday(960, 700, 0.3, mask='on', hat=True))
    g.append(rect(0, 0, W, H, 'url(#vig)'))
    return ''.join(g)


def s_house():
    t = T()
    g = [house_bg(0.15), rect(300, 700, 1320, 40, '#6b4a30'), rect(320, 740, 30, 200, '#5a3c26'), rect(1570, 740, 30, 200, '#5a3c26')]
    for k in range(6):
        g.append(f'<ellipse cx="{420 + k * 210}" cy="690" rx="70" ry="18" fill="#f2f2ee"/>')
    n = min(5, int(t / 0.8) + F('g0', 0)) if F('enter') else 5
    for i, x in enumerate([200, 1720, 420, 1500, 640][:n]):
        g.append(guest(x, 1060, 0.62, i))
    g.append(bday(960, 1060, 0.66, mask='on'))
    g.append(finish(0.12))
    return ''.join(g)


def s_cake_party():
    t = T()
    g = [house_bg(0.2), cake(960, 1020, 1.15)]
    for i, (x, s) in enumerate([(220, 0.62), (430, 0.66), (1500, 0.66), (1710, 0.62)]):
        g.append(guest(x, 1060, s, i + 3))
    g.append(obhod(1250, 1060, 0.7, mouth='line', brows='worried', look=(-12, -4), arms=((-40, -360), (40, -360))))
    g.append(rect(1185, 790, 130, 18, '#f2f2ee', rx=8) + rect(1215, 760, 70, 34, '#f6efe0', rx=6) + rect(1215, 760, 70, 10, '#e8a0b4', rx=4))
    g.append(finish(0.12))
    return ''.join(g)


def photo_frame(x, y, w, h, who, empty_plate=False):
    g = [rect(x - 10, y - 10, w + 20, h + 20, '#5a3c26', rx=6), rect(x, y, w, h, '#d9cfbf')]
    g.append(f'<clipPath id="pf{x}{y}"><rect x="{x}" y="{y}" width="{w}" height="{h}"/></clipPath><g clip-path="url(#pf{x}{y})">')
    g.append(S0.subject0(x + w * 0.32, y + h + 40, h / 900, mask='on', hat=True))
    if who == 'hero':
        g.append(obhod(x + w * 0.72, y + h + 40, h / 780, mouth='line', brows='worried', arms=((-40, -360), (40, -360))))
    else:
        random.seed(who)
        g.append(person(x + w * 0.72, y + h + 40, h / 780, top=random.choice(gen.TOPS), hair=random.choice(['short', 'bob', 'bald']),
                        hair_c='#3b2a20', eyes='see', mouth='smile', arms=((-40, -360), (40, -360))))
    g.append(f'<ellipse cx="{x + w * 0.72:.0f}" cy="{y + h * 0.63:.0f}" rx="{w * 0.12:.0f}" ry="{h * 0.025:.0f}" fill="#f2f2ee"/>')
    if not empty_plate:
        g.append(rect(x + w * 0.66, y + h * 0.58, w * 0.12, h * 0.05, '#e8a0b4', rx=3))
    g.append('</g>')
    return ''.join(g)


def s_photos():
    g = [house_bg(0.25)]
    for i, (x, y) in enumerate([(180, 200), (620, 160), (1060, 220), (1500, 180), (360, 600), (900, 620), (1380, 600)]):
        g.append(photo_frame(x, y, 300, 300, 10 + i, empty_plate=(i % 3 == 1)))
    g.append(finish(0.15))
    return ''.join(g)


def s_new_photo():
    return house_bg(0.3) + photo_frame(560, 140, 800, 800, 'hero') + rect(0, 0, W, H, 'url(#vig)')


# ---------------------------------------------------------------- 4. лифт

def s_elevator():
    t = T()
    nums = ['−7', '13½', '∞']
    num = nums[min(2, int(t / 1.0))] if not F('open') else '∞'
    k = ease((t - 0.3) / 0.8) if F('open') else 0
    g = [office_bg('#2b2f36', '#202329', 0.3), rect(660, 220, 600, 700, '#8a8f96'), rect(690, 250, 540, 670, '#0b0c0f'),
         alive(E.liftman(960, 900, 0.72), 3) if k > 0 else '',
         rect(690 - 270 * k, 250, 270, 670, '#a9b0b8'), rect(960 + 270 * k, 250, 270, 670, '#9aa0a8'),
         rect(860, 120, 200, 80, '#111', rx=8), f'<text x="960" y="182" {FONT} font-size="60" fill="#ff4a3a" text-anchor="middle">{num}</text>',
         obhod(330, 1040, 0.8, mouth='o', brows='worried', look=(14, -2)), finish(0.2)]
    return ''.join(g)


def s_stairs():
    return stairwell_bg() + rect(0, 0, W, H, '#0b1020', extra='opacity="0.5"') + obhod(300, 760, 0.7, mouth='line', look=(14, -6)) + finish(0.25)


# ---------------------------------------------------------------- 5. тень

def s_kitchen():
    t = T()
    g = [office_bg('#3a3a36', '#26251f', 0.5), rect(300, 560, 900, 40, '#6b5a48'), rect(300, 600, 900, 260, '#4a3f35'),
         rect(1380, 520, 150, 360, '#d9d6cf', rx=12), rect(1390, 320, 130, 200, '#9fd3ff', rx=30, extra='opacity="0.8"')]
    stage = F('stage')
    flick = F('flick')
    dark = False
    if flick:
        dark = (t % 0.7) > 0.35
        st = min(3, int(t / 0.7))
        if not dark:
            pos = [(1600, 0.55), (1250, 0.7), (900, 0.95), (700, 1.2)][st]
            g.append(E.shadow(pos[0], 900 + (pos[1] - 0.55) * 160, pos[1]))
    g.append(obhod(560, 1040, 0.85, mouth='line', brows='worried', look=(16, 0), arms=(4, -4)))
    if dark:
        g.append(rect(0, 0, W, H, '#020203', extra='opacity="0.9"'))
    g.append(finish(0.15))
    return ''.join(g)


def s_footprints():
    g = [rect(0, 0, W, H, '#26251f'), ''.join(rect(x, 0, 4, H, '#201f1a') for x in range(0, W, 140))]
    for k in range(5):
        x, y = 600 + k * 220, 900 - k * 160
        g.append(f'<ellipse cx="{x}" cy="{y}" rx="38" ry="120" fill="#4a6a7a" opacity="0.7" transform="rotate(30 {x} {y})"/>')
    g.append(rect(260, 760, 120, 60, '#1c1c1c', rx=20) + rect(400, 780, 120, 60, '#1c1c1c', rx=20))
    g.append(rect(0, 0, W, H, 'url(#vig)'))
    return ''.join(g)


# ---------------------------------------------------------------- 6. уборщица

def s_cleaner():
    t = T()
    return (office_bg('#2f343c', '#22252b', 0.45) + alive(E.cleaner(1100, 1000, 0.85), 1)
            + obhod(500, 1040, 0.85, mouth='smile', brows=None, look=(14, 0)) + finish(0.15))


def s_hide():
    t = T()
    g = [rect(0, 0, W, H, '#14161a'), rect(0, 0, W, 180, '#6b5a48'), rect(60, 180, 40, 900, '#4a3f35'), rect(1820, 180, 40, 900, '#4a3f35'),
         rect(0, 900, W, 180, '#22252b')]
    off = (t * 260) % 360
    for k in range(-2, 8):
        x = k * 360 + off - 200
        step = 30 * math.sin(t * 8 + k)
        g.append(rect(x, 380, 70, 520 + step * 0.2, '#2b2f36', rx=6) + rect(x + 90, 380, 70, 520 - step * 0.2, '#262a31', rx=6)
                 + rect(x - 10, 880 + step * 0.2, 100, 30, '#111', rx=10) + rect(x + 80, 880 - step * 0.2, 100, 30, '#111', rx=10))
    g.append(f'<g transform="translate(960 1180)">' + person(0, 0, 1.0, head_only=True, top='#2f4a6b', hair='short', hair_c='#4a3022',
                                                             mouth='line', brows='worried', look=(14, 0), role='hero') + '</g>')
    g.append(rect(0, 0, W, H, 'url(#vig)'))
    return ''.join(g)


# ---------------------------------------------------------------- 7. телефоны

def s_phones():
    g = [office_bg('#2f343c', '#22252b', 0.35)]
    for r, (y, s) in enumerate([(700, 0.6), (840, 0.8), (980, 1.0)]):
        for c in range(5):
            g.append(desk(200 + c * 380 + (r % 2) * 120, y, s, monitor=False, phone=True, ring=1))
    g.append(finish(0.2))
    return ''.join(g)


def s_phone_close():
    t = T()
    up = F('lift')
    k = ease((t - 0.4) / 0.6) if up else 0
    sh = 6 * math.sin(t * 60) if not up else 0
    g = [rect(0, 0, W, H, '#14161a'), rect(260, 760, 1400, 60, '#6b5a48'),
         f'<g transform="translate({960 + sh:.1f} 640)">' + rect(-300, -60, 600, 180, '#1c1c1c', rx=40) + rect(-90, -40, 180, 70, '#0c2a1a', rx=8)
         + f'<text x="0" y="8" {FAM} font-weight="800" font-size="30" fill="#7dffb0" text-anchor="middle">ТВОЙ НОМЕР</text>'
         + ''.join(f'<circle cx="{-200 + c * 60}" cy="{70 + (c % 2) * 0}" r="16" fill="#3a3a3a"/>' for c in range(8)) + '</g>',
         f'<g transform="translate(960 {560 - 260 * k:.0f}) rotate({-20 * k:.1f})">' + rect(-320, -50, 640, 90, '#2b2b2b', rx=40) + '</g>']
    if up and t > 1.0:
        g.append(caption('«НЕ ХОДИ В Z-50…»', 960, 220, 58))
    g.append(rect(0, 0, W, H, 'url(#vig)'))
    return ''.join(g)


# ---------------------------------------------------------------- 8. директор

def s_director_door():
    return (office_bg('#2b2f36', '#202329', 0.25) + rect(760, 240, 400, 660, '#4a2e22') + rect(790, 270, 340, 600, '#5a3a2a')
            + rect(820, 160, 280, 64, '#c9a43a', rx=6) + f'<text x="960" y="206" {FONT} font-size="40" fill="#111" text-anchor="middle">ДИРЕКТОР</text>'
            + rect(1100, 560, 40, 16, '#c9a43a', rx=6) + f'<text x="960" y="980" {FONT} font-size="40" fill="#888" text-anchor="middle">Z-50</text>'
            + obhod(420, 1040, 0.85, mouth='line', brows='worried', look=(14, 0)) + finish(0.2))


def s_director():
    t = T()
    turn = F('turn')
    k = ease((t - 0.4) / 1.4) if turn else 0
    g = [rect(0, 0, W, H, '#1f2128'), rect(560, 120, 800, 560, '#f4f6ff'), '<circle cx="960" cy="400" r="700" fill="#f4f6ff" opacity="0.18"/>',
         rect(540, 100, 840, 20, '#3a3f48'), rect(540, 680, 840, 20, '#3a3f48'),
         rect(300, 760, 1320, 50, '#4a3226'), rect(330, 810, 1260, 270, '#3a281e')]
    cw = 300 * (1 - 2 * k) if k < 0.5 else 300 * (2 * k - 1)
    g.append(rect(960 - abs(cw) / 2, 380, abs(cw), 380, '#14161a', rx=40))
    if k > 0.5:
        g.append(f'<g opacity="{(k - 0.5) * 2:.2f}">' + S0.mask_disc(960, 470, 0, r=60) + '</g>')
    g.append(rect(640, 700, 300, 70, '#c9a43a', rx=6) + f'<text x="790" y="748" {FONT} font-size="30" fill="#5a3c00" text-anchor="middle">300 000</text>')
    g.append(S0.mask_disc(1170, 730, 10, r=60) + rect(1120, 790, 100, 34, '#f2f2ee', rx=4)
             + f'<text x="1170" y="814" {FONT} font-size="18" fill="#c0392b" text-anchor="middle">SUBJECT_7</text>')
    g.append(rect(0, 0, W, H, 'url(#vig)'))
    return ''.join(g)


def s_descend():
    t = T()
    return (stairwell_bg() + rect(0, 0, W, H, '#0b1020', extra='opacity="0.35"')
            + alive(E.colleague(1300, 1000, 0.6), 1) + alive(E.cleaner(1650, 1000, 0.6), 2)
            + obhod(400, 760 + 20 * math.sin(t * 3), 0.7, mouth='line', look=(14, 0), arms=((-40, -330), 10)) + finish(0.15))


def s_dawn():
    random.seed(4)
    g = [rect(0, 0, W, H, 'url(#dawn)'), rect(460, 60, 1000, 900, '#4a3f5a')]
    for r in range(9):
        for c in range(9):
            g.append(rect(500 + c * 104, 100 + r * 80, 80, 54, '#2a2540'))
    g += [rect(0, 960, W, 120, '#3a3540'), obhod(960, 1050, 0.75, mouth='line', brows='worried', look=(0, 0), arms=((-40, -330), 10)),
          rect(870, 690, 70, 46, '#c9a43a', rx=6), rect(0, 0, W, H, 'url(#vig)', extra='opacity="0.6"')]
    return ''.join(g)


def s_pocket():
    return (rect(0, 0, W, H, '#c99a7a') + rect(0, 0, W, 500, '#e2b48c')
            + obhod(960, 1500, 1.4, mouth='o', brows='worried', look=(-10, 6), arms=((-170, -430), 8))
            + S0.mask_disc(722, 860, -8, r=110) + rect(0, 0, W, H, 'url(#vig)', extra='opacity="0.7"'))


def s_quote():
    t = T()
    k1, k2 = ease((t - 0.2) / 0.5), ease((t - 1.8) / 0.5)
    return (rect(0, 0, W, H, '#0b0a0d') + rect(0, 0, W, H, 'url(#vig)')
            + f'<g {FONT} text-anchor="middle"><text x="960" y="{470 + 20 * (1 - k1):.0f}" opacity="{k1:.2f}" font-size="66" fill="#fff">'
            f'В ЭТОМ ОФИСЕ НИКТО НЕ УВОЛЬНЯЕТСЯ.</text>'
            f'<text x="960" y="{590 + 20 * (1 - k2):.0f}" opacity="{k2:.2f}" font-size="66" fill="#e8463c">ЕГО ПЕРЕВОДЯТ В ДРУГОЙ СЕКТОР.</text></g>')


SCENES = {k[2:]: v for k, v in list(globals().items()) if k.startswith('s_') and callable(v)}
