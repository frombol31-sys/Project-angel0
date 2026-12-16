"""Новое интро: статичные кадры (svg -> png4k) и анимации (кадр за кадром).

Статичные: python3 art/blind/video/intro.py   (пишет svg/, потом render2x.js)
Анимации рендерит build.py через ANIMS[name](t, T) -> тело SVG.
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
import gen  # noqa: E402
from gen import FONT, W, H, rect, svg, person, hero, building, car, stairwell_bg  # noqa: E402
import shots  # noqa: E402

PNG4K = os.path.join(HERE, 'png4k')


def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def img(name):
    return f'<image x="0" y="0" width="{W}" height="{H}" href="file://{os.path.join(PNG4K, name + ".png")}"/>'


def no_hud(fn, *a, **kw):
    old = dict(gen.SHOW)
    gen.SHOW.update(hud=False, badge=False, sub=False)
    try:
        return fn(*a, **kw)
    finally:
        gen.SHOW.update(old)


# ---------------------------------------------------------------- статичные кадры

def facade_green():
    random.seed(4)
    g = [rect(0, 0, W, H, 'url(#greensky)'), '<ellipse cx="960" cy="300" rx="1200" ry="380" fill="url(#greenglow)" opacity="0.7"/>',
         rect(150, 160, 1620, 920, '#13241b'), rect(150, 160, 1620, 18, '#1d3327')]
    for r in range(7):
        for c in range(11):
            x, y = 210 + c * 142, 220 + r * 122
            lit = random.random() < 0.5
            g.append(rect(x, y, 78, 92, '#a8ffd0' if lit else '#0c1812'))
            if lit and random.random() < 0.45:  # силуэт у окна
                g.append(f'<circle cx="{x + 39}" cy="{y + 46}" r="17" fill="#07120c"/>' + rect(x + 14, y + 62, 50, 30, '#07120c', rx=14))
            g.append(rect(x - 6, y + 92, 90, 8, '#1d3327'))
    g.append(rect(0, 0, W, H, 'url(#vig)'))
    return ''.join(g)


def sleep_close():
    g = [rect(0, 0, W, H, '#3b3a32'), ''.join(rect(i, 0, 26, H, '#35342c') for i in range(0, W, 90)),
         rect(360, 300, 1200, 560, '#efe9dc', rx=120), rect(380, 820, 1160, 60, '#d9d2c2', rx=30),
         person(960, 560 + 535 * 2.1, 2.1, head_only=True, extras=('sleepmask',), mouth='line', hair='short', hair_c='#4a3022'),
         rect(0, 820, W, 260, '#4f5f8a'), rect(0, 820, W, 40, '#6d7fb0'),
         '<polygon points="1250,0 1600,0 1100,1080 700,1080" fill="#7dffb0" opacity="0.22"/>',
         f'<text x="1330" y="330" {FONT} font-size="80" fill="#fff" opacity="0.75">z z z</text>',
         rect(0, 0, W, H, '#140c1c', extra='opacity="0.25"'), rect(0, 0, W, H, 'url(#vig)')]
    return ''.join(g)


def wake():
    g = [rect(0, 0, W, H, '#6f7480'), ''.join(rect(i, 0, 26, 900, '#676c78') for i in range(0, W, 90)),
         rect(1260, 120, 420, 480, '#e9e3d3'), rect(1278, 138, 384, 444, '#cfd8e3'), rect(1462, 138, 16, 444, '#e9e3d3'),
         rect(1278, 350, 384, 16, '#e9e3d3'), '<polygon points="1278,582 1662,582 1500,1080 700,1080" fill="#e8f0ff" opacity="0.15"/>',
         rect(560, 420, 800, 120, '#5a3c26', rx=20), rect(600, 520, 720, 160, '#efe9dc', rx=50),
         hero(960, 1280, 1.25, extras=('maskup',), arms=(15, -15), mouth='o', brows='worried', look=(14, -2), top='#8a9bb5'),
         rect(300, 900, 1320, 200, '#4f5f8a', rx=40), rect(300, 900, 1320, 40, '#6d7fb0', rx=20),
         rect(0, 0, W, H, 'url(#vig)', extra='opacity="0.8"')]
    return ''.join(g)


YARD_CARS = [(140, 960, '#c0392b'), (560, 930, '#3d7cc0'), (1000, 960, '#e2c35c'), (1430, 935, '#6d6a5a')]


def courtyard():
    random.seed(9)
    g = [rect(0, 0, W, H, '#aab4bf')]
    x = -60
    while x < W:
        w = random.randint(380, 520)
        g.append(building(x, 720, w, random.randint(480, 640), random.choice(['#c2b9a6', '#b8b2a2', '#a7a597']), lit=0))
        x += w + 20
    g.append(rect(0, 720, W, 360, '#6e6e70') + rect(0, 720, W, 30, '#8d8a80'))
    # качели и лавка
    g.append('<path d="M1700,720 L1730,560 L1830,560 L1860,720" stroke="#4a4a4e" stroke-width="10" fill="none"/>'
             '<path d="M1760,560 L1760,660 M1800,560 L1800,660" stroke="#4a4a4e" stroke-width="4"/>' + rect(1745, 660, 70, 12, '#8a4f2b'))
    g.append(rect(60, 740, 220, 20, '#8a4f2b') + rect(80, 760, 12, 40, '#4a4a4e') + rect(250, 760, 12, 40, '#4a4a4e'))
    for tx in (380, 1580):
        g.append(rect(tx - 10, 520, 20, 210, '#4a3a2a') + f'<path d="M{tx},560 L{tx - 70},460 M{tx},600 L{tx + 80},500 M{tx},540 L{tx + 20},430" '
                 f'stroke="#4a3a2a" stroke-width="10" stroke-linecap="round"/>')
    for x, y, c in YARD_CARS:
        g.append(car(x, y, c, s=1.0))
    g.append(rect(0, 0, W, H, '#1a2030', extra='opacity="0.18"') + rect(0, 0, W, H, 'url(#vig)'))
    return ''.join(g)


def stair_shout():
    g = [stairwell_bg(),
         rect(1330, 330, 340, 560, '#4a3a2e'), rect(1350, 350, 300, 540, '#15110e'),
         '<polygon points="1350,350 1240,390 1240,880 1350,890" fill="#6b3b2a"/>',
         person(1500, 900, 0.82, top='#b86b8a', hair='bob', hair_c='#6b4a2b', eyes='blind', mouth='open', brows='worried',
                arms=(85, -100), skin='#efc7a4', role='neighbor'),
         f'<g transform="translate(760 300) rotate(-4)" filter="url(#shadow)" {FONT} text-anchor="middle">'
         f'<text font-size="92" fill="#fff">«СВЕТ!</text><text y="110" font-size="92" fill="#fff">ВКЛЮЧИТЕ СВЕТ!»</text></g>',
         rect(0, 0, W, H, '#140c1c', extra='opacity="0.18"'), rect(0, 0, W, H, 'url(#vig)')]
    return ''.join(g)


def woman_cry():
    return (shots.blurred('r1', 0.3)
            + person(960, 1520, 1.55, top='#7c3f5e', hair='bob', hair_c='#6b4a2b', eyes='blind', mouth='sad', brows='worried',
                     extras=('tears',), arms=((-40, -470), (40, -470)), skin='#efc7a4')
            + rect(0, 0, W, H, 'url(#vig)', extra='opacity="0.7"'))


def bg_street_blur():
    return shots.blurred('r1', 0.35)


def city_night():
    return no_hud(shots.flash, True)


STATIC = {'facade_green': facade_green, 'sleep_close': sleep_close, 'wake': wake, 'courtyard': courtyard,
          'stair_shout': stair_shout, 'woman_cry': woman_cry, 'bg_street_blur': bg_street_blur, 'city_night': city_night}


# ---------------------------------------------------------------- анимации

def a_title(t, T):
    g = [f'<g transform="translate(960 540) scale({1 + 0.04 * t / T}) translate(-960 -540)">', img('city_night'), '</g>',
         rect(0, 0, W, H, '#000', extra=f'opacity="{0.35 + 0.65 * (1 - ease(t / 0.4))}"')]

    def line(t0, y, text, size, fill='#fff'):
        k = ease((t - t0) / 0.35)
        if k <= 0:
            return ''
        sc = 1.35 - 0.35 * k
        return (f'<g transform="translate(960 {y}) scale({sc})" opacity="{k}" filter="url(#shadow)">'
                f'<text {FONT} font-size="{size}" fill="{fill}" text-anchor="middle">{text}</text></g>')
    g.append(line(0.25, 330, '10 ПРАВИЛ,', 120))
    g.append(line(0.85, 460, 'ЕСЛИ ВСЕ ОСЛЕПЛИ,', 92))
    k = ease((t - 1.6) / 0.18)
    if k > 0:
        sc = 1.8 - 0.8 * k
        g.append(f'<g transform="translate(960 560) rotate(-3) scale({sc})" opacity="{k}" filter="url(#shadow)">'
                 f'<rect x="-300" y="-72" width="600" height="116" rx="14" fill="#e8463c"/>'
                 f'<text x="0" y="16" {FONT} font-size="84" fill="#fff" text-anchor="middle">А ТЫ НЕТ</text></g>')
    k = ease((t - 2.3) / 0.6)
    if k > 0:
        g.append(f'<g opacity="{k * 0.95}">' + gen.logo(960, 760, 170) + '</g>')
    g.append(rect(0, 0, W, H, 'url(#vig)'))
    return ''.join(g)


_CITY = None


def _city():
    global _CITY
    if _CITY is None:
        random.seed(5)
        b, wins = [], []
        x = -30
        while x < W:
            w = random.randint(140, 320)
            h = random.randint(260, 560)
            b.append((x, 1080 - h, w, h))
            cols = max(2, int(w // 70))
            cw = w / cols
            for r in range(int((h - 40) // 80)):
                for c in range(cols):
                    wins.append((x + c * cw + cw / 2 - 20, 1080 - h + 30 + r * 80, random.random()))
            x += w + random.randint(0, 30)
        _CITY = (b, wins)
    return _CITY


def a_flash(t, T, t_on=1.0, dur=4.0):
    b, wins = _city()
    if t < t_on:
        I = 0.0
    elif t < t_on + dur:
        I = min(1, (t - t_on) / 0.12) * (0.82 + 0.18 * math.sin(41 * t) * math.sin(13 * t))
    else:
        I = 0.25 + 0.75 * math.exp(-(t - t_on - dur) / 0.4)
    g = [f'<g transform="translate(960 600) scale({1 + 0.06 * t / T}) translate(-960 -600)">',
         rect(0, 0, W, H, '#05080f'), rect(0, 0, W, H, 'url(#greensky)', extra=f'opacity="{I:.3f}"'),
         f'<ellipse cx="960" cy="760" rx="1100" ry="300" fill="url(#greenglow)" opacity="{I:.3f}"/>']
    for x, y, w, h in b:
        g.append(rect(x, y, w, h, '#0a110e'))
    for x, y, r in wins:
        if r < 0.1:
            c = '#f2c46d'
        elif t > t_on + dur * 0.4 and r < 0.1 + 0.5 * ease((t - t_on - dur * 0.4) / max(0.1, T - t_on - dur * 0.4)):
            c = '#cdf7c0'  # люди просыпаются
        else:
            c = '#0e1612'
        g.append(rect(x, y, 40, 48, c))
    g.append('</g>')
    spike = math.exp(-(t - t_on) / 0.18) if t >= t_on else 0
    if spike > 0.01:
        g.append(rect(0, 0, W, H, '#e9fff0', extra=f'opacity="{0.9 * spike:.3f}"'))
    g.append(rect(0, 0, W, H, 'url(#vig)'))
    return ''.join(g)


ALARM_START = [0.4, 1.9, 3.4, 3.7, 4.0]


def a_alarms(t, T):
    g = [f'<g transform="translate(960 800) scale({1 + 0.05 * t / T}) translate(-960 -800)">', img('courtyard')]
    for i, (x, y, _) in enumerate(YARD_CARS):
        st = ALARM_START[i]
        if t < st:
            continue
        on = ((t - st) % 0.5) < 0.25
        if on:
            for lx in (x + 19, x + 301):
                g.append(f'<circle cx="{lx}" cy="{y - 91}" r="110" fill="url(#glow)" opacity="0.9"/>'
                         f'<circle cx="{lx}" cy="{y - 91}" r="16" fill="#ffb02e"/>')
            cx = x + 160
            for k in range(3):
                rr = 60 + k * 40 + ((t - st) % 0.5) * 80
                g.append(f'<path d="M{cx - rr},{y - 200} A{rr},{rr} 0 0 1 {cx + rr},{y - 200}" stroke="#fff" '
                         f'stroke-width="6" fill="none" opacity="{0.6 - k * 0.18:.2f}"/>')
    g.append('</g>')
    return ''.join(g)


def a_bulb(t, T):
    f = 0.88 + 0.12 * math.sin(31 * t) * math.sin(7.3 * t)
    sc = 1 + 0.08 * ease(t / T)
    return ''.join([
        rect(0, 0, W, H, '#1f1b16'), rect(0, 0, W, 120, '#2b261f'),
        f'<g transform="translate(960 540) scale({sc}) translate(-960 -540)">',
        f'<circle cx="960" cy="560" r="620" fill="url(#glow)" opacity="{0.9 * f:.3f}"/>',
        '<line x1="960" y1="0" x2="960" y2="380" stroke="#111" stroke-width="10"/>',
        rect(925, 370, 70, 90, '#8a8f96', rx=8), ''.join(rect(925, 385 + k * 18, 70, 6, '#6a6e75') for k in range(4)),
        f'<circle cx="960" cy="580" r="130" fill="#fff4c9" opacity="{0.92 * f:.3f}"/>',
        '<path d="M920,470 Q930,520 935,560 L950,540 L960,575 L970,540 L985,560 Q990,520 1000,470" stroke="#ff9f2e" stroke-width="7" fill="none"/>',
        '</g>', rect(0, 0, W, H, 'url(#vig)')])


def a_suit(t, T):
    dx = 70 * math.sin(2 * math.pi * t / 2.4)
    rot = 4 * math.sin(2 * math.pi * t / 2.4 + 0.6)
    look = (int(10 * math.sin(2 * math.pi * t / 1.3)), 0)
    mouth = 'open' if (t % 0.9) < 0.45 else 'o'
    man = person(0, 0, 1.5, top='#2b2f3a', pants='#22252b', hair='short', hair_c='#2a2a2a', eyes='blind', look=look,
                 mouth=mouth, brows='worried', extras=('suit',), arms=(70, -70), skin='#e8b991')
    return (img('bg_street_blur') + f'<g transform="translate({960 + dx:.1f} 1330) rotate({rot:.2f} 0 -800)">{man}</g>'
            + rect(0, 0, W, H, 'url(#vig)', extra='opacity="0.7"'))


EYE_KEYS = [(0, (0, 0)), (0.5, (-13, 0)), (1.2, (-13, 0)), (1.5, (13, 0)), (2.3, (13, 0)), (2.6, (0, 3)), (99, (0, 3))]


def a_eyes(t, T):
    for (t0, a), (t1, b) in zip(EYE_KEYS, EYE_KEYS[1:]):
        if t0 <= t < t1:
            k = ease((t - t0) / max(0.01, min(0.25, t1 - t0)))
            look = (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)
            break
    blink = 3.4 <= t < 3.55
    sc = 6.0 + 0.6 * t / T
    face = person(0, 0, sc, head_only=True, eyes='closed' if blink else 'see', look=look, brows='worried', mouth='o',
                  hair='short', hair_c='#4a3022')
    return ''.join([rect(0, 0, W, H, '#0e1311'), '<ellipse cx="960" cy="540" rx="900" ry="500" fill="url(#greenglow)" opacity="0.25"/>',
                    f'<g transform="translate(960 {540 - 5 * sc + 535 * sc:.0f})">{face}</g>',
                    rect(0, 0, W, H, 'url(#vig)'), rect(0, 0, W, 120, '#000'), rect(0, 960, W, 120, '#000')])


def a_rules(t, T):
    random.seed(3)
    g = [img('bg_street_blur'), rect(0, 0, W, H, '#000', extra='opacity="0.45"')]
    for i in range(10):
        ti = 0.1 + i * 0.2
        if t < ti:
            break
        k = ease((t - ti) / 0.12)
        sc = 1.7 - 0.7 * k
        col, row = i % 2, i // 2
        x = 640 + col * 640 + random.randint(-60, 60)
        y = 160 + row * 160
        rot = random.uniform(-7, 7)
        g.append(f'<g transform="translate({x} {y}) rotate({rot:.1f}) scale({sc:.3f})" opacity="{k:.2f}" filter="url(#shadow)">'
                 f'<rect x="-230" y="-48" width="460" height="86" rx="12" fill="#e8463c"/>'
                 f'<text x="0" y="12" {FONT} font-size="46" fill="#fff" text-anchor="middle">ПРАВИЛО №{i + 1}</text></g>')
    g.append(rect(0, 0, W, H, 'url(#vig)'))
    return ''.join(g)


ANIMS = {'anim_title': a_title, 'anim_flash': a_flash, 'anim_alarms': a_alarms, 'anim_bulb': a_bulb,
         'anim_suit': a_suit, 'anim_eyes': a_eyes, 'anim_rules': a_rules}


def write_anim(name, n, fps, outdir):
    os.makedirs(outdir, exist_ok=True)
    T = n / fps
    fn = ANIMS[name]
    for i in range(n):
        with open(os.path.join(outdir, f'{i:04d}.svg'), 'w') as f:
            f.write(svg(fn(i / fps, T)))


def build_static():
    out = os.path.join(HERE, 'svg')
    for k, fn in STATIC.items():
        with open(os.path.join(out, k + '.svg'), 'w') as f:
            f.write(svg(fn()))
    print(len(STATIC), 'intro statics')


if __name__ == '__main__':
    build_static()
