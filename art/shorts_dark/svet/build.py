"""Шортс 9:16 «Что если свет НЕ отпугивает монстров?» (AI Protocol), стиль 2.5D.
python3 art/shorts_dark/svet/build.py [preview] -> out/short.mp4
"""
import base64
import importlib.util
import math
import os
import re
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ART, 'blind'))
sys.path.insert(0, os.path.join(ART, 'blind', 'video'))
import gen  # noqa: E402
from gen import FONT, FAM, rect, person  # noqa: E402
import sfx  # noqa: E402
import align  # noqa: E402

_spec = importlib.util.spec_from_file_location('pb', os.path.join(ART, 'light', 'shorts', 'parents', 'build.py'))
P = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(P)
VW, VH, FPS, ease, run = P.VW, P.VH, P.FPS, P.ease, P.run

OUT = os.path.join(HERE, 'out')
VOICE = os.path.join(HERE, 'voice', 'voice.mp3')
TEXT = open(os.path.join(HERE, 'voiceover.txt'), encoding='utf-8').read()
DUR = float(run(f'ffprobe -v error -show_entries format=duration -of csv=p=0 "{VOICE}"').stdout)
AL = align.Aligner(TEXT, VOICE, DUR)
HAND = 'font-family="Caveat, cursive" font-weight="700"'
LOGO = base64.b64encode(open(os.path.join(ART, 'blind', 'logo_white.png'), 'rb').read()).decode()


def T(ph, nth=0):
    i = -1
    for _ in range(nth + 1):
        i = TEXT.index(ph, i + 1)
    return AL.time_of_char(i)


EXTRA = ('<defs><filter id="ol" x="-10%" y="-10%" width="120%" height="120%"><feMorphology in="SourceAlpha" operator="dilate" radius="4" result="d"/>'
         '<feFlood flood-color="#141218"/><feComposite in2="d" operator="in" result="o"/><feMerge><feMergeNode in="o"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
         '<radialGradient id="lamp" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="#fff2c4" stop-opacity="0.85"/><stop offset="1" stop-color="#fff2c4" stop-opacity="0"/></radialGradient>'
         '<radialGradient id="phone" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="#9fc4ff" stop-opacity="0.7"/><stop offset="1" stop-color="#9fc4ff" stop-opacity="0"/></radialGradient></defs>')


def vsvg(body):
    return P.vsvg(EXTRA + body)


def ol(s):
    return f'<g filter="url(#ol)">{s}</g>'


def me(x, y, s, **kw):
    b = dict(top='#7a4f8a', pants='#2f3b52', hair='short', hair_c='#4a3022', extras=('zip',), role='hero', eyes='see')
    b.update(kw)
    return ol(person(x, y, s, **b))


def dark(a):
    return rect(0, 0, VW, VH, '#05040a', extra=f'opacity="{a:.2f}"') if a > 0 else ''


# ---------------------------------------------------------------- 2.5D комнаты (точка схода в центре)

ROOMS = {'hall': ('#c9b89a', '#7a5a3c', 'КОРИДОР'), 'kitchen': ('#d8e2c8', '#b9a98a', 'КУХНЯ'), 'bath': ('#cfe3ec', '#9fb4c4', 'ВАННАЯ'),
         'bed': ('#8a7aa8', '#6b4a30', 'КОМНАТА'), 'closet': ('#a88a6a', '#5a3c26', 'ШКАФ')}


def room(kind, lit=1.0, creak=False):
    wall, floor, _ = ROOMS[kind]
    g = [rect(0, 0, VW, VH, wall),
         f'<polygon points="0,1920 1080,1920 760,1180 320,1180" fill="{floor}"/>',
         ''.join(f'<line x1="{320 + i * 55}" y1="1180" x2="{-300 + i * 210}" y2="1920" stroke="#00000022" stroke-width="3"/>' for i in range(9)),
         '<polygon points="0,0 1080,0 760,520 320,520" fill="#f2efe6"/>',
         f'<polygon points="0,0 320,520 320,1180 0,1920" fill="{wall}"/><polygon points="0,0 320,520 320,1180 0,1920" fill="#000" opacity="0.12"/>',
         f'<polygon points="1080,0 760,520 760,1180 1080,1920" fill="{wall}"/><polygon points="1080,0 760,520 760,1180 1080,1920" fill="#000" opacity="0.2"/>',
         rect(320, 520, 440, 660, wall), rect(320, 520, 440, 660, '#000', extra='opacity="0.05"')]
    if kind == 'hall':
        g.append(rect(470, 760, 140, 420, '#5a3c26') + rect(480, 770, 120, 400, '#3a2818'))
        if creak:
            g.append('<polygon points="600,770 640,760 640,1180 600,1170" fill="#2a1a10"/>')
        g.append('<polygon points="60,620 220,560 220,1000 60,1120" fill="#6b4a30"/><polygon points="1020,620 860,560 860,1000 1020,1120" fill="#6b4a30"/>')
        g.append(rect(130, 980, 40, 60, '#f2efe6', rx=6))  # выключатель
    elif kind == 'kitchen':
        g.append(rect(340, 900, 400, 280, '#e8e2d2') + rect(340, 880, 400, 30, '#8a7a6a') + rect(380, 620, 140, 180, '#cfe3f2', rx=6)
                 + rect(560, 640, 160, 220, '#e9e6de', rx=10) + '<polygon points="60,900 300,820 300,1180 60,1400" fill="#d9d2c2"/>')
    elif kind == 'bath':
        g.append(rect(360, 860, 360, 200, '#f6f6f2', rx=40) + rect(470, 620, 140, 170, '#9fb4c4', rx=10) + rect(500, 800, 80, 60, '#f6f6f2', rx=10)
                 + ''.join(rect(330 + c * 70, 530 + r * 70, 66, 66, 'none', extra='stroke="#ffffff55" stroke-width="2"') for r in range(4) for c in range(6)))
    elif kind == 'bed':
        g.append(rect(360, 900, 360, 160, '#efe9dc', rx=20) + rect(360, 960, 360, 120, '#4f5f8a', rx=20) + rect(440, 620, 200, 200, '#0b1226', rx=6))
    elif kind == 'closet':
        g.append(rect(340, 560, 400, 620, '#5a3c26') + ''.join(rect(380 + i * 70, 600, 50, 260, ['#c0392b', '#3d7cc0', '#2db85c', '#f2c94c', '#9b59b6'][i]) for i in range(5)))
    # лампа под потолком
    g.append(f'<line x1="540" y1="0" x2="540" y2="330" stroke="#222" stroke-width="5"/><ellipse cx="540" cy="345" rx="60" ry="26" fill="#3a3a3a"/>')
    if lit > 0:
        g.append(f'<circle cx="540" cy="360" r="20" fill="#fff6d0" opacity="{lit:.2f}"/><circle cx="540" cy="520" r="620" fill="url(#lamp)" opacity="{0.8 * lit:.2f}"/>')
    g.append(dark(0.82 * (1 - lit)))
    return ''.join(g)


def house_ext(lit_windows=0, beacon=False, sky_dark=True, sign=False, t=0):
    g = [rect(0, 0, VW, VH, '#070b18' if sky_dark else '#1a2340'), '<circle cx="860" cy="240" r="60" fill="#e8ecf2" opacity="0.9"/>']
    for i in range(30):
        g.append(f'<circle cx="{(i * 137) % VW}" cy="{(i * 71) % 700}" r="2" fill="#fff" opacity="0.6"/>')
    g.append('<polygon points="0,1920 1080,1920 600,1250 480,1250" fill="#1c1c22"/>')  # дорога уходит вглубь
    g.append(rect(0, 1250, VW, 670, '#0d1410') + '<polygon points="0,1920 1080,1920 600,1250 480,1250" fill="#1c1c22"/>')
    for i, (x, w, h) in enumerate([(30, 220, 300), (830, 220, 320), (150, 150, 200), (760, 150, 210)]):  # соседние дома — тёмные
        y = 1260 if i < 2 else 1250
        g.append(rect(x, y - h, w, h, '#14161e') + f'<polygon points="{x - 10},{y - h} {x + w / 2},{y - h - 90} {x + w + 10},{y - h}" fill="#101218"/>')
    # твой дом в центре
    hx, hy = 290, 1300
    g.append(rect(hx, hy - 520, 500, 520, '#3a3a48') + f'<polygon points="{hx - 30},{hy - 520} {hx + 250},{hy - 760} {hx + 530},{hy - 520}" fill="#2a2a36"/>')
    wins = [(hx + 60, hy - 460), (hx + 320, hy - 460), (hx + 60, hy - 240), (hx + 320, hy - 240), (hx + 200, hy - 680)]
    for i, (x, y) in enumerate(wins):
        on = i < lit_windows
        w, h = (120, 140) if i < 4 else (100, 80)
        g.append(rect(x, y, w, h, '#ffe08a' if on else '#0b0f1c'))
        if on:
            g.append(f'<circle cx="{x + w / 2}" cy="{y + h / 2}" r="180" fill="url(#lamp)" opacity="0.5"/>')
    g.append(rect(hx + 210, hy - 200, 80, 200, '#2a1a10'))
    if beacon:
        g.append(f'<circle cx="540" cy="1000" r="{700 + 40 * math.sin(t * 2):.0f}" fill="url(#lamp)" opacity="0.35"/>')
    if sign:
        k = ease(t / 0.4)
        g.append(f'<g transform="translate(540 380) rotate(-3) scale({1.4 - 0.4 * k:.2f})" opacity="{k:.2f}" filter="url(#shadow)">'
                 f'<rect x="-430" y="-70" width="860" height="140" rx="16" fill="#ffe08a" stroke="#141218" stroke-width="6"/>'
                 f'<text y="22" {FONT} font-size="56" fill="#141218" text-anchor="middle">«ЗДЕСЬ КТО-ТО ЕСТЬ»</text></g>'
                 f'<path d="M540,450 L540,700" stroke="#ffe08a" stroke-width="10" stroke-dasharray="20 14"/>'
                 '<polygon points="510,690 570,690 540,740" fill="#ffe08a"/>')
    return ''.join(g)


def notepad(t, lines, cross=False, color='#1d2b4a'):
    k = ease(t / 0.35)
    y = 900 + 900 * (1 - k)
    g = [rect(0, 0, VW, VH, '#141218'), f'<g transform="translate(540 {y:.0f}) rotate({-4 + 2 * (1 - k):.2f})" filter="url(#shadow)">',
         rect(-400, -460, 800, 920, '#f6f1e3', rx=10)]
    for i in range(12):
        g.append(f'<line x1="-400" y1="{-330 + i * 66}" x2="400" y2="{-330 + i * 66}" stroke="#a9c4e0" stroke-width="3"/>')
    g.append('<line x1="-300" y1="-460" x2="-300" y2="460" stroke="#e8a0a0" stroke-width="4"/>')
    for i in range(9):
        g.append(f'<ellipse cx="{-320 + i * 80}" cy="-468" rx="16" ry="34" fill="none" stroke="#7a8088" stroke-width="7"/><circle cx="{-320 + i * 80}" cy="-430" r="10" fill="#141218"/>')
    for i, ln in enumerate(lines):
        kk = ease((t - 0.35 - 0.25 * i) / 0.3)
        g.append(f'<text x="-260" y="{-210 + i * 140}" {HAND} font-size="92" fill="{color}" opacity="{kk:.2f}">{ln}</text>')
    if cross:
        kk = ease(cross / 0.4)
        g.append(f'<path d="M-280,-60 L{-280 + 600 * kk:.0f},{-60 + 300 * kk:.0f}" stroke="#c0392b" stroke-width="16" stroke-linecap="round"/>'
                 f'<text x="230" y="300" {HAND} font-size="260" fill="#c0392b" opacity="{kk:.2f}">?</text>')
    g.append('</g>')
    return ''.join(g)


# ---------------------------------------------------------------- сцены

def s_leave(t):
    g = [house_ext(lit_windows=1)]
    cx = 560 + 520 * ease(t / 3.5)
    g.append(f'<g transform="translate({cx:.0f} 1560) scale({1 - 0.4 * ease(t / 3.5):.2f})">' + rect(-150, -80, 300, 90, '#7a2e2e', rx=24)
             + rect(-100, -140, 200, 70, '#5a2020', rx=20) + '<circle cx="-90" cy="10" r="30" fill="#111"/><circle cx="90" cy="10" r="30" fill="#111"/>'
             + '<circle cx="-150" cy="-40" r="12" fill="#ff3a2a"/><circle cx="-150" cy="-40" r="60" fill="#ff3a2a" opacity="0.2"/></g>')
    return ''.join(g)


def s_hall(t, creak):
    return (room('hall', lit=0.0, creak=creak) + f'<circle cx="540" cy="1100" r="420" fill="url(#phone)" opacity="0.5"/>'
            + me(540, 2080, 1.2, mouth='o' if creak else 'line', brows='worried', look=(0, -4)))


def s_switch(t):
    on = t > 0.6
    g = [rect(0, 0, VW, VH, '#c9b89a'), rect(380, 640, 320, 480, '#f2efe6', rx=30, extra='stroke="#bdb6a6" stroke-width="6"'),
         rect(470, 760 if not on else 830, 140, 160, '#ffffff', rx=20, extra='stroke="#bdb6a6" stroke-width="5"'),
         ol(f'<g transform="translate({560 + (20 if on else 0)} {1000 if not on else 960})"><ellipse rx="110" ry="80" fill="#f1c6a0"/>'
            + rect(-30, -170, 60, 150, '#f1c6a0', rx=30) + '</g>')]
    if on:
        g.append(f'<circle cx="540" cy="700" r="800" fill="url(#lamp)" opacity="0.6"/>')
    else:
        g.append(dark(0.6))
    return ''.join(g)


def s_rooms(t, seq):
    """Быстрая нарезка комнат: seq = [(t_rel, kind)], свет загорается со щелчком."""
    kind, t0 = seq[0][1], 0
    for tr, kd in seq:
        if t >= tr:
            kind, t0 = kd, tr
    lit = min(1, (t - t0) / 0.12)
    z = 1.0 + 0.05 * (t - t0)
    return (f'<g transform="translate(540 960) scale({z:.3f}) translate(-540 -960)">' + room(kind, lit=lit) + '</g>'
            + chip_top(ROOMS[kind][2]))


def s_rooms_off(t, seq):
    kind, t0 = seq[0][1], 0
    for tr, kd in seq:
        if t >= tr:
            kind, t0 = kd, tr
    lit = 1 - min(1, (t - t0 - 0.25) / 0.08) if t - t0 > 0.25 else 1
    run_x = 540 + 260 * math.sin((t - t0) * 3)
    return room(kind, lit=max(0, lit)) + me(run_x, 2060, 1.0, mouth='o', brows='worried', look=(-10, 0)) + chip_top(ROOMS[kind][2])


def s_beacon(t, calm=True):
    return house_ext(lit_windows=5, beacon=True, t=t) + (me(540, 2100, 1.0, mouth='smile', brows=None, look=(0, -6)) if calm else '')


def s_think(t, tags):
    g = [room('bed', lit=1.0), me(540, 2150, 1.5, mouth='line', brows='worried', look=(10, -6))]
    for i, (tt, txt) in enumerate(tags):
        if t >= tt:
            k = ease((t - tt) / 0.25)
            x = 330 + i * 420
            g.append(f'<g transform="translate({x} {620 + (i % 2) * 120}) scale({0.6 + 0.4 * k:.2f})" opacity="{k:.2f}" filter="url(#shadow)">'
                     f'<ellipse rx="150" ry="90" fill="#fff" stroke="#141218" stroke-width="6"/><text y="18" {FONT} font-size="44" fill="#141218" text-anchor="middle">{txt}</text></g>')
    return ''.join(g)


def s_moths(t):
    g = [rect(0, 0, VW, VH, '#05070f'), rect(0, 1500, VW, 420, '#0d1410'),
         rect(520, 560, 40, 960, '#2a2c34'), '<path d="M540,560 Q540,420 700,420" stroke="#2a2c34" stroke-width="24" fill="none"/>',
         rect(660, 400, 120, 60, '#3a3a40', rx=10), '<circle cx="720" cy="470" r="22" fill="#fff6d0"/><circle cx="720" cy="520" r="520" fill="url(#lamp)" opacity="0.7"/>']
    for i in range(18):
        a = t * (2 + i * 0.13) + i
        r = 60 + (i * 23) % 200 + 20 * math.sin(t * 3 + i)
        x, y = 720 + math.cos(a) * r, 520 + math.sin(a) * r * 0.7
        flap = 10 * abs(math.sin(t * 25 + i))
        g.append(f'<g transform="translate({x:.0f} {y:.0f})"><ellipse rx="{6 + flap:.0f}" ry="5" fill="#d8d0c0" opacity="0.85"/><ellipse rx="4" ry="9" fill="#5a4a3a"/></g>')
    # силуэт монстра тянется к свету
    k = ease(t / 3)
    g.append(f'<g opacity="{0.9 * k:.2f}">' + ol(person(220 + 120 * k, 1700, 1.1, top='#050507', pants='#050507', skin='#050507', hair='short', hair_c='#050507',
                                                       eyes='none', mouth='none', arms=(4, (300, -700)), shoes='#050507')) + '</g>')
    return ''.join(g)


def s_window(t, turn):
    """Вид из окна: тёмная улица в перспективе, деревья, глаза поворачиваются к тебе."""
    g = [rect(0, 0, VW, VH, '#070b18'), '<polygon points="0,1920 1080,1920 620,1100 460,1100" fill="#1c1c22"/>', rect(0, 1100, VW, 820, '#0b120e'),
         '<polygon points="0,1920 1080,1920 620,1100 460,1100" fill="#1c1c22"/>']
    for i, (x, s) in enumerate([(150, 1.4), (900, 1.3), (300, 0.8), (780, 0.75), (420, 0.5), (650, 0.5)]):
        y = 1100 + 500 * (s - 0.5)
        g.append(rect(x - 14 * s, y - 300 * s, 28 * s, 300 * s, '#05080a') + f'<circle cx="{x}" cy="{y - 340 * s:.0f}" r="{150 * s:.0f}" fill="#060a08"/>')
    if turn is not None:
        k = ease(turn / 1.2)
        ex = 760 - 40 * k
        g.append(f'<g opacity="{0.4 + 0.6 * k:.2f}"><ellipse cx="{ex - 26}" cy="900" rx="{9 + 5 * k:.0f}" ry="7" fill="#ffe08a"/><ellipse cx="{ex + 26}" cy="900" rx="{9 + 5 * k:.0f}" ry="7" fill="#ffe08a"/>'
                 f'<circle cx="{ex}" cy="900" r="90" fill="#ffe08a" opacity="{0.15 * k:.2f}"/></g>')
    # рама окна и отражение героя (2.5D: рама на переднем плане)
    g.append('<path d="M0,0 H1080 V1920 H0 Z M90,120 V1500 H990 V120 Z" fill="#2b2520" fill-rule="evenodd"/>' + rect(530, 120, 20, 1380, '#2b2520')
             + rect(90, 790, 900, 20, '#2b2520') + rect(60, 1500, 960, 60, '#3a2e25'))
    g.append(f'<g opacity="0.18">{me(330, 1900, 1.0, mouth="o", brows="worried")}</g>')
    return ''.join(g)


def s_black(t):
    g = [rect(0, 0, VW, VH, '#020203')]
    if (t % 0.85) < 0.12:
        g.append(rect(0, 0, VW, VH, '#100808'))
    g.append('<g opacity="0.25"><circle cx="500" cy="960" r="7" fill="#fff"/><circle cx="580" cy="960" r="7" fill="#fff"/></g>')
    return ''.join(g)


def s_phone(t, msg_at):
    k = ease(t / 0.3)
    g = [rect(0, 0, VW, VH, '#020203'), f'<circle cx="540" cy="1150" r="800" fill="url(#phone)" opacity="{0.8 * k:.2f}"/>',
         rect(140, 1500, 800, 420, '#3a2a1e'), rect(120, 1480, 840, 40, '#4a3828'),
         f'<g transform="translate(540 1250) rotate(-8)" opacity="{0.4 + 0.6 * k:.2f}">' + rect(-200, -380, 400, 760, '#0d0f14', rx=50)
         + rect(-180, -360, 360, 720, '#16233d', rx=40)
         + f'<text x="0" y="-220" {FAM} font-weight="300" font-size="110" fill="#e8eefc" text-anchor="middle">02:47</text>']
    if t >= msg_at:
        kk = ease((t - msg_at) / 0.3)
        g.append(f'<g opacity="{kk:.2f}">' + rect(-160, -110, 320, 280, '#e8eefc', rx=24)
                 + f'<text x="-130" y="-60" {FAM} font-weight="800" font-size="34" fill="#33415f">Мама</text>'
                 + ''.join(f'<text x="-130" y="{-10 + i * 44}" {FAM} font-weight="700" font-size="30" fill="#111">{ln}</text>'
                           for i, ln in enumerate(['Почему у тебя', 'во всём доме', 'выключен свет?'])) + '</g>')
    g.append('</g>')
    return ''.join(g)


def s_face(t, figure):
    g = [rect(0, 0, VW, VH, '#020203'), '<path d="M0,0 H1080 V1200 H0 Z M200,180 V900 H880 V180 Z" fill="#0a0806" fill-rule="evenodd"/>',
         rect(200, 180, 680, 720, '#060a14')]
    if figure:
        k = ease(t / 1.0)
        g.append(f'<g opacity="{k:.2f}">' + person(700, 1100, 0.6, top='#050507', pants='#050507', skin='#050507', hair='short', hair_c='#050507',
                                                     eyes='none', mouth='none', arms=(4, (-40, -470)), shoes='#050507')
                 + rect(668, 780, 40, 66, '#9fc4ff', rx=6) + '<circle cx="688" cy="812" r="90" fill="url(#phone)" opacity="0.6"/></g>')
    g.append(f'<circle cx="540" cy="1650" r="600" fill="url(#phone)" opacity="0.55"/>')
    g.append(me(540, 2350, 1.8, mouth='o', brows='worried', look=(0, 4), top='#5a3a6a'))
    return ''.join(g)


def s_outro(t):
    k = ease(t / 0.4)
    return (rect(0, 0, VW, VH, '#0b0a0d') + f'<circle cx="540" cy="700" r="{420 + 20 * math.sin(t * 3):.0f}" fill="#ffe08a" opacity="0.08"/>'
            + f'<image x="390" y="{460 - 100 * (1 - k):.0f}" width="300" height="291" opacity="{k:.2f}" href="data:image/png;base64,{LOGO}"/>'
            + P.title(t, 0.3, ['А ТЫ БЫ', 'ВЫКЛЮЧИЛ', 'СВЕТ?'], 1040, 96) + P.sticker(t, 1.2, 'ПИШИ В КОММЕНТАРИЯХ 👇', 1560, 54, '#e8463c', '#fff'))


def chip_top(text):
    w = len(text) * 28 + 70
    return (f'<g transform="translate({540 - w / 2:.0f} 170)" filter="url(#shadow)"><rect x="0" y="-50" width="{w}" height="76" rx="14" fill="#fff" stroke="#141218" stroke-width="5"/>'
            f'<text x="{w / 2:.0f}" y="2" {FONT} font-size="42" fill="#141218" text-anchor="middle">{text}</text></g>')


def chip(text):
    w = len(text) * 26 + 60
    return (f'<g transform="translate(60 110)" filter="url(#shadow)"><rect x="0" y="-48" width="{w}" height="72" rx="14" fill="#fff" stroke="#141218" stroke-width="5"/>'
            f'<text x="30" y="2" {FONT} font-size="40" fill="#141218">{text}</text></g>')


# ---------------------------------------------------------------- субтитры по словам
WORDS = [(AL.time_of_char(m.start()), m.group()) for m in re.finditer(r'\S+', TEXT)]
CHUNKS, _cur = [], []
for _w in WORDS:
    _cur.append(_w)
    if len(_cur) >= 3 or sum(len(w) for _, w in _cur) > 15 or re.search(r'[.!?…—:,»]$', _w[1]):
        CHUNKS.append(_cur)
        _cur = []
if _cur:
    CHUNKS.append(_cur)


def subtitle(tg):
    for i, ch in enumerate(CHUNKS):
        end = CHUNKS[i + 1][0][0] if i + 1 < len(CHUNKS) else ch[-1][0] + 1.5
        if ch[0][0] - 0.05 <= tg < end:
            words = [w.upper() for _, w in ch]
            total = sum(len(w) for w in words) + len(words) - 1
            size = 80 if total < 15 else (66 if total < 20 else 54)
            spans = ''.join(f'<tspan fill="{"#ffd633" if t0 <= tg else "#ffffff"}">{w}</tspan>' + (' ' if j < len(words) - 1 else '')
                            for j, ((t0, _), w) in enumerate(zip(ch, words)))
            return (f'<text x="540" y="1790" {FONT} font-size="{size}" text-anchor="middle" stroke="#000" stroke-width="13" paint-order="stroke" '
                    f'stroke-linejoin="round" xml:space="preserve">{spans}</text>')
    return ''


# ---------------------------------------------------------------- монтаж

def plan():
    def at(ph, nth=0):
        return T(ph, nth) - 0.08
    k1, k2, k3, k4, k5 = at('В коридоре. На'), at('На кухне'), at('В ванной'), at('В каждой'), at('Даже ночник')
    o1, o2, o3 = at('Кухня.'), at('Ванная.'), at('Коридор.')
    c1, c2, c3 = at('Щёлк.'), at('Щёлк.', 1), at('Щёлк.', 2)
    L = [
        (0.0, s_leave, '22:00', False),
        (at('Сначала всё'), lambda x: s_hall(x, False), '23:40', False),
        (at('А потом в коридоре'), lambda x: s_hall(x, True), '23:40', False),
        (at('Включаешь свет'), s_switch, None, False),
        (k1, lambda x: s_rooms(x, [(0, 'hall'), (k2 - k1, 'kitchen'), (k3 - k1, 'bath'), (k4 - k1, 'bed'), (k5 - k1, 'closet')]), None, False),
        (at('Дом сияет'), lambda x: s_beacon(x), None, False),
        (at('Ведь все знают'), lambda x: notepad(x, ['Монстры', 'боятся', 'СВЕТА ✓']), None, True),
        (at('Стоп.'), lambda x: notepad(x + 2, ['Монстры', 'боятся', 'СВЕТА ✓'], cross=x), None, True),
        (at('Кто тебе'), lambda x: s_think(x, [(at('Мультики') - at('Кто тебе'), 'МУЛЬТИКИ?'), (at('Бабушка') - at('Кто тебе'), 'БАБУШКА?')]), None, False),
        (at('А что, если всё'), lambda x: notepad(x, ['А если', 'наоборот?'], color='#c0392b'), None, True),
        (at('Что, если монстры'), lambda x: notepad(x, ['Монстры', 'боятся', 'ТЕМНОТЫ'], color='#c0392b'), None, True),
        (at('И летят'), s_moths, '02:40', False),
        (at('Тогда каждая'), lambda x: house_ext(lit_windows=5, beacon=True, sign=True, t=x), None, False),
        (at('Ты смотришь в окно'), lambda x: house_ext(lit_windows=5, beacon=True, t=x), None, False),
        (at('А в темноте'), lambda x: s_window(x, None), '02:44', False),
        (at('На свет.') - 1.5, lambda x: s_window(x, x), '02:44', False),
        (at('Ты бежишь'), lambda x: s_rooms_off(x, [(0, 'bed')]), None, False),
        (o1, lambda x: s_rooms_off(x, [(0, 'kitchen'), (o2 - o1, 'bath'), (o3 - o1, 'hall'), (c1 - o1, 'hall')]), None, False),
        (at('Полная темнота'), s_black, None, False),
        (at('И тут на тумбочке'), lambda x: s_phone(x, at('Сообщение от мамы') - at('И тут на тумбочке')), '02:47', False),
        (at('Но родители'), lambda x: s_face(x, False), None, False),
        (at('Откуда она'), lambda x: s_face(x, True), None, False),
        (at('Это был'), s_outro, None, True),
    ]
    return L, DUR + 1.5, (c1, c2, c3)


def build_audio(path, total, clicks):
    n = int(total * sfx.SR)
    raw = subprocess.run(f'ffmpeg -v error -i "{VOICE}" -ac 1 -ar {sfx.SR} -f f32le -', shell=True, check=True, capture_output=True).stdout
    v = np.frombuffer(raw, dtype=np.float32).astype(np.float64)
    voice = np.zeros(n)
    voice[:min(len(v), n)] = v[:n]
    voice /= np.abs(voice).max() + 1e-9
    amb = np.zeros(n)

    def add(x, t, g):
        a = int(t * sfx.SR)
        if 0 <= a < n:
            amb[a:a + len(x)] += (x * g)[:n - a]

    add(sfx.fade(sfx.drone(total), 1.0, 2.0), 0, 0.10)
    add(sfx.fade(sfx.music(total - 3), 2.0, 2.0), 3, 0.05)
    add(sfx.fade(sfx.engine(4.0), 0.3, 2.0), 0, 0.25)
    add(sfx.fade(sfx.ticks(T('Включаешь свет') - 3.9), 0.3, 0.3), 3.9, 0.12)
    add(sfx.crash(1.0), T('А потом в коридоре') + 1.0, 0.15)
    for ph in ('Включаешь свет', 'В коридоре. На', 'На кухне', 'В ванной', 'В каждой', 'Даже ночник', 'Кухня.', 'Ванная.', 'Коридор.'):
        add(sfx.tap(n=1), T(ph) + 0.1, 0.5)
    for c in clicks:
        add(sfx.tap(n=1), c, 0.7)
    add(sfx.fade(sfx.hum(T('Ведь все знают') - T('Включаешь свет')), 0.2, 0.5), T('Включаешь свет'), 0.06)
    add(sfx.boom(1.0), T('Стоп.'), 0.5)
    add(sfx.whoosh(0.6), T('А что, если всё') - 0.3, 0.3)
    add(sfx.boom(1.0), T('Что, если монстры'), 0.4)
    add(sfx.fade(sfx.wind(T('Ты бежишь') - T('И летят')), 0.5, 0.5), T('И летят'), 0.12)
    add(sfx.fade(sfx.heartbeat(T('Ты бежишь') - T('А в темноте')), 0.2, 0.3), T('А в темноте'), 0.3)
    add(sfx.boom(1.2), T('На свет.'), 0.5)
    add(sfx.fade(sfx.footsteps(T('Полная темнота') - T('Ты бежишь'), rate=4.0), 0.1, 0.2), T('Ты бежишь'), 0.2)
    add(sfx.fade(sfx.heartbeat(T('И тут на тумбочке') - T('Полная темнота')), 0.1, 0.1), T('Полная темнота'), 0.45)
    add(sfx.vibrate(), T('И тут на тумбочке'), 0.4)
    add(sfx.boom(1.2), T('Откуда она'), 0.55)
    add(sfx.glitch(), T('Это был'), 0.35)
    # тишина в «полной темноте»: глушим фон
    a, b = int(T('Полная темнота') * sfx.SR), int(T('И тут на тумбочке') * sfx.SR)
    act = np.abs(voice) > 0.02
    env = np.clip(sfx.lp(np.abs(voice), 4, order=2) * 6, 0, 1)
    scale = np.sqrt(np.mean(voice[act] ** 2)) / 0.25 if act.any() else 1
    mix_amb = amb * 0.9 * (1 - 0.5 * env) * scale
    mix_amb[a:b] *= 0.35
    mix = voice + mix_amb
    mix /= np.abs(mix).max() * 1.05
    subprocess.run(f'ffmpeg -v error -y -f s16le -ar {sfx.SR} -ac 1 -i - "{path}"', shell=True, input=(mix * 32767).astype('<i2').tobytes(), check=True)


def main(preview=False):
    os.makedirs(OUT, exist_ok=True)
    L, total, clicks = plan()
    fr = os.path.join(OUT, 'frames')
    run(f'rm -rf "{fr}"')
    os.makedirs(fr)
    gen.ANIM = True
    seg = 0
    for f in range(0, int(round(total * FPS)), int(FPS * 1.5) if preview else 1):
        tg = f / FPS
        while seg + 1 < len(L) and tg >= L[seg + 1][0]:
            seg += 1
        st, fn, ch, nosub = L[seg]
        gen.NOW, gen.FLAGS, gen.TALK = tg - st, {}, set()
        body = fn(tg - st) + (chip(ch) if ch else '') + ('' if nosub else subtitle(tg))
        if any(abs(tg - c) < 0.1 for c in clicks):  # вспышка на щелчке
            body += rect(0, 0, VW, VH, '#000', extra='opacity="0.5"')
        open(os.path.join(fr, f'{f:05d}.svg'), 'w').write(vsvg(body))
    run(f'node "{os.path.join(ART, "light", "shorts", "parents", "render_v.js")}" "{fr}"')
    if preview:
        return
    build_audio(os.path.join(OUT, 'audio.wav'), total, clicks)
    run(f'ffmpeg -v error -y -framerate {FPS} -i "{fr}/%05d.jpg" -i "{OUT}/audio.wav" -c:v libx264 -preset medium -crf 21 -pix_fmt yuv420p '
        f'-c:a aac -b:a 192k -shortest -movflags +faststart "{OUT}/short.mp4"')
    run(f'rm -rf "{fr}"')
    print('ok', round(total, 1))


if __name__ == '__main__':
    main('preview' in sys.argv)
