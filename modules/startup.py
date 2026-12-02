"""
Kali Linux Control Center - Startup Applications Manager (v4.0)
Inspects, enables, disables, adds, and removes login autostart applications with StyledTableWidget.
"""

import os
import glob
import configparser
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidgetItem, QFrame, QScrollArea, QMessageBox, QDialog,
    QLineEdit, QFileDialog
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from theme import StyledTableWidget

def get_user_autostart_dir():
    target_dir = os.path.expanduser("~/.config/autostart")
    try:
        os.makedirs(target_dir, exist_ok=True)
        return target_dir
    except OSError:
        fallback_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "autostart")
        os.makedirs(fallback_dir, exist_ok=True)
        return fallback_dir

USER_AUTOSTART_DIR = get_user_autostart_dir()
SYSTEM_AUTOSTART_DIR = "/etc/xdg/autostart"

class StartupTab(QWidget):
    def __init__(self, terminal_dock, parent=None):
        super().__init__(parent)
        self.terminal = terminal_dock
        self.init_ui()
        self.load_startup_apps()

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
        title = QLabel("🚀 Startup Applications & Login Services")
        title.setFont(QFont("Cantarell, sans-serif", 16, QFont.Weight.Bold))
        title.setStyleSheet("color: #00ff88;")

        desc = QLabel("Manage programs and background utilities that automatically launch upon user login.")
        desc.setStyleSheet("color: #8b949e; font-size: 12px;")
        hdr_layout.addWidget(title)
        hdr_layout.addWidget(desc)
        layout.addWidget(hdr_frame)

        # 2. Main List Card with StyledTableWidget
        list_card = QFrame()
        list_card.setStyleSheet("""
            QFrame {
                background-color: #161b24;
                border: 1px solid #273142;
                border-radius: 10px;
                padding: 16px;
            }
        """)
        l_layout = QVBoxLayout(list_card)
        l_layout.setSpacing(14)

        btn_row = QHBoxLayout()
        add_btn = QPushButton("➕ Add Startup App")
        add_btn.setStyleSheet("""
            QPushButton {
                background-color: #0c3323;
                border: 1px solid #00ff88;
                color: #00ff88;
                font-weight: bold;
            }
            QPushButton:hover { background-color: #124d35; color: #fff; }
        """)
        add_btn.clicked.connect(self.show_add_dialog)
        btn_row.addWidget(add_btn)

        ref_btn = QPushButton("🔄 Refresh List")
        ref_btn.clicked.connect(self.load_startup_apps)
        btn_row.addWidget(ref_btn)
        btn_row.addStretch()

        l_layout.addLayout(btn_row)

        self.table = StyledTableWidget()
        self.table.configure_columns(
            ["Application Name", "Exec Command", "Status", "Actions"],
            stretch_cols=[1],
            content_cols=[0, 2],
            fixed_actions_col=3,
            actions_width=160
        )
        self.table.setMinimumHeight(420)
        l_layout.addWidget(self.table)

        layout.addWidget(list_card)
        layout.addStretch()

        scroll.setWidget(container)
        main_layout.addWidget(scroll)

    def load_startup_apps(self):
        self.table.setRowCount(0)
        seen_names = set()

        files = glob.glob(os.path.join(USER_AUTOSTART_DIR, "*.desktop")) + glob.glob(os.path.join(SYSTEM_AUTOSTART_DIR, "*.desktop"))

        for file_path in files:
            try:
                cp = configparser.ConfigParser(interpolation=None)
                cp.read(file_path)
                sec = "Desktop Entry"
                if sec not in cp:
                    continue

                name = cp[sec].get("Name", os.path.basename(file_path))
                if name in seen_names:
                    continue
                seen_names.add(name)

                cmd = cp[sec].get("Exec", "")
                hidden = cp[sec].get("Hidden", "false").lower() == "true"
                gnome_disabled = cp[sec].get("X-GNOME-Autostart-enabled", "true").lower() == "false"
                is_enabled = not (hidden or gnome_disabled)

                row = self.table.rowCount()
                self.table.insertRow(row)

                self.table.setItem(row, 0, QTableWidgetItem(name))
                self.table.setItem(row, 1, QTableWidgetItem(cmd))

                status_item = QTableWidgetItem("Active (Enabled)" if is_enabled else "Disabled")
                status_item.setForeground(Qt.GlobalColor.green if is_enabled else Qt.GlobalColor.gray)
                self.table.setItem(row, 2, status_item)

                act_widget = QWidget()
                act_layout = QHBoxLayout(act_widget)
                act_layout.setContentsMargins(4, 2, 4, 2)
                act_layout.setSpacing(6)

                toggle_btn = QPushButton("Disable" if is_enabled else "Enable")
                toggle_btn.clicked.connect(lambda _, fp=file_path, en=is_enabled: self.toggle_app_status(fp, en))
                act_layout.addWidget(toggle_btn)

                del_btn = QPushButton("🗑")
                del_btn.setToolTip("Remove from autostart")
                del_btn.clicked.connect(lambda _, fp=file_path: self.delete_startup_app(fp))
                act_layout.addWidget(del_btn)

                self.table.setCellWidget(row, 3, act_widget)
            except Exception:
                continue

    def toggle_app_status(self, file_path: str, current_state: bool):
        target_path = file_path
        if not file_path.startswith(USER_AUTOSTART_DIR):
            target_path = os.path.join(USER_AUTOSTART_DIR, os.path.basename(file_path))
            try:
                import shutil
                shutil.copy2(file_path, target_path)
            except Exception as e:
                self.terminal.append_error(f"Failed to override system autostart: {e}")
                return

        try:
            cp = configparser.ConfigParser(interpolation=None)
            cp.read(target_path)
            sec = "Desktop Entry"
            if sec not in cp:
                cp[sec] = {}
            new_hidden = "true" if current_state else "false"
            cp[sec]["Hidden"] = new_hidden
            cp[sec]["X-GNOME-Autostart-enabled"] = "false" if current_state else "true"
            with open(target_path, "w") as f:
                cp.write(f)
            self.load_startup_apps()
            self.terminal.append_success(f"Startup status changed for {os.path.basename(target_path)}")
        except Exception as e:
            self.terminal.append_error(f"Error toggling autostart: {e}")

    def delete_startup_app(self, file_path: str):
        reply = QMessageBox.question(
            self, "Remove Startup App",
            f"Are you sure you want to remove this application from startup?\n\n{file_path}",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            if file_path.startswith(USER_AUTOSTART_DIR):
                try:
                    os.remove(file_path)
                    self.load_startup_apps()
                    self.terminal.append_success(f"Removed {os.path.basename(file_path)}")
                except Exception as e:
                    self.terminal.append_error(f"Failed to remove file: {e}")
            else:
                self.toggle_app_status(file_path, True)

    def show_add_dialog(self):
        diag = QDialog(self)
        diag.setWindowTitle("Add Startup Application")
        diag.setFixedSize(450, 240)
        diag.setStyleSheet("background-color: #121720; color: #f0f6fc;")

        d_layout = QVBoxLayout(diag)
        d_layout.setSpacing(12)

        name_in = QLineEdit()
        name_in.setPlaceholderText("Application Name (e.g. Discord, My Script)")
        d_layout.addWidget(QLabel("Name:"))
        d_layout.addWidget(name_in)

        cmd_row = QHBoxLayout()
        cmd_in = QLineEdit()
        cmd_in.setPlaceholderText("Command or full binary path")
        cmd_row.addWidget(cmd_in)

        browse_btn = QPushButton("Browse...")
        browse_btn.clicked.connect(lambda: self._browse_binary(cmd_in))
        cmd_row.addWidget(browse_btn)

        d_layout.addWidget(QLabel("Command / Exec:"))
        d_layout.addLayout(cmd_row)

        comm_in = QLineEdit()
        comm_in.setPlaceholderText("Optional description")
        d_layout.addWidget(QLabel("Comment:"))
        d_layout.addWidget(comm_in)

        btn_box = QHBoxLayout()
        btn_box.addStretch()

        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(diag.reject)
        btn_box.addWidget(cancel_btn)

        save_btn = QPushButton("Save App")
        save_btn.setStyleSheet("background-color: #0c3323; border: 1px solid #00ff88; color: #00ff88;")
        save_btn.clicked.connect(lambda: self._save_new_app(diag, name_in.text(), cmd_in.text(), comm_in.text()))
        btn_box.addWidget(save_btn)
        d_layout.addLayout(btn_box)

        diag.exec()

    def _browse_binary(self, line_edit):
        f, _ = QFileDialog.getOpenFileName(self, "Select Executable Binary", "/usr/bin")
        if f:
            line_edit.setText(f)

    def _save_new_app(self, dialog, name, cmd, comment):
        if not name or not cmd:
            QMessageBox.warning(dialog, "Missing Fields", "Name and Command are required.")
            return

        slug = "".join(c for c in name.lower() if c.isalnum() or c in "-_")
        target_path = os.path.join(USER_AUTOSTART_DIR, f"{slug}.desktop")

        content = f"""[Desktop Entry]
Type=Application
Name={name}
Exec={cmd}
Comment={comment}
Hidden=false
NoDisplay=false
X-GNOME-Autostart-enabled=true
"""
        try:
            with open(target_path, "w") as f:
                f.write(content)
            dialog.accept()
            self.load_startup_apps()
            self.terminal.append_success(f"Added new startup app: {name}")
        except Exception as e:
            QMessageBox.critical(dialog, "Error", f"Failed to save file: {e}")
