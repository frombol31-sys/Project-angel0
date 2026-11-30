"""Сцены ролика «10 правил, если отключили всё сразу». Все функции читают gen.NOW / gen.FLAGS."""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BLIND = os.path.join(os.path.dirname(os.path.dirname(HERE)), 'blind')
sys.path.insert(0, BLIND)
sys.path.insert(0, os.path.join(BLIND, 'video'))
import gen  # noqa: E402
from gen import FONT, FAM, W, H, rect, person, hero, building, stairwell_bg, finish, shade  # noqa: E402


def T():
    return gen.NOW


def F(k, d=None):
    return gen.FLAGS.get(k, d)


def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


# ---------------------------------------------------------------- персонажи

def zina(x, y, s=1, **kw):
    b = dict(top='#6b4f7a', pants='#3d3a46', skin='#efc7a4', hair='bun', hair_c='#d6d6d0', eyes='see', mouth='line',
             brows=None, extras=('buttons', 'glasses'), role='zina')
    b.update(kw)
    return person(x, y, s, **b)


def semyon(x, y, s=1, **kw):
    b = dict(top='#4a5a3a', pants='#2b2f36', skin='#d9a07a', hair='cap', hair_c='#3a3a3a', eyes='see', mouth='smirk',
             extras=('zip', 'mustache'), role='semyon')
    b.update(kw)
    return person(x, y, s, **b)


def lisa(x, y, s=0.85, **kw):
    b = dict(top='#d14d72', pants='#2f3b52', skin='#efc7a4', hair='pony', hair_c='#5a3a22', eyes='see', mouth='o',
             brows='worried', extras=('zip',), role='lisa')
    b.update(kw)
    return person(x, y, s, **b)


def kid(x, y, s=0.62, **kw):
    b = dict(top='#3d7cc0', pants='#2b2f36', hair='beanie', hair_c='#c0392b', eyes='see', mouth='o', extras=('zip',),
             role='kid')
    b.update(kw)
    return person(x, y, s, **b)


def hero2(x, y, s=1, **kw):
    b = dict(top='#4f6b45', extras=('zip',))
    b.update(kw)
    return hero(x, y, s, **b)


def neighbor(x, y, s, i, **kw):
    random.seed(100 + i)
    hair, hc = random.choice(gen.HAIRS)
    b = dict(top=random.choice(gen.TOPS), pants=random.choice(['#2e3440', '#3d3a36', '#4a3f35']), skin=random.choice(gen.SKINS),
             hair=hair, hair_c=hc, eyes='see', mouth=random.choice(['line', 'o', 'sad']), brows='worried', arms=(10, -10))
    b.update(kw)
    return person(x, y, s, **b)


# ---------------------------------------------------------------- фоны

def flat_bg(wall='#5d5a4c', stripe='#55523f', floor='#3e2f22'):
    return rect(0, 0, W, H, wall) + ''.join(rect(i, 0, 26, 900, stripe) for i in range(0, W, 90)) + rect(0, 900, W, 180, floor)


def kitchen_bg(dark=0.0):
    g = [rect(0, 0, W, H, '#b8b29e'), ''.join(rect(x, y, 78, 58, '#cdc7b4') for x in range(0, W, 80) for y in range(300, 640, 60)),
         rect(0, 640, W, 440, '#6b5a48'), rect(0, 620, W, 30, '#8a7a66'), rect(0, 900, W, 180, '#4a3f35')]
    g.append(''.join(rect(60 + i * 330, 660, 300, 220, '#7a6a58', rx=8) + rect(190 + i * 330, 700, 40, 10, '#c9b48a', rx=4) for i in range(6)))
    if dark:
        g.append(rect(0, 0, W, H, '#05060a', extra=f'opacity="{dark}"'))
    return ''.join(g)


def fridge(x, y, open_=False, light=True):
    g = [rect(x, y, 300, 620, '#e9e6de', rx=18), rect(x, y + 200, 300, 8, '#c9c5bb')]
    if open_:
        g.append(rect(x + 12, y + 12, 276, 596, '#f7f3d9' if light else '#55606a', rx=10))
        for k in range(3):
            g.append(rect(x + 20, y + 230 + k * 120, 260, 8, '#b9c2c8'))
        items = [('#c0392b', 60, 50), ('#f2ead8', 50, 80), ('#e2c35c', 70, 40), ('#3f8a5a', 40, 60), ('#d98c6a', 80, 46)]
        for k, (c, w_, h_) in enumerate(items):
            g.append(rect(x + 30 + (k % 3) * 85, y + 230 + (k // 3) * 120 - h_, w_, h_, c, rx=6))
        if light:
            g.append(f'<circle cx="{x + 150}" cy="{y + 100}" r="260" fill="url(#glow)" opacity="0.6"/>')
        g.append(f'<polygon points="{x + 300},{y} {x + 430},{y + 40} {x + 430},{y + 580} {x + 300},{y + 620}" fill="#d9d5cb"/>')
    else:
        g.append(rect(x + 250, y + 60, 14, 100, '#9a968c', rx=6) + rect(x + 250, y + 260, 14, 120, '#9a968c', rx=6))
    return ''.join(g)


def window_night(x, y, w, h, city_lit=True):
    random.seed(3)
    g = [rect(x - 16, y - 16, w + 32, h + 32, '#cfc9b9'), rect(x, y, w, h, '#0b1226')]
    g.append(f'<clipPath id="wn{x}"><rect x="{x}" y="{y}" width="{w}" height="{h}"/></clipPath><g clip-path="url(#wn{x})">')
    # дальний город за рекой светится
    bx = x
    while bx < x + w:
        bw = random.randint(30, 70)
        bh = random.randint(40, 140)
        g.append(rect(bx, y + h * 0.55 - bh, bw, bh, '#2a3352'))
        if city_lit:
            for k in range(int(bh // 22)):
                if random.random() < 0.7:
                    g.append(rect(bx + 6, y + h * 0.55 - bh + 6 + k * 22, bw - 12, 8, '#f2c46d'))
        bx += bw + 4
    g.append(rect(x, y + h * 0.55, w, 30, '#1d2c4a'))  # река
    g.append(f'<ellipse cx="{x + w / 2}" cy="{y + h * 0.5}" rx="{w * 0.6}" ry="60" fill="url(#glow)" opacity="0.35"/>')
    # ближний район — чёрный
    bx = x - 20
    while bx < x + w:
        bw = random.randint(80, 160)
        bh = random.randint(120, 260)
        g.append(rect(bx, y + h - bh, bw, bh, '#05070c'))
        bx += bw + 8
    g.append('</g>')
    g.append(rect(x + w / 2 - 8, y, 16, h, '#cfc9b9') + rect(x, y + h * 0.42, w, 14, '#cfc9b9'))
    return ''.join(g)


def caption(text, x=960, y=170, size=64):
    w = int(len(text) * size * 0.68 + 90)
    return (f'<g filter="url(#shadow)"><rect x="{x - w / 2:.0f}" y="{y - size}" width="{w}" height="{size * 1.5:.0f}" rx="16" '
            f'fill="#111" stroke="#e9b43a" stroke-width="5"/>'
            f'<polygon points="{x - 20},{y + size * 0.5:.0f} {x + 20},{y + size * 0.5:.0f} {x},{y + size * 0.5 + 26:.0f}" fill="#e9b43a"/>'
            f'<text x="{x}" y="{y + size * 0.22:.0f}" {FONT} font-size="{size}" fill="#fff" text-anchor="middle">{text}</text></g>')


def big_text(lines, y0=420, size=96, color='#fff'):
    return ''.join(f'<text x="960" y="{y0 + i * size * 1.2:.0f}" {FONT} font-size="{size}" fill="{color}" text-anchor="middle" '
                   f'filter="url(#shadow)">{ln}</text>' for i, ln in enumerate(lines))


# ---------------------------------------------------------------- вступление

def s_phone():
    t = T()
    jx = 8 * math.sin(t * 70) if t < 1.2 or (2.2 < t < 3.0) else 0
    six = F('six') and t > 0.6
    g = [rect(0, 0, W, H, '#05060a'), '<circle cx="1150" cy="520" r="700" fill="#7fb0ff" opacity="0.07"/>',
         rect(0, 760, W, 320, '#0b0c12'), rect(200, 640, 1100, 140, '#14161e', rx=30), rect(240, 600, 300, 90, '#1d2030', rx=40),
         f'<g transform="translate({1250 + jx:.1f} 560) rotate(-6) scale(1.25)">',
         rect(-190, -380, 380, 760, '#0d0f14', rx=46), rect(-172, -362, 344, 724, '#16233d', rx=36),
         f'<circle cx="0" cy="-60" r="340" fill="#4a78c8" opacity="0.25"/>',
         f'<text x="0" y="-180" {FAM} font-weight="300" font-size="120" fill="#e8eefc" text-anchor="middle">{"06:00" if six else "05:59"}</text>',
         f'<text x="0" y="-120" {FAM} font-weight="600" font-size="26" fill="#9fb1d6" text-anchor="middle">ноябрь</text>',
         rect(-150, -40, 300, 150, '#e8eefc', rx=22, extra='opacity="0.92"'),
         f'<text x="-125" y="0" {FAM} font-weight="700" font-size="24" fill="#33415f">Неизвестный номер</text>',
         f'<text x="-125" y="50" {FONT} font-size="30" fill="#111">Ваш адрес</text>',
         f'<text x="-125" y="88" {FONT} font-size="30" fill="#111">исключён.</text>',
         '</g>']
    if t > 0.5:
        g.append(caption('ВАШ АДРЕС ИСКЛЮЧЁН', 560, 470, 60))
    g.append(rect(0, 0, W, H, 'url(#vig)'))
    return ''.join(g)


def s_clock():
    t = T()
    six = t > 0.5
    off = t > 1.1
    k = 0.15 if off else 1
    g = [rect(0, 0, W, H, '#050505'),
         rect(560, 330, 800, 420, '#111', rx=30),
         f'<text x="960" y="640" {FAM} font-weight="800" font-size="260" fill="#ff4a3a" opacity="{k}" text-anchor="middle">'
         f'{"06:00" if six else "05:59"}</text>']
    if not off:
        g.append('<circle cx="960" cy="540" r="520" fill="#ff4a3a" opacity="0.08"/>')
    return ''.join(g)


def s_fridge():
    t = T()
    dead = F('die') and t > 0.7
    flick = F('die') and 0.4 < t < 0.7 and int(t * 30) % 2
    g = [kitchen_bg(0.55 if dead else 0.25), fridge(1050, 280, open_=True, light=not (dead or flick)),
         hero2(700, 1000, 0.85, mouth='o' if dead else 'line', brows='worried', look=(14, 0))]
    if dead:
        g.append(rect(0, 0, W, H, '#000', extra='opacity="0.25"'))
    g.append(finish(0.1))
    return ''.join(g)


def s_tap():
    t = T()
    phase = t / max(0.1, F('dur', 3))
    g = [rect(0, 0, W, H, '#b8b29e'), ''.join(rect(x, y, 118, 88, '#cdc7b4') for x in range(0, W, 120) for y in range(0, 700, 90)),
         rect(300, 640, 1320, 440, '#8b8f96', rx=20), rect(420, 680, 1080, 300, '#5d6168', rx=40),
         rect(900, 220, 120, 60, '#a9b0b8', rx=10), rect(940, 270, 40, 170, '#a9b0b8', rx=12), rect(860, 420, 200, 60, '#a9b0b8', rx=14),
         rect(940, 470, 40, 40, '#8b9198', rx=8)]
    if F('flow'):
        if phase < 0.45:
            w = 26 * (1 - phase / 0.45) + 4
            g.append(rect(960 - w / 2, 510, w, 330, '#9fd3ff', extra='opacity="0.85"'))
        elif phase < 0.8:
            for k in range(4):
                yy = 510 + ((t * 600 + k * 90) % 330)
                g.append(f'<ellipse cx="960" cy="{yy:.0f}" rx="7" ry="11" fill="#9fd3ff"/>')
        else:
            if (t % 1.4) < 0.15:
                g.append('<ellipse cx="960" cy="522" rx="7" ry="11" fill="#9fd3ff"/>')
    if F('cough'):
        if (t % 0.9) < 0.3:
            g.append('<g fill="#e0e6ea" opacity="0.8"><circle cx="930" cy="530" r="10"/><circle cx="985" cy="545" r="8"/><circle cx="960" cy="560" r="12"/></g>')
    g.append(rect(0, 0, W, H, '#0b0d12', extra='opacity="0.35"') + rect(0, 0, W, H, 'url(#vig)'))
    return ''.join(g)


def s_stove():
    t = T()
    spark = (t % 0.8) < 0.08
    g = [rect(0, 0, W, H, '#2a2826'), rect(260, 300, 1400, 780, '#d9d6cf', rx=20), rect(260, 300, 1400, 40, '#bfbbb2')]
    for cx, cy in ((660, 620), (1260, 620)):
        g.append(f'<circle cx="{cx}" cy="{cy}" r="190" fill="#3a3a3a"/><circle cx="{cx}" cy="{cy}" r="120" fill="#555"/>'
                 f'<circle cx="{cx}" cy="{cy}" r="70" fill="#2b2b2b"/>')
    for k in range(4):
        g.append(f'<circle cx="{560 + k * 270}" cy="960" r="44" fill="#2b2b2b"/>' + rect(552 + k * 270, 920, 16, 50, '#888', rx=6))
    if spark:
        g.append('<g stroke="#fff4a0" stroke-width="6"><path d="M640,560 l-20,-40 M660,555 l0,-50 M680,560 l22,-40"/></g>'
                 '<circle cx="660" cy="560" r="60" fill="#fff4a0" opacity="0.4"/>')
    g.append(rect(0, 0, W, H, '#05060a', extra='opacity="0.35"') + rect(0, 0, W, H, 'url(#vig)'))
    return ''.join(g)


def s_window():
    return (flat_bg('#2a2924', '#25241f', '#16120e') + window_night(420, 140, 1080, 720)
            + hero2(240, 1150, 0.95, mouth='o', brows='worried', look=(16, -4)) + rect(0, 0, W, H, 'url(#vig)'))


def s_door_bang():
    t = T()
    g = [stairwell_bg(), rect(0, 0, W, H, '#200008', extra='opacity="0.55"'),
         lisa(960, 1180, 1.25, mouth='open', brows='worried', arms=((-40, -620), (40, -640)), extras=('zip', 'tears')),
         rect(0, 0, W, H, 'url(#vig)')]
    if (t % 0.5) < 0.12:
        g.append(rect(0, 0, W, H, '#fff', extra='opacity="0.08"'))
    return ''.join(g)


# ---------------------------------------------------------------- правила 1–2

def s_neighbors():
    return (stairwell_bg() + rect(1330, 330, 340, 560, '#4a3a2e') + rect(1350, 350, 300, 540, '#15110e')
            + neighbor(1500, 900, 0.78, 1, mouth='o') + neighbor(380, 1000, 0.8, 2, arms=(10, 40))
            + hero2(860, 1000, 0.82, mouth='open', look=(14, 0), arms=(8, -60)) + finish(0.15))


def s_zina_bath():
    g = [rect(0, 0, W, H, '#cfe0e3'), ''.join(rect(x, y, 98, 98, '#bcd3d7') for x in range(0, W, 100) for y in range(0, 900, 100)),
         rect(0, 880, W, 200, '#8a8f96'),
         rect(200, 560, 980, 360, '#f2f2ee', rx=60), rect(250, 600, 880, 120, '#7fb8e0', rx=30),
         '<ellipse cx="690" cy="620" rx="420" ry="26" fill="#a9d4f0"/>',
         rect(1080, 420, 30, 160, '#a9b0b8', rx=10)]
    for k, (x, c, h) in enumerate([(1250, '#a9b0b8', 110), (1370, '#c0392b', 90), (1480, '#a9b0b8', 130), (1600, '#e2c35c', 100),
                                    (1700, '#9fd3ff', 150)]):
        g.append(rect(x, 880 - h, 90, h, c, rx=10) + rect(x + 8, 880 - h + 10, 74, 14, '#7fb8e0', rx=6))
    g.append(zina(1180, 1000, 0.85, look=(-10, 0), arms=(8, (-200, -360))))
    g.append(finish(0.12))
    return ''.join(g)


def s_fridge_hourly():
    t = T()
    op = (t % 1.6) < 0.9
    return (kitchen_bg(0.3) + fridge(1050, 280, open_=op, light=False)
            + f'<g transform="translate(300 220)"><circle r="110" fill="#f2ead8"/><circle r="96" fill="#fff"/>'
            f'<path d="M0,0 L0,-70 M0,0 L{60 * math.sin(t * 2):.0f},{-60 * math.cos(t * 2):.0f}" stroke="#222" stroke-width="8"/></g>'
            + hero2(760, 1000, 0.85, mouth='line', brows=None, look=(14, 0), arms=(10, -60)) + finish(0.15))


def s_spoiled():
    t = T()
    g = [kitchen_bg(0.35), rect(560, 560, 800, 30, '#8a7a66'),
         f'<ellipse cx="960" cy="560" rx="200" ry="40" fill="#e8e6e0"/>', '<ellipse cx="960" cy="530" rx="150" ry="70" fill="#d9a98a"/>']
    for k in range(4):
        off = (t * 60 + k * 30) % 120
        g.append(f'<path d="M{880 + k * 50},{460 - off} q20,-20 0,-40 q-20,-20 0,-40" stroke="#7fae3a" stroke-width="8" fill="none" '
                 f'opacity="{1 - off / 120:.2f}"/>')
    g.append(hero2(1450, 1000, 0.85, mouth='sad', brows='worried', look=(-14, 0), arms=(8, (0, -500))))
    g.append(finish(0.15))
    return ''.join(g)


def s_balcony():
    t = T()
    g = [rect(0, 0, W, H, '#a9b4c2'), building(-40, 760, 700, 520, '#c2b9a6', lit=0), building(1300, 760, 700, 560, '#b8b2a2', lit=0),
         rect(0, 700, W, 380, '#9aa0a8'), rect(0, 640, W, 70, '#d9d6cf'), ''.join(rect(x, 640, 14, 300, '#8a8f96') for x in range(0, W, 120))]
    for k, (x, c) in enumerate([(500, '#c0392b'), (640, '#f2ead8'), (780, '#3f8a5a')]):
        g.append(rect(x, 560, 120, 90, c, rx=10))
    for k in range(30):
        random.seed(k)
        x = random.uniform(0, W)
        y = (random.uniform(0, H) + t * 80) % H
        g.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="4" fill="#fff" opacity="0.8"/>')
    g.append(zina(1250, 1060, 0.85, arms=(8, (-260, -420)), look=(-12, 0)))
    g.append(f'<text x="1600" y="200" {FONT} font-size="70" fill="#fff" filter="url(#shadow)">+2°</text>')
    g.append(finish(0.1))
    return ''.join(g)


# ---------------------------------------------------------------- правило 3

def generator(x, y, t):
    g = [rect(x, y - 180, 300, 180, '#d9a32b', rx=16), rect(x + 20, y - 160, 260, 90, '#3a3a3a', rx=10),
         '<g>' + ''.join(rect(x + 30 + k * 40, y - 150, 24, 70, '#555', rx=6) for k in range(6)) + '</g>',
         f'<circle cx="{x + 60}" cy="{y}" r="22" fill="#222"/><circle cx="{x + 240}" cy="{y}" r="22" fill="#222"/>',
         rect(x + 280, y - 120, 60, 24, '#555', rx=8)]
    for k in range(6):
        d = (k * 40 + t * 90) % 240
        g.append(f'<circle cx="{x + 350 + d * 0.6:.0f}" cy="{y - 120 - d * 0.7:.0f}" r="{18 + d * 0.15:.0f}" fill="#8b8b8b" '
                 f'opacity="{0.7 * (1 - d / 240):.2f}"/>')
    shake = 2 * math.sin(t * 50)
    return f'<g transform="translate(0 {shake:.1f})">' + ''.join(g) + '</g>'


def s_garage():
    t = T()
    return (rect(0, 0, W, H, '#3a3a40') + rect(0, 820, W, 260, '#2a2a2e') + rect(0, 0, W, 40, '#2a2a2e')
            + '<circle cx="960" cy="80" r="300" fill="url(#glow)" opacity="0.7"/><circle cx="960" cy="80" r="22" fill="#fff4c9"/>'
            + '<path d="M1060,700 C1100,400 1300,300 1300,0" stroke="#111" stroke-width="10" fill="none"/>'
            + generator(800, 860, t) + semyon(500, 1000, 0.9, mouth='smile', look=(14, 0), arms=(8, -40))
            + finish(0.15))


def s_mangal():
    t = T()
    g = [kitchen_bg(0.55), rect(700, 760, 520, 60, '#2b2b2b'), rect(720, 820, 20, 120, '#2b2b2b'), rect(1180, 820, 20, 120, '#2b2b2b')]
    for k in range(9):
        fl = 0.6 + 0.4 * math.sin(t * 9 + k)
        g.append(f'<circle cx="{740 + k * 55}" cy="755" r="22" fill="#ff7a2a" opacity="{fl:.2f}"/>')
    g.append('<circle cx="960" cy="750" r="320" fill="#ff7a2a" opacity="0.18"/>')
    for k in range(5):
        d = (k * 60 + t * 50) % 300
        g.append(f'<circle cx="{900 + 30 * math.sin(t + k):.0f}" cy="{700 - d:.0f}" r="{30 + d * 0.2:.0f}" fill="#777" opacity="{0.35 * (1 - d / 300):.2f}"/>')
    g.append(neighbor(450, 1000, 0.8, 4, mouth='smile', arms=(10, -50)) + neighbor(1450, 1000, 0.8, 5, mouth='smile', arms=(50, -10)))
    g.append(finish(0.2))
    return ''.join(g)


def s_rescue():
    t = T()
    awake = F('awake') and t > 1.2
    boy = kid(760, 1000, 0.7, eyes='see' if awake else 'closed', mouth='o' if awake else 'line', arms=(10, -10))
    return (stairwell_bg() + rect(0, 0, W, H, '#0b1020', extra='opacity="0.45"') + boy
            + zina(1100, 1000, 0.82, arms=(8, (-300, -330)), look=(-14, 2), brows='worried')
            + lisa(1450, 1000, 0.8, extras=('zip', 'tears'), arms=((-40, -470), (40, -470)))
            + hero2(420, 1000, 0.82, mouth='line', brows='worried', look=(14, 0)) + finish(0.15))


def s_co_card():
    t = T()
    k = ease(t / 0.3)
    g = [rect(0, 0, W, H, '#0d0d10'), '<circle cx="960" cy="440" r="420" fill="#e8463c" opacity="0.08"/>',
         f'<g transform="translate(960 380) scale({0.6 + 0.4 * k:.2f})" opacity="{k:.2f}">'
         '<circle r="150" fill="#1d1d22" stroke="#e8463c" stroke-width="14"/>'
         + ''.join(f'<circle cx="{-60 + i * 60}" cy="{-10 + 20 * math.sin(t * 3 + i)}" r="{40 - i * 4}" fill="#555" opacity="0.8"/>' for i in range(3))
         + '<path d="M-110,-110 L110,110" stroke="#e8463c" stroke-width="18"/></g>']
    if t > 0.4:
        g.append(big_text(['УГАРНЫЙ ГАЗ'], 680, 96, '#fff'))
    if t > 0.9:
        g.append(big_text(['НЕТ ЦВЕТА • НЕТ ЗАПАХА'], 800, 56, '#e9a23b'))
    g.append(rect(0, 0, W, H, 'url(#vig)'))
    return ''.join(g)


# ---------------------------------------------------------------- правила 4–5

def thermometer(x, y, val):
    return (rect(x - 30, y, 60, 360, '#f2f2ee', rx=30) + f'<circle cx="{x}" cy="{y + 380}" r="56" fill="#f2f2ee"/>'
            + f'<circle cx="{x}" cy="{y + 380}" r="40" fill="#3d7cc0"/>' + rect(x - 12, y + 360 - val * 12, 24, val * 12 + 30, '#3d7cc0', rx=10)
            + f'<text x="{x + 80}" y="{y + 120}" {FONT} font-size="90" fill="#fff" filter="url(#shadow)">+{val}°</text>')


def s_cold_room():
    t = T()
    g = [flat_bg('#4a4a52', '#43434a', '#2a2620'), thermometer(1450, 220, 12)]
    for k, x in enumerate((300, 520, 1150, 1700)):
        fl = 0.8 + 0.2 * math.sin(t * 11 + k)
        g.append(rect(x - 12, 820, 24, 80, '#f2ead8') + f'<ellipse cx="{x}" cy="805" rx="12" ry="22" fill="#ffb341" opacity="{fl:.2f}"/>'
                 + f'<circle cx="{x}" cy="800" r="70" fill="url(#glow)" opacity="{0.6 * fl:.2f}"/>')
    shiver = 4 * math.sin(t * 40)
    g.append(f'<g transform="translate({shiver:.1f} 0)">' + hero2(860, 1000, 0.85, mouth='line', brows='worried', arms=((-40, -360), (40, -360)), look=(12, 0)) + '</g>')
    for k in range(3):
        d = (t * 40 + k * 30) % 90
        g.append(f'<circle cx="{900 + k * 14}" cy="{470 - d:.0f}" r="{10 + d * 0.1:.0f}" fill="#fff" opacity="{0.5 * (1 - d / 90):.2f}"/>')
    g.append(finish(0.25, '#0a1830'))
    return ''.join(g)


def s_fort():
    t = T()
    g = [flat_bg('#4f4a5a', '#48434f', '#2a2620'),
         rect(1300, 140, 420, 460, '#7a4f8a'), rect(1320, 160, 380, 420, '#8a5f9a'),  # окно, завешанное одеялом
         rect(500, 880, 920, 40, '#6b3a33', rx=10),
         '<polygon points="420,900 960,330 1500,900" fill="#c97a4f"/>', '<polygon points="560,900 960,430 1360,900" fill="#8a4f3a"/>',
         '<polygon points="420,900 960,330 700,900" fill="#d98c5a" opacity="0.8"/>',
         '<circle cx="960" cy="700" r="300" fill="url(#glow)" opacity="0.55"/>']
    g.append('<polygon points="640,900 960,560 1280,900" fill="#3a2018"/>')
    g.append(person(850, 760 + 535 * 0.55, 0.55, head_only=True, hair='short', hair_c='#4a3022', mouth='smile', role='hero'))
    g.append(person(965, 740 + 535 * 0.5, 0.5, head_only=True, hair='pony', hair_c='#5a3a22', mouth='smile', skin='#efc7a4', role='lisa'))
    g.append(person(1075, 780 + 535 * 0.45, 0.45, head_only=True, hair='beanie', hair_c='#c0392b', mouth='o', role='kid'))
    g.append(rect(600, 860, 720, 60, '#e2c35c', rx=20))
    g.append(finish(0.2))
    return ''.join(g)


def s_battery():
    t = T()
    pct = max(0, int(20 - t / max(0.1, F('dur', 4)) * 22))
    col = '#3fbf6a' if pct > 15 else ('#e9a23b' if pct > 5 else '#e8463c')
    g = [rect(0, 0, W, H, '#0d0f14'), '<circle cx="960" cy="540" r="500" fill="#4a78c8" opacity="0.08"/>',
         rect(760, 160, 400, 780, '#16233d' if pct else '#05060a', rx=44, extra='stroke="#2b2f3a" stroke-width="16"')]
    if pct:
        g.append(rect(860, 420, 200, 100, 'none', rx=14, extra='stroke="#e8eefc" stroke-width="10"') + rect(1060, 450, 16, 40, '#e8eefc', rx=4)
                 + rect(872, 432, 176 * pct / 100 + 6, 76, col, rx=8)
                 + f'<text x="960" y="640" {FONT} font-size="90" fill="{col}" text-anchor="middle">{pct}%</text>')
    g.append(rect(0, 0, W, H, 'url(#vig)'))
    return ''.join(g)


def radio(x, y, t, s=1.0):
    g = [f'<g transform="translate({x} {y}) scale({s})">', rect(-200, -130, 400, 230, '#7a4b2a', rx=24), '<circle cx="-90" cy="-15" r="75" fill="#3b2a20"/>',
         ''.join(f'<circle cx="{-90 + dx}" cy="{-15 + dy}" r="7" fill="#2a1d16"/>' for dx in (-30, 0, 30) for dy in (-30, 0, 30)),
         rect(20, -80, 150, 40, '#e9c46a', rx=6), f'<rect x="{40 + 50 * math.sin(t):.0f}" y="-84" width="6" height="48" fill="#c0392b"/>',
         '<circle cx="60" cy="40" r="22" fill="#2b2b2b"/><circle cx="130" cy="40" r="22" fill="#2b2b2b"/>',
         '<path d="M150,-130 L230,-300" stroke="#2b2b2b" stroke-width="8"/>']
    for k in range(3):
        r = 60 + k * 45 + (t * 60 % 45)
        g.append(f'<path d="M{200 + r * 0.2:.0f},{-60 - r:.0f} a{r:.0f},{r:.0f} 0 0 1 {r * 0.8:.0f},{r * 0.9:.0f}" stroke="#fff" stroke-width="6" '
                 f'fill="none" opacity="{0.5 - k * 0.14:.2f}"/>')
    g.append('</g>')
    return ''.join(g)


def s_radio():
    t = T()
    return (flat_bg('#4f4a5a', '#48434f', '#2a2620') + rect(400, 720, 1100, 40, '#6b4a30') + rect(440, 760, 30, 220, '#5a3c26')
            + rect(1430, 760, 30, 220, '#5a3c26') + radio(960, 600, t, 0.9)
            + lisa(560, 1000, 0.8, mouth='smile', brows='up', look=(14, 0), arms=(8, (300, -380)))
            + hero2(1400, 1000, 0.82, mouth='o', brows='up', look=(-14, 0)) + finish(0.2))


# ---------------------------------------------------------------- правила 6–7

def s_hidden_water():
    t = T()
    g = [rect(0, 0, W, H, '#cfe0e3'), ''.join(rect(x, y, 98, 98, '#bcd3d7') for x in range(0, W, 100) for y in range(0, 900, 100)),
         rect(0, 880, W, 200, '#8a8f96'),
         # унитаз с бачком
         rect(260, 360, 280, 200, '#f2f2ee', rx=20), rect(300, 560, 200, 60, '#e6e6e0'), '<ellipse cx="400" cy="700" rx="170" ry="110" fill="#f2f2ee"/>',
         rect(330, 780, 140, 100, '#e6e6e0'),
         # бойлер
         rect(1250, 160, 300, 480, '#f2f2ee', rx=60), '<circle cx="1400" cy="300" r="40" fill="#cfd6db"/>',
         rect(1390, 640, 20, 80, '#a9b0b8'), rect(1340, 790, 120, 100, '#3d7cc0', rx=10)]
    drop_y = 720 + (t * 300 % 70)
    g.append(f'<ellipse cx="1400" cy="{drop_y:.0f}" rx="8" ry="12" fill="#9fd3ff"/>')
    for x, y, txt in [(400, 320, 'БАЧОК'), (1400, 130, 'БОЙЛЕР 50–80 Л')]:
        g.append(f'<g filter="url(#shadow)"><rect x="{x - len(txt) * 22}" y="{y - 50}" width="{len(txt) * 44}" height="70" rx="12" fill="#e8463c"/>'
                 f'<text x="{x}" y="{y}" {FONT} font-size="42" fill="#fff" text-anchor="middle">{txt}</text></g>')
    g.append(hero2(860, 1000, 0.82, mouth='o', brows='up', look=(10, -4)))
    g.append(finish(0.1))
    return ''.join(g)


def s_campfire():
    t = T()
    g = [rect(0, 0, W, H, '#7f8a96'), building(-40, 700, 900, 520, '#a7a597', lit=0), building(1000, 700, 960, 560, '#b8b2a2', lit=0),
         rect(0, 700, W, 380, '#6e6e70')]
    for k in range(7):
        fl = math.sin(t * 12 + k)
        g.append(f'<path d="M{900 + k * 18},880 q{-20 + 8 * fl:.0f},-{80 + 20 * fl:.0f} {10},-{140 + 30 * fl:.0f} q20,60 10,140 z" fill="{["#ff7a2a", "#ffb341", "#ff9a2a"][k % 3]}"/>')
    g.append('<circle cx="960" cy="830" r="260" fill="#ff7a2a" opacity="0.2"/>')
    g.append(rect(860, 640, 200, 110, '#4a4a4e', rx=12) + rect(850, 630, 220, 20, '#5a5a5e', rx=8))
    for k in range(4):
        d = (t * 70 + k * 40) % 160
        g.append(f'<circle cx="{940 + k * 14 + 10 * math.sin(t + k):.0f}" cy="{620 - d:.0f}" r="{14 + d * 0.15:.0f}" fill="#fff" opacity="{0.5 * (1 - d / 160):.2f}"/>')
    g.append(zina(560, 1000, 0.85, arms=(8, (280, -300)), look=(14, 2)))
    g.append(hero2(1360, 1000, 0.85, mouth='line', look=(-14, 0)))
    g.append(finish(0.12))
    return ''.join(g)


def s_sick():
    return (flat_bg('#5d5a4c', '#55523f', '#3e2f22') + rect(300, 640, 1300, 260, '#5a3c26', rx=20) + rect(340, 560, 400, 140, '#efe9dc', rx=50)
            + person(520, 560 + 535 * 1.0, 1.0, head_only=True, eyes='closed', mouth='sad', brows='worried', extras=('sweat',), skin='#d8c08a')
            + rect(600, 620, 1000, 200, '#7a8a9a', rx=30)
            + zina(1500, 1000, 0.85, mouth='line', brows='worried', look=(-14, 0))
            + '<text x="1180" y="360" ' + FONT + ' font-size="90" fill="#e8463c" filter="url(#shadow)">39°</text>' + finish(0.2))


def s_hygiene_card():
    t = T()
    items = [('🧴', 'ПАКЕТ В УНИТАЗ'), ('🪣', 'НАПОЛНИТЕЛЬ'), ('🧼', 'МЫТЬ РУКИ')]
    g = [rect(0, 0, W, H, '#14181a')]
    for i, (_, txt) in enumerate(items):
        k = ease((t - 0.2 - i * 0.35) / 0.3)
        if k <= 0:
            continue
        x = 400 + i * 560
        g.append(f'<g transform="translate({x} 540) scale({0.7 + 0.3 * k:.2f})" opacity="{k:.2f}">'
                 f'<circle r="170" fill="#1f2a2e" stroke="#7dffb0" stroke-width="10"/>'
                 f'<text y="40" {FONT} font-size="130" fill="#7dffb0" text-anchor="middle">{i + 1}</text>'
                 f'<text y="260" {FONT} font-size="44" fill="#fff" text-anchor="middle">{txt}</text></g>')
    g.append(rect(0, 0, W, H, 'url(#vig)'))
    return ''.join(g)


# ---------------------------------------------------------------- правила 8–9

def s_shop():
    g = [rect(0, 0, W, H, '#7f8a96'), building(-40, 700, 1000, 560, '#b8b2a2', lit=0), rect(0, 700, W, 380, '#6e6e70'),
         rect(900, 620, 600, 40, '#6b4a30'), rect(920, 660, 24, 280, '#5a3c26'), rect(1460, 660, 24, 280, '#5a3c26')]
    for k in range(3):
        g.append(rect(930 + k * 100, 470, 80, 150, '#9fd3ff', rx=18, extra='opacity="0.9"') + rect(950 + k * 100, 450, 40, 30, '#3d7cc0', rx=6))
    g.append(f'<g transform="translate(1500 300) rotate(4)" filter="url(#shadow)"><rect x="-230" y="-120" width="460" height="230" rx="16" fill="#f2ead8"/>'
             f'<text x="0" y="-30" {FONT} font-size="56" fill="#c0392b" text-anchor="middle">5 Л — 3000 ₽</text>'
             f'<text x="0" y="60" {FONT} font-size="48" fill="#222" text-anchor="middle">ЗАРЯДКА — 500 ₽</text></g>')
    g.append(semyon(1340, 1000, 0.85, mouth='smirk', brows='sly', look=(-12, 0), arms=(60, -10)))
    for i, x in enumerate((250, 450, 640)):
        g.append(neighbor(x, 1000 - i * 10, 0.78 - i * 0.04, 10 + i, mouth='sad'))
    g.append(finish(0.15))
    return ''.join(g)


def s_broken_door():
    return (stairwell_bg() + rect(0, 0, W, H, '#0b1020', extra='opacity="0.5"')
            + rect(1330, 330, 340, 560, '#4a3a2e') + rect(1350, 350, 300, 540, '#0c0a08')
            + '<polygon points="1350,350 1200,420 1230,900 1350,890" fill="#6b3b2a" transform="rotate(-8 1350 620)"/>'
            + '<g stroke="#c9b48a" stroke-width="6"><path d="M1330,600 l-40,-30 M1330,640 l-50,10 M1330,680 l-40,30"/></g>'
            + '<circle cx="960" cy="72" r="160" fill="url(#glow)" opacity="0.4"/>' + finish(0.3))


def flames(x, y, t, s=1.0):
    g = []
    for k in range(8):
        fl = math.sin(t * 13 + k * 1.7)
        g.append(f'<path d="M{x + (k - 4) * 22 * s:.0f},{y} q{(-20 + 10 * fl) * s:.0f},{-(110 + 30 * fl) * s:.0f} {14 * s:.0f},{-(180 + 40 * fl) * s:.0f} '
                 f'q{24 * s:.0f},{80 * s:.0f} {10 * s:.0f},{180 * s:.0f} z" fill="{["#ff5a1a", "#ffb341", "#ff8a2a"][k % 3]}"/>')
    return ''.join(g)


def s_fire():
    t = T()
    g = [rect(0, 0, W, H, '#0b1226'), building(240, 900, 1440, 820, '#1a2440', win='#121a30', lit=0.0),
         rect(1040, 340, 200, 160, '#ff7a2a'), flames(1140, 500, t, 1.0),
         f'<circle cx="1140" cy="420" r="420" fill="#ff7a2a" opacity="{0.25 + 0.05 * math.sin(t * 9):.2f}"/>',
         rect(0, 900, W, 180, '#14161e')]
    for k in range(6):
        d = (t * 50 + k * 50) % 300
        g.append(f'<circle cx="{1140 + 20 * math.sin(t + k):.0f}" cy="{330 - d:.0f}" r="{40 + d * 0.2:.0f}" fill="#333" opacity="{0.6 * (1 - d / 300):.2f}"/>')
    for i, x in enumerate(range(200, 1700, 220)):
        arm = 70 + 30 * math.sin(t * 4 + i)
        g.append(neighbor(x, 1080, 0.55, 20 + i, arms=(arm, -arm), mouth='open'))
    g.append(finish(0.1))
    return ''.join(g)


def s_flashlight():
    t = T()
    return (rect(0, 0, W, H, '#0c0d12') + '<polygon points="760,400 0,1080 900,1080" fill="#fff4c9" opacity="0.12"/>'
            + hero2(860, 1000, 0.9, mouth='line', look=(-10, 4), extras=('zip',), arms=(8, -8))
            + rect(830, 440, 60, 28, '#e9c46a', rx=8) + '<path d="M830,450 L790,452" stroke="#222" stroke-width="6"/>'
            + rect(1280, 700, 300, 200, '#8b8f96', rx=20) + rect(1350, 560, 160, 200, '#cfe3f2', rx=20, extra='opacity="0.5"')
            + rect(1410, 640, 40, 110, '#f2ead8') + f'<ellipse cx="1430" cy="625" rx="12" ry="22" fill="#ffb341" opacity="{0.8 + 0.2 * math.sin(t * 11):.2f}"/>'
            + '<circle cx="1430" cy="640" r="160" fill="url(#glow)" opacity="0.6"/>' + rect(0, 0, W, H, 'url(#vig)'))


# ---------------------------------------------------------------- правило 10 и финал

def s_yard():
    t = T()
    g = [rect(0, 0, W, H, '#8f99a3'), building(-40, 700, 1100, 560, '#b8b2a2', lit=0), building(1100, 700, 900, 520, '#c2b9a6', lit=0),
         rect(0, 700, W, 380, '#6e6e70')]
    for k in range(7):
        fl = math.sin(t * 12 + k)
        g.append(f'<path d="M{900 + k * 18},900 q{-20 + 8 * fl:.0f},-{80 + 20 * fl:.0f} {10},-{140 + 30 * fl:.0f} q20,60 10,140 z" fill="{["#ff7a2a", "#ffb341", "#ff9a2a"][k % 3]}"/>')
    g.append(rect(860, 660, 200, 110, '#4a4a4e', rx=12))
    g.append(generator(1450, 900, t))
    g.append(rect(1500, 600, 260, 20, '#6b4a30') + ''.join(rect(1510 + k * 60, 560, 40, 70, '#222', rx=8) for k in range(4)))
    for i, x in enumerate((180, 380, 600)):
        g.append(neighbor(x, 1040, 0.8, 30 + i, mouth='smile', brows=None))
    g.append(zina(1180, 1040, 0.85, arms=(8, (-200, -500)), look=(-10, 0)))
    g.append(semyon(1800, 1040, 0.8, mouth='sad', brows='worried', look=(-12, 2)))
    g.append(finish(0.12))
    return ''.join(g)


def s_protocol():
    t = T()
    lines = ['ПРОТОКОЛ ОПТИМИЗАЦИИ РЕСУРСОВ', 'РАЙОН № 7: НЕРЕНТАБЕЛЕН', 'СТАТУС: ОТКЛЮЧЁН']
    g = [rect(0, 0, W, H, '#05080a'), rect(260, 180, 1400, 720, '#08110c', rx=20, extra='stroke="#1f4a2e" stroke-width="6"')]
    for i, ln in enumerate(lines):
        n = int(max(0, (t - 0.2 - i * 0.8) * 30))
        if n <= 0:
            continue
        txt = ln[:n]
        col = '#e8463c' if i == 1 else '#7dffb0'
        g.append(f'<text x="340" y="{360 + i * 150}" {FAM} font-weight="800" font-size="64" fill="{col}">{txt}'
                 f'{"▌" if n < len(ln) and int(t * 4) % 2 else ""}</text>')
    g.append(''.join(rect(260, y, 1400, 3, '#000', extra='opacity="0.25"') for y in range(180, 900, 8)))
    g.append(rect(0, 0, W, H, 'url(#vig)'))
    return ''.join(g)


def s_column():
    t = T()
    g = [rect(0, 0, W, H, '#0a0f1c'), building(-40, 780, 2000, 600, '#121a2a', win='#0e1420', lit=0.0)]
    g.append(rect(1500, 300, 380, 480, '#1c2438') + f'<text x="1690" y="360" {FONT} font-size="40" fill="#8a9ab8" text-anchor="middle">АДМИНИСТРАЦИЯ</text>')
    g.append(rect(0, 780, W, 300, '#141824'))
    walk = 12 * min(t, 10)
    for i in range(9):
        x = 1300 - i * 150 + walk
        y = 1020 - i * 10
        s = 0.82 - i * 0.03
        bob = -6 * s * abs(math.sin(3 * t + i))
        g.append(f'<polygon points="{x + 60 * s:.0f},{y - 420 * s:.0f} {x + 700 * s:.0f},{y - 520 * s:.0f} {x + 700 * s:.0f},{y - 300 * s:.0f}" fill="#fff4c9" opacity="0.10"/>')
        if i == 0:
            g.append(zina(x, y + bob, s, arms=(8, -100), mouth='line'))
        elif i == 1:
            g.append(lisa(x, y + bob, s * 0.9, arms=(8, -100), mouth='line', brows=None))
        elif i == 2:
            g.append(hero2(x, y + bob, s, arms=(8, -100), mouth='line'))
        else:
            g.append(neighbor(x, y + bob, s, 40 + i, arms=(8, -100), mouth='line', brows=None))
    g.append(finish(0.15))
    return ''.join(g)


def s_lights_on():
    t = T()
    random.seed(77)
    g = [rect(0, 0, W, H, '#070a14')]
    g.append(rect(120, 120, 1680, 960, '#10162a'))
    wins = [(160 + c * 150, 170 + r * 130, random.random()) for r in range(7) for c in range(11)]
    T_ = max(0.1, F('dur', 6))
    for x, y, rr in wins:
        on_t = 0.5 + rr * (T_ * 0.7)
        if t > on_t:
            g.append(rect(x, y, 90, 90, '#f2c46d'))
            g.append(f'<circle cx="{x + 45}" cy="{y + 45}" r="110" fill="url(#glow)" opacity="0.25"/>')
        else:
            g.append(rect(x, y, 90, 90, '#0a0f1c'))
    g.append(rect(0, 0, W, H, 'url(#vig)'))
    return ''.join(g)


def s_quote():
    t = T()
    k1, k2 = ease((t - 0.2) / 0.5), ease((t - 1.8) / 0.5)
    return (rect(0, 0, W, H, '#0b0a0d') + rect(0, 0, W, H, 'url(#vig)')
            + f'<g {FONT} text-anchor="middle"><text x="960" y="{470 + 20 * (1 - k1):.0f}" opacity="{k1:.2f}" font-size="70" fill="#fff">'
            f'СИСТЕМЫ ВИДЯТ ЦИФРЫ.</text>'
            f'<text x="960" y="{590 + 20 * (1 - k2):.0f}" opacity="{k2:.2f}" font-size="70" fill="#7dffb0">ВЫЖИВАЮТ ЛЮДИ.</text></g>')


def s_title():
    t = T()
    g = [rect(0, 0, W, H, '#050608'), window_night(560, 160, 800, 520) if t > 0 else '', rect(0, 0, W, H, '#000', extra='opacity="0.55"')]
    k1 = ease((t - 0.05) / 0.25)
    k2 = ease((t - 0.5) / 0.2)
    k3 = ease((t - 0.9) / 0.25)
    if k1 > 0:
        g.append(f'<g transform="translate(960 380) scale({1.4 - 0.4 * k1:.3f})" opacity="{k1:.2f}"><text {FONT} font-size="110" fill="#fff" '
                 f'text-anchor="middle" filter="url(#shadow)">10 ПРАВИЛ,</text></g>')
    if k2 > 0:
        g.append(f'<g transform="translate(960 520) scale({1.3 - 0.3 * k2:.3f})" opacity="{k2:.2f}"><text {FONT} font-size="76" fill="#fff" '
                 f'text-anchor="middle" filter="url(#shadow)">ЕСЛИ ОТКЛЮЧИЛИ ВСЁ СРАЗУ</text></g>')
    if k3 > 0:
        g.append(f'<g transform="translate(960 650) rotate(-3) scale({1.8 - 0.8 * k3:.3f})" opacity="{k3:.2f}" filter="url(#shadow)">'
                 f'<rect x="-330" y="-66" width="660" height="110" rx="14" fill="#e8463c"/>'
                 f'<text y="14" {FONT} font-size="64" fill="#fff" text-anchor="middle">ВОДУ • ГАЗ • СВЕТ</text></g>')
    g.append(rect(0, 0, W, H, 'url(#vig)'))
    return ''.join(g)


SCENES = {k[2:]: v for k, v in list(globals().items()) if k.startswith('s_') and callable(v)}
