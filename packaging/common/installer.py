from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QIcon
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

ROOT = Path(__file__).resolve().parents[2]
COMMON = Path(__file__).resolve().parent
APP_NAME = "ClipNest"


class InstallerWindow(QWidget):
    def __init__(self, package_kind: str, artifact: Path) -> None:
        super().__init__()
        self.package_kind = package_kind
        self.artifact = artifact
        self.setWindowTitle(APP_NAME)
        self.setMinimumSize(640, 520)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(14)

        title = QLabel(APP_NAME)
        title.setObjectName("title")
        title.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        title.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        layout.addWidget(title)

        heading = QLabel(self._heading())
        heading.setObjectName("heading")
        heading.setWordWrap(True)
        heading.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignAbsolute)
        layout.addWidget(heading)

        intro = QLabel(self._intro())
        intro.setWordWrap(True)
        intro.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignAbsolute | Qt.AlignmentFlag.AlignTop
        )
        layout.addWidget(intro)

        terms = QTextEdit()
        terms.setReadOnly(True)
        terms.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        terms.setPlainText((COMMON / "terms_fa.txt").read_text(encoding="utf-8"))
        layout.addWidget(terms, 1)

        self.accept_box = QCheckBox("شرایط استفاده را خواندم و می‌پذیرم.")
        self.accept_box.toggled.connect(self._sync_install_enabled)
        layout.addWidget(self.accept_box)

        buttons = QHBoxLayout()
        cancel = QPushButton("انصراف")
        cancel.clicked.connect(self.close)
        self.install_button = QPushButton("نصب ClipNest")
        self.install_button.setObjectName("primary")
        self.install_button.setEnabled(False)
        self.install_button.clicked.connect(self._install)
        buttons.addWidget(self.install_button)
        buttons.addStretch(1)
        buttons.addWidget(cancel)
        layout.addLayout(buttons)

        self.setStyleSheet(
            """
            QWidget { background: #101117; color: #ececf4; font-size: 13px; }
            QLabel#title { font-size: 22px; font-weight: 700; color: #f5f3ff; }
            QLabel#heading { font-size: 16px; font-weight: 700; }
            QTextEdit {
                background: #171922; border: 1px solid #2d3040; border-radius: 10px; padding: 10px;
            }
            QPushButton {
                background: #1b1d28; border: 1px solid #2d3040; border-radius: 9px; padding: 9px 14px;
            }
            QPushButton#primary { background: #7668db; border-color: #8b7cf0; color: white; font-weight: 700; }
            QPushButton#primary:disabled { background: #2a2c3a; color: #8b8ea0; }
            """
        )

    def _heading(self) -> str:
        if self.package_kind == "deb":
            return "نصب ClipNest روی لینوکس"
        if self.package_kind == "appimage":
            return "نصب نسخهٔ قابل‌حمل ClipNest"
        return "نصب ClipNest"

    def _intro(self) -> str:
        if self.package_kind == "deb":
            return (
                "این برنامه تاریخچهٔ کلیپ‌بورد را فقط روی همین دستگاه نگه می‌دارد. "
                "برای نصب در منوی برنامه‌ها، شرایط زیر را بخوانید و تأیید کنید."
            )
        return (
            "این نسخه بدون نیاز به پایتون اجرا می‌شود. پس از تأیید شرایط، "
            "ClipNest در برنامه‌های کاربر نصب می‌شود و آیکون آن در منو قرار می‌گیرد."
        )

    def _sync_install_enabled(self, checked: bool) -> None:
        self.install_button.setEnabled(checked)

    def _install(self) -> None:
        if not self.accept_box.isChecked():
            return
        try:
            if self.package_kind == "deb":
                self._install_deb()
            else:
                self._install_appimage()
        except Exception as error:
            QMessageBox.critical(self, APP_NAME, f"نصب انجام نشد.\n{error}")
            return
        QMessageBox.information(
            self,
            APP_NAME,
            "ClipNest نصب شد. می‌توانید آن را از منوی برنامه‌ها باز کنید.",
        )
        self.close()

    def _install_deb(self) -> None:
        if not self.artifact.is_file():
            raise FileNotFoundError(f"بسته پیدا نشد: {self.artifact}")
        command = ["pkexec", "apt", "install", "-y", str(self.artifact)]
        if shutil.which("pkexec") is None:
            command = ["sudo", "apt", "install", "-y", str(self.artifact)]
        result = subprocess.run(command, check=False)
        if result.returncode != 0:
            raise RuntimeError("نصب بستهٔ deb کامل نشد.")

    def _install_appimage(self) -> None:
        if not self.artifact.is_file():
            raise FileNotFoundError(f"فایل AppImage پیدا نشد: {self.artifact}")
        target_dir = Path.home() / ".local" / "bin"
        target_dir.mkdir(parents=True, exist_ok=True)
        target = target_dir / "ClipNest.AppImage"
        shutil.copy2(self.artifact, target)
        target.chmod(0o755)
        applications = Path.home() / ".local" / "share" / "applications"
        applications.mkdir(parents=True, exist_ok=True)
        icon_dir = Path.home() / ".local" / "share" / "icons" / "hicolor" / "256x256" / "apps"
        icon_dir.mkdir(parents=True, exist_ok=True)
        icon_src = COMMON.parent / ".build" / "icons" / "clipnest.png"
        icon_dest = icon_dir / "clipnest.png"
        if icon_src.is_file():
            shutil.copy2(icon_src, icon_dest)
        desktop = applications / "clipnest.desktop"
        desktop.write_text(
            "\n".join(
                [
                    "[Desktop Entry]",
                    "Version=1.0",
                    "Type=Application",
                    "Name=ClipNest",
                    "Comment=Local clipboard history",
                    f"Exec={target}",
                    f"Icon={icon_dest if icon_dest.is_file() else 'clipnest'}",
                    "Terminal=false",
                    "Categories=Utility;Qt;",
                    "StartupWMClass=clipnest",
                    "",
                ]
            ),
            encoding="utf-8",
        )


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) != 2 or args[0] not in {"deb", "appimage"}:
        print("Usage: installer.py deb|appimage <artifact>")
        return 2
    os.environ.setdefault("QT_ENABLE_HIGHDPI_SCALING", "1")
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    font_path = ROOT / "src" / "clipnest" / "assets" / "Vazirmatn-Variable.ttf"
    if font_path.is_file():
        from PySide6.QtGui import QFontDatabase

        font_id = QFontDatabase.addApplicationFont(str(font_path))
        families = QFontDatabase.applicationFontFamilies(font_id)
        if families:
            app.setFont(QFont(families[0], 10))
    icon_path = ROOT / "src" / "clipnest" / "assets" / "Clipboard.webp"
    app.setWindowIcon(QIcon(str(icon_path)))
    window = InstallerWindow(args[0], Path(args[1]).expanduser().resolve())
    window.setWindowIcon(QIcon(str(icon_path)))
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
