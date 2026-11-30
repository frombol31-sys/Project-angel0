import sys, os, json, numpy as np, librosa, subprocess, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.pop('EXT_VOICE', None)
import main
scenes, subs, voice, total = main.build_timeline()
SR = main.SR
ref = np.zeros(int(total * SR) + SR)
for t0, a in voice:
    s = int(t0 * SR); ref[s:s + len(a)] += a
ext, _ = librosa.load(sys.argv[1], sr=SR, mono=True)
hop = 882  # 50 fps
def feat(x):
    m = librosa.feature.mfcc(y=x, sr=SR, n_mfcc=20, hop_length=hop, n_fft=2048)[1:]
    m = (m - m.mean(1, keepdims=True)) / (m.std(1, keepdims=True) + 1e-6)
    e = librosa.feature.rms(y=x, hop_length=hop)[0]
    e = (e > 0.02 * e.max()).astype(float) * 3
    return np.vstack([m, e[None, :m.shape[1]]])
A, B = feat(ref), feat(ext)
D, wp = librosa.sequence.dtw(X=A, Y=B, metric='cosine')
wp = wp[::-1]
rt = wp[:, 0] * hop / SR; et = wp[:, 1] * hop / SR
# monotone unique mapping
u, idx = np.unique(rt, return_index=True)
mp = dict(ref=u.tolist(), ext=[float(np.median(et[wp[:, 0] == k])) for k in wp[np.sort(idx), 0]][:len(u)])
# silence ends in ext (speech onsets)
out = subprocess.run(['ffmpeg', '-i', sys.argv[1], '-af', 'silencedetect=n=-38dB:d=0.2', '-f', 'null', '-'],
                     capture_output=True, text=True).stderr
mp['onsets'] = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', out)]
mp['ext_dur'] = len(ext) / SR
json.dump(mp, open(os.path.join(os.path.dirname(sys.argv[1]), 'map.json'), 'w'))
# diagnostics
f = lambda x: np.interp(x, mp['ref'], mp['ext'])
on = np.array(mp['onsets'])
starts = [S.start + l for S in scenes for l in S.L]
d = [np.min(np.abs(on - f(s))) if len(on) else 9 for s in starts]
print('lines', len(starts), 'onsets', len(on), 'within .3s:', sum(x < .3 for x in d), 'median err %.2f' % np.median(d))
for S in scenes:
    print(S.name, ['%.1f' % f(S.start + l) for l in S.L])
