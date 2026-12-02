import os
import shlex
import subprocess
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QLineEdit, QFileDialog, QTextEdit, QMessageBox
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QFont


class SnapshotWorker(QThread):
    status_ready = pyqtSignal(str)

    def run(self):
        try:
            res = subprocess.run(["which", "timeshift"], capture_output=True, text=True)
            if res.returncode != 0:
                self.status_ready.emit("Timeshift is not installed. Use Rsync backup below or install timeshift.")
                return
            out = subprocess.run(["timeshift", "--list"], capture_output=True, text=True, timeout=8)
            text = out.stdout.strip() or out.stderr.strip() or "No snapshots found."
            self.status_ready.emit(text)
        except Exception as e:
            self.status_ready.emit(f"Could not query Timeshift: {e}")


class BackupTab(QWidget):
    def __init__(self, terminal_dock, parent=None):
        super().__init__(parent)
        self.terminal = terminal_dock
        self.worker = None
        self.init_ui()
        self.refresh_snapshots()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(14)

        header = QHBoxLayout()
        title = QLabel("📦 System Backups & Snapshots")
        title.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        header.addWidget(title)
        header.addStretch()
        refresh_btn = QPushButton("🔄 Refresh Snapshots")
        refresh_btn.clicked.connect(self.refresh_snapshots)
        header.addWidget(refresh_btn)
        layout.addLayout(header)

        ts_card = QFrame()
        ts_card.setObjectName("CardFrame")
        ts_layout = QVBoxLayout(ts_card)
        ts_title = QLabel("Timeshift Snapshot Status")
        ts_title.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        ts_layout.addWidget(ts_title)

        self.ts_output = QTextEdit()
        self.ts_output.setReadOnly(True)
        self.ts_output.setMaximumHeight(130)
        ts_layout.addWidget(self.ts_output)

        ts_btn = QPushButton("📸 Create Timeshift Snapshot")
        ts_btn.clicked.connect(self.create_timeshift_snapshot)
        ts_layout.addWidget(ts_btn)
        layout.addWidget(ts_card)

        rsync_card = QFrame()
        rsync_card.setObjectName("CardFrame")
        rsync_layout = QVBoxLayout(rsync_card)
        rsync_title = QLabel("Rsync Configuration & Home Backup")
        rsync_title.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        rsync_layout.addWidget(rsync_title)

        dest_row = QHBoxLayout()
        self.dest_input = QLineEdit()
        self.dest_input.setPlaceholderText("/mnt/backup/kali-config-backup")
        dest_row.addWidget(self.dest_input)
        browse_btn = QPushButton("Browse...")
        browse_btn.clicked.connect(self.browse_dest)
        dest_row.addWidget(browse_btn)
        rsync_layout.addLayout(dest_row)

        rsync_btns = QHBoxLayout()
        run_rsync_btn = QPushButton("🔄 Run Rsync Config Backup")
        run_rsync_btn.clicked.connect(self.run_rsync_backup)
        rsync_btns.addWidget(run_rsync_btn)

        export_btn = QPushButton("📤 Export Control Center Profiles")
        export_btn.clicked.connect(self.export_profiles)
        rsync_btns.addWidget(export_btn)
        rsync_layout.addLayout(rsync_btns)

        layout.addWidget(rsync_card)
        layout.addStretch()

    def refresh_snapshots(self):
        if self.worker and self.worker.isRunning():
            return
        self.worker = SnapshotWorker()
        self.worker.status_ready.connect(self.ts_output.setPlainText)
        self.worker.start()

    def create_timeshift_snapshot(self):
        cmd = (
            "if command -v timeshift >/dev/null 2>&1; then "
            "timeshift --create --comments 'Kali Control Center Snapshot'; "
            "else echo '[!] Timeshift not installed. Install with: sudo apt install timeshift'; fi"
        )
        self.terminal.run_command(cmd, elevated=True, reason="Create Timeshift Snapshot")

    def browse_dest(self):
        path = QFileDialog.getExistingDirectory(self, "Select Backup Destination")
        if path:
            self.dest_input.setText(path)

    def run_rsync_backup(self):
        dest = self.dest_input.text().strip()
        if not dest:
            QMessageBox.warning(self, "No Destination", "Please specify a backup destination directory.")
            return
        q_dest = shlex.quote(dest)
        cmd = (
            f"mkdir -p {q_dest} && "
            f"rsync -avh --progress ~/.config ~/.ssh /etc/hosts {q_dest}/ && "
            f"echo '[+] Rsync backup completed to {dest}'"
        )
        self.terminal.run_command(cmd, elevated=False, reason="Run Rsync Config Backup")

    def export_profiles(self):
        dest, _ = QFileDialog.getSaveFileName(self, "Export Profiles", "kali-profiles-backup.json", "JSON (*.json)")
        if not dest:
            return
        src = os.path.expanduser("~/.config/kali-control-center/profiles.json")
        if not os.path.exists(src):
            QMessageBox.information(self, "No Profiles", "No custom profiles file found to export.")
            return
        q_src = shlex.quote(src)
        q_dest = shlex.quote(dest)
        self.terminal.run_command(f"cp -f {q_src} {q_dest} && echo '[+] Exported profiles to {dest}'", elevated=False, reason="Export Profiles")
