"""Шортс 9:16 «Правила ночного лифта» (AI Protocol), стиль 2.5D:
перспектива с точкой схода, обводки персонажей, правила на листе блокнота, субтитры с подсветкой слова.
python3 art/shorts_dark/lift/build.py -> out/short.mp4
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
LOGO = P.ICON  # заменим на белый логотип AI Protocol ниже

LOGO = base64.b64encode(open(os.path.join(ART, 'blind', 'logo_white.png'), 'rb').read()).decode()


def T(ph):
    return AL.time_of_char(TEXT.index(ph))


EXTRA_DEFS = ('<defs><filter id="ol" x="-10%" y="-10%" width="120%" height="120%">'
              '<feMorphology in="SourceAlpha" operator="dilate" radius="4" result="d"/>'
              '<feFlood flood-color="#141218"/><feComposite in2="d" operator="in" result="o"/>'
              '<feMerge><feMergeNode in="o"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
              '<linearGradient id="metal" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#8a9098"/>'
              '<stop offset="0.5" stop-color="#c9ced4"/><stop offset="1" stop-color="#7a8088"/></linearGradient></defs>')


def vsvg(body):
    return P.vsvg(EXTRA_DEFS + body)


def ol(svg_str):
    return f'<g filter="url(#ol)">{svg_str}</g>'


def me(x, y, s, **kw):
    b = dict(top='#2f4a6b', pants='#22252b', hair='short', hair_c='#4a3022', extras=('zip',), role='hero', eyes='see')
    b.update(kw)
    return ol(person(x, y, s, **b))


# ---------------------------------------------------------------- 2.5D: кабина лифта в перспективе

VP = (540, 900)  # точка схода


def cabin(light=1.0, doors=0.0, inside='dark', extra=''):
    """Вид из глубины кабины на двери. doors: 0 — закрыты, 1 — открыты."""
    g = [rect(0, 0, VW, VH, '#5b4a3c')]
    # пол, потолок, стены в перспективе
    g.append('<polygon points="0,1920 1080,1920 840,1300 240,1300" fill="#3a2f28"/>')
    g.append(''.join(f'<line x1="{240 + i * 60}" y1="1300" x2="{-200 + i * 160}" y2="1920" stroke="#2c241f" stroke-width="3"/>' for i in range(11)))
    g.append('<polygon points="0,0 1080,0 840,420 240,420" fill="#2a2d33"/>')
    for i in range(3):  # лампы
        y = 120 + i * 90
        w = 220 - i * 50
        g.append(rect(540 - w / 2, y, w, 20, '#fff6d8' if light > 0.5 else '#3a3a3a', rx=8))
    g.append('<polygon points="0,0 240,420 240,1300 0,1920" fill="#6b5a4a"/>')
    g.append('<polygon points="1080,0 840,420 840,1300 1080,1920" fill="#62513f"/>')
    for k in range(5):  # деревянные панели боковых стен
        y0 = 420 + k * 176
        g.append(f'<line x1="240" y1="{y0}" x2="0" y2="{y0 * 1.48 - 200:.0f}" stroke="#4e4134" stroke-width="3"/>'
                 f'<line x1="840" y1="{y0}" x2="1080" y2="{y0 * 1.48 - 200:.0f}" stroke="#4a3d30" stroke-width="3"/>')
    g.append(rect(0, 1180, 240, 26, '#8a9098') + '<polygon points="840,1080 1080,1180 1080,1206 840,1100" fill="#8a9098"/>')  # поручни
    # дверной проём
    g.append(rect(270, 440, 540, 860, '#141218'))
    if inside == 'dark':
        g.append(rect(290, 460, 500, 840, '#050507'))
    elif inside:
        g.append(f'<clipPath id="dw"><rect x="290" y="460" width="500" height="840"/></clipPath><g clip-path="url(#dw)">{inside}</g>')
    w = 250 * (1 - ease(doors))
    g.append(rect(290, 460, w, 840, 'url(#metal)') + rect(790 - w, 460, w, 840, 'url(#metal)'))
    if w > 2:
        g.append(rect(290 + w - 3, 460, 6, 840, '#5a6068'))
    # табло над дверью
    g.append(rect(440, 330, 200, 90, '#111', rx=10, extra='stroke="#6a6e75" stroke-width="5"'))
    g.append(extra)
    if light < 1:
        g.append(rect(0, 0, VW, VH, '#000', extra=f'opacity="{1 - light:.2f}"'))
    return ''.join(g)


def display(txt, col='#ff3a2a'):
    return f'<text x="540" y="395" {FONT} font-size="64" fill="{col}" text-anchor="middle">{txt}</text>'


def panel_close(txt, glow=1.0):
    """Крупно: табло этажей."""
    g = [rect(0, 0, VW, VH, '#2a2d33'), rect(140, 520, 800, 520, '#5a5f66', rx=30), rect(180, 560, 720, 440, '#0b0b0d', rx=18),
         f'<circle cx="540" cy="780" r="420" fill="#ff3a2a" opacity="{0.10 * glow:.2f}"/>',
         f'<text x="540" y="870" {FONT} font-size="280" fill="#ff3a2a" text-anchor="middle">{txt}</text>']
    for r in range(4):
        for c in range(3):
            n = 12 - (r * 3 + c)
            g.append(f'<circle cx="{380 + c * 160}" cy="{1220 + r * 150}" r="56" fill="#9aa0a8" stroke="#6a6e75" stroke-width="6"/>'
                     f'<text x="{380 + c * 160}" y="{1240 + r * 150}" {FONT} font-size="48" fill="#2a2d33" text-anchor="middle">{n}</text>')
    return ''.join(g)


def apartment():
    return (rect(290, 460, 500, 840, '#c9a77a') + rect(290, 460, 500, 520, '#e8d8b8') + rect(330, 540, 180, 200, '#9fd3ff', rx=8)
            + rect(560, 760, 200, 220, '#7a2e2e', rx=20) + '<circle cx="660" cy="560" r="120" fill="url(#glow)" opacity="0.7"/>'
            + rect(640, 560, 40, 60, '#ffd27a', rx=10))


def lobby():
    g = [rect(290, 460, 500, 840, '#cfc8b5'), rect(290, 1050, 500, 250, '#6e6a60'),
         rect(300, 620, 160, 260, '#5d6b78', rx=6)]
    for r in range(3):
        for c in range(2):
            g.append(rect(310 + c * 74, 632 + r * 82, 64, 70, '#6f7e8c', rx=4))
    return ''.join(g)


# ---------------------------------------------------------------- блокнот с правилом

def notepad(t, num, lines, title=None):
    k = ease(t / 0.35)
    rot = -4 + 2 * (1 - k)
    y = 960 + 900 * (1 - k)
    g = [rect(0, 0, VW, VH, '#141218'), f'<circle cx="540" cy="900" r="700" fill="#ffd27a" opacity="0.06"/>',
         f'<g transform="translate(540 {y:.0f}) rotate({rot:.2f})" filter="url(#shadow)">',
         rect(-400, -520, 800, 1040, '#f6f1e3', rx=10), rect(-400, -520, 800, 1040, 'none', rx=10, extra='stroke="#d9cfb4" stroke-width="3"')]
    for i in range(14):
        g.append(f'<line x1="-400" y1="{-390 + i * 66}" x2="400" y2="{-390 + i * 66}" stroke="#a9c4e0" stroke-width="3"/>')
    g.append('<line x1="-300" y1="-520" x2="-300" y2="520" stroke="#e8a0a0" stroke-width="4"/>')
    for i in range(9):  # спираль
        g.append(f'<ellipse cx="{-320 + i * 80}" cy="-528" rx="16" ry="34" fill="none" stroke="#7a8088" stroke-width="7"/>'
                 f'<circle cx="{-320 + i * 80}" cy="-490" r="10" fill="#141218"/>')
    if title:
        g.append(f'<text x="-260" y="-300" {HAND} font-size="96" fill="#1d2b4a">{title[0]}</text>'
                 f'<text x="-260" y="-190" {HAND} font-size="96" fill="#1d2b4a">{title[1]}</text>')
        kk = ease((t - 0.6) / 0.3)
        g.append(f'<text x="-260" y="40" {HAND} font-size="150" fill="#c0392b" opacity="{kk:.2f}">3 правила</text>')
    else:
        g.append(f'<text x="-260" y="-300" {HAND} font-size="110" fill="#c0392b">Правило №{num}</text>')
        g.append(f'<path d="M-260,-270 q260,-20 520,0" stroke="#c0392b" stroke-width="6" fill="none"/>')
        for i, ln in enumerate(lines):
            kk = ease((t - 0.45 - 0.2 * i) / 0.3)
            g.append(f'<text x="-260" y="{-130 + i * 132}" {HAND} font-size="84" fill="#1d2b4a" opacity="{kk:.2f}">{ln}</text>')
    g.append('</g>')
    # кусочек скотча
    g.append(f'<g transform="translate(540 {y - 520:.0f}) rotate(3)">' + rect(-110, -30, 220, 60, '#f2e6a8', extra='opacity="0.75"') + '</g>')
    return ''.join(g)


# ---------------------------------------------------------------- сцены (t — время внутри сцены)

def s_hook(t):
    k = ease((t - 0.8) / 1.2)
    z = 1.0 + 0.12 * t / 4
    body = cabin(doors=k, extra=display('13½'))
    if k > 0.3:
        body += f'<g opacity="{min(1, (k - 0.3) * 2):.2f}"><circle cx="500" cy="860" r="8" fill="#e8f2ff"/><circle cx="560" cy="860" r="8" fill="#e8f2ff"/></g>'
    return f'<g transform="translate(540 900) scale({z:.3f}) translate(-540 -900)">{body}</g>'


def s_press(t):
    z = 1.05 + 0.05 * t / 3
    return (f'<g transform="translate(540 900) scale({z:.3f}) translate(-540 -900)">' + cabin(extra=display('1')) + '</g>'
            + me(540, 1990, 1.15, mouth='line', brows=None, look=(0, -4), arms=(8, (60, -560))))


def s_count(t, t7, t8, t13):
    txt = '7' if t < t8 else ('8' if t < t13 else '13½')
    shake = 6 * math.sin(t * 40) if t >= t13 else 0
    return f'<g transform="translate({shake:.1f} 0)">' + panel_close(txt, 1.0 + (0.6 if t >= t13 else 0)) + '</g>'


def s_open_dark(t):
    k = ease(t / 1.2)
    z = 1.0 + 0.25 * ease(t / 3.4)
    return (f'<g transform="translate(540 880) scale({z:.3f}) translate(-540 -880)">' + cabin(doors=k, extra=display('13½')) + '</g>'
            + me(260, 2050, 1.05, mouth='o', brows='worried', look=(10, -4)))


def s_stranger(t, closeup=False):
    k = ease(t / 1.0)
    if closeup:
        return (cabin(light=0.85, doors=0, extra=display('9'))
                + ol(person(600, 2500, 2.2, top='#1d1f24', pants='#141418', skin='#c9b9a8', hair='hood', hair_c='#1d1f24', eyes='shadow',
                            mouth='none', arms=(4, -4))))
    return (cabin(doors=1 - k, extra=display('8'))
            + ol(person(700, 1990, 1.05, top='#1d1f24', pants='#141418', skin='#c9b9a8', hair='hood', hair_c='#1d1f24', eyes='shadow',
                        mouth='none', arms=(4, -4)))
            + me(330, 2010, 1.1, mouth='line', brows='worried', look=(14, 0)))


def s_flicker(t, count=False):
    on = not (int(t * 8) % 5 == 0)
    extra = (t > 1.2)
    g = [cabin(light=1.0 if on else 0.15, extra=display(str(6 - min(5, int(t / 0.9))) if count else '6'))]
    if extra:
        g.append('<g opacity="0.95">' + person(700, 1900, 1.0, top='#050507', pants='#050507', skin='#050507', hair='short', hair_c='#050507',
                                                 eyes='none', mouth='none', arms=(4, -4), shoes='#050507')
                 + '<circle cx="680" cy="1365" r="7" fill="#e8f2ff"/><circle cx="720" cy="1365" r="7" fill="#e8f2ff"/></g>')
    g.append(me(420, 2010, 1.1, mouth='line', brows='worried', look=(0, -6) if count else (6, 0)))
    if not on:
        g.append(rect(0, 0, VW, VH, '#000', extra='opacity="0.5"'))
    return ''.join(g)


def s_apartment(t, back=False):
    k = ease(t / 1.0)
    z = 1.0 + 0.15 * ease(t / 4)
    hx = 540 - (120 * ease(t / 0.6) if back else 0)
    return (f'<g transform="translate(540 880) scale({z:.3f}) translate(-540 -880)">' + cabin(doors=k, inside=apartment(), extra=display('7')) + '</g>'
            + me(hx, 2010, 1.1, mouth='o', brows='worried', look=(0, -4)))


def s_lobby(t, close=False):
    k = ease(t / 1.0)
    if close:
        z = 1.6 + 0.3 * ease(t / 5)
        return (f'<g transform="translate(540 900) scale({z:.3f}) translate(-540 -900)">' + cabin(doors=1, inside=lobby(), extra=display('1'))
                + ol(person(560, 1240, 0.62, top='#2f4a6b', pants='#22252b', hair='short', hair_c='#4a3022', eyes='see', mouth='smile',
                            brows=None, extras=('zip',), look=(0, 0))) + '</g>')
    return (cabin(doors=k, inside=lobby(), extra=display('1'))
            + (ol(person(560, 1240, 0.62, top='#2f4a6b', pants='#22252b', hair='short', hair_c='#4a3022', eyes='see', mouth='smile', brows=None,
                         extras=('zip',))) if k > 0.6 else '')
            + me(300, 2050, 1.05, mouth='o', brows='worried', look=(14, -6)))


def s_outro(t):
    k = ease(t / 0.4)
    g = [rect(0, 0, VW, VH, '#0b0a0d'), f'<circle cx="540" cy="700" r="{420 + 20 * math.sin(t * 3):.0f}" fill="#e8463c" opacity="0.12"/>',
         f'<image x="390" y="{480 - 100 * (1 - k):.0f}" width="300" height="291" opacity="{k:.2f}" href="data:image/png;base64,{LOGO}"/>',
         P.title(t, 0.3, ['КАКОЕ ПРАВИЛО', 'ТЫ БЫ НАРУШИЛ', 'ПЕРВЫМ?'], 1060, 84),
         P.sticker(t, 1.2, 'БОЛЬШЕ ПРАВИЛ — НА КАНАЛЕ 👆', 1540, 50, '#e8463c', '#fff')]
    return ''.join(g)


# ---------------------------------------------------------------- субтитры по словам

WORDS = []
for m in re.finditer(r'\S+', TEXT):
    WORDS.append((AL.time_of_char(m.start()), m.group()))
WORDS = [(t, w) for t, w in WORDS]


def chunks():
    out, cur = [], []
    for t, w in WORDS:
        cur.append((t, w))
        if len(cur) >= 3 or re.search(r'[.!?…—:]$', w):
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


CHUNKS = chunks()


def subtitle(tg, hide=False):
    if hide:
        return ''
    cur = None
    for i, ch in enumerate(CHUNKS):
        end = CHUNKS[i + 1][0][0] if i + 1 < len(CHUNKS) else ch[-1][0] + 1.5
        if ch[0][0] - 0.05 <= tg < end:
            cur = ch
            break
    if not cur:
        return ''
    words = [w.upper() for _, w in cur]
    total = sum(len(w) for w in words) + len(words) - 1
    size = 80 if total < 18 else (68 if total < 24 else 56)
    spans = ''.join(f'<tspan fill="{"#ffd633" if t0 <= tg else "#ffffff"}">{w}</tspan>' + (' ' if i < len(words) - 1 else '')
                    for i, ((t0, _), w) in enumerate(zip(cur, words)))
    return (f'<text x="540" y="1790" {FONT} font-size="{size}" text-anchor="middle" stroke="#000" stroke-width="13" paint-order="stroke" '
            f'stroke-linejoin="round" xml:space="preserve">{spans}</text>')


def chip(text):
    w = len(text) * 26 + 60
    return (f'<g transform="translate(60 120)" filter="url(#shadow)"><rect x="0" y="-48" width="{w}" height="72" rx="14" fill="#fff" stroke="#141218" stroke-width="5"/>'
            f'<text x="30" y="2" {FONT} font-size="40" fill="#141218">{text}</text></g>')


# ---------------------------------------------------------------- монтаж

def plan():
    t = {k: T(k) for k in ['Ты живёшь', 'Лифт едет', 'Семь…', 'тринадцать', 'Двери открываются. За', 'Вот три', 'Правило номер один',
                           'Он едет не', 'Правило номер два', 'Смотри на двери', 'Правило номер три', 'Твоя квартира не', 'Лифт наконец',
                           'А снаружи', 'Это был']}
    t8 = T('восемь…')
    L = [(0.0, lambda x: s_hook(x), '00:13', False),
         (t['Ты живёшь'] - 0.1, lambda x: s_press(x), 'ЭТАЖ 7', False),
         (t['Семь…'] - 0.3, None, 'ЭТАЖ ?', False),
         (t['Двери открываются. За'] - 0.1, lambda x: s_open_dark(x), 'ЭТАЖ 13½', False),
         (t['Вот три'] - 0.1, lambda x: notepad(x, 0, [], ('ночной', 'лифт')), None, True),
         (t['Правило номер один'] - 0.1, lambda x: notepad(x, 1, ['Если кто-то зашёл', 'и не нажал', 'кнопку — выйди']), None, True),
         (t['Правило номер один'] + 2.6, lambda x: s_stranger(x), 'ПРАВИЛО 1', False),
         (t['Он едет не'] - 0.1, lambda x: s_stranger(x, True), 'ПРАВИЛО 1', False),
         (t['Правило номер два'] - 0.1, lambda x: notepad(x, 2, ['Свет мигнул —', 'не оборачивайся']), None, True),
         (t['Правило номер два'] + 2.6, lambda x: s_flicker(x), 'ПРАВИЛО 2', False),
         (t['Смотри на двери'] - 0.1, lambda x: s_flicker(x, True), 'ПРАВИЛО 2', False),
         (t['Правило номер три'] - 0.1, lambda x: notepad(x, 3, ['За дверью твоя', 'квартира —', 'не заходи']), None, True),
         (t['Правило номер три'] + 2.6, lambda x: s_apartment(x), 'ПРАВИЛО 3', False),
         (t['Твоя квартира не'] - 0.1, lambda x: s_apartment(x, True), 'ПРАВИЛО 3', False),
         (t['Лифт наконец'] - 0.1, lambda x: s_lobby(x), 'ЭТАЖ 1', False),
         (t['А снаружи'] - 0.1, lambda x: s_lobby(x, True), 'ЭТАЖ 1', False),
         (t['Это был'] - 0.1, lambda x: s_outro(x), None, True)]
    seven, eight, thirteen = t['Семь…'], t8, t['тринадцать']
    st = L[2][0]
    L[2] = (st, lambda x: s_count(x, seven - st, eight - st, thirteen - st), 'ЭТАЖ ?', False)
    return L, DUR + 1.5


def build_audio(path, total, cuts):
    n = int(total * sfx.SR)
    raw = subprocess.run(f'ffmpeg -v error -i "{VOICE}" -ac 1 -ar {sfx.SR} -f f32le -', shell=True, check=True, capture_output=True).stdout
    v = np.frombuffer(raw, dtype=np.float32).astype(np.float64)
    voice = np.zeros(n)
    voice[:min(len(v), n)] = v[:n]
    voice /= np.abs(voice).max() + 1e-9
    amb = np.zeros(n)

    def add(x, t, g):
        a = int(t * sfx.SR)
        if a >= n:
            return
        amb[a:a + len(x)] += (x * g)[:n - a]

    add(sfx.fade(sfx.hum(total), 0.2, 1.5), 0, 0.05)
    add(sfx.fade(sfx.drone(total), 1.0, 2.0), 0, 0.10)
    add(sfx.fade(sfx.music(total - 4), 2.0, 2.0), 4, 0.05)

    def ding():
        tt = np.arange(int(1.2 * sfx.SR)) / sfx.SR
        return (np.sin(2 * np.pi * 1318 * tt) + 0.6 * np.sin(2 * np.pi * 1760 * tt)) * np.exp(-tt / 0.4)

    add(sfx.boom(1.2), 0.0, 0.8)
    for ph in ('Двери открываются. За', 'Лифт наконец'):
        add(ding(), T(ph) - 0.3, 0.25)
        add(sfx.whoosh(1.0), T(ph), 0.25)
    add(ding(), 0.6, 0.25)
    add(sfx.whoosh(1.0), 0.8, 0.25)
    for ph in ('Семь…', 'восемь…', 'тринадцать'):
        add(sfx.tap(n=1), T(ph), 0.4)
    add(sfx.boom(1.0), T('тринадцать'), 0.5)
    for ph in ('Вот три', 'Правило номер один', 'Правило номер два', 'Правило номер три'):
        add(sfx.whoosh(0.5), T(ph) - 0.3, 0.3)
        add(sfx.boom(0.8), T(ph), 0.35)
    add(sfx.fade(sfx.buzz(T('Правило номер три') - T('Правило номер два') - 2.6), 0.05, 0.3), T('Правило номер два') + 2.6, 0.12)
    add(sfx.fade(sfx.heartbeat(4.0), 0.1, 0.5), T('Он едет не'), 0.3)
    add(sfx.fade(sfx.heartbeat(T('Правило номер три') - T('Смотри на двери')), 0.1, 0.5), T('Смотри на двери'), 0.3)
    add(sfx.boom(1.2), T('А снаружи'), 0.55)
    add(sfx.glitch(), T('Это был'), 0.35)
    act = np.abs(voice) > 0.02
    env = np.clip(sfx.lp(np.abs(voice), 4, order=2) * 6, 0, 1)
    mix = voice + amb * 0.9 * (1 - 0.5 * env) * (np.sqrt(np.mean(voice[act] ** 2)) / 0.25 if act.any() else 1)
    mix /= np.abs(mix).max() * 1.05
    pcm = (mix * 32767).astype('<i2').tobytes()
    subprocess.run(f'ffmpeg -v error -y -f s16le -ar {sfx.SR} -ac 1 -i - "{path}"', shell=True, input=pcm, check=True)


def main(preview=False):
    os.makedirs(OUT, exist_ok=True)
    L, total = plan()
    fr = os.path.join(OUT, 'frames')
    run(f'rm -rf "{fr}"')
    os.makedirs(fr)
    gen.ANIM = True
    nfr = int(round(total * FPS))
    seg = 0
    step = int(FPS * 1.5) if preview else 1
    for f in range(0, nfr, step):
        tg = f / FPS
        while seg + 1 < len(L) and tg >= L[seg + 1][0]:
            seg += 1
        st, fn, ch, nosub = L[seg]
        tl = tg - st
        gen.NOW, gen.FLAGS, gen.TALK = tl, {}, set()
        body = fn(tl) + (chip(ch) if ch else '') + subtitle(tg, hide=nosub)
        open(os.path.join(fr, f'{f:05d}.svg'), 'w').write(vsvg(body))
    run(f'node "{os.path.join(ART, "light", "shorts", "parents", "render_v.js")}" "{fr}"')
    if preview:
        return fr
    build_audio(os.path.join(OUT, 'audio.wav'), total, [x[0] for x in L])
    run(f'ffmpeg -v error -y -framerate {FPS} -i "{fr}/%05d.jpg" -i "{OUT}/audio.wav" -c:v libx264 -preset medium -crf 21 -pix_fmt yuv420p '
        f'-c:a aac -b:a 192k -shortest -movflags +faststart "{OUT}/short.mp4"')
    run(f'rm -rf "{fr}"')
    print('ok', round(total, 1))


if __name__ == '__main__':
    main('preview' in sys.argv)
