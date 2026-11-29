"""Дополнительные кадры для видео: сцены без субтитров, карточки правил, крупные планы.
Запуск: python3 art/blind/video/shots.py  -> art/blind/video/svg/*.svg
"""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import gen  # noqa: E402
from gen import (FONT, FAM, W, H, rect, svg, hero, petr, artem, building, finish)  # noqa: E402

OUT = os.path.join(HERE, 'svg')

RULES = {
    1: ['НИКОМУ НЕ ГОВОРИ,', 'ЧТО ВИДИШЬ'],
    2: ['В ПЕРВЫЕ СУТКИ ЗАПАСАЙСЯ', 'ВСЕМ, ЧТО СМОЖЕШЬ УНЕСТИ'],
    3: ['ЗАБУДЬ ПРО МАШИНЫ', 'И ДОРОГИ'],
    4: ['НАУЧИСЬ ХОДИТЬ', 'КАК СЛЕПОЙ'],
    5: ['СЛУХ — ИХ НОВОЕ ЗРЕНИЕ.', 'БУДЬ ТИХИМ'],
    6: ['ОБХОДИ ТОЛПЫ'],
    7: ['НЕ ВЕРЬ ГОЛОСУ', 'ПО РАДИО'],
    8: ['ТЫ НЕ МОЖЕШЬ', 'СПАСТИ ВСЕХ'],
    9: ['СЛЕДИ ЗА ТЕМИ, У КОГО', 'ВСЁ СЛИШКОМ ХОРОШО'],
    10: ['ЕСЛИ ТЕБЯ ШЁПОТОМ СПРОСЯТ', '«ТЫ ВЕДЬ ВИДИШЬ?» — НЕ ОТВЕЧАЙ'],
}

SCENE_FN = {  # номер кадра -> функция сцены
    'bed': gen.s01_bed, 'r1': gen.s02_rule1, 'r2': gen.s03_rule2, 'r3': gen.s04_rule3, 'r4': gen.s05_rule4,
    'r5': gen.s06_rule5, 'r6': gen.s07_rule6, 'r7': gen.s08_rule7, 'r8': gen.s09_rule8, 'r9': gen.s10_rule9,
    'r10': gen.s11_rule10, 'final': gen.s12_final,
}
HUDS = {
    'night': ('НОЧЬ, 03:12', 'ГОРОД'), 'sleep': ('НОЧЬ, 03:12', 'ТВОЯ КВАРТИРА'), 'morning': ('УТРО, 07:40', 'ТВОЯ КВАРТИРА'),
    'yard': ('УТРО', 'ДВОР'), 'stair': ('УТРО', 'ПОДЪЕЗД'),
    'bed': ('УТРО', 'ТВОЯ КВАРТИРА'), 'street': ('ДЕНЬ 1', 'ПЕРЕКРЁСТОК'), 'r1': ('ДЕНЬ 1', 'ПЕРЕКРЁСТОК'),
    'r2': ('ДЕНЬ 1', 'СУПЕРМАРКЕТ'), 'r3': ('ДЕНЬ 2', 'ПРОСПЕКТ'), 'r4': ('ДЕНЬ 4', 'ПОДЪЕЗД'),
    'r5': ('ДЕНЬ 7, НОЧЬ', 'ТВОЯ КВАРТИРА'), 'r6': ('ДЕНЬ 10', 'ГОРОДСКАЯ БОЛЬНИЦА'),
    'r7': ('ДЕНЬ 12', 'КРЫША'), 'r8': ('ДЕНЬ 15', 'МЕТРО'), 'r9': ('ДЕНЬ 17, НОЧЬ', 'ТВОЯ КВАРТИРА'),
    'r10': ('ДЕНЬ 18', 'ПОДЪЕЗД'), 'final': ('ДЕНЬ 19, РАССВЕТ', 'ДОРОГА НА СЕВЕР'),
}


def bare(key):
    """Тело сцены без подписей (для размытого фона)."""
    old = dict(gen.SHOW)
    gen.SHOW.update(hud=False, badge=False, sub=False)
    body = SCENE_FN[key]()
    gen.SHOW.update(old)
    return body


def blurred(key, dim=0.35):
    return (f'<g filter="url(#blur)">{bare(key)}</g>' + rect(0, 0, W, H, '#0b0710', extra=f'opacity="{dim}"')
            + rect(0, 0, W, H, 'url(#vig)'))


def card(n, key):
    lines = RULES[n]
    g = [blurred(key, 0.55),
         f'<g transform="translate(960 420) rotate(-3)" filter="url(#shadow)">'
         f'<rect x="-330" y="-74" width="660" height="124" rx="14" fill="#e8463c"/>'
         f'<text x="0" y="16" {FONT} font-size="76" fill="#fff" text-anchor="middle">ПРАВИЛО №{n}</text></g>']
    fs = 64 if max(len(x) for x in lines) < 24 else 54
    for i, ln in enumerate(lines):
        g.append(f'<text x="960" y="{600 + i * 80}" {FONT} font-size="{fs}" fill="#fff" '
                 f'text-anchor="middle" filter="url(#shadow)">{ln}</text>')
    g.append(f'<text x="960" y="900" {FONT} font-size="34" fill="#e9a23b" text-anchor="middle">{n}/10</text>')
    return ''.join(g)


def bust(key, who, rule=None, **kw):
    fn = {'hero': hero, 'petr': petr, 'artem': artem}[who]
    g = [blurred(key, 0.25), fn(960, 1330, 1.5, **kw), rect(0, 0, W, H, 'url(#vig)', extra='opacity="0.7"')]
    return ''.join(g)


def overlay(key):
    """Прозрачный слой с подписями (накладывается поверх движения камеры)."""
    day, place = HUDS[key]
    g = [gen.hud(day, place)]
    if key.startswith('r'):
        g.append(gen.badge(int(key[1:])))
    return ''.join(g)


def flash(dark=False):
    random.seed(5)
    g = [rect(0, 0, W, H, 'url(#greensky)' if not dark else '#05080f')]
    if not dark:
        g.append('<ellipse cx="960" cy="760" rx="1100" ry="260" fill="url(#greenglow)"/>')
    else:
        g.append('<circle cx="1500" cy="200" r="3" fill="#fff"/><circle cx="400" cy="160" r="2" fill="#fff"/>'
                 '<circle cx="900" cy="90" r="2" fill="#fff"/><circle cx="1200" cy="300" r="2" fill="#fff"/>')
    x = -30
    while x < W:
        w = random.randint(140, 320)
        h = random.randint(260, 560)
        g.append(building(x, 1080, w, h, '#0c1a13' if not dark else '#0a0d14', win='#10241a' if not dark else '#0e1320',
                          lit=0.12, litc='#cdf7c0' if not dark else '#f2c46d'))
        x += w + random.randint(0, 30)
    g.append(rect(0, 0, W, H, 'url(#vig)'))
    g.append(gen.hud('НОЧЬ, 03:12', 'ГОРОД'))
    return ''.join(g)


def quote():
    return (rect(0, 0, W, H, '#0b0a0d') + rect(0, 0, W, H, 'url(#vig)')
            + f'<g {FONT} text-anchor="middle" fill="#fff"><text x="960" y="470" font-size="66">В МИРЕ СЛЕПЫХ ЗРЯЧИЙ — НЕ КОРОЛЬ.</text>'
            f'<text x="960" y="580" font-size="66" fill="#e8463c">ОН ТОТ, НА КОГО ОХОТЯТСЯ.</text></g>')


def main_scene(key):
    old = dict(gen.SHOW)
    gen.SHOW.update(sub=False, hud=False, badge=False)
    body = SCENE_FN[key]()
    gen.SHOW.update(old)
    return body


def street_intro():
    old = dict(gen.SHOW)
    gen.SHOW.update(sub=False, badge=False, hud=False)
    body = gen.s02_rule1()
    gen.SHOW.update(old)
    return body


def build():
    os.makedirs(OUT, exist_ok=True)
    random.seed(21)
    items = {
        'title': gen.s00_title(), 'night': flash(True), 'flash': flash(False), 'street': street_intro(),
        'quote': quote(), 'outro': gen.s13_outro(),
    }
    for k in SCENE_FN:
        items['scene_' + k] = main_scene(k)
    cards_bg = {1: 'r1', 2: 'r2', 3: 'r3', 4: 'r4', 5: 'r5', 6: 'r6', 7: 'r7', 8: 'r8', 9: 'r9', 10: 'r10'}
    for n, k in cards_bg.items():
        items[f'card_{n}'] = card(n, k)
    B = {
        'bust_wake': ('bed', 'hero', None, dict(mouth='o', brows='worried', look=(10, 0))),
        'bust_street': ('r1', 'hero', None, dict(mouth='o', brows='up', look=(-10, 2))),
        'bust_r1': ('r1', 'hero', 1, dict(mouth='line', brows='worried', arms=(8, (0, -495)), look=(-12, 0))),
        'bust_r2': ('r2', 'hero', 2, dict(mouth='line', brows='worried', look=(12, 0), extras=('zip', 'backpack', 'goods'),
                                          arms=((-50, -350), (50, -350)))),
        'bust_r3': ('r3', 'hero', 3, dict(mouth='open', brows='up', look=(14, 0))),
        'bust_r4': ('r4', 'hero', 4, dict(mouth='line', brows=None, look=(-16, -4), arms=(95, -10))),
        'petr_r4': ('r4', 'petr', 4, dict(look=(-6, 0))),
        'bust_r5': ('r5', 'hero', 5, dict(mouth='line', brows='worried', look=(16, 0), extras=('zip', 'can', 'sweat'),
                                          arms=((-30, -330), -6))),
        'bust_r6': ('r6', 'hero', 6, dict(mouth='sad', brows='worried', look=(14, 2))),
        'bust_r7': ('r7', 'hero', 7, dict(mouth='line', extras=('zip', 'binoculars'), arms=((-30, -528), (30, -528)))),
        'bust_r7b': ('r7', 'hero', 7, dict(mouth='o', brows='worried', look=(0, 0))),
        'bust_r8': ('r8', 'hero', 8, dict(mouth='open', brows='worried', arms=(10, (0, -495)), look=(14, 0))),
        'petr_r8': ('r8', 'petr', 8, dict(mouth='line', look=(4, 0))),
        'bust_r9': ('r9', 'hero', 9, dict(mouth='line', brows='angry', look=(16, -2))),
        'bust_r10': ('r10', 'hero', 10, dict(mouth='line', brows=None, look=(-16, -4))),
        'artem_r10': ('r10', 'artem', 10, dict(extras=('turtleneck', 'headphones'), look=(-8, 0))),
        'bust_final': ('final', 'hero', None, dict(mouth='smile', brows='up', look=(10, -2),
                                                   extras=('zip', 'backpack', 'radio'), arms=((-50, -330), (50, -330)))),
        'petr_final': ('final', 'petr', None, dict(look=(6, 0), extras=('buttons', 'mustache'))),
    }
    for name, (k, who, rule, kw) in B.items():
        items[name] = bust(k, who, rule, **kw)
    for k in HUDS:
        items['ov_' + k] = overlay(k)
    for name, body in items.items():
        with open(os.path.join(OUT, name + '.svg'), 'w') as f:
            f.write(svg(body))
    print(len(items), 'shots')


if __name__ == '__main__':
    build()
