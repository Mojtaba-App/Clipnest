# ClipNest installers

Each operating system has its own folder. After changing the application, rebuild the outputs so the packages stay current.

| Folder | Output |
|---|---|
| [`linux-deb/`](linux-deb/README.md) | Ubuntu/Debian `.deb` package and a terms confirmation window |
| [`linux-appimage/`](linux-appimage/README.md) | Portable AppImage, with optional install into the applications menu |
| [`windows/`](windows/README.md) | Inno Setup installer with welcome, terms, folder, shortcut, and startup pages |

Build every output this machine can produce:

```bash
.venv/bin/python packaging/build.py all
```

Build one Linux target:

```bash
packaging/linux-deb/build.sh
packaging/linux-appimage/build.sh
```

The Windows installer is completed on Windows:

```powershell
packaging\windows\build.ps1
```

Shared files live in `common/`: freeze settings, terms of use, icons, and the Linux confirmation window.

Built binaries are written to each folder’s `dist/` directory. Git ignores those large files. Rebuild them after cloning.

## Install

Linux confirmation window:

```bash
.venv/bin/python packaging/common/installer.py deb packaging/linux-deb/dist/clipnest_0.1.0_arm64.deb
.venv/bin/python packaging/common/installer.py appimage packaging/linux-appimage/dist/ClipNest-0.1.0-aarch64.AppImage
```

The architecture in the file name follows the machine that built the package. This Raspberry Pi produces `arm64` and `aarch64` files.

The confirmation window shows the terms of use. Install stays disabled until the terms are accepted.

## Uninstall

Quit ClipNest from the tray first. Uninstalling the application keeps clipboard history unless you delete the data folder yourself.

| Install method | Guide | Main command |
|---|---|---|
| `.deb` | [`linux-deb/UNINSTALL.md`](linux-deb/UNINSTALL.md) | `sudo apt remove clipnest` |
| AppImage | [`linux-appimage/UNINSTALL.md`](linux-appimage/UNINSTALL.md) | `packaging/linux-appimage/uninstall.sh` |
| Windows | [`windows/UNINSTALL.md`](windows/UNINSTALL.md) | Settings → Apps → ClipNest → Uninstall |

Persian packaging notes: [README.fa.md](README.fa.md)
