"""Шортс AI Light «Что если бы спать на уроках разрешили по закону» — 2.5D Ремастер (персонажи doska/v25/chars.py).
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


# ---------------------------------------------------------------- приказ (хук и петля)

def decree(t, stamp_t, k_in):
    g = [rect(-600, -600, 2280, 3200, 'url(#glow)')]
    for i in range(14):
        a = i / 14 * 2 * math.pi + t * .2
        g.append(f'<path d="M540,900 L{540 + 1600 * math.cos(a):.0f},{900 + 1600 * math.sin(a):.0f} L{540 + 1600 * math.cos(a + .12):.0f},{900 + 1600 * math.sin(a + .12):.0f}Z" fill="#ffffff" opacity=".35"/>')
    y = lerp(1900, 860, ease(k_in / .4))
    g.append(f'<g transform="translate(540 {y:.0f}) rotate({lerp(-12, -3, ease(k_in / .4)):.1f})" filter="url(#sh)">')
    g.append(rect(-400, -540, 800, 1080, '#fffdf6', rx=10, extra='stroke="#d9cfb4" stroke-width="4"'))
    g.append(f'<text x="0" y="-420" {FONT} font-size="54" fill="{INK}" text-anchor="middle">ПРИКАЗ № 1</text>'
             f'<path d="M-250,-395 H250" stroke="{INK}" stroke-width="4"/>'
             f'<text x="0" y="-340" font-family="Inter" font-weight="600" font-size="30" fill="#555" text-anchor="middle">Министерство отдыха и знаний</text>')
    for i, ln in enumerate(['С понедельника', 'спать на уроках', 'РАЗРЕШЕНО', 'по закону.']):
        big = ln == 'РАЗРЕШЕНО'
        g.append(f'<text x="0" y="{-200 + i * 120}" {HAND if not big else FONT} font-size="{86 if not big else 84}" '
                 f'fill="{"#2f8a4a" if big else "#1d2b4a"}" text-anchor="middle">{ln}</text>')
    g.append(f'<g transform="translate(-200 380)"><path d="M0,0 q60,-50 120,0 q40,30 100,-10" stroke="#1d2b4a" stroke-width="5" fill="none"/>'
             f'<text x="0" y="60" font-family="Inter" font-size="26" fill="#777">подпись</text></g>')
    if t >= stamp_t:
        k = ease((t - stamp_t) / .18)
        g.append(f'<g transform="translate(200 360) rotate(-14) scale({lerp(2.5, 1, k):.2f})" opacity="{k:.2f}">'
                 f'<circle r="120" fill="none" stroke="#c0392b" stroke-width="12"/><circle r="96" fill="none" stroke="#c0392b" stroke-width="5"/>'
                 f'<text y="16" {FONT} font-size="44" fill="#c0392b" text-anchor="middle">ОДОБРЕНО</text></g>')
    g.append('</g>')
    return ''.join(g)


# ---------------------------------------------------------------- урок математики (учитель шепчет)

def math_scene(t, k):
    g = [rect(-600, -600, 2280, 3200, '#f3e6c0'), rect(-600, 1300, 2280, 1400, 'url(#plank)')]
    g.append(rect(60, 300, 960, 620, '#6b4628', rx=8) + rect(78, 318, 924, 584, 'url(#board)'))
    for i, ln in enumerate(['x + 2 = 4', 'x = ?', '2² = 4']):
        g.append(f'<text x="{140 + i * 40}" y="{430 + i * 150}" {HAND} font-size="110" fill="#f2f2ea" filter="url(#chalk)">{ln}</text>')
    tch = person(700, 1560, 1.25, mood='oh', talk=talk(t) * .55, look=(-5, 1), glasses=True, hair='#6a6a6a', style='neat', top='#8a6a4a',
                 collar='suit', skin='#e8c0a0', arms=((20, 30), (150, 40)), blink=blinking(t))[0]
    g.append(tch)
    g.append(f'<g transform="translate(380 1010)" filter="url(#sh)"><path d="M-200,-90 H200 Q230,-90 230,-60 V40 Q230,70 200,70 H40 L80,130 L-20,70 H-200 '
             f'Q-230,70 -230,40 V-60 Q-230,-90 -200,-90Z" fill="#fff" stroke="{INK}" stroke-width="5"/>'
             f'<text x="0" y="-10" font-family="Inter" font-style="italic" font-size="40" fill="#777" text-anchor="middle">тссс… икс</text>'
             f'<text x="0" y="40" font-family="Inter" font-style="italic" font-size="34" fill="#999" text-anchor="middle">равно двум…</text></g>')
    for j, (x, i) in enumerate([(200, 1), (870, 3)]):  # спящие затылки на переднем плане
        g.append(person(x, 2500, 1.7, view='back', legs=False, head_dy=50, head_tilt=12 if j else -12, **{**dict(skin='#eab894'), **KIDS[i]})[0])
    g.append(zzz(330, 1500, t, 2) + zzz(760, 1480, t, 2, .5))
    return cam(''.join(g), 540, lerp(1000, 960, k), lerp(1.0, 1.08, k))


# ---------------------------------------------------------------- физкультура

def gym(t, k):
    g = [rect(-600, -600, 2280, 3200, '#dbe8f0')]
    g.append(rect(-600, -600, 2280, 1580, '#e8eef2') + rect(-600, 760, 2280, 220, '#7ab0d8'))
    for i in range(10):  # шведская стенка
        g.append(rect(80 + i * 14, 320, 6, 640, '#c08a50') if False else '')
    g.append(''.join(rect(60, 300 + j * 60, 240, 10, '#c08a50') for j in range(11)) + rect(60, 300, 14, 660, '#a8763e') + rect(286, 300, 14, 660, '#a8763e'))
    g.append(rect(760, 260, 220, 150, '#fff', extra='stroke="#c0392b" stroke-width="8"') + '<circle cx="870" cy="440" r="48" fill="none" stroke="#e67e22" stroke-width="8"/>'
             + '<path d="M830,440 l12,90 M870,440 l0,92 M910,440 l-12,90" stroke="#fff" stroke-width="3"/>')
    g.append(poly([(-600, 2600), (1680, 2600), (1680, 980), (-600, 980)], 'url(#gymf)'))
    g.append('<ellipse cx="540" cy="1500" rx="420" ry="120" fill="none" stroke="#fff" stroke-width="8"/>')
    for i, (x, y) in enumerate([(220, 1330), (820, 1360), (300, 1640), (760, 1690)]):  # маты со спящими
        g.append(f'<g transform="translate({x} {y})">' + rect(-200, -40, 400, 90, '#3f7fc0', rx=14) + rect(-200, -40, 400, 20, '#5a9ad8', rx=10) + '</g>')
        p = person(0, 0, .55, legs=True, mood='calm', blink=True, arms=((10, 0), (10, 0)), **{'skin': '#eab894', **KIDS[i + 1]})[0]
        g.append(f'<g transform="translate({x - 150 + 300 * 0} {y - 10}) rotate(-90)">{p}</g>' if False else
                 f'<g transform="translate({x + 150} {y - 6}) rotate(-90)">{p}</g>')
        g.append(zzz(x + 120, y - 60, t, 1.1, i * .3))
    coach = person(540, 1340, 1.0, mood='smile', look=(0, 2), top='#c0392b', pants='#2c3e50', hair='#2a1a10', style='neat',
                   arms=((20, 20), (70, 70)), blink=blinking(t), stubble=True)[0]
    g.append(coach)
    g.append(f'<g transform="translate(655 925)">' + rect(-55, -40, 110, 80, '#2c2c2c', rx=14) + '<circle cx="-22" cy="0" r="22" fill="#555"/><circle cx="26" cy="0" r="14" fill="#555"/></g>')
    g.append('<path d="M500,1000 q40,60 80,0" stroke="#888" stroke-width="4" fill="none"/>'
             '<g transform="translate(560 1080)"><rect x="-14" y="-8" width="28" height="16" rx="5" fill="#bbb"/>'
             '<path d="M-40,-40 L40,40 M40,-40 L-40,40" stroke="#c0392b" stroke-width="7" opacity=".85"/></g>')
    for i in range(4):
        ph = (t * .5 + i / 4) % 1
        g.append(f'<text x="{700 + 60 * math.sin(ph * 6 + i) :.0f}" y="{880 - ph * 300:.0f}" font-size="{50 + i * 8}" fill="#9a6ad0" opacity="{math.sin(ph * math.pi):.2f}" '
                 f'font-family="DejaVu Sans">{"♪♫"[i % 2]}</text>')
    return cam(''.join(g), 540, 1100, lerp(1.0, 1.1, k))


# ---------------------------------------------------------------- химия: ромашковый чай

def chem(t, k):
    g = [rect(-600, -600, 2280, 3200, '#eaf4ec'), rect(-600, -600, 2280, 1400, '#f4fbf4')]
    g.append(''.join(rect(80 + i * 190, 360, 150, 22, '#c9d8cc') for i in range(5)))
    for i, c in enumerate(['#4ab08a', '#e07aa0', '#4a90c0', '#ffd633', '#9a6ad0']):
        g.append(f'<path d="M{110 + i * 190},360 l20,-90 h40 l20,90z" fill="{c}" opacity=".75" stroke="{INK}" stroke-width="4"/>')
    g.append(rect(640, 480, 330, 240, '#fff', extra='stroke="#2f8a4a" stroke-width="6"')
             + f'<text x="805" y="560" {FONT} font-size="34" fill="#2f8a4a" text-anchor="middle">ТАБЛИЦА</text>'
             + ''.join(rect(670 + (i % 6) * 46, 580 + (i // 6) * 40, 40, 34, ['#ffd633', '#a8cf8a', '#4ab08a'][i % 3]) for i in range(18)))
    tch = person(230, 1500, 1.15, mood='smile', look=(4, 3), hair='#8a4a2a', style='boy', top='#f6f6f2', collar='suit', skin='#f0c8a4',
                 arms=((30, 40), (95, 40)), blink=blinking(t), glasses=True)[0]
    g.append(tch)
    g.append(rect(-600, 1180, 2280, 60, '#2f4a3a') + rect(-600, 1240, 2280, 1400, '#5b7a66'))
    # чайник и кружки
    pour = .5 + .5 * math.sin(t * 2)
    g.append(f'<g transform="translate(600 1000) rotate({-20 - 15 * pour:.1f})" filter="url(#ol)"><ellipse cx="0" cy="0" rx="90" ry="70" fill="#ffffff"/>'
             f'<path d="M80,-10 L170,-50 L175,-35 L90,15Z" fill="#fff"/><path d="M-80,-30 q-60,30 0,60" stroke="#fff" stroke-width="16" fill="none"/>'
             f'<circle cx="0" cy="0" r="22" fill="#ffd633"/>' + ''.join(f'<ellipse cx="{22 * math.cos(a):.0f}" cy="{22 * math.sin(a):.0f}" rx="14" ry="7" '
                                                                       f'transform="rotate({a * 57.3:.0f} {22 * math.cos(a):.0f} {22 * math.sin(a):.0f})" fill="#fff" stroke="#ddd" stroke-width="2"/>' for a in [i * .785 for i in range(8)]) + '</g>')
    g.append(f'<path d="M760,980 Q780,1060 780,1120" stroke="#e0b040" stroke-width="10" fill="none" opacity="{.8 * pour:.2f}"/>')
    for i, x in enumerate([780, 920, 440, 120]):
        g.append(rect(x - 45, 1110, 90, 80, '#fff', rx=10, extra='stroke="#2f8a4a" stroke-width="5"') + f'<rect x="{x - 37}" y="1125" width="74" height="20" fill="#e8c060"/>')
        for j in range(2):
            ph = (t * .7 + i * .3 + j * .5) % 1
            g.append(f'<path d="M{x - 10 + j * 20},{1100 - ph * 120:.0f} q15,-20 0,-40" stroke="#fff" stroke-width="6" fill="none" opacity="{math.sin(ph * math.pi) * .8:.2f}"/>')
    for i, (x, y) in enumerate([(960, 1150), (930, 1120), (990, 1110)]):
        g.append(f'<path d="M{x},{y} v80" stroke="#4a8a3a" stroke-width="5"/><circle cx="{x}" cy="{y}" r="22" fill="#fff" stroke="#ddd" stroke-width="2"/><circle cx="{x}" cy="{y}" r="9" fill="#ffd633"/>')
    return cam(''.join(g), 540, lerp(1050, 1000, k), lerp(1.05, 1.15, k))


# ---------------------------------------------------------------- Вовка бежит в школу

def school_out(t, k):
    g = [rect(-600, -600, 2280, 3200, 'url(#dawn)'), '<circle cx="860" cy="330" r="230" fill="url(#sun)"/><circle cx="860" cy="330" r="80" fill="#fff3b0"/>']
    g.append(rect(60, 560, 960, 760, '#e8a080') + rect(40, 520, 1000, 60, '#b0624a'))
    for r in range(3):
        for c in range(5):
            x, y = 110 + c * 185, 620 + r * 190
            if r == 2 and c == 2:
                continue
            g.append(rect(x, y, 120, 140, '#bfe6ff', extra='stroke="#fff" stroke-width="10"') + rect(x + 55, y, 10, 140, '#fff'))
    g.append(rect(430, 1000, 220, 320, '#7a4e2e') + rect(445, 1015, 90, 290, '#8a5d3b') + rect(545, 1015, 90, 290, '#8a5d3b')
             + rect(390, 960, 300, 50, '#2f8a4a', rx=8) + f'<text x="540" y="998" {FONT} font-size="36" fill="#fff" text-anchor="middle">ШКОЛА</text>')
    g.append(f'<circle cx="540" cy="760" r="60" fill="#fff" stroke="#3a3a3a" stroke-width="7"/><path d="M540,760 L540,710 M540,760 L515,775" stroke="#222" stroke-width="6" stroke-linecap="round"/>')
    g.append(rect(-600, 1320, 2280, 1300, '#9ccf7a') + poly([(420, 1320), (660, 1320), (900, 2600), (180, 2600)], '#d9c9a0'))
    for x in (-60, 1000):
        g.append(rect(x - 20, 1000, 40, 340, '#7a5230') + f'<circle cx="{x}" cy="960" r="140" fill="#5aa860"/><circle cx="{x + 60}" cy="900" r="90" fill="#6cbc70"/>')
    run = t * 9
    vx, vy, vs = lerp(700, 560, k), lerp(1900, 1520, k), lerp(1.2, .7, k)
    v = person(vx, vy, vs, mood='smile', look=(0, -2), arms=((35 * math.sin(run), 20), (-35 * math.sin(run) + 60, 70)), **VOVKA)[0]
    g.append(v)
    g.append(f'<g transform="translate({vx + 95 * vs:.0f} {vy - 330 * vs:.0f}) scale({vs:.2f})"><rect x="-70" y="-40" width="140" height="80" rx="36" fill="#fff" stroke="#9ab" stroke-width="5"/></g>')
    for i in range(3):
        g.append(f'<path d="M{vx - 200 * vs - i * 40:.0f},{vy - 300 * vs + i * 70:.0f} h-80" stroke="#fff" stroke-width="8" stroke-linecap="round" opacity=".7"/>')
    return cam(''.join(g), 540, 1100, lerp(1.0, 1.06, k))


# ---------------------------------------------------------------- дневник

SUBJ = ['Математика', 'Физкультура', 'Химия', 'Русский язык', 'Литература']


def diary(t, k):
    g = [rect(-600, -600, 2280, 3200, '#a8cf8a'), '<circle cx="540" cy="900" r="900" fill="url(#glow)" opacity=".8"/>']
    g.append(f'<g transform="translate(540 960) rotate(-3)" filter="url(#sh)">' + rect(-440, -620, 880, 1240, '#fffdf6', rx=10, extra='stroke="#c9d8cc" stroke-width="4"'))
    g.append(f'<text x="0" y="-520" {FONT} font-size="60" fill="{INK}" text-anchor="middle">ДНЕВНИК</text>')
    for i in range(7):
        g.append(f'<line x1="-400" y1="{-420 + i * 150}" x2="400" y2="{-420 + i * 150}" stroke="#a9c4e0" stroke-width="3"/>')
    g.append('<line x1="150" y1="-440" x2="150" y2="500" stroke="#e8a0a0" stroke-width="4"/>')
    ws = B['grades']['words']
    for i, s in enumerate(SUBJ):
        y = -320 + i * 150
        g.append(f'<text x="-380" y="{y}" {HAND} font-size="70" fill="#1d2b4a">{s}</text>')
        g.append(f'<text x="210" y="{y}" {HAND} font-size="90" fill="#7a8a9a">3</text>')
        st = ws[min(len(ws) - 1, 1 + i)][1]
        if t >= st:
            kk = ease((t - st) / .2)
            g.append(f'<g transform="translate(320 {y - 30}) scale({lerp(2.2, 1, kk):.2f}) rotate(-8)" opacity="{kk:.2f}">'
                     f'<text x="0" y="30" {HAND} font-size="120" fill="#c0392b" text-anchor="middle">5</text></g>')
            g.append(f'<path d="M190,{y - 28} l60,0" stroke="#c0392b" stroke-width="6" opacity="{kk:.2f}"/>')
    g.append('</g>')
    g.append(sticker('+2 БАЛЛА ВСЕМ!', 540, 1660, ease((t - ws[-1][1]) / .3), 58, '#ffd633'))
    return cam(''.join(g), 540, 960, lerp(1.0, 1.05, k))


# ---------------------------------------------------------------- учёный и мозг

def science(t, lt, dur):
    k = lt / dur
    split = B['science']['words'][2][1] - B['science']['start']  # «во сне»
    g = [rect(-600, -600, 2280, 3200, '#eef6ff'), rect(-600, 1300, 2280, 1400, '#c9d8e8')]
    g.append(rect(80, 260, 920, 700, '#fff', rx=16, extra='stroke="#4a90c0" stroke-width="8"'))
    # мозг
    bk = ease((lt - split) / .6)
    br = ('<path d="M-150,40 C-190,-60 -110,-150 -20,-130 C40,-180 150,-140 160,-60 C220,-20 190,90 120,100 C80,150 -60,150 -100,110 C-160,110 -180,80 -150,40Z" '
          'fill="#f6b8c4" stroke="#c0607a" stroke-width="8"/>'
          '<path d="M-100,-60 q40,30 0,70 M-20,-110 q30,50 -10,90 q40,20 30,60 M70,-100 q-20,50 30,80 M120,-30 q-40,30 0,70" stroke="#c0607a" stroke-width="7" fill="none"/>')
    g.append(f'<g transform="translate(540 610) scale({lerp(1.2, 1.5, bk):.2f})">{br}</g>')
    # книги и звёзды летят в мозг
    if lt < split:
        g.append(f'<text x="200" y="360" {FONT} font-size="46" fill="#4a90c0">ДЕНЬ: учишь ☀️</text>')
        for i in range(3):
            ph = ((lt * .8 + i / 3) % 1)
            g.append(rect(lerp(150, 470, ph), lerp(820, 640, ph), 70, 50, ['#c0392b', '#2f6fb0', '#4ab08a'][i], rx=5, extra=f'opacity="{1 - ph:.2f}"'))
    else:
        g.append(rect(80, 260, 920, 700, '#1d2a5a', rx=16, extra=f'opacity="{bk * .9:.2f}"'))
        g.append(f'<g transform="translate(540 610) scale({lerp(1.2, 1.5, bk):.2f})" opacity="{bk:.2f}">{br}</g>')
        g.append(f'<text x="540" y="350" {FONT} font-size="46" fill="#ffd633" text-anchor="middle" opacity="{bk:.2f}">НОЧЬ: мозг сохраняет 🌙</text>')
        for i in range(8):
            ph = ((lt * .5 + i / 8) % 1)
            a = i * .8
            x, y = 540 + 420 * math.cos(a) * (1 - ph), 610 + 280 * math.sin(a) * (1 - ph)
            g.append(f'<text x="{x:.0f}" y="{y:.0f}" font-size="44" fill="#ffd633" opacity="{bk * math.sin(ph * math.pi):.2f}" font-family="DejaVu Sans">★</text>')
        sk = ease((lt - split - 1.4) / .4)
        g.append(f'<g opacity="{sk:.2f}"><rect x="640" y="820" width="300" height="100" rx="14" fill="#4ab08a" stroke="#fff" stroke-width="5"/>'
                 f'<text x="790" y="885" {FONT} font-size="40" fill="#fff" text-anchor="middle">ПАМЯТЬ ✓</text></g>')
    sc = person(230, 1720, 1.0, mood='smile' if lt > 1 else 'calm', talk=talk(lt) * .5 if lt < split else 0, look=(5, -2), glasses=True,
                hair='#d8d8d8', style='neat', top='#ffffff', collar='suit', skin='#eab894', arms=((20, 30), (150, 30)), blink=blinking(lt))[0]
    g.append(sc)
    return cam(''.join(g), 540, lerp(1050, 900, ease(k)), lerp(1.0, 1.25, ease(k)))


# ---------------------------------------------------------------- взрослый герой просыпается / сын

def woke(t, lt, k):
    g = [class_front(t, sleep=1, cob=1, dusk=.25, hero_mode='none', cal='2041')]
    up = ease((lt - .2) / .7)
    hx, hy, hs = 540, 1700, 1.12
    g.append(f'<g transform="translate({hx} {hy - 60}) scale({hs})"><rect x="-120" y="-44" width="240" height="88" rx="40" fill="#e8e0d0" stroke="#9ab" stroke-width="5"/></g>')
    g.append(person(hx, hy + 300 * hs, hs * 1.08, legs=False, mood='oh' if up > .5 else 'calm', blink=up < .3, look=(0, -1),
                    head_dy=lerp(60, 0, up), head_tilt=lerp(-14, 0, up), arms=((44, 110), (44, 110)), **ADULT)[0])
    g.append(desk(hx, hy, hs, book=0))
    g.append(f'<g stroke="#fff" stroke-width="3" fill="none" opacity=".9"><path d="M{hx - 224},{hy - 44} l70,-120 M{hx - 224},{hy - 44} l130,-50 M{hx - 180},{hy - 120} q40,25 60,60 '
             f'M{hx + 224},{hy - 44} l-70,-120 M{hx + 224},{hy - 44} l-130,-50"/></g>')
    for i in range(10):
        ph = (lt * .3 + i / 10) % 1
        g.append(f'<circle cx="{hx - 300 + i * 60}" cy="{hy - 400 - ph * 200:.0f}" r="4" fill="#fff" opacity="{math.sin(ph * math.pi) * .7:.2f}"/>')
    return cam(''.join(g), 540, lerp(1300, 1250, k), lerp(1.35, 1.5, ease(k))) + sticker('ПРОШЛО 15 ЛЕТ', 540, 330, ease((lt - 1.0) / .3), 60, '#ffd633', rot=3)


def home(t, lt, k, close=False):
    g = [rect(-600, -600, 2280, 3200, '#f6ead0'), rect(-600, 1300, 2280, 1400, 'url(#plank)')]
    g.append(rect(120, 320, 320, 420, 'url(#sky)', extra='stroke="#fff" stroke-width="16"') + rect(272, 320, 16, 420, '#fff'))
    g.append(rect(600, 380, 260, 180, '#fff', extra='stroke="#c9a24a" stroke-width="10"') + '<circle cx="700" cy="460" r="40" fill="#ffd633"/>'
             + '<path d="M620,540 l80,-60 l60,40 l60,-50 l30,70z" fill="#4ab08a"/>')
    g.append(rect(-100, 1150, 760, 360, '#6b8aaa', rx=40))
    g.append(person(260, 1720, 1.05, legs=False, mood='oh', look=(6, -2), blink=blinking(t), arms=((30, 40), (30, 40)), **ADULT)[0])
    g.append(rect(-120, 1480, 800, 220, '#5b7a9a', rx=30) + rect(-120, 1680, 800, 60, '#3a4a5a'))
    sp = person(760, 1720, .86, mood='smile', look=(-6, 0), talk=talk(t) * .9 if (close or lt > .9) else 0, blink=blinking(t, 1),
                arms=((10, 4), (10, 4)), **SON)[0]
    g.append(f'<g>' + rect(660, 1300, 60, 170, '#c0392b', rx=20) + '</g>' + sp)  # рюкзак
    if close:
        return cam(''.join(g), 760, 1300, lerp(2.5, 2.7, k))
    return cam(''.join(g), 520, 1360, lerp(1.45, 1.55, k))


# ---------------------------------------------------------------- финал

def outro(t, lt):
    g = [rect(0, 0, VW, VH, 'url(#glow)')]
    for i in range(16):
        a = i / 16 * 2 * math.pi + lt * .15
        g.append(f'<path d="M540,960 L{540 + 1600 * math.cos(a):.0f},{960 + 1600 * math.sin(a):.0f} L{540 + 1600 * math.cos(a + .1):.0f},{960 + 1600 * math.sin(a + .1):.0f}Z" fill="#fff" opacity=".45"/>')
    k = ease(lt / .4)
    g.append(f'<image x="390" y="{220 - 60 * (1 - k):.0f}" width="300" height="300" opacity="{k:.2f}" href="data:image/png;base64,{LOGO}"/>')
    for i, ln in enumerate(['А ТЫ БЫ ПОШЁЛ', 'В ТАКУЮ ШКОЛУ?']):
        kk = ease((lt - .3 - i * .25) / .3)
        g.append(f'<text x="540" y="{690 + i * 110}" {FONT} font-size="88" fill="{"#fff" if i == 0 else "#ffd633"}" text-anchor="middle" '
                 f'stroke="{INK}" stroke-width="14" paint-order="stroke" opacity="{kk:.2f}">{ln}</text>')
    g.append(sticker('ДА, ВЫСПЛЮСЬ 😴', 320, 1130, ease((lt - 1.4) / .3), 50, '#a8e08a', rot=-5))
    g.append(sticker('НЕТ, ХОЧУ УЧИТЬСЯ 📚', 680, 1290, ease((lt - 1.8) / .3), 46, '#ffd633', rot=4))
    sl = person(540, 2050, 1.25, legs=False, mood='smile', blink=True, head_tilt=-10, head_dy=20, arms=((30, 60), (30, 60)), **HERO)[0]
    g.append(f'<g transform="translate(0 {60 * (1 - ease((lt - .6) / .5)):.0f})">{sl}</g>' + zzz(760, 1500, lt, 1.6))
    g.append(f'<text x="540" y="1860" {FONT} font-size="48" fill="#fff" text-anchor="middle" stroke="{INK}" stroke-width="10" paint-order="stroke" '
             f'opacity="{ease((lt - 2.4) / .4):.2f}">ПИШИ В КОММЕНТАРИЯХ 👇</text>')
    return ''.join(g)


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
    size = min(84, int(1560 / (tot + len(ch))))
    spans = ' '.join(f'<tspan fill="{"#ffd633" if a + j == i else "#ffffff"}">{w.upper()}</tspan>' for j, (w, _, _) in enumerate(ch))
    return (f'<text x="540" y="1740" {FONT} font-size="{size}" text-anchor="middle" stroke="{INK}" stroke-width="14" paint-order="stroke" '
            f'stroke-linejoin="round" xml:space="preserve">{spans}</text>')


def chip(text):
    w = len(text) * 27 + 60
    return (f'<g transform="translate(60 130)" filter="url(#sh)"><rect x="0" y="-48" width="{w}" height="72" rx="14" fill="#ffd633" stroke="{INK}" stroke-width="5"/>'
            f'<text x="30" y="2" {FONT} font-size="40" fill="{INK}">{text}</text></g>')


CHIPS = {'joke': 'ПОНЕДЕЛЬНИК', 'pillows': 'УРОК 1', 'math': 'МАТЕМАТИКА', 'pe': 'ФИЗРА', 'chem': 'ХИМИЯ', 'vovka': '07:30',
         'grades': 'ЧЕРЕЗ МЕСЯЦ', 'science': 'НАУКА', 'son': '2041 ГОД'}


def frame(T):
    b = next((x for x in reversed(BEATS) if T >= x['start']), BEATS[0])
    key, lt = b['key'], T - b['start']; dur = b['dur']; k = min(1, lt / max(.1, dur))
    if key == 'law':
        body = cam(decree(T, B['law']['words'][5][1], lt), 540, 960, lerp(1.0, 1.06, k))
    elif key == 'joke':
        body = cam(class_front(T, mood='smile', laugh=True), 540, 1150, lerp(1.0, 1.06, k))
    elif key == 'pillows':
        body = cam(class_front(T, pillows=ease(k * 1.3), books=1 - ease(k * 2), mood='smile'), 540, lerp(1150, 1250, k), lerp(1.0, 1.12, k))
    elif key == 'math':
        body = math_scene(T, k)
    elif key == 'pe':
        body = gym(T, k)
    elif key == 'chem':
        body = chem(T, k)
    elif key == 'vovka':
        body = school_out(T, k)
    elif key == 'grades':
        body = diary(T, k)
    elif key == 'science':
        body = science(T, lt, dur)
    elif key == 'problem':
        body = cam(class_front(T, sleep=1, clock=lt * 3, dusk=.1 * k), 540, 1150, lerp(1.0, 1.15, k), rot=2 * math.sin(lt * 3) * k)
        body += sticker('НО…', 540, 420, ease(lt / .3), 90, '#ffffff', rot=-6)
    elif key == 'slept':
        yr = 2026 + int(min(15, lt / dur * 18))
        body = cam(class_front(T, sleep=1, clock=lt * 8, banner=max(0, 1 - lt / dur * 1.6) if lt > .4 else ease(lt / .4), cob=ease((k - .3) / .6),
                               dusk=.15 * k, cal=str(yr)), 540, 1050, lerp(1.0, .95, k))
    elif key == 'woke':
        body = woke(T, lt, k)
    elif key == 'son':
        body = home(T, lt, k)
    elif key == 'quote':
        split = B['quote']['words'][1][1] - b['start']
        if lt < split + 1.2:
            body = home(T, lt + 2, lt / (split + 1.2), close=True)
        else:
            body = cam(decree(T, B['quote']['words'][6][1], lt - split - 1.2), 540, 960, lerp(1.0, 1.06, k))
    else:
        body = outro(T, lt)
    if lt < .1 and key != 'law':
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
