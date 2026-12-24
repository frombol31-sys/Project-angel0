"""Часть 1 в стиле «Тёмный сериал» (поверх сцен 2.5D-версии: крупные планы, HUD, штампы, красные субтитры) → out_serial/video.mp4. Персонажи — ../../doska/v25/chars.py.
Запуск из этой папки:  python3 build.py — кадры, звук, сборка → out/video.mp4;  python3 build.py stills [t1,t2…] — пробные кадры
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
        '<linearGradient id="board" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#2f5641"/><stop offset="1" stop-color="#22402f"/></linearGradient>'
        '<radialGradient id="scrglow" cx=".5" cy=".4" r=".5"><stop offset="0" stop-color="#cfe0ff" stop-opacity=".9"/><stop offset="1" stop-color="#cfe0ff" stop-opacity="0"/></radialGradient>'
        '<radialGradient id="redv" cx=".5" cy=".5" r=".7"><stop offset=".5" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".55"/></radialGradient>'
        '<radialGradient id="redglow" cx=".5" cy=".4" r=".5"><stop offset="0" stop-color="#ff5a4a" stop-opacity=".8"/><stop offset="1" stop-color="#ff5a4a" stop-opacity="0"/></radialGradient>'
        '<filter id="grain0"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" seed="1"/><feColorMatrix values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 1.2 0"/></filter>'
        '<filter id="grain1"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" seed="8"/><feColorMatrix values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 1.2 0"/></filter>'
        '<filter id="grain2"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" seed="15"/><feColorMatrix values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 1.2 0"/></filter>'
        '<filter id="grain3"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" seed="22"/><feColorMatrix values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 1.2 0"/></filter>'
        '<filter id="grain4"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" seed="29"/><feColorMatrix values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 1.2 0"/></filter>'
        '<filter id="grain5"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" seed="36"/><feColorMatrix values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 1.2 0"/></filter>'
        '<filter id="worn"><feTurbulence type="fractalNoise" baseFrequency=".08" numOctaves="2" seed="3" result="n"/><feColorMatrix in="n" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -1.3 1.55" result="m"/><feComposite in="SourceGraphic" in2="m" operator="in"/></filter>'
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



def sticker(text, x, y, k, size=56, fill='#ffd633', col='#141218', rot=-4):
    if k <= 0:
        return ''
    sc = 1.25 - .25 * ease(k)
    w = int(len(text) * size * .72 + 70)
    return (f'<g transform="translate({x} {y}) rotate({rot}) scale({sc:.3f})" opacity="{min(1, k * 2):.2f}" filter="url(#sh)">'
            f'<rect x="{-w / 2}" y="{-size * .95:.0f}" width="{w}" height="{size * 1.4:.0f}" rx="20" fill="{fill}" stroke="#141218" stroke-width="5"/>'
            f'<text y="{size * .28:.0f}" {FONT} font-size="{size}" fill="{col}" text-anchor="middle">{text}</text></g>')


HERO = dict(skin='#eab894', hair='#4a2c1a', style='boy', top='#3a5a8a')
MOM = dict(skin='#f0c8a4', hair='#6a3a20', style='long', top='#8a4a6a', collar='suit')
KIDS = [dict(hair='#2a1a10', top='#d0604a'), dict(hair='#c9a15a', top='#4a90c0', skin='#f0c8a4'), dict(hair='#151515', top='#9a6ad0', skin='#c99470'),
        dict(hair='#b0702a', top='#e8b84a', style='long', skin='#f2cfb0')]
MONO = 'font-family="DejaVu Sans Mono, monospace" font-weight="700"'
EMO = 'font-family="Noto Color Emoji"'


def wt(key, i):
    ws = B[key]['words']; return ws[min(i, len(ws) - 1)][1]


def hero(x, y, s, t, mood='calm', look=(0, 0), **kw):
    return person(x, y, s, mood=mood, look=look, blink=blink(t) and mood != 'scared', **{**HERO, **kw})[0]


# ---------------------------------------------------------------- экран (свои координаты 800×500)
def cursor(x, y, click=0.0):
    g = ''
    if click > 0:
        g = f'<circle cx="{x}" cy="{y}" r="{10 + 30 * click:.0f}" fill="none" stroke="#ffd633" stroke-width="5" opacity="{1 - click:.2f}"/>'
    return g + (f'<path transform="translate({x:.0f} {y:.0f}) scale(1.5)" d="M0,0 L0,26 L7,20 L12,31 L17,29 L12,18 L21,18Z" fill="#fff" stroke="#000" stroke-width="2.5" stroke-linejoin="round"/>')


def scr_game(t):
    g = [rect(0, 0, 800, 500, '#7ec8f0'), rect(620, 50, 70, 70, '#fff3a0')]
    for i, cx in enumerate((80, 300, 520)):
        x = (cx + t * 20) % 900 - 100
        g.append(rect(x, 80 + i * 20, 120, 30, '#ffffff', extra='opacity=".85"'))
    hs = [5, 5, 6, 6, 7, 7, 6, 5, 5, 4, 4, 5, 6, 6, 5, 5]
    for i, h in enumerate(hs):
        x = i * 50
        y = 500 - h * 40
        g.append(rect(x, y, 50, 14, '#5fbf4a') + rect(x, y + 14, 50, 500, '#8a5a34'))
        for j in range(1, h):
            g.append(rect(x, y + j * 40, 50, 2, '#6e4628'))
    g.append(rect(400, 140, 40, 120, '#6e4628') + rect(350, 80, 140, 80, '#3f8f3a') + rect(380, 50, 80, 40, '#3f8f3a'))
    return ''.join(g)


def scr_search(t, k):
    q = 'майнкрафт скачать бесплатно'
    n = int(len(q) * max(0, min(1, k)))
    car = '|' if (t * 2) % 1 < .5 else ''
    return (rect(0, 0, 800, 500, '#f4f6fa') + rect(0, 0, 800, 44, '#dfe3ea') + f'<circle cx="24" cy="22" r="8" fill="#e0605a"/><circle cx="48" cy="22" r="8" fill="#e8c04a"/>'
            + f'<text x="400" y="190" {FONT} font-size="54" fill="#3a6ad0" text-anchor="middle">Поиск</text>'
            + rect(110, 230, 580, 64, '#fff', rx=32, extra='stroke="#b9c2d0" stroke-width="3"')
            + f'<text x="140" y="273" font-family="Inter, Arial" font-size="27" fill="#222">{q[:n]}{car}</text>')


def scr_site(t, lt, click_t):
    g = [rect(0, 0, 800, 500, '#16181f'), rect(0, 0, 800, 40, '#2a2d36'),
         f'<text x="20" y="28" {MONO} font-size="20" fill="#9aa">🔓 free-gamez-download.ru/top/blocks</text>'.replace('🔓', ''),
         f'<text x="400" y="92" {FONT} font-size="34" fill="#fff" text-anchor="middle">ВСЕ ИГРЫ БЕСПЛАТНО!!!</text>']
    fl = (t * 3) % 1 < .5
    g.append(rect(20, 120, 150, 340, '#c0392b' if fl else '#e67e22') + f'<text x="95" y="250" {FONT} font-size="26" fill="#fff" text-anchor="middle">ТЫ</text>'
             f'<text x="95" y="290" {FONT} font-size="26" fill="#fff" text-anchor="middle">ВЫИГРАЛ</text><text x="95" y="330" {FONT} font-size="40" fill="#fff" text-anchor="middle">!!!</text>')
    g.append(rect(630, 120, 150, 340, '#8e44ad') + f'<text x="705" y="280" {FONT} font-size="24" fill="#fff" text-anchor="middle">КЛИКНИ</text>'
             f'<text x="705" y="310" {FONT} font-size="24" fill="#ffd633" text-anchor="middle">СЮДА ➜</text>')
    # коробка игры — блок
    g.append(poly([(400, 125), (470, 160), (400, 195), (330, 160)], '#5fbf4a') + poly([(330, 160), (400, 195), (400, 275), (330, 240)], '#8a5a34')
             + poly([(470, 160), (400, 195), (400, 275), (470, 240)], '#6e4628'))
    pr = click_t is not None and lt >= click_t
    bc = '#1f8f3a' if pr else ('#2ecc55' if (t * 2) % 1 < .6 else '#3ee06a')
    g.append(rect(200, 300, 400, 90, bc, rx=16, extra='stroke="#0b4a1c" stroke-width="5"')
             + f'<text x="400" y="358" {FONT} font-size="34" fill="#fff" text-anchor="middle">⬇ СКАЧАТЬ БЕСПЛАТНО</text>'
             + f'<text x="400" y="430" {FONT} font-size="24" fill="#2ecc55" text-anchor="middle">✔ БЕЗ ВИРУСОВ ✔ 100% ✔</text>')
    if pr:
        p = min(1, (lt - click_t) / .8)
        g.append(rect(250, 450, 300 * p, 14, '#ffd633', rx=7))
    # курсор
    if click_t is None:
        cx, cy = 560, 470
        ck = 0
    else:
        m = ease((lt - (click_t - 1.6)) / 1.3)
        cx, cy = lerp(700, 420, m), lerp(470, 350, m)
        ck = max(0, min(1, (lt - click_t) / .35)) if lt >= click_t else 0
    g.append(cursor(cx, cy, ck))
    return ''.join(g)


def file_icon(x, y, kind, label, hl=0.0):
    g = ''
    if hl:
        g += rect(x - 80, y - 70, 160, 170, '#cfe3ff', rx=8, extra=f'opacity="{hl:.2f}" stroke="#6a9ae0" stroke-width="3"')
    if kind == 'dir':
        g += rect(x - 50, y - 40, 100, 70, '#e8c04a', rx=6) + rect(x - 50, y - 50, 44, 16, '#e8c04a', rx=4)
    elif kind == 'exe':
        g += (poly([(x, y - 50), (x + 45, y - 28), (x, y - 6), (x - 45, y - 28)], '#5fbf4a') + poly([(x - 45, y - 28), (x, y - 6), (x, y + 40), (x - 45, y + 18)], '#8a5a34')
              + poly([(x + 45, y - 28), (x, y - 6), (x, y + 40), (x + 45, y + 18)], '#6e4628'))
    else:
        g += rect(x - 38, y - 50, 76, 92, '#fff', rx=4, extra='stroke="#889" stroke-width="3"') + ''.join(
            f'<path d="M{x - 26},{y - 30 + i * 15} H{x + 26}" stroke="#99a" stroke-width="4"/>' for i in range(5))
    return g + f'<text x="{x}" y="{y + 80}" font-family="Inter, Arial" font-size="21" fill="#222" text-anchor="middle">{label}</text>'


def scr_folder(t, lt, dur):
    g = [rect(0, 0, 800, 500, '#eef1f6'), rect(0, 0, 800, 50, '#3a4a6a'),
         f'<text x="24" y="34" font-family="Inter, Arial" font-weight="700" font-size="24" fill="#fff">🗜 game_full_FREE.zip</text>']
    a = ease((lt - 1.0) / .6); b = ease((lt - 2.6) / .7)
    hl_read = a * (1 - b)
    sel = lt > 3.6
    g.append(file_icon(160, 200, 'dir', 'data') + file_icon(400, 200, 'exe', 'Game.exe', .9 if sel else 0) + file_icon(640, 200, 'txt', 'Прочти меня.txt', hl_read))
    cx = lerp(lerp(lerp(420, 640, a), 420, b), 400, 0)
    cy = lerp(lerp(450, 230, a), 220, b)
    ck = max(0, min(1, (lt - 3.6) / .35)) if lt > 3.6 else 0
    g.append(cursor(cx, cy, ck))
    return ''.join(g)


def scr_load(t, p):
    g = [rect(0, 0, 800, 500, '#101418')]
    for i in range(16):  # блочный пол
        g.append(rect(i * 50, 430, 50, 14, '#3f8f3a') + rect(i * 50, 444, 50, 60, '#5a3a22'))
    pc = int(p * 99)
    g.append(f'<text x="400" y="200" {FONT} font-size="40" fill="#fff" text-anchor="middle">ЗАГРУЗКА МИРА…</text>'
             + rect(150, 250, 500, 40, '#2a2f36', extra='stroke="#fff" stroke-width="4"') + rect(156, 256, 488 * p, 28, '#5fbf4a')
             + f'<text x="400" y="350" {MONO} font-size="40" fill="#ffd633" text-anchor="middle">{pc}%</text>')
    if p >= .99 and (t * 7) % 1 < .3:  # подёргивание
        g.append(rect(0, 120 + (t * 997) % 300, 800, 10, '#fff', extra='opacity=".5"'))
    return ''.join(g)


def scr_face(t, w=1.0, k=1.0, sm=1.0, text='', tk=0.0):
    g = [rect(0, 0, 800, 500, '#b3121a' if (k > .02 or sm > 0) else '#000'), f'<rect width="800" height="500" fill="url(#redv)"/>' if (k > .02 or sm > 0) else '']
    if k > 0:
        bl = ((t + .3) % 4.1) < .13
        ry = 3 if bl else 40 * k
        for x in (310, 490):
            g.append(f'<ellipse cx="{x}" cy="190" rx="{40 * k:.1f}" ry="{ry:.1f}" fill="#000"/>')
    if sm > 0:
        hw = 95 * w
        d = 40 + 45 * (w - 1) if w > 1 else 40
        L = 2 * hw + 40
        g.append(f'<path d="M{400 - hw:.0f},300 Q400,{300 + d * 1.6:.0f} {400 + hw:.0f},300" fill="none" stroke="#000" stroke-width="16" stroke-linecap="round" '
                 f'stroke-dasharray="{L:.0f}" stroke-dashoffset="{L * (1 - sm):.0f}"/>')
    if text:
        n = int(len(text) * max(0, min(1, tk)))
        g.append(f'<text x="400" y="450" {MONO} font-size="48" fill="#000" text-anchor="middle">{text[:n]}</text>')
    return ''.join(g)


NOTE = [('Если компьютер заговорил с тобой —', 2, 6), ('не отвечай.', 7, 8), ('Но не выключай компьютер.', 9, 12), ('НИКОГДА.', 13, 13)]


def scr_note(T, blur2=0.0):
    g = [rect(0, 0, 800, 500, '#fdfbf2'), rect(0, 0, 800, 40, '#d8d4c4'),
         f'<text x="16" y="28" font-family="Inter, Arial" font-weight="700" font-size="20" fill="#333">Прочти меня.txt — Блокнот</text>']
    for i in range(10):
        g.append(f'<path d="M0,{90 + i * 46} H800" stroke="#b9cbe6" stroke-width="2"/>')
    g.append('<path d="M70,40 V500" stroke="#e8a0a0" stroke-width="3"/>')
    g.append(f'<text x="85" y="128" {HAND} font-size="42" fill="#1d2b4a">1.</text>')
    for j, (s, a, b) in enumerate(NOTE):
        t0 = wt('line1', a) - .1; t1 = wt('line1', b) + .25
        k = max(0, min(1, (T - t0) / max(.2, t1 - t0)))
        if k <= 0:
            continue
        n = max(1, int(len(s) * k))
        col = '#c0392b' if j == 3 else '#1d2b4a'
        g.append(f'<text x="125" y="{128 + j * 46}" {HAND} font-size="{46 if j == 3 else 40}" fill="{col}">{s[:n]}</text>')
        if j == 3 and k >= 1:
            g.append(f'<path d="M125,{128 + j * 46 + 10} q90,8 170,-2" stroke="#c0392b" stroke-width="5" fill="none"/>')
    if blur2 > 0:
        g.append(f'<g opacity="{blur2:.2f}"><text x="85" y="358" {HAND} font-size="42" fill="#1d2b4a">2.</text>'
                 f'<text x="125" y="358" {HAND} font-size="40" fill="#1d2b4a" filter="url(#blur)">Пока компьютер включён — оно</text>'
                 f'<text x="125" y="404" {HAND} font-size="40" fill="#1d2b4a" filter="url(#blur)">сидит внутри. Выключишь —</text></g>')
    return ''.join(g)


# ---------------------------------------------------------------- комната Артёма (вид из-за спины на монитор)
MX, MY, MW, MH = 540, 900, 540, 338


def monitor(screen, glow=1.0, gcol='#9ec4ff'):
    x0, y0 = MX - MW / 2, MY - MH / 2
    g = []
    if glow > 0:
        g.append(f'<ellipse cx="{MX}" cy="{MY}" rx="{MW * 1.1:.0f}" ry="{MH * 1.3:.0f}" fill="{gcol}" opacity="{.22 * glow:.2f}" filter="url(#blur)"/>')
    g.append(rect(MX - 30, MY + MH / 2, 60, 90, '#202228') + rect(MX - 110, MY + MH / 2 + 82, 220, 18, '#202228', rx=6))
    g.append(rect(x0 - 16, y0 - 16, MW + 32, MH + 32, '#16171c', rx=16, extra='stroke="#000" stroke-width="5"'))
    g.append(f'<svg x="{x0:.0f}" y="{y0:.0f}" width="{MW}" height="{MH}" viewBox="0 0 800 500" preserveAspectRatio="none">{screen}</svg>')
    g.append(rect(x0, y0, MW, MH, '#fff', extra='opacity=".04"'))
    return ''.join(g)


def speakers(wave=0.0, t=0.0):
    g = []
    for x in (MX - MW / 2 - 90, MX + MW / 2 + 30):
        g.append(rect(x, MY + 30, 60, 140, '#1e2026', rx=10, extra='stroke="#000" stroke-width="4"')
                 + f'<circle cx="{x + 30}" cy="{MY + 70}" r="14" fill="#33363e"/><circle cx="{x + 30}" cy="{MY + 125}" r="22" fill="#33363e"/>')
        if wave > 0:
            for i in range(3):
                kk = (t * 1.3 + i / 3) % 1
                sx = -1 if x < MX else 1
                cx = x + 30 + sx * (40 + kk * 120)
                g.append(f'<path d="M{cx:.0f},{MY + 60} q{sx * 30},40 0,80" stroke="#cfe0ff" stroke-width="6" fill="none" opacity="{wave * (1 - kk):.2f}"/>')
    return ''.join(g)


def room(T, screen, glow=1.0, gcol='#9ec4ff', hero_mood='calm', hero_on=True, wave=0.0, dark=0.0, hero_arms=((24, 70), (24, 70))):
    g = [rect(-600, -600, 2280, 3200, '#151a2c')]
    g.append(poly([(-600, -600), (160, 250), (920, 250), (1680, -600)], '#1b2034'))      # потолок
    g.append(poly([(-600, -600), (160, 250), (160, 1250), (-600, 2400)], '#1a2038'))     # левая стена
    g.append(poly([(1680, -600), (920, 250), (920, 1250), (1680, 2400)], '#1c223a'))     # правая стена
    g.append(rect(160, 250, 760, 1000, '#232a46'))                                       # задняя стена
    g.append(poly([(-600, 2400), (160, 1250), (920, 1250), (1680, 2400)], 'url(#plank)'))
    g.append(poly([(-600, 2400), (160, 1250), (920, 1250), (1680, 2400)], '#05070f', extra='opacity=".55"'))
    # окно с луной (левая стена)
    g.append(poly([(-120, 420), (90, 520), (90, 900), (-120, 960)], 'url(#night)', extra='stroke="#3a4060" stroke-width="12"'))
    g.append('<circle cx="-20" cy="560" r="26" fill="#e8eeff"/><circle cx="-20" cy="560" r="120" fill="url(#moon)"/>')
    # постер
    g.append(rect(700, 330, 160, 220, '#2f4a2c', extra='stroke="#111" stroke-width="5"') + rect(730, 450, 100, 60, '#5fbf4a') + rect(730, 470, 100, 40, '#8a5a34'))
    # кровать справа
    g.append(poly([(1680, 1500), (1000, 1380), (1000, 1520), (1680, 1760)], '#3a3f66') + poly([(1000, 1380), (1100, 1330), (1180, 1350), (1060, 1400)], '#d8dcef'))
    # стол
    g.append(poly([(150, 1080), (930, 1080), (1060, 1240), (20, 1240)], '#6e4a30') + rect(20, 1240, 1040, 40, '#4e3220') + rect(60, 1280, 40, 500, '#3e2818') + rect(980, 1280, 40, 500, '#3e2818'))
    # системный блок
    g.append(rect(880, 830, 120, 260, '#1e2026', rx=8, extra='stroke="#000" stroke-width="4"') + f'<circle cx="940" cy="880" r="12" fill="#4ab0ff" opacity="{.4 + .6 * glow:.2f}"/>')
    if glow > 0:  # свет экрана на комнату (сам экран остаётся чёрным)
        g.append(f'<ellipse cx="{MX}" cy="{MY + 300}" rx="900" ry="900" fill="url(#scrglow)" opacity="{.35 * glow:.2f}" style="mix-blend-mode:screen"/>')
    g.append(monitor(screen, glow, gcol) + speakers(wave, T))
    # клавиатура
    g.append(poly([(360, 1140), (720, 1140), (740, 1190), (340, 1190)], '#2a2c33') + poly([(780, 1150), (840, 1150), (845, 1185), (778, 1185)], '#2a2c33', extra='rx="10"'))
    if hero_on:
        # стул: ножка-газлифт и крестовина с колёсиками, ноги героя видны под сиденьем
        g.append(rect(318, 1850, 24, 230, '#2a2c33', extra='stroke="#0b0b10" stroke-width="4"')
                 + ''.join(f'<path d="M330,2085 L{330 + dx},{2100 + dy}" stroke="#2a2c33" stroke-width="22" stroke-linecap="round"/>'
                           f'<circle cx="{330 + dx}" cy="{2112 + dy}" r="16" fill="#111"/>' for dx, dy in ((-150, 10), (150, 10), (-80, 40), (80, 40))))
        g.append(person(330, 2150, 1.55, view='back', legs=True, arms=hero_arms, **HERO)[0])
        g.append(rect(170, 1790, 320, 58, '#24262d', rx=22, extra='stroke="#0b0b10" stroke-width="6"'))
    if dark:
        g.insert(-1, rect(-600, -600, 2280, 3200, '#000', extra=f'opacity="{dark:.2f}"'))
    return ''.join(g)


def face_cam(T, mood='scared', look=(0, 0), glow=1.0, extra='', head_tilt=0.0, arms=((8, 6), (8, 6)), z=1.0, hx=540, gcol='#9ec4ff', talkk=0.0):
    """Артём лицом к нам, подсвечен монитором снизу."""
    g = [rect(0, 0, 1080, 1920, '#161b2e'), rect(0, 1500, 1080, 420, '#0f1220')]
    g.append(poly([(60, 300), (360, 360), (360, 900), (60, 960)], 'url(#night)', extra='stroke="#2a3050" stroke-width="14"'))
    g.append(rect(700, 380, 200, 270, '#22342a', extra='stroke="#0a0a0a" stroke-width="5"') + rect(740, 530, 120, 70, '#3f7a34'))
    g.append(person(hx, 2480, 2.4, mood=mood, look=look, blink=blinking(T) and mood not in ('scared', 'oh'), legs=False, head_tilt=head_tilt, arms=arms, talk=talkk, **HERO)[0])
    g.append(rect(0, 0, 1080, 1920, '#0a1030', extra='opacity=".28"'))
    g.append(f'<ellipse cx="540" cy="1950" rx="900" ry="1000" fill="{gcol}" opacity="{.28 * glow:.2f}" style="mix-blend-mode:screen"/>')
    g.append(poly([(-40, 1760), (1120, 1760), (1120, 1920), (-40, 1920)], '#2a1c14') + rect(-40, 1752, 1160, 14, '#5a3a24'))
    g.append(extra)
    return cam(''.join(g), 540, 960, z)


def blinking(t, ph=0):
    return ((t + ph) % 3.7) < .12


# ---------------------------------------------------------------- дневные сцены
def day_wall(col='#efe3c4'):
    return (rect(-600, -600, 2280, 3200, col) + poly([(-600, 2600), (-600, 1500), (1680, 1500), (1680, 2600)], 'url(#plank)')
            + rect(-600, 1490, 2280, 16, '#8a6a4a'))


def thought(x, y, w, h, content, k=1.0):
    if k <= 0:
        return ''
    s = .6 + .4 * ease(k)
    return (f'<g transform="translate({x} {y}) scale({s:.3f})" opacity="{min(1, k * 2):.2f}" filter="url(#sh)">'
            f'<circle cx="{-w / 2 + 10}" cy="{h / 2 + 70}" r="22" fill="#fff" stroke="#141218" stroke-width="5"/>'
            f'<circle cx="{-w / 2 - 30}" cy="{h / 2 + 120}" r="13" fill="#fff" stroke="#141218" stroke-width="5"/>'
            f'<rect x="{-w / 2 - 20}" y="{-h / 2 - 20}" width="{w + 40}" height="{h + 40}" rx="40" fill="#fff" stroke="#141218" stroke-width="6"/>'
            f'<svg x="{-w / 2}" y="{-h / 2}" width="{w}" height="{h}" viewBox="0 0 800 500" preserveAspectRatio="none">{content}</svg></g>')


def s_want(T, lt, k):
    g = [day_wall('#e9dcb8'), rect(140, 260, 560, 360, 'url(#board)', extra='stroke="#8a5a30" stroke-width="16"'),
         f'<text x="200" y="360" {HAND} font-size="50" fill="#fff" opacity=".85">Тема: дроби</text>']
    g.append(person(400, 2300, 2.0, mood='worried', look=(5, -5), blink=blinking(T), legs=False, arms=((14, 10), (14, 10)), **HERO)[0])
    g.append(thought(760, 820, 420, 262, scr_game(T), ease(lt / .5)))
    return cam(''.join(g), 540, 960, lerp(1.0, 1.06, k))


def s_class(T, lt, k):
    g = [day_wall('#eadfbe'), rect(80, 300, 700, 380, 'url(#board)', extra='stroke="#8a5a30" stroke-width="16"')]
    for i in range(3):
        g.append(rect(820, 330 + i * 0, 0, 0, '#000'))
    # ребята за партой с ноутбуком
    xs = [150, 330, 510, 690]
    for i, x in enumerate(xs):
        g.append(person(x, 1620, .95, mood='smile', look=(0, 4), blink=blinking(T, i), talk=talk(T + i) if i % 2 else 0,
                        arms=((30, 70), (30, 70)), **{'skin': '#eab894', **KIDS[i]})[0])
    g.append(rect(40, 1240, 800, 30, '#d9a86a', rx=5) + rect(50, 1270, 780, 180, '#b07a44'))
    for x in (230, 610):
        g.append(poly([(x - 110, 1240), (x + 110, 1240), (x + 95, 1110), (x - 95, 1110)], '#2a2c33')
                 + f'<svg x="{x - 88}" y="1118" width="176" height="114" viewBox="0 0 800 500" preserveAspectRatio="none">{scr_game(T + x)}</svg>')
    g.append(person(900, 1900, 1.3, mood='worried', look=(-7, 1), blink=blinking(T, 2), legs=True, arms=((6, 4), (6, 4)), **HERO)[0])
    g.append(sticker('СЕРВЕР КЛАССА · 27 ИГРОКОВ', 440, 840, ease(lt / .4), 40, '#5fbf4a', '#fff', rot=-3))
    return cam(''.join(g), lerp(560, 600, k), 1100, lerp(1.0, 1.05, k))


def s_mom(T, lt, k):
    g = [day_wall('#e8dcc4'), rect(380, 300, 320, 420, '#bfe3ff', extra='stroke="#fff" stroke-width="18"') + rect(532, 300, 16, 420, '#fff')]
    g.append(rect(760, 600, 220, 900, '#f2f2ee', rx=16, extra='stroke="#bbb" stroke-width="5"'))
    on = wt('mom', 2) - .1 <= T
    g.append(person(320, 1900, 1.3, mood='smile', look=(5, 0), blink=blinking(T), talk=talk(T) if T < B['mom']['start'] + B['mom']['dur'] - .4 else 0,
                    arms=((14, 50), (10, 6)), **MOM)[0])
    g.append(person(790, 1940, 1.1, mood='oh' if on else 'calm', look=(-6, -2), blink=blinking(T, 1), arms=((8, 6), (8, 6)), **HERO)[0])
    g.append(sticker('«КУПИМ НА ДЕНЬ РОЖДЕНИЯ» 🎂', 540, 560, ease((lt - .5) / .35), 42, '#fff', '#141218', rot=-3))
    return cam(''.join(g), 540, 1100, lerp(1.0, 1.04, k))


def s_months(T, lt, k):
    g = [rect(-600, -600, 2280, 3200, '#e8dcc4')]
    g.append(f'<g filter="url(#sh)">' + rect(190, 330, 700, 900, '#fffdf6', rx=8) + rect(190, 330, 700, 150, '#c0392b', rx=8) + '</g>')
    g.append(f'<text x="540" y="430" {FONT} font-size="70" fill="#fff" text-anchor="middle">АВГУСТ</text>')
    for i in range(31):
        r, c = divmod(i + 3, 7)
        x, y = 240 + c * 92, 560 + r * 130
        g.append(f'<text x="{x + 20}" y="{y}" {FONT} font-size="40" fill="#555" text-anchor="middle">{i + 1}</text>')
        if i < 16:
            g.append(f'<path d="M{x - 5},{y - 40} l50,50 M{x + 45},{y - 40} l-50,50" stroke="#c0392b" stroke-width="5" opacity=".6"/>')
    g.append(f'<g opacity="{ease((lt - .3) / .4):.2f}"><text x="540" y="1420" {HAND} font-size="120" fill="#c0392b" text-anchor="middle" transform="rotate(-4 540 1420)">ещё 4 месяца…</text></g>')
    g.append(sticker('ДР — 17 ДЕКАБРЯ 🎂', 540, 250, ease((lt - .9) / .35), 46, '#ffd633', '#141218', rot=3))
    return cam(''.join(g), 540, 900, lerp(1.0, 1.1, ease(k)))


# ---------------------------------------------------------------- клавиатура (Эскейп, Альт+F4)
def keyboard(T, lt):
    def P(u, v):
        xl, xr = lerp(140, -60, v), lerp(940, 1140, v)
        return lerp(xl, xr, u), lerp(1000, 1700, v)
    g = [rect(0, 0, 1080, 1920, '#0d0f16'), poly([P(-.02, -.04), P(1.02, -.04), P(1.02, 1.05), P(-.02, 1.05)], '#202229', extra='stroke="#000" stroke-width="6"')]
    esc = wt('esc', 2) - .05; nothing1 = wt('esc', 3); alt = wt('esc', 4) - .05; nothing2 = wt('esc', 7)
    pressed = set()
    if esc <= T < esc + .35:
        pressed.add((0, 0))
    if alt <= T < alt + 1.1:
        pressed |= {(5, 2), (0, 4)}
    labels = {(0, 0): 'ESC', (0, 4): 'F4', (5, 2): 'ALT'}
    cols = 14
    for r in range(6):
        for c in range(cols):
            u0, u1 = c / cols + .006, (c + 1) / cols - .006
            v0, v1 = r / 6 + .015, (r + 1) / 6 - .015
            pr = (r, c) in pressed
            d = 6 if pr else 0
            pts = [P(u0, v0), P(u1, v0), P(u1, v1), P(u0, v1)]
            pts = [(x, y + d) for x, y in pts]
            col = '#ffd633' if pr else ('#3a3d46' if (r, c) in labels else '#2e3038')
            g.append(poly(pts, col, extra='stroke="#111" stroke-width="3"'))
            if (r, c) in labels:
                cx = sum(p[0] for p in pts) / 4; cy = sum(p[1] for p in pts) / 4
                g.append(f'<text x="{cx:.0f}" y="{cy + 12:.0f}" {FONT} font-size="{30 + r * 3}" fill="{"#141218" if pr else "#ddd"}" text-anchor="middle">{labels[(r, c)]}</text>')
    # экран сверху: лицо
    g.append(rect(140, 180, 800, 500, '#000', extra='stroke="#16171c" stroke-width="30"') + f'<svg x="140" y="180" width="800" height="500" viewBox="0 0 800 500">{scr_face(T)}</svg>')
    if T >= nothing1:
        k = ease((T - nothing1) / .3) * (1 if T < alt else 0)
        g.append(sticker('НИЧЕГО', 540, 860, k, 60, '#c0392b', '#fff', rot=-5))
    if T >= nothing2:
        g.append(sticker('НИЧЕГО', 540, 860, ease((T - nothing2) / .3), 60, '#c0392b', '#fff', rot=4))
    return ''.join(g)


# ---------------------------------------------------------------- системный блок крупно (кнопка питания)
def tower(T, lt, reach=0.0, cross=0.0):
    g = [rect(0, 0, 1080, 1920, '#0d0f18')]
    g.append(poly([(260, 200), (760, 200), (760, 1800), (260, 1800)], '#1e2027', extra='stroke="#000" stroke-width="8"'))
    g.append(poly([(760, 200), (900, 120), (900, 1720), (760, 1800)], '#15161b'))
    for i in range(8):
        g.append(rect(320, 400 + i * 40, 380, 14, '#121318', rx=7))
    pulse = .6 + .4 * math.sin(T * 4)
    g.append(f'<circle cx="510" cy="1050" r="150" fill="#4ab0ff" opacity="{.18 * pulse:.2f}" filter="url(#blur)"/>'
             f'<circle cx="510" cy="1050" r="86" fill="#2a2d36" stroke="#4ab0ff" stroke-width="10"/>'
             f'<path d="M510,1000 V1050 M478,1020 A46,46 0 1 0 542,1020" stroke="#4ab0ff" stroke-width="12" fill="none" stroke-linecap="round"/>')
    g.append(rect(400, 1400, 220, 22, '#111', rx=6) + rect(400, 1450, 220, 22, '#111', rx=6))
    if reach > 0:
        hx = lerp(1300, 600, ease(reach)); hy = lerp(1300, 1090, ease(reach))
        g.append(f'<g transform="translate({hx:.0f} {hy:.0f}) rotate(-18)">'
                 f'<rect x="60" y="-70" width="800" height="150" rx="40" fill="{HERO["top"]}" stroke="#141218" stroke-width="6"/>'
                 f'<ellipse cx="40" cy="0" rx="95" ry="70" fill="{HERO["skin"]}" stroke="#141218" stroke-width="6"/>'
                 f'<rect x="-110" y="-22" width="120" height="40" rx="20" fill="{HERO["skin"]}" stroke="#141218" stroke-width="6"/>'
                 f'<ellipse cx="40" cy="0" rx="95" ry="70" fill="#000" opacity=".25"/></g>')
    if cross > 0:
        g.append(sticker('НЕ ВЫКЛЮЧАЙ', 540, 640, cross, 64, '#c0392b', '#fff', rot=-4))
    return ''.join(g)


# ---------------------------------------------------------------- кадры
def screen_close(T, scr, z0, z1, k, gcol='#9ec4ff', glow=1.0, wave=0.0, cy=None, dark=0.0):
    return cam(room(T, scr, glow, gcol, wave=wave, dark=dark), MX, cy or MY, lerp(z0, z1, ease(k)))


def s_q(T, lt):
    g = cam(room(T, scr_face(T, 1.35), .9, '#ff4a4a', hero_on=False), MX, MY, 1.7)
    tk = ease((lt - .1) / .35)
    g += (f'<g opacity="{tk:.2f}"><text x="540" y="320" {FONT} font-size="84" fill="#fff" text-anchor="middle" stroke="#000" stroke-width="16" paint-order="stroke">ТЫ БЫ</text>'
          f'<text x="540" y="420" {FONT} font-size="84" fill="#ffd633" text-anchor="middle" stroke="#000" stroke-width="16" paint-order="stroke">ОТВЕТИЛ?</text></g>'
          f'<image x="465" y="1500" width="150" height="146" opacity="{ease((lt - .6) / .4):.2f}" href="data:image/png;base64,{LOGO}"/>'
          f'<text x="540" y="1740" {FONT} font-size="46" fill="#fff" text-anchor="middle" opacity="{ease((lt - .8) / .4):.2f}" stroke="#000" stroke-width="10" paint-order="stroke">ПИШИ В КОММЕНТАРИЯХ 👇</text>')
    return g


def scene(T, key, lt, k):
    if key == 'hook':
        return cam(room(T, scr_face(T, 1.0), .9, '#ff4a4a'), MX, lerp(1180, MY, ease(k)), lerp(1.05, 1.75, ease(k))), True
    if key == 'nooff':
        return tower(T, lt, cross=ease((lt - .3) / .3)), True
    if key == 'late':
        return face_cam(T, 'scared', (0, 1), gcol='#ff4a4a', z=lerp(1.0, 1.12, k)), True
    if key == 'want':
        return s_want(T, lt, k), False
    if key == 'class':
        return s_class(T, lt, k), False
    if key == 'mom':
        return s_mom(T, lt, k), False
    if key == 'months':
        return s_months(T, lt, k), False
    if key == 'nowait':
        kk = (T - wt('nowait', 3)) / 1.2
        return cam(room(T, scr_search(T, kk), 1.0, '#ffffff', hero_arms=((34, 60), (34, 60))), MX, lerp(1250, 1050, ease(k)), lerp(1.0, 1.15, ease(k))), True
    if key == 'site':
        return screen_close(T, scr_site(T, lt, wt('site', 11) - B['site']['start']), 1.75, 1.85, k, '#7aff9a'), True
    if key == 'readme':
        return screen_close(T, scr_folder(T, lt, B['readme']['dur']), 1.75, 1.85, k, '#ffffff'), True
    if key == 'load':
        p = min(1, ease(lt / (B['load']['dur'] - .6)) * 1.0)
        return cam(room(T, scr_load(T, p), 1.0, '#9fe39a'), MX, lerp(1200, MY + 40, ease(k)), lerp(1.0, 1.5, ease(k))), True
    if key == 'black':
        return cam(room(T, scr_face(T, k=0, sm=0), 0, dark=.35), MX, 1100, lerp(1.05, 1.1, k)), True
    if key == 'dots':
        kd = ease((T - wt('dots', 4)) / .5)
        return screen_close(T, scr_face(T, k=kd, sm=0), 1.6, 1.85, k, '#ff4a4a', glow=.6 * kd), True
    if key == 'smile':
        ks = ease((T - wt('smile', 4) + .1) / .5)
        return screen_close(T, scr_face(T, 1.0, sm=ks), 1.85, 1.95, k, '#ff4a4a', glow=.7), True
    if key == 'esc':
        return keyboard(T, lt), True
    if key == 'wider':
        return screen_close(T, scr_face(T, lerp(1.0, 1.4, ease(lt / 1.2))), 1.95, 2.2, k, '#ff4a4a', glow=.8), True
    if key == 'voice':
        tp = wt('voice', 6) - .05
        return cam(room(T, scr_face(T, 1.4, text='ПРИВЕТ, АРТЁМ', tk=(T - tp) / .8), .8, '#ff4a4a', wave=ease(lt / .4) * (1 if T < tp + 1.5 else .3)),
                   MX, MY + 60, lerp(1.25, 1.35, k)), True
    if key == 'name':
        return face_cam(T, 'scared', (-2, 0), gcol='#ff4a4a', z=lerp(1.1, 1.3, ease(k))), True
    if key == 'power':
        return tower(T, lt, reach=lt / (B['power']['dur'] + .3)), True
    if key == 'file':
        th = thought(740, 600, 440, 275, rect(0, 0, 800, 500, '#eef1f6') + '<g transform="translate(400 210) scale(2.6) translate(-400 -200)">' + file_icon(400, 200, 'txt', '') + '</g>'
                     + f'<text x="400" y="470" font-family="Inter, Arial" font-weight="700" font-size="64" fill="#222" text-anchor="middle">Прочти меня.txt</text>', ease((lt - .6) / .4))
        return face_cam(T, 'oh', (5, -4), gcol='#ff4a4a', z=1.05, extra=th), True
    if key == 'line1':
        return screen_close(T, scr_note(T), 1.98, 2.02, k, '#ffffff', glow=.9), True
    if key == 'why':
        return screen_close(T, scr_note(T, blur2=ease(lt / .5)), 1.9, 2.2, k, '#ffffff', glow=.9, cy=MY + 40), True
    return s_q(T, lt), True


CHIPS = {'hook': 'НОЧЬ · 03:00', 'want': 'ЧЕТЫРЕ МЕСЯЦА ДО ДР', 'class': 'ШКОЛА', 'mom': 'ДОМА', 'nowait': 'НОЧЬ · 02:14', 'readme': 'АРХИВ'}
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





# ================================================================ СТИЛЬ «ТЁМНЫЙ СЕРИАЛ» (переопределения поверх 2.5D-сцен)
OUT = os.path.join(HERE, 'out_serial')
OL = 'stroke="#0b0b10" stroke-width="8" stroke-linejoin="round"'
RED = '#ff3b30'


def eye_s(cx, cy, mood, look, bl, uid, side):
    """Глаз крупного плана: белок-миндаль, радужка (клип внутри белка), веки, ресницы, мешок."""
    w, h = 74, (40 if mood not in ('scared', 'oh') else 52)
    g = [f'<path d="M{cx - w},{cy + 26} q-20,30 18,48 q{w},22 {w * 1.7:.0f},-4" stroke="#9a6a7a" stroke-width="5" fill="none" opacity=".55"/>',
         f'<path d="M{cx - w + 14},{cy + 46} q{w},20 {w * 1.5:.0f},-6" stroke="#8a5a6a" stroke-width="3" fill="none" opacity=".4"/>',
         f'<ellipse cx="{cx}" cy="{cy + 34}" rx="{w * .95:.0f}" ry="24" fill="#7a4a6a" opacity=".16"/>']
    if bl:
        g.append(f'<path d="M{cx - w},{cy} Q{cx},{cy + 22} {cx + w},{cy}" stroke="#0b0b10" stroke-width="8" fill="none" stroke-linecap="round"/>')
        return ''.join(g)
    alm = f'M{cx - w},{cy} Q{cx - w * .3:.0f},{cy - h * 1.35:.0f} {cx + w * .35:.0f},{cy - h * 1.1:.0f} Q{cx + w * .9:.0f},{cy - h * .7:.0f} {cx + w},{cy} Q{cx},{cy + h * 1.05:.0f} {cx - w},{cy}Z'
    if side > 0:
        alm = f'M{cx + w},{cy} Q{cx + w * .3:.0f},{cy - h * 1.35:.0f} {cx - w * .35:.0f},{cy - h * 1.1:.0f} Q{cx - w * .9:.0f},{cy - h * .7:.0f} {cx - w},{cy} Q{cx},{cy + h * 1.05:.0f} {cx + w},{cy}Z'
    lx = max(-18, min(18, look[0] * 3)); ly = max(-10, min(10, look[1] * 2))
    ir = 30 if mood not in ('scared',) else 25
    g.append(f'<clipPath id="e{uid}"><path d="{alm}"/></clipPath><path d="{alm}" fill="#f4efe6"/>'
             f'<g clip-path="url(#e{uid})"><circle cx="{cx + lx}" cy="{cy - 6 + ly}" r="{ir}" fill="#7a5226"/><circle cx="{cx + lx}" cy="{cy - 6 + ly}" r="{ir * .72:.0f}" fill="#9a6a32"/>'
             f'<circle cx="{cx + lx}" cy="{cy - 6 + ly}" r="{ir * .42:.0f}" fill="#120c08"/><circle cx="{cx + lx + 9}" cy="{cy - 16 + ly}" r="7" fill="#fff"/>'
             f'<path d="M{cx - w},{cy - h * 1.4:.0f} H{cx + w} V{cy - h * .45:.0f} Q{cx},{cy - h * .1:.0f} {cx - w},{cy - h * .45:.0f}Z" fill="#000" opacity=".06"/></g>')
    g.append(f'<path d="{alm}" fill="none" stroke="#0b0b10" stroke-width="6"/>')
    # верхнее веко (жирная линия) и ресницы у внешнего угла
    ox = cx + side * w
    g.append(f'<path d="M{cx - w},{cy - 2} Q{cx},{cy - h * 1.25:.0f} {cx + w},{cy - 2}" stroke="#0b0b10" stroke-width="10" fill="none" stroke-linecap="round" opacity=".9"/>')
    for i in range(3):
        g.append(f'<path d="M{ox - side * (8 + i * 12)},{cy - 8 - i * 9} l{side * 16},{-10 - i * 2}" stroke="#0b0b10" stroke-width="4" stroke-linecap="round"/>')
    return ''.join(g)


BROW = {'calm': (0, 0), 'worried': (-14, 14), 'scared': (-26, 16), 'oh': (-22, 4), 'tense': (8, -10), 'tired': (6, 6), 'smile': (-6, 0)}


def bust(T, mood='calm', look=(0, 0), talkk=0.0, dx=0, top='#2c3448', glow=None, gk=1.0, blink_ok=True, sway=True):
    """Артём крупно по грудь (стиль «Тёмный сериал»): обводка, мешки под глазами, родинка, рваная чёлка."""
    sk, sk2 = '#e3b48f', '#c99470'
    by = 3 * math.sin(T * 1.3) if sway else 0
    x0 = 540 + dx
    g = [f'<g transform="translate({dx:.0f} {by:.1f})">']
    # туловище-худи
    g.append(f'<path d="M-40,1960 L-40,1700 Q20,1480 300,1440 L780,1440 Q1060,1480 1120,1700 L1120,1960Z" fill="{top}" {OL}/>'
             f'<path d="M380,1440 Q540,1600 700,1440" fill="{shade(top, .8)}" {OL}/>'
             f'<path d="M420,1520 L400,1760 M660,1520 L680,1760" stroke="#d8d8e0" stroke-width="10" stroke-linecap="round"/>'
             f'<path d="M180,1700 Q200,1800 190,1960 M900,1700 Q880,1800 890,1960" stroke="#0b0b10" stroke-width="6" fill="none" opacity=".5"/>')
    # шея
    g.append(f'<path d="M455,1230 L455,1470 Q540,1520 625,1470 L625,1230Z" fill="{sk2}" {OL}/>'
             f'<path d="M455,1300 Q540,1360 625,1300" stroke="#000" stroke-width="0" fill="#000" opacity=".15"/>')
    # уши
    for sx in (-1, 1):
        ex = 540 + sx * 236
        g.append(f'<ellipse cx="{ex}" cy="1010" rx="40" ry="66" fill="{sk2}" {OL}/>'
                 f'<path d="M{ex - sx * 4},985 q{sx * 18},20 0,46" stroke="#8a5a40" stroke-width="5" fill="none"/>')
    # голова
    head = 'M300,900 C300,610 780,610 780,900 C780,1150 670,1300 540,1300 C410,1300 300,1150 300,900Z'
    g.append(f'<path d="{head}" fill="{sk}" {OL}/>')
    g.append('<path d="M330,1080 C380,1230 470,1290 540,1292 C430,1260 370,1180 340,1060Z" fill="#000" opacity=".08"/>')
    g.append('<ellipse cx="420" cy="1090" rx="46" ry="22" fill="#e07a7a" opacity=".18"/><ellipse cx="660" cy="1090" rx="46" ry="22" fill="#e07a7a" opacity=".18"/>')
    # глаза
    bl = blink_ok and blinking(T) and mood not in ('scared', 'oh')
    g.append(eye_s(440, 975, mood, look, bl, f'L{int(T * 1000)}', -1) + eye_s(640, 975, mood, look, bl, f'R{int(T * 1000)}', 1))
    # брови
    ra, inn = BROW.get(mood, (0, 0))
    for sx in (-1, 1):
        cx = 540 + sx * 100
        x_in, x_out = cx - sx * 62, cx + sx * 70
        y_in, y_out = 880 + ra - inn, 888 + ra
        g.append(f'<path d="M{x_in},{y_in} Q{cx},{y_in - 26 + inn // 2} {x_out},{y_out} L{x_out},{y_out + 12} Q{cx},{y_in - 6 + inn // 2} {x_in},{y_in + 18}Z" fill="#2a1a10" stroke="#0b0b10" stroke-width="3"/>')
    # нос
    g.append('<path d="M548,990 Q560,1060 572,1090 Q556,1108 530,1102" stroke="#8a5a40" stroke-width="6" fill="none" stroke-linecap="round"/>'
             '<path d="M505,1098 q10,10 22,4 M560,1102 q12,4 20,-6" stroke="#8a5a40" stroke-width="5" fill="none" stroke-linecap="round"/>')
    # рот
    if mood == 'oh' or talkk > .3:
        op = 18 + 30 * (talkk if mood != 'oh' else 1)
        g.append(f'<ellipse cx="540" cy="1180" rx="{34 if mood == "oh" else 46}" ry="{op:.0f}" fill="#3a1418" stroke="#0b0b10" stroke-width="5"/>'
                 f'<path d="M515,{1180 + op * .55:.0f} q25,-10 50,0" stroke="#c0605a" stroke-width="6" fill="none"/>')
    elif mood == 'scared':
        g.append('<path d="M492,1178 Q540,1160 588,1178 Q540,1200 492,1178Z" fill="#3a1418" stroke="#0b0b10" stroke-width="5"/>'
                 '<path d="M505,1176 h70" stroke="#eee" stroke-width="5"/>')
    else:
        cv = {'smile': 16, 'calm': 4, 'worried': -6, 'tense': -4}.get(mood, 0)
        g.append(f'<path d="M488,1172 Q540,{1156 - cv // 2} 592,1172 Q540,1180 488,1172Z" fill="#b0605e" stroke="#0b0b10" stroke-width="4"/>'
                 f'<path d="M492,1174 Q540,{1200 + cv} 588,1174" fill="#c98078" stroke="#0b0b10" stroke-width="4"/>')
    # родинка
    g.append('<circle cx="668" cy="1120" r="9" fill="#4a2a1e"/><circle cx="420" cy="1205" r="5" fill="#4a2a1e" opacity=".7"/>')
    # волосы: шапка + рваная чёлка + торчащие пряди
    g.append('<path d="M286,930 C250,640 420,560 560,566 C720,572 830,660 796,930 L770,860 L740,920 L712,846 L680,900 L652,838 L620,896 L590,832 '
             'L556,892 L526,830 L494,894 L464,836 L432,900 L402,842 L372,912 L340,850 L316,930Z" fill="#3a2416" ' + OL + '/>')
    g.append('<path d="M360,700 Q450,620 560,620 M600,640 Q700,660 740,740" stroke="#6a4a30" stroke-width="10" fill="none" stroke-linecap="round" opacity=".6"/>'
             '<path d="M520,572 q-10,-50 20,-70 M600,580 q20,-40 50,-46 M440,600 q-30,-30 -36,-60" stroke="#0b0b10" stroke-width="8" fill="none" stroke-linecap="round"/>')
    g.append('</g>')
    if glow:
        gid = 'redglow' if glow == '#ff4a4a' else 'scrglow'
        g.append(f'<ellipse cx="540" cy="1700" rx="900" ry="1100" fill="url(#{gid})" opacity="{.45 * gk:.2f}" style="mix-blend-mode:screen"/>')
    return ''.join(g)


def wallpaper(col='#1e2640', stripe='#252e4c'):
    return rect(0, 0, 1080, 1920, col) + ''.join(rect(x, 0, 34, 1920, stripe) for x in range(0, 1080, 90))


def bg_room_close(glow_red=False):
    g = [wallpaper()]
    g.append(rect(620, 200, 380, 560, '#0e1428', extra=OL) + ''.join(rect(640 + c * 90, 220 + r * 92, 70, 70, '#e8c86a' if (r * 3 + c) % 7 == 2 else '#18203a') for r in range(5) for c in range(4)))
    g.append(rect(620, 470, 380, 12, '#2a3050') + rect(804, 200, 12, 560, '#2a3050'))
    return ''.join(g)


def face_cam(T, mood='scared', look=(0, 0), glow=1.0, extra='', head_tilt=0.0, arms=((8, 6), (8, 6)), z=1.0, hx=540, gcol='#9ec4ff', talkk=0.0):
    body = bg_room_close() + bust(T, mood, look, talkk, glow=gcol, gk=glow) + rect(0, 0, 1080, 1920, '#050818', extra='opacity=".12"') + extra
    return cam(body, 540, 960, z)


def s_want(T, lt, k):
    g = [wallpaper('#3a3a52', '#42425c'), rect(80, 280, 560, 330, '#22402f', extra=OL), f'<text x="130" y="380" {HAND} font-size="50" fill="#fff" opacity=".8">Тема: дроби</text>']
    g.append(bust(T, 'worried', (5, -5), top='#2c3448'))
    g.append(thought(800, 460, 380, 238, scr_game(T), ease(lt / .5)))
    g.append(namecard('АРТЁМ, 12', 'хочет: майнкрафт', ease((lt - .2) / .4)))
    return cam(''.join(g), 540, 960, lerp(1.0, 1.05, k))


def namecard(a, b, k):
    if k <= 0:
        return ''
    x = lerp(-500, 40, ease(k))
    return (f'<g transform="translate({x:.0f} 330)"><g transform="rotate(-4)"><rect x="0" y="-70" width="{len(a) * 40 + 50}" height="88" fill="#d0262a" stroke="#0b0b10" stroke-width="5"/>'
            f'<text x="24" y="2" {FONT} font-size="60" fill="#fff">{a}</text></g>'
            f'<rect x="10" y="30" width="{len(b) * 24 + 40}" height="60" fill="#f2f2f2" stroke="#0b0b10" stroke-width="4"/>'
            f'<text x="28" y="72" {FONT} font-size="34" fill="#141218">{b}</text>'
            f'<path d="M{len(a) * 40 + 50},-20 l60,40" stroke="#d0262a" stroke-width="6"/></g>')


def stamp(text, x, y, k, rot=-6, size=64):
    if k <= 0:
        return ''
    sc = 1.6 - .6 * ease(k)
    w = len(text) * size * .7 + 60
    return (f'<g transform="translate({x} {y}) rotate({rot}) scale({sc:.3f})" opacity="{min(1, k * 2.5):.2f}" filter="url(#sh)">'
            f'<rect x="{-w / 2:.0f}" y="{-size * .9:.0f}" width="{w:.0f}" height="{size * 1.35:.0f}" fill="#d0262a" stroke="#0b0b10" stroke-width="5"/>'
            f'<text y="{size * .3:.0f}" {FONT} font-size="{size}" fill="#fff" text-anchor="middle">{text}</text></g>')


def subtitle(T):
    cur = [b for b in BEATS if b['start'] <= T < b['start'] + b['dur'] + .01]
    if not cur or cur[0]['key'] == 'q':
        return ''
    ws = cur[0]['words']
    i = max([j for j, (w, s, e) in enumerate(ws) if s <= T] or [0])
    a = (i // 3) * 3
    ch = ws[a:a + 3]
    tot = sum(len(w) for w, _, _ in ch)
    size = min(80, int(1300 / (tot + len(ch))))
    spans = ' '.join(f'<tspan fill="{RED if a + j == i else "#ffffff"}">{w.upper()}</tspan>' for j, (w, _, _) in enumerate(ch))
    return (f'<text x="540" y="1400" {FONT} font-size="{size}" text-anchor="middle" stroke="#000" stroke-width="12" paint-order="stroke" '
            f'stroke-linejoin="round" filter="url(#sh)" xml:space="preserve">{spans}</text>')


TIMES = {'hook': '03:00', 'nooff': '03:00', 'late': '03:00', 'want': None, 'class': None, 'mom': None, 'months': None, 'nowait': '02:14', 'site': '02:16',
         'readme': '02:19', 'load': '02:21', 'black': '02:59', 'dots': '03:00', 'smile': '03:00', 'esc': '03:00', 'wider': '03:00', 'voice': '03:00',
         'name': '03:01', 'power': '03:01', 'file': '03:01', 'line1': '03:02', 'why': '03:02'}


def hud(T, key, lt):
    if key == 'q':
        return ''
    tm = TIMES.get(key)
    g = ['<g transform="translate(40 150)">']
    if tm:
        g.append(f'<rect x="0" y="-42" width="240" height="62" rx="10" fill="#14161f" stroke="#3a3f50" stroke-width="3"/>'
                 f'<circle cx="26" cy="-11" r="8" fill="#ff3b30" opacity="{.4 + .6 * ((T * 1.5) % 1 < .6):.1f}"/>'
                 f'<text x="46" y="2" {MONO} font-size="34" fill="#fff">{tm}</text><text x="160" y="0" font-family="Inter, Arial" font-size="24" fill="#aab">ночь</text>')
        x2 = 256
    else:
        g.append(f'<rect x="0" y="-42" width="330" height="62" rx="10" fill="#3a3f50" stroke="#555a6a" stroke-width="3"/>'
                 f'<text x="20" y="0" {FONT} font-size="30" fill="#fff">4 МЕСЯЦА НАЗАД</text>')
        x2 = 346
    g.append(f'<rect x="{x2}" y="-42" width="170" height="62" rx="10" fill="#d0262a"/><text x="{x2 + 22}" y="0" {FONT} font-size="32" fill="#fff">ЧАСТЬ 1</text></g>')
    # счётчик справа
    if tm:
        if key in ('nowait', 'site', 'readme'):
            lab, val = 'загрузка', '0%'
        elif key == 'load':
            p = min(1, ease(lt / (B['load']['dur'] - .6))); lab, val = 'загрузка', f'{int(p * 99)}%'
        else:
            lab, val = 'загрузка', '99%'
        g.append(f'<g transform="translate(1040 150)"><rect x="-260" y="-42" width="260" height="62" rx="10" fill="#14161f" stroke="#3a4a80" stroke-width="3"/>'
                 f'<circle cx="-236" cy="-11" r="8" fill="#4a7aff"/><text x="-218" y="0" font-family="Inter, Arial" font-size="26" fill="#aab">{lab}</text>'
                 f'<text x="-20" y="2" {MONO} font-size="34" fill="#fff" text-anchor="end">{val}</text></g>')
    else:
        g.append(f'<g transform="translate(1040 150)"><rect x="-250" y="-42" width="250" height="62" rx="10" fill="#14161f" stroke="#3a4a80" stroke-width="3"/>'
                 f'<circle cx="-226" cy="-11" r="8" fill="#4a7aff"/><text x="-208" y="0" font-family="Inter, Arial" font-size="26" fill="#aab">до ДР</text>'
                 f'<text x="-20" y="2" {MONO} font-size="34" fill="#fff" text-anchor="end">122 дн</text></g>')
    return ''.join(g)


def s_q(T, lt):
    g = [rect(0, 0, 1080, 1920, '#000')]
    g.append(f'<g opacity="{ease(lt / .3):.2f}"><text x="540" y="560" {FONT} font-size="80" fill="#fff" text-anchor="middle">ПРОДОЛЖЕНИЕ</text>'
             f'<text x="540" y="660" {FONT} font-size="80" fill="#fff" text-anchor="middle">СЛЕДУЕТ</text>'
             f'<path d="M380,700 H700" stroke="{RED}" stroke-width="6"/>'
             f'<text x="540" y="760" {FONT} font-size="34" fill="{RED}" text-anchor="middle">«НЕ ОТВЕЧАЙ» · ЧАСТЬ 1</text></g>')
    g.append(f'<g opacity="{ease((lt - .5) / .4):.2f}"><text x="540" y="1060" {FONT} font-size="72" fill="#fff" text-anchor="middle">А ТЫ БЫ <tspan fill="{RED}">ОТВЕТИЛ</tspan>?</text>'
             f'<text x="540" y="1140" {FONT} font-size="38" fill="#ccc" text-anchor="middle">пиши в комментариях ↓</text></g>')
    g.append(f'<svg x="390" y="1300" width="300" height="188" viewBox="0 0 800 500" opacity="{ease((lt - .9) / .4):.2f}">{scr_face(T, 1.3)}</svg>'
             f'<rect x="390" y="1300" width="300" height="188" fill="none" stroke="#16171c" stroke-width="10" opacity="{ease((lt - .9) / .4):.2f}"/>')
    g.append(f'<image x="480" y="1560" width="120" height="117" opacity="{ease((lt - 1.1) / .4):.2f}" href="data:image/png;base64,{LOGO}"/>')
    return ''.join(g)


_scene_25d = scene


def scene(T, key, lt, k):
    body, vig = _scene_25d(T, key, lt, k)
    if key in ('class', 'mom', 'months'):  # флешбэк — приглушённый, синеватый
        body += rect(0, 0, 1080, 1920, '#1a2244', extra='opacity=".38" style="mix-blend-mode:multiply"') + rect(0, 0, 1080, 1920, '#0a0e20', extra='opacity=".15"')
        vig = True
    extra = ''
    if key == 'late':
        extra += namecard('АРТЁМ, 12', 'кв. 34 · 3 этаж · 7 «Б»', ease((lt - .2) / .4))
    if key == 'load' and lt > B['load']['dur'] - 1.2:
        extra += stamp('99%', 540, 1640, ease((lt - (B['load']['dur'] - 1.2)) / .3), -5, 90)
    if key == 'line1':
        extra += stamp('ПРАВИЛО №1', 330, 400, ease(lt / .35), -6, 58)
    if key == 'voice' and T >= wt('voice', 6):
        extra += stamp('ОТКУДА ОНО ЗНАЕТ?', 540, 1620, ease((T - wt('voice', 6) - .6) / .3), 4, 50)
    return body + extra, vig


def frame(T):
    b = next((x for x in reversed(BEATS) if T >= x['start']), BEATS[0])
    key, lt = b['key'], T - b['start']; k = min(1, lt / max(.1, b['dur']))
    body, vig = scene(T, key, lt, k)
    if vig:
        body += rect(0, 0, VW, VH, 'url(#vig)', extra='opacity=".9"')
    if lt < .1:
        body += rect(0, 0, VW, VH, '#000', extra=f'opacity="{.5 * (1 - lt / .1):.2f}"')
    body += hud(T, key, lt) + subtitle(T)
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{VW}" height="{VH}" viewBox="0 0 {VW} {VH}">{DEFS}{body}</svg>'





# ================================================================ ФИРМЕННЫЕ ЭЛЕМЕНТЫ AI PROTOCOL («изюминка», отличает от референса)
PROTO = 'НЕ ОТВЕЧАЙ'; PART, PARTS = 1, 3


def brackets():
    g = []
    for x, y, sx, sy in ((40, 230, 1, 1), (1040, 230, -1, 1), (40, 1860, 1, -1), (1040, 1860, -1, -1)):
        g.append(f'<path d="M{x},{y + sy * 70} V{y} H{x + sx * 70}" stroke="#fff" stroke-width="6" fill="none" opacity=".65"/>')
    return ''.join(g)


def namecard(a, b, k):
    """Досье «ДЕЛО №34» со скрепкой вместо красной плашки."""
    if k <= 0:
        return ''
    x = lerp(-560, 60, ease(k))
    return (f'<g transform="translate({x:.0f} 300) rotate(-3)" filter="url(#sh)">'
            f'<rect x="0" y="0" width="440" height="190" fill="#efe8d6" stroke="#0b0b10" stroke-width="5"/>'
            f'<rect x="0" y="0" width="440" height="44" fill="#d0262a"/><text x="18" y="33" {MONO} font-size="28" fill="#fff">ДЕЛО №34</text>'
            f'<text x="20" y="104" {FONT} font-size="52" fill="#141218">{a}</text>'
            f'<text x="20" y="160" {MONO} font-size="24" fill="#4a4a50">{b}</text>'
            f'<path d="M380,-24 v70 q0,16 16,16 q16,0 16,-16 v-60" stroke="#8a8f99" stroke-width="7" fill="none"/></g>')


def stamp(text, x, y, k, rot=-6, size=64):
    """Резиновая печать: красный контур, потёртости."""
    if k <= 0:
        return ''
    sc = 1.8 - .8 * ease(k)
    w = len(text) * size * .7 + 70
    return (f'<g transform="translate({x} {y}) rotate({rot}) scale({sc:.3f})" opacity="{min(.92, k * 2.5):.2f}">'
            f'<g filter="url(#worn)"><rect x="{-w / 2:.0f}" y="{-size * .95:.0f}" width="{w:.0f}" height="{size * 1.45:.0f}" rx="10" fill="none" stroke="#e0262a" stroke-width="9"/>'
            f'<rect x="{-w / 2 + 12:.0f}" y="{-size * .95 + 12:.0f}" width="{w - 24:.0f}" height="{size * 1.45 - 24:.0f}" rx="6" fill="none" stroke="#e0262a" stroke-width="3"/>'
            f'<text y="{size * .32:.0f}" {FONT} font-size="{size}" fill="#e0262a" text-anchor="middle">{text}</text></g></g>')


def hud(T, key, lt):
    if key == 'q':
        return ''
    tm = TIMES.get(key)
    g = [brackets()]
    # лента «ПРОТОКОЛ»
    g.append(f'<g transform="translate(70 140)"><rect x="0" y="-46" width="470" height="66" fill="#0b0b10" opacity=".88"/><rect x="0" y="-46" width="14" height="66" fill="#e0262a"/>'
             f'<text x="32" y="-8" {MONO} font-size="20" fill="#8a8f99">ПРОТОКОЛ</text><text x="32" y="14" {FONT} font-size="26" fill="#fff">«{PROTO}»</text>'
             f'<text x="330" y="-8" {MONO} font-size="20" fill="#8a8f99">ЧАСТЬ {PART}/{PARTS}</text>'
             + ''.join(f'<rect x="{330 + i * 40}" y="0" width="32" height="12" fill="{"#e0262a" if i < PART else "#3a3f50"}"/>' for i in range(PARTS)) + '</g>')
    # время справа, как на записи
    if tm:
        if key == 'load':
            p = min(1, ease(lt / (B['load']['dur'] - .6))); val = f'{int(p * 99)}%'
        elif key in ('nowait', 'site', 'readme'):
            val = '0%'
        else:
            val = '99%'
        rec = (T * 1.2) % 1 < .6
        g.append(f'<g transform="translate(1010 140)" text-anchor="end"><text x="0" y="0" {MONO} font-size="52" fill="#ff4a3a" stroke="#000" stroke-width="6" paint-order="stroke">{tm}</text>'
                 f'<circle cx="-190" cy="-18" r="10" fill="#ff4a3a" opacity="{1 if rec else .2}"/>'
                 f'<text x="0" y="40" {MONO} font-size="24" fill="#cfd3dc" stroke="#000" stroke-width="5" paint-order="stroke">загрузка {val}</text></g>')
    else:
        g.append(f'<g transform="translate(1010 140)" text-anchor="end"><text x="0" y="0" {MONO} font-size="40" fill="#cfd3dc" stroke="#000" stroke-width="6" paint-order="stroke">АРХИВ</text>'
                 f'<text x="0" y="40" {MONO} font-size="24" fill="#cfd3dc" stroke="#000" stroke-width="5" paint-order="stroke">−4 месяца · до ДР 122 дн</text></g>')
    return ''.join(g)


CW = {'Ё': .8, 'Ж': 1.05, 'Ш': 1.05, 'Щ': 1.08, 'Ы': 1.0, 'М': .95, 'Ю': 1.05, 'Ф': .95, ' ': .3, '.': .3, ',': .3, '«': .5, '»': .5, ':': .3, '—': .7, '…': .8, '?': .6, '!': .35, 'І': .35}


def tw(w, size):
    return sum(CW.get(c, .75) for c in w) * size


def subtitle(T):
    cur = [b for b in BEATS if b['start'] <= T < b['start'] + b['dur'] + .01]
    if not cur or cur[0]['key'] == 'q':
        return ''
    ws = cur[0]['words']
    i = max([j for j, (w, s, e) in enumerate(ws) if s <= T] or [0])
    a = (i // 3) * 3
    ch = [w.upper() for w, _, _ in ws[a:a + 3]]
    size = 76
    gap = size * .3
    tot = sum(tw(w, size) for w in ch) + gap * (len(ch) - 1)
    if tot > 960:
        size = int(size * 960 / tot); gap = size * .3; tot = sum(tw(w, size) for w in ch) + gap * (len(ch) - 1)
    x = 540 - tot / 2; y = 1400
    g = []
    for j, w in enumerate(ch):
        ww = tw(w, size)
        if a + j == i:
            g.append(f'<rect x="{x - 12:.0f}" y="{y - size * .92:.0f}" width="{ww + 24:.0f}" height="{size * 1.15:.0f}" fill="#e0262a" transform="rotate(-2 {x + ww / 2:.0f} {y})"/>')
        g.append(f'<text x="{x + ww / 2:.0f}" y="{y}" {FONT} font-size="{size}" fill="#fff" text-anchor="middle" stroke="#000" stroke-width="{0 if a + j == i else 11}" paint-order="stroke" stroke-linejoin="round">{w}</text>')
        x += ww + gap
    return '<g filter="url(#sh)">' + ''.join(g) + '</g>'


def glitch(T, lt):
    if lt >= .16:
        return ''
    k = 1 - lt / .16
    rnd = lambda n: (math.sin(n * 12.9898 + int(T * 30) * 78.233) * 43758.5453) % 1
    g = []
    for i in range(7):
        y = rnd(i) * 1920; h = 8 + rnd(i + 20) * 60; dx = (rnd(i + 40) - .5) * 160
        c = '#ff2a3a' if i % 2 else '#2ae0ff'
        g.append(f'<rect x="{dx:.0f}" y="{y:.0f}" width="1080" height="{h:.0f}" fill="{c}" opacity="{.35 * k:.2f}" style="mix-blend-mode:screen"/>')
    g.append(rect(0, 0, 1080, 1920, '#fff', extra=f'opacity="{.12 * k:.2f}"'))
    return ''.join(g)


def grain(T):
    return f'<rect width="1080" height="1920" filter="url(#grain{int(T * 30) % 6})" opacity=".09"/>'


def s_q(T, lt):
    g = [rect(0, 0, 1080, 1920, '#000'), brackets()]
    g.append(f'<g opacity="{ease(lt / .3):.2f}"><text x="540" y="560" {FONT} font-size="74" fill="#fff" text-anchor="middle">ПРОТОКОЛ</text>'
             f'<text x="540" y="650" {FONT} font-size="74" fill="#e0262a" text-anchor="middle">НЕ ЗАВЕРШЁН</text>'
             f'<text x="540" y="730" {MONO} font-size="30" fill="#8a8f99" text-anchor="middle">«{PROTO}» · часть {PART} из {PARTS}</text>'
             + ''.join(f'<rect x="{390 + i * 104}" y="760" width="92" height="16" fill="{"#e0262a" if i < PART else "#3a3f50"}"/>' for i in range(PARTS)) + '</g>')
    g.append(f'<g opacity="{ease((lt - .5) / .4):.2f}"><text x="540" y="1060" {FONT} font-size="70" fill="#fff" text-anchor="middle">А ТЫ БЫ <tspan fill="#e0262a">ОТВЕТИЛ</tspan>?</text>'
             f'<text x="540" y="1140" {FONT} font-size="38" fill="#ccc" text-anchor="middle">пиши в комментариях ↓</text></g>')
    g.append(f'<svg x="390" y="1300" width="300" height="188" viewBox="0 0 800 500" opacity="{ease((lt - .9) / .4):.2f}">{scr_face(T, 1.3)}</svg>')
    g.append(f'<image x="480" y="1560" width="120" height="117" opacity="{ease((lt - 1.1) / .4):.2f}" href="data:image/png;base64,{LOGO}"/>')
    return ''.join(g)


def frame(T):
    b = next((x for x in reversed(BEATS) if T >= x['start']), BEATS[0])
    key, lt = b['key'], T - b['start']; k = min(1, lt / max(.1, b['dur']))
    body, vig = scene(T, key, lt, k)
    if vig:
        body += rect(0, 0, VW, VH, 'url(#vig)', extra='opacity=".9"')
    body += grain(T) + glitch(T, lt) + hud(T, key, lt) + subtitle(T)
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
