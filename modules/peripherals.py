import shlex
import subprocess
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidgetItem, QFrame, QCheckBox, QDoubleSpinBox, QMessageBox
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QFont
from theme import StyledTableWidget


class BluetoothScanWorker(QThread):
    scan_done = pyqtSignal(str, list)

    def run(self):
        bt_state = "inactive"
        devices = []
        try:
            svc = subprocess.run(["systemctl", "is-active", "bluetooth"], capture_output=True, text=True)
            bt_state = svc.stdout.strip() or "inactive"
        except Exception:
            pass

        try:
            res = subprocess.run(["which", "bluetoothctl"], capture_output=True, text=True)
            if res.returncode == 0:
                dev_res = subprocess.run(["bluetoothctl", "devices"], capture_output=True, text=True, timeout=5)
                for line in dev_res.stdout.strip().splitlines():
                    if line.startswith("Device "):
                        parts = line.split(" ", 2)
                        if len(parts) == 3:
                            devices.append((parts[1], parts[2]))
        except Exception:
            pass

        self.scan_done.emit(bt_state, devices)


class PeripheralsTab(QWidget):
    def __init__(self, terminal_dock, parent=None):
        super().__init__(parent)
        self.terminal = terminal_dock
        self.worker = None
        self.init_ui()
        self.refresh_bluetooth()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(14)

        header = QHBoxLayout()
        title = QLabel("🎧 Bluetooth & Peripherals")
        title.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        header.addWidget(title)
        header.addStretch()
        refresh_btn = QPushButton("🔄 Refresh Devices")
        refresh_btn.clicked.connect(self.refresh_bluetooth)
        header.addWidget(refresh_btn)
        layout.addLayout(header)

        bt_card = QFrame()
        bt_card.setObjectName("CardFrame")
        bt_layout = QVBoxLayout(bt_card)
        bt_title = QLabel("Bluetooth Adapter & Device Manager")
        bt_title.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        bt_layout.addWidget(bt_title)

        self.bt_status_lbl = QLabel("Bluetooth Service: Checking...")
        bt_layout.addWidget(self.bt_status_lbl)

        bt_ctrl = QHBoxLayout()
        enable_bt = QPushButton("Enable Bluetooth")
        enable_bt.clicked.connect(lambda: self.toggle_bluetooth(True))
        bt_ctrl.addWidget(enable_bt)

        disable_bt = QPushButton("Disable Bluetooth")
        disable_bt.clicked.connect(lambda: self.toggle_bluetooth(False))
        bt_ctrl.addWidget(disable_bt)

        scan_bt = QPushButton("🔍 Scan (5s)")
        scan_bt.clicked.connect(self.scan_devices)
        bt_ctrl.addWidget(scan_bt)
        bt_layout.addLayout(bt_ctrl)

        self.dev_table = StyledTableWidget()
        self.dev_table.setColumnCount(2)
        self.dev_table.setHorizontalHeaderLabels(["MAC Address", "Device Name"])
        self.dev_table.horizontalHeader().setStretchLastSection(True)
        bt_layout.addWidget(self.dev_table)

        pair_row = QHBoxLayout()
        pair_btn = QPushButton("🔗 Pair Selected")
        pair_btn.clicked.connect(self.pair_selected)
        pair_row.addWidget(pair_btn)

        connect_btn = QPushButton("⚡ Connect Selected")
        connect_btn.clicked.connect(self.connect_selected)
        pair_row.addWidget(connect_btn)
        bt_layout.addLayout(pair_row)

        layout.addWidget(bt_card)

        input_card = QFrame()
        input_card.setObjectName("CardFrame")
        input_layout = QVBoxLayout(input_card)
        input_title = QLabel("Touchpad & Mouse Settings (XFCE)")
        input_title.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        input_layout.addWidget(input_title)

        self.natural_scroll_cb = QCheckBox("Enable Natural Scrolling (Reverse Scroll)")
        input_layout.addWidget(self.natural_scroll_cb)

        self.tap_click_cb = QCheckBox("Enable Tap-to-Click")
        self.tap_click_cb.setChecked(True)
        input_layout.addWidget(self.tap_click_cb)

        accel_row = QHBoxLayout()
        accel_row.addWidget(QLabel("Pointer Acceleration (-1.0 to 1.0):"))
        self.accel_spin = QDoubleSpinBox()
        self.accel_spin.setRange(-1.0, 1.0)
        self.accel_spin.setSingleStep(0.1)
        self.accel_spin.setValue(0.0)
        accel_row.addWidget(self.accel_spin)
        input_layout.addLayout(accel_row)

        apply_input_btn = QPushButton("Apply Input Settings")
        apply_input_btn.clicked.connect(self.apply_input_settings)
        input_layout.addWidget(apply_input_btn)

        layout.addWidget(input_card)

    def refresh_bluetooth(self):
        if self.worker and self.worker.isRunning():
            return
        self.worker = BluetoothScanWorker()
        self.worker.scan_done.connect(self.on_bt_data)
        self.worker.start()

    def on_bt_data(self, bt_state, devices):
        self.bt_status_lbl.setText(f"Bluetooth Service: {bt_state}")
        self.dev_table.setRowCount(len(devices))
        for row, (mac, name) in enumerate(devices):
            self.dev_table.setItem(row, 0, QTableWidgetItem(mac))
            self.dev_table.setItem(row, 1, QTableWidgetItem(name))

    def toggle_bluetooth(self, enable: bool):
        action = "enable --now" if enable else "disable --now"
        power = "on" if enable else "off"
        cmd = (
            f"systemctl {action} bluetooth && "
            f"(command -v bluetoothctl >/dev/null 2>&1 && bluetoothctl power {power} || true) && "
            f"echo '[+] Bluetooth {power}'"
        )
        self.terminal.run_command(cmd, elevated=True, reason="Toggle Bluetooth")

    def scan_devices(self):
        cmd = (
            "if command -v bluetoothctl >/dev/null 2>&1; then "
            "bluetoothctl --timeout 5 scan on; "
            "else echo '[!] bluetoothctl not found (install bluez).'; fi"
        )
        self.terminal.run_command(cmd, elevated=False, reason="Scan Bluetooth Devices")

    def _selected_mac(self):
        row = self.dev_table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "No Device", "Please select a Bluetooth device first.")
            return None
        return self.dev_table.item(row, 0).text()

    def pair_selected(self):
        mac = self._selected_mac()
        if not mac:
            return
        q_mac = shlex.quote(mac)
        self.terminal.run_command(f"bluetoothctl pair {q_mac}", elevated=False, reason=f"Pair {mac}")

    def connect_selected(self):
        mac = self._selected_mac()
        if not mac:
            return
        q_mac = shlex.quote(mac)
        self.terminal.run_command(f"bluetoothctl connect {q_mac}", elevated=False, reason=f"Connect {mac}")

    def apply_input_settings(self):
        nat = "true" if self.natural_scroll_cb.isChecked() else "false"
        tap = "true" if self.tap_click_cb.isChecked() else "false"
        accel = self.accel_spin.value()
        cmd = (
            f"for p in $(xfconf-query -c pointers -l 2>/dev/null | grep ReverseScrolling); do "
            f"xfconf-query -c pointers -p \"$p\" -s {nat}; done; "
            f"for p in $(xfconf-query -c pointers -l 2>/dev/null | grep TapToClick); do "
            f"xfconf-query -c pointers -p \"$p\" -s {tap}; done; "
            f"for p in $(xfconf-query -c pointers -l 2>/dev/null | grep Acceleration); do "
            f"xfconf-query -c pointers -p \"$p\" -s {accel}; done; "
            f"echo '[+] Input settings applied (NaturalScroll={nat}, TapToClick={tap}, Accel={accel})'"
        )
        self.terminal.run_command(cmd, elevated=False, reason="Apply Input Settings")
