"""Шортс «Скрытое послание: список покупок» (2.5D Ремастер). Первые буквы списка = «ОН В ДОМЕ» (в кадре не подсвечиваем —
зритель замечает сам). Персонажи — ../../doska/v25/chars.py. Запуск из этой папки:
  python3 build.py           — тайминг, кадры (3 потока), звук, сборка → out/video.mp4
  python3 build.py stills    — пробные кадры по одному на фразу → out/stills
"""
import base64, json, math, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
V25 = os.path.abspath(os.path.join(HERE, '..', '..', 'doska', 'v25'))
sys.path.insert(0, V25)
from chars import person, shade

ART = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
OUT = os.path.join(HERE, 'out')
VW, VH, FPS = 1080, 1920, 30
subprocess.run('python3 align.py > /dev/null', shell=True, check=True, cwd=HERE)
tl = json.load(open(os.path.join(HERE, 'timeline.json')))
BEATS = tl['beats']; B = {b['key']: b for b in BEATS}; TOTAL = tl['total']
FONT = 'font-family="Montserrat, Inter, Arial, sans-serif" font-weight="900"'
HAND = 'font-family="Caveat" font-weight="700"'
LOGO = base64.b64encode(open(os.path.join(ART, 'blind', 'logo_white.png'), 'rb').read()).decode()
F = {n: base64.b64encode(open(os.path.join(V25, 'fonts', f'caveat-{n}-700-normal.woff2'), 'rb').read()).decode() for n in ('cyrillic', 'latin')}
DEFS = ('<defs><style>' + ''.join(f'@font-face{{font-family:Caveat;font-weight:700;src:url(data:font/woff2;base64,{F[n]}) format("woff2");'
                                   f'unicode-range:{r}}}' for n, r in (('cyrillic', 'U+0400-045F,U+2116'), ('latin', 'U+0000-00FF,U+2013-201E,U+2026'))) + '</style>'
        '<filter id="ol" x="-10%" y="-10%" width="120%" height="120%"><feMorphology in="SourceAlpha" operator="dilate" radius="3" result="d"/>'
        '<feFlood flood-color="#141218"/><feComposite in2="d" operator="in" result="o"/><feMerge><feMergeNode in="o"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
        '<filter id="sh" x="-20%" y="-20%" width="140%" height="140%"><feDropShadow dx="0" dy="14" stdDeviation="16" flood-opacity=".45"/></filter>'
        '<filter id="blur"><feGaussianBlur stdDeviation="8"/></filter>'
        '<radialGradient id="vig" cx=".5" cy=".5" r=".72"><stop offset=".55" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".85"/></radialGradient>'
        '<radialGradient id="lamp" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#ffd98a" stop-opacity=".7"/><stop offset="1" stop-color="#ffb347" stop-opacity="0"/></radialGradient>'
        '<radialGradient id="moon" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#9ec4ff" stop-opacity=".45"/><stop offset="1" stop-color="#9ec4ff" stop-opacity="0"/></radialGradient>'
        '<linearGradient id="fridge" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#e9eef0"/><stop offset=".7" stop-color="#ffffff"/><stop offset="1" stop-color="#cfd6da"/></linearGradient>'
        '<linearGradient id="dusk" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3a3f7a"/><stop offset=".6" stop-color="#d9826a"/><stop offset="1" stop-color="#f2b880"/></linearGradient>'
        '<linearGradient id="night" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0d1630"/><stop offset="1" stop-color="#26355e"/></linearGradient>'
        '<linearGradient id="fluo" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f4f7f2"/><stop offset="1" stop-color="#dfe6dc"/></linearGradient>'
        '<pattern id="tiles" width="90" height="90" patternUnits="userSpaceOnUse"><rect width="90" height="90" fill="#e8e0cc"/>'
        '<path d="M0,89 H90 M89,0 V90" stroke="#cfc4aa" stroke-width="4"/><rect x="8" y="8" width="30" height="6" fill="#fff" opacity=".5"/></pattern>'
        '<pattern id="lino" width="80" height="80" patternUnits="userSpaceOnUse"><rect width="80" height="80" fill="#a97f56"/><rect width="40" height="40" fill="#b88d62"/><rect x="40" y="40" width="40" height="40" fill="#b88d62"/></pattern>'
        '<pattern id="plank" width="120" height="40" patternUnits="userSpaceOnUse"><rect width="120" height="40" fill="#8a5d3b"/>'
        '<path d="M0,39 H120 M60,0 V20" stroke="#6e4629" stroke-width="3"/></pattern></defs>')


def ease(x):
    x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)


def lerp(a, b, k):
    return a + (b - a) * k


def rect(x, y, w, h, fill, rx=0, extra=''):
    return f'<rect x="{x:.0f}" y="{y:.0f}" width="{w:.0f}" height="{h:.0f}" rx="{rx}" fill="{fill}" {extra}/>'


def poly(pts, fill, extra=''):
    return f'<polygon points="{" ".join(f"{x:.0f},{y:.0f}" for x, y in pts)}" fill="{fill}" {extra}/>'


def cam(body, cx, cy, z, dx=0, dy=0, rot=0):
    return f'<g transform="translate({540 + dx:.1f} {960 + dy:.1f}) rotate({rot:.2f}) scale({z:.4f}) translate({-cx:.1f} {-cy:.1f})">{body}</g>'


def blink(t, ph=0):
    return ((t + ph) % 3.7) < .12


def talk(t):
    return abs(math.sin(t * 13)) * .8


HERO = dict(skin='#eab894', hair='#5a3420', style='boy', top='#3d6a50')
MOM = dict(skin='#f0c8a4', hair='#6a3a20', style='long', top='#8a4a6a', collar='suit')
CASH = dict(skin='#e8bd98', hair='#b8743a', style='long', top='#c0392b', glasses=True)


def hero(x, y, s, t, mood='calm', look=(0, 0), **kw):
    return person(x, y, s, mood=mood, look=look, blink=blink(t) and mood != 'scared', **{**HERO, **kw})[0]


# ---------------------------------------------------------------- записка (первые буквы = ОН В ДОМЕ)
ITEMS = ['Огурцы', 'Нитки', 'Вафли', 'Дрожжи', 'Овсянку', 'Молоко', 'Ежевику']
IKEYS = ['o1', 'o2', 'o3', 'o4', 'o5', 'o6', 'o7']


def write_k(T, key, dur=.45):
    return ease((T - B[key]['start']) / dur)


def handline(x, y, text, size, k, col='#1d2b4a', idn=''):
    if k <= 0:
        return ''
    w = len(text) * size * .52 + 20
    cid = f'c{idn}{int(y)}'
    return (f'<clipPath id="{cid}"><rect x="{x - 10}" y="{y - size}" width="{w * k:.0f}" height="{size * 1.5:.0f}"/></clipPath>'
            f'<text x="{x}" y="{y}" {HAND} font-size="{size}" fill="{col}" clip-path="url(#{cid})">{text}</text>')


def note_paper(T, full=False, scale=1.0):
    """Лист в клетку/линейку с рукописным списком. Координаты листа: 0..600 x 0..860."""
    g = [rect(0, 0, 600, 860, '#fbf8ee', rx=6, extra='filter="url(#sh)"')]
    for i in range(11):
        g.append(f'<line x1="0" y1="{120 + i * 72}" x2="600" y2="{120 + i * 72}" stroke="#b8cfe6" stroke-width="2.5"/>')
    g.append('<line x1="70" y1="0" x2="70" y2="860" stroke="#e8a0a0" stroke-width="3"/>')
    kh = 1 if full else write_k(T, 'son', .9)
    g.append(handline(80, 104, 'Сынок, купи, пожалуйста:', 54, kh))
    for i, it in enumerate(ITEMS):
        k = 1 if full else write_k(T, IKEYS[i], .4)
        g.append(handline(110, 186 + i * 72, it + '.', 68, k, idn=str(i)))
    k = 1 if full else write_k(T, 'nodelay', .7)
    g.append(handline(80, 186 + 7 * 72 + 16, 'И не задерживайся!', 58, k))
    # магнит
    g.append('<circle cx="300" cy="10" r="34" fill="#e04a3a" filter="url(#sh)"/><circle cx="290" cy="0" r="10" fill="#fff" opacity=".5"/>')
    return f'<g transform="scale({scale})">{"".join(g)}</g>'


def new_paper(T, k1, k2):
    g = [rect(0, 0, 600, 520, '#fbf8ee', rx=6, extra='filter="url(#sh)"')]
    for i in range(7):
        g.append(f'<line x1="0" y1="{110 + i * 64}" x2="600" y2="{110 + i * 64}" stroke="#b8cfe6" stroke-width="2.5"/>')
    g.append('<line x1="70" y1="0" x2="70" y2="520" stroke="#e8a0a0" stroke-width="3"/>')
    g.append(handline(110, 200, 'Спасибо.', 96, k1, idn='n1'))
    g.append(handline(150, 360, 'Заходи.', 110, k2, col='#5a1010', idn='n2'))
    g.append('<circle cx="300" cy="10" r="34" fill="#3a6ad0" filter="url(#sh)"/><circle cx="290" cy="0" r="10" fill="#fff" opacity=".5"/>')
    return ''.join(g)


def fridge_surface(dark=0.0):
    g = [rect(-600, -600, 2280, 3200, 'url(#fridge)')]
    g.append('<path d="M-600,1500 H1680" stroke="#c4ccd0" stroke-width="6"/>')
    for i, (x, y, c) in enumerate([(130, 300, '#f2c230'), (930, 420, '#3fa05a'), (180, 1600, '#3a7ad0'), (900, 1500, '#e07a2a')]):
        g.append(f'<circle cx="{x}" cy="{y}" r="44" fill="{c}" filter="url(#sh)"/><circle cx="{x - 12}" cy="{y - 14}" r="12" fill="#fff" opacity=".45"/>')
    g.append(f'<g transform="translate(860 1250) rotate(8)">{rect(0, 0, 150, 200, "#fff", extra="filter=\"url(#sh)\"")}'
             f'<rect x="12" y="12" width="126" height="130" fill="#9ac0e0"/><circle cx="75" cy="70" r="30" fill="#f0c8a4"/><path d="M40,142 Q75,90 110,142Z" fill="#8a4a6a"/></g>')
    if dark:
        g.append(rect(-600, -600, 2280, 3200, '#0a1020', extra=f'opacity="{dark:.2f}"'))
    return ''.join(g)


def note_close(T, k, full=False, dark=0.0, rot=-3):
    g = [fridge_surface(dark * .6)]
    g.append(f'<g transform="translate(240 {lerp(560, 520, ease(k)):.0f}) rotate({rot})">{note_paper(T, full)}</g>')
    if dark:
        g.append(rect(-600, -600, 2280, 3200, '#0a1020', extra=f'opacity="{dark * .5:.2f}"'))
    return ''.join(g)


# ---------------------------------------------------------------- кухня (перспектива, точка схода ~ (540, 900))
def kitchen(T, dark=0.0, note='list', figure=0.0, hero_kw=None, zoom_note=False):
    g = [rect(-600, -600, 2280, 3200, '#e8e0cc')]
    g.append(poly([(-600, -600), (160, 300), (160, 1380), (-600, 2400)], '#d8ceb4'))        # левая стена
    g.append(poly([(1680, -600), (920, 300), (920, 1380), (1680, 2400)], '#d8ceb4'))        # правая стена
    g.append(rect(160, 300, 760, 1080, 'url(#tiles)'))                                        # задняя стена
    g.append(poly([(-600, 2400), (160, 1380), (920, 1380), (1680, 2400)], 'url(#lino)'))    # пол
    g.append(poly([(-600, -600), (160, 300), (920, 300), (1680, -600)], '#f4f0e4'))         # потолок
    # окно в задней стене
    sky = 'url(#night)' if dark > .3 else 'url(#dusk)'
    g.append(rect(640, 420, 220, 300, sky, extra='stroke="#f4f4f0" stroke-width="16"') + rect(744, 420, 12, 300, '#f4f4f0'))
    if dark > .3:
        g.append('<circle cx="800" cy="480" r="22" fill="#eef"/><circle cx="800" cy="480" r="150" fill="url(#moon)"/>')
    # дверной проём в коридор (левая стена)
    g.append(poly([(-200, 380), (60, 560), (60, 1480), (-200, 1900)], '#16141c'))
    if figure > 0:
        fp = person(-60, 1640, 1.5, faceless=True, arms=((4, 2), (4, 2)), outline=False, skin='#3a3a46', hair='#101014', top='#16161c', pants='#101014', collar='suit')[0]
        g.append(f'<g opacity="{figure:.2f}">{fp}</g>')
    g.append(poly([(-200, 380), (60, 560), (60, 1480), (-200, 1900)], 'none', extra='stroke="#6a5038" stroke-width="18"'))
    # столешница и плита справа
    g.append(poly([(920, 1000), (1680, 900), (1680, 1100), (920, 1120)], '#c9b089') + poly([(920, 1120), (1680, 1100), (1680, 2000), (920, 1380)], '#7a8a9a'))
    g.append(poly([(980, 1160), (1200, 1150), (1200, 1330), (980, 1330)], '#2a2e36', extra='stroke="#aab" stroke-width="6"'))
    # холодильник (у задней стены)
    g.append(rect(250, 380, 340, 1000, 'url(#fridge)', rx=22, extra='stroke="#9aa4aa" stroke-width="5"') + '<path d="M250,700 H590" stroke="#9aa4aa" stroke-width="5"/>'
             + rect(550, 470, 16, 160, '#9aa4aa', rx=8) + rect(550, 760, 16, 260, '#9aa4aa', rx=8))
    for (x, y, c) in [(290, 430, '#f2c230'), (520, 1100, '#3fa05a'), (300, 1260, '#3a7ad0')]:
        g.append(f'<circle cx="{x}" cy="{y}" r="13" fill="{c}"/>')
    if note == 'list':
        g.append(f'<g transform="translate(330 760) rotate(-3) scale(.28)">{note_paper(T, True)}</g>')
    elif note == 'new':
        g.append(f'<g transform="translate(330 760) rotate(2) scale(.28)">{new_paper(T, 1, 1)}</g>')
    # лампа
    g.append('<path d="M540,-600 V180" stroke="#444" stroke-width="5"/><path d="M470,240 L610,240 L580,180 L500,180Z" fill="#e8c86a"/>')
    if dark < .3:
        g.append('<circle cx="540" cy="420" r="700" fill="url(#lamp)" opacity=".5"/>')
    if hero_kw:
        g.append(hero(**hero_kw))
    if dark:
        g.append(rect(-600, -600, 2280, 3200, '#081028', extra=f'opacity="{dark * .62:.2f}"'))
        g.append('<circle cx="760" cy="560" r="520" fill="url(#moon)"/>')
    return ''.join(g)


# ---------------------------------------------------------------- реквизит «досье»: нитки, дрожжи, духовка
def prop_card(kind, k):
    s = lerp(1.6, 1.0, ease(k)); op = min(1, k * 3)
    g = [f'<g transform="translate(760 560) rotate(6) scale({s:.3f})" opacity="{op:.2f}" filter="url(#sh)">', rect(-200, -220, 400, 440, '#fbf8ee', rx=18, extra='stroke="#141218" stroke-width="6"')]
    if kind == 'threads':
        g.append(rect(-80, -150, 160, 30, '#c9a26a', rx=6) + rect(-80, 60, 160, 30, '#c9a26a', rx=6) + rect(-60, -120, 120, 180, '#d0303a'))
        for i in range(8):
            g.append(f'<path d="M-60,{-110 + i * 22} H60" stroke="#a02028" stroke-width="4"/>')
        g.append('<path d="M60,40 C120,60 90,140 150,160" stroke="#d0303a" stroke-width="5" fill="none"/>')
    else:
        g.append(rect(-120, -110, 240, 190, '#f2c230', rx=10, extra='stroke="#141218" stroke-width="5"') + f'<text x="0" y="-20" {FONT} font-size="44" fill="#7a2a10" text-anchor="middle">ДРОЖЖИ</text>'
                 + f'<text x="0" y="40" {FONT} font-size="32" fill="#7a2a10" text-anchor="middle">СУХИЕ</text>')
    g.append(f'<text x="150" y="-150" {FONT} font-size="120" fill="#d42a20" stroke="#141218" stroke-width="8" paint-order="stroke">?</text></g>')
    return ''.join(g)


def oven(T, k):
    g = [rect(-600, -600, 2280, 3200, 'url(#tiles)'), rect(-600, 1500, 2280, 1200, '#c9b089')]
    g.append(rect(160, 420, 760, 1100, '#e8eaec', rx=20, extra='stroke="#8a9298" stroke-width="8"'))
    for i in range(4):
        g.append(f'<circle cx="{280 + i * 170}" cy="520" r="44" fill="#2a2e36"/><rect x="{274 + i * 170}" y="484" width="12" height="36" fill="#ddd"/>')
    g.append(rect(220, 640, 640, 560, '#1a1c22', rx=16) + rect(260, 680, 560, 480, '#2c2a26', rx=10))
    # внутри — кастрюли и паутина: духовкой не пользуются
    g.append(rect(300, 960, 220, 160, '#8a8e96', rx=12) + rect(540, 1000, 240, 120, '#6a6e76', rx=12) + rect(320, 900, 180, 60, '#9aa0a8', rx=10))
    g.append('<path d="M260,680 L420,780 M260,680 L330,840 M260,680 L470,700 M300,700 Q330,740 290,770 M340,720 Q390,760 330,810" stroke="#ddd" stroke-width="2.5" fill="none" opacity=".7"/>')
    g.append(rect(220, 1230, 640, 40, '#9aa2a8', rx=10))
    g.append(f'<g transform="translate(560 1420) rotate(-4)">{rect(-210, -50, 420, 100, "#fff6b0", rx=6, extra="filter=\"url(#sh)\"")}'
             f'<text x="0" y="18" {HAND} font-size="64" fill="#7a2a10" text-anchor="middle">не включать!</text></g>')
    return cam(''.join(g), 540, 960, lerp(1.0, 1.12, ease(k)))


# ---------------------------------------------------------------- улица в перспективе (вечер)
def street(T, k, mood='calm', walk=True, bag=False, laugh=False):
    vx, vy = 540, 860
    g = [rect(-600, -600, 2280, 3200, 'url(#dusk)')]
    g.append(poly([(-600, 2600), (vx - 30, vy), (vx + 30, vy), (1680, 2600)], '#4a4c54'))
    g.append(poly([(-600, 2600), (vx - 30, vy), (vx - 60, vy), (-600, 1700)], '#9a968e') + poly([(1680, 2600), (vx + 30, vy), (vx + 60, vy), (1680, 1700)], '#9a968e'))
    for side in (-1, 1):  # панельки
        for j in range(5):
            d0, d1 = j / 5, (j + .85) / 5
            x0, x1 = vx + side * lerp(1300, 70, d0), vx + side * lerp(1300, 70, d1)
            h0, h1 = lerp(2200, 160, d0), lerp(2200, 160, d1)
            col = ['#c9b8a0', '#b8c0c8', '#c8b0a8', '#b8c4a8', '#c4bca8'][(j + (side > 0)) % 5]
            g.append(poly([(x0, vy + lerp(1700, 0, d0) * .9 - h0 * .9), (x1, vy - h1 * .9 + lerp(1700, 0, d1) * .9), (x1, vy + lerp(1700, 0, d1) * .9), (x0, vy + lerp(1700, 0, d0) * .9)], col, extra='stroke="#6a6058" stroke-width="3"'))
            for r in range(6):
                for c in range(3):
                    fx = lerp(x0, x1, .2 + c * .27); fy0 = lerp(vy + lerp(1700, 0, d0) * .9 - h0 * .9, vy + lerp(1700, 0, d0) * .9, .1 + r * .14)
                    wv = abs(x1 - x0) * .14; wh = h0 * .9 * .07 * lerp(1, .8, c / 2)
                    lit = ((j * 7 + r * 3 + c + (side > 0)) % 5) < 2
                    g.append(rect(fx - wv / 2, fy0, wv, wh, '#ffd98a' if lit else '#3a4a6a'))
    # фонари
    for j in range(4):
        d = j / 4; x = vx - lerp(760, 60, d); y = vy + lerp(1500, 0, d); h = lerp(1100, 80, d)
        g.append(f'<path d="M{x:.0f},{y:.0f} V{y - h:.0f}" stroke="#2a2a30" stroke-width="{lerp(16, 2, d):.0f}"/><circle cx="{x:.0f}" cy="{y - h:.0f}" r="{lerp(30, 3, d):.0f}" fill="#ffe7a0"/>'
                 f'<circle cx="{x:.0f}" cy="{y - h:.0f}" r="{lerp(220, 20, d):.0f}" fill="url(#lamp)"/>')
    bob = abs(math.sin(T * 7)) * 18 if walk else 0
    sw = math.sin(T * 7) * 22 if walk else 0
    arms = ((14 + sw, 10), (40, 50)) if bag else ((14 + sw, 10), (14 - sw, 10))
    hp = person(540, 1960 - bob, 1.55, mood=mood, look=(0, 0), blink=blink(T) and mood != 'scared', arms=arms, legs=False, talk=talk(T) if laugh else 0, **HERO)
    g.append(hp[0])
    if bag:
        hx, hy = hp[1]
        g.append(f'<g transform="translate({hx:.0f} {hy:.0f})">{rect(-30, 0, 200, 230, "#f4f0e4", rx=14, extra="stroke=\"#141218\" stroke-width=\"5\"")}'
                 f'<rect x="10" y="-40" width="40" height="70" fill="#3fa05a"/><rect x="70" y="-60" width="50" height="90" fill="#fff" stroke="#3a7ad0" stroke-width="5"/><rect x="130" y="-20" width="30" height="40" fill="#5a2a6a"/></g>')
    return cam(''.join(g), 540, 1000, lerp(1.0, 1.08, ease(k)))


# ---------------------------------------------------------------- магазин и кассирша
BELT = [('#3fa05a', 'cuc'), ('#d0303a', 'thr'), ('#e8c070', 'waf'), ('#f2c230', 'yst'), ('#c9a26a', 'oat'), ('#ffffff', 'mlk'), ('#4a2a6a', 'brr')]


def belt_items(x0, y, sp, sc=1.0):
    g = []
    for i, (c, kind) in enumerate(BELT):
        x = x0 + i * sp
        if kind == 'cuc':
            g.append(f'<ellipse cx="{x}" cy="{y - 18 * sc}" rx="{48 * sc}" ry="{16 * sc}" fill="{c}" stroke="#1d4a2a" stroke-width="3"/>')
        elif kind == 'thr':
            g.append(rect(x - 22 * sc, y - 60 * sc, 44 * sc, 60 * sc, c) + rect(x - 28 * sc, y - 66 * sc, 56 * sc, 10 * sc, '#c9a26a') + rect(x - 28 * sc, y - 8 * sc, 56 * sc, 10 * sc, '#c9a26a'))
        elif kind == 'mlk':
            g.append(rect(x - 26 * sc, y - 100 * sc, 52 * sc, 100 * sc, c, extra='stroke="#3a7ad0" stroke-width="4"') + rect(x - 26 * sc, y - 60 * sc, 52 * sc, 24 * sc, '#3a7ad0'))
        elif kind == 'brr':
            g.append(rect(x - 34 * sc, y - 36 * sc, 68 * sc, 36 * sc, '#cfe0f0', extra='stroke="#88a" stroke-width="3"') + ''.join(f'<circle cx="{x - 22 * sc + j * 15 * sc}" cy="{y - 44 * sc}" r="{9 * sc}" fill="{c}"/>' for j in range(4)))
        else:
            hgt = {'waf': 40, 'yst': 50, 'oat': 110}[kind]
            g.append(rect(x - 34 * sc, y - hgt * sc, 68 * sc, hgt * sc, c, extra='stroke="#141218" stroke-width="3"'))
    return ''.join(g)


def store(T, k, mood='calm', look=(0, 2), lean=0.0, cl=False):
    vx, vy = 540, 820
    g = [rect(-600, -600, 2280, 3200, 'url(#fluo)')]
    g.append(poly([(-600, 2600), (vx - 80, vy), (vx + 80, vy), (1680, 2600)], '#cfcabe'))
    for side in (-1, 1):  # стеллажи
        g.append(poly([(vx + side * 1300, -200), (vx + side * 110, vy - 260), (vx + side * 110, vy + 40), (vx + side * 1300, 2400)], '#e4e0d4'))
        for r in range(6):
            yA, yB = lerp(-200, 2400, r / 6), lerp(vy - 260, vy + 40, r / 6)
            g.append(f'<path d="M{vx + side * 1300},{yA:.0f} L{vx + side * 110},{yB:.0f}" stroke="#a8a294" stroke-width="10"/>')
            for j in range(9):
                d = j / 9; x = lerp(vx + side * 1300, vx + side * 110, d); y = lerp(yA, yB, d)
                hh = lerp(150, 14, d); ww = lerp(110, 10, d)
                g.append(rect(x - ww / 2, y - hh, ww * .9, hh * .9, ['#d04a3a', '#3a7ad0', '#f2c230', '#3fa05a', '#e07a2a', '#8a4a9a'][(j + r * 2 + (side > 0)) % 6]))
    for i in range(5):
        y = lerp(-400, vy - 300, i / 5)
        g.append(rect(vx - lerp(300, 30, i / 5), y, lerp(600, 60, i / 5), lerp(40, 6, i / 5), '#ffffff', extra='opacity=".9"'))
    # касса: кассирша за прилавком
    cs = 1.35 if cl else 1.0
    cy = 1500
    cp = person(760 if not cl else 560, cy + (300 if cl else 0), 1.15 * cs, mood=mood, look=look, blink=blink(T, .7), talk=talk(T) if mood == 'worried' and lean > .5 else 0,
                head_tilt=lerp(0, 10, lean), legs=False, arms=((30, 50), (30, 50)), **CASH)[0]
    g.append(cp)
    g.append(rect(-600, 1520, 2280, 90, '#5a6470') + rect(-600, 1610, 2280, 900, '#3a424c'))
    g.append(rect(-600, 1480, 2280, 50, '#22262c'))
    if not cl:
        g.append(belt_items(170 + (-k * 80), 1500, 112, .9))
        g.append(f'<g transform="translate(900 1380)">{rect(-80, -60, 180, 120, "#2a2e36", rx=10)}{rect(-60, -40, 140, 60, "#7ad07a")}<text x="10" y="2" {FONT} font-size="30" fill="#123" text-anchor="middle">612 ₽</text></g>')
    return cam(''.join(g), 540, 1080 if not cl else 1000, lerp(1.0, 1.08, ease(k)))


# ---------------------------------------------------------------- подъезд, телефон, гостиница, дверь
def stairwell(T, k, ring=False, door=0.0, dark=0.0):
    g = [rect(-600, -600, 2280, 3200, '#e6e2d6'), rect(-600, 1000, 2280, 1600, '#3f6a52'), rect(-600, 990, 2280, 16, '#2f5040')]
    g.append(poly([(-600, 2400), (200, 1500), (880, 1500), (1680, 2400)], '#a8987e'))
    # лестница вверх справа
    for i in range(7):
        g.append(rect(760 + i * 40, 1500 - i * 60, 400, 60, '#b8a890', extra='stroke="#8a7a62" stroke-width="3"'))
    g.append('<path d="M760,1380 L1100,960" stroke="#5a3a26" stroke-width="12"/>')
    # почтовые ящики
    g.append(rect(60, 700, 300, 220, '#4a6fa5', extra='stroke="#2a4a75" stroke-width="5"') + ''.join(rect(76 + c * 70, 716 + r * 66, 60, 54, 'none', extra='stroke="#2a4a75" stroke-width="4"') for r in range(3) for c in range(4)))
    g.append('<circle cx="540" cy="200" r="26" fill="#fff6c0"/><circle cx="540" cy="200" r="500" fill="url(#lamp)" opacity=".6"/>')
    # дверь квартиры 47
    g.append(rect(420, 640, 300, 860, '#08080c'))
    dw = 300 * (1 - door)
    g.append(rect(420, 640, dw, 860, '#5a2e22', extra='stroke="#2a140e" stroke-width="6"') + (f'<circle cx="{420 + dw - 40:.0f}" cy="1080" r="14" fill="#c9a24a"/>' if door < .9 else ''))
    g.append(rect(530, 560, 80, 54, '#d8c070') + f'<text x="570" y="602" {FONT} font-size="40" fill="#222" text-anchor="middle">47</text>')
    if ring or door == 0:
        ph = person(300 if door == 0 else 230, 2000, 1.55, mood='calm' if ring else 'worried', look=(4, 0), blink=blink(T), legs=False,
                    arms=((14, 10), (10, 150)) if ring else ((14, 10), (40, 40)), **HERO)
        g.append(ph[0])
        if ring:
            hx, hy = ph[1]; vib = math.sin(T * 60) * 6
            g.append(f'<g transform="translate({hx + vib:.0f} {hy - 40:.0f}) rotate(-10)">{rect(-46, -80, 92, 160, "#111", rx=14)}{rect(-38, -70, 76, 130, "#7ad0a0", rx=8)}</g>'
                     + ''.join(f'<path d="M{hx + 70 + j * 24:.0f},{hy - 110:.0f} q16,40 0,80" stroke="#141218" stroke-width="6" fill="none" opacity="{.8 - j * .25:.2f}"/>' for j in range(3)))
    if dark:
        g.append(rect(-600, -600, 2280, 3200, '#000', extra=f'opacity="{dark:.2f}"'))
    return cam(''.join(g), 540, 1100, lerp(1.0, 1.1, ease(k)))


def phone_call(T, key, lt):
    g = [rect(0, 0, VW, VH, '#1a1d26'), '<circle cx="540" cy="700" r="700" fill="url(#lamp)" opacity=".35"/>']
    g.append(f'<g transform="translate(540 980) rotate(-2)">' + rect(-330, -660, 660, 1320, '#0e0e12', rx=70, extra='filter="url(#sh)"') + rect(-306, -632, 612, 1264, '#1e2a3a', rx=52))
    g.append(f'<circle cx="0" cy="-300" r="120" fill="#8a4a6a"/><text x="0" y="-262" {FONT} font-size="110" fill="#fff" text-anchor="middle">М</text>')
    g.append(f'<text x="0" y="-100" {FONT} font-size="76" fill="#fff" text-anchor="middle">Мама</text>')
    active = key != 'mom'
    if active:
        s = int(max(0, T - B['where2']['start'])) + 1
        g.append(f'<text x="0" y="-30" font-family="Inter" font-size="40" fill="#9ad0a0" text-anchor="middle">00:{s:02d}</text>')
        g.append('<circle cx="0" cy="420" r="70" fill="#e04a3a"/>')
    else:
        g.append(f'<text x="0" y="-30" font-family="Inter" font-size="40" fill="#aab" text-anchor="middle">мобильный</text>')
        pulse = 1 + .08 * math.sin(T * 12)
        g.append(f'<circle cx="-170" cy="420" r="{70 * pulse:.0f}" fill="#3fbf5a"/><circle cx="170" cy="420" r="70" fill="#e04a3a"/>')
    g.append('</g>')
    return ''.join(g)


def hotel(T, key, lt):
    g = [rect(-600, -600, 2280, 3200, '#4a4060')]
    g.append(rect(-600, 1350, 2280, 1300, '#6a4a3a'))
    g.append(rect(600, 300, 420, 560, 'url(#night)', extra='stroke="#d8d0c0" stroke-width="18"'))
    for i in range(9):
        g.append(rect(620 + i * 44, 860 - 60 - (i * 37) % 200, 36, 60 + (i * 37) % 200, '#2a3150') + rect(628 + i * 44, 870 - 40 - (i * 37) % 200, 8, 10, '#ffd98a'))
    g.append(rect(-200, 1200, 700, 260, '#e8e4dc', rx=20) + rect(-200, 1150, 700, 80, '#f4f0ea', rx=30))   # кровать
    g.append(f'<g transform="translate(720 1300)">{rect(0, 0, 220, 300, "#2a5a8a", rx=20)}{rect(70, -40, 80, 50, "none", rx=16, extra="stroke=\"#222\" stroke-width=\"10\"")}'
             f'{rect(20, 120, 180, 14, "#1d3a5a")}<text x="110" y="240" {FONT} font-size="30" fill="#f2c230" text-anchor="middle">КОМАНДИРОВКА</text></g>')
    g.append('<circle cx="300" cy="300" r="600" fill="url(#lamp)" opacity=".45"/>')
    mood = 'oh' if key == 'whatlist' else 'calm'
    mp = person(430, 2000, 1.5, mood=mood, look=(4, 0), blink=blink(T, .4), talk=talk(T), legs=False, arms=((14, 10), (100, 100)), **MOM)
    g.append(mp[0])
    hx, hy = mp[1]
    g.append(f'<g transform="translate({hx - 14:.0f} {hy:.0f}) rotate(-15)">{rect(-24, -60, 48, 110, "#111", rx=10)}</g>')
    z = lerp(1.0, 1.1, ease(lt / max(.5, B[key]['dur'])))
    return cam(''.join(g), 500 if key != 'whatlist' else 440, 1100 if key != 'whatlist' else 980, z * (1.25 if key == 'whatlist' else 1.0))


# ---------------------------------------------------------------- субтитры и чипы
def subtitle(T):
    cur = [b for b in BEATS if b['start'] <= T < b['start'] + b['dur'] + .01]
    if not cur or cur[0]['key'] in ('q',):
        return ''
    ws = cur[0]['words']
    i = max([j for j, (w, s, e) in enumerate(ws) if s <= T] or [0])
    a = (i // 3) * 3
    ch = ws[a:a + 3]
    tot = sum(len(w) for w, _, _ in ch)
    size = min(84, int(1300 / (tot + len(ch))))
    spans = ' '.join(f'<tspan fill="{"#ffd633" if a + j == i else "#ffffff"}">{w.upper()}</tspan>' for j, (w, _, _) in enumerate(ch))
    return (f'<text x="540" y="1720" {FONT} font-size="{size}" text-anchor="middle" stroke="#000" stroke-width="14" paint-order="stroke" '
            f'stroke-linejoin="round" xml:space="preserve">{spans}</text>')


def chip(text):
    w = len(text) * 27 + 60
    return (f'<g transform="translate(60 130)" filter="url(#sh)"><rect x="0" y="-48" width="{w}" height="72" rx="14" fill="#fff" stroke="#141218" stroke-width="5"/>'
            f'<text x="30" y="2" {FONT} font-size="40" fill="#141218">{text}</text></g>')


CHIPS = {'hook': 'КУХНЯ · 15:40', 'cashier': 'МАГАЗИН «У ДОМА»', 'phone': 'ПОДЪЕЗД · 18:10', 'trip': 'МАМА · ДРУГОЙ ГОРОД', 'door': 'КВ. 47'}


# ---------------------------------------------------------------- кадр
def frame(T):
    b = next((x for x in reversed(BEATS) if T >= x['start']), BEATS[0])
    key, lt = b['key'], T - b['start']; k = min(1, lt / max(.1, b['dur']))
    dark_vig = False
    if key == 'hook':
        body = cam(kitchen(T, hero_kw=dict(x=780, y=1960, s=1.15, t=T, mood='calm', look=(-6, -2), legs=False)), lerp(540, 420, ease(k)), lerp(1000, 850, ease(k)), lerp(1.0, 1.9, ease(k)))
    elif key in ['son', 'nodelay'] + IKEYS:
        ks = (T - B['son']['start']) / (B['strange']['start'] - B['son']['start'])
        body = cam(note_close(T, ks), 540, lerp(820, 1030, ease(ks)), lerp(1.6, 1.68, ks))
    elif key == 'strange':
        body = cam(kitchen(T, hero_kw=dict(x=540, y=2050, s=1.6, t=T, mood='worried', look=(-4, -3), legs=False, arms=((30, 120), (30, 120)))), 540, 1100, lerp(1.0, 1.06, k))
        body += f'<g transform="translate(330 340) rotate(-6) scale(.62)">{note_paper(T, True)}</g>'
    elif key in ('threads', 'yeast'):
        body = cam(kitchen(T, hero_kw=dict(x=440, y=2000, s=1.7, t=T, mood='tense' if key == 'yeast' else 'worried', look=(5, -2), legs=False)), 540, 1150, lerp(1.1, 1.16, k))
        body += prop_card(key, lt / .35)
    elif key == 'nobake':
        body = oven(T, k)
    elif key == 'went':
        body = street(T, k, mood='calm')
    elif key == 'cashier':
        body = store(T, k, mood='calm', look=(-3, 4))
    elif key == 'me':
        body = store(T, k, mood='oh', look=(0, 0), cl=True)
    elif key in ('asked', 'where'):
        body = store(T, k, mood='worried', look=(0, 0), lean=1, cl=True)
        body = f'<g transform="translate(540 960) scale({lerp(1.0, 1.15, ease(k)) if key == "where" else 1.0:.3f}) translate(-540 -960)">{body}</g>'
        dark_vig = key == 'where'
    elif key == 'laugh':
        body = street(T, k, mood='smile', bag=True, laugh=True)
    elif key == 'phone':
        body = stairwell(T, k, ring=True)
    elif key in ('mom', 'where2'):
        body = phone_call(T, key, lt)
    elif key in ('trip', 'whatlist'):
        body = hotel(T, key, lt)
    elif key == 'door':
        body = stairwell(T, k, door=ease((lt - .2) / .6))
        dark_vig = True
    elif key == 'newnote':
        body = cam(kitchen(T, dark=1, note='new'), lerp(540, 420, ease(k)), lerp(1000, 860, ease(k)), lerp(1.0, 1.8, ease(k)))
        dark_vig = True
    elif key == 'same':
        g = [fridge_surface(.55), f'<g transform="translate(40 520) rotate(-6) scale(.78)">{note_paper(T, True)}</g>',
             f'<g transform="translate(560 640) rotate(4) scale(.78)">{new_paper(T, 0, 0)}</g>']
        body = cam(''.join(g), 540, 1000, lerp(1.0, 1.06, k))
        dark_vig = True
    elif key == 'thanks' or (key == 'come' and lt < .7):
        k1 = ease((T - B['thanks']['start']) / .5); k2 = ease((T - B['come']['start']) / .45)
        body = cam(fridge_surface(.55) + f'<g transform="translate(240 620) rotate(2)">{new_paper(T, k1, k2)}</g>', 540, 900, lerp(1.2, 1.35, ease((T - B['thanks']['start']) / 1.5)))
        dark_vig = True
    elif key == 'come':
        body = cam(kitchen(T, dark=1, note='new', figure=ease((lt - .7) / .2)), 200, 1150, 1.25)
        dark_vig = True
    else:  # q — снова первый список целиком: зритель читает первые буквы сам
        kk = ease(lt / 2.5)
        body = cam(note_close(T, 1, full=True, dark=.35), 540, 960, lerp(1.5, 1.42, kk))
        tk = ease((lt - .2) / .4)
        body += (f'<g opacity="{tk:.2f}"><text x="540" y="230" {FONT} font-size="70" fill="#fff" text-anchor="middle" stroke="#000" stroke-width="14" paint-order="stroke">ЧТО БЫЛО НАПИСАНО</text>'
                 f'<text x="540" y="320" {FONT} font-size="70" fill="#ffd633" text-anchor="middle" stroke="#000" stroke-width="14" paint-order="stroke">В ПЕРВОМ СПИСКЕ?</text></g>'
                 f'<image x="465" y="1560" width="150" height="146" opacity="{ease((lt - .8) / .4):.2f}" href="data:image/png;base64,{LOGO}"/>'
                 f'<text x="540" y="1790" {FONT} font-size="46" fill="#fff" text-anchor="middle" opacity="{ease((lt - 1) / .4):.2f}" stroke="#000" stroke-width="10" paint-order="stroke">ПИШИ В КОММЕНТАРИЯХ 👇</text>')
    if dark_vig or key in ('newnote', 'come', 'q'):
        body += rect(0, 0, VW, VH, 'url(#vig)', extra='opacity=".85"')
    if lt < .12 and key not in IKEYS + ['nodelay']:
        body += rect(0, 0, VW, VH, '#fff', extra=f'opacity="{.22 * (1 - lt / .12):.2f}"')
    body += (chip(CHIPS[key]) if key in CHIPS else '') + subtitle(T)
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
    sh(f'ffmpeg -y -v error -framerate {FPS} -i "{OUT}/frames/f_%05d.jpg" -i "{HERE}/out/audio.wav" -c:v libx264 -preset slow -crf 24 -tune animation '
       f'-pix_fmt yuv420p -af loudnorm=I=-14:TP=-1.5:LRA=11 -ar 44100 -c:a aac -b:a 160k -shortest -movflags +faststart "{OUT}/video.mp4"')
    print('ok →', OUT + '/video.mp4')
