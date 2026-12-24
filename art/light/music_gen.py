"""Своя процедурная музыка для светлых шортсов AI Light (22.12.2026): весёлая «бытовая» тема —
маримба-мелодия стаккато, щипковый бас (Karplus–Strong), лёгкий шейкер и деревянная коробочка, колокольчик в начале фраз.
Тональность до мажор, ~104 BPM, аккорды C–Am–F–G (вторая половина — F–G–Em–Am → F–G–C), без чужих сэмплов.
Запуск: python3 art/light/music_gen.py <выход.mp3> [секунд] [seed]"""
import subprocess, sys, os, tempfile, wave
import numpy as np

SR = 44100
BPM = 104
BEAT = 60 / BPM
BAR = 4 * BEAT
rng = np.random.default_rng(int(sys.argv[3]) if len(sys.argv) > 3 else 7)


def hz(m):
    return 440 * 2 ** ((m - 69) / 12)


def env(n, a=0.004, tau=0.25):
    t = np.arange(n) / SR
    return np.minimum(1, t / a) * np.exp(-t / tau)


def marimba(m, dur, vel=1.0):
    n = int(dur * SR); t = np.arange(n) / SR; f = hz(m)
    x = np.sin(2 * np.pi * f * t) * env(n, .003, .32) + .35 * np.sin(2 * np.pi * f * 4 * t) * env(n, .002, .05)
    return vel * x


def bell(m, dur, vel=1.0):
    n = int(dur * SR); t = np.arange(n) / SR; f = hz(m)
    x = sum(a * np.sin(2 * np.pi * f * r * t) * env(n, .002, tau) for r, a, tau in ((1, 1, .9), (2.76, .4, .35), (5.4, .2, .15)))
    return vel * x


def pluck(m, dur, vel=1.0):
    """Щипковый бас: Karplus–Strong."""
    n = int(dur * SR); p = int(SR / hz(m))
    buf = rng.uniform(-1, 1, p); out = np.zeros(n)
    for i in range(n):
        out[i] = buf[i % p]
        buf[i % p] = .996 * .5 * (buf[i % p] + buf[(i + 1) % p])
    return vel * out * env(n, .002, .45)


def shaker(dur=0.08, vel=1.0):
    n = int(dur * SR); x = rng.uniform(-1, 1, n)
    x = np.diff(np.concatenate([[0], x]))  # высокие частоты
    return vel * x * env(n, .004, .025)


def wood(dur=0.12, vel=1.0):
    n = int(dur * SR); t = np.arange(n) / SR
    return vel * (np.sin(2 * np.pi * 1250 * t) + .5 * np.sin(2 * np.pi * 2100 * t)) * env(n, .001, .018)


def add(track, x, at):
    i = int(at * SR)
    if i >= len(track):
        return
    j = min(len(track), i + len(x)); track[i:j] += x[:j - i]


CHORDS = {'C': (48, [60, 64, 67]), 'Am': (45, [57, 60, 64]), 'F': (41, [53, 57, 60]), 'G': (43, [55, 59, 62]), 'Em': (40, [55, 59, 64])}
PROG = ['C', 'Am', 'F', 'G', 'C', 'Am', 'F', 'G', 'F', 'G', 'Em', 'Am', 'F', 'G', 'C', 'C']
PENTA = [0, 2, 4, 7, 9]


def make(sec):
    total = int((sec + 2) * SR)
    mel, bas, per = np.zeros(total), np.zeros(total), np.zeros(total)
    nb = int(sec / BAR) + 1
    motif = None
    for b in range(nb):
        ch = PROG[b % len(PROG)]; root, tri = CHORDS[ch]; t0 = b * BAR
        # бас: корень на 1, квинта на 3, «прыжок» на 4+
        add(bas, pluck(root, BEAT * 1.6, .9), t0)
        add(bas, pluck(root + 7, BEAT * 1.6, .7), t0 + 2 * BEAT)
        if b % 2:
            add(bas, pluck(root + 12, BEAT * .6, .5), t0 + 3.5 * BEAT)
        # мелодия: мотив из 8 восьмых, повторяется с вариациями (так запоминается)
        if motif is None or b % 4 == 0:
            motif = [rng.choice([None, 0, 1, 2, 3, 4], p=[.25, .15, .2, .15, .15, .1]) for _ in range(8)]
        for k, step in enumerate(motif):
            if step is None:
                continue
            m = 72 + PENTA[int(step)] + (12 if (b % 8 == 7 and k > 5) else 0)
            # к аккорду: близкая к звуку аккорда нота
            near = min(tri, key=lambda c: abs((c + 12) - m))
            if k in (0, 4):
                m = near + 12
            add(mel, marimba(m, BEAT * .9, .55 if k % 2 else .7), t0 + k * BEAT / 2)
        # аккорд-подклад маримбой на 2 и 4 (тихо, «упругий» офбит)
        for bt in (1, 3):
            for c in tri:
                add(mel, marimba(c, BEAT * .5, .16), t0 + bt * BEAT)
        # перкуссия
        for e in range(8):
            add(per, shaker(vel=.11 if e % 2 else .05), t0 + e * BEAT / 2)
        for bt in (1, 3):
            add(per, wood(vel=.35), t0 + bt * BEAT)
        if b % 4 == 0:
            add(mel, bell(84 + (0 if b % 8 == 0 else 7), 2.0, .25), t0)
    mix = .55 * mel + .6 * bas + .5 * per
    # лёгкий «зал»: два коротких отражения
    for d, g in ((.11, .22), (.23, .12)):
        k = int(d * SR); mix[k:] += g * mix[:-k]
    mix = mix[:int(sec * SR)]
    fi, fo = int(.4 * SR), int(2.0 * SR)
    mix[:fi] *= np.linspace(0, 1, fi); mix[-fo:] *= np.linspace(1, 0, fo)
    return mix / (np.abs(mix).max() + 1e-9) * .85


if __name__ == '__main__':
    out = sys.argv[1]; sec = float(sys.argv[2]) if len(sys.argv) > 2 else 60
    x = (make(sec) * 32767).astype(np.int16)
    fd, wav = tempfile.mkstemp(suffix='.wav'); os.close(fd)
    with wave.open(wav, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(x.tobytes())
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', wav, '-af', 'loudnorm=I=-16:TP=-1.5', '-c:a', 'libmp3lame', '-b:a', '160k', out], check=True)
    os.remove(wav); print('ok →', out)
