"""Стиль №1 «Классика Ремастер» v2 (25.12.2026, «сделай получше»): 16:9, плоский вектор с обводкой,
детальные фоны (плитка, швы, тени, блики, таблички), объёмный свет (тёплые/холодные пятна, тень от предметов),
персонажи — упрощённые мультяшные из `doska/v25/chars.py` (SIMPLE) в полный рост, с тенью под ногами.
HUD «ДЕНЬ N / МЕСТО», карточка правила — листок блокнота (спираль, линовка, маркер), субтитры с жёлтым словом.
python3 remaster.py → art/classic/obrazec_*.png + obrazec_sheet.jpg"""
import math, os, random, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'shorts_dark', 'doska', 'v25'))
import chars  # noqa: E402

chars.SIMPLE = True
W, H = 1920, 1080
F = "Montserrat, Inter, sans-serif"
K = '#1b1714'
OL = ('<filter id="ol" x="-10%" y="-10%" width="120%" height="120%"><feMorphology in="SourceAlpha" operator="dilate" radius="3.2" result="d"/>'
      f'<feFlood flood-color="{K}"/><feComposite in2="d" operator="in" result="o"/><feMerge><feMergeNode in="o"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
      '<filter id="bl"><feGaussianBlur stdDeviation="14"/></filter>')


def R(x, y, w, h, fill, rx=0, sw=4, extra=''):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{K}" stroke-width="{sw}" {extra}/>'


def glow(x, y, r, col, op=.5):
    i = chars.uid()
    return (f'<defs><radialGradient id="{i}"><stop offset="0" stop-color="{col}" stop-opacity="{op}"/><stop offset="1" stop-color="{col}" stop-opacity="0"/></radialGradient></defs>'
            f'<circle cx="{x}" cy="{y}" r="{r}" fill="url(#{i})"/>')


def shadow(x, y, w):
    return f'<ellipse cx="{x}" cy="{y + 4}" rx="{w}" ry="{w * .16:.0f}" fill="#000" opacity=".28" filter="url(#bl)"/>'


def vignette(op=.55):
    return (f'<defs><radialGradient id="vg" cx=".5" cy=".48" r=".72"><stop offset=".55" stop-color="#000" stop-opacity="0"/>'
            f'<stop offset="1" stop-color="#000" stop-opacity="{op}"/></radialGradient></defs><rect width="{W}" height="{H}" fill="url(#vg)"/>')


def hud(day, place):
    return (f'<g transform="translate({W - 60} 70)"><text x="0" y="0" font-family="{F}" font-weight="900" font-size="46" fill="#fff" text-anchor="end" '
            f'stroke="#000" stroke-width="6" paint-order="stroke">{day}</text>'
            f'<text x="0" y="40" font-family="{F}" font-weight="800" font-size="26" fill="#ffb03a" text-anchor="end" stroke="#000" stroke-width="5" paint-order="stroke">{place}</text></g>')


def sub(words, key):
    sp = ' '.join(f'<tspan fill="{"#ffd23c" if w == key else "#fff"}">{w}</tspan>' for w in words)
    return (f'<text x="{W / 2}" y="1010" font-family="{F}" font-weight="900" font-size="58" text-anchor="middle" stroke="#000" stroke-width="10" '
            f'paint-order="stroke" stroke-linejoin="round" xml:space="preserve">{sp}</text>')


def note(x, y, n, lines, rot=-4, of=10):
    """Карточка правила — лист блокнота: спираль, линовка, поля, маркерный заголовок, тень."""
    w, h = 560, 400
    g = [f'<g transform="translate({x} {y}) rotate({rot})">',
         f'<rect x="10" y="16" width="{w}" height="{h}" rx="10" fill="#000" opacity=".35" filter="url(#bl)"/>',
         R(0, 0, w, h, '#fffdf4', 10, 4)]
    g += [f'<path d="M24,{y0} H{w - 20}" stroke="#a9c7e8" stroke-width="2.5"/>' for y0 in range(110, h - 10, 46)]
    g.append(f'<path d="M78,40 V{h - 8}" stroke="#ef8a8a" stroke-width="3"/>')
    for i in range(9):  # спираль
        cx = 50 + i * 58
        g.append(f'<circle cx="{cx}" cy="22" r="9" fill="#2b2b2b"/><path d="M{cx},-14 q14,8 0,36" stroke="#9aa0a8" stroke-width="7" fill="none" stroke-linecap="round"/>')
    g.append(f'<path d="M96,92 L{w - 150},86" stroke="#ffe14a" stroke-width="44" stroke-linecap="round" opacity=".75"/>'
             f'<text x="100" y="104" font-family="{F}" font-weight="900" font-size="48" fill="#d6202c">ПРАВИЛО №{n}</text>'
             f'<text x="{w - 30}" y="104" font-family="{F}" font-weight="800" font-size="28" fill="#6b6b6b" text-anchor="end">{n}/{of}</text>')
    for i, l in enumerate(lines):
        g.append(f'<text x="100" y="{196 + i * 46}" font-family="{F}" font-weight="800" font-style="italic" font-size="36" fill="#1d3c8a">{l}</text>')
    g.append(f'<path d="M{w - 120},{h - 46} q30,-30 70,0" stroke="#d6202c" stroke-width="6" fill="none" stroke-linecap="round"/></g>')
    return ''.join(g)


# ---------------------------------------------------------------- сцены

def kitchen():
    rnd = random.Random(4)
    g = [f'<rect width="{W}" height="{H}" fill="#2c3446"/>']
    # стена: плитка-фартук + обои с узором
    g.append(f'<rect width="{W}" height="520" fill="#3c4a62"/>' + ''.join(
        f'<circle cx="{x}" cy="{y}" r="5" fill="#46577a"/>' for x in range(40, W, 80) for y in range(40, 500, 80)))
    for r in range(6):
        for c in range(26):
            g.append(f'<rect x="{c * 76 - (38 if r % 2 else 0)}" y="{520 + r * 44}" width="74" height="42" fill="{rnd.choice(["#5d6c84", "#596880", "#61708a"])}" stroke="#3a465a" stroke-width="2"/>')
    # окно с ночным городом
    g.append(R(1180, 90, 420, 340, '#0f1830', 6, 8) + ''.join(
        f'<rect x="{1200 + i * 52}" y="{250 - (i % 3) * 40}" width="44" height="{180 + (i % 3) * 40}" fill="#17223e"/>' for i in range(8)))
    g += [f'<rect x="{1210 + rnd.randrange(360)}" y="{rnd.randrange(240, 410)}" width="10" height="12" fill="#f2c46d" opacity=".8"/>' for _ in range(14)]
    g.append(f'<circle cx="1520" cy="150" r="34" fill="#f4f0d8"/><path d="M1390,90 V430 M1180,250 H1600" stroke="{K}" stroke-width="10"/>'
             f'<rect x="1160" y="420" width="460" height="26" rx="4" fill="#d9d2c4" stroke="{K}" stroke-width="5"/>'
             f'<path d="M1210,360 l0,60 M1250,380 l0,40" stroke="#6aa06a" stroke-width="14" stroke-linecap="round"/><rect x="1196" y="392" width="72" height="30" rx="4" fill="#b55a3a" stroke="{K}" stroke-width="4"/>')
    # верхние шкафы
    for i in range(3):
        g.append(R(80 + i * 230, 70, 220, 260, '#8a6040', 6, 6) + R(96 + i * 230, 86, 188, 228, '#9b6e4a', 4, 3)
                 + f'<rect x="{170 + i * 230}" y="300" width="40" height="10" rx="5" fill="#d8c08a" stroke="{K}" stroke-width="3"/>')
    # холодильник
    g.append(R(1700, 300, 200, 640, '#e6e8ec', 18, 6) + f'<path d="M1700,520 H1900" stroke="{K}" stroke-width="5"/>'
             f'<rect x="1720" y="340" width="12" height="140" rx="6" fill="#9aa0a8" stroke="{K}" stroke-width="3"/><rect x="1720" y="560" width="12" height="180" rx="6" fill="#9aa0a8" stroke="{K}" stroke-width="3"/>'
             f'<rect x="1790" y="580" width="70" height="90" fill="#fff4a8" stroke="{K}" stroke-width="3" transform="rotate(6 1825 625)"/><circle cx="1825" cy="582" r="8" fill="#e5243b"/>'
             f'<rect x="1840" y="300" width="60" height="640" fill="#000" opacity=".12"/>')
    # столешница + нижние шкафы + плита
    g.append(R(40, 780, 1100, 34, '#c9b79a', 4, 6) + ''.join(R(60 + i * 270, 814, 260, 190, '#7a5236', 6, 5) + f'<rect x="{170 + i * 270}" y="840" width="40" height="10" rx="5" fill="#d8c08a" stroke="{K}" stroke-width="3"/>' for i in range(4)))
    g.append(R(600, 700, 260, 84, '#ececec', 6, 5) + ''.join(f'<ellipse cx="{x}" cy="704" rx="44" ry="10" fill="#3a3a3a" stroke="{K}" stroke-width="3"/>' for x in (660, 800))
             + R(640, 640, 120, 64, '#c0392b', 10, 5) + '<path d="M640,650 h-30 M760,650 h30" stroke="#1b1714" stroke-width="8" stroke-linecap="round"/>')
    # пол
    g.append(f'<rect y="1000" width="{W}" height="80" fill="#5b4636"/>' + ''.join(f'<path d="M{x},1000 l-30,80" stroke="#4a382b" stroke-width="4"/>' for x in range(0, W + 60, 120)))
    # стол и свеча (источник света)
    g.append(R(1020, 900, 520, 30, '#a0703f', 6, 6) + R(1050, 930, 26, 140, '#7a5236', 4, 5) + R(1486, 930, 26, 140, '#7a5236', 4, 5))
    g.append(R(1260, 840, 30, 62, '#f3ead6', 4, 4) + '<path d="M1275,840 q-14,-24 0,-44 q14,20 0,44Z" fill="#ffcf4a" stroke="#1b1714" stroke-width="3"/>'
             f'<rect x="1240" y="896" width="70" height="10" rx="4" fill="#9aa0a8" stroke="{K}" stroke-width="3"/>'
             f'<rect x="1340" y="860" width="60" height="44" rx="6" fill="#4d82c4" stroke="{K}" stroke-width="4"/><path d="M1340,872 h60" stroke="#fff" stroke-width="5"/>')
    # часы
    g.append(f'<circle cx="980" cy="200" r="62" fill="#f4f0e6" stroke="{K}" stroke-width="7"/><path d="M980,200 V160 M980,200 L1006,214" stroke="{K}" stroke-width="6" stroke-linecap="round"/>')
    # свет: холодная ночь + тёплый круг от свечи
    g.append(f'<rect width="{W}" height="{H}" fill="#0a1024" opacity=".38"/>' + glow(1275, 820, 620, '#ffb347', .55) + glow(1390, 260, 300, '#9fc0ff', .18))
    # персонажи (в полный рост, тень под ногами)
    p1, _ = chars.person(800, 1050, 1.15, mood='scared', look=(4, 0), hair='#4a2f1f', top='#4f6b45', pants='#2b2f36', arms=((10, 20), (60, 70)))
    p2, _ = chars.person(1080, 1050, 1.05, style='long', mood='worried', hair='#7a4424', skin='#f0c4a0', top='#8a4a6a', pants='#3a3f52', look=(-4, 0), arms=((8, 6), (8, 6)))
    g.append(shadow(800, 1050, 120) + shadow(1080, 1050, 110) + p1 + p2)
    g.append(vignette(.6) + hud('ДЕНЬ 1', 'КУХНЯ · 22:40'))
    g.append(note(90, 70, 2, ['Сначала ешь то,', 'что испортится', 'первым.'], rot=-4))
    g.append(sub(['СНАЧАЛА', 'ЕШЬ', 'ТО,', 'ЧТО', 'ИСПОРТИТСЯ'], 'ИСПОРТИТСЯ'))
    return ''.join(g)


def street():
    rnd = random.Random(7)
    g = ['<defs><linearGradient id="sk" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8fb6d8"/><stop offset="1" stop-color="#d9e6ee"/></linearGradient></defs>',
         f'<rect width="{W}" height="{H}" fill="url(#sk)"/>']
    g += [f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{rx * .35:.0f}" fill="#fff" opacity=".8"/>' for x, y, rx in ((300, 120, 140), (420, 140, 100), (1300, 90, 160), (1450, 120, 110))]
    # дальний план — дома бледнее
    for i, (x, w, h) in enumerate([(-40, 300, 420), (240, 260, 500), (480, 320, 380), (1200, 300, 460), (1480, 280, 520), (1740, 260, 400)]):
        g.append(f'<rect x="{x}" y="{700 - h}" width="{w}" height="{h}" fill="#a9b4c2" stroke="#7d8896" stroke-width="3"/>')
        g += [f'<rect x="{x + 24 + c * 56}" y="{700 - h + 30 + r * 70}" width="34" height="44" fill="#8c98a8"/>' for c in range((w - 40) // 56) for r in range((h - 60) // 70)]
    # ближний дом с магазином
    g.append(R(560, 220, 640, 520, '#d8a77a', 0, 6) + ''.join(R(600 + c * 150, 260 + r * 120, 90, 90, '#5f7894', 4, 5) + f'<path d="M{645 + c * 150},{260 + r * 120} v90" stroke="{K}" stroke-width="4"/>'
                                                              f'<rect x="{592 + c * 150}" y="{348 + r * 120}" width="106" height="12" fill="#efe4d4" stroke="{K}" stroke-width="3"/>' for c in range(4) for r in range(2)))
    g.append(R(560, 500, 640, 240, '#b5835a', 0, 6) + R(590, 540, 360, 190, '#9fd0e6', 4, 6) + R(990, 560, 160, 180, '#6a4a32', 4, 6)
             + R(620, 470, 500, 70, '#2f6b4a', 8, 6) + f'<text x="870" y="520" font-family="{F}" font-weight="900" font-size="46" fill="#fff" text-anchor="middle">ПРОДУКТЫ 24</text>'
             + '<path d="M600,560 l60,-20 M700,600 l80,-30" stroke="#fff" stroke-width="10" opacity=".55"/>'
             + ''.join(f'<rect x="{612 + i * 66}" y="{650 - (i % 2) * 20}" width="50" height="{60 + (i % 2) * 20}" fill="{c}" stroke="{K}" stroke-width="3"/>' for i, c in enumerate(['#e5243b', '#f2c43c', '#3a8a4a', '#e8833a', '#4d82c4'])))
    # тротуар, бордюр, дорога с разметкой
    g.append(f'<rect y="740" width="{W}" height="120" fill="#b9b4ac"/>' + ''.join(f'<path d="M{x},740 l-20,120" stroke="#a29d95" stroke-width="3"/>' for x in range(0, W + 40, 90))
             + f'<rect y="852" width="{W}" height="22" fill="#d8d4cc" stroke="{K}" stroke-width="4"/><rect y="874" width="{W}" height="206" fill="#4a4d55"/>'
             + ''.join(f'<rect x="{x}" y="924" width="120" height="14" fill="#f2f2f2"/>' for x in range(30, W, 240)))
    # фонарь, лавка, дерево, урна
    g.append(R(1250, 360, 20, 390, '#3a3f48', 4, 4) + '<path d="M1260,370 q50,-30 90,0" stroke="#1b1714" stroke-width="10" fill="none"/>' + R(1322, 362, 56, 30, '#f2e2a0', 8, 4)
             
             + R(340, 520, 34, 230, '#6a4a32', 4, 4) + f'<circle cx="357" cy="470" r="120" fill="#5a9a4a" stroke="{K}" stroke-width="6"/><circle cx="300" cy="430" r="70" fill="#6aaa5a"/>'
             + R(1820, 680, 60, 70, '#3a6a8a', 6, 4))
    # машина
    g.append(f'<g transform="translate(120 880)"><path d="M0,40 q0,-30 30,-34 l60,-40 h170 l60,40 h60 q24,0 24,24 v40 H0Z" fill="#d9473a" stroke="{K}" stroke-width="6" stroke-linejoin="round"/>'
             f'<path d="M100,-26 h70 v34 h-104Z M184,-26 h70 l40,34 h-110Z" fill="#a8d4ec" stroke="{K}" stroke-width="4"/>'
             f'<circle cx="80" cy="70" r="36" fill="#222" stroke="{K}" stroke-width="5"/><circle cx="300" cy="70" r="36" fill="#222" stroke="{K}" stroke-width="5"/>'
             '<circle cx="80" cy="70" r="14" fill="#9aa0a8"/><circle cx="300" cy="70" r="14" fill="#9aa0a8"/></g>')
    g.append(glow(1350, 380, 700, '#fff3c8', .35))
    p1, _ = chars.person(1420, 840, .98, mood='calm', hair='#4a2f1f', top='#d0703a', pants='#2b3a5a', look=(5, 0), arms=((8, 6), (40, 60)), talk=.8)
    p2, _ = chars.person(1640, 845, .95, style='neat', mood='smile', hair='#2a2a2a', top='#3a5a8a', pants='#2b2f36', collar='suit', glasses=True, look=(-5, 0))
    p3, _ = chars.person(470, 860, .8, style='long', mood='oh', hair='#c98a3a', skin='#f0c4a0', top='#5aa05a', pants='#3a3f52', arms=((30, 40), (8, 6)))
    g.append(shadow(1420, 840, 100) + shadow(1640, 845, 96) + shadow(470, 860, 80) + p1 + p2 + p3)
    g.append(vignette(.35) + hud('ДЕНЬ 3', 'УЛИЦА · 09:15'))
    g.append(sub(['ДЕНЬГИ', 'БОЛЬШЕ', 'НЕ', 'РАБОТАЮТ'], 'РАБОТАЮТ'))
    return ''.join(g)


SC = {'kuhnya': kitchen, 'ulica': street}

if __name__ == '__main__':
    out = os.path.join(HERE, 'out'); os.makedirs(out, exist_ok=True)
    for k, f in SC.items():
        open(os.path.join(out, k + '.svg'), 'w').write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}"><defs>{OL}</defs>{f()}</svg>')
    js = os.path.join(out, 'r.cjs')
    open(js, 'w').write("""const { chromium } = require('playwright'); const fs = require('fs'), path = require('path');
(async () => { const d = process.argv[2]; const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
for (const f of fs.readdirSync(d).filter(f => f.endsWith('.svg'))) { await p.setContent(fs.readFileSync(path.join(d, f), 'utf8'));
await p.screenshot({ path: path.join(d, f.replace('.svg', '.png')) }); } await b.close(); })();""")
    subprocess.run(['node', js, out], check=True, cwd=HERE)
    print('ok')
