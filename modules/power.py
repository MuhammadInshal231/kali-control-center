import os
import subprocess
import shlex
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QPushButton, QComboBox, QSpinBox, QFrame, QScrollArea,
    QMessageBox, QProgressBar
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QFont


class PowerWorker(QThread):
    data_ready = pyqtSignal(dict)

    def run(self):
        info = {
            "governors": [],
            "current_gov": "unknown",
            "tlp_status": "Not Installed",
            "battery_pct": -1,
            "battery_status": "AC / Unknown",
            "charge_start": "N/A",
            "charge_end": "N/A",
        }
        try:
            gov_path = "/sys/devices/system/cpu/cpu0/cpufreq/scaling_available_governors"
            cur_path = "/sys/devices/system/cpu/cpu0/cpufreq/scaling_governor"
            if os.path.exists(gov_path):
                with open(gov_path) as f:
                    info["governors"] = f.read().strip().split()
            if os.path.exists(cur_path):
                with open(cur_path) as f:
                    info["current_gov"] = f.read().strip()
        except Exception:
            pass

        try:
            res = subprocess.run(["which", "tlp"], capture_output=True, text=True)
            if res.returncode == 0:
                svc = subprocess.run(["systemctl", "is-active", "tlp"], capture_output=True, text=True)
                info["tlp_status"] = svc.stdout.strip() or "inactive"
        except Exception:
            pass

        try:
            bat_base = "/sys/class/power_supply/BAT0"
            if not os.path.exists(bat_base):
                for entry in os.listdir("/sys/class/power_supply"):
                    if entry.startswith("BAT"):
                        bat_base = os.path.join("/sys/class/power_supply", entry)
                        break
            if os.path.exists(bat_base):
                cap_file = os.path.join(bat_base, "capacity")
                stat_file = os.path.join(bat_base, "status")
                start_file = os.path.join(bat_base, "charge_control_start_threshold")
                end_file = os.path.join(bat_base, "charge_control_end_threshold")
                if os.path.exists(cap_file):
                    with open(cap_file) as f:
                        info["battery_pct"] = int(f.read().strip())
                if os.path.exists(stat_file):
                    with open(stat_file) as f:
                        info["battery_status"] = f.read().strip()
                if os.path.exists(start_file):
                    with open(start_file) as f:
                        info["charge_start"] = f.read().strip()
                if os.path.exists(end_file):
                    with open(end_file) as f:
                        info["charge_end"] = f.read().strip()
        except Exception:
            pass

        self.data_ready.emit(info)


class PowerTab(QWidget):
    def __init__(self, terminal_dock, parent=None):
        super().__init__(parent)
        self.terminal = terminal_dock
        self.worker = None
        self.init_ui()
        self.refresh_power_state()

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        main_layout.addWidget(scroll)

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)
        scroll.setWidget(container)

        header = QHBoxLayout()
        title = QLabel("⚡ Power & Thermal Management")
        title.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        header.addWidget(title)
        header.addStretch()
        refresh_btn = QPushButton("🔄 Refresh")
        refresh_btn.clicked.connect(self.refresh_power_state)
        header.addWidget(refresh_btn)
        layout.addLayout(header)

        gov_card = QFrame()
        gov_card.setObjectName("CardFrame")
        gov_layout = QVBoxLayout(gov_card)
        gov_title = QLabel("CPU Frequency Governor")
        gov_title.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        gov_layout.addWidget(gov_title)

        self.gov_status_lbl = QLabel("Current Governor: Detecting...")
        gov_layout.addWidget(self.gov_status_lbl)

        gov_row = QHBoxLayout()
        self.gov_combo = QComboBox()
        self.gov_combo.addItems(["performance", "powersave", "schedutil", "ondemand"])
        gov_row.addWidget(self.gov_combo)
        apply_gov_btn = QPushButton("Apply Governor")
        apply_gov_btn.clicked.connect(self.apply_governor)
        gov_row.addWidget(apply_gov_btn)
        gov_layout.addLayout(gov_row)
        layout.addWidget(gov_card)

        tlp_card = QFrame()
        tlp_card.setObjectName("CardFrame")
        tlp_layout = QVBoxLayout(tlp_card)
        tlp_title = QLabel("TLP & Battery Health Thresholds")
        tlp_title.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        tlp_layout.addWidget(tlp_title)

        self.tlp_status_lbl = QLabel("TLP Service: Checking...")
        tlp_layout.addWidget(self.tlp_status_lbl)

        self.bat_lbl = QLabel("Battery: N/A")
        tlp_layout.addWidget(self.bat_lbl)
        self.bat_bar = QProgressBar()
        self.bat_bar.setRange(0, 100)
        self.bat_bar.setValue(0)
        tlp_layout.addWidget(self.bat_bar)

        thresh_grid = QGridLayout()
        thresh_grid.addWidget(QLabel("Start Charge Threshold (%):"), 0, 0)
        self.start_spin = QSpinBox()
        self.start_spin.setRange(20, 95)
        self.start_spin.setValue(40)
        thresh_grid.addWidget(self.start_spin, 0, 1)

        thresh_grid.addWidget(QLabel("Stop Charge Threshold (%):"), 1, 0)
        self.end_spin = QSpinBox()
        self.end_spin.setRange(50, 100)
        self.end_spin.setValue(80)
        thresh_grid.addWidget(self.end_spin, 1, 1)
        tlp_layout.addLayout(thresh_grid)

        tlp_btns = QHBoxLayout()
        tlp_start_btn = QPushButton("Enable & Start TLP")
        tlp_start_btn.clicked.connect(self.enable_tlp)
        tlp_btns.addWidget(tlp_start_btn)

        apply_thresh_btn = QPushButton("Apply Battery Thresholds")
        apply_thresh_btn.clicked.connect(self.apply_battery_thresholds)
        tlp_btns.addWidget(apply_thresh_btn)
        tlp_layout.addLayout(tlp_btns)
        layout.addWidget(tlp_card)

        sleep_card = QFrame()
        sleep_card.setObjectName("CardFrame")
        sleep_layout = QVBoxLayout(sleep_card)
        sleep_title = QLabel("Lid-Close & Idle Sleep Policy")
        sleep_title.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        sleep_layout.addWidget(sleep_title)

        sleep_grid = QGridLayout()
        sleep_grid.addWidget(QLabel("Lid-Close Action:"), 0, 0)
        self.lid_combo = QComboBox()
        self.lid_combo.addItems(["suspend", "ignore", "lock", "poweroff"])
        sleep_grid.addWidget(self.lid_combo, 0, 1)

        sleep_grid.addWidget(QLabel("Idle Suspend Timeout (mins, 0=never):"), 1, 0)
        self.idle_spin = QSpinBox()
        self.idle_spin.setRange(0, 240)
        self.idle_spin.setValue(30)
        sleep_grid.addWidget(self.idle_spin, 1, 1)
        sleep_layout.addLayout(sleep_grid)

        apply_sleep_btn = QPushButton("Apply Power & Sleep Policy")
        apply_sleep_btn.clicked.connect(self.apply_sleep_policy)
        sleep_layout.addWidget(apply_sleep_btn)
        layout.addWidget(sleep_card)

        layout.addStretch()

    def refresh_power_state(self):
        if self.worker and self.worker.isRunning():
            return
        self.worker = PowerWorker()
        self.worker.data_ready.connect(self.on_power_data)
        self.worker.start()

    def on_power_data(self, info):
        self.gov_status_lbl.setText(f"Current Governor: {info['current_gov']}")
        if info["governors"]:
            self.gov_combo.clear()
            self.gov_combo.addItems(info["governors"])
            if info["current_gov"] in info["governors"]:
                self.gov_combo.setCurrentText(info["current_gov"])

        self.tlp_status_lbl.setText(f"TLP Service: {info['tlp_status']}")
        if info["battery_pct"] >= 0:
            self.bat_lbl.setText(
                f"Battery: {info['battery_pct']}% ({info['battery_status']}) | "
                f"Thresholds: {info['charge_start']}% - {info['charge_end']}%"
            )
            self.bat_bar.setValue(info["battery_pct"])
        else:
            self.bat_lbl.setText("Battery: Not detected (Desktop / AC)")
            self.bat_bar.setValue(0)

    def apply_governor(self):
        gov = self.gov_combo.currentText()
        if not gov:
            return
        q_gov = shlex.quote(gov)
        cmd = (
            f"if command -v cpupower >/dev/null 2>&1; then "
            f"cpupower frequency-set -g {q_gov}; "
            f"else "
            f"for f in /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor; do "
            f"[ -w \"$f\" ] && echo {q_gov} > \"$f\"; done; "
            f"fi && echo '[+] CPU governor set to {gov}'"
        )
        self.terminal.run_command(cmd, elevated=True, reason="Set CPU Governor")

    def enable_tlp(self):
        cmd = (
            "if command -v tlp >/dev/null 2>&1; then "
            "systemctl enable --now tlp && tlp start && echo '[+] TLP enabled and started.'; "
            "else echo '[!] TLP is not installed. Install with: sudo apt install tlp'; fi"
        )
        self.terminal.run_command(cmd, elevated=True, reason="Enable TLP Service")

    def apply_battery_thresholds(self):
        start_val = self.start_spin.value()
        end_val = self.end_spin.value()
        if start_val >= end_val:
            QMessageBox.warning(self, "Invalid Thresholds", "Start threshold must be less than stop threshold.")
            return
        cmd = (
            f"if command -v tlp >/dev/null 2>&1; then "
            f"tlp setcharge {start_val} {end_val} BAT0 && echo '[+] Battery thresholds updated ({start_val}%-{end_val}%)'; "
            f"else echo '[!] TLP is required to set battery thresholds.'; fi"
        )
        self.terminal.run_command(cmd, elevated=True, reason="Set Battery Charge Thresholds")

    def apply_sleep_policy(self):
        lid = self.lid_combo.currentText()
        idle_mins = self.idle_spin.value()
        idle_sec = idle_mins * 60
        cmd = (
            f"mkdir -p /etc/systemd/logind.conf.d && "
            f"printf '[Login]\\nHandleLidSwitch={lid}\\nIdleAction=suspend\\nIdleActionSec={idle_sec}s\\n' "
            f"> /etc/systemd/logind.conf.d/99-kali-control.conf && "
            f"systemctl restart systemd-logind && "
            f"echo '[+] Power & sleep policy updated (Lid={lid}, Idle={idle_mins}m)'"
        )
        self.terminal.run_command(cmd, elevated=True, reason="Update Power & Sleep Policy")
