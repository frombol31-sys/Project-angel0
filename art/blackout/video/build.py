"""Сборка ролика «10 правил, если отключили всё сразу».

  python3 art/blackout/video/build.py            # фоны + звук + кадры + сборка -> out/video.mp4
  python3 art/blackout/video/build.py none       # только напечатать монтажный план
Движок общий с роликом про слепоту (art/blind): gen.py, align.py, sfx.py, render_frames.js.
"""
import math
import zlib
import os
import random
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
BLIND_V = os.path.join(os.path.dirname(os.path.dirname(HERE)), 'blind', 'video')
sys.path.insert(0, HERE)
sys.path.insert(0, BLIND_V)
import align  # noqa: E402
import sfx  # noqa: E402
import scenes as S  # noqa: E402
import gen  # noqa: E402
from gen import FONT, W, H, rect, svg  # noqa: E402

FPS = 25
TAIL = 3.0
VOICE = os.path.join(HERE, 'voice', 'voice.mp3')
TEXT = open(os.path.join(os.path.dirname(HERE), 'voiceover.txt'), encoding='utf-8').read()
OUT = os.path.join(HERE, 'out')
SEG = os.path.join(OUT, 'seg')
FRAMES = os.path.join(OUT, 'frames')
BG = os.path.join(HERE, 'bg')
RENDER = os.path.join(BLIND_V, 'render_frames.js')


def run(cmd):
    return subprocess.run(cmd, shell=True, check=True, capture_output=True, text=True)


DUR = float(run(f'ffprobe -v error -show_entries format=duration -of csv=p=0 "{VOICE}"').stdout)
TOTAL = DUR + TAIL
AL = align.Aligner(TEXT, VOICE, DUR)
SIL = sorted(e for _, e in AL.P[1:-1])


def T(phrase, lead=0.12):
    return max(0.0, AL.time_of_char(TEXT.index(phrase)) - lead)


# ---------------------------------------------------------------- крупные планы и карточки

BUSTS = {
    'bust_dark': ('window', 'hero', dict(mouth='o', brows='worried', look=(14, -2))),
    'bust_pot': ('fridge_hourly', 'hero', dict(mouth='sad', brows='worried', extras=('zip', 'can'), arms=((-30, -330), -6), look=(10, 4))),
    'bust_zina_bath': ('zina_bath', 'zina', dict(look=(-8, 0))),
    'bust_zina_kitchen': ('fridge_hourly', 'zina', dict(look=(8, 0))),
    'bust_cold': ('cold_room', 'hero', dict(mouth='line', brows='worried', arms=((-40, -360), (40, -360)), look=(12, 0))),
    'bust_zina_stair': ('neighbors', 'zina', dict(brows='worried', look=(-6, 0))),
    'bust_zina_flat': ('cold_room', 'zina', dict(look=(-8, 0))),
    'bust_phone': ('cold_room', 'hero', dict(mouth='line', arms=((-30, -400), (30, -400)), look=(0, 8))),
    'bust_worried': ('cold_room', 'hero', dict(mouth='sad', brows='worried', look=(14, 2))),
    'bust_disgust': ('neighbors', 'hero', dict(mouth='sad', brows='worried', arms=(8, (0, -500)), look=(-12, 0))),
    'bust_hero_stair': ('broken_door', 'hero', dict(mouth='line', brows='angry', look=(14, 0))),
    'bust_zina_yard': ('yard', 'zina', dict(look=(6, 0), arms=(8, (200, -520)))),
    'bust_semyon': ('garage', 'semyon', dict(mouth='smile', look=(-8, 0))),
    'bust_lisa': ('radio', 'lisa', dict(mouth='o', brows='worried', look=(10, 0))),
}
WHO = {'hero': S.hero2, 'zina': S.zina, 'semyon': S.semyon, 'lisa': S.lisa}
BG_KEYS = sorted({b[0] for b in BUSTS.values()} | {'fridge_hourly', 'neighbors', 'zina_bath', 'garage', 'cold_room', 'battery', 'hidden_water',
                                                   'sick', 'shop', 'fire', 'yard'})
RULES = {
    1: ['НАБЕРИ ВОДУ ВО ВСЁ,', 'ЧТО ЕСТЬ'], 2: ['СНАЧАЛА ЕШЬ ТО,', 'ЧТО ИСПОРТИТСЯ'],
    3: ['НЕ ГРЕЙСЯ ОГНЁМ', 'В ЗАКРЫТОМ ПОМЕЩЕНИИ'], 4: ['УТЕПЛИ ОДНУ КОМНАТУ', 'И ЖИВИ В НЕЙ'],
    5: ['БЕРЕГИ ЗАРЯД ТЕЛЕФОНА', 'КАК ВОДУ'], 6: ['В ДОМЕ БОЛЬШЕ ВОДЫ,', 'ЧЕМ КАЖЕТСЯ'],
    7: ['ГИГИЕНА ВАЖНЕЕ,', 'ЧЕМ КАЖЕТСЯ'], 8: ['НЕ ГОВОРИ,', 'СКОЛЬКО У ТЕБЯ ЗАПАСОВ'],
    9: ['САМЫЙ ОПАСНЫЙ СВЕТ —', 'ОТКРЫТЫЙ ОГОНЬ'], 10: ['ОДИН ДОМ —', 'ОДНА КОМАНДА'],
}
CARD_BG = {1: 'zina_bath', 2: 'fridge_hourly', 3: 'garage', 4: 'cold_room', 5: 'battery', 6: 'hidden_water', 7: 'sick', 8: 'shop',
           9: 'fire', 10: 'yard'}
DAYS = {0: 'ДЕНЬ 0', 1: 'ДЕНЬ 1', 2: 'ДЕНЬ 1', 3: 'ДЕНЬ 2', 4: 'ДЕНЬ 3', 5: 'ДЕНЬ 4', 6: 'ДЕНЬ 5', 7: 'ДЕНЬ 6', 8: 'ДЕНЬ 7', 9: 'ДЕНЬ 8',
        10: 'ДЕНЬ 9'}
PLACE = {'fridge': 'КУХНЯ', 'tap': 'КУХНЯ', 'stove': 'КУХНЯ', 'window': 'ТВОЯ КВАРТИРА', 'door_bang': 'ПОДЪЕЗД', 'neighbors': 'ПОДЪЕЗД',
         'zina_bath': 'КВАРТИРА БАБЫ ЗИНЫ', 'fridge_hourly': 'КУХНЯ', 'spoiled': 'КУХНЯ', 'balcony': 'БАЛКОН', 'garage': 'ГАРАЖ СЕМЁНЫЧА',
         'mangal': '3-Й ЭТАЖ', 'rescue': 'ПОДЪЕЗД', 'cold_room': 'ТВОЯ КВАРТИРА', 'fort': 'ТВОЯ КВАРТИРА', 'battery': 'ТВОЯ КВАРТИРА',
         'radio': 'КВАРТИРА ЛИЗЫ', 'hidden_water': 'ВАННАЯ', 'campfire': 'ДВОР', 'sick': '2-Й ЭТАЖ', 'shop': 'ДВОР',
         'broken_door': 'ВТОРОЙ ПОДЪЕЗД', 'fire': 'ДВОР', 'flashlight': 'ТВОЯ КВАРТИРА', 'yard': 'ДВОР', 'column': 'УЛИЦА',
         'lights_on': 'РАЙОН № 7'}
NO_HUD = {'phone', 'clock', 'title', 'co_card', 'hygiene_card', 'protocol', 'quote', 'outro'}


def bg_svg(key):
    gen.ANIM, gen.NOW, gen.FLAGS, gen.HIDE_PEOPLE = True, 1.0, {}, True
    try:
        body = S.SCENES[key]()
    finally:
        gen.HIDE_PEOPLE = False
    return svg(f'<g filter="url(#blur)">{body}</g>' + rect(0, 0, W, H, '#0b0710', extra='opacity="0.3"') + rect(0, 0, W, H, 'url(#vig)'))


def bgimg(key):
    return f'<image x="0" y="0" width="{W}" height="{H}" href="file://{os.path.join(BG, key + ".png")}"/>'


def card(n, t):
    k = S.ease(t / 0.22)
    sc = 2.4 - 1.4 * k
    g = [f'<g transform="translate(960 540) scale({1 + 0.03 * t}) translate(-960 -540)">{bgimg(CARD_BG[n])}</g>',
         rect(0, 0, W, H, '#000', extra='opacity="0.45"')]
    if t > 0.18:
        g.append(rect(0, 0, W, H, '#fff', extra=f'opacity="{max(0, 0.35 - (t - 0.18) * 1.5):.2f}"'))
    sx = 14 * math.exp(-max(0, t - 0.2) / 0.15) * math.sin(t * 70) if t > 0.2 else 0
    g.append(f'<g transform="translate({960 + sx:.1f} 420) rotate(-3) scale({sc:.3f})" opacity="{k:.2f}" filter="url(#shadow)">'
             f'<rect x="-330" y="-74" width="660" height="124" rx="14" fill="#e8463c"/>'
             f'<text x="0" y="16" {FONT} font-size="76" fill="#fff" text-anchor="middle">ПРАВИЛО №{n}</text></g>')
    for i, ln in enumerate(RULES[n]):
        kk = S.ease((t - 0.35 - 0.15 * i) / 0.3)
        if kk > 0:
            g.append(f'<text x="960" y="{600 + i * 80 + 30 * (1 - kk):.0f}" opacity="{kk:.2f}" {FONT} font-size="58" fill="#fff" '
                     f'text-anchor="middle" filter="url(#shadow)">{ln}</text>')
    kk = S.ease((t - 0.8) / 0.3)
    g.append(f'<text x="960" y="900" opacity="{kk:.2f}" {FONT} font-size="34" fill="#e9a23b" text-anchor="middle">{n}/10</text>')
    g.append(rect(0, 0, W, H, 'url(#vig)'))
    return ''.join(g)


def camera(body, move, t, Tt, shake=0.0):
    (x0, y0, z0), (x1, y1, z1) = move
    e = S.ease(t / max(Tt, 0.01))
    z = z0 + (z1 - z0) * e
    cx, cy = x0 + (x1 - x0) * e, y0 + (y1 - y0) * e
    hw, hh = 960 / z, 540 / z
    cx, cy = min(max(cx, hw), W - hw), min(max(cy, hh), H - hh)
    if shake:
        a = shake * math.exp(-t / 0.5)
        cx += a * 18 * math.sin(t * 61)
        cy += a * 12 * math.sin(t * 47)
    return f'<g transform="translate(960 540) scale({z:.4f}) translate({-cx:.1f} {-cy:.1f})">{body}</g>'


def hud(sh):
    img, sec = sh['img'], sh['sec']
    if img in NO_HUD or img.startswith('card_'):
        return ''
    key = BUSTS[img][0] if img in BUSTS else img
    place = PLACE.get(key, 'ДОМ')
    day = DAYS[sec] if sec else ('ДЕНЬ 2, НОЧЬ' if img == 'door_bang' else 'ДЕНЬ 0, 06:00')
    g = [gen.hud(day, place)]
    if sec:
        g.append(gen.badge(sec))
    return ''.join(g)


def frame_svg(sh, t, Tt):
    gen.ANIM = True
    gen.NOW = t + sh.get('t0', 0.0)
    gen.FLAGS = dict(sh['flags'], dur=Tt + sh.get('t0', 0.0))
    gen.TALK = set(sh['talk'])
    img = sh['img']
    if img.startswith('card_'):
        return svg(card(int(img.split('_')[1]), t))
    if img == 'outro':
        return svg(f'<g opacity="{S.ease(t / 0.5):.2f}">{gen.s13_outro()}</g>')
    if img in BUSTS:
        key, who, kw = BUSTS[img]
        body = bgimg(key) + WHO[who](960, 1330, 1.5, **kw) + rect(0, 0, W, H, 'url(#vig)', extra='opacity="0.7"')
    else:
        random.seed(zlib.crc32(img.encode()))
        body = S.SCENES[img]()
    move = sh['move'] or ((960, 540, 1.0), (960, 540, 1.06))
    return svg(camera(body, move, t, Tt, sh['flags'].get('shake', 0)) + hud(sh))


# ---------------------------------------------------------------- монтаж

IN = ((960, 540, 1.0), (960, 540, 1.08))
OUTM = ((960, 540, 1.08), (960, 540, 1.0))
BUST = ((960, 520, 1.0), (960, 470, 1.12))
STILL = ((960, 540, 1.0), (960, 540, 1.0))
CARD = ((960, 540, 1.0), (960, 540, 1.0))


def Z(cx, cy, z):
    return ((cx, cy, z), (cx, cy, z * 1.08))


SHOTS = [
    # (фраза | время, кадр, камера, опции)
    (0, 'phone', ((1100, 560, 1.15), (1000, 540, 1.0)), {}),
    ('В шесть ноль-ноль', 'clock', STILL, {}),
    ('Замолчал холодильник', 'fridge', Z(1200, 560, 1.4), {'flags': {'die': 1}}),
    ('Кран захрипел', 'tap', Z(960, 480, 1.5), {'flags': {'cough': 1}}),
    ('Газовая плита щёлкает', 'stove', Z(700, 600, 1.4), {}),
    ('Ты подходишь к окну', 'window', ((700, 540, 1.3), (960, 500, 1.0)), {}),
    ('Ни света. Ни воды', 'bust_dark', BUST, {}),
    ('А через два дня', 'door_bang', ((960, 420, 1.3), (960, 440, 1.5)), {'flags': {'shake': 1.0}}),
    ('10 правил, если', 'title', STILL, {}),
    # 1
    ('Правило номер один', 'card_1', CARD, {}),
    ('День первый. Ты не паникуешь', 'neighbors', IN, {}),
    ('Возвращаешься через полчаса', 'tap', Z(960, 520, 1.3), {'flags': {'flow': 1}}),
    ('Ты успел набрать полкастрюли', 'bust_pot', BUST, {}),
    ('Вечером ты поднимаешься к бабе Зине', 'zina_bath', ((800, 600, 1.4), (960, 540, 1.0)), {}),
    ('Она смотрит на твою полкастрюли', 'bust_zina_bath', BUST, {'talk': ('zina',)}),
    # 2
    ('Правило номер два', 'card_2', CARD, {}),
    ('Холодильник мёртв', 'fridge_hourly', IN, {}),
    ('К вечеру второго дня', 'spoiled', Z(960, 520, 1.4), {}),
    ('Баба Зина объясняет порядок', 'bust_zina_kitchen', BUST, {'talk': ('zina',)}),
    ('А потом она показывает на балкон', 'balcony', OUTM, {'talk': ('zina',)}),
    # 3
    ('Правило номер три', 'card_3', CARD, {}),
    ('День второй. В квартире холодает', 'bust_cold', BUST, {}),
    ('Семёныч с первого этажа', 'garage', ((700, 620, 1.5), (960, 560, 1.1)), {'talk': ('semyon',)}),
    ('Соседи с третьего жгут', 'mangal', IN, {'talk': ('extra',)}),
    ('Ночью кто-то колотит', 'door_bang', ((960, 460, 1.2), (960, 420, 1.4)), {'flags': {'shake': 0.8}, 'talk': ('lisa',)}),
    ('Ты врываешься к ним', 'rescue', ((800, 600, 1.5), (960, 540, 1.0)), {}),
    ('Через несколько минут он открывает', 'rescue', Z(760, 620, 1.9), {'flags': {'awake': 1}}),
    ('Это угарный газ', 'co_card', STILL, {}),
    ('С этого дня в доме одно железное', 'bust_zina_stair', BUST, {'talk': ('zina',)}),
    # 4
    ('Правило номер четыре', 'card_4', CARD, {}),
    ('День третий. В квартире плюс двенадцать', 'cold_room', IN, {}),
    ('Баба Зина учит тебя по-другому', 'bust_zina_flat', BUST, {'talk': ('zina',)}),
    ('А посреди комнаты построй домик', 'fort', OUTM, {}),
    ('Той ночью ты впервые', 'fort', Z(960, 720, 1.6), {}),
    # 5
    ('Правило номер пять', 'card_5', CARD, {}),
    ('День четвёртый. Связь иногда', 'bust_phone', BUST, {}),
    ('А потом телефон гаснет', 'battery', Z(960, 540, 1.1), {}),
    ('Новые правила. Режим полёта', 'bust_phone', ((960, 450, 1.3), (960, 500, 1.1)), {}),
    ('А Лиза находит', 'radio', IN, {'talk': ('lisa',)}),
    # 6
    ('Правило номер шесть', 'card_6', CARD, {}),
    ('День пятый. Вода из ванны', 'bust_worried', BUST, {}),
    ('Верхний бачок унитаза', 'hidden_water', ((500, 560, 1.6), (1300, 480, 1.4)), {}),
    ('Баба Зина строго напоминает', 'campfire', IN, {'talk': ('zina',)}),
    # 7
    ('Правило номер семь', 'card_7', CARD, {}),
    ('День шестой. Без воды туалеты', 'bust_disgust', BUST, {}),
    ('Через два дня двое соседей', 'sick', IN, {}),
    ('Решение простое и неприятное', 'hygiene_card', STILL, {}),
    ('А руки мыть всегда', 'bust_worried', ((960, 470, 1.2), (960, 500, 1.05)), {}),
    ('Баба Зина говорит тихо', 'bust_zina_flat', ((960, 450, 1.3), (960, 470, 1.15)), {'talk': ('zina',)}),
    # 8
    ('Правило номер восемь', 'card_8', CARD, {}),
    ('День седьмой. Семёныч открывает', 'shop', ((1300, 500, 1.5), (1000, 560, 1.1)), {'talk': ('semyon',)}),
    ('А сосед из второго подъезда', 'broken_door', Z(1300, 620, 1.5), {'flags': {'shake': 0.5}}),
    ('Ты понимаешь две вещи', 'bust_hero_stair', BUST, {}),
    # 9
    ('Правило номер девять', 'card_9', CARD, {}),
    ('День восьмой. Ночью двор', 'fire', ((1140, 420, 1.6), (960, 540, 1.0)), {}),
    ('Пожарные не едут', 'fire', Z(900, 900, 1.6), {}),
    ('С этого дня у вас только фонарики', 'flashlight', IN, {}),
    # 10
    ('Правило номер десять', 'card_10', CARD, {}),
    ('День девятый. Баба Зина собирает', 'bust_zina_yard', BUST, {'talk': ('zina',)}),
    ('Через день у дома появляется', 'yard', ((700, 700, 1.4), (1300, 650, 1.3)), {}),
    ('А вечером Лиза ловит', 'radio', Z(960, 520, 1.4), {}),
    ('Отключение не было аварией', 'bust_lisa', BUST, {}),
    ('Город перешёл на новую систему', 'protocol', STILL, {}),
    ('Вот что значило то сообщение', 'phone', ((1250, 560, 1.4), (1250, 560, 1.6)), {}),
    ('Система видела цифры', 'bust_dark', BUST, {}),
    ('Утром весь дом выходит', 'column', ((900, 760, 1.5), (1100, 700, 1.3)), {}),
    ('Люди в других районах', 'column', OUTM, {}),
    ('Той ночью ты сидишь', 'fort', Z(960, 700, 1.5), {}),
    ('Сначала загорается одно окно', 'lights_on', ((960, 540, 1.25), (960, 540, 1.0)), {}),
    ('Системы видят цифры на счётчиках', 'quote', STILL, {}),
    ('Это был AI protocol', 'outro', STILL, {}),
]
POI = {
    'neighbors': [(860, 600, 1.7), (1500, 600, 1.7), (380, 640, 1.6)],
    'zina_bath': [(690, 640, 1.5), (1180, 560, 1.8), (1450, 760, 1.6)],
    'fridge_hourly': [(1200, 560, 1.5), (300, 300, 1.8), (760, 600, 1.7)],
    'garage': [(950, 720, 1.8), (500, 560, 1.8), (1150, 300, 1.5)],
    'mangal': [(960, 760, 1.6), (450, 600, 1.7), (1450, 600, 1.7)],
    'rescue': [(760, 620, 1.9), (1100, 560, 1.8), (1450, 560, 1.8)],
    'cold_room': [(1450, 420, 1.6), (860, 560, 1.8), (520, 800, 1.7)],
    'fort': [(960, 720, 1.6), (960, 540, 1.0)],
    'radio': [(960, 560, 1.6), (560, 580, 1.7), (1400, 580, 1.7)],
    'hidden_water': [(400, 560, 1.7), (1400, 450, 1.6), (860, 580, 1.8)],
    'campfire': [(960, 760, 1.7), (560, 560, 1.8), (1360, 560, 1.8)],
    'sick': [(520, 600, 1.8), (1500, 560, 1.8), (1180, 340, 1.6)],
    'shop': [(1500, 300, 1.6), (1340, 560, 1.7), (450, 620, 1.6)],
    'fire': [(1140, 420, 1.8), (900, 900, 1.6), (960, 540, 1.0)],
    'yard': [(960, 780, 1.6), (1180, 600, 1.8), (1600, 700, 1.7), (400, 640, 1.7)],
    'column': [(1100, 700, 1.6), (600, 760, 1.6), (960, 540, 1.0)],
    'flashlight': [(860, 560, 1.6), (1430, 650, 1.8)],
    'lights_on': [(960, 540, 1.3), (700, 500, 1.6)],
}
MAX_SHOT = 6.0


def when(k):
    if isinstance(k, (int, float)):
        return float(k)
    return T(k)


def variant(img, j, base):
    if img in BUSTS:
        return [((960, 430, 1.35), (960, 450, 1.45)), ((960, 520, 1.0), (960, 500, 1.1)), ((900, 470, 1.2), (1020, 470, 1.25))][j % 3]
    pts = POI.get(img)
    if not pts:
        return base
    cx, cy, z = pts[(j - 1) % len(pts)]
    d = 50 if j % 2 else -50
    return ((cx - d, cy, z), (cx + d, cy, z * 1.06))


def timeline():
    rows = []
    sec = 0
    for k, img, mv, opt in SHOTS:
        if img.startswith('card_'):
            sec = int(img.split('_')[1])
        rows.append([when(k), img, mv, opt, sec])
    for i in range(1, len(rows)):
        assert rows[i][0] > rows[i - 1][0] + 0.5, (rows[i - 1][:2], rows[i][:2])
    out = []
    for i, (t, img, mv, opt, sec) in enumerate(rows):
        end = rows[i + 1][0] if i + 1 < len(rows) else TOTAL
        cuts = [t]
        splittable = not img.startswith('card_') and img not in ('quote', 'outro', 'protocol', 'title', 'clock', 'co_card', 'hygiene_card',
                                                                  'battery', 'lights_on', 'phone')
        while splittable and end - cuts[-1] > MAX_SHOT + 1:
            c0 = cuts[-1]
            cand = [x - 0.1 for x in SIL if c0 + 3.0 < x < c0 + MAX_SHOT and x < end - 2.5]
            cuts.append(min(cand, key=lambda x: abs(x - (c0 + 4.5))) if cand else c0 + 4.5)
        cuts.append(end)
        for j in range(len(cuts) - 1):
            out.append(dict(f0=round(cuts[j] * FPS), f1=round(cuts[j + 1] * FPS), img=img, sec=sec,
                            move=mv if j == 0 else variant(img, j, mv), flags=opt.get('flags', {}), talk=opt.get('talk', ()),
                            t0=cuts[j] - t))
    return out


def seg_job(i, sh):
    n = sh['f1'] - sh['f0']
    out = os.path.join(SEG, f'{i:03d}.mp4')
    if os.path.exists(out):
        return
    d = os.path.join(FRAMES, f'{i:03d}')
    run(f'rm -rf "{d}"')
    os.makedirs(d)
    for k in range(n):
        with open(os.path.join(d, f'{k:04d}.svg'), 'w') as f:
            f.write(frame_svg(sh, k / FPS, n / FPS))
    run(f'node "{RENDER}" --jpg "{d}"')
    run(f'ffmpeg -v error -y -framerate {FPS} -i "{d}/%04d.jpg" -frames:v {n} -pix_fmt yuv420p -c:v libx264 -preset veryfast '
        f'-crf 19 -r {FPS} "{out}"')
    run(f'rm -rf "{d}"')


def build_bgs():
    os.makedirs(BG, exist_ok=True)
    for k in BG_KEYS:
        with open(os.path.join(BG, k + '.svg'), 'w') as f:
            f.write(bg_svg(k))
    run(f'node "{RENDER}" "{BG}"')


def build_video(tl):
    os.makedirs(SEG, exist_ok=True)
    os.makedirs(FRAMES, exist_ok=True)
    with ProcessPoolExecutor(4) as ex:
        list(ex.map(seg_job, range(len(tl)), tl))
    with open(os.path.join(SEG, 'list.txt'), 'w') as f:
        f.writelines(f"file '{os.path.join(SEG, f'{i:03d}.mp4')}'\n" for i in range(len(tl)))
    run(f'ffmpeg -v error -y -f concat -safe 0 -i "{SEG}/list.txt" -c copy "{OUT}/video_only.mp4"')


# ---------------------------------------------------------------- звук

def build_audio(path):
    raw = subprocess.run(f'ffmpeg -v error -i "{VOICE}" -ac 1 -ar 44100 -f f32le -', shell=True, check=True, capture_output=True).stdout
    v = np.frombuffer(raw, dtype=np.float32).astype(np.float64)
    n = int(TOTAL * sfx.SR)
    voice = np.zeros(n)
    voice[:len(v)] = v[:n]
    act = np.abs(voice) > 0.02 * np.abs(voice).max()
    vr = np.sqrt(np.mean(voice[act] ** 2))
    amb = np.zeros(n)

    def bed(t0, t1, fn, g, fi=1.0, fo=1.0, **kw):
        t0, t1 = when(t0), when(t1)
        if t1 <= t0:
            return
        x = sfx.fade(fn(t1 - t0, **kw), fi, fo) * g * vr
        k = int(t0 * sfx.SR)
        amb[k:k + len(x)] += x[:n - k]

    def hit(t, fn, g, **kw):
        x = fn(**kw) * g * np.abs(voice).max()
        k = int(when(t) * sfx.SR)
        amb[k:k + len(x)] += x[:max(0, n - k)]

    E = TOTAL
    bed(T('В шесть ноль-ноль'), E, sfx.drone, 0.09, fi=0.2, fo=3)
    bed(T('10 правил, если'), E, sfx.music, 0.07, fi=2, fo=4)
    bed(T('Это был AI protocol'), E, sfx.music, 0.12, fi=0.3, fo=3)
    # холодное начало
    hit(0.0, sfx.vibrate, 0.35)
    hit(2.2, sfx.vibrate, 0.3)
    bed(0.0, 'В шесть ноль-ноль', sfx.hum, 0.06, fi=0.1, fo=0.05)
    hit('В шесть ноль-ноль', sfx.boom, 0.6)
    hit(('Замолчал холодильник'), sfx.crackle, 0.2, sec=0.5)
    bed('Кран захрипел', 'Газовая плита щёлкает', sfx.static, 0.08, fi=0.05)
    hit('Газовая плита щёлкает', sfx.tap, 0.4, n=4, period=0.8)
    bed('Ты подходишь к окну', 'А через два дня', sfx.wind, 0.10)
    hit('А через два дня', sfx.rattle, 0.5)
    hit('А через два дня', sfx.boom, 0.4)
    bed('А через два дня', '10 правил, если', sfx.heartbeat, 0.35, fi=0.1)
    hit('10 правил, если', sfx.whoosh, 0.3)
    hit(T('10 правил, если') + 0.9, sfx.boom, 0.5)
    # правила
    bed('Возвращаешься через полчаса', 'Ты успел набрать полкастрюли', sfx.water, 0.10)
    bed('Холодильник мёртв', 'К вечеру второго дня', sfx.ticks, 0.10)
    bed('А потом она показывает на балкон', 'Правило номер три', sfx.wind, 0.10)
    bed('Семёныч с первого этажа', 'Соседи с третьего жгут', sfx.engine, 0.18)
    bed('Соседи с третьего жгут', 'Ночью кто-то колотит', sfx.fire, 0.08)
    hit('Ночью кто-то колотит', sfx.rattle, 0.5)
    hit(T('Ночью кто-то колотит') + 1.0, sfx.rattle, 0.45)
    bed('Ты врываешься к ним', 'Это угарный газ', sfx.wind, 0.14, fi=0.2)
    bed('Ты врываешься к ним', 'Через несколько минут он открывает', sfx.heartbeat, 0.3, fi=0.2)
    hit('Это угарный газ', sfx.boom, 0.45)
    bed('День третий. В квартире плюс двенадцать', 'Баба Зина учит тебя по-другому', sfx.wind, 0.10)
    hit('А потом телефон гаснет', sfx.glitch, 0.25)
    bed('А Лиза находит', 'Правило номер шесть', sfx.static, 0.08, fi=0.2)
    bed('Верхний бачок унитаза', 'Баба Зина строго напоминает', sfx.water, 0.07)
    bed('Баба Зина строго напоминает', 'Правило номер семь', sfx.fire, 0.08)
    bed('Через два дня двое соседей', 'Решение простое и неприятное', sfx.heartbeat, 0.15)
    bed('День седьмой. Семёныч открывает', 'А сосед из второго подъезда', sfx.murmur, 0.10, voices=8)
    hit('А сосед из второго подъезда', sfx.crash, 0.35)
    bed('День восьмой. Ночью двор', 'С этого дня у вас только фонарики', sfx.fire, 0.20, fi=0.3)
    bed('День восьмой. Ночью двор', 'С этого дня у вас только фонарики', sfx.murmur, 0.12, voices=12)
    bed('Через день у дома появляется', 'А вечером Лиза ловит', sfx.fire, 0.08)
    bed('Через день у дома появляется', 'А вечером Лиза ловит', sfx.murmur, 0.06, voices=6)
    bed('А вечером Лиза ловит', 'Отключение не было аварией', sfx.static, 0.10, fi=0.2)
    hit('Город перешёл на новую систему', sfx.glitch, 0.35)
    bed('Город перешёл на новую систему', 'Вот что значило то сообщение', sfx.ticks, 0.12, period=0.12)
    hit('Вот что значило то сообщение', sfx.vibrate, 0.35)
    bed('Утром весь дом выходит', 'Той ночью ты сидишь', sfx.footsteps, 0.15, people=30, rate=1.7)
    hit('Сначала загорается одно окно', sfx.boom, 0.3)
    bed('Сначала загорается одно окно', 'Системы видят цифры на счётчиках', sfx.hum, 0.08, fi=0.5)
    hit('Системы видят цифры на счётчиках', sfx.boom, 0.4)
    hit('Это был AI protocol', sfx.glitch, 0.35)
    for k in ('один', 'два', 'три', 'четыре', 'пять', 'шесть', 'семь', 'восемь', 'девять', 'десять'):
        t = T(f'Правило номер {k}')
        hit(t - 0.5, sfx.whoosh, 0.35)
        hit(t, sfx.boom, 0.35)
        hit(t, sfx.crackle, 0.12, sec=0.6)

    env = sfx.lp(np.abs(voice), 4, order=2)
    env = np.clip(env / (np.percentile(env[act], 60) + 1e-9), 0, 1)
    amb *= 1 - 0.5 * env
    mix = voice + amb
    mix /= np.abs(mix).max() * 1.05
    fo = int(2.0 * sfx.SR)
    mix[-fo:] *= np.linspace(1, 0, fo)
    pcm = (mix * 32767).astype('<i2').tobytes()
    subprocess.run(f'ffmpeg -v error -y -f s16le -ar {sfx.SR} -ac 1 -i - "{path}"', shell=True, input=pcm, check=True)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    tl = timeline()
    for sh in tl:
        print(f"{sh['f0'] / FPS:7.2f}-{sh['f1'] / FPS:7.2f}  {sh['img']:18s} r{sh['sec']} {sh['flags'] or ''}")
    print(len(tl), 'shots', round(TOTAL, 1), 's')
    what = sys.argv[1:] or ['bg', 'audio', 'video', 'mux']
    if 'bg' in what:
        build_bgs()
        print('bg ok')
    if 'audio' in what:
        build_audio(os.path.join(OUT, 'mix.wav'))
        print('audio ok')
    if 'video' in what:
        build_video(tl)
        print('video ok')
    if 'mux' in what:
        run(f'ffmpeg -v error -y -i "{OUT}/video_only.mp4" -i "{OUT}/mix.wav" -af loudnorm=I=-16:TP=-1.5:LRA=11 '
            f'-c:v copy -c:a aac -b:a 192k -ar 48000 -shortest -movflags +faststart "{OUT}/video.mp4"')
        print('mux ok', OUT + '/video.mp4')
