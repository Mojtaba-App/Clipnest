# ClipNest for Windows

This folder holds the Windows installer sources.

- `clipnest.iss` is the Inno Setup script: welcome, terms of use, folder choice, shortcut, optional start at sign-in, and launch at the end.
- `dist/ClipNest-Setup.exe` is produced after a successful build on Windows.
- On Linux, `packaging/build.py all` refreshes the installer sources and writes a note in `dist/README.txt`. The `.exe` itself is built on Windows.

The default install is per user. With standard user rights, files go under `%LOCALAPPDATA%\Programs\ClipNest`.

## Build on Windows

1. Install Python 3.10 or later.
2. Install [Inno Setup 6](https://jrsoftware.org/isinfo.php).
3. From the project root:

```powershell
python -m venv .venv
.venv\Scripts\activate
python -m pip install -e .
python -m pip install pyinstaller
packaging\windows\build.ps1
```

If Inno Setup is installed, the script writes `packaging\windows\dist\ClipNest-Setup.exe`. If `iscc` is missing, freeze still completes and the script prints the `iscc` command to run next.

## Install

Run `ClipNest-Setup.exe`. Read the welcome text and the terms of use, then choose the folder, optional desktop shortcut, and optional start at sign-in.

## Uninstall

The precise steps are in [UNINSTALL.md](UNINSTALL.md).

Usual path for a per-user install:

```powershell
& "$env:LOCALAPPDATA\Programs\ClipNest\unins000.exe"
```

Or use Settings → Apps → ClipNest → Uninstall.

Clipboard history stays in `%LOCALAPPDATA%\ClipNest` unless you delete that folder yourself.

Persian notes: [README.fa.md](README.fa.md)
