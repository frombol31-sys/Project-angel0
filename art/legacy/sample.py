"""Образец стиля №7 «2.5D Legacy» (21.12.2026): плоский вектор без обводок, тёплый свет пятном, виньетка,
камера наезжает, на крупных планах фон размыт, предметы-вставки, листок с правилом на магните.
Свой сюжет-пример: «Дача деда Миши». Запуск: python3 art/legacy/sample.py → videos/obrazec_2.5D_Legacy.mp4 + кадры"""
import math, os, random, subprocess, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
OUT = os.path.join(HERE, 'out'); FR = os.path.join(OUT, 'frames')
W, H, FPS = 1920, 1080, 24
FAM = "font-family=\"Montserrat, Inter, Arial, sans-serif\""
SHOTS = [('room', 3.6), ('hero', 3.2), ('door', 3.0), ('rule', 4.2)]

DEFS = '''<defs>
<radialGradient id="spot" cx="50%" cy="45%" r="70%"><stop offset="0" stop-color="#fff3d6" stop-opacity=".22"/>
 <stop offset=".45" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".78"/></radialGradient>
<radialGradient id="bulb"><stop offset="0" stop-color="#ffe7a8" stop-opacity=".9"/><stop offset="1" stop-color="#ffe7a8" stop-opacity="0"/></radialGradient>
<linearGradient id="under" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffd98a" stop-opacity=".9"/><stop offset="1" stop-color="#ffd98a" stop-opacity="0"/></linearGradient>
<filter id="blur" x="-5%" y="-5%" width="110%" height="110%"><feGaussianBlur stdDeviation="16"/></filter>
<filter id="soft" x="-20%" y="-20%" width="140%" height="140%"><feDropShadow dx="0" dy="14" stdDeviation="16" flood-opacity=".45"/></filter>
</defs>'''


def R(x, y, w, h, f, extra=''):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{f}" {extra}/>'


def C(x, y, r, f, extra=''):
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{f}" {extra}/>'


def cam(body, z, fx=960, fy=540):
    return f'<g transform="translate({fx} {fy}) scale({z:.4f}) translate({-fx} {-fy})">{body}</g>'


def hud():
    return (f'<text x="1860" y="70" {FAM} font-weight="900" font-size="34" fill="#fff" text-anchor="end">НОЧЬ, 02:15</text>'
            f'<text x="1860" y="108" {FAM} font-weight="900" font-size="26" fill="#f0a24a" text-anchor="end">ДАЧА ДЕДА МИШИ</text>')


def light():
    return R(0, 0, W, H, 'url(#spot)')


# ---------------------------------------------------------------- фон-комната
def wall(col='#b7a582', line='#a3916f'):
    g = [R(0, 0, W, H, col)]
    for y in range(40, 900, 46):
        g.append(R(0, y, W, 4, line))
    random.seed(3)
    for _ in range(26):
        g.append(f'<ellipse cx="{random.randint(0, W)}" cy="{random.randint(40, 880)}" rx="7" ry="3" fill="#8e7c5d" opacity=".5"/>')
    g += [R(0, 0, W, 34, '#6d5d45'), R(0, 880, W, 200, '#4a3a2b'), R(0, 880, W, 12, '#3a2c20')]
    for x in range(0, W, 210):
        g.append(R(x, 892, 4, 190, '#3f3125'))
    return ''.join(g)


def window(x, y, w, h, t):
    g = [R(x - 18, y - 18, w + 36, h + 36, '#ecebe4'), R(x, y, w, h, '#1b2740')]
    for i in range(7):  # ёлки вдали
        fx = x + 20 + i * w / 7
        g.append(f'<polygon points="{fx:.0f},{y + h * .55:.0f} {fx + 34:.0f},{y + h * .85:.0f} {fx - 34:.0f},{y + h * .85:.0f}" fill="#101826"/>')
    g += [R(x + w * .58, y + h * .62, 90, 60, '#2a2018'), f'<polygon points="{x + w * .58 - 10},{y + h * .62} {x + w * .58 + 45},{y + h * .55} {x + w * .58 + 100},{y + h * .62}" fill="#dfe6ee"/>',
          R(x + w * .58 + 30, y + h * .66, 24, 22, '#ffcf6a'), R(x, y + h * .85, w, h * .15, '#cfd8e2')]
    random.seed(11)
    for i in range(46):  # метель
        sx = x + (random.random() * w + t * 90 * (0.6 + random.random())) % w
        sy = y + (random.random() * h + t * 160 * (0.5 + random.random())) % h
        g.append(C(sx, sy, 2 + random.random() * 2.5, '#fff', 'opacity=".8"'))
    for k in range(5):  # иней в углах
        g.append(f'<path d="M{x},{y + 20 + k * 22} l{40 + k * 12},{-20 - k * 6}" stroke="#e8f2ff" stroke-width="3" opacity=".5"/>')
    g += [R(x + w / 2 - 7, y, 14, h, '#ecebe4'), R(x, y + h * .42, w, 14, '#ecebe4'), R(x - 30, y + h + 18, w + 60, 22, '#d9d6cb')]
    g += [R(x + 40, y + h - 36, 46, 54, '#a8583a'), f'<ellipse cx="{x + 63}" cy="{y + h - 40}" rx="40" ry="26" fill="#3f6b3a"/>']  # горшок с цветком
    return ''.join(g)


def portrait(x, y):
    """Портрет деда Миши: борода, кепка (свой персонаж)."""
    return ''.join([R(x - 100, y - 125, 200, 250, '#4a3424'), R(x - 84, y - 109, 168, 218, '#d8d2c2'),
                    f'<ellipse cx="{x}" cy="{y + 95}" rx="70" ry="40" fill="#3e4a5a"/>', C(x, y - 5, 46, '#e9c3a0'),
                    f'<path d="M{x - 44},{y + 8} Q{x},{y + 80} {x + 44},{y + 8} Q{x},{y + 30} {x - 44},{y + 8}" fill="#e7e7e2"/>',
                    f'<path d="M{x - 50},{y - 28} Q{x},{y - 78} {x + 52},{y - 28} L{x + 64},{y - 22} L{x - 50},{y - 22}Z" fill="#4b4136"/>',
                    C(x - 16, y - 6, 4, '#2a211a'), C(x + 16, y - 6, 4, '#2a211a'),
                    f'<path d="M{x - 26},{y - 16} h16 M{x + 10},{y - 16} h16" stroke="#cfcfc8" stroke-width="5"/>'])


def tv_dresser(x, y):
    g = [R(x, y, 320, 300, '#5a3f2b'), R(x + 16, y + 30, 288, 70, '#654733'), R(x + 16, y + 116, 288, 70, '#654733'), R(x + 16, y + 202, 288, 70, '#654733')]
    for k in range(3):
        g.append(R(x + 140, y + 60 + k * 86, 40, 10, '#c9a86a'))
    g += [R(x + 40, y - 200, 240, 200, '#3a3330'), R(x + 60, y - 182, 160, 140, '#2c3a38'), R(x + 236, y - 170, 26, 26, '#8a7f72', 'rx="13"'),
          R(x + 236, y - 120, 26, 26, '#8a7f72', 'rx="13"'), f'<path d="M{x + 120},{y - 200} l-40,-80 M{x + 170},{y - 200} l40,-80" stroke="#2a2522" stroke-width="5"/>']
    return ''.join(g)


def bed(x, y, t, peek=1.0):
    g = [R(x - 10, y - 220, 20, 330, '#3b3b40'), C(x, y - 226, 18, '#c49a52'), R(x + 600, y - 160, 20, 270, '#3b3b40'), C(x + 610, y - 166, 18, '#c49a52'),
         R(x, y - 60, 610, 26, '#4a4a50'), R(x, y + 40, 610, 26, '#4a4a50')]
    g.append(R(x + 440, y - 110, 160, 70, '#efece4', 'rx="26"'))  # подушка
    hy = y - 130 + (1 - peek) * 60
    g.append(hero_head(x + 505, hy, .55, look=(-1, 0), mouth='o', t=t))
    cols = ['#9b3a32', '#2f5d46', '#c99a3e', '#3c4f7a', '#b0603c']  # плед в клетку
    for i in range(6):
        for j in range(2):
            g.append(R(x + 10 + i * 78, y - 96 + j * 44, 78, 44, cols[(i + j * 2) % 5]))
    g.append(R(x + 10, y - 100, 468, 8, '#00000033'))
    return ''.join(g)


def bulb(x, t):
    fl = .85 + .15 * math.sin(t * 23) * math.sin(t * 7)
    return (f'<path d="M{x},0 V110" stroke="#222" stroke-width="4"/>' + R(x - 12, 104, 24, 20, '#555')
            + f'<ellipse cx="{x}" cy="140" rx="260" ry="260" fill="url(#bulb)" opacity="{.45 * fl:.2f}"/>' + C(x, 140, 22, '#fff1c4'))


def room(t):
    return wall() + window(130, 200, 380, 330, t) + portrait(960, 300) + tv_dresser(1460, 600) + bed(700, 800, t) + bulb(960, t)


# ---------------------------------------------------------------- персонаж (свой: веснушки, шапка-ушанка нет — чёлка, свитер со снежинками)
def hero_head(x, y, s, look=(0, 0), mouth='o', blink=False, t=0):
    g = [f'<g transform="translate({x} {y}) scale({s})">',
         f'<ellipse cx="-92" cy="10" rx="16" ry="24" fill="#e2b48e"/><ellipse cx="92" cy="10" rx="16" ry="24" fill="#e2b48e"/>',
         '<ellipse cx="0" cy="0" rx="92" ry="104" fill="#f2cba6"/>',
         '<path d="M-94,-20 Q-100,-110 0,-112 Q100,-110 94,-20 Q70,-70 20,-64 Q-10,-48 -40,-66 Q-70,-62 -94,-20Z" fill="#5b3a24"/>']
    lx, ly = max(-6, min(6, look[0] * 6)), max(-5, min(5, look[1] * 5))
    for ex in (-36, 36):
        if blink:
            g.append(f'<path d="M{ex - 15},4 Q{ex},10 {ex + 15},4" stroke="#3a2618" stroke-width="5" fill="none"/>')
        else:
            g += [f'<ellipse cx="{ex}" cy="4" rx="16" ry="13" fill="#fff"/>', C(ex + lx, 4 + ly, 7.5, '#2a1c14')]
        g.append(f'<path d="M{ex - 18},-22 Q{ex},-32 {ex + 18},-24" stroke="#4a2e1c" stroke-width="7" fill="none" stroke-linecap="round"/>')
    for fx, fy in ((-50, 30), (-40, 38), (-58, 40), (50, 30), (40, 38), (58, 40)):
        g.append(C(fx, fy, 3, '#c98a64'))
    g += ['<path d="M0,10 Q-8,34 4,36" stroke="#d39b78" stroke-width="5" fill="none"/>',
          '<ellipse cx="0" cy="62" rx="12" ry="15" fill="#6a2a22"/>' if mouth == 'o' else '<path d="M-18,60 Q0,66 18,60" stroke="#6a2a22" stroke-width="6" fill="none"/>',
          '</g>']
    return ''.join(g)


def sweater(x, y, s):
    g = [f'<g transform="translate({x} {y}) scale({s})">', '<path d="M-260,420 Q-250,90 -120,60 L120,60 Q250,90 260,420Z" fill="#2f6a55"/>',
         R(-40, 20, 80, 60, '#f2cba6'), '<path d="M-70,60 Q0,110 70,60" stroke="#24533f" stroke-width="22" fill="none"/>']
    for i in range(-4, 5):  # полоса-зигзаг
        g.append(f'<polygon points="{i * 52 - 26},200 {i * 52},170 {i * 52 + 26},200" fill="#efe9dc"/>')
    g.append(R(-250, 200, 500, 10, '#efe9dc'))
    for sx, sy in ((-120, 280), (0, 300), (120, 280)):  # снежинки
        for a in range(0, 180, 60):
            r = math.radians(a)
            g.append(f'<path d="M{sx - 26 * math.cos(r):.0f},{sy - 26 * math.sin(r):.0f} L{sx + 26 * math.cos(r):.0f},{sy + 26 * math.sin(r):.0f}" stroke="#efe9dc" stroke-width="7"/>')
    g.append('</g>')
    return ''.join(g)


def s_hero(t, k):
    bg = f'<g filter="url(#blur)">{cam(room(t), 2.2, 520, 420)}</g>'
    br = 1 + .008 * math.sin(t * 2.4)
    blink = 1.55 < t < 1.68
    body = (f'<g transform="translate(960 1080) scale(1 {br:.4f}) translate(-960 -1080)">' + sweater(960, 600, 1.15)
            + hero_head(960, 470, 1.55, look=(.6, -.2), mouth='o', blink=blink)
            # рука у рта
            + '<path d="M700,1090 Q760,860 905,690" stroke="#2a5f4c" stroke-width="96" fill="none" stroke-linecap="round"/>'
            + R(880, 640, 50, 60, '#f2cba6', 'rx="20"')
            + ''.join(f'<rect x="{908 + i * 20}" y="{560 + abs(i - 1.5) * 6:.0f}" width="19" height="62" rx="9" fill="#f2cba6"/>' for i in range(4))
            + '<ellipse cx="900" cy="632" rx="22" ry="14" fill="#f2cba6"/>' + '</g>')
    return cam(bg + body, 1 + .05 * k, 960, 500)


# ---------------------------------------------------------------- вставка: дверь
def s_door(t, k):
    g = [R(0, 0, W, H, '#2a2119'), R(300, 0, 1320, H, '#7a5a3d')]
    for i in range(8):
        x = 300 + i * 165
        g += [R(x, 0, 4, H, '#5e4430'), R(x + 30, 0, 50, H, '#82603f', 'opacity=".5"')]
    random.seed(5)
    for _ in range(18):
        g.append(f'<ellipse cx="{random.randint(320, 1600)}" cy="{random.randint(40, 1040)}" rx="8" ry="4" fill="#5a4130" opacity=".7"/>')
    g += [R(300, 200, 1320, 60, '#5e4430'), R(300, 820, 1320, 60, '#5e4430')]
    g += [R(1380, 470, 170, 34, '#2b2b2e', 'rx="6"'), R(1420, 452, 26, 70, '#2b2b2e'), R(1540, 440, 40, 94, '#2b2b2e', 'rx="6"')]  # засов
    g += [C(960, 400, 34, 'none', 'stroke="#c9c2b5" stroke-width="8"'), C(960, 400, 16, '#120e0a')]  # глазок
    # полоска света под дверью и тени чьих-то ног
    fl = .7 + .3 * (math.sin(t * 17) > -.6)
    g.append(f'<rect x="300" y="1040" width="1320" height="40" fill="url(#under)" opacity="{fl:.2f}"/>')
    sh = min(1, max(0, (t - 1.0) * 1.5))
    g += [R(760, 1040, 120, 40, '#0b0806', f'opacity="{sh:.2f}"'), R(1000, 1040, 120, 40, '#0b0806', f'opacity="{sh:.2f}"')]
    return cam(''.join(g), 1 + .06 * k, 960, 600)


# ---------------------------------------------------------------- правило на листке
def scribble(x, y, w, seed, col='#2c3f8f'):
    random.seed(seed); d = [f'M{x},{y}']; cx = x
    while cx < x + w:
        cx += random.randint(10, 18); d.append(f'L{cx},{y + random.randint(-9, 9)}')
    return f'<path d="{" ".join(d)}" stroke="{col}" stroke-width="4" fill="none" stroke-linejoin="round"/>'


def note(k):
    e = 1 - (1 - min(1, k * 2.4)) ** 3
    rot, dy = -18 + 15 * e, 700 * (1 - e)
    g = [f'<g transform="translate(860 {560 + dy:.0f}) rotate({rot:.2f})" filter="url(#soft)">', R(-300, -400, 600, 800, '#fbfbf7')]
    for i in range(-300, 301, 30):
        g.append(R(i, -400, 1.5, 800, '#bcd0e6'))
    for j in range(-400, 401, 30):
        g.append(R(-300, j, 600, 1.5, '#bcd0e6'))
    g.append(R(-240, -400, 3, 800, '#e79a9a'))
    hl = min(1, max(0, (k - .45) * 3))
    g.append(R(-200, -215, 440 * hl, 56, '#ffe36a', 'opacity=".75"'))  # маркер
    g.append(f'<text x="-200" y="-300" {FAM} font-weight="600" font-style="italic" font-size="34" fill="#2c3f8f">Если дед не вернётся…</text>')
    g.append('<path d="M-200,-288 H230" stroke="#2c3f8f" stroke-width="3"/>')
    for i in range(5):
        y = -190 + i * 112
        g.append(f'<text x="-225" y="{y + 10}" {FAM} font-weight="800" font-size="36" fill="#2c3f8f" text-anchor="end">{i + 1}.</text>')
        g += [scribble(-200, y - 6, 420 - (i % 2) * 60, i * 7), scribble(-200, y + 30, 300 + (i % 3) * 50, i * 7 + 3)]
    # магнит-грибок (свой реквизит вместо клубнички)
    g += ['<ellipse cx="0" cy="-392" rx="58" ry="40" fill="#c8342c"/>', R(-22, -372, 44, 34, '#f1e7d2', 'rx="10"'),
          C(-22, -404, 9, '#fff'), C(18, -414, 7, '#fff'), C(26, -388, 6, '#fff'), '</g>']
    return ''.join(g)


def badge(k):
    if k < .12:
        return ''
    return ('<g transform="translate(70 70) rotate(-4)" filter="url(#soft)">' + R(0, 0, 330, 74, '#e8364e', 'rx="8"')
            + f'<text x="165" y="53" {FAM} font-weight="900" font-size="44" fill="#fff" text-anchor="middle">ПРАВИЛО №1</text></g>'
            + f'<text x="430" y="122" {FAM} font-weight="800" font-size="34" fill="#fff">1/5</text>')


def s_rule(t, k):
    bg = f'<g filter="url(#blur)">{R(0, 0, W, H, "#6b6660")}{R(1400, 0, 40, H, "#8a847b")}</g>'
    return cam(bg, 1 + .03 * k) + note(k)


SCN = {'room': lambda t, k: cam(room(t), 1 + .12 * k, 1000, 640), 'hero': s_hero, 'door': s_door, 'rule': s_rule}

if __name__ == '__main__':
    shutil.rmtree(FR, ignore_errors=True); os.makedirs(FR)
    n = 0; T = 0
    for name, d in SHOTS:
        for i in range(int(d * FPS)):
            t = i / FPS; k = t / d
            body = SCN[name](t, k) + light() + hud() + (badge(k) if name == 'rule' else '')
            open(os.path.join(FR, f'{n:05d}.svg'), 'w').write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}">{DEFS}{body}</svg>')
            n += 1
    js = os.path.join(OUT, 'r.cjs')
    open(js, 'w').write(r"""const { chromium } = require('playwright'); const fs = require('fs'), path = require('path');
(async () => { const d = process.argv[2]; const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
 for (const f of fs.readdirSync(d).filter(f => f.endsWith('.svg')).sort()) { await p.goto('file://' + path.join(d, f));
  await p.screenshot({ path: path.join(d, f.replace('.svg', '.jpg')), type: 'jpeg', quality: 92 }); fs.unlinkSync(path.join(d, f)); }
 await b.close(); })();""")
    nm = '/tmp/claude-0/s/166025854532/scratchpad/npm/node_modules'
    if not os.path.exists(os.path.join(OUT, 'node_modules')) and os.path.exists(nm):
        os.symlink(nm, os.path.join(OUT, 'node_modules'))
    subprocess.run(['node', js, FR], check=True, cwd=OUT)
    dst = os.path.join(ROOT, 'videos', 'obrazec_2.5D_Legacy.mp4')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(FPS), '-i', os.path.join(FR, '%05d.jpg'), '-c:v', 'libx264', '-crf', '24',
                    '-tune', 'animation', '-pix_fmt', 'yuv420p', dst], check=True)
    print('ok', n, 'кадров →', dst)
