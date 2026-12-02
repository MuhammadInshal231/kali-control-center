"""
Kali Linux Control Center - Pentest Tools Hub & Payload Server Module (v4.0)
Top 10 Kali Essentials, rockyou.txt Wordlist Unpacker,
1-Click Python HTTP Payload Server, and package manager.
"""

import os
import shutil
import subprocess
import psutil
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QTableWidgetItem, QFrame, QScrollArea, QComboBox,
    QMessageBox, QFileDialog, QApplication
)
from PyQt6.QtCore import Qt, QProcess
from PyQt6.QtGui import QFont
from theme import StyledTableWidget

KALI_TOOL_SETS = {
    "⭐ Top 10 Kali Essentials": [
        ("nmap", "nmap", "Network exploration tool and security scanner"),
        ("wireshark", "wireshark", "Network traffic analyzer and packet sniffer"),
        ("burpsuite", "burpsuite", "Interactive HTTP/Web vulnerability testing platform"),
        ("metasploit-framework", "msfconsole", "World's most used penetration testing framework"),
        ("john", "john", "John the Ripper password cracker"),
        ("aircrack-ng", "aircrack-ng", "802.11 WEP and WPA-PSK keys cracking suite"),
        ("sqlmap", "sqlmap", "Automatic SQL injection and database takeover tool"),
        ("hydra", "hydra", "Fast and flexible network login brute-forcing tool"),
        ("ghidra", "ghidra", "NSA software reverse engineering framework"),
        ("gobuster", "gobuster", "High-speed directory, DNS, and vhost busting tool"),
    ],
    "🌐 Web Applications & Busting": [
        ("ffuf", "ffuf", "Fast web fuzzer written in Go"),
        ("nikto", "nikto", "Web server vulnerability scanner"),
        ("wpscan", "wpscan", "WordPress security scanner"),
        ("dirb", "dirb", "Web content scanner"),
        ("zaproxy", "zaproxy", "OWASP Zed Attack Proxy"),
    ],
    "📡 Wireless & Wi-Fi Testing": [
        ("wifite", "wifite", "Automated wireless auditor"),
        ("kismet", "kismet", "Wireless network detector and sniffer"),
        ("reaver", "reaver", "Brute force attack tool against Wifi Protected Setup"),
        ("macchanger", "macchanger", "Utility for manipulating MAC addresses"),
    ],
    "🔑 Password Cracking & Wordlists": [
        ("hashcat", "hashcat", "World's fastest and most advanced password recovery utility"),
        ("wordlists", "wordlists", "Kali standard wordlists collection"),
        ("crunch", "crunch", "Custom wordlist generator"),
        ("medusa", "medusa", "Speedy, parallel, and modular login brute-forcer"),
    ],
    "🔍 Information Gathering & OSINT": [
        ("amass", "amass", "In-depth Attack Surface Mapping and Asset Discovery"),
        ("theharvester", "theHarvester", "E-mail, subdomain and people search engine"),
        ("dnsrecon", "dnsrecon", "DNS Enumeration and scanning script"),
        ("sublist3r", "sublist3r", "Fast subdomain discovery tool"),
        ("whois", "whois", "Intelligent WHOIS client"),
    ]
}

class ToolsHubTab(QWidget):
    def __init__(self, terminal_dock, parent=None):
        super().__init__(parent)
        self.terminal = terminal_dock
        self.payload_server_proc = None
        self.init_ui()
        self.populate_category_tools()
        self.check_wordlist_status()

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
        title = QLabel("📦 Pentest Tools Hub, Payload Server & Wordlists")
        title.setFont(QFont("Cantarell, sans-serif", 16, QFont.Weight.Bold))
        title.setStyleSheet("color: #00ff88;")

        desc = QLabel("Discover & manage Kali tools, quick 1-click Python HTTP staging server, and rockyou wordlist unpacker.")
        desc.setStyleSheet("color: #8b949e; font-size: 12px;")
        hdr_layout.addWidget(title)
        hdr_layout.addWidget(desc)
        layout.addWidget(hdr_frame)

        # 2. Pentest Quick Utilities (Payload Server & Wordlist Unpacker)
        util_grid = QHBoxLayout()
        util_grid.setSpacing(14)

        # 2a. Wordlist Unpacker Card
        wl_card = QFrame()
        wl_card.setStyleSheet("""
            QFrame {
                background-color: #161b24;
                border: 1px solid #273142;
                border-radius: 10px;
                padding: 14px;
            }
        """)
        wl_layout = QVBoxLayout(wl_card)
        wl_layout.setSpacing(10)

        wl_title = QLabel("🔑 Standard Wordlists (rockyou.txt)")
        wl_title.setFont(QFont("Cantarell, sans-serif", 12, QFont.Weight.Bold))
        wl_title.setStyleSheet("color: #f0f6fc;")
        wl_layout.addWidget(wl_title)

        self.wl_status_lbl = QLabel("Status: Checking /usr/share/wordlists...")
        self.wl_status_lbl.setStyleSheet("color: #8b949e; font-size: 11px;")
        wl_layout.addWidget(self.wl_status_lbl)

        self.unpack_btn = QPushButton("📦 Unpack rockyou.txt.gz")
        self.unpack_btn.setStyleSheet("""
            QPushButton {
                background-color: #1a2f44;
                border: 1px solid #1f8eed;
                color: #38bdf8;
                font-weight: bold;
            }
            QPushButton:hover { background-color: #24415e; color: #fff; }
        """)
        self.unpack_btn.clicked.connect(self.unpack_rockyou)
        wl_layout.addWidget(self.unpack_btn)
        wl_layout.addStretch()

        util_grid.addWidget(wl_card)

        # 2b. 1-Click HTTP Payload Server Card
        srv_card = QFrame()
        srv_card.setStyleSheet("""
            QFrame {
                background-color: #161b24;
                border: 1px solid #273142;
                border-radius: 10px;
                padding: 14px;
            }
        """)
        s_layout = QVBoxLayout(srv_card)
        s_layout.setSpacing(10)

        s_title = QLabel("🚀 1-Click HTTP Staging / Payload Server")
        s_title.setFont(QFont("Cantarell, sans-serif", 12, QFont.Weight.Bold))
        s_title.setStyleSheet("color: #f0f6fc;")
        s_layout.addWidget(s_title)

        s_row = QHBoxLayout()
        self.srv_dir_in = QLineEdit(os.path.expanduser("~/"))
        s_row.addWidget(self.srv_dir_in)

        browse_dir_btn = QPushButton("Browse...")
        browse_dir_btn.clicked.connect(self.browse_payload_dir)
        s_row.addWidget(browse_dir_btn)

        self.srv_port_in = QLineEdit("8000")
        self.srv_port_in.setFixedWidth(65)
        s_row.addWidget(self.srv_port_in)

        s_layout.addLayout(s_row)

        srv_action_row = QHBoxLayout()
        self.srv_toggle_btn = QPushButton("▶ Start Server")
        self.srv_toggle_btn.setStyleSheet("""
            QPushButton {
                background-color: #0c3323;
                border: 1px solid #00ff88;
                color: #00ff88;
                font-weight: bold;
            }
            QPushButton:hover { background-color: #124d35; color: #fff; }
        """)
        self.srv_toggle_btn.clicked.connect(self.toggle_payload_server)
        srv_action_row.addWidget(self.srv_toggle_btn)

        self.srv_url_lbl = QLabel("Server stopped")
        self.srv_url_lbl.setStyleSheet("color: #8b949e; font-family: monospace; font-size: 11px;")
        srv_action_row.addWidget(self.srv_url_lbl)
        srv_action_row.addStretch()

        s_layout.addLayout(srv_action_row)
        util_grid.addWidget(srv_card)

        layout.addLayout(util_grid)

        # 3. Category Selector & Quick Search Card
        ctrl_card = QFrame()
        ctrl_card.setStyleSheet("""
            QFrame {
                background-color: #161b24;
                border: 1px solid #273142;
                border-radius: 10px;
                padding: 14px;
            }
        """)
        c_layout = QVBoxLayout(ctrl_card)
        c_layout.setSpacing(10)

        ctrl_row = QHBoxLayout()
        ctrl_row.addWidget(QLabel("Category:"))
        self.cat_combo = QComboBox()
        self.cat_combo.addItems(list(KALI_TOOL_SETS.keys()))
        self.cat_combo.currentIndexChanged.connect(self.populate_category_tools)
        ctrl_row.addWidget(self.cat_combo)

        ctrl_row.addSpacing(20)
        ctrl_row.addWidget(QLabel("Search Any Package:"))
        self.search_in = QLineEdit()
        self.search_in.setPlaceholderText("e.g. gobuster, gdb, radare2...")
        self.search_in.returnPressed.connect(self.search_repo_package)
        ctrl_row.addWidget(self.search_in)

        search_btn = QPushButton("🔍 Find & Install")
        search_btn.setStyleSheet("""
            QPushButton {
                background-color: #1a2f44;
                border: 1px solid #1f8eed;
                color: #38bdf8;
                font-weight: bold;
            }
            QPushButton:hover { background-color: #24415e; color: #fff; }
        """)
        search_btn.clicked.connect(self.search_repo_package)
        ctrl_row.addWidget(search_btn)

        c_layout.addLayout(ctrl_row)
        layout.addWidget(ctrl_card)

        # 4. Tools Table with StyledTableWidget
        table_card = QFrame()
        table_card.setStyleSheet("""
            QFrame {
                background-color: #161b24;
                border: 1px solid #273142;
                border-radius: 10px;
                padding: 14px;
            }
        """)
        t_layout = QVBoxLayout(table_card)

        self.table = StyledTableWidget()
        self.table.configure_columns(
            ["Package Name", "Description", "Installation Status", "Actions"],
            stretch_cols=[1],
            content_cols=[0, 2],
            fixed_actions_col=3,
            actions_width=190
        )
        self.table.setMinimumHeight(400)
        t_layout.addWidget(self.table)

        layout.addWidget(table_card)
        layout.addStretch()

        scroll.setWidget(container)
        main_layout.addWidget(scroll)

    def check_wordlist_status(self):
        txt_path = "/usr/share/wordlists/rockyou.txt"
        gz_path = "/usr/share/wordlists/rockyou.txt.gz"
        if os.path.exists(txt_path):
            size_mb = os.path.getsize(txt_path) // (1024 * 1024)
            self.wl_status_lbl.setText(f"✓ rockyou.txt unpacked & ready ({size_mb} MB)")
            self.wl_status_lbl.setStyleSheet("color: #00ff88; font-weight: bold;")
            self.unpack_btn.setEnabled(False)
            self.unpack_btn.setText("✓ Ready")
        elif os.path.exists(gz_path):
            self.wl_status_lbl.setText("rockyou.txt.gz found (compressed)")
            self.wl_status_lbl.setStyleSheet("color: #d29922;")
            self.unpack_btn.setEnabled(True)
        else:
            self.wl_status_lbl.setText("Wordlist package not installed.")
            self.unpack_btn.setText("Install wordlists")
            self.unpack_btn.setEnabled(True)

    def unpack_rockyou(self):
        txt_path = "/usr/share/wordlists/rockyou.txt"
        gz_path = "/usr/share/wordlists/rockyou.txt.gz"
        if not os.path.exists(gz_path):
            self.terminal.run_command("apt install -y wordlists", elevated=True, on_complete=lambda _: self.check_wordlist_status(), reason="Install Kali Wordlists")
            return

        cmd = f"gzip -d -k {gz_path} && chmod 644 {txt_path} && echo '[+] rockyou.txt unpacked successfully!'"
        self.terminal.run_command(cmd, elevated=True, on_complete=lambda _: self.check_wordlist_status(), reason="Unpack rockyou.txt Wordlist")

    def browse_payload_dir(self):
        d = QFileDialog.getExistingDirectory(self, "Select Payload Directory", self.srv_dir_in.text())
        if d:
            self.srv_dir_in.setText(d)

    def toggle_payload_server(self):
        if self.payload_server_proc and self.payload_server_proc.state() == QProcess.ProcessState.Running:
            self.payload_server_proc.terminate()
            self.payload_server_proc = None
            self.srv_toggle_btn.setText("▶ Start Server")
            self.srv_toggle_btn.setStyleSheet("background-color: #0c3323; border: 1px solid #00ff88; color: #00ff88;")
            self.srv_url_lbl.setText("Server stopped")
            self.srv_url_lbl.setStyleSheet("color: #8b949e;")
            self.terminal.append_info("HTTP Payload Server stopped.")
        else:
            folder = self.srv_dir_in.text().strip()
            port = self.srv_port_in.text().strip() or "8000"
            if not os.path.isdir(folder):
                QMessageBox.warning(self, "Invalid Directory", f"Directory does not exist:\n{folder}")
                return

            local_ip = "127.0.0.1"
            for iface, addrs in psutil.net_if_addrs().items():
                if iface != "lo":
                    for a in addrs:
                        if a.family.name == "AF_INET":
                            local_ip = a.address
                            break

            self.payload_server_proc = QProcess(self)
            self.payload_server_proc.setWorkingDirectory(folder)
            self.payload_server_proc.start("python3", ["-m", "http.server", port])

            url = f"http://{local_ip}:{port}"
            self.srv_toggle_btn.setText("⏹ Stop Server")
            self.srv_toggle_btn.setStyleSheet("background-color: #3b1114; border: 1px solid #f85149; color: #f85149;")
            self.srv_url_lbl.setText(f"Active: {url}")
            self.srv_url_lbl.setStyleSheet("color: #00ff88; font-weight: bold;")
            self.terminal.append_success(f"HTTP Payload Server started on {url} (Serving {folder})")

    def is_tool_installed(self, binary_name: str) -> bool:
        if shutil.which(binary_name) is not None:
            return True
        try:
            res = subprocess.run(["dpkg", "-s", binary_name], capture_output=True, text=True)
            return "Status: install ok installed" in res.stdout
        except Exception:
            return False

    def populate_category_tools(self):
        cat = self.cat_combo.currentText()
        tools = KALI_TOOL_SETS.get(cat, [])

        self.table.setRowCount(0)
        for pkg, bin_cmd, desc in tools:
            is_inst = self.is_tool_installed(bin_cmd)

            row = self.table.rowCount()
            self.table.insertRow(row)

            self.table.setItem(row, 0, QTableWidgetItem(pkg))
            self.table.setItem(row, 1, QTableWidgetItem(desc))

            status_item = QTableWidgetItem("✓ Installed" if is_inst else "○ Not Installed")
            status_item.setForeground(Qt.GlobalColor.green if is_inst else Qt.GlobalColor.gray)
            self.table.setItem(row, 2, status_item)

            act_widget = QWidget()
            act_layout = QHBoxLayout(act_widget)
            act_layout.setContentsMargins(4, 2, 4, 2)
            act_layout.setSpacing(6)

            if is_inst:
                reinstall_btn = QPushButton("Reinstall")
                reinstall_btn.clicked.connect(lambda _, p=pkg: self.install_package(p))
                act_layout.addWidget(reinstall_btn)

                remove_btn = QPushButton("Remove")
                remove_btn.setStyleSheet("background-color: #3b1114; border: 1px solid #f85149; color: #f85149;")
                remove_btn.clicked.connect(lambda _, p=pkg: self.remove_package(p))
                act_layout.addWidget(remove_btn)
            else:
                install_btn = QPushButton("➕ Install")
                install_btn.setStyleSheet("background-color: #0c3323; border: 1px solid #00ff88; color: #00ff88; font-weight: bold;")
                install_btn.clicked.connect(lambda _, p=pkg: self.install_package(p))
                act_layout.addWidget(install_btn)

            self.table.setCellWidget(row, 3, act_widget)

    def install_package(self, pkg_name: str):
        cmd = f"DEBIAN_FRONTEND=noninteractive apt install -y {pkg_name}"
        self.terminal.run_command(cmd, elevated=True, on_complete=lambda _: self.populate_category_tools(), reason=f"Install Package {pkg_name}")

    def remove_package(self, pkg_name: str):
        reply = QMessageBox.question(
            self, "Confirm Package Removal",
            f"Are you sure you want to remove package '{pkg_name}'?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            cmd = f"apt remove -y {pkg_name}"
            self.terminal.run_command(cmd, elevated=True, on_complete=lambda _: self.populate_category_tools(), reason=f"Remove Package {pkg_name}")

    def search_repo_package(self):
        term = self.search_in.text().strip()
        if not term:
            return
        cmd = f"apt search '{term}' | grep -E '^({term}|[a-zA-Z0-9_-]+)/' -A 1 | head -n 30"
        self.terminal.run_command(cmd, elevated=False, reason=f"Search Package {term}")
