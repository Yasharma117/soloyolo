#!/bin/bash
# Tests install.sh and uninstall.sh against a fake release made by scripts/package-release.sh from this
# tree, in a throwaway HOME, with DRY_RUN=1: files are installed and services written, nothing is started.
# Needs bash, tar, python3 >= 3.10 and the network (pip installs spike/requirements.txt into the venv).
# Runs in CI on ubuntu (.github/workflows/ci.yml) and on a Mac.
set -euo pipefail

REPO=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
# The throwaway HOME must be the only home in play. The installers follow XDG_CONFIG_HOME (as they should), and
# CI runners set it, so left alone the units would be written into the runner's real config, not the fake HOME.
unset XDG_CONFIG_HOME XDG_DATA_HOME XDG_STATE_HOME XDG_CACHE_HOME
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
fails=0
pass() { echo "ok   $*"; }
fail() { echo "FAIL $*"; fails=$((fails + 1)); }
check() { # check <description> <command...>
	local what=$1
	shift
	if "$@" >/dev/null 2>&1; then pass "$what"; else fail "$what"; fi
}
mode() { if stat -c %a "$1" >/dev/null 2>&1; then stat -c %a "$1"; else stat -f %Lp "$1"; fi; }

# --- a fake release ------------------------------------------------------------------------------
REL=$T/release
mkdir -p "$REL"
for p in darwin-arm64 darwin-amd64 linux-amd64 linux-arm64; do
	printf '#!/bin/sh\necho fake connectord %s "$@"\n' "$p" >"$REL/connectord-$p"
	chmod 755 "$REL/connectord-$p"
done
echo '<html>web v1</html>' >"$REL/soloyolo-web.html"
bash "$REPO/scripts/package-release.sh" "$REL" v0.0.1-test >/dev/null

H=$T/home
mkdir -p "$H"
D=$H/.soloyolo
run_install() { # env HOME etc. set here; extra env passed by the caller
	env HOME="$H" SOLOYOLO_RELEASE_DIR="$REL" DRY_RUN=1 SOLOYOLO_NO_TTY=1 SOLOYOLO_ARCH=amd64 "$@"
}

# --- 1. fresh install on Linux, as `curl | bash` runs it (the script on stdin), reader from env ------
out=$(run_install SOLOYOLO_OS=linux SOLOYOLO_READER=api SOLOYOLO_LLM_KEY=sk-test-123 bash <"$REPO/install.sh" 2>&1) ||
	{ echo "$out"; fail "fresh install exits 0"; }
check "code installed" test -f "$D/app/spike/__main__.py"
check "version recorded" grep -qx v0.0.1-test "$D/app/VERSION"
check "connectord for linux-amd64" grep -q "linux-amd64" "$D/app/connectord/connectord"
check "connectord executable" test -x "$D/app/connectord/connectord"
check "web app in place" grep -q "web v1" "$D/app/mobile/dist-web/app.html"
check "venv has pydantic" "$D/venv/bin/python" -c 'import pydantic'
check "env file written" grep -qx SOLOYOLO_EXTRACTOR=open-model "$D/env"
check "env file has the key" grep -qx SOLOYOLO_LLM_KEY=sk-test-123 "$D/env"
check "env file defaults to OpenRouter" grep -qx SOLOYOLO_LLM_URL=https://openrouter.ai/api/v1 "$D/env"
check "env file is mode 600" test "$(mode "$D/env")" = 600
check "data folder is mode 700" test "$(mode "$D")" = 700
U=$H/.config/systemd/user
for u in soloyolo-serve.service soloyolo-connectord.service soloyolo-telegram.service soloyolo-watch.service \
	soloyolo-watch.timer soloyolo-digest.service soloyolo-digest.timer; do
	check "unit $u written" test -f "$U/$u"
done
check "no unfilled placeholders" bash -c "! grep -l '@[A-Z_]*@' '$U'/soloyolo-*"
check "serve unit runs the job script" grep -q "ExecStart=/bin/bash $D/app/scripts/soloyolo-job.sh serve" "$U/soloyolo-serve.service"
check "units use the venv" grep -q "SOLOYOLO_PYTHON=$D/venv/bin/python" "$U/soloyolo-connectord.service"
check "units carry the extractor" grep -q "SOLOYOLO_EXTRACTOR=open-model" "$U/soloyolo-watch.service"
check "the key is not in any unit" bash -c "! grep -r sk-test-123 '$U'"
check "digest timer at 07:30" grep -q "OnCalendar=\*-\*-\* 07:30:00" "$U/soloyolo-digest.timer"
check "no leftover staging folder" test ! -e "$D/app.new"
if command -v systemd-analyze >/dev/null 2>&1; then
	# Syntax only: on a CI runner verify may also complain that there's no user session, which is fine.
	sa=$(systemd-analyze verify "$U"/soloyolo-*.service "$U"/soloyolo-*.timer 2>&1 || true)
	if grep -Eiq "unknown (key|section|lvalue)|invalid|failed to parse|bad-setting" <<<"$sa"; then
		echo "$sa"
		fail "systemd-analyze verify"
	else
		pass "systemd-analyze verify (syntax)"
	fi
fi

# --- 2. the job script reads the env file, and it beats the unit's extractor --------------------------
cat >"$T/fakepy" <<'EOF'
#!/bin/sh
echo "$SOLOYOLO_EXTRACTOR|$SOLOYOLO_LLM_MODEL|$*" >>"$SOLOYOLO_DATA/fakepy.log"
EOF
chmod +x "$T/fakepy"
env SOLOYOLO_DATA="$D" SOLOYOLO_REPO="$D/app" SOLOYOLO_PYTHON="$T/fakepy" SOLOYOLO_EXTRACTOR=heuristic \
	bash "$D/app/scripts/soloyolo-job.sh" watch >/dev/null 2>&1 || true
check "job: env file's reader is used" grep -q "^open-model|google/gemma-4-26b-a4b-it|.*--extractor open-model" "$D/fakepy.log"
env SOLOYOLO_DATA="$D" SOLOYOLO_REPO="$D/app" SOLOYOLO_PYTHON="$T/fakepy" SOLOYOLO_PORT=9999 \
	bash "$D/app/scripts/soloyolo-job.sh" serve >/dev/null 2>&1 || true
check "job: serve runs spike serve on the port" grep -q "serve --port 9999" "$D/fakepy.log"

# --- 3. re-run = update: new code replaces old, the reader (and key) is kept, no question asked ------
echo '<html>web v2</html>' >"$REL/soloyolo-web.html"
bash "$REPO/scripts/package-release.sh" "$REL" v0.0.2-test >/dev/null
touch "$D/soloyolo.db"
echo "SOLOYOLO_TOP=7" >>"$D/env"
out=$(run_install SOLOYOLO_OS=linux bash "$REPO/install.sh" 2>&1) || { echo "$out"; fail "update exits 0"; }
check "update: new version" grep -qx v0.0.2-test "$D/app/VERSION"
check "update: new web app" grep -q "web v2" "$D/app/mobile/dist-web/app.html"
check "update: reader kept" grep -qx SOLOYOLO_LLM_KEY=sk-test-123 "$D/env"
check "update: says it kept it" grep -q "keeping your reader" <<<"$out"
check "update: data kept" test -f "$D/soloyolo.db"
run_install SOLOYOLO_OS=linux SOLOYOLO_READER=later bash "$REPO/install.sh" >/dev/null 2>&1
check "change reader: heuristic" grep -qx SOLOYOLO_EXTRACTOR=heuristic "$D/env"
check "change reader: old key dropped" bash -c "! grep -q SOLOYOLO_LLM_KEY '$D/env'"
check "change reader: your own lines kept" grep -qx SOLOYOLO_TOP=7 "$D/env"
run_install SOLOYOLO_OS=linux bash "$REPO/install.sh" --phone >/dev/null 2>&1
check "--phone: kept in the env file" grep -qx SOLOYOLO_PHONE=1 "$D/env"
check "--phone: reader kept" grep -qx SOLOYOLO_EXTRACTOR=heuristic "$D/env"
check "--phone: env file still mode 600" test "$(mode "$D/env")" = 600
env SOLOYOLO_DATA="$D" SOLOYOLO_REPO="$D/app" SOLOYOLO_PYTHON="$T/fakepy" SOLOYOLO_PORT=9998 \
	bash "$D/app/scripts/soloyolo-job.sh" serve >/dev/null 2>&1 || true
check "job: phone mode passes --phone" grep -q "serve --port 9998 --phone" "$D/fakepy.log"
run_install SOLOYOLO_OS=linux SOLOYOLO_PHONE=0 bash "$REPO/install.sh" >/dev/null 2>&1
check "SOLOYOLO_PHONE=0: turned off" bash -c "grep -qx SOLOYOLO_PHONE=0 '$D/env' && [ \$(grep -c SOLOYOLO_PHONE '$D/env') = 1 ]"

run_install SOLOYOLO_OS=linux SOLOYOLO_PORT=8766 bash "$REPO/install.sh" >/dev/null 2>&1
run_install SOLOYOLO_OS=linux bash "$REPO/install.sh" >/dev/null 2>&1
check "an update keeps the port" grep -q '"SOLOYOLO_PORT=8766"' "$U/soloyolo-serve.service"

# --- 4. macOS: the launchd agents, the serve one included ------------------------------------------
run_install SOLOYOLO_OS=darwin SOLOYOLO_ARCH=arm64 bash "$REPO/install.sh" >"$T/mac.out" 2>&1 || { cat "$T/mac.out"; fail "mac install exits 0"; }
A=$H/Library/LaunchAgents
for l in serve connectord watch digest telegram; do check "plist com.soloyolo.$l" test -f "$A/com.soloyolo.$l.plist"; done
check "mac: connectord for darwin-arm64" grep -q "darwin-arm64" "$D/app/connectord/connectord"
check "mac: no unfilled placeholders" bash -c "! grep -l '@[A-Z_]*@' '$A'/com.soloyolo.*"
check "mac: serve plist has the port" grep -q "<string>8765</string>" "$A/com.soloyolo.serve.plist"
run_install SOLOYOLO_OS=darwin SOLOYOLO_ARCH=arm64 SOLOYOLO_PORT=8766 bash "$REPO/install.sh" >/dev/null 2>&1
check "mac: SOLOYOLO_PORT sets the port" grep -q "<string>8766</string>" "$A/com.soloyolo.serve.plist"
run_install SOLOYOLO_OS=darwin SOLOYOLO_ARCH=arm64 bash "$REPO/install.sh" >/dev/null 2>&1
check "mac: an update keeps the port" grep -q "<string>8766</string>" "$A/com.soloyolo.serve.plist"
if command -v plutil >/dev/null 2>&1; then check "mac: plutil -lint" plutil -lint -s "$A"/com.soloyolo.*.plist; fi

# --- 5. a bad checksum stops the install before anything changes -------------------------------------
cp -R "$REL" "$T/bad"
echo tampered >>"$T/bad/connectord-linux-amd64"
if out=$(env HOME="$H" SOLOYOLO_RELEASE_DIR="$T/bad" DRY_RUN=1 SOLOYOLO_NO_TTY=1 SOLOYOLO_OS=linux SOLOYOLO_ARCH=amd64 \
	bash "$REPO/install.sh" 2>&1); then fail "tampered release must fail"; else pass "tampered release fails"; fi
check "tampered: says checksum" grep -q "checksum mismatch for connectord-linux-amd64" <<<"$out"
check "tampered: installed app untouched" grep -q "darwin-arm64" "$D/app/connectord/connectord"

# --- 6. no binary for this platform and no Go: a clear error ----------------------------------------
rm "$T/bad/connectord-linux-amd64"
(cd "$T/bad" && grep -v connectord-linux-amd64 SHA256SUMS >S && mv S SHA256SUMS)
if out=$(env HOME="$H" SOLOYOLO_RELEASE_DIR="$T/bad" DRY_RUN=1 SOLOYOLO_NO_TTY=1 SOLOYOLO_OS=linux SOLOYOLO_ARCH=amd64 \
	SOLOYOLO_GO=no-such-go bash "$REPO/install.sh" 2>&1); then fail "no binary, no Go must fail"; else pass "no binary, no Go fails"; fi
check "no binary: says to install Go" grep -q "Go isn't installed" <<<"$out"

# --- 7. a fresh install with no terminal and no SOLOYOLO_READER starts with the built-in reader -------
H2=$T/home2
mkdir -p "$H2"
env HOME="$H2" SOLOYOLO_RELEASE_DIR="$REL" DRY_RUN=1 SOLOYOLO_NO_TTY=1 SOLOYOLO_OS=linux SOLOYOLO_ARCH=arm64 \
	bash "$REPO/install.sh" >/dev/null 2>&1 || fail "no-tty install exits 0"
check "no tty: heuristic" grep -qx SOLOYOLO_EXTRACTOR=heuristic "$H2/.soloyolo/env"

# --- 8. uninstall keeps data; --purge deletes it ----------------------------------------------------
env HOME="$H" DRY_RUN=1 bash "$REPO/uninstall.sh" >/dev/null
check "uninstall: units gone" test ! -e "$U/soloyolo-serve.service"
check "uninstall: plists gone" test ! -e "$A/com.soloyolo.serve.plist"
check "uninstall: app gone" test ! -e "$D/app"
check "uninstall: venv gone" test ! -e "$D/venv"
check "uninstall: data kept" test -f "$D/soloyolo.db"
check "uninstall: env kept" test -f "$D/env"
env HOME="$H" DRY_RUN=1 bash "$REPO/uninstall.sh" --purge >/dev/null
check "purge: data gone" test ! -e "$D"
if env HOME="$H" DRY_RUN=1 SOLOYOLO_DATA="$H" bash "$REPO/uninstall.sh" --purge >/dev/null 2>&1; then
	fail "purge must refuse HOME"
else
	pass "purge refuses HOME"
fi

echo
if [ "$fails" = 0 ]; then echo "all install tests passed"; else echo "$fails failed"; exit 1; fi
