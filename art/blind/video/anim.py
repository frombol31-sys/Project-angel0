"""Покадровый движок: каждый кадр видео — свой SVG (персонажи живые, камера векторная).

frame_svg(shot, t, T) -> полный SVG кадра 1920x1080.
shot = dict(img=..., move=((cx,cy,z),(cx,cy,z)) | None, flags={}, talk=(), t0=смещение времени)
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
import gen  # noqa: E402
from gen import FONT, W, H, rect, svg, hero, petr, artem, person, stairwell_bg  # noqa: E402
import shots  # noqa: E402
import intro  # noqa: E402

BG = os.path.join(HERE, 'bg')


def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


# ---------------------------------------------------------------- новые сцены

def s_stairs_artem():
    return (stairwell_bg()
            + person(640, 1000, 0.8, top='#6d6a5a', hair='bob', hair_c='#8a7a6a', eyes='blind', mouth='sad', brows='worried',
                     arms=(95, -10), skin='#d9b49a')
            + artem(1100, 1000, 0.85, extras=('turtleneck', 'headphones', 'darkglasses', 'bread'), arms=((-60, -330), -10),
                    mouth='smirk')
            + gen.finish(0.2))


def s_roof():
    g = [rect(0, 0, W, H, 'url(#dusk)')]
    random.seed(12)
    x = -20
    while x < W:
        w = random.randint(60, 160)
        h = random.randint(80, 260)
        g.append(rect(x, 760 - h, w, h, '#2a2c40'))
        x += w + 6
    g.append('<ellipse cx="1450" cy="700" rx="260" ry="70" fill="#4a4f5a"/><circle cx="1300" cy="600" r="90" fill="url(#glow)"/>'
             '<circle cx="1600" cy="600" r="90" fill="url(#glow)"/>')
    g.append(rect(0, 760, W, 320, '#3a3a40') + rect(0, 740, W, 40, '#55555c'))
    g.append('<path d="M300,740 L300,420 M260,480 L340,480 M270,540 L330,540" stroke="#1c1c22" stroke-width="8"/>')
    g.append(gen.finish(0.25))
    return ''.join(g)


SCENES = dict(shots.SCENE_FN)
SCENES.update({'street': gen.s02_rule1, 'stairs_artem': s_stairs_artem, 'roof': s_roof})
SEEDS = {k: i * 31 + 7 for i, k in enumerate(sorted(SCENES))}


def scene_body(key):
    old = dict(gen.SHOW)
    gen.SHOW.update(hud=False, badge=False, sub=False)
    random.seed(SEEDS[key])
    try:
        return SCENES[key]()
    finally:
        gen.SHOW.update(old)


def bg_svg(key):
    """Размытый фон без людей (рендерится один раз в bg/<key>.png)."""
    gen.HIDE_PEOPLE = True
    try:
        body = scene_body(key)
    finally:
        gen.HIDE_PEOPLE = False
    return svg(f'<g filter="url(#blur)">{body}</g>' + rect(0, 0, W, H, '#0b0710', extra='opacity="0.3"') + rect(0, 0, W, H, 'url(#vig)'))


def bg(key):
    return f'<image x="0" y="0" width="{W}" height="{H}" href="file://{os.path.join(BG, key + ".png")}"/>'


# ---------------------------------------------------------------- крупные планы

BUSTS = {
    'bust_wake': ('bed', 'hero', dict(mouth='o', brows='worried', look=(10, 0))),
    'bust_street': ('r1', 'hero', dict(mouth='o', brows='up', look=(-10, 2))),
    'bust_r1': ('r1', 'hero', dict(mouth='line', brows='worried', arms=(8, (0, -495)), look=(-12, 0))),
    'bust_r2': ('r2', 'hero', dict(mouth='line', brows='worried', look=(12, 0), extras=('zip', 'backpack', 'goods'),
                                   arms=((-50, -350), (50, -350)))),
    'bust_r3': ('r3', 'hero', dict(mouth='open', brows='up', look=(14, 0))),
    'bust_r4': ('r4', 'hero', dict(mouth='line', brows=None, look=(-16, -4), arms=(95, -10))),
    'petr_r4': ('r4', 'petr', dict(look=(-6, 0))),
    'bust_r5': ('r5', 'hero', dict(mouth='line', brows='worried', look=(16, 0), extras=('zip', 'can', 'sweat'),
                                   arms=((-30, -330), -6))),
    'bust_r6': ('r6', 'hero', dict(mouth='sad', brows='worried', look=(14, 2))),
    'bust_r7': ('roof', 'hero', dict(mouth='line', extras=('zip', 'binoculars'), arms=((-30, -528), (30, -528)))),
    'bust_r7b': ('roof', 'hero', dict(mouth='o', brows='worried', look=(8, 0), extras=('zip', 'radio'),
                                      arms=((-50, -330), (50, -330)))),
    'bust_r8': ('r8', 'hero', dict(mouth='open', brows='worried', arms=(10, (0, -495)), look=(14, 0))),
    'bust_r8b': ('r8', 'hero', dict(mouth='sad', brows='worried', look=(-10, 3))),
    'petr_r8': ('r8', 'petr', dict(mouth='line', look=(4, 0))),
    'bust_r9': ('r9', 'hero', dict(mouth='line', brows='angry', look=(16, -2))),
    'bust_r10': ('r10', 'hero', dict(mouth='line', brows=None, look=(-16, -4))),
    'artem_r9': ('stairs_artem', 'artem', dict(extras=('turtleneck', 'headphones', 'darkglasses', 'bread'),
                                               arms=((-60, -330), -10))),
    'artem_r10': ('r10', 'artem', dict(extras=('turtleneck', 'headphones'), look=(-8, 0))),
    'bust_final': ('final', 'hero', dict(mouth='smile', brows='up', look=(10, -2), extras=('zip', 'backpack', 'radio'),
                                         arms=((-50, -330), (50, -330)))),
    'petr_final': ('final', 'petr', dict(look=(6, 0), extras=('buttons', 'mustache'))),
}
BG_KEYS = sorted({b[0] for b in BUSTS.values()} | {'r1', 'r2', 'r3', 'r4', 'r5', 'r6', 'r8', 'r9', 'r10', 'roof', 'stairs_artem'})


def bust(name):
    key, who, kw = BUSTS[name]
    fn = {'hero': hero, 'petr': petr, 'artem': artem}[who]
    return bg(key) + fn(960, 1330, 1.5, **kw) + rect(0, 0, W, H, 'url(#vig)', extra='opacity="0.7"')


def woman_cry():
    return (bg('r1') + person(960, 1520, 1.55, top='#7c3f5e', hair='bob', hair_c='#6b4a2b', eyes='blind', mouth='sad',
                              brows='worried', extras=('tears',), arms=((-40, -470), (40, -470)), skin='#efc7a4')
            + rect(0, 0, W, H, 'url(#vig)', extra='opacity="0.7"'))


# ---------------------------------------------------------------- карточки правил

CARD_BG = {1: 'r1', 2: 'r2', 3: 'r3', 4: 'r4', 5: 'r5', 6: 'r6', 7: 'roof', 8: 'r8', 9: 'stairs_artem', 10: 'r10'}


def card(n, t):
    lines = shots.RULES[n]
    k = ease(t / 0.22)
    sc = 2.4 - 1.4 * k
    g = [f'<g transform="translate(960 540) scale({1 + 0.03 * t}) translate(-960 -540)">{bg(CARD_BG[n])}</g>',
         rect(0, 0, W, H, '#000', extra='opacity="0.45"')]
    if t > 0.18:  # вспышка удара
        g.append(rect(0, 0, W, H, '#fff', extra=f'opacity="{max(0, 0.35 - (t - 0.18) * 1.5):.2f}"'))
    sx = 14 * math.exp(-max(0, t - 0.2) / 0.15) * math.sin(t * 70) if t > 0.2 else 0
    g.append(f'<g transform="translate({960 + sx:.1f} 420) rotate(-3) scale({sc:.3f})" opacity="{k:.2f}" filter="url(#shadow)">'
             f'<rect x="-330" y="-74" width="660" height="124" rx="14" fill="#e8463c"/>'
             f'<text x="0" y="16" {FONT} font-size="76" fill="#fff" text-anchor="middle">ПРАВИЛО №{n}</text></g>')
    fs = 64 if max(len(x) for x in lines) < 24 else 54
    for i, ln in enumerate(lines):
        kk = ease((t - 0.35 - 0.15 * i) / 0.3)
        if kk > 0:
            g.append(f'<text x="960" y="{600 + i * 80 + 30 * (1 - kk):.0f}" opacity="{kk:.2f}" {FONT} font-size="{fs}" fill="#fff" '
                     f'text-anchor="middle" filter="url(#shadow)">{ln}</text>')
    kk = ease((t - 0.8) / 0.3)
    g.append(f'<text x="960" y="900" opacity="{kk:.2f}" {FONT} font-size="34" fill="#e9a23b" text-anchor="middle">{n}/10</text>')
    g.append(rect(0, 0, W, H, 'url(#vig)'))
    return ''.join(g)


def quote(t):
    k1, k2 = ease((t - 0.2) / 0.5), ease((t - 1.6) / 0.5)
    return (rect(0, 0, W, H, '#0b0a0d') + rect(0, 0, W, H, 'url(#vig)')
            + f'<g {FONT} text-anchor="middle"><text x="960" y="{470 + 20 * (1 - k1):.0f}" opacity="{k1:.2f}" font-size="66" fill="#fff">'
            f'В МИРЕ СЛЕПЫХ ЗРЯЧИЙ — НЕ КОРОЛЬ.</text>'
            f'<text x="960" y="{580 + 20 * (1 - k2):.0f}" opacity="{k2:.2f}" font-size="66" fill="#e8463c">ОН ТОТ, НА КОГО ОХОТЯТСЯ.</text></g>')


def outro(t):
    body = gen.s13_outro()
    k = ease(t / 0.5)
    return f'<g opacity="{k:.2f}">{body}</g>'


# ---------------------------------------------------------------- камера и кадр

def camera(body, move, t, T, shake=0.0):
    (x0, y0, z0), (x1, y1, z1) = move
    e = ease(t / max(T, 0.01))
    z = z0 + (z1 - z0) * e
    cx, cy = x0 + (x1 - x0) * e, y0 + (y1 - y0) * e
    hw, hh = 960 / z, 540 / z
    cx, cy = min(max(cx, hw), W - hw), min(max(cy, hh), H - hh)
    if shake:
        a = shake * math.exp(-t / 0.5)
        cx += a * 18 * math.sin(t * 61)
        cy += a * 12 * math.sin(t * 47)
    return f'<g transform="translate(960 540) scale({z:.4f}) translate({-cx:.1f} {-cy:.1f})">{body}</g>'


def frame_svg(shot, t, T):
    img = shot['img']
    gen.ANIM = True
    gen.NOW = t + shot.get('t0', 0.0)
    gen.FLAGS = shot.get('flags', {})
    gen.TALK = set(shot.get('talk', ()))
    if img.startswith('anim_'):
        body = intro.ANIMS[img](t, T)
        return svg(body)
    if img.startswith('card_'):
        return svg(card(int(img.split('_')[1]), t))
    if img == 'quote':
        return svg(quote(t))
    if img == 'outro':
        return svg(outro(t))
    if img in BUSTS:
        body = bust(img)
    elif img == 'woman_cry':
        body = woman_cry()
    elif img in intro.STATIC:
        random.seed(5)
        body = intro.STATIC[img]()
    else:
        body = scene_body(img.replace('scene_', ''))
    move = shot.get('move') or ((960, 540, 1.0), (960, 540, 1.06))
    return svg(camera(body, move, t, T, shot.get('flags', {}).get('shake', 0)))


def build_bgs():
    os.makedirs(BG, exist_ok=True)
    for k in BG_KEYS:
        with open(os.path.join(BG, k + '.svg'), 'w') as f:
            f.write(bg_svg(k))
    print(len(BG_KEYS), 'backgrounds')


if __name__ == '__main__':
    build_bgs()
