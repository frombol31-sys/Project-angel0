"""Cold open: rapid montage of the punchlines, then the main video."""
import os, sys, wave, subprocess
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import main
from main import *

scenes, subs, voice, total = main.build_timeline()
SC = {s.name: s for s in scenes}


def chunk_clip(scene, line, word, pre=-0.01, post=0.12, maxlen=0.95):
    S = SC[scene]
    lc = S.chunks[line]
    for i, c in enumerate(lc):
        if any(word.lower() in w.lower() for w, _ in c['words']):
            a = S.start + c['t0'] - pre
            b = S.start + (lc[i + 1]['t0'] if i + 1 < len(lc) else S.end[line]) + post
            return a, min(b, a + maxlen)
    raise KeyError(word)


CLIPS = [chunk_clip('amb', 0, 'скорая'),
         chunk_clip('metro', 4, 'медведи'),
         chunk_clip('rocket', 7, 'Пусть'),
         chunk_clip('wake', 3, 'слон', pre=0.0)]
# elephant should already be out of the blanket in the last clip
a, b = CLIPS[3]
CLIPS[3] = (max(a, SC['wake'].start + SC['wake'].w(3, 'смотрит') + 0.45), b + 0.1)
print('clips', [(round(a, 2), round(b - a, 2)) for a, b in CLIPS])

VOFF = [0.0, 0.5, 0.0, 0.0]
CLIPSCENE = ['amb', 'metro', 'rocket', 'wake']
FLASH = 3  # frames of white flash at each cut
frames = []  # (clip_index, src_time, local_k)
for ci, (a, b) in enumerate(CLIPS):
    n = int(round((b - a) * FPS))
    for f in range(n):
        Sx = SC[CLIPSCENE[ci]]
        frames.append((ci, min(a + VOFF[ci] + f / FPS, Sx.start + Sx.dur - 0.05), f / n, f))
TL = len(frames) / FPS
print('teaser length %.2fs' % TL)

out = os.path.join(HERE, 'out')
# ---- video
surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
ctx = cairo.Context(surf)
seg = os.path.join(out, 'teaser.mp4')
p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}',
                      '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '19',
                      '-pix_fmt', 'yuv420p', seg], stdin=subprocess.PIPE)
for ci, ts, k, f in frames:
    ctx.save()
    ctx.set_source_rgb(1, 1, 1); ctx.paint()
    z = 1.0 + 0.16 * (1 - ease_out(min(1, k * 2.2)))
    sh = 14 * math.sin(f * 2.7) * max(0, 1 - f / 6)
    ctx.translate(540 + sh, 960 - sh * 0.6); ctx.scale(z, z); ctx.translate(-540, -960)
    render_frame(ctx, ts, scenes, subs)
    ctx.restore()
    if f < FLASH and ci > 0:
        ctx.set_source_rgba(1, 1, 1, 0.85 * (1 - f / FLASH)); ctx.paint()
    surf.flush()
    p.stdin.write(bytes(surf.get_data()))
p.stdin.close(); p.wait()

# ---- audio: voice+fx+music snippets from the existing mix, plus an impact on every cut
with wave.open(os.path.join(out, 'mix.wav')) as w:
    mix = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
parts = []
for a, b in CLIPS:
    n = int(round((b - a) * FPS)) * SR // FPS
    s = int(a * SR)
    x = mix[s:s + n].copy()
    fl = int(0.008 * SR)
    x[:fl] *= np.linspace(0, 1, fl); x[-fl:] *= np.linspace(1, 0, fl)
    nn = int(0.35 * SR); t = np.arange(nn) / SR
    hit = 0.55 * np.sin(2 * np.pi * (120 - 140 * t) * t) * np.exp(-t * 11)
    hit += 0.25 * main.lowpass(np.random.default_rng(len(parts)).standard_normal(nn), 4) * np.exp(-t * 28)
    x[:min(nn, len(x))] += hit[:len(x)]
    parts.append(x)
teaser_a = np.concatenate(parts)
full = np.concatenate([teaser_a, mix])
full = np.clip(full, -1, 1)
apath = os.path.join(out, 'mix_teaser.wav')
with wave.open(apath, 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((full * 32767).astype(np.int16).tobytes())

lst = os.path.join(out, 'list_t.txt')
open(lst, 'w').write("file '%s'\n" % seg + ''.join("file '%s'\n" % os.path.join(out, 'seg%d.mp4' % i)
                                                     for i in range(4)))
final = os.path.join(out, 't9_video_hook.mp4')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-i', apath,
                '-c:v', 'copy', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11', '-ar', '44100', '-c:a', 'aac', '-b:a',
                '192k', '-shortest', '-movflags', '+faststart', final], check=True)
print('done', final)
