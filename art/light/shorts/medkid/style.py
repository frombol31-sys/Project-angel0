"""Стиль №8 «Мем-флэт» (референс автора 23.12.2026 — чужой TikTok про Медкида; приёмы берём, рисовку не копируем):
плоские фигурки с толстой чёрной обводкой, руки-палочки, яркие фоны-«лучи» (sunburst), белая плашка-подпись сверху,
красные штампы, пузыри реплик, вставки телефона. Ноги в кадре всегда. Без мата в подписях.
python3 style.py → out/sample_*.png + sample_sheet.jpg"""
import math, os, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1080, 1920
F = "Montserrat, Inter, sans-serif"
K = '#151515'          # обводка
SK = '#f7dcc6'


def rays(c1, c2, cx=W / 2, cy=H * .45, n=22):
    g = [f'<rect width="{W}" height="{H}" fill="{c1}"/>']
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + .5) / n
        p = f'M{cx},{cy} L{cx + 3000 * math.cos(a0):.0f},{cy + 3000 * math.sin(a0):.0f} L{cx + 3000 * math.cos(a1):.0f},{cy + 3000 * math.sin(a1):.0f}Z'
        g.append(f'<path d="{p}" fill="{c2}"/>')
    g.append(f'<defs><radialGradient id="rv"><stop offset=".55" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".25"/></radialGradient></defs>'
             f'<rect width="{W}" height="{H}" fill="url(#rv)"/>')
    return ''.join(g)


def label(txt, y=230, fs=58):
    w = len(txt) * fs * .66 + 70
    return (f'<g transform="translate({W / 2} {y}) rotate(-1.5)"><rect x="{-w / 2:.0f}" y="-52" width="{w:.0f}" height="92" rx="16" fill="#fff" stroke="{K}" stroke-width="7"/>'
            f'<text y="14" font-family="{F}" font-weight="900" font-size="{fs}" fill="{K}" text-anchor="middle">{txt}</text></g>')


def bubble(txt, x, y, fs=70, col='#e8336a', rot=-4):
    w = len(txt) * fs * .64 + 70
    return (f'<g transform="translate({x} {y}) rotate({rot})"><path d="M{-w / 2:.0f},-60 H{w / 2:.0f} V50 H-20 L-60,110 L-50,50 H{-w / 2:.0f}Z" fill="#fff" stroke="{K}" stroke-width="7" stroke-linejoin="round"/>'
            f'<text y="18" font-family="{F}" font-weight="900" font-size="{fs}" fill="{col}" stroke="{K}" stroke-width="3" paint-order="stroke" text-anchor="middle">{txt}</text></g>')


def stamp(txt, x, y, rot=10, fs=44):
    w = len(txt) * fs * .66 + 40
    return (f'<g transform="translate({x} {y}) rotate({rot})" opacity=".92"><rect x="{-w / 2:.0f}" y="-40" width="{w:.0f}" height="72" rx="8" fill="none" stroke="#e5243b" stroke-width="7"/>'
            f'<text y="12" font-family="{F}" font-weight="900" font-size="{fs}" fill="#e5243b" text-anchor="middle">{txt}</text></g>')


def heart(x, y, s=1, col='#ff4f86'):
    return f'<path transform="translate({x} {y}) scale({s})" d="M0,10 C-30,-14 -14,-36 0,-20 C14,-36 30,-14 0,10Z" fill="{col}" stroke="{K}" stroke-width="{3 / s:.1f}"/>'


def legs(pants, shoe, sp=46, ln=230):
    return (f'<rect x="{-sp - 24}" y="0" width="48" height="{ln}" rx="6" fill="{pants}" stroke="{K}" stroke-width="7"/>'
            f'<rect x="{sp - 24}" y="0" width="48" height="{ln}" rx="6" fill="{pants}" stroke="{K}" stroke-width="7"/>'
            f'<path d="M{-sp - 34},{ln - 4} h62 q10,0 10,22 h-72Z" fill="{shoe}" stroke="{K}" stroke-width="7" stroke-linejoin="round"/>'
            f'<path d="M{sp - 28},{ln - 4} h62 q10,22 0,22 h-72Z" fill="{shoe}" stroke="{K}" stroke-width="7" stroke-linejoin="round"/>')


def arm(x, y, ang, ln=200, col=SK):
    a = math.radians(ang); ex, ey = x + ln * math.sin(a), y + ln * math.cos(a)
    return (f'<path d="M{x},{y} L{ex:.0f},{ey:.0f}" stroke="{K}" stroke-width="40" stroke-linecap="round"/>'
            f'<path d="M{x},{y} L{ex:.0f},{ey:.0f}" stroke="{col}" stroke-width="26" stroke-linecap="round"/>')


def hero(x, y, s=1.0, mood='calm', arms=(14, -14), back=False, extra=''):
    """Свой герой «Медкид»: белые острые волосы, тёмные очки, золотая цепь, белая футболка. y — уровень ступней."""
    g = [f'<g transform="translate({x} {y}) scale({s}) translate(0 -1000)">', '<g transform="translate(0 720)">' + legs('#23263a', '#f2f2f2') + '</g>']
    g.append(arm(-108, 430, -arms[0]) + arm(108, 430, -arms[1]))
    g.append(f'<path d="M-120,410 Q-150,420 -150,470 L-150,520 L-104,520 L-100,740 L100,740 L104,520 L150,520 L150,470 Q150,420 120,410 Q60,392 0,394 Q-60,392 -120,410Z" fill="#fbfbfb" stroke="{K}" stroke-width="7" stroke-linejoin="round"/>')
    g.append(f'<rect x="-34" y="348" width="68" height="56" fill="{SK}" stroke="{K}" stroke-width="7"/>')
    if not back:
        g.append(f'<path d="M-56,398 Q0,470 56,398" stroke="#e3b23c" stroke-width="12" fill="none"/><path d="M-56,398 Q0,470 56,398" stroke="#9a6d10" stroke-width="3" fill="none" stroke-dasharray="6 6"/>')
    # голова
    g.append(f'<ellipse cx="0" cy="250" rx="128" ry="122" fill="{SK}" stroke="{K}" stroke-width="7"/>')
    spikes = 'M-150,300 L-160,180 L-176,140 L-140,130 L-146,70 L-104,90 L-96,26 L-52,64 L-30,0 L0,52 L34,2 L52,64 L96,24 L104,90 L146,68 L140,130 L178,140 L160,180 L150,300'
    if back:
        g.append(f'<path d="{spikes} L120,340 L80,320 L40,350 L0,320 L-40,350 L-80,320 L-120,340Z" fill="#eef0f3" stroke="{K}" stroke-width="7" stroke-linejoin="round"/>'
                 + ''.join(f'<path d="M{x0},120 L{x0 * 1.1:.0f},320" stroke="#b9bec8" stroke-width="4"/>' for x0 in range(-90, 100, 30)))
    else:
        g.append(f'<path d="{spikes} L128,300 L118,200 L96,236 L80,180 L50,226 L30,172 L0,222 L-30,172 L-50,226 L-80,180 L-96,236 L-118,200 L-128,300Z" fill="#eef0f3" stroke="{K}" stroke-width="7" stroke-linejoin="round"/>'
                 '<path d="M-60,110 L-40,170 M20,100 L30,160 M80,120 L90,180" stroke="#b9bec8" stroke-width="5"/>')
        # очки
        g.append(f'<path d="M-104,246 h86 q6,0 6,8 q-4,44 -46,44 q-38,0 -46,-44 q0,-8 0,-8Z M104,246 h-86 q-6,0 -6,8 q4,44 46,44 q38,0 46,-44 q0,-8 0,-8Z" fill="#111" stroke="{K}" stroke-width="5"/>'
                 '<path d="M-18,256 h36" stroke="#111" stroke-width="8"/><path d="M-84,258 l20,0 M42,258 l20,0" stroke="#fff" stroke-width="7" stroke-linecap="round" opacity=".8"/>')
        m = {'calm': f'<path d="M-16,336 q16,6 32,0" stroke="{K}" stroke-width="7" fill="none" stroke-linecap="round"/>',
             'o': f'<ellipse cx="0" cy="336" rx="14" ry="17" fill="#5a1a1a" stroke="{K}" stroke-width="5"/>',
             'smile': f'<path d="M-26,326 q26,30 52,0Z" fill="#5a1a1a" stroke="{K}" stroke-width="6" stroke-linejoin="round"/>'}[mood]
        g.append(m)
    g.append(extra + '</g>')
    return ''.join(g)


def fan(x, y, s=1.0, hair='#7b4fc9', top='#2b2b3a', style='buns', skin='#e8b48e', arms=(150, -150)):
    """Фанатка: глаза-сердечки, рот-улыбка, руки вверх. y — ступни."""
    g = [f'<g transform="translate({x} {y}) scale({s}) translate(0 -1000)">', '<g transform="translate(0 740)">' + legs('#3a5ea8', '#fff', 40, 210) + '</g>']
    g.append(arm(-96, 450, -arms[0], 190, skin) + arm(96, 450, -arms[1], 190, skin))
    if style == 'long':
        g.append(f'<path d="M-150,250 Q-160,560 -130,640 L130,640 Q160,560 150,250Z" fill="{hair}" stroke="{K}" stroke-width="7"/>')
    g.append(f'<path d="M-110,430 Q-130,440 -130,480 L-96,760 L96,760 L130,480 Q130,440 110,430 Q0,404 -110,430Z" fill="{top}" stroke="{K}" stroke-width="7" stroke-linejoin="round"/>'
             f'<rect x="-28" y="380" width="56" height="56" fill="{skin}" stroke="{K}" stroke-width="7"/>'
             f'<ellipse cx="0" cy="280" rx="124" ry="118" fill="{skin}" stroke="{K}" stroke-width="7"/>')
    if style == 'buns':
        g.append(f'<circle cx="-104" cy="160" r="46" fill="{hair}" stroke="{K}" stroke-width="7"/><circle cx="104" cy="160" r="46" fill="{hair}" stroke="{K}" stroke-width="7"/>')
    if style == 'hood':
        g.append(f'<path d="M-150,420 Q-170,150 0,140 Q170,150 150,420 L120,420 Q130,220 0,214 Q-130,220 -120,420Z" fill="{hair}" stroke="{K}" stroke-width="7"/>')
    else:
        g.append(f'<path d="M-126,270 Q-130,150 0,150 Q130,150 126,270 Q90,214 40,222 Q0,190 -40,222 Q-90,214 -126,270Z" fill="{hair}" stroke="{K}" stroke-width="7" stroke-linejoin="round"/>')
    g.append(heart(-46, 282, 1.25) + heart(46, 282, 1.25) +
             f'<path d="M-40,326 Q0,390 40,326Z" fill="#7a1f2a" stroke="{K}" stroke-width="6" stroke-linejoin="round"/>'
             f'<ellipse cx="-80" cy="320" rx="18" ry="10" fill="#ff7a9a" opacity=".5"/><ellipse cx="80" cy="320" rx="18" ry="10" fill="#ff7a9a" opacity=".5"/></g>')
    return ''.join(g)


def phone(x, y, s, inner):
    return (f'<g transform="translate({x} {y}) scale({s})"><rect x="-260" y="-520" width="520" height="1040" rx="64" fill="#1b1b22" stroke="{K}" stroke-width="8"/>'
            f'<rect x="-236" y="-494" width="472" height="988" rx="46" fill="#fff"/><rect x="-60" y="-482" width="120" height="26" rx="13" fill="#1b1b22"/>{inner}</g>')


def scene_mirror():
    g = [f'<rect width="{W}" height="{H}" fill="#bfe4ee"/>'] + [f'<rect x="{x}" y="0" width="22" height="1200" fill="#acd8e4"/>' for x in range(0, W, 54)]
    g.append(f'<rect y="1080" width="{W}" height="160" fill="#fff"/>' + ''.join(f'<rect x="{x}" y="{1080 + (x // 60) % 2 * 40}" width="60" height="40" fill="#dfe3e8"/>' for x in range(0, W, 60))
             + ''.join(f'<rect x="{x}" y="{1120 - (x // 60) % 2 * 40}" width="60" height="40" fill="#dfe3e8"/>' for x in range(0, W, 60))
             + f'<rect y="1240" width="{W}" height="{H - 1240}" fill="#e3e6ec"/><path d="M0,1240 H{W}" stroke="{K}" stroke-width="6"/>')
    g.append(f'<defs><clipPath id="mc"><ellipse cx="540" cy="640" rx="290" ry="380"/></clipPath></defs>'
             f'<ellipse cx="540" cy="640" rx="318" ry="408" fill="#f4f6f8" stroke="{K}" stroke-width="8"/>'
             f'<ellipse cx="540" cy="640" rx="290" ry="380" fill="#d8eef6" stroke="{K}" stroke-width="6"/>'
             f'<g clip-path="url(#mc)">' + hero(540, 1300, .95, 'o', arms=(150, -150)) + '<path d="M330,380 L460,250 M360,470 L520,310" stroke="#fff" stroke-width="18" opacity=".55"/></g>')
    g.append(f'<rect x="200" y="1150" width="680" height="60" rx="20" fill="#fff" stroke="{K}" stroke-width="7"/>')
    g.append(hero(540, 1860, .78, back=True, arms=(150, -150)))
    g.append(label('ЭТО… Я?!', 150))
    return ''.join(g)


def scene_fans():
    g = [rays('#ff79b0', '#ff98c4')]
    g += [heart(x, y, sc, '#ff4f86') for x, y, sc in ((120, 420, 1), (930, 380, 1.3), (840, 620, .8), (200, 700, .7), (980, 900, .9), (90, 1000, 1.1))]
    g.append(bubble('БУЛОЧКА!!!', 520, 420, 92))
    g.append(fan(250, 1880, .95, '#7b4fc9', '#3a3a4e', 'hood') + fan(840, 1880, .95, '#f08a24', '#2b2b3a', 'buns')
             + fan(540, 1900, 1.05, '#1b1b1f', '#e8336a', 'long', '#c88a64'))
    g.append(f'<g transform="translate(820 820) rotate(8)"><rect x="-170" y="-60" width="340" height="120" fill="#fff" stroke="{K}" stroke-width="7"/>'
             f'<text y="22" font-family="{F}" font-weight="900" font-size="58" fill="#e8336a" text-anchor="middle">МОЯ!</text></g>')
    return ''.join(g)


def scene_phone():
    msgs = ['Доброе утро, булочка', 'Ты где???', 'Булочка ответь', 'Я тебя первая увидела', 'Доброе утро!!!']
    inner = [f'<text x="-200" y="-400" font-family="{F}" font-weight="900" font-size="34" fill="{K}">Сообщения</text>'
             f'<rect x="60" y="-436" width="150" height="50" rx="25" fill="#e5243b"/><text x="135" y="-401" font-family="{F}" font-weight="900" font-size="30" fill="#fff" text-anchor="middle">9 000</text>']
    cols = ['#ff79b0', '#f0a03c', '#7b4fc9', '#3cb8a0', '#e8c23c']
    for i, m in enumerate(msgs):
        yy = -330 + i * 150
        inner.append(f'<circle cx="-170" cy="{yy}" r="48" fill="{cols[i]}" stroke="{K}" stroke-width="5"/>' + heart(-170, yy + 6, .8, '#fff')
                     + f'<text x="-100" y="{yy - 8}" font-family="{F}" font-weight="900" font-size="28" fill="{K}">Фанатка {i + 1}</text>'
                     f'<text x="-100" y="{yy + 30}" font-family="{F}" font-weight="600" font-size="26" fill="#555">{m}</text>'
                     f'<path d="M-220,{yy + 70} H220" stroke="#e6e6e6" stroke-width="3"/>')
    g = [rays('#26285a', '#30336e'), phone(540, 1000, 1.1, ''.join(inner)), stamp('9 000', 800, 380, 12, 70), label('НЕ ОТКРЫВАЙ ТЕЛЕФОН', 200, 50)]
    g.append(hero(170, 1880, .42, 'o', arms=(40, -150)))
    return ''.join(g)


def scene_pelmeni():
    g = [rays('#ff9a2a', '#ffb34f')]
    g.append(f'<rect x="640" y="520" width="320" height="1060" fill="#8a5a36" stroke="{K}" stroke-width="8"/><circle cx="680" cy="1060" r="16" fill="#e3b23c" stroke="{K}" stroke-width="5"/>'
             f'<rect x="0" y="1580" width="{W}" height="{H - 1580}" fill="#c9783a"/><path d="M0,1580 H{W}" stroke="{K}" stroke-width="7"/>')
    for r in range(6):
        for c in range(6 - r):
            x, y = 520 + c * 96 + r * 48, 1580 - (r + 1) * 70
            g.append(f'<g transform="translate({x} {y})"><rect width="92" height="68" rx="6" fill="#fff" stroke="{K}" stroke-width="5"/><rect y="0" width="92" height="22" fill="#3a7bd5"/>'
                     f'<path d="M24,50 q22,-26 44,0Z" fill="#f3e6c8" stroke="{K}" stroke-width="3"/></g>')
    g.append(hero(250, 1700, .62, 'o', arms=(30, -160)))
    g.append(label('НЕ ГОВОРИ, ЧТО ЛЮБИШЬ', 200, 50) + stamp('200 ПАЧЕК', 760, 760, -8, 58))
    return ''.join(g)


SCENES = {'mirror': scene_mirror, 'fans': scene_fans, 'phone': scene_phone, 'pelmeni': scene_pelmeni}


def svg(body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}">{body}</svg>'


if __name__ == '__main__':
    out = os.path.join(HERE, 'out'); os.makedirs(out, exist_ok=True)
    for k, f in SCENES.items():
        open(os.path.join(out, f'sample_{k}.svg'), 'w').write(svg(f()))
    js = os.path.join(out, 'r.cjs')
    open(js, 'w').write("""const { chromium } = require('playwright'); const fs = require('fs'), path = require('path');
(async () => { const d = process.argv[2]; const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
for (const f of fs.readdirSync(d).filter(f => f.endsWith('.svg')).sort()) { await p.setContent(fs.readFileSync(path.join(d, f), 'utf8'));
await p.screenshot({ path: path.join(d, f.replace('.svg', '.png')) }); } await b.close(); })();""")
    subprocess.run(['node', js, out], check=True, cwd=HERE)
    ins = ' '.join(f'-i {os.path.join(out, "sample_" + k + ".png")}' for k in SCENES)
    subprocess.run(f'ffmpeg -v error -y {ins} -filter_complex "[0][1][2][3]hstack=4,scale=1600:-1" {os.path.join(HERE, "sample_sheet.jpg")}', shell=True, check=True)
    print('ok')
