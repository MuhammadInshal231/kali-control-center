import os
import shlex
import subprocess
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QSpinBox, QLineEdit, QTextEdit, QCheckBox,
    QComboBox, QMessageBox, QScrollArea
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QFont


class BootWorker(QThread):
    data_ready = pyqtSignal(dict)

    def run(self):
        info = {
            "timeout": 5,
            "cmdline": "quiet splash",
            "current_theme": "",
            "themes": [],
            "efi_entries": "efibootmgr not available or non-UEFI system."
        }
        grub_file = "/etc/default/grub"
        if os.path.exists(grub_file):
            try:
                with open(grub_file) as f:
                    for line in f:
                        line = line.strip()
                        if line.startswith("GRUB_TIMEOUT="):
                            val = line.split("=", 1)[1].strip().strip('"').strip("'")
                            if val.lstrip("-").isdigit():
                                info["timeout"] = int(val)
                        elif line.startswith("GRUB_CMDLINE_LINUX_DEFAULT="):
                            info["cmdline"] = line.split("=", 1)[1].strip().strip('"').strip("'")
                        elif line.startswith("GRUB_THEME="):
                            info["current_theme"] = line.split("=", 1)[1].strip().strip('"').strip("'")
            except Exception:
                pass

        themes_dir = "/boot/grub/themes"
        if os.path.isdir(themes_dir):
            try:
                for entry in sorted(os.listdir(themes_dir)):
                    theme_txt = os.path.join(themes_dir, entry, "theme.txt")
                    if os.path.isfile(theme_txt):
                        info["themes"].append((entry, theme_txt))
            except Exception:
                pass

        try:
            res = subprocess.run(["which", "efibootmgr"], capture_output=True, text=True)
            if res.returncode == 0:
                efi = subprocess.run(["efibootmgr"], capture_output=True, text=True, timeout=5)
                if efi.stdout.strip():
                    info["efi_entries"] = efi.stdout.strip()
        except Exception:
            pass

        self.data_ready.emit(info)


class BootTab(QWidget):
    def __init__(self, terminal_dock, parent=None):
        super().__init__(parent)
        self.terminal = terminal_dock
        self.worker = None
        self.init_ui()
        self.refresh_boot_info()

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        main_layout.addWidget(scroll)

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(14)
        scroll.setWidget(container)

        header = QHBoxLayout()
        title = QLabel("🥾 GRUB & Boot Configuration")
        title.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        header.addWidget(title)
        header.addStretch()
        refresh_btn = QPushButton("🔄 Refresh")
        refresh_btn.clicked.connect(self.refresh_boot_info)
        header.addWidget(refresh_btn)
        layout.addLayout(header)

        grub_card = QFrame()
        grub_card.setObjectName("CardFrame")
        grub_layout = QVBoxLayout(grub_card)
        grub_title = QLabel("GRUB Timeout & Kernel Parameters (/etc/default/grub)")
        grub_title.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        grub_layout.addWidget(grub_title)

        to_row = QHBoxLayout()
        to_row.addWidget(QLabel("GRUB_TIMEOUT (seconds, -1 for indefinite):"))
        self.timeout_spin = QSpinBox()
        self.timeout_spin.setRange(-1, 60)
        self.timeout_spin.setValue(5)
        to_row.addWidget(self.timeout_spin)
        grub_layout.addLayout(to_row)

        grub_layout.addWidget(QLabel("GRUB_CMDLINE_LINUX_DEFAULT:"))
        self.cmdline_input = QLineEdit()
        grub_layout.addWidget(self.cmdline_input)

        flags_row = QHBoxLayout()
        self.cb_mitigations = QCheckBox("mitigations=off")
        self.cb_mitigations.toggled.connect(lambda c: self._toggle_flag("mitigations=off", c))
        flags_row.addWidget(self.cb_mitigations)

        self.cb_ipv6 = QCheckBox("ipv6.disable=1")
        self.cb_ipv6.toggled.connect(lambda c: self._toggle_flag("ipv6.disable=1", c))
        flags_row.addWidget(self.cb_ipv6)
        grub_layout.addLayout(flags_row)

        apply_grub_btn = QPushButton("💾 Save GRUB Config & Run update-grub")
        apply_grub_btn.clicked.connect(self.apply_grub_config)
        grub_layout.addWidget(apply_grub_btn)
        layout.addWidget(grub_card)

        theme_card = QFrame()
        theme_card.setObjectName("CardFrame")
        theme_layout = QVBoxLayout(theme_card)
        theme_title = QLabel("GRUB Theme Manager (/boot/grub/themes/)")
        theme_title.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        theme_layout.addWidget(theme_title)

        self.current_theme_lbl = QLabel("Active GRUB Theme: Default / None")
        theme_layout.addWidget(self.current_theme_lbl)

        theme_row = QHBoxLayout()
        self.theme_combo = QComboBox()
        self.theme_combo.currentIndexChanged.connect(self.on_theme_preview)
        theme_row.addWidget(self.theme_combo)

        apply_theme_btn = QPushButton("🎨 Apply GRUB Theme")
        apply_theme_btn.clicked.connect(self.apply_grub_theme)
        theme_row.addWidget(apply_theme_btn)
        theme_layout.addLayout(theme_row)

        self.theme_preview_box = QTextEdit()
        self.theme_preview_box.setReadOnly(True)
        self.theme_preview_box.setMaximumHeight(110)
        theme_layout.addWidget(self.theme_preview_box)
        layout.addWidget(theme_card)

        efi_card = QFrame()
        efi_card.setObjectName("CardFrame")
        efi_layout = QVBoxLayout(efi_card)
        efi_title = QLabel("UEFI Boot Entries (efibootmgr)")
        efi_title.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        efi_layout.addWidget(efi_title)

        self.efi_output = QTextEdit()
        self.efi_output.setReadOnly(True)
        self.efi_output.setMaximumHeight(130)
        efi_layout.addWidget(self.efi_output)
        layout.addWidget(efi_card)

        layout.addStretch()

    def refresh_boot_info(self):
        if self.worker and self.worker.isRunning():
            return
        self.worker = BootWorker()
        self.worker.data_ready.connect(self.on_boot_data)
        self.worker.start()

    def on_boot_data(self, info):
        self.timeout_spin.setValue(info["timeout"])
        cmdline = info["cmdline"]
        self.cmdline_input.setText(cmdline)
        tokens = cmdline.split()
        self.cb_mitigations.blockSignals(True)
        self.cb_ipv6.blockSignals(True)
        self.cb_mitigations.setChecked("mitigations=off" in tokens)
        self.cb_ipv6.setChecked("ipv6.disable=1" in tokens)
        self.cb_mitigations.blockSignals(False)
        self.cb_ipv6.blockSignals(False)

        cur_theme = info["current_theme"]
        self.current_theme_lbl.setText(f"Active GRUB Theme: {cur_theme or 'Default / None'}")
        self.theme_combo.clear()
        for name, path in info["themes"]:
            self.theme_combo.addItem(name, path)
            if cur_theme == path:
                self.theme_combo.setCurrentIndex(self.theme_combo.count() - 1)
        if self.theme_combo.count() == 0:
            self.theme_preview_box.setPlainText("No custom themes found in /boot/grub/themes/.")

        self.efi_output.setPlainText(info["efi_entries"])

    def on_theme_preview(self):
        path = self.theme_combo.currentData()
        if not path or not os.path.isfile(path):
            return
        try:
            with open(path) as f:
                lines = [next(f) for _ in range(15)]
            self.theme_preview_box.setPlainText(f"Path: {path}\n\n" + "".join(lines))
        except Exception as e:
            self.theme_preview_box.setPlainText(f"Path: {path}\nCould not preview: {e}")

    def _toggle_flag(self, flag, enabled):
        tokens = self.cmdline_input.text().split()
        if enabled and flag not in tokens:
            tokens.append(flag)
        elif not enabled and flag in tokens:
            tokens = [t for t in tokens if t != flag]
        self.cmdline_input.setText(" ".join(tokens))

    def apply_grub_config(self):
        timeout = self.timeout_spin.value()
        cmdline = self.cmdline_input.text().strip()
        if not os.path.exists("/etc/default/grub"):
            QMessageBox.warning(self, "Missing GRUB", "/etc/default/grub not found on this system.")
            return
        reply = QMessageBox.question(
            self,
            "Confirm GRUB Update",
            f"Modify /etc/default/grub (timeout={timeout}) and run update-grub?\nIncorrect boot parameters can prevent booting.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        escaped_cmd = cmdline.replace("|", "\\|").replace("&", "\\&")
        cmd = (
            f"cp /etc/default/grub /etc/default/grub.bak && "
            f"sed -i 's|^GRUB_TIMEOUT=.*|GRUB_TIMEOUT={timeout}|' /etc/default/grub && "
            f"sed -i 's|^GRUB_CMDLINE_LINUX_DEFAULT=.*|GRUB_CMDLINE_LINUX_DEFAULT=\"{escaped_cmd}\"|' /etc/default/grub && "
            f"(command -v update-grub >/dev/null 2>&1 && update-grub || grub-mkconfig -o /boot/grub/grub.cfg) && "
            f"echo '[+] GRUB updated successfully (timeout={timeout}).'"
        )
        self.terminal.run_command(cmd, elevated=True, reason="Update GRUB Configuration")

    def apply_grub_theme(self):
        path = self.theme_combo.currentData()
        if not path:
            QMessageBox.warning(self, "No Theme", "No GRUB theme selected.")
            return
        if not os.path.exists("/etc/default/grub"):
            QMessageBox.warning(self, "Missing GRUB", "/etc/default/grub not found on this system.")
            return
        q_path = shlex.quote(path)
        cmd = (
            f"cp /etc/default/grub /etc/default/grub.bak && "
            f"if grep -qE '^#?GRUB_THEME=' /etc/default/grub; then "
            f"sed -i 's|^#\\?GRUB_THEME=.*|GRUB_THEME=\"{path}\"|' /etc/default/grub; "
            f"else echo 'GRUB_THEME=\"{path}\"' >> /etc/default/grub; fi && "
            f"(command -v update-grub >/dev/null 2>&1 && update-grub || grub-mkconfig -o /boot/grub/grub.cfg) && "
            f"echo '[+] GRUB theme applied: '{q_path}"
        )
        self.terminal.run_command(cmd, elevated=True, reason="Apply GRUB Theme")
