"""
Kali Linux Control Center - Date, Time & NTP Synchronization Module (Phase 6)
Windows 11 Time & Language style: Digital clock hero card, automatic NTP sync,
timezone selector, manual date/time picker, and 1-click sync now action.
"""

import os
import time
import subprocess
from datetime import datetime
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QCheckBox, QComboBox, QDateTimeEdit, QFrame, QScrollArea,
    QMessageBox
)
from PyQt6.QtCore import Qt, QTimer, QDateTime
from PyQt6.QtGui import QFont
from theme import SettingsCard

class DateTimeTab(QWidget):
    def __init__(self, terminal_dock, parent=None):
        super().__init__(parent)
        self.terminal = terminal_dock
        self.init_ui()
        self.load_system_time_status()
        self.populate_timezones()

        # Digital Clock ticker timer (every second)
        self.clock_timer = QTimer(self)
        self.clock_timer.setInterval(1000)
        self.clock_timer.timeout.connect(self.update_clock_display)
        self.clock_timer.start()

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

        # 1. Windows 11 Digital Clock Hero Card
        hero_card = QFrame()
        hero_card.setProperty("class", "HeroCard")
        hero_layout = QHBoxLayout(hero_card)
        hero_layout.setContentsMargins(20, 18, 20, 18)

        clock_icon = QLabel("🕒")
        clock_icon.setStyleSheet("font-size: 38px;")
        hero_layout.addWidget(clock_icon)

        time_box = QVBoxLayout()
        time_box.setSpacing(2)

        self.clock_time_lbl = QLabel("--:--:--")
        self.clock_time_lbl.setFont(QFont("Segoe UI, Cantarell, sans-serif", 26, QFont.Weight.Bold))
        self.clock_time_lbl.setStyleSheet("color: #F97316; letter-spacing: 1px;")

        self.clock_date_lbl = QLabel("Loading date...")
        self.clock_date_lbl.setFont(QFont("Segoe UI, Cantarell, sans-serif", 13, QFont.Weight.DemiBold))
        self.clock_date_lbl.setStyleSheet("color: #FFFFFF;")

        self.clock_tz_lbl = QLabel("Timezone: Detecting...")
        self.clock_tz_lbl.setStyleSheet("color: #A0A0A0; font-size: 11px;")

        time_box.addWidget(self.clock_time_lbl)
        time_box.addWidget(self.clock_date_lbl)
        time_box.addWidget(self.clock_tz_lbl)
        hero_layout.addLayout(time_box)
        hero_layout.addStretch()

        layout.addWidget(hero_card)

        # 2. Set Time Automatically (NTP) Card
        self.ntp_switch = QCheckBox()
        self.ntp_switch.setChecked(True)
        self.ntp_switch.toggled.connect(self.toggle_ntp_sync)

        ntp_card = SettingsCard(
            icon="🌐",
            title="Set time automatically",
            subtitle="Synchronize system clock with network time servers (NTP)",
            control_widget=self.ntp_switch
        )
        layout.addWidget(ntp_card)

        # 3. Time Zone Selector Card
        self.tz_combo = QComboBox()
        self.tz_combo.setMinimumWidth(260)
        self.tz_combo.currentIndexChanged.connect(self.on_timezone_selected)

        tz_card = SettingsCard(
            icon="🗺️",
            title="Time zone",
            subtitle="Select your geographical region and local timezone",
            control_widget=self.tz_combo
        )
        layout.addWidget(tz_card)

        # 4. Manual Date & Time Picker Card
        manual_widget = QWidget()
        m_layout = QHBoxLayout(manual_widget)
        m_layout.setContentsMargins(0, 0, 0, 0)
        m_layout.setSpacing(10)

        self.dt_picker = QDateTimeEdit(QDateTime.currentDateTime())
        self.dt_picker.setDisplayFormat("yyyy-MM-dd HH:mm:ss")
        self.dt_picker.setCalendarPopup(True)
        self.dt_picker.setEnabled(False)
        m_layout.addWidget(self.dt_picker)

        self.set_manual_btn = QPushButton("Change")
        self.set_manual_btn.setEnabled(False)
        self.set_manual_btn.clicked.connect(self.apply_manual_datetime)
        m_layout.addWidget(self.set_manual_btn)

        self.manual_card = SettingsCard(
            icon="📅",
            title="Set the date and time manually",
            subtitle="Available only when automatic network synchronization is turned off",
            control_widget=manual_widget
        )
        layout.addWidget(self.manual_card)

        # 5. Sync Now Action Card
        sync_btn = QPushButton("Sync Now")
        sync_btn.setProperty("class", "AccentBtn")
        sync_btn.clicked.connect(self.sync_now_action)

        sync_card = SettingsCard(
            icon="🔄",
            title="Synchronize your clock",
            subtitle="Force immediate time update from Internet time servers",
            control_widget=sync_btn
        )
        layout.addWidget(sync_card)

        layout.addStretch()
        scroll.setWidget(container)
        main_layout.addWidget(scroll)

        self.update_clock_display()

    def update_clock_display(self):
        now = datetime.now()
        self.clock_time_lbl.setText(now.strftime("%I:%M:%S %p"))
        self.clock_date_lbl.setText(now.strftime("%A, %B %d, %Y"))

    def load_system_time_status(self):
        # Read timezone
        current_tz = ""
        try:
            res = subprocess.run(["timedatectl", "show"], capture_output=True, text=True, timeout=2)
            for line in res.stdout.splitlines():
                if line.startswith("Timezone="):
                    current_tz = line.split("=", 1)[1].strip()
                if line.startswith("NTP="):
                    ntp_val = line.split("=", 1)[1].strip().lower() == "yes"
                    self.ntp_switch.setChecked(ntp_val)
                    self.dt_picker.setEnabled(not ntp_val)
                    self.set_manual_btn.setEnabled(not ntp_val)
        except Exception:
            pass

        if not current_tz:
            if os.path.exists("/etc/timezone"):
                try:
                    with open("/etc/timezone") as f:
                        current_tz = f.read().strip()
                except Exception:
                    pass
            elif os.path.islink("/etc/localtime"):
                try:
                    link = os.readlink("/etc/localtime")
                    if "zoneinfo/" in link:
                        current_tz = link.split("zoneinfo/", 1)[1]
                except Exception:
                    pass

        if not current_tz:
            current_tz = time.tzname[0]

        self.clock_tz_lbl.setText(f"Active Timezone: {current_tz} (UTC{now_tz_offset()})")

    def populate_timezones(self):
        self.tz_combo.blockSignals(True)
        self.tz_combo.clear()

        tz_list = []
        try:
            res = subprocess.run(["timedatectl", "list-timezones"], capture_output=True, text=True, timeout=3)
            tz_list = [t.strip() for t in res.stdout.splitlines() if t.strip()]
        except Exception:
            pass

        if not tz_list and os.path.exists("/usr/share/zoneinfo"):
            for root, _, files in os.walk("/usr/share/zoneinfo"):
                for f in files:
                    full = os.path.join(root, f)
                    rel = os.path.relpath(full, "/usr/share/zoneinfo")
                    if not rel.startswith(("right/", "posix/", "SystemV/")) and "/" in rel:
                        tz_list.append(rel)

        tz_list = sorted(list(set(tz_list)))
        if not tz_list:
            tz_list = ["UTC", "America/New_York", "America/Chicago", "America/Los_Angeles", "Europe/London", "Europe/Paris", "Asia/Tokyo", "Asia/Karachi", "Asia/Kolkata"]

        self.tz_combo.addItems(tz_list)

        # Select current timezone
        current_tz = self.clock_tz_lbl.text().split("Active Timezone: ")[-1].split(" ")[0]
        idx = self.tz_combo.findText(current_tz)
        if idx >= 0:
            self.tz_combo.setCurrentIndex(idx)

        self.tz_combo.blockSignals(False)

    def toggle_ntp_sync(self, enabled: bool):
        self.dt_picker.setEnabled(not enabled)
        self.set_manual_btn.setEnabled(not enabled)
        val = "true" if enabled else "false"

        cmd = (
            f"timedatectl set-ntp {val} 2>/dev/null || "
            f"{{ which systemctl >/dev/null 2>&1 && systemctl {'start' if enabled else 'stop'} systemd-timesyncd || true; }}; "
            f"echo '[+] NTP Automatic Sync set to {val}'"
        )
        self.terminal.run_command(cmd, elevated=True, on_complete=lambda _: self.load_system_time_status(), reason=f"{'Enable' if enabled else 'Disable'} NTP Time Sync")

    def on_timezone_selected(self):
        tz = self.tz_combo.currentText()
        if not tz:
            return
        cmd = (
            f"timedatectl set-timezone '{tz}' 2>/dev/null || "
            f"{{ ln -sf '/usr/share/zoneinfo/{tz}' /etc/localtime && echo '{tz}' > /etc/timezone; }}; "
            f"echo '[+] Timezone updated to: {tz}'"
        )
        self.terminal.run_command(cmd, elevated=True, on_complete=lambda _: self.load_system_time_status(), reason=f"Set Timezone to {tz}")

    def apply_manual_datetime(self):
        dt = self.dt_picker.dateTime().toString("yyyy-MM-dd HH:mm:ss")
        cmd = (
            f"timedatectl set-ntp false 2>/dev/null || true; "
            f"timedatectl set-time '{dt}' 2>/dev/null || date -s '{dt}'; "
            f"echo '[+] System date and time manually set to: {dt}'"
        )
        self.terminal.run_command(cmd, elevated=True, on_complete=lambda _: self.load_system_time_status(), reason=f"Set System Date & Time to {dt}")

    def sync_now_action(self):
        cmd = (
            "timedatectl set-ntp true 2>/dev/null || true; "
            "which systemctl >/dev/null 2>&1 && systemctl restart systemd-timesyncd 2>/dev/null || "
            "which chronyc >/dev/null 2>&1 && chronyc makestep 2>/dev/null || "
            "which ntpdate >/dev/null 2>&1 && ntpdate -u pool.ntp.org 2>/dev/null || true; "
            "echo '[+] Network time synchronization forced.'"
        )
        self.terminal.run_command(cmd, elevated=True, on_complete=lambda _: self.load_system_time_status(), reason="Force NTP Synchronization")


def now_tz_offset():
    try:
        offset_sec = -time.timezone if (time.localtime().tm_isdst == 0) else -time.altzone
        hrs, rem = divmod(abs(offset_sec), 3600)
        sign = "+" if offset_sec >= 0 else "-"
        return f"{sign}{hrs:02d}:{rem // 60:02d}"
    except Exception:
        return "+00:00"

