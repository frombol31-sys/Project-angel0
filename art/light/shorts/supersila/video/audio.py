"""Звук: только голос (музыку автор попросил убрать) → out/audio.wav"""
import json, os, subprocess, numpy as np
from scipy.io import wavfile
SR = 44100
tl = json.load(open('timeline.json')); N = int(tl['total'] * SR)
rd = lambda f, ss=0: np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(ss), '-i', f, '-f', 's16le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True).stdout, np.int16).astype(np.float64) / 32768
mix = np.zeros(N)

voice = rd('voice/voice.mp3'); L = min(N, len(voice)); mix[:L] += voice[:L]
mix = mix / max(1e-9, np.abs(mix).max()) * .95
os.makedirs('out', exist_ok=True); wavfile.write('out/audio.wav', SR, (mix * 32767).astype(np.int16)); print('audio ok', round(len(mix) / SR, 2))
