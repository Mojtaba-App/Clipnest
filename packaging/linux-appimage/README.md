# ClipNest for Linux (AppImage)

This folder holds the portable Linux build.

- `dist/ClipNest-<version>-<arch>.AppImage` is the runnable file.
- Optional install uses a terms window and places ClipNest in the user applications menu.

On this machine the current file is `dist/ClipNest-0.1.0-aarch64.AppImage`.

## Build

From the project root:

```bash
packaging/linux-appimage/build.sh
```

Or:

```bash
.venv/bin/python packaging/build.py appimage
```

## Run directly

```bash
chmod +x packaging/linux-appimage/dist/ClipNest-*.AppImage
packaging/linux-appimage/dist/ClipNest-*.AppImage
```

If the system has no FUSE support, run:

```bash
packaging/linux-appimage/dist/ClipNest-*.AppImage --appimage-extract-and-run
```

## Install into the applications menu

```bash
.venv/bin/python packaging/common/installer.py appimage packaging/linux-appimage/dist/ClipNest-*.AppImage
```

After you accept the terms, the installer copies the file to `~/.local/bin/ClipNest.AppImage` and adds a user desktop launcher.

## Uninstall

The precise steps are in [UNINSTALL.md](UNINSTALL.md).

```bash
packaging/linux-appimage/uninstall.sh
```

Clipboard history stays in `~/.local/share/ClipNest` unless you delete that folder yourself.

Persian notes: [README.fa.md](README.fa.md)
