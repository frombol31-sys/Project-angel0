#!/usr/bin/env bash
# Copies the finished games into trilogy/ so the menu can launch them from the
# same site (they share localStorage, which is how the menu knows what has been
# completed). Зацепер and Конечная are built from zaceper/ and konechnaya/ on
# this branch (both with English, shared/i18n.js + shared/en.js); Gore Zone comes
# from its branch. To take a newer Зацепер from its branch, copy its train-surfer/src
# into zaceper/src and wrap new Russian strings in TR(...) (see shared/i18n.js). Every copy is made to work offline: Google
# Fonts links point at trilogy/fonts, Gore Zone loads its local three.js.
set -euo pipefail
cd "$(dirname "$0")/.."
GOREZONE_BRANCH=claude/mobile-goreboks-game-c3asxq
git fetch origin "$GOREZONE_BRANCH"

rm -rf trilogy/zaceper trilogy/gorezone trilogy/konechnaya
mkdir -p trilogy/zaceper trilogy/gorezone trilogy/konechnaya
git archive "origin/$GOREZONE_BRANCH" game | tar -x -C trilogy/gorezone --strip-components=1
rm -f trilogy/gorezone/README.md trilogy/gorezone/index2d.html
# Gore Zone в трилогии — всегда в редакции для Google Play (её флаг GZ_PLAY): без самоубийства,
# детей и подростков нельзя убить (их только сбивает с ног, без крови). Остальное как в игре.
sed -i 's#<head>#<head>\n<script>window.GZ_PLAY = 1;</script>#' trilogy/gorezone/index.html
grep -q 'window.GZ_PLAY = 1' trilogy/gorezone/index.html || { echo "GZ_PLAY не вставлен" >&2; exit 1; }

for g in zaceper konechnaya; do
  (cd $g && { [ -d node_modules ] || npm ci --silent; } && node build.mjs)
  cp $g/dist/index.html trilogy/$g/index.html
done
# 3D-катсцены между частями — на движке «Конечной»
node cutscenes/build.mjs && mkdir -p trilogy/cutscenes && cp cutscenes/dist/index.html trilogy/cutscenes/index.html

# офлайн: шрифты из trilogy/fonts вместо Google Fonts, three.js без CDN
for f in trilogy/zaceper/index.html trilogy/konechnaya/index.html; do
  sed -i -e '/<link rel="preconnect" href="https:\/\/fonts.g/d' \
         -e 's#<link href="https://fonts.googleapis.com/css2?[^"]*" rel="stylesheet">#<link href="../fonts/fonts.css" rel="stylesheet">#' "$f"
done
sed -i -e '\#<script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/[^"]*"></script>#d' \
       -e "s#<script>if (!window.THREE) document.write('<script src=\"three.min.js\"><\\\\/script>');</script>#<script src=\"three.min.js\"></script>#" \
       trilogy/gorezone/index.html
if grep -l 'fonts.googleapis\|cdnjs' trilogy/zaceper/index.html trilogy/konechnaya/index.html trilogy/gorezone/index.html; then
  echo "В копиях остались ссылки в интернет" >&2; exit 1
fi

echo "Зацепер:  $(git log -1 --format='%h %s' -- zaceper)"
echo "Конечная: $(git log -1 --format='%h %s' -- konechnaya)"
echo "Gore Zone: $(git log -1 --format='%h %s' "origin/$GOREZONE_BRANCH")"
