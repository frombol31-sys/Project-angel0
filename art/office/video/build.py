"""Сборка ролика «Правила ночного обходчика».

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
import oscenes as S  # noqa: E402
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
    'bust_money': ('adboard', 'hero', dict(mouth='sad', brows='worried', look=(10, -2))),
    'bust_scared': ('copier_room', 'hero', dict(mouth='o', brows='worried', look=(14, 0))),
    'bust_open': ('openspace', 'hero', dict(mouth='line', brows='worried', look=(-12, 0))),
    'bust_party': ('house', 'hero', dict(mouth='line', brows='worried', look=(12, 4), arms=((-40, -360), (40, -360)))),
    'bust_lift': ('elevator', 'hero', dict(mouth='o', brows='worried', look=(14, -2))),
    'bust_dark': ('kitchen', 'hero', dict(mouth='line', brows='worried', look=(16, 0), arms=(4, -4))),
    'bust_cleaner_hero': ('cleaner', 'hero', dict(mouth='smile', brows=None, look=(12, 0))),
    'bust_phones': ('phones', 'hero', dict(mouth='o', brows='worried', look=(-10, 0))),
    'bust_final': ('director_door', 'hero', dict(mouth='line', brows='angry', look=(14, 0), arms=((-40, -330), 10))),
}
WHO = {'hero': S.obhod}
BG_KEYS = sorted({b[0] for b in BUSTS.values()} | {'copier_room', 'openspace', 'house', 'elevator', 'kitchen', 'cleaner', 'phones',
                                                   'director_door'})
RULES = {
    1: ['НЕ БЕРИ РАСПЕЧАТКИ', 'ИЗ ПРИНТЕРА'], 2: ['НИКОГДА НЕ НАЗЫВАЙ', 'СВОЁ ИМЯ'], 3: ['ЕСЛИ ПОЗВАЛИ', 'НА ДЕНЬ РОЖДЕНИЯ — ИДИ'],
    4: ['НИКОГДА НЕ ЗАХОДИ', 'В ЛИФТ'], 5: ['КОГДА МИГАЕТ СВЕТ,', 'ЗАМРИ'], 6: ['ЕСЛИ УБОРЩИЦА ГОВОРИТ', '«ПРЯЧЬСЯ» — ПРЯЧЬСЯ'],
    7: ['НЕ БЕРИ ТРУБКУ,', 'ЕСЛИ ЗВОНЯТ С ТВОЕГО НОМЕРА'], 8: ['ЗАБЕРИ КОНВЕРТ', 'И НЕ ОГЛЯДЫВАЙСЯ'],
}
CARD_BG = {1: 'copier_room', 2: 'openspace', 3: 'house', 4: 'elevator', 5: 'kitchen', 6: 'cleaner', 7: 'phones', 8: 'director_door'}
SECT = {0: ('00:00', 'ВХОД'), 1: ('00:14', 'СЕКТОР A-01'), 2: ('00:52', 'СЕКТОР E-07'), 3: ('01:40', 'СЕКТОР H-22'),
        4: ('03:05', 'СЕКТОР K-13'), 5: ('03:48', 'СЕКТОР P-31'), 6: ('04:20', 'СЕКТОР T-40'), 7: ('05:02', 'СЕКТОР W-44'),
        8: ('05:59', 'СЕКТОР Z-50')}
NO_HUD = {'candles', 'smoke', 'mask_close', 'title', 'adboard', 'adnew', 'monitor', 'quote', 'outro', 'radio', 'printouts', 'pocket',
          'dawn', 'building', 'new_photo'}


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
    g.append(f'<text x="960" y="900" opacity="{kk:.2f}" {FONT} font-size="34" fill="#e9a23b" text-anchor="middle">{n}/8</text>')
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
    tm, place = SECT[sec]
    g = [gen.hud(tm, place)]
    if sec:
        g.append(gen.badge(sec).replace('/10', '/8'))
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
        body = gen.s13_outro().replace('КАКОЕ ПРАВИЛО ТЫ БЫ', 'НА КАКОМ СЕКТОРЕ ТЫ БЫ').replace('НАРУШИЛ ПЕРВЫМ', 'СЛОМАЛСЯ ПЕРВЫМ')
        return svg(f'<g opacity="{S.ease(t / 0.5):.2f}">{body}</g>')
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
    # холодное начало
    (0, 'candles', ((960, 420, 1.35), (960, 450, 1.2)), {'flags': {}}),
    ('Свет гаснет', 'candles', ((960, 600, 1.0), (960, 560, 1.1)), {'flags': {'out': 1}}),
    ('Ты слышишь тихий щелчок', 'mask_close', ((960, 560, 1.0), (960, 520, 1.1)), {'flags': {'lift': 1}}),
    ('Десятки гостей вокруг шепчут', 'candles', IN, {'flags': {'out': 1, 'whisper': 1}}),
    ('Ты смотришь на дым от свечей. И считаешь', 'smoke', STILL, {'flags': {'count': 1, 'step': 0.35}}),
    ('А ведь всего шесть часов назад', 'adboard', ((960, 540, 1.0), (960, 520, 1.15)), {}),
    ('Правила ночного обходчика', 'title', STILL, {}),
    # вступление
    ('Тебе нужны деньги', 'bust_money', BUST, {}),
    ('«Требуется обходчик офиса', 'adboard', ((960, 520, 1.4), (960, 600, 1.7)), {}),
    ('Триста тысяч за одну ночь', 'bust_money', ((960, 450, 1.3), (960, 480, 1.15)), {}),
    ('Без одной минуты полночь', 'building', ((960, 700, 1.4), (960, 600, 1.0)), {}),
    ('На стойке лежат рация', 'reception', IN, {}),
    ('Рация шипит, и спокойный', 'radio', STILL, {}),
    ('Сотрудников в здании нет', 'reception', Z(615, 480, 1.9), {}),
    ('Читайте правила', 'radio', ((960, 540, 1.1), (960, 540, 1.3)), {}),
    # 1
    ('Правило номер один', 'card_1', CARD, {}),
    ('Сектор А. Длинный коридор', 'copier_room', IN, {}),
    ('Сначала пустые', 'printouts', STILL, {'flags': {'step': 2.6}}),
    ('Ты тянешься к листу', 'reach', Z(900, 640, 1.4), {}),
    ('Ты отдёргиваешь руку', 'reach', Z(900, 640, 1.3), {'flags': {'pull': 1}}),
    ('Но успеваешь увидеть', 'printouts', ((960, 500, 1.0), (1040, 420, 1.4)), {'flags': {'s0': 4}}),
    ('Если копир напечатал твоё имя', 'bust_scared', BUST, {}),
    # 2
    ('Правило номер два', 'card_2', CARD, {}),
    ('Сектор Е. Огромный открытый офис', 'openspace', ((960, 540, 1.0), (1150, 560, 1.4)), {}),
    ('Он поднимает голову', 'colleague_close', ((960, 560, 1.0), (960, 400, 1.3)), {}),
    ('Ты помнишь правило', 'bust_open', BUST, {}),
    ('Он медленно кивает и пододвигает', 'chair', IN, {}),
    ('Ты не садишься', 'bust_open', ((960, 450, 1.25), (960, 480, 1.1)), {}),
    ('Ты оборачиваешься всего на секунду', 'monitor', ((960, 540, 1.0), (760, 500, 1.4)), {}),
    # 3
    ('Правило номер три', 'card_3', CARD, {}),
    ('Сектор Аш, комната двадцать два', 'door22', ((900, 600, 1.0), (960, 400, 1.6)), {}),
    ('Но это маска', 'mask_close', ((960, 420, 1.6), (960, 440, 1.8)), {}),
    ('Это Субъект ноль', 'door22', Z(960, 420, 1.7), {}),
    ('Он ведёт тебя по коридору', 'corridor', IN, {}),
    ('За ней не офис', 'house', OUTM, {}),
    ('В дверь стучат', 'house', IN, {'flags': {'enter': 1}}),
    ('Они вносят торт', 'cake_party', ((960, 400, 1.3), (960, 540, 1.0)), {}),
    ('Тебе дают тарелку', 'bust_party', BUST, {}),
    ('И не уходи сразу', 'photos', ((600, 400, 1.6), (1400, 400, 1.6)), {}),
    ('А потом гаснет свет', 'candles', IN, {'flags': {}}),
    ('Не смотри ему в лицо. Смотри на свечи', 'smoke', STILL, {}),
    ('В темноте, краем глаза', 'mask_close', ((960, 560, 1.0), (960, 480, 1.25)), {'flags': {'lift': 1, 'shake': 0.5}}),
    ('Те же чёрные точки глаз', 'mask_close', ((960, 430, 1.5), (960, 440, 1.7)), {'flags': {'held': 1}}),
    ('Но вместо улыбки-дуги', 'mask_close', ((960, 520, 1.9), (960, 520, 2.3)), {'flags': {'held': 1, 'shake': 0.4}}),
    ('Ты смотришь на дым от свечей. Раз', 'smoke', STILL, {'flags': {'count': 1, 'step': 0.7}}),
    ('Щелчок. Маска снова', 'mask_close', ((960, 480, 1.2), (960, 540, 1.0)), {'flags': {'lift': 1, 'drop': 1}}),
    ('Ты выходишь. И замечаешь', 'new_photo', ((960, 540, 1.0), (1150, 440, 1.5)), {}),
    # 4
    ('Правило номер четыре', 'card_4', CARD, {}),
    ('Сектор Ка. Лифт приезжает', 'elevator', IN, {}),
    ('Двери открываются. Внутри стоит охранник', 'elevator', Z(960, 520, 1.3), {'flags': {'open': 1}}),
    ('Ты почти делаешь шаг', 'bust_lift', BUST, {}),
    ('Только лестница', 'stairs', IN, {}),
    # 5
    ('Правило номер пять', 'card_5', CARD, {}),
    ('Сектор Пэ. Офисная кухня', 'kitchen', IN, {}),
    ('При каждой вспышке', 'kitchen', ((900, 600, 1.1), (900, 600, 1.2)), {'flags': {'flick': 1}}),
    ('Тень видит только движение', 'bust_dark', BUST, {}),
    ('Вспышка — два метра', 'kitchen', ((800, 580, 1.3), (760, 560, 1.5)), {'flags': {'flick': 1, 'shake': 0.6}}),
    ('Десять. Свет загорается ровно', 'kitchen', OUTM, {}),
    ('Только на полу у твоих ботинок', 'footprints', IN, {}),
    # 6
    ('Правило номер шесть', 'card_6', CARD, {}),
    ('Сектор Тэ. В конце коридора', 'cleaner', IN, {}),
    ('«Новенький? — улыбается она', 'cleaner', Z(1100, 450, 1.7), {}),
    ('Ты идёшь рядом. И вдруг', 'bust_cleaner_hero', BUST, {'flags': {'shake': 0.6}}),
    ('Без вопросов. Ты ныряешь', 'hide', STILL, {}),
    ('Это все те сотрудники', 'hide', ((960, 700, 1.4), (1100, 700, 1.5)), {}),
    ('Когда шаги стихают', 'cleaner', Z(1100, 450, 1.6), {}),
    # 7
    ('Правило номер семь', 'card_7', CARD, {}),
    ('Сектор Дабл-ю. На каждом столе', 'phones', IN, {}),
    ('Не бери трубку. Никогда', 'bust_phones', BUST, {}),
    ('Один телефон сам снимает', 'phone_close', IN, {'flags': {'lift': 1}}),
    ('Рация тут же отвечает', 'radio', STILL, {}),
    # 8
    ('Правило номер восемь', 'card_8', CARD, {}),
    ('Сектор Зет пятьдесят. Последняя дверь', 'director_door', IN, {}),
    ('Внутри пустой кабинет', 'director', IN, {}),
    ('А рядом с конвертом лежит белая маска', 'director', Z(1170, 760, 2.2), {}),
    ('Забери конверт. И уходи', 'bust_final', BUST, {}),
    ('За спиной скрипит кресло', 'director', ((960, 470, 1.6), (960, 500, 1.3)), {'flags': {'turn': 1, 'shake': 0.4}}),
    ('Ты не оглядываешься. Ты спускаешься', 'descend', IN, {}),
    ('Двери выпускают тебя на улицу', 'dawn', OUTM, {}),
    ('Ты стоишь у той самой доски', 'adnew', ((960, 540, 1.0), (960, 560, 1.15)), {}),
    ('«Требуется обходчик офиса. Оплата: шестьсот', 'adnew', ((960, 600, 1.5), (960, 640, 1.7)), {}),
    ('Ты суёшь руку в карман', 'pocket', IN, {}),
    ('Ты прошёл от сектора', 'quote', STILL, {}),
    ('Это был AI protocol', 'outro', STILL, {}),
]
POI = {
    'copier_room': [(960, 600, 1.6), (420, 600, 1.7), (1600, 500, 1.6)],
    'openspace': [(1150, 560, 1.6), (600, 700, 1.4), (1500, 760, 1.4)],
    'house': [(960, 600, 1.4), (420, 700, 1.5), (1500, 700, 1.5)],
    'cake_party': [(960, 300, 1.6), (1250, 600, 1.7), (500, 640, 1.5)],
    'photos': [(770, 310, 2.0), (1650, 330, 2.0), (1050, 770, 2.0)],
    'elevator': [(960, 520, 1.5), (960, 160, 2.2), (330, 600, 1.6)],
    'kitchen': [(560, 600, 1.6), (1450, 500, 1.6)],
    'cleaner': [(1100, 500, 1.6), (500, 600, 1.6)],
    'phones': [(960, 760, 1.6), (500, 700, 1.6), (1400, 700, 1.6)],
    'director': [(960, 450, 1.5), (790, 730, 2.0), (1170, 760, 2.0)],
    'descend': [(400, 500, 1.6), (1450, 600, 1.5)],
    'reception': [(615, 480, 2.0), (1145, 520, 2.0), (1380, 520, 2.0)],
    'stairs': [(300, 500, 1.6)],
    'corridor': [(960, 560, 1.8)],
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
        splittable = not img.startswith('card_') and img not in ('quote', 'outro', 'title', 'smoke', 'mask_close', 'monitor', 'radio',
                                                                  'printouts', 'phone_close', 'adnew', 'pocket', 'hide')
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
    bed(0, E, sfx.drone, 0.09, fi=0.5, fo=3)
    bed('Правила ночного обходчика', E, sfx.music, 0.07, fi=2, fo=4)
    bed('Это был AI protocol', E, sfx.music, 0.12, fi=0.3, fo=3)
    # холодное начало
    bed(0, 'Свет гаснет', sfx.fire, 0.05, fi=0.2)
    hit('Свет гаснет', sfx.boom, 0.45)
    hit('Ты слышишь тихий щелчок', sfx.tap, 0.5, n=1)
    bed('Десятки гостей вокруг шепчут', 'Ты смотришь на дым от свечей. И считаешь', sfx.murmur, 0.18, voices=12, fi=0.2)
    bed('Ты смотришь на дым от свечей. И считаешь', 'А ведь всего шесть часов назад', sfx.heartbeat, 0.35, fi=0.1)
    hit('Правила ночного обходчика', sfx.whoosh, 0.3)
    hit(T('Правила ночного обходчика') + 0.5, sfx.boom, 0.5)
    # вступление
    bed('«Требуется обходчик офиса', 'Без одной минуты полночь', sfx.wind, 0.08)
    bed('Без одной минуты полночь', 'Правило номер один', sfx.hum, 0.07)
    hit('Рация шипит, и спокойный', sfx.crackle, 0.3, sec=0.6)
    bed('Рация шипит, и спокойный', 'Правило номер один', sfx.static, 0.05, fi=0.1)
    # 1 копир
    bed('Сектор А. Длинный коридор', 'Если копир напечатал твоё имя', sfx.engine, 0.06)
    hit('Ты тянешься к листу', sfx.crackle, 0.4, sec=0.5)
    # 2 коллега
    bed('Сектор Е. Огромный открытый офис', 'Правило номер три', sfx.ticks, 0.10, period=0.13)
    # 3 день рождения
    bed('Он ведёт тебя по коридору', 'За ней не офис', sfx.hum, 0.08)
    hit('В дверь стучат', sfx.rattle, 0.4)
    bed('В дверь стучат', 'А потом гаснет свет', sfx.murmur, 0.07, voices=8)
    hit('А потом гаснет свет', sfx.boom, 0.4)
    bed('А потом гаснет свет', 'Щелчок. Маска снова', sfx.heartbeat, 0.35, fi=0.2)
    hit('В темноте, краем глаза', sfx.boom, 0.5)
    hit('В темноте, краем глаза', sfx.glitch, 0.25)
    hit('Щелчок. Маска снова', sfx.tap, 0.5, n=1)
    hit('Ты выходишь. И замечаешь', sfx.boom, 0.3)
    # 4 лифт
    hit('Сектор Ка. Лифт приезжает', sfx.tap, 0.35, n=1)
    hit('Двери открываются. Внутри стоит охранник', sfx.whoosh, 0.25)
    bed('Двери открываются. Внутри стоит охранник', 'Только лестница', sfx.hum, 0.10)
    hit('Ты почти делаешь шаг', sfx.crackle, 0.3, sec=0.6)
    bed('Только лестница', 'Правило номер пять', sfx.footsteps, 0.12, rate=1.6)
    # 5 тень
    bed('Сектор Пэ. Офисная кухня', 'При каждой вспышке', sfx.water, 0.06)
    bed('При каждой вспышке', 'Десять. Свет загорается ровно', sfx.buzz, 0.12, fi=0.05)
    bed('Тень видит только движение', 'Десять. Свет загорается ровно', sfx.heartbeat, 0.3, fi=0.2)
    # 6 уборщица
    bed('Сектор Тэ. В конце коридора', 'Без вопросов. Ты ныряешь', sfx.engine, 0.04)
    bed('Без вопросов. Ты ныряешь', 'Когда шаги стихают', sfx.footsteps, 0.35, people=20, rate=1.8, fi=0.2)
    # 7 телефоны
    bed('Сектор Дабл-ю. На каждом столе', 'Рация тут же отвечает', sfx.alarm, 0.05, f1=1300, f2=1700, rate=12)
    hit('Рация тут же отвечает', sfx.crackle, 0.3, sec=0.6)
    # 8 директор
    bed('Внутри пустой кабинет', 'Ты не оглядываешься. Ты спускаешься', sfx.hum, 0.06)
    hit('За спиной скрипит кресло', sfx.crash, 0.2)
    bed('За спиной скрипит кресло', 'Ты не оглядываешься. Ты спускаешься', sfx.heartbeat, 0.35, fi=0.2)
    bed('Ты не оглядываешься. Ты спускаешься', 'Двери выпускают тебя на улицу', sfx.footsteps, 0.12, rate=2.0)
    bed('Двери выпускают тебя на улицу', 'Ты суёшь руку в карман', sfx.wind, 0.08)
    hit('Ты суёшь руку в карман', sfx.boom, 0.4)
    hit('Ты прошёл от сектора', sfx.boom, 0.35)
    hit('Это был AI protocol', sfx.glitch, 0.35)
    for k in ('один', 'два', 'три', 'четыре', 'пять', 'шесть', 'семь', 'восемь'):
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
