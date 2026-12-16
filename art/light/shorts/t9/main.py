import os, re, sys, json, hashlib, subprocess, wave, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from draw import *
import story

FPS = 30
SR = 44100
HERE = os.path.dirname(os.path.abspath(__file__))
AUD = os.path.join(HERE, 'audio'); os.makedirs(AUD, exist_ok=True)
VOICE = os.environ.get('VOICE', 'aleksandr-hq')
TEMPO = float(os.environ.get('TEMPO', '1.2'))
GAP = 0.18
HEAD = 0.25


def tts_text(s, opts):
    if 'tts' in opts:
        return opts['tts']
    s = s.replace('*', '')
    s = s.replace('Т9', 'Т-девять')
    return s


def synth(text):
    h = hashlib.md5((VOICE + str(TEMPO) + text).encode()).hexdigest()[:12]
    out = os.path.join(AUD, h + '.wav')
    if not os.path.exists(out):
        raw = out + '.raw.wav'
        subprocess.run(['RHVoice-test', '-p', VOICE, '-o', raw], input=text.encode(), check=True)
        af = ('silenceremove=start_periods=1:start_threshold=-42dB,areverse,'
              'silenceremove=start_periods=1:start_threshold=-42dB,areverse,'
              f'atempo={TEMPO},aresample={SR}')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', raw, '-af', af, '-ac', '1', '-c:a', 'pcm_s16le', out],
                       check=True)
        os.remove(raw)
    with wave.open(out) as w:
        a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    return a


# ------------------------------------------------------------------ subtitles
def parse_words(s):
    out = []
    for raw in s.split():
        hl = '*' in raw
        out.append((raw.replace('*', ''), hl))
    return out


def chunks_of(words):
    ch, cur = [], []
    for w, hl in words:
        cur.append((w, hl))
        txt = ' '.join(x for x, _ in cur)
        real = sum(1 for x, _ in cur if len(x.strip('«».,!?…:')) > 3)
        if real >= 2 or len(txt) >= 14 or re.search(r'[.!?…:]»?$', w):
            ch.append(cur); cur = []
    if cur:
        if ch and len(cur) == 1 and len(cur[0][0]) <= 3:
            ch[-1] += cur
        else:
            ch.append(cur)
    return ch


class SceneT:
    def __init__(self, d):
        self.__dict__.update(d)

    def w(self, i, sub):
        sub = sub.lower()
        for c in self.chunks[i]:
            if any(sub in w.lower() for w, _ in c['words']):
                return c['t0']
        raise KeyError((self.name, i, sub))


def build_timeline():
    scenes, subs, voice = [], [], []
    t = HEAD
    chip = None
    for sd in story.SCENES:
        L, E, CH = [], [], []
        start = t
        for (txt, opts) in sd['lines']:
            a = synth(tts_text(txt, opts))
            d = len(a) / SR
            voice.append((t, a))
            L.append(t - start); E.append(t + d - start)
            words = parse_words(txt)
            chs = chunks_of(words)
            wts = [sum(len(w) for w, _ in c) + 2 + (3 if re.search(r'[.!?…,:]', c[-1][0]) else 0) for c in chs]
            tot = sum(wts)
            acc = 0
            lc = []
            for c, wt in zip(chs, wts):
                c0 = t + d * acc / tot
                acc += wt
                lc.append(dict(t0=c0 - start, words=c))
                subs.append(dict(t0=c0, words=c))
            CH.append(lc)
            t += d + GAP + opts.get('pause', 0)
        t += 0.15
        if sd['chip'] is not None:
            chip = sd['chip']
        if sd['name'] in ('hook', 'outro'):
            chip_here = None
        else:
            chip_here = chip
        S = SceneT(dict(name=sd['name'], start=start, dur=t - start, L=L, end=E, chunks=CH, draw=sd['draw'],
                        zoom=sd['zoom'], focus=sd['focus'], chip=chip_here))
        S.sd = sd
        S.cuts = [0.0] + sd['cuts'](S)
        S.sfx = [(start + a, k) for a, k in sd['sfx'](S)] + [(start + c, 'whoosh') for c in [0.0] if start > HEAD + 0.1]
        scenes.append(S)
    for i, s in enumerate(subs):
        s['t1'] = subs[i + 1]['t0'] if i + 1 < len(subs) else t
    total = t + 0.4
    if os.environ.get('EXT_VOICE'):
        return remap(scenes)
    return scenes, subs, voice, total


def remap(scenes):
    path = os.environ['EXT_VOICE']
    mp = json.load(open(os.path.join(os.path.dirname(path), 'map.json')))
    on = np.array(mp['onsets'])
    f = lambda x: float(np.interp(x, mp['ref'], mp['ext']))

    def snap(x):
        if len(on):
            j = np.argmin(np.abs(on - x))
            if abs(on[j] - x) < 0.3:
                return float(on[j]) - 0.03
        return x
    # new absolute times
    absL, absE, absC = [], [], []
    for S in scenes:
        Ls = [snap(f(S.start + l)) for l in S.L]
        Es = [max(a + 0.2, f(S.start + e)) for a, e in zip(Ls, S.end)]
        Cs = []
        for li, lc in enumerate(S.chunks):
            row = []
            for ci, c in enumerate(lc):
                x = Ls[li] if ci == 0 else min(max(f(S.start + c['t0']), Ls[li]), Es[li] - 0.1)
                row.append(x)
            Cs.append(row)
        absL.append(Ls); absE.append(Es); absC.append(Cs)
    ext_dur = mp['ext_dur']
    starts = [max(0.0, Ls[0] - 0.08) for Ls in absL]
    starts[0] = 0.0
    total = ext_dur + 1.2
    subs = []
    for i, S in enumerate(scenes):
        st = starts[i]
        S.start = st
        S.dur = (starts[i + 1] if i + 1 < len(scenes) else total) - st
        S.L = [x - st for x in absL[i]]
        S.end = [x - st for x in absE[i]]
        for li, lc in enumerate(S.chunks):
            for ci, c in enumerate(lc):
                c['t0'] = absC[i][li][ci] - st
                subs.append(dict(t0=absC[i][li][ci], words=c['words'], lend=absE[i][li]))
        S.cuts = [0.0] + S.sd['cuts'](S)
        S.sfx = [(st + a, k) for a, k in S.sd['sfx'](S)] + ([(st, 'whoosh')] if i else [])
    for i, s in enumerate(subs):
        nxt = subs[i + 1]['t0'] if i + 1 < len(subs) else total
        s['t1'] = nxt if nxt - s['lend'] < 0.6 else s['lend'] + 0.3
    a, _sr = None, None
    with wave.open(path) as w:
        a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    return scenes, subs, [(0.0, a)], total


# ------------------------------------------------------------------ subtitle drawing
SUB_Y = 1590
SUB_SIZE = 86


def draw_sub(ctx, s, t):
    words = [(w.upper(), hl) for w, hl in s['words']]
    k = pop(t, s['t0'], 0.18)
    k = 0.82 + 0.18 * k
    setfont(ctx, SUB_SIZE, FONT_B)
    sp = SUB_SIZE * 0.28
    ws = [ctx.text_extents(w).x_advance for w, _ in words]
    rows = [[0]]
    for i in range(1, len(words)):
        cur = sum(ws[j] for j in rows[-1]) + sp * len(rows[-1]) + ws[i]
        if cur > 960:
            rows.append([i])
        else:
            rows[-1].append(i)
    with tf(ctx, 540, SUB_Y, k):
        for ri, row in enumerate(rows):
            total = sum(ws[j] for j in row) + sp * (len(row) - 1)
            x = -total / 2
            y = (ri - (len(rows) - 1) / 2) * SUB_SIZE * 1.1
            for j in row:
                w, hl = words[j]
                text(ctx, w, x, y, SUB_SIZE, C['yellow'] if hl else C['white'], FONT_B, align='l',
                     stroke=18, scol=OUT)
                x += ws[j] + sp


# ------------------------------------------------------------------ frame render
def render_frame(ctx, t, scenes, subs):
    S = scenes[-1]
    for sc in scenes:
        if sc.start <= t < sc.start + sc.dur:
            S = sc
            break
    if t < scenes[0].start:
        S = scenes[0]
    lt = t - S.start
    ctx.save()
    z0, z1 = S.zoom
    z = z0 + (z1 - z0) * ease_in_out(clamp(lt / S.dur))
    last_cut = max(c for c in S.cuts if c <= lt) if any(c <= lt for c in S.cuts) else 0
    z *= 1 + 0.05 * (1 - ease_out(lin(lt, last_cut, last_cut + 0.3)))
    fx, fy = S.focus
    ctx.translate(fx, fy); ctx.scale(z, z); ctx.translate(-fx, -fy)
    S.draw(ctx, lt, S)
    ctx.restore()
    if S.chip:
        chip(ctx, S.chip)
    for s in subs:
        if s['t0'] <= t < s['t1']:
            draw_sub(ctx, s, t)
            break


def render_range(a, b, path, scenes, subs):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}',
                          '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '19',
                          '-pix_fmt', 'yuv420p', path], stdin=subprocess.PIPE)
    for f in range(a, b):
        ctx.save()
        ctx.set_source_rgb(1, 1, 1); ctx.paint()
        render_frame(ctx, f / FPS, scenes, subs)
        ctx.restore()
        surf.flush()
        p.stdin.write(bytes(surf.get_data()))
    p.stdin.close(); p.wait()


# ------------------------------------------------------------------ audio
def env(n, a=0.005, d=4.0):
    t = np.arange(n) / SR
    return np.minimum(1, t / a) * np.exp(-t * d)


def tone(f, dur, d=4.0, harm=(1, .5, .25, .12)):
    n = int(dur * SR); t = np.arange(n) / SR
    s = sum(h * np.sin(2 * np.pi * f * (k + 1) * t) for k, h in enumerate(harm))
    return s * env(n, d=d)


def lowpass(x, k):
    return np.convolve(x, np.ones(k) / k, mode='same')


rng = np.random.default_rng(1)


def sfx_wave(kind):
    if kind == 'ding':
        return 0.35 * (tone(1568, 0.7, 6, (1, .3)) + 0.7 * np.pad(tone(2093, 0.6, 6, (1, .3)), (int(.07 * SR), SR))[:len(tone(1568, 0.7, 6, (1, .3)))])
    if kind == 'pop':
        n = int(0.1 * SR); t = np.arange(n) / SR
        f = 900 - 6000 * t
        return 0.5 * np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.002, 35)
    if kind == 'boing':
        n = int(0.35 * SR); t = np.arange(n) / SR
        f = 180 + 260 * np.abs(np.sin(t * 30)) * np.exp(-t * 6)
        return 0.45 * np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.003, 9)
    if kind == 'whoosh':
        n = int(0.4 * SR); t = np.arange(n) / SR
        x = lowpass(rng.standard_normal(n), 12) - lowpass(rng.standard_normal(n), 80)
        return 0.35 * x * np.sin(np.pi * t / 0.4) ** 2
    if kind == 'siren':
        n = int(2.6 * SR); t = np.arange(n) / SR
        f = np.where((t * 2.6).astype(int) % 2 == 0, 660, 880)
        return 0.12 * np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * np.minimum(1, (2.6 - t) * 2) * np.minimum(1, t * 8)
    if kind == 'type':
        n = int(1.0 * SR); out = np.zeros(n)
        for i in range(9):
            s0 = int((i * 0.11 + rng.uniform(0, .03)) * SR)
            c = rng.standard_normal(int(.02 * SR)) * env(int(.02 * SR), 0.001, 200)
            out[s0:s0 + len(c)] += 0.3 * c
        return out
    if kind == 'thud':
        n = int(0.4 * SR); t = np.arange(n) / SR
        return 0.8 * np.sin(2 * np.pi * (90 - 60 * t) * t) * env(n, 0.002, 12) + 0.25 * lowpass(rng.standard_normal(n), 6) * env(n, 0.001, 30)
    if kind == 'beep':
        return 0.2 * np.sign(np.sin(2 * np.pi * 1800 * np.arange(int(.14 * SR)) / SR)) * env(int(.14 * SR), 0.002, 3)
    if kind == 'chime':
        return 0.3 * np.concatenate([tone(988, .35, 5, (1, .2)), tone(784, .6, 5, (1, .2))])
    if kind == 'boo':
        n = int(0.9 * SR); t = np.arange(n) / SR
        f = 300 + 60 * np.sin(t * 25)
        return 0.18 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / 0.9)
    if kind == 'tick':
        return 0.3 * tone(1200, 0.15, 25, (1,))
    if kind == 'rumble':
        n = int(3.0 * SR); t = np.arange(n) / SR
        return 0.6 * lowpass(rng.standard_normal(n), 60) * np.minimum(1, t * 3) * np.minimum(1, (3 - t))
    if kind == 'fail':
        out = []
        for f, d in ((392, .35), (370, .35), (349, .35), (330, 1.0)):
            n = int(d * SR); t = np.arange(n) / SR
            w = np.sin(2 * np.pi * f * (1 + 0.01 * np.sin(t * 30)) * t)
            out.append(0.25 * (w + 0.3 * np.sign(w)) * np.minimum(1, t * 30) * np.minimum(1, (d - t) * 10))
        return np.concatenate(out)
    if kind == 'sing':
        out = np.zeros(int(2.4 * SR))
        for i, f in enumerate((523, 659, 784, 659, 523, 784)):
            s0 = int(i * 0.38 * SR)
            n = int(0.38 * SR); t = np.arange(n) / SR
            w = np.sin(2 * np.pi * f * t + 0.3 * np.sin(2 * np.pi * 5 * t)) * np.minimum(1, t * 20) * np.minimum(1, (0.38 - t) * 20)
            out[s0:s0 + n] += 0.12 * w
        return out
    if kind == 'brake':
        n = int(0.8 * SR); t = np.arange(n) / SR
        return 0.08 * np.sin(2 * np.pi * (2400 + 200 * np.sin(t * 40)) * t) * np.sin(np.pi * t / 0.8)
    if kind == 'trumpet':
        n = int(1.0 * SR); t = np.arange(n) / SR
        f = 420 + 180 * np.minimum(1, t * 5) - 80 * t
        w = np.sin(2 * np.pi * np.cumsum(f) / SR)
        w = np.tanh(3 * w)
        return 0.3 * w * np.minimum(1, t * 15) * np.minimum(1, (1 - t) * 4)
    return np.zeros(1)


def music(total):
    n = int(total * SR)
    out = np.zeros(n + SR * 2)
    bpm = 104
    beat = 60 / bpm
    prog = [(57, 60, 64), (53, 57, 60), (48, 52, 55), (55, 59, 62)]  # Am F C G
    mf = lambda m: 440 * 2 ** ((m - 69) / 12)
    step = beat / 2
    i = 0
    while i * step < total:
        bar = int(i * step / (beat * 4))
        ch = prog[bar % 4]
        s0 = int(i * step * SR)
        note = ch[[0, 1, 2, 1, 0, 2, 1, 2][i % 8]] + 12
        w = tone(mf(note), 0.5, 7, (1, .4, .2, .1)) * 0.11
        out[s0:s0 + len(w)] += w
        if i % 4 == 0:
            b = tone(mf(ch[0] - 12), 0.9, 3, (1, .3)) * 0.16
            out[s0:s0 + len(b)] += b
        if i % 2 == 1:
            c = rng.standard_normal(int(.04 * SR)) * env(int(.04 * SR), 0.001, 90) * 0.04
            out[s0:s0 + len(c)] += c - np.concatenate([[0], c[:-1]])
        if i % 8 == 0:
            kk = np.sin(2 * np.pi * (110 - 400 * np.arange(int(.15 * SR)) / SR) * np.arange(int(.15 * SR)) / SR)
            out[s0:s0 + len(kk)] += 0.18 * kk * env(len(kk), 0.001, 20)
        i += 1
    out = out[:n]
    fade = np.ones(n); fl = int(1.5 * SR); fade[-fl:] = np.linspace(1, 0, fl)
    return out * fade


def build_audio(scenes, voice, total, path):
    n = int(total * SR) + SR
    v = np.zeros(n); fx = np.zeros(n)
    for t0, a in voice:
        s = int(t0 * SR); v[s:s + len(a)] += a[:n - s]
    pk = np.max(np.abs(v)) or 1
    v *= 0.9 / pk
    for S in scenes:
        for t0, k in S.sfx:
            w = sfx_wave(k)
            s = int(t0 * SR)
            fx[s:s + len(w)] += w[:max(0, n - s)]
    m = music(total)
    mm = np.zeros(n); mm[:len(m)] = m
    # duck music under voice
    venv = lowpass(np.abs(v), 2000)
    duck = 1 - 0.45 * np.clip(venv / 0.08, 0, 1)
    mix = v + 0.55 * fx + 0.7 * mm * duck
    mix = np.tanh(mix * 1.1) * 0.95
    mix = mix[:int(total * SR)]
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((mix * 32767).astype(np.int16).tobytes())


if __name__ == '__main__':
    import multiprocessing as mp
    scenes, subs, voice, total = build_timeline()
    print('total %.1fs, scenes:' % total, ', '.join('%s %.1f' % (s.name, s.dur) for s in scenes))
    mode = sys.argv[1] if len(sys.argv) > 1 else 'full'
    out_dir = os.path.join(HERE, 'out'); os.makedirs(out_dir, exist_ok=True)
    if mode == 'stills':
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        ctx = cairo.Context(surf)
        times = [float(x) for x in sys.argv[2:]] if len(sys.argv) > 2 else \
            [s.start + s.dur * f for s in scenes for f in (0.35, 0.85)]
        for i, tt in enumerate(times):
            ctx.save(); ctx.set_source_rgb(1, 1, 1); ctx.paint(); render_frame(ctx, tt, scenes, subs); ctx.restore()
            surf.write_to_png(os.path.join(out_dir, 'still_%02d.png' % i))
        sys.exit()
    build_audio(scenes, voice, total, os.path.join(out_dir, 'mix.wav'))
    nf = int(total * FPS)
    k = int(os.environ.get('JOBS', '4'))
    bounds = [(nf * i // k, nf * (i + 1) // k) for i in range(k)]
    segs = [os.path.join(out_dir, 'seg%d.mp4' % i) for i in range(k)]
    ps = [mp.Process(target=render_range, args=(a, b, p, scenes, subs)) for (a, b), p in zip(bounds, segs)]
    [p.start() for p in ps]; [p.join() for p in ps]
    lst = os.path.join(out_dir, 'list.txt')
    open(lst, 'w').write(''.join("file '%s'\n" % p for p in segs))
    final = os.path.join(out_dir, 't9_video.mp4')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-i',
                    os.path.join(out_dir, 'mix.wav'), '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest',
                    '-movflags', '+faststart', final], check=True)
    print('done', final)
