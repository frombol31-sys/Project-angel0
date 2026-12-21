"""Шортс «Ходики» — стиль №7 «2.5D Legacy», 9:16 (1080×1920).
Плоский вектор без обводок, тёплый свет пятном + виньетка, медленные наезды, на крупных планах фон размыт,
листок в клетку с правилами (магнит-мухомор), HUD справа сверху, минимум субтитров.
Скрытая деталь: портрет бабушки меняется (прямо → смотрит на печь → отвернулась → пустая рамка).
Запуск: python3 art/shorts_dark/hodiki/video/build.py [none|frames|audio|mux]"""
import math, os, random, subprocess, sys, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
OUT = os.path.join(HERE, 'out'); FR = os.path.join(OUT, 'frames')
W, H, FPS = 1080, 1920, 24
FAM = "font-family=\"Montserrat, Inter, Arial, sans-serif\""
VOICE = os.path.join(HERE, 'voice', 'voice.mp3')
MUSIC = os.path.join(ROOT, 'art', 'shorts_dark', 'zerkalo', 'video', 'voice', 'music.mp3')
DUR = 50.68 + 0.9

# (начало, сцена, параметры, субтитр) — начала фраз по паузам озвучки (silencedetect -32 dB)
SHOTS = [
    (0.00, 'clock', {'z': (1.0, 1.12)}, 'Если часы пробьют тринадцать — не открывай дверь'),
    (3.43, 'door', {}, 'Сегодня они пробили'),
    (5.06, 'note', {'n': 3}, ''),
    (8.06, 'room', {'p': 0}, 'Всего их пять'),
    (9.32, 'note', {'n': 1}, ''),
    (10.68, 'clock', {'z': (1.35, 1.45)}, 'Ходики не останавливать'),
    (12.62, 'note', {'n': 2}, ''),
    (13.90, 'hero', {'bg': 'stove', 'look': (-1, .2)}, 'На печь после полуночи не смотреть'),
    (16.29, 'clock', {'z': (1.6, 1.6), 'bom': 1}, 'Бом'),
    (17.27, 'clock', {'z': (1.15, 1.2), 'count': 'go'}, 'Считай со мной'),
    (18.50, 'room', {'p': 1, 'count': (11, 12)}, ''),
    (20.29, 'clock', {'z': (1.5, 1.7), 'count': (13,)}, ''),
    (21.41, 'door', {'knock': 1}, 'Тук. Тук.'),
    (22.39, 'door', {'feet': 1, 'z': (1.0, 1.1)}, '«Внучек, открой. Это бабушка. Я замёрзла»'),
    (25.95, 'note', {'n': 4}, ''),
    (27.50, 'hero', {'bg': 'door', 'look': (1, 0), 'hand': 1}, 'Не отвечай голосу за дверью'),
    (29.47, 'door', {'feet': 1, 'z': (1.6, 1.8), 'fy': 700}, 'Даже моему'),
    (30.68, 'hero', {'bg': 'stove', 'look': (-1, 0), 'hand': 1}, 'А за спиной, с печи, шёпотом:'),
    (33.09, 'stove', {}, '«Не открывай»'),
    (34.14, 'eyes', {}, '«Я здесь»'),
    (35.30, 'note', {'n': 5, 'reveal': 0}, ''),
    (36.81, 'note', {'n': 5, 'reveal': 1}, ''),
    (38.66, 'hero', {'bg': 'stove', 'look': (0, 0), 'hand': 1, 'z': (1.15, 1.3)}, 'это тоже не я'),
    (40.21, 'room', {'p': 2, 'z': (1.0, 1.06)}, 'Тогда кто из них бабушка?'),
    (42.16, 'portrait', {'p': 2}, 'Я поднял глаза на её портрет'),
    (44.37, 'portrait', {'p': 3}, 'Портрет был пустой'),
    (45.88, 'split', {}, ''),
    (47.24, 'split', {'cta': 1}, ''),
    (48.49, 'clock', {'z': (1.0, 1.1)}, 'А если часы пробьют тринадцать…'),
]
RULES = ['Ходики не останавливать', 'На печь не смотреть', '13 ударов — не открывать',
         'Голосу за дверью не отвечать', 'Позову с печи — это не я']

DEFS = '''<defs>
<radialGradient id="spot" cx="50%" cy="45%" r="75%"><stop offset="0" stop-color="#fff3d6" stop-opacity=".2"/>
 <stop offset=".42" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".8"/></radialGradient>
<radialGradient id="glow"><stop offset="0" stop-color="#ffe2a0" stop-opacity=".9"/><stop offset="1" stop-color="#ffe2a0" stop-opacity="0"/></radialGradient>
<radialGradient id="dark"><stop offset="0" stop-color="#000" stop-opacity=".9"/><stop offset="1" stop-color="#000" stop-opacity="0"/></radialGradient>
<radialGradient id="red"><stop offset="0" stop-color="#ff3030" stop-opacity=".55"/><stop offset="1" stop-color="#ff3030" stop-opacity="0"/></radialGradient>
<linearGradient id="under" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffd98a" stop-opacity=".95"/><stop offset="1" stop-color="#ffd98a" stop-opacity="0"/></linearGradient>
<linearGradient id="stoveg" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#e9e5dc"/><stop offset="1" stop-color="#c9c3b6"/></linearGradient>
<filter id="blur" x="-5%" y="-5%" width="110%" height="110%"><feGaussianBlur stdDeviation="18"/></filter>
<filter id="blur5"><feGaussianBlur stdDeviation="6"/></filter>
<filter id="soft" x="-20%" y="-20%" width="140%" height="140%"><feDropShadow dx="0" dy="14" stdDeviation="16" flood-opacity=".45"/></filter>
<filter id="tsh" x="-10%" y="-30%" width="120%" height="160%"><feDropShadow dx="0" dy="4" stdDeviation="6" flood-opacity=".85"/></filter>
</defs>'''


def R(x, y, w, h, f, extra=''):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{f}" {extra}/>'


def C(x, y, r, f, extra=''):
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{f}" {extra}/>'


def ease(k):
    return k * k * (3 - 2 * k)


def cam(body, z, fx=540, fy=960):
    return f'<g transform="translate({fx} {fy}) scale({z:.4f}) translate({-fx} {-fy})">{body}</g>'


def zk(p, k, d=(1.0, 1.08)):
    a, b = p.get('z', d)
    return a + (b - a) * ease(k)


# ---------------------------------------------------------------- стены и предметы
def wall(col='#b5a281', line='#a08e6c', floor=1560):
    g = [R(0, 0, W, H, col)]
    for y in range(40, floor, 48):
        g.append(R(0, y, W, 4, line))
    random.seed(3)
    for _ in range(30):
        g.append(f'<ellipse cx="{random.randint(0, W)}" cy="{random.randint(40, floor)}" rx="7" ry="3" fill="#8c7a5b" opacity=".5"/>')
    g += [R(0, 0, W, 30, '#6d5d45'), R(0, floor, W, H - floor, '#4a3a2b'), R(0, floor, W, 12, '#3a2c20')]
    for x in range(0, W, 180):
        g.append(R(x, floor + 12, 4, H, '#3f3125'))
    return ''.join(g)


def clock(x, y, s, t, stop=False, strike=0.0):
    """Часы-ходики: домик, циферблат, маятник и гири на цепочках."""
    a = 0 if stop else 22 * math.sin(t * 2 * math.pi / 1.3)
    g = [f'<g transform="translate({x} {y}) scale({s})">']
    # цепи и гири
    for cx, wy in ((-40, 520), (40, 600)):
        g.append(f'<path d="M{cx},120 V{wy}" stroke="#4a4038" stroke-width="4" stroke-dasharray="8 4"/>')
        g += [R(cx - 18, wy, 36, 110, '#3d3430', 'rx="10"'), f'<ellipse cx="{cx}" cy="{wy}" rx="18" ry="8" fill="#5a4c44"/>']
    # маятник
    g.append(f'<g transform="rotate({a:.2f} 0 150)"><path d="M0,150 V560" stroke="#a88a3a" stroke-width="7"/>'
             f'<circle cx="0" cy="590" r="42" fill="#d9b24a"/><circle cx="-10" cy="580" r="12" fill="#f3d98a"/></g>')
    # корпус-домик
    g += ['<polygon points="-170,-150 0,-300 170,-150" fill="#6e3f26"/>', '<polygon points="-140,-160 0,-275 140,-160" fill="#7c4a2e"/>',
          R(-160, -160, 320, 330, '#7a4a2d', 'rx="10"'), R(-160, 150, 320, 26, '#5e3822'),
          '<rect x="-30" y="-250" width="60" height="64" rx="8" fill="#3a2216"/>',  # дверка кукушки
          C(0, 0, 128, '#f1ece0'), C(0, 0, 128, 'none', 'stroke="#caa560" stroke-width="10"')]
    for i in range(12):
        an = math.radians(i * 30); r1 = 108 if i % 3 else 98
        g.append(f'<path d="M{math.sin(an) * r1:.1f},{-math.cos(an) * r1:.1f} L{math.sin(an) * 118:.1f},{-math.cos(an) * 118:.1f}" stroke="#2b2420" stroke-width="{9 if i % 3 == 0 else 4}"/>')
    mh = 0 + (6 * min(1, strike)) if strike else 0  # минутная стрелка дёргается
    g += [f'<path d="M0,0 L0,-62" stroke="#2b2420" stroke-width="12" stroke-linecap="round" transform="rotate(0)"/>',
          f'<path d="M0,0 L0,-98" stroke="#2b2420" stroke-width="7" stroke-linecap="round" transform="rotate({mh:.1f})"/>', C(0, 0, 10, '#2b2420'), '</g>']
    return ''.join(g)


def stove(x, y, s, mouth_dark=1.0):
    """Русская печь: белёный массив, арка-жерло, шесток, лежанка, труба."""
    g = [f'<g transform="translate({x} {y}) scale({s})">',
         R(-60, -900, 300, 420, '#dcd7cc'), R(-60, -900, 300, 30, '#c9c3b6'),
         R(-380, -480, 760, 980, 'url(#stoveg)'), R(-380, -480, 760, 40, '#cfc9bc'),
         R(-400, -60, 800, 40, '#bdb6a8'),  # шесток
         '<path d="M-200,-60 V-260 Q0,-420 200,-260 V-60Z" fill="#14100c"/>',
         f'<ellipse cx="0" cy="-90" rx="150" ry="22" fill="#5a2a14" opacity="{.6 * (1 - mouth_dark):.2f}"/>',
         R(-110, 160, 220, 110, '#14100c', 'rx="10"'), R(-130, 140, 260, 24, '#bdb6a8'),
         R(260, 120, 60, 60, '#1b1611', 'rx="6"'), '</g>']
    return ''.join(g)


def door(x, y, w, h, t, feet=0.0, knock=0.0):
    sh = math.sin(t * 40) * 6 * knock * max(0, math.sin(t * 6))
    g = [f'<g transform="translate({sh:.1f} 0)">', R(x - 30, y - 30, w + 60, h + 30, '#3a2a1e'), R(x, y, w, h, '#7a5a3d')]
    for i in range(int(w / 110) + 1):
        xx = x + i * 110
        g += [R(xx, y, 4, h, '#5e4430'), R(xx + 24, y, 40, h, '#82603f', 'opacity=".45"')]
    g += [R(x, y + h * .18, w, 50, '#5e4430'), R(x, y + h * .78, w, 50, '#5e4430'),
          R(x + w - 190, y + h * .48, 150, 30, '#2b2b2e', 'rx="6"'), R(x + w - 160, y + h * .48 - 16, 24, 62, '#2b2b2e'),
          C(x + w / 2, y + h * .33, 26, 'none', 'stroke="#c9c2b5" stroke-width="7"'), C(x + w / 2, y + h * .33, 12, '#120e0a'), '</g>']
    fl = .75 + .25 * (math.sin(t * 17) > -.5)
    g.append(f'<rect x="{x}" y="{y + h}" width="{w}" height="44" fill="url(#under)" opacity="{fl:.2f}"/>')
    if feet:
        g += [R(x + w * .28, y + h, 90, 44, '#0b0806', f'opacity="{feet:.2f}"'), R(x + w * .58, y + h, 90, 44, '#0b0806', f'opacity="{feet:.2f}"')]
    return ''.join(g)


def portrait(x, y, s, p):
    """Портрет бабушки в платке (свой дизайн). p: 0 прямо, 1 глаза на печь, 2 отвернулась, 3 пустая рамка."""
    g = [f'<g transform="translate({x} {y}) scale({s})">', R(-110, -140, 220, 280, '#4a3424'), R(-94, -124, 188, 248, '#d9d2c0')]
    if p < 3:
        g.append('<ellipse cx="0" cy="110" rx="80" ry="46" fill="#5b4a6a"/>')
        if p == 2:  # затылок: платок сзади
            g += ['<ellipse cx="0" cy="96" rx="84" ry="40" fill="#5b4a6a"/>', '<ellipse cx="0" cy="-6" rx="52" ry="56" fill="#b23a36"/>',
                  '<path d="M-56,10 Q-60,70 -10,74 L0,40 L10,74 Q60,70 56,10Z" fill="#9a2e2b"/>', '<path d="M-14,60 L-34,104 M14,60 L34,104" stroke="#9a2e2b" stroke-width="12" stroke-linecap="round"/>',
                  '<ellipse cx="-50" cy="0" rx="8" ry="14" fill="#ecc7a4"/>']
            for cx, cy in ((-20, -30), (18, -10), (-26, 10), (22, -40)):
                g.append(C(cx, cy, 7, '#f2d36a'))
        else:
            lx = -5 if p == 1 else 0
            g += [C(0, -4, 48, '#ecc7a4'), '<path d="M-60,-6 Q-62,-78 0,-80 Q62,-78 60,-6 Q44,-50 0,-50 Q-44,-50 -60,-6Z" fill="#b23a36"/>',
                  '<path d="M-58,-6 Q-70,50 -36,70 L-26,40Z M58,-6 Q70,50 36,70 L26,40Z" fill="#b23a36"/>',
                  C(-18, -6, 8, '#fff'), C(18, -6, 8, '#fff'), C(-18 + lx, -6, 4.5, '#2a211a'), C(18 + lx, -6, 4.5, '#2a211a'),
                  '<path d="M-14,26 Q0,32 14,26" stroke="#8a4a3a" stroke-width="4" fill="none"/>']
            for cx, cy in ((-30, -60), (10, -66), (36, -48), (-42, -34)):
                g.append(C(cx, cy, 6, '#f2d36a'))
    g.append('</g>')
    return ''.join(g)


def window(x, y, w, h, t):
    g = [R(x - 16, y - 16, w + 32, h + 32, '#ecebe4'), R(x, y, w, h, '#1b2740')]
    for i in range(5):
        fx = x + 20 + i * w / 5
        g.append(f'<polygon points="{fx:.0f},{y + h * .55:.0f} {fx + 30:.0f},{y + h * .86:.0f} {fx - 30:.0f},{y + h * .86:.0f}" fill="#101826"/>')
    g.append(R(x, y + h * .86, w, h * .14, '#cfd8e2'))
    random.seed(11)
    for i in range(30):
        sx = x + (random.random() * w + t * 80 * (0.6 + random.random())) % w
        sy = y + (random.random() * h + t * 150 * (0.5 + random.random())) % h
        g.append(C(sx, sy, 2 + random.random() * 2.5, '#fff', 'opacity=".8"'))
    g += [R(x + w / 2 - 6, y, 12, h, '#ecebe4'), R(x, y + h * .45, w, 12, '#ecebe4')]
    return ''.join(g)


# ---------------------------------------------------------------- герой (свой: веснушки, свитер со снежинками)
def head(x, y, s, look=(0, 0), mouth='o', blink=False):
    lx, ly = max(-6, min(6, look[0] * 6)), max(-5, min(5, look[1] * 5))
    g = [f'<g transform="translate({x} {y}) scale({s})">',
         '<ellipse cx="-92" cy="10" rx="16" ry="24" fill="#e2b48e"/><ellipse cx="92" cy="10" rx="16" ry="24" fill="#e2b48e"/>',
         '<ellipse cx="0" cy="0" rx="92" ry="104" fill="#f2cba6"/>',
         '<path d="M-94,-20 Q-100,-110 0,-112 Q100,-110 94,-20 Q70,-70 20,-64 Q-10,-48 -40,-66 Q-70,-62 -94,-20Z" fill="#5b3a24"/>']
    for ex in (-36, 36):
        if blink:
            g.append(f'<path d="M{ex - 15},4 Q{ex},10 {ex + 15},4" stroke="#3a2618" stroke-width="5" fill="none"/>')
        else:
            g += [f'<ellipse cx="{ex}" cy="4" rx="16" ry="13" fill="#fff"/>', C(ex + lx, 4 + ly, 7.5, '#2a1c14')]
        g.append(f'<path d="M{ex - 18},-24 Q{ex},-34 {ex + 18},-26" stroke="#4a2e1c" stroke-width="7" fill="none" stroke-linecap="round"/>')
    for fx, fy in ((-50, 30), (-40, 38), (-58, 40), (50, 30), (40, 38), (58, 40)):
        g.append(C(fx, fy, 3, '#c98a64'))
    g += ['<path d="M0,10 Q-8,34 4,36" stroke="#d39b78" stroke-width="5" fill="none"/>',
          '<ellipse cx="0" cy="62" rx="12" ry="15" fill="#6a2a22"/>' if mouth == 'o' else '<path d="M-18,60 Q0,66 18,60" stroke="#6a2a22" stroke-width="6" fill="none"/>', '</g>']
    return ''.join(g)


def sweater(x, y, s, bottom=700):
    g = [f'<g transform="translate({x} {y}) scale({s})">', f'<path d="M-270,{bottom} L-262,200 Q-250,90 -120,60 L120,60 Q250,90 262,200 L270,{bottom}Z" fill="#2f6a55"/>',
         R(-40, 20, 80, 60, '#f2cba6'), '<path d="M-70,60 Q0,110 70,60" stroke="#24533f" stroke-width="22" fill="none"/>']
    for i in range(-4, 5):
        g.append(f'<polygon points="{i * 52 - 26},200 {i * 52},170 {i * 52 + 26},200" fill="#efe9dc"/>')
    g.append(R(-252, 200, 504, 10, '#efe9dc'))
    for sx, sy in ((-130, 290), (0, 320), (130, 290), (-60, 430), (70, 440)):
        for a in range(0, 180, 60):
            r = math.radians(a)
            g.append(f'<path d="M{sx - 24 * math.cos(r):.0f},{sy - 24 * math.sin(r):.0f} L{sx + 24 * math.cos(r):.0f},{sy + 24 * math.sin(r):.0f}" stroke="#efe9dc" stroke-width="7"/>')
    g.append('</g>')
    return ''.join(g)


def hero_full(x, y, s, look=(0, 0)):
    """Маленький герой в полный рост на общем плане."""
    return (f'<g transform="translate({x} {y}) scale({s})">' + R(-70, -260, 60, 260, '#2c3442') + R(10, -260, 60, 260, '#2c3442')
            + R(-80, -10, 80, 26, '#1d1a18', 'rx="10"') + R(0, -10, 80, 26, '#1d1a18', 'rx="10"') + '</g>'
            + sweater(x, y - 680 * s, s * .62, bottom=640) + head(x, y - 700 * s, s * .62 * 1.05, look=look))


def hand_mouth():
    return ('<path d="M220,1930 Q300,1500 470,1180" stroke="#2a5f4c" stroke-width="130" fill="none" stroke-linecap="round"/>'
            + R(430, 1110, 72, 84, '#f2cba6', 'rx="28"')
            + ''.join(f'<rect x="{470 + i * 28}" y="{1012 + abs(i - 1.5) * 8:.0f}" width="27" height="88" rx="13" fill="#f2cba6"/>' for i in range(4)))


# ---------------------------------------------------------------- сцены
def room(t, p):
    return (wall() + window(700, 260, 300, 300, t) + portrait(540, 400, 1.0, p) + clock(210, 520, .62, t)
            + stove(800, 1560, .62) + door(70, 820, 330, 740, t) + hero_full(540, 1640, .62, look=(.8 * (p > 0), 0))
            + f'<ellipse cx="540" cy="260" rx="420" ry="420" fill="url(#glow)" opacity=".25"/>')


def s_room(t, k, p):
    body = room(t, p['p'])
    return cam(body, zk(p, k, (1.0, 1.08)), 540, 900)


def s_clock(t, k, p):
    strike = 1.0 if 'count' in p or p.get('bom') else 0
    body = wall() + clock(540, 760, 1.55, t, strike=strike)
    if p.get('bom'):
        f = max(0, 1 - t * 2.2)
        body += f'<rect width="{W}" height="{H}" fill="#fff6dc" opacity="{.35 * f:.2f}"/>'
    return cam(body, zk(p, k), 540, 760)


def s_door(t, k, p):
    feet = 1.0 if p.get('feet') else (min(1, max(0, (t - .3) * 2)) if p.get('knock') else 0)
    body = R(0, 0, W, H, '#2a2119') + door(120, 260, 840, 1360, t, feet=feet, knock=p.get('knock', 0))
    return cam(body, zk(p, k, (1.0, 1.06)), 540, p.get('fy', 1100))


def s_stove(t, k, p):
    body = wall() + stove(540, 1640, 1.25)
    body += f'<ellipse cx="540" cy="1260" rx="240" ry="200" fill="url(#dark)" opacity=".9"/>'
    return cam(f'<g filter="url(#blur5)">{body}</g>', 1 + .1 * ease(k), 540, 1250)


def s_hero(t, k, p):
    bgs = {'stove': lambda: wall() + stove(540, 1700, 1.05), 'door': lambda: R(0, 0, W, H, '#2a2119') + door(160, 300, 760, 1300, t, feet=1)}
    bg = f'<g filter="url(#blur)">{bgs[p["bg"]]()}</g>'
    br = 1 + .008 * math.sin(t * 2.4)
    blink = 1.2 < (t % 3.1) < 1.32
    body = (f'<g transform="translate(540 1920) scale(1 {br:.4f}) translate(-540 -1920)">' + sweater(540, 1060, 1.7, bottom=560)
            + head(540, 880, 2.15, look=p.get('look', (0, 0)), mouth='o', blink=blink) + (hand_mouth() if p.get('hand') else '') + '</g>')
    return cam(bg + body, zk(p, k, (1.0, 1.06)), 540, 900)


def s_eyes(t, k, p):
    body = f'<g filter="url(#blur)">{wall()}</g>' + head(540, 960, 5.4, look=(-1, 0), mouth='o')
    return cam(body, 1 + .06 * ease(k), 540, 960)


def s_portrait(t, k, p):
    body = wall() + portrait(540, 820, 2.6, p['p'])
    if p['p'] == 3:
        f = max(0, 1 - t * 3)
        body += f'<rect width="{W}" height="{H}" fill="#fff" opacity="{.4 * f:.2f}"/>'
        return cam(body, 1.05 + .08 * ease(k), 540, 820)
    return cam(body, 1.0 + .05 * ease(k), 540, 1000 - 180 * ease(k))


def s_split(t, k, p):
    top = cam(R(0, 0, W, 960, '#2a2119') + door(200, 80, 680, 1100, t, feet=1), 1.0, 540, 480)
    bot = f'<g transform="translate(0 960)">{wall()}{stove(540, 700, .9)}</g>'
    g = [f'<svg x="0" y="0" width="{W}" height="960" viewBox="0 0 {W} 960">{top}</svg>', f'<svg x="0" y="960" width="{W}" height="960" viewBox="0 960 {W} 960">{bot}</svg>',
         R(0, 952, W, 16, '#111')]
    for y, txt in ((560, 'ДВЕРЬ?'), (1200, 'ПЕЧЬ?')):
        g.append(f'<text x="540" y="{y}" {FAM} font-weight="900" font-size="150" fill="#fff" text-anchor="middle" filter="url(#tsh)">{txt}</text>')
    return ''.join(g)


def scribble(x, y, w, seed, col='#2c3f8f'):
    random.seed(seed); d = [f'M{x},{y}']; cx = x
    while cx < x + w:
        cx += random.randint(10, 18); d.append(f'L{cx},{y + random.randint(-9, 9)}')
    return f'<path d="{" ".join(d)}" stroke="{col}" stroke-width="4" fill="none" stroke-linejoin="round"/>'


def s_note(t, k, p):
    n = p['n']; reveal = p.get('reveal')
    bg = f'<g filter="url(#blur)">{wall()}{clock(220, 500, .7, t)}</g>'
    e = 1 - (1 - min(1, t * 2.6)) ** 3 if reveal != 1 else 1
    rot, dy = -16 + 13 * e, 900 * (1 - e)
    g = [bg, f'<g transform="translate(540 {1000 + dy:.0f}) rotate({rot:.2f})" filter="url(#soft)">', R(-400, -560, 800, 1120, '#fbfbf7')]
    for i in range(-400, 401, 34):
        g.append(R(i, -560, 1.5, 1120, '#bcd0e6'))
    for j in range(-560, 561, 34):
        g.append(R(-400, j, 800, 1.5, '#bcd0e6'))
    g.append(R(-320, -560, 3, 1120, '#e79a9a'))
    g.append(f'<text x="-280" y="-430" {FAM} font-weight="700" font-style="italic" font-size="54" fill="#2c3f8f">Пять правил на ночь</text>')
    g.append('<path d="M-280,-412 H300" stroke="#2c3f8f" stroke-width="4"/>')
    for i in range(5):
        y = -300 + i * 180
        cur = (i + 1 == n)
        if cur:
            hl = min(1, max(0, (t - .35) * 2.5)) if reveal != 1 else 1
            g.append(R(-290, y - 52, 640 * hl, 84, '#ffe36a', 'opacity=".75"'))
        g.append(f'<text x="-300" y="{y + 12}" {FAM} font-weight="800" font-size="50" fill="#2c3f8f" text-anchor="end">{i + 1}.</text>')
        if i == 4 and n == 5:
            if reveal:
                a = min(1, t * 2.2)
                g.append(f'<g opacity="{1 - a:.2f}" filter="url(#blur5)">{scribble(-280, y - 4, 500, 41, "#2c3f8f")}</g>')
                g.append(f'<text x="-280" y="{y + 12}" {FAM} font-weight="700" font-style="italic" font-size="46" fill="#b3201c" opacity="{a:.2f}">{RULES[4]}</text>')
            else:
                g.append(f'<g filter="url(#blur5)">{scribble(-280, y - 4, 500, 41)}{scribble(-280, y + 34, 380, 43)}</g>')
        elif cur:
            g.append(f'<text x="-280" y="{y + 12}" {FAM} font-weight="700" font-style="italic" font-size="46" fill="#2c3f8f">{RULES[i]}</text>')
        else:
            g += [scribble(-280, y - 6, 560 - (i % 2) * 80, i * 7), scribble(-280, y + 34, 380 + (i % 3) * 60, i * 7 + 3)]
    g += ['<ellipse cx="0" cy="-552" rx="70" ry="48" fill="#c8342c"/>', R(-26, -528, 52, 40, '#f1e7d2', 'rx="12"'),
          C(-26, -566, 11, '#fff'), C(22, -578, 8, '#fff'), C(32, -546, 7, '#fff'), '</g>']
    return cam(''.join(g), 1 + .03 * ease(k), 540, 1000)


SCN = {'room': s_room, 'clock': s_clock, 'door': s_door, 'stove': s_stove, 'hero': s_hero, 'eyes': s_eyes,
       'portrait': s_portrait, 'split': s_split, 'note': s_note}


# ---------------------------------------------------------------- поверх: свет, HUD, плашка, счёт, субтитры
def hud():
    return (f'<text x="1020" y="120" {FAM} font-weight="900" font-size="40" fill="#fff" text-anchor="end" filter="url(#tsh)">НОЧЬ, 00:00</text>'
            f'<text x="1020" y="166" {FAM} font-weight="900" font-size="30" fill="#f0a24a" text-anchor="end" filter="url(#tsh)">ИЗБА БАБУШКИ</text>')


def badge(n, t):
    if t < .12:
        return ''
    return ('<g transform="translate(60 210) rotate(-4)" filter="url(#soft)">' + R(0, 0, 400, 88, '#e8364e', 'rx="10"')
            + f'<text x="200" y="63" {FAM} font-weight="900" font-size="54" fill="#fff" text-anchor="middle">ПРАВИЛО №{n}</text></g>'
            + f'<text x="500" y="276" {FAM} font-weight="800" font-size="42" fill="#fff" filter="url(#tsh)">{n}/5</text>')


def count(p, t, d):
    c = p.get('count')
    if not c:
        return ''
    if c == 'go':
        return ''
    num = c[0] if len(c) == 1 or t < d / 2 else c[1]
    tt = t if len(c) == 1 or t < d / 2 else t - d / 2
    pop = 1 + .25 * max(0, 1 - tt * 5)
    col = '#ff2a2a' if num == 13 else '#fff'
    gl = '<ellipse cx="540" cy="1250" rx="420" ry="300" fill="url(#red)"/>' if num == 13 else ''
    return (gl + f'<g transform="translate(540 1330) scale({pop:.3f})"><text x="0" y="0" {FAM} font-weight="900" font-size="340" fill="{col}" '
            f'text-anchor="middle" filter="url(#tsh)">{num}</text></g>')


def subtitle(txt, t, d):
    if not txt:
        return ''
    words = txt.split()
    if len(words) > 4:  # делим на 2 половины по времени
        h = (len(words) + 1) // 2
        words = words[:h] if t < d * h / len(words) else words[h:]
    line = ' '.join(words)
    size = 64 if len(line) < 22 else 54
    return f'<text x="540" y="1640" {FAM} font-weight="800" font-size="{size}" fill="#fff" text-anchor="middle" filter="url(#tsh)">{line}</text>'


def frame(T):
    i = max(j for j, s in enumerate(SHOTS) if s[0] <= T)
    st, name, p, sub = SHOTS[i]
    en = SHOTS[i + 1][0] if i + 1 < len(SHOTS) else DUR
    d = en - st; t = T - st; k = min(1, t / d)
    body = SCN[name](t, k, p) + R(0, 0, W, H, 'url(#spot)')
    if name == 'note':
        body += badge(p['n'], t)
    body += count(p, t, d) + hud() + subtitle(sub, t, d)
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">{DEFS}{body}</svg>'


RJS = r"""const { chromium } = require('playwright'); const fs = require('fs'), path = require('path');
(async () => { const d = process.argv[2], a = +process.argv[3], b = +process.argv[4]; const br = await chromium.launch();
 const p = await br.newPage({ viewport: { width: 1080, height: 1920 } });
 const fl = fs.readdirSync(d).filter(f => f.endsWith('.svg')).sort().slice(a, b);
 for (const f of fl) { await p.goto('file://' + path.join(d, f));
  await p.screenshot({ path: path.join(d, f.replace('.svg', '.jpg')), type: 'jpeg', quality: 90 }); fs.unlinkSync(path.join(d, f)); }
 await br.close(); })();"""


def build_frames():
    shutil.rmtree(FR, ignore_errors=True); os.makedirs(FR)
    n = int(DUR * FPS)
    for f in range(n):
        open(os.path.join(FR, f'{f:05d}.svg'), 'w').write(frame(f / FPS))
    js = os.path.join(OUT, 'r.cjs'); open(js, 'w').write(RJS)
    nm = '/tmp/claude-0/s/166025854532/scratchpad/npm/node_modules'
    if not os.path.exists(os.path.join(OUT, 'node_modules')) and os.path.exists(nm):
        os.symlink(nm, os.path.join(OUT, 'node_modules'))
    P = 4; step = (n + P - 1) // P
    procs = [subprocess.Popen(['node', js, FR, str(i * step), str((i + 1) * step)], cwd=OUT) for i in range(P)]
    for pr in procs:
        assert pr.wait() == 0


def build_audio():
    """Голос + музыка автора тихо (×0.08), затухание в конце."""
    a = os.path.join(OUT, 'audio.m4a')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', VOICE, '-stream_loop', '-1', '-i', MUSIC, '-filter_complex',
                    f'[1:a]volume=0.08,atrim=0:{DUR},afade=t=in:d=1,afade=t=out:st={DUR - 2.5}:d=2.5[m];'
                    f'[0:a]apad=whole_dur={DUR}[v];[v][m]amix=inputs=2:duration=first:normalize=0[a]',
                    '-map', '[a]', '-c:a', 'aac', '-b:a', '160k', a], check=True)
    return a


def mux():
    dst = os.path.join(ROOT, 'videos', 'short_Hodiki.mp4')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(FPS), '-i', os.path.join(FR, '%05d.jpg'), '-i', os.path.join(OUT, 'audio.m4a'),
                    '-c:v', 'libx264', '-crf', '24', '-tune', 'animation', '-pix_fmt', 'yuv420p', '-c:a', 'copy', '-shortest', '-movflags', '+faststart', dst], check=True)
    print('→', dst)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    m = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if m == 'none':
        for s in SHOTS:
            print(f'{s[0]:6.2f}  {s[1]:9s} {s[3]}')
    elif m == 'test':  # отдельные кадры для проверки
        for T in map(float, sys.argv[2:]):
            open(os.path.join(OUT, f't_{T:05.2f}.svg'), 'w').write(frame(T))
    else:
        if m in ('all', 'frames'):
            build_frames()
        if m in ('all', 'audio', 'mux'):
            build_audio()
        if m in ('all', 'mux'):
            mux()
