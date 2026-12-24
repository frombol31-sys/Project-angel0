#!/usr/bin/env bash
# AAB для Google Play «AI PROTOCOL — Трилогия · Definitive Edition» без Gradle:
# aapt2 (proto-формат) + javac + dx + bundletool + jarsigner.
# Нужны: aapt2, android-sdk-platform-23, dalvik-exchange, JDK 17+, bundletool.jar
#   (https://github.com/google/bundletool/releases; путь — в BUNDLETOOL, по умолчанию ~/bundletool.jar).
# Сначала trilogy/sync-games.sh.
#
# Подпись — КЛЮЧ ЗАГРУЗКИ (upload key) для Play App Signing, отдельный от ключа APK:
#   UPLOAD_KS   — keystore (по умолчанию ~/.aiprotocol-upload.jks; создаётся, если нет)
#   UPLOAD_PASS — пароль (по умолчанию из файла рядом с keystore: <keystore>.pass)
# Keystore и пароль в git не кладутся. Потеряешь — ключ загрузки сбрасывается через поддержку Play.
set -euo pipefail
cd "$(dirname "$0")"
ROOT=$(cd ../.. && pwd)
JAR=/usr/lib/android-sdk/platforms/android-23/android.jar
BT=${BUNDLETOOL:-$HOME/bundletool.jar}
OUT=${OUT:-$ROOT/definitive/release}
AAB="$OUT/AIProtocol-Trilogy-DE.aab"
B=build-aab
[ -f "$BT" ] || { echo "нет bundletool: $BT" >&2; exit 1; }
rm -rf $B && mkdir -p $B/res $B/site/assets/site $B/obj $B/mod "$OUT"

# ресурсы: строки (ru + en) и иконки
cp -r res/. $B/res/
for d in mdpi hdpi xhdpi xxhdpi xxxhdpi; do mkdir -p $B/res/mipmap-$d; cp ../icon/ic_$d.png $B/res/mipmap-$d/ic_launcher.png; done
# сайт: меню, три игры, катсцены. Без service worker и web-манифеста — в приложении они не нужны
(cd "$ROOT/trilogy" && tar -c --exclude='*.sh' --exclude='README.md' --exclude='privacy.html' --exclude='sw.js' --exclude='manifest.json' .) | tar -x -C $B/site/assets/site
for f in index.html zaceper/index.html konechnaya/index.html gorezone/index.html gorezone/three.min.js cutscenes/index.html fonts/fonts.css; do
  [ -f "$B/site/assets/site/$f" ] || { echo "нет $f" >&2; exit 1; }
done

VC=$(grep -o 'versionCode="[0-9]*"' AndroidManifest.xml | grep -o '[0-9]*')
VN=$(grep -o 'versionName="[^"]*"' AndroidManifest.xml | cut -d'"' -f2)
aapt2 compile --dir $B/res -o $B/res.zip
aapt2 link --proto-format -o $B/base.apk -I $JAR --manifest AndroidManifest.xml \
  --min-sdk-version 21 --target-sdk-version 36 --version-code "$VC" --version-name "$VN" \
  -A $B/site/assets $B/res.zip

javac -nowarn -proc:none --release 8 -encoding UTF-8 -classpath $JAR -d $B/obj $(find src -name '*.java') 2>&1 | grep -v "warning\|^Note\|options\|Picked up" || true
[ -f $B/obj/com/aiprotocol/trilogy/MainActivity.class ] || { echo "javac не собрал MainActivity" >&2; exit 1; }
dalvik-exchange --dex --output=$B/classes.dex $B/obj

# модуль base: manifest/, dex/, res/, assets/, resources.pb
(cd $B/mod && unzip -q ../base.apk && mkdir manifest dex && mv AndroidManifest.xml manifest/ && cp ../classes.dex dex/)
(cd $B/mod && zip -qr -D ../base.zip .)
# html/js/шрифты/картинки не жмём второй раз внутри APK: WebView читает их быстрее
cat > $B/config.json <<'JSON'
{ "compression": { "uncompressedGlob": ["assets/**/*.woff2", "assets/**/*.jpg", "assets/**/*.png"] } }
JSON
rm -f "$AAB"
java -jar "$BT" build-bundle --modules=$B/base.zip --config=$B/config.json --output="$AAB"

KS=${UPLOAD_KS:-$HOME/.aiprotocol-upload.jks}
if [ ! -f "$KS" ]; then
  head -c 18 /dev/urandom | base64 | tr -d '/+=' > "$KS.pass"; chmod 600 "$KS.pass"
  keytool -genkeypair -keystore "$KS" -storetype PKCS12 -storepass "$(cat "$KS.pass")" -alias upload \
    -keyalg RSA -keysize 4096 -validity 10000 -dname "CN=AI PROTOCOL, O=AI PROTOCOL" >/dev/null 2>&1
  echo "создан ключ загрузки: $KS (пароль в $KS.pass) — сохрани оба файла"
fi
PASS=${UPLOAD_PASS:-$(cat "$KS.pass")}
jarsigner -sigalg SHA256withRSA -digestalg SHA-256 -keystore "$KS" -storepass "$PASS" "$AAB" upload >/dev/null
jarsigner -verify "$AAB" | tail -1
java -jar "$BT" validate --bundle="$AAB" >/dev/null && echo "bundletool validate: ok"
rm -rf $B
ls -l "$AAB"
