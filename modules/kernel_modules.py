import os
import shlex
import subprocess
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidgetItem, QFrame, QLineEdit, QTextEdit, QMessageBox
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QFont
from theme import StyledTableWidget


class KernelWorker(QThread):
    data_ready = pyqtSignal(list, str)

    def run(self):
        modules = []
        try:
            res = subprocess.run(["which", "lsmod"], capture_output=True, text=True)
            if res.returncode == 0:
                out = subprocess.run(["lsmod"], capture_output=True, text=True, timeout=5)
                for line in out.stdout.strip().splitlines()[1:]:
                    parts = line.split()
                    if len(parts) >= 3:
                        used_by = parts[3] if len(parts) > 3 else "-"
                        modules.append((parts[0], parts[1], parts[2], used_by))
        except Exception:
            pass

        blacklist_text = ""
        bl_path = "/etc/modprobe.d/blacklist.conf"
        if os.path.exists(bl_path):
            try:
                with open(bl_path) as f:
                    blacklist_text = f.read()
            except Exception as e:
                blacklist_text = f"Cannot read {bl_path}: {e}"

        self.data_ready.emit(modules, blacklist_text)


class KernelModulesTab(QWidget):
    def __init__(self, terminal_dock, parent=None):
        super().__init__(parent)
        self.terminal = terminal_dock
        self.worker = None
        self.all_modules = []
        self.init_ui()
        self.refresh_modules()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(14)

        header = QHBoxLayout()
        title = QLabel("🧩 Kernel & Module Manager")
        title.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        header.addWidget(title)
        header.addStretch()

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Filter loaded modules...")
        self.search_input.setFixedWidth(220)
        self.search_input.textChanged.connect(self.filter_modules)
        header.addWidget(self.search_input)

        refresh_btn = QPushButton("🔄 Refresh")
        refresh_btn.clicked.connect(self.refresh_modules)
        header.addWidget(refresh_btn)
        layout.addLayout(header)

        self.table = StyledTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["Module", "Size", "Used", "Used By"])
        self.table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.table)

        bl_card = QFrame()
        bl_card.setObjectName("CardFrame")
        bl_layout = QVBoxLayout(bl_card)
        bl_title = QLabel("Module Blacklist (/etc/modprobe.d/blacklist.conf)")
        bl_title.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        bl_layout.addWidget(bl_title)

        self.blacklist_edit = QTextEdit()
        self.blacklist_edit.setMaximumHeight(120)
        bl_layout.addWidget(self.blacklist_edit)

        save_btn = QPushButton("💾 Save blacklist.conf")
        save_btn.clicked.connect(self.save_blacklist)
        bl_layout.addWidget(save_btn)
        layout.addWidget(bl_card)

    def refresh_modules(self):
        if self.worker and self.worker.isRunning():
            return
        self.worker = KernelWorker()
        self.worker.data_ready.connect(self.on_kernel_data)
        self.worker.start()

    def on_kernel_data(self, modules, blacklist_text):
        self.all_modules = modules
        self.filter_modules(self.search_input.text())
        self.blacklist_edit.setPlainText(blacklist_text)

    def filter_modules(self, text):
        query = text.strip().lower()
        filtered = [m for m in self.all_modules if query in m[0].lower()] if query else self.all_modules
        self.table.setRowCount(len(filtered))
        for row, (name, size, used, used_by) in enumerate(filtered):
            self.table.setItem(row, 0, QTableWidgetItem(name))
            self.table.setItem(row, 1, QTableWidgetItem(size))
            self.table.setItem(row, 2, QTableWidgetItem(used))
            self.table.setItem(row, 3, QTableWidgetItem(used_by))

    def save_blacklist(self):
        reply = QMessageBox.question(
            self,
            "Confirm Module Blacklist",
            "Overwrite /etc/modprobe.d/blacklist.conf?\nBlacklisting critical drivers can disable hardware on next boot.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        content = self.blacklist_edit.toPlainText()
        q_content = shlex.quote(content)
        cmd = (
            f"mkdir -p /etc/modprobe.d && "
            f"printf '%s' {q_content} > /etc/modprobe.d/blacklist.conf && "
            f"echo '[+] Saved /etc/modprobe.d/blacklist.conf'"
        )
        self.terminal.run_command(cmd, elevated=True, reason="Update Kernel Module Blacklist")
