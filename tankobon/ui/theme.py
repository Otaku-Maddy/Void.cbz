
LIGHT_THEME = """
QMainWindow, QDialog, QWidget {
    background-color: #F5F4F1;
    color: #242326;
    font-family: "Inter", "Segoe UI", "Noto Sans";
    font-size: 13px;
}

QFrame#sidebar {
    background-color: #EEEDE9;
    border-right: 1px solid #DEDDD8;
}

QFrame#topbar {
    background-color: #EEEDE9;
    border-bottom: 1px solid #DEDDD8;
}

QLabel#heading {
    font-size: 26px;
    font-weight: 700;
}

QLabel#sectionTitle {
    font-size: 16px;
    font-weight: 700;
}

QLabel#muted {
    color: #929096;
    font-size: 12px;
}

QLabel#sectionLabel {
    color: #85838A;
    font-size: 10px;
    font-weight: 600;
    padding: 8px;
}

QPushButton {
    background: transparent;
    border: none;
    border-radius: 7px;
    padding: 8px 10px;
    color: #55545A;
}

QPushButton:hover {
    background-color: #E5E3DF;
}

QPushButton:disabled {
    color: #AAAAAA;
}

QPushButton#navButton {
    text-align: left;
    padding: 9px 10px;
}

QPushButton#navButton:checked {
    background-color: #F2D8D4;
    color: #B6312B;
    font-weight: 600;
}

QPushButton#primaryButton {
    background-color: #E9433D;
    color: white;
    font-weight: 700;
    padding: 12px;
    border-radius: 10px;
}

QPushButton#primaryButton:hover {
    background-color: #D93631;
}

QPushButton#toolButton {
    background-color: #FFFFFF;
    border: 1px solid #E2E0DB;
    border-radius: 6px;
}

QLineEdit, QComboBox {
    background-color: #FFFFFF;
    border: 1px solid #E2E0DB;
    border-radius: 6px;
    padding: 8px 10px;
}

QLineEdit:focus {
    border: 1px solid #E9433D;
}

QFrame#statCard {
    background-color: #FFFFFF;
    border: 1px solid #E7E5E0;
    border-radius: 10px;
}

QLabel#statValue {
    background: transparent;
    font-size: 23px;
    font-weight: 700;
}

QLabel#statDescription {
    background: transparent;
    color: #929096;
    font-size: 12px;
}

QScrollArea {
    border: none;
    background: transparent;
}

QScrollBar:vertical {
    background: transparent;
    width: 8px;
}

QScrollBar::handle:vertical {
    background: #C9C7C2;
    border-radius: 4px;
    min-height: 25px;
}

QScrollBar:horizontal {
    background: transparent;
    height: 7px;
}

QScrollBar::handle:horizontal {
    background: #C9C7C2;
    border-radius: 3px;
    min-width: 25px;
}

QScrollBar::add-line,
QScrollBar::sub-line {
    width: 0px;
    height: 0px;
}

QSlider::groove:horizontal {
    background: #DDDAD5;
    height: 4px;
    border-radius: 2px;
}

QSlider::handle:horizontal {
    background: white;
    border: 1px solid #BBB9B4;
    width: 14px;
    margin: -5px 0;
    border-radius: 7px;
}

QSlider::sub-page:horizontal {
    background: #E9433D;
    border-radius: 2px;
}

QToolTip {
    background: #242326;
    color: white;
    border: none;
    padding: 6px;
}
"""

LIGHT_THEME += """
QFrame#settingsNav { background: #EEEDE9; border: 1px solid #DEDDD8; border-radius: 10px; }
QFrame#settingsCard { background: #FFFFFF; border: 1px solid #E2E0DB; border-radius: 10px; }
QFrame#settingsCard QLabel, QFrame#settingsCard QCheckBox { background: transparent; }
QSpinBox { background: #FFFFFF; border: 1px solid #E2E0DB; border-radius: 6px; padding: 8px; }
QMenu, QComboBox QAbstractItemView { background: #FFFFFF; color: #242326; border: 1px solid #E2E0DB; selection-background-color: #F2D8D4; selection-color: #B6312B; }
QMenu::item:selected { background: #F2D8D4; color: #B6312B; }
QCheckBox::indicator { width: 16px; height: 16px; border: 1px solid #C9C7C2; border-radius: 4px; background: #FFFFFF; }
QCheckBox::indicator:checked { background: #E9433D; border: 3px solid #FFFFFF; }
"""

LIGHT_THEME += """
QFrame#emptyState { background: #FFFFFF; border: 1px solid #E2E0DB; border-radius: 12px; }
QFrame#emptyState QLabel { background: transparent; }
QPushButton:pressed { background: #DEDDD8; }
QPushButton#toolButton:hover { background: #E5E3DF; border-color: #C9C7C2; }
QPushButton#toolButton:checked { background: #F2D8D4; color: #B6312B; }
QPushButton#primaryButton:pressed { background: #B6312B; color: white; }
QPushButton#primaryButton:disabled { background: #C9C7C2; color: #55545A; }
QPushButton:focus, QComboBox:focus, QSpinBox:focus { border: 1px solid #E9433D; }
QScrollBar::handle:vertical:hover, QScrollBar::handle:horizontal:hover { background: #929096; }
QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }
QProgressBar { border: none; border-radius: 4px; background: #DDDAD5; }
QProgressBar::chunk { background: #E9433D; border-radius: 4px; }
QStatusBar { background: #EEEDE9; color: #55545A; }
QStatusBar::item { border: none; }
QDialogButtonBox QPushButton { background: #FFFFFF; border: 1px solid #E2E0DB; min-width: 70px; }
QDialogButtonBox QPushButton:hover { background: #E5E3DF; }
QMenu::item { padding: 7px 22px; }
QMenu::separator { height: 1px; background: #DEDDD8; margin: 4px 8px; }
"""

DARK_THEME = LIGHT_THEME

for old, new in {
    "#F5F4F1": "#19191D",
    "#EEEDE9": "#202025",
    "#DEDDD8": "#34343B",
    "#242326": "#F0F0F2",
    "#55545A": "#C2C2C8",
    "#E5E3DF": "#303038",
    "#F2D8D4": "#492B2D",
    "#B6312B": "#FF7770",
    "#FFFFFF": "#27272D",
    "#E2E0DB": "#38383F",
    "#E7E5E0": "#38383F",
    "#DDDAD5": "#44444B",
    "#C9C7C2": "#55555D",
}.items():
    DARK_THEME = DARK_THEME.replace(old, new)
