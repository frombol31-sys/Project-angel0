"""Длинный ролик 16:9 «Что если бы ты прожил по одному дню в каждой эпохе?» (AI Light Protocol), стиль 2.5D.
python3 art/eras/video/build.py [none|preview]   -> out/video.mp4
Озвучка — три файла (voice/part1..3.mp3), склеены в voice/voice.mp3 с паузой 0.5 с; синхронизация по каждой части.
"""
import base64
import bisect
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
from gen import FONT, FAM, W, H, rect, person, svg, shade  # noqa: E402
import sfx  # noqa: E402
import align  # noqa: E402

FPS = 25
OUT = os.path.join(HERE, 'out')
SEG = os.path.join(OUT, 'seg')
FRAMES = os.path.join(OUT, 'frames')
RENDER = os.path.join(ART, 'blind', 'video', 'render_frames.js')
VD = os.path.join(HERE, 'voice')
VOICE = os.path.join(VD, 'voice.mp3')
TEXT = open(os.path.join(os.path.dirname(HERE), 'voiceover.txt'), encoding='utf-8').read()
ICON = base64.b64encode(open(os.path.join(ART, 'light', 'icon_color.png'), 'rb').read()).decode()


def run(cmd):
    return subprocess.run(cmd, shell=True, check=True, capture_output=True, text=True)


def dur(f):
    return float(run(f'ffprobe -v error -show_entries format=duration -of csv=p=0 "{f}"').stdout)


# --------------------------------------------------------------- синхронизация по трём частям
GAP = 0.5
K2 = TEXT.index('Ты вспоминаешь, что в кармане')   # начало второго файла
K3 = TEXT.index('А в какой эпохе')                  # третий файл — финальная фраза
D1, D2, D3 = dur(f'{VD}/part1.mp3'), dur(f'{VD}/part2.mp3'), dur(f'{VD}/part3.mp3')
PARTS = [(0, K2, f'{VD}/part1.mp3', D1, 0.0), (K2, K3, f'{VD}/part2.mp3', D2, D1 + GAP),
         (K3, len(TEXT), f'{VD}/part3.mp3', D3, D1 + GAP + D2 + GAP)]
ALS = [(a, b, align.Aligner(TEXT[a:b], f, d), off) for a, b, f, d, off in PARTS]
DUR = dur(VOICE)
TOTAL = DUR + 3.0


def time_of_char(pos):
    for a, b, al, off in ALS:
        if a <= pos < b or (pos == b == len(TEXT)):
            return off + al.time_of_char(pos - a)
    return DUR


ALL_SIL = sorted(off + e for a, b, al, off in ALS for _, e in al.P[1:-1])
HAND = 'font-family="Caveat, cursive" font-weight="700"'


def T(ph, nth=0):
    i = -1
    for _ in range(nth + 1):
        i = TEXT.index(ph, i + 1)
    return time_of_char(i)


def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def pop(t, t0=0.0, d=0.3):
    x = max(0.0, min(1.0, (t - t0) / d))
    return 1 + 0.25 * math.sin(math.pi * x) * (1 - x) if x > 0 else 0


EXTRA = ('<defs><filter id="ol" x="-10%" y="-10%" width="120%" height="120%"><feMorphology in="SourceAlpha" operator="dilate" radius="3" result="d"/>'
         '<feFlood flood-color="#1b1a22"/><feComposite in2="d" operator="in" result="o"/><feMerge><feMergeNode in="o"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
         '<radialGradient id="fire" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="#ffa040" stop-opacity="0.8"/><stop offset="1" stop-color="#ffa040" stop-opacity="0"/></radialGradient>'
         '<radialGradient id="glow" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="#fff6c8" stop-opacity="0.9"/><stop offset="1" stop-color="#fff6c8" stop-opacity="0"/></radialGradient>'
         '<radialGradient id="cyan" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="#9ff3ff" stop-opacity="0.8"/><stop offset="1" stop-color="#9ff3ff" stop-opacity="0"/></radialGradient>'
         '<radialGradient id="vig" cx="50%" cy="50%" r="75%"><stop offset="0.6" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity="0.45"/></radialGradient>'
         '<linearGradient id="sky_day" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#6fb6e8"/><stop offset="1" stop-color="#d6eefa"/></linearGradient>'
         '<linearGradient id="sky_desert" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7cc2ea"/><stop offset="1" stop-color="#f6e2b0"/></linearGradient>'
         '<linearGradient id="sky_sunset" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#4a3f7a"/><stop offset="0.55" stop-color="#e98a5a"/><stop offset="1" stop-color="#ffd38a"/></linearGradient>'
         '<linearGradient id="sky_night" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0b1330"/><stop offset="1" stop-color="#2c3d6a"/></linearGradient>'
         '<linearGradient id="sky_dusk" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2d3a6e"/><stop offset="1" stop-color="#d98b6a"/></linearGradient>'
         '<linearGradient id="sky_future" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8fd8ff"/><stop offset="1" stop-color="#f1fbff"/></linearGradient>'
         '<linearGradient id="sea" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2f7fb0"/><stop offset="1" stop-color="#174a72"/></linearGradient>'
         '<linearGradient id="beam" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff8d8" stop-opacity="0.55"/><stop offset="1" stop-color="#fff8d8" stop-opacity="0"/></linearGradient>'
         '<linearGradient id="light_bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff3a8"/><stop offset="1" stop-color="#9fe08a"/></linearGradient>'
         '</defs>')


def ol(s):
    return f'<g filter="url(#ol)">{s}</g>'


def P(x, y, s, **kw):
    return ol(person(x, y, s, **kw))


def lerp(a, b, f):
    return a + (b - a) * f


# --------------------------------------------------------------- персонажи
def me(x, y, s, **kw):
    b = dict(top='#f2c230', pants='#2f4a6a', hair='side', hair_c='#5a3a22', extras=('zip',), role='hero', eyes='see', mouth='smile')
    b.update(kw)
    return P(x, y, s, **b)


def lying(x, yg, s, **kw):
    """Герой лежит на боку: ноги в (x), голова влево."""
    y = yg - 80 * s
    return f'<g transform="rotate(-90 {x} {y:.0f})">{me(x, y, s, **kw)}</g>'


def caveman(x, y, s, i=0, **kw):
    b = dict(top=['#8a5a32', '#7a4e2a', '#9a6a3c'][i % 3], pants='#6b4426', skin=['#c99a74', '#b9875f', '#d4a882'][i % 3], hair=['long', 'short', 'bob'][i % 3],
             hair_c='#2a1a10', mouth='smile', role=f'cave{i}')
    b.update(kw)
    return P(x, y, s, **b)


def egyptian(x, y, s, i=0, **kw):
    sk = ['#b07a50', '#9c6a44', '#c08a5c'][i % 3]
    b = dict(top=sk, pants='#efe6d0', skin=sk, hair=['short', 'cap', 'short'][i % 3], hair_c=['#1a1410', '#efe6d0', '#1a1410'][i % 3], mouth='line', role=f'eg{i}')
    b.update(kw)
    return P(x, y, s, **b)


def roman(x, y, s, i=0, **kw):
    b = dict(top=['#f1ece0', '#c9a76a', '#a7463a', '#e8dcc0'][i % 4], pants=['#d8cfba', '#8a6a3a', '#7a3328', '#cfc4a8'][i % 4],
             skin=['#e1b48c', '#d09e76', '#e8bf98'][i % 3], hair=['short', 'bun', 'short', 'bob'][i % 4], hair_c=['#3a2a1a', '#2a1a10', '#6a4a2a'][i % 3],
             extras=('suit',) if i % 4 == 0 else (), mouth='smile', role=f'ro{i}')
    b.update(kw)
    return P(x, y, s, **b)


def medieval(x, y, s, i=0, **kw):
    b = dict(top=['#4f6b3a', '#7a3a2a', '#3a4f7a', '#8a6a2a'][i % 4], pants=['#4a3a2a', '#3a3530', '#2e2a26'][i % 3],
             skin=['#e8b991', '#d9a581', '#f0c8a0'][i % 3], hair=['hood', 'short', 'bun', 'long'][i % 4], hair_c=['#6a4a2a', '#3a2a1a', '#a0702a'][i % 3],
             extras=('buttons',) if i % 2 else (), mouth='smile', role=f'md{i}')
    b.update(kw)
    return P(x, y, s, **b)


def sailor(x, y, s, i=0, **kw):
    b = dict(top=['#e8e2d2', '#2c4a7a', '#8a3a2a'][i % 3], pants=['#4a4f5a', '#6b5a3a'][i % 2], skin=['#d9a581', '#c08a5c', '#e8b991'][i % 3],
             hair=['cap', 'short', 'beanie'][i % 3], hair_c=['#c0392b', '#3a2a1a', '#2c4a7a'][i % 3], mouth='line', role=f'sa{i}')
    b.update(kw)
    return P(x, y, s, **b)


def cowboy(x, y, s, i=0, **kw):
    b = dict(top=['#a7463a', '#6a7a4a', '#c9a76a'][i % 3], pants=['#3a4a6a', '#5a4632'][i % 2], skin=['#e1b48c', '#c99a74'][i % 2], hair='cap',
             hair_c=['#7a5232', '#3a2a1a', '#c9a76a'][i % 3], extras=('buttons', 'mustache') if i % 2 else ('buttons',), mouth='line', role=f'cb{i}')
    b.update(kw)
    hat = (f'<ellipse cx="{x}" cy="{y - 551 * s:.0f}" rx="{110 * s:.0f}" ry="{18 * s:.0f}" fill="{shade(b["hair_c"], .8)}"/>')
    return ol(person(x, y, s, **b) + hat)


def gent(x, y, s, i=0, **kw):
    b = dict(top=['#2e3440', '#4a3a2e', '#6a2a3a', '#3a4a3a'][i % 4], pants=['#22262e', '#3a2e24'][i % 2], skin=['#e8b991', '#f0c8a0'][i % 2],
             hair=['cap', 'bun', 'short', 'cap'][i % 4], hair_c=['#1a1a1e', '#6a4a2a', '#3a2a1a', '#5a4632'][i % 4], extras=('suit',) if i % 2 == 0 else ('buttons',),
             mouth='smile', role=f'ge{i}')
    b.update(kw)
    return P(x, y, s, **b)


def kid(x, y, s, i=0, **kw):
    b = dict(top=['#e8463c', '#3d7cc0', '#5aa04a', '#e9a23b', '#8a5ac0'][i % 5], pants=['#2e3440', '#3a4a6a', '#4a3a2a'][i % 3],
             skin=['#e8b991', '#f0c8a0', '#d9a581'][i % 3], hair=['short', 'pony', 'side', 'bob', 'short'][i % 5],
             hair_c=['#3a2a1a', '#a0702a', '#5a3a22', '#2a1a10', '#d0a050'][i % 5], mouth='smile', role=f'kid{i}')
    b.update(kw)
    return P(x, y, s, **b)


def pioneer(x, y, s, i=0, **kw):
    b = dict(top='#f4f4f0', pants=['#2e3a5a', '#3a3a3a'][i % 2], skin=['#e8b991', '#f0c8a0', '#d9a581'][i % 3], hair=['short', 'pony', 'side', 'bob'][i % 4],
             hair_c=['#3a2a1a', '#a0702a', '#5a3a22', '#2a1a10'][i % 4], mouth='smile', role=f'pi{i}')
    b.update(kw)
    tie = f'<polygon points="{x - 30 * s:.0f},{y - 425 * s:.0f} {x + 30 * s:.0f},{y - 425 * s:.0f} {x:.0f},{y - 340 * s:.0f}" fill="#d62a2a"/>'
    return ol(person(x, y, s, **b) + tie)


def future_kid(x, y, s, i=0, **kw):
    b = dict(top=['#dfe8f0', '#bfe9ff', '#e8dcff'][i % 3], pants=['#8a9aaa', '#6a7a9a'][i % 2], skin=['#e8b991', '#c99a74', '#f0c8a0'][i % 3],
             hair=['bob', 'short', 'pony'][i % 3], hair_c=['#7a4ac0', '#2a1a10', '#2ab0c0'][i % 3], extras=('turtleneck',), mouth='o', role=f'fk{i}')
    b.update(kw)
    return P(x, y, s, **b)


def crowd(fn, seed, n, y0, y1, x0, x1, s0, s1, **kw):
    random.seed(seed)
    pts = sorted((random.uniform(y0, y1), random.uniform(x0, x1), i) for i in range(n))
    return ''.join(fn(x, y, lerp(s0, s1, (y - y0) / max(1, y1 - y0)), i=i, **kw) for y, x, i in pts)


# --------------------------------------------------------------- общие элементы сцен
def room(bx0, by0, bx1, by1, floor, ceil, left, right, back, line='#00000033', nrad=12, nh=6, lw=3):
    g = [f'<polygon points="0,{H} {W},{H} {bx1},{by1} {bx0},{by1}" fill="{floor}"/>',
         f'<polygon points="0,0 {W},0 {bx1},{by0} {bx0},{by0}" fill="{ceil}"/>',
         f'<polygon points="0,0 {bx0},{by0} {bx0},{by1} 0,{H}" fill="{left}"/>',
         f'<polygon points="{W},0 {bx1},{by0} {bx1},{by1} {W},{H}" fill="{right}"/>',
         rect(bx0, by0, bx1 - bx0, by1 - by0, back)]
    for i in range(nrad + 1):
        f = i / nrad
        g.append(f'<line x1="{lerp(bx0, bx1, f):.0f}" y1="{by1}" x2="{lerp(-700, W + 700, f):.0f}" y2="{H}" stroke="{line}" stroke-width="{lw}"/>')
    for k in range(1, nh + 1):
        u = (k / nh) ** 1.8
        y = lerp(by1, H, u)
        g.append(f'<line x1="{lerp(bx0, 0, u):.0f}" y1="{y:.0f}" x2="{lerp(bx1, W, u):.0f}" y2="{y:.0f}" stroke="{line}" stroke-width="{lw}"/>')
    return ''.join(g)


def quad(p00, p10, p01, p11, u0, v0, u1, v1, fill, extra=''):
    """Четырёхугольник внутри перспективной грани (билинейная интерполяция)."""
    def at(u, v):
        x = (1 - u) * (1 - v) * p00[0] + u * (1 - v) * p10[0] + (1 - u) * v * p01[0] + u * v * p11[0]
        y = (1 - u) * (1 - v) * p00[1] + u * (1 - v) * p10[1] + (1 - u) * v * p01[1] + u * v * p11[1]
        return f'{x:.0f},{y:.0f}'
    return f'<polygon points="{at(u0, v0)} {at(u1, v0)} {at(u1, v1)} {at(u0, v1)}" fill="{fill}" {extra}/>'


def facade(side, bx, by0, by1, top_out, bot_out, col, floors=4, cols=5, win='#3a4a5a', lit=None, shop=None, seed=1):
    """Фасад вдоль улицы: side='L'/'R'; дальний край (bx, by0..by1), ближний край у кромки кадра (top_out..bot_out)."""
    xo = 0 if side == 'L' else W
    p_near_top, p_near_bot, p_far_top, p_far_bot = (xo, top_out), (xo, bot_out), (bx, by0), (bx, by1)
    g = [f'<polygon points="{xo},{top_out} {bx},{by0} {bx},{by1} {xo},{bot_out}" fill="{col}"/>']
    random.seed(seed)
    for fl in range(floors):
        v0 = fl / floors + 0.25 / floors
        v1 = (fl + 1) / floors - 0.2 / floors
        if shop and fl == floors - 1:
            for c in range(cols):
                u0, u1 = c / cols + 0.12 / cols, (c + 1) / cols - 0.12 / cols
                g.append(quad(p_near_top, p_far_top, p_near_bot, p_far_bot, u0, v0, u1, 1.0, shop[c % len(shop)]))
            continue
        for c in range(cols):
            u0, u1 = c / cols + 0.25 / cols, (c + 1) / cols - 0.25 / cols
            fill = lit if (lit and random.random() < 0.55) else win
            g.append(quad(p_near_top, p_far_top, p_near_bot, p_far_bot, u0, v0, u1, v1, fill, 'stroke="#00000055" stroke-width="3"'))
        g.append(quad(p_near_top, p_far_top, p_near_bot, p_far_bot, 0, (fl + 1) / floors - 0.02, 1, (fl + 1) / floors, '#00000033'))
    return ''.join(g)


def sun(x, y, r, col='#fff3b0'):
    return f'<circle cx="{x}" cy="{y}" r="{r * 2.6:.0f}" fill="url(#glow)"/><circle cx="{x}" cy="{y}" r="{r}" fill="{col}"/>'


def clouds(t, y, n=5, seed=2, col='#ffffff', op=0.9):
    random.seed(seed)
    g = []
    for _ in range(n):
        x = (random.uniform(0, W) + t * random.uniform(6, 16)) % (W + 400) - 200
        yy = y + random.uniform(-60, 60)
        s = random.uniform(0.6, 1.3)
        g.append(f'<g transform="translate({x:.0f} {yy:.0f}) scale({s:.2f})" opacity="{op}"><ellipse rx="110" ry="34" fill="{col}"/>'
                 f'<circle cx="-40" cy="-20" r="40" fill="{col}"/><circle cx="25" cy="-30" r="50" fill="{col}"/></g>')
    return ''.join(g)


def stars(n=80, seed=4, y1=600, t=0):
    random.seed(seed)
    return ''.join(f'<circle cx="{random.uniform(0, W):.0f}" cy="{random.uniform(0, y1):.0f}" r="{random.uniform(1, 3):.1f}" fill="#fff" '
                   f'opacity="{0.5 + 0.4 * math.sin(t * 2 + i):.2f}"/>' for i in range(n))


def flame(x, y, s, t, seed=0):
    f1 = 1 + 0.12 * math.sin(t * 11 + seed) + 0.06 * math.sin(t * 23 + seed)
    f2 = 1 + 0.15 * math.sin(t * 13 + seed + 1)
    return (f'<g transform="translate({x} {y}) scale({s})">'
            '<path d="M-90,0 L90,-30 M-90,-30 L90,0" stroke="#5a3a20" stroke-width="26" stroke-linecap="round"/>'
            f'<path d="M-70,-10 Q-80,{-120 * f1:.0f} 0,{-210 * f1:.0f} Q80,{-120 * f1:.0f} 70,-10 Z" fill="#ff7a2a"/>'
            f'<path d="M-45,-10 Q-50,{-90 * f2:.0f} 0,{-150 * f2:.0f} Q50,{-90 * f2:.0f} 45,-10 Z" fill="#ffb43a"/>'
            f'<path d="M-22,-10 Q-24,{-50 * f1:.0f} 0,{-85 * f1:.0f} Q24,{-50 * f1:.0f} 22,-10 Z" fill="#fff0a0"/></g>')


def fireglow(x, y, r, t, op=0.6):
    fl = 0.85 + 0.15 * math.sin(t * 9) * math.sin(t * 3.3)
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="url(#fire)" opacity="{op * fl:.2f}"/>'


def bubble(x, y, text, size=46, t=1.0, fill='#fff', col='#1b1a22'):
    k = pop(t, 0, 0.3)
    if k <= 0:
        return ''
    w = len(text) * size * 0.62 + 60
    return (f'<g transform="translate({x} {y}) scale({k:.3f})" filter="url(#shadow)"><rect x="{-w / 2:.0f}" y="-50" width="{w:.0f}" height="90" rx="40" fill="{fill}" stroke="{col}" stroke-width="5"/>'
            f'<polygon points="-20,38 10,38 -30,80" fill="{fill}" stroke="{col}" stroke-width="5"/><rect x="-24" y="30" width="38" height="12" fill="{fill}"/>'
            f'<text y="12" {FONT} font-size="{size}" fill="{col}" text-anchor="middle">{text}</text></g>')


def label(x, y, text, t=1.0, col='#1b1a22', fill='#ffd633', size=40, rot=-3):
    k = pop(t, 0, 0.3)
    if k <= 0:
        return ''
    w = len(text) * size * 0.66 + 50
    return (f'<g transform="translate({x} {y}) rotate({rot}) scale({k:.3f})" filter="url(#shadow)"><rect x="{-w / 2:.0f}" y="-36" width="{w:.0f}" height="64" rx="12" fill="{fill}" stroke="{col}" stroke-width="5"/>'
            f'<text y="11" {FONT} font-size="{size}" fill="{col}" text-anchor="middle">{text}</text></g>')


def tree(x, y, s, col='#3f8a3a', trunk='#6b4a2e'):
    return (f'<g transform="translate({x:.0f} {y:.0f}) scale({s:.2f})">' + rect(-14, -160, 28, 160, trunk)
            + f'<circle cx="0" cy="-220" r="90" fill="{col}"/><circle cx="-70" cy="-170" r="65" fill="{shade(col, .9)}"/>'
            f'<circle cx="70" cy="-175" r="68" fill="{shade(col, 1.08)}"/><circle cx="20" cy="-290" r="60" fill="{shade(col, 1.12)}"/></g>')


def palm(x, y, s):
    g = [f'<g transform="translate({x} {y}) scale({s})"><path d="M0,0 Q20,-150 -10,-300" stroke="#8a6a3a" stroke-width="22" fill="none"/>']
    for a in (-150, -110, -60, -20, 20):
        g.append(f'<path d="M-10,-300 q{80 * math.cos(math.radians(a)):.0f},{-40 + 60 * math.sin(math.radians(a)):.0f} {170 * math.cos(math.radians(a)):.0f},{60 + 60 * math.sin(math.radians(a)):.0f}" '
                 'stroke="#3f8a3a" stroke-width="26" fill="none" stroke-linecap="round"/>')
    return ''.join(g) + '</g>'


# --------------------------------------------------------------- иконки эпох
def icon(name, x, y, s=1.0):
    d = {
        'fire': '<path d="M-60,40 L60,20 M-60,20 L60,40" stroke="#6b4a2e" stroke-width="18" stroke-linecap="round"/>'
                '<path d="M-45,30 Q-55,-40 0,-90 Q55,-40 45,30 Z" fill="#ff7a2a"/><path d="M-25,30 Q-28,-15 0,-50 Q28,-15 25,30 Z" fill="#ffd34a"/>',
        'pyramid': '<polygon points="-90,50 0,-80 90,50" fill="#e9c47a"/><polygon points="0,-80 90,50 20,50" fill="#c9a05a"/>'
                   + ''.join(f'<line x1="{-90 + k * 15}" y1="{50 - k * 22}" x2="{90 - k * 15}" y2="{50 - k * 22}" stroke="#b08a4a" stroke-width="3"/>' for k in range(1, 6)),
        'column': '<rect x="-70" y="-80" width="140" height="22" fill="#efe9dc"/><rect x="-80" y="40" width="160" height="22" fill="#efe9dc"/>'
                  '<rect x="-48" y="-58" width="96" height="98" fill="#f7f3ea"/>' + ''.join(f'<line x1="{-36 + k * 18}" y1="-56" x2="{-36 + k * 18}" y2="38" stroke="#cfc6b2" stroke-width="5"/>' for k in range(5)),
        'castle': '<rect x="-60" y="-50" width="120" height="110" fill="#9aa3ad"/>' + ''.join(f'<rect x="{-60 + k * 30}" y="-70" width="18" height="22" fill="#9aa3ad"/>' for k in range(5))
                  + '<path d="M-14,60 L-14,20 Q0,4 14,20 L14,60 Z" fill="#5a3a20"/><line x1="0" y1="-70" x2="0" y2="-110" stroke="#333" stroke-width="5"/><polygon points="0,-110 40,-98 0,-86" fill="#e8463c"/>',
        'ship': '<path d="M-90,20 L90,20 L60,60 L-60,60 Z" fill="#8a5a32"/><line x1="0" y1="20" x2="0" y2="-90" stroke="#5a3a20" stroke-width="7"/>'
                '<path d="M6,-84 Q60,-50 6,-10 Z" fill="#f4efe2"/><path d="M-6,-70 Q-60,-40 -6,6 Z" fill="#f4efe2"/>',
        'hat': '<ellipse cx="0" cy="30" rx="100" ry="22" fill="#8a5a32"/><path d="M-50,30 Q-55,-50 -10,-45 Q0,-30 10,-45 Q55,-50 50,30 Z" fill="#a06a3a"/><rect x="-50" y="10" width="100" height="14" fill="#5a3a20"/>',
        'car': '<rect x="-90" y="-10" width="180" height="50" rx="12" fill="#2e3440"/><rect x="-50" y="-60" width="90" height="56" rx="8" fill="#2e3440"/>'
               '<rect x="-40" y="-52" width="70" height="36" fill="#bfe3ff"/><circle cx="-55" cy="45" r="24" fill="#111"/><circle cx="55" cy="45" r="24" fill="#111"/>'
               '<circle cx="-55" cy="45" r="9" fill="#bbb"/><circle cx="55" cy="45" r="9" fill="#bbb"/><circle cx="88" cy="4" r="9" fill="#ffe08a"/>',
        'cassette': '<rect x="-95" y="-60" width="190" height="120" rx="12" fill="#2e3440"/><rect x="-75" y="-42" width="150" height="56" rx="8" fill="#f4efe2"/>'
                    '<circle cx="-40" cy="-14" r="20" fill="#2e3440"/><circle cx="40" cy="-14" r="20" fill="#2e3440"/><rect x="-60" y="26" width="120" height="24" rx="4" fill="#555"/>',
        'phone': '<rect x="-48" y="-90" width="96" height="180" rx="22" fill="#3a4a5a"/><rect x="-34" y="-72" width="68" height="56" rx="6" fill="#a9d18e"/>'
                 + ''.join(f'<rect x="{-30 + c * 22}" y="{2 + r * 22}" width="16" height="14" rx="4" fill="#d8dde2"/>' for c in range(3) for r in range(3)),
        'robot': '<rect x="-60" y="-50" width="120" height="100" rx="26" fill="#dfe8f0"/><rect x="-44" y="-30" width="88" height="44" rx="18" fill="#1d2b4a"/>'
                 '<circle cx="-20" cy="-8" r="9" fill="#5ff0ff"/><circle cx="20" cy="-8" r="9" fill="#5ff0ff"/><line x1="0" y1="-50" x2="0" y2="-80" stroke="#8a9aaa" stroke-width="6"/><circle cx="0" cy="-84" r="10" fill="#e8463c"/>',
    }[name]
    return f'<g transform="translate({x:.0f} {y:.0f}) scale({s:.3f})">{d}</g>'


ERAS = [('fire', 'Каменный век', '≈ 30 000 лет назад', 'КАМЕННЫЙ ВЕК'), ('pyramid', 'Древний Египет', '≈ 4 500 лет назад', 'ДРЕВНИЙ ЕГИПЕТ'),
        ('column', 'Древний Рим', '≈ 2 000 лет назад', 'ДРЕВНИЙ РИМ'), ('castle', 'Средневековье', 'рыцарский замок', 'СРЕДНЕВЕКОВЬЕ'),
        ('ship', 'Великие открытия', '≈ 500 лет назад', 'ВЕЛИКИЕ ОТКРЫТИЯ'), ('hat', 'Дикий Запад', 'середина XIX века', 'ДИКИЙ ЗАПАД'),
        ('car', 'Начало XX века', '1900-е', 'НАЧАЛО XX ВЕКА'), ('cassette', 'СССР, 80-е', '1980-е', 'СССР · 80-Е'),
        ('phone', 'Двухтысячные', '2000-е', '2000-Е'), ('robot', '2100 год', 'будущее', '2100 ГОД')]


# --------------------------------------------------------------- часы, титр, карточки
def s_watch(t, spin=False, flash=False):
    g = [rect(0, 0, W, H, '#20263a'), '<circle cx="960" cy="540" r="900" fill="url(#glow)" opacity="0.25"/>']
    g.append('<path d="M-100,620 Q600,560 1300,600 L2100,640 L2100,860 L1300,820 Q600,800 -100,880 Z" fill="#e8b991"/>'
             '<path d="M-100,820 Q600,780 1300,800 L2100,840 L2100,860 L1300,820 Q600,800 -100,880 Z" fill="#d49e76"/>')
    g.append(rect(820, 360, 280, 700, '#5a3a22', rx=40) + rect(820, 360, 280, 700, 'none', rx=40, extra='stroke="#3a2412" stroke-width="6"'))
    g.append('<circle cx="960" cy="700" r="250" fill="#c9a43a"/><circle cx="960" cy="700" r="228" fill="#8a6a2a"/><circle cx="960" cy="700" r="214" fill="#f6f0dc"/>')
    g.append(rect(1196, 680, 60, 40, '#c9a43a', rx=10) + rect(1250, 674, 20, 52, '#b08a2a', rx=6))
    for k in range(12):
        a = math.radians(k * 30)
        g.append(f'<line x1="{960 + 180 * math.sin(a):.0f}" y1="{700 - 180 * math.cos(a):.0f}" x2="{960 + 200 * math.sin(a):.0f}" y2="{700 - 200 * math.cos(a):.0f}" stroke="#3a2a1a" stroke-width="{8 if k % 3 == 0 else 4}"/>')
    g.append(f'<text x="960" y="618" {FONT} font-size="26" fill="#8a3a2a" text-anchor="middle">ОДИН ДЕНЬ —</text>'
             f'<text x="960" y="800" {FONT} font-size="26" fill="#8a3a2a" text-anchor="middle">ОДНА ЭПОХА</text>')
    sp = (t * 720 if spin else 0)
    for L, wdt, a0 in ((120, 10, 300 + sp * 0.08), (170, 6, 60 + sp)):
        a = math.radians(a0)
        g.append(f'<line x1="960" y1="700" x2="{960 + L * math.sin(a):.0f}" y2="{700 - L * math.cos(a):.0f}" stroke="#1b1a22" stroke-width="{wdt}" stroke-linecap="round"/>')
    g.append('<circle cx="960" cy="700" r="14" fill="#1b1a22"/>')
    if spin:
        for k in range(3):
            r = 260 + ((t * 400 + k * 140) % 420)
            g.append(f'<circle cx="960" cy="700" r="{r:.0f}" fill="none" stroke="#ffe08a" stroke-width="10" opacity="{max(0, 0.7 - (r - 260) / 600):.2f}"/>')
        g.append(f'<circle cx="960" cy="700" r="600" fill="url(#glow)" opacity="{0.3 + 0.3 * math.sin(t * 8) ** 2:.2f}"/>')
    if flash:
        g.append(rect(0, 0, W, H, '#fffbe8', extra=f'opacity="{ease((t - 0.6) / 0.6) * 0.95:.2f}"'))
    g.append(rect(0, 0, W, H, 'url(#vig)'))
    return ''.join(g)


def s_title(t):
    g = [rect(0, 0, W, H, 'url(#sky_sunset)'), '<circle cx="960" cy="540" r="700" fill="url(#glow)" opacity="0.5"/>']
    for k, e in enumerate(ERAS):
        a = math.radians(k * 36 + t * 14)
        g.append(icon(e[0], 960 + 840 * math.cos(a), 540 + 440 * math.sin(a), 0.8))
    k1, k2 = ease(t / 0.4), ease((t - 0.5) / 0.4)
    g.append(f'<g opacity="{k1:.2f}" transform="translate(960 450) scale({1.2 - 0.2 * k1:.3f})" filter="url(#shadow)"><text {FONT} font-size="84" fill="#fff" text-anchor="middle" '
             f'stroke="#1b1a22" stroke-width="14" paint-order="stroke" stroke-linejoin="round">ЧТО ЕСЛИ БЫ ТЫ ПРОЖИЛ</text></g>')
    if k2 > 0:
        g.append(f'<g transform="translate(960 600) rotate(-2) scale({1.5 - 0.5 * k2:.3f})" opacity="{k2:.2f}" filter="url(#shadow)">'
                 f'<rect x="-640" y="-72" width="1280" height="116" rx="18" fill="#ffd633" stroke="#1b1a22" stroke-width="6"/>'
                 f'<text y="14" {FONT} font-size="66" fill="#1b1a22" text-anchor="middle">ПО ДНЮ В КАЖДОЙ ЭПОХЕ?</text></g>')
    return ''.join(g)


def s_timeline(t):
    g = [rect(0, 0, W, H, '#fff6d6'), rect(0, 0, W, H, 'url(#light_bg)', extra='opacity="0.5"')]
    pts = [(140 + i * 182, 600 + 140 * math.sin(i * 1.1)) for i in range(10)]
    d = 'M' + ' L'.join(f'{x:.0f},{y:.0f}' for x, y in pts)
    g.append(f'<path d="{d}" stroke="#c9a76a" stroke-width="46" fill="none" stroke-linejoin="round" stroke-linecap="round"/>'
             f'<path d="{d}" stroke="#fff" stroke-width="6" stroke-dasharray="26 22" fill="none"/>')
    for i, ((x, y), e) in enumerate(zip(pts, ERAS)):
        k = pop(t, 0.15 * i, 0.3)
        if k > 0:
            g.append(f'<g transform="translate({x:.0f} {y - 150:.0f}) scale({k:.2f})"><circle r="78" fill="#fff" stroke="#1b1a22" stroke-width="6"/>{icon(e[0], 0, 0, 0.62)}</g>'
                     f'<text x="{x:.0f}" y="{y + 90:.0f}" {FONT} font-size="34" fill="#1b1a22" text-anchor="middle" opacity="{min(1, k):.2f}">{i + 1}</text>')
    f = ease(t / 6) * 9
    i0 = min(8, int(f))
    x = lerp(pts[i0][0], pts[i0 + 1][0], f - i0)
    y = lerp(pts[i0][1], pts[i0 + 1][1], f - i0)
    g.append(me(x, y + 20, 0.32, look=(6, 0)))
    g.append(f'<text x="960" y="170" {FONT} font-size="80" fill="#1b1a22" text-anchor="middle">10 ДНЕЙ · 10 ЭПОХ</text>')
    return ''.join(g)


def paper(t, inner, rot=-3):
    k = ease(t / 0.35)
    y = 540 + 700 * (1 - k)
    g = [rect(0, 0, W, H, '#8a5a32'), ''.join(rect(0, k2 * 90, W, 4, '#6b4426') for k2 in range(13)),
         '<circle cx="960" cy="540" r="800" fill="url(#glow)" opacity="0.35"/>',
         f'<g transform="translate(960 {y:.0f}) rotate({rot + 2 * (1 - k):.2f})" filter="url(#shadow)">', rect(-600, -420, 1200, 840, '#f8f3e4', rx=10)]
    for i in range(11):
        g.append(f'<line x1="-600" y1="{-300 + i * 66}" x2="600" y2="{-300 + i * 66}" stroke="#a9c4e0" stroke-width="3"/>')
    g.append('<line x1="-470" y1="-420" x2="-470" y2="420" stroke="#e8a0a0" stroke-width="4"/>')
    for i in range(13):
        g.append(f'<ellipse cx="{-540 + i * 90}" cy="-428" rx="16" ry="34" fill="none" stroke="#7a8088" stroke-width="7"/><circle cx="{-540 + i * 90}" cy="-390" r="10" fill="#8a5a32"/>')
    g.append(inner)
    g.append('</g>')
    return ''.join(g)


def s_daycard(t, n):
    e = ERAS[n - 1]
    k1, k2 = ease((t - 0.35) / 0.3), ease((t - 0.7) / 0.3)
    inner = (f'<text x="-420" y="-200" {HAND} font-size="120" fill="#c0392b">День {n}</text>'
             f'<path d="M-420,-170 q260,-22 520,0" stroke="#c0392b" stroke-width="6" fill="none"/>'
             f'<text x="-420" y="10" {HAND} font-size="{130 if len(e[1]) < 15 else 112}" fill="#1d2b4a" opacity="{k1:.2f}">{e[1]}</text>'
             f'<text x="-420" y="140" {HAND} font-size="80" fill="#5a6a7a" opacity="{k2:.2f}">{e[2]}</text>'
             f'<g opacity="{k2:.2f}" transform="rotate(8 380 -180)">{icon(e[0], 380, -180, 1.4 * max(0.01, k2))}</g>')
    return paper(t, inner)


FACTS = {
    'eg': ('Строители пирамид получали паёк:', 'хлеб, лук, рыбу и пиво', 'Раскопки посёлка строителей в Гизе (М. Лейнер, З. Хавасс)'),
    'ro': ('Термополий — уличная закусочная', 'с горячей едой в сосудах-долиях', 'Раскопки Помпей, термополий в Regio V (2019–2020)'),
    'md': ('В средневековых городах', 'были общественные бани', '«Книга ремёсел» Парижа (ок. 1268): цех банщиков'),
    'sc': ('Цинга — болезнь от нехватки', 'витамина C', 'Опыт Джеймса Линда с цитрусовыми, 1747; ВОЗ'),
    'gd': ('Январь 1848: золото у лесопилки', 'Саттера, Калифорния', 'Начало Калифорнийской золотой лихорадки'),
    'ci': ('Первый платный киносеанс —', '28 декабря 1895, Париж', 'Братья Люмьер, «Гран-кафе»'),
}


def s_fact(t, key):
    a, b, src = FACTS[key]
    ks = [ease((t - 0.35 - 0.2 * i) / 0.3) for i in range(4)]
    inner = (f'<g transform="translate(-420 -210) rotate(-4)" opacity="{ks[0]:.2f}"><rect x="-10" y="-80" width="300" height="100" rx="12" fill="#ffd633" stroke="#1b1a22" stroke-width="5"/>'
             f'<text x="140" y="-8" {FONT} font-size="64" fill="#1b1a22" text-anchor="middle">ФАКТ</text></g>'
             f'<text x="-420" y="-30" {HAND} font-size="72" fill="#1d2b4a" opacity="{ks[1]:.2f}">{a}</text>'
             f'<text x="-420" y="80" {HAND} font-size="72" fill="#1d2b4a" opacity="{ks[2]:.2f}">{b}</text>'
             f'<text x="-420" y="250" {FAM} font-weight="700" font-size="25" fill="#6a6a6a" opacity="{ks[3]:.2f}">Источник: {src}</text>')
    return paper(t, inner, rot=2)


# --------------------------------------------------------------- каменный век
def cave(t, figure='shadow', day=False, hero='lie', paint=True):
    g = [rect(0, 0, W, H, '#2a1e18')]
    ent = '#cfe8f4' if day else '#1b2a4a'
    g.append(f'<ellipse cx="960" cy="470" rx="300" ry="250" fill="{ent}"/>')
    if day:
        g.append(sun(1100, 330, 40) + tree(800, 640, 0.5, '#5a9a4a') + tree(1120, 650, 0.6, '#4a8a3a') + rect(660, 600, 600, 140, '#8ac06a'))
    else:
        g.append(stars(30, 7, 600, t).replace('cx="', 'data-x="').replace('data-x="', 'cx="'))
        g.append('<circle cx="1170" cy="320" r="30" fill="#f2f0e0"/>' + rect(660, 600, 600, 140, '#1a2a30'))
    random.seed(11)
    for k in range(6):
        sc = 1 + k * 0.55
        pts = []
        for a in range(0, 360, 20):
            r = (330 + random.uniform(-40, 40)) * sc
            pts.append(f'{960 + r * 1.1 * math.cos(math.radians(a)):.0f},{470 + r * 0.85 * math.sin(math.radians(a)):.0f}')
        outer = f'M-200,-200 L{W + 200},-200 L{W + 200},{H + 200} L-200,{H + 200} Z'
        g.append(f'<path d="{outer} M{" L".join(pts)} Z" fill-rule="evenodd" fill="{shade("#5a4434", 1.0 - k * 0.1)}"/>')
    g.append(f'<path d="M0,{H} L0,860 Q480,760 960,770 Q1440,760 {W},860 L{W},{H} Z" fill="#4a3a2e"/>')
    for k in range(14):
        random.seed(40 + k)
        g.append(f'<ellipse cx="{random.uniform(0, W):.0f}" cy="{random.uniform(880, 1070):.0f}" rx="{random.uniform(20, 50):.0f}" ry="{random.uniform(8, 18):.0f}" fill="#3a2c22"/>')
    if paint:
        g.append('<g fill="#c0602a" opacity="0.85" transform="translate(230 420) rotate(-8)"><ellipse cx="0" cy="0" rx="70" ry="30"/><rect x="-50" y="20" width="10" height="50"/>'
                 '<rect x="40" y="20" width="10" height="50"/><circle cx="80" cy="-30" r="20"/><path d="M80,-50 l-10,-40 M90,-50 l20,-36" stroke="#c0602a" stroke-width="6"/></g>'
                 '<g fill="#3a2418" opacity="0.8" transform="translate(1660 380) rotate(6)"><ellipse cx="0" cy="0" rx="90" ry="40"/><rect x="-70" y="30" width="14" height="56"/>'
                 '<rect x="56" y="30" width="14" height="56"/><circle cx="-100" cy="-20" r="28"/><path d="M-110,-44 q-20,-30 6,-50" stroke="#3a2418" stroke-width="8" fill="none"/></g>'
                 + ''.join(f'<g transform="translate({300 + i * 70} {600 + (i % 2) * 30}) rotate({-10 + i * 6})" fill="#d9844a" opacity="0.7"><rect x="-18" y="-10" width="36" height="46" rx="12"/>'
                           + ''.join(f'<rect x="{-18 + j * 9}" y="-40" width="7" height="34" rx="3"/>' for j in range(4)) + '</g>' for i in range(3)))
    if figure == 'shadow':
        fur = ''.join(f'<path d="M{960 + 150 * math.cos(math.radians(a)):.0f},{430 + 220 * math.sin(math.radians(a)):.0f} l{24 * math.cos(math.radians(a)):.0f},{24 * math.sin(math.radians(a)):.0f}" stroke="#0e0a08" stroke-width="16"/>' for a in range(180, 361, 12))
        turn = ease((t - 2.0) / 1.5)
        g.append(f'<g>{fur}<ellipse cx="960" cy="520" rx="150" ry="200" fill="#0e0a08"/><circle cx="{960 + 20 * turn:.0f}" cy="300" r="80" fill="#0e0a08"/>'
                 f'<circle cx="{940 + 40 * turn:.0f}" cy="295" r="7" fill="#ffd27a" opacity="{turn:.2f}"/><circle cx="{975 + 40 * turn:.0f}" cy="295" r="7" fill="#ffd27a" opacity="{turn:.2f}"/></g>')
    elif figure == 'man':
        g.append(caveman(960, 760, 0.62, 0, arms=(10, (120, -380))))
    g.append(flame(960, 900, 0.9, t) + fireglow(960, 820, 900, t, 0.55))
    if hero == 'lie':
        g.append(me(380, 1190, 1.0, mouth='o', brows='worried', look=(7, -3)))
    elif hero == 'sit':
        g.append(me(400, 1180, 1.0, mouth='smile', look=(8, 0)))
    return ''.join(g)


def s_cave_food(t):
    g = [cave(t, figure=None, day=True, hero=None, paint=True)]
    g.append(caveman(1240, 1180, 1.05, 0, arms=((-130, -330), 10), mouth='smile'))
    g.append(me(620, 1180, 1.0, arms=(10, (180, -330)), mouth='smile', look=(10, 0)))
    g.append(f'<g transform="translate(1000 760)"><ellipse rx="60" ry="30" fill="#8a3a2a"/><path d="M40,0 l60,-10" stroke="#e9dcc0" stroke-width="14" stroke-linecap="round"/></g>')
    g.append(''.join(f'<circle cx="{820 + 18 * (i % 3)}" cy="{780 - 16 * (i // 3)}" r="11" fill="#5a2a7a"/>' for i in range(6)))
    return ''.join(g)


def s_forest(t, labels=False):
    g = [rect(0, 0, W, H, 'url(#sky_day)'), sun(1600, 160, 60), clouds(t, 180, 4, 3)]
    g.append(rect(0, 520, W, 560, '#8ac06a') + f'<polygon points="760,520 1160,520 1500,{H} 420,{H}" fill="#c9a76a"/>')
    random.seed(8)
    for layer, (s, col, y) in enumerate([(0.35, '#7aa86a', 540), (0.6, '#5a9a4a', 600), (1.1, '#3f7a3a', 760)]):
        for i in range(int(10 / s)):
            x = random.uniform(-100, W + 100)
            if 500 < x < 1400 and layer == 2:
                continue
            g.append(tree(x, y + random.uniform(-10, 10), s * random.uniform(0.85, 1.15), col))
    g.append(crowd(caveman, 5, 4, 640, 780, 820, 1100, 0.3, 0.55))
    g.append(me(1180, 1000, 0.85, look=(-8, 0), mouth='o', brows='up'))
    g.append(caveman(820, 1040, 0.95, 1, arms=((-160, -300), 10)))
    plants = [(320, 960, '#d62a5a', 'МОЖНО ЕСТЬ', '#5aa04a'), (1560, 980, '#ffffff', 'ЛЕЧИТ', '#3d7cc0'), (560, 900, '#7a2a9a', 'НЕ ТРОГАТЬ', '#e8463c')]
    for i, (x, y, c, txt, lc) in enumerate(plants):
        g.append(f'<g transform="translate({x} {y})"><path d="M0,0 L0,-90 M0,-40 q-40,-10 -50,-40 M0,-60 q40,-10 50,-40" stroke="#3a7a2a" stroke-width="8" fill="none"/>'
                 + ''.join(f'<circle cx="{dx}" cy="{dy}" r="12" fill="{c}"/>' for dx, dy in ((0, -96), (-50, -84), (50, -104))) + '</g>')
        if labels:
            g.append(label(x, y - 170, txt, t - 0.4 - 0.5 * i, col='#fff', fill=lc, size=34))
    return ''.join(g)


def s_campfire(t, sleep=False):
    g = [rect(0, 0, W, H, 'url(#sky_night)'), stars(120, 3, 650, t), '<circle cx="1560" cy="170" r="50" fill="#f4f0dc"/>',
         '<path d="M0,620 Q300,520 700,600 T1400,560 T1920,600 L1920,1080 L0,1080 Z" fill="#1d2a2a"/>', rect(0, 760, W, 320, '#2a2a22')]
    g.append(fireglow(960, 820, 1000, t, 0.7))
    ring = [(620, 770, 0.55, 0), (1300, 770, 0.55, 1), (780, 730, 0.42, 2), (1140, 730, 0.42, 0)]
    for x, y, s, i in ring:
        g.append(caveman(x, y, s, i, mouth='open' if (math.sin(t * 6 + x) > 0) and not sleep else 'smile', eyes='closed' if sleep else 'see'))
    g.append(flame(960, 820, 0.9, t))
    if sleep:
        g.append(rect(220, 960, 700, 70, '#8a5a32', rx=30) + lying(880, 1010, 0.95, eyes='closed', mouth='smile'))
        g.append(f'<text x="420" y="{760 - (t * 30) % 60:.0f}" {FONT} font-size="54" fill="#fff" opacity="0.8">Z z</text>')
    else:
        g.append(me(1460, 1170, 1.05, mouth='open' if math.sin(t * 7) > 0 else 'smile', look=(-10, 0), eyes='closed' if (t % 2) < 0.6 else 'see'))
        g.append(caveman(460, 1170, 1.05, 1, mouth='open', arms=((-120, -420), (140, -420))))
        if t > 0.6:
            g.append(f'<g opacity="{ease(t - 0.6):.2f}" {FONT} font-size="60" fill="#ffd633"><text x="600" y="380">ха-ха!</text><text x="1260" y="420">ха!</text></g>')
    return ''.join(g)


# --------------------------------------------------------------- Египет
def pyramid(cx, base, w, h, done=1.0, col='#e9c47a'):
    top = base - h * done
    hw = w / 2
    tw = hw * (1 - done)
    g = [f'<polygon points="{cx - hw},{base} {cx - tw},{top} {cx + tw},{top} {cx + hw},{base}" fill="{col}"/>',
         f'<polygon points="{cx + tw * 0.3},{top} {cx + tw},{top} {cx + hw},{base} {cx + hw * 0.25},{base}" fill="{shade(col, .82)}"/>']
    rows = int(h * done / 26)
    for k in range(1, rows):
        y = base - k * 26
        f = (base - y) / h
        g.append(f'<line x1="{cx - hw * (1 - f):.0f}" y1="{y}" x2="{cx + hw * (1 - f):.0f}" y2="{y}" stroke="{shade(col, .75)}" stroke-width="2"/>')
    return ''.join(g)


def s_egypt(t, close=False, sunset=False):
    g = [rect(0, 0, W, H, 'url(#sky_sunset)' if sunset else 'url(#sky_desert)')]
    g.append(sun(1100 if sunset else 1600, 470 if sunset else 150, 90 if sunset else 60, '#ffe0a0' if sunset else '#fff8d0'))
    g.append(pyramid(300, 560, 300, 180) + pyramid(1650, 560, 260, 150))
    g.append(rect(0, 540, W, 540, '#e8cf94' if not sunset else '#c99a6a'))
    g.append(pyramid(960, 640, 1100, 560, done=0.72, col='#e3bd72' if not sunset else '#a8764a'))
    g.append(f'<polygon points="420,640 760,640 1040,360 940,360" fill="{"#d4ab62" if not sunset else "#946a40"}"/>')
    if not sunset:
        random.seed(3)
        for i in range(14):
            f = (i / 14 + t * 0.01) % 1
            x, y = lerp(480, 990, f), lerp(640, 370, f)
            g.append(egyptian(x, y, 0.12, i))
        g.append(crowd(egyptian, 9, 10, 680, 760, 200, 1700, 0.2, 0.3))
    g.append(palm(130, 820, 0.9) + palm(1800, 800, 1.0))
    g.append('<path d="M0,900 Q500,840 1000,880 T1920,860 L1920,1080 L0,1080 Z" fill="#f0d9a4" opacity="0.8"/>')
    if not sunset:
        pull = math.sin(t * 2.2)
        bx = 1350 - (t * 8) % 60
        g.append(f'<g transform="translate({bx:.0f} 0)">' + rect(0, 760, 330, 210, '#d9b26a') + rect(0, 760, 330, 210, 'none', extra='stroke="#a8823a" stroke-width="6"')
                 + rect(-20, 966, 380, 22, '#8a5a32', rx=8) + '</g>')
        g.append(f'<path d="M{bx:.0f},880 L200,{760 + 6 * pull:.0f}" stroke="#a0784a" stroke-width="10"/>')
        for i in range(5):
            x = 300 + i * 190
            g.append(egyptian(x, 1060 + (i % 2) * 10, 0.6 if not close else 0.62, i, arms=((-40, -420), (-80, -400)), brows='worried' if close else None))
        g.append(me(1250, 1080, 0.68, arms=((-60, -420), (-90, -400)), mouth='line', brows='worried', extras=('sweat',)))
    else:
        for i, x in enumerate((360, 520, 1500)):
            g.append(egyptian(x, 1060, 0.55, i, eyes='closed' if i == 1 else 'see', mouth='smile'))
        g.append(me(1200, 1100, 0.75, look=(-6, -4), mouth='smile'))
        g.append(rect(0, 0, W, H, '#ff9a5a', extra='opacity="0.12"'))
    return ''.join(g)


def s_egypt_bread(t):
    g = [rect(0, 0, W, H, 'url(#sky_desert)'), sun(1600, 140, 50)]
    g.append(facade('L', 640, 380, 720, 120, H, '#c9a06a', floors=2, cols=3, win='#5a3a20', seed=2))
    g.append(facade('R', 1280, 380, 720, 120, H, '#d4ab72', floors=2, cols=3, win='#5a3a20', seed=3))
    g.append(rect(640, 380, 640, 340, '#e3bd72') + pyramid(960, 470, 240, 120))
    g.append(f'<polygon points="640,720 1280,720 1700,{H} 220,{H}" fill="#e8cf94"/>')
    g.append('<path d="M1340,820 Q1340,620 1480,620 Q1620,620 1620,820 Z" fill="#a8764a"/><ellipse cx="1480" cy="780" rx="60" ry="40" fill="#2a1a10"/>' + fireglow(1480, 780, 160, t, 0.9)
             + flame(1480, 810, 0.3, t))
    g.append(rect(480, 820, 900, 30, '#8a5a32') + rect(510, 850, 24, 180, '#6b4426') + rect(1326, 850, 24, 180, '#6b4426'))
    items = [(560, 'bread'), (720, 'bread'), (880, 'onion'), (1040, 'fish'), (1220, 'jar')]
    for x, it in items:
        if it == 'bread':
            g.append(f'<ellipse cx="{x}" cy="800" rx="64" ry="32" fill="#c8893f"/><path d="M{x - 30},792 l14,-14 M{x},788 l14,-14 M{x + 30},792 l14,-14" stroke="#9c6428" stroke-width="5"/>')
        elif it == 'onion':
            g.append(''.join(f'<circle cx="{x + dx}" cy="{796 - (dx % 30) * 0.3}" r="24" fill="#d9a0c0"/><path d="M{x + dx},772 l0,-22" stroke="#5aa04a" stroke-width="6"/>' for dx in (-40, 0, 40)))
        elif it == 'fish':
            g.append(f'<g transform="translate({x} 800)"><ellipse rx="70" ry="22" fill="#9aa8b8"/><polygon points="66,0 104,-24 104,24" fill="#8a98a8"/><circle cx="-44" cy="-4" r="5" fill="#1a1a1a"/></g>')
        else:
            g.append(f'<path d="M{x - 40},820 Q{x - 60},740 {x - 20},720 L{x + 20},720 Q{x + 60},740 {x + 40},820 Z" fill="#a8603a"/>' + rect(x - 24, 704, 48, 20, '#8a4a2a', rx=6))
    for i, (x, it) in enumerate(items[1:]):
        g.append(label(x, 690, {'onion': 'ЛУК', 'fish': 'РЫБА', 'jar': 'ПИВО', 'bread': 'ХЛЕБ'}[it], t - 0.8 - 0.4 * i, size=34))
    g.append(egyptian(380, 1100, 0.85, 0, mouth='smile', arms=(10, (120, -330))) + egyptian(1620, 1110, 0.9, 2, mouth='smile', look=(-8, 0)))
    return ''.join(g)


# --------------------------------------------------------------- Рим
def s_rome(t, label_on=False):
    g = [rect(0, 0, W, H, 'url(#sky_day)'), clouds(t, 120, 4, 6)]
    shops = ['#3a2a1a', '#5a3a20']
    g.append(facade('L', 760, 330, 690, -80, H, '#d98a5a', floors=5, cols=4, win='#4a2a1a', shop=shops, seed=4))
    g.append(facade('R', 1160, 330, 690, -80, H, '#e8b07a', floors=5, cols=4, win='#4a2a1a', shop=shops, seed=5))
    g.append(rect(760, 330, 400, 360, '#efe6d0'))
    g.append(f'<polygon points="780,400 960,330 1140,400" fill="#e3d8be"/>' + ''.join(rect(800 + k * 60, 410, 26, 240, '#f7f3ea') for k in range(6)) + rect(780, 650, 360, 40, '#d8cfba'))
    g.append(f'<polygon points="760,690 1160,690 1700,{H} 220,{H}" fill="#a89a88"/>')
    for k in range(12):
        u = (k / 12) ** 1.6
        g.append(f'<line x1="{lerp(760, 220, u):.0f}" y1="{lerp(690, H, u):.0f}" x2="{lerp(1160, 1700, u):.0f}" y2="{lerp(690, H, u):.0f}" stroke="#8a7c6c" stroke-width="3"/>')
    for side, xs in (('L', (520, 300)), ('R', (1400, 1620))):
        for j, x in enumerate(xs):
            y = 520 + j * 70
            c = ['#c0392b', '#3d7cc0'][j]
            g.append(f'<polygon points="{x - 90},{y} {x + 90},{y - (20 if side == "L" else -20)} {x + 110},{y + 60} {x - 110},{y + 60}" fill="{c}" opacity="0.9"/>')
    g.append(crowd(roman, 21, 16, 720, 1000, 380, 1560, 0.22, 0.62))
    cx = 300 + (t * 40) % 900
    g.append(f'<g transform="translate({cx:.0f} 900)">' + rect(-120, -80, 240, 70, '#8a5a32', rx=8) + '<circle cx="-70" cy="0" r="38" fill="#5a3a20"/><circle cx="70" cy="0" r="38" fill="#5a3a20"/>'
             + rect(-110, -130, 200, 60, '#c9a76a', rx=10) + '</g>')
    g.append(me(1480, 1180, 1.0, look=(-6, -6), mouth='o', brows='up'))
    if label_on:
        g.append(label(330, 260, 'ИНСУЛА', t - 0.3, size=46) + label(330, 340, 'дом в 5 этажей', t - 0.6, fill='#fff', size=32))
    return ''.join(g)


def s_thermo(t):
    g = [rect(0, 0, W, H, '#e8d6b0'), rect(0, 0, W, 160, '#c96a4a'), ''.join(rect(k * 240, 160, 8, 460, '#b8a07a') for k in range(9))]
    g.append(rect(260, 230, 400, 260, '#c8402a', extra='opacity="0.85"') + '<circle cx="460" cy="360" r="80" fill="#e9c46a"/>' + rect(1260, 230, 400, 260, '#3a6a4a', extra='opacity="0.85"'))
    g.append('<path d="M1360,420 q60,-80 120,0 q60,80 120,0" stroke="#e9c46a" stroke-width="12" fill="none"/>')
    g.append(roman(960, 900, 0.95, 2, mouth='smile', arms=((-120, -330), (140, -360))))
    g.append('<polygon points="0,720 1920,720 1920,1080 0,1080" fill="#a89a88"/>')
    g.append(rect(160, 640, 1600, 60, '#f1ece0') + rect(200, 700, 1520, 300, '#e8e0cc'))
    g.append(rect(260, 760, 380, 180, '#c0392b', extra='opacity="0.7"') + rect(1280, 760, 380, 180, '#2c6a8a', extra='opacity="0.7"')
             + '<path d="M300,880 q80,-60 160,0 t160,0" stroke="#f1ece0" stroke-width="10" fill="none"/>')
    for k, x in enumerate((520, 820, 1100, 1400)):
        g.append(f'<ellipse cx="{x}" cy="668" rx="80" ry="24" fill="#5a3a20"/><ellipse cx="{x}" cy="666" rx="66" ry="17" fill="{["#c8893f", "#8a3a2a", "#d9b26a", "#6a8a3a"][k]}"/>')
        for j in range(3):
            d = (t * 50 + j * 30 + k * 13) % 110
            g.append(f'<circle cx="{x + 12 * math.sin(t + j + k):.0f}" cy="{640 - d:.0f}" r="{12 + d * 0.12:.0f}" fill="#fff" opacity="{0.5 * (1 - d / 110):.2f}"/>')
    g.append(me(1660, 1260, 1.15, look=(-10, -2), mouth='smile', arms=((-120, -330), 10)))
    g.append(label(960, 130, 'ТЕРМОПОЛИЙ', t - 0.3, size=50))
    return ''.join(g)


def s_terms(t):
    g = [room(560, 260, 1360, 640, '#d9cdb4', '#e8dcc4', '#efe2c8', '#efe2c8', '#f4ead6', nrad=10, nh=5)]
    g.append('<path d="M560,260 Q960,60 1360,260" fill="#e8dcc4"/>')
    for k in range(4):
        u = k / 4
        for side in (-1, 1):
            xb = 960 + side * lerp(400, 1000, u ** 1.3)
            yt, yb = lerp(260, -40, u ** 1.3), lerp(640, 1120, u ** 1.3)
            w = lerp(40, 110, u ** 1.3)
            g.append(rect(xb - w / 2, yt, w, yb - yt, '#faf5ea') + rect(xb - w / 2, yt, w, yb - yt, 'none', extra='stroke="#d8cfba" stroke-width="4"'))
    g.append(f'<polygon points="700,700 1220,700 1500,960 420,960" fill="#5ab0d0"/><polygon points="700,700 1220,700 1500,960 420,960" fill="none" stroke="#e8e0cc" stroke-width="16"/>')
    for k in range(5):
        y = 740 + k * 45
        g.append(f'<path d="M{560 - k * 20},{y + 8 * math.sin(t * 2 + k):.0f} q60,-12 120,0 t120,0 t120,0 t120,0 t120,0 t120,0" stroke="#bfe9f6" stroke-width="5" fill="none" opacity="0.7"/>')
    for i, (x, y, s) in enumerate([(800, 760, 0.35), (1100, 780, 0.38), (960, 870, 0.5)]):
        g.append(f'<g clip-path="none">{roman(x, y + 180 * s, s, i, mouth="smile")}</g>' + f'<polygon points="{x - 120 * s},{y} {x + 120 * s},{y} {x + 160 * s},{y + 300 * s} {x - 160 * s},{y + 300 * s}" fill="#5ab0d0"/>')
    g.append(roman(260, 1140, 0.95, 1, mouth='open' if math.sin(t * 5) > 0 else 'smile', arms=(10, (130, -380))) + roman(500, 1150, 0.9, 3, mouth='smile', look=(-8, 0)))
    g.append(rect(1450, 960, 300, 24, '#8a5a32') + rect(1480, 940, 240, 24, '#efe6d0') + ''.join(f'<circle cx="{1500 + (k % 6) * 40}" cy="952" r="8" fill="{["#1b1a22", "#c0392b"][k % 2]}"/>' for k in range(12)))
    g.append(roman(1420, 1180, 0.95, 0, look=(8, 4)) + me(1800, 1200, 1.0, look=(-8, 4), mouth='smile'))
    return ''.join(g)


def s_rome_night(t):
    g = [rect(0, 0, W, H, 'url(#sky_night)'), stars(140, 9, 500, t), '<circle cx="1500" cy="160" r="46" fill="#f4f0dc"/>']
    random.seed(12)
    for row in range(5):
        y = 520 + row * 60
        x = -40
        while x < W:
            w, h = random.uniform(60, 140), random.uniform(50, 120)
            g.append(rect(x, y - h, w, h + 200, shade('#2a2a44', 1 + row * 0.08)))
            for _ in range(int(w / 40)):
                if random.random() < 0.6:
                    g.append(rect(x + random.uniform(6, w - 18), y - h + random.uniform(8, h - 10), 10, 12, '#ffcf6a', extra=f'opacity="{0.7 + 0.3 * math.sin(t * 3 + x):.2f}"'))
            x += w + 6
    g.append('<path d="M1100,560 a170,90 0 0 1 340,0 l0,90 l-340,0 Z" fill="#3a3a5a"/>' + ''.join(rect(1120 + k * 40, 570, 20, 40, '#22223a', rx=10) for k in range(8)))
    g.append('<path d="M0,1080 L0,880 Q500,820 900,900 Q1300,980 1920,920 L1920,1080 Z" fill="#1a2a24"/>')
    g.append(f'<g transform="translate(560 1080)">{me(0, 0, 0.85, look=(8, -6), mouth="smile")}</g>')
    return ''.join(g)


# --------------------------------------------------------------- Средневековье
def stone(x0, y0, x1, y1, col='#8a8f96', bw=120, bh=60, seed=1):
    random.seed(seed)
    g = [rect(x0, y0, x1 - x0, y1 - y0, col)]
    r = 0
    y = y0
    while y < y1:
        x = x0 - (bw / 2 if r % 2 else 0)
        while x < x1:
            g.append(rect(x + 3, y + 3, bw - 6, bh - 6, shade(col, random.uniform(0.9, 1.08)), rx=6))
            x += bw
        y += bh
        r += 1
    return ''.join(g)


def s_castle_room(t):
    g = [room(560, 240, 1360, 760, '#6a6058', '#4a4440', '#7a7f86', '#737880', '#8a8f96', line='#00000044', nrad=10, nh=6)]
    g.append(stone(560, 240, 1360, 760, '#8a8f96', seed=3))
    g.append('<path d="M900,330 L900,560 L1020,560 L1020,330 Q960,280 900,330 Z" fill="#cfe8f4"/>')
    g.append('<polygon points="900,330 1020,330 1500,1080 700,1080" fill="url(#beam)" opacity="0.45"/>')
    g.append(rect(160, 860, 760, 120, '#d9b26a', rx=30) + ''.join(f'<line x1="{200 + k * 50}" y1="870" x2="{230 + k * 50}" y2="960" stroke="#b08a3a" stroke-width="4"/>' for k in range(13)))
    g.append(f'<g transform="translate(1600 520)">' + rect(-14, 0, 28, 120, '#5a3a20') + flame(0, 0, 0.35, t) + '</g>' + fireglow(1600, 480, 380, t, 0.6))
    g.append(me(540, 1200, 1.0, eyes='closed' if t < 1.0 else 'see', mouth='o' if t > 1.0 else 'line', brows='up' if t > 1.0 else None, look=(10, -6)))
    for k in range(3):
        r = 40 + ((t * 120 + k * 60) % 180)
        g.append(f'<circle cx="960" cy="200" r="{r:.0f}" fill="none" stroke="#ffd633" stroke-width="6" opacity="{max(0, 0.7 - r / 260):.2f}"/>')
    g.append(f'<text x="960" y="215" {FONT} font-size="44" fill="#ffd633" text-anchor="middle">ДОН-Н!</text>')
    return ''.join(g)


def s_med_bath(t):
    g = [room(560, 260, 1360, 700, '#8a6a4a', '#5a4030', '#9a7a56', '#93734f', '#a8865e', line='#00000044', nrad=12, nh=5)]
    for k in range(5):
        g.append(rect(560 + k * 200, 260, 20, 440, '#5a4030'))
    g.append(rect(560, 330, 800, 18, '#5a4030'))
    tubs = [(760, 760, 0.55), (1180, 760, 0.55), (560, 940, 0.85), (1360, 940, 0.85)]
    for i, (x, y, s) in enumerate(tubs):
        g.append(medieval(x, y + 120 * s, s, i, mouth='smile', look=(4 * (-1) ** i, 0)))
        g.append(f'<g transform="translate({x} {y}) scale({s})"><ellipse cx="0" cy="-10" rx="230" ry="50" fill="#8ad0e8"/>' + rect(-230, -10, 460, 200, '#8a5a32', rx=20)
                 + ''.join(rect(-230 + j * 58, -10, 6, 200, '#6b4426') for j in range(8)) + rect(-236, 40, 472, 16, '#5a5f66') + rect(-236, 140, 472, 16, '#5a5f66') + '</g>')
    for k in range(10):
        d = (t * 40 + k * 70) % 500
        g.append(f'<circle cx="{400 + k * 120 + 30 * math.sin(t + k):.0f}" cy="{900 - d:.0f}" r="{40 + d * 0.2:.0f}" fill="#fff" opacity="{0.35 * (1 - d / 500):.2f}"/>')
    g.append(me(960, 1220, 0.95, look=(0, -4), mouth='o', brows='up'))
    g.append(label(960, 160, 'ЭТО МИФ!', t - 0.6, fill='#e8463c', col='#fff', size=56))
    return ''.join(g)


def s_feast(t, eat=False):
    g = [room(620, 240, 1300, 640, '#7a5a3a', '#3a2a20', '#8a8f96', '#83888f', '#8a8f96', line='#00000044', nrad=8, nh=5)]
    g.append(stone(620, 240, 1300, 640, '#8a8f96', seed=6))
    g.append(rect(840, 420, 240, 220, '#2a1a10') + flame(960, 640, 0.6, t) + fireglow(960, 560, 500, t, 0.6))
    g.append('<line x1="880" y1="560" x2="1040" y2="560" stroke="#3a3a3a" stroke-width="8"/><ellipse cx="960" cy="560" rx="60" ry="30" fill="#a0502a"/>')
    for k, c in enumerate(('#c0392b', '#3d7cc0', '#e9a23b', '#2e7a4a')):
        x = 660 + k * 180 if k < 2 else 940 + k * 90
        g.append(f'<polygon points="{x},250 {x + 60},250 {x + 60},400 {x + 30},370 {x},400" fill="{c}"/>')
    g.append(f'<polygon points="880,700 1040,700 1360,{H} 560,{H}" fill="#8a5a32"/><polygon points="880,700 1040,700 1360,{H} 560,{H}" fill="none" stroke="#5a3a20" stroke-width="8"/>')
    for k in range(5):
        u = (k + 0.5) / 5
        y = lerp(700, H, u ** 1.2)
        for side in (-1, 1):
            x = lerp(960 + side * 80, 960 + side * 400, u ** 1.2)
            s = lerp(0.25, 0.75, u ** 1.2)
            g.append(medieval(x + side * 120 * s, y + 160 * s, s, k * 2 + (side > 0), mouth='open' if eat and math.sin(t * 5 + k + side) > 0 else 'smile',
                              arms=(10, (side * -120, -380)) if eat else (10, -10)))
        cx = 960 + 40 * math.sin(k)
        s = lerp(0.3, 1, u ** 1.2)
        g.append(f'<ellipse cx="{cx:.0f}" cy="{y - 10 * s:.0f}" rx="{70 * s:.0f}" ry="{26 * s:.0f}" fill="#c8893f"/>'
                 f'<rect x="{cx + 90 * s:.0f}" y="{y - 70 * s:.0f}" width="{12 * s:.0f}" height="{50 * s:.0f}" fill="#f4efe2"/>'
                 f'<circle cx="{cx + 96 * s:.0f}" cy="{y - 80 * s:.0f}" r="{10 * s * (1 + 0.2 * math.sin(t * 9 + k)):.0f}" fill="#ffcf4a"/>')
    jx = 1700 + 30 * math.sin(t * 3)
    g.append(P(jx, 1180, 0.85, top='#e8463c', pants='#e9c46a', hair='cap', hair_c='#3d7cc0', mouth='open', arms=((-140, -480), (140, -480)), role='jester'))
    g.append(''.join(f'<circle cx="{jx + dx:.0f}" cy="{1180 - 640 * 0.85:.0f}" r="10" fill="#ffd633"/>' for dx in (-60, 60)))
    g.append(medieval(220, 1180, 0.9, 1, mouth='smile') + f'<g transform="translate(320 820) rotate(-30)"><ellipse rx="70" ry="50" fill="#b07a3a"/>' + rect(40, -10, 160, 18, '#6b4426') + '</g>')
    return ''.join(g)


def s_castle_night(t):
    g = [rect(0, 0, W, H, 'url(#sky_night)'), stars(120, 5, 600, t), '<circle cx="1550" cy="200" r="60" fill="#f4f0dc"/>',
         '<path d="M0,1080 L0,760 Q600,560 960,600 Q1400,640 1920,780 L1920,1080 Z" fill="#1d2a26"/>']
    g.append(stone(640, 380, 1280, 640, '#4a5060', bw=60, bh=30, seed=7))
    for x in (600, 1240):
        g.append(stone(x, 260, x + 120, 640, '#454b5a', bw=60, bh=30, seed=x) + ''.join(rect(x + k * 30, 236, 18, 26, '#454b5a') for k in range(4)))
    g.append(''.join(rect(640 + k * 40, 356, 24, 26, '#4a5060') for k in range(16)))
    for x, y in ((700, 420), (1280, 360), (900, 480), (1060, 480)):
        g.append(rect(x, y, 26, 40, '#ffcf6a', rx=12) + f'<circle cx="{x + 13}" cy="{y + 20}" r="50" fill="url(#fire)" opacity="0.4"/>')
    g.append('<path d="M900,640 L900,560 Q960,520 1020,560 L1020,640 Z" fill="#2a1a10"/>')
    g.append(f'<line x1="1300" y1="260" x2="1300" y2="180" stroke="#333" stroke-width="6"/><path d="M1300,180 q40,{10 + 10 * math.sin(t * 6):.0f} 80,0 l0,40 q-40,{10 * math.sin(t * 6):.0f} -80,0 Z" fill="#e8463c"/>')
    random.seed(9)
    for _ in range(30):
        x0, y0 = random.uniform(0, W), random.uniform(0, H)
        x = (x0 + t * 600) % W
        g.append(f'<line x1="{x:.0f}" y1="{y0:.0f}" x2="{x - 80:.0f}" y2="{y0 + 6:.0f}" stroke="#fff" stroke-width="2" opacity="0.25"/>')
    return ''.join(g)


# --------------------------------------------------------------- корабль
def s_deck(t, sailors=False, land=False, sunset=False):
    rock = 2.5 * math.sin(t * 1.2)
    g = [rect(0, 0, W, H, 'url(#sky_sunset)' if sunset else 'url(#sky_day)')]
    if sunset:
        g.append(sun(960, 520, 70, '#ffe0a0'))
    else:
        g.append(clouds(t, 160, 5, 11))
    inner = [rect(-200, 520, W + 400, 700, 'url(#sea)')]
    for k in range(10):
        y = 540 + k * 50
        inner.append(f'<path d="M{-200 + (t * 30 * (k % 3 + 1)) % 200 - 200},{y} ' + ' '.join(f'q50,-14 100,0 t100,0' for _ in range(12)) + '" stroke="#bfe3f2" stroke-width="3" fill="none" opacity="0.5"/>')
    if land:
        k = ease(t / 2)
        inner.append(f'<path d="M600,{530 - 20 * k:.0f} Q800,{490 - 30 * k:.0f} 1000,{515 - 20 * k:.0f} Q1150,{480 - 30 * k:.0f} 1350,{530 - 10 * k:.0f} L1350,530 L600,530 Z" fill="#3a5a3a" opacity="{0.4 + 0.6 * k:.2f}"/>')
    inner.append(f'<polygon points="200,{H} 1720,{H} 1060,560 860,560" fill="#a8763e"/>')
    for k in range(11):
        inner.append(f'<line x1="{lerp(860, 1060, k / 10):.0f}" y1="560" x2="{lerp(200, 1720, k / 10):.0f}" y2="{H}" stroke="#7a5228" stroke-width="4"/>')
    inner.append(f'<polygon points="200,{H} 860,560 820,540 100,{H}" fill="#7a5228"/><polygon points="1720,{H} 1060,560 1100,540 1820,{H}" fill="#7a5228"/>')
    inner.append(rect(940, -200, 40, 900, '#6b4426') + rect(700, 60, 520, 16, '#5a3a20') + rect(760, 340, 400, 14, '#5a3a20'))
    billow = 20 * math.sin(t * 1.5)
    inner.append(f'<path d="M710,76 Q{960 + billow:.0f},230 1210,76 L1150,330 Q{960 + billow:.0f},420 770,330 Z" fill="#f4efe2"/>'
                 f'<path d="M710,76 Q{960 + billow:.0f},230 1210,76" stroke="#d8d0bc" stroke-width="6" fill="none"/>'
                 '<path d="M960,-200 L200,700 M960,-200 L1720,700 M960,100 L300,700 M960,100 L1620,700" stroke="#3a2a1a" stroke-width="4"/>')
    if sailors or land:
        inner.append(crowd(sailor, 31, 5, 620, 760, 820, 1100, 0.28, 0.45))
        inner.append(sailor(480, 1060, 0.85, 0, arms=((-160, -460), 10) if land else (10, -10), mouth='open' if land else 'line'))
        inner.append(sailor(1460, 1060, 0.85, 1, arms=(10, (160, -460)) if land else (10, (120, -380))))
    inner.append(me(960, 1160, 0.95, look=(0, -6), mouth='o' if not land else 'smile', brows='up'))
    g.append(f'<g transform="rotate({rock:.2f} 960 900)">' + ''.join(inner) + '</g>')
    if land:
        g.append(bubble(480, 300, 'ЗЕМЛЯ!', 64, t - 0.3))
    return ''.join(g)


def s_galley(t):
    g = [room(560, 300, 1360, 700, '#7a5228', '#4a3220', '#8a5a32', '#80542e', '#6b4426', line='#00000055', nrad=12, nh=5)]
    for k in range(6):
        g.append(f'<line x1="{lerp(560, 1360, k / 5):.0f}" y1="300" x2="{lerp(-200, 2120, k / 5):.0f}" y2="0" stroke="#3a2412" stroke-width="18"/>')
    sw = 20 * math.sin(t * 1.4)
    g.append(f'<g transform="rotate({sw:.1f} 960 300)"><line x1="960" y1="300" x2="960" y2="420" stroke="#333" stroke-width="5"/>' + rect(930, 420, 60, 80, '#e9b44a', rx=10) + '</g>'
             f'<circle cx="{960 + sw * 4:.0f}" cy="460" r="400" fill="url(#fire)" opacity="0.45"/>')
    g.append(f'<g transform="translate(420 760)"><ellipse cx="0" cy="-160" rx="150" ry="36" fill="#8a5a32"/>' + rect(-150, -160, 300, 260, '#8a5a32')
             + rect(-156, -110, 312, 18, '#5a5f66') + rect(-156, 40, 312, 18, '#5a5f66') + f'<text x="0" y="-20" {FONT} font-size="36" fill="#f4efe2" text-anchor="middle">СОЛОНИНА</text></g>')
    g.append(rect(1300, 700, 360, 200, '#a8763e') + ''.join(f'<rect x="{1320 + (k % 5) * 66}" y="{660 - (k // 5) * 36}" width="56" height="44" rx="8" fill="#d9b26a" stroke="#a8823a" stroke-width="4"/>' for k in range(10))
             + f'<text x="1480" y="830" {FONT} font-size="36" fill="#3a2412" text-anchor="middle">СУХАРИ</text>')
    g.append(sailor(960, 1080, 0.9, 1, extras=('apron',), mouth='sad', brows='worried'))
    g.append(sailor(1700, 1180, 0.85, 0, mouth='sad', brows='worried', look=(-6, 0)))
    g.append(label(960, 160, 'ЦИНГА', t - 0.4, fill='#e8463c', col='#fff', size=60))
    return ''.join(g)


def s_lemon(t):
    k = ease(t / 0.8)
    g = [s_galley(t).replace(label(960, 160, 'ЦИНГА', t - 0.4, fill='#e8463c', col='#fff', size=60), '')]
    g.append(rect(0, 0, W, H, '#000', extra='opacity="0.35"'))
    g.append(sailor(1250, 1500, 1.9, 1, extras=('apron',), mouth='o', brows='up', look=(-7, 0)))
    g.append(f'<g transform="translate({lerp(300, 760, k):.0f} 760)"><circle r="44" fill="#e8b991"/>'
             f'<ellipse cx="40" cy="-50" rx="80" ry="58" fill="#f7d94a"/><ellipse cx="116" cy="-50" rx="12" ry="8" fill="#e9c43a"/><ellipse cx="24" cy="-70" rx="24" ry="12" fill="#fff6a8" opacity="0.7"/></g>')
    if t > 0.8:
        for i in range(6):
            a = math.radians(i * 60 + t * 40)
            g.append(f'<path d="M{800 + 120 * math.cos(a):.0f},{710 + 120 * math.sin(a):.0f} l{20 * math.cos(a):.0f},{20 * math.sin(a):.0f}" stroke="#ffd633" stroke-width="8" stroke-linecap="round"/>')
    return ''.join(g)


# --------------------------------------------------------------- Дикий Запад
def s_west(t, sunset=False, train=True):
    g = [rect(0, 0, W, H, 'url(#sky_sunset)' if sunset else 'url(#sky_desert)'), sun(1500 if not sunset else 960, 160 if not sunset else 470, 60, '#fff3b0' if not sunset else '#ffcf7a')]
    g.append('<path d="M0,520 L200,420 L380,500 L560,380 L760,500 L1200,520 L1400,400 L1600,480 L1920,420 L1920,560 L0,560 Z" fill="#c97a5a" opacity="0.8"/>')
    g.append(rect(0, 540, W, 540, '#e3b47a'))
    if train:
        tx = (t * 120) % 2600 - 600
        g.append(f'<g transform="translate({tx:.0f} 560) scale(0.5)">' + rect(0, -110, 160, 110, '#2e3440') + rect(20, -160, 40, 60, '#2e3440') + rect(160, -80, 200, 80, '#5a2a2a') + rect(380, -80, 200, 80, '#5a2a2a')
                 + ''.join(f'<circle cx="{40 + k * 90}" cy="0" r="24" fill="#111"/>' for k in range(6)) + '</g>')
        for k in range(5):
            d = (t * 60 + k * 40) % 200
            g.append(f'<circle cx="{tx + 20 - d * 0.6:.0f}" cy="{470 - d * 0.6:.0f}" r="{14 + d * 0.15:.0f}" fill="#e8e2d8" opacity="{0.7 * (1 - d / 200):.2f}"/>')
        g.append(rect(0, 568, W, 6, '#6b4426'))
    names = [('САЛУН', '#a8603a'), ('БАНК', '#8a6a4a'), ('ЛАВКА', '#b07a4a'), ('КУЗНИЦА', '#7a5a3a')]
    for side, (bx, sgn) in (('L', (700, -1)), ('R', (1220, 1))):
        for j in range(2):
            f0, f1 = j / 2, (j + 1) / 2
            x0, x1 = lerp(0 if side == 'L' else W, bx, f0), lerp(0 if side == 'L' else W, bx, f1)
            y0t, y1t = lerp(60, 380, f0), lerp(60, 380, f1)
            y0b, y1b = lerp(H + 40, 720, f0), lerp(H + 40, 720, f1)
            nm, col = names[j + (2 if side == 'R' else 0)]
            g.append(f'<polygon points="{x0:.0f},{y0t:.0f} {x1:.0f},{y1t:.0f} {x1:.0f},{y1b:.0f} {x0:.0f},{y0b:.0f}" fill="{col}" stroke="#4a2a1a" stroke-width="6"/>')
            for v in range(1, 9):
                yt, yb = lerp(y0t, y1t, 0), lerp(y0b, y1b, 0)
                g.append(f'<line x1="{x0:.0f}" y1="{lerp(y0t, y0b, v / 9):.0f}" x2="{x1:.0f}" y2="{lerp(y1t, y1b, v / 9):.0f}" stroke="#00000022" stroke-width="3"/>')
            mx = (x0 + x1) / 2
            my = lerp((y0t + y1t) / 2, (y0b + y1b) / 2, 0.12)
            fs = abs(x1 - x0) / max(4, len(nm)) * 0.9
            g.append(f'<text x="{mx:.0f}" y="{my + fs * 0.35:.0f}" {FONT} font-size="{min(70, fs):.0f}" fill="#fff3d8" text-anchor="middle">{nm}</text>')
            g.append(quad((x0, y0t), (x1, y1t), (x0, y0b), (x1, y1b), 0.35, 0.55, 0.65, 0.95, '#3a2010'))
    g.append(f'<polygon points="700,720 1220,720 1700,{H} 220,{H}" fill="#d9a46a"/>')
    tw = (t * 260) % 2400 - 300
    g.append(f'<g transform="translate({tw:.0f} {960 - abs(40 * math.sin(t * 5)):.0f}) rotate({t * 300:.0f})"><circle r="60" fill="none" stroke="#a8823a" stroke-width="10" stroke-dasharray="20 10"/>'
             '<circle r="36" fill="none" stroke="#8a6a3a" stroke-width="8" stroke-dasharray="14 8"/></g>')
    g.append(cowboy(560, 920, 0.5, 0) + cowboy(1380, 900, 0.45, 1, look=(-6, 0)))
    g.append(me(960, 1170, 0.95, look=(0, -6), mouth='o' if not sunset else 'smile', brows='up' if not sunset else None, extras=('zip', 'backpack')))
    if sunset:
        g.append(rect(0, 0, W, H, '#ff8a4a', extra='opacity="0.12"'))
    return ''.join(g)


def s_river(t):
    g = [rect(0, 0, W, H, 'url(#sky_day)'), '<path d="M0,520 L300,300 L520,460 L800,240 L1100,460 L1400,280 L1700,440 L1920,360 L1920,600 L0,600 Z" fill="#8a9ab0"/>',
         '<path d="M700,330 L800,240 L900,330 Z M1320,340 L1400,280 L1480,340 Z" fill="#fff"/>', rect(0, 560, W, 520, '#7aa85a')]
    random.seed(4)
    for _ in range(12):
        x = random.uniform(0, W)
        g.append(f'<polygon points="{x - 40},600 {x},470 {x + 40},600" fill="#2f5a3a"/>')
    g.append(f'<path d="M820,560 Q900,700 700,820 Q500,960 600,{H} L1400,{H} Q1200,960 1300,820 Q1400,700 1000,560 Z" fill="#5aa8d0"/>')
    for k in range(8):
        y = 620 + k * 60
        g.append(f'<path d="M{760 - k * 30 + (t * 60) % 80},{y} q40,-10 80,0 t80,0 t80,0" stroke="#d6f0fa" stroke-width="4" fill="none" opacity="0.7"/>')
    for x, y, r in ((700, 900, 50), (1300, 860, 40), (900, 1000, 60), (1200, 1020, 44)):
        g.append(f'<ellipse cx="{x}" cy="{y}" rx="{r}" ry="{r * 0.6:.0f}" fill="#8a8f96"/>')
    g.append(cowboy(400, 800, 0.4, 2, arms=((80, -200), (120, -200))) + cowboy(1560, 820, 0.42, 0, mouth='sad', brows='worried'))
    sw = 14 * math.sin(t * 4)
    g.append(me(1000, 1180, 1.0, arms=((-80 + sw, -260), (80 + sw, -260)), mouth='line', brows='worried', look=(0, 7)))
    g.append(f'<g transform="translate({1000 + sw:.0f} 860)"><ellipse rx="170" ry="40" fill="#5a5f66"/><ellipse rx="140" ry="28" fill="#8a7a5a"/></g>')
    return ''.join(g)


def s_nugget(t):
    g = [rect(0, 0, W, H, '#5aa8d0'), '<circle cx="960" cy="560" r="560" fill="#5a5f66"/><circle cx="960" cy="560" r="500" fill="#7a6a4a"/>']
    random.seed(6)
    for _ in range(300):
        a, r = random.uniform(0, 6.28), random.uniform(0, 480) ** 0.5 * 22
        g.append(f'<circle cx="{960 + r * math.cos(a):.0f}" cy="{560 + r * math.sin(a) * 0.9:.0f}" r="{random.uniform(3, 9):.1f}" fill="{random.choice(["#8a7a5a", "#6a5a3a", "#9a8a6a", "#5a5f66"])}"/>')
    k = ease((t - 0.4) / 0.6)
    g.append(f'<g transform="translate(1000 600) scale({0.6 + 0.4 * k:.2f})"><path d="M-24,-10 Q-20,-30 0,-28 Q26,-30 28,-6 Q30,16 6,22 Q-26,24 -24,-10 Z" fill="#f2c230"/>'
             '<path d="M-10,-18 Q0,-24 10,-16" stroke="#fff6b0" stroke-width="5" fill="none"/></g>')
    for i in range(8):
        a = math.radians(i * 45 + t * 60)
        L = 60 + 30 * math.sin(t * 6 + i)
        g.append(f'<line x1="{1000 + 50 * math.cos(a):.0f}" y1="{600 + 50 * math.sin(a):.0f}" x2="{1000 + (50 + L) * math.cos(a):.0f}" y2="{600 + (50 + L) * math.sin(a):.0f}" '
                 f'stroke="#fff3a0" stroke-width="6" stroke-linecap="round" opacity="{k:.2f}"/>')
    g.append('<circle cx="1000" cy="600" r="200" fill="url(#glow)" opacity="0.6"/>')
    g.append(label(960, 170, 'ЗОЛОТО!', t - 0.6, size=70))
    return ''.join(g)


# --------------------------------------------------------------- начало XX века
def oldcar(x, y, s, col='#2e3440', t=0):
    return (f'<g transform="translate({x:.0f} {y:.0f}) scale({s:.2f})">' + rect(-160, -90, 320, 70, col, rx=14) + rect(-60, -170, 150, 84, col, rx=10)
            + rect(-46, -158, 120, 56, '#bfe3ff') + rect(130, -80, 40, 30, '#8a8f96', rx=6)
            + ''.join(f'<g transform="translate({wx} -10) rotate({t * 400:.0f})"><circle r="44" fill="#111"/><circle r="18" fill="#bbb"/><line x1="-40" y1="0" x2="40" y2="0" stroke="#bbb" stroke-width="5"/></g>' for wx in (-100, 100))
            + '<circle cx="168" cy="-60" r="14" fill="#ffe08a"/></g>')


def carriage(x, y, s, t=0):
    leg = 18 * math.sin(t * 8)
    return (f'<g transform="translate({x:.0f} {y:.0f}) scale({s:.2f})">'
            '<ellipse cx="-260" cy="-180" rx="110" ry="56" fill="#7a4a2a"/><rect x="-200" y="-300" width="44" height="120" rx="18" fill="#7a4a2a" transform="rotate(20 -180 -240)"/>'
            '<ellipse cx="-130" cy="-300" rx="60" ry="34" fill="#7a4a2a"/>'
            f'<line x1="-320" y1="-140" x2="{-330 + leg:.0f}" y2="0" stroke="#5a3a20" stroke-width="18"/><line x1="-200" y1="-140" x2="{-200 - leg:.0f}" y2="0" stroke="#5a3a20" stroke-width="18"/>'
            + rect(-60, -230, 260, 150, '#3a2a40', rx=20) + rect(-30, -210, 90, 70, '#cfe3f2') + '<line x1="-60" y1="-150" x2="-180" y2="-180" stroke="#3a2a1a" stroke-width="8"/>'
            '<circle cx="0" cy="-40" r="48" fill="none" stroke="#3a2a1a" stroke-width="12"/><circle cx="160" cy="-40" r="48" fill="none" stroke="#3a2a1a" stroke-width="12"/></g>')


def s_city1900(t, evening=False):
    g = [rect(0, 0, W, H, 'url(#sky_dusk)' if evening else 'url(#sky_day)')]
    if not evening:
        g.append(clouds(t, 140, 4, 13, '#f4f4f4'))
    lit = '#ffcf6a' if evening else None
    g.append(facade('L', 760, 300, 700, -60, H, '#8a6a5a', floors=5, cols=4, win='#3a4a5a', lit=lit, shop=['#2e3440', '#4a3a2e'], seed=8))
    g.append(facade('R', 1160, 300, 700, -60, H, '#9a8070', floors=5, cols=4, win='#3a4a5a', lit=lit, shop=['#2e3440', '#4a3a2e'], seed=9))
    g.append(rect(760, 300, 400, 400, '#7a6a6a') + ''.join(rect(790 + c * 90, 330 + r * 90, 50, 60, lit if (lit and (r + c) % 2) else '#3a4a5a') for r in range(4) for c in range(4)))
    g.append(f'<polygon points="760,700 1160,700 1700,{H} 220,{H}" fill="#5a5a60"/>')
    for k in range(10):
        u = (k / 10) ** 1.5
        g.append(f'<line x1="{lerp(760, 220, u):.0f}" y1="{lerp(700, H, u):.0f}" x2="{lerp(1160, 1700, u):.0f}" y2="{lerp(700, H, u):.0f}" stroke="#4a4a50" stroke-width="3"/>')
    for k in range(4):
        u = (k + 1) / 4.5
        for side in (-1, 1):
            x = lerp(960 + side * 220, 960 + side * 820, u ** 1.4)
            yb = lerp(700, 1100, u ** 1.4)
            h = lerp(140, 520, u ** 1.4)
            g.append(f'<line x1="{x:.0f}" y1="{yb:.0f}" x2="{x:.0f}" y2="{yb - h:.0f}" stroke="#1e1e22" stroke-width="{lerp(4, 14, u):.0f}"/>'
                     f'<circle cx="{x:.0f}" cy="{yb - h:.0f}" r="{lerp(8, 26, u):.0f}" fill="{"#fff3b0" if evening else "#d8dde2"}"/>')
            if evening:
                g.append(f'<circle cx="{x:.0f}" cy="{yb - h:.0f}" r="{lerp(40, 160, u):.0f}" fill="url(#glow)" opacity="0.8"/>')
    g.append(crowd(gent, 41, 10, 720, 860, 500, 1420, 0.22, 0.42))
    cx = (t * 160) % 2400 - 300
    g.append(carriage(2100 - cx * 0.7, 960, 0.6, t) + oldcar(cx, 1010, 0.8, '#2e3440', t))
    g.append(me(1620, 1180, 0.95, look=(-7, 0), mouth='o', brows='up'))
    if evening:
        g.append(rect(0, 0, W, H, '#1a1a40', extra='opacity="0.2"'))
    return ''.join(g)


def s_cinema(t, close=False):
    g = [room(520, 160, 1400, 640, '#3a2a2a', '#2a1a1e', '#5a2a2e', '#552629', '#4a2226', line='#00000055', nrad=10, nh=5)]
    fl = 0.85 + 0.15 * math.sin(t * 37) * math.sin(t * 13)
    g.append(rect(600, 200, 720, 400, '#e8e8e0', extra=f'opacity="{fl:.2f}"'))
    rx = 650 + (t * 220) % 620
    g.append(f'<g opacity="{fl:.2f}">' + rect(600, 520, 720, 80, '#bdbdb5') + person(rx, 590, 0.42, top='#3a3a3a', pants='#2a2a2a', skin='#cfcfc8', hair='cap', hair_c='#1a1a1a',
                                                                                      arms=((-60 + 40 * math.sin(t * 10), -400), (60 - 40 * math.sin(t * 10), -400)), mouth='o')
             + rect(600, 200, 720, 400, 'none', extra='stroke="#2a2a2a" stroke-width="10"') + '</g>')
    random.seed(13)
    for _ in range(12):
        x, y = random.uniform(600, 1320), random.uniform(200, 600)
        g.append(f'<line x1="{x:.0f}" y1="{y:.0f}" x2="{x:.0f}" y2="{y + 60:.0f}" stroke="#555" stroke-width="2" opacity="{random.random() * 0.6:.2f}"/>')
    g.append(f'<polygon points="960,{-40} 600,200 1320,600" fill="#fff8d8" opacity="0.08"/>')
    for row in range(5):
        u = (row + 1) / 5
        y = lerp(680, 1180, u ** 1.3)
        s = lerp(0.3, 0.95, u ** 1.3)
        n = int(lerp(10, 5, u))
        for k in range(n):
            x = lerp(lerp(560, -100, u ** 1.3), lerp(1360, 2020, u ** 1.3), (k + 0.5) / n)
            g.append(f'<g transform="translate({x:.0f} {y:.0f}) scale({s:.2f})"><circle cx="0" cy="-60" r="62" fill="{["#2a1a14", "#3a2a1a", "#4a3a2a"][(k + row) % 3]}"/>'
                     f'<rect x="-90" y="-10" width="180" height="120" rx="30" fill="{["#3a3a4a", "#4a3a3a", "#2e3a4a"][(k + row) % 3]}"/></g>')
    g.append(f'<g transform="translate(1680 900)">' + rect(-200, -120, 260, 220, '#1a1210', rx=10) + rect(-190, -40, 240, 26, '#f4efe2') + '</g>')
    g.append(gent(1700, 1090, 0.7, 2, look=(-6, 0)))
    if close:
        g.append(f'<g transform="translate(300 1080)">{me(0, 140, 1.15, look=(8, -6), mouth="smile")}</g>')
    return ''.join(g)


# --------------------------------------------------------------- СССР 80-е
def carpet(x, y, w, h):
    g = [rect(x, y, w, h, '#8a1a1a', rx=8), rect(x + 20, y + 20, w - 40, h - 40, 'none', extra='stroke="#e9c46a" stroke-width="10"')]
    cx, cy = x + w / 2, y + h / 2
    for k in range(4):
        r = 60 + k * 50
        g.append(f'<polygon points="{cx},{cy - r} {cx + r * 1.4},{cy} {cx},{cy + r} {cx - r * 1.4},{cy}" fill="none" stroke="{["#e9c46a", "#1d3b6a", "#f4efe2", "#2e7a4a"][k]}" stroke-width="12"/>')
    for i in range(6):
        for j in range(3):
            g.append(f'<circle cx="{x + 60 + i * (w - 120) / 5:.0f}" cy="{y + 60 + j * (h - 120) / 2:.0f}" r="10" fill="#e9c46a"/>')
    return ''.join(g)


def s_ussr_room(t):
    g = [room(420, 140, 1500, 780, '#a8763e', '#efe6d0', '#d8c9a8', '#d2c3a2', '#e3d4b2', line='#8a5a3244', nrad=14, nh=5)]
    g.append(''.join(f'<line x1="{420 + k * 40}" y1="140" x2="{420 + k * 40}" y2="780" stroke="#c9b894" stroke-width="3"/>' for k in range(27)))
    g.append(carpet(520, 220, 560, 360))
    g.append(rect(1180, 240, 260, 300, '#cfe8f4') + rect(1180, 240, 260, 300, 'none', extra='stroke="#f4f4f0" stroke-width="16"') + rect(1306, 240, 8, 300, '#f4f4f0')
             + rect(1180, 400, 260, 140, '#a8c8a0', extra='opacity="0.6"'))
    g.append(rect(1520, 420, 340, 560, '#6b4426') + rect(1540, 440, 300, 240, '#bfe3f2', extra='opacity="0.35"') + rect(1540, 700, 300, 260, '#5a3a20'))
    for r in range(2):
        for c in range(4):
            x, y = 1570 + c * 70, 530 + r * 100
            g.append(f'<path d="M{x},{y} l14,-50 l14,50 z" fill="#e8f6ff" stroke="#9fcfe8" stroke-width="3"/>' if (r + c) % 2 else
                     f'<rect x="{x}" y="{y - 46}" width="30" height="46" rx="4" fill="#e8f6ff" stroke="#9fcfe8" stroke-width="3"/>')
    g.append(rect(60, 600, 300, 380, '#f4f4f0', rx=30) + rect(80, 680, 260, 6, '#cfcfc8') + rect(300, 720, 14, 80, '#bbb', rx=6) + f'<text x="210" y="660" {FONT} font-size="26" fill="#c0392b" text-anchor="middle">ЗИЛ</text>')
    g.append(rect(500, 760, 700, 200, '#7a4a6a', rx=30) + rect(480, 700, 740, 90, '#8a5a7a', rx=30))
    g.append(me(850, 1180, 1.0, look=(6, -4), mouth='smile'))
    return ''.join(g)


def s_yard(t, call=False):
    g = [rect(0, 0, W, H, 'url(#sky_day)'), clouds(t, 120, 3, 17)]
    for side in ('L', 'R'):
        g.append(facade(side, 700 if side == 'L' else 1220, 240, 640, -100, 900, '#d8d4c8', floors=5, cols=6, win='#5a7a9a', seed=10 if side == 'L' else 11))
    g.append(rect(700, 240, 520, 400, '#cfcabc') + ''.join(rect(720 + c * 84, 260 + r * 74, 50, 44, '#5a7a9a') for r in range(5) for c in range(6)))
    g.append(rect(0, 640, W, 440, '#7ab85a') + f'<polygon points="700,640 1220,640 1500,{H} 420,{H}" fill="#b8b0a0"/>')
    g.append(tree(260, 900, 0.9, '#4a9a3a') + tree(1680, 920, 1.0, '#3f8a3a'))
    g.append('<line x1="1240" y1="760" x2="1280" y2="900" stroke="#c0392b" stroke-width="10"/><line x1="1480" y1="760" x2="1440" y2="900" stroke="#c0392b" stroke-width="10"/>'
             '<line x1="1230" y1="760" x2="1490" y2="760" stroke="#c0392b" stroke-width="12"/>')
    sw = 20 * math.sin(t * 2.5)
    g.append(f'<line x1="1360" y1="760" x2="{1360 + sw:.0f}" y2="860" stroke="#555" stroke-width="5"/>' + rect(1320 + sw, 856, 80, 14, '#8a5a32', rx=4))
    bx, by = 900 + 220 * math.sin(t * 1.8), 960 - abs(160 * math.sin(t * 3.6))
    g.append(kid(700, 1000, 0.55, 0, arms=((-80, -300), 10), mouth='open') + kid(1100, 1010, 0.55, 1, arms=(10, (100, -320))) + kid(560, 860, 0.38, 2) + kid(1300, 870, 0.38, 3))
    g.append(f'<circle cx="{bx:.0f}" cy="{by:.0f}" r="30" fill="#e8463c"/><path d="M{bx - 30:.0f},{by:.0f} q30,-16 60,0" stroke="#fff" stroke-width="5" fill="none"/>')
    jump = abs(60 * math.sin(t * 5))
    g.append('<line x1="1560" y1="1000" x2="1820" y2="1000" stroke="#f2c230" stroke-width="6"/>' + kid(1690, 1040 - jump, 0.5, 4))
    if call:
        g.append(f'<g transform="translate(330 380)">' + rect(-60, -70, 120, 110, '#5a7a9a') + P(0, 260, 0.3, top='#c0392b', hair='bun', hair_c='#6a4a2a', mouth='open', arms=(10, (90, -400)), role='mom') + '</g>')
        g.append(bubble(470, 230, 'УЖИНАТЬ!', 54, t - 0.3))
    return ''.join(g)


def s_queue(t):
    g = [room(560, 260, 1360, 700, '#c8c0b0', '#e8e4dc', '#d8e0d0', '#d2dacb', '#e0e6da', line='#00000022', nrad=12, nh=6)]
    g.append(rect(640, 300, 640, 90, '#2e6a4a') + f'<text x="960" y="365" {FONT} font-size="60" fill="#fff" text-anchor="middle">ПРОДУКТЫ</text>')
    g.append(rect(560, 560, 800, 140, '#8a8f96') + rect(560, 540, 800, 30, '#c9ced4') + ''.join(rect(600 + k * 150, 410, 120, 120, '#efe6d0') for k in range(5)))
    for k in range(5):
        g.append(''.join(rect(610 + k * 150 + j * 36, 440, 28, 60, ['#c0392b', '#e9c46a', '#3d7cc0'][(k + j) % 3], rx=4) for j in range(3)))
    g.append(P(960, 700, 0.42, top='#f4f4f0', hair='bun', hair_c='#a0702a', extras=('apron',), mouth='line', role='seller'))
    pts = [(960 + 70 * math.sin(i * 0.9), lerp(760, 1180, (i / 6) ** 1.2), lerp(0.36, 1.0, (i / 6) ** 1.2), i) for i in range(7)]
    for x, y, s, i in pts:
        fn = [gent, medieval, kid][i % 3] if i % 3 else gent
        g.append(gent(x, y, s, i, mouth='open' if math.sin(t * 4 + i) > 0.3 else 'smile', look=(4 * (-1) ** i, 0)))
    g.append(me(1560, 1200, 0.95, look=(-7, -2), mouth='smile'))
    return ''.join(g)


def s_cassette(t):
    g = [rect(0, 0, W, H, '#c8b08a'), ''.join(rect(0, k * 70, W, 3, '#b8a07a') for k in range(16))]
    g.append(rect(160, 560, 680, 340, '#2e2e34', rx=20) + rect(200, 600, 600, 140, '#1a1a1e', rx=10) + '<circle cx="280" cy="820" r="50" fill="#444"/><circle cx="720" cy="820" r="50" fill="#444"/>'
             + ''.join(rect(380 + k * 60, 790, 46, 30, '#8a8f96', rx=4) for k in range(4)) + f'<text x="500" y="690" {FONT} font-size="34" fill="#e9c46a" text-anchor="middle">ЭЛЕКТРОНИКА</text>')
    g.append(f'<g transform="translate(1260 520) rotate(-8)">' + rect(-320, -200, 640, 400, '#2e3440', rx=24) + rect(-260, -150, 520, 190, '#f4efe2', rx=12)
             + f'<text x="0" y="-90" {HAND} font-size="56" fill="#1d2b4a" text-anchor="middle">Любимые песни</text>'
             + ''.join(f'<g transform="translate({cx} -10) rotate({(t * (300 if cx < 0 else 120)) % 360:.0f})"><circle r="60" fill="#f4efe2"/><circle r="40" fill="#2e3440"/>'
                       + ''.join(f'<rect x="-6" y="-40" width="12" height="18" fill="#f4efe2" transform="rotate({a})"/>' for a in (0, 60, 120, 180, 240, 300)) + '</g>' for cx in (-130, 130))
             + rect(-200, 90, 400, 70, '#555', rx=8) + '</g>')
    g.append(f'<path d="M1100,700 Q{1000 + 40 * math.sin(t * 3):.0f},900 1180,960 Q1380,1000 1300,720" stroke="#4a2a1a" stroke-width="7" fill="none"/>')
    g.append(f'<g transform="translate(1130 510) rotate({-40 + (t * 300) % 360:.0f})">' + rect(-14, -260, 28, 300, '#2e7a4a') + '<polygon points="-14,40 14,40 0,80" fill="#e8c8a0"/><polygon points="-5,62 5,62 0,80" fill="#333"/>' + '</g>')
    g.append(label(1260, 170, 'ПЕРЕМОТКА КАРАНДАШОМ', t - 0.8, size=42))
    return ''.join(g)


def s_camp(t):
    g = [rect(0, 0, W, H, 'url(#sky_dusk)'), stars(50, 21, 360, t), '<path d="M0,600 Q400,520 900,580 T1920,560 L1920,1080 L0,1080 Z" fill="#2a4a2a"/>']
    random.seed(15)
    for _ in range(14):
        x = random.uniform(0, W)
        g.append(f'<polygon points="{x - 50},600 {x},420 {x + 50},600" fill="#1d3a22"/>')
    g.append('<line x1="1600" y1="660" x2="1600" y2="360" stroke="#ddd" stroke-width="8"/>'
             f'<path d="M1600,370 q60,{10 * math.sin(t * 4):.0f} 120,0 l0,70 q-60,{-10 * math.sin(t * 4):.0f} -120,0 Z" fill="#d62a2a"/>')
    for x in (240, 460):
        g.append(rect(x, 560, 180, 110, '#8a6a4a') + f'<polygon points="{x - 20},560 {x + 90},490 {x + 200},560" fill="#a8463a"/>' + rect(x + 70, 600, 40, 70, '#5a3a20'))
    g.append(fireglow(960, 820, 900, t, 0.75))
    for x, y, s, i in [(700, 790, 0.5, 0), (1220, 790, 0.5, 1), (820, 740, 0.38, 2), (1100, 740, 0.38, 3)]:
        g.append(pioneer(x, y, s, i, mouth='open' if math.sin(t * 5 + i) > 0.4 else 'smile'))
    g.append(flame(960, 840, 1.0, t))
    for k in range(10):
        d = (t * 80 + k * 50) % 400
        g.append(f'<circle cx="{960 + 60 * math.sin(t * 2 + k):.0f}" cy="{700 - d:.0f}" r="4" fill="#ffcf4a" opacity="{1 - d / 400:.2f}"/>')
    g.append(pioneer(380, 1180, 1.0, 2, mouth='smile') + me(1560, 1190, 1.0, look=(-8, -2), mouth='smile'))
    return ''.join(g)


# --------------------------------------------------------------- 2000-е
def s_phone(t):
    g = [rect(0, 0, W, H, '#3a4a6a'), '<circle cx="960" cy="540" r="700" fill="url(#glow)" opacity="0.2"/>']
    shake = 6 * math.sin(t * 50) if t < 1.2 else 0
    g.append(f'<g transform="translate({960 + shake:.0f} 560) rotate(-6)">' + rect(-230, -440, 460, 880, '#2e3a4a', rx=70) + rect(-200, -400, 400, 820, '#3a4a5a', rx=60)
             + rect(-160, -340, 320, 280, '#a9d18e', rx=10) + rect(-160, -340, 320, 280, 'none', rx=10, extra='stroke="#1a2a1a" stroke-width="8"'))
    n = 12
    head = int(t * 6)
    for i in range(n):
        p = head - i
        cx = -140 + (p * 22) % 280
        cy = -320 + 22 * ((p * 22) // 280 % 11)
        g.append(rect(cx, cy, 20, 20, '#1a2a1a'))
    g.append(rect(60, -300, 18, 18, '#1a2a1a', rx=9) + f'<text x="-140" y="-80" font-family="monospace" font-size="30" fill="#1a2a1a">7:00</text>'
             + rect(80, -110, 60, 30, 'none', extra='stroke="#1a2a1a" stroke-width="4"') + rect(84, -106, 50, 22, '#1a2a1a') + rect(140, -102, 6, 14, '#1a2a1a'))
    for r in range(4):
        for c in range(3):
            g.append(rect(-150 + c * 110, 20 + r * 90, 80, 60, '#d8dde2', rx=20) + f'<text x="{-110 + c * 110}" y="{62 + r * 90}" {FONT} font-size="30" fill="#2e3a4a" text-anchor="middle">{"123456789*0#"[r * 3 + c]}</text>')
    g.append('</g>')
    if t < 1.2:
        for k in range(3):
            g.append(f'<path d="M{1240 + k * 30},{340 - k * 10} q30,60 0,120" stroke="#ffd633" stroke-width="8" fill="none" opacity="{0.8 - k * 0.2:.2f}"/>')
    g.append(label(1500, 800, 'БАТАРЕЙКА — НЕДЕЛЯ', t - 1.0, size=36))
    return ''.join(g)


def crt(x, y, s, screen='#3d7cc0', t=0):
    return (f'<g transform="translate({x:.0f} {y:.0f}) scale({s:.2f})">' + rect(-180, -300, 360, 300, '#d8d4c8', rx=20) + rect(-150, -270, 300, 220, screen, rx=16)
            + rect(-60, 0, 120, 30, '#c8c4b8') + rect(-120, 30, 240, 20, '#c8c4b8', rx=6) + '</g>')


def s_modem(t):
    g = [room(420, 200, 1500, 760, '#8a6a4a', '#efe6d0', '#cfe0d8', '#c8dad2', '#d8e8e0', line='#00000022', nrad=12, nh=5)]
    g.append(rect(1180, 280, 240, 300, '#bfe3f2') + rect(1180, 280, 240, 300, 'none', extra='stroke="#f4f4f0" stroke-width="14"') + rect(560, 280, 300, 200, '#3d7cc0', extra='opacity="0.2"'))
    g.append(rect(200, 800, 1520, 40, '#a8763e') + rect(240, 840, 30, 240, '#8a5a32') + rect(1650, 840, 30, 240, '#8a5a32'))
    prog = min(1, t / 6)
    g.append(crt(900, 800, 1.3, '#2a5a9a'))
    g.append(rect(740, 520, 320, 140, '#e8e8e0', rx=6) + f'<text x="900" y="570" {FONT} font-size="26" fill="#1b1a22" text-anchor="middle">ПОДКЛЮЧЕНИЕ...</text>'
             + rect(770, 600, 260, 30, '#fff', extra='stroke="#555" stroke-width="3"') + rect(774, 604, 252 * prog, 22, '#2a8a3a'))
    g.append(rect(1200, 380, 160, 420, '#d8d4c8', rx=10) + rect(1220, 420, 120, 20, '#888') + rect(1220, 460, 120, 20, '#888') + '<circle cx="1280" cy="560" r="14" fill="#2a8a3a"/>')
    g.append(rect(400, 740, 220, 60, '#2e2e34', rx=10) + ''.join(f'<circle cx="{430 + k * 36}" cy="770" r="9" fill="{"#5aff5a" if math.sin(t * (9 + k * 3)) > 0 else "#2a4a2a"}"/>' for k in range(5)))
    g.append(rect(1460, 730, 180, 70, '#e8e2d2', rx=20) + '<path d="M1470,740 q80,-60 160,0" stroke="#c0392b" stroke-width="22" fill="none" stroke-linecap="round"/>')
    for k in range(3):
        r = 30 + ((t * 90 + k * 30) % 90)
        g.append(f'<path d="M{620 + r * 0.4:.0f},{740 - r:.0f} a{r:.0f},{r:.0f} 0 0 1 {r * 0.6:.0f},{r * 0.8:.0f}" stroke="#ffd633" stroke-width="6" fill="none" opacity="{0.8 - r / 140:.2f}"/>')
    g.append(me(520, 1240, 1.05, look=(8, -4), mouth='line', brows='worried', arms=(10, (160, -330))))
    g.append(f'<text x="560" y="{560 - 20 * math.sin(t * 7):.0f}" {FONT} font-size="44" fill="#1b1a22" opacity="0.7">ПШШ-ТРРР…</text>')
    return ''.join(g)


def s_club(t):
    g = [room(560, 260, 1360, 640, '#2a2a34', '#1a1a22', '#262634', '#24242f', '#2e2e3a', line='#ffffff11', nrad=10, nh=5)]
    for k, c in enumerate(('#e8463c', '#3d7cc0', '#5aa04a')):
        g.append(rect(620 + k * 260, 300, 200, 260, c, extra='opacity="0.7"') + rect(640 + k * 260, 330, 160, 40, '#fff', extra='opacity="0.6"'))
    g.append(rect(1100, 380, 220, 120, '#1b1a22') + f'<text x="1210" y="430" {FONT} font-size="26" fill="#ffd633" text-anchor="middle">ЧАС ИГРЫ</text>'
             f'<text x="1210" y="474" {FONT} font-size="26" fill="#ffd633" text-anchor="middle">= 2 МОРОЖЕНЫХ</text>')
    for row in range(4):
        u = (row + 1) / 4
        y = lerp(660, 1120, u ** 1.3)
        s = lerp(0.3, 0.95, u ** 1.3)
        for side in (-1, 1):
            for k in range(2):
                x = 960 + side * lerp(120 + k * 140, 360 + k * 420, u ** 1.3)
                scr = ['#3d7cc0', '#5aa04a', '#c0392b', '#e9a23b'][(row + k + (side > 0)) % 4]
                g.append(f'<circle cx="{x:.0f}" cy="{y - 200 * s:.0f}" r="{220 * s:.0f}" fill="{scr}" opacity="0.18"/>')
                g.append(crt(x, y - 100 * s, s * 0.8, scr))
                g.append(f'<g transform="translate({x:.0f} {y + 60 * s:.0f}) scale({s:.2f})"><circle cx="0" cy="-60" r="62" fill="#1a1210"/><rect x="-90" y="-10" width="180" height="120" rx="30" fill="#2e2e3a"/></g>')
    g.append(me(960, 1220, 1.0, look=(0, -6), mouth='open' if math.sin(t * 4) > 0 else 'smile', extras=('zip', 'headphones')))
    if t > 0.6:
        g.append(f'<g opacity="{ease(t - 0.6):.2f}" {FONT} font-size="48" fill="#ffd633"><text x="300" y="300">ДАВАЙ!</text><text x="1480" y="260">ПРИКРОЙ!</text></g>')
    return ''.join(g)


def s_cd(t):
    g = [rect(0, 0, W, H, '#d8c8a8'), ''.join(rect(0, k * 70, W, 3, '#c8b898') for k in range(16))]
    g.append(f'<g transform="translate(760 560) rotate({t * 10:.1f})"><circle r="330" fill="#e8ecf0"/><circle r="330" fill="url(#cyan)" opacity="0.5"/>'
             '<path d="M-200,-200 A280,280 0 0 1 200,-200" stroke="#ff9ad0" stroke-width="30" fill="none" opacity="0.4"/>'
             '<path d="M-220,180 A280,280 0 0 0 220,180" stroke="#9affc8" stroke-width="30" fill="none" opacity="0.4"/>'
             '<circle r="70" fill="#c8ccd2"/><circle r="40" fill="#d8c8a8"/></g>')
    txt = 'МОИ ПЕСНИ'
    n = int(min(len(txt), t * 5))
    g.append(f'<text x="760" y="420" {HAND} font-size="86" fill="#1d2b4a" text-anchor="middle">{txt[:n]}</text>')
    g.append(f'<g transform="translate({760 + n * 28 - 120:.0f} 360) rotate(30)">' + rect(-16, -200, 32, 200, '#1b1a22', rx=8) + '<polygon points="-16,0 16,0 0,30" fill="#1b1a22"/></g>')
    g.append(rect(1240, 160, 520, 760, '#fff', rx=10, extra='filter="url(#shadow)"'))
    for i in range(20):
        k = ease((t - 0.3 - i * 0.08) / 0.2)
        g.append(f'<text x="1280" y="{214 + i * 36}" {HAND} font-size="32" fill="#1d2b4a" opacity="{k:.2f}">{i + 1}. песня</text>')
    g.append(label(820, 140, '20 ПЕСЕН НА ОДНОМ ДИСКЕ!', t - 1.2, size=46))
    return ''.join(g)


# --------------------------------------------------------------- 2100
def robot(x, y, s, t=0, tray=True):
    bob = 10 * math.sin(t * 3)
    return ol(f'<g transform="translate({x:.0f} {y + bob:.0f}) scale({s:.2f})"><ellipse cx="0" cy="40" rx="120" ry="20" fill="#000" opacity="0.15"/>'
              + rect(-100, -320, 200, 300, '#eef4f8', rx=90) + rect(-80, -480, 160, 140, '#eef4f8', rx=60) + rect(-60, -450, 120, 70, '#1d2b4a', rx=30)
              + '<circle cx="-26" cy="-416" r="12" fill="#5ff0ff"/><circle cx="26" cy="-416" r="12" fill="#5ff0ff"/><path d="M-20,-396 q20,12 40,0" stroke="#5ff0ff" stroke-width="5" fill="none"/>'
              + (rect(80, -240, 160, 18, '#c8d4dc', rx=8) + rect(110, -270, 50, 30, '#f2c230', rx=8) + '<circle cx="200" cy="-258" r="18" fill="#e8463c"/>' if tray else '')
              + '</g>')


def s_future_room(t):
    g = [room(420, 180, 1500, 760, '#e8f4fa', '#f4fbff', '#dff2fa', '#d8eef8', '#eaf7fc', line='#5ad8f055', nrad=12, nh=5, lw=4)]
    g.append(rect(420, 180, 1080, 580, '#ffffff', extra=f'opacity="{0.2 + 0.1 * math.sin(t * 2):.2f}"'))
    g.append(rect(1000, 240, 440, 300, 'url(#sky_future)', rx=30) + rect(1000, 240, 440, 300, 'none', rx=30, extra='stroke="#bfefff" stroke-width="10"'))
    g.append(''.join(rect(1040 + k * 70, 420 - k * 30, 40, 120 + k * 30, '#bcd8e8', rx=10) for k in range(6)))
    for k in range(3):
        x = (t * (200 + k * 80) + k * 300) % 600 + 980
        g.append(f'<ellipse cx="{x:.0f}" cy="{300 + k * 50}" rx="36" ry="12" fill="#5a7a9a"/><ellipse cx="{x:.0f}" cy="{294 + k * 50}" rx="18" ry="10" fill="#9ff3ff"/>')
    g.append('<line x1="420" y1="300" x2="0" y2="200" stroke="#5ff0ff" stroke-width="8" opacity="0.6"/><line x1="1500" y1="300" x2="1920" y2="200" stroke="#5ff0ff" stroke-width="8" opacity="0.6"/>')
    g.append(rect(120, 780, 760, 160, '#ffffff', rx=60) + rect(120, 740, 760, 70, '#bfe9ff', rx=30) + rect(120, 680, 160, 120, '#e8dcff', rx=40))
    g.append(lying(820, 790, 0.85, mouth='o', brows='up', look=(6, -6)) + rect(120, 790, 760, 150, '#ffffff', rx=60))
    k = ease(t / 3)
    g.append(robot(lerp(1500, 1060, k), 1060, 0.9, t))
    g.append(bubble(1180, 420 if t > 0 else 420, 'ДОБРОЕ УТРО!', 44, t - 1.5, fill='#eaffff'))
    return ''.join(g)


def s_museum(t):
    g = [room(600, 240, 1320, 700, '#e8e4dc', '#f4f2ee', '#efebe4', '#ebe7e0', '#f6f4f0', line='#00000018', nrad=10, nh=6)]
    g.append(rect(820, 300, 280, 70, '#1d2b4a') + f'<text x="960" y="350" {FONT} font-size="40" fill="#fff" text-anchor="middle">МУЗЕЙ ЭПОХ</text>')
    booths = [('fire', 'L', 0.25), ('pyramid', 'R', 0.25), ('column', 'L', 0.6), ('castle', 'R', 0.6)]
    for ic, side, u in booths:
        sg = -1 if side == 'L' else 1
        x = 960 + sg * lerp(380, 820, u)
        y = lerp(560, 860, u)
        s = lerp(0.6, 1.3, u)
        g.append(f'<g transform="translate({x:.0f} {y:.0f}) scale({s:.2f})">' + rect(-150, -180, 300, 220, '#d8e8f0', rx=10, extra='opacity="0.6"') + rect(-160, 40, 320, 70, '#c8c0b0')
                 + icon(ic, 0, -60, 1.2) + rect(-150, -180, 300, 220, 'none', rx=10, extra='stroke="#fff" stroke-width="6"') + '</g>')
    g.append(crowd(future_kid, 51, 5, 720, 880, 640, 1280, 0.3, 0.55))
    g.append(me(960, 1200, 1.0, look=(0, -6), mouth='smile'))
    return ''.join(g)


def s_exhibit(t, ask=False):
    g = [rect(0, 0, W, H, '#f4f2ee'), rect(0, 800, W, 280, '#e3ded4')]
    g.append(rect(300, 120, 1320, 700, '#e3d4b2') + rect(300, 120, 1320, 700, 'none', extra='stroke="#cfc6b2" stroke-width="10"'))
    g.append(rect(1250, 220, 260, 240, '#bfe3f2') + rect(1250, 220, 260, 240, 'none', extra='stroke="#fff" stroke-width="12"') + rect(1240, 460, 280, 20, '#fff'))
    g.append(f'<g transform="translate(1330 448) rotate(-8)">' + rect(-28, -50, 56, 100, '#1b1a22', rx=10) + rect(-22, -42, 44, 80, '#3d7cc0', rx=6) + '</g>')
    g.append(rect(360, 560, 520, 160, '#8a5a7a', rx=20) + rect(360, 520, 160, 70, '#f4f4f0', rx=20) + rect(360, 600, 520, 40, '#a8789a', rx=10))
    g.append(rect(940, 560, 300, 20, '#a8763e') + rect(960, 580, 16, 200, '#8a5a32') + rect(1200, 580, 16, 200, '#8a5a32')
             + '<polygon points="1000,560 1180,560 1160,470 1020,470" fill="#2e3440"/><polygon points="1026,476 1156,476 1170,552 1012,552" fill="#9fd3ff"/>')
    g.append(rect(760, 150, 400, 80, '#1d2b4a') + f'<text x="960" y="204" {FONT} font-size="34" fill="#fff" text-anchor="middle">НАЧАЛО XXI ВЕКА</text>')
    for x in (300, 960, 1620):
        g.append(rect(x - 10, 760, 20, 160, '#c9a43a'))
    g.append('<path d="M310,800 Q630,860 950,800 Q1290,860 1610,800" stroke="#c0392b" stroke-width="14" fill="none"/>')
    g.append(future_kid(500, 1200, 0.9, 0, look=(6, -4)) + future_kid(820, 1220, 0.95, 1, look=(8, -6), arms=(10, (150, -440))) + future_kid(1500, 1210, 0.92, 2, look=(-6, -4)))
    if ask:
        g.append(bubble(820, 400, 'КОМПЬЮТЕР В КАРМАНЕ?!', 46, t - 0.4, fill='#eaffff'))
    return ''.join(g)


def s_icons(t):
    g = [rect(0, 0, W, H, 'url(#light_bg)')]
    for i, e in enumerate(ERAS):
        k = pop(t, 0.12 * i, 0.3)
        if k <= 0:
            continue
        x, y = 260 + (i % 5) * 350, 340 + (i // 5) * 380
        g.append(f'<g transform="translate({x} {y}) scale({k:.2f})"><circle r="140" fill="#fff" stroke="#1b1a22" stroke-width="8"/>{icon(e[0], 0, 0, 1.1)}</g>'
                 f'<text x="{x}" y="{y + 200}" {FONT} font-size="30" fill="#1b1a22" text-anchor="middle" opacity="{min(1, k):.2f}">{e[3]}</text>')
    return ''.join(g)


def s_home(t):
    g = [room(420, 180, 1500, 760, '#b08a5a', '#f4efe2', '#e8dcc0', '#e2d6ba', '#ece2c8', line='#00000018', nrad=12, nh=5)]
    g.append(rect(1100, 260, 300, 260, '#bfe3f2') + rect(1100, 260, 300, 260, 'none', extra='stroke="#fff" stroke-width="14"') + sun(1300, 340, 30))
    g.append('<polygon points="1100,260 1400,260 1900,1080 900,1080" fill="url(#beam)" opacity="0.3"/>')
    g.append(rect(100, 760, 760, 180, '#3d7cc0', rx=40) + rect(100, 720, 220, 120, '#f4f4f0', rx=40))
    g.append(me(500, 1200, 1.0, look=(10, 2), mouth='o', brows='up'))
    g.append(rect(1020, 760, 320, 260, '#8a5a32') + rect(1000, 740, 360, 30, '#a8763e') + rect(1060, 840, 240, 12, '#6b4426'))
    k = ease((t - 0.6) / 0.8)
    g.append(f'<circle cx="1110" cy="728" r="{90 * k:.0f}" fill="url(#glow)"/><path d="M1096,730 Q1098,716 1110,716 Q1124,716 1124,730 Q1124,740 1110,740 Q1096,740 1096,730 Z" fill="#f2c230"/>')
    g.append('<path d="M1210,736 L1300,728 L1290,744 L1220,746 Z" fill="#a8603a"/><path d="M1210,736 L1300,728" stroke="#c0392b" stroke-width="4"/>')
    if k > 0.5:
        g.append(label(1180, 600, 'ЗОЛОТО + МИСКА ИЗ РИМА', t - 1.2, size=34))
    return ''.join(g)


def s_outro(t):
    g = [rect(0, 0, W, H, 'url(#light_bg)'), '<circle cx="960" cy="540" r="800" fill="url(#glow)" opacity="0.6"/>']
    for i, e in enumerate(ERAS):
        a = math.radians(i * 36 + t * 10)
        g.append(icon(e[0], 960 + 820 * math.cos(a), 540 + 440 * math.sin(a), 0.7))
    k = ease(t / 0.5)
    g.append(f'<g opacity="{k:.2f}"><image x="810" y="90" width="300" height="300" href="data:image/png;base64,{ICON}"/></g>')
    g.append(f'<g transform="translate(960 520) scale({0.8 + 0.2 * k:.2f})" opacity="{k:.2f}" filter="url(#shadow)"><text {FONT} font-size="70" fill="#1d3b2a" text-anchor="middle">А В КАКОЙ ЭПОХЕ</text>'
             f'<text y="90" {FONT} font-size="70" fill="#1d3b2a" text-anchor="middle">ОСТАЛСЯ БЫ ТЫ?</text></g>')
    k2 = pop(t, 0.8, 0.4)
    if k2 > 0:
        g.append(f'<g transform="translate(960 790) rotate(-2) scale({k2:.2f})" filter="url(#shadow)"><rect x="-470" y="-62" width="940" height="110" rx="20" fill="#ffd633" stroke="#1d3b2a" stroke-width="6"/>'
                 f'<text y="14" {FONT} font-size="60" fill="#1d3b2a" text-anchor="middle">ПИШИ В КОММЕНТАРИЯХ!</text></g>')
    g.append(f'<text x="960" y="1000" {FONT} font-size="40" fill="#1d3b2a" text-anchor="middle" opacity="{k:.2f}">AI LIGHT PROTOCOL</text>')
    return ''.join(g)


# --------------------------------------------------------------- камера, плашки, субтитры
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
    return (f'<g transform="translate(60 60)" filter="url(#shadow)"><rect x="0" y="0" width="{w}" height="64" rx="14" fill="#fff" stroke="#1b1a22" stroke-width="5"/>'
            f'<text x="30" y="45" {FONT} font-size="36" fill="#1b1a22">{text}</text></g>')


WORDS = [(time_of_char(m.start()), m.group()) for m in re.finditer(r'\S+', TEXT)]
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


# --------------------------------------------------------------- монтаж
IN = ((960, 540, 1.0), (960, 540, 1.08))
OUTM = ((960, 540, 1.08), (960, 540, 1.0))
STILL = ((960, 540, 1.0), (960, 540, 1.0))


def Z(cx, cy, z):
    return ((cx, cy, z), (cx, cy, z * 1.08))


def PAN(x0, x1, y=540, z=1.25):
    return ((x0, y, z), (x1, y, z))


SCENES = {
    'cave': lambda t, kw: cave(t, **kw), 'cave_food': lambda t, kw: s_cave_food(t), 'forest': lambda t, kw: s_forest(t, **kw),
    'campfire': lambda t, kw: s_campfire(t, **kw), 'watch': lambda t, kw: s_watch(t, **kw), 'title': lambda t, kw: s_title(t),
    'timeline': lambda t, kw: s_timeline(t), 'egypt': lambda t, kw: s_egypt(t, **kw), 'egypt_bread': lambda t, kw: s_egypt_bread(t),
    'rome': lambda t, kw: s_rome(t, **kw), 'thermo': lambda t, kw: s_thermo(t), 'terms': lambda t, kw: s_terms(t), 'rome_night': lambda t, kw: s_rome_night(t),
    'castle_room': lambda t, kw: s_castle_room(t), 'med_bath': lambda t, kw: s_med_bath(t), 'feast': lambda t, kw: s_feast(t, **kw),
    'castle_night': lambda t, kw: s_castle_night(t), 'deck': lambda t, kw: s_deck(t, **kw), 'galley': lambda t, kw: s_galley(t), 'lemon': lambda t, kw: s_lemon(t),
    'west': lambda t, kw: s_west(t, **kw), 'river': lambda t, kw: s_river(t), 'nugget': lambda t, kw: s_nugget(t),
    'city1900': lambda t, kw: s_city1900(t, **kw), 'cinema': lambda t, kw: s_cinema(t, **kw),
    'ussr_room': lambda t, kw: s_ussr_room(t), 'yard': lambda t, kw: s_yard(t, **kw), 'queue': lambda t, kw: s_queue(t), 'cassette': lambda t, kw: s_cassette(t),
    'camp': lambda t, kw: s_camp(t), 'phone': lambda t, kw: s_phone(t), 'modem': lambda t, kw: s_modem(t), 'club': lambda t, kw: s_club(t), 'cd': lambda t, kw: s_cd(t),
    'future_room': lambda t, kw: s_future_room(t), 'museum': lambda t, kw: s_museum(t), 'exhibit': lambda t, kw: s_exhibit(t, **kw),
    'icons': lambda t, kw: s_icons(t), 'home': lambda t, kw: s_home(t), 'outro': lambda t, kw: s_outro(t),
}
for _n in range(1, 11):
    SCENES[f'day{_n}'] = (lambda n: (lambda t, kw: s_daycard(t, n)))(_n)
for _k in FACTS:
    SCENES[f'fact_{_k}'] = (lambda k: (lambda t, kw: s_fact(t, k)))(_k)

SPIN = {'kw': {'spin': True, 'flash': True}}
SHOTS = [
    (0, 'cave', ((960, 520, 1.35), (960, 500, 1.1)), {'kw': {'figure': 'shadow'}}),
    ('Вчера вечером ты нашёл', 'watch', IN, {}),
    ('Ты нажал на кнопку', 'watch', Z(960, 640, 1.2), SPIN),
    ('Что если бы ты прожил', 'title', STILL, {}),
    ('У тебя десять дней', 'timeline', STILL, {}),
    ('День первый', 'day1', STILL, {}),
    ('Мохнатый гость у входа', 'cave', IN, {'kw': {'figure': 'man', 'day': True, 'hero': 'sit'}}),
    ('Он протягивает тебе горсть', 'cave_food', IN, {}),
    ('Весь день ты ходишь', 'forest', IN, {}),
    ('Это можно есть', 'forest', OUTM, {'kw': {'labels': True}}),
    ('Вечером все садятся у костра', 'campfire', IN, {}),
    ('Ты засыпаешь на шкуре', 'campfire', Z(700, 760, 1.4), {'kw': {'sleep': True}}),
    ('И часы на руке тихо', 'watch', Z(960, 640, 1.2), SPIN),
    ('День второй', 'day2', STILL, {}),
    ('Жара. Песок.', 'egypt', ((960, 400, 1.3), (960, 540, 1.0)), {}),
    ('Ты думал, что пирамиды', 'egypt', Z(800, 800, 1.6), {'kw': {'close': True}}),
    ('Но по раскопкам', 'egypt_bread', IN, {}),
    ('Хлеб, лук, рыбу', 'fact_eg', STILL, {}),
    ('У них были пекарни', 'egypt_bread', Z(1300, 700, 1.4), {}),
    ('Тебе дают верёвку', 'egypt', Z(1100, 800, 1.5), {}),
    ('Но когда солнце садится', 'egypt', OUTM, {'kw': {'sunset': True}}),
    ('Щелчок часов.', 'watch', Z(960, 640, 1.2), SPIN),
    ('День третий', 'day3', STILL, {}),
    ('Шум, крики торговцев', 'rome', IN, {}),
    ('Высокие. В несколько', 'rome', ((960, 540, 1.0), (600, 450, 1.3)), {'kw': {'label_on': True}}),
    ('Ты проголодался', 'rome', Z(1300, 700, 1.4), {}),
    ('На каждом углу', 'thermo', IN, {}),
    ('Две тысячи лет назад у римлян', 'fact_ro', STILL, {}),
    ('Днём ты идёшь в термы', 'terms', IN, {}),
    ('Это не просто баня', 'terms', PAN(700, 1300, 640, 1.3), {}),
    ('Вечером ты смотришь на город', 'rome_night', OUTM, {}),
    ('День четвёртый', 'day4', STILL, {}),
    ('Каменные стены. Холод', 'castle_room', IN, {}),
    ('Ты ожидал, что в Средневековье', 'med_bath', IN, {}),
    ('Чистота считалась', 'fact_md', STILL, {}),
    ('Днём в замке готовятся', 'feast', Z(960, 520, 1.6), {}),
    ('А вечером — пир при свечах', 'feast', OUTM, {'kw': {'eat': True}}),
    ('и все едят руками', 'feast', Z(700, 900, 1.5), {'kw': {'eat': True}}),
    ('Ты засыпаешь сытый', 'castle_night', IN, {}),
    ('День пятый', 'day5', STILL, {}),
    ('Ты просыпаешься от того', 'deck', IN, {}),
    ('Моряки плывут уже', 'deck', OUTM, {'kw': {'sailors': True}}),
    ('А болезнь под названием', 'galley', IN, {}),
    ('Её вызывает нехватка', 'fact_sc', STILL, {}),
    ('Ты вспоминаешь, что в кармане', 'lemon', IN, {}),
    ('А вечером с мачты', 'deck', ((960, 600, 1.2), (960, 500, 1.0)), {'kw': {'land': True, 'sunset': True}}),
    ('Щелчок часов.', 'watch', Z(960, 640, 1.2), dict(SPIN, nth=1)),
    ('День шестой', 'day6', STILL, {}),
    ('Пыль, жара, перекати-поле', 'west', IN, {}),
    ('Сюда люди приезжали', 'west', Z(960, 480, 1.4), {}),
    ('В тысяча восемьсот сорок', 'fact_gd', STILL, {}),
    ('Ты берёшь лоток', 'river', IN, {}),
    ('И вдруг на дне лотка', 'nugget', IN, {}),
    ('Вечером ты едешь в город', 'west', OUTM, {'kw': {'sunset': True, 'train': False}}),
    ('День седьмой', 'day7', STILL, {}),
    ('Ты стоишь на улице большого', 'city1900', IN, {}),
    ('А вечером зажигаются', 'city1900', OUTM, {'kw': {'evening': True}}),
    ('Ты идёшь в кино', 'cinema', IN, {}),
    ('Для них это магия', 'fact_ci', STILL, {}),
    ('Ты сидишь в этом зале', 'cinema', OUTM, {'kw': {'close': True}}),
    ('Щелчок часов.', 'watch', Z(960, 640, 1.2), dict(SPIN, nth=2)),
    ('День восьмой', 'day8', STILL, {}),
    ('Ты просыпаешься в обычной', 'ussr_room', IN, {}),
    ('Дети гоняют мяч', 'yard', IN, {}),
    ('Домой зовут криком', 'yard', Z(500, 400, 1.4), {'kw': {'call': True}}),
    ('Ты идёшь в магазин', 'queue', IN, {}),
    ('Дома тебя ждёт кассетный', 'cassette', IN, {}),
    ('Летом половина детей', 'camp', IN, {}),
    ('День девятый', 'day9', STILL, {}),
    ('Ты просыпаешься от писка', 'phone', IN, {}),
    ('Ты хочешь зайти в интернет', 'modem', IN, {}),
    ('После школы ты идёшь', 'club', IN, {}),
    ('А вечером ты записываешь', 'cd', IN, {}),
    ('День десятый', 'day10', STILL, {}),
    ('Ты открываешь глаза в комнате', 'future_room', IN, {}),
    ('Ты выходишь на улицу и идёшь', 'museum', IN, {}),
    ('Это зал «Как жили', 'exhibit', IN, {}),
    ('Дети будущего с удивлением', 'exhibit', Z(820, 500, 1.2), {'kw': {'ask': True}}),
    ('И ты понимаешь главное', 'icons', STILL, {}),
    ('Часы на руке щёлкают', 'watch', Z(960, 640, 1.2), SPIN),
    ('Ты просыпаешься дома', 'home', IN, {}),
    ('Только на тумбочке', 'home', Z(1160, 720, 1.8), {}),
    ('А в какой эпохе', 'outro', STILL, {}),
]
DAY_OF = {}
NOSUB = {'title', 'outro', 'timeline', 'icons'} | {f'day{i}' for i in range(1, 11)} | {f'fact_{k}' for k in FACTS}
NOCAM = NOSUB
MAX_SHOT = 6.0
POI = [(760, 600, 1.3), (1160, 600, 1.3), (960, 460, 1.35), (960, 700, 1.25)]
NOSPLIT = {'watch'} | NOSUB


def timeline():
    rows, day = [], 0
    for k, img, mv, opt in SHOTS:
        t0 = 0.0 if k == 0 else T(k, opt.get('nth', 0)) - 0.08
        if img.startswith('day'):
            day = int(img[3:])
        rows.append([t0, img, mv, opt, day if img not in ('watch', 'outro', 'icons', 'home') else 0])
    for i in range(1, len(rows)):
        if rows[i][0] <= rows[i - 1][0] + 0.6:
            rows[i][0] = rows[i - 1][0] + 0.8
    out = []
    for i, (t, img, mv, opt, day) in enumerate(rows):
        end = rows[i + 1][0] if i + 1 < len(rows) else TOTAL
        cuts = [t]
        while img not in NOSPLIT and end - cuts[-1] > MAX_SHOT + 1:
            c0 = cuts[-1]
            cand = [x - 0.1 for x in ALL_SIL if c0 + 3.0 < x < c0 + MAX_SHOT and x < end - 2.5]
            cuts.append(min(cand, key=lambda x: abs(x - (c0 + 4.5))) if cand else c0 + 4.5)
        cuts.append(end)
        for j in range(len(cuts) - 1):
            m = mv if j == 0 else (lambda p: ((p[0] - 40, p[1], p[2]), (p[0] + 40, p[1], p[2] * 1.06)))(POI[(i + j) % len(POI)])
            out.append(dict(f0=round(cuts[j] * FPS), f1=round(cuts[j + 1] * FPS), img=img, move=m, kw=opt.get('kw', {}),
                            flags=opt.get('flags', {}), day=day, t0=cuts[j] - t))
    return out


def frame_svg(sh, t, Tt):
    gen.ANIM, gen.NOW, gen.FLAGS, gen.TALK = True, t + sh['t0'], {}, set()
    body = SCENES[sh['img']](t + sh['t0'], sh['kw'])
    if sh['img'] not in NOCAM:
        body = camera(body, sh['move'], t, Tt, sh['flags'].get('shake', 0))
        if sh['day']:
            body += chip(f"ДЕНЬ {sh['day']} · {ERAS[sh['day'] - 1][3]}")
    if sh['f0'] < 3 and t < 0.4:
        body += rect(0, 0, W, H, '#000', extra=f'opacity="{1 - t / 0.4:.2f}"')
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


# --------------------------------------------------------------- звук
def soft_music(sec):
    """Тёплая спокойная подложка: мягкие аккорды + щипковые ноты (C-Am-F-G)."""
    sr = sfx.SR
    n = int(sec * sr)
    x = np.zeros(n)
    chords = [(261.6, 329.6, 392.0), (220.0, 261.6, 329.6), (174.6, 220.0, 261.6), (196.0, 246.9, 293.7)]
    bar = 3.2
    tt = np.arange(int(bar * sr)) / sr
    pad_env = np.minimum(1, tt / 0.8) * np.minimum(1, (bar - tt) / 0.8)
    for b in range(int(sec / bar) + 1):
        ch = chords[b % 4]
        a = int(b * bar * sr)
        pad = sum(np.sin(2 * np.pi * f * tt) + 0.4 * np.sin(2 * np.pi * f * 2.003 * tt) for f in ch) * pad_env * 0.12
        pad += np.sin(2 * np.pi * ch[0] / 2 * tt) * pad_env * 0.2
        x[a:a + len(pad)] += pad[:max(0, n - a)]
        step = bar / 8
        ts = np.arange(int(step * 2 * sr)) / sr
        env = np.exp(-ts / 0.25)
        for k in range(8):
            f = ch[[0, 1, 2, 1, 2, 0, 1, 2][k]] * 2
            note = (np.sin(2 * np.pi * f * ts) + 0.25 * np.sin(4 * np.pi * f * ts)) * env * (0.22 if k % 2 == 0 else 0.14)
            s = a + int(k * step * sr)
            x[s:s + len(note)] += note[:max(0, n - s)]
    return x / (np.abs(x).max() + 1e-9)


def build_audio(path):
    n = int(TOTAL * sfx.SR)
    raw = subprocess.run(f'ffmpeg -v error -i "{VOICE}" -ac 1 -ar {sfx.SR} -f f32le -', shell=True, check=True, capture_output=True).stdout
    v = np.frombuffer(raw, dtype=np.float32).astype(np.float64)
    voice = np.zeros(n)
    voice[:min(len(v), n)] = v[:n]
    act = np.abs(voice) > 0.02 * np.abs(voice).max()
    vr = np.sqrt(np.mean(voice[act] ** 2))
    amb = np.zeros(n)

    def tt(a, nth=0):
        return T(a, nth) if isinstance(a, str) else a

    def bed(a, b, fn, g, fi=1.0, fo=1.0, **kw):
        a, b = tt(a), tt(b)
        if b <= a:
            return
        x = sfx.fade(fn(b - a, **kw), fi, fo) * g * vr
        k = int(a * sfx.SR)
        amb[k:k + len(x)] += x[:n - k]

    def hit(t, fn, g, nth=0, **kw):
        t = tt(t, nth)
        x = fn(**kw) * g * np.abs(voice).max()
        k = int(t * sfx.SR)
        amb[k:k + len(x)] += x[:max(0, n - k)]

    E = TOTAL
    bed('Что если бы ты прожил', E, soft_music, 0.16, fi=2, fo=4)
    bed(0, 'Вчера вечером ты нашёл', sfx.fire, 0.12, fi=0.5)
    bed(0, 'Вчера вечером ты нашёл', sfx.drone, 0.06)
    hit(1.0, sfx.boom, 0.25)
    bed('Вчера вечером ты нашёл', 'Что если бы ты прожил', sfx.ticks, 0.25, period=0.5)
    for ph, nth in (('Ты нажал на кнопку', 0), ('И часы на руке тихо', 0), ('Щелчок часов.', 0), ('Щелчок часов.', 1), ('Щелчок часов.', 2), ('Часы на руке щёлкают', 0)):
        hit(T(ph, nth), sfx.tap, 0.5, n=1)
        hit(T(ph, nth) + 0.2, sfx.riser, 0.25)
        hit(T(ph, nth) + 1.2, sfx.whoosh, 0.35)
    hit('Что если бы ты прожил', sfx.boom, 0.35)
    for i in range(1, 11):
        name = ['первый', 'второй', 'третий', 'четвёртый', 'пятый', 'шестой', 'седьмой', 'восьмой', 'девятый', 'десятый'][i - 1]
        hit(T(f'День {name}') - 0.3, sfx.whoosh, 0.3)
    for k in FACTS:
        pass
    for a, b, fn, g in [('Мохнатый гость у входа', 'Весь день ты ходишь', sfx.fire, 0.1), ('Вечером все садятся у костра', 'День второй', sfx.fire, 0.14),
                        ('Жара. Песок.', 'Но по раскопкам', sfx.wind, 0.08), ('Шум, крики торговцев', 'Днём ты идёшь в термы', sfx.murmur, 0.1),
                        ('Днём ты идёшь в термы', 'Вечером ты смотришь на город', sfx.water, 0.08), ('Ты ожидал, что в Средневековье', 'Чистота считалась', sfx.water, 0.07),
                        ('А вечером — пир при свечах', 'Ты засыпаешь сытый', sfx.murmur, 0.09), ('Ты засыпаешь сытый', 'День пятый', sfx.wind, 0.12),
                        ('Ты просыпаешься от того', 'А болезнь под названием', sfx.water, 0.1), ('Ты просыпаешься от того', 'А болезнь под названием', sfx.wind, 0.08),
                        ('Пыль, жара, перекати-поле', 'В тысяча восемьсот сорок', sfx.wind, 0.1), ('Ты берёшь лоток', 'Вечером ты едешь в город', sfx.water, 0.1),
                        ('Ты стоишь на улице большого', 'Ты идёшь в кино', sfx.murmur, 0.07), ('Ты стоишь на улице большого', 'А вечером зажигаются', sfx.engine, 0.05),
                        ('Дети гоняют мяч', 'Ты идёшь в магазин', sfx.murmur, 0.07), ('Летом половина детей', 'День девятый', sfx.fire, 0.1),
                        ('После школы ты идёшь', 'А вечером ты записываешь', sfx.hum, 0.08), ('После школы ты идёшь', 'А вечером ты записываешь', sfx.murmur, 0.07),
                        ('Ты открываешь глаза в комнате', 'Ты выходишь на улицу и идёшь', sfx.hum, 0.05)]:
        bed(a, b, fn, g)
    hit('Каменные стены. Холод', sfx.boom, 0.2)
    for k in range(3):
        hit(T('Каменные стены. Холод') + 0.8 + k * 1.4, sfx.glass, 0.12)
    bed('Ты хочешь зайти в интернет', 'После школы ты идёшь', sfx.static, 0.12, fi=0.2)
    bed('Ты хочешь зайти в интернет', 'После школы ты идёшь', sfx.buzz, 0.05)
    hit('Ты просыпаешься от писка', sfx.alarm if hasattr(sfx, 'alarm') else sfx.tap, 0.2, **({'sec': 1.2} if hasattr(sfx, 'alarm') else {}))
    hit('И вдруг на дне лотка', sfx.riser, 0.3)
    hit('А вечером с мачты', sfx.riser, 0.25)
    hit('Ты просыпаешься дома', sfx.whoosh, 0.3)
    hit('А в какой эпохе', sfx.boom, 0.25)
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
        only = [a for a in sys.argv[2:]]
        for i, sh in enumerate(tl):
            key = (sh['img'], str(sh['kw']))
            if key in seen or (only and sh['img'] not in only):
                continue
            seen.add(key)
            n = sh['f1'] - sh['f0']
            open(os.path.join(d, f'{i:03d}_{sh["img"]}.svg'), 'w').write(frame_svg(sh, min(2.0, n / FPS / 2), n / FPS))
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
