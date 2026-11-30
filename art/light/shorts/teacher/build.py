"""Шортс 9:16 «Что учитель НЕ имеет права делать» (AI Light Protocol).
python3 art/light/shorts/teacher/build.py -> out/short.mp4
Если есть voice/voice.mp3 — смешивается с музыкой (подстройка BEATS под голос вручную).
"""
import math
import os
import random
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
import importlib.util  # noqa: E402
_spec = importlib.util.spec_from_file_location('parents_build', os.path.join(os.path.dirname(HERE), 'parents', 'build.py'))
P = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(P)  # общие функции вертикальных шортсов
vsvg, title, sticker, ease, pop, STROKE, VW, VH, FPS, run = (P.vsvg, P.title, P.sticker, P.ease, P.pop, P.STROKE, P.VW, P.VH, P.FPS, P.run)
import gen  # noqa: E402
from gen import FONT, FAM, rect, person  # noqa: E402
import sfx  # noqa: E402
import numpy as np  # noqa: E402

OUT = os.path.join(HERE, 'out')
VOICE = os.path.join(HERE, 'voice', 'voice.mp3')


def T():
    return gen.NOW


def teacher(x, y, s, angry=False, **kw):
    b = dict(top='#7a4f8a', pants='#3a3550', skin='#efc7a4', hair='bun', hair_c='#5a3a22', eyes='see', mouth='open' if angry else 'line',
             brows='angry' if angry else None, extras=('glasses', 'buttons'), role='teacher')
    b.update(kw)
    return person(x, y, s, **b)


def student(x, y, s, **kw):
    b = dict(top='#3d7cc0', pants='#2f3b52', hair='short', hair_c='#6b4a2b', eyes='see', mouth='o', brows='worried', extras=('zip',),
             role='student')
    b.update(kw)
    return person(x, y, s, **b)


def classroom(dark=0.0):
    g = [rect(0, 0, VW, VH, '#f3ead6'), rect(0, 1380, VW, 540, '#c9a77a'), rect(0, 1370, VW, 16, '#a8845a'),
         rect(90, 480, 900, 520, '#2f5a46', rx=10), rect(80, 470, 920, 540, 'none', rx=14, extra='stroke="#8a5a2b" stroke-width="16"'),
         f'<text x="160" y="620" {FAM} font-weight="600" font-size="58" fill="#e8efe6" opacity="0.8">2 + 2 = 4</text>',
         f'<text x="160" y="720" {FAM} font-weight="600" font-size="46" fill="#e8efe6" opacity="0.6">Классная работа</text>',
         '<g transform="translate(940 420)"><circle r="50" fill="#fff" stroke="#333" stroke-width="6"/>'
         f'<path d="M0,0 L0,-34 M0,0 L{26 * math.sin(T() * 2):.0f},{-26 * math.cos(T() * 2):.0f}" stroke="#333" stroke-width="6"/></g>']
    if dark:
        g.append(rect(0, 0, VW, VH, '#000', extra=f'opacity="{dark}"'))
    return ''.join(g)


def num_badge(n):
    return (f'<g transform="translate(540 110)" filter="url(#shadow)"><circle r="70" fill="#e8463c"/>'
            f'<text y="28" {FONT} font-size="80" fill="#fff" text-anchor="middle">{n}</text></g>')


def law(text, t, t0=0.6):
    k = ease((t - t0) / 0.3)
    if k <= 0:
        return ''
    return (f'<g opacity="{k:.2f}" transform="translate(540 1830)"><rect x="-470" y="-50" width="940" height="76" rx="38" fill="#1d3b2a" opacity="0.85"/>'
            f'<text y="2" {FAM} font-weight="700" font-size="34" fill="#cfe9d8" text-anchor="middle">⚖ {text}</text></g>')


def stamp(t, t0, text='НЕЛЬЗЯ', y=780):
    k = ease((t - t0) / 0.15)
    if k <= 0:
        return ''
    sc = 2.0 - 1.0 * k
    return (f'<g transform="translate(540 {y}) rotate(-12) scale({sc:.2f})" opacity="{0.9 * k:.2f}">'
            f'<rect x="-280" y="-90" width="560" height="160" rx="18" fill="none" stroke="#e8463c" stroke-width="16"/>'
            f'<text y="34" {FONT} font-size="110" fill="#e8463c" text-anchor="middle">{text}</text></g>')


def head(n, lines, t):
    return num_badge(n) + title(t, 0.05, lines, 280, 80)


# ---------------------------------------------------------------- сцены

def sc_hook(t):
    sh = 14 * math.exp(-t / 0.15) * math.sin(t * 80)
    g = [classroom(0.55), f'<g transform="translate({sh:.1f} {sh * 0.6:.1f})">',
         teacher(540, 1180 + 535 * 2.3, 2.3, angry=True, look=(0, 0)),
         f'<g {FONT} {STROKE} text-anchor="middle">'
         f'<text x="540" y="230" font-size="104" fill="#fff">УЧИТЕЛЬ</text>'
         f'<text x="540" y="370" font-size="104" fill="#ffd633">НЕ ИМЕЕТ ПРАВА</text>'
         f'<text x="540" y="500" font-size="104" fill="#fff">ЭТО ДЕЛАТЬ</text></g>', '</g>']
    if t > 2.35:
        g.append(sticker(t, 2.35, '№1 ДЕЛАЮТ ПОЧТИ ВСЕ 😳', 1760, 56, '#e8463c', '#fff'))
    return ''.join(g)


def sc_kick(t):  # выгонять с урока
    k = ease((t - 0.4) / 1.2)
    return (classroom() + head(1, ['ВЫГОНЯТЬ', 'С УРОКА'], t)
            + '<g>' + rect(820, 1060, 240, 860, '#8a5a2b') + rect(840, 1080, 200, 820, '#6b4321') + '</g>'
            + teacher(330, 1910, 1.08, angry=True, arms=(10, (330, -300)))
            + student(600 + 300 * k, 1910, 0.97, look=(10, 0))
            + stamp(t, 2.2) + law('ПРАВО НА ОБРАЗОВАНИЕ — СТ. 43 КОНСТИТУЦИИ', t))


def sc_phone(t):  # забирать телефон
    k = ease((t - 0.3) / 0.8)
    px = 600 - 110 * k
    return (classroom() + head(2, ['ЗАБИРАТЬ ТЕЛЕФОН', 'СЕБЕ'], t)
            + teacher(330, 1910, 1.08, mouth='smirk', arms=(10, (180, -330)))
            + student(760, 1910, 1.08, arms=((-160, -330), -10))
            + rect(px - 45, 1440, 90, 160, '#1c1c1c', rx=14) + rect(px - 36, 1450, 72, 136, '#4a78c8', rx=8)
            + stamp(t, 4.6)
            + sticker(t, 2.55, 'ПОПРОСИТЬ УБРАТЬ — МОЖНО ✅', 1110, 46, '#2db85c', '#fff')
            + law('ЛИЧНАЯ СОБСТВЕННОСТЬ — СТ. 35 КОНСТИТУЦИИ', t))


def sc_insult(t):  # оскорблять
    shake = 6 * math.sin(t * 40) if t < 2.5 else 0
    g = [classroom(), head(3, ['ОСКОРБЛЯТЬ', 'И УНИЖАТЬ'], t),
         f'<g transform="translate({shake:.1f} 0)">' + teacher(330, 1910, 1.15, angry=True, arms=(10, (200, -500))) + '</g>',
         student(760, 1910, 1.08, mouth='sad', extras=('zip', 'tears'))]
    for i in range(3):
        d = (t * 1.6 + i * 0.33) % 1
        g.append(f'<text x="{470 + d * 160:.0f}" y="{1250 - i * 70:.0f}" {FONT} font-size="64" fill="#e8463c" opacity="{1 - d:.2f}">#@!</text>')
    g.append(stamp(t, 2.5) + law('ЗАКОН ОБ ОБРАЗОВАНИИ, СТ. 34 И 48', t))
    return ''.join(g)


def sc_clean(t):  # заставлять убирать
    sw = 30 * math.sin(t * 5)
    return (classroom() + head(4, ['ЗАСТАВЛЯТЬ УБИРАТЬ', 'БЕЗ СОГЛАСИЯ'], t)
            + teacher(300, 1910, 1.08, arms=(10, (200, -260)))
            + student(720, 1910, 1.08, mouth='sad', arms=((-60 + sw, -300), (60 + sw, -300)))
            + f'<g transform="rotate({sw:.0f} 720 1560)"><path d="M720,1420 L720,1880" stroke="#8a5a2b" stroke-width="16"/>'
            + rect(640, 1870, 160, 44, '#e2c35c', rx=8) + '</g>'
            + stamp(t, 1.9)
            + sticker(t, 4.0, 'ТОЛЬКО ДОБРОВОЛЬНО 🙋', 1110, 50, '#2db85c', '#fff')
            + law('ЗАКОН ОБ ОБРАЗОВАНИИ, СТ. 34 Ч. 4', t))


def sc_break(t):  # задерживать на перемене
    ring = (t % 0.5) < 0.25 and t < 2.0
    g = [classroom(), head(5, ['ЗАДЕРЖИВАТЬ', 'НА ПЕРЕМЕНЕ'], t),
         '<g transform="translate(540 1080)">' + '<circle r="110" fill="#ffd633" stroke="#a87a00" stroke-width="10"/>'
         + f'<text y="30" {FONT} font-size="64" fill="#1d3b2a" text-anchor="middle">ДЗЫНЬ</text></g>']
    if ring:
        g.append('<g stroke="#a87a00" stroke-width="8" fill="none"><path d="M390,1020 q-30,60 0,120"/><path d="M690,1020 q30,60 0,120"/></g>')
    g.append(teacher(320, 1910, 1.08, mouth='open', arms=(10, (200, -480))) + student(760, 1910, 1.08, mouth='sad', look=(14, -4)))
    g.append(stamp(t, 1.5, 'НЕЛЬЗЯ', 760) + sticker(t, 2.4, 'ПЕРЕМЕНА — ВРЕМЯ ОТДЫХА ☕', 1240, 46, '#2db85c', '#fff')
             + law('САНИТАРНЫЕ НОРМЫ (САНПИН)', t))
    return ''.join(g)


def sc_grade(t):  # снижать оценку за поведение
    k = ease((t - 0.4) / 0.6)
    g = [classroom(), head(6, ['СНИЖАТЬ ОЦЕНКУ', 'ЗА ПОВЕДЕНИЕ'], t),
         '<g transform="translate(540 760) rotate(-4)" filter="url(#shadow)">' + rect(-300, -230, 600, 420, '#fff', rx=12)
         + ''.join(rect(-260, -170 + i * 70, 400, 6, '#c9d2dc') for i in range(5))
         + f'<text x="150" y="60" {FONT} font-size="260" fill="#e8463c" opacity="{k:.2f}" text-anchor="middle">2</text>'
         + f'<text x="-120" y="140" {FAM} font-weight="700" font-size="40" fill="#555">за болтовню</text></g>',
         teacher(260, 1910, 0.97, angry=True), student(820, 1910, 0.97, mouth='sad')]
    g.append(stamp(t, 1.8, 'НЕЛЬЗЯ', 1110) + sticker(t, 2.9, 'ОЦЕНКА — ТОЛЬКО ЗА ЗНАНИЯ 📚', 1250, 44, '#2db85c', '#fff')
             + law('ОЦЕНИВАЮТ ЗНАНИЯ, А НЕ ПОВЕДЕНИЕ', t))
    return ''.join(g)


def sc_money(t):  # требовать деньги
    g = [classroom(), head(7, ['ТРЕБОВАТЬ', 'ДЕНЬГИ'], t),
         '<g transform="translate(540 800)">' + rect(-140, -150, 280, 260, '#cfe3f2', rx=30, extra='opacity="0.8"') + rect(-150, -170, 300, 40, '#8a9aa8', rx=10)]
    for i in range(5):
        d = (t * 1.2 + i * 0.2) % 1
        g.append(f'<g transform="translate({-100 + i * 50} {-300 + d * 300:.0f})" opacity="{1 - d * 0.6:.2f}">' + rect(-30, -16, 60, 32, '#7cc96b', rx=4)
                 + f'<text y="10" {FONT} font-size="22" fill="#2d6b2d" text-anchor="middle">₽</text></g>')
    g.append('</g>' + teacher(300, 1910, 1.08, mouth='smirk', arms=(10, (230, -300))) + student(780, 1910, 1.08, mouth='o'))
    g.append(stamp(t, 1.4, 'НЕЛЬЗЯ', 1110) + sticker(t, 2.15, 'ТОЛЬКО ДОБРОВОЛЬНО, БЕЗ ДАВЛЕНИЯ', 1250, 42, '#2db85c', '#fff')
             + law('ПОБОРЫ ЗАПРЕЩЕНЫ', t))
    return ''.join(g)


def sc_outro(t):
    k = ease(t / 0.4)
    g = [rect(0, 0, VW, VH, '#2db85c'), f'<circle cx="540" cy="700" r="{400 + 20 * math.sin(t * 3):.0f}" fill="#5fd38a"/>',
         f'<image x="380" y="{520 - 120 * (1 - k):.0f}" width="320" height="320" opacity="{k:.2f}" href="data:image/png;base64,{P.ICON}"/>',
         title(t, 0.2, ['ЕСЛИ ТВОИ ПРАВА', 'НАРУШАЮТ —', 'СКАЖИ РОДИТЕЛЯМ'], 1040, 80),
         sticker(t, 1.0, 'А ЧТО ДЕЛАЛ ТВОЙ УЧИТЕЛЬ? 👇', 1520, 50),
         f'<text x="540" y="1800" {FONT} font-size="44" fill="#fff" text-anchor="middle" opacity="{k:.2f}">AI LIGHT PROTOCOL</text>']
    return ''.join(g)


BEATS = [(sc_hook, 4.95), (sc_kick, 5.88), (sc_phone, 7.64), (sc_insult, 5.35), (sc_clean, 5.30), (sc_break, 4.51), (sc_grade, 4.93),
         (sc_money, 4.53), (sc_outro, 7.7)]
STAMPS = [None, 2.2, 4.6, 2.5, 1.9, 1.5, 1.8, 1.4, None]


def build_audio(path, total, cuts):
    m = P.happy_music(total) * 0.5
    for c, sd in list(zip(cuts, STAMPS))[1:]:
        w = sfx.whoosh(0.4) * 0.35
        a = max(0, int((c - 0.2) * sfx.SR))
        m[a:a + len(w)] += w[:len(m) - a]
        if sd is None:
            continue
        st = sfx.boom(0.6) * 0.45  # «штамп» НЕЛЬЗЯ
        a = int((c + sd) * sfx.SR)
        m[a:a + len(st)] += st[:max(0, len(m) - a)]
    hb = sfx.boom(1.2) * 0.9
    m[:len(hb)] += hb
    m[:int(0.9 * sfx.SR)] *= 0.4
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
    k, tg, cuts = 0, 0.0, []
    for fn, dur in BEATS:
        cuts.append(tg)
        for i in range(int(round(dur * FPS))):
            gen.NOW, gen.FLAGS, gen.TALK = i / FPS, {}, set()
            random.seed(k)
            open(os.path.join(fr, f'{k:05d}.svg'), 'w').write(vsvg(fn(i / FPS)))
            k += 1
        tg += dur
    run(f'node "{os.path.join(os.path.dirname(HERE), "parents", "render_v.js")}" "{fr}"')
    build_audio(os.path.join(OUT, 'audio.wav'), tg, cuts)
    run(f'ffmpeg -v error -y -framerate {FPS} -i "{fr}/%05d.jpg" -i "{OUT}/audio.wav" -c:v libx264 -preset medium -crf 20 -pix_fmt yuv420p '
        f'-c:a aac -b:a 192k -shortest -movflags +faststart "{OUT}/short.mp4"')
    run(f'rm -rf "{fr}"')
    print('ok', round(tg, 1))


if __name__ == '__main__':
    main()
