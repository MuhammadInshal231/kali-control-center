"""
Kali Linux Control Center - Display & Persistent 144Hz Refresh Rate Module (Phase 5)
Windows 11 Display style: Multi-monitor topology, dual-layer persistent 144Hz engine
(xrandr + xfconf-query + ~/.xprofile), Night Light blue filter, and DPMS sleep timers.
"""

import subprocess
import os
import re
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QPushButton, QComboBox, QSlider, QFrame, QScrollArea, QMessageBox
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from theme import SettingsCard

class DisplayTab(QWidget):
    def __init__(self, terminal_dock, parent=None):
        super().__init__(parent)
        self.terminal = terminal_dock
        self.connected_monitors = []
        self.init_ui()
        self.refresh_monitors()

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(18, 18, 18, 18)
        main_layout.setSpacing(16)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setSpacing(14)
        layout.setContentsMargins(0, 0, 0, 0)

        # 1. Display Hero Card
        hero_card = QFrame()
        hero_card.setProperty("class", "HeroCard")
        hero_layout = QHBoxLayout(hero_card)
        hero_layout.setContentsMargins(20, 16, 20, 16)

        disp_icon = QLabel("🖥️")
        disp_icon.setStyleSheet("font-size: 34px;")
        hero_layout.addWidget(disp_icon)

        disp_text_box = QVBoxLayout()
        disp_text_box.setSpacing(2)

        self.hero_disp_title = QLabel("Primary Display & Resolution")
        self.hero_disp_title.setFont(QFont("Segoe UI, Cantarell, sans-serif", 16, QFont.Weight.Bold))
        self.hero_disp_title.setStyleSheet("color: #FFFFFF;")

        self.hero_disp_sub = QLabel("1920x1080 @ 144.00 Hz | High Refresh Rate Ready")
        self.hero_disp_sub.setFont(QFont("Segoe UI, Cantarell, sans-serif", 12))
        self.hero_disp_sub.setStyleSheet("color: #A0A0A0;")

        disp_text_box.addWidget(self.hero_disp_title)
        disp_text_box.addWidget(self.hero_disp_sub)
        hero_layout.addLayout(disp_text_box)
        hero_layout.addStretch()

        layout.addWidget(hero_card)

        # 2. Display Selection Card
        self.monitor_combo = QComboBox()
        self.monitor_combo.setMinimumWidth(180)
        self.monitor_combo.currentIndexChanged.connect(self.on_monitor_changed)

        mon_select_card = SettingsCard(
            icon="📺",
            title="Select display",
            subtitle="Choose connected monitor or external screen to configure",
            control_widget=self.monitor_combo
        )
        layout.addWidget(mon_select_card)

        # 3. Resolution Card
        self.res_combo = QComboBox()
        self.res_combo.setMinimumWidth(180)
        self.res_combo.addItems(["1920x1080", "2560x1440", "3840x2160", "1680x1050", "1600x900", "1366x768", "1280x720"])

        res_card = SettingsCard(
            icon="📐",
            title="Display resolution",
            subtitle="Adjust the pixel resolution for clarity and workspace area",
            control_widget=self.res_combo
        )
        layout.addWidget(res_card)

        # 4. Persistent Refresh Rate Card (144Hz Engine)
        self.rate_combo = QComboBox()
        self.rate_combo.setMinimumWidth(180)
        self.rate_combo.addItems(["144.00 Hz", "120.00 Hz", "165.00 Hz", "240.00 Hz", "60.00 Hz", "75.00 Hz"])

        rate_card = SettingsCard(
            icon="⚡",
            title="Refresh rate (Persistent)",
            subtitle="Lock ultra-smooth 144Hz across reboots, compositor resets, and logins",
            control_widget=self.rate_combo
        )
        layout.addWidget(rate_card)

        # Action Buttons Row
        btn_card = QFrame()
        btn_card.setProperty("class", "SettingsCard")
        b_layout = QHBoxLayout(btn_card)
        b_layout.setContentsMargins(14, 10, 14, 10)

        apply_res_btn = QPushButton("Apply & Lock Mode")
        apply_res_btn.setProperty("class", "PrimaryBtn")
        apply_res_btn.clicked.connect(self.apply_persistent_display)
        b_layout.addWidget(apply_res_btn)

        set_primary_btn = QPushButton("⭐ Set as Primary Monitor")
        set_primary_btn.clicked.connect(self.set_primary_monitor)
        b_layout.addWidget(set_primary_btn)

        ref_btn = QPushButton("🔄 Refresh Displays")
        ref_btn.clicked.connect(self.refresh_monitors)
        b_layout.addWidget(ref_btn)
        b_layout.addStretch()

        layout.addWidget(btn_card)

        # 5. Multi-Monitor Topology Card
        orient_box = QWidget()
        o_layout = QHBoxLayout(orient_box)
        o_layout.setContentsMargins(0, 0, 0, 0)
        o_layout.setSpacing(8)

        ext_r_btn = QPushButton("➡️ Extend Right")
        ext_r_btn.clicked.connect(lambda: self.apply_layout_preset("right-of"))
        o_layout.addWidget(ext_r_btn)

        ext_l_btn = QPushButton("⬅️ Extend Left")
        ext_l_btn.clicked.connect(lambda: self.apply_layout_preset("left-of"))
        o_layout.addWidget(ext_l_btn)

        mirror_btn = QPushButton("🪞 Mirror")
        mirror_btn.clicked.connect(lambda: self.apply_layout_preset("same-as"))
        o_layout.addWidget(mirror_btn)

        orient_card = SettingsCard(
            icon="🪟",
            title="Multiple displays layout",
            subtitle="Quickly arrange secondary screen alignment or mirror display",
            control_widget=orient_box
        )
        layout.addWidget(orient_card)

        # 6. Night Light Card
        nl_box = QWidget()
        nl_layout = QHBoxLayout(nl_box)
        nl_layout.setContentsMargins(0, 0, 0, 0)
        nl_layout.setSpacing(8)

        warm_btn = QPushButton("🌅 Turn ON (Warm)")
        warm_btn.setProperty("class", "AccentBtn")
        warm_btn.clicked.connect(self.enable_night_light)
        nl_layout.addWidget(warm_btn)

        day_btn = QPushButton("☀️ Normal (Day)")
        day_btn.clicked.connect(self.disable_night_light)
        nl_layout.addWidget(day_btn)

        night_card = SettingsCard(
            icon="🌙",
            title="Night light",
            subtitle="Use warmer colors to help protect your eyes during nighttime work",
            control_widget=nl_box
        )
        layout.addWidget(night_card)

        # 7. Screen Timeout Card
        self.timeout_combo = QComboBox()
        self.timeout_combo.setMinimumWidth(160)
        self.timeout_combo.addItems(["5 Minutes", "10 Minutes", "15 Minutes", "30 Minutes", "Never / Keep On"])
        self.timeout_combo.currentIndexChanged.connect(self.apply_screen_timeout)

        timeout_card = SettingsCard(
            icon="⏱️",
            title="Screen timeout and sleep",
            subtitle="Turn off screen after an idle period",
            control_widget=self.timeout_combo
        )
        layout.addWidget(timeout_card)

        layout.addStretch()
        scroll.setWidget(container)
        main_layout.addWidget(scroll)

    def refresh_monitors(self):
        self.monitor_combo.clear()
        self.connected_monitors = []
        try:
            res = subprocess.run(["xrandr", "--query"], capture_output=True, text=True, timeout=5)
            for line in res.stdout.splitlines():
                if " connected" in line:
                    mon_name = line.split()[0]
                    self.connected_monitors.append(mon_name)
                    self.monitor_combo.addItem(f"🖥️ {mon_name}", mon_name)
        except Exception:
            pass

        if not self.connected_monitors:
            self.monitor_combo.addItem("🖥️ Default Display (eDP-1)", "eDP-1")
            self.connected_monitors.append("eDP-1")

    def on_monitor_changed(self, index):
        pass

    def apply_persistent_display(self):
        """Phase 5.2: Triple-Layer Persistence (xrandr + xfconf-query + ~/.xprofile)"""
        mon = self.monitor_combo.currentData() or "eDP-1"
        res = self.res_combo.currentText()
        rate_str = self.rate_combo.currentText().split()[0]
        try:
            rate_float = float(rate_str)
        except ValueError:
            rate_float = 60.0

        # Layer 1: Apply immediate xrandr command
        cmd1 = f"xrandr --output '{mon}' --mode '{res}' --rate '{rate_str}'"
        
        # Layer 2: Save to XFCE xfconf display channel
        xfconf_base = f"/Default/{mon}"
        cmd2 = (
            f"xfconf-query -c displays -p '{xfconf_base}/Resolution' -s '{res}' --create -t string 2>/dev/null || true; "
            f"xfconf-query -c displays -p '{xfconf_base}/RefreshRate' -s '{rate_float}' --create -t double 2>/dev/null || true"
        )

        # Layer 3: Write fallback persistence to ~/.xprofile
        xprofile_path = os.path.expanduser("~/.xprofile")
        line_to_add = f"xrandr --output {mon} --mode {res} --rate {rate_str}\n"
        try:
            lines = []
            if os.path.exists(xprofile_path):
                with open(xprofile_path, "r") as f:
                    lines = [l for l in f.readlines() if not l.startswith(f"xrandr --output {mon}")]
            lines.append(line_to_add)
            with open(xprofile_path, "w") as f:
                f.writelines(lines)
        except Exception:
            pass

        full_cmd = f"{cmd1} && {cmd2} && echo '[+] Locked {mon} to {res} @ {rate_str}Hz permanently.'"
        self.terminal.run_command(full_cmd, elevated=False, reason=f"Lock Display {mon} {res} @ {rate_str}Hz")

        self.hero_disp_title.setText(f"Display {mon}")
        self.hero_disp_sub.setText(f"{res} @ {rate_str}Hz | Locked Permanently")

    def set_primary_monitor(self):
        mon = self.monitor_combo.currentData() or "eDP-1"
        cmd = f"xrandr --output '{mon}' --primary && echo '[+] Set {mon} as primary screen.'"
        self.terminal.run_command(cmd, elevated=False, reason="Set Primary Monitor")

    def apply_layout_preset(self, mode: str):
        if len(self.connected_monitors) < 2:
            self.terminal.append_info("Only 1 display detected. Connect an external monitor to arrange multi-monitor layout.")
            return
        m1 = self.connected_monitors[0]
        m2 = self.connected_monitors[1]
        cmd = f"xrandr --output '{m2}' --auto --{mode} '{m1}' && echo '[+] Configured {m2} --{mode} {m1}'"
        self.terminal.run_command(cmd, elevated=False, reason="Configure Multi-Monitor Layout")

    def enable_night_light(self):
        mon = self.monitor_combo.currentData() or "eDP-1"
        cmd = f"xrandr --output '{mon}' --gamma 1.0:0.82:0.65 && echo '[+] Night Light active (warm amber gamma).'"
        self.terminal.run_command(cmd, elevated=False, reason="Enable Night Light")

    def disable_night_light(self):
        mon = self.monitor_combo.currentData() or "eDP-1"
        cmd = f"xrandr --output '{mon}' --gamma 1.0:1.0:1.0 && echo '[+] Display gamma reset to default (1.0).'"
        self.terminal.run_command(cmd, elevated=False, reason="Disable Night Light")

    def apply_screen_timeout(self):
        choice = self.timeout_combo.currentText()
        if "Never" in choice:
            cmd = "xset s off && xset -dpms && echo '[+] Screen timeout disabled (Always On).'"
        else:
            mins = int(choice.split()[0])
            secs = mins * 60
            cmd = f"xset s on && xset dpms {secs} {secs} {secs} && echo '[+] Screen timeout set to {mins} minutes.'"
        self.terminal.run_command(cmd, elevated=False, reason="Set Screen Timeout")
