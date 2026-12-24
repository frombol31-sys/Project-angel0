# Шортс: Что если Т9 срабатывал всегда

9:16, 1080×1920, ~2 мин. Рисовка — pycairo (без Chromium), звук и музыка — процедурные (numpy).

- `story.py` — сцены и текст (слова в `*звёздочках*` выделяются жёлтым в субтитрах)
- `draw.py` — персонажи, маскот Т9, фоны, эффект «Т9-исправления»
- `main.py` — таймлайн, субтитры, звук, рендер
- `align.py` — синхронизация озвучки с текстом (DTW по MFCC + паузы)
- `teaser.py` — резкий хук в начале (нарезка лучших моментов)
- `youtube.txt` — название и описание для YouTube

Сборка (нужны `pip install pycairo numpy librosa`, ffmpeg, шрифты Montserrat; для чернового голоса — RHVoice):

```
ffmpeg -i video/voice/voice.mp3 -ac 1 -ar 44100 ext/voice.wav
python3 align.py ext/voice.wav
EXT_VOICE=ext/voice.wav python3 main.py      # out/t9_video.mp4 (без хука)
EXT_VOICE=ext/voice.wav python3 teaser.py    # out/t9_video_hook.mp4 (с хуком)
```
