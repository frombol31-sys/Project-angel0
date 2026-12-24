"""Звук: только голос + светлая музыка автора (voice/music.mp3) ×0.08, петля с кроссфейдом, без эффектов → out/audio.wav"""
import json, os, subprocess, numpy as np
from scipy.io import wavfile
SR = 44100
tl = json.load(open('timeline.json')); N = int(tl['total'] * SR)
rd = lambda f, ss=0: np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(ss), '-i', f, '-f', 's16le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True).stdout, np.int16).astype(np.float64) / 32768
m = rd('voice/music.mp3', .54); xf = 2 * SR; track = m.copy()
while len(track) < N:
    r = np.linspace(0, 1, xf); track[-xf:] = track[-xf:] * (1 - r) + m[:xf] * r; track = np.concatenate([track, m[xf:]])
mix = track[:N] / max(1e-9, np.abs(m).max()) * .08
fo = int(1.5 * SR); mix[-fo:] *= np.linspace(1, 0, fo)
voice = rd('voice/voice.mp3'); L = min(N, len(voice)); mix[:L] += voice[:L]
mix = mix / max(1e-9, np.abs(mix).max()) * .95
os.makedirs('out', exist_ok=True); wavfile.write('out/audio.wav', SR, (mix * 32767).astype(np.int16)); print('audio ok', round(len(mix) / SR, 2))
