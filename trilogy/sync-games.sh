#!/usr/bin/env bash
# Copies the finished games into trilogy/ so the menu can launch them from the
# same site (they share localStorage, which is how the menu knows what has been
# completed). Зацепер and Gore Zone come from their branches, Конечная is built
# from konechnaya/ on this branch. Every copy is made to work offline: Google
# Fonts links point at trilogy/fonts, Gore Zone loads its local three.js.
set -euo pipefail
cd "$(dirname "$0")/.."
ZACEPER_BRANCH=claude/serene-mccarthy-krycc3
GOREZONE_BRANCH=claude/mobile-goreboks-game-c3asxq
git fetch origin "$ZACEPER_BRANCH" "$GOREZONE_BRANCH"

rm -rf trilogy/zaceper trilogy/gorezone trilogy/konechnaya
mkdir -p trilogy/zaceper trilogy/gorezone trilogy/konechnaya
git show "origin/$ZACEPER_BRANCH:train-surfer/dist/index.html" > trilogy/zaceper/index.html
git archive "origin/$GOREZONE_BRANCH" game | tar -x -C trilogy/gorezone --strip-components=1
rm -f trilogy/gorezone/README.md trilogy/gorezone/index2d.html

(cd konechnaya && { [ -d node_modules ] || npm ci --silent; } && node build.mjs)
cp konechnaya/dist/index.html trilogy/konechnaya/index.html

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

echo "Зацепер:  $(git log -1 --format='%h %s' "origin/$ZACEPER_BRANCH")"
echo "Конечная: $(git log -1 --format='%h %s' -- konechnaya)"
echo "Gore Zone: $(git log -1 --format='%h %s' "origin/$GOREZONE_BRANCH")"
