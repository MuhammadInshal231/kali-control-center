import json
import shlex
import subprocess
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidgetItem, QFrame, QMessageBox
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QFont
from theme import StyledTableWidget


class StorageWorker(QThread):
    data_ready = pyqtSignal(dict)

    def run(self):
        result = {"partitions": [], "df_alerts": []}
        try:
            res = subprocess.run(
                ["lsblk", "-J", "-o", "NAME,SIZE,FSTYPE,MOUNTPOINT,LABEL,TYPE"],
                capture_output=True, text=True
            )
            if res.returncode == 0 and res.stdout.strip():
                data = json.loads(res.stdout)
                for dev in data.get("blockdevices", []):
                    self._collect_parts(dev, result["partitions"])
        except Exception:
            pass

        try:
            df_res = subprocess.run(["df", "-h", "--output=source,pcent,avail,target"], capture_output=True, text=True)
            if df_res.returncode == 0:
                lines = df_res.stdout.strip().splitlines()[1:]
                for line in lines:
                    parts = line.split()
                    if len(parts) >= 4:
                        pct_str = parts[1].rstrip("%")
                        if pct_str.isdigit() and int(pct_str) >= 85:
                            result["df_alerts"].append(f"{parts[3]} ({parts[0]}) is {parts[1]} full ({parts[2]} free)")
        except Exception:
            pass

        self.data_ready.emit(result)

    def _collect_parts(self, node, out_list):
        if node.get("type") in ("part", "lvm", "crypt"):
            out_list.append({
                "name": node.get("name") or "",
                "size": node.get("size") or "",
                "fstype": node.get("fstype") or "unknown",
                "mountpoint": node.get("mountpoint") or "",
                "label": node.get("label") or "",
            })
        for child in node.get("children", []):
            self._collect_parts(child, out_list)


class StorageTab(QWidget):
    def __init__(self, terminal_dock, parent=None):
        super().__init__(parent)
        self.terminal = terminal_dock
        self.worker = None
        self.init_ui()
        self.refresh_storage()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(14)

        header = QHBoxLayout()
        title = QLabel("💾 Storage & Disk Mounts")
        title.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        header.addWidget(title)
        header.addStretch()

        refresh_btn = QPushButton("🔄 Refresh Partitions")
        refresh_btn.clicked.connect(self.refresh_storage)
        header.addWidget(refresh_btn)
        layout.addLayout(header)

        self.alert_lbl = QLabel("Free Space Status: Checking...")
        self.alert_lbl.setWordWrap(True)
        layout.addWidget(self.alert_lbl)

        self.table = StyledTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(["Device", "Size", "Filesystem", "Label", "Mountpoint"])
        self.table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.table)

        btn_row = QHBoxLayout()
        mount_btn = QPushButton("📂 Mount Selected")
        mount_btn.clicked.connect(self.mount_selected)
        btn_row.addWidget(mount_btn)

        unmount_btn = QPushButton("⏏️ Unmount Selected")
        unmount_btn.clicked.connect(self.unmount_selected)
        btn_row.addWidget(unmount_btn)

        fsck_btn = QPushButton("🛠️ Check Filesystem (fsck)")
        fsck_btn.clicked.connect(self.fsck_selected)
        btn_row.addWidget(fsck_btn)
        layout.addLayout(btn_row)

    def refresh_storage(self):
        if self.worker and self.worker.isRunning():
            return
        self.worker = StorageWorker()
        self.worker.data_ready.connect(self.on_storage_data)
        self.worker.start()

    def on_storage_data(self, data):
        parts = data.get("partitions", [])
        self.table.setRowCount(len(parts))
        for row, p in enumerate(parts):
            self.table.setItem(row, 0, QTableWidgetItem(f"/dev/{p['name']}"))
            self.table.setItem(row, 1, QTableWidgetItem(p["size"]))
            self.table.setItem(row, 2, QTableWidgetItem(p["fstype"]))
            self.table.setItem(row, 3, QTableWidgetItem(p["label"]))
            self.table.setItem(row, 4, QTableWidgetItem(p["mountpoint"] or "(Unmounted)"))

        alerts = data.get("df_alerts", [])
        if alerts:
            self.alert_lbl.setText("⚠️ Low Disk Space Alert: " + " | ".join(alerts))
        else:
            self.alert_lbl.setText("✅ All mounted filesystems have healthy free space (< 85% used).")

    def _selected_device(self):
        row = self.table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "No Selection", "Please select a partition from the table first.")
            return None, None
        dev = self.table.item(row, 0).text()
        mnt = self.table.item(row, 4).text()
        return dev, mnt

    def mount_selected(self):
        dev, mnt = self._selected_device()
        if not dev:
            return
        if mnt and mnt != "(Unmounted)":
            QMessageBox.information(self, "Already Mounted", f"{dev} is already mounted at {mnt}.")
            return
        dev_name = dev.split("/")[-1]
        target = f"/mnt/{dev_name}"
        q_dev = shlex.quote(dev)
        q_target = shlex.quote(target)
        cmd = f"mkdir -p {q_target} && mount {q_dev} {q_target} && echo '[+] Mounted {dev} at {target}'"
        self.terminal.run_command(cmd, elevated=True, reason=f"Mount {dev}")

    def unmount_selected(self):
        dev, mnt = self._selected_device()
        if not dev:
            return
        if not mnt or mnt == "(Unmounted)":
            QMessageBox.information(self, "Not Mounted", f"{dev} is not currently mounted.")
            return
        q_dev = shlex.quote(dev)
        cmd = f"umount {q_dev} && echo '[+] Unmounted {dev}'"
        self.terminal.run_command(cmd, elevated=True, reason=f"Unmount {dev}")

    def fsck_selected(self):
        dev, mnt = self._selected_device()
        if not dev:
            return
        if mnt and mnt != "(Unmounted)":
            QMessageBox.warning(self, "Mounted Partition", f"Please unmount {dev} before running fsck.")
            return
        q_dev = shlex.quote(dev)
        cmd = f"fsck -n {q_dev}"
        self.terminal.run_command(cmd, elevated=True, reason=f"Filesystem Check {dev}")
