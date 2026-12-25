# -*- mode: python ; coding: utf-8 -*-

from pathlib import Path

ROOT = Path(SPECPATH).resolve().parents[1]
SRC = ROOT / "src"
ASSETS = SRC / "clipnest" / "assets"

datas = [
    (str(ASSETS / "Clipboard.webp"), "clipnest/assets"),
    (str(ASSETS / "Vazirmatn-Variable.ttf"), "clipnest/assets"),
    (str(ASSETS / "OFL.txt"), "clipnest/assets"),
    (str(ASSETS / "clipnest.desktop"), "clipnest/assets"),
]

a = Analysis(
    [str(SRC / "clipnest" / "__main__.py")],
    pathex=[str(SRC)],
    binaries=[],
    datas=datas,
    hiddenimports=[
        "PySide6.QtCore",
        "PySide6.QtGui",
        "PySide6.QtWidgets",
        "PySide6.QtNetwork",
        "PySide6.QtDBus",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets", "PySide6.QtQml"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="clipnest",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name="clipnest",
)
