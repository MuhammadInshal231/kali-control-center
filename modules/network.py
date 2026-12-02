"""
Kali Linux Control Center - Network & OpSec Module (Phase 4 Blueprint 3.0)
Windows 11 Connection Hero Banner, live 3000ms nmcli polling,
Hardware MAC address randomizer (macchanger), DNS switcher, and /etc/hosts editor.
"""

import os
import subprocess
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QPushButton, QComboBox, QLineEdit, QTextEdit, QTableWidgetItem,
    QFrame, QScrollArea, QMessageBox, QInputDialog
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QFont
from theme import StyledTableWidget, SettingsCard

DNS_PRESETS = {
    "Cloudflare (1.1.1.1 / 1.0.0.1)": ("1.1.1.1", "1.0.0.1"),
    "Google Public DNS (8.8.8.8 / 8.8.4.4)": ("8.8.8.8", "8.8.4.4"),
    "Quad9 Secure (9.9.9.9 / 149.112.112.112)": ("9.9.9.9", "149.112.112.112"),
    "AdGuard Ad-Blocking (94.140.14.14 / 94.140.15.15)": ("94.140.14.14", "94.140.15.15"),
    "OpenDNS (208.67.222.222 / 208.67.220.220)": ("208.67.222.222", "208.67.220.220"),
}

class NetworkTab(QWidget):
    def __init__(self, terminal_dock, parent=None):
        super().__init__(parent)
        self.terminal = terminal_dock
        self.init_ui()

        # Phase 4.3: Real-time 3000ms network polling timer
        self.poll_timer = QTimer(self)
        self.poll_timer.setInterval(3000)
        self.poll_timer.timeout.connect(self.sync_live_network_state)
        self.poll_timer.start()

        self.sync_live_network_state()
        self.load_hosts_file()
        self.refresh_mac_info()

    def showEvent(self, event):
        super().showEvent(event)
        self.sync_live_network_state()

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(18, 18, 18, 18)
        main_layout.setSpacing(16)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setSpacing(16)
        layout.setContentsMargins(0, 0, 0, 0)

        # 1. Windows 11 Connection Hero Banner (Phase 4.3)
        self.hero_card = QFrame()
        self.hero_card.setProperty("class", "HeroCard")
        hero_layout = QHBoxLayout(self.hero_card)
        hero_layout.setContentsMargins(20, 16, 20, 16)

        self.hero_icon = QLabel("📶")
        self.hero_icon.setStyleSheet("font-size: 34px;")
        hero_layout.addWidget(self.hero_icon)

        hero_text_box = QVBoxLayout()
        hero_text_box.setSpacing(2)

        self.hero_title = QLabel("Connected to Network")
        self.hero_title.setFont(QFont("Segoe UI, Cantarell, sans-serif", 16, QFont.Weight.Bold))
        self.hero_title.setStyleSheet("color: #FFFFFF;")

        self.hero_subtitle = QLabel("IPv4: Detecting... | Internet Access")
        self.hero_subtitle.setFont(QFont("Segoe UI, Cantarell, sans-serif", 12))
        self.hero_subtitle.setStyleSheet("color: #A0A0A0;")

        hero_text_box.addWidget(self.hero_title)
        hero_text_box.addWidget(self.hero_subtitle)
        hero_layout.addLayout(hero_text_box)
        hero_layout.addStretch()

        self.hero_status_badge = QLabel("Connected")
        self.hero_status_badge.setStyleSheet("""
            QLabel {
                background-color: #141418;
                color: #F97316;
                border: 1px solid #F97316;
                border-radius: 6px;
                padding: 6px 14px;
                font-weight: bold;
                font-size: 11px;
            }
        """)
        hero_layout.addWidget(self.hero_status_badge)
        layout.addWidget(self.hero_card)

        # 2. Hardware MAC Address Randomizer Card (macchanger)
        mac_box = QWidget()
        m_layout = QHBoxLayout(mac_box)
        m_layout.setContentsMargins(0, 0, 0, 0)
        m_layout.setSpacing(10)

        self.mac_iface_combo = QComboBox()
        self.mac_iface_combo.setMinimumWidth(110)
        self.mac_iface_combo.currentIndexChanged.connect(self.refresh_mac_info)
        m_layout.addWidget(self.mac_iface_combo)

        rand_mac_btn = QPushButton("🎲 Randomize (-r)")
        rand_mac_btn.setProperty("class", "PrimaryBtn")
        rand_mac_btn.clicked.connect(self.randomize_mac)
        m_layout.addWidget(rand_mac_btn)

        reset_mac_btn = QPushButton("↺ Restore (-p)")
        reset_mac_btn.clicked.connect(self.restore_permanent_mac)
        m_layout.addWidget(reset_mac_btn)

        self.mac_card = SettingsCard(
            icon="🎭",
            title="Hardware MAC address randomizer (macchanger)",
            subtitle="Current: Detecting...",
            control_widget=mac_box
        )
        layout.addWidget(self.mac_card)

        # 3. Active Interfaces Table
        if_card = QFrame()
        if_card.setProperty("class", "SettingsCard")
        i_layout = QVBoxLayout(if_card)
        i_layout.setSpacing(12)

        i_hdr = QHBoxLayout()
        i_title = QLabel("📡 Network Adapters & IP Details")
        i_title.setProperty("class", "CardTitle")
        i_hdr.addWidget(i_title)
        i_hdr.addStretch()

        ref_if_btn = QPushButton("🔄 Refresh")
        ref_if_btn.clicked.connect(self.sync_live_network_state)
        i_hdr.addWidget(ref_if_btn)
        i_layout.addLayout(i_hdr)

        self.if_table = StyledTableWidget()
        self.if_table.configure_columns(["Device", "Type", "State", "Connection / IP"])
        self.if_table.setFixedHeight(140)
        i_layout.addWidget(self.if_table)
        layout.addWidget(if_card)

        # 4. Wi-Fi Scanner Card
        wifi_card = QFrame()
        wifi_card.setProperty("class", "SettingsCard")
        w_layout = QVBoxLayout(wifi_card)
        w_layout.setSpacing(12)

        w_hdr = QHBoxLayout()
        w_title = QLabel("📶 Available Wi-Fi Networks")
        w_title.setProperty("class", "CardTitle")
        w_hdr.addWidget(w_title)
        w_hdr.addStretch()

        wifi_on_btn = QPushButton("Radio ON")
        wifi_on_btn.clicked.connect(lambda: self.toggle_wifi_radio(True))
        w_hdr.addWidget(wifi_on_btn)

        wifi_off_btn = QPushButton("Radio OFF")
        wifi_off_btn.clicked.connect(lambda: self.toggle_wifi_radio(False))
        w_hdr.addWidget(wifi_off_btn)

        scan_btn = QPushButton("🔍 Scan Networks")
        scan_btn.setProperty("class", "AccentBtn")
        scan_btn.clicked.connect(self.scan_wifi_networks)
        w_hdr.addWidget(scan_btn)
        w_layout.addLayout(w_hdr)

        self.wifi_table = StyledTableWidget()
        self.wifi_table.configure_columns(
            ["SSID", "Signal", "Security", "Action"],
            stretch_cols=[0],
            content_cols=[1, 2],
            fixed_actions_col=3,
            actions_width=130
        )
        self.wifi_table.setFixedHeight(170)
        w_layout.addWidget(self.wifi_table)
        layout.addWidget(wifi_card)

        # 5. 1-Click DNS Switcher Card
        dns_card = QFrame()
        dns_card.setProperty("class", "SettingsCard")
        d_layout = QVBoxLayout(dns_card)
        d_layout.setSpacing(12)

        d_title = QLabel("⚡ 1-Click DNS Provider Switcher")
        d_title.setProperty("class", "CardTitle")
        d_layout.addWidget(d_title)

        dns_grid = QGridLayout()
        dns_grid.setSpacing(10)

        dns_grid.addWidget(QLabel("Provider:"), 0, 0)
        self.dns_combo = QComboBox()
        self.dns_combo.addItems(list(DNS_PRESETS.keys()) + ["Custom DNS..."])
        self.dns_combo.currentIndexChanged.connect(self.on_dns_preset_changed)
        dns_grid.addWidget(self.dns_combo, 0, 1)

        dns_grid.addWidget(QLabel("Primary DNS:"), 1, 0)
        self.dns1_input = QLineEdit("1.1.1.1")
        dns_grid.addWidget(self.dns1_input, 1, 1)

        dns_grid.addWidget(QLabel("Secondary DNS:"), 2, 0)
        self.dns2_input = QLineEdit("1.0.0.1")
        dns_grid.addWidget(self.dns2_input, 2, 1)

        d_layout.addLayout(dns_grid)

        dns_btn_row = QHBoxLayout()
        apply_dns_btn = QPushButton("Apply DNS")
        apply_dns_btn.setProperty("class", "PrimaryBtn")
        apply_dns_btn.clicked.connect(self.apply_dns_settings)
        dns_btn_row.addWidget(apply_dns_btn)

        flush_dns_btn = QPushButton("🧹 Flush DNS Cache")
        flush_dns_btn.clicked.connect(self.flush_dns_cache)
        dns_btn_row.addWidget(flush_dns_btn)
        dns_btn_row.addStretch()
        d_layout.addLayout(dns_btn_row)

        layout.addWidget(dns_card)

        # 6. /etc/hosts Editor Card
        hosts_card = QFrame()
        hosts_card.setProperty("class", "SettingsCard")
        h_layout = QVBoxLayout(hosts_card)
        h_layout.setSpacing(10)

        h_title = QLabel("📝 /etc/hosts File Editor (Local Domain & CTF Overrides)")
        h_title.setProperty("class", "CardTitle")
        h_layout.addWidget(h_title)

        self.hosts_edit = QTextEdit()
        self.hosts_edit.setFont(QFont("Hack, Courier, monospace", 11))
        self.hosts_edit.setMinimumHeight(150)
        self.hosts_edit.setStyleSheet("background-color: #1a1a1a; color: #FFFFFF; border: 1px solid #383838; border-radius: 6px; padding: 8px;")
        h_layout.addWidget(self.hosts_edit)

        hosts_btn_row = QHBoxLayout()
        reload_hosts_btn = QPushButton("🔄 Reload File")
        reload_hosts_btn.clicked.connect(self.load_hosts_file)
        hosts_btn_row.addWidget(reload_hosts_btn)

        save_hosts_btn = QPushButton("💾 Save /etc/hosts (Elevated)")
        save_hosts_btn.setProperty("class", "PrimaryBtn")
        save_hosts_btn.clicked.connect(self.save_hosts_file)
        hosts_btn_row.addWidget(save_hosts_btn)
        hosts_btn_row.addStretch()

        h_layout.addLayout(hosts_btn_row)
        layout.addWidget(hosts_card)

        layout.addStretch()
        scroll.setWidget(container)
        main_layout.addWidget(scroll)

    def sync_live_network_state(self):
        """Phase 4.2: Structured nmcli polling for real-time connection status"""
        interfaces = []
        active_conn = None
        active_iface = None

        try:
            cmd = ["nmcli", "-t", "-f", "DEVICE,TYPE,STATE,CONNECTION", "device"]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=2)
            for line in result.stdout.strip().splitlines():
                if not line:
                    continue
                parts = line.split(":")
                if len(parts) >= 4:
                    item = {
                        "device": parts[0],
                        "type": parts[1],
                        "state": parts[2],
                        "connection": parts[3] if parts[3] else "Disconnected"
                    }
                    interfaces.append(item)
                    if parts[2] == "connected" and parts[0] != "lo" and not active_conn:
                        active_conn = parts[3]
                        active_iface = parts[0]
        except Exception:
            pass

        # Fallback to ip link / psutil if nmcli fails
        if not interfaces:
            try:
                res = subprocess.run(["ip", "-brief", "addr"], capture_output=True, text=True, timeout=2)
                for line in res.stdout.splitlines():
                    parts = line.split()
                    if len(parts) >= 2:
                        interfaces.append({
                            "device": parts[0],
                            "type": "loopback" if parts[0] == "lo" else "ethernet",
                            "state": parts[1].lower(),
                            "connection": parts[2] if len(parts) > 2 else "No IP"
                        })
                        if parts[1].lower() == "up" and parts[0] != "lo" and not active_conn:
                            active_conn = parts[0]
                            active_iface = parts[0]
            except Exception:
                pass

        # Update Hero Banner
        if active_conn:
            ip_addr = "DHCP"
            try:
                res = subprocess.run(["nmcli", "-t", "-f", "IP4.ADDRESS", "device", "show", active_iface], capture_output=True, text=True, timeout=2)
                for line in res.stdout.splitlines():
                    if "IP4.ADDRESS" in line:
                        ip_addr = line.split(":", 1)[1]
                        break
            except Exception:
                pass

            self.hero_title.setText(f"Connected to {active_conn}")
            self.hero_subtitle.setText(f"Interface: {active_iface} | IPv4: {ip_addr} | Internet Access")
            self.hero_status_badge.setText("Connected")
            self.hero_status_badge.setStyleSheet("background-color: #141418; color: #F97316; border: 1px solid #F97316; border-radius: 6px; padding: 6px 14px; font-weight: bold;")
        else:
            self.hero_title.setText("Not connected")
            self.hero_subtitle.setText("No active network adapter connected to the internet")
            self.hero_status_badge.setText("Disconnected")
            self.hero_status_badge.setStyleSheet("background-color: #40181b; color: #FF5252; border: 1px solid #FF5252; border-radius: 6px; padding: 6px 14px; font-weight: bold;")

        # Update Interfaces Table
        self.if_table.setRowCount(0)
        curr_combo_sel = self.mac_iface_combo.currentText()
        ifaces_for_mac = []

        for iface in interfaces:
            row = self.if_table.rowCount()
            self.if_table.insertRow(row)
            self.if_table.setItem(row, 0, QTableWidgetItem(iface["device"]))
            self.if_table.setItem(row, 1, QTableWidgetItem(iface["type"]))
            self.if_table.setItem(row, 2, QTableWidgetItem(iface["state"]))
            self.if_table.setItem(row, 3, QTableWidgetItem(iface["connection"]))

            if iface["device"] != "lo":
                ifaces_for_mac.append(iface["device"])

        # Populate mac iface combo if changed
        if ifaces_for_mac:
            self.mac_iface_combo.blockSignals(True)
            self.mac_iface_combo.clear()
            self.mac_iface_combo.addItems(ifaces_for_mac)
            if curr_combo_sel in ifaces_for_mac:
                self.mac_iface_combo.setCurrentText(curr_combo_sel)
            self.mac_iface_combo.blockSignals(False)

    def refresh_mac_info(self):
        iface = self.mac_iface_combo.currentText() or "eth0"
        mac_line = "No MAC available"
        try:
            res = subprocess.run(["macchanger", "-s", iface], capture_output=True, text=True, timeout=2)
            for line in res.stdout.splitlines():
                if "Current MAC:" in line:
                    mac_line = line.strip()
                    break
        except Exception:
            pass
        
        # Update subtitle inside SettingsCard
        sub_lbl = self.mac_card.findChild(QLabel, "CardSubtitle")
        if sub_lbl:
            sub_lbl.setText(f"Interface {iface} — {mac_line}")

    def randomize_mac(self):
        iface = self.mac_iface_combo.currentText()
        if not iface:
            return
        cmd = (
            f"ip link set {iface} down && "
            f"macchanger -r {iface} && "
            f"ip link set {iface} up && "
            f"echo '[+] MAC address successfully randomized for {iface}.'"
        )
        self.terminal.run_command(cmd, elevated=True, on_complete=lambda _: self.refresh_mac_info(), reason=f"Randomize MAC on {iface}")

    def restore_permanent_mac(self):
        iface = self.mac_iface_combo.currentText()
        if not iface:
            return
        cmd = (
            f"ip link set {iface} down && "
            f"macchanger -p {iface} && "
            f"ip link set {iface} up && "
            f"echo '[+] Restored permanent hardware MAC on {iface}.'"
        )
        self.terminal.run_command(cmd, elevated=True, on_complete=lambda _: self.refresh_mac_info(), reason=f"Restore Permanent MAC on {iface}")

    def toggle_wifi_radio(self, state: bool):
        val = "on" if state else "off"
        cmd = f"nmcli radio wifi {val} && echo '[+] Wi-Fi radio set to {val}'"
        self.terminal.run_command(cmd, elevated=False, reason="Toggle Wi-Fi Radio")

    def scan_wifi_networks(self):
        self.wifi_table.setRowCount(0)
        try:
            res = subprocess.run(
                ["nmcli", "-t", "-f", "SSID,SIGNAL,SECURITY", "dev", "wifi", "list"],
                capture_output=True, text=True, timeout=10
            )
            for line in res.stdout.splitlines():
                parts = line.split(":")
                if parts and parts[0]:
                    ssid = parts[0]
                    signal = parts[1] + "%" if len(parts) > 1 else ""
                    sec = parts[2] if len(parts) > 2 else "Open"
                    
                    row = self.wifi_table.rowCount()
                    self.wifi_table.insertRow(row)
                    self.wifi_table.setItem(row, 0, QTableWidgetItem(ssid))
                    self.wifi_table.setItem(row, 1, QTableWidgetItem(signal))
                    self.wifi_table.setItem(row, 2, QTableWidgetItem(sec))

                    conn_btn = QPushButton("Connect")
                    conn_btn.clicked.connect(lambda _, s=ssid: self.connect_to_wifi(s))
                    self.wifi_table.setCellWidget(row, 3, conn_btn)
        except Exception as e:
            self.terminal.append_error(f"Wi-Fi scan failed: {e}")

    def connect_to_wifi(self, ssid: str):
        pwd, ok = QInputDialog.getText(
            self, f"Connect to {ssid}",
            f"Enter Wi-Fi Password for '{ssid}' (leave empty if open):",
            QLineEdit.EchoMode.Password
        )
        if ok:
            if pwd:
                cmd = f"nmcli dev wifi connect '{ssid}' password '{pwd}'"
            else:
                cmd = f"nmcli dev wifi connect '{ssid}'"
            self.terminal.run_command(cmd, elevated=False, reason=f"Connect to Wi-Fi {ssid}")

    def on_dns_preset_changed(self):
        choice = self.dns_combo.currentText()
        if choice in DNS_PRESETS:
            d1, d2 = DNS_PRESETS[choice]
            self.dns1_input.setText(d1)
            self.dns2_input.setText(d2)

    def apply_dns_settings(self):
        d1 = self.dns1_input.text().strip()
        d2 = self.dns2_input.text().strip()
        if not d1:
            QMessageBox.warning(self, "Invalid DNS", "Primary DNS cannot be empty.")
            return

        cmd = (
            f"cp /etc/resolv.conf /etc/resolv.conf.bak 2>/dev/null || true; "
            f"printf 'nameserver {d1}\\nnameserver {d2}\\n' > /etc/resolv.conf; "
            f"echo '[+] DNS configured: Primary={d1}, Secondary={d2}'"
        )
        self.terminal.run_command(cmd, elevated=True, reason="Apply System DNS Configuration")

    def flush_dns_cache(self):
        cmd = (
            "which systemd-resolve >/dev/null 2>&1 && systemd-resolve --flush-caches || true; "
            "which resolvectl >/dev/null 2>&1 && resolvectl flush-caches || true; "
            "echo '[+] DNS resolver caches flushed.'"
        )
        self.terminal.run_command(cmd, elevated=True, reason="Flush DNS Caches")

    def load_hosts_file(self):
        if os.path.exists("/etc/hosts"):
            try:
                with open("/etc/hosts", "r") as f:
                    self.hosts_edit.setText(f.read())
            except Exception as e:
                self.hosts_edit.setText(f"# Error reading /etc/hosts: {e}")

    def save_hosts_file(self):
        content = self.hosts_edit.toPlainText()
        tmp_path = "/tmp/kali_hosts_edit.tmp"
        try:
            with open(tmp_path, "w") as f:
                f.write(content)
            cmd = (
                f"cp /etc/hosts /etc/hosts.bak && "
                f"mv {tmp_path} /etc/hosts && "
                f"chmod 644 /etc/hosts && "
                f"echo '[+] /etc/hosts saved successfully (Backup: /etc/hosts.bak).'"
            )
            self.terminal.run_command(cmd, elevated=True, reason="Save /etc/hosts File")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to stage hosts file: {e}")
