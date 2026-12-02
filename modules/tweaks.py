"""
Kali Linux Control Center - XFCE Desktop Tweaks Module
Fine-tunes Desktop Icons, Window Compositor (shadows/vsync),
Panel auto-hide, and edge snapping for maximum performance.
"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QPushButton, QCheckBox, QSlider, QFrame, QScrollArea
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont

class TweaksTab(QWidget):
    def __init__(self, terminal_dock, parent=None):
        super().__init__(parent)
        self.terminal = terminal_dock
        self.init_ui()

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(16, 16, 16, 16)
        main_layout.setSpacing(16)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setSpacing(18)
        layout.setContentsMargins(0, 0, 0, 0)

        # 1. Header
        hdr_frame = QFrame()
        hdr_frame.setStyleSheet("""
            QFrame {
                background-color: #121822;
                border: 1px solid #273142;
                border-radius: 10px;
                padding: 14px;
            }
        """)
        hdr_layout = QVBoxLayout(hdr_frame)
        title = QLabel("⚙️ XFCE Desktop Performance & UI Tweaks")
        title.setFont(QFont("Cantarell, sans-serif", 16, QFont.Weight.Bold))
        title.setStyleSheet("color: #00ff88;")

        desc = QLabel("Configure desktop icons, window compositor acceleration, and panel behaviors.")
        desc.setStyleSheet("color: #8b949e; font-size: 12px;")
        hdr_layout.addWidget(title)
        hdr_layout.addWidget(desc)
        layout.addWidget(hdr_frame)

        # 2. Desktop & Icons Card
        desk_card = QFrame()
        desk_card.setStyleSheet("""
            QFrame {
                background-color: #161b24;
                border: 1px solid #273142;
                border-radius: 10px;
                padding: 16px;
            }
        """)
        d_layout = QVBoxLayout(desk_card)
        d_layout.setSpacing(12)

        d_title = QLabel("🖥️ Desktop Icons & Workspace")
        d_title.setFont(QFont("Cantarell, sans-serif", 13, QFont.Weight.Bold))
        d_title.setStyleSheet("color: #f0f6fc;")
        d_layout.addWidget(d_title)

        self.icons_check = QCheckBox("Show Desktop Icons (Files, Home, Trash)")
        self.icons_check.setChecked(True)
        self.icons_check.setStyleSheet("color: #f0f6fc; font-size: 13px;")
        self.icons_check.toggled.connect(self.toggle_desktop_icons)
        d_layout.addWidget(self.icons_check)

        layout.addWidget(desk_card)

        # 3. Compositor & Visual Effects Card
        comp_card = QFrame()
        comp_card.setStyleSheet("""
            QFrame {
                background-color: #161b24;
                border: 1px solid #273142;
                border-radius: 10px;
                padding: 16px;
            }
        """)
        c_layout = QVBoxLayout(comp_card)
        c_layout.setSpacing(12)

        c_title = QLabel("⚡ Window Compositor (Visual Effects & Acceleration)")
        c_title.setFont(QFont("Cantarell, sans-serif", 13, QFont.Weight.Bold))
        c_title.setStyleSheet("color: #f0f6fc;")
        c_layout.addWidget(c_title)

        c_desc = QLabel("Disabling compositor speeds up virtual machines, remote sessions, and lightweight setups.")
        c_desc.setStyleSheet("color: #8b949e; font-size: 11px;")
        c_layout.addWidget(c_desc)

        self.comp_check = QCheckBox("Enable XFWM4 Window Compositing")
        self.comp_check.setChecked(True)
        self.comp_check.toggled.connect(self.toggle_compositor)
        c_layout.addWidget(self.comp_check)

        self.shadow_check = QCheckBox("Show Window Drop Shadows")
        self.shadow_check.setChecked(True)
        self.shadow_check.toggled.connect(self.toggle_shadows)
        c_layout.addWidget(self.shadow_check)

        self.snap_check = QCheckBox("Snap Windows to Screen Edges & Other Windows")
        self.snap_check.setChecked(True)
        self.snap_check.toggled.connect(self.toggle_snapping)
        c_layout.addWidget(self.snap_check)

        layout.addWidget(comp_card)

        # 4. XFCE Panel Settings Card
        panel_card = QFrame()
        panel_card.setStyleSheet("""
            QFrame {
                background-color: #161b24;
                border: 1px solid #273142;
                border-radius: 10px;
                padding: 16px;
            }
        """)
        p_layout = QVBoxLayout(panel_card)
        p_layout.setSpacing(14)

        p_title = QLabel("📏 XFCE Taskbar & Panel Settings")
        p_title.setFont(QFont("Cantarell, sans-serif", 13, QFont.Weight.Bold))
        p_title.setStyleSheet("color: #f0f6fc;")
        p_layout.addWidget(p_title)

        self.autohide_check = QCheckBox("Intelligently Auto-Hide Top/Bottom Panel")
        self.autohide_check.toggled.connect(self.toggle_panel_autohide)
        p_layout.addWidget(self.autohide_check)

        # Panel size slider
        size_box = QHBoxLayout()
        size_lbl = QLabel("Panel Height / Thickness:")
        size_lbl.setStyleSheet("color: #8b949e;")
        size_box.addWidget(size_lbl)

        self.panel_slider = QSlider(Qt.Orientation.Horizontal)
        self.panel_slider.setRange(20, 64)
        self.panel_slider.setValue(28)
        self.panel_val_lbl = QLabel("28 px")
        self.panel_val_lbl.setStyleSheet("color: #00ff88; font-weight: bold; min-width: 45px;")
        
        self.panel_slider.valueChanged.connect(self.on_slider_changed)
        size_box.addWidget(self.panel_slider)
        size_box.addWidget(self.panel_val_lbl)
        p_layout.addLayout(size_box)

        apply_panel_btn = QPushButton("Apply Panel Size")
        apply_panel_btn.clicked.connect(self.apply_panel_size)
        p_layout.addWidget(apply_panel_btn)

        layout.addWidget(panel_card)
        layout.addStretch()

        scroll.setWidget(container)
        main_layout.addWidget(scroll)

    def toggle_desktop_icons(self, enabled: bool):
        val = 2 if enabled else 0
        cmd = f"xfconf-query -c xfce4-desktop -p /desktop-icons/style -s {val} -n -t int && echo '[+] Desktop icons {'enabled' if enabled else 'hidden'}'"
        self.terminal.run_command(cmd, elevated=False, reason="Toggle Desktop Icons")

    def toggle_compositor(self, enabled: bool):
        val = "true" if enabled else "false"
        cmd = f"xfconf-query -c xfwm4 -p /general/use_compositing -s {val} -n -t bool && echo '[+] Compositing set to {val}'"
        self.terminal.run_command(cmd, elevated=False, reason="Toggle Window Compositor")

    def toggle_shadows(self, enabled: bool):
        val = "true" if enabled else "false"
        cmd = (
            f"xfconf-query -c xfwm4 -p /general/show_frame_shadow -s {val} -n -t bool; "
            f"xfconf-query -c xfwm4 -p /general/show_popup_shadow -s {val} -n -t bool; "
            f"echo '[+] Drop shadows set to {val}'"
        )
        self.terminal.run_command(cmd, elevated=False, reason="Toggle Shadows")

    def toggle_snapping(self, enabled: bool):
        val = "true" if enabled else "false"
        cmd = f"xfconf-query -c xfwm4 -p /general/snap_to_border -s {val} -n -t bool && echo '[+] Edge snapping set to {val}'"
        self.terminal.run_command(cmd, elevated=False, reason="Toggle Window Snapping")

    def toggle_panel_autohide(self, enabled: bool):
        val = 1 if enabled else 0
        cmd = f"xfconf-query -c xfce4-panel -p /panels/panel-1/autohide-behavior -s {val} -n -t int && echo '[+] Panel autohide set to {val}'"
        self.terminal.run_command(cmd, elevated=False, reason="Toggle Panel Autohide")

    def on_slider_changed(self, val: int):
        self.panel_val_lbl.setText(f"{val} px")

    def apply_panel_size(self):
        val = self.panel_slider.value()
        cmd = f"xfconf-query -c xfce4-panel -p /panels/panel-1/size -s {val} -n -t int && echo '[+] Panel size set to {val}px'"
        self.terminal.run_command(cmd, elevated=False, reason="Adjust Panel Size")

