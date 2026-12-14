#!/usr/bin/env bash
# Сборка установщика Windows (пакет Ubuntu: nsis)
set -euo pipefail
cd "$(dirname "$0")"
OUT=$(cd ../.. && pwd)/release
mkdir -p "$OUT"
makensis -V2 -DOUTDIR="$OUT" launcher.nsi
makensis -V2 -DOUTDIR="$OUT" installer.nsi
rm -f "$OUT/Zaceper.exe"
ls -l "$OUT/Zaceper-Setup.exe"
