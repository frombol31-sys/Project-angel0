"""Звук: озвучка + тёмный эмбиент + эффекты по timeline.json → out/audio.wav"""
import json, sys, subprocess, numpy as np
sys.path.insert(0, '../../../blind/video')
import sfx
from sfx import SR, t_, fade, lp, hp, bp
from scipy.io import wavfile
tl = json.load(open('timeline.json')); B = {b['key']: b for b in tl['beats']}
total = tl['total']; N = int(total * SR) + SR
mix = np.zeros(N)
def put(x, at, g=1.0):
    a = max(0, int(at * SR)); b = min(N, a + len(x)); mix[a:b] += g * x[:b - a]
st = lambda k: B[k]['start']; du = lambda k: B[k]['dur']
def sect(a, b, x, g): L = int((b - a) * SR); put(fade(x[:L], .5, .8), a, g)
# фон: тревожный дрон всю дорогу, музыка в начале, сердцебиение в лифте
sect(0, total, sfx.drone(total + 1), .16)
sect(0, st('lift'), sfx.music(st('lift') + 1), .10)
sect(st('looked'), st('run'), sfx.heartbeat(st('run') - st('looked') + 1, .75), .35)
sect(st('since'), total, sfx.heartbeat(total - st('since') + 1, .9), .25)
for b in tl['beats'][1:]: put(sfx.whoosh(.5), b['start'] - .18, .04)
def ding(f=1318):
    t = t_(1.2); return (np.sin(2 * np.pi * f * t) + .4 * np.sin(2 * np.pi * f * 2.01 * t)) * np.exp(-t / .35)
def thud():  # стук по стеклу
    t = t_(.25); return lp(sfx.boom(.3), 500)[:int(.25 * SR)] * 1.2 + bp(sfx.white(.25), 1800, 5000) * np.exp(-t / .012) * .8
for b in tl['beats']:
    for w, s, e in b['words']:
        lw = w.lower()
        if lw.startswith('тук'): put(thud(), s, .9); (put(thud(), s + .22, .9) if 'тук-тук' in lw else None)
        if lw.startswith('хрусь'): put(sfx.glass(1.2), s, .5); put(sfx.crackle(.5), s, .4)
put(ding(), st('hook') + .1, .18)
put(sfx.buzz(du('hook')), 0, .05); put(sfx.buzz(du('flicker') + du('crack')), st('flicker'), .18)
put(sfx.whoosh(1.0), st('sheets') + .2, .2); put(sfx.whoosh(.6), st('shtorki') + .1, .2)
put(sfx.tap(3, .5), st('valera') + .3, .08)
put(ding(), st('lift') + .2, .2)
put(sfx.footsteps(2.6, 3.6), st('run') + .3, .4); put(lp(sfx.boom(1.2), 300), st('run') + 3.6, .8)
put(sfx.whoosh(1.0), st('granny') + .1, .25)
put(sfx.riser(1.4), st('real') - 1.3, .15); put(sfx.boom(2.0), st('real') + du('real') * .45, .35)
for i in range(4): put(thud(), st('knock') + .15 + i * 0.7, .55)
put(sfx.boom(2.0), st('q'), .3)
v = subprocess.run(['ffmpeg', '-v', 'error', '-i', 'voice/voice.mp3', '-f', 's16le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True).stdout
voice = np.frombuffer(v, np.int16).astype(np.float64) / 32768
env = np.convolve(np.abs(voice), np.ones(SR // 10) / (SR // 10), 'same'); duck = 1 - .5 * np.clip(env / .05, 0, 1)
mix[:len(duck)] *= duck; mix[:len(voice)] += voice
mix = mix[:int(total * SR)]; mix = mix / max(1e-9, np.abs(mix).max()) * .95
wavfile.write('out/audio.wav', SR, (mix * 32767).astype(np.int16)); print('audio ok', round(len(mix) / SR, 2))
