"""
Kali Linux Control Center - Security, Firewall, Ports & Logs Module (v4.0)
UFW Firewall toggles, listening sockets/open ports inspector (ss -tuln),
and multi-channel live system/auth/kernel log streamer with StyledTableWidget.
"""

import subprocess
import os
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QTableWidgetItem, QFrame, QScrollArea, QTabWidget,
    QTextEdit, QInputDialog, QMessageBox
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from theme import StyledTableWidget

class SecurityTab(QWidget):
    def __init__(self, terminal_dock, parent=None):
        super().__init__(parent)
        self.terminal = terminal_dock
        self.init_ui()
        self.refresh_firewall_status()
        self.refresh_open_ports()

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
        title = QLabel("🛡️ Security Center: Firewall, Ports & System Logs")
        title.setFont(QFont("Cantarell, sans-serif", 16, QFont.Weight.Bold))
        title.setStyleSheet("color: #00ff88;")

        desc = QLabel("Audit local network attack surface, manage packet filtering rules, and inspect security logs.")
        desc.setStyleSheet("color: #8b949e; font-size: 12px;")
        hdr_layout.addWidget(title)
        hdr_layout.addWidget(desc)
        layout.addWidget(hdr_frame)

        # 2. UFW Firewall Card
        fw_card = QFrame()
        fw_card.setStyleSheet("""
            QFrame {
                background-color: #161b24;
                border: 1px solid #273142;
                border-radius: 10px;
                padding: 16px;
            }
        """)
        f_layout = QVBoxLayout(fw_card)
        f_layout.setSpacing(12)

        f_hdr = QHBoxLayout()
        f_title = QLabel("🔥 UFW (Uncomplicated Firewall) Status")
        f_title.setFont(QFont("Cantarell, sans-serif", 13, QFont.Weight.Bold))
        f_title.setStyleSheet("color: #f0f6fc;")
        f_hdr.addWidget(f_title)
        f_hdr.addStretch()

        self.fw_status_badge = QLabel("Status: Detecting...")
        self.fw_status_badge.setFont(QFont("Cantarell, sans-serif", 11, QFont.Weight.Bold))
        self.fw_status_badge.setStyleSheet("color: #8b949e;")
        f_hdr.addWidget(self.fw_status_badge)
        f_layout.addLayout(f_hdr)

        f_btn_row = QHBoxLayout()
        self.fw_enable_btn = QPushButton("Enable Firewall")
        self.fw_enable_btn.setStyleSheet("background-color: #0c3323; border: 1px solid #00ff88; color: #00ff88;")
        self.fw_enable_btn.clicked.connect(lambda: self.toggle_firewall(True))
        f_btn_row.addWidget(self.fw_enable_btn)

        self.fw_disable_btn = QPushButton("Disable Firewall")
        self.fw_disable_btn.setStyleSheet("background-color: #3b1114; border: 1px solid #f85149; color: #f85149;")
        self.fw_disable_btn.clicked.connect(lambda: self.toggle_firewall(False))
        f_btn_row.addWidget(self.fw_disable_btn)

        allow_port_btn = QPushButton("➕ Allow Port / Service")
        allow_port_btn.clicked.connect(self.prompt_allow_port)
        f_btn_row.addWidget(allow_port_btn)

        ref_fw_btn = QPushButton("🔄 Refresh Rules")
        ref_fw_btn.clicked.connect(self.refresh_firewall_status)
        f_btn_row.addWidget(ref_fw_btn)
        f_btn_row.addStretch()

        f_layout.addLayout(f_btn_row)

        self.fw_rules_view = QTextEdit()
        self.fw_rules_view.setReadOnly(True)
        self.fw_rules_view.setFont(QFont("Hack, Courier, monospace", 10))
        self.fw_rules_view.setFixedHeight(110)
        self.fw_rules_view.setStyleSheet("background-color: #0a0e14; border: 1px solid #232c3b; color: #00ff88;")
        f_layout.addWidget(self.fw_rules_view)

        layout.addWidget(fw_card)

        # 3. Open Listening Ports Card with StyledTableWidget
        ports_card = QFrame()
        ports_card.setStyleSheet("""
            QFrame {
                background-color: #161b24;
                border: 1px solid #273142;
                border-radius: 10px;
                padding: 16px;
            }
        """)
        p_layout = QVBoxLayout(ports_card)
        p_layout.setSpacing(12)

        p_hdr = QHBoxLayout()
        p_title = QLabel("🚪 Active Open Listening Sockets & Ports (ss -tuln)")
        p_title.setFont(QFont("Cantarell, sans-serif", 13, QFont.Weight.Bold))
        p_title.setStyleSheet("color: #f0f6fc;")
        p_hdr.addWidget(p_title)
        p_hdr.addStretch()

        ref_ports_btn = QPushButton("🔄 Scan Open Ports")
        ref_ports_btn.clicked.connect(self.refresh_open_ports)
        p_hdr.addWidget(ref_ports_btn)
        p_layout.addLayout(p_hdr)

        self.ports_table = StyledTableWidget()
        self.ports_table.configure_columns(["Protocol", "Bind Address", "Port", "State"])
        self.ports_table.setFixedHeight(160)
        p_layout.addWidget(self.ports_table)

        layout.addWidget(ports_card)

        # 4. Multi-Channel System Logs Viewer Card
        logs_card = QFrame()
        logs_card.setStyleSheet("""
            QFrame {
                background-color: #161b24;
                border: 1px solid #273142;
                border-radius: 10px;
                padding: 16px;
            }
        """)
        l_layout = QVBoxLayout(logs_card)
        l_layout.setSpacing(12)

        l_hdr = QHBoxLayout()
        l_title = QLabel("📜 Live Security & System Logs Viewer")
        l_title.setFont(QFont("Cantarell, sans-serif", 13, QFont.Weight.Bold))
        l_title.setStyleSheet("color: #f0f6fc;")
        l_hdr.addWidget(l_title)
        l_hdr.addStretch()

        self.log_filter_in = QLineEdit()
        self.log_filter_in.setPlaceholderText("Filter logs by keyword...")
        self.log_filter_in.textChanged.connect(self.filter_current_logs)
        l_hdr.addWidget(self.log_filter_in)

        fetch_logs_btn = QPushButton("🔄 Fetch Recent Logs")
        fetch_logs_btn.clicked.connect(self.fetch_all_logs)
        l_hdr.addWidget(fetch_logs_btn)
        l_layout.addLayout(l_hdr)

        self.log_tabs = QTabWidget()
        self.log_tabs.setStyleSheet("""
            QTabWidget::pane { border: 1px solid #273142; background: #0a0e14; border-radius: 6px; }
            QTabBar::tab { background: #161b24; color: #8b949e; padding: 6px 14px; border-radius: 4px; margin-right: 4px; }
            QTabBar::tab:selected { background: #1c2636; color: #00ff88; font-weight: bold; }
        """)

        self.sys_log_view = self._create_log_text_view()
        self.auth_log_view = self._create_log_text_view()
        self.kern_log_view = self._create_log_text_view()

        self.log_tabs.addTab(self.sys_log_view, "System Logs (journalctl)")
        self.log_tabs.addTab(self.auth_log_view, "Authentication Logs (/var/log/auth.log)")
        self.log_tabs.addTab(self.kern_log_view, "Kernel Logs (dmesg)")

        l_layout.addWidget(self.log_tabs)
        layout.addWidget(logs_card)

        layout.addStretch()
        scroll.setWidget(container)
        main_layout.addWidget(scroll)

        self.fetch_all_logs()

    def _create_log_text_view(self):
        tv = QTextEdit()
        tv.setReadOnly(True)
        tv.setFont(QFont("Hack, Courier, monospace", 10))
        tv.setMinimumHeight(200)
        tv.setStyleSheet("background-color: #06090e; border: none; color: #f0f6fc; padding: 8px;")
        return tv

    def refresh_firewall_status(self):
        try:
            res = subprocess.run(["ufw", "status", "verbose"], capture_output=True, text=True, timeout=3)
            out = res.stdout
            if "Status: active" in out:
                self.fw_status_badge.setText("Status: ACTIVE (Protected)")
                self.fw_status_badge.setStyleSheet("color: #00ff88;")
            else:
                self.fw_status_badge.setText("Status: INACTIVE (Firewall Disabled)")
                self.fw_status_badge.setStyleSheet("color: #f85149;")
            self.fw_rules_view.setText(out if out else "UFW status output empty.")
        except Exception:
            self.fw_status_badge.setText("Status: UFW Not Running")
            self.fw_rules_view.setText("Run 'Enable Firewall' to activate packet filtering.")

    def toggle_firewall(self, enable: bool):
        action = "enable" if enable else "disable"
        cmd = f"ufw --force {action} && ufw status verbose"
        self.terminal.run_command(cmd, elevated=True, on_complete=lambda _: self.refresh_firewall_status(), reason=f"{action.capitalize()} UFW Firewall")

    def prompt_allow_port(self):
        port, ok = QInputDialog.getText(self, "Allow Port", "Enter port number or service to allow (e.g. 22, 80/tcp, 443):")
        if ok and port:
            cmd = f"ufw allow {port} && ufw status verbose"
            self.terminal.run_command(cmd, elevated=True, on_complete=lambda _: self.refresh_firewall_status(), reason=f"Allow Port {port}")

    def refresh_open_ports(self):
        self.ports_table.setRowCount(0)
        try:
            res = subprocess.run(["ss", "-tuln"], capture_output=True, text=True, timeout=5)
            lines = res.stdout.splitlines()
            if len(lines) > 1:
                for line in lines[1:]:
                    parts = line.split()
                    if len(parts) >= 5:
                        proto = parts[0].upper()
                        state = parts[1]
                        local = parts[4]
                        
                        port = local.rsplit(":", 1)[-1] if ":" in local else "?"
                        bind_ip = local.rsplit(":", 1)[0] if ":" in local else local

                        row = self.ports_table.rowCount()
                        self.ports_table.insertRow(row)
                        self.ports_table.setItem(row, 0, QTableWidgetItem(proto))
                        self.ports_table.setItem(row, 1, QTableWidgetItem(bind_ip))
                        self.ports_table.setItem(row, 2, QTableWidgetItem(port))
                        self.ports_table.setItem(row, 3, QTableWidgetItem(state))
        except Exception:
            pass

    def fetch_all_logs(self):
        try:
            res = subprocess.run(["journalctl", "-n", "60", "--no-pager"], capture_output=True, text=True, timeout=3)
            self._full_sys_logs = res.stdout
            self.sys_log_view.setText(res.stdout)
        except Exception:
            self.sys_log_view.setText("No systemd journal available.")

        auth_content = ""
        for path in ["/var/log/auth.log", "/var/log/secure"]:
            if os.path.exists(path):
                try:
                    with open(path, "r", errors="replace") as f:
                        lines = f.readlines()[-60:]
                        auth_content = "".join(lines)
                        break
                except Exception:
                    pass
        if not auth_content:
            auth_content = "Auth log requires elevated permissions or file empty. Read via elevated command if needed."
        self._full_auth_logs = auth_content
        self.auth_log_view.setText(auth_content)

        try:
            res = subprocess.run(["dmesg"], capture_output=True, text=True, timeout=3)
            lines = res.stdout.splitlines()[-60:]
            self._full_kern_logs = "\n".join(lines)
            self.kern_log_view.setText(self._full_kern_logs)
        except Exception:
            self.kern_log_view.setText("Dmesg requires elevated permissions.")

    def filter_current_logs(self, query: str):
        query = query.strip().lower()
        if not query:
            self.sys_log_view.setText(getattr(self, "_full_sys_logs", ""))
            self.auth_log_view.setText(getattr(self, "_full_auth_logs", ""))
            self.kern_log_view.setText(getattr(self, "_full_kern_logs", ""))
            return

        def filter_text(full_text):
            return "\n".join(line for line in full_text.splitlines() if query in line.lower())

        if hasattr(self, "_full_sys_logs"):
            self.sys_log_view.setText(filter_text(self._full_sys_logs))
        if hasattr(self, "_full_auth_logs"):
            self.auth_log_view.setText(filter_text(self._full_auth_logs))
        if hasattr(self, "_full_kern_logs"):
            self.kern_log_view.setText(filter_text(self._full_kern_logs))
