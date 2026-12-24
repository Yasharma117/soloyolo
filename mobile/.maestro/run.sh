#!/usr/bin/env bash
# Run every Maestro flow against the one Android device adb sees: the CI emulator, or your phone over USB.
#   mobile/.maestro/run.sh [path/to/app.apk]
# With an APK it installs it first; without one it tests the soloyolo already on the device.
# Output (screenshots, JUnit report, Maestro's own logs per flow) lands in $MAESTRO_OUT (default ./maestro-out).
# Note: each flow clears the app's data, so a paired phone has to pair again afterwards.
set -uo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
OUT="$(mkdir -p "${MAESTRO_OUT:-maestro-out}" && cd "${MAESTRO_OUT:-maestro-out}" && pwd)"
export MAESTRO_CLI_NO_ANALYTICS=1
export MAESTRO_DRIVER_STARTUP_TIMEOUT="${MAESTRO_DRIVER_STARTUP_TIMEOUT:-180000}"

adb wait-for-device
adb devices -l
if [ "${1:-}" != "" ]; then
  adb install -r "$1" || exit 1
fi

mkdir -p "$OUT/screenshots" "$OUT/debug"
# The device log, for anything the app or Android says while the flows run (crashes, JS errors, slow starts)
adb logcat -c 2>/dev/null || true
adb logcat -v time > "$OUT/logcat.txt" 2>&1 &
LOGCAT=$!
# takeScreenshot writes next to where maestro runs, so run it from the screenshots folder
( cd "$OUT/screenshots" && maestro test "$HERE" \
    --format junit --output "$OUT/report.xml" \
    --test-output-dir "$OUT/debug" --debug-output "$OUT/debug" )
code=$?

kill "$LOGCAT" 2>/dev/null || true
echo "--- app errors and warnings from logcat ---"
grep -E "ReactNativeJS|AndroidRuntime|FATAL|ANR in|dev\.soloyolo|F/DEBUG|F/libc" "$OUT/logcat.txt" | grep -vE " [DV]/| I/Maestro" | tail -150 || true
echo "--- end logcat ---"

# Screenshots Maestro took on a failing step live under debug/; gather every PNG in one place too
find "$OUT/debug" -name '*.png' -exec cp -n {} "$OUT/screenshots/" \; 2>/dev/null || true
echo "Screenshots: $(find "$OUT/screenshots" -name '*.png' | wc -l) in $OUT/screenshots"
exit $code
