#!/usr/bin/env bash
# Собирает артефакт claude.ai «AI PROTOCOL — Трилогия · Definitive Edition» в definitive/artifact/:
# меню + «Зацепер» + «Конечная» как файлы одной страницы (общий localStorage — прогресс и блокировки
# работают), Gore Zone — ссылкой на её собственный публичный артефакт. Шрифты — Google Fonts
# (их разрешает политика артефактов). Публикуется через publish_files.
set -euo pipefail
cd "$(dirname "$0")/.."
GZ_URL=${GZ_URL:-https://claude.ai/artifact/3gVWmCbFqeQnHp3U6Eikrp}
OUT=definitive/artifact
rm -rf "$OUT"; mkdir -p "$OUT/zaceper" "$OUT/konechnaya"
for g in zaceper konechnaya; do
  (cd $g && { [ -d node_modules ] || npm ci --silent; } && node build.mjs >/dev/null)
  cp $g/dist/index.html "$OUT/$g/index.html"
done
cp trilogy/icon-192.png "$OUT/icon-192.png"
mkdir -p "$OUT/art" && cp trilogy/art/*.jpg "$OUT/art/"
# катсцены: шрифты — Google Fonts, как и у меню артефакта
node cutscenes/build.mjs >/dev/null && mkdir -p "$OUT/cutscenes"
sed -e 's#<link rel="stylesheet" href="../fonts/fonts.css">#<link href="https://fonts.googleapis.com/css2?family=Oswald:wght@400;500;700\&family=Russo+One\&display=swap" rel="stylesheet">#' \
    -e '/gorezone\/fonts\/fonts.css/d' cutscenes/dist/index.html > "$OUT/cutscenes/index.html"

python3 - "$GZ_URL" <<'PY'
import sys
gz = sys.argv[1]
s = open('trilogy/index.html').read()
def rep(a, b):
    global s
    assert a in s, a
    s = s.replace(a, b, 1)
rep('<link rel="stylesheet" href="gorezone/fonts/fonts.css">',
    '<meta name="claude:search" content="Меню трилогии AI PROTOCOL из трёх игр одной железнодорожной линии: Зацепер (2014–2015), Конечная (2040–2041) и Gore Zone (2041). Следующая часть открывается после прохождения предыдущей. Тёмные постеры-карточки, русский и английский. AI PROTOCOL Trilogy Definitive Edition, train surfing games.">\n'
    '<link rel="preconnect" href="https://fonts.googleapis.com">\n'
    '<link href="https://fonts.googleapis.com/css2?family=Oswald:wght@400;500;700&family=Russo+One&family=Rubik+Wet+Paint&display=swap" rel="stylesheet">\n'
    f'<script>window.TRILOGY_GZ_HREF = {gz!r};</script>')
rep('<link rel="manifest" href="manifest.json">\n', '')
rep("if ('serviceWorker' in navigator && location.protocol === 'https:') { try { navigator.serviceWorker.register('sw.js').catch(() => {}); } catch (e) {} }", '')
open('definitive/artifact/index.html', 'w').write(s)
PY
ls -la "$OUT" "$OUT"/*/
