"""Звук шортса «Доска»: озвучка + тёмный эмбиент + мел, ручка, телефон, сердце → out/audio.wav"""
import json, sys, subprocess, numpy as np
sys.path.insert(0, '../../../blind/video')
import sfx
from sfx import SR, t_, fade, lp, hp, bp
from scipy.io import wavfile
tl = json.load(open('timeline.json')); B = {b['key']: b for b in tl['beats']}
total = tl['total']; N = int(total * SR) + SR
mix = np.zeros(N)
def put(x, at, g=1.0):
    a = int(max(0, at) * SR); b = min(N, a + len(x)); mix[a:b] += g * x[:b - a]
st = lambda k: B[k]['start']; du = lambda k: B[k]['dur']
rng = np.random.default_rng(7)
def chalk(sec):  # скрип мела: шум в полосе с рваной огибающей
    x = bp(sfx.white(sec), 2500, 7000); t = t_(sec)
    env = np.clip(np.sin(2 * np.pi * 3.1 * t) + .3 * np.sin(2 * np.pi * 7.3 * t), 0, 1) ** 1.5
    return x * env * (1 + .5 * np.sin(2 * np.pi * 900 * t))
def pen(sec):
    x = bp(sfx.white(sec), 1500, 4500); t = t_(sec); return x * np.clip(np.sin(2 * np.pi * 5 * t), 0, 1) * .6
def ding():
    t = t_(.6); return (np.sin(2 * np.pi * 1318 * t) + .5 * np.sin(2 * np.pi * 1976 * t)) * np.exp(-t / .12)
def sting(sec=2.5):  # резкий удар + диссонанс
    t = t_(sec); d = sum(np.sin(2 * np.pi * f * t) for f in (110, 116.5, 233, 246.9)) * np.exp(-t / .9)
    return .5 * sfx.boom(sec) + .35 * d + .3 * hp(sfx.white(sec), 3000) * np.exp(-t / .08)
def breath(sec):
    t = t_(sec); return lp(sfx.white(sec), 900) * (np.clip(np.sin(2 * np.pi * .55 * t), 0, 1) ** 2)
# фон: класс (гул) → тёмный дрон, после «СЗАДИ» гуще
put(fade(sfx.murmur(st('home'), 8), .3, 1.0), 0, .05)
put(fade(sfx.drone(total), 1.0, 2.0), 0, .10)
put(fade(sfx.drone(total - st('szadi')) * .8 + .3 * sfx.hum(total - st('szadi')), .2, 2.0), st('szadi'), .12)
put(fade(sfx.music(st('szadi') + 1), 1.0, 1.5)[:int(st('szadi') * SR)], 0, .10)
for b in tl['beats'][1:]: put(sfx.whoosh(.5), b['start'] - .18, .04)
for k in ('intro', 'i1', 'i2', 'i3', 'i4', 'i5'): put(chalk(du(k) * .8), st(k) + .1, .07)
put(pen(du('home') + du('first')), st('home'), .06)
for w, s, e in B['letters']['words']: put(sfx.tap(1, .2), s, .25); put(ding()[:int(.15 * SR)] * .3, s, .1)
put(sting(), st('szadi'), .55); put(sfx.riser(du('letters')), st('letters'), .08)
put(sfx.glitch(.6), st('szadi') + .05, .12)
put(sfx.vibrate(.8), st('ask'), .2)
for k in ('reply', 'nowrite', 'closed'): put(ding(), st(k) + .15, .25)
put(sting(2.0), st('closed') + .3, .3)
put(chalk(du('who') * .7), st('who') + .2, .09)
put(sfx.heartbeat(du('breath') + du('q') + 1, .75), st('breath'), .45)
put(breath(du('breath') + du('q')), st('breath'), .18)
put(sfx.boom(2.0), st('q') - .1, .3)
v = subprocess.run(['ffmpeg', '-v', 'error', '-i', 'voice/voice.mp3', '-f', 's16le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True).stdout
voice = np.frombuffer(v, np.int16).astype(np.float64) / 32768
env = np.convolve(np.abs(voice), np.ones(SR // 10) / (SR // 10), 'same'); duck = 1 - .5 * np.clip(env / .05, 0, 1)
mix[:len(duck)] *= duck; mix[:len(voice)] += voice
mix = mix[:int(total * SR)]; mix = mix / max(1e-9, np.abs(mix).max()) * .95
wavfile.write('out/audio.wav', SR, (mix * 32767).astype(np.int16)); print('audio ok', round(len(mix) / SR, 2))
