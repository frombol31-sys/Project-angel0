#!/usr/bin/env bash
# Сборка установщика Windows: самостоятельное приложение (Electron) + игра, браузер не нужен.
# Нужны: nsis (makensis), node, unzip, curl. Движок скачивается один раз в .cache и проверяется по SHA256.
set -euo pipefail
cd "$(dirname "$0")"
ROOT=$(cd ../.. && pwd)
OUT="$ROOT/release"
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
STAGE=build/Zaceper
rm -rf build; mkdir -p "$STAGE"
unzip -q "$ZIP" -d "$STAGE"
# лишние языки интерфейса Chromium не нужны
find "$STAGE/locales" -name '*.pak' ! -name 'ru.pak' ! -name 'en-US.pak' -delete
rm -f "$STAGE/resources/default_app.asar"
mv "$STAGE/electron.exe" "$STAGE/Zaceper.exe"
mkdir -p "$STAGE/resources/app"
cp app/main.js app/package.json "$STAGE/resources/app/"
cp "$ROOT/dist/index.html" "$STAGE/resources/app/index.html"
cp ../icon/zaceper.ico "$STAGE/resources/app/zaceper.ico"
cp ../icon/zaceper.ico "$STAGE/zaceper.ico"
(cd "$ROOT" && node packaging/windows/setexe.mjs "packaging/windows/$STAGE/Zaceper.exe" packaging/icon/zaceper.ico "$VER")
makensis -V2 -DOUTDIR="$OUT" -DSTAGE="$STAGE" -DVER="$VER" installer.nsi
rm -rf build
ls -l "$OUT/Zaceper-Setup.exe"
