"""Шортс AI Light «У всех в классе появилась суперсила» — 2.5D Ремастер (персонажи doska/v25/chars.py).
Запуск из этой папки:  python3 build.py  (тайминг → кадры в 3 потока → звук → out/video.mp4);  python3 build.py stills [t1,t2…]"""
import base64, json, math, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
V25 = os.path.join(ART, 'shorts_dark', 'doska', 'v25')
sys.path.insert(0, V25)
from chars import person, head_front, shade  # noqa: E402

OUT = os.path.join(HERE, 'out')
VW, VH, FPS = 1080, 1920, 30
subprocess.run('python3 align.py > /dev/null', shell=True, check=True, cwd=HERE)
tl = json.load(open(os.path.join(HERE, 'timeline.json')))
BEATS = tl['beats']; B = {b['key']: b for b in BEATS}; TOTAL = tl['total']
FONT = 'font-family="Montserrat, Inter, Arial, sans-serif" font-weight="900"'
HAND = 'font-family="Caveat" font-weight="700"'
INK = '#1d3b2a'
LOGO = base64.b64encode(open(os.path.join(ART, 'light', 'icon_color.png'), 'rb').read()).decode()
F = {n: base64.b64encode(open(os.path.join(V25, 'fonts', f'caveat-{n}-700-normal.woff2'), 'rb').read()).decode() for n in ('cyrillic', 'latin')}
DEFS = ('<defs><style>' + ''.join(f'@font-face{{font-family:Caveat;font-weight:700;src:url(data:font/woff2;base64,{F[n]}) format("woff2");'
                                   f'unicode-range:{r}}}' for n, r in (('cyrillic', 'U+0400-045F,U+2116'), ('latin', 'U+0000-00FF,U+2013-201E,U+2026'))) + '</style>'
        '<filter id="ol" x="-10%" y="-10%" width="120%" height="120%"><feMorphology in="SourceAlpha" operator="dilate" radius="3" result="d"/>'
        '<feFlood flood-color="#141218"/><feComposite in2="d" operator="in" result="o"/><feMerge><feMergeNode in="o"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
        '<filter id="sh" x="-20%" y="-20%" width="140%" height="140%"><feDropShadow dx="0" dy="14" stdDeviation="16" flood-opacity=".35"/></filter>'
        '<filter id="chalk"><feTurbulence type="fractalNoise" baseFrequency="1.4" numOctaves="1" result="n"/>'
        '<feColorMatrix in="n" type="matrix" values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 -1.6 1.25" result="m"/><feComposite in="SourceGraphic" in2="m" operator="in"/></filter>'
        '<radialGradient id="sun" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#fff6c8" stop-opacity=".9"/><stop offset="1" stop-color="#ffe27a" stop-opacity="0"/></radialGradient>'
        '<radialGradient id="glow" cx=".5" cy=".45" r=".7"><stop offset="0" stop-color="#fffbe0"/><stop offset="1" stop-color="#cfeaa0"/></radialGradient>'
        '<radialGradient id="vig" cx=".5" cy=".5" r=".72"><stop offset=".6" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".35"/></radialGradient>'
        '<linearGradient id="board" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#2f5641"/><stop offset="1" stop-color="#22402f"/></linearGradient>'
        '<linearGradient id="wallL" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fbf3d8"/><stop offset="1" stop-color="#f1e4bb"/></linearGradient>'
        '<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8fd3ff"/><stop offset="1" stop-color="#fff1c9"/></linearGradient>'
        '<linearGradient id="dawn" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffb36b"/><stop offset=".6" stop-color="#ffe3a8"/><stop offset="1" stop-color="#d9f2ff"/></linearGradient>'
        '<pattern id="plank" width="120" height="40" patternUnits="userSpaceOnUse"><rect width="120" height="40" fill="#c99a62"/>'
        '<path d="M0,39 H120 M60,0 V20" stroke="#a77a46" stroke-width="3"/></pattern>'
        '<pattern id="gymf" width="160" height="60" patternUnits="userSpaceOnUse"><rect width="160" height="60" fill="#e0b47a"/>'
        '<path d="M0,59 H160 M80,0 V30" stroke="#c3925a" stroke-width="3"/></pattern></defs>')


def ease(x):
    x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)


def lerp(a, b, k):
    return a + (b - a) * k


def rect(x, y, w, h, fill, rx=0, extra=''):
    return f'<rect x="{x:.0f}" y="{y:.0f}" width="{w:.0f}" height="{h:.0f}" rx="{rx}" fill="{fill}" {extra}/>'


def poly(pts, fill, extra=''):
    return f'<polygon points="{" ".join(f"{x:.0f},{y:.0f}" for x, y in pts)}" fill="{fill}" {extra}/>'


def cam(body, cx, cy, z, rot=0):
    return f'<g transform="translate(540 960) rotate({rot:.2f}) scale({z:.4f}) translate({-cx:.1f} {-cy:.1f})">{body}</g>'


def blinking(t, ph=0):
    return ((t + ph) % 3.7) < .12


def talk(t, on=True):
    return (.5 + .5 * math.sin(t * 17)) if on else 0


def zzz(x, y, t, s=1.0, ph=0):
    g = []
    for i in range(3):
        k = ((t * .6 + ph + i / 3) % 1)
        g.append(f'<text x="{x + k * 60 * s:.0f}" y="{y - k * 120 * s:.0f}" {FONT} font-size="{(26 + i * 10) * s:.0f}" fill="#4a7bd0" '
                 f'opacity="{math.sin(k * math.pi):.2f}" stroke="#fff" stroke-width="5" paint-order="stroke">Z</text>')
    return ''.join(g)


def sticker(text, x, y, k, size=56, fill='#ffd633', col=INK, rot=-4):
    if k <= 0:
        return ''
    sc = 1.25 - .25 * ease(k)
    w = int(len(text) * size * .72 + 70)
    return (f'<g transform="translate({x} {y}) rotate({rot}) scale({sc:.3f})" opacity="{min(1, k * 2):.2f}" filter="url(#sh)">'
            f'<rect x="{-w / 2}" y="{-size * .95:.0f}" width="{w}" height="{size * 1.4:.0f}" rx="20" fill="{fill}" stroke="{INK}" stroke-width="5"/>'
            f'<text y="{size * .28:.0f}" {FONT} font-size="{size}" fill="{col}" text-anchor="middle">{text}</text></g>')


# ---------------------------------------------------------------- люди

HERO = dict(skin='#eab894', hair='#5a3420', style='boy', top='#3e8a5a')
ADULT = dict(HERO, top='#5b6b8a', stubble=True, collar='suit')
SON = dict(skin='#eab894', hair='#6a3e22', style='boy', top='#e0a23a')
VOVKA = dict(skin='#f2cfb0', hair='#c0602a', style='boy', top='#3b7bd0')
KIDS = [dict(hair='#2a1a10', top='#d0604a'), dict(hair='#c9a15a', top='#4a90c0', skin='#f0c8a4'), dict(hair='#151515', top='#9a6ad0', skin='#c99470'),
        VOVKA, dict(hair='#6b3a1e', top='#e8b84a'), dict(hair='#3a2416', top='#4ab08a'), dict(hair='#a0522d', top='#e07aa0', skin='#f2cfb0')]


def kid(x, y, s, t, i, sleep=0.0, mood='calm', look=(0, 0), tk=0.0, base=None):
    """Ученик за партой (вид спереди). sleep 0..1 — голова опускается на подушку, глаза закрыты."""
    k = base or KIDS[i % len(KIDS)]
    sl = ease(sleep)
    return person(x, y, s, legs=False, mood='calm' if sl > .5 else mood, look=look, blink=sl > .5 or blinking(t, i * .7), talk=tk,
                  head_dy=60 * sl + 3 * math.sin(t * 1.6 + i) * sl, head_tilt=(14 if i % 2 else -14) * sl,
                  arms=((lerp(26, 44, sl), lerp(60, 110, sl)), (lerp(26, 44, sl), lerp(60, 110, sl))), **{'skin': '#eab894', **k})[0]


def desk(x, y, s, pillow=0.0, book=1.0):
    g = []
    if pillow > 0:
        py = lerp(y - 900 * s, y - 60 * s, ease(pillow))
        g.append(f'<g transform="translate({x:.0f} {py:.0f}) scale({s:.3f}) rotate({lerp(25, 0, ease(pillow)):.1f})">'
                 f'<rect x="-110" y="-40" width="220" height="80" rx="38" fill="#ffffff" stroke="#9ab" stroke-width="5"/>'
                 f'<path d="M-90,-5 Q0,10 90,-5" stroke="#cfe0ea" stroke-width="5" fill="none"/></g>')
    g.append(rect(x - 200 * s, y - 40 * s, 400 * s, 34 * s, '#d9a86a', rx=5) + rect(x - 190 * s, y - 6 * s, 380 * s, 150 * s, '#b07a44')
             + rect(x - 190 * s, y - 6 * s, 380 * s, 10 * s, '#8a5a30'))
    if book > 0:
        g.append(f'<g opacity="{book:.2f}">' + rect(x - 120 * s, y - 52 * s, 110 * s, 16 * s, '#c0392b', rx=3) + rect(x + 20 * s, y - 52 * s, 110 * s, 16 * s, '#2f6fb0', rx=3) + '</g>')
    return ''.join(g)


# ---------------------------------------------------------------- класс (вид от доски на учеников)

def class_front(t, sleep=0.0, pillows=0.0, books=1.0, mood='calm', laugh=False, cob=0.0, dusk=0.0, clock=None, banner=0.0, cal=None,
                hero_mode='kid'):
    g = [rect(-600, -600, 2280, 3200, '#e9d9a8')]
    g.append(poly([(-600, -600), (1680, -600), (920, 300), (160, 300)], '#fffaf0'))
    for i in range(3):
        g.append(rect(400 - i * 40, 120 + i * 70, 280 + i * 80, 22, '#fffef2', rx=6, extra='stroke="#d9d0b0" stroke-width="3"'))
    g.append(poly([(-600, -600), (160, 300), (160, 1000), (-600, 2200)], '#f3e6c0'))
    g.append(poly([(1680, -600), (920, 300), (920, 1000), (1680, 2200)], '#efe0b4'))
    g.append(rect(160, 300, 760, 700, 'url(#wallL)'))
    g.append(rect(160, 820, 760, 180, '#a8cf8a') + rect(160, 812, 760, 12, '#8ab46a'))
    for k in range(3):  # окна на задней стене
        x = 210 + k * 240
        g.append(rect(x, 380, 180, 300, 'url(#sky)', extra='stroke="#ffffff" stroke-width="12"') + rect(x + 84, 380, 12, 300, '#fff')
                 + f'<circle cx="{x + 60}" cy="440" r="26" fill="#fff" opacity=".7"/>')
    g.append(f'<circle cx="540" cy="330" r="0" fill="none"/>')
    g.append(poly([(-600, 2600), (1680, 2600), (920, 1000), (160, 1000)], 'url(#plank)'))
    # часы
    cx, cy = 840, 345
    a = (clock if clock is not None else 0.15) * 2 * math.pi
    g.append(f'<circle cx="{cx}" cy="{cy}" r="34" fill="#fff" stroke="#3a3a3a" stroke-width="5"/>'
             f'<path d="M{cx},{cy} L{cx + 16 * math.sin(a / 12):.1f},{cy - 16 * math.cos(a / 12):.1f} M{cx},{cy} L{cx + 26 * math.sin(a):.1f},{cy - 26 * math.cos(a):.1f}" '
             f'stroke="#222" stroke-width="4" stroke-linecap="round"/>')
    if cal is not None:  # календарь листает годы
        g.append(rect(190, 700, 110, 110, '#fff', rx=6, extra='stroke="#c0392b" stroke-width="5"') + rect(190, 700, 110, 30, '#c0392b', rx=6)
                 + f'<text x="245" y="790" {FONT} font-size="40" fill="{INK}" text-anchor="middle">{cal}</text>')
    if banner > 0:
        g.append(f'<g opacity="{banner:.2f}"><path d="M240,330 Q540,400 840,330" stroke="#c0392b" stroke-width="4" fill="none"/>'
                 + ''.join(f'<path d="M{260 + i * 58},{334 + 60 * math.sin(i / 10 * math.pi) * .45:.0f} l26,0 l-13,40z" fill="{["#ffd633", "#4ab08a", "#e07aa0", "#4a90c0"][i % 4]}"/>' for i in range(10))
                 + f'<text x="540" y="470" {FONT} font-size="56" fill="#c0392b" text-anchor="middle" stroke="#fff" stroke-width="8" paint-order="stroke">ВЫПУСКНОЙ 🎓</text>'
                 + ''.join(f'<ellipse cx="{x}" cy="{y}" rx="34" ry="42" fill="{c}"/><path d="M{x},{y + 42} q8,40 -4,80" stroke="#888" stroke-width="2" fill="none"/>'
                           for x, y, c in ((200, 560, '#e74c3c'), (250, 600, '#ffd633'), (880, 560, '#4a90c0'), (830, 610, '#4ab08a'))) + '</g>')
    rows = [(1080, .46, [(400, 3), (680, 1)]), (1300, .66, [(300, 2), (780, 4)]), (1640, .98, [(230, 5), (850, 0)])]
    for r, (y, s, seats) in enumerate(rows):
        for j, (x, i) in enumerate(seats):
            fy = y + 300 * s
            sl = max(0, min(1, sleep * 1.6 - (r * 2 + j) * .1))
            if pillows > 0:
                g.append(desk(x, y, s, pillow=max(0, min(1, pillows * 1.5 - (r * 2 + j) * .12)), book=books)[:0])
            pl = max(0, min(1, pillows * 1.5 - (r * 2 + j) * .12)) if pillows else (1 if sleep else 0)
            if pl:
                py = lerp(y - 900 * s, y - 60 * s, ease(pl))
                g.append(f'<g transform="translate({x:.0f} {py:.0f}) scale({s:.3f}) rotate({lerp(25, 0, ease(pl)):.1f})">'
                         f'<rect x="-110" y="-40" width="220" height="80" rx="38" fill="#fff" stroke="#9ab" stroke-width="5"/>'
                         f'<path d="M-90,-5 Q0,10 90,-5" stroke="#cfe0ea" stroke-width="5" fill="none"/></g>')
            g.append(kid(x, fy, s, t, i, sl, mood, tk=talk(t + i, laugh) * (.8 if laugh else 0)))
            g.append(desk(x, y, s, book=books * (1 - (1 if pillows or sleep else 0))))
            if sl > .6:
                g.append(zzz(x + 50 * s, y - 330 * s, t, s * 1.4, i * .3))
            if cob > 0:
                g.append(f'<g opacity="{cob:.2f}" stroke="#ffffff" stroke-width="2" fill="none">'
                         f'<path d="M{x - 200 * s},{y - 40 * s} l{60 * s},{-90 * s} M{x - 200 * s},{y - 40 * s} l{100 * s},{-40 * s} '
                         f'M{x - 160 * s},{y - 98 * s} q{30 * s},{20 * s} {50 * s},{50 * s}"/></g>')
    # герой за первой партой по центру
    hx, hy, hs = 540, 1700, 1.12
    if hero_mode == 'kid':
        sl = max(0, min(1, sleep * 1.6 - .2))
        if pillows or sleep:
            pl = max(0, min(1, pillows * 1.5 - .3)) if pillows else 1
            py = lerp(hy - 900 * hs, hy - 60 * hs, ease(pl))
            g.append(f'<g transform="translate({hx} {py:.0f}) scale({hs})"><rect x="-120" y="-44" width="240" height="88" rx="40" fill="#fffdf5" stroke="#9ab" stroke-width="5"/></g>')
        g.append(kid(hx, hy + 300 * hs, hs, t, 9, sl, mood if not laugh else 'smile', base=HERO, tk=talk(t, laugh) * (.6 if laugh else 0)))
        g.append(desk(hx, hy, hs, book=books * (0 if pillows or sleep else 1)))
        if sl > .6:
            g.append(zzz(hx + 60, hy - 380, t, 1.6))
    if dusk:
        g.append(rect(-600, -600, 2280, 3200, '#2a2050', extra=f'opacity="{dusk:.2f}"'))
    return ''.join(g)


# ================================================================ СУПЕРСИЛА
EMO = 'font-family="Noto Color Emoji"'
POW = [('🧠', '#9a6ad0'), ('⏸️', '#4a90c0'), ('🔄', '#e07aa0'), ('🪶', '#4ab08a'), ('⚡', '#ffb300'), ('🔥', '#e8743a')]
SEATS = [(400, 1080, .46), (680, 1080, .46), (300, 1300, .66), (780, 1300, .66), (230, 1640, .98), (850, 1640, .98)]
KATYA = dict(skin='#f2cfb0', hair='#b0702a', style='long', top='#e07aa0')
GOSHA = dict(skin='#eab894', hair='#2a1a10', style='boy', top='#4ab08a')
TEACH = dict(skin='#f0c8a4', hair='#7a4a2a', style='long', top='#8a5ab8', collar='suit', glasses=True)
MOM = dict(skin='#f2cfb0', hair='#6a3a1e', style='long', top='#4a90c0', collar='suit')
TWIN = dict(skin='#eab894', hair='#c0602a', style='boy', top='#e8b84a')


def ttime(key, n):
    return B[key]['words'][min(n, len(B[key]['words']) - 1)][1]


def wtime(key, pat):
    for w, s, e in B[key]['words']:
        if pat in w.lower():
            return s
    return B[key]['start']


def aura(x, cy, r, c, t, k=1.0, ph=0):
    p = .5 + .5 * math.sin(t * 5 + ph)
    return (f'<g opacity="{k:.2f}"><circle cx="{x:.0f}" cy="{cy:.0f}" r="{r * (1.05 + .08 * p):.0f}" fill="{c}" opacity=".18"/>'
            f'<circle cx="{x:.0f}" cy="{cy:.0f}" r="{r * (1.0 + .08 * p):.0f}" fill="none" stroke="{c}" stroke-width="{max(3, r * .05):.0f}" opacity=".75" stroke-dasharray="{r * .25:.0f} {r * .12:.0f}" '
            f'transform="rotate({t * 40 + ph * 50:.0f} {x:.0f} {cy:.0f})"/></g>')


def bubble_icon(x, y, s, em, c, k=1.0, cross=0.0, tick=0.0):
    if k <= 0:
        return ''
    sc = s * (1.25 - .25 * ease(k))
    g = (f'<g transform="translate({x:.0f} {y:.0f}) scale({sc:.3f})" opacity="{min(1, k * 2):.2f}">'
         f'<circle r="70" fill="#fff" stroke="{c}" stroke-width="10"/><path d="M-30,55 L-60,100 L0,62Z" fill="#fff" stroke="{c}" stroke-width="8"/>'
         f'<text y="28" {EMO} font-size="78" text-anchor="middle">{em}</text>')
    if tick > 0:
        g += f'<path d="M-40,0 L-10,32 L48,-36" stroke="#2f9a4a" stroke-width="16" fill="none" stroke-linecap="round" opacity="{tick:.2f}"/>'
    if cross > 0:
        kk = ease(cross)
        g += (f'<g opacity="{kk:.2f}" transform="scale({lerp(1.8, 1, kk):.2f})"><path d="M-55,-55 L55,55 M55,-55 L-55,55" stroke="#d0302a" stroke-width="20" stroke-linecap="round"/></g>')
    return g + '</g>'


def powers(t, k=1.0, cross=None, mood=None):
    """Ауры и иконки суперсил над учениками в классе (кроме героя)."""
    g = []
    for j, (x, y, s) in enumerate(SEATS):
        kk = max(0.0, min(1.0, k * 1.6 - j * .12))
        em, c = POW[j]
        cy = y + 300 * s - 476 * s
        g.append(aura(x, cy, 120 * s, c, t, kk, j))
        cr = 0.0 if cross is None else max(0.0, min(1.0, (t - cross - j * .12) / .25))
        g.append(bubble_icon(x + 130 * s, cy - 170 * s, s * 1.1, em, c, kk, cr))
        for i in range(3):
            ph = (t * .8 + i / 3 + j * .2) % 1
            g.append(f'<text x="{x + (i - 1) * 70 * s:.0f}" y="{cy + 60 * s - ph * 200 * s:.0f}" font-size="{40 * s:.0f}" fill="{c}" opacity="{kk * math.sin(ph * math.pi):.2f}" font-family="DejaVu Sans">✦</text>')
    return ''.join(g)


def room_bg(night=False):
    wall = '#2c3358' if night else '#f6ead0'
    g = [rect(-600, -600, 2280, 3200, wall), rect(-600, 1300, 2280, 1400, 'url(#plank)')]
    if night:
        g.append(rect(-600, 1300, 2280, 1400, '#0a0f2a', extra='opacity=".45"'))
    g.append(rect(120, 320, 320, 420, '#1a2250' if night else 'url(#sky)', extra='stroke="#fff" stroke-width="16"') + rect(272, 320, 16, 420, '#fff'))
    if night:
        g.append('<circle cx="200" cy="420" r="42" fill="#fff6c8"/><circle cx="218" cy="408" r="38" fill="#1a2250"/>'
                 + ''.join(f'<circle cx="{150 + i * 47 % 260}" cy="{360 + i * 83 % 340}" r="3" fill="#fff"/>' for i in range(9)))
    g.append(rect(600, 380, 260, 180, '#fff', extra='stroke="#c9a24a" stroke-width="10"') + '<circle cx="700" cy="460" r="40" fill="#ffd633"/>'
             + '<path d="M620,540 l80,-60 l60,40 l60,-50 l30,70z" fill="#4ab08a"/>')
    return ''.join(g)


def board_room(lines, tch=None, t=0, extra_board=''):
    g = [rect(-600, -600, 2280, 3200, '#f3e6c0'), rect(-600, 1300, 2280, 1400, 'url(#plank)')]
    g.append(rect(60, 300, 960, 620, '#6b4628', rx=8) + rect(78, 318, 924, 584, 'url(#board)'))
    for i, ln in enumerate(lines):
        g.append(f'<text x="{140 + i * 30}" y="{440 + i * 140}" {HAND} font-size="100" fill="#f2f2ea" filter="url(#chalk)">{ln}</text>')
    g.append(extra_board)
    return ''.join(g)


# ---- хук: суперсилы у всего класса
def s_hook(T, lt, k):
    body = class_front(T, mood='smile', laugh=lt < 1) + powers(T, ease(lt / 2.2))
    for i in range(8):  # вспышки-молнии
        ph = (T * 1.3 + i / 8) % 1
        body += f'<text x="{120 + i * 120}" y="{280 + (i % 3) * 90}" font-size="60" fill="#ffd633" opacity="{math.sin(ph * math.pi) * .9:.2f}" font-family="DejaVu Sans" stroke="#fff" stroke-width="3" paint-order="stroke">⚡</text>'
    out = cam(body, 540, lerp(1150, 1220, k), lerp(1.0, 1.08, k))
    out += sticker('СУПЕРСИЛА У ВСЕХ!', 540, 330, ease((lt - .3) / .3), 66, '#ffd633', rot=-4)
    return out


# ---- Вовка читает мысли
def s_vovka(T, lt, k):
    sp = wtime('vovka', 'узнал') - B['vovka']['start']
    g = [board_room(['x + 5 = 12', 'упр. 205'])]
    g.append(person(740, 1560, 1.2, mood='tired', talk=talk(T) * .5, look=(-3, 0), glasses=True, hair='#6a6a6a', style='neat', top='#7a6a4a',
                    collar='suit', skin='#e8c0a0', arms=((20, 30), (140, 40)), blink=blinking(T))[0])
    # волны мыслей от Вовки к учителю
    for i in range(5):
        ph = (T * .9 + i / 5) % 1
        x, y = lerp(330, 700, ph), lerp(1650, 1120, ph)
        g.append(f'<path d="M{x - 60:.0f},{y + 30:.0f} Q{x:.0f},{y - 40:.0f} {x + 60:.0f},{y + 30:.0f}" stroke="#9a6ad0" stroke-width="10" fill="none" opacity="{math.sin(ph * math.pi) * .8:.2f}" stroke-linecap="round"/>')
    if lt > sp:
        kk = ease((lt - sp) / .35)
        g.append(f'<g transform="translate(560 640) scale({lerp(.6, 1, kk):.2f})" opacity="{kk:.2f}" filter="url(#sh)">'
                 f'<ellipse rx="300" ry="190" fill="#fff" stroke="{INK}" stroke-width="6"/><circle cx="150" cy="230" r="34" fill="#fff" stroke="{INK}" stroke-width="5"/>'
                 f'<circle cx="200" cy="300" r="20" fill="#fff" stroke="{INK}" stroke-width="4"/>'
                 f'<path d="M-160,40 L-90,-30 L-20,40 V110 H-160Z" fill="#e8a080" stroke="{INK}" stroke-width="5"/><rect x="-108" y="60" width="36" height="50" fill="#7a4e2e"/>'
                 f'<path d="M-175,45 L-90,-40 L-5,45" stroke="#b0624a" stroke-width="12" fill="none" stroke-linecap="round"/>'
                 f'<text x="120" y="20" {HAND} font-size="84" fill="{INK}" text-anchor="middle">домой…</text>'
                 f'<text x="120" y="100" {HAND} font-size="64" fill="#7a8a9a" text-anchor="middle">домой…</text></g>')
    g.append(person(280, 2250, 1.55, legs=False, mood='smile', look=(4, -2), blink=blinking(T, .4), arms=((30, 60), (30, 60)), **{'skin': '#f2cfb0', **VOVKA})[0])
    g.append(aura(280, 2250 - 476 * 1.55, 190, '#9a6ad0', T))
    return cam(''.join(g), 540, lerp(1150, 1100, k), lerp(1.0, 1.06, k))


# ---- Катя останавливает время
def s_katya(T, lt, k):
    sp = wtime('katya', 'выспалась') - B['katya']['start']
    asleep = ease((lt - sp) / .5)
    g = [class_front(T, mood='worried', hero_mode='none', books=1)]
    # замершие предметы
    g.append(f'<g transform="translate(300 760) rotate(25)">' + rect(-60, -80, 120, 160, '#fff', extra='stroke="#ccc" stroke-width="3"') + '</g>')
    g.append(f'<g transform="translate(820 880) rotate(-40)">' + rect(-8, -70, 16, 140, '#f2c230') + '<path d="M-8,70 L0,95 L8,70Z" fill="#333"/></g>')
    fr = ease(lt / .5)
    g.append(rect(-600, -600, 2280, 3200, '#4a6a9a', extra=f'opacity="{.42 * fr:.2f}"'))
    if lt < 1.0:
        r = lerp(50, 1800, ease(lt / 1.0))
        g.append(f'<circle cx="540" cy="1500" r="{r:.0f}" fill="none" stroke="#bfe0ff" stroke-width="30" opacity="{1 - lt:.2f}"/>')
    hx, hy, hs = 540, 1700, 1.12
    if asleep > 0:
        py = lerp(hy - 900 * hs, hy - 60 * hs, asleep)
        g.append(f'<g transform="translate({hx} {py:.0f}) scale({hs})"><rect x="-120" y="-44" width="240" height="88" rx="40" fill="#fffdf5" stroke="#9ab" stroke-width="5"/></g>')
    g.append(kid(hx, hy + 300 * hs, hs, T, 9, asleep, 'smile', base=KATYA))
    g.append(desk(hx, hy, hs, book=1 - asleep))
    g.append(f'<g transform="translate({hx - 120} {hy - 52})">' + rect(-60, -10, 120, 14, '#fff', extra='stroke="#bbb" stroke-width="2"')
             + f'<text x="0" y="-16" {HAND} font-size="30" fill="#c0392b" text-anchor="middle">Контрольная</text></g>')
    if asleep > .6:
        g.append(zzz(hx + 60, hy - 380, T, 1.6))
    g.append(aura(hx, hy + 300 * hs - 476 * hs, 150, '#4a90c0', T, 1 - asleep * .5))
    # часы-пауза
    g.append(f'<g transform="translate(840 345)"><circle r="40" fill="#fff" stroke="#4a90c0" stroke-width="7"/>'
             f'<rect x="-14" y="-18" width="9" height="36" fill="#4a90c0"/><rect x="5" y="-18" width="9" height="36" fill="#4a90c0"/></g>')
    return cam(''.join(g), 540, lerp(1250, 1350, k), lerp(1.1, 1.3, ease(k))) + sticker('⏸ ВРЕМЯ СТОП', 540, 330, ease((lt - .3) / .3), 60, '#bfe0ff', rot=3)


# ---- Близнецы поменялись телами
def s_twins(T, lt, k):
    sp = wtime('twins', 'мама') - B['twins']['start']
    g = [room_bg()]
    sw = ease(lt / 1.4)
    for i, (x, nm) in enumerate([(260, 'СЕНЯ'), (560, 'ВЕНЯ')]):
        tag = f'<rect x="-50" y="-330" width="100" height="40" rx="6" fill="#fff" stroke="{INK}" stroke-width="3"/><text x="0" y="-300" {FONT} font-size="26" fill="{INK}" text-anchor="middle">{nm}</text>'
        g.append(person(x, 1720, 1.0, mood='smile' if lt > sp else 'oh', look=((1 if i == 0 else -1) * 5, 0), blink=blinking(T, i), extra=tag,
                        arms=((20, 20), (20, 20)), **TWIN)[0])
    if lt < sp + .4:  # дуги обмена
        o = math.sin(min(1, lt / 1.6) * math.pi)
        g.append(f'<g opacity="{o:.2f}" stroke="#e07aa0" stroke-width="14" fill="none" stroke-linecap="round">'
                 f'<path d="M280,1120 Q410,{980 - 60 * sw:.0f} 540,1120"/><path d="M540,1300 Q410,{1440 + 60 * sw:.0f} 280,1300"/></g>'
                 f'<text x="410" y="1060" {EMO} font-size="90" text-anchor="middle" opacity="{o:.2f}">🔄</text>')
    g.append(person(860, 1760, 1.15, mood='smile', talk=talk(T) * .4 if lt > sp else 0, look=(-5, 0), blink=blinking(T, 2), arms=((20, 40), (60, 80)), **MOM)[0])
    if lt > sp:
        g.append(f'<g transform="translate(860 700)" opacity="{ease((lt - sp) / .3):.2f}" filter="url(#sh)"><ellipse rx="170" ry="80" fill="#fff" stroke="{INK}" stroke-width="5"/>'
                 f'<text y="18" {HAND} font-size="54" fill="{INK}" text-anchor="middle">Ужинать, мальчики!</text></g>')
    return cam(''.join(g), 560, lerp(1300, 1260, k), lerp(1.15, 1.22, k)) + sticker('ПОМЕНЯЛИСЬ ТЕЛАМИ', 540, 330, ease((lt - .2) / .3), 58, '#ffd2e4', rot=-3)


# ---- Гоша летает (на 10 см)
def gosha_scene(T, hover):
    g = [board_room(['Тема: полёт', '?'])]
    g.append(rect(-600, 1300, 2280, 40, '#a77a46'))
    bob = 6 * math.sin(T * 4)
    g.append(f'<ellipse cx="540" cy="1905" rx="{150 - bob:.0f}" ry="26" fill="#000" opacity=".25"/>')
    g.append(person(540, 1900 - hover - bob, 1.25, mood='calm', look=(0, 1), blink=blinking(T), arms=((40, 10), (40, 10)), **GOSHA)[0])
    g.append(aura(540, 1900 - hover - bob - 300 * 1.25, 330, '#4ab08a', T, .8))
    for i in range(4):
        ph = (T * .6 + i / 4) % 1
        g.append(f'<text x="{420 + i * 80}" y="{1880 - ph * 260:.0f}" {EMO} font-size="54" opacity="{math.sin(ph * math.pi):.2f}">🪶</text>')
    return ''.join(g), 1900 - hover - bob


def s_gosha(T, lt, k):
    body, _ = gosha_scene(T, 40 * 1.25)
    return cam(body, 540, lerp(1350, 1300, k), lerp(1.0, 1.08, k))


def s_cm(T, lt, k):
    body, fy = gosha_scene(T, 40 * 1.25)
    kk = ease(lt / .8)
    body += (f'<g opacity="{kk:.2f}"><rect x="660" y="{fy - 20:.0f}" width="44" height="{1900 - fy + 20:.0f}" fill="#ffd633" stroke="{INK}" stroke-width="4"/>'
             + ''.join(f'<path d="M660,{fy - 20 + i * (1900 - fy + 20) / 10:.0f} h{22 if i % 5 else 34}" stroke="{INK}" stroke-width="3"/>' for i in range(11))
             + f'<text x="725" y="{(fy + 1900) / 2 + 20:.0f}" {FONT} font-size="50" fill="{INK}" stroke="#fff" stroke-width="8" paint-order="stroke">10 см</text></g>')
    return cam(body, 560, lerp(1780, 1830, ease(k)), lerp(1.9, 2.6, ease(k)))


# ---- у героя суперсилы нет
def s_me(T, lt, k):
    body = class_front(T, mood='smile') + powers(T, 1.0)
    hx, hy = 540, 1700
    body += bubble_icon(hx + 200, hy - 560, 1.3, '❔', '#9aa0a8', ease((lt - .3) / .3))
    out = cam(body, 540, lerp(1350, 1420, k), lerp(1.2, 1.55, ease(k)))
    return out


def s_hw(T, lt, k):
    g = [room_bg(night=True)]
    g.append(rect(100, 1380, 880, 40, '#8a5a30') + rect(140, 1420, 40, 500, '#6a4220') + rect(900, 1420, 40, 500, '#6a4220'))
    g.append('<path d="M820,1380 L820,1120 L700,1040" stroke="#333" stroke-width="14" fill="none"/><path d="M640,1010 L760,1010 L720,1080 L680,1080Z" fill="#ffd633" stroke="#333" stroke-width="5"/>'
             '<path d="M640,1080 L560,1380 L900,1380 L760,1080Z" fill="#fff6c8" opacity=".35"/>')
    g.append(person(420, 1980, 1.3, legs=False, mood='calm', look=(3, 4), blink=blinking(T), head_dy=10, arms=((40, 70), (60, 70)), **HERO)[0])
    g.append(f'<g transform="translate(540 1360) rotate(-4)">' + rect(-180, -30, 360, 50, '#fff', extra='stroke="#9ab" stroke-width="3"')
             + f'<text x="-150" y="6" {HAND} font-size="40" fill="#1d2b4a">Упр. 205 …</text>'
             + (f'<text x="130" y="10" {FONT} font-size="44" fill="#2f9a4a">✓</text>' if lt > 1.0 else '') + '</g>')
    return cam(''.join(g), 540, lerp(1350, 1330, k), lerp(1.2, 1.3, k))


def s_journal(T, lt, k):
    g = [board_room(['Упр. № 205'])]
    g.append(person(540, 1700, 1.25, mood='calm', talk=talk(T) * .55, look=(0, 2), blink=blinking(T), arms=((40, 80), (40, 80)), **TEACH)[0])
    g.append(rect(120, 1420, 840, 60, '#a8763e') + rect(140, 1480, 800, 500, '#8a5a30'))
    op = ease(lt / .6)
    g.append(f'<g transform="translate(540 1400)"><path d="M0,0 L{-260 * op:.0f},-20 L{-260 * op:.0f},20 L0,30Z" fill="#fff" stroke="#888" stroke-width="3"/>'
             f'<path d="M0,0 L260,-20 L260,20 L0,30Z" fill="#fff" stroke="#888" stroke-width="3"/>'
             f'<rect x="-270" y="18" width="540" height="20" fill="#2f6fb0"/><text x="130" y="-2" {FONT} font-size="22" fill="#2f6fb0" text-anchor="middle">ЖУРНАЛ</text></g>')
    return cam(''.join(g), 540, lerp(1250, 1200, k), lerp(1.05, 1.15, k))


def s_silence(T, lt, k):
    body = class_front(T, mood='worried') + powers(T, .5)
    for i in range(2):
        ph = (T * .5 + i / 2) % 1
        body += f'<text x="{200 + i * 600}" y="{900 - ph * 120:.0f}" {HAND} font-size="54" fill="#6a7a5a" opacity="{math.sin(ph * math.pi):.2f}">кри-кри…</text>'
    return cam(body, 540, 1150, lerp(1.0, 1.04, k)) + sticker('ТИШИНА…', 540, 330, ease(lt / .3), 60, '#ffffff', rot=-2)


def s_can(T, lt, k):
    cr = wtime('can', 'упражнение')
    body = class_front(T, mood='worried' if T > cr else 'smile') + powers(T, 1.0, cross=cr)
    return cam(body, 540, lerp(1150, 1200, k), lerp(1.0, 1.08, k)) + sticker('УПР. 205 — НИКТО ✗', 540, 330, ease((T - cr) / .3), 58, '#ffd2d2', rot=-3)


def s_exceptme(T, lt, k):
    body = class_front(T, mood='oh', hero_mode='none')
    hx, hy, hs = 540, 1700, 1.12
    for i in range(14):
        a = i / 14 * 2 * math.pi + T * .4
        body += f'<path d="M{hx},{hy - 500} L{hx + 1400 * math.cos(a):.0f},{hy - 500 + 1400 * math.sin(a):.0f} L{hx + 1400 * math.cos(a + .1):.0f},{hy - 500 + 1400 * math.sin(a + .1):.0f}Z" fill="#ffe27a" opacity="{.35 * ease(lt / .3):.2f}"/>'
    up = ease(lt / .3)
    body += person(hx, hy + 300 * hs, hs, legs=False, mood='smile', look=(0, -1), blink=blinking(T), arms=((26, 60), (lerp(26, 172, up), lerp(60, 4, up))), **HERO)[0]
    body += desk(hx, hy, hs, book=1)
    body += aura(hx, hy + 300 * hs - 476 * hs, 170, '#ffb300', T)
    return cam(body, 540, 1380, lerp(1.35, 1.5, k)) + sticker('Я!', 760, 520, ease((lt - .1) / .3), 90, '#ffd633', rot=8)


def s_five(T, lt, k):
    g = [rect(-600, -600, 2280, 3200, '#a8cf8a'), '<circle cx="540" cy="900" r="900" fill="url(#glow)" opacity=".8"/>']
    g.append(f'<g transform="translate(540 960) rotate(-3)" filter="url(#sh)">' + rect(-440, -620, 880, 1240, '#fffdf6', rx=10, extra='stroke="#c9d8cc" stroke-width="4"'))
    g.append(f'<text x="0" y="-520" {FONT} font-size="60" fill="{INK}" text-anchor="middle">ДНЕВНИК</text>')
    for i in range(7):
        g.append(f'<line x1="-400" y1="{-420 + i * 150}" x2="400" y2="{-420 + i * 150}" stroke="#a9c4e0" stroke-width="3"/>')
    g.append('<line x1="150" y1="-440" x2="150" y2="500" stroke="#e8a0a0" stroke-width="4"/>')
    g.append(f'<text x="-380" y="-320" {HAND} font-size="70" fill="#1d2b4a">Русский язык</text><text x="-380" y="-200" {HAND} font-size="56" fill="#7a8a9a">упр. 205</text>')
    kk = ease((lt - .4) / .25)
    g.append(f'<g transform="translate(300 -300) scale({lerp(2.6, 1, kk):.2f}) rotate(-8)" opacity="{kk:.2f}"><text x="0" y="60" {HAND} font-size="220" fill="#c0392b" text-anchor="middle">5</text></g>')
    for i in range(1, 5):
        g.append(f'<text x="-380" y="{-320 + i * 150 + 120}" {HAND} font-size="60" fill="#b8c0c8">—</text>')
    g.append('</g>')
    return cam(''.join(g), 540, 960, lerp(1.0, 1.06, k)) + sticker('ЕДИНСТВЕННАЯ 5 В КЛАССЕ', 540, 1520, ease((lt - .9) / .3), 52, '#ffd633')


def s_boring(T, lt, k):
    g = [rect(-600, -600, 2280, 3200, '#2c3358')]
    for i in range(16):
        a = i / 16 * 2 * math.pi + T * .15
        g.append(f'<path d="M540,900 L{540 + 1600 * math.cos(a):.0f},{900 + 1600 * math.sin(a):.0f} L{540 + 1600 * math.cos(a + .1):.0f},{900 + 1600 * math.sin(a + .1):.0f}Z" fill="#4a5ab0" opacity=".45"/>')
    fl = ease(lt / .5)
    g.append(f'<g transform="translate(540 950) rotate({lerp(-12, -3, fl):.1f}) scale({lerp(.7, 1, fl):.2f})" filter="url(#sh)">')
    g.append(rect(-380, -620, 760, 1180, '#ffd633', rx=40, extra=f'stroke="{INK}" stroke-width="10"') + rect(-340, -580, 680, 560, '#8fd3ff', rx=20, extra=f'stroke="{INK}" stroke-width="6"'))
    g.append(f'<g transform="translate(0 -30) scale(.95)">' + person(0, 0, 1.0, legs=False, mood='calm', look=(0, 0), blink=blinking(T), arms=((30, 70), (30, 70)), **HERO)[0]
             + f'<g transform="translate(0 -160) rotate(-6)">' + rect(-90, -60, 180, 120, '#fff', extra='stroke="#9ab" stroke-width="4"') + f'<text x="0" y="12" {HAND} font-size="44" fill="#1d2b4a" text-anchor="middle">упр. 205</text></g></g>')
    g.append(f'<text x="0" y="60" {FONT} font-size="40" fill="{INK}" text-anchor="middle">СУПЕРСИЛА:</text>'
             f'<text x="0" y="130" {FONT} font-size="62" fill="#c0392b" text-anchor="middle">ДЕЛАТЬ ДОМАШКУ</text>')
    for i, (nm, v) in enumerate([('ЗРЕЛИЩНОСТЬ', 1), ('ПОЛЬЗА', 5)]):
        y = 230 + i * 110
        g.append(f'<text x="-320" y="{y}" {FONT} font-size="38" fill="{INK}">{nm}</text>')
        sk = ease((lt - .8 - i * .6) / .4)
        for j in range(5):
            on = j < v
            g.append(f'<text x="{60 + j * 58}" y="{y + 4}" font-size="54" fill="{"#c0392b" if on else "#e8c860"}" opacity="{sk if on else 1:.2f}" font-family="DejaVu Sans" stroke="{INK}" stroke-width="2">★</text>')
    g.append('</g>')
    return cam(''.join(g), 540, 960, lerp(1.0, 1.05, k))


def s_chat(T, lt, k):
    sp = wtime('chat', 'завтра') - B['chat']['start']
    g = [room_bg(night=True), rect(-600, -600, 2280, 3200, '#000', extra='opacity=".35"')]
    g.append(f'<g transform="translate(540 980)" filter="url(#sh)">' + rect(-330, -680, 660, 1360, '#111', rx=70) + rect(-300, -620, 600, 1240, '#e9eef5', rx=30))
    g.append(rect(-300, -620, 600, 120, '#4a90c0', rx=30) + rect(-300, -540, 600, 40, '#4a90c0') + f'<text x="0" y="-545" {FONT} font-size="40" fill="#fff" text-anchor="middle">7 «Б» класс 💬</text>')
    msgs = [('Вовка', 'кто сделал 205??', 0), ('Катя', 'я спала 😴', .5), ('Гоша', 'я летал 🪶', 1.0)]
    for i, (n, m, d) in enumerate(msgs):
        kk = ease((lt - d) / .3)
        y = -420 + i * 160
        g.append(f'<g opacity="{kk:.2f}" transform="translate(0 {20 * (1 - kk):.0f})">' + rect(-270, y - 50, 420, 110, '#fff', rx=24, extra='stroke="#cfd8e0" stroke-width="3"')
                 + f'<text x="-245" y="{y - 10}" {FONT} font-size="26" fill="#4a90c0">{n}</text><text x="-245" y="{y + 38}" font-family="Inter" font-size="34" fill="#222">{m}</text></g>')
    if lt > sp - .2:
        kk = ease((lt - sp + .2) / .35)
        y = 120
        g.append(f'<g opacity="{kk:.2f}" transform="translate(0 {30 * (1 - kk):.0f}) scale({lerp(1.15, 1, kk):.2f})">' + rect(-280, y - 60, 560, 220, '#ffe9a8', rx=26, extra='stroke="#c0392b" stroke-width="5"')
                 + f'<text x="-250" y="{y - 14}" {FONT} font-size="28" fill="#c0392b">Неизвестный ⚡</text>'
                 + f'<text x="-250" y="{y + 42}" font-family="Inter" font-weight="700" font-size="38" fill="#222">Завтра суперсилы</text>'
                 + f'<text x="-250" y="{y + 96}" font-family="Inter" font-weight="700" font-size="38" fill="#222">раздадут снова.</text></g>')
    g.append('</g>')
    return cam(''.join(g), 540, lerp(980, 1000, k), lerp(1.0, 1.08, ease(k)))


def s_outro(T, lt):
    g = [rect(0, 0, VW, VH, 'url(#glow)')]
    for i in range(16):
        a = i / 16 * 2 * math.pi + lt * .15
        g.append(f'<path d="M540,960 L{540 + 1600 * math.cos(a):.0f},{960 + 1600 * math.sin(a):.0f} L{540 + 1600 * math.cos(a + .1):.0f},{960 + 1600 * math.sin(a + .1):.0f}Z" fill="#fff" opacity=".45"/>')
    k = ease(lt / .4)
    g.append(f'<image x="390" y="{180 - 60 * (1 - k):.0f}" width="300" height="300" opacity="{k:.2f}" href="data:image/png;base64,{LOGO}"/>')
    for i, ln in enumerate(['КАКУЮ СУПЕРСИЛУ', 'ТЫ БЫ ВЫБРАЛ?']):
        kk = ease((lt - .3 - i * .25) / .3)
        g.append(f'<text x="540" y="{640 + i * 110}" {FONT} font-size="84" fill="{"#fff" if i == 0 else "#ffd633"}" text-anchor="middle" '
                 f'stroke="{INK}" stroke-width="14" paint-order="stroke" opacity="{kk:.2f}">{ln}</text>')
    g.append(sticker('ЧИТАТЬ МЫСЛИ 🧠', 330, 1020, ease((lt - 1.0) / .3), 46, '#e6d4ff', rot=-5))
    g.append(sticker('ОСТАНОВИТЬ ВРЕМЯ ⏸️', 680, 1160, ease((lt - 1.3) / .3), 44, '#bfe0ff', rot=4))
    g.append(sticker('ЛЕТАТЬ 🪶', 330, 1300, ease((lt - 1.6) / .3), 46, '#c8f0d8', rot=-3))
    g.append(sticker('ДЕЛАТЬ ДОМАШКУ 📚', 680, 1440, ease((lt - 1.9) / .3), 44, '#ffd633', rot=5))
    g.append(f'<text x="540" y="1720" {FONT} font-size="48" fill="#fff" text-anchor="middle" stroke="{INK}" stroke-width="10" paint-order="stroke" '
             f'opacity="{ease((lt - 2.2) / .4):.2f}">ПИШИ В КОММЕНТАРИЯХ 👇</text>')
    return ''.join(g)


SCN = {'hook': s_hook, 'vovka': s_vovka, 'katya': s_katya, 'twins': s_twins, 'gosha': s_gosha, 'cm': s_cm, 'me': s_me, 'hw': s_hw,
       'journal': s_journal, 'silence': s_silence, 'can': s_can, 'exceptme': s_exceptme, 'five': s_five, 'boring': s_boring, 'chat': s_chat}
# ---------------------------------------------------------------- субтитры, чипы

def subtitle(T):
    cur = [b for b in BEATS if b['start'] <= T < b['start'] + b['dur'] + .01]
    if not cur or cur[0]['key'] == 'q':
        return ''
    ws = cur[0]['words']
    i = max([j for j, (w, s, e) in enumerate(ws) if s <= T] or [0])
    a = (i // 3) * 3
    ch = ws[a:a + 3]
    tot = sum(len(w) for w, _, _ in ch)
    size = min(84, int(1380 / (tot + len(ch))))
    spans = ' '.join(f'<tspan fill="{"#ffd633" if a + j == i else "#ffffff"}">{w.upper()}</tspan>' for j, (w, _, _) in enumerate(ch))
    return (f'<text x="540" y="1740" {FONT} font-size="{size}" text-anchor="middle" stroke="{INK}" stroke-width="14" paint-order="stroke" '
            f'stroke-linejoin="round" xml:space="preserve">{spans}</text>')


def chip(text):
    w = len(text) * 27 + 60
    return (f'<g transform="translate(60 130)" filter="url(#sh)"><rect x="0" y="-48" width="{w}" height="72" rx="14" fill="#ffd633" stroke="{INK}" stroke-width="5"/>'
            f'<text x="30" y="2" {FONT} font-size="40" fill="{INK}">{text}</text></g>')



CHIPS = {'hook': 'ПОНЕДЕЛЬНИК', 'katya': 'КОНТРОЛЬНАЯ', 'twins': 'ДОМА', 'hw': 'ВЕЧЕР', 'journal': 'УРОК РУССКОГО', 'chat': 'ВЕЧЕР'}


def frame(T):
    b = next((x for x in reversed(BEATS) if T >= x['start']), BEATS[0])
    key, lt = b['key'], T - b['start']; dur = b['dur']; k = min(1, lt / max(.1, dur))
    body = SCN[key](T, lt, k) if key in SCN else s_outro(T, lt)
    if lt < .1 and key != 'hook':
        body += rect(0, 0, VW, VH, '#fff', extra=f'opacity="{.3 * (1 - lt / .1):.2f}"')
    body += rect(0, 0, VW, VH, 'url(#vig)') + (chip(CHIPS[key]) if key in CHIPS else '') + subtitle(T)
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{VW}" height="{VH}" viewBox="0 0 {VW} {VH}">{DEFS}{body}</svg>'

RENDER = r"""
const { chromium } = require('playwright'); const fs = require('fs'), path = require('path');
(async () => { const d = path.resolve(process.argv[2]); const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  for (const f of fs.readdirSync(d).filter(f => f.endsWith('.svg')).sort()) {
    await p.goto('file://' + path.join(d, f)); await p.evaluate(() => document.fonts ? document.fonts.ready.then(() => 1) : 1);
    await p.screenshot({ path: path.join(d, f.replace('.svg', '.jpg')), type: 'jpeg', quality: 90 }); fs.unlinkSync(path.join(d, f)); }
  await b.close(); })();
"""


def sh(c):
    subprocess.run(c, shell=True, check=True)


def render(times, d, procs=3):
    sh(f'rm -rf "{d}" && mkdir -p "{d}"')
    open(os.path.join(OUT, 'render.cjs'), 'w').write(RENDER)
    for p in range(procs):
        os.makedirs(f'{d}/p{p}', exist_ok=True)
    for i, T in enumerate(times):
        open(f'{d}/p{i % procs}/f_{i:05d}.svg', 'w').write(frame(T))
    sh(' & '.join(f'node "{OUT}/render.cjs" "{d}/p{p}"' for p in range(procs)) + ' & wait')
    sh(f'mv {d}/p*/*.jpg "{d}/" && rmdir {d}/p*')


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    if len(sys.argv) > 1 and sys.argv[1] == 'stills':
        ts = [float(x) for x in sys.argv[2].split(',')] if len(sys.argv) > 2 else [b['start'] + b['dur'] * .6 for b in BEATS]
        render(ts, os.path.join(OUT, 'stills')); sys.exit()
    N = math.ceil(TOTAL * FPS)
    render([i / FPS for i in range(N)], os.path.join(OUT, 'frames'))
    sh(f'cd "{HERE}" && python3 audio.py')
    sh(f'ffmpeg -y -v error -framerate {FPS} -i "{OUT}/frames/f_%05d.jpg" -i "{OUT}/audio.wav" -c:v libx264 -preset slow -crf 24 -tune animation '
       f'-pix_fmt yuv420p -af loudnorm=I=-14:TP=-1.5:LRA=11 -ar 44100 -c:a aac -b:a 160k -shortest -movflags +faststart "{OUT}/video.mp4"')
    print('ok →', OUT + '/video.mp4')
