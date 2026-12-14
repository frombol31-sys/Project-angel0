"""Звук: озвучка + музыка по частям + эффекты по timeline.json → out/audio.wav"""
import json, sys, subprocess, numpy as np
sys.path.insert(0, '../../../blind/video')
import sfx
from sfx import SR, t_, fade, lp, hp, bp, rms_norm, peak_norm
from scipy.io import wavfile
tl = json.load(open('timeline.json')); B = {b['key']: b for b in tl['beats']}
total = tl['total']; N = int(total * SR) + SR
mix = np.zeros(N)
def put(x, at, g=1.0):
    a = int(at * SR); b = min(N, a + len(x)); mix[a:b] += g * x[:b - a]
def note(f, sec, tau=.25, harm=(1, .5, .25)):
    t = t_(sec); return sum(h * np.sin(2 * np.pi * f * (k + 1) * t) for k, h in enumerate(harm)) * np.exp(-t / tau)
def pluck_loop(sec, bpm, prog, seed=1, bright=1.0):
    rng = np.random.default_rng(seed); x = np.zeros(int(sec * SR) + SR); step = 60 / bpm / 2; n = int(sec / step)
    for i in range(n):
        ch = prog[(i // 8) % len(prog)]
        if i % 4 == 0: x[int(i * step * SR):][:int(.5 * SR)] += .9 * note(ch[0] / 2, .5, .18, (1, .3))[:len(x[int(i * step * SR):][:int(.5 * SR)])]
        if rng.random() < .75:
            f = ch[rng.integers(len(ch))] * (2 if rng.random() < .5 * bright else 1)
            seg = note(f, .35, .1, (1, .35, .12)) * .45; a = int(i * step * SR); x[a:a + len(seg)] += seg[:len(x) - a]
        if i % 2 == 1:  # soft hat
            h = hp(sfx.white(.05), 6000) * np.exp(-t_(.05) / .01) * .15; a = int(i * step * SR); x[a:a + len(h)] += h[:len(x) - a]
    return x[:int(sec * SR)]
Am = [[220, 261.6, 329.6], [174.6, 220, 261.6], [196, 246.9, 293.7], [164.8, 207.7, 246.9]]
C = [[261.6, 329.6, 392], [196, 246.9, 293.7], [220, 261.6, 329.6], [174.6, 220, 261.6]]
def sect(a, b, x, g):
    L = int((b - a) * SR); y = fade(x[:L], .4, .6); put(y, a, g)
st = lambda k: B[k]['start']
import os
if os.path.exists('music/track.mp3'):  # музыка автора: петля с кроссфейдом 2 с, под длину ролика
    m = subprocess.run(['ffmpeg', '-v', 'error', '-i', 'music/track.mp3', '-af', 'pan=mono|c0=c0', '-f', 's16le', '-ar', str(SR), '-'], capture_output=True).stdout
    m = np.frombuffer(m, np.int16).astype(np.float64) / 32768; xf = 2 * SR; track = m.copy()
    while len(track) < N:
        r = np.linspace(0, 1, xf); track[-xf:] = track[-xf:] * (1 - r) + m[:xf] * r; track = np.concatenate([track, m[xf:]])
    track = fade(track[:int(total * SR)], .3, 3.0); put(track / np.abs(track).max(), 0, .38)
else:
    sect(0, st('because'), pluck_loop(st('because'), 104, Am, 1), .12)
    sect(st('because'), st('law'), sfx.music(st('law') - st('because') + 1), .20)
    sect(st('law'), st('tolya'), sfx.drone(st('tolya') - st('law') + 1), .10)
    sect(st('tolya'), st('cart'), pluck_loop(st('cart') - st('tolya') + 1, 112, Am, 2), .12)
    sect(st('cart'), st('tum'), pluck_loop(st('tum') - st('cart') + 1, 150, Am, 3, 1.5), .13)
    sect(st('tum'), st('hungry'), sfx.music(st('hungry') - st('tum') + 1) + .4 * sfx.drone(st('hungry') - st('tum') + 1), .20)
    sect(st('hungry'), st('guess'), pluck_loop(st('guess') - st('hungry') + 1, 92, C, 4), .13)
    sect(st('guess'), total, pluck_loop(total - st('guess') + 1, 112, Am, 5), .12)
# cuts: soft whoosh
for b in tl['beats'][1:]: put(sfx.whoosh(.5), max(0, b['start'] - .18), .05)
# word-based hits
def clank(f=900):
    t = t_(.4); return (bp(sfx.white(.4), 1500, 5000) * np.exp(-t / .03) + .6 * np.sin(2 * np.pi * f * t) * np.exp(-t / .12) + .4 * np.sin(2 * np.pi * f * 2.7 * t) * np.exp(-t / .06))
for b in tl['beats']:
    for w, s, e in b['words']:
        lw = w.lower()
        if lw.startswith('бум'): put(sfx.boom(1.2), s, .35); put(clank(300), s, .2)
        if lw.startswith('тум'): put(lp(sfx.boom(2.0), 120), s, .9)
        if lw.startswith('хрум'): put(sfx.crackle(.45), s, .5)
put(sfx.siren(3.2), st('law') + .2, .10)
for i in range(3): put(clank(700 + i * 90), st('locks') + B['locks']['dur'] * (.1 + i * .22), .35)
put(clank(1800)[:int(.1 * SR)], st('lightoff') + B['lightoff']['dur'] * .35, .4)
put(sfx.glass(1.2), st('baton') + B['baton']['dur'] * .4, .12)
put(sfx.murmur(B['medal']['dur'] + .5, 12), st('medal'), .10)
for i in range(int((B['run']['dur'] + B['rattle']['dur']) / .5)): put(sfx.rattle(), st('run') + i * .5, .10)
put(sfx.footsteps(B['run']['dur'] + B['rattle']['dur'], 3.4), st('run'), .25)
for i in range(6): put(clank(500), st('hatch') + .2 + i * .22, .18)
put(sfx.heartbeat(B['tum']['dur'] + B['shake']['dur'] + B['appear']['dur'], .8), st('tum'), .35)
for k in ('appear', 'where'):
    for i in range(int(B[k]['dur'] / .8) + 1): put(lp(sfx.boom(1.4), 90), st(k) + i * .8, .45 if k == 'appear' else .25)
put(sfx.riser(B['lamp']['dur']), st('lamp'), .12); put(sfx.whoosh(1.0), st('bag'), .3)
for i in range(18): put(sfx.whoosh(.4), st('pour') + i * .1, .05)
put(sfx.murmur(B['guess']['dur'] + B['right']['dur'] + B['meend']['dur'], 14), st('guess'), .14)
put(sfx.boom(1.5), st('outro'), .25)
# voice on top, duck music under voice
v = subprocess.run(['ffmpeg', '-v', 'error', '-i', 'voice/voice.mp3', '-f', 's16le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True).stdout
voice = np.frombuffer(v, np.int16).astype(np.float64) / 32768
env = np.convolve(np.abs(voice), np.ones(SR // 10) / (SR // 10), 'same'); duck = 1 - .6 * np.clip(env / .05, 0, 1)
mix[:len(duck)] *= duck
mix[:len(voice)] += voice * 1.0
mix = mix[:int(total * SR)]
mix = mix / max(1e-9, np.abs(mix).max()) * .95
wavfile.write('out/audio.wav', SR, (mix * 32767).astype(np.int16)); print('audio ok', round(len(mix) / SR, 2))
