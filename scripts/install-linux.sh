#!/bin/bash
# Install (or update) soloyolo's systemd user services on Linux (Ubuntu, Debian, Raspberry Pi OS, an ARM
# VM): the counterpart of scripts/install-mac.sh, with the same settings. No root: they are --user units,
# and "linger" keeps them running while you're logged out. Safe to re-run: each run rewrites the units from
# scripts/systemd/*.in and restarts them. install.sh (the one-line install) calls this.
#
#   soloyolo-serve.service       the app and its setup screen on http://127.0.0.1:SOLOYOLO_PORT, always on
#   soloyolo-connectord.service  connectord sync, always on once an account is linked
#   soloyolo-watch.timer         one extraction pass every SOLOYOLO_WATCH_MINUTES
#   soloyolo-digest.timer        the morning message at SOLOYOLO_DIGEST_AT (this machine's time zone)
#   soloyolo-telegram.service    applies your taps on it, once `python -m spike telegram pair` is done
#
# Settings (environment variables; defaults in brackets):
#   SOLOYOLO_REPO           this checkout                         [the folder above scripts/]
#   SOLOYOLO_DATA           store, device keys, logs              [~/.soloyolo]
#   SOLOYOLO_PYTHON         a Python with spike/requirements.txt  [$REPO/.venv/bin/python, else python3]
#   SOLOYOLO_CONNECTORD     the built connectord binary           [$REPO/connectord/connectord]
#   SOLOYOLO_EXTRACTOR      claude-code | heuristic | api | open-model | council  [heuristic]
#                           ($SOLOYOLO_DATA/env, written by install.sh, overrides it at run time)
#   SOLOYOLO_TOP            at most this many chats per pass      [15]
#   SOLOYOLO_WATCH_MINUTES  minutes between passes                [30]
#   SOLOYOLO_DIGEST_AT      HH:MM                                 [07:30]
#   SOLOYOLO_PORT           the app's port on 127.0.0.1           [8765]
#   SOLOYOLO_PATH           PATH for the jobs (must find claude)  [claude's and python's dirs + system]
#   SOLOYOLO_UNITS_DIR      where units go                        [~/.config/systemd/user]
#   DRY_RUN=1               write the units, don't touch systemctl (for tests)
set -euo pipefail

HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
REPO=${SOLOYOLO_REPO:-$(dirname "$HERE")}
DATA=${SOLOYOLO_DATA:-$HOME/.soloyolo}
if [ -n "${SOLOYOLO_PYTHON:-}" ]; then
	PYTHON=$SOLOYOLO_PYTHON
elif [ -x "$REPO/.venv/bin/python" ]; then
	PYTHON=$REPO/.venv/bin/python
else
	PYTHON=$(command -v python3 || true)
fi
CONNECTORD=${SOLOYOLO_CONNECTORD:-$REPO/connectord/connectord}
EXTRACTOR=${SOLOYOLO_EXTRACTOR:-heuristic}
TOP=${SOLOYOLO_TOP:-15}
WATCH_MINUTES=${SOLOYOLO_WATCH_MINUTES:-30}
DIGEST_AT=${SOLOYOLO_DIGEST_AT:-07:30}
PORT=${SOLOYOLO_PORT:-8765}
UNITS=${SOLOYOLO_UNITS_DIR:-${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user}
DRY_RUN=${DRY_RUN:-0}
JOB=$HERE/soloyolo-job.sh
SERVICES="soloyolo-serve.service soloyolo-connectord.service soloyolo-telegram.service"
TIMERS="soloyolo-watch.timer soloyolo-digest.timer"
FILES="$SERVICES soloyolo-watch.service soloyolo-digest.service $TIMERS"

die() { echo "install-linux: $*" >&2; exit 1; }

# --- checks: fail before anything is written --------------------------------------------------
if [ "$DRY_RUN" != 1 ]; then
	[ "$(uname -s)" = Linux ] || die "this installs systemd user units; on a Mac use scripts/install-mac.sh"
	command -v systemctl >/dev/null 2>&1 || die "no systemctl: this needs a systemd-based Linux (Ubuntu, Debian, Raspberry Pi OS)"
fi
for v in REPO DATA PYTHON CONNECTORD UNITS; do
	val=${!v}
	case $val in /*) ;; *) die "$v must be an absolute path (got '$val')" ;; esac
	# A unit's Environment="..." can't hold these safely; % is escaped below.
	case $val in *$'\n'* | *'"'* | *\\*) die "$v contains a newline, a quote or a backslash" ;; esac
done
[ -f "$REPO/spike/__main__.py" ] || die "SOLOYOLO_REPO=$REPO is not a soloyolo checkout"
[ -x "$PYTHON" ] || die "no Python at '$PYTHON' (set SOLOYOLO_PYTHON)"
"$PYTHON" -c 'import pydantic' 2>/dev/null || die "$PYTHON lacks pydantic: $PYTHON -m pip install -r $REPO/spike/requirements.txt"
[ -x "$CONNECTORD" ] || die "no connectord at $CONNECTORD: (cd connectord && go build -o connectord ./cmd/connectord)"
case $EXTRACTOR in claude-code | heuristic | api | open-model | council) ;; *) die "SOLOYOLO_EXTRACTOR must be claude-code, heuristic, api, open-model or council" ;; esac
case $TOP in '' | *[!0-9]*) die "SOLOYOLO_TOP must be a whole number" ;; esac
case $PORT in '' | *[!0-9]*) die "SOLOYOLO_PORT must be a whole number" ;; esac
case $WATCH_MINUTES in '' | *[!0-9]*) die "SOLOYOLO_WATCH_MINUTES must be a whole number" ;; esac
[ "$WATCH_MINUTES" -ge 5 ] || die "SOLOYOLO_WATCH_MINUTES must be at least 5"
case $DIGEST_AT in [0-2][0-9]:[0-5][0-9]) ;; *) die "SOLOYOLO_DIGEST_AT must be HH:MM (got '$DIGEST_AT')" ;; esac
[ "$((10#${DIGEST_AT%:*}))" -le 23 ] || die "SOLOYOLO_DIGEST_AT hour must be 00-23"

# systemd starts user services with a minimal PATH, where `claude` (often in ~/.local/bin) usually isn't.
if [ -n "${SOLOYOLO_PATH:-}" ]; then
	JOB_PATH=$SOLOYOLO_PATH
else
	JOB_PATH=$HOME/.local/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin
	JOB_PATH=$(dirname "$PYTHON"):$JOB_PATH
	if CLAUDE=$(command -v claude); then JOB_PATH=$(dirname "$CLAUDE"):$JOB_PATH; fi
fi
case $JOB_PATH in *$'\n'* | *'"'* | *\\*) die "SOLOYOLO_PATH contains a newline, a quote or a backslash" ;; esac
if [ "$EXTRACTOR" = claude-code ] && ! PATH=$JOB_PATH command -v claude >/dev/null; then
	die "claude (Claude Code CLI) is not on SOLOYOLO_PATH=$JOB_PATH. Install it, run \`claude\` once to log in, then re-run"
fi

# --- render ------------------------------------------------------------------------------------
# A value goes through sed (escape \ & and the | delimiter) into a unit, where % starts a specifier.
esc() { printf '%s' "$1" | sed -e 's/%/%%/g' -e 's/[\\|&]/\\&/g'; }

umask 077
mkdir -p "$DATA/logs" "$DATA/digest" "$UNITS"
chmod 700 "$DATA" "$DATA/logs" "$DATA/digest"
chmod +x "$JOB"

for unit in $FILES; do
	src=$HERE/systemd/$unit.in
	dst=$UNITS/$unit
	tmp=$(mktemp "$UNITS/.$unit.XXXXXX")
	sed -e "s|@JOB@|$(esc "$JOB")|g" \
		-e "s|@REPO@|$(esc "$REPO")|g" \
		-e "s|@DATA@|$(esc "$DATA")|g" \
		-e "s|@PYTHON@|$(esc "$PYTHON")|g" \
		-e "s|@CONNECTORD@|$(esc "$CONNECTORD")|g" \
		-e "s|@PATH@|$(esc "$JOB_PATH")|g" \
		-e "s|@EXTRACTOR@|$EXTRACTOR|g" \
		-e "s|@TOP@|$TOP|g" \
		-e "s|@PORT@|$PORT|g" \
		-e "s|@WATCH_MINUTES@|$WATCH_MINUTES|g" \
		-e "s|@DIGEST_AT@|$DIGEST_AT|g" \
		"$src" >"$tmp"
	if grep -q '@[A-Z_]*@' "$tmp"; then
		rm -f "$tmp"
		die "unfilled placeholder in $src"
	fi
	chmod 644 "$tmp"
	mv "$tmp" "$dst"
	echo "wrote $dst"
done

# --- load ----------------------------------------------------------------------------------------
if [ "$DRY_RUN" = 1 ]; then
	echo "DRY_RUN=1: not loading. Re-run without it to start them."
	exit 0
fi
systemctl --user daemon-reload || die "systemctl --user doesn't answer. Log in over SSH or a desktop session (not su/sudo) and re-run"
# shellcheck disable=SC2086 # the lists are space-separated unit names
systemctl --user enable $SERVICES $TIMERS >/dev/null
# restart, not start: a re-run (an update) must pick up the new code. A timer restart keeps its schedule.
# shellcheck disable=SC2086
systemctl --user restart $SERVICES $TIMERS || die "a service failed to start; see: systemctl --user status 'soloyolo-*'"
echo "started $SERVICES $TIMERS"

# Without linger, user services stop at logout and don't start at boot: wrong for a Pi or a VM. Enabling
# it for yourself needs no root on most systems; where it does, say how rather than sudo.
if [ "$(loginctl show-user "$(id -un)" -p Linger --value 2>/dev/null || true)" != yes ]; then
	if ! loginctl enable-linger "$(id -un)" 2>/dev/null; then
		echo "install-linux: note: to keep soloyolo running after you log out and after a reboot, run once:"
		echo "  sudo loginctl enable-linger $(id -un)"
	fi
fi

cat <<EOF

Installed. The app is on http://127.0.0.1:$PORT; connectord syncs once an account is linked;
a pass runs every $WATCH_MINUTES min; the digest at $DIGEST_AT.
  Logs:     $DATA/logs/{serve,connectord,watch,digest}.log
  Digest:   $DATA/digest/today.txt
  State:    systemctl --user status 'soloyolo-*'
  Run now:  systemctl --user start soloyolo-digest.service
  Remove:   $REPO/uninstall.sh
EOF
