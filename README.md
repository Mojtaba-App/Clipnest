# ClipNest

ClipNest is a local-first desktop clipboard manager. It keeps a searchable history of copied text, images, and file paths on this computer. No account or network connection is required.

The interface is bilingual: Persian is right-to-left and English is left-to-right. Flag buttons at the top of the sidebar switch the language. The app uses the Vazirmatn font and supports dark and light themes.

Current version: **0.1.0**

Persian documentation: [README.fa.md](README.fa.md)

## Features

- Records text, images, and local file paths while ClipNest is running.
- Stores history in a local SQLite database.
- Search, filter, pin, restore, and delete clips.
- Keeps up to 500 unpinned items and 128 MiB of unpinned history. Pinned items stay until you delete them.
- Saves compact image thumbnails so the history list stays responsive.
- Private Mode pauses capture and leaves existing history in place.
- Restoring a clip does not record that restore as a new item.
- Allows one running instance. Opening ClipNest again brings the existing window forward.
- Registers `Ctrl+Shift+V` as a global shortcut when the desktop allows it.
- Can start automatically when you sign in.
- Remembers the selected theme and language.
- Switches between Persian and English with the Iran and England flags in the sidebar.
- Adds a desktop launcher with the ClipNest icon.
- Shows a tray menu when the desktop provides a tray.
- Asks for confirmation before deleting a clip.

## Keyboard shortcuts

| Shortcut | Action |
|---|---|
| `Ctrl+F` | Focus search |
| `Ctrl+Shift+P` | Toggle Private Mode |
| `Delete` | Delete the selected clip, after confirmation |
| `Escape` | Clear search or close the current overlay |
| `Ctrl+Shift+V` | Show the ClipNest window, when the desktop allows a global shortcut |

## Requirements

- Python 3.10 or later, to run from source
- PySide6 6.6 or later, below 7
- On Ubuntu and Debian, the `.deb` package depends on `libxcb-cursor0`

## Run from source

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
python -m pip install -e .
clipnest
```

On this Linux desktop the project folder is `ClipNest`. After activating the virtual environment:

```bash
cd ClipNest
source .venv/bin/activate
clipnest
```

Closing the window leaves ClipNest in the tray. Use **Quit** in the tray menu to exit fully.

## Tests

Storage tests can run without the GUI dependency:

```bash
PYTHONPATH=src python -m unittest discover -s tests -p "test_storage.py" -v
```

The full suite, including offscreen UI tests, needs PySide6:

```bash
QT_QPA_PLATFORM=offscreen PYTHONPATH=src python -m unittest discover -s tests -v
```

## Installers

Packaging sources live in separate folders:

| Folder | Output |
|---|---|
| [`packaging/linux-deb`](packaging/linux-deb/README.md) | Ubuntu/Debian `.deb` package and a terms confirmation window |
| [`packaging/linux-appimage`](packaging/linux-appimage/README.md) | Portable AppImage, with optional install into the user applications menu |
| [`packaging/windows`](packaging/windows/README.md) | Inno Setup installer with welcome, terms, folder, shortcut, and startup pages |

Build every output that this machine can produce:

```bash
.venv/bin/python packaging/build.py all
```

On Linux this rebuilds the `.deb` and AppImage, and refreshes the Windows installer sources. The Windows `.exe` is built on Windows:

```powershell
packaging\windows\build.ps1
```

Built packages stay in each folder’s `dist/` directory. Those large binaries are ignored by Git; rebuild them after cloning.

Install details are in [packaging/README.md](packaging/README.md).

## Uninstall

Quit ClipNest from the tray first. Uninstalling the application keeps clipboard history unless you delete the data folder yourself.

| Install method | Guide | Main command |
|---|---|---|
| `.deb` | [packaging/linux-deb/UNINSTALL.md](packaging/linux-deb/UNINSTALL.md) | `sudo apt remove clipnest` |
| AppImage | [packaging/linux-appimage/UNINSTALL.md](packaging/linux-appimage/UNINSTALL.md) | `packaging/linux-appimage/uninstall.sh` |
| Windows | [packaging/windows/UNINSTALL.md](packaging/windows/UNINSTALL.md) | Settings → Apps → ClipNest → Uninstall |

## Data and privacy

History is stored in the user data directory:

- Linux: `$XDG_DATA_HOME/ClipNest`, or `~/.local/share/ClipNest`
- Windows: `%LOCALAPPDATA%\ClipNest`
- macOS: `~/Library/Application Support/ClipNest`

The database file is `history.sqlite3`. Errors are written to a small rotating `clipnest.log` beside it.

Clipboard contents can include private information. Private Mode pauses recording. File clips store paths only; ClipNest does not open or copy file contents. On Linux and macOS, the data directory is limited to the current user. The database is not encrypted, so use the operating system account’s disk protection if you need extra security. Pinning many large images can increase disk use, because pinned items are kept outside the automatic storage limits.

## Project layout

```text
src/clipnest/          Application source and assets
tests/                 Unit tests
packaging/             Installer sources for Linux and Windows
packaging/common/      Shared freeze, terms, icons, and installer window
pyproject.toml         Package metadata and dependencies
```

## What Git should contain

Commit the source, tests, packaging scripts, and documentation. Leave these out of Git:

- `.venv/`
- `packaging/.build/`
- built `.deb`, `.AppImage`, and `.exe` files
- generated `packaging/windows/assets/clipnest.ico`

## Font license

Vazirmatn is bundled under the SIL Open Font License 1.1. The license text is in `src/clipnest/assets/OFL.txt`.

## Project license

A project license file has not been added yet. Add one before publishing the repository if you want others to reuse the code under clear terms.
