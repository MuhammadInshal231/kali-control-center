"""
Kali Linux Control Center - Dashboard Module (v2.0)
System vitals, Network OpSec (Local/Public IP & VPN Status),
CPU Power Governor Switcher, quick shortcuts, and power management.
"""

import os
import glob
import time
import platform
import subprocess
import psutil
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QPushButton, QProgressBar, QFrame, QMessageBox, QScrollArea,
    QComboBox
)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QThread
from PyQt6.QtGui import QFont

class PublicIpWorker(QThread):
    ip_fetched = pyqtSignal(str)

    def run(self):
        for cmd in [
            ["curl", "-s", "--max-time", "2", "https://api.ipify.org"],
            ["curl", "-s", "--max-time", "2", "https://ifconfig.me"],
            ["wget", "-qO-", "--timeout=2", "https://api.ipify.org"]
        ]:
            try:
                res = subprocess.run(cmd, capture_output=True, text=True, timeout=3)
                ip = res.stdout.strip()
                if ip and len(ip.split(".")) == 4:
                    self.ip_fetched.emit(ip)
                    return
            except Exception:
                continue
        self.ip_fetched.emit("Offline / Blocked")


class DashboardTab(QWidget):
    navigate_to_tab = pyqtSignal(str)

    def __init__(self, terminal_dock, parent=None):
        super().__init__(parent)
        self.terminal = terminal_dock
        self.public_ip_worker = None
        self.init_ui()

        # Telemetry refresh timer
        self.timer = QTimer(self)
        self.timer.setInterval(2000)
        self.timer.timeout.connect(self.update_telemetry)
        self.timer.start()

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

        # 1. Header Banner
        banner_frame = QFrame()
        banner_frame.setStyleSheet("""
            QFrame {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0B0B0D, stop:1 #141418);
                border: 1px solid #DC2626;
                border-radius: 12px;
                padding: 16px;
            }
        """)
        banner_layout = QHBoxLayout(banner_frame)
        from PyQt6.QtGui import QPixmap
        from theme import DRAGON_SVG
        dragon_emblem = QLabel()
        dragon_pix = QPixmap()
        dragon_pix.loadFromData(bytearray(DRAGON_SVG, "utf-8"), "SVG")
        dragon_emblem.setPixmap(dragon_pix.scaled(54, 54, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        dragon_emblem.setFixedSize(54, 54)
        banner_layout.addWidget(dragon_emblem)

        dragon_art = QLabel("🐉")
        dragon_art.setStyleSheet("font-size: 38px;")
        banner_layout.addWidget(dragon_art)

        info_box = QVBoxLayout()
        title = QLabel("Kali Linux Control Center v2.0")
        title.setFont(QFont("Cantarell, sans-serif", 17, QFont.Weight.Bold))
        title.setStyleSheet("color: #00ff88; font-weight: 800;")
        
        self.host_kernel_lbl = QLabel(f"Host: {platform.node()}  |  Kernel: {platform.release()}  |  Arch: {platform.machine()}")
        self.host_kernel_lbl.setStyleSheet("color: #8b949e; font-size: 12px;")

        info_box.addWidget(title)
        info_box.addWidget(self.host_kernel_lbl)
        banner_layout.addLayout(info_box)
        banner_layout.addStretch()

        self.uptime_badge = QLabel("⏱ Uptime: Calculating...")
        self.uptime_badge.setStyleSheet("""
            QLabel {
                background-color: #0d1620;
                color: #38bdf8;
                border: 1px solid #1f8eed;
                border-radius: 8px;
                padding: 8px 14px;
                font-family: monospace;
                font-weight: bold;
            }
        """)
        banner_layout.addWidget(self.uptime_badge)
        layout.addWidget(banner_frame)

        # 2. Vital Metrics Cards (CPU, RAM, Disk, Process)
        cards_grid = QGridLayout()
        cards_grid.setSpacing(14)

        self.cpu_card, self.cpu_val_lbl, self.cpu_bar, self.cpu_sub_lbl = self._create_metric_card(
            "⚡ CPU USAGE", "0%", "Cores: Calculating..."
        )
        cards_grid.addWidget(self.cpu_card, 0, 0)

        self.ram_card, self.ram_val_lbl, self.ram_bar, self.ram_sub_lbl = self._create_metric_card(
            "🧠 RAM USAGE", "0%", "Used: 0 MB / 0 MB"
        )
        cards_grid.addWidget(self.ram_card, 0, 1)

        self.disk_card, self.disk_val_lbl, self.disk_bar, self.disk_sub_lbl = self._create_metric_card(
            "💾 ROOT DISK (/)", "0%", "Free: 0 GB / 0 GB"
        )
        cards_grid.addWidget(self.disk_card, 0, 2)

        self.net_card, self.net_val_lbl, self.net_bar, self.net_sub_lbl = self._create_metric_card(
            "📊 PROCESSES", "0", "Running tasks"
        )
        self.net_bar.setVisible(False)
        cards_grid.addWidget(self.net_card, 0, 3)

        layout.addLayout(cards_grid)

        # 3. Network OpSec & Identity Card (Local IP, Public IP, VPN Status)
        opsec_card = QFrame()
        opsec_card.setStyleSheet("""
            QFrame {
                background-color: #141b24;
                border: 1px solid #273142;
                border-radius: 10px;
                padding: 14px;
            }
        """)
        op_layout = QVBoxLayout(opsec_card)
        op_layout.setSpacing(10)

        op_hdr = QHBoxLayout()
        op_title = QLabel("🛡️ NETWORK OPSEC & EXPOSURE STATUS")
        op_title.setFont(QFont("Cantarell, sans-serif", 11, QFont.Weight.Bold))
        op_title.setStyleSheet("color: #8b949e;")
        op_hdr.addWidget(op_title)
        op_hdr.addStretch()

        self.vpn_status_badge = QLabel("VPN: Checking...")
        self.vpn_status_badge.setFont(QFont("Cantarell, sans-serif", 11, QFont.Weight.Bold))
        op_hdr.addWidget(self.vpn_status_badge)
        op_layout.addLayout(op_hdr)

        ip_row = QHBoxLayout()
        ip_row.setSpacing(14)

        # Local IP
        self.local_ip_lbl = QLabel("Local IP: Detecting...")
        self.local_ip_lbl.setStyleSheet("""
            QLabel {
                background-color: #0c1219;
                border: 1px solid #1f2d3d;
                border-radius: 6px;
                padding: 8px 12px;
                color: #f0f6fc;
                font-family: monospace;
            }
        """)
        ip_row.addWidget(self.local_ip_lbl)

        # Public IP
        self.public_ip_lbl = QLabel("Public IP: Click Fetch")
        self.public_ip_lbl.setStyleSheet("""
            QLabel {
                background-color: #0c1219;
                border: 1px solid #1f2d3d;
                border-radius: 6px;
                padding: 8px 12px;
                color: #f0f6fc;
                font-family: monospace;
            }
        """)
        ip_row.addWidget(self.public_ip_lbl)

        fetch_ip_btn = QPushButton("🌐 Check Public IP")
        fetch_ip_btn.clicked.connect(self.fetch_public_ip)
        ip_row.addWidget(fetch_ip_btn)
        ip_row.addStretch()

        op_layout.addLayout(ip_row)
        layout.addWidget(opsec_card)

        # 4. CPU Power Governor Switcher Card
        gov_card = QFrame()
        gov_card.setStyleSheet("""
            QFrame {
                background-color: #141b24;
                border: 1px solid #273142;
                border-radius: 10px;
                padding: 14px;
            }
        """)
        g_layout = QHBoxLayout(gov_card)

        g_title_box = QVBoxLayout()
        g_title = QLabel("⚡ CPU POWER GOVERNOR")
        g_title.setFont(QFont("Cantarell, sans-serif", 11, QFont.Weight.Bold))
        g_title.setStyleSheet("color: #8b949e;")
        
        self.current_gov_lbl = QLabel("Current Governor: Detecting...")
        self.current_gov_lbl.setStyleSheet("color: #00ff88; font-size: 11px;")
        g_title_box.addWidget(g_title)
        g_title_box.addWidget(self.current_gov_lbl)
        g_layout.addLayout(g_title_box)
        g_layout.addStretch()

        self.gov_combo = QComboBox()
        self.gov_combo.setMinimumWidth(180)
        self.gov_combo.addItems(["performance", "schedutil", "powersave", "ondemand"])
        g_layout.addWidget(self.gov_combo)

        apply_gov_btn = QPushButton("Apply Governor")
        apply_gov_btn.setStyleSheet("""
            QPushButton {
                background-color: #1a2f44;
                border: 1px solid #1f8eed;
                color: #38bdf8;
                font-weight: bold;
            }
            QPushButton:hover { background-color: #24415e; color: #fff; }
        """)
        apply_gov_btn.clicked.connect(self.apply_cpu_governor)
        g_layout.addWidget(apply_gov_btn)

        layout.addWidget(gov_card)

        # 5. Pinned Quick Access Shortcuts
        quick_title = QLabel("📌 QUICK ACCESS SHORTCUTS")
        quick_title.setFont(QFont("Cantarell, sans-serif", 12, QFont.Weight.Bold))
        quick_title.setStyleSheet("color: #8b949e; letter-spacing: 0.5px; margin-top: 4px;")
        layout.addWidget(quick_title)

        quick_grid = QGridLayout()
        quick_grid.setSpacing(12)

        actions = [
            ("🔄 Smart System Updates", "Check packages & upgrade", lambda: self.navigate_to_tab.emit("updates")),
            ("🧹 Flush RAM & Cache", "Drop pagecache & clean swap", self.flush_ram_cache),
            ("🎭 Switch OpSec Profile", "Hacking, Clean, or Safe mode", lambda: self.navigate_to_tab.emit("appearance")),
            ("🛡️ Open Firewall Controls", "Manage ufw rules & ports", lambda: self.navigate_to_tab.emit("security")),
            ("🌐 Randomize MAC Address", "Spoof hardware MAC via macchanger", lambda: self.navigate_to_tab.emit("network")),
            ("💻 Launch Kali Terminal", "Open root/user terminal", self.launch_external_terminal),
        ]

        for i, (act_name, act_sub, act_fn) in enumerate(actions):
            btn = QPushButton()
            btn.setFixedHeight(54)
            btn.setStyleSheet("""
                QPushButton {
                    background-color: #161b24;
                    border: 1px solid #273142;
                    border-radius: 8px;
                    text-align: left;
                    padding: 8px 14px;
                }
                QPushButton:hover {
                    background-color: #1e2634;
                    border: 1px solid #00ff88;
                }
            """)
            btn.clicked.connect(act_fn)
            b_layout = QVBoxLayout(btn)
            b_layout.setContentsMargins(6, 4, 6, 4)
            b_layout.setSpacing(2)

            t_lbl = QLabel(act_name)
            t_lbl.setFont(QFont("Cantarell, sans-serif", 11, QFont.Weight.Bold))
            t_lbl.setStyleSheet("color: #f0f6fc;")

            s_lbl = QLabel(act_sub)
            s_lbl.setStyleSheet("color: #8b949e; font-size: 10px;")

            b_layout.addWidget(t_lbl)
            b_layout.addWidget(s_lbl)

            quick_grid.addWidget(btn, i // 3, i % 3)

        layout.addLayout(quick_grid)

        # 6. Power Management Strip
        power_box = QFrame()
        power_box.setStyleSheet("""
            QFrame {
                background-color: #121720;
                border: 1px solid #273142;
                border-radius: 10px;
                padding: 12px;
            }
        """)
        p_layout = QHBoxLayout(power_box)

        p_title = QLabel("⚡ SYSTEM POWER CONTROLS")
        p_title.setFont(QFont("Cantarell, sans-serif", 11, QFont.Weight.Bold))
        p_title.setStyleSheet("color: #8b949e;")
        p_layout.addWidget(p_title)
        p_layout.addStretch()

        lock_btn = QPushButton("🔒 Lock Screen")
        lock_btn.clicked.connect(self.lock_screen)
        p_layout.addWidget(lock_btn)

        reboot_btn = QPushButton("🔄 Reboot System")
        reboot_btn.setStyleSheet("""
            QPushButton {
                background-color: #3b2811;
                border: 1px solid #d29922;
                color: #d29922;
            }
            QPushButton:hover { background-color: #593d19; color: #fff; }
        """)
        reboot_btn.clicked.connect(self.confirm_reboot)
        p_layout.addWidget(reboot_btn)

        shutdown_btn = QPushButton("🛑 Shutdown")
        shutdown_btn.setStyleSheet("""
            QPushButton {
                background-color: #3b1114;
                border: 1px solid #f85149;
                color: #f85149;
            }
            QPushButton:hover { background-color: #55191d; color: #fff; }
        """)
        shutdown_btn.clicked.connect(self.confirm_shutdown)
        p_layout.addWidget(shutdown_btn)

        layout.addWidget(power_box)
        layout.addStretch()

        scroll.setWidget(container)
        main_layout.addWidget(scroll)

        # Initial data load
        self.update_telemetry()
        self.detect_governor()

    def _create_metric_card(self, title, init_val, init_sub):
        frame = QFrame()
        frame.setStyleSheet("""
            QFrame {
                background-color: #141b24;
                border: 1px solid #273142;
                border-radius: 10px;
                padding: 10px;
            }
            QFrame:hover { border: 1px solid #36445c; }
        """)
        v_layout = QVBoxLayout(frame)
        v_layout.setContentsMargins(12, 12, 12, 12)
        v_layout.setSpacing(6)

        t_lbl = QLabel(title)
        t_lbl.setFont(QFont("Cantarell, sans-serif", 10, QFont.Weight.Bold))
        t_lbl.setStyleSheet("color: #8b949e;")

        val_lbl = QLabel(init_val)
        val_lbl.setFont(QFont("Cantarell, sans-serif", 20, QFont.Weight.Bold))
        val_lbl.setStyleSheet("color: #00ff88;")

        bar = QProgressBar()
        bar.setValue(0)
        bar.setFixedHeight(8)
        bar.setTextVisible(False)

        sub_lbl = QLabel(init_sub)
        sub_lbl.setStyleSheet("color: #56606d; font-size: 11px;")

        v_layout.addWidget(t_lbl)
        v_layout.addWidget(val_lbl)
        v_layout.addWidget(bar)
        v_layout.addWidget(sub_lbl)

        return frame, val_lbl, bar, sub_lbl

    def update_telemetry(self):
        try:
            # CPU
            cpu_pct = psutil.cpu_percent(interval=None)
            self.cpu_val_lbl.setText(f"{cpu_pct:.1f}%")
            self.cpu_bar.setValue(int(cpu_pct))
            self.cpu_sub_lbl.setText(f"Cores: {psutil.cpu_count(logical=True)} Threads")

            # RAM
            mem = psutil.virtual_memory()
            used_mb = mem.used // (1024 * 1024)
            total_mb = mem.total // (1024 * 1024)
            self.ram_val_lbl.setText(f"{mem.percent:.1f}%")
            self.ram_bar.setValue(int(mem.percent))
            self.ram_sub_lbl.setText(f"{used_mb} MB / {total_mb} MB")

            # Disk
            disk = psutil.disk_usage('/')
            free_gb = disk.free // (1024 * 1024 * 1024)
            total_gb = disk.total // (1024 * 1024 * 1024)
            self.disk_val_lbl.setText(f"{disk.percent:.1f}%")
            self.disk_bar.setValue(int(disk.percent))
            self.disk_sub_lbl.setText(f"{free_gb} GB free of {total_gb} GB")

            # Processes
            pids = len(psutil.pids())
            self.net_val_lbl.setText(str(pids))
            self.net_sub_lbl.setText(f"Running system processes")

            # Uptime
            boot = psutil.boot_time()
            uptime_secs = int(time.time() - boot)
            hours, remainder = divmod(uptime_secs, 3600)
            minutes, _ = divmod(remainder, 60)
            self.uptime_badge.setText(f"⏱ Uptime: {hours}h {minutes}m")

            # Local IP
            local_ip = "127.0.0.1"
            for iface, addrs in psutil.net_if_addrs().items():
                if iface != "lo":
                    for a in addrs:
                        if a.family.name == "AF_INET":
                            local_ip = f"{a.address} ({iface})"
                            break
            self.local_ip_lbl.setText(f"Local IP: {local_ip}")

            # VPN Status
            vpn_ifaces = []
            for p in ["/sys/class/net/tun*", "/sys/class/net/wg*", "/sys/class/net/tap*"]:
                vpn_ifaces.extend(glob.glob(p))
            
            if vpn_ifaces:
                names = [os.path.basename(v) for v in vpn_ifaces]
                self.vpn_status_badge.setText(f"🛡️ VPN: PROTECTED ({', '.join(names)})")
                self.vpn_status_badge.setStyleSheet("color: #00ff88;")
            else:
                self.vpn_status_badge.setText("⚠️ VPN: INACTIVE (Direct IP)")
                self.vpn_status_badge.setStyleSheet("color: #d29922;")

        except Exception:
            pass

    def detect_governor(self):
        govs = glob.glob("/sys/devices/system/cpu/cpu*/cpufreq/scaling_governor")
        if govs:
            try:
                with open(govs[0]) as f:
                    curr = f.read().strip()
                self.current_gov_lbl.setText(f"Active Mode: {curr.upper()}")
                idx = self.gov_combo.findText(curr)
                if idx >= 0:
                    self.gov_combo.setCurrentIndex(idx)
            except Exception:
                pass

    def apply_cpu_governor(self):
        target = self.gov_combo.currentText()
        cmd = (
            f"for f in /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor; do "
            f"echo '{target}' > \"$f\" 2>/dev/null || true; done; "
            f"which cpupower >/dev/null 2>&1 && cpupower frequency-set -g '{target}' || true; "
            f"echo '[+] CPU Governor set to: {target}'"
        )
        self.terminal.run_command(cmd, elevated=True, on_complete=lambda _: self.detect_governor(), reason=f"Switch CPU Governor to {target}")

    def fetch_public_ip(self):
        self.public_ip_lbl.setText("Public IP: Querying...")
        self.public_ip_worker = PublicIpWorker()
        self.public_ip_worker.ip_fetched.connect(lambda ip: self.public_ip_lbl.setText(f"Public IP: {ip}"))
        self.public_ip_worker.start()

    def flush_ram_cache(self):
        self.terminal.run_command(
            "sync && echo 3 > /proc/sys/vm/drop_caches && echo '[+] RAM pagecache dropped.'",
            elevated=True,
            reason="Drop System RAM Caches"
        )

    def launch_external_terminal(self):
        for term in ["x-terminal-emulator", "qterminal", "xfce4-terminal", "alacritty", "kitty"]:
            try:
                subprocess.Popen([term])
                return
            except FileNotFoundError:
                continue
        self.terminal.append_error("No external terminal emulator found.")

    def lock_screen(self):
        try:
            subprocess.Popen(["xflock4"])
        except Exception:
            subprocess.Popen(["xdg-screensaver", "lock"])

    def confirm_reboot(self):
        reply = QMessageBox.question(
            self, "Confirm Reboot",
            "Are you sure you want to reboot the system?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.terminal.run_command("reboot", elevated=True, reason="System Reboot")

    def confirm_shutdown(self):
        reply = QMessageBox.question(
            self, "Confirm Shutdown",
            "Are you sure you want to shut down the computer?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.terminal.run_command("poweroff", elevated=True, reason="System Poweroff")
