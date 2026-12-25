from __future__ import annotations

DARK_STYLESHEET = """
QMainWindow, QWidget {
    background: #101117;
    color: #ececf4;
    font-family: "Vazirmatn", "Noto Sans Arabic", "DejaVu Sans", sans-serif;
    font-size: 13px;
}
QLabel { background: transparent; border: none; }
QFrame#sidebar {
    background: #151720;
    border-left: 1px solid #252733;
}
QFrame#sidebar QLabel {
    background: transparent;
    border: none;
    text-align: right;
}
QLabel#brandLogo, QLabel#brandName, QLabel#brandTagline {
    background: transparent;
    border: none;
}
QFrame#sidebar QPushButton { text-align: right; }
QLabel#brandName { font-size: 20px; font-weight: 700; color: #f5f3ff; }
QLabel#muted, QLabel#brandTagline { color: #9295a6; }
QLabel#sectionLabel { color: #85899c; font-size: 11px; font-weight: 700; }
QLabel#pageTitle { font-size: 25px; font-weight: 700; color: #f5f3ff; }
QLabel#typeBadge {
    background: #25283a;
    color: #bcb4ff;
    border: 1px solid #37344e;
    border-radius: 8px;
    padding: 3px 8px;
    font-size: 10px;
    font-weight: 700;
}
QPushButton {
    background: #1b1d28;
    color: #e8e8f0;
    border: 1px solid #2d3040;
    border-radius: 9px;
    padding: 9px 13px;
}
QPushButton:hover { background: #242735; border-color: #44485c; }
QPushButton:pressed { background: #2b2d3e; }
QPushButton:disabled { color: #686b79; background: #191a22; }
QPushButton#navButton {
    text-align: right;
    background: transparent;
    border: 1px solid transparent;
    padding: 11px 12px;
    color: #bfc1cf;
}
QPushButton#navButton:hover { background: #1d202a; }
QPushButton#navButton:checked {
    background: #28253b;
    border-color: #40385f;
    color: #ded8ff;
}
QPushButton#themeButton, QPushButton#autostartButton { text-align: right; }
QPushButton#autostartButton:checked {
    background: #28253b;
    border-color: #40385f;
    color: #ded8ff;
}
QWidget#languageBar { background: transparent; border: none; }
QPushButton#flagButton {
    background: transparent;
    border: 1px solid transparent;
    border-radius: 5px;
    padding: 0px;
    min-width: 26px;
    max-width: 26px;
    min-height: 20px;
    max-height: 20px;
}
QPushButton#flagButton:hover { background: #1d202a; border-color: #3b3e50; }
QPushButton#flagButton:checked {
    background: #28253b;
    border-color: #7668db;
}
QPushButton#privacyButton {
    text-align: right;
    background: #1c2028;
    border-color: #303440;
}
QPushButton#privacyButton:checked {
    background: #2c2520;
    border-color: #594532;
    color: #ffd5a1;
}
QPushButton#filterButton {
    background: transparent;
    border-color: transparent;
    color: #a4a6b4;
    padding: 7px 12px;
}
QPushButton#filterButton:hover { background: #1b1d27; }
QPushButton#filterButton:checked {
    background: #28253b;
    border-color: #40385f;
    color: #ded8ff;
}
QPushButton#primaryButton {
    background: #7668db;
    border-color: #8b7cf0;
    color: white;
    font-weight: 700;
}
QPushButton#primaryButton:hover { background: #8879ee; }
QPushButton#iconButton {
    background: transparent;
    border-color: transparent;
    padding: 5px 8px;
    font-size: 16px;
}
QPushButton#iconButton:hover { background: #272a36; }
QPushButton#deleteButton {
    background: #e23d45;
    color: #ffffff;
    border: 1px solid #e23d45;
    border-radius: 9px;
    padding: 5px 8px;
    font-size: 16px;
    font-weight: 700;
}
QPushButton#deleteButton:hover { background: #c92f37; color: #ffffff; border-color: #c92f37; }
QPushButton#deleteButton:pressed { background: #a8242c; }
QPushButton#dangerButton {
    background: #e23d45;
    border-color: #e23d45;
    color: #ffffff;
    font-weight: 700;
}
QPushButton#dangerButton:hover { background: #c92f37; }
QLabel#pageTitle, QLabel#clipPreview, QLabel#statusText, QLabel#resultsTitle {
    qproperty-alignment: "AlignRight | AlignVCenter";
}
QLineEdit {
    background: #171922;
    border: 1px solid #2d3040;
    border-radius: 10px;
    padding: 12px 14px;
    color: #f0eff7;
    selection-background-color: #6459ad;
}
QLineEdit:focus { border-color: #7668db; }
QFrame#clipCard {
    background: #171922;
    border: 1px solid #292c39;
    border-radius: 13px;
}
QFrame#clipCard:hover { background: #1b1d28; border-color: #3b3e50; }
QFrame#clipCard[active="true"] { border-color: #7668db; background: #1d1b2a; }
QLabel#clipPreview { color: #d7d8e2; font-size: 13px; }
QLabel#emptyState {
    color: #9a9cac;
    background: #151720;
    border: 1px dashed #343746;
    border-radius: 14px;
    padding: 25px;
    font-size: 14px;
}
QFrame#statusChip {
    background: #1b1d28;
    border: 1px solid #2d3040;
    border-radius: 11px;
    padding: 2px;
}
QFrame#statusChip[kind="success"] {
    background: #1b2430;
    border-color: #345246;
}
QFrame#statusChip[kind="pin"] {
    background: #2a2418;
    border-color: #6a5430;
}
QFrame#statusChip[kind="unpin"] {
    background: #1d1f2a;
    border-color: #3a3d52;
}
QFrame#statusChip[kind="delete"] {
    background: #2a1c20;
    border-color: #6a3840;
}
QFrame#statusChip[kind="warning"] {
    background: #2a2418;
    border-color: #6a5430;
}
QLabel#statusText { color: #d7d8e2; font-size: 12px; padding: 4px 2px; }
QLabel#statusIcon { font-size: 14px; padding: 0 4px; }
QMenu {
    background: #171922;
    color: #ececf4;
    border: 1px solid #2d3040;
    padding: 6px;
}
QMenu::item {
    padding: 8px 28px 8px 12px;
    border-radius: 8px;
}
QMenu::item:selected { background: #28253b; }
QMenu::icon { padding-left: 8px; padding-right: 4px; }
QMenu::separator { height: 1px; background: #2d3040; margin: 6px 8px; }
QMessageBox, QDialog#appMessageDialog { background: #171922; }
QMessageBox QLabel, QDialog#appMessageDialog QLabel { color: #ececf4; background: transparent; }
QLabel#dialogAppName {
    color: #f5f3ff;
    font-size: 16px;
    font-weight: 700;
    background: transparent;
}
QLineEdit { qproperty-alignment: "AlignRight | AlignVCenter"; }
QScrollArea { background: transparent; border: none; }
QScrollBar:vertical {
    background: transparent;
    width: 9px;
    margin: 3px;
}
QScrollBar::handle:vertical { background: #383b4b; border-radius: 4px; min-height: 28px; }
QScrollBar::handle:vertical:hover { background: #50536a; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
"""

LIGHT_THEME_OVERRIDES = """
QMainWindow, QWidget { background: #f5f6fa; color: #242638; }
QLabel { background: transparent; border: none; }
QFrame#sidebar { background: #ffffff; border-left: 1px solid #e4e6ee; }
QFrame#sidebar QLabel, QLabel#brandLogo, QLabel#brandName, QLabel#brandTagline {
    background: transparent;
    border: none;
}
QLabel#brandName, QLabel#pageTitle { color: #242638; }
QLabel#muted, QLabel#brandTagline { color: #767b8d; }
QLabel#sectionLabel { color: #858a9b; }
QLabel#typeBadge { background: #f0edff; color: #5b4ab3; border-color: #ded9fb; }
QPushButton { background: #ffffff; color: #303346; border-color: #dfe2eb; }
QPushButton:hover { background: #f1f2f7; border-color: #c9cdd9; }
QPushButton:pressed { background: #e8eaf1; }
QPushButton:disabled { color: #999dac; background: #f1f2f5; }
QPushButton#navButton { color: #53596c; }
QPushButton#navButton:hover { background: #f1f2f7; }
QPushButton#navButton:checked { background: #f0edff; border-color: #ded9fb; color: #574a9d; }
QPushButton#themeButton, QPushButton#autostartButton { color: #53596c; }
QPushButton#themeButton:hover, QPushButton#autostartButton:hover { background: #f1f2f7; }
QPushButton#autostartButton:checked { background: #f0edff; border-color: #ded9fb; color: #574a9d; }
QPushButton#flagButton:hover { background: #f1f2f7; border-color: #c9cdd9; }
QPushButton#flagButton:checked { background: #f0edff; border-color: #7668db; }
QPushButton#privacyButton { background: #f4f5f8; border-color: #dfe2eb; }
QPushButton#privacyButton:checked { background: #fff4e8; border-color: #f0d8bc; color: #8c5a21; }
QPushButton#filterButton { color: #73788a; }
QPushButton#filterButton:hover { background: #f1f2f7; }
QPushButton#filterButton:checked { background: #f0edff; border-color: #ded9fb; color: #574a9d; }
QPushButton#primaryButton { background: #6f5bd3; border-color: #6f5bd3; color: #ffffff; }
QPushButton#primaryButton:hover { background: #5d4ac0; }
QPushButton#iconButton:hover { background: #eceef4; }
QPushButton#deleteButton {
    background: #e23d45;
    color: #ffffff;
    border-color: #e23d45;
}
QPushButton#deleteButton:hover { background: #c92f37; color: #ffffff; border-color: #c92f37; }
QPushButton#dangerButton { background: #e23d45; border-color: #e23d45; color: #ffffff; }
QPushButton#dangerButton:hover { background: #c92f37; }
QMessageBox, QDialog#appMessageDialog { background: #ffffff; }
QMessageBox QLabel, QDialog#appMessageDialog QLabel { color: #242638; background: transparent; }
QLabel#dialogAppName { color: #242638; }
QLineEdit { background: #ffffff; border-color: #dfe2eb; color: #242638; }
QLineEdit:focus { border-color: #7668db; }
QFrame#clipCard { background: #ffffff; border-color: #e2e4ec; }
QFrame#clipCard:hover { background: #fbfbfd; border-color: #c9cdd9; }
QFrame#clipCard[active="true"] { background: #f5f2ff; border-color: #7668db; }
QLabel#clipPreview { color: #3d4153; }
QLabel#emptyState { color: #707588; background: #ffffff; border-color: #d7dbe5; }
QFrame#statusChip { background: #ffffff; border-color: #e2e4ec; }
QFrame#statusChip[kind="success"] { background: #eef8f2; border-color: #c5e2d1; }
QFrame#statusChip[kind="pin"] { background: #fff7ea; border-color: #efd7ad; }
QFrame#statusChip[kind="unpin"] { background: #f4f5f8; border-color: #dfe2eb; }
QFrame#statusChip[kind="delete"] { background: #fdeff1; border-color: #efc5cb; }
QFrame#statusChip[kind="warning"] { background: #fff7ea; border-color: #efd7ad; }
QLabel#statusText { color: #3d4153; }
QMenu { background: #ffffff; color: #242638; border-color: #dfe2eb; }
QMenu::item:selected { background: #f0edff; }
QMenu::separator { background: #e4e6ee; }
QScrollBar::handle:vertical { background: #c9cdd8; }
QScrollBar::handle:vertical:hover { background: #a7adbc; }
"""

LTR_OVERRIDES = """
QFrame#sidebar {
    border-left: none;
    border-right: 1px solid #252733;
}
QFrame#sidebar QLabel { text-align: left; }
QFrame#sidebar QPushButton { text-align: left; }
QPushButton#navButton { text-align: left; }
QPushButton#themeButton, QPushButton#autostartButton { text-align: left; }
QPushButton#privacyButton { text-align: left; }
QLabel#pageTitle, QLabel#clipPreview, QLabel#statusText, QLabel#resultsTitle {
    qproperty-alignment: "AlignLeft | AlignVCenter";
}
QLineEdit { qproperty-alignment: "AlignLeft | AlignVCenter"; }
QMenu::item {
    padding: 8px 12px 8px 28px;
}
QMenu::icon { padding-left: 4px; padding-right: 8px; }
"""

LTR_LIGHT_OVERRIDES = """
QFrame#sidebar { border-right: 1px solid #e4e6ee; }
"""


def stylesheet_for(theme: str, language: str = "fa") -> str:
    css = DARK_STYLESHEET
    if theme == "light":
        css += LIGHT_THEME_OVERRIDES
    if language == "en":
        css += LTR_OVERRIDES
        if theme == "light":
            css += LTR_LIGHT_OVERRIDES
    return css
