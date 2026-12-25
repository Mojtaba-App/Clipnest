# ClipNest for Linux (.deb)

This folder holds the Ubuntu and Debian install package.

- `dist/clipnest_<version>_<arch>.deb` is the install package.
- `../common/installer.py` opens a window with the terms of use. Install continues only after you accept them.

On this machine the current file is `dist/clipnest_0.1.0_arm64.deb`.

The package depends on `libxcb-cursor0`.

## Build

From the project root:

```bash
packaging/linux-deb/build.sh
```

Or:

```bash
.venv/bin/python packaging/build.py deb
```

## Install

With the confirmation window:

```bash
.venv/bin/python packaging/common/installer.py deb packaging/linux-deb/dist/clipnest_*.deb
```

Or with the package manager:

```bash
sudo apt install ./packaging/linux-deb/dist/clipnest_*.deb
```

After install, open ClipNest from the applications menu.

## Uninstall

The precise steps are in [UNINSTALL.md](UNINSTALL.md).

```bash
sudo apt remove clipnest
```

Clipboard history stays in `~/.local/share/ClipNest` unless you delete that folder yourself.

Persian notes: [README.fa.md](README.fa.md)
