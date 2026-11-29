"""Сборка видео «10 правил, если все ослепли, а ты нет».

  python3 art/blind/video/shots.py && node art/blind/video/render2x.js   # кадры 4K
  python3 art/blind/video/build.py                                       # звук + монтаж -> out/video.mp4

Тайминг: время каждой фразы оценивается по доле символов внутри части озвучки
и прилипает к ближайшей паузе (silencedetect), чтобы склейки шли на паузах.
"""
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sfx  # noqa: E402

FPS = 25
TAIL = 3.0
VOICE = [os.path.join(HERE, 'voice', f'part{i}.mp3') for i in range(1, 5)]
PNG = os.path.join(HERE, 'png4k')
OUT = os.path.join(HERE, 'out')
SEG = os.path.join(OUT, 'seg')
ANIM = os.path.join(OUT, 'anim')
TEXT = open(os.path.join(os.path.dirname(HERE), 'voiceover.txt'), encoding='utf-8').read()


def run(cmd):
    return subprocess.run(cmd, shell=True, check=True, capture_output=True, text=True)


def duration(f):
    return float(run(f'ffprobe -v error -show_entries format=duration -of csv=p=0 "{f}"').stdout)


def silences(f):
    err = subprocess.run(f'ffmpeg -hide_banner -i "{f}" -af silencedetect=noise=-38dB:d=0.35 -f null -',
                         shell=True, capture_output=True, text=True).stderr
    return [float(m) for m in re.findall(r'silence_end: ([0-9.]+)', err)]


# ---------------------------------------------------------------- timing
DUR = [duration(f) for f in VOICE]
OFF = [sum(DUR[:i]) for i in range(4)]
SIL = [silences(f) for f in VOICE]
_starts = [0, TEXT.index('Правило номер три'), TEXT.index('Правило номер шесть'), TEXT.index('Правило номер девять'),
           len(TEXT)]
PARTS = [TEXT[_starts[i]:_starts[i + 1]] for i in range(4)]
VOICE_LEN = sum(DUR)
TOTAL = VOICE_LEN + TAIL


def norm(s):
    return re.sub(r'\s+', ' ', s)


def T(phrase, snap=3.0, lead=0.15):
    """Глобальное время начала фразы (сек)."""
    for k, p in enumerate(PARTS):
        if phrase in p:
            i = p.index(phrase)
            if i == 0:
                return OFF[k] + max(0.0, (SIL[k][0] if SIL[k] and SIL[k][0] < 1.5 else 0) - lead)
            est = len(norm(p[:i])) / len(norm(p)) * DUR[k]
            cand = [s for s in SIL[k] if abs(s - est) <= snap]
            t = min(cand, key=lambda s: abs(s - est)) if cand else est
            return OFF[k] + max(0.0, t - lead)
    raise KeyError(phrase)


# ---------------------------------------------------------------- shots
IN = ((960, 540, 1.0), (960, 540, 1.08))
OUTM = ((960, 540, 1.08), (960, 540, 1.0))
BUST = ((960, 520, 1.0), (960, 470, 1.12))


def Z(cx, cy, z, cx2=None, cy2=None, z2=None):
    return ((cx, cy, z), (cx2 if cx2 is not None else cx, cy2 if cy2 is not None else cy, z2 if z2 is not None else z * 1.08))


CARD = ((960, 540, 1.0), (960, 540, 1.05))

SHOTS = [
    # ---- интро
    (0, 'anim_title', None),
    ('Той ночью небо', 'anim_flash', None),
    ('Миллионы людей', 'facade_green', ((960, 500, 1.0), (960, 560, 1.12))),
    ('А ты спал', 'scene_bed', ((900, 540, 1.0), (700, 640, 1.25))),
    ('Ты всегда спишь в маске', 'sleep_close', ((960, 540, 1.0), (960, 520, 1.15))),
    ('И этой ночью эта дурацкая', 'sleep_close', ((960, 520, 1.25), (960, 500, 1.45))),
    ('Утром ты просыпаешься', 'wake', ((960, 560, 1.15), (960, 500, 1.0))),
    ('Город молчит', 'courtyard', ((800, 600, 1.15), (1100, 600, 1.15))),
    ('А потом… потом начинают', 'anim_alarms', None),
    ('В подъезде кто-то кричит', 'stair_shout', ((1000, 540, 1.05), (1150, 560, 1.15))),
    ('А свет горит', 'anim_bulb', None),
    ('Ты выходишь на улицу', 'street', ((960, 540, 1.0), (900, 600, 1.15))),
    ('На перекрёстке столкнулись', 'street', Z(450, 780, 1.8)),
    ('Люди стоят на тротуаре', 'street', ((1000, 700, 1.6), (1300, 700, 1.6))),
    ('Женщина сидит прямо', 'woman_cry', ((960, 600, 1.0), (960, 560, 1.12))),
    ('Мужчина в костюме', 'anim_suit', None),
    ('И ты понимаешь. Ослепли все', 'anim_eyes', None),
    ('В первую секунду', 'bust_street', BUST),
    ('Вот эти правила', 'anim_rules', None),
    # 1
    ('Правило номер один', 'card_1', CARD),
    ('День первый. Ты стоишь', 'bust_r1', BUST),
    ('Но тут замечаешь мужчину', 'scene_r1', ((1300, 720, 1.6), (1390, 720, 2.0))),
    ('Она пытается вырваться', 'scene_r1', ((1460, 700, 2.3), (1420, 720, 1.9))),
    ('И ты понимаешь главное', 'scene_r1', OUTM),
    ('Если ты скажешь', 'bust_r1', ((960, 470, 1.15), (960, 500, 1.0))),
    ('Ты закрываешь рот', 'scene_r1', ((1600, 700, 1.4), (1740, 700, 1.9))),
    # 2
    ('Правило номер два', 'card_2', CARD),
    ('Пока все в шоке', 'scene_r2', ((1030, 600, 1.7), (1030, 560, 1.25))),
    ('Платить некому', 'scene_r2', Z(330, 760, 2.0)),
    ('Вечером ты смотришь', 'scene_r2', IN),
    ('Кто-то кричит, что нашёл хлеб', 'scene_r2', ((760, 600, 1.5), (1300, 600, 1.5))),
    ('Ты смотришь на это и запоминаешь', 'bust_r2', BUST),
    # 3
    ('Правило номер три', 'card_3', CARD),
    ('День второй', 'scene_r3', ((560, 640, 1.6), (900, 640, 1.3))),
    ('Ты проезжаешь ровно', 'scene_r3', Z(950, 800, 1.6)),
    ('А потом из-за поворота', 'scene_r3', ((1500, 760, 1.6), (1700, 760, 2.1))),
    ('Ты бросаешь ключи', 'bust_r3', BUST),
    # 4
    ('Правило номер четыре', 'card_4', CARD),
    ('День четвёртый', 'scene_r4', IN),
    ('Он поворачивает голову', 'petr_r4', BUST),
    ('У тебя холодеет', 'scene_r4', Z(760, 580, 1.8)),
    ('И он учит тебя', 'bust_r4', BUST),
    ('С этого дня ты играешь роль', 'scene_r4', ((980, 600, 1.4), (960, 540, 1.0))),
    # 5
    ('Правило номер пять', 'card_5', CARD),
    ('День седьмой', 'scene_r5', IN),
    ('Однажды ночью ты совершаешь', 'bust_r5', BUST),
    ('Через десять минут', 'scene_r5', ((1150, 540, 1.8), (1115, 530, 2.6))),
    ('Ты замираешь', 'bust_r5', ((960, 450, 1.2), (960, 430, 1.45))),
    ('Тебя выдал запах', 'scene_r5', OUTM),
    # 6
    ('Правило номер шесть', 'card_6', CARD),
    ('День десятый', 'scene_r6', Z(380, 620, 1.8)),
    ('У больницы собираются', 'scene_r6', ((1000, 880, 1.7), (1500, 860, 1.7))),
    ('А потом кто-то кричит', 'scene_r6', ((1400, 780, 1.3), (1300, 800, 1.6))),
    ('Ты понимаешь страшную вещь', 'bust_r6', BUST),
    ('С этого дня ты обходишь', 'scene_r6', OUTM),
    # 7
    ('Правило номер семь', 'card_7', CARD),
    ('День двенадцатый', 'bust_r7b', BUST),
    ('Ты почти идёшь', 'bust_r7b', ((960, 430, 1.35), (960, 470, 1.15))),
    ('Но сначала поднимаешься', 'bust_r7', BUST),
    ('И видишь, как к стадиону', 'scene_r7', ((960, 700, 1.2), (960, 780, 1.7))),
    ('И ты замечаешь ещё одну', 'scene_r7', OUTM),
    # 8
    ('Правило номер восемь', 'card_8', CARD),
    ('Ты спускаешься в метро', 'scene_r8', ((700, 560, 1.3), (1100, 560, 1.3))),
    ('И вдруг ты видишь мальчика', 'scene_r8', Z(1080, 600, 2.0)),
    ('Ты кричишь', 'bust_r8', ((960, 470, 1.3), (960, 500, 1.05))),
    ('Мальчик замирает', 'scene_r8', IN),
    ('А у стены стоял человек', 'scene_r8', ((1600, 560, 1.7), (1640, 520, 2.3))),
    ('Вечером ты рассказываешь', 'petr_r8', BUST),
    ('И ты понимаешь. Каждая помощь', 'bust_r6', ((960, 470, 1.12), (960, 520, 1.0))),
    # 9
    ('Правило номер девять', 'card_9', CARD),
    ('День семнадцатый', 'scene_r4', ((400, 650, 1.6), (700, 600, 1.3))),
    ('Артём с третьего этажа', 'artem_r10', BUST),
    ('А ещё ты замечаешь, что он', 'scene_r4', ((300, 660, 1.9), (200, 600, 1.6))),
    ('Той ночью ты не спишь', 'scene_r9', IN),
    ('И в доме напротив', 'scene_r9', ((1100, 540, 1.3), (1250, 530, 2.6))),
    ('И тут ты вспоминаешь', 'bust_r9', BUST),
    # 10
    ('Правило номер десять', 'card_10', CARD),
    ('День восемнадцатый', 'scene_r10', IN),
    ('А потом рассказывает правду', 'artem_r10', BUST),
    ('Еду, воду, склады', 'scene_r7', IN),
    ('Тех, кто соглашается', 'artem_r10', ((960, 450, 1.3), (960, 470, 1.15))),
    ('Он не договаривает', 'scene_r10', Z(1330, 480, 1.6)),
    ('Ты смотришь мимо него', 'bust_r10', ((960, 520, 1.0), (960, 450, 1.3))),
    ('Он долго стоит рядом', 'scene_r10', OUTM),
    # финал
    ('Той же ночью ты уходишь', 'scene_final', ((960, 540, 1.15), (960, 540, 1.0))),
    ('По дороге ты думаешь', 'petr_final', BUST),
    ('На рассвете ты выводишь', 'scene_final', ((600, 820, 1.8), (1250, 740, 1.8))),
    ('Ты включаешь старый приёмник и крутишь', 'bust_final', BUST),
    ('Ты поворачиваешь на север', 'scene_final', ((1300, 700, 1.6), (960, 540, 1.0))),
    ('Потому что в мире слепых', 'quote', ((960, 520, 1.0), (960, 520, 1.1))),
    ('Это был AI protocol', 'outro', ((960, 540, 1.1), (960, 540, 1.0))),
]


def when(key):
    if isinstance(key, (int, float)):
        return float(key)
    if isinstance(key, tuple):
        return T(key[0]) + key[1]
    return T(key)


INTRO_OV = {'anim_flash': 'ov_night', 'facade_green': 'ov_night', 'scene_bed': 'ov_sleep', 'sleep_close': 'ov_sleep',
            'wake': 'ov_morning', 'courtyard': 'ov_yard', 'anim_alarms': 'ov_yard', 'stair_shout': 'ov_stair',
            'anim_bulb': 'ov_stair', 'street': 'ov_street', 'woman_cry': 'ov_street', 'anim_suit': 'ov_street',
            'bust_street': 'ov_street'}


def overlay_for():
    """Слой подписей для каждого кадра: по текущему разделу (правилу)."""
    res, sec = [], None
    for _, img, _ in SHOTS:
        if img.startswith('card_'):
            sec = 'ov_r' + img.split('_')[1]
            res.append(None)
        elif img == 'scene_final' and sec != 'ov_final':
            sec = 'ov_final'
            res.append(sec)
        elif img in ('title', 'night', 'flash', 'quote', 'outro', 'anim_title', 'anim_eyes', 'anim_rules'):
            res.append(None)
        elif sec is None:
            res.append(INTRO_OV.get(img))
        else:
            res.append(sec)
    return res


def timeline():
    tl = [(when(k), img, mv) for k, img, mv in SHOTS]
    for i in range(1, len(tl)):  # две фразы прилипли к одной паузе -> берём оценку без прилипания
        if tl[i][0] <= tl[i - 1][0] + 0.8 and isinstance(SHOTS[i][0], str):
            t = T(SHOTS[i][0], snap=0)
            tl[i] = (t if t > tl[i - 1][0] + 0.8 else tl[i - 1][0] + 1.5,) + tl[i][1:]
    for a, b in zip(tl, tl[1:]):
        assert b[0] > a[0] + 0.5, (a, b)
    out = []
    for i, (t, img, mv) in enumerate(tl):
        end = tl[i + 1][0] if i + 1 < len(tl) else TOTAL
        out.append((round(t * FPS), round(end * FPS), img, mv))
    return [o + (ov,) for o, ov in zip(out, overlay_for())]


def seg_cmd(i, f0, f1, img, mv, ov):
    n = f1 - f0
    out = os.path.join(SEG, f'{i:03d}.mp4')
    if img.startswith('anim_'):
        src = f'-framerate {FPS} -i "{os.path.join(ANIM, f"{i:03d}_{img}", "%04d.png")}"'
        if ov:
            src += f' -i "{os.path.join(PNG, ov + ".png")}"'
            fc = '[0][1]overlay=0:0,format=yuv420p'
        else:
            fc = '[0]format=yuv420p'
        return out, (f'ffmpeg -v error -y {src} -filter_complex "{fc}" -frames:v {n} '
                     f'-c:v libx264 -preset veryfast -crf 19 -r {FPS} "{out}"')
    (x0, y0, z0), (x1, y1, z1) = mv
    p = f'(on/{max(n - 1, 1)})'
    e = f'({p}*{p}*(3-2*{p}))'
    z = f'{z0}+({z1 - z0})*{e}'
    cx = f'2*({x0}+({x1 - x0})*{e})'
    cy = f'2*({y0}+({y1 - y0})*{e})'
    vf = (f"zoompan=z='{z}':x='max(0,min(iw-iw/zoom,{cx}-iw/zoom/2))':y='max(0,min(ih-ih/zoom,{cy}-ih/zoom/2))'"
          f":d={n}:s=1920x1080:fps={FPS}")
    out = os.path.join(SEG, f'{i:03d}.mp4')
    src = f'-i "{os.path.join(PNG, img + ".png")}"'
    if ov:
        src += f' -i "{os.path.join(PNG, ov + ".png")}"'
        fc = f'[0]{vf}[v];[v][1]overlay=0:0,format=yuv420p'
    else:
        fc = f'[0]{vf},format=yuv420p'
    return out, (f'ffmpeg -v error -y {src} -filter_complex "{fc}" -frames:v {n} '
                 f'-c:v libx264 -preset veryfast -crf 19 -r {FPS} "{out}"')


def render_anims(tl):
    import intro
    dirs = []
    for i, (f0, f1, img, _, _) in enumerate(tl):
        if img.startswith('anim_') and not os.path.exists(os.path.join(SEG, f'{i:03d}.mp4')):
            d = os.path.join(ANIM, f'{i:03d}_{img}')
            run(f'rm -rf "{d}"')
            intro.write_anim(img, f1 - f0, FPS, d)
            dirs.append(d)
    if dirs:
        run('node "' + os.path.join(HERE, 'render_frames.js') + '" ' + ' '.join(f'"{d}"' for d in dirs))


def build_video(tl):
    os.makedirs(SEG, exist_ok=True)
    render_anims(tl)
    jobs = [seg_cmd(i, *s) for i, s in enumerate(tl)]
    todo = [j for j in jobs if not os.path.exists(j[0])]  # готовые сегменты не пересобираем (удалите out/seg для полной пересборки)
    with ThreadPoolExecutor(3) as ex:
        list(ex.map(lambda j: run(j[1]), todo))
    with open(os.path.join(SEG, 'list.txt'), 'w') as f:
        f.writelines(f"file '{o}'\n" for o, _ in jobs)
    run(f'ffmpeg -v error -y -f concat -safe 0 -i "{SEG}/list.txt" -c copy "{OUT}/video_only.mp4"')


# ---------------------------------------------------------------- audio
def load_voice():
    raw = run_bytes(f'ffmpeg -v error ' + ' '.join(f'-i "{f}"' for f in VOICE)
                    + ' -filter_complex "[0][1][2][3]concat=n=4:v=0:a=1" -ac 1 -ar 44100 -f f32le -')
    return np.frombuffer(raw, dtype=np.float32).astype(np.float64)


def run_bytes(cmd):
    return subprocess.run(cmd, shell=True, check=True, capture_output=True).stdout


def build_audio(path):
    v = load_voice()
    n = int(TOTAL * sfx.SR)
    voice = np.zeros(n)
    voice[:len(v)] = v[:n]
    act = np.abs(voice) > 0.02 * np.abs(voice).max()
    vr = np.sqrt(np.mean(voice[act] ** 2))
    amb = np.zeros(n)

    def bed(t0, t1, fn, g, fi=1.5, fo=1.5, **kw):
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
    # сквозной низкий гул
    bed(0, E, sfx.drone, 0.10, fi=3, fo=3)
    # вступление
    import intro
    bed(0, 'Той ночью небо', sfx.wind, 0.05, fi=0.5)
    hit(0.25, sfx.boom, 0.3)
    hit(1.4, sfx.whoosh, 0.3)
    hit(1.6, sfx.boom, 0.45)
    tf = T('Той ночью небо') + 1.0
    hit(tf - 1.6, sfx.riser, 0.25)
    hit(tf, sfx.boom, 0.6)
    hit(tf, sfx.crackle, 0.3)
    bed(tf, tf + 4.0, sfx.buzz, 0.18, fi=0.05, fo=0.4)
    bed('Той ночью небо', 'Утром ты просыпаешься', sfx.wind, 0.06)
    bed('А ты спал', 'Утром ты просыпаешься', sfx.ticks, 0.10)
    ta, r1 = T('А потом… потом начинают'), T('Правило номер один')
    for st, (f1, f2) in zip(intro.ALARM_START, ((1050, 1450), (880, 1240), (1320, 1700), (700, 980), (1150, 1550))):
        bed(ta + st, r1, sfx.alarm, 0.06, fi=0.05, f1=f1, f2=f2)
    bed('А свет горит', 'Ты выходишь на улицу', sfx.hum, 0.10, fi=0.2)
    bed('Ты выходишь на улицу', 'Правило номер два', sfx.siren, 0.08, fi=3)
    bed('Ты выходишь на улицу', 'Правило номер один', sfx.murmur, 0.08, voices=8)
    hit('И ты понимаешь. Ослепли все', sfx.boom, 0.35)
    bed('И ты понимаешь. Ослепли все', 'В первую секунду', sfx.heartbeat, 0.35, fi=0.2)
    tr = T('Вот эти правила')
    for i in range(10):
        hit(tr + 0.1 + i * 0.2, sfx.whoosh, 0.15, sec=0.25)
    # 2
    bed('Пока все в шоке', 'Вечером ты смотришь', sfx.hum, 0.06)
    bed('Вечером ты смотришь', 'Ты смотришь на это и запоминаешь', sfx.murmur, 0.14)
    hit(('Вечером ты смотришь', 5), sfx.glass, 0.25)
    hit(('Вечером ты смотришь', 9), sfx.glass, 0.2)
    # 3
    bed('Правило номер три', 'Правило номер четыре', sfx.siren, 0.07, fi=3)
    bed('А потом из-за поворота', 'Ты бросаешь ключи', sfx.engine, 0.18)
    hit(('А потом из-за поворота', 8), sfx.crash, 0.35)
    # 4
    bed('День четвёртый', 'Правило номер пять', sfx.footsteps, 0.07, rate=1.4)
    hit('Он поворачивает голову', sfx.tap, 0.15, n=4)
    # 5
    bed('Однажды ночью ты совершаешь', 'Через десять минут', sfx.sizzle, 0.05)
    hit('Через десять минут', sfx.rattle, 0.5)
    hit(('Через десять минут', 1.8), sfx.rattle, 0.45)
    bed('Ты замираешь', 'Тебя выдал запах', sfx.heartbeat, 0.35, fi=0.5)
    hit(('Ты замираешь', 9), sfx.rattle, 0.4)
    bed(('Ты замираешь', 12), 'Тебя выдал запах', sfx.footsteps, 0.12, rate=1.2)
    # 6
    bed('У больницы собираются', 'А потом кто-то кричит', sfx.murmur, 0.12)
    bed('А потом кто-то кричит', 'Ты понимаешь страшную вещь', sfx.murmur, 0.3, voices=16, fi=0.2)
    bed(('А потом кто-то кричит', 1), 'Ты понимаешь страшную вещь', sfx.footsteps, 0.25, people=30, rate=2.6, fi=0.3)
    hit('А потом кто-то кричит', sfx.boom, 0.3)
    # 7
    bed('День двенадцатый', 'Но сначала поднимаешься', sfx.static, 0.08, fi=0.3)
    bed('Но сначала поднимаешься', 'Правило номер восемь', sfx.wind, 0.12)
    hit(('И видишь, как к стадиону', 9), sfx.crash, 0.25)
    # 8
    bed('Ты спускаешься в метро', 'Вечером ты рассказываешь', sfx.tunnel, 0.16)
    hit('Ты кричишь', sfx.boom, 0.3)
    # 9
    bed('Той ночью ты не спишь', 'Правило номер десять', sfx.wind, 0.08)
    bed('Той ночью ты не спишь', 'Правило номер десять', sfx.ticks, 0.08)
    bed('И в доме напротив', 'И тут ты вспоминаешь', sfx.siren, 0.05)
    hit('И тут ты вспоминаешь', sfx.boom, 0.3)
    # 10
    bed('День восемнадцатый', 'Той же ночью ты уходишь', sfx.heartbeat, 0.22, period=0.95)
    # финал
    bed('Той же ночью ты уходишь', 'Потому что в мире слепых', sfx.wind, 0.10)
    bed('На рассвете ты выводишь', 'Потому что в мире слепых', sfx.footsteps, 0.12, people=25, rate=1.6)
    bed('Ты включаешь старый приёмник и крутишь', 'Ты поворачиваешь на север', sfx.static, 0.12, fi=0.3)
    hit('Потому что в мире слепых', sfx.boom, 0.45)
    hit('Это был AI protocol', sfx.glitch, 0.35)
    # переходы на карточки правил
    for k in ('один', 'два', 'три', 'четыре', 'пять', 'шесть', 'семь', 'восемь', 'девять', 'десять'):
        t = T(f'Правило номер {k}')
        hit(t - 0.5, sfx.whoosh, 0.35)
        hit(t, sfx.boom, 0.35)
        hit(t, sfx.crackle, 0.12, sec=0.6)

    # ducking: фон тише, когда говорит голос
    env = sfx.lp(np.abs(voice), 4, order=2)
    env = np.clip(env / (np.percentile(env[act], 60) + 1e-9), 0, 1)
    amb *= 1 - 0.5 * env
    mix = voice + amb
    mix /= np.abs(mix).max() * 1.05
    fi = int(0.5 * sfx.SR)
    mix[:fi] *= np.linspace(0, 1, fi)
    fo = int(2.0 * sfx.SR)
    mix[-fo:] *= np.linspace(1, 0, fo)
    pcm = (mix * 32767).astype('<i2').tobytes()
    subprocess.run(f'ffmpeg -v error -y -f s16le -ar {sfx.SR} -ac 1 -i - "{path}"', shell=True, input=pcm, check=True)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    tl = timeline()
    for f0, f1, img, _, ov in tl:
        print(f'{f0 / FPS:7.2f}-{f1 / FPS:7.2f}  {img:12s} {ov or ""}')
    what = sys.argv[1:] or ['audio', 'video', 'mux']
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
