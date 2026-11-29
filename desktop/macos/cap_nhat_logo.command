#!/bin/bash
set -euo pipefail

export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
APP_DIR="$(cd "$(dirname "$0")" && pwd)"
BUNDLE="$APP_DIR/Media2MD Studio.app"
PLIST="$BUNDLE/Contents/Info.plist"
RES_DIR="$BUNDLE/Contents/Resources"

LOGO="${1:-}"
if [ -z "$LOGO" ]; then
  for cand in \
    "$APP_DIR/logo-duonglv8x.jpg" \
    "$APP_DIR/logo-duonglv8x.png" \
    "$APP_DIR/logo.jpg" \
    "$APP_DIR/logo.png"; do
    if [ -f "$cand" ]; then
      LOGO="$cand"
      break
    fi
  done
fi

if [ -z "$LOGO" ] || [ ! -f "$LOGO" ]; then
  echo "Chưa thấy file logo-duonglv8x.jpg trong thư mục Media2MD-Studio."
  exit 1
fi

echo "==> Đang tạo icon chuẩn macOS (.icns) từ: $LOGO"
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT
ICONSET="$TMP_DIR/AppIcon.iconset"
mkdir -p "$ICONSET"

# Tạo PNG chuẩn RGBA vuông 1024x1024 bằng ffmpeg (tương thích 100% với iconutil)
for sz in 16 32 128 256 512; do
  sz2=$((sz * 2))
  ffmpeg -y -i "$LOGO" -vf "scale=${sz}:${sz}:force_original_aspect_ratio=increase,crop=${sz}:${sz},format=rgba" -frames:v 1 -loglevel error "$ICONSET/icon_${sz}x${sz}.png"
  ffmpeg -y -i "$LOGO" -vf "scale=${sz2}:${sz2}:force_original_aspect_ratio=increase,crop=${sz2}:${sz2},format=rgba" -frames:v 1 -loglevel error "$ICONSET/icon_${sz}x${sz}@2x.png"
done

mkdir -p "$RES_DIR"
iconutil -c icns "$ICONSET" -o "$RES_DIR/AppIcon.icns"

/usr/libexec/PlistBuddy -c "Delete :CFBundleIconFile" "$PLIST" 2>/dev/null || true
/usr/libexec/PlistBuddy -c "Add :CFBundleIconFile string AppIcon" "$PLIST"

codesign --force --deep --sign - "$BUNDLE" 2>&1 || true
touch "$BUNDLE"
echo "==> ĐÃ CẬP NHẬT LOGO THÀNH CÔNG: $RES_DIR/AppIcon.icns"
