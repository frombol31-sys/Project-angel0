"""Длинный ролик 16:9 «Правила зимовья в сибирской тайге» (AI Protocol), стиль 2.5D.
python3 art/taiga/video/build.py [none|preview]   -> out/video.mp4
Перспектива с точкой схода, обводки персонажей, правила на листе блокнота, субтитры по словам.
"""
import math
import os
import random
import re
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ART, 'blind'))
sys.path.insert(0, os.path.join(ART, 'blind', 'video'))
import gen  # noqa: E402
from gen import FONT, FAM, W, H, rect, person, svg  # noqa: E402
import sfx  # noqa: E402
import align  # noqa: E402

FPS = 25
OUT = os.path.join(HERE, 'out')
SEG = os.path.join(OUT, 'seg')
FRAMES = os.path.join(OUT, 'frames')
RENDER = os.path.join(ART, 'blind', 'video', 'render_frames.js')
VOICE = os.path.join(HERE, 'voice', 'voice.mp3')
TEXT = open(os.path.join(os.path.dirname(HERE), 'voiceover.txt'), encoding='utf-8').read()


def run(cmd):
    return subprocess.run(cmd, shell=True, check=True, capture_output=True, text=True)


DUR = float(run(f'ffprobe -v error -show_entries format=duration -of csv=p=0 "{VOICE}"').stdout)
AL = align.Aligner(TEXT, VOICE, DUR)
TOTAL = DUR + 3.0
HAND = 'font-family="Caveat, cursive" font-weight="700"'


def T(ph, nth=0):
    i = -1
    for _ in range(nth + 1):
        i = TEXT.index(ph, i + 1)
    return AL.time_of_char(i)


def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def NOW():
    return gen.NOW


EXTRA = ('<defs><filter id="ol" x="-10%" y="-10%" width="120%" height="120%"><feMorphology in="SourceAlpha" operator="dilate" radius="3" result="d"/>'
         '<feFlood flood-color="#141218"/><feComposite in2="d" operator="in" result="o"/><feMerge><feMergeNode in="o"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
         '<radialGradient id="fire" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="#ff9a3a" stop-opacity="0.75"/><stop offset="1" stop-color="#ff9a3a" stop-opacity="0"/></radialGradient>'
         '<linearGradient id="nightsky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#05070f"/><stop offset="1" stop-color="#1c2638"/></linearGradient>'
         '<linearGradient id="daysky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#9fb4c8"/><stop offset="1" stop-color="#e4ebf0"/></linearGradient>'
         '<linearGradient id="dawnsky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3a4a6a"/><stop offset="0.6" stop-color="#d9927a"/><stop offset="1" stop-color="#f2d6a8"/></linearGradient></defs>')


def ol(s):
    return f'<g filter="url(#ol)">{s}</g>'


def me(x, y, s, **kw):
    b = dict(top='#5a6a3a', pants='#3a3d42', hair='beanie', hair_c='#8a2a2a', extras=('zip',), role='hero', eyes='see')
    b.update(kw)
    return ol(person(x, y, s, **b))


def matvey(x, y, s, **kw):
    b = dict(top='#6b4a30', pants='#3a3530', skin='#d9a581', hair='bald', hair_c='#d8d8d0', eyes='see', mouth='line', brows=None,
             extras=('mustache', 'buttons'), role='matvey')
    b.update(kw)
    hx, hy = x, y - 535 * s
    beard = (f'<path d="M{hx - 60 * s},{hy + 5 * s} Q{hx - 64 * s},{hy + 110 * s} {hx},{hy + 130 * s} Q{hx + 64 * s},{hy + 110 * s} {hx + 60 * s},{hy + 5 * s} '
             f'Q{hx},{hy + 60 * s} {hx - 60 * s},{hy + 5 * s} Z" fill="#e2e2dc"/>'
             f'<path d="M{hx - 70 * s},{hy - 20 * s} Q{hx},{hy - 110 * s} {hx + 70 * s},{hy - 20 * s} L{hx + 66 * s},{hy - 40 * s} Q{hx},{hy - 90 * s} {hx - 66 * s},{hy - 40 * s} Z" fill="#7a5a3a"/>')
    return ol(person(x, y, s, **b) + beard)


def snowfall(t, n=90, speed=60, drift=30, size=3, op=0.85, seed=1):
    random.seed(seed)
    g = []
    for _ in range(n):
        x0, y0, r = random.uniform(0, W), random.uniform(0, H), random.uniform(size * 0.5, size * 1.6)
        y = (y0 + t * speed * (0.6 + r / size)) % H
        x = (x0 + t * drift + 20 * math.sin(t + y0)) % W
        g.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r:.1f}" fill="#fff" opacity="{op:.2f}"/>')
    return ''.join(g)


def pine(x, y, s, col='#1d3a2a', snow=True):
    g = [rect(x - 8 * s, y - 60 * s, 16 * s, 60 * s, '#3a2a1e')]
    for k in range(4):
        w = (120 - k * 24) * s
        yy = y - 50 * s - k * 70 * s
        g.append(f'<polygon points="{x - w:.0f},{yy:.0f} {x + w:.0f},{yy:.0f} {x:.0f},{yy - 110 * s:.0f}" fill="{col}"/>')
        if snow:
            g.append(f'<polygon points="{x - w * 0.55:.0f},{yy - 40 * s:.0f} {x + w * 0.55:.0f},{yy - 40 * s:.0f} {x:.0f},{yy - 110 * s:.0f}" fill="#e8eef2" opacity="0.85"/>')
    return ''.join(g)


def forest(horizon, night=True, seed=3):
    """Многослойный лес: дальние ряды мелкие и светлее, ближние крупные (2.5D глубина)."""
    random.seed(seed)
    g = []
    for layer, (s, col) in enumerate([(0.35, '#2a3a44' if night else '#7d8f98'), (0.55, '#1f3330' if night else '#4f6a5e'), (0.85, '#14251c' if night else '#2f4a3a')]):
        for i in range(int(14 / s)):
            x = random.uniform(-80, W + 80)
            g.append(pine(x, horizon + layer * 40 + random.uniform(-8, 8), s * random.uniform(0.8, 1.2), col))
    return ''.join(g)


# ---------------------------------------------------------------- землянка снаружи

def dugout(cx, base, s=1.0, smoke=True, window_lit=True, claws=0.0, t=0):
    g = [f'<g transform="translate({cx} {base}) scale({s})">',
         '<path d="M-520,0 Q-420,-330 0,-360 Q420,-330 520,0 Z" fill="#e8eef2"/>',  # склон в снегу
         rect(-260, -260, 520, 260, '#5a3e28') + ''.join(rect(-260, -260 + k * 52, 520, 6, '#3e2a1a') for k in range(5)),
         '<path d="M-300,-262 Q0,-340 300,-262 L300,-240 L-300,-240 Z" fill="#e8eef2"/>',
         rect(-60, -210, 120, 210, '#3a2818') + rect(-60, -210, 120, 210, 'none', extra='stroke="#24180e" stroke-width="8"'),
         rect(40, -120, 14, 40, '#8a8f96', rx=4),
         rect(110, -200, 90, 70, '#ffb050' if window_lit else '#1a1a22') + rect(110, -200, 90, 70, 'none', extra='stroke="#24180e" stroke-width="8"'),
         rect(160, -420, 40, 170, '#3a3d42')]
    if window_lit:
        g.append('<circle cx="155" cy="-165" r="160" fill="url(#fire)" opacity="0.5"/>')
    if smoke:
        for k in range(6):
            d = (k * 50 + t * 40) % 300
            g.append(f'<circle cx="{180 + d * 0.3 + 10 * math.sin(t + k):.0f}" cy="{-430 - d:.0f}" r="{24 + d * 0.15:.0f}" fill="#c8ccd2" opacity="{0.55 * (1 - d / 300):.2f}"/>')
    if claws > 0:
        for k in range(4):
            g.append(f'<path d="M{-40 + k * 26},{-340} L{-50 + k * 26},{-340 + 230 * claws:.0f}" stroke="#1a0e08" stroke-width="9" stroke-linecap="round"/>')
    g.append('</g>')
    return ''.join(g)


def tracks(kind, x0, y0, x1, y1, n=9, t_reveal=1.0):
    g = []
    for i in range(n):
        f = i / max(1, n - 1)
        if f > t_reveal:
            break
        x, y = x0 + (x1 - x0) * f, y0 + (y1 - y0) * f
        s = 1 - 0.75 * f
        side = 1 if i % 2 else -1
        if kind == 'bear':
            g.append(f'<g transform="translate({x + side * 26 * s:.0f} {y:.0f}) scale({s:.2f})"><ellipse rx="34" ry="42" fill="#a9b4bd"/>'
                     + ''.join(f'<circle cx="{-26 + j * 13}" cy="-50" r="8" fill="#a9b4bd"/>' for j in range(5))
                     + ''.join(f'<path d="M{-26 + j * 13},-58 l0,-16" stroke="#7a8590" stroke-width="3"/>' for j in range(5)) + '</g>')
        else:
            g.append(f'<g transform="translate({x + side * 18 * s:.0f} {y:.0f}) scale({s:.2f})"><ellipse rx="14" ry="30" fill="#a9b4bd"/>'
                     + ''.join(f'<circle cx="{-10 + j * 5}" cy="-36" r="4" fill="#a9b4bd"/>' for j in range(5)) + '</g>')
    return ''.join(g)


def ext(t, sky='night', snow=0.6, smoke=True, window_lit=True, extra=''):
    g = [rect(0, 0, W, H, f'url(#{sky}sky)')]
    if sky == 'night':
        g.append('<circle cx="1600" cy="160" r="50" fill="#e8ecf2" opacity="0.8"/>')
    g.append(forest(520, night=(sky == 'night')))
    g.append(rect(0, 640, W, 440, '#dfe7ec') + '<polygon points="0,1080 1920,1080 1120,640 800,640" fill="#eef3f6"/>')
    g.append(dugout(960, 760, 0.95, smoke=smoke, window_lit=window_lit, t=t))
    g.append(extra)
    if snow > 0:
        g.append(snowfall(t, n=int(140 * snow), speed=80 + 300 * snow, drift=60 + 500 * snow, size=3 + 2 * snow))
    if sky == 'night':
        g.append(rect(0, 0, W, H, '#05070f', extra='opacity="0.25"'))
    return ''.join(g)


# ---------------------------------------------------------------- землянка внутри (перспектива)

def interior(t, lamp=1.0, damper=False, clothes=False, pot=False, radio_on=False, paper=False, door_shake=0.0, claws=0.0, bullets=0):
    g = [rect(0, 0, W, H, '#3a2818'),
         '<polygon points="0,1080 1920,1080 1340,780 580,780" fill="#5a3e28"/>',
         ''.join(f'<line x1="{580 + i * 95}" y1="780" x2="{-300 + i * 280}" y2="1080" stroke="#3e2a1a" stroke-width="4"/>' for i in range(9)),
         '<polygon points="0,0 1920,0 1340,260 580,260" fill="#2a1c10"/>',
         ''.join(f'<line x1="{580 + i * 95}" y1="260" x2="{-300 + i * 280}" y2="0" stroke="#1e140a" stroke-width="10"/>' for i in range(9)),
         '<polygon points="0,0 580,260 580,780 0,1080" fill="#4a3220"/>', '<polygon points="1920,0 1340,260 1340,780 1920,1080" fill="#45301e"/>']
    for k in range(9):  # брёвна на стенах
        y0 = 260 + k * 58
        g.append(f'<line x1="580" y1="{y0}" x2="0" y2="{y0 * 1.9 - 494:.0f}" stroke="#2e1f12" stroke-width="7"/>'
                 f'<line x1="1340" y1="{y0}" x2="1920" y2="{y0 * 1.9 - 494:.0f}" stroke="#2e1f12" stroke-width="7"/>')
    g.append(rect(580, 260, 760, 520, '#4e3622') + ''.join(rect(580, 260 + k * 58, 760, 7, '#2e1f12') for k in range(9)))
    # дверь в дальней стене
    sh = door_shake * 6 * math.sin(t * 60)
    g.append(f'<g transform="translate({sh:.1f} 0)">' + rect(860, 420, 200, 360, '#3a2818') + rect(860, 420, 200, 360, 'none', extra='stroke="#1a0e06" stroke-width="10"')
             + rect(1030, 580, 60, 20, '#8a8f96', rx=6) + '</g>')
    if claws:
        for k in range(4):
            g.append(f'<path d="M{900 + k * 30},440 L{892 + k * 30},{440 + 200 * claws:.0f}" stroke="#d8c8a8" stroke-width="5" opacity="0.8"/>')
    # окошко
    g.append(rect(1150, 420, 110, 80, '#0b1226') + rect(1150, 420, 110, 80, 'none', extra='stroke="#1a0e06" stroke-width="8"'))
    # нары слева
    g.append('<polygon points="0,700 520,640 520,720 0,820" fill="#6b4a2e"/><polygon points="0,820 520,720 520,760 0,880" fill="#4a3220"/>')
    g.append('<polygon points="60,690 420,650 420,690 60,740" fill="#8a3a2a"/>')
    # печка справа
    g.append(rect(1380, 640, 260, 260, '#2a2c30', rx=12) + rect(1420, 700, 180, 110, '#141518', rx=8) + rect(1480, 120, 40, 520, '#3a3d42'))
    fl = 0.8 + 0.2 * math.sin(t * 9) * math.sin(t * 3.3)
    g.append(rect(1430, 720, 160, 80, '#ff7a2a', rx=6, extra=f'opacity="{0.8 * fl:.2f}"')
             + f'<circle cx="1510" cy="760" r="520" fill="url(#fire)" opacity="{0.6 * fl * lamp:.2f}"/>')
    g.append(rect(1466, 300 if not damper else 290, 68, 14, '#8a8f96' if not damper else '#e8463c', rx=4))
    if pot:
        g.append(rect(1420, 600, 110, 50, '#6a6e75', rx=8) + rect(1414, 596, 122, 12, '#8a8f96', rx=6))
        for k in range(3):
            d = (t * 40 + k * 30) % 90
            g.append(f'<circle cx="{1470 + 8 * math.sin(t + k):.0f}" cy="{590 - d:.0f}" r="{10 + d * 0.1:.0f}" fill="#fff" opacity="{0.4 * (1 - d / 90):.2f}"/>')
    if clothes:
        g.append('<path d="M1330,200 L1700,240" stroke="#2a1c10" stroke-width="5"/>')
        for k, (c, w) in enumerate([('#8a2a2a', 70), ('#d8d0c0', 50), ('#5a6a3a', 110), ('#d8d0c0', 50), ('#3a3d42', 80)]):
            x = 1360 + k * 68
            g.append(f'<path d="M{x},{204 + k * 4} l{w / 2},{90 + k * 6} l{-w},0 z" fill="{c}" transform="rotate({4 * math.sin(t * 2 + k):.1f} {x} {204 + k * 4})"/>')
    # стол со свечой/листом
    g.append(rect(640, 820, 420, 30, '#6b4a2e') + rect(670, 850, 24, 200, '#4a3220') + rect(1006, 850, 24, 200, '#4a3220'))
    if paper:
        g.append(f'<g transform="translate(800 806) rotate(-6)">' + rect(-80, -10, 160, 16, '#f4ecd8') + '</g>')
    if radio_on is not None:
        g.append(rect(1180, 560, 140, 90, '#4a4f3a', rx=10) + '<circle cx="1216" cy="606" r="22" fill="#2a2c20"/>' + rect(1250, 580, 50, 14, '#e9c46a' if radio_on else '#6a6a5a', rx=4)
                 + '<path d="M1300,560 L1330,480" stroke="#2a2a2a" stroke-width="4"/>')
        if radio_on:
            for k in range(3):
                r = 30 + k * 26 + (t * 50 % 26)
                g.append(f'<path d="M{1330 + r * 0.3:.0f},{560 - r:.0f} a{r:.0f},{r:.0f} 0 0 1 {r * 0.8:.0f},{r * 0.9:.0f}" stroke="#fff" stroke-width="4" fill="none" opacity="{0.5 - k * 0.14:.2f}"/>')
    for i in range(bullets):
        g.append(rect(700 + i * 34, 790, 14, 34, '#c9a43a', rx=5) + rect(700 + i * 34, 790, 14, 10, '#8a6a2a', rx=4))
    if lamp < 1:
        g.append(rect(0, 0, W, H, '#000', extra=f'opacity="{0.75 * (1 - lamp):.2f}"'))
    return ''.join(g)


def rifle(x, y, s=1.0, ang=-30):
    return (f'<g transform="translate({x} {y}) rotate({ang}) scale({s})">' + rect(-20, -8, 300, 16, '#2a2a2e', rx=6) + rect(-140, -16, 140, 32, '#6b4a2e', rx=10) + '</g>')


# ---------------------------------------------------------------- прочие сцены

def blizzard(t, rope=True, lost=False):
    g = [rect(0, 0, W, H, '#cfd8de'), rect(0, 600, W, 480, '#e6ecf0')]
    if rope:
        g.append('<path d="M120,620 Q960,700 1800,640" stroke="#8a5a2b" stroke-width="10" fill="none"/>')
        g.append(rect(1700, 560, 180, 110, '#6b4a2e') + ''.join(f'<circle cx="{1720 + i * 36}" cy="{600 + (i % 2) * 30}" r="16" fill="#8a6a4a"/>' for i in range(5)))
    x = 300 + 1100 * ease((t % 9) / 9) if not lost else 900 + 80 * math.sin(t)
    g.append(f'<g opacity="0.75">{me(x, 1000, 0.75, mouth="line", brows="worried", arms=(8, (60, -470)) if rope else (40, -40))}</g>')
    g.append(rect(0, 0, W, H, '#f2f5f7', extra='opacity="0.45"'))
    random.seed(5)
    for _ in range(160):
        y0 = random.uniform(0, H)
        x0 = random.uniform(0, W)
        x = (x0 + t * 1600) % (W + 200) - 100
        g.append(f'<line x1="{x:.0f}" y1="{y0:.0f}" x2="{x - 60:.0f}" y2="{y0 + 12:.0f}" stroke="#fff" stroke-width="{random.uniform(2, 5):.1f}" opacity="0.8"/>')
    return ''.join(g)


def bear(x, y, s, eyes=True, rear=False):
    g = [f'<g transform="translate({x} {y}) scale({s})">']
    if not rear:
        g.append('<ellipse cx="0" cy="-160" rx="260" ry="150" fill="#3a2414"/>' + rect(-200, -90, 70, 100, '#2e1c10', rx=30) + rect(120, -90, 70, 100, '#2e1c10', rx=30)
                 + '<circle cx="230" cy="-230" r="100" fill="#3a2414"/><circle cx="210" cy="-320" r="34" fill="#3a2414"/><circle cx="290" cy="-310" r="34" fill="#3a2414"/>'
                 + '<ellipse cx="320" cy="-200" rx="50" ry="36" fill="#5a3a24"/><circle cx="356" cy="-204" r="12" fill="#111"/>')
        if eyes:
            g.append('<circle cx="250" cy="-250" r="9" fill="#ffd27a"/>')
    else:
        g.append('<ellipse cx="0" cy="-330" rx="150" ry="260" fill="#3a2414"/><circle cx="0" cy="-620" r="100" fill="#3a2414"/>'
                 '<circle cx="-70" cy="-700" r="34" fill="#3a2414"/><circle cx="70" cy="-700" r="34" fill="#3a2414"/>'
                 '<path d="M-130,-450 L-260,-620 M130,-450 L260,-620" stroke="#3a2414" stroke-width="70" stroke-linecap="round"/>')
        if eyes:
            g.append('<circle cx="-34" cy="-630" r="10" fill="#ffd27a"/><circle cx="34" cy="-630" r="10" fill="#ffd27a"/>')
    g.append('</g>')
    return ol(''.join(g))


def s_forest_bear(t):
    g = [rect(0, 0, W, H, 'url(#nightsky)'), forest(560), rect(0, 700, W, 380, '#c9d2d8')]
    k = ease(t / 4)
    g.append(bear(300 + 400 * k, 900, 0.9))
    g.append(snowfall(t, 80, 120, 80) + rect(0, 0, W, H, '#05070f', extra='opacity="0.35"'))
    return ''.join(g)


def s_roof(t):
    g = [interior(t, lamp=0.7)]
    for k in range(10):
        d = (t * 300 + k * 90) % 700
        g.append(f'<circle cx="{700 + k * 60}" cy="{260 + d:.0f}" r="5" fill="#2a1a10" opacity="0.8"/>')
    if (t % 1.4) < 0.25:
        g.append(rect(0, 0, W, H, '#000', extra='opacity="0.15"'))
    return ''.join(g)


def s_snow_hand(t):
    k = ease(t / 1.0)
    g = [rect(0, 0, W, H, '#2a1c10'), '<circle cx="960" cy="700" r="700" fill="url(#fire)" opacity="0.4"/>',
         ol(f'<g transform="translate(960 {900 - 200 * k:.0f})"><ellipse rx="230" ry="130" fill="#f1c6a0"/>'
            + '<ellipse cx="0" cy="-60" rx="180" ry="80" fill="#f4f8fb"/>' + ''.join(f'<circle cx="{-120 + i * 60}" cy="{-80 - (i % 2) * 20}" r="30" fill="#ffffff"/>' for i in range(5)) + '</g>')]
    return ''.join(g)


def s_chop(t, sweat=False):
    sw = math.sin(t * 4)
    g = [ext(t, sky='day', snow=0.1, window_lit=False), rect(1200, 900, 160, 60, '#6b4a2e', rx=10)]
    g.append(me(1100, 1060, 0.85, mouth='line' if not sweat else 'o', brows='worried', extras=('zip', 'sweat') if sweat else ('zip',),
                arms=((140 + 120 * sw, -400), (180 + 120 * sw, -380))))
    g.append(f'<g transform="rotate({-60 + 80 * (sw + 1) / 2:.0f} 1240 700)"><path d="M1240,700 L1400,560" stroke="#6b4a2e" stroke-width="16"/>' + rect(1380, 520, 60, 70, '#8a8f96', rx=6) + '</g>')
    if sweat:
        for k in range(4):
            d = (t * 60 + k * 30) % 100
            g.append(f'<circle cx="{1080 + k * 14}" cy="{430 - d:.0f}" r="{12 + d * 0.1:.0f}" fill="#fff" opacity="{0.5 * (1 - d / 100):.2f}"/>')
    return ''.join(g)


def s_barrel(t):
    g = [ext(t, sky='night', snow=0.15), rect(1500, 760, 150, 200, '#5a5f66', rx=14) + rect(1490, 750, 170, 22, '#7a8088', rx=8)]
    g.append(me(1380, 1000, 0.7, mouth='line', brows='worried', look=(14, 0)))
    return ''.join(g)


def s_barefoot(t):
    g = [rect(0, 0, W, H, 'url(#daysky)'), forest(480, night=False), rect(0, 600, W, 480, '#f4f8fb'), '<polygon points="0,1080 1920,1080 1100,600 820,600" fill="#ffffff"/>',
         tracks('bare', 960, 940, 980, 620, n=12, t_reveal=min(1, t / 2)).replace('#a9b4bd', '#7f8c99'),
         '<circle cx="1500" cy="200" r="90" fill="#fff6d8" opacity="0.9"/>', rect(0, 0, W, H, '#fff', extra='opacity="0.08"')]
    return ''.join(g)


def s_bear_tracks(t):
    return (rect(0, 0, W, H, '#dfe7ec') + rect(0, 0, W, 300, '#3a2818') + rect(820, 0, 280, 300, '#2a1c10')
            + tracks('bear', 960, 900, 1000, 360, n=7, t_reveal=min(1, t / 1.5)).replace('#a9b4bd', '#7f8c99') + snowfall(t, 40, 40, 20, op=0.6))


def s_radio_close(t):
    g = [rect(0, 0, W, H, '#1a120a'), '<circle cx="960" cy="560" r="700" fill="url(#fire)" opacity="0.25"/>',
         rect(560, 300, 800, 480, '#4a4f3a', rx=40), '<circle cx="770" cy="560" r="150" fill="#2a2c20"/>',
         ''.join(f'<circle cx="{770 + dx}" cy="{560 + dy}" r="14" fill="#1a1c14"/>' for dx in (-60, 0, 60) for dy in (-60, 0, 60)),
         rect(980, 400, 300, 80, '#e9c46a', rx=10), f'<rect x="{1000 + 120 * (1 + math.sin(t)):.0f}" y="392" width="8" height="96" fill="#c0392b"/>',
         '<path d="M1300,300 L1420,90" stroke="#2a2a2a" stroke-width="10"/>']
    for k in range(3):
        r = 60 + k * 50 + (t * 80 % 50)
        g.append(f'<path d="M{1420 + r * 0.3:.0f},{200 - r:.0f} a{r:.0f},{r:.0f} 0 0 1 {r * 0.8:.0f},{r * 0.9:.0f}" stroke="#fff" stroke-width="6" fill="none" opacity="{0.5 - k * 0.14:.2f}"/>')
    return ''.join(g)


def s_heli(t):
    k = ease(t / 6)
    g = [rect(0, 0, W, H, 'url(#daysky)'), forest(520, night=False), rect(0, 640, W, 440, '#eef3f6'),
         '<path d="M0,760 Q600,700 1200,780 T1920,740 L1920,820 Q1200,860 600,800 T0,840 Z" fill="#9fb8c8"/>']
    hx, hy = 700 + 1100 * k, 300 - 160 * k
    g.append(f'<g transform="translate({hx:.0f} {hy:.0f}) scale({1 - 0.5 * k:.2f})">' + '<ellipse rx="150" ry="70" fill="#3a5a7a"/>' + rect(100, -20, 220, 26, '#3a5a7a', rx=10)
             + f'<line x1="{-200 * math.cos(t * 20):.0f}" y1="-80" x2="{200 * math.cos(t * 20):.0f}" y2="-80" stroke="#222" stroke-width="10"/>' + rect(-10, -80, 20, 20, '#222')
             + '<ellipse cx="-70" cy="-10" rx="50" ry="30" fill="#9fd3ff"/></g>')
    g.append(me(500, 1080, 0.95, mouth='line', brows='worried', look=(16, -6), extras=('zip', 'backpack')))
    g.append(snowfall(t, 30, 30, 10, op=0.6))
    return ''.join(g)


def s_return(t):
    k = ease(t / 4)
    g = [rect(0, 0, W, H, 'url(#dawnsky)'), forest(520, night=False), rect(0, 640, W, 440, '#f2e6dc'), dugout(1400, 760, 0.8, smoke=True, t=t)]
    g.append(matvey(300 + 600 * k, 1060, 0.85, arms=(30, -30)))
    g.append(rect(160 + 600 * k, 1050, 300, 12, '#8a5a2b', rx=4))
    return ''.join(g)


def s_claws_high(t):
    k = ease(t / 1.5)
    return (rect(0, 0, W, H, 'url(#dawnsky)') + rect(0, 0, W, H, '#5a3e28', extra='opacity="0.0"')
            + f'<g transform="translate(960 {1400 - 300 * k:.0f}) scale(2.2)">' + dugout(0, 0, 1.0, smoke=False, window_lit=False, claws=1.0) + '</g>'
            + me(560, 1080, 0.9, mouth='o', brows='worried', look=(10, -8)))


def s_whisper(t):
    g = [interior(t, lamp=0.6, door_shake=0.2)]
    if t > 0.4:
        g.append(f'<text x="960" y="380" {FAM} font-style="italic" font-weight="700" font-size="56" fill="#ddd" text-anchor="middle" '
                 f'opacity="{0.5 + 0.3 * math.sin(t * 3):.2f}">«Открой. Я вернулся…»</text>')
    return ''.join(g)


def notepad(t, num, lines, title=False):
    k = ease(t / 0.35)
    y = 540 + 700 * (1 - k)
    g = [rect(0, 0, W, H, '#1a120a'), '<circle cx="960" cy="540" r="800" fill="url(#fire)" opacity="0.18"/>',
         f'<g transform="translate(960 {y:.0f}) rotate({-3 + 2 * (1 - k):.2f})" filter="url(#shadow)">', rect(-560, -430, 1120, 860, '#f6f1e3', rx=10)]
    for i in range(11):
        g.append(f'<line x1="-560" y1="{-300 + i * 66}" x2="560" y2="{-300 + i * 66}" stroke="#a9c4e0" stroke-width="3"/>')
    g.append('<line x1="-440" y1="-430" x2="-440" y2="430" stroke="#e8a0a0" stroke-width="4"/>')
    for i in range(12):
        g.append(f'<ellipse cx="{-500 + i * 92}" cy="-438" rx="16" ry="34" fill="none" stroke="#7a8088" stroke-width="7"/><circle cx="{-500 + i * 92}" cy="-400" r="10" fill="#1a120a"/>')
    if title:
        g.append(f'<text x="-400" y="-180" {HAND} font-size="110" fill="#1d2b4a">Правила</text><text x="-400" y="-50" {HAND} font-size="110" fill="#1d2b4a">зимовья</text>')
        kk = ease((t - 0.6) / 0.3)
        g.append(f'<text x="-400" y="150" {HAND} font-size="96" fill="#c0392b" opacity="{kk:.2f}">— дед Матвей</text>')
    else:
        g.append(f'<text x="-400" y="-230" {HAND} font-size="120" fill="#c0392b">Правило №{num}</text>'
                 f'<path d="M-400,-200 q300,-24 640,0" stroke="#c0392b" stroke-width="6" fill="none"/>')
        for i, ln in enumerate(lines):
            kk = ease((t - 0.45 - 0.22 * i) / 0.3)
            g.append(f'<text x="-400" y="{-60 + i * 130}" {HAND} font-size="92" fill="#1d2b4a" opacity="{kk:.2f}">{ln}</text>')
    g.append('</g>')
    return ''.join(g)


RULES = {1: ['Не гаси печь ночью,', 'но заслонку не закрывай', 'до конца'], 2: ['Не ешь снег.', 'Только растопленный', 'на огне'],
         3: ['Медведь не спит — шатун.', 'Свежие следы у двери —', 'не выходи'], 4: ['В метель — не дальше', 'верёвки'],
         5: ['На морозе', 'не потей'], 6: ['Зовут по имени', 'в метель —', 'не отвечай'], 7: ['Суши одежду.', 'Не спи в мокром'],
         8: ['Объедки — не у', 'землянки'], 9: ['Следы босых ног —', 'не иди по ним'], 10: ['Спроси деда,', 'сколько патронов', 'он брал']}


def s_title(t):
    k1, k2 = ease((t - 0.05) / 0.3), ease((t - 0.5) / 0.3)
    g = [ext(t, sky='night', snow=0.7), rect(0, 0, W, H, '#000', extra='opacity="0.5"')]
    if k1 > 0:
        g.append(f'<g transform="translate(960 460) scale({1.3 - 0.3 * k1:.3f})" opacity="{k1:.2f}"><text {FONT} font-size="120" fill="#fff" text-anchor="middle" filter="url(#shadow)">ПРАВИЛА ЗИМОВЬЯ</text></g>')
    if k2 > 0:
        g.append(f'<g transform="translate(960 600) rotate(-2) scale({1.6 - 0.6 * k2:.3f})" opacity="{k2:.2f}" filter="url(#shadow)">'
                 f'<rect x="-480" y="-66" width="960" height="110" rx="14" fill="#e8463c"/><text y="14" {FONT} font-size="66" fill="#fff" text-anchor="middle">В СИБИРСКОЙ ТАЙГЕ</text></g>')
    return ''.join(g)


def s_co(t):
    g = [interior(t, lamp=0.85, damper=True), rect(0, 0, W, H, '#6a5a8a', extra=f'opacity="{0.15 + 0.1 * math.sin(t * 2):.2f}"')]
    g.append(me(420, 1150, 1.0, eyes='closed' if (t % 2.2) > 1.2 else 'see', mouth='line', brows='worried', look=(6, 6)))
    return ''.join(g)


def s_co_card(t):
    k = ease(t / 0.3)
    return (rect(0, 0, W, H, '#0d0d10') + f'<g opacity="{k:.2f}"><text x="960" y="470" {FONT} font-size="110" fill="#fff" text-anchor="middle">УГАРНЫЙ ГАЗ</text>'
            f'<text x="960" y="580" {FONT} font-size="56" fill="#e9a23b" text-anchor="middle">НЕТ ЦВЕТА • НЕТ ЗАПАХА • УСЫПЛЯЕТ</text></g>')


def outro(t):
    body = gen.s13_outro()
    return f'<g opacity="{ease(t / 0.5):.2f}">{body}</g>'


# ---------------------------------------------------------------- камера, HUD, субтитры

def camera(body, move, t, Tt, shake=0.0):
    (x0, y0, z0), (x1, y1, z1) = move
    e = ease(t / max(Tt, 0.01))
    z = z0 + (z1 - z0) * e
    cx, cy = x0 + (x1 - x0) * e, y0 + (y1 - y0) * e
    hw, hh = 960 / z, 540 / z
    cx, cy = min(max(cx, hw), W - hw), min(max(cy, hh), H - hh)
    if shake:
        a = shake * math.exp(-t / 0.5)
        cx += a * 18 * math.sin(t * 61)
        cy += a * 12 * math.sin(t * 47)
    return f'<g transform="translate(960 540) scale({z:.4f}) translate({-cx:.1f} {-cy:.1f})">{body}</g>'


def chip(text):
    w = len(text) * 24 + 60
    return (f'<g transform="translate(60 60)" filter="url(#shadow)"><rect x="0" y="0" width="{w}" height="64" rx="14" fill="#fff" stroke="#141218" stroke-width="5"/>'
            f'<text x="30" y="45" {FONT} font-size="36" fill="#141218">{text}</text></g>')


WORDS = [(AL.time_of_char(m.start()), m.group()) for m in re.finditer(r'\S+', TEXT)]
CHUNKS, _c = [], []
for _w in WORDS:
    _c.append(_w)
    if len(_c) >= 5 or sum(len(w) for _, w in _c) > 26 or re.search(r'[.!?…—:,»]$', _w[1]):
        CHUNKS.append(_c)
        _c = []
if _c:
    CHUNKS.append(_c)
CH_T = [c[0][0] for c in CHUNKS]


def subtitle(tg):
    import bisect
    i = bisect.bisect_right(CH_T, tg + 0.05) - 1
    if i < 0:
        return ''
    ch = CHUNKS[i]
    end = CHUNKS[i + 1][0][0] if i + 1 < len(CHUNKS) else ch[-1][0] + 1.5
    if tg >= end:
        return ''
    words = [w.upper() for _, w in ch]
    spans = ''.join(f'<tspan fill="{"#ffd633" if t0 <= tg else "#ffffff"}">{w}</tspan>' + (' ' if j < len(words) - 1 else '')
                    for j, ((t0, _), w) in enumerate(zip(ch, words)))
    return (f'<text x="960" y="1010" {FONT} font-size="56" text-anchor="middle" stroke="#000" stroke-width="11" paint-order="stroke" '
            f'stroke-linejoin="round" xml:space="preserve">{spans}</text>')


# ---------------------------------------------------------------- монтаж

IN = ((960, 540, 1.0), (960, 540, 1.08))
OUTM = ((960, 540, 1.08), (960, 540, 1.0))
STILL = ((960, 540, 1.0), (960, 540, 1.0))


def Z(cx, cy, z):
    return ((cx, cy, z), (cx, cy, z * 1.08))


def scene(name, **kw):
    return (name, kw)


SCENES = {
    'door': lambda t, kw: interior(t, lamp=0.75, door_shake=kw.get('shake', 0.6), claws=kw.get('claws', 0)) + me(1560, 1250, 1.15, mouth='line', brows='worried', look=(-14, -4), arms=(60, -20)) + rifle(1450, 760, 1.0, -150),
    'title': lambda t, kw: s_title(t),
    'heli': lambda t, kw: s_heli(t),
    'matvey': lambda t, kw: interior(t, paper=kw.get('paper', False)) + matvey(960, 1240, 1.25, mouth='line' if not kw.get('talk') else 'open'),
    'ext': lambda t, kw: ext(t, **kw),
    'ext_tracks': lambda t, kw: ext(t, sky='day', snow=0.05, extra=tracks('bear', 1000, 1060, 960, 820, n=6)),
    'ext_bare': lambda t, kw: ext(t, sky='day', snow=0.0, extra=tracks('bare', 1000, 1060, 1500, 700, n=10)),
    'interior': lambda t, kw: interior(t, **{k: v for k, v in kw.items() if k != 'hero'}) + (me(420, 1150, 1.0, mouth='line', brows='worried', look=(10, 0)) if kw.get('hero', True) else ''),
    'co': lambda t, kw: s_co(t), 'co_card': lambda t, kw: s_co_card(t),
    'snow_hand': lambda t, kw: s_snow_hand(t),
    'bear_tracks': lambda t, kw: s_bear_tracks(t), 'forest_bear': lambda t, kw: s_forest_bear(t),
    'roof': lambda t, kw: s_roof(t) + me(420, 1150, 1.0, mouth='o', brows='worried', look=(0, -8)) + rifle(320, 760, 1.0, -60),
    'blizzard': lambda t, kw: blizzard(t, **kw),
    'chop': lambda t, kw: s_chop(t, **kw),
    'whisper': lambda t, kw: s_whisper(t) + me(420, 1150, 1.0, mouth='line', brows='worried', look=(14, 0)),
    'barrel': lambda t, kw: s_barrel(t),
    'barefoot': lambda t, kw: s_barefoot(t),
    'radio': lambda t, kw: s_radio_close(t),
    'return': lambda t, kw: s_return(t),
    'bullets': lambda t, kw: interior(t, bullets=7) + matvey(1500, 1240, 1.1, mouth='line'),
    'claws': lambda t, kw: s_claws_high(t),
    'bear_rear': lambda t, kw: rect(0, 0, W, H, 'url(#nightsky)') + forest(560) + rect(0, 700, W, 380, '#c9d2d8') + bear(960, 1000, 0.8, rear=True) + snowfall(t, 120, 300, 300),
    'outro': lambda t, kw: outro(t),
}
for _n in range(1, 11):
    SCENES[f'rule{_n}'] = (lambda n: (lambda t, kw: notepad(t, n, RULES[n])))(_n)
SCENES['rules_title'] = lambda t, kw: notepad(t, 0, [], title=True)

SHOTS = [
    (0, 'door', ((960, 600, 1.25), (960, 560, 1.1)), {'flags': {'shake': 0.4}}),
    ('Ты сидишь, вцепившись', 'door', Z(960, 560, 1.6), {'kw': {'claws': 1.0}}),
    ('А ведь неделю назад', 'heli', IN, {}),
    ('Правила зимовья в сибирской', 'title', STILL, {}),
    ('Тебе восемнадцать', 'heli', ((600, 700, 1.4), (900, 600, 1.1)), {}),
    ('Хозяин участка', 'matvey', IN, {}),
    ('Его дом — землянка', 'ext', IN, {'kw': {'sky': 'day', 'snow': 0.1}}),
    ('Внутри пахнет', 'interior', OUTM, {'kw': {'hero': False}}),
    ('В первое же утро', 'matvey', Z(960, 480, 1.4), {'kw': {'paper': True}}),
    ('«Это правила', 'rules_title', STILL, {}),
    ('Он надевает лыжи', 'ext', OUTM, {'kw': {'sky': 'night', 'snow': 0.6}}),
    ('Правило номер один', 'rule1', STILL, {}),
    ('Первая ночь', 'interior', IN, {'kw': {'damper': True}}),
    ('Через час начинает', 'co', IN, {}),
    ('И вдруг вспоминаешь', 'rule1', STILL, {}),
    ('Ты на четвереньках', 'interior', Z(1500, 400, 1.6), {'kw': {'damper': False}}),
    ('Это угарный газ', 'co_card', STILL, {}),
    ('С этой ночи', 'interior', OUTM, {}),
    ('Правило номер два', 'rule2', STILL, {}),
    ('Второй день', 'ext', IN, {'kw': {'sky': 'day', 'snow': 0.9}}),
    ('Снег лежит прямо', 'snow_hand', STILL, {}),
    ('Дед Матвей знал', 'interior', IN, {}),
    ('Ты набиваешь снегом', 'interior', Z(1470, 620, 1.7), {'kw': {'pot': True}}),
    ('Правило номер три', 'rule3', STILL, {}),
    ('Утром метель на час', 'ext', IN, {'kw': {'sky': 'day', 'snow': 0.05}}),
    ('Прямо у порога', 'bear_tracks', IN, {}),
    ('Медведи зимой спят', 'forest_bear', IN, {}),
    ('Шатун не боится', 'bear_rear', IN, {}),
    ('Ты медленно закрываешь', 'door', Z(960, 600, 1.3), {'kw': {'shake': 0}}),
    ('А ночью ты слышишь', 'roof', IN, {}),
    ('Потом шаги стихают', 'door', Z(960, 560, 1.5), {'kw': {'shake': 0.8, 'claws': 0.6}}),
    ('Ты сидишь с ружьём', 'door', OUTM, {'kw': {'shake': 0}}),
    ('Правило номер четыре', 'rule4', STILL, {}),
    ('Дрова заканчиваются', 'ext', IN, {'kw': {'sky': 'day', 'snow': 0.3}}),
    ('Ты выходишь, и метель', 'blizzard', STILL, {'kw': {'rope': False, 'lost': True}}),
    ('И тут ты нащупываешь', 'blizzard', IN, {'kw': {'rope': True}}),
    ('Правило номер пять', 'rule5', STILL, {}),
    ('Ты колешь дрова', 'chop', IN, {}),
    ('Через десять минут', 'chop', Z(1100, 600, 1.5), {'kw': {'sweat': True}}),
    ('Ты возвращаешься в землянку', 'interior', IN, {'kw': {'clothes': True}}),
    ('Правило номер шесть', 'rule6', STILL, {}),
    ('Третья ночь', 'ext', IN, {'kw': {'sky': 'night', 'snow': 1.0}}),
    ('А потом голос', 'whisper', IN, {}),
    ('Ты уже тянешься', 'door', Z(1040, 590, 1.8), {'kw': {'shake': 0.2}}),
    ('Утром у двери', 'ext_bare', IN, {}),
    ('Правило номер семь', 'rule7', STILL, {}),
    ('После колки дров', 'interior', IN, {}),
    ('Но дед написал: суши', 'interior', Z(1500, 260, 1.7), {'kw': {'clothes': True}}),
    ('Сухая одежда держит', 'interior', OUTM, {'kw': {'clothes': True, 'lamp': 0.6}}),
    ('Правило номер восемь', 'rule8', STILL, {}),
    ('Ты варишь рыбу', 'interior', Z(1470, 620, 1.5), {'kw': {'pot': True}}),
    ('Но запах еды', 'forest_bear', IN, {}),
    ('Дед держит все объедки', 'barrel', IN, {}),
    ('А ночью из леса', 'bear_rear', OUTM, {}),
    ('Правило номер девять', 'rule9', STILL, {}),
    ('Четвёртое утро', 'ext', IN, {'kw': {'sky': 'day', 'snow': 0.0}}),
    ('От двери землянки', 'barefoot', IN, {}),
    ('Ты не идёшь по следам', 'interior', OUTM, {}),
    ('Правило номер десять', 'rule10', STILL, {}),
    ('На закате пятого', 'door', IN, {'kw': {'shake': 0.3}}),
    ('Ты стоишь у засова', 'interior', Z(760, 800, 1.5), {}),
    ('За дверью тишина', 'door', Z(960, 560, 1.6), {'kw': {'shake': 0}}),
    ('Дед никогда не называл', 'door', Z(960, 560, 1.3), {'kw': {'shake': 1.0}, 'flags': {'shake': 0.8}}),
    ('И тут старая рация', 'radio', IN, {}),
    ('Ты смотришь на дверь', 'door', Z(960, 560, 1.5), {'kw': {'shake': 0.8, 'claws': 1.0}}),
    ('Через два дня', 'return', IN, {}),
    ('Ты открываешь дверь', 'claws', STILL, {}),
    ('В тайге выживает', 'ext', OUTM, {'kw': {'sky': 'dawn', 'snow': 0.0}}),
    ('Это был AI protocol', 'outro', STILL, {}),
]
CHIPS = {1: 'НОЧЬ 1', 2: 'ДЕНЬ 2', 3: 'ДЕНЬ 3', 4: 'ДЕНЬ 3', 5: 'ДЕНЬ 3', 6: 'НОЧЬ 3', 7: 'ВЕЧЕР 3', 8: 'ВЕЧЕР 3', 9: 'ДЕНЬ 4', 10: 'ДЕНЬ 5'}
NOSUB = {'title', 'outro', 'rules_title', 'co_card'} | {f'rule{i}' for i in range(1, 11)}
MAX_SHOT = 6.0
POI = [(700, 600, 1.4), (1300, 600, 1.4), (960, 400, 1.5), (960, 700, 1.3)]
ALL_SIL = sorted(e for _, e in AL.P[1:-1])


def timeline():
    rows, sec = [], 0
    for k, img, mv, opt in SHOTS:
        t0 = 0.0 if k == 0 else T(k) - 0.08
        if img.startswith('rule') and img != 'rules_title':
            sec = int(img[4:])
        rows.append([t0, img, mv, opt, sec])
    for i in range(1, len(rows)):
        if rows[i][0] <= rows[i - 1][0] + 0.6:
            rows[i][0] = rows[i - 1][0] + 0.8
    out = []
    for i, (t, img, mv, opt, sec) in enumerate(rows):
        end = rows[i + 1][0] if i + 1 < len(rows) else TOTAL
        cuts = [t]
        while img not in NOSUB and end - cuts[-1] > MAX_SHOT + 1:
            c0 = cuts[-1]
            cand = [x - 0.1 for x in ALL_SIL if c0 + 3.0 < x < c0 + MAX_SHOT and x < end - 2.5]
            cuts.append(min(cand, key=lambda x: abs(x - (c0 + 4.5))) if cand else c0 + 4.5)
        cuts.append(end)
        for j in range(len(cuts) - 1):
            m = mv if j == 0 else (lambda p: ((p[0] - 40, p[1], p[2]), (p[0] + 40, p[1], p[2] * 1.06)))(POI[(i + j) % len(POI)])
            out.append(dict(f0=round(cuts[j] * FPS), f1=round(cuts[j + 1] * FPS), img=img, move=m, kw=opt.get('kw', {}),
                            flags=opt.get('flags', {}), sec=sec, t0=cuts[j] - t))
    return out


def frame_svg(sh, t, Tt):
    gen.ANIM, gen.NOW, gen.FLAGS, gen.TALK = True, t + sh['t0'], {}, set()
    body = SCENES[sh['img']](t + sh['t0'], sh['kw'])
    if sh['img'] not in NOSUB:
        body = camera(body, sh['move'], t, Tt, sh['flags'].get('shake', 0))
        if sh['sec']:
            body += chip(f"{CHIPS[sh['sec']]} · ПРАВИЛО {sh['sec']}")
    body += '' if sh['img'] in NOSUB else subtitle(sh['f0'] / FPS + t)
    return svg(EXTRA + body)


def seg_job(i, sh):
    n = sh['f1'] - sh['f0']
    out = os.path.join(SEG, f'{i:03d}.mp4')
    if os.path.exists(out):
        return
    d = os.path.join(FRAMES, f'{i:03d}')
    run(f'rm -rf "{d}"')
    os.makedirs(d)
    for k in range(n):
        with open(os.path.join(d, f'{k:04d}.svg'), 'w') as f:
            f.write(frame_svg(sh, k / FPS, n / FPS))
    run(f'node "{RENDER}" --jpg "{d}"')
    run(f'ffmpeg -v error -y -framerate {FPS} -i "{d}/%04d.jpg" -frames:v {n} -pix_fmt yuv420p -c:v libx264 -preset veryfast -crf 19 -r {FPS} "{out}"')
    run(f'rm -rf "{d}"')


def build_audio(path):
    n = int(TOTAL * sfx.SR)
    raw = subprocess.run(f'ffmpeg -v error -i "{VOICE}" -ac 1 -ar {sfx.SR} -f f32le -', shell=True, check=True, capture_output=True).stdout
    v = np.frombuffer(raw, dtype=np.float32).astype(np.float64)
    voice = np.zeros(n)
    voice[:min(len(v), n)] = v[:n]
    act = np.abs(voice) > 0.02 * np.abs(voice).max()
    vr = np.sqrt(np.mean(voice[act] ** 2))
    amb = np.zeros(n)

    def bed(a, b, fn, g, fi=1.0, fo=1.0, **kw):
        a, b = (T(a) if isinstance(a, str) else a), (T(b) if isinstance(b, str) else b)
        if b <= a:
            return
        x = sfx.fade(fn(b - a, **kw), fi, fo) * g * vr
        k = int(a * sfx.SR)
        amb[k:k + len(x)] += x[:n - k]

    def hit(t, fn, g, **kw):
        t = T(t) if isinstance(t, str) else t
        x = fn(**kw) * g * np.abs(voice).max()
        k = int(t * sfx.SR)
        amb[k:k + len(x)] += x[:max(0, n - k)]

    E = TOTAL
    bed(0, E, sfx.wind, 0.14, fi=1, fo=3)
    bed(0, E, sfx.drone, 0.06, fi=2, fo=3)
    bed('Правила зимовья в сибирской', E, sfx.music, 0.05, fi=2, fo=4)
    bed(0, 'А ведь неделю назад', sfx.fire, 0.08)
    for k in range(6):
        hit(1.0 + k * 1.4, sfx.rattle, 0.3)
    hit('Правила зимовья в сибирской', sfx.boom, 0.5)
    hit('А ведь неделю назад', sfx.whoosh, 0.25)
    bed('А ведь неделю назад', 'Правила зимовья в сибирской', sfx.engine, 0.12)
    for a, b in [('Первая ночь', 'Правило номер два'), ('Дед Матвей знал', 'Правило номер три'), ('Ты возвращаешься в землянку', 'Правило номер шесть'),
                 ('После колки дров', 'Правило номер восемь'), ('Ты варишь рыбу', 'Но запах еды')]:
        bed(a, b, sfx.fire, 0.08)
    bed('Через час начинает', 'Ты на четвереньках', sfx.heartbeat, 0.3, fi=0.3)
    hit('Это угарный газ', sfx.boom, 0.4)
    hit('Прямо у порога', sfx.boom, 0.4)
    bed('Медведи зимой спят', 'Ты медленно закрываешь', sfx.heartbeat, 0.2)
    hit('Шатун не боится', sfx.boom, 0.35)
    bed('А ночью ты слышишь', 'Правило номер четыре', sfx.heartbeat, 0.3, fi=0.3)
    for k in range(6):
        hit(T('Потом шаги стихают') + 1.0 + k * 1.3, sfx.rattle, 0.35)
    bed('Ты выходишь, и метель', 'Правило номер пять', sfx.wind, 0.5, fi=0.3)
    for k in range(8):
        hit(T('Ты колешь дрова') + 0.6 + k * 1.57, sfx.knock, 0.3, n=1)
    bed('Третья ночь', 'Утром у двери', sfx.wind, 0.35, fi=0.5)
    hit('Утром у двери', sfx.boom, 0.35)
    hit('А ночью из леса', sfx.boom, 0.4)
    hit('От двери землянки', sfx.boom, 0.35)
    hit('На закате пятого', sfx.knock, 0.6)
    bed('За дверью тишина', 'Дед никогда не называл', sfx.heartbeat, 0.35, fi=0.2)
    hit('Дед никогда не называл', sfx.boom, 0.55)
    for k in range(5):
        hit(T('Ты отступаешь от двери') + 1.0 + k * 0.9, sfx.knock, 0.5, n=2, period=0.25)
    bed('И тут старая рация', 'Ты смотришь на дверь', sfx.static, 0.18, fi=0.1)
    for k in range(4):
        hit(T('Ты смотришь на дверь') + 1.0 + k * 1.3, sfx.rattle, 0.35)
    hit('Ты открываешь дверь', sfx.boom, 0.5)
    hit('Это был AI protocol', sfx.glitch, 0.35)
    for k in ('один', 'два', 'три', 'четыре', 'пять', 'шесть', 'семь', 'восемь', 'девять', 'десять'):
        t = T(f'Правило номер {k}')
        hit(t - 0.5, sfx.whoosh, 0.35)
        hit(t, sfx.boom, 0.35)
    env = sfx.lp(np.abs(voice), 4, order=2)
    env = np.clip(env / (np.percentile(env[act], 60) + 1e-9), 0, 1)
    amb *= 1 - 0.5 * env
    mix = voice + amb
    mix /= np.abs(mix).max() * 1.05
    fo = int(2.0 * sfx.SR)
    mix[-fo:] *= np.linspace(1, 0, fo)
    subprocess.run(f'ffmpeg -v error -y -f s16le -ar {sfx.SR} -ac 1 -i - "{path}"', shell=True, input=(mix * 32767).astype('<i2').tobytes(), check=True)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    tl = timeline()
    if 'none' in sys.argv:
        for sh in tl:
            print(f"{sh['f0'] / FPS:7.2f}-{sh['f1'] / FPS:7.2f} {sh['img']}")
        print(len(tl), 'shots', round(TOTAL, 1))
        sys.exit()
    if 'preview' in sys.argv:
        d = os.path.join(OUT, 'preview')
        run(f'rm -rf "{d}"')
        os.makedirs(d)
        seen = set()
        for i, sh in enumerate(tl):
            key = (sh['img'], str(sh['kw']))
            if key in seen:
                continue
            seen.add(key)
            n = sh['f1'] - sh['f0']
            open(os.path.join(d, f'{i:03d}.svg'), 'w').write(frame_svg(sh, min(1.2, n / FPS / 2), n / FPS))
        run(f'node "{RENDER}" --jpg "{d}"')
        sys.exit()
    os.makedirs(SEG, exist_ok=True)
    os.makedirs(FRAMES, exist_ok=True)
    build_audio(os.path.join(OUT, 'mix.wav'))
    with ProcessPoolExecutor(4) as ex:
        list(ex.map(seg_job, range(len(tl)), tl))
    with open(os.path.join(SEG, 'list.txt'), 'w') as f:
        f.writelines(f"file '{os.path.join(SEG, f'{i:03d}.mp4')}'\n" for i in range(len(tl)))
    run(f'ffmpeg -v error -y -f concat -safe 0 -i "{SEG}/list.txt" -c copy "{OUT}/video_only.mp4"')
    run(f'ffmpeg -v error -y -i "{OUT}/video_only.mp4" -i "{OUT}/mix.wav" -af loudnorm=I=-16:TP=-1.5:LRA=11 -c:v copy -c:a aac -b:a 192k -ar 48000 -shortest -movflags +faststart "{OUT}/video.mp4"')
    print('ok', OUT + '/video.mp4')
