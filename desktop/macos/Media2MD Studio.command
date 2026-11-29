#!/bin/bash
set -euo pipefail
APP_DIR="$(cd "$(dirname "$0")" && pwd)"
BIN="$APP_DIR/Media2MD Studio.app/Contents/MacOS/Media2MDStudio"
nohup "$BIN" >/dev/null 2>&1 &
disown || true
