"""
Kali Linux Control Center - Hardware Sensors, Audio & Bluetooth Module (v2.0)
Live CPU/GPU/NVMe temperatures, fan tachometer, battery health,
PipeWire volume sliders, and Bluetooth device manager.
"""

import subprocess
import psutil
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QPushButton, QSlider, QProgressBar, QFrame, QScrollArea,
    QTableWidgetItem
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QFont
from theme import StyledTableWidget

class SensorsAudioTab(QWidget):
    def __init__(self, terminal_dock, parent=None):
        super().__init__(parent)
        self.terminal = terminal_dock
        self.is_muted = False
        self.init_ui()

        self.sensor_timer = QTimer(self)
        self.sensor_timer.setInterval(2000)
        self.sensor_timer.timeout.connect(self.update_hardware_sensors)
        self.sensor_timer.start()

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
        title = QLabel("🌡️ Hardware Health, Audio & Bluetooth")
        title.setFont(QFont("Cantarell, sans-serif", 16, QFont.Weight.Bold))
        title.setStyleSheet("color: #00ff88;")

        desc = QLabel("Real-time component thermal readings, cooling fans, battery life, and audio mixing.")
        desc.setStyleSheet("color: #8b949e; font-size: 12px;")
        hdr_layout.addWidget(title)
        hdr_layout.addWidget(desc)
        layout.addWidget(hdr_frame)

        # 2. Hardware Sensors Grid (CPU, GPU, Drive, Fans)
        sensor_card = QFrame()
        sensor_card.setStyleSheet("""
            QFrame {
                background-color: #161b24;
                border: 1px solid #273142;
                border-radius: 10px;
                padding: 16px;
            }
        """)
        s_layout = QVBoxLayout(sensor_card)
        s_layout.setSpacing(14)

        s_title = QLabel("🔥 Live Thermal Sensors & Cooling")
        s_title.setFont(QFont("Cantarell, sans-serif", 13, QFont.Weight.Bold))
        s_title.setStyleSheet("color: #f0f6fc;")
        s_layout.addWidget(s_title)

        grid = QGridLayout()
        grid.setSpacing(14)

        self.cpu_temp_card, self.cpu_temp_val, self.cpu_temp_bar, self.cpu_temp_sub = self._create_sensor_tile("CPU Temperature", "0°C", "Target: < 75°C")
        grid.addWidget(self.cpu_temp_card, 0, 0)

        self.gpu_temp_card, self.gpu_temp_val, self.gpu_temp_bar, self.gpu_temp_sub = self._create_sensor_tile("GPU Core Temperature", "0°C", "Dedicated / Integrated")
        grid.addWidget(self.gpu_temp_card, 0, 1)

        self.nvme_temp_card, self.nvme_temp_val, self.nvme_temp_bar, self.nvme_temp_sub = self._create_sensor_tile("Storage (NVMe/SSD)", "0°C", "Composite controller")
        grid.addWidget(self.nvme_temp_card, 0, 2)

        self.fan_card, self.fan_val, self.fan_bar, self.fan_sub = self._create_sensor_tile("Cooling Fan Speeds", "0 RPM", "RPM Tachometer")
        self.fan_bar.setVisible(False)
        grid.addWidget(self.fan_card, 0, 3)

        s_layout.addLayout(grid)
        layout.addWidget(sensor_card)

        # 3. Battery Health & Power Card
        self.bat_card = QFrame()
        self.bat_card.setStyleSheet("""
            QFrame {
                background-color: #161b24;
                border: 1px solid #273142;
                border-radius: 10px;
                padding: 16px;
            }
        """)
        b_layout = QVBoxLayout(self.bat_card)
        b_layout.setSpacing(12)

        b_title = QLabel("🔋 Battery Health & Power Status")
        b_title.setFont(QFont("Cantarell, sans-serif", 13, QFont.Weight.Bold))
        b_title.setStyleSheet("color: #f0f6fc;")
        b_layout.addWidget(b_title)

        b_row = QHBoxLayout()
        self.bat_icon = QLabel("⚡")
        self.bat_icon.setStyleSheet("font-size: 28px;")
        b_row.addWidget(self.bat_icon)

        b_info = QVBoxLayout()
        self.bat_pct_lbl = QLabel("Battery: Detecting...")
        self.bat_pct_lbl.setFont(QFont("Cantarell, sans-serif", 14, QFont.Weight.Bold))
        self.bat_pct_lbl.setStyleSheet("color: #00ff88;")

        self.bat_status_lbl = QLabel("AC Power Connected")
        self.bat_status_lbl.setStyleSheet("color: #8b949e; font-size: 11px;")
        b_info.addWidget(self.bat_pct_lbl)
        b_info.addWidget(self.bat_status_lbl)
        b_row.addLayout(b_info)
        b_row.addStretch()

        self.bat_bar = QProgressBar()
        self.bat_bar.setRange(0, 100)
        self.bat_bar.setFixedWidth(200)
        self.bat_bar.setFixedHeight(18)
        b_row.addWidget(self.bat_bar)

        b_layout.addLayout(b_row)
        layout.addWidget(self.bat_card)

        # 4. Audio Control Card (PipeWire / ALSA)
        audio_card = QFrame()
        audio_card.setStyleSheet("""
            QFrame {
                background-color: #161b24;
                border: 1px solid #273142;
                border-radius: 10px;
                padding: 16px;
            }
        """)
        a_layout = QVBoxLayout(audio_card)
        a_layout.setSpacing(14)

        a_title = QLabel("🔊 Audio Output & Volume Control (PipeWire / ALSA)")
        a_title.setFont(QFont("Cantarell, sans-serif", 13, QFont.Weight.Bold))
        a_title.setStyleSheet("color: #f0f6fc;")
        a_layout.addWidget(a_title)

        vol_row = QHBoxLayout()
        vol_lbl = QLabel("Master Volume:")
        vol_lbl.setStyleSheet("color: #8b949e; font-weight: bold;")
        vol_row.addWidget(vol_lbl)

        self.vol_slider = QSlider(Qt.Orientation.Horizontal)
        self.vol_slider.setRange(0, 100)
        self.vol_slider.setValue(60)
        self.vol_slider.valueChanged.connect(self.on_volume_changed)
        vol_row.addWidget(self.vol_slider)

        self.vol_val_lbl = QLabel("60%")
        self.vol_val_lbl.setStyleSheet("color: #00ff88; font-weight: bold; min-width: 45px;")
        vol_row.addWidget(self.vol_val_lbl)

        self.mute_btn = QPushButton("🔊 Mute")
        self.mute_btn.clicked.connect(self.toggle_mute)
        vol_row.addWidget(self.mute_btn)

        a_layout.addLayout(vol_row)
        layout.addWidget(audio_card)

        # 5. Bluetooth Manager Card with StyledTableWidget
        bt_card = QFrame()
        bt_card.setStyleSheet("""
            QFrame {
                background-color: #161b24;
                border: 1px solid #273142;
                border-radius: 10px;
                padding: 16px;
            }
        """)
        bt_layout = QVBoxLayout(bt_card)
        bt_layout.setSpacing(12)

        bt_hdr = QHBoxLayout()
        bt_title = QLabel("📶 Bluetooth Controller & Devices")
        bt_title.setFont(QFont("Cantarell, sans-serif", 13, QFont.Weight.Bold))
        bt_title.setStyleSheet("color: #f0f6fc;")
        bt_hdr.addWidget(bt_title)
        bt_hdr.addStretch()

        bt_on_btn = QPushButton("Power ON")
        bt_on_btn.clicked.connect(lambda: self.toggle_bluetooth_power(True))
        bt_hdr.addWidget(bt_on_btn)

        bt_off_btn = QPushButton("Power OFF")
        bt_off_btn.clicked.connect(lambda: self.toggle_bluetooth_power(False))
        bt_hdr.addWidget(bt_off_btn)

        bt_scan_btn = QPushButton("🔍 Scan Devices")
        bt_scan_btn.setStyleSheet("""
            QPushButton {
                background-color: #1a2f44;
                border: 1px solid #1f8eed;
                color: #38bdf8;
                font-weight: bold;
            }
            QPushButton:hover { background-color: #24415e; color: #fff; }
        """)
        bt_scan_btn.clicked.connect(self.scan_bluetooth_devices)
        bt_hdr.addWidget(bt_scan_btn)

        bt_layout.addLayout(bt_hdr)

        self.bt_table = StyledTableWidget()
        self.bt_table.configure_columns(["Device MAC", "Device Name", "Actions"])
        self.bt_table.setFixedHeight(140)
        bt_layout.addWidget(self.bt_table)

        layout.addWidget(bt_card)
        layout.addStretch()

        scroll.setWidget(container)
        main_layout.addWidget(scroll)

        self.update_hardware_sensors()

    def _create_sensor_tile(self, title, init_val, init_sub):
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
        val_lbl.setFont(QFont("Cantarell, sans-serif", 18, QFont.Weight.Bold))
        val_lbl.setStyleSheet("color: #00ff88;")

        bar = QProgressBar()
        bar.setValue(0)
        bar.setRange(0, 100)
        bar.setFixedHeight(6)
        bar.setTextVisible(False)

        sub_lbl = QLabel(init_sub)
        sub_lbl.setStyleSheet("color: #56606d; font-size: 10px;")

        v_layout.addWidget(t_lbl)
        v_layout.addWidget(val_lbl)
        v_layout.addWidget(bar)
        v_layout.addWidget(sub_lbl)

        return frame, val_lbl, bar, sub_lbl

    def update_hardware_sensors(self):
        try:
            temps = psutil.sensors_temperatures() if hasattr(psutil, "sensors_temperatures") else {}
            cpu_t = 0
            for key in ["k10temp", "coretemp", "cpu_thermal", "acpitz", "alienware_wmi", "dell_smm"]:
                if key in temps and temps[key]:
                    cpu_t = temps[key][0].current
                    break

            if cpu_t > 0:
                self.cpu_temp_val.setText(f"{cpu_t:.1f}°C")
                self.cpu_temp_bar.setValue(min(100, int(cpu_t)))
                if cpu_t > 80:
                    self.cpu_temp_val.setStyleSheet("color: #f85149;")
                elif cpu_t > 65:
                    self.cpu_temp_val.setStyleSheet("color: #d29922;")
                else:
                    self.cpu_temp_val.setStyleSheet("color: #00ff88;")

            gpu_t = 0
            for key in ["amdgpu", "nouveau", "nvidia"]:
                if key in temps and temps[key]:
                    gpu_t = temps[key][0].current
                    break
            if gpu_t > 0:
                self.gpu_temp_val.setText(f"{gpu_t:.1f}°C")
                self.gpu_temp_bar.setValue(min(100, int(gpu_t)))

            nvme_t = 0
            if "nvme" in temps and temps["nvme"]:
                nvme_t = temps["nvme"][0].current
                self.nvme_temp_val.setText(f"{nvme_t:.1f}°C")
                self.nvme_temp_bar.setValue(min(100, int(nvme_t)))

            fans = psutil.sensors_fans() if hasattr(psutil, "sensors_fans") else {}
            fan_rpm = 0
            for k in fans:
                for f in fans[k]:
                    if f.current > 0:
                        fan_rpm = f.current
                        break
            if fan_rpm > 0:
                self.fan_val.setText(f"{fan_rpm} RPM")
            else:
                self.fan_val.setText("Passive / 0 RPM")
        except Exception:
            pass

        try:
            bat = psutil.sensors_battery() if hasattr(psutil, "sensors_battery") else None
            if bat:
                pct = int(bat.percent)
                self.bat_pct_lbl.setText(f"Battery: {pct}%")
                self.bat_bar.setValue(pct)
                status = "Charging / AC Plugged In" if bat.power_plugged else "Discharging (Battery)"
                self.bat_status_lbl.setText(status)
                self.bat_icon.setText("🔌" if bat.power_plugged else "🔋")
            else:
                self.bat_pct_lbl.setText("Desktop / Direct AC Power")
                self.bat_status_lbl.setText("No battery detected.")
                self.bat_bar.setValue(100)
        except Exception:
            pass

    def on_volume_changed(self, val: int):
        self.vol_val_lbl.setText(f"{val}%")
        fraction = val / 100.0
        cmd = f"wpctl set-volume @DEFAULT_AUDIO_SINK@ {fraction:.2f} 2>/dev/null || amixer set Master {val}% 2>/dev/null || true"
        subprocess.Popen(["bash", "-c", cmd])

    def toggle_mute(self):
        self.is_muted = not self.is_muted
        self.mute_btn.setText("🔇 Unmute" if self.is_muted else "🔊 Mute")
        cmd = f"wpctl set-mute @DEFAULT_AUDIO_SINK@ toggle 2>/dev/null || amixer set Master toggle 2>/dev/null || true"
        subprocess.Popen(["bash", "-c", cmd])

    def toggle_bluetooth_power(self, power: bool):
        val = "on" if power else "off"
        cmd = f"bluetoothctl power {val} && echo '[+] Bluetooth controller power: {val}'"
        self.terminal.run_command(cmd, elevated=False, reason="Toggle Bluetooth Power")

    def scan_bluetooth_devices(self):
        self.bt_table.setRowCount(0)
        cmd = "bluetoothctl devices"
        self.terminal.run_command(cmd, elevated=False, on_complete=self._populate_bt_devices, reason="Scan Bluetooth Devices")

    def _populate_bt_devices(self, exit_code):
        try:
            res = subprocess.run(["bluetoothctl", "devices"], capture_output=True, text=True, timeout=5)
            for line in res.stdout.splitlines():
                parts = line.split(maxsplit=2)
                if len(parts) >= 3 and parts[0] == "Device":
                    mac = parts[1]
                    name = parts[2]
                    row = self.bt_table.rowCount()
                    self.bt_table.insertRow(row)
                    self.bt_table.setItem(row, 0, QTableWidgetItem(mac))
                    self.bt_table.setItem(row, 1, QTableWidgetItem(name))

                    act_widget = QWidget()
                    act_layout = QHBoxLayout(act_widget)
                    act_layout.setContentsMargins(4, 2, 4, 2)
                    act_layout.setSpacing(6)

                    pair_btn = QPushButton("Pair / Connect")
                    pair_btn.clicked.connect(lambda _, m=mac: self.connect_bt(m))
                    act_layout.addWidget(pair_btn)

                    trust_btn = QPushButton("Trust")
                    trust_btn.clicked.connect(lambda _, m=mac: self.trust_bt(m))
                    act_layout.addWidget(trust_btn)

                    self.bt_table.setCellWidget(row, 2, act_widget)
        except Exception:
            pass

    def connect_bt(self, mac: str):
        cmd = f"bluetoothctl connect '{mac}'"
        self.terminal.run_command(cmd, elevated=False, reason=f"Connect to Bluetooth device {mac}")

    def trust_bt(self, mac: str):
        cmd = f"bluetoothctl trust '{mac}'"
        self.terminal.run_command(cmd, elevated=False, reason=f"Trust Bluetooth device {mac}")
