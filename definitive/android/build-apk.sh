#!/usr/bin/env bash
# APK «AI PROTOCOL — Трилогия · Definitive Edition» без Gradle: aapt + javac + dx + zipalign + apksigner
# (пакеты Ubuntu: android-sdk-platform-23 aapt apksigner zipalign dalvik-exchange, JDK 17+).
# Внутрь кладётся весь сайт trilogy/ (меню + три игры), сначала запусти trilogy/sync-games.sh.
set -euo pipefail
cd "$(dirname "$0")"
ROOT=$(cd ../.. && pwd)
JAR=/usr/lib/android-sdk/platforms/android-23/android.jar
OUT=${OUT:-$ROOT/definitive/release}
B=build
rm -rf $B && mkdir -p $B/res $B/assets/site $B/gen $B/obj "$OUT"
cp -r res/. $B/res/
for d in mdpi hdpi xhdpi xxhdpi xxxhdpi; do mkdir -p $B/res/mipmap-$d; cp ../icon/ic_$d.png $B/res/mipmap-$d/ic_launcher.png; done
(cd "$ROOT/trilogy" && tar -c --exclude='*.sh' --exclude='README.md' --exclude='privacy.html' --exclude='sw.js' --exclude='manifest.json' .) | tar -x -C $B/assets/site
# aapt пропускает файлы и папки, начинающиеся с «_» и «.», — проверяем, что всё на месте
for f in index.html zaceper/index.html konechnaya/index.html gorezone/index.html gorezone/three.min.js fonts/fonts.css; do [ -f "$B/assets/site/$f" ] || { echo "нет $f" >&2; exit 1; }; done
aapt package -f -0 woff2 -0 png -M AndroidManifest.xml -S $B/res -A $B/assets -I $JAR -J $B/gen -F $B/app.unsigned.apk
javac -nowarn --release 8 -encoding UTF-8 -classpath $JAR -d $B/obj $(find src $B/gen -name '*.java') 2>&1 | grep -v "warning\|^Note\|options\|Picked up" || true
[ -f $B/obj/com/aiprotocol/trilogy/MainActivity.class ] || { echo "javac не собрал MainActivity" >&2; exit 1; }
dalvik-exchange --dex --output=$B/classes.dex $B/obj
(cd $B && aapt add app.unsigned.apk classes.dex >/dev/null)
zipalign -f 4 $B/app.unsigned.apk $B/app.aligned.apk
KS=${KEYSTORE:-$HOME/.aiprotocol-trilogy.jks}
if [ ! -f "$KS" ]; then
  keytool -genkeypair -keystore "$KS" -storepass trilogy -keypass trilogy -alias trilogy -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=AI PROTOCOL" >/dev/null 2>&1
fi
apksigner sign --ks "$KS" --ks-pass pass:trilogy --key-pass pass:trilogy --ks-key-alias trilogy --out "$OUT/AIProtocol-Trilogy-DE.apk" $B/app.aligned.apk
rm -f "$OUT/AIProtocol-Trilogy-DE.apk.idsig"
apksigner verify --print-certs "$OUT/AIProtocol-Trilogy-DE.apk" | head -1
rm -rf $B
ls -l "$OUT/AIProtocol-Trilogy-DE.apk"
