"""
styles.py – Colour palette, QSS strings, and glow effect factory.
"""

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import QGraphicsDropShadowEffect

# ── Colour Palette ─────────────────────────────────────────────────────────── #

CYAN            = "#00FFFF"
ELECTRIC_BLUE   = "#0080FF"
DEEP_BLUE       = "#003080"
DARK_BG         = "#080818"
PANEL_BG        = "rgba(8, 8, 28, 210)"
BORDER_GLOW     = "#00BFFF"
TEXT_PRIMARY    = "#C8F0FF"
TEXT_SECONDARY  = "#6090B0"
TEXT_DIM        = "#304060"
SUCCESS_GREEN   = "#00FF88"
WARNING_AMBER   = "#FFB020"
DANGER_RED      = "#FF4444"
PRIORITY_COLORS = {
    1: "#304060",   # very low – dim blue
    2: "#0060A0",   # low
    3: "#00BFFF",   # medium – cyan
    4: "#FFB020",   # high – amber
    5: "#FF4444",   # critical – red
}

# ── Fonts ──────────────────────────────────────────────────────────────────── #

FONT_MONO  = "Consolas"
FONT_UI    = "Segoe UI"
FONT_TITLE = "Segoe UI Light"


def get_font(size: int = 10, bold: bool = False, mono: bool = False) -> QFont:
    f = QFont(FONT_MONO if mono else FONT_UI, size)
    f.setBold(bold)
    return f


# ── Glow effect factory ────────────────────────────────────────────────────── #

def make_glow(color: str = BORDER_GLOW, radius: float = 20, strength: float = 1.5) -> QGraphicsDropShadowEffect:
    effect = QGraphicsDropShadowEffect()
    effect.setBlurRadius(radius)
    effect.setColor(QColor(color))
    effect.setOffset(0, 0)
    return effect


# ── QSS Stylesheets ────────────────────────────────────────────────────────── #

PANEL_STYLE = f"""
QWidget#TaskPanel {{
    background: transparent;
    border: none;
}}

QLabel#greeting {{
    color: {CYAN};
    font-family: '{FONT_TITLE}';
    font-size: 15px;
}}

QLabel#datetime {{
    color: {TEXT_SECONDARY};
    font-family: '{FONT_MONO}';
    font-size: 11px;
}}

QLabel#section_title {{
    color: {BORDER_GLOW};
    font-family: '{FONT_UI}';
    font-size: 11px;
    font-weight: bold;
    letter-spacing: 1px;
    text-transform: uppercase;
}}

QPushButton#add_btn {{
    background: rgba(0, 191, 255, 30);
    color: {CYAN};
    border: 1px solid {BORDER_GLOW};
    border-radius: 6px;
    font-family: '{FONT_UI}';
    font-size: 11px;
    padding: 6px 14px;
}}
QPushButton#add_btn:hover {{
    background: rgba(0, 191, 255, 60);
    border-color: {CYAN};
}}
QPushButton#add_btn:pressed {{
    background: rgba(0, 191, 255, 90);
}}

QPushButton#dash_btn {{
    background: rgba(0, 128, 255, 25);
    color: {ELECTRIC_BLUE};
    border: 1px solid {ELECTRIC_BLUE};
    border-radius: 6px;
    font-family: '{FONT_UI}';
    font-size: 10px;
    padding: 5px 12px;
}}
QPushButton#dash_btn:hover {{
    background: rgba(0, 128, 255, 55);
}}

QScrollBar:vertical {{
    background: rgba(0,0,0,0);
    width: 6px;
    margin: 0;
}}
QScrollBar::handle:vertical {{
    background: rgba(0, 191, 255, 80);
    border-radius: 3px;
    min-height: 20px;
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0;
}}
"""

DASHBOARD_STYLE = f"""
QWidget#Dashboard {{
    background: transparent;
}}

QWidget#sidebar {{
    background: rgba(5, 5, 20, 220);
    border-right: 1px solid rgba(0, 191, 255, 60);
}}

QPushButton#nav_btn {{
    background: transparent;
    color: {TEXT_SECONDARY};
    border: none;
    border-left: 2px solid transparent;
    text-align: left;
    padding: 10px 20px;
    font-family: '{FONT_UI}';
    font-size: 11px;
}}
QPushButton#nav_btn:hover {{
    color: {CYAN};
    background: rgba(0, 191, 255, 15);
    border-left: 2px solid {BORDER_GLOW};
}}
QPushButton#nav_btn[active="true"] {{
    color: {CYAN};
    background: rgba(0, 191, 255, 25);
    border-left: 2px solid {CYAN};
}}

QWidget#content_area {{
    background: rgba(8, 8, 28, 180);
}}

QLabel#dash_title {{
    color: {CYAN};
    font-family: '{FONT_TITLE}';
    font-size: 18px;
    letter-spacing: 2px;
}}

QLabel#stat_value {{
    color: {ELECTRIC_BLUE};
    font-family: '{FONT_MONO}';
    font-size: 28px;
    font-weight: bold;
}}

QLabel#stat_label {{
    color: {TEXT_SECONDARY};
    font-family: '{FONT_UI}';
    font-size: 10px;
}}
"""

TASK_ROW_STYLE = f"""
QWidget#task_row {{
    background: rgba(0, 191, 255, 8);
    border: 1px solid rgba(0, 191, 255, 25);
    border-radius: 6px;
    margin: 1px 0;
}}
QWidget#task_row:hover {{
    background: rgba(0, 191, 255, 18);
    border-color: rgba(0, 191, 255, 55);
}}
QWidget#task_row_done {{
    background: rgba(0, 255, 136, 5);
    border: 1px solid rgba(0, 255, 136, 20);
    border-radius: 6px;
    margin: 1px 0;
}}
QLabel#task_name {{
    color: {TEXT_PRIMARY};
    font-family: '{FONT_UI}';
    font-size: 12px;
}}
QLabel#task_name_done {{
    color: {TEXT_DIM};
    font-family: '{FONT_UI}';
    font-size: 12px;
    text-decoration: line-through;
}}
QLabel#task_deadline {{
    color: {TEXT_SECONDARY};
    font-family: '{FONT_MONO}';
    font-size: 9px;
}}
QCheckBox {{
    color: {TEXT_SECONDARY};
    spacing: 0;
}}
QCheckBox::indicator {{
    width: 16px;
    height: 16px;
    border: 1px solid {BORDER_GLOW};
    border-radius: 8px;
    background: transparent;
}}
QCheckBox::indicator:checked {{
    background: {SUCCESS_GREEN};
    border-color: {SUCCESS_GREEN};
}}
"""

DIALOG_STYLE = f"""
QDialog, QWidget#AddTaskDialog {{
    background: rgba(8, 8, 28, 240);
    border: 1px solid {BORDER_GLOW};
    border-radius: 10px;
}}

QLabel {{
    color: {TEXT_SECONDARY};
    font-family: '{FONT_UI}';
    font-size: 11px;
}}

QLineEdit, QTextEdit, QDateTimeEdit, QComboBox, QSpinBox {{
    background: rgba(0, 20, 40, 180);
    color: {TEXT_PRIMARY};
    border: 1px solid rgba(0, 191, 255, 50);
    border-radius: 4px;
    padding: 4px 8px;
    font-family: '{FONT_MONO}';
    font-size: 11px;
    selection-background-color: rgba(0, 128, 255, 80);
}}

QLineEdit:focus, QTextEdit:focus, QDateTimeEdit:focus {{
    border-color: {CYAN};
}}

QComboBox::drop-down {{
    border: none;
}}

QDialogButtonBox QPushButton {{
    background: rgba(0, 128, 255, 40);
    color: {ELECTRIC_BLUE};
    border: 1px solid {ELECTRIC_BLUE};
    border-radius: 5px;
    padding: 5px 16px;
    font-family: '{FONT_UI}';
    font-size: 11px;
}}
QDialogButtonBox QPushButton:hover {{
    background: rgba(0, 128, 255, 80);
}}
"""

SETTINGS_STYLE = f"""
QWidget#SettingsWidget {{
    background: transparent;
}}

QLabel#settings_group_title {{
    color: {BORDER_GLOW};
    font-family: '{FONT_UI}';
    font-size: 10px;
    font-weight: bold;
    letter-spacing: 1px;
}}

QCheckBox {{
    color: {TEXT_PRIMARY};
    font-family: '{FONT_UI}';
    font-size: 11px;
    spacing: 8px;
}}
QCheckBox::indicator {{
    width: 18px;
    height: 18px;
    border: 1px solid {BORDER_GLOW};
    border-radius: 3px;
    background: transparent;
}}
QCheckBox::indicator:checked {{
    background: rgba(0, 191, 255, 180);
    border-color: {CYAN};
}}

QSlider::groove:horizontal {{
    height: 3px;
    background: rgba(0, 191, 255, 40);
    border-radius: 1px;
}}
QSlider::handle:horizontal {{
    background: {CYAN};
    border: none;
    width: 14px;
    height: 14px;
    margin: -5px 0;
    border-radius: 7px;
}}
QSlider::sub-page:horizontal {{
    background: {BORDER_GLOW};
    border-radius: 1px;
}}

QPushButton#save_btn {{
    background: rgba(0, 191, 255, 50);
    color: {CYAN};
    border: 1px solid {CYAN};
    border-radius: 6px;
    padding: 7px 20px;
    font-family: '{FONT_UI}';
    font-size: 11px;
    font-weight: bold;
}}
QPushButton#save_btn:hover {{
    background: rgba(0, 191, 255, 90);
}}
"""
