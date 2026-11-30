"""Процедурные звуки (numpy/scipy): сирены, помехи, гул, сердцебиение и т.д."""
import numpy as np
from scipy.signal import butter, sosfilt

SR = 44100
rng = np.random.default_rng(7)


def _n(sec):
    return int(sec * SR)


def t_(sec):
    return np.arange(_n(sec)) / SR


def white(sec):
    return rng.standard_normal(_n(sec))


def brown(sec):
    x = np.cumsum(white(sec))
    x = hp(x, 15)
    return x / (np.abs(x).max() + 1e-9)


def lp(x, fc, order=4):
    return sosfilt(butter(order, fc, 'low', fs=SR, output='sos'), x)


def hp(x, fc, order=4):
    return sosfilt(butter(order, fc, 'high', fs=SR, output='sos'), x)


def bp(x, lo, hi, order=4):
    return sosfilt(butter(order, [lo, hi], 'band', fs=SR, output='sos'), x)


def rms_norm(x):
    return x / (np.sqrt(np.mean(x ** 2)) + 1e-9)


def peak_norm(x):
    return x / (np.abs(x).max() + 1e-9)


def fade(x, fi=0.5, fo=0.5):
    x = x.copy()
    a, b = min(_n(fi), len(x) // 2), min(_n(fo), len(x) // 2)
    if a:
        x[:a] *= np.linspace(0, 1, a)
    if b:
        x[-b:] *= np.linspace(1, 0, b)
    return x


def echo(x, taps=((0.13, .45), (0.29, .3), (0.47, .18))):
    y = x.copy()
    for d, g in taps:
        k = _n(d)
        y[k:] += g * x[:-k]
    return y


def decay(sec, tau):
    return np.exp(-t_(sec) / tau)


# ---------------------------------------------------------------- beds (RMS-норм.)

def drone(sec):
    t = t_(sec)
    x = (np.sin(2 * np.pi * 41.2 * t) + .7 * np.sin(2 * np.pi * 55 * t + 1) + .4 * np.sin(2 * np.pi * 82.4 * t))
    x *= 0.7 + 0.3 * np.sin(2 * np.pi * 0.07 * t)
    x += 0.8 * lp(brown(sec), 140)
    return rms_norm(x)


def siren(sec, far=True):
    t = t_(sec)
    f = 750 + 380 * np.sin(2 * np.pi * t / 3.6)
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(ph) + .35 * np.sin(2 * ph) + .15 * np.sin(3 * ph)
    if far:
        x = lp(x, 1600)
        x = echo(x)
    x *= 0.75 + 0.25 * np.sin(2 * np.pi * 0.05 * t)
    return rms_norm(x)


def alarm(sec, f1=1050, f2=1450, rate=3):
    t = t_(sec)
    f = np.where((t * rate).astype(int) % 2 == 0, f1, f2)
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sign(np.sin(ph)) * 0.6
    gate = ((t % 4.0) < 3.0).astype(float)
    x = lp(x * gate, 2500)
    x = echo(x, ((0.21, .5), (0.43, .3)))
    return rms_norm(x)


def static(sec):
    x = bp(white(sec), 700, 5000)
    t = t_(sec)
    x *= 0.6 + 0.4 * np.abs(np.sin(2 * np.pi * 0.7 * t + 3 * np.sin(2 * np.pi * 0.13 * t)))
    k = rng.integers(0, len(x), int(sec * 25))
    x[k] += rng.choice([-1, 1], len(k)) * 6
    return rms_norm(x)


def hum(sec):
    t = t_(sec)
    x = sum(a * np.sin(2 * np.pi * f * t) for f, a in ((100, 1), (200, .5), (300, .3), (400, .15)))
    x += 0.2 * bp(white(sec), 2000, 6000)
    return rms_norm(x)


def tunnel(sec):
    t = t_(sec)
    x = lp(brown(sec), 220) * 3 + 0.25 * np.sin(2 * np.pi * 50 * t)
    x *= 0.8 + 0.2 * np.sin(2 * np.pi * 0.04 * t)
    return rms_norm(x)


def wind(sec):
    t = t_(sec)
    x = bp(brown(sec), 80, 900)
    x *= 0.5 + 0.5 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.08 * t + 2 * np.sin(2 * np.pi * 0.031 * t)))
    return rms_norm(x)


def murmur(sec, voices=10):
    x = np.zeros(_n(sec))
    t = t_(sec)
    for _ in range(voices):
        lo = rng.uniform(250, 600)
        band = bp(white(sec), lo, lo * 2.2)
        rate = rng.uniform(2.5, 5.5)
        am = np.clip(np.sin(2 * np.pi * rate * t + rng.uniform(0, 6)) + rng.uniform(-.3, .3), 0, None)
        am *= np.clip(np.sin(2 * np.pi * rng.uniform(.05, .2) * t + rng.uniform(0, 6)), .1, None)
        x += band * am
    return rms_norm(echo(x))


def ticks(sec, period=1.0):
    x = np.zeros(_n(sec))
    clk = hp(white(0.012), 2500) * decay(0.012, 0.003)
    i = 0
    for s in np.arange(0, sec - 0.02, period):
        k = _n(s)
        x[k:k + len(clk)] += clk * (1 if i % 2 else .7)
        i += 1
    return rms_norm(x)


def heartbeat(sec, period=0.85):
    x = np.zeros(_n(sec))
    th = np.sin(2 * np.pi * 52 * t_(0.18)) * decay(0.18, 0.05)
    for s in np.arange(0, sec - 0.5, period):
        for off, g in ((0, 1), (0.27, .7)):
            k = _n(s + off)
            x[k:k + len(th)] += g * th
    return rms_norm(x)


def footsteps(sec, rate=1.8, people=1):
    x = np.zeros(_n(sec))
    st = lp(white(0.09), 500) * decay(0.09, 0.02) + 0.3 * bp(white(0.09), 1500, 4000) * decay(0.09, 0.008)
    for p in range(people):
        s = rng.uniform(0, 0.6)
        r = rate * rng.uniform(.85, 1.15)
        g = rng.uniform(.4, 1) if people > 1 else 1
        while s < sec - 0.1:
            k = _n(s)
            x[k:k + len(st)] += g * st
            s += 1 / r + rng.uniform(-.03, .03)
    return rms_norm(x)


def engine(sec):
    t = t_(sec)
    f = 42 + 6 * np.sin(2 * np.pi * 0.3 * t)
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = sum(np.sin(k * ph) / k for k in range(1, 9))
    x = lp(x, 350) * (0.8 + 0.2 * np.sin(2 * np.pi * 7 * t))
    return rms_norm(x)


def sizzle(sec):
    x = hp(white(sec), 3000)
    x *= 0.5 + 0.5 * np.abs(lp(white(sec), 8))
    k = rng.integers(0, len(x), int(sec * 60))
    x[k] += rng.choice([-1, 1], len(k)) * 5
    return rms_norm(x)


# ---------------------------------------------------------------- hits (peak-норм.)

def boom(sec=3.0):
    t = t_(sec)
    f = 35 + 60 * np.exp(-t / 0.25)
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(ph) * decay(sec, 0.8) + 0.6 * lp(white(sec), 250) * decay(sec, 0.15)
    return peak_norm(x)


def whoosh(sec=0.9):
    t = t_(sec)
    env = np.sin(np.pi * t / sec) ** 2
    lo, hi = lp(white(sec), 600), bp(white(sec), 1500, 6000)
    m = t / sec
    x = (lo * (1 - m) + hi * m * 0.6) * env
    return peak_norm(x)


def crackle(sec=1.2):
    x = np.zeros(_n(sec))
    for _ in range(40):
        k = rng.integers(0, len(x) - 2000)
        L = rng.integers(200, 1500)
        seg = bp(white(L / SR + 0.001), 1000, 8000)[:L]
        x[k:k + len(seg)] += seg * rng.uniform(.3, 1)
    return peak_norm(x * decay(sec, sec / 2))


def rattle():
    x = np.zeros(_n(1.4))
    clk = bp(white(0.05), 800, 3500) * decay(0.05, 0.012) + 0.5 * lp(white(0.05), 300) * decay(0.05, 0.02)
    for s in (0, .07, .15, .22, .6, .67, .75, .83, .9):
        k = _n(s)
        x[k:k + len(clk)] += clk * rng.uniform(.6, 1)
    return peak_norm(echo(x, ((0.05, .3),)))


def glass(sec=1.5):
    t = t_(sec)
    x = 0.8 * hp(white(sec), 2500) * decay(sec, 0.06)
    for _ in range(10):
        x += np.sin(2 * np.pi * rng.uniform(2500, 7500) * t) * decay(sec, rng.uniform(.1, .4)) * .3
    return peak_norm(x)


def crash(sec=1.8):
    t = t_(sec)
    x = bp(white(sec), 300, 3000) * decay(sec, 0.35) + 0.8 * lp(white(sec), 200) * decay(sec, 0.1)
    for _ in range(6):
        x += 0.25 * np.sin(2 * np.pi * rng.uniform(300, 1500) * t) * decay(sec, rng.uniform(.2, .6))
    return peak_norm(x)


def glitch(sec=0.8):
    x = np.zeros(_n(sec))
    s = 0
    while s < sec - 0.05:
        L = rng.uniform(0.02, 0.08)
        tt = t_(L)
        seg = np.sign(np.sin(2 * np.pi * rng.uniform(100, 2500) * tt)) * rng.uniform(.3, 1)
        if rng.random() < .4:
            seg = white(L) * .7
        k = _n(s)
        seg = seg[:len(x) - k]
        x[k:k + len(seg)] += seg
        s += L
    return peak_norm(lp(x, 8000))


def tap(n=6, period=0.9):
    x = np.zeros(_n(n * period + .2))
    clk = bp(white(0.03), 1200, 5000) * decay(0.03, 0.006)
    for i in range(n):
        k = _n(i * period)
        x[k:k + len(clk)] += clk
    return peak_norm(echo(x, ((0.09, .35), (0.2, .2))))


def riser(sec=1.6):
    t = t_(sec)
    f = 80 * (12 ** (t / sec))
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = (np.sin(ph) + 0.5 * hp(white(sec), 2000) * (t / sec)) * (t / sec) ** 2
    return peak_norm(x)


def buzz(sec):
    t = t_(sec)
    x = np.sign(np.sin(2 * np.pi * 60 * t)) * 0.5 + np.sin(2 * np.pi * 120 * t)
    x = lp(x, 1800) * (0.7 + 0.3 * np.abs(np.sin(2 * np.pi * 9 * t)))
    return rms_norm(x)


CHORDS = [(110.0, 130.81, 164.81), (87.31, 110.0, 130.81), (73.42, 87.31, 110.0), (82.41, 103.83, 123.47)]  # Am F Dm E


def music(sec, chord_len=6.0):
    """Тёмный пэд (Am-F-Dm-E) с медленным пульсом."""
    n = _n(sec)
    x = np.zeros(n)
    t_all = np.arange(n) / SR
    k = 0
    s = 0.0
    while s < sec:
        L = chord_len + 1.5
        tt = t_(min(L, sec - s + 0.01))
        seg = np.zeros(len(tt))
        for f in CHORDS[k % 4]:
            for det in (0.997, 1.003):
                for h in range(1, 7):
                    seg += np.sin(2 * np.pi * f * det * h * tt + h) / h ** 1.3
        seg += 1.5 * np.sin(2 * np.pi * CHORDS[k % 4][0] / 2 * tt)
        seg = fade(lp(seg, 700), 1.5, 1.5)
        a = _n(s)
        b = min(n, a + len(seg))
        x[a:b] += seg[:b - a]
        s += chord_len
        k += 1
    pulse = np.sin(2 * np.pi * 48 * t_all) * np.exp(-((t_all % 1.5) / 0.09))
    x = rms_norm(x) + 0.5 * pulse
    return rms_norm(x)


def water(sec):
    """Журчание/капли воды."""
    x = bp(white(sec), 400, 3500)
    t = t_(sec)
    x *= 0.5 + 0.5 * np.abs(np.sin(2 * np.pi * 3.1 * t + 2 * np.sin(2 * np.pi * 0.7 * t)))
    return rms_norm(x)


def fire(sec):
    """Треск огня."""
    x = 0.6 * lp(brown(sec), 300)
    k = rng.integers(0, _n(sec), int(sec * 40))
    for i in k:
        L = int(rng.integers(60, 400))
        x[i:i + L] += bp(white(L / SR + 0.001), 1500, 7000)[:len(x[i:i + L])] * rng.uniform(.5, 2)
    return rms_norm(x)


def vibrate(sec=1.2):
    t = t_(sec)
    x = np.sin(2 * np.pi * 150 * t) * (np.sign(np.sin(2 * np.pi * 2.5 * t)) > 0)
    return peak_norm(lp(x, 600))


def rails(sec, period=1.15):
    """Стук колёс: низкий гул + «та-так» на стыках рельсов."""
    x = 0.8 * lp(brown(sec), 160)
    k1 = lp(white(0.06), 900) * decay(0.06, 0.012)
    for st in np.arange(0.2, sec - 0.5, period):
        for off, g in ((0, 1.0), (0.16, 0.8)):
            i = _n(st + off)
            x[i:i + len(k1)] += 4.0 * g * k1
    return rms_norm(x)


def horn(sec=0.7):
    """Клаксон клоуна: «пип-пип»."""
    x = np.zeros(_n(sec))
    for st, f in ((0.0, 520), (0.32, 600)):
        tt = t_(0.24)
        seg = np.sign(np.sin(2 * np.pi * f * tt)) * 0.6 + np.sin(2 * np.pi * f * 2 * tt) * 0.3
        seg = lp(seg, 3000) * np.sin(np.pi * tt / 0.24)
        i = _n(st)
        x[i:i + len(seg)] += seg
    return peak_norm(x)


def knock(n=3, period=0.35):
    x = np.zeros(_n(n * period + 0.3))
    k = lp(white(0.08), 700) * decay(0.08, 0.02) + 0.4 * bp(white(0.08), 1500, 3500) * decay(0.08, 0.01)
    for i in range(n):
        j = _n(i * period)
        x[j:j + len(k)] += k
    return peak_norm(echo(x, ((0.07, .25),)))
