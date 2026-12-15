#!/bin/bash
# Make the source part of a release and checksum everything: package-release.sh OUT_DIR [VERSION]
#
# OUT_DIR already holds the built assets (the release workflow puts connectord-<os>-<arch> and
# soloyolo-web.html there). This adds soloyolo-src.tar.gz, the code install.sh puts in ~/.soloyolo/app,
# then writes SHA256SUMS over every file in OUT_DIR, which install.sh checks before using any of them.
# The release workflow and scripts/test-install.sh both use it, so the test installs what a release ships.
set -euo pipefail

REPO=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
OUT=${1:?usage: package-release.sh OUT_DIR [VERSION]}
VERSION=${2:-dev}

die() { echo "package-release: $*" >&2; exit 1; }
case $VERSION in *[!A-Za-z0-9._-]*) die "VERSION may hold letters, digits, . _ - only (got '$VERSION')" ;; esac
mkdir -p "$OUT"
OUT=$(cd "$OUT" && pwd)

# What runs on the user's machine: spike (the server and readers), the job scripts, connectord's source
# (its schema is read by spike, and install.sh builds from it where no binary is published), the browser
# extension to load unpacked, and the docs the setup screen links to.
PATHS="spike scripts connectord extension docs README.md install.sh uninstall.sh"
for p in $PATHS; do [ -e "$REPO/$p" ] || die "missing $p"; done

stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
mkdir "$stage/soloyolo"
# COPYFILE_DISABLE: macOS tar would otherwise add ._ files. The excludes drop local builds and stores.
# shellcheck disable=SC2086 # PATHS is a space-separated list
(cd "$REPO" && COPYFILE_DISABLE=1 tar -cf - \
	--exclude='__pycache__' --exclude='*.pyc' --exclude='node_modules' --exclude='.venv' \
	--exclude='*.db' --exclude='*.db-wal' --exclude='*.db-shm' --exclude='connectord/connectord' \
	$PATHS) | tar -xf - -C "$stage/soloyolo"
printf '%s\n' "$VERSION" >"$stage/soloyolo/VERSION"
(cd "$stage" && COPYFILE_DISABLE=1 tar -czf "$OUT/soloyolo-src.tar.gz" soloyolo)
echo "wrote $OUT/soloyolo-src.tar.gz ($VERSION)"

if command -v sha256sum >/dev/null 2>&1; then sum() { sha256sum "$@"; }; else sum() { shasum -a 256 "$@"; }; fi
(
	cd "$OUT"
	rm -f SHA256SUMS
	for f in *; do if [ -f "$f" ]; then sum "$f"; fi; done >"$stage/SHA256SUMS"
	mv "$stage/SHA256SUMS" SHA256SUMS
)
echo "wrote $OUT/SHA256SUMS"
cat "$OUT/SHA256SUMS"
