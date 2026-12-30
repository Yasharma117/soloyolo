#!/bin/bash
# soloyolo in one line, on a Mac or a Linux machine (Ubuntu, Debian, a Raspberry Pi, an ARM VM):
#
#   curl -fsSL https://raw.githubusercontent.com/Yasharma117/soloyolo/main/install.sh | bash
#
# It downloads the latest release (connectord prebuilt for this machine, the app prebuilt, the code) and
# checks each file against the release's SHA256SUMS. It then makes a Python environment, asks one question
# (which reader finds your promises), starts the background services and opens the setup page, where you
# link WhatsApp and Telegram. Python 3.10 or newer is the only thing you need first. It never uses sudo.
# Running it again updates in place and keeps your data and your reader.
#
#   ~/.soloyolo         your data (store, WhatsApp/Telegram keys, logs), as it always was
#   ~/.soloyolo/app     the code, replaced whole on each update
#   ~/.soloyolo/venv    its Python packages
#   ~/.soloyolo/env     the reader you chose, and an API key if it needs one (mode 600)
#
# Settings (environment variables; to pass them through the pipe: curl ... | SOLOYOLO_READER=later bash):
#   SOLOYOLO_READER       skip the question: claude-code | ollama | api | later, or ask (ask again on an update)
#   SOLOYOLO_LLM_URL      for api: the service's base URL        [OpenRouter: https://openrouter.ai/api/v1]
#   SOLOYOLO_LLM_KEY      for api: the key (asked, not echoed, when it isn't set)
#   SOLOYOLO_LLM_MODEL    for api and ollama: the model id       [api: google/gemma-4-26b-a4b-it; ollama: one you have]
#   SOLOYOLO_VERSION      a release tag, e.g. v0.1.0             [latest]
#   SOLOYOLO_PORT         the app's port on 127.0.0.1            [the one it's on already, else 8765]
#   SOLOYOLO_DATA         where everything goes                  [~/.soloyolo]
#   SOLOYOLO_RELEASE_DIR  a folder holding the release files and SHA256SUMS, used instead of downloading
#   SOLOYOLO_GITHUB       owner/repo to download from            [Yasharma117/soloyolo]
#   SOLOYOLO_REF          a branch to install from with git instead of a release, e.g. to try one before it merges
#   SOLOYOLO_PHONE=1      also serve the phone app beyond this machine (pair it once: docs/PHONE.md); 0 turns it off
#   DRY_RUN=1             install files and write the services, but don't start them or open anything
# Plus the service settings in scripts/install-mac.sh (SOLOYOLO_DIGEST_AT, SOLOYOLO_TOP, ...), passed on.
#
# Everything is inside main(), called on the last line: under `curl | bash` a cut-off download runs nothing,
# and since stdin is this script, questions are read from /dev/tty.
set -euo pipefail

SLUG=${SOLOYOLO_GITHUB:-Yasharma117/soloyolo}
VERSION=${SOLOYOLO_VERSION:-latest}
DATA=${SOLOYOLO_DATA:-$HOME/.soloyolo}
APP=$DATA/app
VENV=$DATA/venv
ENV_FILE=$DATA/env
PORT=${SOLOYOLO_PORT:-}
RELEASE_DIR=${SOLOYOLO_RELEASE_DIR:-}
REF=${SOLOYOLO_REF:-}
READER=${SOLOYOLO_READER:-}
DRY_RUN=${DRY_RUN:-0}
PHONE=${SOLOYOLO_PHONE:-}
GO=${SOLOYOLO_GO:-go}
DEFAULT_API_URL=https://openrouter.ai/api/v1
DEFAULT_API_MODEL=google/gemma-4-26b-a4b-it
OLLAMA=${SOLOYOLO_OLLAMA_URL:-http://127.0.0.1:11434}

say() { printf '%s\n' "$*"; }
step() { printf '\n== %s\n' "$*"; }
die() { printf 'install: %s\n' "$*" >&2; exit 1; }

# --- platform ------------------------------------------------------------------------------------
detect_platform() {
	OS=${SOLOYOLO_OS:-$(uname -s)} # SOLOYOLO_OS/ARCH: for tests, to render the other OS's services
	ARCH=${SOLOYOLO_ARCH:-$(uname -m)}
	case $OS in Darwin | darwin) OS=darwin ;; Linux | linux) OS=linux ;; *) die "soloyolo runs on macOS and Linux, not $OS" ;; esac
	case $ARCH in arm64 | aarch64) ARCH=arm64 ;; x86_64 | amd64) ARCH=amd64 ;; esac # other: only a Go build
	[ "$(id -u)" != 0 ] || die "run this as yourself, not root: the services are per-user and your data goes in your home"
	command -v curl >/dev/null 2>&1 || [ -n "$RELEASE_DIR" ] || die "curl is needed to download soloyolo"
	command -v tar >/dev/null 2>&1 || die "tar is needed to unpack soloyolo"
}

# The one hard prerequisite. Newer names first: on a Mac /usr/bin/python3 is often 3.9.
find_python() {
	local c p
	for c in ${SOLOYOLO_PYTHON3:-} python3.14 python3.13 python3.12 python3.11 python3.10 python3 \
		/opt/homebrew/bin/python3 /usr/local/bin/python3; do
		p=$(command -v "$c" 2>/dev/null) || continue
		if "$p" -c 'import sys; sys.exit(sys.version_info < (3, 10))' 2>/dev/null; then
			PY3=$p
			return 0
		fi
	done
	if [ "$OS" = darwin ]; then
		die "soloyolo needs Python 3.10 or newer. Get it one of these ways, then run this line again:
  - Homebrew (https://brew.sh):  brew install python
  - or the installer from https://www.python.org/downloads/macos/"
	fi
	die "soloyolo needs Python 3.10 or newer: sudo apt install python3 python3-venv   (then run this again)"
}

# --- downloads -----------------------------------------------------------------------------------
if command -v sha256sum >/dev/null 2>&1; then sha256() { sha256sum "$1" | cut -d' ' -f1; }; else sha256() { shasum -a 256 "$1" | cut -d' ' -f1; }; fi

# fetch <asset> <dir>: the asset from the release (or SOLOYOLO_RELEASE_DIR) into dir. 1 if there's no such asset.
fetch() {
	local name=$1 dir=$2 url
	if [ -n "$RELEASE_DIR" ]; then
		[ -f "$RELEASE_DIR/$name" ] || return 1
		cp "$RELEASE_DIR/$name" "$dir/$name"
		return 0
	fi
	if [ "$VERSION" = latest ]; then
		url=https://github.com/$SLUG/releases/latest/download/$name
	else
		url=https://github.com/$SLUG/releases/download/$VERSION/$name
	fi
	curl -fsSL --retry 3 --connect-timeout 15 -o "$dir/$name" "$url" 2>/dev/null || { rm -f "$dir/$name"; return 1; }
}

# The release's SHA256SUMS names every asset it has; nothing is used unless its line matches.
listed() { [ -n "$(sums_for "$1")" ]; }
sums_for() { awk -v f="$1" '$2 == f || $2 == "*" f { print $1; exit }' "$DL/SHA256SUMS"; }
get_verified() { # get_verified <asset>: 1 if the release doesn't have it; dies if it doesn't match
	local name=$1 want got
	listed "$name" || return 1
	fetch "$name" "$DL" || die "the release lists $name but it couldn't be downloaded; check your connection and re-run"
	want=$(sums_for "$name")
	got=$(sha256 "$DL/$name")
	[ "$want" = "$got" ] || die "checksum mismatch for $name (expected $want, got $got). Nothing was changed. Re-run; if it happens again, report it"
	say "  $name: checksum ok"
}

# Puts the code, connectord and the web app into $NEW, a fresh folder next to $APP.
stage_app() {
	local bin=connectord-$OS-$ARCH tag
	if [ -z "$REF" ] && fetch SHA256SUMS "$DL"; then
		get_verified soloyolo-src.tar.gz || die "this release has no soloyolo-src.tar.gz"
		tar -xzf "$DL/soloyolo-src.tar.gz" -C "$NEW" --strip-components=1
		tag=$(cat "$NEW/VERSION" 2>/dev/null || echo "$VERSION")
		say "  release $tag"
		if get_verified "$bin"; then
			cp "$DL/$bin" "$NEW/connectord/connectord"
			chmod 755 "$NEW/connectord/connectord"
		fi
		if get_verified soloyolo-web.html; then
			mkdir -p "$NEW/mobile/dist-web"
			cp "$DL/soloyolo-web.html" "$NEW/mobile/dist-web/app.html"
		fi
	else
		# No release published yet (or SOLOYOLO_VERSION names none): take main from git, unverified by checksum
		# but over HTTPS from GitHub, and build connectord below. The web app needs Node then: see the end.
		[ -z "$RELEASE_DIR" ] || die "no SHA256SUMS in SOLOYOLO_RELEASE_DIR=$RELEASE_DIR"
		command -v git >/dev/null 2>&1 || die "no soloyolo release found at github.com/$SLUG, and git isn't installed to fetch the code instead"
		if [ -n "$REF" ]; then
			say "  SOLOYOLO_REF=$REF: using that branch with git"
		else
			say "  no release found at github.com/$SLUG; using the main branch with git"
		fi
		rm -rf "$NEW"
		git clone --quiet --depth 1 ${REF:+--branch "$REF"} "https://github.com/$SLUG.git" "$NEW" </dev/null ||
			die "git clone failed${REF:+ (is $REF a branch of github.com/$SLUG?)}"
		git -C "$NEW" rev-parse --short HEAD >"$NEW/VERSION"
	fi
	[ -f "$NEW/spike/__main__.py" ] || die "the download doesn't look like soloyolo (no spike/__main__.py)"

	if [ ! -x "$NEW/connectord/connectord" ]; then
		if command -v "$GO" >/dev/null 2>&1; then
			say "  no prebuilt connectord for $OS-$ARCH; building it with Go (a minute or two)"
			(cd "$NEW/connectord" && CGO_ENABLED=0 "$GO" build -trimpath -o connectord ./cmd/connectord </dev/null) || die "go build failed"
		else
			die "no prebuilt connectord for $OS-$ARCH in this release, and Go isn't installed to build one. Install Go (https://go.dev/dl/) and re-run"
		fi
	fi
	if [ ! -f "$NEW/mobile/dist-web/app.html" ] && command -v npm >/dev/null 2>&1; then
		# No release web app: build it, since the setup page (link WhatsApp, pair the phone) lives in it.
		say "  building the app with Node (a few minutes the first time)"
		if ! bash "$NEW/scripts/build-app.sh" </dev/null >"$DL/build-app.log" 2>&1; then
			say "  the app build failed; the end of its log:"
			tail -n 15 "$DL/build-app.log" | sed 's/^/    /'
		fi
		rm -rf "$NEW/node_modules" "$NEW/mobile/node_modules" "$NEW/mobile/.expo" # only app.html is used
	fi
	if [ ! -f "$NEW/mobile/dist-web/app.html" ] && [ -f "$APP/mobile/dist-web/app.html" ]; then
		mkdir -p "$NEW/mobile/dist-web" # keep the one built earlier rather than fall back to the classic page
		cp "$APP/mobile/dist-web/app.html" "$NEW/mobile/dist-web/app.html"
	fi
}

# --- Python ----------------------------------------------------------------------------------------
make_venv() {
	# A venv made by a Python that has since been removed or upgraded away is rebuilt.
	if [ -x "$VENV/bin/python" ] && ! "$VENV/bin/python" -c 'import sys; sys.exit(sys.version_info < (3, 10))' 2>/dev/null; then
		rm -rf "$VENV"
	fi
	if [ ! -x "$VENV/bin/python" ]; then
		"$PY3" -m venv "$VENV" </dev/null || {
			rm -rf "$VENV"
			[ "$OS" = linux ] && die "making a Python environment failed: sudo apt install python3-venv   (then run this again)"
			die "making a Python environment with $PY3 failed"
		}
	fi
	"$VENV/bin/python" -m pip install --quiet --disable-pip-version-check -r "$APP/spike/requirements.txt" </dev/null ||
		die "installing Python packages failed (see above); check your connection and re-run"
	say "  $("$VENV/bin/python" --version) in $VENV"
}

# --- the one question ------------------------------------------------------------------------------
env_get() { [ -f "$ENV_FILE" ] && sed -n "s/^$1=//p" "$ENV_FILE" | tail -n 1 | sed -e 's/^"\(.*\)"$/\1/' -e "s/^'\(.*\)'$/\1/" || true; }

TTY=0
open_tty() { if [ -z "${SOLOYOLO_NO_TTY:-}" ] && (: </dev/tty) 2>/dev/null; then TTY=1; fi; }
ask() { # ask <prompt> [default]: one line from the terminal (not stdin: that's this script under curl | bash)
	local reply
	printf '%s' "$1" >/dev/tty
	IFS= read -r reply </dev/tty || reply=
	printf '%s' "${reply:-${2:-}}"
}
ask_secret() {
	local reply
	printf '%s' "$1" >/dev/tty
	IFS= read -rs reply </dev/tty || reply=
	printf '\n' >/dev/tty
	printf '%s' "$reply"
}

ollama_models() { # names of the models Ollama has, the Gemma ones first; empty if Ollama isn't running
	command -v curl >/dev/null 2>&1 || return 0
	curl -fsS --max-time 2 "$OLLAMA/api/tags" 2>/dev/null | "$PY3" -c 'import json, sys
names = [m.get("name", "") for m in json.load(sys.stdin).get("models", [])]
for n in sorted(filter(None, names), key=lambda n: "gemma" not in n): print(n)' 2>/dev/null || true
}

choose_reader() {
	local have_claude=0 models="" n=0 pick opt_claude="" opt_ollama="" opt_api opt_later url key model
	command -v claude >/dev/null 2>&1 && have_claude=1
	EXTRACTOR="" LLM_URL="" LLM_MODEL="" LLM_KEY=""

	if [ -z "$READER" ] && [ -n "$(env_get SOLOYOLO_EXTRACTOR)" ]; then
		say "  keeping your reader: $(env_get SOLOYOLO_EXTRACTOR) $(env_get SOLOYOLO_LLM_MODEL)  (SOLOYOLO_READER=ask to change it)"
		EXTRACTOR=keep
		return 0
	fi
	[ "$READER" != ask ] || READER=""
	if [ -z "$READER" ]; then
		models=$(ollama_models)
		if [ "$TTY" != 1 ]; then
			say "  no terminal to ask in: starting with the built-in reader (set SOLOYOLO_READER to choose)"
			READER=later
		else
			{
				say ""
				say "Which reader should find the promises in your chats? (re-run with SOLOYOLO_READER=ask to change)"
				if [ "$have_claude" = 1 ]; then n=$((n + 1)); opt_claude=$n
					say "  $n) Claude, through your Claude Code subscription. Chat text goes to Anthropic."; fi
				if [ -n "$models" ]; then n=$((n + 1)); opt_ollama=$n
					say "  $n) Ollama on this machine ($(say "$models" | head -n 1)). Free; nothing leaves this machine."; fi
				n=$((n + 1)); opt_api=$n
				say "  $n) An API key: OpenRouter, DeepInfra or any OpenAI-compatible service. Chat text goes to them."
				n=$((n + 1)); opt_later=$n
				say "  $n) Decide later. The simple built-in reader; nothing leaves this machine."
			} >/dev/tty
			pick=$(ask "Choose 1-$n [$n]: " "$n")
			case $pick in
			"$opt_claude") READER=claude-code ;;
			"$opt_ollama") READER=ollama ;;
			"$opt_api") READER=api ;;
			"$opt_later") READER=later ;;
			*) die "'$pick' isn't one of 1-$n; run it again" ;;
			esac
		fi
	fi

	case $READER in
	claude | claude-code)
		[ "$have_claude" = 1 ] || die "SOLOYOLO_READER=claude-code but \`claude\` isn't on PATH. Install Claude Code, run \`claude\` once to log in, then re-run"
		EXTRACTOR=claude-code
		;;
	ollama)
		[ -n "$models" ] || models=$(ollama_models)
		model=${SOLOYOLO_LLM_MODEL:-$(say "$models" | head -n 1)}
		[ -n "$model" ] || die "Ollama isn't answering at $OLLAMA, or has no models. Start it and pull one (ollama pull gemma4:e4b), then re-run"
		if [ "$TTY" = 1 ] && [ -z "${SOLOYOLO_LLM_MODEL:-}" ] && [ "$(say "$models" | wc -l)" -gt 1 ]; then
			say "  Ollama has: $(say "$models" | tr '\n' ' ')" >/dev/tty
			model=$(ask "  Model [$model]: " "$model")
		fi
		EXTRACTOR=open-model LLM_URL=$OLLAMA/v1 LLM_MODEL=$model
		;;
	api)
		url=${SOLOYOLO_LLM_URL:-}
		if [ -z "$url" ] && [ "$TTY" = 1 ]; then
			say "  1) OpenRouter  2) DeepInfra  3) another OpenAI-compatible service" >/dev/tty
			case $(ask "  Service [1]: " 1) in
			1) url=$DEFAULT_API_URL ;;
			2) url=https://api.deepinfra.com/v1/openai ;;
			3) url=$(ask "  Its base URL (the part before /chat/completions): ") ;;
			*) die "choose 1, 2 or 3" ;;
			esac
		fi
		url=${url:-$DEFAULT_API_URL}
		case $url in https://* | http://127.0.0.1* | http://localhost*) ;; *) die "the API URL must start with https:// (got '$url')" ;; esac
		key=${SOLOYOLO_LLM_KEY:-}
		if [ -z "$key" ] && [ "$TTY" = 1 ]; then key=$(ask_secret "  API key (not shown): "); fi
		[ -n "$key" ] || die "SOLOYOLO_READER=api needs a key: set SOLOYOLO_LLM_KEY, or run it in a terminal"
		model=${SOLOYOLO_LLM_MODEL:-$DEFAULT_API_MODEL}
		if [ "$TTY" = 1 ] && [ -z "${SOLOYOLO_LLM_MODEL:-}" ]; then model=$(ask "  Model [$model]: " "$model"); fi
		EXTRACTOR=open-model LLM_URL=$url LLM_MODEL=$model LLM_KEY=$key
		;;
	later | heuristic) EXTRACTOR=heuristic ;;
	*) die "SOLOYOLO_READER must be claude-code, ollama, api, later or ask (got '$READER')" ;;
	esac
	for v in "$LLM_URL" "$LLM_MODEL" "$LLM_KEY"; do
		case $v in *[[:space:]]* | *'"'* | *"'"* | *\\*) die "a URL, model or key can't hold spaces, quotes or backslashes" ;; esac
	done
	say "  reader: $EXTRACTOR${LLM_MODEL:+ ($LLM_MODEL)}"
}

# Rewrites the reader's lines in $ENV_FILE, keeping any others you added. Mode 600 before the key is in it.
write_env() {
	local tmp
	[ "$EXTRACTOR" != keep ] || return 0
	tmp=$(mktemp "$DATA/.env.XXXXXX")
	chmod 600 "$tmp"
	{
		say "# soloyolo settings, read by every background job (scripts/soloyolo-job.sh). Written by install.sh;"
		say "# lines other than these four are kept on re-runs. Holds your API key if you gave one: keep it private."
		say "SOLOYOLO_EXTRACTOR=$EXTRACTOR"
		[ -z "$LLM_URL" ] || say "SOLOYOLO_LLM_URL=$LLM_URL"
		[ -z "$LLM_MODEL" ] || say "SOLOYOLO_LLM_MODEL=$LLM_MODEL"
		[ -z "$LLM_KEY" ] || say "SOLOYOLO_LLM_KEY=$LLM_KEY"
		[ ! -f "$ENV_FILE" ] || grep -v -e '^#' -e '^SOLOYOLO_EXTRACTOR=' -e '^SOLOYOLO_LLM_URL=' -e '^SOLOYOLO_LLM_MODEL=' \
			-e '^SOLOYOLO_LLM_KEY=' "$ENV_FILE" || true
	} >"$tmp"
	mv "$tmp" "$ENV_FILE"
	chmod 600 "$ENV_FILE"
}

# SOLOYOLO_PHONE (or --phone) is kept in $ENV_FILE, where the serve job reads it; unset leaves it as it was.
write_phone() {
	local tmp
	[ -n "$PHONE" ] || return 0
	case $PHONE in 0 | 1) ;; *) die "SOLOYOLO_PHONE must be 1 or 0 (got '$PHONE')" ;; esac
	tmp=$(mktemp "$DATA/.env.XXXXXX")
	chmod 600 "$tmp"
	{
		[ ! -f "$ENV_FILE" ] || grep -v -e '^SOLOYOLO_PHONE=' "$ENV_FILE" || true
		say "SOLOYOLO_PHONE=$PHONE"
	} >"$tmp"
	mv "$tmp" "$ENV_FILE"
	chmod 600 "$ENV_FILE"
	if [ "$PHONE" = 1 ]; then say "  phone: on (pair it from the setup page, Phone card)"; else say "  phone: off"; fi
}

# An update keeps the port the installed app is on: a paired phone has it in its address.
choose_port() {
	local f
	[ -z "$PORT" ] || return 0
	if [ "$OS" = darwin ]; then
		f=${SOLOYOLO_AGENTS_DIR:-$HOME/Library/LaunchAgents}/com.soloyolo.serve.plist
	else
		f=${SOLOYOLO_UNITS_DIR:-${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user}/soloyolo-serve.service
	fi
	PORT=$(env_get SOLOYOLO_PORT)
	if [ -z "$PORT" ] && [ -f "$f" ]; then
		PORT=$(sed -n -e 's|.*<key>SOLOYOLO_PORT</key><string>\([0-9][0-9]*\)</string>.*|\1|p' \
			-e 's|.*"SOLOYOLO_PORT=\([0-9][0-9]*\)".*|\1|p' "$f" | head -n 1)
	fi
	PORT=${PORT:-8765}
	[ "$PORT" = 8765 ] || say "  keeping your port: $PORT  (SOLOYOLO_PORT changes it)"
}

# --- services ----------------------------------------------------------------------------------------
install_services() {
	local extractor
	extractor=$(env_get SOLOYOLO_EXTRACTOR)
	export SOLOYOLO_REPO=$APP SOLOYOLO_DATA=$DATA SOLOYOLO_PYTHON=$VENV/bin/python \
		SOLOYOLO_CONNECTORD=$APP/connectord/connectord SOLOYOLO_EXTRACTOR=${extractor:-heuristic} \
		SOLOYOLO_PORT=$PORT DRY_RUN
	if [ "$OS" = darwin ]; then
		bash "$APP/scripts/install-mac.sh" </dev/null
	else
		bash "$APP/scripts/install-linux.sh" </dev/null
	fi
}

open_app() {
	local url=http://127.0.0.1:$PORT/welcome i
	for i in $(seq 1 30); do
		curl -fsS -o /dev/null --max-time 2 "http://127.0.0.1:$PORT/" 2>/dev/null && break
		[ "$i" -lt 30 ] || { say "The app hasn't answered yet; see $DATA/logs/serve.log. Then open $url"; return 0; }
		sleep 1
	done
	step "soloyolo is running"
	if [ "$OS" = darwin ]; then
		open "$url" 2>/dev/null || true
		say "Set it up at $url (opened in your browser): link WhatsApp and Telegram, then read your chats."
	elif { [ -n "${DISPLAY:-}" ] || [ -n "${WAYLAND_DISPLAY:-}" ]; } && command -v xdg-open >/dev/null 2>&1; then
		xdg-open "$url" >/dev/null 2>&1 || true
		say "Set it up at $url: link WhatsApp and Telegram, then read your chats."
	else
		# It listens on 127.0.0.1 only, on purpose: reach it from your own computer through SSH.
		say "Set it up from your computer's browser. Forward the port over SSH, then open $url"
		say "  ssh -L $PORT:127.0.0.1:$PORT $(id -un)@$(hostname 2>/dev/null || echo this-machine)"
	fi
}

main() {
	while [ $# -gt 0 ]; do
		case $1 in
		--reader) READER=${2:?--reader needs a value}; shift ;;
		--version) VERSION=${2:?--version needs a tag}; shift ;;
		--dry-run) DRY_RUN=1 ;;
		--phone) PHONE=1 ;;
		-h | --help)
			if [ -f "${BASH_SOURCE[0]:-}" ]; then sed -n '2,30p' "${BASH_SOURCE[0]}"; else say "Settings: see the top of install.sh"; fi
			exit 0
			;;
		*) die "unknown option $1 (--reader, --version, --phone, --dry-run)" ;;
		esac
		shift
	done
	case $DATA in /*) ;; *) die "SOLOYOLO_DATA must be an absolute path" ;; esac
	case $VERSION in latest | v[0-9]*) ;; *) die "SOLOYOLO_VERSION must be latest or a tag like v0.1.0" ;; esac
	case $REF in '' | [A-Za-z0-9]*) ;; *) die "SOLOYOLO_REF must be a branch name" ;; esac
	case $REF in *[!A-Za-z0-9._/-]* | *..*) die "SOLOYOLO_REF must be a branch name" ;; esac
	[ -z "$RELEASE_DIR" ] || RELEASE_DIR=$(cd "$RELEASE_DIR" && pwd)

	detect_platform
	find_python
	open_tty
	say "soloyolo: installing into $DATA ($OS-$ARCH, $PY3)"

	umask 077
	mkdir -p "$DATA"
	chmod 700 "$DATA"

	step "Downloading"
	DL=$(mktemp -d)
	NEW=$DATA/app.new
	trap 'rm -rf "$DL" "$NEW"' EXIT
	rm -rf "$NEW"
	mkdir -p "$NEW"
	stage_app
	# Swap the whole folder: no file from an older version lingers. Running services keep their open
	# files and are restarted onto the new code below.
	rm -rf "$DATA/app.old"
	[ ! -d "$APP" ] || mv "$APP" "$DATA/app.old"
	mv "$NEW" "$APP"
	rm -rf "$DATA/app.old"
	say "  installed $(cat "$APP/VERSION" 2>/dev/null || echo "?") in $APP"

	step "Python environment"
	make_venv

	step "Reader"
	choose_reader
	write_env
	write_phone

	step "Background services"
	choose_port
	install_services

	if [ ! -f "$APP/mobile/dist-web/app.html" ]; then
		say "note: the app isn't built (no release web app, and Node wasn't found to build it), so you'll see the"
		say "  classic page, which can't link WhatsApp or pair a phone. Install Node (brew install node), then run"
		say "  this line again, or build it in place: $APP/scripts/build-app.sh"
	fi
	if [ "$DRY_RUN" = 1 ]; then
		say ""
		say "DRY_RUN=1: installed, services written but not started."
		return 0
	fi
	open_app
	say "To update, run the same line again. To remove: $APP/uninstall.sh (--purge also deletes your data)."
}

main "$@"
