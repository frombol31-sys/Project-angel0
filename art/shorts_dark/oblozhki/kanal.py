"""Обложки по образцу автора (18.12.2026, скрин чужого канала «Я устроился ночным…»): приёмы берём, но НЕ всё красное.
Раскладка: слева сверху заголовок в 2 строки (белая + цветная строка в палитре ролика, чёрная обводка),
справа сверху плашка-время, испуганный герой слева крупно с листком «N ПРАВИЛ», монстр справа крупно со светящимися глазами,
слева снизу жёлтая бирка «ПРАВИЛО №N». Фон — 2.5D-сцена из old25.py. Правый нижний угол пустой (там время ролика на YouTube).
Запуск: python3 art/shorts_dark/oblozhki/kanal.py → videos/oblozhki/prevyu/<ролик>_v3.jpg"""
import os, random, subprocess
import old25 as o
from old25 import W, H, FONT, rect, poly, lerp, glow, spot, persp, facade, gen, hero

STK = 'stroke="#000" stroke-width="16" paint-order="stroke" stroke-linejoin="round"'


def title(l1, l2, col, x=46):
    def sz(t, mx):
        return min(mx, int(1060 / (len(t) * .66)))
    s1, s2 = sz(l1, 150), sz(l2, 150)
    return (f'<text x="{x}" y="{24 + s1 * .78:.0f}" {FONT} {STK} font-size="{s1}" fill="#fff">{l1}</text>'
            f'<text x="{x}" y="{40 + s1 * .78 + s2 * .86:.0f}" {FONT} {STK} font-size="{s2}" fill="#ff2a2a">{l2}</text>')


def chip(text, col, x=1880, y=36):
    w = len(text) * 50 + 70
    return (f'<g filter="url(#shadow)"><rect x="{x - w}" y="{y}" width="{w}" height="96" rx="16" fill="{col}" stroke="#fff" stroke-width="6"/>'
            f'<text x="{x - w / 2}" y="{y + 70}" {FONT} font-size="66" fill="#fff" text-anchor="middle" stroke="#000" stroke-width="6" paint-order="stroke">{text}</text></g>')


def note(x, y, text, rot=-8, col='#d8282a'):
    g = [f'<g transform="translate({x} {y}) rotate({rot})" filter="url(#shadow)">',
         '<rect x="-190" y="-120" width="380" height="250" rx="6" fill="#fbfaf3" stroke="#222" stroke-width="4"/>',
         '<path d="M-150,-120 V130" stroke="#e48a8a" stroke-width="3"/>']
    for i in range(5):
        g.append(f'<path d="M-190,{-50 + i * 38} H190" stroke="#a9c4e6" stroke-width="3"/>')
    random.seed(len(text))
    for i in range(3):
        w = random.randint(150, 290)
        g.append(f'<path d="M-130,{20 + i * 38} q{w / 4},-10 {w / 2},0 t{w / 2},0" stroke="#3b4a7a" stroke-width="5" fill="none" opacity=".7"/>')
    g.append(f'<text x="10" y="-62" {FONT} font-size="58" fill="#d8282a" text-anchor="middle">{text}</text></g>')
    return ''.join(g)


def tag(text, x=40, y=990):
    w = len(text) * 34 + 60
    return (f'<g filter="url(#shadow)"><rect x="{x}" y="{y}" width="{w}" height="74" rx="8" fill="#ffd400" stroke="#000" stroke-width="5"/>'
            f'<text x="{x + w / 2}" y="{y + 52}" {FONT} font-size="46" fill="#111" text-anchor="middle">{text}</text></g>')


def eyes(pts, col, r=22):
    """Светящиеся глаза монстра."""
    g = []
    for x, y in pts:
        g += [glow(x, y, r * 4, r * 4, col, .9), f'<circle cx="{x}" cy="{y}" r="{r}" fill="{col}"/>', f'<circle cx="{x}" cy="{y}" r="{r * .45:.0f}" fill="#fff"/>']
    return ''.join(g)


def logo():
    return '<g opacity=".95">' + gen.logo(960, 960, 90) + '</g>'


# ---------------------------------------------------------------- 1. Все ослепли — зелёный
def k_blind():
    vx, vy = 900, 560
    g = [rect(0, 0, W, H, 'url(#greensky)'), f'<ellipse cx="{vx}" cy="{vy}" rx="900" ry="300" fill="url(#greenglow)"/>',
         facade('l', 0, vx - 120, -200, vy - 160, H + 200, vy + 40, '#0c1a13', 1),
         facade('r', W, vx + 120, -200, vy - 160, H + 200, vy + 40, '#0e1d15', 2),
         poly([(vx - 120, vy + 40), (vx + 120, vy + 40), (W + 400, H), (-400, H)], '#1a221c'), glow(vx, vy + 20, 520, 220, '#9dffb8', .5)]
    for x, y, s in ((860, 640, .24), (960, 660, .28), (1060, 700, .36), (800, 720, .4)):
        g.append(gen.blind_person(x, y, s, mouth='open', brows='worried'))
    g += [spot(1400, 520, 900, .6), glow(1400, 470, 460, 520, '#5dff9a', .45),
          gen.blind_person(1420, 1560, 1.85, mouth='open', brows='worried'), eyes([(1358, 570), (1470, 570)], '#d9ffe6', 16),
          hero(500, 2060, 2.6, mouth='line', brows='worried', look=(16, 0), arms=(8, (0, -495)), extras=('zip', 'backpack', 'sweat')),
          note(600, 975, '10 ПРАВИЛ'), o.vig(.85),
          title('НЕ ДЫШИ', 'ОНИ ТЕБЯ СЛЫШАТ', '#5dff8a'), chip('ДЕНЬ 1', '#1f9a4a'), tag('ПРАВИЛО №1'), logo()]
    return ''.join(g)


# ---------------------------------------------------------------- 2. Отключили всё — синий
def k_blackout(S, icon):
    g = [persp((900, 260, 1440, 700), '#24231e', '#1d1c18', '#201f1a', '#141210', '#2a2924', grid='#2e2a24', rows=5, cols=8),
         f'<g transform="translate(1180 220) scale(.85) translate(-1150 -120)">{S.window_night(1150, 120, 700, 520, city_lit=False)}</g>',
         glow(1480, 450, 520, 320, '#5f86d8', .45), spot(1300, 500, 900, .6)]
    for i, k in enumerate(('water', 'gas', 'light')):
        x = 1250 + i * 230
        g += [icon(k, x, 800, 1.05), f'<path d="M{x - 85},{715} L{x + 85},{885} M{x + 85},{715} L{x - 85},{885}" stroke="#ff2a2a" stroke-width="18" stroke-linecap="round" filter="url(#shadow)"/>']
    g += [poly([(560, 760), (300, -40), (820, -40)], '#f4f8ff', extra='opacity=".14"'), glow(560, 540, 480, 480, '#cfe0ff', .35),
          S.hero2(560, 2010, 2.65, mouth='o', brows='worried', look=(14, 2), arms=((-60, -430), (60, -430)), extras=('zip', 'sweat')),
          rect(470, 830, 180, 290, '#16233d', rx=26, extra='stroke="#0d0f14" stroke-width="14"'),
          note(600, 975, '10 ПРАВИЛ', rot=-6), o.vig(.85),
          title('ТЫ ПРОДЕРЖИШЬСЯ', 'ТРИ ДНЯ?', '#6fb6ff'), chip('00:00', '#2a5fc8'), tag('ПРАВИЛО №3'), logo()]
    return ''.join(g)


# ---------------------------------------------------------------- 3. Ночной обходчик — оранжевый
def k_office(subj):
    b = (1000, 250, 1400, 690)
    g = [persp(b, '#2e333c', '#353a44', '#30353e', '#22252b', '#1c1f25', grid='#3a3f48', rows=7, cols=10)]
    for k in (0, .35, .78):
        g.append(poly([(lerp(800, 1140, k), lerp(40, 225, k)), (lerp(1600, 1260, k), lerp(40, 225, k)),
                       (lerp(1570, 1250, k), lerp(70, 236, k)), (lerp(830, 1150, k), lerp(70, 236, k))], '#e8f4ff', extra='opacity=".9"'))
    g += [spot(1420, 520, 900, .7), glow(1420, 560, 520, 560, '#ff7a1a', .6),
          subj.subject0(1420, 1240, 1.25, smile=.9), eyes([(1388, 318), (1460, 318)], '#ff8a1a', 12),
          hero(500, 2070, 2.6, mouth='o', brows='worried', look=(18, -4), arms=(8, -8), extras=('zip', 'sweat')),
          note(600, 975, '6 ПРАВИЛ', col='#e8701a'), o.vig(.85),
          title('НЕ ЕШЬ', 'ЕГО ТОРТ', '#ffa31a'), chip('03:33', '#e8701a'), tag('ПРАВИЛО №4'), logo()]
    return ''.join(g)


# ---------------------------------------------------------------- 4. Ночной поезд — бордовый/розовый
def k_train(E):
    b = (1040, 300, 1320, 640)
    g = [persp(b, '#2a1e16', '#6a4a30', '#5a3f2a', '#3a2a20', '#d8c8a0', grid='#4a3424', rows=5, cols=8)]
    for k in (.1, .45, .7):
        x0, x1 = lerp(0, 1040, k), lerp(0, 1040, k + .16)
        g.append(poly([(x0, lerp(120, 310, k)), (x1, lerp(120, 310, k + .16)), (x1, lerp(1080, 640, k + .16)), (x0, lerp(1080, 640, k))], '#8a6a44', extra='stroke="#3a2416" stroke-width="8"'))
    g += [spot(1420, 480, 900, .72), glow(1420, 480, 520, 600, '#ff3c8c', .5),
          E.mimic(1420, 1160, 1.55, reveal=1.0), eyes([(1381, 318), (1461, 318)], '#ff3c8c', 12),
          hero(500, 2070, 2.6, mouth='o', brows='worried', look=(18, -2), arms=(8, -8), extras=('zip', 'sweat')),
          note(600, 975, '12 ПРАВИЛ', col='#c81e6a'), o.vig(.85),
          title('ЭТО НЕ ТВОЯ', 'СЕСТРА', '#ff4f9a'), chip('03:00', '#b0175a'), tag('ВАГОН 13'), logo()]
    return ''.join(g)


# ---------------------------------------------------------------- 5. Тайга — ледяной голубой
def k_taiga(B):
    vx, vy = 1300, 560
    g = [rect(0, 0, W, H, 'url(#nightsky)'), glow(1700, 160, 280, 280, '#dfe8ff', .5), '<circle cx="1700" cy="160" r="64" fill="#eef2ff"/>',
         B.forest(560), poly([(0, 600), (W, 600), (W, H), (0, H)], '#c9d2d8'),
         poly([(vx - 60, vy + 40), (vx + 60, vy + 40), (1700, H), (900, H)], '#b4bec6')]
    for i in range(9):
        k = i / 9
        y = lerp(vy + 300, H - 40, k ** 1.2); x = lerp(1380, 1160, k) + (1 if i % 2 else -1) * lerp(20, 60, k)
        g.append(f'<ellipse cx="{x:.0f}" cy="{y:.0f}" rx="{lerp(22, 50, k):.0f}" ry="{lerp(10, 24, k):.0f}" fill="#6a7a86"/>')
    g += [spot(1420, 480, 900, .6), glow(1420, 480, 500, 520, '#8ec4ff', .5),
          B.bear(1420, 1090, 1.35, rear=True), eyes([(1374, 240), (1464, 240)], '#ffd23a', 14), B.snowfall(2.0, 160, 300, 400, size=4),
          B.me(500, 2000, 2.5, mouth='o', brows='worried', look=(16, -4), arms=(60, -20), extras=('zip', 'sweat')),
          note(600, 975, '10 ПРАВИЛ', col='#1f6fc8'), o.vig(.85),
          title('ОН ИДЁТ', 'ПО ТВОИМ СЛЕДАМ', '#8fd4ff'), chip('−40°', '#1f6fc8'), tag('ДЕНЬ 7'), logo()]
    return B.EXTRA + ''.join(g)


if __name__ == '__main__':
    import sys
    from gen import svg
    tmp = os.path.join(o.HERE, '_tmp'); os.makedirs(tmp, exist_ok=True)
    out = {'1_Vse_oslepli_v3': svg(k_blind())}
    bt = o.load('bt_thumbs', os.path.join(o.ART, 'blackout', 'thumbs', 'thumbs.py'), [os.path.join(o.ART, 'blackout', 'video')])
    out['2_Otklyuchili_vsyo_v3'] = svg(k_blackout(bt.S, bt.icon))
    subj = o.load('subject0', os.path.join(o.ART, 'office', 'subject0.py'), [os.path.join(o.ART, 'office')])
    out['3_Nochnoy_obhodchik_v3'] = svg(k_office(subj))
    te = o.load('train_entities', os.path.join(o.ART, 'train', 'entities.py'))
    out['4_Nochnoy_poezd_v3'] = svg(k_train(te))
    tb = o.load('taiga_build', os.path.join(o.ART, 'taiga', 'video', 'build.py'), [os.path.join(o.ART, 'taiga', 'video')])
    gen.ANIM, gen.NOW = False, 1.0
    out['5_Taiga_v3'] = svg(k_taiga(tb))
    for k, v in out.items():
        open(os.path.join(tmp, k + '.svg'), 'w').write(v)
    open(os.path.join(o.HERE, '_r.cjs'), 'w').write(o.RJS)
    subprocess.run(['node', os.path.join(o.HERE, '_r.cjs'), tmp], check=True, cwd=o.HERE)
    for k in out:
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', os.path.join(tmp, k + '.png'), '-vf', 'scale=1280:720', '-q:v', '2',
                        os.path.join(o.OUTD, k + '.jpg')], check=True)
    subprocess.run(['rm', '-rf', tmp, os.path.join(o.HERE, '_r.cjs')])
    print('ok')
