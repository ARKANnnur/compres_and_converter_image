#!/usr/bin/env bash
# build_release.sh — bikin aplikasi siap unduh (PyInstaller + AppImage + tar.gz).
# Output ada di dist/. Butuh: python3 + PyInstaller + (opsional) appimagetool.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
VERSION="${VERSION:-1.0.0}"
APPIMAGETOOL="${APPIMAGETOOL:-$HOME/.local/opt/appimagetool/appimagetool-x86_64.AppImage}"

if ! python3 -c "import PyInstaller" 2>/dev/null; then
  echo "PyInstaller belum ada. Jalankan: python3 -m pip install --user pyinstaller" >&2
  exit 1
fi

echo "==> PyInstaller build (one-folder)"
python3 -m PyInstaller --noconfirm --clean --name TexShrink --windowed \
  --add-data "$ROOT/assets/icon.svg:assets" \
  --exclude-module numpy --exclude-module yaml --exclude-module psutil --exclude-module scipy \
  --workpath "$ROOT/build/pyinstaller" --specpath "$ROOT/build" --distpath "$ROOT/dist" \
  "$ROOT/main.py"

echo "==> Prune unused Qt plugins/libs"
python3 "$ROOT/scripts/prune_bundle.py" "$ROOT/dist/TexShrink"

echo "==> Portable tar.gz"
STAGE="$ROOT/build/tar-stage"
rm -rf "$STAGE"
mkdir -p "$STAGE/TexShrink-$VERSION"
cp -a "$ROOT/dist/TexShrink/." "$STAGE/TexShrink-$VERSION/"
cp "$ROOT/README.md" "$ROOT/README.id.md" "$ROOT/LICENSE" "$STAGE/TexShrink-$VERSION/"
tar -C "$STAGE" -czf "$ROOT/dist/TexShrink-$VERSION-linux-x86_64.tar.gz" "TexShrink-$VERSION"

if [[ -x "$APPIMAGETOOL" ]]; then
  echo "==> AppImage"
  APPDIR="$ROOT/build/TexShrink.AppDir"
  rm -rf "$APPDIR"
  mkdir -p "$APPDIR/usr/bin" "$APPDIR/usr/share/icons/hicolor/256x256/apps" "$APPDIR/usr/share/applications"
  cp -a "$ROOT/dist/TexShrink/." "$APPDIR/usr/bin/"
  if command -v magick >/dev/null 2>&1; then
    magick -background none "$ROOT/assets/icon.svg" -resize 256x256 "$APPDIR/texshrink.png"
  else
    cp "$ROOT/assets/icon.png" "$APPDIR/texshrink.png"
  fi
  cp "$APPDIR/texshrink.png" "$APPDIR/usr/share/icons/hicolor/256x256/apps/texshrink.png"
  cat > "$APPDIR/AppRun" <<'EOF'
#!/bin/sh
HERE="$(dirname "$(readlink -f "$0")")"
export PATH="$HERE/usr/bin:$PATH"
exec "$HERE/usr/bin/TexShrink" "$@"
EOF
  chmod +x "$APPDIR/AppRun"
  cat > "$APPDIR/texshrink.desktop" <<'EOF'
[Desktop Entry]
Type=Application
Name=TexShrink
Comment=Texture optimizer for Godot (batch compress, convert, PDF, KTX2)
Exec=TexShrink %F
Icon=texshrink
Terminal=false
Categories=Graphics;2DGraphics;RasterGraphics;
StartupWMClass=texshrink
MimeType=image/png;image/jpeg;image/webp;application/pdf;
EOF
  cp "$APPDIR/texshrink.desktop" "$APPDIR/usr/share/applications/texshrink.desktop"
  ARCH=x86_64 VERSION="$VERSION" "$APPIMAGETOOL" --no-appstream \
    "$APPDIR" "$ROOT/dist/TexShrink-$VERSION-x86_64.AppImage"
else
  echo "SKIP AppImage: appimagetool tidak ditemukan di $APPIMAGETOOL" >&2
fi

echo "==> Selesai. Artifact di dist/:"
ls -lh "$ROOT/dist"
