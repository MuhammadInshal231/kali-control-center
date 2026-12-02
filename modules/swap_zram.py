import os
import subprocess
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QSlider, QTextEdit, QMessageBox
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QFont


class SwapWorker(QThread):
    data_ready = pyqtSignal(dict)

    def run(self):
        info = {"swaps": "No active swap devices.", "swappiness": 60, "zram_active": False}
        try:
            res = subprocess.run(["swapon", "--show"], capture_output=True, text=True, timeout=5)
            if res.returncode == 0 and res.stdout.strip():
                info["swaps"] = res.stdout.strip()
                if "zram" in res.stdout.lower():
                    info["zram_active"] = True
        except Exception:
            pass

        try:
            sw_path = "/proc/sys/vm/swappiness"
            if os.path.exists(sw_path):
                with open(sw_path) as f:
                    val = f.read().strip()
                    if val.isdigit():
                        info["swappiness"] = int(val)
        except Exception:
            pass

        self.data_ready.emit(info)


class SwapZramTab(QWidget):
    def __init__(self, terminal_dock, parent=None):
        super().__init__(parent)
        self.terminal = terminal_dock
        self.worker = None
        self.init_ui()
        self.refresh_swap()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(14)

        header = QHBoxLayout()
        title = QLabel("🔥 Swap & ZRAM Configurator")
        title.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        header.addWidget(title)
        header.addStretch()
        refresh_btn = QPushButton("🔄 Refresh")
        refresh_btn.clicked.connect(self.refresh_swap)
        header.addWidget(refresh_btn)
        layout.addLayout(header)

        swap_card = QFrame()
        swap_card.setObjectName("CardFrame")
        swap_layout = QVBoxLayout(swap_card)
        swap_title = QLabel("Active Swap & ZRAM Devices")
        swap_title.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        swap_layout.addWidget(swap_title)

        self.swap_output = QTextEdit()
        self.swap_output.setReadOnly(True)
        self.swap_output.setMaximumHeight(120)
        swap_layout.addWidget(self.swap_output)

        zram_btns = QHBoxLayout()
        enable_zram = QPushButton("⚡ Enable ZRAM Swap")
        enable_zram.clicked.connect(lambda: self.toggle_zram(True))
        zram_btns.addWidget(enable_zram)

        disable_zram = QPushButton("🛑 Disable ZRAM Swap")
        disable_zram.clicked.connect(lambda: self.toggle_zram(False))
        zram_btns.addWidget(disable_zram)
        swap_layout.addLayout(zram_btns)
        layout.addWidget(swap_card)

        sw_card = QFrame()
        sw_card.setObjectName("CardFrame")
        sw_layout = QVBoxLayout(sw_card)
        sw_title = QLabel("Kernel Swappiness (vm.swappiness)")
        sw_title.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        sw_layout.addWidget(sw_title)

        self.sw_lbl = QLabel("Current vm.swappiness: 60")
        sw_layout.addWidget(self.sw_lbl)

        self.sw_slider = QSlider(Qt.Orientation.Horizontal)
        self.sw_slider.setRange(0, 100)
        self.sw_slider.setValue(60)
        self.sw_slider.valueChanged.connect(lambda v: self.sw_lbl.setText(f"Selected vm.swappiness: {v}"))
        sw_layout.addWidget(self.sw_slider)

        apply_sw_btn = QPushButton("💾 Apply vm.swappiness")
        apply_sw_btn.clicked.connect(self.apply_swappiness)
        sw_layout.addWidget(apply_sw_btn)
        layout.addWidget(sw_card)

        layout.addStretch()

    def refresh_swap(self):
        if self.worker and self.worker.isRunning():
            return
        self.worker = SwapWorker()
        self.worker.data_ready.connect(self.on_swap_data)
        self.worker.start()

    def on_swap_data(self, info):
        self.swap_output.setPlainText(info["swaps"])
        self.sw_slider.setValue(info["swappiness"])
        self.sw_lbl.setText(f"Current vm.swappiness: {info['swappiness']}")

    def toggle_zram(self, enable: bool):
        if enable:
            cmd = (
                "if command -v zramctl >/dev/null 2>&1; then "
                "modprobe zram && zramctl --find --size 2G && mkswap /dev/zram0 && swapon /dev/zram0 && "
                "echo '[+] ZRAM enabled on /dev/zram0'; "
                "else echo '[!] zramctl not found.'; fi"
            )
        else:
            cmd = "swapoff /dev/zram0 2>/dev/null || true; echo '[+] ZRAM disabled'"
        self.terminal.run_command(cmd, elevated=True, reason="Toggle ZRAM")

    def apply_swappiness(self):
        val = self.sw_slider.value()
        reply = QMessageBox.question(
            self,
            "Confirm Sysctl Change",
            f"Set vm.swappiness={val} and persist it to /etc/sysctl.conf?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        cmd = (
            f"sysctl -w vm.swappiness={val} && "
            f"(grep -q '^vm.swappiness=' /etc/sysctl.conf && "
            f"sed -i 's|^vm.swappiness=.*|vm.swappiness={val}|' /etc/sysctl.conf || "
            f"echo 'vm.swappiness={val}' >> /etc/sysctl.conf) && "
            f"echo '[+] vm.swappiness set to {val}'"
        )
        self.terminal.run_command(cmd, elevated=True, reason="Update vm.swappiness")
