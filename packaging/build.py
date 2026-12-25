from __future__ import annotations

import argparse
import os
import shutil
import stat
import subprocess
import sys
import tarfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGING = ROOT / "packaging"
BUILD = PACKAGING / ".build"
sys.path.insert(0, str(PACKAGING / "common"))

from freeze import freeze  # noqa: E402
from icons import export_ico, export_pngs  # noqa: E402
from version import app_version  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build ClipNest installers")
    parser.add_argument("target", choices=["deb", "appimage", "windows", "all"])
    args = parser.parse_args(argv)
    targets = ["deb", "appimage", "windows"] if args.target == "all" else [args.target]
    version = app_version()
    icons = export_pngs(BUILD / "icons")
    export_ico(PACKAGING / "windows" / "assets" / "clipnest.ico")
    frozen = freeze()
    for target in targets:
        if target == "deb":
            build_deb(frozen, version, icons[256])
        elif target == "appimage":
            build_appimage(frozen, version, icons[256])
        else:
            prepare_windows(frozen, version)
    return 0


def build_deb(frozen: Path, version: str, icon: Path) -> Path:
    arch = _debian_arch()
    package_root = BUILD / "deb" / "pkg"
    if package_root.exists():
        shutil.rmtree(package_root)
    binary = package_root / "opt" / "clipnest"
    shutil.copytree(frozen, binary)
    (binary / "clipnest").chmod(0o755)
    bin_dir = package_root / "usr" / "bin"
    bin_dir.mkdir(parents=True)
    launcher = bin_dir / "clipnest"
    launcher.write_text("#!/bin/sh\nexec /opt/clipnest/clipnest \"$@\"\n", encoding="utf-8")
    launcher.chmod(0o755)
    _install_icons(package_root / "usr" / "share" / "icons" / "hicolor", icon)
    applications = package_root / "usr" / "share" / "applications"
    applications.mkdir(parents=True)
    (applications / "clipnest.desktop").write_text(_desktop("/usr/bin/clipnest", "clipnest"), encoding="utf-8")
    debian = package_root / "DEBIAN"
    debian.mkdir()
    (debian / "control").write_text(_control(version, arch), encoding="utf-8")
    (debian / "postinst").write_text(_postinst(), encoding="utf-8")
    (debian / "postrm").write_text(_postrm(), encoding="utf-8")
    for script in ("postinst", "postrm"):
        (debian / script).chmod(0o755)
    output_dir = PACKAGING / "linux-deb" / "dist"
    output_dir.mkdir(parents=True, exist_ok=True)
    output = output_dir / f"clipnest_{version}_{arch}.deb"
    if output.exists():
        output.unlink()
    subprocess.run(["dpkg-deb", "--root-owner-group", "--build", str(package_root), str(output)], check=True)
    return output


def build_appimage(frozen: Path, version: str, icon: Path) -> Path:
    arch = os.uname().machine
    app_arch = {"x86_64": "x86_64", "aarch64": "aarch64", "arm64": "aarch64"}.get(arch, arch)
    appdir = BUILD / "appimage" / "ClipNest.AppDir"
    if appdir.exists():
        shutil.rmtree(appdir)
    payload = appdir / "usr" / "lib" / "clipnest"
    shutil.copytree(frozen, payload)
    (payload / "clipnest").chmod(0o755)
    shutil.copy2(PACKAGING / "linux-appimage" / "AppRun", appdir / "AppRun")
    (appdir / "AppRun").chmod(0o755)
    (appdir / "clipnest.desktop").write_text(_desktop("clipnest", "clipnest"), encoding="utf-8")
    shutil.copy2(icon, appdir / "clipnest.png")
    output_dir = PACKAGING / "linux-appimage" / "dist"
    output_dir.mkdir(parents=True, exist_ok=True)
    output = output_dir / f"ClipNest-{version}-{app_arch}.AppImage"
    tool = _appimagetool(app_arch)
    env = os.environ.copy()
    env["ARCH"] = app_arch
    subprocess.run([str(tool), str(appdir), str(output)], check=True, env=env)
    output.chmod(output.stat().st_mode | stat.S_IEXEC)
    return output


def prepare_windows(frozen: Path, version: str) -> Path:
    if sys.platform != "win32":
        output = PACKAGING / "windows" / "dist"
        output.mkdir(parents=True, exist_ok=True)
        (output / "README.txt").write_text(
            "این پوشه روی لینوکس فقط منبع نصاب ویندوز را نگه می‌دارد.\n"
            "فایل اجرایی ویندوز باید روی خود ویندوز ساخته شود:\n"
            "  packaging\\windows\\build.ps1\n"
            "پنجرهٔ نصب شامل شرایط استفاده، تأیید، انتخاب پوشه، میانبر و شروع خودکار است.\n"
            f"نسخه: {version}\n",
            encoding="utf-8",
        )
        return output
    staging = BUILD / "windows"
    if staging.exists():
        shutil.rmtree(staging)
    shutil.copytree(frozen, staging / "app")
    generated = staging / "clipnest.iss"
    text = (PACKAGING / "windows" / "clipnest.iss").read_text(encoding="utf-8")
    text = text.replace('#define AppVersion "0.1.0"', f'#define AppVersion "{version}"')
    text = text.replace(
        '#define SourceDir "..\\.build\\frozen\\clipnest"',
        '#define SourceDir "app"',
    )
    generated.write_text(text, encoding="utf-8")
    shutil.copy2(PACKAGING / "common" / "terms_en.txt", staging / "terms_en.txt")
    shutil.copy2(PACKAGING / "windows" / "info-before.txt", staging / "info-before.txt")
    text = generated.read_text(encoding="utf-8")
    text = text.replace("LicenseFile=..\\common\\terms_en.txt", "LicenseFile=terms_en.txt")
    text = text.replace("InfoBeforeFile=info-before.txt", "InfoBeforeFile=info-before.txt")
    text = text.replace("SetupIconFile=assets\\clipnest.ico", "SetupIconFile=clipnest.ico")
    generated.write_text(text, encoding="utf-8")
    shutil.copy2(PACKAGING / "windows" / "assets" / "clipnest.ico", staging / "clipnest.ico")
    output = PACKAGING / "windows" / "dist"
    output.mkdir(parents=True, exist_ok=True)
    note = output / "README.txt"
    note.write_text(
        "Windows installer sources are ready.\n"
        "On Windows, open packaging\\windows and run build.ps1.\n"
        "Inno Setup command from packaging\\.build\\windows:\n"
        "  iscc clipnest.iss\n"
        f"Version: {version}\n",
        encoding="utf-8",
    )
    return output


def _desktop(command: str, icon: str) -> str:
    return "\n".join(
        [
            "[Desktop Entry]",
            "Version=1.0",
            "Type=Application",
            "Name=ClipNest",
            "Name[fa]=ClipNest",
            "Comment=Local clipboard history",
            "Comment[fa]=تاریخچهٔ کلیپ‌بورد",
            f"Exec={command}",
            f"Icon={icon}",
            "Terminal=false",
            "Categories=Utility;Qt;",
            "StartupNotify=false",
            "StartupWMClass=clipnest",
            "",
        ]
    )


def _control(version: str, arch: str) -> str:
    return "\n".join(
        [
            "Package: clipnest",
            f"Version: {version}",
            "Section: utils",
            "Priority: optional",
            f"Architecture: {arch}",
            "Maintainer: ClipNest <clipnest@localhost>",
            "Depends: libxcb-cursor0",
            "Description: Local clipboard history",
            " ClipNest keeps a searchable history of copied text, images, and files.",
            " Data stays on this computer.",
            "",
        ]
    )


def _postinst() -> str:
    return "\n".join(
        [
            "#!/bin/sh",
            "set -e",
            "if command -v update-desktop-database >/dev/null 2>&1; then",
            "  update-desktop-database /usr/share/applications || true",
            "fi",
            "if command -v gtk-update-icon-cache >/dev/null 2>&1; then",
            "  gtk-update-icon-cache -f -t /usr/share/icons/hicolor || true",
            "fi",
            "exit 0",
            "",
        ]
    )


def _postrm() -> str:
    return "\n".join(
        [
            "#!/bin/sh",
            "set -e",
            "if command -v update-desktop-database >/dev/null 2>&1; then",
            "  update-desktop-database /usr/share/applications || true",
            "fi",
            "exit 0",
            "",
        ]
    )


def _install_icons(root: Path, icon: Path) -> None:
    for size in (16, 24, 32, 48, 64, 128, 256):
        source = BUILD / "icons" / f"clipnest-{size}.png"
        destination = root / f"{size}x{size}" / "apps" / "clipnest.png"
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source if source.is_file() else icon, destination)


def _debian_arch() -> str:
    result = subprocess.run(["dpkg", "--print-architecture"], check=True, capture_output=True, text=True)
    return result.stdout.strip() or "arm64"


def _appimagetool(arch: str) -> Path:
    extracted = BUILD / f"appimagetool-{arch}" / "AppRun"
    if extracted.is_file():
        return extracted
    tool = BUILD / f"appimagetool-{arch}.AppImage"
    if not tool.is_file():
        url = (
            "https://github.com/AppImage/AppImageKit/releases/download/continuous/"
            f"appimagetool-{arch}.AppImage"
        )
        BUILD.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(url, tool)
        tool.chmod(0o755)
    extract_dir = BUILD / f"appimagetool-{arch}"
    extract_dir.mkdir(parents=True, exist_ok=True)
    subprocess.run([str(tool), "--appimage-extract"], check=True, cwd=extract_dir)
    squash = extract_dir / "squashfs-root"
    if squash.is_dir() and not extracted.exists():
        for child in squash.iterdir():
            destination = extract_dir / child.name
            if destination.exists():
                continue
            child.rename(destination)
    if not extracted.is_file():
        raise RuntimeError("Could not prepare appimagetool")
    extracted.chmod(0o755)
    return extracted


if __name__ == "__main__":
    raise SystemExit(main())
