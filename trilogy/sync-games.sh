#!/usr/bin/env bash
# Copies the finished games from their branches into trilogy/ so the menu can
# launch them from the same site (they share localStorage, which is how the
# menu knows what has been completed).
set -euo pipefail
cd "$(dirname "$0")/.."
ZACEPER_BRANCH=claude/serene-mccarthy-krycc3
GOREZONE_BRANCH=claude/mobile-goreboks-game-c3asxq
git fetch origin "$ZACEPER_BRANCH" "$GOREZONE_BRANCH"

rm -rf trilogy/zaceper trilogy/gorezone
mkdir -p trilogy/zaceper trilogy/gorezone
git show "origin/$ZACEPER_BRANCH:train-surfer/dist/index.html" > trilogy/zaceper/index.html
git archive "origin/$GOREZONE_BRANCH" game | tar -x -C trilogy/gorezone --strip-components=1
rm -f trilogy/gorezone/README.md trilogy/gorezone/index2d.html
echo "Зацепер:  $(git log -1 --format='%h %s' "origin/$ZACEPER_BRANCH")"
echo "Gore Zone: $(git log -1 --format='%h %s' "origin/$GOREZONE_BRANCH")"
