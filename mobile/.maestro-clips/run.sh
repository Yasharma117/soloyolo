#!/usr/bin/env bash
# Records one short clip per built idea (mobile/.maestro-clips), with Android's animations left on.
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
OUT="$(mkdir -p "${MAESTRO_OUT:-maestro-out}" && cd "${MAESTRO_OUT:-maestro-out}" && pwd)"
export MAESTRO_CLI_NO_ANALYTICS=1
export MAESTRO_DRIVER_STARTUP_TIMEOUT="${MAESTRO_DRIVER_STARTUP_TIMEOUT:-180000}"
adb wait-for-device
[ "${1:-}" != "" ] && { adb install -r "$1" || exit 1; }
mkdir -p "$OUT/videos" "$OUT/debug"
( cd "$OUT/videos" && timeout --signal=INT 50m maestro test "$HERE" --format junit --output "$OUT/report.xml" \
    --test-output-dir "$OUT/debug" --debug-output "$OUT/debug" )
code=$?
find "$OUT" "$HOME" -name '*.mp4' -not -path "$OUT/videos/*" -exec cp -n {} "$OUT/videos/" \; 2>/dev/null || true
echo "Clips: $(find "$OUT/videos" -name '*.mp4' | wc -l)"
exit $code
