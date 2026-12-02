"""
Kali Linux Control Center - Blueprint 3.0 & Windows 11 Fluent Design Engine
Windows 11 Fluent Dark palette, SettingsCard pattern, and responsive table engine.
"""

from PyQt6.QtWidgets import (
    QTableWidget, QHeaderView, QAbstractItemView, QFrame,
    QHBoxLayout, QVBoxLayout, QLabel, QWidget
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QCursor

KALI_COLORS = {
    "bg_dark": "#0B0B0D",
    "bg_panel": "#141418",
    "bg_card": "#141418",
    "bg_card_hover": "#1C1C22",
    "bg_input": "#0B0B0D",
    "border": "#26262E",
    "border_focus": "#DC2626",
    "accent_green": "#F97316",
    "accent_blue": "#F97316",
    "accent_red": "#DC2626",
    "accent_amber": "#F97316",
    "text_primary": "#F8FAFC",
    "text_secondary": "#A1A1AA",
    "text_muted": "#71717A",
    "terminal_bg": "#0B0B0D",
    "terminal_fg": "#F8FAFC",
    "table_alt_row": "#111115",
}

DRAGON_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="64" height="64">
  <circle cx="32" cy="32" r="30" fill="#0B0B0D" stroke="#DC2626" stroke-width="2.5"/>
  <path d="M18 44 C14 34, 18 22, 28 18 L24 10 L33 15 L40 9 L39 18 C48 21, 52 31, 47 41 C44 47, 37 51, 30 50 C25 49, 21 47, 18 44 Z" fill="#141418" stroke="#F97316" stroke-width="2"/>
  <path d="M27 28 L33 25 L38 29 L33 32 Z" fill="#DC2626"/>
  <circle cx="33" cy="28" r="1.8" fill="#F8FAFC"/>
  <path d="M24 39 C29 42, 36 41, 41 37" fill="none" stroke="#DC2626" stroke-width="2" stroke-linecap="round"/>
</svg>"""

MAIN_STYLE_SHEET = f"""
QMainWindow {{
    background-color: {KALI_COLORS["bg_dark"]};
    color: {KALI_COLORS["text_primary"]};
}}

QWidget {{
    background-color: transparent;
    color: {KALI_COLORS["text_primary"]};
    font-family: "Segoe UI", "Cantarell", "DejaVu Sans", sans-serif;
    font-size: 13px;
}}

/* Top Header & Breadcrumb Bar */
QFrame#HeaderFrame {{
    background-color: {KALI_COLORS["bg_panel"]};
    border-bottom: 1px solid {KALI_COLORS["border"]};
}}

QFrame#BreadcrumbBar {{
    background-color: transparent;
    border-bottom: 1px solid {KALI_COLORS["border"]};
    padding: 8px 16px;
}}

QLabel#BreadcrumbText {{
    font-size: 14px;
    font-weight: 600;
    color: {KALI_COLORS["text_secondary"]};
}}

QLabel#BreadcrumbCurrent {{
    font-size: 14px;
    font-weight: 700;
    color: {KALI_COLORS["text_primary"]};
}}

QLineEdit#SearchBar {{
    background-color: {KALI_COLORS["bg_input"]};
    border: 1px solid {KALI_COLORS["border"]};
    border-radius: 8px;
    padding: 8px 14px;
    color: {KALI_COLORS["text_primary"]};
    font-size: 13px;
}}

QLineEdit#SearchBar:focus {{
    border: 1px solid {KALI_COLORS["accent_blue"]};
    background-color: #1a1a1a;
}}

/* Left Navigation Rail (Fixed 260px - 280px) */
QFrame#SidebarFrame {{
    background-color: {KALI_COLORS["bg_panel"]};
    border-right: 1px solid {KALI_COLORS["border"]};
}}

QListWidget#SidebarList {{
    background-color: transparent;
    border: none;
    outline: none;
    padding: 8px 6px;
}}

QListWidget#SidebarList::item {{
    padding: 11px 16px;
    border-radius: 6px;
    color: {KALI_COLORS["text_secondary"]};
    font-size: 13px;
    font-weight: 500;
    margin-bottom: 3px;
}}

QListWidget#SidebarList::item:hover {{
    background-color: {KALI_COLORS["bg_card"]};
    color: {KALI_COLORS["text_primary"]};
}}

QListWidget#SidebarList::item:selected {{
    background-color: #273138;
    color: {KALI_COLORS["accent_green"]};
    border-left: 3px solid {KALI_COLORS["accent_green"]};
    font-weight: 600;
}}

/* Windows 11 Fluent Settings Card */
QFrame.SettingsCard {{
    background-color: {KALI_COLORS["bg_card"]};
    border: 1px solid {KALI_COLORS["border"]};
    border-radius: 8px;
    padding: 12px 18px;
}}

QFrame.SettingsCard:hover {{
    background-color: {KALI_COLORS["bg_card_hover"]};
    border: 1px solid #4a4a4a;
}}

QLabel.CardTitle {{
    font-size: 14px;
    font-weight: 600;
    color: {KALI_COLORS["text_primary"]};
}}

QLabel.CardSubtitle {{
    font-size: 12px;
    color: {KALI_COLORS["text_secondary"]};
}}

/* Hero Cards */
QFrame.HeroCard {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #1a2936, stop:1 #1c2229);
    border: 1px solid #285474;
    border-radius: 10px;
    padding: 16px 20px;
}}

/* Buttons */
QPushButton {{
    background-color: #333333;
    border: 1px solid {KALI_COLORS["border"]};
    border-radius: 6px;
    padding: 7px 16px;
    color: {KALI_COLORS["text_primary"]};
    font-weight: 600;
    font-size: 12px;
}}

QPushButton:hover {{
    background-color: #3f3f3f;
    border: 1px solid {KALI_COLORS["accent_blue"]};
}}

QPushButton:pressed {{
    background-color: #262626;
}}

QPushButton:disabled {{
    background-color: #202020;
    color: {KALI_COLORS["text_muted"]};
    border: 1px solid #2c2c2c;
}}

QPushButton.PrimaryBtn {{
    background-color: #0b3d20;
    border: 1px solid {KALI_COLORS["accent_green"]};
    color: {KALI_COLORS["accent_green"]};
}}

QPushButton.PrimaryBtn:hover {{
    background-color: #10592e;
    color: #ffffff;
}}

QPushButton.AccentBtn {{
    background-color: #123d57;
    border: 1px solid {KALI_COLORS["accent_blue"]};
    color: {KALI_COLORS["accent_blue"]};
}}

QPushButton.AccentBtn:hover {{
    background-color: #19587e;
    color: #ffffff;
}}

QPushButton.DangerBtn {{
    background-color: #40181b;
    border: 1px solid {KALI_COLORS["accent_red"]};
    color: {KALI_COLORS["accent_red"]};
}}

QPushButton.DangerBtn:hover {{
    background-color: #5e2227;
    color: #ffffff;
}}

/* Inputs & Combos */
QLineEdit, QComboBox, QSpinBox {{
    background-color: {KALI_COLORS["bg_input"]};
    border: 1px solid {KALI_COLORS["border"]};
    border-radius: 6px;
    padding: 7px 12px;
    color: {KALI_COLORS["text_primary"]};
    min-height: 20px;
}}

QLineEdit:focus, QComboBox:focus, QSpinBox:focus {{
    border: 1px solid {KALI_COLORS["accent_blue"]};
}}

QComboBox::drop-down {{
    border: none;
    padding-right: 8px;
}}

QComboBox QAbstractItemView {{
    background-color: #242424;
    border: 1px solid {KALI_COLORS["border"]};
    selection-background-color: {KALI_COLORS["bg_card"]};
    selection-color: {KALI_COLORS["accent_green"]};
    padding: 4px;
}}

/* CheckBoxes */
QCheckBox {{
    color: {KALI_COLORS["text_primary"]};
    font-size: 13px;
    spacing: 8px;
}}

QCheckBox::indicator {{
    width: 18px;
    height: 18px;
    border: 1px solid {KALI_COLORS["border"]};
    border-radius: 4px;
    background-color: {KALI_COLORS["bg_input"]};
}}

QCheckBox::indicator:checked {{
    background-color: {KALI_COLORS["accent_green"]};
    border: 1px solid {KALI_COLORS["accent_green"]};
}}

/* ScrollBars */
QScrollBar:vertical {{
    background: transparent;
    width: 8px;
    margin: 0px;
}}

QScrollBar::handle:vertical {{
    background: #3c3c3c;
    min-height: 24px;
    border-radius: 4px;
}}

QScrollBar::handle:vertical:hover {{
    background: #505050;
}}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0px;
}}

/* Terminal Dock Frame */
QFrame#TerminalDock {{
    background-color: {KALI_COLORS["terminal_bg"]};
    border-top: 2px solid {KALI_COLORS["border"]};
}}

QTextEdit#TerminalOutput {{
    background-color: {KALI_COLORS["terminal_bg"]};
    color: {KALI_COLORS["terminal_fg"]};
    font-family: "Hack", "Fira Code", "DejaVu Sans Mono", monospace;
    font-size: 12px;
    border: none;
    selection-background-color: #1f8eed;
    selection-color: #ffffff;
}}
"""

class SettingsCard(QFrame):
    """
    Windows 11 Fluent Settings Card:
    - Left icon + Title & Subtitle
    - Far right interactive control (Switch, Button, Combobox, or Arrow)
    - Border-radius 8px, #2B2B2B background, hover #323232
    """
    def __init__(self, icon: str, title: str, subtitle: str = "", control_widget: QWidget = None, parent=None):
        super().__init__(parent)
        self.setProperty("class", "SettingsCard")
        self.init_ui(icon, title, subtitle, control_widget)

    def init_ui(self, icon: str, title: str, subtitle: str, control_widget: QWidget):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 12, 16, 12)
        layout.setSpacing(14)

        # Left Icon
        if icon:
            icon_lbl = QLabel(icon)
            icon_lbl.setStyleSheet("font-size: 20px;")
            icon_lbl.setFixedWidth(28)
            layout.addWidget(icon_lbl)

        # Title & Subtitle Stack
        text_box = QVBoxLayout()
        text_box.setSpacing(2)

        title_lbl = QLabel(title)
        title_lbl.setProperty("class", "CardTitle")
        text_box.addWidget(title_lbl)

        if subtitle:
            sub_lbl = QLabel(subtitle)
            sub_lbl.setProperty("class", "CardSubtitle")
            text_box.addWidget(sub_lbl)

        layout.addLayout(text_box, 1)

        # Right Control Widget
        if control_widget:
            layout.addWidget(control_widget, 0, Qt.AlignmentFlag.AlignRight)


class BreadcrumbBar(QFrame):
    """
    Windows 11 Sticky Breadcrumb Bar: Category > Sub-page
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("BreadcrumbBar")
        self.setFixedHeight(44)
        
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 4, 16, 4)
        layout.setSpacing(8)

        self.category_lbl = QLabel("Home")
        self.category_lbl.setObjectName("BreadcrumbText")
        
        self.sep_lbl = QLabel("›")
        self.sep_lbl.setStyleSheet("color: #707070; font-size: 16px; font-weight: bold;")

        self.current_lbl = QLabel("Dashboard")
        self.current_lbl.setObjectName("BreadcrumbCurrent")

        layout.addWidget(self.category_lbl)
        layout.addWidget(self.sep_lbl)
        layout.addWidget(self.current_lbl)
        layout.addStretch()

    def set_path(self, category: str, page: str = ""):
        self.category_lbl.setText(category)
        if page:
            self.sep_lbl.show()
            self.current_lbl.setText(page)
            self.current_lbl.show()
        else:
            self.sep_lbl.hide()
            self.current_lbl.hide()


def configure_responsive_table(table: QTableWidget):
    """
    Master Blueprint 3.0 Table Overflow & Clipping Engine:
    - Sets horizontalScrollBarPolicy to ScrollBarAlwaysOff
    - WordWrap False & TextElideMode ElideRight
    - Column 0: ResizeToContents
    - Column 1: Stretch
    - Column 2: ResizeToContents
    - Column 3: Fixed with width 290
    """
    table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    table.verticalHeader().setVisible(False)
    table.setShowGrid(False)
    table.setWordWrap(False)
    table.setTextElideMode(Qt.TextElideMode.ElideRight)

    header = table.horizontalHeader()
    header.setStretchLastSection(False)
    
    col_count = table.columnCount()
    if col_count >= 4:
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)
        table.setColumnWidth(3, 290)
    elif col_count == 3:
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        table.setColumnWidth(2, 220)
    elif col_count > 0:
        header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)


class StyledTableWidget(QTableWidget):
    """
    Reusable StyledTableWidget with Blueprint 3.0 responsive policy:
    - Auto row-height & stretch columns
    - Zero clipping or horizontal scrollbar overflow
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setAlternatingRowColors(True)
        self.verticalHeader().setVisible(False)
        self.setShowGrid(False)
        self.verticalHeader().setDefaultSectionSize(44)

        self.setStyleSheet(f"""
            QTableWidget {{
                background-color: {KALI_COLORS["bg_card"]};
                alternate-background-color: {KALI_COLORS["table_alt_row"]};
                border: 1px solid {KALI_COLORS["border"]};
                border-radius: 8px;
                color: {KALI_COLORS["text_primary"]};
                gridline-color: transparent;
                outline: none;
            }}
            QHeaderView::section {{
                background-color: #242424;
                color: {KALI_COLORS["text_secondary"]};
                padding: 10px 14px;
                border: none;
                border-bottom: 2px solid {KALI_COLORS["border"]};
                font-weight: 600;
                font-size: 12px;
                text-transform: uppercase;
                letter-spacing: 0.5px;
            }}
            QTableWidget::item {{
                padding: 8px 12px;
                border-bottom: 1px solid #2e2e2e;
            }}
            QTableWidget::item:selected {{
                background-color: #2a3a46;
                color: {KALI_COLORS["accent_green"]};
            }}
        """)

    def configure_columns(self, headers: list[str], stretch_cols: list[int] = None, content_cols: list[int] = None, fixed_actions_col: int = None, actions_width: int = 290):
        self.setColumnCount(len(headers))
        self.setHorizontalHeaderLabels(headers)
        
        header = self.horizontalHeader()
        header.setHighlightSections(False)

        configure_responsive_table(self)

        if fixed_actions_col is not None and fixed_actions_col < len(headers):
            header.setSectionResizeMode(fixed_actions_col, QHeaderView.ResizeMode.Fixed)
            self.setColumnWidth(fixed_actions_col, actions_width)
