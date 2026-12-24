"""Обложки 1280×720 в стиле «ночные правила» (референс автора: заголовок 2 строки белый/красный, плашка-время,
испуганный герой с листком «N ПРАВИЛ», монстр со светящимися глазами, жёлтая плашка «ПРАВИЛО №1»).
Герой — bust() из kompyuter/video/serial.py (наш стиль), монстры свои.
Запуск: python3 thumb.py  → ../../../videos/oblozhki/prevyu/*.png"""
import importlib.util, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
KV = os.path.abspath(os.path.join(HERE, '..', 'kompyuter', 'video'))
OUTD = os.path.abspath(os.path.join(HERE, '..', '..', '..', 'videos', 'oblozhki', 'prevyu'))
os.chdir(KV)
spec = importlib.util.spec_from_file_location('serial', os.path.join(KV, 'serial.py'))
S = importlib.util.module_from_spec(spec); sys.argv = ['x']; spec.loader.exec_module(S)
FONT, HAND, MONO, rect, poly = S.FONT, S.HAND, S.MONO, S.rect, S.poly

W, H = 1280, 720
DEFS = S.DEFS.replace('</defs>', '<radialGradient id="redwall" cx=".55" cy=".45" r=".75"><stop offset="0" stop-color="#d8442a"/>'
                      '<stop offset=".6" stop-color="#8a1c12"/><stop offset="1" stop-color="#2a0806"/></radialGradient>'
                      '<radialGradient id="eyeglow" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#ff2a1a" stop-opacity=".9"/><stop offset="1" stop-color="#ff2a1a" stop-opacity="0"/></radialGradient>'
                      '<radialGradient id="warmglow" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#ffb040" stop-opacity=".9"/><stop offset="1" stop-color="#ffb040" stop-opacity="0"/></radialGradient>'
                      '<radialGradient id="coldglow" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#9ec4ff" stop-opacity=".9"/><stop offset="1" stop-color="#9ec4ff" stop-opacity="0"/></radialGradient>'
                      '<linearGradient id="dark" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#16131c"/><stop offset="1" stop-color="#050408"/></linearGradient></defs>')
OLT = 'stroke="#0b0b10" stroke-width="14" paint-order="stroke" stroke-linejoin="round"'


def title(a, b, size=92):
    return (f'<g transform="translate(40 120) rotate(-2)"><text x="0" y="0" {FONT} font-size="{size}" fill="#fff" {OLT}>{a}</text>'
            f'<text x="0" y="{size * 1.02:.0f}" {FONT} font-size="{size}" fill="#e8262a" {OLT}>{b}</text></g>')


def clock(t):
    return (f'<g transform="translate(1080 40)"><rect x="0" y="0" width="170" height="64" rx="10" fill="#e8262a" stroke="#0b0b10" stroke-width="5"/>'
            f'<text x="85" y="47" {MONO} font-size="44" fill="#fff" text-anchor="middle">{t}</text></g>')


def rule_tag(t='ПРАВИЛО №1'):
    return (f'<g transform="translate(940 650)"><rect x="0" y="0" width="300" height="48" fill="#ffd21f" stroke="#0b0b10" stroke-width="5"/>'
            f'<text x="150" y="35" {FONT} font-size="30" fill="#0b0b10" text-anchor="middle">{t}</text></g>')


def paper(n, x=250, y=520, rot=-8):
    return (f'<g transform="translate({x} {y}) rotate({rot})" filter="url(#sh)"><rect x="-130" y="-80" width="260" height="170" fill="#f6f2e6" stroke="#0b0b10" stroke-width="5"/>'
            f'<text x="0" y="-22" {FONT} font-size="{min(40, int(380 / len(n)))}" fill="#c0262a" text-anchor="middle">{n}</text>'
            + ''.join(f'<path d="M-100,{12 + i * 22} H{90 - (i % 2) * 40}" stroke="#555" stroke-width="5"/>' for i in range(3)) + '</g>')


def hero(x, y, s, mood='oh', glow=None):
    return f'<g transform="translate({x} {y}) scale({s}) translate(-540 -1100)">{S.bust(0.5, mood, (6, -2), glow=glow, sway=False, blink_ok=False)}</g>'


def city():
    g = []
    for i, (x, w, h) in enumerate([(-20, 200, 380), (190, 160, 300), (360, 220, 420), (600, 180, 330)]):
        g.append(rect(x, H - h, w, h, '#3a1410', extra='opacity=".75"'))
        for r in range(int(h / 50)):
            for c in range(int(w / 45)):
                if (r * 7 + c * 3 + i) % 5 == 0:
                    g.append(rect(x + 14 + c * 45, H - h + 20 + r * 50, 22, 28, '#ffcf6a', extra='opacity=".75"'))
    return ''.join(g)


def mannequin(cx, cy, s=1.0, arm=True):
    """Свой манекен: гладкая бежевая голова без волос, шов по лбу, красные глаза-угли, нарисованная улыбка со стежками."""
    sk = '#e9dcc8'
    g = [f'<g transform="translate({cx} {cy}) scale({s})">']
    g.append(f'<circle cx="0" cy="-10" r="170" fill="url(#eyeglow)" opacity=".35"/>')
    g.append(f'<path d="M-150,420 Q-160,170 -60,140 L60,140 Q160,170 150,420Z" fill="#2a2a30" stroke="#0b0b10" stroke-width="8"/>')
    g.append(f'<rect x="-28" y="80" width="56" height="80" fill="{sk}" stroke="#0b0b10" stroke-width="8"/><path d="M-28,120 h56" stroke="#a89a86" stroke-width="5"/>')
    if arm:
        g.append(f'<path d="M120,190 Q210,120 230,-10" stroke="#2a2a30" stroke-width="50" fill="none" stroke-linecap="round"/>'
                 f'<path d="M120,190 Q210,120 230,-10" stroke="#0b0b10" stroke-width="62" fill="none" stroke-linecap="round" opacity="0"/>'
                 f'<ellipse cx="232" cy="-40" rx="34" ry="44" fill="{sk}" stroke="#0b0b10" stroke-width="7"/>'
                 + ''.join(f'<path d="M{214 + i * 12},-78 v-30" stroke="{sk}" stroke-width="14" stroke-linecap="round"/>' for i in range(4)))
    g.append(f'<ellipse cx="0" cy="-20" rx="110" ry="135" fill="{sk}" stroke="#0b0b10" stroke-width="9"/>')
    g.append('<path d="M-104,-60 Q0,-80 104,-60" stroke="#a89a86" stroke-width="5" fill="none"/>'
             + ''.join(f'<path d="M{x},-72 v18" stroke="#a89a86" stroke-width="4"/>' for x in range(-80, 90, 26)))
    for x in (-44, 44):
        g.append(f'<ellipse cx="{x}" cy="-20" rx="30" ry="22" fill="#1a0604" stroke="#0b0b10" stroke-width="5"/>'
                 f'<circle cx="{x}" cy="-20" r="13" fill="#ff2a1a"/><circle cx="{x}" cy="-20" r="6" fill="#ffd8a0"/>'
                 f'<circle cx="{x}" cy="-20" r="40" fill="url(#eyeglow)"/>')
    g.append('<path d="M-60,50 Q0,92 60,50" stroke="#7a1a1a" stroke-width="8" fill="none" stroke-linecap="round"/>'
             + ''.join(f'<path d="M{x},{56 + 0.006 * x * x * -1 + 20:.0f} l0,-16" stroke="#3a0a0a" stroke-width="4"/>' for x in range(-48, 56, 16)))
    g.append('<path d="M60,-110 l18,40 l-10,30" stroke="#a89a86" stroke-width="4" fill="none"/>')
    g.append('</g>')
    return ''.join(g)


def doorway(x, y, w, h, label=None):
    g = [rect(x - 16, y - 16, w + 32, h + 16, '#4a2a1a', extra='stroke="#0b0b10" stroke-width="8"'), rect(x, y, w, h, 'url(#dark)')]
    if label:
        g.append(f'<g transform="translate({x + w / 2} {y - 40})"><rect x="-70" y="-26" width="140" height="44" rx="6" fill="#dfe6ea" stroke="#0b0b10" stroke-width="4"/>'
                 f'<text x="0" y="8" {FONT} font-size="28" fill="#1a2a3a" text-anchor="middle">{label}</text></g>')
    return ''.join(g)


def monitor_face(x, y, w):
    h = w * .625
    return (rect(x - 16, y - 16, w + 32, h + 32, '#16171c', rx=14, extra='stroke="#0b0b10" stroke-width="8"')
            + f'<svg x="{x}" y="{y}" width="{w}" height="{h:.0f}" viewBox="0 0 800 500">{S.scr_face(0.5, 1.35)}</svg>'
            + f'<circle cx="{x + w / 2}" cy="{y + h / 2}" r="{w * .7:.0f}" fill="url(#eyeglow)" opacity=".35"/>'
            + rect(x + w / 2 - 30, y + h + 16, 60, 60, '#16171c') + rect(x + w / 2 - 110, y + h + 70, 220, 18, '#16171c', rx=6))


def svg(body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">{DEFS}{body}</svg>'


def vign():
    return '<rect width="1280" height="720" fill="url(#vig)" opacity=".7"/>'


THUMBS = {
    'manekeny_A': svg(rect(0, 0, W, H, 'url(#redwall)') + city() + doorway(820, 150, 380, 570, 'WC')
                      + mannequin(1010, 380, .95) + hero(470, 540, .46) + paper('10 ПРАВИЛ', 190, 600, -8) + vign()
                      + title('ИХ ВСЕГДА', 'ШЕСТЬ…') + clock('03:00') + rule_tag()),
    'manekeny_B': svg(rect(0, 0, W, H, 'url(#redwall)') + city()
                      + mannequin(760, 400, .7, arm=False) + mannequin(1100, 390, .9)
                      + f'<g opacity=".55">{mannequin(930, 360, .55, arm=False)}</g>'
                      + hero(440, 540, .46) + paper('6 МАНЕКЕНОВ', 190, 600, -6) + vign()
                      + title('НЕ ПЕРЕСЧИТЫВАЙ', 'МАНЕКЕНОВ', 78) + clock('03:33') + rule_tag()),
    'kompyuter_A': svg(rect(0, 0, W, H, 'url(#redwall)') + city() + monitor_face(760, 190, 460)
                       + hero(450, 540, .46, glow='#ff4a4a') + paper('ПРОЧТИ МЕНЯ', 190, 600, -7) + vign()
                       + title('НЕ ОТВЕЧАЙ', 'КОМПЬЮТЕРУ') + clock('03:00') + rule_tag()),
}


def creature(cx, cy, s=1.0, skin='#e9dcc8', eye='#ff2a1a', hair=None, mouth='smile', body='#2a2a30', arms_up=False, glow=True):
    """Общий «жуткий» персонаж для обложек: голова-овал, светящиеся глаза, рот: smile/teeth/flat."""
    g = [f'<g transform="translate({cx} {cy}) scale({s})">']
    if glow:
        g.append(f'<circle cx="0" cy="-10" r="190" fill="url(#eyeglow)" opacity=".3"/>')
    g.append(f'<path d="M-160,440 Q-170,170 -60,140 L60,140 Q170,170 160,440Z" fill="{body}" stroke="#0b0b10" stroke-width="8"/>')
    if arms_up:
        for sx in (-1, 1):
            g.append(f'<path d="M{sx * 130},200 Q{sx * 230},120 {sx * 250},-20" stroke="{body}" stroke-width="50" fill="none" stroke-linecap="round"/>'
                     f'<ellipse cx="{sx * 252}" cy="-50" rx="32" ry="42" fill="{skin}" stroke="#0b0b10" stroke-width="7"/>')
    g.append(f'<rect x="-28" y="80" width="56" height="80" fill="{skin}" stroke="#0b0b10" stroke-width="8"/>')
    g.append(f'<ellipse cx="0" cy="-20" rx="110" ry="135" fill="{skin}" stroke="#0b0b10" stroke-width="9"/>')
    if hair:
        g.append(f'<path d="M-112,-20 Q-120,-170 0,-160 Q120,-170 112,-20 Q90,-110 0,-100 Q-90,-110 -112,-20Z" fill="{hair}" stroke="#0b0b10" stroke-width="8"/>')
    for x in (-44, 44):
        g.append(f'<ellipse cx="{x}" cy="-20" rx="30" ry="22" fill="#1a0604" stroke="#0b0b10" stroke-width="5"/>'
                 f'<circle cx="{x}" cy="-20" r="15" fill="{eye}"/><circle cx="{x}" cy="-20" r="6" fill="#fff8e0"/>')
        if glow:
            g.append(f'<circle cx="{x}" cy="-20" r="42" fill="{eye}" opacity=".25"/>')
    if mouth == 'teeth':
        g.append('<path d="M-80,40 Q0,120 80,40 Q0,80 -80,40Z" fill="#1a0404" stroke="#0b0b10" stroke-width="6"/>'
                 + ''.join(f'<path d="M{x},{48 + 0.004 * (6400 - x * x):.0f} l8,-18 l8,18" fill="#f4f0e0"/>' for x in range(-70, 70, 16)))
    elif mouth == 'flat':
        g.append('<path d="M-46,60 H46" stroke="#5a2a2a" stroke-width="8" stroke-linecap="round"/>')
    else:
        g.append('<path d="M-60,50 Q0,92 60,50" stroke="#7a1a1a" stroke-width="8" fill="none" stroke-linecap="round"/>')
    g.append('</g>')
    return ''.join(g)


def blocky(cx, cy, s=1.0):
    """Блочная сущность с праздничным колпаком (ночной обходчик) — своя."""
    g = [f'<g transform="translate({cx} {cy}) scale({s})"><circle cx="0" cy="0" r="200" fill="url(#eyeglow)" opacity=".3"/>',
         '<rect x="-150" y="120" width="300" height="320" fill="#3a3a6a" stroke="#0b0b10" stroke-width="9"/>',
         '<rect x="-230" y="130" width="80" height="230" fill="#3a3a6a" stroke="#0b0b10" stroke-width="9"/><rect x="150" y="130" width="80" height="230" fill="#3a3a6a" stroke="#0b0b10" stroke-width="9"/>',
         '<rect x="-130" y="-130" width="260" height="250" fill="#d8c8a8" stroke="#0b0b10" stroke-width="9"/>',
         '<path d="M-80,-130 L0,-330 L80,-130Z" fill="#e8262a" stroke="#0b0b10" stroke-width="8"/>'
         '<path d="M-56,-190 L56,-190 M-30,-250 L30,-250" stroke="#ffd21f" stroke-width="16"/><circle cx="0" cy="-334" r="20" fill="#ffd21f" stroke="#0b0b10" stroke-width="6"/>']
    for x in (-55, 55):
        g.append(f'<rect x="{x - 28}" y="-60" width="56" height="44" fill="#1a0604" stroke="#0b0b10" stroke-width="5"/><rect x="{x - 13}" y="-50" width="26" height="24" fill="#ff2a1a"/>'
                 f'<circle cx="{x}" cy="-38" r="44" fill="#ff2a1a" opacity=".22"/>')
    g.append('<rect x="-80" y="30" width="160" height="40" fill="#1a0404" stroke="#0b0b10" stroke-width="5"/>'
             + ''.join(f'<rect x="{x}" y="30" width="14" height="16" fill="#f4f0e0"/>' for x in range(-74, 70, 20)))
    g.append('</g>')
    return ''.join(g)


def cake(cx, cy, s=1.0):
    g = [f'<g transform="translate({cx} {cy}) scale({s})">', '<ellipse cx="0" cy="90" rx="150" ry="30" fill="#ddd" stroke="#0b0b10" stroke-width="6"/>',
         '<rect x="-120" y="0" width="240" height="90" fill="#f0a0b8" stroke="#0b0b10" stroke-width="7"/><ellipse cx="0" cy="0" rx="120" ry="26" fill="#ffd0dc" stroke="#0b0b10" stroke-width="7"/>',
         '<path d="M-120,40 q30,24 60,0 q30,24 60,0 q30,24 60,0 q30,24 60,0" fill="none" stroke="#fff" stroke-width="10"/>']
    for x in (-60, 0, 60):
        g.append(f'<rect x="{x - 7}" y="-60" width="14" height="56" fill="#7ac0ff" stroke="#0b0b10" stroke-width="4"/><ellipse cx="{x}" cy="-74" rx="10" ry="16" fill="#ffb020"/>')
    g.append('</g>')
    return ''.join(g)


def snow(n=70):
    import random
    r = random.Random(5)
    return ''.join(f'<circle cx="{r.uniform(0, W):.0f}" cy="{r.uniform(0, H):.0f}" r="{r.uniform(2, 6):.1f}" fill="#fff" opacity="{r.uniform(.4, .9):.2f}"/>' for _ in range(n))


def spruce(x, y, h, col='#1a0a08'):
    return ''.join(poly([(x, y - h + i * h * .22), (x - h * (.18 + i * .07), y - h * .55 + i * h * .2), (x + h * (.18 + i * .07), y - h * .55 + i * h * .2)], col) for i in range(4)) + rect(x - 8, y - h * .1, 16, h * .1, col)


def train_window(x, y, w, h):
    return (rect(x - 22, y - 22, w + 44, h + 44, '#6a6e78', rx=30, extra='stroke="#0b0b10" stroke-width="8"') + rect(x, y, w, h, 'url(#dark)', rx=20)
            + ''.join(f'<path d="M{x + 40 + i * 90},{y + 30} l-60,{h - 60}" stroke="#fff" stroke-width="6" opacity=".08"/>' for i in range(4)))


def crossed(icon, x, y, size=90):
    return (f'<g transform="translate({x} {y})"><circle r="{size * .75:.0f}" fill="#16131c" stroke="#0b0b10" stroke-width="6"/>'
            f'<text y="{size * .33:.0f}" font-family="Noto Color Emoji" font-size="{size}" text-anchor="middle">{icon}</text>'
            f'<path d="M{-size * .6:.0f},{-size * .6:.0f} L{size * .6:.0f},{size * .6:.0f}" stroke="#e8262a" stroke-width="14" stroke-linecap="round"/></g>')



# ================================================================ версия 2.5D (по замечанию автора: перспектива, свои палитры, не всё красное)
person = S.person


def persp(b, wall, left, right, floor, ceil, lines=None):
    x0, y0, x1, y1 = b
    g = [poly([(0, 0), (W, 0), (x1, y0), (x0, y0)], ceil), poly([(0, 0), (x0, y0), (x0, y1), (0, H)], left),
         poly([(W, 0), (x1, y0), (x1, y1), (W, H)], right), poly([(0, H), (x0, y1), (x1, y1), (W, H)], floor), rect(x0, y0, x1 - x0, y1 - y0, wall)]
    if lines:
        for i in range(1, 9):
            k = i / 9
            g.append(f'<path d="M{lerp(0, x0, 0):.0f},{H} L{lerp(x0, x1, k):.0f},{y1}" stroke="{lines}" stroke-width="3" opacity=".5"/>'.replace(f'M0,{H}', f'M{W * k:.0f},{H}'))
        for j in range(1, 6):
            t = (j / 6) ** 1.8
            yy = lerp(y1, H, t); xl = lerp(x0, 0, t); xr = lerp(x1, W, t)
            g.append(f'<path d="M{xl:.0f},{yy:.0f} H{xr:.0f}" stroke="{lines}" stroke-width="3" opacity=".5"/>')
    return ''.join(g)


def lerp(a, b, k):
    return a + (b - a) * k


GLOWID = {'#ff3a2a': 'eyeglow', '#ffb040': 'warmglow', '#9ec4ff': 'coldglow'}


def glow(x, y, r, col, op=.5):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="url(#{GLOWID[col]})" opacity="{min(1, op * 2):.2f}"/>'


def hero25(x=330, y=1110, s=1.32, top='#3a5a8a', label='10 ПРАВИЛ', mood='scared', look=(6, 0)):
    body, hand = person(x, y, s, mood=mood, look=look, arms=((18, 140), (18, 140)), top=top, hair='#4a2c1a', skin='#eab894')
    hx, hy = hand
    return body + paper(label, hx - 40, hy + 30, -8)


def tint(col, op):
    return rect(0, 0, W, H, col, extra=f'opacity="{op}"')


def shopwin(x0, y0, x1, y1, col):
    return poly([(x0, y0), (x1, y0 + 30), (x1, y1 - 30), (x0, y1)], col, extra='stroke="#0b0b10" stroke-width="6"')


TH = {}
# 1. Все ослепли — день, серо-голубая улица
TH['1_Vse_oslepli_NEW'] = svg(
    persp((760, 170, 1020, 470), '#bcd4e8', '#7a8898', '#8a96a6', '#6a6e78', '#bcd4e8', '#555a66')
    + ''.join(shopwin(60 + i * 130, 90 + i * 40, 150 + i * 120, 560 - i * 30, '#2a3a4a') for i in range(5))
    + ''.join(rect(1080 + i * 50, 110 + i * 30, 34, 300 - i * 50, '#2a3a4a') for i in range(3))
    + creature(890, 400, .34, skin='#d9b08c', eye='#f4f8ff', hair='#3a2416', mouth='flat', body='#4a5a7a', arms_up=True, glow=False)
    + creature(1100, 440, .55, skin='#e3b890', eye='#f4f8ff', hair='#6a3a20', mouth='flat', body='#7a4a5a', arms_up=True, glow=False)
    + hero25(320, 1110, 1.32) + vign() + title('ТОЛЬКО ТЫ', 'ВСЁ ВИДИШЬ') + clock('ДЕНЬ 1') + rule_tag())
# 2. Отключили всё — тёмная синяя квартира, свеча
TH['2_Otklyuchili_vsyo_NEW'] = svg(
    persp((740, 190, 1000, 470), '#1a2238', '#141a2c', '#161e32', '#1e1a24', '#10141f', '#2a2a3a')
    + rect(810, 230, 120, 240, '#05060a', extra='stroke="#3a2a1a" stroke-width="10"')
    + creature(870, 360, .3, skin='#1a1a20', eye='#ff3a2a', mouth='flat', body='#0a0a10')
    + rect(1060, 150, 160, 260, '#0a1020', extra='stroke="#2a3050" stroke-width="12"')
    + crossed('💡', 1150, 520, 60) + crossed('🚿', 1050, 600, 60) + crossed('🔥', 1180, 640, 60)
    + glow(560, 560, 260, '#ffb040', .35) + rect(548, 560, 22, 70, '#f4ecd8') + '<ellipse cx="559" cy="548" rx="10" ry="18" fill="#ffc040"/>'
    + hero25(320, 1110, 1.32, top='#4a4a5a') + tint('#ffb040', .05) + vign() + title('ОТКЛЮЧИЛИ', 'ВСЁ СРАЗУ') + clock('00:00'))
# 3. Ночной обходчик — зелёный офисный коридор с лампами
TH['3_Nochnoy_obhodchik_NEW'] = svg(
    persp((780, 200, 1000, 440), '#6a7a5a', '#4a5a40', '#56664a', '#3a4030', '#c8d8b0', '#2a3020')
    + ''.join(rect(lerp(300, 860, k), lerp(10, 190, k), lerp(300, 60, k), lerp(26, 8, k), '#f4ffe8') for k in (0, .45, .75))
    + ''.join(rect(1040 + i * 70, 230 + i * 20, 46, 330 - i * 40, '#4a3a2a', extra='stroke="#0b0b10" stroke-width="5"') for i in range(2))
    + blocky(890, 330, .4) + cake(1080, 600, .6)
    + hero25(320, 1110, 1.32, top='#3a5a6a', label='6 ПРАВИЛ') + tint('#a0ff80', .06) + vign()
    + title('НЕ ЕШЬ', 'ЕГО ТОРТ') + clock('03:33') + rule_tag('ПРАВИЛО №2'))
# 4. Ночной поезд — коридор вагона, жёлто-коричневый
win = ''.join(train_window(lerp(1030, 1170, k), lerp(140, 70, k), lerp(90, 120, k), lerp(170, 300, k)) for k in (0,))
TH['4_Nochnoy_poezd_NEW'] = svg(
    persp((760, 190, 960, 450), '#8a6a3a', '#a07a44', '#6a4a2a', '#5a3a22', '#d8c090', '#3a2416')
    + ''.join(poly([(lerp(960, W, k), lerp(230, 140 - 20 * k, k)), (lerp(960, W, k + .2), lerp(230, 100, k + .2)),
                    (lerp(960, W, k + .2), lerp(400, 560, k + .2)), (lerp(960, W, k), lerp(400, 520 - 10 * k, k))], '#0a0e18', extra='stroke="#c8b080" stroke-width="10"') for k in (.05, .45))
    + f'<svg x="1060" y="150" width="190" height="380" viewBox="-200 -260 400 800">{creature(0, 0, 1, skin="#e8e0d4", eye="#ff2a1a", mouth="teeth", body="#1c2030")}</svg>'
    + ''.join(rect(lerp(380, 820, k), lerp(20, 180, k), lerp(160, 40, k), 18, '#fff4c8') for k in (0, .5))
    + hero25(320, 1110, 1.32, top='#6a3a3a') + tint('#ffc060', .06) + vign()
    + title('НЕ ОГЛЯДЫВАЙСЯ', 'НА СТАНЦИЮ', 80) + clock('03:00') + rule_tag())
# 5. Тайга — ночь, синий снег
TH['5_Taiga_NEW'] = svg(
    rect(0, 0, W, H, '#1a2a4a') + '<circle cx="1050" cy="120" r="50" fill="#eef"/>' + glow(1050, 120, 160, '#9ec4ff', .4)
    + poly([(0, 470), (W, 420), (W, H), (0, H)], '#dfe8f4')
    + ''.join(spruce(x, y, h, '#0e1a2e') for x, y, h in ((620, 470, 260), (760, 450, 340), (1240, 470, 420), (900, 440, 200)))
    + rect(160, 360, 200, 120, '#4a3020', extra='stroke="#0b0b10" stroke-width="6"') + poly([(140, 370), (260, 290), (380, 370)], '#e8eef8', extra='stroke="#0b0b10" stroke-width="6"')
    + rect(230, 400, 50, 40, '#ffb040')
    + creature(1000, 400, .55, skin='#20140e', eye='#ffb020', mouth='teeth', body='#20140e', arms_up=True)
    + poly([(0, 540), (W, 500), (W, H), (0, H)], '#e8eef8', extra='opacity=".85"') + snow(90)
    + hero25(320, 1110, 1.32, top='#7a2a2a') + vign() + title('ОН ЗОВЁТ', 'ТЕБЯ ПО ИМЕНИ') + clock('−40°') + rule_tag())
# Манекены — ночной ТЦ, фиолетово-бирюзовый
TH['manekeny_A'] = svg(
    persp((760, 200, 1000, 450), '#2a2a4a', '#22224a', '#26264e', '#3a3a5c', '#1a1a34', '#5a5a80')
    + shopwin(30, 120, 220, 560, '#4ae0e0') + shopwin(240, 170, 360, 520, '#e04ac0')
    + rect(820, 240, 120, 210, '#05060a', extra='stroke="#8a8ab0" stroke-width="8"') + f'<text x="880" y="230" {FONT} font-size="26" fill="#cfe" text-anchor="middle">WC</text>'
    + mannequin(880, 380, .33) + mannequin(1120, 420, .6, arm=False)
    + hero25(320, 1110, 1.32) + vign() + title('ИХ ВСЕГДА', 'ШЕСТЬ…') + clock('03:00') + rule_tag())
TH['manekeny_B'] = svg(
    persp((760, 200, 1000, 450), '#2a2a4a', '#22224a', '#26264e', '#3a3a5c', '#1a1a34', '#5a5a80')
    + shopwin(1050, 150, 1260, 560, '#4ae0e0')
    + mannequin(820, 380, .3, arm=False) + mannequin(960, 390, .4, arm=False) + f'<g opacity=".5">{mannequin(1080, 400, .5, arm=False)}</g>' + mannequin(1180, 430, .62)
    + hero25(320, 1110, 1.32) + vign() + title('НЕ ПЕРЕСЧИТЫВАЙ', 'МАНЕКЕНОВ', 78) + clock('03:33') + rule_tag())
# Компьютер — синяя комната, красный экран
TH['kompyuter_A'] = svg(
    persp((700, 180, 1080, 470), '#232a46', '#1a2038', '#1c223a', '#2a2030', '#1b2034', '#3a3050')
    + glow(930, 330, 260, '#ff3a2a', .35) + monitor_face(800, 220, 270)
    + hero25(320, 1110, 1.32, label='ПРОЧТИ МЕНЯ') + tint('#ff2a1a', .05) + vign() + title('НЕ ОТВЕЧАЙ', 'КОМПЬЮТЕРУ') + clock('03:00') + rule_tag())
THUMBS = TH

RJS = r"""
const { chromium } = require('playwright'); const fs = require('fs'), path = require('path');
(async () => { const d = path.resolve(process.argv[2]); const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1280, height: 720 } });
  for (const f of fs.readdirSync(d).filter(f => f.endsWith('.svg'))) {
    await p.goto('file://' + path.join(d, f)); await p.evaluate(() => document.fonts.ready.then(() => 1));
    await p.screenshot({ path: path.join(d, f.replace('.svg', '.png')) }); fs.unlinkSync(path.join(d, f)); }
  await b.close(); })();
"""

if __name__ == '__main__':
    os.makedirs(OUTD, exist_ok=True)
    for k, v in THUMBS.items():
        open(os.path.join(OUTD, f'{k}.svg'), 'w').write(v)
    open(os.path.join(KV, 'out_thumb.cjs'), 'w').write(RJS)
    subprocess.run(['node', os.path.join(KV, 'out_thumb.cjs'), OUTD], check=True, cwd=KV)
    os.remove(os.path.join(KV, 'out_thumb.cjs'))
    print('ok →', OUTD)
