"""Звук шортса «Зеркало в лифте»: озвучка + светлая музыка (щипковая петля) + эффекты → out/audio.wav"""
import json, os, sys, subprocess, numpy as np
sys.path.insert(0, '../../../../blind/video')
import sfx
from sfx import SR, t_, fade, lp, hp, bp
from scipy.io import wavfile
tl = json.load(open('timeline.json')); B = {b['key']: b for b in tl['beats']}
total = tl['total']; N = int(total * SR) + SR
mix = np.zeros(N)
def put(x, at, g=1.0):
    a = int(max(0, at) * SR); b = min(N, a + len(x)); mix[a:b] += g * x[:b - a]
st = lambda k: B[k]['start']; du = lambda k: B[k]['dur']
def note(f, sec, tau=.25, harm=(1, .5, .25)):
    t = t_(sec); return sum(h * np.sin(2 * np.pi * f * (k + 1) * t) for k, h in enumerate(harm)) * np.exp(-t / tau)
def pluck(sec, bpm, prog, seed=1):
    rng = np.random.default_rng(seed); x = np.zeros(int(sec * SR) + SR); step = 60 / bpm / 2
    for i in range(int(sec / step)):
        ch = prog[(i // 8) % len(prog)]; a = int(i * step * SR)
        if i % 4 == 0: seg = .8 * note(ch[0] / 2, .5, .2, (1, .3)); x[a:a + len(seg)] += seg[:len(x) - a]
        if rng.random() < .7:
            seg = .4 * note(ch[rng.integers(3)] * (2 if rng.random() < .5 else 1), .35, .12, (1, .35, .1)); x[a:a + len(seg)] += seg[:len(x) - a]
        if i % 2: h = hp(sfx.white(.04), 7000) * np.exp(-t_(.04) / .01) * .12; x[a:a + len(h)] += h[:len(x) - a]
    return x[:int(sec * SR)]
C = [[261.6, 329.6, 392], [220, 261.6, 329.6], [174.6, 220, 261.6], [196, 246.9, 293.7]]
def lull(sec):  # музыкальная шкатулка
    x = np.zeros(int(sec * SR) + SR); mel = [659, 587, 523, 587, 659, 659, 659, 587, 587, 587, 659, 784, 784]
    for i in range(int(sec / .35)):
        a = int(i * .35 * SR); seg = note(mel[i % len(mel)] * 2, .6, .3, (1, .2, .4)) * .5; x[a:a + len(seg)] += seg[:len(x) - a]
    return x[:int(sec * SR)]
def put_sect(a, b, x, g): L = int((b - a) * SR); put(fade(x[:L], .2, .6), a, g)
put_sect(0, total, pluck(total + 1, 108, C, 3), .12)
for b in tl['beats'][1:]: put(sfx.whoosh(.5), b['start'] - .18, .05)
def ding(f=1318):
    t = t_(.8); return (np.sin(2 * np.pi * f * t) + .5 * np.sin(2 * np.pi * f * 1.5 * t)) * np.exp(-t / .25)
def knock():
    x = lp(sfx.boom(.3), 400); c = bp(sfx.white(.08), 600, 2500) * np.exp(-t_(.08) / .015); x[:len(c)] += c; return x
put(ding(), .1, .25); put(sfx.glitch(.3)[:int(.2 * SR)], .7, .05)
put(sfx.murmur(du('complain') + du('slow'), 10), st('complain'), .12)
for i in range(4): put(sfx.tap(1, .2), st('complain') + .5 + i * .55, .15)
put(sfx.boom(1.0), st('price') + .2, .3); put(ding(2093), st('price') + .25, .15)
put(sfx.murmur(du('heads'), 14), st('heads'), .18)
put(ding(1568), st('misha') + .95, .12)
put(sfx.whoosh(.8), st('ask') + 1.5, .15)
for i in range(4): put(knock(), st('hang') + 1.9 + i * .16, .35)
put(sfx.riser(.7), st('all') - .1, .1); put(ding(2637), st('all') + .1, .15)
put(ding(), st('still') + .5, .25)
put(sfx.ticks(du('before'), 1.0), st('before'), .3)
put(ding(), st('now') + du('now') - 1.4, .3)
put(ding(1760), st('answer') + 1.2, .1)
put(sfx.boom(1.0), st('q'), .2)
v = subprocess.run(['ffmpeg', '-v', 'error', '-i', 'voice/voice.mp3', '-f', 's16le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True).stdout
voice = np.frombuffer(v, np.int16).astype(np.float64) / 32768
env = np.convolve(np.abs(voice), np.ones(SR // 10) / (SR // 10), 'same'); duck = 1 - .5 * np.clip(env / .05, 0, 1)
# только голос + музыка автора (voice/music.mp3), без звуков
mu = subprocess.run(['ffmpeg', '-v', 'error', '-ss', '0.54', '-i', 'voice/music.mp3', '-f', 's16le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True).stdout
mu = np.frombuffer(mu, np.int16).astype(np.float64) / 32768
mix[:] = 0; L = min(len(mix), len(mu)); mix[:L] = mu[:L] / max(1e-9, np.abs(mu).max()) * .16
fo = int(1.5 * SR); E = int(total * SR); mix[E - fo:E] *= np.linspace(1, 0, fo)
mix[:len(duck)] *= duck; mix[:len(voice)] += voice
mix = mix[:int(total * SR)]; mix = mix / max(1e-9, np.abs(mix).max()) * .95
os.makedirs('out', exist_ok=True)
wavfile.write('out/audio.wav', SR, (mix * 32767).astype(np.int16)); print('audio ok', round(len(mix) / SR, 2))
