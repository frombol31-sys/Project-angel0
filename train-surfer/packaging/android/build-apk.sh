#!/usr/bin/env bash
# Сборка APK без Gradle: aapt + javac + dx + zipalign + apksigner (пакеты Ubuntu:
# android-sdk-platform-23 aapt apksigner zipalign dalvik-exchange, JDK 17+).
set -euo pipefail
cd "$(dirname "$0")"
ROOT=$(cd ../.. && pwd)
JAR=/usr/lib/android-sdk/platforms/android-23/android.jar
OUT=${OUT:-$ROOT/release}
B=build
rm -rf $B && mkdir -p $B/res $B/assets $B/gen $B/obj "$OUT"
for d in mdpi hdpi xhdpi xxhdpi xxxhdpi; do mkdir -p $B/res/mipmap-$d; cp ../icon/ic_$d.png $B/res/mipmap-$d/ic_launcher.png; done
cp "$ROOT/dist/index.html" $B/assets/index.html
aapt package -f -M AndroidManifest.xml -S $B/res -A $B/assets -I $JAR -J $B/gen -F $B/app.unsigned.apk
javac -nowarn --release 8 -encoding UTF-8 -classpath $JAR -d $B/obj $(find src $B/gen -name '*.java') 2>&1 | grep -v "warning\|^Note\|options" || true
dalvik-exchange --dex --output=$B/classes.dex $B/obj
(cd $B && aapt add app.unsigned.apk classes.dex >/dev/null)
zipalign -f 4 $B/app.unsigned.apk $B/app.aligned.apk
KS=${KEYSTORE:-$HOME/.zaceper-release.jks}
if [ ! -f "$KS" ]; then
  keytool -genkeypair -keystore "$KS" -storepass zaceper -keypass zaceper -alias zaceper -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=Zaceper" >/dev/null 2>&1
fi
apksigner sign --ks "$KS" --ks-pass pass:zaceper --key-pass pass:zaceper --ks-key-alias zaceper --out "$OUT/Zaceper.apk" $B/app.aligned.apk
rm -f "$OUT/Zaceper.apk.idsig"
apksigner verify --print-certs "$OUT/Zaceper.apk" | head -1
ls -l "$OUT/Zaceper.apk"
