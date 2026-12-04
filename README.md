# Void.cbz

**A modern, offline, cross-platform manga and comic reader for Windows and Linux.**

![Version](https://img.shields.io/badge/version-1.0.0--RC1-E9433D)
![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![Qt](https://img.shields.io/badge/GUI-PySide6%20%2F%20Qt6-41CD52?logo=qt&logoColor=white)
![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20Linux-blue)
![Status](https://img.shields.io/badge/status-release%20candidate-orange)

**Created and developed by Ragavan E**

## Overview

Void.cbz is a desktop manga and comic reader designed to make managing and reading local CBZ archives simple, comfortable and efficient. It combines a modern library interface with a customizable reading engine, persistent reading progress and offline-first storage.

Originally developed under the name **Tankobon**, the project evolved from a basic CBZ reader into a feature-rich desktop application through incremental development, testing and refinement. It was subsequently rebranded as Void.cbz while preserving compatibility with existing library data.

The project aims to provide a dedicated reading experience without requiring an online account, cloud storage or an internet connection for core reading functionality.

## Contents

- [Features](#features)
- [Technology stack](#technology-stack)
- [Architecture](#architecture)
- [Development journey](#development-journey)
- [Run from source](#run-from-source)
- [Using Void.cbz](#using-voidcbz)
- [Build distribution packages](#build-distribution-packages)
- [Testing](#testing)
- [Security and privacy](#security-and-privacy)
- [Troubleshooting](#troubleshooting)
- [Roadmap](#roadmap)
- [Contributing](#contributing)
- [License](#license)
- [Author](#author)

## Features

| Area | Capabilities |
| --- | --- |
| Library | Grid and list views, search, sorting, series grouping, favorites, collections, unread and completed filters |
| Import | Multiple CBZ files, ZIP-based comics, recursive folder discovery, drag and drop, optional periodic folder scanning |
| Metadata | Editable title, series, author and tags; custom cover images |
| Reader | Single-page, double-page and vertical scrolling modes; left-to-right and right-to-left navigation; landscape-page handling |
| Reading tools | Zoom, fit modes, fullscreen, toolbar hiding, thumbnails, brightness and rotation |
| Personalization | Application light/dark themes, independent reader theme, keyboard shortcuts and integrated settings |
| Persistence | Reading progress, bookmarks, latest-opened history, SQLite backups and restore |
| Performance | Background imports and image decoding, lazy vertical loading, next-spread prefetch and bounded LRU caches |
| Diagnostics | Startup splash, local system information, rotating logs and application data folder access |

Supported archive image formats include JPEG, PNG, WebP, BMP and GIF. CBZ is the primary format; CBR, PDF and EPUB are not supported by the current implementation.

## Technology stack

| Technology | Role |
| --- | --- |
| Python | Application logic |
| PySide6 / Qt 6 | Cross-platform GUI, signals, widgets and background task coordination |
| SQLite | Library metadata, bookmarks and reading progress |
| Pillow | Image validation, thumbnails and image adjustments |
| zipfile | Direct access to CBZ archive members |
| QSettings | Persistent application preferences |
| QThreadPool / QRunnable | Background work |
| hashlib / SHA-256 | Exact-file duplicate detection |
| unittest | Automated regression tests |
| PyInstaller | Standalone application bundles |
| Inno Setup | Windows installer |
| appimagetool / dpkg-deb | Linux distribution packages |

## Architecture

```mermaid
flowchart TD
    A[Qt desktop interface] --> B[Library and application controller]
    A --> C[Reader engine]
    B --> D[SQLite storage]
    B --> E[Background workers]
    C --> E
    E --> F[CBZ archive validation and decoding]
    F --> G[Local CBZ files]
    C --> H[Image caches and rendering]
    A --> I[QSettings preferences]
```

The interface, storage layer, archive handling and reader engine are separated into modules. Background workers handle expensive operations where implemented, while GUI updates remain on the Qt GUI thread. Original archives are read directly rather than extracted into a permanent image directory.

### Project structure

```text
.
├── main.py                      # Application entry point
├── README.md
├── CHANGELOG.md
├── requirements.txt
├── requirements-build.txt
├── assets/                      # Application icons
├── tankobon/                    # Legacy internal package name
│   ├── archive.py               # Archive validation and page access
│   ├── storage.py               # SQLite library storage
│   ├── window.py                # Main application window
│   ├── reader.py                # Reader controller
│   ├── workers.py               # Background tasks
│   ├── cache.py                 # Bounded pixmap caches
│   ├── fingerprint.py           # Duplicate detection
│   ├── library_tools.py         # Folder discovery and cover tools
│   ├── preferences.py           # Settings
│   ├── backup.py                # Database backup and restore
│   ├── branding.py              # Logo and splash screen
│   ├── diagnostics.py           # Local system diagnostics
│   ├── logging_setup.py         # Rotating logs
│   ├── version.py               # Application identity and version
│   ├── reader_engine/           # Navigation, canvas, vertical mode, tools
│   └── ui/                      # Sidebar, cards, themes and settings
├── tests/                       # Automated tests
└── packaging/
    ├── linux/                   # AppImage and DEB build configuration
    └── windows/                 # PyInstaller and Inno Setup configuration
```

The internal `tankobon` package and legacy Qt storage identity are intentionally retained to preserve existing data after rebranding.

## Development journey

Void.cbz was built using an incremental, milestone-driven development process. Each stage introduced a focused set of features followed by functional testing before moving to the next stage.

| Milestone | Development focus |
| --- | --- |
| 1 | CBZ importing, SQLite persistence and basic reader |
| 2 | Modern library interface and navigation |
| 3 | Advanced page navigation and reading modes |
| 4 | Vertical reading, bookmarks and landscape handling |
| 5 / 5.1 | Integrated settings, preferences and backups |
| 6A–6B | Archive safeguards, caching, background imports and decoding |
| 6C–6D | UI consistency, independent reader themes and visual polish |
| 6E | Thumbnails, brightness, rotation and reading history |
| 6F | Background covers, vertical loading and prefetching |
| 6G | Folder scanning, drag and drop and custom covers |
| 6H | Splash screen, diagnostics and final regression testing |
| Rebranding | Tankobon renamed to Void.cbz |
| 7–8 | Windows and Linux packaging configuration |
| 9 | Planned public release and distribution verification |

The development process included designing the interface, implementing modular Python components, testing on a Linux desktop, resolving regressions and preparing platform-specific build scripts. The developer reported 40/40 final regression checks, 12/12 rebranding checks and 10/10 automated tests passing. Installer testing remains a separate release requirement.

## Run from source

### Requirements

- Python 3.13 recommended; Python 3.12 may also work with compatible dependencies.
- Modern Linux desktop or Windows 10/11 (x64 target).
- pip and Python virtual environment support.
- Internet access for initial dependency installation.

Obtain the source ZIP or clone the repository once it is published. Extract it and open a terminal in the directory containing `main.py`.

### Linux (Parrot OS, Debian, Ubuntu and related distributions)

```bash
sudo apt update
sudo apt install python3 python3-venv python3-pip
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python main.py
```

If Qt reports missing system libraries, install the required packages for your distribution. See [Linux packaging documentation](packaging/linux/README.md) and the troubleshooting section below.

### Windows (PowerShell)

Install [Python 3.13 x64](https://www.python.org/downloads/windows/) with the Python launcher enabled.

```powershell
py -3.13 -m venv .venv
& .\.venv\Scripts\python.exe -m pip install --upgrade pip
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt
& .\.venv\Scripts\python.exe main.py
```

Calling the virtual environment's Python directly avoids requiring PowerShell activation or changing execution policy.

## Using Void.cbz

1. Launch the application and select **Add Manga**.
2. Choose one or more CBZ archives, or use **Library folders** to import a directory.
3. Double-click a manga card to open the reader.
4. Select your reading mode, reading direction, zoom and theme.
5. Use bookmarks, favorites and collections to organize your reading.
6. Open **Settings → Storage & backup** to back up your library database.

Automatic folder scanning is disabled by default. When enabled, registered folders are scanned at startup and approximately every five minutes. Scanning is additive and does not delete missing records.

### Selected reader shortcuts

| Shortcut | Action |
| --- | --- |
| `Ctrl+T` | Toggle reader light/dark theme |
| `Ctrl+G` | Open page thumbnails |
| `Ctrl+R` | Rotate pages clockwise |
| `Ctrl+Shift+R` | Reset brightness and rotation |
| `Ctrl++` / `Ctrl+=` | Zoom in |
| `Ctrl+-` | Zoom out |
| `Ctrl+0` | Reset zoom |
| `Ctrl+B` | Toggle bookmark |
| `Ctrl+Shift+B` | Show bookmarks |

Brightness and rotation adjustments are session-only and do not alter original manga artwork.

## Build distribution packages

The following commands generate local build artifacts. Prebuilt installers are not assumed to be available. Run builds as a normal user, not root.

### Linux: standalone bundle and DEB

On Parrot OS or a compatible Debian-based system:

```bash
sudo apt install python3-venv python3-pip binutils dpkg-dev desktop-file-utils shared-mime-info
bash packaging/linux/build.sh bundle
./dist-linux/void-cbz/void-cbz
bash packaging/linux/build.sh deb
sudo apt install ./release-linux/void-cbz_1.0.0_amd64.deb
void-cbz
```

Remove the installed package with `sudo apt remove void-cbz`. Keep the bundled executable and `_internal` directory together when using the standalone build.

### Linux: AppImage

Download the x86-64 `appimagetool` from its [official releases](https://github.com/AppImage/appimagetool/releases). Verify its origin and any published checksums. Adjust the path below to the downloaded file.

```bash
chmod +x ~/Downloads/appimagetool-x86_64.AppImage
APPIMAGETOOL="$HOME/Downloads/appimagetool-x86_64.AppImage" \
  bash packaging/linux/build.sh appimage
chmod +x release-linux/Void.cbz-1.0.0-x86_64.AppImage
./release-linux/Void.cbz-1.0.0-x86_64.AppImage
```

Use `all` instead of `appimage` to generate both Linux packages in one build. Linux bundles depend on compatible host libraries; building on a recent distribution does not guarantee compatibility with older distributions.

### Windows: native build

Install Python 3.13 x64 and [Inno Setup 6](https://jrsoftware.org/isdl.php) on a Windows build machine. From the project root:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File packaging/windows/build.ps1 -SkipInstaller
& ".\dist\Void.cbz\Void.cbz.exe"
powershell -NoProfile -ExecutionPolicy Bypass -File packaging/windows/build.ps1
```

The installer is configured for per-user installation, with optional desktop shortcut and CBZ Open With registration.

### Windows installer from Linux using Wine (experimental)

Native Linux PyInstaller cannot cross-compile Windows binaries. A possible workaround is to run Windows Python, Windows PyInstaller and Inno Setup inside a dedicated Wine prefix. This is not a guaranteed or verified build route.

On Parrot OS, install Wine and its required dependencies using your distribution's packages. Initialize a separate prefix:

```bash
export WINEPREFIX="$HOME/.wine-voidcbz"
export WINEARCH=win64
wineboot --init
winecfg
```

Install a Windows x64 Python 3.13 executable downloaded from python.org into `C:\Python313`, with pip enabled. Install Inno Setup 6 into the same prefix. Then, from the project root:

```bash
PY='C:\Python313\python.exe'
wine "$PY" -c "import sys,struct; assert sys.platform=='win32' and struct.calcsize('P')==8"
wine "$PY" -m pip install -r requirements-build.txt
wine "$PY" -m unittest discover -s tests -v
wine "$PY" -m PyInstaller --noconfirm --clean --onedir --windowed \
  --name Void.cbz --icon assets/tankobon.ico \
  --version-file packaging/windows/version.txt main.py
wine dist/Void.cbz/Void.cbz.exe
```

After testing the bundle, compile the installer:

```bash
ISCC="$(find "$WINEPREFIX/drive_c" -iname ISCC.exe -print -quit)"
test -n "$ISCC" && wine "$ISCC" \
  "$(winepath -w "$PWD/packaging/windows/Tankobon.iss")"
```

If Wine fails, use a native Windows build environment or a Windows CI runner. Always test the resulting installer on real Windows before distribution. The Wine commands above are manual instructions; a `build-wine.sh` script is not included in the inspected source archive.

### Expected release artifacts

| Platform | File |
| --- | --- |
| Windows | `release/Void.cbz_Setup_1.0.0_x64.exe` |
| Linux | `release-linux/Void.cbz-1.0.0-x86_64.AppImage` |
| Linux | `release-linux/void-cbz_1.0.0_amd64.deb` |

Linux build scripts generate SHA-256 checksum files. The Windows script displays the installer hash. To generate a Windows installer checksum from Linux:

```bash
cd release
sha256sum Void.cbz_Setup_1.0.0_x64.exe > Void.cbz_Setup_1.0.0_x64.exe.sha256
sha256sum -c Void.cbz_Setup_1.0.0_x64.exe.sha256
```

See the [Windows build notes](packaging/windows/README.md) and [Linux build notes](packaging/linux/README.md) for additional details.

## Testing

Run the test suite from the project root with dependencies installed:

```bash
python -m unittest discover -s tests -v
python -m compileall main.py tankobon tests
```

For headless Linux testing:

```bash
QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -v
```

The suite covers archive validation, image adjustments, duplicate fingerprints, cache behavior, library tools, version metadata and a GUI smoke test. The GUI test requires PySide6. Passing automated tests does not replace manual testing of reader functionality or packaged installers.

## Security and privacy

Void.cbz uses local storage and does not require an account for core functionality. Archive handling includes checks for unsafe paths, duplicate entries, encrypted entries, symbolic links, excessive compression ratios and oversized images.

Current archive limits include 10,000 entries, 64 MiB per entry, 8 GiB total declared uncompressed size and 40 million pixels per image. These safeguards reduce risk but do not constitute a security audit or guarantee safe handling of every malicious archive.

Library metadata, progress, bookmarks and custom covers are stored locally in SQLite. Preferences use QSettings. Open **Settings → About → Open application data folder** to locate application data. The legacy Tankobon storage identity remains in use.

Database backups do not include original CBZ archives or all QSettings preferences. Back up manga files separately. Diagnostic reports omit library paths, but application logs may contain local paths; review logs before sharing them publicly.

## Troubleshooting

| Problem | Suggested action |
| --- | --- |
| Missing Python module | Install `requirements.txt` using the intended virtual environment |
| Qt xcb plugin fails | Install missing Qt system libraries; inspect with `QT_DEBUG_PLUGINS=1 python main.py` |
| Manga file moved | Use the relink prompt and select the same edition |
| Archive rejected | Check archive integrity, supported formats and size limits |
| AppImage FUSE error | Try `--appimage-extract-and-run` if supported by its runtime |
| Windows installer compiler missing | Install Inno Setup and verify `ISCC.exe` is accessible |
| Older Linux glibc error | Build on an older compatible Linux baseline |

For bug reports, include the application version, operating system, reproduction steps, expected behavior, actual behavior and relevant sanitized logs. Do not upload copyrighted manga or private data.

## Roadmap

- [x] Core CBZ reader and persistent library
- [x] Advanced reader tools and themes
- [x] Background processing and archive safeguards
- [x] Integrated settings and diagnostics
- [x] Void.cbz rebranding
- [x] Windows and Linux packaging scripts
- [ ] Build and verify release installers on clean target systems
- [ ] Verify installation, upgrade and removal behavior
- [ ] Review dependency licenses and publish third-party notices
- [ ] Select and publish a project license
- [ ] Publish the official v1.0.0 release with checksums

## Contributing

Feedback, bug reports and proposed improvements are welcome. Once a repository is published and contribution licensing is established, contributors can fork it, create a focused feature branch, run the tests and submit a pull request describing the change and its verification. Keep changes modular, preserve existing user data and avoid bundling copyrighted manga.

## License

A project license has not yet been selected or included in the inspected source distribution. Source availability alone does not grant open-source reuse or redistribution rights. Before publishing Void.cbz as open-source software, the maintainer should add an appropriate `LICENSE` file and review the licensing obligations of PySide6/Qt and all bundled dependencies. Third-party components remain subject to their respective licenses.

Void.cbz is a reader application; it does not grant rights to any manga or comic content. Use archives you are authorized to access.

## Author

**Ragavan E** — Project creator and developer

Void.cbz was developed as a practical desktop software engineering project, combining Python programming, cross-platform GUI development, database management, secure archive handling, performance optimization and release engineering.

## Acknowledgements

Thanks to the Python, Qt for Python, Pillow, SQLite, PyInstaller, Inno Setup, AppImage and broader free and open-source software communities whose tools and documentation support this project.

---

**Void.cbz — Your manga. Your library. Your reading experience.**
