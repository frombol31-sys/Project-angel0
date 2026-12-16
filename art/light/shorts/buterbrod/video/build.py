"""Шортс «Почему бутерброд падает маслом вниз» (бумажный стиль с 3D-объектами). Запуск из этой папки:
  python3 build.py          — тайминг, рендер кадров (3 потока), звук, сборка → out/video.mp4
  python3 build.py stills   — только пробные кадры (по одному на фразу) → out/stills
Нужно: node + playwright, three (`npm i three` рядом: ./node_modules/three), ffmpeg, numpy, scipy."""
import json, math, subprocess, sys
sh = lambda c: subprocess.run(c, shell=True, check=True)
sh('python3 align.py > /dev/null')
tl = json.load(open('timeline.json'))
if len(sys.argv) > 1 and sys.argv[1] == 'stills':
    ts = ','.join(f"{b['start'] + b['dur'] * .6:.2f}" for b in tl['beats'])
    sh(f'node render.cjs . stills out/stills {ts}'); sys.exit()
N = math.ceil(tl['total'] * 30); P = (N + 2) // 3
sh('rm -rf out/frames && mkdir -p out')
sh(' & '.join(f'node render.cjs . range out/frames {i * P} {(i + 1) * P} > out/render_{i}.log 2>&1' for i in range(3)) + ' & wait')
sh('python3 audio.py')
sh('ffmpeg -y -v error -framerate 30 -i out/frames/f_%05d.jpg -i out/audio.wav -c:v libx264 -preset slow -crf 24 -tune animation '
   '-pix_fmt yuv420p -af loudnorm=I=-14:TP=-1.5:LRA=11 -ar 44100 -c:a aac -b:a 160k -shortest -movflags +faststart out/video.mp4')
print('ok → out/video.mp4')
