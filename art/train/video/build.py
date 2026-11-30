"""Сборка ролика «Правила ночного поезда».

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
import tscenes as S  # noqa: E402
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
    'bust_hero': ('compartment', 'hero', dict(mouth='line', brows='worried', look=(14, 0))),
    'bust_smile': ('compartment', 'hero', dict(mouth='smile', brows='up', look=(14, 0))),
    'bust_quiet': ('compartment', 'hero', dict(mouth='line', brows='worried', arms=(8, (0, -495)), look=(-12, 0))),
    'bust_scared': ('corridor', 'hero', dict(mouth='o', brows='worried', look=(-14, 0))),
}
WHO = {'hero': S.me}
BG_KEYS = ['compartment', 'corridor', 'mirror', 'doorway', 'knocking', 'sleepers', 'tambour', 'under_berth', 'clown_peek']
RULES = {
    1: ['НЕ СМОТРИ В ОКНО', 'НА СТАНЦИЯХ'], 2: ['НЕ САДИСЬ', 'НА МЕСТО 13'], 3: ['ПРОВЕРЯЙ', 'ОТРАЖЕНИЕ'],
    4: ['НЕ СМОТРИ В ЗЕРКАЛО', 'ДОЛЬШЕ ТРЁХ СЕКУНД'], 5: ['БИЛЕТ ПОКАЖИ,', 'НО НЕ ОТДАВАЙ'], 6: ['КОГДА ГАСНЕТ СВЕТ,', 'МОЛЧИ'],
    7: ['ЕСЛИ КЛОУН ПРОВЕРЯЕТ КУПЕ,', 'СПРЯЧЬСЯ'], 8: ['НЕ ЗАСЫПАЙ', 'ПОСЛЕ ТРЁХ НОЧИ'], 9: ['НЕ ОТКРЫВАЙ', 'НАБЛЮДАТЕЛЯМ'],
    10: ['ВЫХОДИ НА СВОЕЙ СТАНЦИИ', 'И НЕ ОГЛЯДЫВАЙСЯ'],
}
CARD_BG = {1: 'compartment', 2: 'corridor', 3: 'compartment', 4: 'mirror', 5: 'doorway', 6: 'corridor', 7: 'clown_peek', 8: 'sleepers',
           9: 'knocking', 10: 'tambour'}
TIMES = {0: '00:00', 1: '00:25', 2: '00:50', 3: '01:15', 4: '01:30', 5: '02:05', 6: '02:20', 7: '02:40', 8: '03:00', 9: '04:30', 10: '06:15'}
PLACE = {'compartment': 'ВАГОН 7 · КУПЕ 2', 'corridor': 'ВАГОН 7 · КОРИДОР', 'mirror': 'ВАГОН 7 · ТУАЛЕТ', 'doorway': 'ВАГОН 7 · КУПЕ 2',
         'knocking': 'ВАГОН 7 · КУПЕ 2', 'sleepers': 'ВАГОН 8', 'tambour': 'ВАГОН 7 · ТАМБУР', 'platform': 'ТВОЯ СТАНЦИЯ',
         'station_sign': 'ТВОЯ СТАНЦИЯ', 'under_berth': 'ПОД ПОЛКОЙ', 'clown_peek': 'ВАГОН 7 · КУПЕ 2', 'sleepy': 'ВАГОН 7 · КУПЕ 2',
         'reflection': 'ВАГОН 7 · КУПЕ 2', 'mimic_close': 'ВАГОН 7 · КУПЕ 2', 'dark_door': 'ВАГОН 7 · КУПЕ 2'}
NO_HUD = {'phone', 'ticket', 'rules', 'title', 'quote', 'outro'}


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
    g = [gen.hud(TIMES[sec], PLACE.get(key, 'ВАГОН 7'))]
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
        body = gen.s13_outro()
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


WIN = ((960, 365, 1.8), (960, 365, 2.05))
SIS = ((1560, 560, 1.7), (1560, 520, 1.9))
SHOTS = [
    (0, 'compartment', IN, {'flags': {'mouth': 'smile', 'brows': None}}),
    ('Ты возвращаешься домой после долгой поездки', 'phone', STILL, {'flags': {'mode': 'mom'}}),
    ('Ты смеёшься', 'compartment', Z(360, 560, 1.7), {'flags': {'mouth': 'smile', 'brows': None}}),
    ('Ты ложишься на нижнюю полку', 'compartment', ((700, 600, 1.5), (500, 700, 1.7)), {'flags': {'pose': 'lie'}}),
    ('А когда открываешь, за окном', 'compartment', WIN, {'flags': {'pose': 'lie', 'sleep': False, 'view': 'station', 'stage': 0}}),
    ('Правила ночного поезда', 'title', STILL, {}),
    ('В вагоне тихо. Слишком тихо', 'compartment', Z(700, 560, 1.3), {'flags': {'brows': 'worried'}}),
    ('Часы на телефоне показывают', 'phone', STILL, {'flags': {'mode': 'clock'}}),
    ('Ты выглядываешь в коридор. Длинный', 'corridor', IN, {'flags': {'open4': False}}),
    ('Дверь твоего купе отъезжает', 'doorway', IN, {'flags': {'who': 'real', 'slide': 1}, 'talk': ('real',)}),
    ('Ты берёшь билет', 'compartment', Z(1010, 620, 2.0), {}),
    ('На нём написано: «Отправление', 'ticket', STILL, {}),
    ('Ты разворачиваешь листок', 'rules', STILL, {}),
    ('Проводник смотрит на тебя и говорит', 'doorway', Z(960, 380, 1.6), {'flags': {'who': 'real'}, 'talk': ('real',)}),
    ('Ты хочешь спросить', 'doorway', OUTM, {'flags': {'who': 'none'}}),
    # 1
    ('Правило номер один', 'card_1', CARD, {}),
    ('Поезд замедляется. Скрип тормозов', 'compartment', IN, {'flags': {'view': 'station', 'stage': 0, 'shake': 0.3}}),
    ('За окном платформа, а на ней стоят люди', 'compartment', WIN, {'flags': {'view': 'station', 'stage': 0}}),
    ('Это наблюдатели.', 'compartment', ((960, 400, 2.2), (960, 420, 2.5)), {'flags': {'view': 'station', 'stage': 1}}),
    ('Правило простое: пока поезд стоит', 'compartment', IN, {'flags': {'view': 'station', 'shade': 1.0}}),
    ('Но на второй станции', 'compartment', WIN, {'flags': {'view': 'station', 'stage': 1, 'shade': 0.8}}),
    ('Наблюдатели стоят ближе', 'compartment', WIN, {'flags': {'view': 'station', 'stage': 2}}),
    ('На третьей станции ты снова смотришь', 'compartment', ((960, 365, 2.0), (960, 365, 2.4)), {'flags': {'view': 'station', 'stage': 3, 'wave': 1}}),
    ('Ты резко опускаешь шторку', 'compartment', OUTM, {'flags': {'view': 'station', 'shade': 1.0, 'shake': 0.4}}),
    # 2
    ('Правило номер два', 'card_2', CARD, {}),
    ('Тебе нужно размять ноги', 'corridor', IN, {}),
    ('Внутри, на месте тринадцать', 'corridor', ((1300, 500, 1.6), (1380, 520, 2.0)), {'flags': {'p13': 4}}),
    ('Ты тихо возвращаешься к себе', 'bust_hero', BUST, {}),
    ('Сначала он в четвёртом купе', 'corridor', IN, {'flags': {'p13': 4}}),
    ('Потом в третьем', 'corridor', IN, {'flags': {'p13': 3}}),
    ('Потом во втором', 'corridor', IN, {'flags': {'p13': 2}}),
    ('Правило не про то, чтобы прогнать', 'bust_hero', ((960, 450, 1.25), (960, 480, 1.1)), {}),
    ('Когда ты в очередной раз выглядываешь', 'corridor', ((1300, 600, 1.2), (1400, 640, 1.4)), {'flags': {'p13': 0, 'shake': 0.7}}),
    ('А когда открываешь глаза, он снова там', 'corridor', ((1300, 500, 1.5), (1380, 520, 1.9)), {'flags': {'p13': 4}}),
    # 3
    ('Правило номер три', 'card_3', CARD, {}),
    ('Дверь купе отъезжает, и заходит девушка', 'compartment', IN, {'flags': {'sister': 1}}),
    ('«Наконец-то я тебя нашла!', 'compartment', SIS, {'flags': {'sister': 1}, 'talk': ('sister',)}),
    ('Ты так рад её видеть', 'bust_smile', BUST, {}),
    ('Но ты вспоминаешь третье правило', 'compartment', Z(360, 560, 1.7), {'flags': {'sister': 1}}),
    ('Ты поворачиваешь голову. В стекле', 'reflection', IN, {}),
    ('Это мимик. Он копирует', 'compartment', SIS, {'flags': {'sister': 1}}),
    ('«Сестра» всё ещё улыбается', 'mimic_close', ((960, 600, 1.0), (960, 560, 1.15)), {'flags': {'reveal': 1}}),
    ('Не иди с ним', 'reflection', ((1480, 520, 1.6), (1480, 520, 1.8)), {}),
    ('Минута. Две', 'compartment', OUTM, {}),
    # 4
    ('Правило номер четыре', 'card_4', CARD, {}),
    ('Тебе нужно умыться', 'mirror', IN, {'flags': {'tap': 1}}),
    ('Раз. Два. Три.', 'mirror', Z(960, 420, 1.3), {'flags': {'count': 1}}),
    ('Ты отводишь взгляд', 'mirror', ((960, 400, 1.6), (960, 400, 1.9)), {'flags': {'lag': 1}}),
    ('Мимик учится', 'reflection', IN, {}),
    ('Ты выходишь из туалета', 'mirror', OUTM, {'flags': {'tap': 1}}),
    # 5
    ('Правило номер пять', 'card_5', CARD, {}),
    ('Ночью проводник стучит', 'doorway', IN, {'flags': {'who': 'real', 'slide': 1}, 'talk': ('real',)}),
    ('Через час стук повторяется', 'doorway', IN, {'flags': {'who': 'fake', 'slide': 1}}),
    ('«Ваш билет. Отдайте его мне', 'doorway', ((960, 380, 1.6), (960, 380, 1.9)), {'flags': {'who': 'fake'}}),
    ('Настоящий проводник только смотрит', 'ticket', STILL, {}),
    ('Без билета ты не пассажир', 'sleepers', IN, {}),
    ('Ты прячешь билет во внутренний', 'doorway', ((960, 380, 1.8), (960, 380, 2.2)), {'flags': {'who': 'fake', 'smile': 1}}),
    # 6
    ('Правило номер шесть', 'card_6', CARD, {}),
    ('Поезд въезжает в тоннель', 'compartment', IN, {'flags': {'flicker': 1}}),
    ('По коридору кто-то идёт', 'corridor', IN, {'flags': {'seeker': 1}}),
    ('Шаги останавливаются у твоей двери', 'dark_door', IN, {}),
    ('«Солнышко, это я', 'dark_door', ((960, 600, 1.1), (960, 600, 1.3)), {'flags': {'whisper': 1}}),
    ('Не открывай. Не отвечай. Не двигайся', 'bust_quiet', BUST, {'flags': {}}),
    ('Свет загорается. Шаги стихли', 'dark_door', ((960, 400, 1.2), (960, 380, 1.6)), {'flags': {'prints': 1}}),
    # 7
    ('Правило номер семь', 'card_7', CARD, {}),
    ('Где-то в начале вагона звучит гудок', 'corridor', IN, {'flags': {'open4': False}}),
    ('Это клоун. Белое лицо', 'clown_peek', IN, {}),
    ('Лезь под нижнюю полку', 'under_berth', STILL, {}),
    ('Твоя дверь отъезжает. Гудок', 'doorway', IN, {'flags': {'who': 'clown', 'slide': 1}}),
    ('Огромные красные ботинки', 'under_berth', ((900, 700, 1.2), (900, 700, 1.4)), {}),
    ('«Никого», — грустно', 'doorway', OUTM, {'flags': {'who': 'clown'}}),
    ('Кто-то там всё-таки засмеялся', 'bust_scared', BUST, {}),
    # 8
    ('Правило номер восемь', 'card_8', CARD, {}),
    ('Три часа ночи. Глаза', 'sleepy', IN, {}),
    ('Нельзя. Если уснёшь', 'sleepers', IN, {}),
    ('Ты щиплешь себя за руку', 'compartment', IN, {'flags': {'brows': 'worried'}}),
    ('Ты выглядываешь в коридор. В конце вагона', 'sleepers', ((960, 500, 1.3), (960, 520, 1.6)), {}),
    # 9
    ('Правило номер девять', 'card_9', CARD, {}),
    ('Пятая станция. Шторка опущена', 'compartment', IN, {'flags': {'view': 'station', 'shade': 1.0}}),
    ('И вдруг в окно твоего купе стучат', 'knocking', IN, {}),
    ('Голос за стеклом говорит', 'knocking', WIN, {'flags': {'voice': 1}}),
    ('Не открывай. Ни окно', 'bust_hero', BUST, {}),
    ('Стук становится громче', 'knocking', ((960, 400, 1.4), (960, 420, 1.7)), {'flags': {'shake': 0.8}}),
    ('А потом поезд трогается. И стук', 'compartment', OUTM, {'flags': {'shade': 1.0}}),
    # 10
    ('Правило номер десять', 'card_10', CARD, {}),
    ('Рассвет. Небо за окном светлеет', 'compartment', IN, {'flags': {'view': 'dawn', 'mouth': 'smile', 'brows': None}}),
    ('Поезд замедляется, и ты видишь табличку', 'station_sign', IN, {}),
    ('Ты берёшь куртку и выходишь', 'tambour', IN, {'talk': ('real',)}),
    ('Ты выходишь на платформу. Утро', 'platform', IN, {}),
    ('Ты не оглядываешься. Почти', 'platform', ((900, 420, 2.0), (900, 420, 2.4)), {'flags': {'double': 1}}),
    ('Ты стоишь на платформе. Поезд уходит', 'platform', OUTM, {'flags': {'double': 1, 'leave': 1}}),
    ('А потом звонит телефон', 'phone', STILL, {'flags': {'mode': 'mom'}}),
    ('Сидишь у себя в комнате', 'platform', Z(1500, 600, 1.8), {}),
    ('Ты смотришь на свой телефон. Номер', 'phone', STILL, {'flags': {'mode': 'number'}}),
    ('И ты вспоминаешь зеркало', 'mirror', ((960, 400, 1.6), (960, 400, 2.0)), {'flags': {'lag': 1}}),
    ('Мимик не может выйти', 'quote', STILL, {}),
    ('Это был AI protocol', 'outro', STILL, {}),
]
POI = {
    'compartment': [(960, 365, 1.6), (360, 560, 1.7), (1010, 600, 2.2), (505, 230, 2.0)],
    'corridor': [(960, 500, 1.4), (1300, 520, 1.6), (500, 500, 1.5)],
    'doorway': [(960, 380, 1.6), (960, 700, 1.3)],
    'reflection': [(560, 600, 1.6), (1480, 520, 1.6)],
    'mirror': [(960, 400, 1.6), (960, 800, 1.6)],
    'knocking': [(960, 365, 1.7), (360, 560, 1.7)],
    'sleepers': [(800, 500, 1.6), (1200, 500, 1.6)],
    'platform': [(900, 420, 2.0), (1500, 600, 1.6)],
    'tambour': [(960, 500, 1.5), (1480, 500, 1.6), (420, 500, 1.6)],
    'sleepy': [(1620, 190, 2.0), (960, 500, 1.4)],
    'dark_door': [(960, 400, 1.4)],
    'under_berth': [(300, 600, 1.6), (900, 700, 1.4)],
    'clown_peek': [(1620, 500, 1.6)],
    'station_sign': [(960, 380, 1.5)],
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
        splittable = not img.startswith('card_') and img not in ('quote', 'outro', 'title', 'phone', 'ticket', 'rules', 'mimic_close')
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
    bed(0, E, sfx.rails, 0.16, fi=1.5, fo=3)
    bed(0, E, sfx.drone, 0.06, fi=2, fo=3)
    bed('Правила ночного поезда', E, sfx.music, 0.06, fi=2, fo=4)
    bed('Это был AI protocol', E, sfx.music, 0.12, fi=0.3, fo=3)
    hit('Ты возвращаешься домой после долгой поездки', sfx.vibrate, 0.3)
    hit('А когда открываешь, за окном', sfx.boom, 0.3)
    hit('Правила ночного поезда', sfx.whoosh, 0.3)
    hit(T('Правила ночного поезда') + 0.5, sfx.boom, 0.45)
    bed('В вагоне тихо. Слишком тихо', 'Дверь твоего купе отъезжает', sfx.ticks, 0.06)
    hit('Дверь твоего купе отъезжает', sfx.whoosh, 0.2, sec=0.5)
    # 1 станции
    for ph in ('Поезд замедляется. Скрип тормозов', 'Но на второй станции', 'Пятая станция. Шторка опущена', 'Поезд замедляется, и ты видишь табличку'):
        hit(ph, sfx.crash, 0.12)
    bed('За окном платформа, а на ней стоят люди', 'Правило простое: пока поезд стоит', sfx.wind, 0.08)
    bed('На третьей станции ты снова смотришь', 'Ты резко опускаешь шторку', sfx.heartbeat, 0.3, fi=0.2)
    # 2 место 13
    hit('Когда ты в очередной раз выглядываешь', sfx.boom, 0.4)
    bed('Когда ты в очередной раз выглядываешь', 'А когда открываешь глаза, он снова там', sfx.heartbeat, 0.35, fi=0.2)
    # 3 мимик
    hit('Дверь купе отъезжает, и заходит девушка', sfx.whoosh, 0.2, sec=0.5)
    hit('Ты поворачиваешь голову. В стекле', sfx.boom, 0.3)
    bed('«Сестра» всё ещё улыбается', 'Минута. Две', sfx.drone, 0.12, fi=0.5)
    # 4 зеркало
    bed('Тебе нужно умыться', 'Раз. Два. Три.', sfx.water, 0.08)
    hit('Ты отводишь взгляд', sfx.glitch, 0.2)
    bed('Ты выходишь из туалета', 'Правило номер пять', sfx.water, 0.06, fi=0.3)
    # 5 проводник
    hit('Ночью проводник стучит', sfx.knock, 0.4)
    hit('Через час стук повторяется', sfx.knock, 0.4)
    hit('Ты прячешь билет во внутренний', sfx.boom, 0.3)
    # 6 темнота
    hit('Поезд въезжает в тоннель', sfx.boom, 0.35)
    bed('Поезд въезжает в тоннель', 'Свет загорается. Шаги стихли', sfx.tunnel, 0.18)
    bed('По коридору кто-то идёт', 'Шаги останавливаются у твоей двери', sfx.footsteps, 0.14, rate=1.1)
    bed('Шаги останавливаются у твоей двери', 'Свет загорается. Шаги стихли', sfx.heartbeat, 0.35, fi=0.2)
    hit('Свет загорается. Шаги стихли', sfx.boom, 0.3)
    # 7 клоун
    for ph in ('Где-то в начале вагона звучит гудок', 'Твоя дверь отъезжает. Гудок', '«Никого», — грустно', 'Кто-то там всё-таки засмеялся'):
        hit(ph, sfx.horn, 0.3)
    bed('Лезь под нижнюю полку', '«Никого», — грустно', sfx.heartbeat, 0.3, fi=0.2)
    # 8 сон
    bed('Три часа ночи. Глаза', 'Нельзя. Если уснёшь', sfx.ticks, 0.10)
    hit('Нельзя. Если уснёшь', sfx.boom, 0.3)
    # 9 стук наблюдателей
    hit('И вдруг в окно твоего купе стучат', sfx.knock, 0.5)
    bed('Голос за стеклом говорит', 'Не открывай. Ни окно', sfx.wind, 0.10)
    bed('Стук становится громче', 'А потом поезд трогается. И стук', sfx.murmur, 0.06, voices=6)
    for k in range(8):
        hit(T('Стук становится громче') + k * 1.1, sfx.knock, 0.3 + 0.03 * k, n=2, period=0.2)
    # 10 финал
    hit('Ты выходишь на платформу. Утро', sfx.whoosh, 0.2)
    bed('Ты выходишь на платформу. Утро', 'А потом звонит телефон', sfx.wind, 0.08)
    hit('Ты не оглядываешься. Почти', sfx.boom, 0.35)
    bed('А потом звонит телефон', 'Ты смотришь на свой телефон. Номер', sfx.alarm, 0.05, f1=880, f2=1100, rate=4)
    hit('И ты вспоминаешь зеркало', sfx.glitch, 0.3)
    hit('Мимик не может выйти', sfx.boom, 0.4)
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
