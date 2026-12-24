"""Обложки длинных роликов «как старые, но с хуком и в 2.5D» (решение автора 18.12.2026):
тот же стиль старых обложек (персонажи и сущности из самих роликов, белый заголовок + красная плашка, логотип AI PROTOCOL),
но фон — сцена с перспективой и глубиной (точка схода, герой на переднем плане, угроза в глубине), а текст — хук-вопрос/угроза.
Запуск: python3 art/shorts_dark/oblozhki/old25.py → videos/oblozhki/prevyu/<ролик>_25.jpg (1280×720)"""
import importlib.util, os, random, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.abspath(os.path.join(HERE, '..', '..'))
ROOT = os.path.dirname(ART)
OUTD = os.path.join(ROOT, 'videos', 'oblozhki', 'prevyu')
for p in ('blind', 'blind/video'):
    sys.path.insert(0, os.path.join(ART, p))
import gen  # noqa: E402
from gen import FONT, W, H, rect, svg, person, hero  # noqa: E402

gen.ANIM, gen.NOW = False, 1.0


def load(name, path, extra_paths=()):
    for p in extra_paths:
        sys.path.insert(0, p)
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


STROKE = 'stroke="#000" stroke-width="14" paint-order="stroke" stroke-linejoin="round"'


def poly(pts, fill, extra=''):
    return f'<polygon points="{" ".join(f"{x:.0f},{y:.0f}" for x, y in pts)}" fill="{fill}" {extra}/>'


def lerp(a, b, k):
    return a + (b - a) * k


def persp(b, wall, left, right, floor, ceil, grid=None, rows=6, cols=10):
    """Коробка с точкой схода: b = задняя стена (x0, y0, x1, y1)."""
    x0, y0, x1, y1 = b
    g = [poly([(0, 0), (W, 0), (x1, y0), (x0, y0)], ceil), poly([(0, 0), (x0, y0), (x0, y1), (0, H)], left),
         poly([(W, 0), (x1, y0), (x1, y1), (W, H)], right), poly([(0, H), (x0, y1), (x1, y1), (W, H)], floor), rect(x0, y0, x1 - x0, y1 - y0, wall)]
    if grid:
        for i in range(1, cols):
            k = i / cols
            g.append(f'<path d="M{W * k:.0f},{H} L{lerp(x0, x1, k):.0f},{y1}" stroke="{grid}" stroke-width="4" opacity=".45"/>')
        for j in range(1, rows):
            t = (j / rows) ** 1.8
            g.append(f'<path d="M{lerp(x0, 0, t):.0f},{lerp(y1, H, t):.0f} H{lerp(x1, W, t):.0f}" stroke="{grid}" stroke-width="4" opacity=".45"/>')
    return ''.join(g)


def badge(x, y, text, size, rot=-3, w=None):
    w = w or int(len(text) * size * 0.68 + 80)
    return (f'<g transform="translate({x} {y}) rotate({rot})" filter="url(#shadow)"><rect x="{-w / 2:.0f}" y="{-size * 0.95:.0f}" width="{w}" height="{size * 1.4:.0f}" rx="18" fill="#e8463c"/>'
            f'<text x="0" y="{size * 0.28:.0f}" {FONT} font-size="{size}" fill="#fff" text-anchor="middle">{text}</text></g>')


def head(x, y, text, size=140, anchor='middle'):
    return f'<text x="{x}" y="{y}" {FONT} {STROKE} font-size="{size}" fill="#fff" text-anchor="{anchor}">{text}</text>'


def logo(x=1840, y=30):
    return '<g opacity="0.95">' + gen.logo(x, y, 90) + '</g>'


def vig(op=.8):
    return rect(0, 0, W, H, 'url(#vig)', extra=f'opacity="{op}"')


_GID = [0]


def glow(x, y, rx, ry, col, op=.8):
    """Мягкий свет/подсветка контуром (радиальный градиент) — за монстром, у ламп, на полу."""
    _GID[0] += 1; i = f'gl{_GID[0]}'
    return (f'<defs><radialGradient id="{i}"><stop offset="0" stop-color="{col}" stop-opacity="{op}"/>'
            f'<stop offset=".5" stop-color="{col}" stop-opacity="{op * .35:.2f}"/><stop offset="1" stop-color="{col}" stop-opacity="0"/></radialGradient></defs>'
            f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="url(#{i})"/>')


def spot(cx, cy, r=700, op=.7):
    """Затемнение всего, кроме главного (взгляд сразу на угрозу)."""
    _GID[0] += 1; i = f'sp{_GID[0]}'
    return (f'<defs><radialGradient id="{i}" gradientUnits="userSpaceOnUse" cx="{cx}" cy="{cy}" r="{r}">'
            f'<stop offset=".3" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity="{op}"/></radialGradient></defs>'
            f'<rect width="{W}" height="{H}" fill="url(#{i})"/>')


def ring(x, y, r, ax, ay):
    """Красный круг вокруг угрозы + стрелка — классический приём обложек."""
    import math
    a = math.atan2(y - ay, x - ax); ex, ey = x - math.cos(a) * (r + 18), y - math.sin(a) * (r + 18)
    hx = [(ex, ey), (ex - math.cos(a - .5) * 70, ey - math.sin(a - .5) * 70), (ex - math.cos(a + .5) * 70, ey - math.sin(a + .5) * 70)]
    body = (f'<circle cx="{x}" cy="{y}" r="{r}" fill="none" stroke="#ff2222" stroke-width="16"/>'
            f'<path d="M{ax},{ay} L{ex - math.cos(a) * 40:.0f},{ey - math.sin(a) * 40:.0f}" stroke="#ff2222" stroke-width="22" stroke-linecap="round"/>'
            + poly(hx, '#ff2222'))
    return f'<g filter="url(#shadow)"><g stroke="#000" stroke-width="8" opacity=".0"></g>{body}</g>'


def grade(col, op=.18):
    """Общий цветовой тон кадра."""
    return rect(0, 0, W, H, col, extra=f'opacity="{op}" style="mix-blend-mode:overlay"')


def facade(side, x_near, x_far, top_near, top_far, base_near, base_far, col, seed):
    """Стена домов вдоль улицы в перспективе + окна."""
    random.seed(seed)
    g = [poly([(x_near, top_near), (x_far, top_far), (x_far, base_far), (x_near, base_near)], col)]
    for i in range(9):
        k0, k1 = (i / 9) ** 1.6, ((i + .55) / 9) ** 1.6
        for r in range(5):
            v0, v1 = .12 + r * .16, .2 + r * .16
            pts = []
            for k, v in ((k0, v0), (k1, v0), (k1, v1), (k0, v1)):
                x = lerp(x_near, x_far, k); top = lerp(top_near, top_far, k); base = lerp(base_near, base_far, k)
                pts.append((x, lerp(top, base, v)))
            g.append(poly(pts, '#cdf7c0' if random.random() < .14 else '#10241a'))
    return ''.join(g)


# ---------------------------------------------------------------- 1. Все ослепли
def t_blind():
    vx, vy = 720, 560
    g = [rect(0, 0, W, H, 'url(#greensky)'), f'<ellipse cx="{vx}" cy="{vy}" rx="900" ry="300" fill="url(#greenglow)"/>',
         facade('l', 0, vx - 120, -200, vy - 160, H + 200, vy + 40, '#0c1a13', 1),
         facade('r', W, vx + 120, -200, vy - 160, H + 200, vy + 40, '#0e1d15', 2),
         poly([(vx - 120, vy + 40), (vx + 120, vy + 40), (W + 400, H), (-400, H)], '#1a221c'),
         f'<path d="M{vx},{vy + 40} L{vx},{H}" stroke="#d8d8a0" stroke-width="10" stroke-dasharray="40 50" opacity=".5"/>',
         glow(vx, vy + 20, 520, 220, '#9dffb8', .55)]  # туман в глубине улицы
    for x in (300, 1150):  # пятна света фонарей на асфальте
        g.append(glow(x, 960, 260, 60, '#cfffc0', .35))
    random.seed(8)
    for x, y, s in ((690, 640, .22), (780, 660, .26), (600, 700, .34), (860, 740, .42), (520, 800, .55), (980, 900, .78), (260, 1040, .9)):
        g.append(gen.blind_person(x, y, s, mouth='open', brows='worried'))
    g += [spot(900, 640, 900, .55), glow(1560, 700, 420, 420, '#7dffb0', .22),
          hero(1560, 2060, 2.75, mouth='line', brows='worried', look=(-16, 0), arms=(8, (0, -495)), extras=('zip', 'backpack', 'sweat')),
          ring(980, 545, 120, 1250, 470),
          vig(.9), head(80, 210, 'ОНИ СЛЫШАТ', 140, 'start'), badge(610, 385, 'КАЖДЫЙ ТВОЙ ВДОХ', 86, w=900),
          f'<text x="90" y="1010" {FONT} {STROKE} font-size="90" fill="#7dffb0">10 ПРАВИЛ</text>', logo()]
    return ''.join(g)


# ---------------------------------------------------------------- 2. Отключили всё
def t_blackout(S, icon):
    g = [persp((760, 260, 1300, 700), '#24231e', '#1d1c18', '#201f1a', '#141210', '#2a2924', grid='#2e2a24', rows=5, cols=8),
         f'<g transform="translate(820 300) scale(.6) translate(-1150 -120)">{S.window_night(1150, 120, 700, 520, city_lit=False)}</g>',
         glow(1030, 450, 420, 260, '#6f8cc8', .35),  # лунный свет из окна
         poly([(840, 600), (1240, 600), (1500, H), (620, H)], '#9fb4e0', extra='opacity=".08"'),
         rect(300, 300, 160, 520, '#3a2c20', extra='stroke="#0d0f14" stroke-width="10"'), '<circle cx="430" cy="580" r="12" fill="#c8a050"/>',
         spot(640, 520, 760, .75),
         poly([(640, 760), (380, -40), (900, -40)], '#f4f8ff', extra='opacity=".16"'),  # луч фонарика
         glow(640, 540, 520, 520, '#cfe0ff', .45),
         S.hero2(640, 2010, 2.75, mouth='o', brows='worried', look=(14, 2), arms=((-60, -430), (60, -430)), extras=('zip', 'sweat')),
         rect(540, 820, 200, 320, '#16233d', rx=28, extra='stroke="#0d0f14" stroke-width="14"'),
         '<circle cx="640" cy="850" r="10" fill="#fff"/>',
         vig(.9), head(1350, 230, 'ТЫ ПРОДЕРЖИШЬСЯ', 96), badge(1390, 410, 'ТРИ ДНЯ?', 150, w=660)]
    for i, k in enumerate(('water', 'gas', 'light')):
        x = 1120 + i * 260
        g += [icon(k, x, 760, 1.2), f'<path d="M{x - 95},{665} L{x + 95},{855} M{x + 95},{665} L{x - 95},{855}" stroke="#ff2a2a" stroke-width="20" stroke-linecap="round" filter="url(#shadow)"/>']
    g.append(logo(1840, 960))
    return ''.join(g)


# ---------------------------------------------------------------- 3. Ночной обходчик
def t_office(subj):
    b = (760, 250, 1160, 690)
    g = [persp(b, '#2e333c', '#353a44', '#30353e', '#22252b', '#1c1f25', grid='#3a3f48', rows=7, cols=10)]
    for k in (0, .35, .6, .78):  # лампы на потолке (дальняя — мигает и не горит)
        on = k != .6
        g.append(poly([(lerp(560, 900, k), lerp(40, 225, k)), (lerp(1360, 1020, k), lerp(40, 225, k)),
                       (lerp(1330, 1010, k), lerp(70, 236, k)), (lerp(590, 910, k), lerp(70, 236, k))], '#e8f4ff' if on else '#5a6068', extra='opacity=".9"'))
        if on:  # пятно света на полу
            g.append(glow(960, lerp(1000, 700, k), lerp(520, 150, k), lerp(90, 22, k), '#dff0ff', .35))
    for k in (.15, .5):  # двери слева
        x0, x1 = lerp(0, 760, k), lerp(0, 760, k + .18)
        g.append(poly([(x0, lerp(160, 290, k)), (x1, lerp(160, 290, k + .18)), (x1, lerp(1080, 690, k + .18)), (x0, lerp(1080, 690, k))], '#4a3a2a', extra='stroke="#0b0b10" stroke-width="6"'))
    g += [spot(960, 560, 820, .7), glow(960, 640, 430, 470, '#ff5a2a', .55),
          subj.subject0(960, 1010, .9, smile=.85),
          glow(1580, 640, 380, 380, '#6aa8ff', .2),
          gen.hero(1580, 2080, 2.7, mouth='o', brows='worried', look=(-18, -4), arms=(8, -8), extras=('zip', 'sweat')),
          ring(960, 340, 130, 640, 640),
          vig(.9), head(80, 230, 'НЕ ЕШЬ', 156, 'start'), badge(390, 415, 'ЕГО ТОРТ', 136, w=660),
          f'<text x="90" y="1010" {FONT} {STROKE} font-size="84" fill="#ffd84a">ПРАВИЛО №4</text>', logo(80, 30)]
    return ''.join(g)


# ---------------------------------------------------------------- 4. Ночной поезд
def t_train(E):
    b = (820, 300, 1100, 640)
    g = [persp(b, '#2a1e16', '#6a4a30', '#5a3f2a', '#3a2a20', '#d8c8a0', grid='#4a3424', rows=5, cols=8)]
    for k in (.05, .4, .65):  # окна справа (ночь, мимо летят огни)
        x0, x1 = lerp(W, 1100, k), lerp(W, 1100, k + .14)
        g.append(poly([(x0, lerp(170, 360, k)), (x1, lerp(170, 360, k + .14)), (x1, lerp(620, 520, k + .14)), (x0, lerp(620, 520, k))], '#0b1226', extra='stroke="#c8b080" stroke-width="10"'))
        g.append(f'<path d="M{x0 - 10:.0f},{lerp(420, 440, k):.0f} L{x1 + 10:.0f},{lerp(410, 430, k + .14):.0f}" stroke="#ffd27a" stroke-width="{lerp(8, 3, k):.0f}" opacity=".6" stroke-dasharray="30 26"/>')
    for k in (.1, .45, .7):  # двери купе слева
        x0, x1 = lerp(0, 820, k), lerp(0, 820, k + .16)
        g.append(poly([(x0, lerp(120, 310, k)), (x1, lerp(120, 310, k + .16)), (x1, lerp(1080, 640, k + .16)), (x0, lerp(1080, 640, k))], '#8a6a44', extra='stroke="#3a2416" stroke-width="8"'))
    for k in (0, .4):  # лампы; дальняя над сестрой — красная аварийная
        g.append(rect(lerp(560, 900, k), lerp(20, 290, k), lerp(800, 120, k), lerp(26, 8, k), '#fff4c8'))
        g.append(glow(960, lerp(1020, 700, k), lerp(560, 200, k), lerp(90, 30, k), '#ffe9b0', .35))
    g += [rect(900 + 60 * .7 - 30, 290 - 4, 120, 8, '#ff3a2a'), spot(960, 520, 760, .78),
          glow(960, 520, 460, 520, '#ff2a2a', .6),
          E.mimic(960, 900, 1.12, reveal=1.0),
          glow(380, 640, 380, 380, '#ffd27a', .2),
          hero(380, 2080, 2.7, mouth='o', brows='worried', look=(16, -2), arms=(8, -8), extras=('zip', 'sweat')),
          ring(960, 345, 110, 1250, 640),
          vig(.9), head(1440, 200, 'ЭТО НЕ ТВОЯ', 130), badge(1500, 400, 'СЕСТРА', 150, w=620),
          f'<text x="1830" y="1010" {FONT} {STROKE} font-size="84" fill="#ffd84a" text-anchor="end">ВАГОН 13 · 03:00</text>', logo(80, 30)]
    return ''.join(g)


# ---------------------------------------------------------------- 5. Тайга
def t_taiga(B):
    vx, vy = 960, 560
    g = [rect(0, 0, W, H, 'url(#nightsky)'), glow(1500, 150, 300, 300, '#dfe8ff', .5), '<circle cx="1500" cy="150" r="70" fill="#eef2ff"/>',
         B.forest(560), glow(vx, 560, 700, 160, '#c8d8ff', .35),
         poly([(0, 600), (W, 600), (W, H), (0, H)], '#c9d2d8'),
         poly([(vx - 60, vy + 40), (vx + 60, vy + 40), (1500, H), (420, H)], '#b4bec6')]
    for i in range(10):  # следы к герою — от медведя
        k = i / 10
        y = lerp(vy + 60, H - 40, k ** 1.4); x = lerp(vx, 960, k) + (1 if i % 2 else -1) * lerp(8, 60, k)
        g.append(f'<ellipse cx="{x:.0f}" cy="{y:.0f}" rx="{lerp(8, 46, k):.0f}" ry="{lerp(4, 22, k):.0f}" fill="#6a7a86"/>')
    g += [B.dugout(1560, 720, .5, t=1.0), glow(1560, 660, 160, 90, '#ffb060', .5),
          spot(960, 540, 820, .65), glow(860, 560, 400, 360, '#9ec4ff', .45),
          B.bear(860, 830, .85, rear=True),
          B.snowfall(2.0, 160, 300, 400, size=4),
          B.me(400, 2000, 2.5, mouth='o', brows='worried', look=(16, -4), arms=(60, -20), extras=('zip', 'sweat')),
          B.rifle(560, 1060, 1.5, -150), ring(960, 920, 110, 1300, 1000), vig(.9),
          head(1460, 215, 'ОН ИДЁТ', 150), badge(1440, 395, 'ПО ТВОИМ СЛЕДАМ', 84, w=860), logo(80, 960)]
    return B.EXTRA + ''.join(g)


RJS = r"""
const { chromium } = require('playwright'); const fs = require('fs'), path = require('path');
(async () => { const d = path.resolve(process.argv[2]); const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  for (const f of fs.readdirSync(d).filter(f => f.endsWith('.svg'))) {
    await p.goto('file://' + path.join(d, f)); await p.evaluate(() => document.fonts.ready.then(() => 1));
    await p.screenshot({ path: path.join(d, f.replace('.svg', '.png')) }); fs.unlinkSync(path.join(d, f)); }
  await b.close(); })();
"""

if __name__ == '__main__':
    tmp = os.path.join(HERE, '_tmp'); os.makedirs(tmp, exist_ok=True)
    out = {'1_Vse_oslepli_25': svg(t_blind())}
    bt = load('bt_thumbs', os.path.join(ART, 'blackout', 'thumbs', 'thumbs.py'), [os.path.join(ART, 'blackout', 'video')])
    out['2_Otklyuchili_vsyo_25'] = svg(t_blackout(bt.S, bt.icon))
    subj = load('subject0', os.path.join(ART, 'office', 'subject0.py'), [os.path.join(ART, 'office')])
    out['3_Nochnoy_obhodchik_25'] = svg(t_office(subj))
    te = load('train_entities', os.path.join(ART, 'train', 'entities.py'))
    out['4_Nochnoy_poezd_25'] = svg(t_train(te))
    tb = load('taiga_build', os.path.join(ART, 'taiga', 'video', 'build.py'), [os.path.join(ART, 'taiga', 'video')])
    gen.ANIM, gen.NOW = False, 1.0
    out['5_Taiga_25'] = svg(t_taiga(tb))
    for k, v in out.items():
        open(os.path.join(tmp, k + '.svg'), 'w').write(v)
    nm = '/tmp/claude-0/s/166025854532/scratchpad/npm/node_modules'
    if not os.path.exists(os.path.join(HERE, 'node_modules')) and os.path.exists(nm):
        os.symlink(nm, os.path.join(HERE, 'node_modules'))
    open(os.path.join(HERE, '_r.cjs'), 'w').write(RJS)
    subprocess.run(['node', os.path.join(HERE, '_r.cjs'), tmp], check=True, cwd=HERE)
    for k in out:
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', os.path.join(tmp, k + '.png'), '-vf', 'scale=1280:720', '-q:v', '2',
                        os.path.join(OUTD, k + '.jpg')], check=True)
    subprocess.run(['rm', '-rf', tmp, os.path.join(HERE, '_r.cjs')])
    print('ok →', OUTD)
