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
         f'<path d="M{vx},{vy + 40} L{vx},{H}" stroke="#d8d8a0" stroke-width="10" stroke-dasharray="40 50" opacity=".5"/>']
    random.seed(8)
    for x, y, s in ((690, 640, .22), (780, 660, .26), (600, 700, .34), (860, 740, .42), (520, 800, .55), (980, 860, .7), (300, 1000, .8)):
        g.append(gen.blind_person(x, y, s, mouth='open', brows='worried'))
    g += [rect(0, 0, W, H, '#000', extra='opacity=".12"'),
          hero(1500, 1640, 2.1, mouth='line', brows='worried', look=(-16, 0), arms=(8, (0, -495)), extras=('zip', 'backpack', 'sweat')),
          vig(), head(80, 210, 'ОНИ СЛЫШАТ', 132, 'start'), badge(600, 380, 'КАЖДЫЙ ТВОЙ ВДОХ', 84, w=880),
          f'<text x="90" y="1010" {FONT} {STROKE} font-size="86" fill="#7dffb0">10 ПРАВИЛ</text>', logo()]
    return ''.join(g)


# ---------------------------------------------------------------- 2. Отключили всё
def t_blackout(S, icon):
    g = [persp((760, 260, 1300, 700), '#24231e', '#1d1c18', '#201f1a', '#141210', '#2a2924', grid='#2e2a24', rows=5, cols=8),
         f'<g transform="translate(820 300) scale(.6) translate(-1150 -120)">{S.window_night(1150, 120, 700, 520, city_lit=False)}</g>',
         rect(300, 300, 160, 520, '#3a2c20', extra='stroke="#0d0f14" stroke-width="10"'), '<circle cx="430" cy="580" r="12" fill="#c8a050"/>',
         '<circle cx="640" cy="560" r="560" fill="#7fb0ff" opacity="0.16"/>',
         S.hero2(640, 1660, 2.15, mouth='o', brows='worried', look=(14, 2), arms=((-60, -430), (60, -430)), extras=('zip', 'sweat')),
         rect(560, 700, 160, 260, '#16233d', rx=24, extra='stroke="#0d0f14" stroke-width="12"'),
         poly([(640, 700), (500, 0), (800, 0)], '#dfe8ff', extra='opacity=".10"'),
         vig(.85), head(1330, 230, 'ТЫ ПРОДЕРЖИШЬСЯ', 92), badge(1380, 410, 'ТРИ ДНЯ?', 140, w=640),
         icon('water', 1120, 760, 1.15), icon('gas', 1380, 760, 1.15), icon('light', 1640, 760, 1.15), logo(1840, 960)]
    return ''.join(g)


# ---------------------------------------------------------------- 3. Ночной обходчик
def t_office(subj):
    b = (760, 250, 1160, 690)
    g = [persp(b, '#2e333c', '#353a44', '#30353e', '#22252b', '#1c1f25', grid='#3a3f48', rows=7, cols=10)]
    for k in (0, .35, .6, .78):  # лампы на потолке
        g.append(poly([(lerp(560, 900, k), lerp(40, 225, k)), (lerp(1360, 1020, k), lerp(40, 225, k)),
                       (lerp(1330, 1010, k), lerp(70, 236, k)), (lerp(590, 910, k), lerp(70, 236, k))], '#e8f4ff', extra='opacity=".85"'))
    for k in (.15, .5):  # двери слева
        x0, x1 = lerp(0, 760, k), lerp(0, 760, k + .18)
        g.append(poly([(x0, lerp(160, 290, k)), (x1, lerp(160, 290, k + .18)), (x1, lerp(1080, 690, k + .18)), (x0, lerp(1080, 690, k))], '#4a3a2a', extra='stroke="#0b0b10" stroke-width="6"'))
    g.append('<circle cx="960" cy="560" r="300" fill="#ff6a3a" opacity=".12"/>')
    g.append(subj.subject0(960, 790, .82, smile=.75))
    g.append(gen.hero(1560, 1720, 2.0, mouth='o', brows='worried', look=(-18, -4), arms=(8, -8), extras=('zip', 'sweat')))
    g += [vig(.85), head(80, 230, 'НЕ ЕШЬ', 150, 'start'), badge(380, 410, 'ЕГО ТОРТ', 130, w=640),
          f'<text x="90" y="1010" {FONT} {STROKE} font-size="80" fill="#ffd84a">ПРАВИЛО №4</text>', logo(80, 30)]
    return ''.join(g)


# ---------------------------------------------------------------- 4. Ночной поезд
def t_train(E):
    b = (820, 300, 1100, 640)
    g = [persp(b, '#3a2a1e', '#6a4a30', '#5a3f2a', '#3a2a20', '#d8c8a0', grid='#4a3424', rows=5, cols=8)]
    for k in (.05, .4, .65):  # окна справа (ночь)
        x0, x1 = lerp(W, 1100, k), lerp(W, 1100, k + .14)
        g.append(poly([(x0, lerp(170, 360, k)), (x1, lerp(170, 360, k + .14)), (x1, lerp(620, 520, k + .14)), (x0, lerp(620, 520, k))], '#0b1226', extra='stroke="#c8b080" stroke-width="10"'))
    for k in (.1, .45, .7):  # двери купе слева
        x0, x1 = lerp(0, 820, k), lerp(0, 820, k + .16)
        g.append(poly([(x0, lerp(120, 310, k)), (x1, lerp(120, 310, k + .16)), (x1, lerp(1080, 640, k + .16)), (x0, lerp(1080, 640, k))], '#8a6a44', extra='stroke="#3a2416" stroke-width="8"'))
    for k in (0, .4, .7):
        g.append(rect(lerp(560, 900, k), lerp(20, 290, k), lerp(800, 120, k), lerp(26, 8, k), '#fff4c8'))
    g.append(E.mimic(960, 840, .92, reveal=1.0))
    g.append(hero(420, 1700, 2.0, mouth='o', brows='worried', look=(16, -2), arms=(8, -8), extras=('zip', 'sweat')))
    g += [vig(.85), head(1400, 220, 'ЭТО НЕ ТВОЯ', 130), badge(1420, 400, 'СЕСТРА', 150, w=640),
          f'<text x="1830" y="1010" {FONT} {STROKE} font-size="80" fill="#ffd84a" text-anchor="end">ВАГОН 13 · 03:00</text>', logo(80, 30)]
    return ''.join(g)


# ---------------------------------------------------------------- 5. Тайга
def t_taiga(B):
    vx, vy = 960, 560
    g = [rect(0, 0, W, H, 'url(#nightsky)'), B.forest(560), poly([(0, 600), (W, 600), (W, H), (0, H)], '#c9d2d8'),
         poly([(vx - 60, vy + 40), (vx + 60, vy + 40), (1500, H), (420, H)], '#b4bec6')]
    for i in range(10):  # следы к герою — от медведя
        k = i / 10
        y = lerp(vy + 60, H - 40, k ** 1.4); x = lerp(vx, 960, k) + (1 if i % 2 else -1) * lerp(8, 60, k)
        g.append(f'<ellipse cx="{x:.0f}" cy="{y:.0f}" rx="{lerp(8, 46, k):.0f}" ry="{lerp(4, 22, k):.0f}" fill="#7a8a96"/>')
    g += [B.dugout(1500, 700, .5, t=1.0), B.bear(960, 760, .8, rear=True),
          B.snowfall(2.0, 160, 300, 400, size=4),
          B.me(420, 1640, 1.9, mouth='o', brows='worried', look=(16, -4), arms=(60, -20), extras=('zip', 'sweat')),
          B.rifle(560, 1000, 1.3, -150), vig(.8),
          head(1340, 220, 'ОН ИДЁТ', 150), badge(1340, 400, 'ПО ТВОИМ СЛЕДАМ', 92, w=920), logo(80, 960)]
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
