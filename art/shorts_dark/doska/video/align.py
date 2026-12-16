"""Тайминг: начала фраз выставлены вручную по паузам озвучки (STARTS), слова распределяются по отрезкам речи
внутри фразы (тонкий silencedetect) → timeline.json. Для нового mp3 — переснять STARTS по выводу silencedetect."""
import json, subprocess, re, sys
F = 'voice/voice.mp3'
STARTS = [0.0, 3.03, 4.85, 6.90, 8.38, 10.03, 11.78, 13.93, 18.01, 19.25, 22.79, 23.93, 26.20, 28.06, 31.34, 32.89, 35.95, 37.85, 41.13, 45.18]
out = subprocess.run(['ffmpeg', '-i', F, '-af', 'silencedetect=noise=-32dB:d=0.1', '-f', 'null', '-'], capture_output=True, text=True).stderr
ss = [float(x) for x in re.findall(r'silence_start: ([\d.]+)', out)]
se = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', out)]
dur = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', F]))
sil = list(zip(ss, se + [dur] * (len(ss) - len(se))))
lines = json.load(open('lines.json')); assert len(lines) == len(STARTS)
wt = lambda t: len(re.sub(r'[^\wа-яё]', '', t, flags=re.I)) + 2 * len(re.findall(r'[.,:!?…—]', t))
beats = []
for i, (k, t) in enumerate(lines):
    st = STARTS[i]; nx = STARTS[i + 1] if i + 1 < len(STARTS) else dur
    e = max([s0 for s0, s1 in sil if st + .2 < s0 < nx + .05] or [nx])  # end of speech before next phrase
    segs = []; a = st
    for s0, s1 in sil:
        if s0 > st + .05 and s1 < e - .05: segs.append((a, s0)); a = s1
    segs.append((a, e))
    words = t.split(); ww = [max(3, wt(x)) for x in words]; tw = sum(ww); sp = sum(b - a for a, b in segs)
    def at(x):
        for a, b in segs:
            if x <= b - a + 1e-6: return a + x
            x -= b - a
        return segs[-1][1]
    wl = []; acc = 0
    for x, q in zip(words, ww): wl.append([x, round(at(acc / tw * sp), 3), round(at((acc + q) / tw * sp), 3)]); acc += q
    beats.append(dict(key=k, text=t, start=round(st, 3), dur=round(nx - st, 3), words=wl))
OVR = {'letters': [(19.25, 19.67), (19.91, 20.39), (20.75, 21.03), (21.29, 21.70), (22.04, 22.24)]}
for b in beats:
    if b['key'] in OVR: b['words'] = [[w[0], *OVR[b['key']][i]] for i, w in enumerate(b['words'])]
for b in beats: print(f"{b['start']:7.2f} {b['dur']:5.2f} {b['key']:9s} {b['text'][:50]}")
json.dump(dict(total=round(dur + 0.4, 3), beats=beats), open('timeline.json', 'w'), ensure_ascii=False)
