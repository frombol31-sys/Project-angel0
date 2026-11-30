"""Сцены ролика «Правила ночного поезда» (плоский стиль). Функции читают gen.NOW / gen.FLAGS."""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TRAIN = os.path.dirname(HERE)
ART = os.path.dirname(TRAIN)
sys.path.insert(0, os.path.join(ART, 'blind'))
sys.path.insert(0, os.path.join(ART, 'blind', 'video'))
sys.path.insert(0, TRAIN)
import gen  # noqa: E402
from gen import FONT, FAM, W, H, rect, person, hero, finish, shade  # noqa: E402
import entities as E  # noqa: E402


def T():
    return gen.NOW


def F(k, d=None):
    return gen.FLAGS.get(k, d)


def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def caption(text, x=960, y=170, size=60):
    w = int(len(text) * size * 0.66 + 90)
    return (f'<g filter="url(#shadow)"><rect x="{x - w / 2:.0f}" y="{y - size}" width="{w}" height="{size * 1.5:.0f}" rx="16" '
            f'fill="#111" stroke="#e9b43a" stroke-width="5"/>'
            f'<text x="{x}" y="{y + size * 0.22:.0f}" {FONT} font-size="{size}" fill="#fff" text-anchor="middle">{text}</text></g>')


def me(x, y, s=1, **kw):
    b = dict(top='#2f4a6b', pants='#22252b', hair='short', hair_c='#4a3022', extras=('zip',), role='hero')
    b.update(kw)
    return hero(x, y, s, **b)


WALL, WALL2, BERTH, BERTH2 = '#7a5a46', '#6b4d3b', '#7a2e2e', '#652424'


# ---------------------------------------------------------------- виды за окном

def view_night(x, y, w, h):
    t = T()
    g = [rect(x, y, w, h, '#070a14')]
    for k in range(5):  # проносящиеся огни
        px = x + w - ((t * 700 + k * 260) % (w + 300))
        g.append(f'<circle cx="{px:.0f}" cy="{y + h * 0.62 + (k % 2) * 30}" r="5" fill="#f2c46d" opacity="0.8"/>')
    for k in range(4):  # столбы
        px = x + w - ((t * 900 + k * 400) % (w + 200))
        g.append(rect(px, y + h * 0.15, 10, h * 0.85, '#141a28'))
    g.append(rect(x, y + h * 0.72, w, h * 0.28, '#0c101a'))
    return ''.join(g)


def view_station(x, y, w, h, stage=0, wave=False):
    t = T()
    g = [rect(x, y, w, h, '#0b0e18'), rect(x, y + h * 0.72, w, h * 0.28, '#2a2c34'), rect(x, y + h * 0.7, w, 8, '#e2c35c', extra='opacity="0.5"'),
         rect(x + w * 0.62, y + h * 0.05, 10, h * 0.66, '#1c1e24'), f'<circle cx="{x + w * 0.63:.0f}" cy="{y + h * 0.1:.0f}" r="{h * 0.5:.0f}" fill="url(#glow)" opacity="0.5"/>',
         rect(x + w * 0.58, y + h * 0.06, 70, 26, '#cfd2d6', rx=4),
         rect(x + w * 0.08, y + h * 0.2, w * 0.3, h * 0.12, '#e8e8e2', rx=6)]  # пустая табличка
    random.seed(9)
    n = 9
    for i in range(n):
        if stage >= 3 and i == 4:
            continue
        base = y + h * (0.70 + 0.02 * stage) + random.uniform(-6, 6)
        px = x + w * (0.08 + i * 0.1) + random.uniform(-10, 10)
        sc = h / 1500 * (1 + 0.22 * stage)
        g.append(E.watcher(px, base, sc))
    if stage >= 3:
        sc = h / 520
        g.append(E.watcher(x + w * 0.5, y + h + 260 * sc, sc))
        if wave:
            ang = -150 + 25 * math.sin(t * 4)
            hx, hy = x + w * 0.5 + 68 * sc, y + h + 260 * sc - 415 * sc
            g.append(f'<g transform="translate({hx:.0f} {hy:.0f}) rotate({ang:.0f}) scale({sc:.3f})">' + rect(-19, -14, 38, 214, '#050507', rx=19) + '</g>')
        g.append(f'<ellipse cx="{x + w * 0.5:.0f}" cy="{y + h * 0.5:.0f}" rx="{w * 0.18:.0f}" ry="{h * 0.12:.0f}" fill="#e8f2ff" opacity="0.25"/>')
    return ''.join(g)


def view_dawn(x, y, w, h):
    t = T()
    g = [rect(x, y, w, h, 'url(#dawn)'), f'<circle cx="{x + w * 0.7:.0f}" cy="{y + h * 0.62:.0f}" r="{h * 0.12:.0f}" fill="#ffe2a3"/>',
         rect(x, y + h * 0.66, w, h * 0.34, '#6b7a4a')]
    for k in range(4):
        px = x + w - ((t * 300 + k * 280) % (w + 120))
        g.append(f'<polygon points="{px:.0f},{y + h * 0.66:.0f} {px + 40:.0f},{y + h * 0.4:.0f} {px + 80:.0f},{y + h * 0.66:.0f}" fill="#3a4a2a"/>')
    return ''.join(g)


def window(x, y, w, h, view='night', shade=0.0, **kw):
    g = [rect(x - 22, y - 22, w + 44, h + 44, '#4a3a2e', rx=20), rect(x - 10, y - 10, w + 20, h + 20, '#2b2520', rx=14),
         f'<clipPath id="win{x}{y}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10"/></clipPath><g clip-path="url(#win{x}{y})">']
    g.append({'night': view_night, 'dawn': view_dawn}.get(view, lambda *a: '')(x, y, w, h) if view != 'station'
             else view_station(x, y, w, h, kw.get('stage', 0), kw.get('wave', False)))
    g.append(rect(x, y, w, h * 0.5, '#fff', extra='opacity="0.04"'))
    if shade > 0:
        g.append(rect(x, y, w, h * shade, '#c9b58a') + ''.join(rect(x, y + k * 40, w, 3, '#b39f74') for k in range(int(h * shade / 40))))
        g.append(rect(x, y + h * shade - 18, w, 18, '#8a7a56'))
    g.append('</g>')
    return ''.join(g)


# ---------------------------------------------------------------- купе

def compartment(view='night', shade=0.0, lamp=True, lights=1.0, **kw):
    t = T()
    g = [rect(0, 0, W, H, WALL), rect(0, 0, W, 70, '#4a3a2e'),
         ''.join(rect(x, 70, 6, 1010, WALL2) for x in range(80, W, 160))]
    g.append(window(620, 150, 680, 430, view, shade, **kw))
    # столик и стакан в подстаканнике
    g.append(rect(700, 640, 520, 40, '#5a3c26', rx=8) + rect(940, 680, 40, 220, '#3a2a1e'))
    g.append(rect(1010, 560, 56, 84, '#cfe3f2', rx=6, extra='opacity="0.6"') + rect(1004, 600, 68, 46, '#b9975a', rx=8)
             + rect(1012, 572, 52, 30, '#9a5a2a', rx=4, extra='opacity="0.8"'))
    # полки (перспектива)
    g.append(f'<polygon points="0,700 560,650 560,780 0,900" fill="{BERTH}"/><polygon points="0,900 560,780 560,860 0,1080" fill="{BERTH2}"/>')
    g.append(f'<polygon points="1920,700 1360,650 1360,780 1920,900" fill="{BERTH}"/><polygon points="1920,900 1360,780 1360,860 1920,1080" fill="{BERTH2}"/>')
    g.append(f'<polygon points="0,260 560,300 560,360 0,340" fill="{BERTH}"/><polygon points="1920,260 1360,300 1360,360 1920,340" fill="{BERTH}"/>')
    # ночник
    if lamp:
        fl = 1 if not F('flicker') else (0 if int(t * 7) % 3 == 0 else 1)
        g.append(rect(470, 200, 70, 40, '#c9a43a', rx=10) + f'<circle cx="505" cy="240" r="{260 * lights:.0f}" fill="url(#glow)" opacity="{0.8 * fl:.2f}"/>')
    return ''.join(g)


def s_compartment():
    t = T()
    g = [compartment(F('view', 'night'), F('shade', 0.0), stage=F('stage', 0), wave=F('wave', False))]
    pose = F('pose', 'sit')
    if pose == 'sit':
        g.append(me(360, 1000, 0.82, mouth=F('mouth', 'line'), brows=F('brows', 'worried'), look=F('look', (14, 0))))
    elif pose == 'lie':
        sl = F('sleep', True)
        g.append(f'<g transform="translate(30 745) rotate(84)">' + me(0, 0, 0.66, eyes='closed' if sl else 'see', mouth='line', brows=None,
                                                                         arms=(10, -10)) + '</g>')
    if F('sister'):
        rv = ease((t - 0.5) / 2.0) if F('reveal') else 0
        g.append(E.mimic(1560, 1000, 0.8, reveal=rv) if rv > 0 or F('wide') else
                 person(1560, 1000, 0.8, top='#d98aa0', pants='#2f3b52', skin='#efc7a4', hair='pony', hair_c='#6b4a2b', eyes='see',
                        mouth='smile', brows='up', look=(-12, 0), role='sister'))
    if F('door'):
        g.append(rect(1700, 140, 220, 780, '#4a3a2e'))
    if F('dark'):
        g.append(rect(0, 0, W, H, '#000', extra=f'opacity="{F("dark"):.2f}"'))
    g.append(finish(0.15, '#0a0612'))
    return ''.join(g)


def s_doorway():
    """Вид на дверь купе изнутри: кто-то стоит на пороге."""
    t = T()
    who = F('who', 'real')
    g = [rect(0, 0, W, H, WALL), rect(560, 120, 800, 840, '#3a2c22'), rect(580, 140, 760, 800, '#22262f'),
         rect(580, 140, 760, 800, '#0c0e14', extra='opacity="0.4"')]
    g.append(f'<g transform="translate({580 + 760 * ease(t / 0.8 if F("slide") else 1):.0f} 0)">' + rect(0, 140, 760, 800, '#5a4234') + rect(60, 200, 640, 420, '#9fb4c4', extra='opacity="0.25"') + '</g>')
    if who == 'real':
        g.append(E.real_conductor(960, 1040, 1.0, smile=F('smile', False)))
    elif who == 'fake':
        g.append(E.conductor(960, 1040, 1.0, smile=F('smile', False) and t > 1.0))
    elif who == 'clown':
        g.append(E.clown(960, 1080, 1.0))
    g.append(rect(0, 0, 560, H, WALL) + rect(1360, 0, 560, H, WALL) + finish(0.15, '#0a0612'))
    return ''.join(g)


def s_phone():
    t = T()
    mode = F('mode', 'clock')
    g = [rect(0, 0, W, H, '#07080b'), '<circle cx="960" cy="540" r="520" fill="#4a78c8" opacity="0.1"/>',
         '<g transform="translate(960 560) rotate(-4)">' + rect(-220, -440, 440, 880, '#0d0f14', rx=56) + rect(-200, -420, 400, 840, '#16233d', rx=44)]
    if mode == 'clock':
        g.append(f'<text x="0" y="-180" {FAM} font-weight="300" font-size="140" fill="#e8eefc" text-anchor="middle">00:00</text>'
                 f'<text x="0" y="-100" {FAM} font-weight="700" font-size="34" fill="#e8463c" text-anchor="middle">НЕТ СЕТИ</text>')
    elif mode == 'mom':
        g.append(f'<circle cx="0" cy="-200" r="90" fill="#3a5a8a"/><text x="0" y="-170" {FONT} font-size="90" fill="#fff" text-anchor="middle">М</text>'
                 f'<text x="0" y="-40" {FONT} font-size="64" fill="#fff" text-anchor="middle">Мама</text>'
                 f'<text x="0" y="20" {FAM} font-weight="600" font-size="30" fill="#9fb1d6" text-anchor="middle">входящий вызов</text>'
                 f'<circle cx="-110" cy="280" r="48" fill="#e8463c"/><circle cx="110" cy="280" r="48" fill="#3fbf6a"/>')
    elif mode == 'number':
        g.append(f'<text x="0" y="-160" {FAM} font-weight="700" font-size="38" fill="#9fb1d6" text-anchor="middle">Мой номер</text>'
                 f'<text x="0" y="-80" {FONT} font-size="54" fill="#e8463c" text-anchor="middle">+7 ••• ••• 13 13</text>'
                 f'<text x="0" y="0" {FAM} font-weight="700" font-size="34" fill="#e8eefc" text-anchor="middle">это не твой номер</text>')
    g.append('</g>')
    if mode == 'mom' and int(t * 4) % 2:
        g.append('<g transform="translate(960 560)">' + rect(-230, -450, 460, 900, 'none', rx=60, extra='stroke="#3fbf6a" stroke-width="6" opacity="0.5"') + '</g>')
    g.append(rect(0, 0, W, H, 'url(#vig)'))
    return ''.join(g)


def s_ticket():
    t = T()
    lines = [('БИЛЕТ', 70, '#c0392b'), ('ОТПРАВЛЕНИЕ: 00:00', 44, '#222'), ('ПРИБЫТИЕ: ТВОЯ СТАНЦИЯ', 44, '#222'), ('ВРЕМЯ В ПУТИ: ОДНА НОЧЬ', 44, '#222'),
             ('ВАГОН 7 · МЕСТО 2', 36, '#555')]
    g = [rect(0, 0, W, H, '#3a2c22'), '<g transform="translate(960 540) rotate(-3)" filter="url(#shadow)">', rect(-620, -320, 1240, 640, '#f0e2c0', rx=12),
         rect(-620, -320, 1240, 60, '#c9a43a', rx=12)]
    for i, (txt, size, col) in enumerate(lines):
        k = ease((t - 0.2 - i * 0.3) / 0.3)
        g.append(f'<text x="-560" y="{-160 + i * 100}" opacity="{k:.2f}" {FONT} font-size="{size}" fill="{col}">{txt}</text>')
    g.append('</g>' + rect(0, 0, W, H, 'url(#vig)'))
    return ''.join(g)


def s_rules():
    t = T()
    g = [rect(0, 0, W, H, '#3a2c22'), '<g transform="translate(960 540) rotate(2)" filter="url(#shadow)">', rect(-520, -470, 1040, 940, '#f4ecd8', rx=6),
         f'<text x="0" y="-370" {FAM} font-style="italic" font-weight="700" font-size="60" fill="#1d2b4a" text-anchor="middle">Правила</text>']
    for i in range(10):
        k = ease((t - 0.3 - i * 0.18) / 0.3)
        g.append(f'<text x="-430" y="{-270 + i * 74}" opacity="{k:.2f}" {FAM} font-style="italic" font-size="40" fill="#1d2b4a">{i + 1}. </text>'
                 + rect(-360, -284 + i * 74, 620 + (i * 37 % 160), 6, '#1d2b4a', rx=3, extra=f'opacity="{0.5 * k:.2f}"'))
    g.append('</g>' + rect(0, 0, W, H, 'url(#vig)'))
    return ''.join(g)


# ---------------------------------------------------------------- коридор

def s_corridor():
    t = T()
    p13 = F('p13')
    dark = F('dark', 0)
    g = [rect(0, 0, W, H, '#5a4234'), '<polygon points="0,0 1920,0 1180,380 740,380" fill="#4a3a2e"/>',
         '<polygon points="0,1080 1920,1080 1180,660 740,660" fill="#6b2a2a"/>', '<polygon points="560,1080 1360,1080 1100,660 820,660" fill="#8a3a3a"/>',
         '<polygon points="0,0 740,380 740,660 0,1080" fill="#6b4d3b"/>', '<polygon points="1920,0 1180,380 1180,660 1920,1080" fill="#7a5a46"/>',
         rect(740, 380, 440, 280, '#2b2520')]
    # окна слева
    for k in range(4):
        z = 1 - k * 0.22
        x0 = 740 - 700 * z
        g.append(f'<polygon points="{x0:.0f},{380 - 300 * z:.0f} {x0 + 140 * z:.0f},{380 - 230 * z:.0f} {x0 + 140 * z:.0f},{660 + 120 * z:.0f} {x0:.0f},{660 + 200 * z:.0f}" fill="#0a0d16"/>')
    # двери купе справа с номерами
    for k in range(5):
        z = 1 - k * 0.19
        x0 = 1180 + 600 * z
        num = k + 1
        g.append(f'<polygon points="{x0 - 150 * z:.0f},{380 - 250 * z:.0f} {x0:.0f},{380 - 320 * z:.0f} {x0:.0f},{660 + 300 * z:.0f} {x0 - 150 * z:.0f},{660 + 220 * z:.0f}" fill="#4a3426"/>'
                 f'<text x="{x0 - 80 * z:.0f}" y="{380 - 200 * z:.0f}" {FONT} font-size="{40 * z:.0f}" fill="#c9a43a" text-anchor="middle">{num}</text>')
        if num == 4 and F('open4', True):
            g.append(f'<polygon points="{x0 - 150 * z:.0f},{400 - 250 * z:.0f} {x0 - 110 * z:.0f},{400 - 262 * z:.0f} {x0 - 110 * z:.0f},{660 + 240 * z:.0f} {x0 - 150 * z:.0f},{660 + 220 * z:.0f}" fill="#ffd27a" opacity="0.6"/>')
    for k in range(6):  # лампы через одну
        z = 1 - k * 0.16
        if k % 2 == 0:
            g.append(rect(960 - 120 * z, 380 - 330 * z, 240 * z, 14 * z, '#f2e6b8'))
    if p13 is not None:
        z = [1.15, 0.81, 0.62, 0.43, 0.24][min(4, p13)]
        x0 = 1180 + 600 * z - 100 * z
        g.append(E.passenger13(x0 - 140 * z, 660 + 260 * z, 0.75 * z) if p13 > 0 else E.passenger13(1500, 1180, 1.2))
    if F('seeker'):
        g.append(rect(0, 0, W, H, '#000', extra='opacity="0.85"'))
    if dark:
        g.append(rect(0, 0, W, H, '#000', extra=f'opacity="{dark}"'))
    g.append(finish(0.15, '#0a0612'))
    return ''.join(g)


def s_reflection():
    t = T()
    k = ease(t / 1.2)
    g = [rect(0, 0, W, H, '#2b2520'), rect(160, 80, 1600, 920, '#4a3a2e', rx=30), rect(200, 120, 1520, 840, '#070a14', rx=20)]
    g.append(f'<g opacity="{0.35 + 0.15 * k:.2f}">' + rect(400, 600, 1100, 40, '#5a3c26') + rect(1000, 520, 56, 84, '#cfe3f2', rx=6)
             + rect(300, 260, 70, 40, '#c9a43a', rx=10) + me(560, 1100, 0.9, mouth='o', brows='worried', look=(16, 0))
             + rect(1300, 640, 360, 300, BERTH, rx=20) + '</g>')
    g.append(f'<g opacity="{0.6 * k:.2f}"><rect x="1300" y="380" width="360" height="260" fill="none" stroke="#e8463c" stroke-width="5" stroke-dasharray="20 14" rx="20"/>'
             f'<text x="1480" y="360" {FONT} font-size="40" fill="#e8463c" text-anchor="middle">ПУСТО</text></g>')
    g.append(rect(200, 120, 1520, 420, '#fff', extra='opacity="0.03"') + rect(0, 0, W, H, 'url(#vig)'))
    return ''.join(g)


def s_mimic_close():
    t = T()
    rv = ease((t - 0.3) / 1.8) if F('reveal') else 0
    return (compartment('night', 0.0) + rect(0, 0, W, H, '#000', extra='opacity="0.35"')
            + E.mimic(960, 960 + 535 * 1.6 * 0 + 600, 1.6, reveal=rv) + rect(0, 0, W, H, 'url(#vig)'))


def s_mirror():
    t = T()
    lag = F('lag')
    blink_me = (t % 2.6) < 0.15
    blink_reflect = ((t - 0.5) % 2.6) < 0.15 if lag else blink_me
    g = [rect(0, 0, W, H, '#3a3f48'), ''.join(rect(x, y, 118, 118, '#454b55') for x in range(0, W, 120) for y in range(0, H, 120)),
         rect(560, 80, 800, 620, '#8a8f96', rx=20), rect(590, 110, 740, 560, '#9fb4c4', rx=10),
         f'<clipPath id="mir"><rect x="590" y="110" width="740" height="560" rx="10"/></clipPath><g clip-path="url(#mir)">',
         me(960, 1290, 1.7, mouth='line', brows='worried', look=(0, 0), eyes='closed' if blink_reflect else 'see', extras=('zip', 'sweat')),
         rect(590, 110, 740, 560, '#ffffff', extra='opacity="0.12"'), '</g>',
         rect(620, 760, 680, 120, '#c9ccd0', rx=40), rect(900, 700, 40, 90, '#a9b0b8', rx=8)]
    if F('tap'):
        g.append(rect(915, 790, 10, 60, '#9fd3ff', extra='opacity="0.8"'))
    if F('count'):
        n = min(3, int(t / 0.8) + 1)
        g.append(f'<text x="1600" y="300" {FONT} font-size="150" fill="#fff" text-anchor="middle" filter="url(#shadow)">{n}</text>')
    g.append(rect(0, 0, W, H, 'url(#vig)'))
    return ''.join(g)


def s_dark_door():
    t = T()
    prints = F('prints')
    g = [rect(0, 0, W, H, '#020203'), rect(560, 100, 800, 880, '#141110'), rect(620, 160, 680, 440, '#1c222c', extra='opacity="0.8"')]
    if F('whisper') and t > 0.5:
        g.append(f'<text x="960" y="1040" {FAM} font-style="italic" font-weight="700" font-size="54" fill="#bbb" text-anchor="middle" '
                 f'opacity="{0.5 + 0.3 * math.sin(t * 3):.2f}">«Солнышко, это я. Открой…»</text>')
    if prints:
        g.append(f'<g opacity="{min(1, t / 0.5):.2f}">' + E.seeker_hand(960, 330, 1.4).replace('#0a0a0c', '#7f8c96') + '</g>')
    g.append(rect(0, 0, W, H, 'url(#vig)'))
    return ''.join(g)


def s_under_berth():
    t = T()
    k = ease((t - 0.5) / 0.8)
    g = [rect(0, 0, W, H, '#0e0c0b'), rect(0, 0, W, 300, BERTH2), rect(0, 300, W, 40, '#3a2a1e'), rect(0, 860, W, 220, '#4a2a26')]
    g.append(f'<g transform="translate({1400 - 500 * k:.0f} 0)">' + f'<ellipse cx="0" cy="860" rx="150" ry="56" fill="#c0392b"/><ellipse cx="260" cy="860" rx="150" ry="56" fill="#c0392b"/>'
             + rect(-40, 560, 80, 300, '#2f6db0') + rect(220, 560, 80, 300, '#2f6db0') + '</g>')
    g.append(person(300, 1150, 1.0, head_only=True, top='#2f4a6b', hair='short', hair_c='#4a3022', mouth='line', brows='worried', look=(14, 2), role='hero'))
    g.append(rect(0, 0, W, H, 'url(#vig)'))
    return ''.join(g)


def s_clown_peek():
    t = T()
    k = ease(t / 0.8)
    g = [rect(0, 0, W, H, WALL), rect(1500, 0, 420, H, '#3a2c22'),
         f'<g transform="translate({1500 + 300 * (1 - k):.0f} 0)">' + E.clown(110, 1300, 1.5, peek=True) + '</g>',
         rect(1360, 0, 160, H, '#5a4234')]
    if int(t * 2) % 2 == 0:
        g.append(f'<text x="1300" y="220" {FONT} font-size="80" fill="#f2c94c" text-anchor="end" filter="url(#shadow)">ПИП! ПИП!</text>')
    g.append(finish(0.15, '#0a0612'))
    return ''.join(g)


def s_sleepy():
    t = T()
    yawn = (t % 3.0) < 0.8
    g = [compartment('night', 0.0, lights=0.7), rect(0, 0, W, H, '#000', extra='opacity="0.25"'),
         me(960, 1700, 1.6, mouth='open' if yawn else 'line', brows='worried', eyes='closed' if (t % 2.2) < 0.4 else 'see', look=(0, 4)),
         rect(1450, 120, 340, 140, '#111', rx=12), f'<text x="1620" y="220" {FAM} font-weight="800" font-size="90" fill="#ff4a3a" text-anchor="middle">03:00</text>',
         rect(0, 0, W, H, 'url(#vig)')]
    return ''.join(g)


def s_sleepers():
    g = [rect(0, 0, W, H, '#1a1612'), rect(460, 100, 1000, 860, '#4a3a2e', rx=20), rect(520, 160, 880, 600, '#1c222c')]
    g.append(f'<clipPath id="sl"><rect x="520" y="160" width="880" height="600"/></clipPath><g clip-path="url(#sl)">')
    for i, x in enumerate((640, 860, 1080, 1300)):
        random.seed(i + 50)
        g.append(person(x, 900, 0.55, top=random.choice(gen.TOPS), hair=random.choice(['short', 'bob', 'bald']), hair_c='#3b2a20',
                        skin='#c9c2b4', eyes='closed', mouth='line', arms=((-30, -330), (30, -330))))
        g.append(rect(x - 50, 700, 100, 40, '#f0e2c0', rx=4))
    g.append('</g>' + rect(520, 160, 880, 600, '#fff', extra='opacity="0.06"') + rect(0, 0, W, H, 'url(#vig)'))
    return ''.join(g)


def s_knocking():
    t = T()
    g = [compartment('station', 1.0, stage=2)]
    for i in range(8):
        on = (t * 3 + i * 0.37) % 1 < 0.3
        if on:
            x = 660 + (i % 4) * 160
            y = 220 + (i // 4) * 180
            g.append(f'<g opacity="0.55">' + f'<ellipse cx="{x}" cy="{y}" rx="40" ry="50" fill="#2a2016"/>'
                     + ''.join(f'<rect x="{x - 40 + j * 16}" y="{y - 110}" width="12" height="70" rx="6" fill="#2a2016"/>' for j in range(6)) + '</g>')
    g.append(me(360, 1000, 0.82, mouth='line', brows='worried', look=(14, 4)))
    if F('voice') and t > 0.4:
        g.append(caption('«ОТКРОЙТЕ… ЗДЕСЬ ТАК ХОЛОДНО»', 960, 900, 46))
    g.append(finish(0.2, '#0a0612'))
    return ''.join(g)


# ---------------------------------------------------------------- финал

def s_tambour():
    t = T()
    g = [rect(0, 0, W, H, '#4a4f58'), rect(700, 120, 520, 880, '#1c1f26'), f'<g>{view_dawn(720, 140, 480, 840)}</g>',
         E.real_conductor(1480, 1040, 1.0, smile=True), me(420, 1040, 0.9, mouth='smile', brows=None, look=(14, 0), arms=((-40, -330), 10)),
         finish(0.08)]
    return ''.join(g)


def s_platform():
    t = T()
    k = t * 220 if F('leave') else 0
    g = [rect(0, 0, W, H, 'url(#dawn)'), rect(0, 760, W, 320, '#5a5c62'), rect(0, 750, W, 14, '#e2c35c')]
    g.append(f'<g transform="translate({-k:.0f} 0)">' + rect(-200, 240, 2600, 500, '#3d5a7a', rx=20) + rect(-200, 600, 2600, 30, '#2a3e56'))
    for i in range(6):
        x = 60 + i * 420
        g.append(rect(x, 320, 280, 200, '#0d1420', rx=16))
        if i == 2 and F('double'):
            g.append(f'<clipPath id="dw"><rect x="{x}" y="320" width="280" height="200" rx="16"/></clipPath><g clip-path="url(#dw)">'
                     + me(x + 140, 950, 0.7, mouth='smile', brows=None, arms=(8, (-60, -620)), look=(0, 0)) + '</g>')
    g.append('</g>')
    g.append(me(1500, 1060, 0.85, mouth='o', brows='worried', look=(-16, 0)))
    g.append(rect(0, 0, W, H, 'url(#vig)', extra='opacity="0.6"'))
    return ''.join(g)


def s_station_sign():
    return (rect(0, 0, W, H, 'url(#dawn)') + rect(0, 760, W, 320, '#5a5c62') + rect(560, 260, 800, 220, '#1f4fa0', rx=14)
            + f'<text x="960" y="400" {FONT} font-size="96" fill="#fff" text-anchor="middle">ТВОЯ СТАНЦИЯ</text>' + rect(940, 480, 40, 300, '#3a3a40')
            + rect(0, 0, W, H, 'url(#vig)', extra='opacity="0.6"'))


def s_quote():
    t = T()
    k1, k2 = ease((t - 0.2) / 0.5), ease((t - 1.6) / 0.5)
    return (rect(0, 0, W, H, '#0b0a0d') + rect(0, 0, W, H, 'url(#vig)')
            + f'<g {FONT} text-anchor="middle"><text x="960" y="{470 + 20 * (1 - k1):.0f}" opacity="{k1:.2f}" font-size="62" fill="#fff">'
            f'МИМИК НЕ МОЖЕТ ВЫЙТИ ИЗ ПОЕЗДА САМ.</text>'
            f'<text x="960" y="{590 + 20 * (1 - k2):.0f}" opacity="{k2:.2f}" font-size="62" fill="#e8463c">НО МОЖЕТ ПОМЕНЯТЬСЯ МЕСТАМИ.</text></g>')


def s_title():
    t = T()
    g = [compartment('night', 0.0), rect(0, 0, W, H, '#000', extra='opacity="0.65"')]
    k1, k2 = ease((t - 0.05) / 0.3), ease((t - 0.5) / 0.3)
    if k1 > 0:
        g.append(f'<g transform="translate(960 470) scale({1.3 - 0.3 * k1:.3f})" opacity="{k1:.2f}"><text {FONT} font-size="120" fill="#fff" '
                 f'text-anchor="middle" filter="url(#shadow)">ПРАВИЛА</text></g>')
    if k2 > 0:
        g.append(f'<g transform="translate(960 600) rotate(-3) scale({1.6 - 0.6 * k2:.3f})" opacity="{k2:.2f}" filter="url(#shadow)">'
                 f'<rect x="-430" y="-70" width="860" height="116" rx="14" fill="#e8463c"/>'
                 f'<text y="16" {FONT} font-size="70" fill="#fff" text-anchor="middle">НОЧНОГО ПОЕЗДА</text></g>')
    g.append(rect(0, 0, W, H, 'url(#vig)'))
    return ''.join(g)


SCENES = {k[2:]: v for k, v in list(globals().items()) if k.startswith('s_') and callable(v)}
