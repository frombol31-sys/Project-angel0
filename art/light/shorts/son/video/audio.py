"""Звук шортса «Спать на уроках»: озвучка + светлая музыка (щипковая петля) + эффекты → out/audio.wav"""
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
def put_sect(a, b, x, g): L = int((b - a) * SR); put(fade(x[:L], .2, .4), a, g)
put_sect(0, st('problem'), pluck(st('problem') + 1, 112, C, 1), .13)
put_sect(st('problem'), st('woke'), lull(st('woke') - st('problem') + 1), .10)
put_sect(st('woke'), total, pluck(total - st('woke') + 1, 112, C, 2), .12)
put(lull(du('pe')), st('pe'), .10)
for b in tl['beats'][1:]: put(sfx.whoosh(.5), b['start'] - .18, .05)
def ding(f=1318):
    t = t_(.6); return (np.sin(2 * np.pi * f * t) + .5 * np.sin(2 * np.pi * f * 1.5 * t)) * np.exp(-t / .15)
def stamp():
    x = lp(sfx.boom(.8), 300); c = .4 * bp(sfx.white(.15), 800, 3000) * np.exp(-t_(.15) / .03); x[:len(c)] += c[:len(x)]; return x
put(stamp(), B['law']['words'][5][1], .5); put(stamp(), B['quote']['words'][6][1], .5)
put(sfx.murmur(du('joke'), 12), st('joke'), .10)
for i in range(6): put(sfx.whoosh(.4), st('pillows') + .3 + i * .35, .08)
put(lp(sfx.white(du('math') * .8), 1500) * .5, st('math') + .2, .05)
put(sfx.water(1.6), st('chem') + .6, .1)
put(sfx.footsteps(du('vovka'), 4), st('vovka'), .18)
for w, s, e in B['grades']['words'][1:6]: put(stamp()[:int(.3 * SR)], s, .25)
put(ding(1568), B['grades']['words'][-1][1], .2)
put(ding(), st('science') + 2.2, .15); put(sfx.riser(1.5), st('science') + 2.0, .06)
put(sfx.glitch(.5), st('problem'), .2); put(sfx.ticks(du('problem') + du('slept'), .25), st('problem'), .2)
put(sfx.alarm(1.2), st('woke') + .1, .12)
put(sfx.boom(1.0), st('q'), .2)
v = subprocess.run(['ffmpeg', '-v', 'error', '-i', 'voice/voice3.mp3', '-f', 's16le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True).stdout
voice = np.frombuffer(v, np.int16).astype(np.float64) / 32768
env = np.convolve(np.abs(voice), np.ones(SR // 10) / (SR // 10), 'same'); duck = 1 - .5 * np.clip(env / .05, 0, 1)
mix[:len(duck)] *= duck; mix[:len(voice)] += voice
mix = mix[:int(total * SR)]; mix = mix / max(1e-9, np.abs(mix).max()) * .95
os.makedirs('out', exist_ok=True)
wavfile.write('out/audio.wav', SR, (mix * 32767).astype(np.int16)); print('audio ok', round(len(mix) / SR, 2))
