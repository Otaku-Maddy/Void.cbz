#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
ROOT=$PWD
MODE=${1:-all}
case "$MODE" in all|appimage|deb|bundle) ;; *) echo 'Usage: build.sh [all|appimage|deb|bundle]' >&2; exit 2;; esac
[[ $(uname -s) == Linux && $(uname -m) == x86_64 ]] || { echo 'Requires x86_64 Linux'; exit 1; }
[[ $EUID != 0 ]] || { echo 'Build as a normal user, not root'; exit 1; }
PYTHON=${PYTHON:-python3}
"$PYTHON" -m venv .venv-linux-build
PY="$ROOT/.venv-linux-build/bin/python"
"$PY" -m pip install -r requirements-build.txt
VERSION=$("$PY" -c 'from tankobon.version import VERSION; print(VERSION)')
QT_QPA_PLATFORM=offscreen "$PY" -m unittest discover -s tests -v
"$PY" -m PyInstaller --noconfirm --clean --onedir --name void-cbz --distpath "$ROOT/dist-linux" --workpath "$ROOT/build-linux/pyinstaller" --specpath "$ROOT/build-linux" main.py
BUNDLE="$ROOT/dist-linux/void-cbz"
test -x "$BUNDLE/void-cbz"
mkdir -p release-linux
if [[ $MODE == bundle ]]; then exit 0; fi
STAGE=$(mktemp -d "$ROOT/build-linux/stage.XXXXXX")
trap 'rm -rf -- "$STAGE"' EXIT
install_tree() {
 local dest=$1
 mkdir -p "$dest/usr/lib/void-cbz" "$dest/usr/share/applications" "$dest/usr/share/icons/hicolor/256x256/apps"
 cp -a "$BUNDLE/." "$dest/usr/lib/void-cbz/"
 install -m644 packaging/linux/void-cbz.desktop "$dest/usr/share/applications/void-cbz.desktop"
 "$PY" -c 'from PIL import Image; import sys; Image.open(sys.argv[1]).resize((256,256)).save(sys.argv[2])' assets/tankobon.png "$dest/usr/share/icons/hicolor/256x256/apps/void-cbz.png"
 mkdir -p "$dest/usr/bin"
 ln -s ../lib/void-cbz/void-cbz "$dest/usr/bin/void-cbz"
}
if [[ $MODE == all || $MODE == deb ]]; then
 D="$STAGE/deb"; install_tree "$D"; mkdir -p "$D/DEBIAN" "$D/usr/share/doc/void-cbz"
 cp README.md CHANGELOG.md "$D/usr/share/doc/void-cbz/"
 cat > "$D/DEBIAN/control" <<CONTROL
Package: void-cbz
Version: $VERSION
Section: graphics
Priority: optional
Architecture: amd64
Maintainer: Void.cbz project
Depends: libc6, libgl1, libegl1, libdbus-1-3, libfontconfig1, libxkbcommon0, libxkbcommon-x11-0, libxcb-cursor0, libxcb-icccm4, libxcb-image0, libxcb-keysyms1, libxcb-render-util0, libxcb-xinerama0, libxcb-xkb1, libxcb-shape0, libxcb-randr0, libxcb-sync1, libxcb-xfixes0, libxcb-shm0, libxcb-render0, libx11-xcb1
Description: Offline manga and comic reader
 Void.cbz provides a local manga library and CBZ reader.
CONTROL
 dpkg-deb --root-owner-group --build "$D" "release-linux/void-cbz_${VERSION}_amd64.deb"
 dpkg-deb --info "release-linux/void-cbz_${VERSION}_amd64.deb"
 (cd release-linux; sha256sum "void-cbz_${VERSION}_amd64.deb" > "void-cbz_${VERSION}_amd64.deb.sha256")
fi
if [[ $MODE == all || $MODE == appimage ]]; then
 TOOL=${APPIMAGETOOL:-appimagetool}
 command -v "$TOOL" >/dev/null || { echo 'Set APPIMAGETOOL to an executable appimagetool path'; exit 1; }
 TOOL=$(command -v "$TOOL")
 A="$STAGE/Void.AppDir"; install_tree "$A"
 install -m755 packaging/linux/AppRun "$A/AppRun"
 cp "$A/usr/share/applications/void-cbz.desktop" "$A/void-cbz.desktop"
 cp "$A/usr/share/icons/hicolor/256x256/apps/void-cbz.png" "$A/void-cbz.png"
 ln -s void-cbz.png "$A/.DirIcon"
 ARCH=x86_64 APPIMAGE_EXTRACT_AND_RUN=1 "$TOOL" "$A" "$ROOT/release-linux/Void.cbz-${VERSION}-x86_64.AppImage"
 chmod +x "release-linux/Void.cbz-${VERSION}-x86_64.AppImage"
 (cd release-linux; sha256sum "Void.cbz-${VERSION}-x86_64.AppImage" > "Void.cbz-${VERSION}-x86_64.AppImage.sha256")
fi
ls -lh release-linux
