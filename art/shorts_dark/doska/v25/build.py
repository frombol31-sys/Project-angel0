"""Шортс «Доска — СЗАДИ» в стиле 2.5D Ремастер (плоская рисовка, перспектива, персонажи chars.py).
Тайминг и звук — из ../video (timeline.json, audio.py). Запуск из этой папки:
  python3 build.py           — кадры (3 потока), звук, сборка → out/video.mp4
  python3 build.py stills    — пробные кадры по одному на фразу → out/stills
"""
import base64, json, math, os, subprocess, sys
from chars import person, head_front, shade

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
VID = os.path.join(HERE, '..', 'video')
OUT = os.path.join(HERE, 'out')
VW, VH, FPS = 1080, 1920, 30
tl = json.load(open(os.path.join(VID, 'timeline.json')))
BEATS = tl['beats']; B = {b['key']: b for b in BEATS}; TOTAL = tl['total']
FONT = 'font-family="Montserrat, Inter, Arial, sans-serif" font-weight="900"'
HAND = 'font-family="Caveat" font-weight="700"'
LOGO = base64.b64encode(open(os.path.join(ART, 'blind', 'logo_white.png'), 'rb').read()).decode()
F = {n: base64.b64encode(open(os.path.join(HERE, 'fonts', f'caveat-{n}-700-normal.woff2'), 'rb').read()).decode() for n in ('cyrillic', 'latin')}
DEFS = ('<defs><style>' + ''.join(f'@font-face{{font-family:Caveat;font-weight:700;src:url(data:font/woff2;base64,{F[n]}) format("woff2");'
                                   f'unicode-range:{r}}}' for n, r in (('cyrillic', 'U+0400-045F,U+2116'), ('latin', 'U+0000-00FF,U+2013-201E,U+2026'))) + '</style>'
        '<filter id="ol" x="-10%" y="-10%" width="120%" height="120%"><feMorphology in="SourceAlpha" operator="dilate" radius="3" result="d"/>'
        '<feFlood flood-color="#141218"/><feComposite in2="d" operator="in" result="o"/><feMerge><feMergeNode in="o"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
        '<filter id="sh" x="-20%" y="-20%" width="140%" height="140%"><feDropShadow dx="0" dy="14" stdDeviation="16" flood-opacity=".45"/></filter>'
        '<filter id="blur"><feGaussianBlur stdDeviation="10"/></filter><filter id="blur3"><feGaussianBlur stdDeviation="3"/></filter>'
        '<filter id="chalk"><feTurbulence type="fractalNoise" baseFrequency="1.4" numOctaves="1" result="n"/>'
        '<feColorMatrix in="n" type="matrix" values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 -1.6 1.25" result="m"/><feComposite in="SourceGraphic" in2="m" operator="in"/></filter>'
        '<radialGradient id="vig" cx=".5" cy=".5" r=".72"><stop offset=".55" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".85"/></radialGradient>'
        '<radialGradient id="lamp" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#ffd98a" stop-opacity=".75"/><stop offset="1" stop-color="#ffb347" stop-opacity="0"/></radialGradient>'
        '<radialGradient id="moon" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#cfe2ff" stop-opacity=".5"/><stop offset="1" stop-color="#cfe2ff" stop-opacity="0"/></radialGradient>'
        '<linearGradient id="board" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#2f5641"/><stop offset="1" stop-color="#22402f"/></linearGradient>'
        '<linearGradient id="wall" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#e6dcc4"/><stop offset="1" stop-color="#d4c7a8"/></linearGradient>'
        '<linearGradient id="night" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0d1630"/><stop offset="1" stop-color="#26355e"/></linearGradient>'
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


# ---------------------------------------------------------------- герои

HERO = dict(skin='#eab894', hair='#5a3420', style='boy', top='#3d5a80')
TEACH = dict(skin='#d9cfc4', hair='#1d1a18', style='neat', top='#3a3d44', pants='#25272c', collar='suit')
KIDS = [dict(hair='#2a1a10', top='#7a3b3b'), dict(hair='#c9a15a', top='#3f6b4a', skin='#f0c8a4'), dict(hair='#151515', top='#5a5f9a', skin='#c99470'),
        dict(hair='#6b3a1e', top='#b08a3a'), dict(hair='#3a2416', top='#4a7b8a'), dict(hair='#a0522d', top='#8a4a7b', skin='#f2cfb0')]


def hero(x, y, s, t, mood='calm', look=(0, 0), **kw):
    return person(x, y, s, mood=mood, look=look, blink=blink(t) and mood != 'scared', **{**HERO, **kw})[0]


# ---------------------------------------------------------------- класс в перспективе (вид с последней парты)

BOARD_LINES = ['Домашнее задание:', 'Стихотворение выучить', 'Задачи на стр. 40', 'Абзац пересказать', 'Диктант подготовить', 'Изложение написать']
LINE_BEATS = ['intro', 'i1', 'i2', 'i3', 'i4', 'i5']


def board_progress(T):
    """Сколько символов каждой строки уже написано к моменту T."""
    out = []
    for i, k in enumerate(LINE_BEATS):
        b = B[k]; st = b['start'] + (.9 if k == 'intro' else .0); d = max(.6, b['dur'] * .85 - (.9 if k == 'intro' else 0))
        out.append(int(round(len(BOARD_LINES[i]) * max(0, min(1, (T - st) / d)))))
    return out


def board_text(prog, x0, y0, size, gap, red=0.0, col='#f2f2ea'):
    g = []
    for i, n in enumerate(prog):
        if n <= 0:
            continue
        txt = BOARD_LINES[i][:n]
        y = y0 + i * gap
        if i and red > 0 and n:
            first, rest = txt[0], txt[1:]
            g.append(f'<text x="{x0}" y="{y}" {HAND} font-size="{size}" fill="{col}" filter="url(#chalk)">'
                     f'<tspan fill="#ff4a3a" opacity="{red:.2f}">{first}</tspan><tspan>{rest}</tspan></text>')
        else:
            g.append(f'<text x="{x0}" y="{y}" {HAND} font-size="{size * (1.08 if i == 0 else 1):.0f}" fill="{col}" filter="url(#chalk)"'
                     f'{" text-decoration=\"underline\"" if i == 0 else ""}>{txt}</text>')
    return ''.join(g)


def classroom(T, dark=0.0, red=0.0, teacher_k=1.0, write=True):
    g = [rect(0, 0, VW, VH, '#d9ccb0')]
    # потолок, стены, пол
    g.append(poly([(0, 0), (1080, 0), (860, 330), (220, 330)], '#efe9dc'))
    for i in range(3):
        y = 60 + i * 95; w = 300 - i * 70
        g.append(rect(540 - w / 2, y, w, 26 - i * 5, '#fffbe8', rx=6, extra='stroke="#b9b29f" stroke-width="3"'))
    g.append(poly([(0, 0), (220, 330), (220, 1060), (0, 1500)], '#d8cbad'))
    g.append(poly([(0, 1000), (220, 860), (220, 1060), (0, 1500)], '#5f7f6a'))  # панель
    for k in range(2):  # окна слева
        x0, x1 = 30 + k * 100, 110 + k * 100
        y0a, y1a = 260 + k * 0, 340
        g.append(poly([(x0, 230 + x0 * .45), (x1, 230 + x1 * .45 + 10), (x1, 760), (x0, 830 - x0 * .2)], '#a8d4f0', 'stroke="#f5f2ea" stroke-width="10"'))
    g.append(poly([(1080, 0), (860, 330), (860, 1060), (1080, 1500)], '#d2c4a4'))
    g.append(poly([(1080, 1000), (860, 860), (860, 1060), (1080, 1500)], '#587865'))
    g.append(poly([(900, 520), (1000, 470), (1000, 700), (900, 720)], '#e8d9a8', 'stroke="#8a6a3a" stroke-width="4"'))  # плакат
    g.append(f'<text x="950" y="560" {FONT} font-size="22" fill="#6a4a2a" text-anchor="middle" transform="rotate(-14 950 560)">АЗБУКА</text>')
    g.append(poly([(0, 1920), (1080, 1920), (860, 1060), (220, 1060)], 'url(#plank)'))
    g.append(poly([(0, 1920), (1080, 1920), (860, 1060), (220, 1060)], '#000', 'opacity=".12"'))
    # передняя стена с доской
    g.append(rect(220, 330, 640, 730, 'url(#wall)'))
    g.append(rect(220, 860, 640, 200, '#6a8a74'))
    g.append(rect(262, 470, 556, 330, '#5b3a22', rx=6) + rect(274, 482, 532, 306, 'url(#board)'))
    g.append(f'<g transform="translate(274 482) scale(.52)">{board_text(board_progress(T), 40, 100, 70, 92, red)}</g>')
    g.append(rect(262, 798, 556, 14, '#4a2f1c') + rect(330, 790, 40, 10, '#f5f5f0', rx=3) + rect(700, 790, 60, 14, '#7b6a5a', rx=3))
    g.append(f'<circle cx="540" cy="410" r="38" fill="#fff" stroke="#3a3a3a" stroke-width="6"/>'
             f'<path d="M540,410 L540,384 M540,410 L558,418" stroke="#222" stroke-width="5" stroke-linecap="round"/>')
    g.append(rect(640, 900, 170, 90, '#7a4e2e', rx=4) + rect(630, 890, 190, 16, '#8a5d3b', rx=4))  # учительский стол
    # учитель у доски спиной
    if teacher_k > 0:
        wr = math.sin(T * 9) * 6 if write else 0
        tp = person(470, 1080, .62, view='back', arms=((10, 4), (-150 + wr, 14 + wr)), **TEACH)[0]
        g.append(f'<g opacity="{teacher_k:.2f}">{tp}</g>')
    # парты рядами (от дальних к ближним)
    rows = [(1180, .42), (1300, .56), (1480, .78), (1760, 1.12)]
    for r, (y, s) in enumerate(rows):
        for c in (-1, 1):
            x = 540 + c * 250 * s
            kid = KIDS[(r * 2 + (c > 0)) % len(KIDS)]
            if r < 3 or c < 0:
                g.append(person(x - c * 40 * s, y - 40 * s, s * .9, view='back', legs=False, arms=((24, 40), (24, 40)),
                                **{**dict(skin='#eab894'), **kid})[0])
            g.append(rect(x - 190 * s, y - 70 * s, 380 * s, 34 * s, '#b88a5a', rx=4) + rect(x - 180 * s, y - 36 * s, 360 * s, 80 * s, '#8a5d3b')
                     + rect(x - 175 * s, y + 40 * s, 16 * s, 120 * s, '#555') + rect(x + 159 * s, y + 40 * s, 16 * s, 120 * s, '#555'))
    if dark:
        g.append(rect(0, 0, VW, VH, '#05070d', extra=f'opacity="{dark:.2f}"'))
    return ''.join(g)


def board_close(T, focus, k, red=0.0):
    """Крупно доска: текст мелом, рука учителя с мелом сбоку."""
    prog = board_progress(T)
    g = [rect(-400, -600, 1880, 2800, '#5b3a22'), rect(-300, -500, 1680, 2900, 'url(#board)')]
    for i in range(60):  # разводы мела
        x, y = (i * 397) % 1300 - 100, 260 + (i * 211) % 1180
        g.append(f'<ellipse cx="{x}" cy="{y}" rx="{80 + i % 5 * 30}" ry="18" fill="#fff" opacity=".035" transform="rotate({i * 13 % 30 - 15} {x} {y})"/>')
    g.append(board_text(prog, 40, 400, 108, 160, red))
    # кончик текущей строки: рука с мелом
    if focus is not None and prog[focus] < len(BOARD_LINES[focus]) and prog[focus] > 0:
        w = 40 + prog[focus] * 52 * (1.08 if focus == 0 else 1)
        y = 400 + focus * 160
        g.append(f'<g transform="translate({w + 30:.0f} {y - 20}) rotate({-20 + 8 * math.sin(T * 11):.1f})">'
                 f'<rect x="-18" y="0" width="36" height="420" rx="18" fill="#3a3d44" filter="url(#ol)"/>'
                 f'<circle cx="0" cy="0" r="26" fill="#d9cfc4" filter="url(#ol)"/><rect x="-6" y="-44" width="12" height="40" fill="#f5f5f0" rx="3"/></g>')
    cy = 400 + (focus or 0) * 160 - 40
    return cam(''.join(g), 540, lerp(cy + 60, cy, ease(k)) + 120, lerp(1.0, 1.08, k))


# ---------------------------------------------------------------- герой за последней партой (вид спереди)

def back_wall(crack=0.0, letter=0.0):
    g = [rect(0, 0, VW, VH, 'url(#wall)'), rect(0, 1150, VW, 770, '#5f7f6a'), rect(0, 1140, VW, 18, '#4a6656')]
    g.append('<path d="M760,300 l30,80 l-20,60 l40,90" stroke="#b8aa8a" stroke-width="4" fill="none"/>'
             '<path d="M200,900 l40,30 l10,60" stroke="#b8aa8a" stroke-width="3" fill="none"/>')
    for i in range(18):
        x, y = (i * 233) % 1080, 120 + (i * 157) % 1000
        g.append(f'<circle cx="{x}" cy="{y}" r="{3 + i % 4}" fill="#b5a888" opacity=".5"/>')
    if letter:
        g.append(f'<text x="560" y="720" {HAND} font-size="150" fill="#fff" opacity="{.35 * letter:.2f}" filter="url(#chalk)">С</text>')
    return ''.join(g)


def hero_desk(t, mood, look, write=0.0, z=1.0, cy=1180, wall_k=0.0, letter=0.0):
    hw = math.sin(t * 12) * 6 * write
    g = [rect(-600, -600, 2280, 3200, '#8a5d3b'), back_wall(letter=letter)]
    g.append(f'<rect x="-600" y="1480" width="2280" height="1000" fill="url(#plank)"/>')
    g.append(hero(540, 1820, 1.25, t, mood, look, arms=((30, 60 + hw), (26, 64 - hw)), legs=False, head_tilt=8 * write))
    g.append(rect(120, 1380, 840, 46, '#b88a5a', rx=6) + rect(140, 1426, 800, 900, '#7a4e2e'))
    g.append(f'<g transform="translate(440 1340) rotate(-4)">{rect(0, 0, 220, 54, "#f6f1e3", extra="stroke=\"#c9bfa6\" stroke-width=\"3\"")}'
             f'<line x1="110" y1="0" x2="110" y2="54" stroke="#c9bfa6" stroke-width="3"/></g>')
    return cam(''.join(g), 540, cy, z)


# ---------------------------------------------------------------- комната ночью

def bedroom(t, mood, look, ghost=0.0, z=1.0, cy=1150, dx=0, phone=False, flick=1.0):
    g = [rect(-600, -600, 2280, 3200, '#2a2230')]
    g.append(rect(-600, -600, 2280, 1980, '#34334a'))
    for i in range(14):  # обои
        g.append(f'<path d="M{i * 80},0 V1380" stroke="#3b3a55" stroke-width="14" opacity=".6"/>')
    g.append(rect(90, 260, 300, 420, 'url(#night)', extra='stroke="#5b4a3a" stroke-width="16"') + rect(232, 260, 14, 420, '#5b4a3a')
             + '<circle cx="320" cy="360" r="40" fill="#f2efe0"/><circle cx="320" cy="360" r="140" fill="url(#moon)"/>')
    for i in range(6):
        g.append(f'<circle cx="{120 + i * 45}" cy="{450 + (i * 37) % 120}" r="2.5" fill="#fff" opacity=".7"/>')
    g.append(f'<rect x="0" y="0" width="1080" height="1920" fill="url(#lamp)" opacity="{.55 * flick:.2f}" transform="translate(-60 260) scale(1.1 .9)"/>')
    # дверь в тёмный коридор
    g.append(rect(700, 300, 300, 1080, '#4a3a2e') + rect(720, 320, 260, 1060, '#08080c'))
    if ghost > 0:
        gx, gs = lerp(850, 650, ghost), lerp(.9, 1.6, ghost)
        gp = person(gx, lerp(1380, 1760, ghost), gs, faceless=True, legs=ghost < .5, arms=((4, 2), (4, 2)), outline=False, **TEACH)[0]
        gp = f'<g opacity="{min(1, ghost * 2.5):.2f}">{gp}</g>'
        if ghost <= .6:
            g.append(gp)
    g.append(rect(705, 300, 300, 1080, 'none', extra='stroke="#5b4a3a" stroke-width="14"'))
    if ghost > .6:
        g.append(gp)
    arms = ((40, 120), (40, 120)) if phone else ((32, 62), (32, 62))
    g.append(hero(470, 1880, 1.3, t, mood, look, arms=arms, legs=False, head_tilt=-4 if phone else 6))
    if phone:
        g.append(f'<g transform="translate(470 1270) rotate(-8)">{rect(-60, -100, 120, 200, "#111", rx=16)}{rect(-50, -88, 100, 170, "#cfe6ff", rx=8, extra="opacity=\".9\"")}</g>')
    g.append(rect(-600, 1560, 2280, 60, '#6b4a2e') + rect(-600, 1620, 2280, 900, '#4e3420'))
    g.append(f'<g transform="translate(120 1420)">{rect(0, 120, 40, 20, "#333")}<path d="M20,120 L60,30 L120,0" stroke="#333" stroke-width="10" fill="none"/>'
             f'<path d="M90,-20 L170,-10 L150,40Z" fill="#c9a24a"/><circle cx="150" cy="30" r="12" fill="#fff6c8"/></g>')
    g.append(f'<g transform="translate(560 1520) rotate(3)">{rect(0, 0, 300, 60, "#f6f1e3")}<line x1="150" y1="0" x2="150" y2="60" stroke="#c9bfa6" stroke-width="3"/></g>')
    if flick < 1:
        g.append(rect(-600, -600, 2280, 3200, '#000', extra=f'opacity="{(1 - flick) * .6:.2f}"'))
    return cam(''.join(g), 540 + dx, cy, z)


# ---------------------------------------------------------------- тетрадь

NB = ['Стихотворение выучить', 'Задачи на стр. 40', 'Абзац пересказать', 'Диктант подготовить', 'Изложение написать']


def notebook(T, k, circles, big, shake=0):
    g = [rect(0, 0, VW, VH, '#2b2118'), '<circle cx="540" cy="900" r="800" fill="url(#lamp)"/>']
    g.append(f'<g transform="translate({540 + shake:.0f} 980) rotate({lerp(-8, -3, ease(k)):.2f})" filter="url(#sh)">')
    g.append(rect(-440, -640, 880, 1280, '#f6f1e3', rx=8))
    for i in range(18):
        g.append(f'<line x1="-440" y1="{-560 + i * 68}" x2="440" y2="{-560 + i * 68}" stroke="#a9c4e0" stroke-width="3"/>')
    g.append('<line x1="-330" y1="-640" x2="-330" y2="640" stroke="#e8a0a0" stroke-width="4"/>')
    g.append(f'<text x="-300" y="-500" {HAND} font-size="76" fill="#1d2b4a">Домашнее задание:</text>')
    for i, ln in enumerate(NB):
        y = -364 + i * 136
        g.append(f'<text x="-300" y="{y}" {HAND} font-size="80" fill="#1d2b4a">{ln}</text>')
        c = circles[i]
        if c > 0:
            r = 46
            L = 2 * math.pi * r
            g.append(f'<circle cx="-280" cy="{y - 24}" r="{r}" fill="none" stroke="#d42a20" stroke-width="7" stroke-dasharray="{L * c:.0f} {L}" '
                     f'transform="rotate(-100 -280 {y - 24})"/>')
    if big > 0:
        s = lerp(2.2, 1.0, ease(big / .5))
        g.append(f'<g transform="translate(60 470) rotate(-6) scale({s:.3f})" opacity="{min(1, big * 3):.2f}">'
                 f'<text x="0" y="0" {HAND} font-size="230" fill="#d42a20" text-anchor="middle">СЗАДИ</text>'
                 f'<path d="M-280,40 Q0,70 280,30" stroke="#d42a20" stroke-width="10" fill="none"/></g>')
    g.append('</g>')
    # ручка
    g.append(f'<g transform="translate(860 1500) rotate(35)">{rect(-14, -260, 28, 300, "#1e3a8a", rx=10)}<path d="M-14,40 L0,90 L14,40Z" fill="#d8c8a0"/></g>')
    return ''.join(g)


def letters_row(T):
    ws = B['letters']['words']; L = 'СЗАДИ'
    g = []
    for i, (w, s, e) in enumerate(ws[:5]):
        if T >= s:
            k = ease((T - s) / .2)
            g.append(f'<g transform="translate({220 + i * 160} 250) scale({lerp(1.6, 1, k):.2f})">'
                     f'<rect x="-66" y="-90" width="132" height="132" rx="16" fill="#fff" stroke="#141218" stroke-width="6" filter="url(#sh)"/>'
                     f'<text y="22" {FONT} font-size="100" fill="#d42a20" text-anchor="middle">{L[i]}</text></g>')
    return ''.join(g)


# ---------------------------------------------------------------- телефон

def phone_scene(T, key, lt):
    g = [rect(0, 0, VW, VH, '#141320'), '<circle cx="300" cy="400" r="600" fill="url(#lamp)" opacity=".5"/>']
    g.append(f'<g filter="url(#blur)">{rect(700, 200, 300, 1000, "#08080c")}{rect(0, 1500, 1080, 420, "#3a2a20")}</g>')
    ph = [f'<g transform="translate(540 1000) rotate(-3)">', rect(-330, -640, 660, 1280, '#0e0e12', rx=70, extra='filter="url(#sh)"'),
          rect(-306, -612, 612, 1224, '#17181d', rx=52)]
    ph.append(f'<text x="-240" y="-560" {FONT} font-size="30" fill="#ddd">{"21:47" if T < B["nowrite"]["start"] else "21:48"}</text>'
              f'<rect x="200" y="-584" width="50" height="24" rx="5" fill="none" stroke="#ddd" stroke-width="3"/><rect x="204" y="-580" width="30" height="16" fill="#ddd"/>')
    ph.append(rect(-306, -530, 612, 120, '#22242b') + '<circle cx="-226" cy="-470" r="38" fill="#4a6fa5"/>'
              + f'<text x="-226" y="-458" {FONT} font-size="36" fill="#fff" text-anchor="middle">У</text>'
              + f'<text x="-170" y="-478" {FONT} font-size="38" fill="#fff">Учитель</text>'
              + f'<text x="-170" y="-438" font-family="Inter" font-size="26" fill="#7ac37a">в сети</text>')
    q = 'Что значит «сзади»?'
    a = B['ask']
    n = len(q) if key != 'ask' else int(len(q) * max(0, min(1, (lt - .3) / (a['dur'] * .7))))
    if key == 'ask' and n < len(q):  # набираем в поле ввода
        ph.append(rect(-280, 470, 560, 90, '#2a2c33', rx=45) + f'<text x="-240" y="528" font-family="Inter" font-size="34" fill="#fff">{q[:n]}|</text>')
    else:
        ph.append(rect(-280, 470, 560, 90, '#2a2c33', rx=45) + '<text x="-240" y="528" font-family="Inter" font-size="34" fill="#777">Сообщение</text>')
        ph.append(rect(-40, -360, 310, 90, '#2f7a4a', rx=26) + f'<text x="-18" y="-302" font-family="Inter" font-weight="600" font-size="31" fill="#fff">{q}</text>')
    if key == 'reply' or (key == 'ask' and n == len(q) and False):
        d = int(lt * 3) % 3 + 1
        ph.append(rect(-270, -230, 170, 80, '#2a2c33', rx=26) + ''.join(f'<circle cx="{-230 + i * 42}" cy="-190" r="11" fill="#bbb" opacity="{1 if i < d else .3}"/>' for i in range(3)))
        ph.append(f'<text x="-170" y="-410" font-family="Inter" font-size="24" fill="#aaa">печатает…</text>')
    if key in ('nowrite', 'closed', 'who'):
        k = ease(lt / .25) if key == 'nowrite' else 1
        ph.append(f'<g opacity="{k:.2f}" transform="translate(0 {20 * (1 - k):.0f})">' + rect(-270, -230, 470, 200, '#2a2c33', rx=26)
                  + ''.join(f'<text x="-240" y="{-176 + i * 48}" font-family="Inter" font-weight="600" font-size="34" fill="#fff">{s}</text>'
                            for i, s in enumerate(['Я ничего не писал', 'на доске. Сегодня', 'урока не было.'])) + '</g>')
    if key in ('closed',):
        k = ease(lt / .25)
        ph.append(f'<g opacity="{k:.2f}">' + rect(-270, 0, 470, 90, '#2a2c33', rx=26)
                  + f'<text x="-240" y="58" font-family="Inter" font-weight="600" font-size="34" fill="#fff">Школа закрыта на карантин.</text></g>')
    ph.append('</g>')
    g.append(''.join(ph))
    # большой палец
    g.append(f'<g transform="translate(850 1560) rotate(-35)" filter="url(#ol)"><rect x="-60" y="-40" width="120" height="400" rx="56" fill="#e2ad88"/>'
             f'<rect x="-40" y="-30" width="80" height="70" rx="30" fill="#f0c4a6"/></g>')
    return ''.join(g)


# ---------------------------------------------------------------- субтитры (слова, подсветка текущего) и чипы

WORDS = [(w, s, e, b['key']) for b in BEATS for (w, s, e) in b['words']]


def subtitle(T):
    cur = [b for b in BEATS if b['start'] <= T < b['start'] + b['dur'] + .01]
    if not cur or cur[0]['key'] in ('q',):
        return ''
    ws = cur[0]['words']
    # кусок по 3 слова вокруг текущего
    i = max([j for j, (w, s, e) in enumerate(ws) if s <= T] or [0])
    a = (i // 3) * 3
    ch = ws[a:a + 3]
    tot = sum(len(w) for w, _, _ in ch)
    size = min(84, int(1560 / (tot + len(ch))))
    spans = ' '.join(f'<tspan fill="{"#ffd633" if a + j == i else "#ffffff"}">{w.upper()}</tspan>' for j, (w, _, _) in enumerate(ch))
    return (f'<text x="540" y="1720" {FONT} font-size="{size}" text-anchor="middle" stroke="#000" stroke-width="14" paint-order="stroke" '
            f'stroke-linejoin="round" xml:space="preserve">{spans}</text>')


def chip(text):
    w = len(text) * 27 + 60
    return (f'<g transform="translate(60 130)" filter="url(#sh)"><rect x="0" y="-48" width="{w}" height="72" rx="14" fill="#fff" stroke="#141218" stroke-width="5"/>'
            f'<text x="30" y="2" {FONT} font-size="40" fill="#141218">{text}</text></g>')


CHIPS = {'intro': 'УРОК 5 · 4 «Б»', 'fine': 'ПОСЛЕДНЯЯ ПАРТА', 'home': 'ДОМА · 21:40', 'desk': 'ПОСЛЕДНЯЯ ПАРТА', 'wall': 'ЗА СПИНОЙ',
         'ask': '21:47', 'who': 'КТО ЭТО БЫЛ?', 'breath': '21:49'}


# ---------------------------------------------------------------- кадр

def frame(T):
    b = next((x for x in reversed(BEATS) if T >= x['start']), BEATS[0])
    key, lt = b['key'], T - b['start']; k = min(1, lt / max(.1, b['dur']))
    shake = 0
    if key == 'intro':
        body = cam(classroom(T), 540, 900, lerp(1.0, 1.12, ease(k)))
    elif key in ('i1', 'i2', 'i3', 'i4', 'i5'):
        body = board_close(T, LINE_BEATS.index(key), k)
    elif key == 'fine':
        body = hero_desk(T, 'tired', (0, 2), write=1, z=lerp(1.45, 1.55, k), cy=1360)
    elif key == 'home':
        body = bedroom(T, 'calm', (0, 2), z=lerp(1.0, 1.15, ease(k)), cy=1200)
    elif key in ('first', 'letters', 'szadi'):
        circ = [0] * 5
        if key != 'first':
            for i, (w, s, e) in enumerate(B['letters']['words'][:5]):
                circ[i] = ease((T - s) / .35)
        big = (T - B['szadi']['start']) if key == 'szadi' else 0
        shake = 14 * math.sin(T * 60) * max(0, 1 - big / .5) if key == 'szadi' else 0
        body = notebook(T, k if key == 'first' else 1, circ, big, shake) + (letters_row(T) if key != 'first' else '')
        if key == 'szadi':
            body += rect(0, 0, VW, VH, '#c0101a', extra=f'opacity="{.25 * max(0, 1 - big / .8):.2f}"')
    elif key == 'desk':
        body = hero_desk(T, 'worried', (-4, 0), z=lerp(1.0, 1.12, k), cy=1180)
    elif key == 'wall':
        body = cam(back_wall(letter=ease((k - .4) / .5)), 600, 700, lerp(1.0, 1.25, ease(k)))
    elif key in ('ask', 'reply', 'nowrite', 'closed'):
        z = lerp(1.0, 1.05, k) if key != 'closed' else lerp(1.05, 1.3, ease(k))
        body = cam(phone_scene(T, key, lt), 540, 1000 if key != 'closed' else lerp(1000, 1030, k), z)
    elif key == 'who':
        fl = .35 + (.25 if int(T * 7) % 6 == 0 else 0)
        body = cam(classroom(T, dark=1 - fl - .2, red=ease(k * 2), write=False), 540, 700, lerp(1.15, 1.6, ease(k)))
    elif key == 'breath':
        fl = .55 if int(T * 9) % 7 == 0 else 1
        body = bedroom(T, 'scared', (-6, 0), ghost=ease((k - .2) / .7), z=lerp(1.0, 1.12, k), cy=1150, flick=fl)
    else:  # q
        kk = ease(lt / 2.0)
        body = bedroom(T, 'scared', (-6, 1), ghost=1, z=lerp(1.35, 1.5, kk), cy=lerp(1140, 1110, kk), dx=45)
        tk = ease((lt - .3) / .4)
        body += (f'<g opacity="{tk:.2f}"><text x="540" y="420" {FONT} font-size="86" fill="#fff" text-anchor="middle" stroke="#000" stroke-width="14" paint-order="stroke">А ТЫ БЫ</text>'
                 f'<text x="540" y="530" {FONT} font-size="86" fill="#ffd633" text-anchor="middle" stroke="#000" stroke-width="14" paint-order="stroke">ОБЕРНУЛСЯ?</text></g>'
                 f'<image x="465" y="110" width="150" height="146" opacity="{ease((lt - 1) / .4):.2f}" href="data:image/png;base64,{LOGO}"/>'
                 f'<text x="540" y="1730" {FONT} font-size="46" fill="#fff" text-anchor="middle" opacity="{ease((lt - 1.2) / .4):.2f}" stroke="#000" stroke-width="10" paint-order="stroke">ПИШИ В КОММЕНТАРИЯХ 👇</text>')
    if key in ('home', 'breath', 'q', 'who', 'wall', 'desk'):
        body += rect(0, 0, VW, VH, 'url(#vig)', extra='opacity=".8"')
    if shake:
        body = f'<g transform="translate({shake:.1f} {shake * .6:.1f})">{body}</g>'
    if lt < .12 and key != 'intro':
        body += rect(0, 0, VW, VH, '#fff', extra=f'opacity="{.25 * (1 - lt / .12):.2f}"')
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
    sh(f'cd "{VID}" && mkdir -p out && python3 audio.py')
    sh(f'ffmpeg -y -v error -framerate {FPS} -i "{OUT}/frames/f_%05d.jpg" -i "{VID}/out/audio.wav" -c:v libx264 -preset slow -crf 24 -tune animation '
       f'-pix_fmt yuv420p -af loudnorm=I=-14:TP=-1.5:LRA=11 -ar 44100 -c:a aac -b:a 160k -shortest -movflags +faststart "{OUT}/video.mp4"')
    print('ok →', OUT + '/video.mp4')
