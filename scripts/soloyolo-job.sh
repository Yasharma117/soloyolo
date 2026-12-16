#!/bin/bash
# What each background job runs: soloyolo-job.sh {sync|watch|digest|telegram|serve}. Settings come from
# the environment the launchd plist or systemd unit sets (scripts/install-mac.sh, scripts/install-linux.sh),
# then from $SOLOYOLO_DATA/env (below). Works on bash 3.2 (macOS /bin/bash).
#
#   sync    connectord, always on, once an account is linked. Live-message lines carry message text, so
#           they are dropped before the log; status and errors are kept.
#   watch   one extraction pass over the chats that changed, if no other pass is running.
#   digest  one fresh pass, then the morning message to $DATA/digest/today.txt, and a local
#           macOS notification when SOLOYOLO_NOTIFY=1. With Telegram paired, also sends it there
#           (the 1-3 item lines only, never message text).
#   telegram  applies your taps on that message as they come; exits cleanly if not paired.
#   serve   the app and its setup screen on http://127.0.0.1:$SOLOYOLO_PORT (8765); with SOLOYOLO_PHONE=1 also
#           for your paired phone (docs/PHONE.md).
set -euo pipefail

DATA=${SOLOYOLO_DATA:?SOLOYOLO_DATA is not set}
DB="$DATA/soloyolo.db"
LOGS="$DATA/logs"
LABEL_SYNC=com.soloyolo.connectord
umask 077
mkdir -p "$LOGS" "$DATA/digest"

# $DATA/env holds the reader chosen at install (install.sh), and an API key if there is one: that's why it
# is mode 600 and read here rather than written into the plist or unit. It is read as KEY=value lines and
# never run as a script. It comes last, so a reader changed there takes effect at the next pass without
# reinstalling. Only SOLOYOLO_* (not SOLOYOLO_DATA, already decided) and OPENROUTER_API_KEY are taken.
load_env() {
	local f=${SOLOYOLO_ENV_FILE:-$DATA/env} line key val
	[ -f "$f" ] || return 0
	while IFS= read -r line || [ -n "$line" ]; do
		case $line in '' | '#'*) continue ;; esac
		key=${line%%=*}
		val=${line#*=}
		[ "$key" != "$line" ] || continue
		case $key in SOLOYOLO_DATA | *[!A-Z0-9_]*) continue ;; SOLOYOLO_* | OPENROUTER_API_KEY) ;; *) continue ;; esac
		case $val in # one pair of surrounding quotes, if there are
		\"*\") val=${val#\"}; val=${val%\"} ;;
		\'*\') val=${val#\'}; val=${val%\'} ;;
		esac
		export "$key=$val"
	done <"$f"
}
load_env

stamp() { date '+%Y-%m-%d %H:%M:%S'; }

# launchd doesn't rotate logs. Copy-then-truncate, because connectord keeps its log open.
rotate() {
	local f=$1 max=$((5 * 1024 * 1024))
	if [ -f "$f" ] && [ "$(wc -c <"$f")" -gt "$max" ]; then
		cp "$f" "$f.1" && : >"$f"
	fi
}

# One extraction pass at a time (watch and digest can coincide). mkdir is atomic; a lock left by
# a killed pass expires after two hours.
LOCK="$DATA/.extract.lock"
take_lock() {
	if [ -d "$LOCK" ] && [ -n "$(find "$LOCK" -maxdepth 0 -mmin +120 2>/dev/null)" ]; then
		rmdir "$LOCK" 2>/dev/null || true
	fi
	if mkdir "$LOCK" 2>/dev/null; then
		trap 'rmdir "$LOCK" 2>/dev/null || true' EXIT
		return 0
	fi
	return 1
}

extract_pass() {
	local py=${SOLOYOLO_PYTHON:?} repo=${SOLOYOLO_REPO:?}
	if ! take_lock; then
		echo "$(stamp) another extraction pass is running; skipped"
		return 0
	fi
	echo "$(stamp) pass (${SOLOYOLO_EXTRACTOR:-heuristic})"
	# A failed person (a usage limit, a timeout) keeps its old items and stays "changed", so the
	# next pass retries it. Never fatal here.
	# "$@": the digest passes --quiet 0, so the morning message counts chats that are still moving.
	(cd "$repo" && "$py" -m spike --db "$DB" watch --once --extractor "${SOLOYOLO_EXTRACTOR:-heuristic}" \
		--top "${SOLOYOLO_TOP:-15}" --quiet "${SOLOYOLO_QUIET_MINUTES:-60}" "$@") || echo "$(stamp) pass exited $?"
	rmdir "$LOCK" 2>/dev/null || true
	trap - EXIT
}

# connectord stays up when its first connect fails (no network at login): whatsmeow only
# reconnects a connection it once had. If the last status it logged is an error, restart it.
kick_sync_if_stuck() {
	local last
	[ -f "$LOGS/connectord.log" ] || return 0
	last=$(grep -o '"state":"[a-z_]*"' "$LOGS/connectord.log" | tail -n 1 || true)
	[ "$last" = '"state":"error"' ] || return 0
	if command -v launchctl >/dev/null 2>&1; then
		echo "$(stamp) connectord's last status was an error; restarting it"
		echo "$(stamp) restarted by watch after a connect error" >>"$LOGS/connectord.log"
		launchctl kickstart -k "gui/$(id -u)/$LABEL_SYNC" || true
	elif command -v systemctl >/dev/null 2>&1; then
		echo "$(stamp) connectord's last status was an error; restarting it"
		echo "$(stamp) restarted by watch after a connect error" >>"$LOGS/connectord.log"
		systemctl --user restart soloyolo-connectord.service || true
	fi
}

# The app's setup screen links WhatsApp or Telegram by running a connectord of its own, which keeps
# syncing afterwards, and it refuses to link while any other connectord runs (two sessions of one device
# fight). So this job waits until an account is linked and no other connectord is up. When the app's stops
# (the server restarted), this one takes over within a minute. Without SOLOYOLO_PYTHON (a plist from before
# this check) it can't read the store, and starts as it always did.
sync_ready() {
	if command -v pgrep >/dev/null 2>&1 && pgrep -x connectord >/dev/null 2>&1; then return 1; fi
	[ -n "${SOLOYOLO_PYTHON:-}" ] || return 0
	[ -f "$DB" ] || return 1
	"$SOLOYOLO_PYTHON" -c 'import sqlite3, sys
c = sqlite3.connect("file:" + sys.argv[1] + "?mode=ro", uri=True)
sys.exit(0 if c.execute("SELECT 1 FROM account WHERE length(remote_user) > 0").fetchone() else 1)' "$DB" 2>/dev/null
}

case "${1:-}" in
sync)
	rotate "$LOGS/connectord.log"
	bin=${SOLOYOLO_CONNECTORD:?SOLOYOLO_CONNECTORD is not set}
	if ! sync_ready; then
		echo "$(stamp) waiting: nothing linked yet, or the app's own connectord is syncing" >>"$LOGS/connectord.log"
		while ! sync_ready; do sleep 30; done
	fi
	echo "$(stamp) connectord starting" >>"$LOGS/connectord.log"
	# exec: connectord itself is the process launchd watches and restarts. grep -v drops the
	# per-message "event" notifications (they hold message text); everything else is kept.
	exec "$bin" --data "$DATA" sync \
		2> >(grep --line-buffered -v '"method":"event"' >>"$LOGS/connectord.log") \
		>>"$LOGS/connectord.log"
	;;
watch)
	rotate "$LOGS/watch.log"
	kick_sync_if_stuck
	extract_pass
	;;
digest)
	rotate "$LOGS/digest.log"
	extract_pass --quiet 0
	out="$DATA/digest/today.txt"
	(cd "${SOLOYOLO_REPO:?}" && "${SOLOYOLO_PYTHON:?}" -m spike --db "$DB" digest --out "$out" >/dev/null)
	cp "$out" "$DATA/digest/$(date +%Y-%m-%d).txt"
	echo "$(stamp) digest written to $out"
	if [ -f "$DATA/telegram.json" ]; then
		(cd "$SOLOYOLO_REPO" && "$SOLOYOLO_PYTHON" -m spike --db "$DB" telegram send) || echo "$(stamp) telegram send failed"
	fi
	if [ "${SOLOYOLO_NOTIFY:-0}" = 1 ] && command -v osascript >/dev/null 2>&1; then
		# The text goes in as an argument, never spliced into the script.
		osascript -e 'on run argv' -e 'display notification (item 2 of argv) with title (item 1 of argv)' \
			-e 'end run' "$(head -n 1 "$out")" "$(tail -n +2 "$out" | head -n 4)" || true
	fi
	;;
telegram)
	rotate "$LOGS/telegram.log"
	if [ ! -f "$DATA/telegram.json" ]; then
		echo "$(stamp) not paired; run: python -m spike --db $DB telegram pair"
		exit 0
	fi
	cd "${SOLOYOLO_REPO:?}" && exec "${SOLOYOLO_PYTHON:?}" -m spike --db "$DB" telegram listen
	;;
serve)
	rotate "$LOGS/serve.log"
	echo "$(stamp) serve starting" >>"$LOGS/serve.log"
	# SOLOYOLO_PHONE=1 (in $DATA/env, or install.sh --phone) also listens beyond this Mac for the phone app,
	# which then needs pairing (docs/PHONE.md). SOLOYOLO_PHONE_URL / _BIND are serve's --url / --bind.
	set -- serve --port "${SOLOYOLO_PORT:-8765}"
	if [ "${SOLOYOLO_PHONE:-0}" = 1 ]; then
		set -- "$@" --phone
		[ -z "${SOLOYOLO_PHONE_URL:-}" ] || set -- "$@" --url "$SOLOYOLO_PHONE_URL"
		[ -z "${SOLOYOLO_PHONE_BIND:-}" ] || set -- "$@" --bind "$SOLOYOLO_PHONE_BIND"
		echo "$(stamp) phone mode on: pair from Set up > Phone, or: python -m spike --db $DB phone" >>"$LOGS/serve.log"
	fi
	cd "${SOLOYOLO_REPO:?}" && exec "${SOLOYOLO_PYTHON:?}" -m spike --db "$DB" "$@"
	;;
*)
	echo "usage: $0 {sync|watch|digest|telegram|serve}" >&2
	exit 2
	;;
esac
