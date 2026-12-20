#!/usr/bin/env bash
# Установщик Windows «AI PROTOCOL — Трилогия · Definitive Edition»: своё приложение (Electron) + меню + три игры.
# Нужны: nsis (makensis), node, unzip, curl. Сначала trilogy/sync-games.sh. Electron скачивается один раз
# в .cache и проверяется по SHA256.
set -euo pipefail
cd "$(dirname "$0")"
ROOT=$(cd ../.. && pwd)
OUT=${OUT:-$ROOT/definitive/release}
EV=45.7.0
VER=$(grep -o '"version": "[^"]*"' app/package.json | cut -d'"' -f4)
CACHE=.cache; ZIP="$CACHE/electron-v$EV-win32-x64.zip"
mkdir -p "$OUT" "$CACHE"
if [ ! -f "$ZIP" ]; then
  curl -sSfL -o "$ZIP.part" "https://github.com/electron/electron/releases/download/v$EV/electron-v$EV-win32-x64.zip"
  curl -sSfL -o "$CACHE/SHASUMS256.txt" "https://github.com/electron/electron/releases/download/v$EV/SHASUMS256.txt"
  want=$(grep " \*\?electron-v$EV-win32-x64.zip$" "$CACHE/SHASUMS256.txt" | awk '{print $1}')
  got=$(sha256sum "$ZIP.part" | awk '{print $1}')
  [ "$want" = "$got" ] || { echo "Контрольная сумма Electron не совпала" >&2; rm -f "$ZIP.part"; exit 1; }
  mv "$ZIP.part" "$ZIP"
fi
[ -d node_modules/resedit ] || npm install --silent --no-audit --no-fund
STAGE=build/AIProtocolTrilogy
rm -rf build; mkdir -p "$STAGE"
unzip -q "$ZIP" -d "$STAGE"
find "$STAGE/locales" -name '*.pak' ! -name 'ru.pak' ! -name 'en-US.pak' -delete
rm -f "$STAGE/resources/default_app.asar"
mv "$STAGE/electron.exe" "$STAGE/AIProtocolTrilogy.exe"
mkdir -p "$STAGE/resources/app/site"
cp app/main.js app/package.json ../icon/trilogy.ico "$STAGE/resources/app/"
(cd "$ROOT/trilogy" && tar -c --exclude='*.sh' --exclude='README.md' --exclude='privacy.html' .) | tar -x -C "$STAGE/resources/app/site"
cp ../icon/trilogy.ico "$STAGE/trilogy.ico"
node setexe.mjs "$STAGE/AIProtocolTrilogy.exe" ../icon/trilogy.ico "$VER"
makensis -V2 -DOUTDIR="$OUT" -DSTAGE="$STAGE" -DVER="$VER" installer.nsi
rm -rf build
ls -l "$OUT/AIProtocol-Trilogy-DE-Setup.exe"
