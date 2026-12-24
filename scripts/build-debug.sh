#!/usr/bin/env bash
# Dependency-free Android SDK build alternative when Gradle plugin is unavailable.
set -euo pipefail
cd "$(dirname "$0")/.."
: "${ANDROID_HOME:?Set ANDROID_HOME to Android SDK root}"
: "${JAVA_HOME:?Set JAVA_HOME to JDK 17+}"
TOOLS="$ANDROID_HOME/build-tools/35.0.0"
ANDROID_JAR="$ANDROID_HOME/platforms/android-35/android.jar"
OUT="$(pwd)/app/build/sdk-debug"
mkdir -p "$OUT/classes" "$OUT/dex" "$OUT/res"
export PATH="$JAVA_HOME/bin:$TOOLS:$PATH"
sed 's/<manifest /<manifest package="org.callconcierge.app" /' app/src/main/AndroidManifest.xml > "$OUT/AndroidManifest.xml"
aapt2 compile --dir app/src/main/res -o "$OUT/res.zip"
aapt2 link -o "$OUT/unsigned.apk" -I "$ANDROID_JAR" --manifest "$OUT/AndroidManifest.xml" --min-sdk-version 29 --target-sdk-version 35 --version-code 1 --version-name 0.1.0-dev "$OUT/res.zip"
find app/src/main/java core/src/main/java -name '*.java' -print0 | xargs -0 javac --release 17 -classpath "$ANDROID_JAR" -d "$OUT/classes"
find "$OUT/classes" -name '*.class' -print0 | xargs -0 d8 --min-api 29 --lib "$ANDROID_JAR" --output "$OUT/dex"
(cd "$OUT/dex" && zip -q "$OUT/unsigned.apk" classes.dex)
zipalign -f 4 "$OUT/unsigned.apk" "$OUT/aligned.apk"
if [[ ! -f "$OUT/debug.keystore" ]]; then
 keytool -genkeypair -v -keystore "$OUT/debug.keystore" -storepass android -alias androiddebugkey -keypass android -keyalg RSA -keysize 2048 -validity 3650 -dname "CN=Android Debug,O=Android,C=US" >/dev/null 2>&1
fi
apksigner sign --ks "$OUT/debug.keystore" --ks-pass pass:android --key-pass pass:android --out "$OUT/call-concierge-debug.apk" "$OUT/aligned.apk"
apksigner verify --verbose "$OUT/call-concierge-debug.apk"
aapt dump badging "$OUT/call-concierge-debug.apk" | head -12
echo "Debug APK: $OUT/call-concierge-debug.apk"
