"""Хук «Чата бабушек» по референсу автора (TikTok «Судная ночь», 23.12.2026; приёмы берём, рисовку не копируем):
общий план дома на рассвете → зелёная рамка на окне героя → камера наезжает в окно; сверху слева красный таймер-чип,
сверху по центру панель-счётчик из квадратиков, которые заполняются (у нас — бабушки в сети, 6 из 6);
субтитры по одному-двум словам, ключевое слово жёлтым/оранжевым. Из горящих окон бабушек летят пузыри сообщений.
Запуск: python3 hook.py [frames|mp4]  → out/hook/*.jpg, out/hook.mp4 (5 с, 24 fps, с моей музыкой)."""
import json, math, os, subprocess, sys, random

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS, DUR = 1080, 1920, 24, 5.0
FONT = "Montserrat, Inter, sans-serif"
OUT = os.path.join(HERE, 'out', 'hook')
R = random.Random(3)

COLS, ROWS = 6, 9
BX, BY, BW, BH = 230, 560, 620, 1180          # главный дом
WW, WH = 64, 82
HERO = (3, 4)                                   # окно Вити: колонка, этаж сверху
GRAN = [(0, 1), (5, 2), (1, 5), (4, 6), (2, 7), (5, 8)]   # окна бабушек (светятся экраном)
LIT = {(R.randrange(COLS), R.randrange(ROWS)) for _ in range(10)} - set(GRAN) - {HERO}
NAMES = [('В', '#e86a8a'), ('Г', '#f0a03c'), ('Н', '#8a6ae8'), ('Т', '#3cb8a0'), ('З', '#e8c23c'), ('Б', '#9a9a9a')]
SUBS = [(0.0, 'ТЕБЯ', '#fff'), (0.45, 'ДОБАВИЛИ', '#fff'), (0.95, 'В ЧАТ', '#fff'), (1.35, 'БАБУШЕК', '#ffd23c'),
        (1.95, 'ПОДЪЕЗДА.', '#ff9a3c'), (2.7, 'ДВЕСТИ СОРОК СЕМЬ', '#fff'), (3.55, 'НЕПРОЧИТАННЫХ.', '#ffd23c')]
MSGS = ['Доброе утро!', 'Витя?', 'Розы для всех', 'Кто новенький?', 'Хорошего дня', 'Ты в шапке?']


def ease(x):
    x = max(0, min(1, x)); return x * x * (3 - 2 * x)


def win_xy(c, r):
    gx = (BW - 2 * 50 - COLS * WW) / (COLS - 1); gy = (BH - 220 - ROWS * WH) / (ROWS - 1)
    return BX + 50 + c * (WW + gx), BY + 60 + r * (WH + gy)


def city(t):
    g = ['<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1c2140"/>'
         '<stop offset=".55" stop-color="#3a3560"/><stop offset=".85" stop-color="#b8657a"/><stop offset="1" stop-color="#f0a070"/></linearGradient>'
         '<radialGradient id="glw"><stop offset="0" stop-color="#9fd8ff" stop-opacity=".55"/><stop offset="1" stop-color="#9fd8ff" stop-opacity="0"/></radialGradient>'
         '<radialGradient id="sun"><stop offset="0" stop-color="#ffd9a0" stop-opacity=".9"/><stop offset="1" stop-color="#ffb070" stop-opacity="0"/></radialGradient></defs>'
         f'<rect width="{W}" height="{H}" fill="url(#sky)"/><circle cx="880" cy="1560" r="420" fill="url(#sun)"/>']
    for i in range(40):  # звёзды гаснут
        g.append(f'<circle cx="{R.random() * W:.0f}" cy="{R.random() * 700:.0f}" r="{R.random() * 2 + 1:.1f}" fill="#fff" opacity="{.25 + .4 * R.random():.2f}"/>')
    rr = random.Random(9)
    for k, (x, w, h) in enumerate([(-40, 220, 760), (900, 260, 820), (120, 160, 560), (820, 140, 600)]):  # дома сзади
        y = 1740 - h
        g.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#2a2a48"/>')
        for yy in range(y + 30, 1700, 54):
            for xx in range(x + 18, x + w - 20, 40):
                if rr.random() < .25:
                    g.append(f'<rect x="{xx}" y="{yy}" width="20" height="26" fill="#f2c66a" opacity=".55"/>')
    # главный дом: панельки, швы, балконы
    g.append(f'<rect x="{BX - 14}" y="{BY - 30}" width="{BW + 28}" height="36" fill="#4a4a66"/>'
             f'<rect x="{BX}" y="{BY}" width="{BW}" height="{BH}" fill="#5c5c7c"/>'
             f'<rect x="{BX + BW - 120}" y="{BY}" width="120" height="{BH}" fill="#000" opacity=".12"/>'
             f'<rect x="{BX + 400}" y="{BY - 80}" width="10" height="50" fill="#3a3a52"/><path d="M{BX + 380},{BY - 80} h50" stroke="#3a3a52" stroke-width="6"/>')
    for r in range(ROWS + 1):
        y = BY + 30 + r * (BH - 220) / ROWS
        g.append(f'<path d="M{BX},{y:.0f} H{BX + BW}" stroke="#4c4c6a" stroke-width="3"/>')
    pulse = .5 + .5 * math.sin(t * 6)
    for c in range(COLS):
        for r in range(ROWS):
            x, y = win_xy(c, r)
            if (c, r) == HERO:
                fill = '#cfeaff'
            elif (c, r) in GRAN:
                fill = '#a8dcff'
            elif (c, r) in LIT:
                fill = '#f4c86a'
            else:
                fill = '#262a44'
            g.append(f'<rect x="{x - 5:.0f}" y="{y - 5:.0f}" width="{WW + 10}" height="{WH + 10}" fill="#46465e"/>'
                     f'<rect x="{x:.0f}" y="{y:.0f}" width="{WW}" height="{WH}" fill="{fill}"/>'
                     f'<path d="M{x + WW / 2:.0f},{y:.0f} v{WH} M{x:.0f},{y + 28:.0f} h{WW}" stroke="#46465e" stroke-width="4"/>')
            if (c, r) in GRAN or (c, r) == HERO:
                g.append(f'<circle cx="{x + WW / 2:.0f}" cy="{y + WH / 2:.0f}" r="70" fill="url(#glw)"/>')
            if (c, r) in GRAN:  # силуэт бабушки в платке с телефоном
                g.append(f'<path d="M{x + 14:.0f},{y + WH:.0f} q0,-34 18,-36 q-12,-6 -8,-20 q6,-14 20,-10 q14,4 10,20 q-2,6 -8,10 q18,4 18,36Z" fill="#3a3550" opacity=".75"/>')
    hx, hy = win_xy(*HERO)
    g.append(f'<rect x="{hx - 14:.0f}" y="{hy - 14:.0f}" width="{WW + 28}" height="{WH + 28}" fill="none" stroke="#3cff8a" '
             f'stroke-width="{5 + 3 * pulse:.1f}" rx="4" opacity="{min(1, t / .4):.2f}"/>')
    # подъезд, козырёк, лавочка
    ey = BY + BH - 160
    g.append(f'<rect x="{BX + 250}" y="{ey}" width="120" height="160" fill="#2a2638"/><rect x="{BX + 230}" y="{ey - 20}" width="160" height="22" fill="#3a3a52"/>'
             f'<rect x="{BX + 292}" y="{ey - 56}" width="36" height="24" rx="4" fill="#2f6bd0"/><text x="{BX + 310}" y="{ey - 37}" font-family="{FONT}" font-weight="900" font-size="18" fill="#fff" text-anchor="middle">3</text>'
             f'<circle cx="{BX + 310}" cy="{ey + 4}" r="10" fill="#ffe08a"/><circle cx="{BX + 310}" cy="{ey + 4}" r="40" fill="#ffe08a" opacity=".15"/>'
             f'<rect x="{BX + 410}" y="{BY + BH - 46}" width="150" height="12" fill="#6a4a30"/><rect x="{BX + 420}" y="{BY + BH - 34}" width="8" height="34" fill="#3a2a1c"/>'
             f'<rect x="{BX + 542}" y="{BY + BH - 34}" width="8" height="34" fill="#3a2a1c"/>'
             f'<rect x="0" y="{BY + BH}" width="{W}" height="{H - BY - BH}" fill="#2a2636"/>')
    # пузыри сообщений летят из окон бабушек к окну Вити
    for i, (c, r) in enumerate(GRAN):
        t0 = .5 + i * .42; p = (t - t0) / 1.1
        if 0 < p < 1:
            sx, sy = win_xy(c, r); sx += WW / 2; sy += 10
            e = ease(p); x = sx + (hx + WW / 2 - sx) * e; y = sy + (hy - sy) * e - 120 * math.sin(math.pi * e)
            sc = .6 + .4 * math.sin(math.pi * min(1, p * 1.4))
            txt = MSGS[i]; w = 22 + 15 * len(txt)
            g.append(f'<g transform="translate({x:.0f} {y:.0f}) scale({sc:.2f})" opacity="{min(1, (1 - p) * 4):.2f}">'
                     f'<rect x="{-w / 2:.0f}" y="-30" width="{w}" height="50" rx="22" fill="#fff"/><path d="M-10,18 l-8,16 l22,-14Z" fill="#fff"/>'
                     f'<text x="0" y="3" font-family="{FONT}" font-weight="800" font-size="24" fill="#2a2a3a" text-anchor="middle">{txt}</text></g>')
    return ''.join(g), (hx + WW / 2, hy + WH / 2)


def hud(t):
    n = min(247, int(247 * ease((t - .3) / 3.6)))
    tm = '05:30' if t < 3.3 else '05:31'
    g = [f'<g transform="translate(40 70)"><rect width="390" height="56" rx="8" fill="#140c10" fill-opacity=".85" stroke="#e8343c" stroke-width="3"/>'
         f'<circle cx="30" cy="28" r="9" fill="#ff3b3b" opacity="{.4 + .6 * (int(t * 2) % 2):.1f}"/>'
         f'<text x="52" y="38" font-family="{FONT}" font-weight="800" font-size="26" fill="#ff5a5a">НЕПРОЧИТАННЫХ {n}</text></g>'
         f'<text x="{W - 40}" y="110" font-family="{FONT}" font-weight="900" font-size="40" fill="#fff" text-anchor="end">{tm}</text>']
    a = ease((t - 1.0) / .35)
    if a > 0:
        g.append(f'<g transform="translate({W / 2} {250 + (1 - a) * -40:.0f})" opacity="{a:.2f}"><rect x="-300" y="-70" width="600" height="190" rx="16" fill="#1a1626" fill-opacity=".92"/>'
                 f'<text x="0" y="-22" font-family="{FONT}" font-weight="800" font-size="28" fill="#cfc8e8" text-anchor="middle">БАБУШКИ В СЕТИ</text>')
        k = min(6, int((t - 1.25) / .3) + 1) if t > 1.25 else 0
        for i, (ch, col) in enumerate(NAMES):
            x = -255 + i * 88
            on = i < k
            g.append(f'<rect x="{x}" y="0" width="74" height="74" rx="12" fill="{col if on else "#2e2a3e"}"/>')
            if on:
                lab = ch if i < 5 else '=^.^='
                g.append(f'<text x="{x + 37}" y="{50 if i < 5 else 45}" font-family="{FONT}" font-weight="900" font-size="{40 if i < 5 else 18}" fill="#fff" text-anchor="middle">{lab}</text>')
        if k:
            g.append(f'<text x="0" y="108" font-family="{FONT}" font-weight="900" font-size="30" fill="#ffd23c" text-anchor="middle">{k} ИЗ 6</text>')
        g.append('</g>')
    cur = [s for s in SUBS if s[0] <= t][-1:]
    if cur:
        st, word, col = cur[0]; pop = 1 + .18 * max(0, 1 - (t - st) / .12)
        fs = 92 if len(word) < 12 else 78
        g.append(f'<g transform="translate({W / 2} 1460) scale({pop:.2f})"><text x="0" y="0" font-family="{FONT}" font-weight="900" font-size="{fs}" '
                 f'fill="{col}" stroke="#000" stroke-width="12" paint-order="stroke" stroke-linejoin="round" text-anchor="middle">{word}</text></g>')
    return ''.join(g)


def frame(t):
    sc_svg, (fx, fy) = city(t)
    z = 1 + 2.4 * ease((t - .6) / 3.9)           # наезд в окно героя
    cx = W / 2 + (fx - W / 2) * ease((t - .6) / 3.9); cy = H / 2 + (fy - H / 2) * ease((t - .6) / 3.9)
    shake = 3 * math.sin(t * 40) if 1.35 < t < 1.6 else 0
    cam = f'translate({W / 2 + shake:.1f} {H / 2:.1f}) scale({z:.3f}) translate({-cx:.1f} {-cy:.1f})'
    vig = ('<defs><radialGradient id="vg" cx=".5" cy=".5" r=".75"><stop offset=".6" stop-color="#000" stop-opacity="0"/>'
           '<stop offset="1" stop-color="#000" stop-opacity=".6"/></radialGradient></defs>'
           f'<rect width="{W}" height="{H}" fill="url(#vg)"/>')
    wf = ease((t - 4.4) / .6)  # в конце — вспышка экрана телефона (переход в чат)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}"><g transform="{cam}">{sc_svg}</g>{vig}{hud(t)}'
            f'<rect width="{W}" height="{H}" fill="#e8f4ff" opacity="{wf * .9:.2f}"/></svg>')


def render():
    os.makedirs(OUT, exist_ok=True)
    n = int(DUR * FPS)
    for i in range(n):
        open(os.path.join(OUT, f'{i:04d}.svg'), 'w').write(frame(i / FPS))
    js = os.path.join(OUT, 'r.cjs')
    open(js, 'w').write("""const { chromium } = require('playwright'); const fs = require('fs'), path = require('path');
(async () => { const d = process.argv[2]; const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: %d, height: %d } });
for (const f of fs.readdirSync(d).filter(f => f.endsWith('.svg')).sort()) { await p.setContent(fs.readFileSync(path.join(d, f), 'utf8'));
await p.screenshot({ path: path.join(d, f.replace('.svg', '.jpg')), type: 'jpeg', quality: 92 }); } await b.close(); })();""" % (W, H))
    subprocess.run(['node', js, OUT], check=True, cwd=HERE)


def mp4():
    music = os.path.join(HERE, 'voice', 'music.mp3'); out = os.path.join(HERE, 'out', 'hook.mp4')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(FPS), '-i', os.path.join(OUT, '%04d.jpg'), '-i', music,
                    '-filter_complex', f'[1:a]atrim=0:{DUR},volume=0.5,afade=t=out:st={DUR - .6}:d=0.6[a]', '-map', '0:v', '-map', '[a]',
                    '-c:v', 'libx264', '-crf', '24', '-tune', 'animation', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-shortest', out], check=True)
    print('ok →', out)


if __name__ == '__main__':
    m = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if m in ('frames', 'all'):
        render()
    if m in ('mp4', 'all'):
        mp4()
