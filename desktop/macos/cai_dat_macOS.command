#!/bin/bash
set -euo pipefail

export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
APP_DIR="$(cd "$(dirname "$0")" && pwd)"
VENV_DIR="$APP_DIR/.venv"

echo "============================================"
echo "  Cai dat moi truong Media2MD Studio (macOS)"
echo "============================================"

if ! command -v ffmpeg >/dev/null 2>&1; then
  echo "[!] Chua thay ffmpeg. Neu may co Homebrew, hay chay: brew install ffmpeg"
fi

if command -v uv >/dev/null 2>&1; then
  echo "==> Dang tao moi truong ao bang uv..."
  uv venv "$VENV_DIR"
  uv pip install --python "$VENV_DIR/bin/python" mlx-whisper yt-dlp youtube-transcript-api pypdf pymupdf
else
  PY_BIN="$(command -v python3.12 || command -v python3)"
  echo "==> Dang tao moi truong ao bang $PY_BIN..."
  "$PY_BIN" -m venv "$VENV_DIR"
  "$VENV_DIR/bin/pip" install --upgrade pip
  "$VENV_DIR/bin/pip" install mlx-whisper yt-dlp youtube-transcript-api pypdf pymupdf
fi

ln -sfn "$VENV_DIR" "$HOME/.media2md_venv" || true

echo ""
echo "==> CAI DAT HOAN TAT! Hay nhap dup Media2MD Studio.app de su dung."
