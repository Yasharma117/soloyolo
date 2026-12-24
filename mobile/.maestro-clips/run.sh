#!/usr/bin/env bash
# Records the launch (native splash, then the wink) and the icon on the home screen, in light and then dark mode.
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
OUT="$(mkdir -p "${MAESTRO_OUT:-maestro-out}" && cd "${MAESTRO_OUT:-maestro-out}" && pwd)"
export MAESTRO_CLI_NO_ANALYTICS=1
export MAESTRO_DRIVER_STARTUP_TIMEOUT="${MAESTRO_DRIVER_STARTUP_TIMEOUT:-180000}"
adb wait-for-device
[ "${1:-}" != "" ] && { adb install -r "$1" || exit 1; }
mkdir -p "$OUT/videos" "$OUT/debug"
adb logcat -c 2>/dev/null || true
adb logcat -v time > "$OUT/logcat.txt" 2>&1 &
LOGCAT=$!
code=0
for mode in light dark; do
  if [ "$mode" = dark ]; then adb shell cmd uimode night yes; else adb shell cmd uimode night no; fi
  sleep 3
  ( cd "$OUT/videos" && timeout --signal=INT 15m maestro test "$HERE/c1_launch.yaml" -e CLIP="launch_$mode" \
      --format junit --output "$OUT/report-$mode.xml" --test-output-dir "$OUT/debug" --debug-output "$OUT/debug" ) || code=1
done
kill "$LOGCAT" 2>/dev/null || true
echo "--- wink-clip log ---"; grep -E "wink-clip|ReactNativeJS.*(rror|arn)|AndroidRuntime|SplashScreen" "$OUT/logcat.txt" | tail -80; echo "--- end ---"
cp "$OUT/report-light.xml" "$OUT/report.xml" 2>/dev/null || true
find "$OUT" "$HOME" -name '*.mp4' -not -path "$OUT/videos/*" -exec cp -n {} "$OUT/videos/" \; 2>/dev/null || true
echo "Clips: $(find "$OUT/videos" -name '*.mp4' | wc -l)"
exit $code
