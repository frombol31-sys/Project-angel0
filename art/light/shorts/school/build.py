"""Шортс 9:16 «Что если школу отменили» (AI Light), стиль 3D (three.js в Chromium/WebGL).
python3 art/light/shorts/school/build.py [preview] -> out/short.mp4
"""
import importlib.util
import json
import os
import re
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(ART, 'blind', 'video'))
import align  # noqa: E402
import sfx  # noqa: E402
_spec = importlib.util.spec_from_file_location('pb', os.path.join(ART, 'light', 'shorts', 'parents', 'build.py'))
P = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(P)

FPS = 30
OUT = os.path.join(HERE, 'out')
VOICE = os.path.join(HERE, 'voice', 'voice.mp3')
TEXT = open(os.path.join(HERE, 'voiceover.txt'), encoding='utf-8').read()


def run(cmd):
    return subprocess.run(cmd, shell=True, check=True, capture_output=True, text=True)


DUR = float(run(f'ffprobe -v error -show_entries format=duration -of csv=p=0 "{VOICE}"').stdout)
AL = align.Aligner(TEXT, VOICE, DUR)


def T(ph):
    return round(AL.time_of_char(TEXT.index(ph)), 3)


def timeline():
    words = [(round(AL.time_of_char(m.start()), 3), m.group().upper()) for m in re.finditer(r'\S+', TEXT)]
    chunks, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) >= 3 or re.search(r'[.!?…—:,]$', w[1]):
            chunks.append(cur)
            cur = []
    if cur:
        chunks.append(cur)
    rel = lambda a, b: round(T(b) - T(a), 2)  # noqa: E731
    segs = [
        dict(scene='hook', t0=0.0, nosub=False, titles=[dict(text='ШКОЛУ ОТМЕНИЛИ', y=150, size=96, at=0), dict(text='НАВСЕГДА', y=270, size=150, color='#ffd633', at=0.6)]),
        dict(scene='age7', t0=T('Тебе семь') - 0.1, chip='ТЕБЕ 7', stickers=[dict(text='ВЕЧНЫЕ КАНИКУЛЫ 🎮', y=260, at=1.2)]),
        dict(scene='age12', t0=T('Тебе двенадцать') - 0.1, chip='ТЕБЕ 12', stickers=[dict(text='УЧИШЬСЯ ПО ВИДЕО 📱', y=260, at=1.0)]),
        dict(scene='age16', t0=T('Тебе шестнадцать') - 0.1, chip='ТЕБЕ 16', stickers=[dict(text='ХАОС В МАГАЗИНЕ 🤯', y=260, at=1.0)]),
        dict(scene='age25', t0=T('Тебе двадцать пять') - 0.1, chip='ТЕБЕ 25', stickers=[dict(text='НИКТО НИЧЕГО НЕ УМЕЕТ 😬', y=260, at=1.5)]),
        dict(scene='gather', t0=T('И тогда люди') - 0.1, stickers=[dict(text='ДАВАЙТЕ УЧИТЬ ДЕТЕЙ 💡', y=200, at=rel('И тогда люди', 'давайте кто-то'))]),
        dict(scene='reveal', t0=T('Поздравляю') - 0.1, titles=[dict(text='ПОЗДРАВЛЯЮ 🎉', y=170, size=96, at=0.1)],
             stickers=[dict(text='ВЫ ИЗОБРЕЛИ ШКОЛУ', y=330, at=rel('Поздравляю', 'Они только'), bg='#e8463c', fg='#fff', size=60)]),
        dict(scene='outro', t0=T('А ты бы') - 0.1, logo=True, nosub=True,
             titles=[dict(text='А ТЫ БЫ ХОТЕЛ,', y=720, size=84, at=0.2), dict(text='ЧТОБЫ ШКОЛЫ', y=820, size=84, at=0.4), dict(text='НЕ БЫЛО?', y=920, size=110, color='#ffd633', at=0.6)],
             stickers=[dict(text='ПИШИ В КОММЕНТАРИЯХ 👇', y=1300, at=1.0, size=58)]),
    ]
    return dict(segs=segs, chunks=chunks), DUR + 1.5


def build_audio(path, total, cuts):
    m = P.happy_music(total) * 0.5
    for c in cuts[1:]:
        w = sfx.whoosh(0.4) * 0.35
        a = max(0, int((c - 0.2) * sfx.SR))
        m[a:a + len(w)] += w[:len(m) - a]
    hb = sfx.boom(1.2) * 0.9
    m[:len(hb)] += hb
    m[:int(0.9 * sfx.SR)] *= 0.4
    m = sfx.fade(m, 0.0, 1.5)
    raw = subprocess.run(f'ffmpeg -v error -i "{VOICE}" -ac 1 -ar {sfx.SR} -f f32le -', shell=True, check=True, capture_output=True).stdout
    v = np.frombuffer(raw, dtype=np.float32).astype(np.float64)
    voice = np.zeros(len(m))
    voice[:min(len(v), len(m))] = v[:len(m)]
    voice /= np.abs(voice).max() + 1e-9
    env = np.clip(sfx.lp(np.abs(voice), 4, order=2) * 6, 0, 1)
    m = m * 0.35 * (1 - 0.55 * env) + voice
    m /= np.abs(m).max() * 1.1
    subprocess.run(f'ffmpeg -v error -y -f s16le -ar {sfx.SR} -ac 1 -i - "{path}"', shell=True, input=(m * 32767).astype('<i2').tobytes(), check=True)


def main(preview=False):
    os.makedirs(OUT, exist_ok=True)
    tl, total = timeline()
    open(os.path.join(HERE, 'web', 'tl.js'), 'w').write('window.TL=' + json.dumps(tl, ensure_ascii=False) + ';')
    fr = os.path.join(OUT, 'frames')
    run(f'rm -rf "{fr}"')
    os.makedirs(fr)
    r = run(f'node "{os.path.join(HERE, "web", "render.js")}" "{fr}" {FPS} {total} {int(FPS * 1.5) if preview else 1}')
    if r.stderr.strip():
        print(r.stderr[-2000:])
    if preview:
        return
    build_audio(os.path.join(OUT, 'audio.wav'), total, [s['t0'] for s in tl['segs']])
    run(f'ffmpeg -v error -y -framerate {FPS} -i "{fr}/%05d.jpg" -i "{OUT}/audio.wav" -c:v libx264 -preset medium -crf 21 -pix_fmt yuv420p '
        f'-c:a aac -b:a 192k -shortest -movflags +faststart "{OUT}/short.mp4"')
    run(f'rm -rf "{fr}"')
    print('ok', round(total, 1))


if __name__ == '__main__':
    main('preview' in sys.argv)
