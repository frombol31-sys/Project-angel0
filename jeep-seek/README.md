# Джип Сик — DOORS Super Hard Mode (короткий ролик)

Вертикальное видео 720×1280, 41 сек, 30 fps. Сюжет по мотивам ролика «Сик уже близко»,
но вместо Сика — Джип Сик, режим Super Hard Mode, бананы на полу и пять дверей вместо трёх.

- `jeep_seek_super_hard.mp4` — готовое видео (субтитры вшиты, звуковые эффекты без озвучки)
- `subtitles.srt` — тайминги реплик для записи озвучки
- `anim.html` — анимация (открыть в браузере = превью). Реплики и тайминги в массиве `CAPS`
- `render.js` — рендер: `node render.js video_silent.mp4`
- `sfx.py` — синтез звуковых эффектов → `sfx.wav`

Сборка с озвучкой (voice.mp3):
    ffmpeg -i video_silent.mp4 -i sfx.wav -i voice.mp3 -filter_complex "[1]volume=0.5[a];[a][2]amix=2:duration=first[m]" -map 0:v -map "[m]" -c:v copy -c:a aac out.mp4
