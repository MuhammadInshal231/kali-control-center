"""
Kali Linux Control Center - System Update & Maintenance Module
Smart two-step update engine (check -> count analysis -> install),
cache cleaning, and reboot-required warning detector.
"""

import os
import re
import subprocess
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QMessageBox, QScrollArea, QProgressBar
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QFont

class MaintenanceTab(QWidget):
    def __init__(self, terminal_dock, parent=None):
        super().__init__(parent)
        self.terminal = terminal_dock
        self.upgradable_count = 0
        self.new_count = 0
        self.remove_count = 0
        self.has_checked = False
        self.init_ui()

        # Check reboot status periodically
        self.reboot_timer = QTimer(self)
        self.reboot_timer.setInterval(10000)
        self.reboot_timer.timeout.connect(self.check_reboot_status)
        self.reboot_timer.start()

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

        # 1. Reboot Required Warning Banner (hidden by default)
        self.reboot_banner = QFrame()
        self.reboot_banner.setStyleSheet("""
            QFrame {
                background-color: #3d1419;
                border: 2px solid #f85149;
                border-radius: 10px;
                padding: 12px;
            }
        """)
        rb_layout = QHBoxLayout(self.reboot_banner)
        rb_icon = QLabel("⚠️")
        rb_icon.setStyleSheet("font-size: 26px;")
        
        rb_text_box = QVBoxLayout()
        rb_title = QLabel("SYSTEM REBOOT REQUIRED")
        rb_title.setFont(QFont("Cantarell, sans-serif", 13, QFont.Weight.Bold))
        rb_title.setStyleSheet("color: #f85149;")
        
        rb_desc = QLabel("Kernel or core system libraries were updated. A restart is recommended to apply updates.")
        rb_desc.setStyleSheet("color: #f0f6fc; font-size: 11px;")
        rb_text_box.addWidget(rb_title)
        rb_text_box.addWidget(rb_desc)

        rb_reboot_btn = QPushButton("Restart Now")
        rb_reboot_btn.setStyleSheet("""
            QPushButton {
                background-color: #f85149;
                color: #ffffff;
                font-weight: bold;
                padding: 8px 16px;
                border-radius: 6px;
            }
            QPushButton:hover { background-color: #d73a49; }
        """)
        rb_reboot_btn.clicked.connect(self.prompt_reboot)

        rb_layout.addWidget(rb_icon)
        rb_layout.addLayout(rb_text_box)
        rb_layout.addStretch()
        rb_layout.addWidget(rb_reboot_btn)
        self.reboot_banner.setVisible(False)
        layout.addWidget(self.reboot_banner)

        # 2. Section Header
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
        title = QLabel("📦 Kali System Updates & Package Maintenance")
        title.setFont(QFont("Cantarell, sans-serif", 16, QFont.Weight.Bold))
        title.setStyleSheet("color: #00ff88;")
        
        sub = QLabel("Smart update manager with preliminary upgrade analysis and cache cleanup tools.")
        sub.setStyleSheet("color: #8b949e; font-size: 12px;")
        hdr_layout.addWidget(title)
        hdr_layout.addWidget(sub)
        layout.addWidget(hdr_frame)

        # 3. Two-Step Update Card
        upd_card = QFrame()
        upd_card.setStyleSheet("""
            QFrame {
                background-color: #161b24;
                border: 1px solid #273142;
                border-radius: 10px;
                padding: 16px;
            }
        """)
        upd_layout = QVBoxLayout(upd_card)
        upd_layout.setSpacing(14)

        u_title = QLabel("Step 1: Synchronize & Check for Available Upgrades")
        u_title.setFont(QFont("Cantarell, sans-serif", 13, QFont.Weight.Bold))
        u_title.setStyleSheet("color: #f0f6fc;")
        upd_layout.addWidget(u_title)

        # Buttons row
        btn_row = QHBoxLayout()
        self.check_btn = QPushButton("🔍 Check for Updates")
        self.check_btn.setFixedHeight(40)
        self.check_btn.setStyleSheet("""
            QPushButton {
                background-color: #1a2f44;
                border: 1px solid #1f8eed;
                color: #38bdf8;
                font-weight: bold;
                padding: 8px 18px;
                border-radius: 8px;
            }
            QPushButton:hover { background-color: #24415e; color: #fff; }
        """)
        self.check_btn.clicked.connect(self.check_for_updates)
        btn_row.addWidget(self.check_btn)

        self.install_btn = QPushButton("🚀 Install Updates (apt full-upgrade)")
        self.install_btn.setFixedHeight(40)
        self.install_btn.setEnabled(False)
        self.install_btn.setStyleSheet("""
            QPushButton {
                background-color: #0c3323;
                border: 1px solid #00ff88;
                color: #00ff88;
                font-weight: bold;
                padding: 8px 18px;
                border-radius: 8px;
            }
            QPushButton:hover { background-color: #124d35; color: #fff; }
            QPushButton:disabled {
                background-color: #121820;
                border: 1px solid #202a36;
                color: #4a5568;
            }
        """)
        self.install_btn.clicked.connect(self.install_updates)
        btn_row.addWidget(self.install_btn)
        btn_row.addStretch()

        upd_layout.addLayout(btn_row)

        # Results & Summary Box
        self.summary_box = QFrame()
        self.summary_box.setStyleSheet("""
            QFrame {
                background-color: #0e131b;
                border: 1px solid #232c3b;
                border-radius: 8px;
                padding: 12px;
            }
        """)
        s_layout = QVBoxLayout(self.summary_box)
        
        self.summary_title = QLabel("Status: Click 'Check for Updates' to query repository indexes.")
        self.summary_title.setFont(QFont("Cantarell, sans-serif", 12))
        self.summary_title.setStyleSheet("color: #8b949e;")

        self.summary_badges = QLabel("")
        self.summary_badges.setFont(QFont("Cantarell, sans-serif", 11, QFont.Weight.Bold))
        self.summary_badges.setStyleSheet("color: #00ff88; margin-top: 4px;")

        s_layout.addWidget(self.summary_title)
        s_layout.addWidget(self.summary_badges)
        upd_layout.addWidget(self.summary_box)

        layout.addWidget(upd_card)

        # 4. Cache & Temporary Files Cleaner Card
        clean_card = QFrame()
        clean_card.setStyleSheet("""
            QFrame {
                background-color: #161b24;
                border: 1px solid #273142;
                border-radius: 10px;
                padding: 16px;
            }
        """)
        c_layout = QVBoxLayout(clean_card)
        c_layout.setSpacing(12)

        c_title = QLabel("🧹 System Cleanup & Cache Optimization")
        c_title.setFont(QFont("Cantarell, sans-serif", 13, QFont.Weight.Bold))
        c_title.setStyleSheet("color: #f0f6fc;")

        c_desc = QLabel(
            "Cleans unneeded packages (apt autoremove), removes cached .deb packages (apt autoclean),\n"
            "purges desktop thumbnail cache (~/.cache/thumbnails), and trims old systemd journal logs."
        )
        c_desc.setStyleSheet("color: #8b949e; font-size: 11px;")

        clean_btn_row = QHBoxLayout()
        clean_btn = QPushButton("✨ Clean Temporary Files & Cache")
        clean_btn.setFixedHeight(38)
        clean_btn.setStyleSheet("""
            QPushButton {
                background-color: #272838;
                border: 1px solid #7982a9;
                color: #e2e8f0;
                font-weight: bold;
                padding: 8px 18px;
                border-radius: 8px;
            }
            QPushButton:hover { background-color: #35384f; border-color: #00ff88; color: #00ff88; }
        """)
        clean_btn.clicked.connect(self.clean_temporary_files)
        clean_btn_row.addWidget(clean_btn)
        clean_btn_row.addStretch()

        c_layout.addWidget(c_title)
        c_layout.addWidget(c_desc)
        c_layout.addLayout(clean_btn_row)
        layout.addWidget(clean_card)

        layout.addStretch()
        scroll.setWidget(container)
        main_layout.addWidget(scroll)

        # Initial check for reboot requirement
        self.check_reboot_status()

    def check_reboot_status(self):
        is_required = os.path.exists("/var/run/reboot-required")
        self.reboot_banner.setVisible(is_required)

    def check_for_updates(self):
        self.summary_title.setText("Querying Kali repository indexes...")
        self.summary_title.setStyleSheet("color: #38bdf8;")
        self.summary_badges.setText("Running apt update & simulation...")
        self.check_btn.setEnabled(False)

        cmd = "apt update && apt-get -s dist-upgrade"
        self.terminal.run_command(
            cmd,
            elevated=True,
            on_complete=self._on_check_complete,
            reason="Check for System Updates"
        )

    def _on_check_complete(self, exit_code):
        self.check_btn.setEnabled(True)
        if exit_code != 0:
            self.summary_title.setText("Check failed. Please review terminal output above.")
            self.summary_title.setStyleSheet("color: #f85149;")
            return

        # Query simulation counts
        try:
            res = subprocess.run(
                ["apt-get", "-s", "dist-upgrade"],
                capture_output=True, text=True, timeout=10
            )
            # Regex: "X upgraded, Y newly installed, Z to remove"
            match = re.search(r"(\d+) upgraded, (\d+) newly installed, (\d+) to remove", res.stdout)
            if match:
                self.upgradable_count = int(match.group(1))
                self.new_count = int(match.group(2))
                self.remove_count = int(match.group(3))
            else:
                self.upgradable_count = 0
                self.new_count = 0
                self.remove_count = 0
        except Exception:
            self.upgradable_count = 0

        self.has_checked = True
        if self.upgradable_count > 0 or self.new_count > 0:
            self.summary_title.setText("Updates are available for installation:")
            self.summary_title.setStyleSheet("color: #00ff88; font-weight: bold;")
            self.summary_badges.setText(
                f"● {self.upgradable_count} package(s) can be upgraded\n"
                f"● {self.new_count} new package(s) will be installed\n"
                f"● {self.remove_count} package(s) can be safely removed"
            )
            self.install_btn.setEnabled(True)
        else:
            self.summary_title.setText("System is fully up-to-date! No upgrades pending.")
            self.summary_title.setStyleSheet("color: #00ff88;")
            self.summary_badges.setText("All packages match repository latest versions.")
            self.install_btn.setEnabled(False)

        self.check_reboot_status()

    def install_updates(self):
        reply = QMessageBox.question(
            self, "Confirm Full Upgrade",
            f"Are you ready to install updates?\n\n{self.upgradable_count} packages will be upgraded.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        self.install_btn.setEnabled(False)
        cmd = "DEBIAN_FRONTEND=noninteractive apt full-upgrade -y"
        self.terminal.run_command(
            cmd,
            elevated=True,
            on_complete=self._on_install_complete,
            reason="Install System Updates"
        )

    def _on_install_complete(self, exit_code):
        if exit_code == 0:
            self.summary_title.setText("Updates installed successfully!")
            self.summary_badges.setText("System is up to date.")
        else:
            self.summary_title.setText("Upgrade encountered warnings or errors.")
            self.summary_title.setStyleSheet("color: #f85149;")
        self.check_reboot_status()

    def clean_temporary_files(self):
        cmd = (
            "apt autoremove -y && apt autoclean && "
            "rm -rf ~/.cache/thumbnails/* && "
            "which journalctl >/dev/null 2>&1 && journalctl --vacuum-size=50M || true && "
            "echo '[+] Cleanup complete! Unneeded cache & packages purged.'"
        )
        self.terminal.run_command(
            cmd,
            elevated=True,
            reason="Clean Temporary Files & Cache"
        )

    def prompt_reboot(self):
        reply = QMessageBox.question(
            self, "Reboot System",
            "A reboot is required to complete installation of updated components.\nReboot now?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.terminal.run_command("reboot", elevated=True, reason="System Reboot")

