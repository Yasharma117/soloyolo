#!/bin/bash
# Undo install.sh: stop and remove soloyolo's background services, the code (~/.soloyolo/app) and its
# Python environment. Your data stays (the store, WhatsApp/Telegram keys, logs, ~/.soloyolo/env) unless you
# pass --purge. Safe to re-run. Works on its own, so it also runs as
#   curl -fsSL https://raw.githubusercontent.com/Yasharma117/soloyolo/main/uninstall.sh | bash -s -- [--purge]
#
#   SOLOYOLO_DATA        [~/.soloyolo]
#   SOLOYOLO_AGENTS_DIR  [~/Library/LaunchAgents]      (macOS)
#   SOLOYOLO_UNITS_DIR   [~/.config/systemd/user]      (Linux)
#   --purge / PURGE=1    also delete SOLOYOLO_DATA: the store, logs, digests and device keys
#   DRY_RUN=1            don't touch launchctl or systemctl (for tests)
set -euo pipefail

DATA=${SOLOYOLO_DATA:-$HOME/.soloyolo}
AGENTS=${SOLOYOLO_AGENTS_DIR:-$HOME/Library/LaunchAgents}
UNITS=${SOLOYOLO_UNITS_DIR:-${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user}
PURGE=${PURGE:-0}
DRY_RUN=${DRY_RUN:-0}
LABELS="com.soloyolo.serve com.soloyolo.connectord com.soloyolo.watch com.soloyolo.digest com.soloyolo.telegram"
UNIT_FILES="soloyolo-serve.service soloyolo-connectord.service soloyolo-telegram.service soloyolo-watch.timer
soloyolo-watch.service soloyolo-digest.timer soloyolo-digest.service"

die() { echo "uninstall: $*" >&2; exit 1; }

main() {
	for a in "$@"; do
		case $a in --purge) PURGE=1 ;; *) die "unknown option $a (--purge)" ;; esac
	done
	case $DATA in /*) ;; *) die "SOLOYOLO_DATA must be an absolute path" ;; esac

	# Both kinds are checked whatever the OS: a test (or a moved home) may have either.
	for label in $LABELS; do
		if [ "$DRY_RUN" != 1 ] && command -v launchctl >/dev/null 2>&1; then
			launchctl bootout "gui/$(id -u)/$label" 2>/dev/null || true
		fi
		if [ -f "$AGENTS/$label.plist" ]; then
			rm -f "$AGENTS/$label.plist"
			echo "removed $AGENTS/$label.plist"
		fi
	done
	for unit in $UNIT_FILES; do
		if [ -f "$UNITS/$unit" ]; then
			if [ "$DRY_RUN" != 1 ] && command -v systemctl >/dev/null 2>&1; then
				systemctl --user disable --now "$unit" 2>/dev/null || true
			fi
			rm -f "$UNITS/$unit"
			echo "removed $UNITS/$unit"
		fi
	done
	if [ "$DRY_RUN" != 1 ] && command -v systemctl >/dev/null 2>&1 && [ "$(uname -s)" = Linux ]; then
		systemctl --user daemon-reload 2>/dev/null || true
	fi

	if [ "$PURGE" = 1 ]; then
		# Refuse anything that doesn't look like a soloyolo data folder.
		if [ "$DATA" = "$HOME" ] || [ "$DATA" = / ] || { [ -d "$DATA" ] && [ ! -e "$DATA/soloyolo.db" ] &&
			[ ! -d "$DATA/logs" ] && [ ! -d "$DATA/app" ]; }; then
			die "$DATA doesn't look like a soloyolo data folder; not deleting it"
		fi
		rm -rf "$DATA"
		echo "deleted $DATA"
	else
		for d in app app.new app.old venv; do
			if [ -e "$DATA/$d" ]; then
				rm -rf "${DATA:?}/$d"
				echo "removed $DATA/$d"
			fi
		done
		echo "kept your data in $DATA (--purge deletes it)"
	fi
	cat <<'EOF'

The WhatsApp link is still active on WhatsApp's side until you remove it on the phone:
WhatsApp > Linked devices > this device > Log out. Telegram: Settings > Devices > end the session.
EOF
}

main "$@"
