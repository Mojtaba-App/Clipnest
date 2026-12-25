from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class PackagingLayoutTests(unittest.TestCase):
    def test_repository_docs_are_present(self) -> None:
        for relative in (
            "README.md",
            "README.fa.md",
            "packaging/README.md",
            "packaging/README.fa.md",
        ):
            with self.subTest(path=relative):
                self.assertTrue((ROOT / relative).is_file())
        self.assertTrue((ROOT / "src" / "clipnest" / "i18n.py").is_file())

    def test_each_platform_has_its_own_folder(self) -> None:
        for folder in ("linux-deb", "linux-appimage", "windows"):
            with self.subTest(folder=folder):
                self.assertTrue((ROOT / "packaging" / folder).is_dir())
                self.assertTrue((ROOT / "packaging" / folder / "README.md").is_file())
                self.assertTrue((ROOT / "packaging" / folder / "README.fa.md").is_file())

    def test_terms_are_present_for_installers(self) -> None:
        common = ROOT / "packaging" / "common"
        persian = (common / "terms_fa.txt").read_text(encoding="utf-8")
        english = (common / "terms_en.txt").read_text(encoding="utf-8")
        self.assertIn("شرایط استفاده", persian)
        self.assertIn("ClipNest Terms of Use", english)

    def test_windows_installer_requires_terms_confirmation(self) -> None:
        script = (ROOT / "packaging" / "windows" / "clipnest.iss").read_text(encoding="utf-8")
        self.assertIn("LicenseFile=", script)
        self.assertIn("InfoBeforeFile=", script)
        self.assertIn("DefaultDirName=", script)

    def test_each_package_has_an_uninstall_guide(self) -> None:
        guides = {
            "linux-deb": "sudo apt remove clipnest",
            "linux-appimage": "ClipNest.AppImage",
            "windows": "unins000.exe",
        }
        for folder, marker in guides.items():
            with self.subTest(folder=folder):
                text = (ROOT / "packaging" / folder / "UNINSTALL.md").read_text(encoding="utf-8")
                self.assertIn(marker, text)

    def test_version_matches_the_application(self) -> None:
        import sys

        sys.path.insert(0, str(ROOT / "packaging" / "common"))
        from version import app_version

        self.assertEqual(app_version(), "0.1.0")


if __name__ == "__main__":
    unittest.main()