"""Шортс 9:16 «Что если бы ты жил с родителями всю жизнь?» (AI Light Protocol).

python3 art/light/shorts/parents/build.py          # кадры + музыка + сборка -> out/short.mp4
Без озвучки: крупные анимированные субтитры + позитивная музыка. Тайминг задан в секундах (BEATS).
"""
import base64
import math
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(ART, 'blind'))
sys.path.insert(0, os.path.join(ART, 'blind', 'video'))
import gen  # noqa: E402
from gen import FONT, FAM, rect, person  # noqa: E402
import sfx  # noqa: E402

VW, VH = 1080, 1920
FPS = 30
OUT = os.path.join(HERE, 'out')
ICON = base64.b64encode(open(os.path.join(ART, 'light', 'icon_color.png'), 'rb').read()).decode()


def run(cmd):
    return subprocess.run(cmd, shell=True, check=True, capture_output=True, text=True)


def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def pop(t, t0, d=0.25):
    """Масштаб «выпрыгивания» текста."""
    k = ease((t - t0) / d)
    return k, 1.25 - 0.25 * k


def vsvg(body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{VW}" height="{VH}" viewBox="0 0 {VW} {VH}">'
            + gen.DEFS + '<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8fd3ff"/>'
            '<stop offset="1" stop-color="#e8f7ff"/></linearGradient><linearGradient id="sunset" x1="0" y1="0" x2="0" y2="1">'
            '<stop offset="0" stop-color="#ffb36b"/><stop offset="1" stop-color="#ffe3a8"/></linearGradient></defs>' + body + '</svg>')


STROKE = 'stroke="#1d3b2a" stroke-width="12" paint-order="stroke" stroke-linejoin="round"'


def title(t, t0, lines, y=330, size=92, col='#fff'):
    k, sc = pop(t, t0)
    if k <= 0:
        return ''
    g = [f'<g transform="translate(540 {y}) scale({sc:.3f})" opacity="{k:.2f}">']
    for i, ln in enumerate(lines):
        g.append(f'<text y="{i * size * 1.15:.0f}" {FONT} {STROKE} font-size="{size}" fill="{col}" text-anchor="middle">{ln}</text>')
    g.append('</g>')
    return ''.join(g)


def sticker(t, t0, text, y, size=60, fill='#ffd633', col='#1d3b2a', rot=-3):
    k, sc = pop(t, t0, 0.2)
    if k <= 0:
        return ''
    while len(text) * size * 0.72 + 80 > 980 and size > 30:
        size -= 2
    w = int(len(text) * size * 0.72 + 80)
    return (f'<g transform="translate(540 {y}) rotate({rot}) scale({sc:.3f})" opacity="{k:.2f}" filter="url(#shadow)">'
            f'<rect x="{-w / 2:.0f}" y="{-size * 0.95:.0f}" width="{w}" height="{size * 1.4:.0f}" rx="22" fill="{fill}"/>'
            f'<text y="{size * 0.28:.0f}" {FONT} font-size="{size}" fill="{col}" text-anchor="middle">{text}</text></g>')


def age_badge(age):
    return (f'<g transform="translate(540 150)" filter="url(#shadow)"><rect x="-210" y="-60" width="420" height="104" rx="52" fill="#2db85c"/>'
            f'<text y="16" {FONT} font-size="54" fill="#fff" text-anchor="middle">ТЕБЕ {age}</text></g>')


# ---------------------------------------------------------------- персонажи (возраст меняет волосы)

def grey(c, k):
    c = c.lstrip('#')
    r, g, b = (int(c[i:i + 2], 16) for i in (0, 2, 4))
    m = (210, 210, 205)
    return '#%02x%02x%02x' % tuple(int(a + (b_ - a) * k) for a, b_ in zip((r, g, b), m))


def me(x, y, s, age=18, **kw):
    k = max(0, (age - 35) / 30)
    b = dict(top='#3d7cc0', pants='#2f3b52', hair='short', hair_c=grey('#6b4a2b', k), eyes='see', mouth='smile', brows='up', role='me',
             extras=('zip',) + (('glasses',) if age >= 55 else ()))
    b.update(kw)
    return person(x, y, s, **b)


def mom(x, y, s, age=45, **kw):
    k = max(0, (age - 45) / 35)
    b = dict(top='#e86a8a', pants='#4a4a6a', skin='#efc7a4', hair='bob', hair_c=grey('#8a5a2b', k), eyes='see', mouth='smile', role='mom',
             extras=(('glasses',) if age >= 60 else ()))
    b.update(kw)
    return person(x, y, s, **b)


def dad(x, y, s, age=48, **kw):
    k = max(0, (age - 45) / 30)
    b = dict(top='#2f8a5a', pants='#2b2f36', skin='#e3b393', hair='short' if age < 70 else 'bald', hair_c=grey('#3b2a20', k), eyes='see',
             mouth='smile', role='dad', extras=('mustache',) + (('glasses',) if age >= 55 else ()))
    b.update(kw)
    return person(x, y, s, **b)


def kid(x, y, s, i=0, **kw):
    b = dict(top=['#f2c94c', '#e8463c'][i % 2], pants='#3d7cc0', hair=['pony', 'short'][i % 2], hair_c='#6b4a2b', eyes='see', mouth='open',
             brows='up', role='kid')
    b.update(kw)
    return person(x, y, s, **b)


def house(x, y, s=1.0):
    return (f'<g transform="translate({x} {y}) scale({s})">' + rect(-300, -420, 600, 420, '#f2e6cf') + '<polygon points="-340,-420 0,-660 340,-420" fill="#e8463c"/>'
            + rect(-60, -230, 120, 230, '#8a5a2b', rx=8) + rect(-230, -330, 120, 110, '#9fd3ff', rx=8) + rect(110, -330, 120, 110, '#9fd3ff', rx=8)
            + '<circle cx="40" cy="-115" r="8" fill="#f2c94c"/></g>')


def ground(col='#7cc96b'):
    return rect(0, 1380, VW, 540, col) + rect(0, 1370, VW, 20, '#5fb352')


# ---------------------------------------------------------------- сцены

def sc_hook(t):
    """Прямой хук: текст сразу на первом кадре, удар и встряска."""
    sh = 14 * math.exp(-t / 0.15) * math.sin(t * 80)
    g = [rect(0, 0, VW, VH, '#e8463c'), f'<g transform="translate({sh:.1f} {sh * 0.6:.1f})">',
         me(540, 1180 + 535 * 2.4, 2.4, age=60, mouth='o', brows='up', look=(0, -4)),
         f'<g {FONT} {STROKE} text-anchor="middle">'
         f'<text x="540" y="250" font-size="108" fill="#fff">ТЫ ПРОЖИЛ</text>'
         f'<text x="540" y="380" font-size="108" fill="#fff">С РОДИТЕЛЯМИ</text>'
         f'<text x="540" y="560" font-size="190" fill="#ffd633">60 ЛЕТ</text></g>', '</g>']
    if t > 2.86:
        g.append(f'<g transform="translate(540 1760) rotate(-2)" filter="url(#shadow)"><rect x="-330" y="-70" width="660" height="110" rx="24" fill="#ffd633"/>'
                 f'<text y="12" {FONT} font-size="66" fill="#1d3b2a" text-anchor="middle">ВОТ ЧТО БУДЕТ 👇</text></g>')
    return ''.join(g)


def sc_18(t):
    g = [rect(0, 0, VW, VH, 'url(#sky)'), ground(), house(540, 1390, 1.15)]
    for i, x in enumerate((140, 950)):
        dx = -t * 60 if i == 0 else t * 60
        g.append(f'<g transform="translate({dx:.0f} 0)">' + person(x, 1560, 0.55, top=['#8a4f9a', '#e2c35c'][i], hair=['bob', 'short'][i],
                                                                      hair_c='#3b2a20', mouth='smile', arms=(10, (90, -200)), role='friend')
                 + rect(x + 40, 1430, 80, 110, '#c0392b', rx=10) + '</g>')
    g.append(mom(380, 1660, 0.7, age=45, arms=(10, (140, -300))) + me(540, 1680, 0.72, age=18) + dad(700, 1660, 0.74, age=48, arms=((-140, -300), -10)))
    g.append(age_badge(18))
    g.append(title(t, 0.1, ['ДРУЗЬЯ', 'РАЗЪЕЗЖАЮТСЯ…'], 420, 84))
    g.append(sticker(t, 3.75, '…А ТЕБЯ ЗОВУТ УЖИНАТЬ 🍲', 1820, 52))
    return ''.join(g)


def sc_25(t):
    k = min(1, t / 4)
    money = int(2_400_000 * k)
    g = [rect(0, 0, VW, VH, '#e8f7ff'), ground('#9bd88a')]
    g.append(f'<g transform="translate(540 1000)">' + '<ellipse cx="0" cy="0" rx="230" ry="190" fill="#f5a3b5"/>'
             '<ellipse cx="190" cy="-20" rx="60" ry="50" fill="#f5a3b5"/><circle cx="210" cy="-30" r="8" fill="#7a3a4a"/>'
             + rect(-50, -200, 100, 20, '#7a3a4a', rx=8) + '</g>')
    for i in range(6):
        y = 700 - ((t * 400 + i * 120) % 500)
        g.append(f'<g opacity="{0.9 * (1 - ((t * 400 + i * 120) % 500) / 500):.2f}"><circle cx="{430 + (i % 3) * 110}" cy="{y + 180:.0f}" r="34" fill="#f2c94c"/>'
                 f'<text x="{430 + (i % 3) * 110}" y="{y + 194:.0f}" {FONT} font-size="36" fill="#a87a00" text-anchor="middle">₽</text></g>')
    g.append(me(800, 1750, 0.7, age=25, mouth='smile', extras=('zip', 'backpack')) + rect(870, 1540, 130, 180, '#e8463c', rx=14))
    g.append(age_badge(25))
    g.append(title(t, 0.1, ['НЕ ПЛАТИШЬ', 'ЗА АРЕНДУ'], 400, 92))
    g.append(f'<text x="540" y="1360" {FONT} {STROKE} font-size="96" fill="#ffd633" text-anchor="middle">+{money:,} ₽</text>'.replace(',', ' '))
    g.append(sticker(t, 2.95, 'И ЛЕТИШЬ В ПУТЕШЕСТВИЕ МЕЧТЫ ✈️', 1820, 46))
    return ''.join(g)


def sc_35(t):
    g = [rect(0, 0, VW, VH, '#dfe6ee'), rect(0, 1380, VW, 540, '#b9c2cc'), rect(80, 980, 920, 60, '#8a5a2b')]
    for i in range(7):
        g.append(rect(120 + i * 120, 860, 18, 120, '#555') + rect(108 + i * 120, 840, 42, 30, ['#e8463c', '#3d7cc0', '#f2c94c'][i % 3], rx=6))
    g.append(rect(260, 1240, 560, 200, '#3d7cc0', rx=40) + '<circle cx="380" cy="1450" r="60" fill="#222"/><circle cx="700" cy="1450" r="60" fill="#222"/>')
    sw = 20 * math.sin(t * 6)
    g.append(dad(300, 1720, 0.78, age=62, arms=(10, (140 + sw, -320))) + me(760, 1720, 0.8, age=35, arms=((-150, -330), -10), mouth='open'))
    g.append(age_badge(35))
    g.append(title(t, 0.1, ['ПАПА УЧИТ', 'ЧИНИТЬ ВСЁ НА СВЕТЕ'], 400, 80))
    g.append(sticker(t, 4.3, 'А МАМА — СЕМЕЙНЫМ РЕЦЕПТАМ 🥧', 1820, 46))
    return ''.join(g)


def sc_45(t):
    g = [rect(0, 0, VW, VH, 'url(#sky)'), ground(), '<circle cx="880" cy="420" r="90" fill="#ffe066"/>',
         rect(80, 1200, 30, 200, '#8a5a2b') + '<circle cx="95" cy="1150" r="110" fill="#5fb352"/>']
    for i in range(2):
        jump = -abs(math.sin(t * 5 + i * 1.5)) * 60
        g.append(kid(430 + i * 220, 1720 + jump, 0.5, i))
    g.append(mom(220, 1680, 0.66, age=72) + dad(860, 1680, 0.68, age=75) + me(540, 1640, 0.62, age=45, mouth='smile'))
    g.append(age_badge(45))
    g.append(title(t, 0.1, ['ТВОИ ДЕТИ РАСТУТ', 'РЯДОМ С БАБУШКОЙ', 'И ДЕДУШКОЙ'], 360, 76))
    g.append(sticker(t, 3.0, 'ТРИ ПОКОЛЕНИЯ ПОД ОДНОЙ КРЫШЕЙ ❤️', 1820, 42, '#e8463c', '#fff'))
    return ''.join(g)


def sc_60(t):
    g = [rect(0, 0, VW, VH, 'url(#sunset)'), '<circle cx="540" cy="1150" r="160" fill="#ffd27a"/>', ground('#c9a86b'),
         rect(60, 1500, 960, 60, '#8a5a2b'), rect(60, 1560, 960, 360, '#6b4a30')]
    for i, x in enumerate((300, 540, 780)):
        g.append(rect(x - 30, 1460, 60, 50, '#fff', rx=8) + f'<path d="M{x},1450 q10,-30 0,-60" stroke="#fff" stroke-width="5" fill="none" opacity="0.6"/>')
    g.insert(3, mom(220, 1760, 0.66, age=88, arms=(10, (100, -300))) + me(540, 1760, 0.7, age=60, mouth='smile') + dad(860, 1760, 0.68, age=90, arms=((-100, -300), -10)))
    g.append(age_badge(60))
    g.append(title(t, 0.1, ['ТЫ ЗНАЕШЬ', 'ВСЕ ИХ ИСТОРИИ'], 380, 88))
    g.append(sticker(t, 3.45, 'БОЛЬШЕ ВРЕМЕНИ ВМЕСТЕ ❤️', 1820, 52, '#fff', '#1d3b2a'))
    return ''.join(g)


def sc_outro(t):
    k = ease(t / 0.4)
    g = [rect(0, 0, VW, VH, '#2db85c'), f'<circle cx="540" cy="760" r="{420 + 20 * math.sin(t * 3):.0f}" fill="#5fd38a"/>',
         f'<image x="{540 - 160}" y="{560 - 160 * (1 - k):.0f}" width="320" height="320" opacity="{k:.2f}" href="data:image/png;base64,{ICON}"/>']
    g.append(title(t, 0.2, ['А ТЫ БЫ ЖИЛ', 'С РОДИТЕЛЯМИ', 'ВСЮ ЖИЗНЬ?'], 1100, 88))
    g.append(sticker(t, 1.2, 'ПИШИ В КОММЕНТАРИЯХ 👇', 1560, 56))
    g.append(f'<text x="540" y="1800" {FONT} font-size="44" fill="#fff" text-anchor="middle" opacity="{k:.2f}">AI LIGHT PROTOCOL</text>')
    return ''.join(g)


BEATS = [(sc_hook, 4.15), (sc_18, 5.6), (sc_25, 5.45), (sc_35, 6.66), (sc_45, 4.44), (sc_60, 6.0), (sc_outro, 5.2)]


# ---------------------------------------------------------------- музыка

def happy_music(sec):
    """Лёгкий позитивный бит: C-G-Am-F, пиццикато-арпеджио, мягкая бочка и хлопки."""
    sr = sfx.SR
    n = int(sec * sr)
    x = np.zeros(n)
    bpm = 112
    beat = 60 / bpm
    chords = [(261.6, 329.6, 392.0), (196.0, 246.9, 293.7), (220.0, 261.6, 329.6), (174.6, 220.0, 261.6)]
    step = beat / 2
    i = 0
    tt = np.arange(int(step * sr)) / sr
    env = np.exp(-tt / 0.18)
    while i * step < sec - 0.3:
        ch = chords[int(i * step / (beat * 4)) % 4]
        f = ch[i % 3] * (2 if i % 4 == 3 else 1)
        note = (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(4 * np.pi * f * tt)) * env * 0.5
        a = int(i * step * sr)
        x[a:a + len(note)] += note[:n - a]
        i += 1
    tk = np.arange(int(0.25 * sr)) / sr
    kick = np.sin(2 * np.pi * (55 + 90 * np.exp(-tk / 0.03)) * tk) * np.exp(-tk / 0.08)
    clap = sfx.bp(sfx.white(0.12), 900, 4000) * np.exp(-np.arange(int(0.12 * sr)) / sr / 0.03)
    b = 0
    while b * beat < sec - 0.3:
        a = int(b * beat * sr)
        if b % 2 == 0:
            x[a:a + len(kick)] += 0.9 * kick[:n - a]
        else:
            x[a:a + len(clap)] += 0.35 * clap[:n - a]
        b += 1
    bass = np.zeros(n)
    for bar in range(int(sec / (beat * 4)) + 1):
        f = chords[bar % 4][0] / 2
        a = int(bar * beat * 4 * sr)
        L = int(beat * 4 * sr)
        tt2 = np.arange(L) / sr
        seg = np.sin(2 * np.pi * f * tt2) * 0.35 * np.exp(-tt2 / 1.2)
        bass[a:a + L] += seg[:max(0, n - a)]
    x += bass
    return x / (np.abs(x).max() + 1e-9)


VOICE = os.path.join(HERE, 'voice', 'voice.mp3')


def build_audio(path, total, cuts):
    m = happy_music(total) * 0.55
    for c in cuts:
        w = sfx.whoosh(0.4) * 0.35
        a = max(0, int((c - 0.2) * sfx.SR))
        m[a:a + len(w)] += w[:len(m) - a]
    pop_ = sfx.tap(n=1) * 0.25
    for c in cuts:
        for d in (0.1, 2.6):
            a = int((c + d) * sfx.SR)
            m[a:a + len(pop_)] += pop_[:max(0, len(m) - a)]
    hb = sfx.boom(1.2) * 0.9
    m[:len(hb)] += hb
    hb2 = sfx.boom(0.8) * 0.5
    a = int(0.9 * sfx.SR)
    m[a:a + len(hb2)] += hb2
    m[:int(0.9 * sfx.SR)] *= 0.35  # музыка тише под удар
    m = sfx.fade(m, 0.0, 1.5)
    if os.path.exists(VOICE):
        raw = subprocess.run(f'ffmpeg -v error -i "{VOICE}" -ac 1 -ar {sfx.SR} -f f32le -', shell=True, check=True, capture_output=True).stdout
        v = np.frombuffer(raw, dtype=np.float32).astype(np.float64)
        voice = np.zeros(len(m))
        voice[:min(len(v), len(m))] = v[:len(m)]
        voice /= np.abs(voice).max() + 1e-9
        env = np.clip(sfx.lp(np.abs(voice), 4, order=2) * 6, 0, 1)
        m = m * 0.35 * (1 - 0.55 * env) + voice
    m /= np.abs(m).max() * 1.1
    pcm = (m * 32767).astype('<i2').tobytes()
    subprocess.run(f'ffmpeg -v error -y -f s16le -ar {sfx.SR} -ac 1 -i - "{path}"', shell=True, input=pcm, check=True)


def main():
    os.makedirs(OUT, exist_ok=True)
    fr = os.path.join(OUT, 'frames')
    run(f'rm -rf "{fr}"')
    os.makedirs(fr)
    gen.ANIM = True
    k = 0
    t_glob = 0.0
    cuts = []
    for fn, dur in BEATS:
        cuts.append(t_glob)
        n = int(round(dur * FPS))
        for i in range(n):
            t = i / FPS
            gen.NOW = t
            gen.FLAGS = {}
            gen.TALK = set()
            open(os.path.join(fr, f'{k:05d}.svg'), 'w').write(vsvg(fn(t)))
            k += 1
        t_glob += dur
    run(f'node "{os.path.join(HERE, "render_v.js")}" "{fr}"')
    build_audio(os.path.join(OUT, 'music.wav'), t_glob, cuts)
    run(f'ffmpeg -v error -y -framerate {FPS} -i "{fr}/%05d.jpg" -i "{OUT}/music.wav" -c:v libx264 -preset medium -crf 20 -pix_fmt yuv420p '
        f'-c:a aac -b:a 192k -shortest -movflags +faststart "{OUT}/short.mp4"')
    run(f'rm -rf "{fr}"')
    print('ok', round(t_glob, 1), 's')


if __name__ == '__main__':
    main()
