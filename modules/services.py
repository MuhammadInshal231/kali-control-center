"""
Kali Linux Control Center - System Services Manager Module (v4.0)
Start, stop, restart, enable, and disable essential Kali Linux daemons
(SSH, Apache2, MariaDB, PostgreSQL, Bluetooth, Tor, Docker, NetworkManager) with StyledTableWidget.
"""

import subprocess
import os
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidgetItem, QFrame, QScrollArea
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QFont
from theme import StyledTableWidget

ESSENTIAL_SERVICES = [
    ("ssh", "OpenSSH Server", "Secure remote shell and file transfer"),
    ("apache2", "Apache Web Server", "HTTP / HTTPS web server"),
    ("mariadb", "MariaDB / MySQL", "Relational database server"),
    ("postgresql", "PostgreSQL Server", "Database required by Metasploit and tools"),
    ("bluetooth", "Bluetooth Daemon", "Wireless peripheral controller"),
    ("NetworkManager", "Network Manager", "Handles Wi-Fi, Ethernet, and VPN interfaces"),
    ("tor", "Tor Anonymity Router", "Onion proxy routing service"),
    ("docker", "Docker Engine", "Containerization daemon"),
    ("openvpn", "OpenVPN Service", "Virtual Private Network service"),
    ("ufw", "Uncomplicated Firewall", "Firewall packet filtering manager"),
]

class ServicesTab(QWidget):
    def __init__(self, terminal_dock, parent=None):
        super().__init__(parent)
        self.terminal = terminal_dock
        self.init_ui()

        self.poll_timer = QTimer(self)
        self.poll_timer.setInterval(5000)
        self.poll_timer.timeout.connect(self.refresh_services)
        self.poll_timer.start()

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
        title = QLabel("🔧 System Services & Daemons Controller")
        title.setFont(QFont("Cantarell, sans-serif", 16, QFont.Weight.Bold))
        title.setStyleSheet("color: #00ff88;")

        desc = QLabel("Start, stop, and configure automatic boot behaviors for penetration testing & networking services.")
        desc.setStyleSheet("color: #8b949e; font-size: 12px;")
        hdr_layout.addWidget(title)
        hdr_layout.addWidget(desc)
        layout.addWidget(hdr_frame)

        # 2. Main Services Card with StyledTableWidget
        card = QFrame()
        card.setStyleSheet("""
            QFrame {
                background-color: #161b24;
                border: 1px solid #273142;
                border-radius: 10px;
                padding: 16px;
            }
        """)
        c_layout = QVBoxLayout(card)
        c_layout.setSpacing(14)

        btn_row = QHBoxLayout()
        ref_btn = QPushButton("🔄 Refresh Status")
        ref_btn.clicked.connect(self.refresh_services)
        btn_row.addWidget(ref_btn)
        btn_row.addStretch()

        c_layout.addLayout(btn_row)

        self.table = StyledTableWidget()
        self.table.configure_columns(
            ["Service Daemon", "Description", "Status", "Control Actions"],
            stretch_cols=[1],
            content_cols=[0, 2, 3]
        )
        self.table.setMinimumHeight(450)
        c_layout.addWidget(self.table)

        layout.addWidget(card)
        layout.addStretch()

        scroll.setWidget(container)
        main_layout.addWidget(scroll)

        self.refresh_services()

    def is_service_running(self, srv_name: str) -> bool:
        if os.path.exists("/run/systemd/system"):
            try:
                res = subprocess.run(["systemctl", "is-active", srv_name], capture_output=True, text=True, timeout=2)
                if res.stdout.strip() == "active":
                    return True
            except Exception:
                pass

        try:
            res = subprocess.run(["service", srv_name, "status"], capture_output=True, text=True, timeout=2)
            out = (res.stdout + res.stderr).lower()
            return "is running" in out or "active (running)" in out
        except Exception:
            return False

    def refresh_services(self):
        self.table.setRowCount(0)

        for srv_id, srv_name, desc in ESSENTIAL_SERVICES:
            is_active = self.is_service_running(srv_id)

            row = self.table.rowCount()
            self.table.insertRow(row)

            self.table.setItem(row, 0, QTableWidgetItem(f"{srv_name} ({srv_id})"))
            self.table.setItem(row, 1, QTableWidgetItem(desc))

            status_item = QTableWidgetItem("● Active (Running)" if is_active else "○ Inactive (Stopped)")
            status_item.setForeground(Qt.GlobalColor.green if is_active else Qt.GlobalColor.gray)
            self.table.setItem(row, 2, status_item)

            act_widget = QWidget()
            act_layout = QHBoxLayout(act_widget)
            act_layout.setContentsMargins(4, 2, 4, 2)
            act_layout.setSpacing(6)

            toggle_btn = QPushButton("Stop" if is_active else "Start")
            if is_active:
                toggle_btn.setStyleSheet("background-color: #3b1114; border: 1px solid #f85149; color: #f85149;")
            else:
                toggle_btn.setStyleSheet("background-color: #0c3323; border: 1px solid #00ff88; color: #00ff88;")
            toggle_btn.clicked.connect(lambda _, s=srv_id, a=is_active: self.toggle_service(s, a))
            act_layout.addWidget(toggle_btn)

            restart_btn = QPushButton("Restart")
            restart_btn.clicked.connect(lambda _, s=srv_id: self.restart_service(s))
            act_layout.addWidget(restart_btn)

            enable_btn = QPushButton("Enable Boot")
            enable_btn.clicked.connect(lambda _, s=srv_id: self.enable_service_boot(s))
            act_layout.addWidget(enable_btn)

            self.table.setCellWidget(row, 3, act_widget)

    def toggle_service(self, srv: str, is_currently_active: bool):
        action = "stop" if is_currently_active else "start"
        cmd = f"which systemctl >/dev/null 2>&1 && systemctl {action} {srv} 2>/dev/null || service {srv} {action}"
        self.terminal.run_command(cmd, elevated=True, on_complete=lambda _: self.refresh_services(), reason=f"{action.capitalize()} Service {srv}")

    def restart_service(self, srv: str):
        cmd = f"which systemctl >/dev/null 2>&1 && systemctl restart {srv} 2>/dev/null || service {srv} restart"
        self.terminal.run_command(cmd, elevated=True, on_complete=lambda _: self.refresh_services(), reason=f"Restart Service {srv}")

    def enable_service_boot(self, srv: str):
        cmd = f"which systemctl >/dev/null 2>&1 && systemctl enable {srv} || update-rc.d {srv} defaults"
        self.terminal.run_command(cmd, elevated=True, on_complete=lambda _: self.refresh_services(), reason=f"Enable Service {srv} on Boot")
