#!/usr/bin/env bash
# Сборка Android App Bundle (.aab) для Google Play без Gradle:
# aapt2 (proto-формат) + javac + dx + bundletool + jarsigner.
set -euo pipefail
cd "$(dirname "$0")"
ROOT=$(cd ../.. && pwd)
JAR=/usr/lib/android-sdk/platforms/android-23/android.jar
OUT=${OUT:-$ROOT/release}
BT=.cache/bundletool.jar
BT_VER=1.18.1
B=build-aab
mkdir -p .cache "$OUT"
[ -f $BT ] || curl -sSfL -o $BT https://github.com/google/bundletool/releases/download/$BT_VER/bundletool-all-$BT_VER.jar
rm -rf $B && mkdir -p $B/res $B/assets $B/obj $B/gen $B/base/manifest $B/base/dex
for d in mdpi hdpi xhdpi xxhdpi xxxhdpi; do mkdir -p $B/res/mipmap-$d; cp ../icon/ic_$d.png $B/res/mipmap-$d/ic_launcher.png; done
cp "$ROOT/dist/index.html" $B/assets/index.html
# ресурсы в proto-формате (так требует bundletool)
aapt2 compile --dir $B/res -o $B/res.zip
aapt2 link --proto-format -o $B/proto.apk -I $JAR --manifest AndroidManifest.xml -A $B/assets --java $B/gen --auto-add-overlay $B/res.zip
javac -nowarn --release 8 -encoding UTF-8 -classpath $JAR -d $B/obj $(find src $B/gen -name '*.java') 2>&1 | grep -v "warning\|^Note\|options" || true
dalvik-exchange --dex --output=$B/base/dex/classes.dex $B/obj
# раскладка модуля base: manifest/, dex/, res/, assets/, resources.pb
(cd $B && unzip -q proto.apk -d proto && mv proto/AndroidManifest.xml base/manifest/ && mv proto/resources.pb base/ && mv proto/res base/ && mv proto/assets base/)
(cd $B/base && zip -qr ../base.zip .)
rm -f "$OUT/Zaceper.aab"
java -jar $BT build-bundle --modules=$B/base.zip --output="$OUT/Zaceper.aab"
KS=${KEYSTORE:-$HOME/.zaceper-release.jks}
if [ ! -f "$KS" ]; then
  keytool -genkeypair -keystore "$KS" -storepass zaceper -keypass zaceper -alias zaceper -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=Zaceper" >/dev/null 2>&1
fi
jarsigner -keystore "$KS" -storepass zaceper -keypass zaceper -sigalg SHA256withRSA -digestalg SHA-256 "$OUT/Zaceper.aab" zaceper >/dev/null
jarsigner -verify "$OUT/Zaceper.aab" | tail -1
rm -rf $B
ls -l "$OUT/Zaceper.aab"
