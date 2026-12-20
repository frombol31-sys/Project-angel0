"""Обложки v4 — «почти как образец» автора (20.12.2026, скрин с метро «НЕ МЕНЯЙСЯ МЕСТАМИ…»).
Сцены и персонажи — из kanal.py (v3), меняется только раскладка:
  - слева сверху красная плашка-время с белой каймой («03:33»);
  - справа сверху жёлтая бирка «ПРАВИЛО №N» с чёрной каймой;
  - заголовок внизу по центру-левее: белая строка + КРАСНАЯ строка, толстая чёрная обводка
    (правый нижний угол свободен — там длительность ролика на YouTube);
  - красная стрелка вниз на важную деталь; без листка и логотипа.
Запуск: python3 art/shorts_dark/oblozhki/kanal4.py → videos/oblozhki/prevyu/<ролик>_v4.jpg"""
import os, subprocess
import kanal as k
import old25 as o
from old25 import FONT, H, gen

STK = 'stroke="#000" stroke-width="18" paint-order="stroke" stroke-linejoin="round"'


TW = {'cx': 800, 'w': 1250}


def title(l1, l2, col=None):
    cx = TW['cx']

    def sz(t, mx):
        return min(mx, int(TW['w'] / (len(t) * .68)))
    s1, s2 = sz(l1, 100), sz(l2, 112)
    y2 = H - 34; y1 = y2 - s2 * .95
    return (f'<text x="{cx}" y="{y1:.0f}" {FONT} {STK} font-size="{s1}" fill="#fff" text-anchor="middle">{l1}</text>'
            f'<text x="{cx}" y="{y2:.0f}" {FONT} {STK} font-size="{s2}" fill="#ff2626" text-anchor="middle">{l2}</text>')


def chip(text, col=None):
    w = len(text) * 46 + 60
    return (f'<g filter="url(#shadow)"><rect x="36" y="30" width="{w}" height="92" rx="18" fill="#e8222a" stroke="#fff" stroke-width="7"/>'
            f'<text x="{36 + w / 2}" y="98" {FONT} font-size="64" fill="#fff" text-anchor="middle">{text}</text></g>')


def tag(text, x=None, y=None):
    w = len(text) * 36 + 70
    return (f'<g filter="url(#shadow)"><rect x="{1884 - w}" y="34" width="{w}" height="84" rx="10" fill="#ffd400" stroke="#111" stroke-width="6"/>'
            f'<text x="{1884 - w / 2}" y="92" {FONT} font-size="50" fill="#111" text-anchor="middle">{text}</text></g>')


def arrow(x, tip):
    """Красная стрелка вниз, как в образце."""
    t = tip
    pts = [(x - 26, t - 170), (x + 26, t - 170), (x + 26, t - 70), (x + 62, t - 70), (x, t), (x - 62, t - 70), (x - 26, t - 70)]
    return (f'<g filter="url(#shadow)">' + o.poly(pts, '#ff2626', extra='stroke="#000" stroke-width="7" stroke-linejoin="round"')
            + '</g>')


k.title, k.chip, k.tag = title, chip, tag
k.note = lambda *a, **kw: ''
k.logo = lambda: ''

ARROWS = {'1_Vse_oslepli_v4': (1414, 420), '4_Nochnoy_poezd_v4': (1420, 190)}

if __name__ == '__main__':
    tmp = os.path.join(o.HERE, '_tmp4'); os.makedirs(tmp, exist_ok=True)
    out = {'1_Vse_oslepli_v4': k.k_blind()}
    bt = o.load('bt_thumbs', os.path.join(o.ART, 'blackout', 'thumbs', 'thumbs.py'), [os.path.join(o.ART, 'blackout', 'video')])
    TW.update(cx=660, w=980)
    out['2_Otklyuchili_vsyo_v4'] = k.k_blackout(bt.S, bt.icon)
    TW.update(cx=800, w=1250)
    subj = o.load('subject0', os.path.join(o.ART, 'office', 'subject0.py'), [os.path.join(o.ART, 'office')])
    out['3_Nochnoy_obhodchik_v4'] = k.k_office(subj)
    te = o.load('train_entities', os.path.join(o.ART, 'train', 'entities.py'))
    out['4_Nochnoy_poezd_v4'] = k.k_train(te)
    tb = o.load('taiga_build', os.path.join(o.ART, 'taiga', 'video', 'build.py'), [os.path.join(o.ART, 'taiga', 'video')])
    gen.ANIM, gen.NOW = False, 1.0
    out['5_Taiga_v4'] = k.k_taiga(tb)
    for name, body in out.items():
        if name in ARROWS:
            body += arrow(*ARROWS[name])
        open(os.path.join(tmp, name + '.svg'), 'w').write(gen.svg(body))
    open(os.path.join(o.HERE, '_r4.cjs'), 'w').write(o.RJS)
    subprocess.run(['node', os.path.join(o.HERE, '_r4.cjs'), tmp], check=True, cwd=o.HERE)
    for name in out:
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', os.path.join(tmp, name + '.png'), '-vf', 'scale=1280:720', '-q:v', '2',
                        os.path.join(o.OUTD, name + '.jpg')], check=True)
    subprocess.run(['rm', '-rf', tmp, os.path.join(o.HERE, '_r4.cjs')])
    print('ok')
