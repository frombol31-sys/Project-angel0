"""Звук: только голос (без музыки и эффектов) → out/audio.wav"""
import json, sys, subprocess, numpy as np
sys.path.insert(0, '../../../blind/video')
from sfx import SR
from scipy.io import wavfile
tl = json.load(open('timeline.json')); total = tl['total']; N = int(total * SR)
rd = lambda f, ss=0: np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(ss), '-i', f, '-f', 's16le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True).stdout, np.int16).astype(np.float64) / 32768
mix = np.zeros(N)  # автор попросил без музыки: только голос
voice = rd('voice/voice.mp3'); L = min(N, len(voice)); mix[:L] += voice[:L]
mix = mix / max(1e-9, np.abs(mix).max()) * .95
wavfile.write('out/audio.wav', SR, (mix * 32767).astype(np.int16)); print('audio ok', round(len(mix) / SR, 2))
