import os
import pwd
import grp
import shlex
import subprocess
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidgetItem, QFrame, QLineEdit, QComboBox, QTextEdit, QMessageBox
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QFont
from theme import StyledTableWidget


class UsersWorker(QThread):
    data_ready = pyqtSignal(list, str)

    def run(self):
        users = []
        sudo_members = set()
        try:
            for gname in ("sudo", "wheel", "admin"):
                try:
                    sudo_members.update(grp.getgrnam(gname).gr_mem)
                except KeyError:
                    pass
            for entry in pwd.getpwall():
                if entry.pw_uid >= 1000 or entry.pw_uid == 0:
                    if entry.pw_shell not in ("/usr/sbin/nologin", "/bin/false"):
                        is_sudo = "Yes" if (entry.pw_name in sudo_members or entry.pw_uid == 0) else "No"
                        users.append((entry.pw_name, str(entry.pw_uid), entry.pw_dir, entry.pw_shell, is_sudo))
        except Exception:
            pass

        auth_keys = ""
        auth_path = os.path.expanduser("~/.ssh/authorized_keys")
        if os.path.exists(auth_path):
            try:
                with open(auth_path) as f:
                    auth_keys = f.read()
            except Exception:
                pass

        self.data_ready.emit(users, auth_keys)


class UsersKeysTab(QWidget):
    def __init__(self, terminal_dock, parent=None):
        super().__init__(parent)
        self.terminal = terminal_dock
        self.worker = None
        self.init_ui()
        self.refresh_users()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(14)

        header = QHBoxLayout()
        title = QLabel("🔑 Users, Groups & SSH Keys")
        title.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        header.addWidget(title)
        header.addStretch()
        refresh_btn = QPushButton("🔄 Refresh")
        refresh_btn.clicked.connect(self.refresh_users)
        header.addWidget(refresh_btn)
        layout.addLayout(header)

        self.users_table = StyledTableWidget()
        self.users_table.setColumnCount(5)
        self.users_table.setHorizontalHeaderLabels(["Username", "UID", "Home", "Shell", "Sudoer"])
        self.users_table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.users_table)

        ssh_card = QFrame()
        ssh_card.setObjectName("CardFrame")
        ssh_layout = QVBoxLayout(ssh_card)
        ssh_title = QLabel("SSH Key Pair Generator & Authorized Keys")
        ssh_title.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        ssh_layout.addWidget(ssh_title)

        gen_row = QHBoxLayout()
        self.key_type_combo = QComboBox()
        self.key_type_combo.addItems(["ed25519", "rsa"])
        gen_row.addWidget(self.key_type_combo)

        self.key_comment_input = QLineEdit()
        self.key_comment_input.setPlaceholderText("Key comment (e.g. kali@workstation)")
        gen_row.addWidget(self.key_comment_input)

        gen_btn = QPushButton("Generate SSH Key")
        gen_btn.clicked.connect(self.generate_ssh_key)
        gen_row.addWidget(gen_btn)
        ssh_layout.addLayout(gen_row)

        ssh_layout.addWidget(QLabel("~/.ssh/authorized_keys:"))
        self.auth_keys_edit = QTextEdit()
        self.auth_keys_edit.setMaximumHeight(120)
        ssh_layout.addWidget(self.auth_keys_edit)

        save_keys_btn = QPushButton("💾 Save authorized_keys")
        save_keys_btn.clicked.connect(self.save_authorized_keys)
        ssh_layout.addWidget(save_keys_btn)

        layout.addWidget(ssh_card)

    def refresh_users(self):
        if self.worker and self.worker.isRunning():
            return
        self.worker = UsersWorker()
        self.worker.data_ready.connect(self.on_users_data)
        self.worker.start()

    def on_users_data(self, users, auth_keys):
        self.users_table.setRowCount(len(users))
        for row, (uname, uid, home, shell, is_sudo) in enumerate(users):
            self.users_table.setItem(row, 0, QTableWidgetItem(uname))
            self.users_table.setItem(row, 1, QTableWidgetItem(uid))
            self.users_table.setItem(row, 2, QTableWidgetItem(home))
            self.users_table.setItem(row, 3, QTableWidgetItem(shell))
            self.users_table.setItem(row, 4, QTableWidgetItem(is_sudo))
        self.auth_keys_edit.setPlainText(auth_keys)

    def generate_ssh_key(self):
        ktype = self.key_type_combo.currentText()
        comment = self.key_comment_input.text().strip() or "kali-control-center"
        key_path = os.path.expanduser(f"~/.ssh/id_{ktype}")
        if os.path.exists(key_path):
            QMessageBox.warning(self, "Key Exists", f"{key_path} already exists.")
            return
        q_comment = shlex.quote(comment)
        q_path = shlex.quote(key_path)
        bits_flag = "-b 4096" if ktype == "rsa" else ""
        cmd = (
            f"mkdir -p ~/.ssh && chmod 700 ~/.ssh && "
            f"ssh-keygen -t {ktype} {bits_flag} -C {q_comment} -f {q_path} -N '' && "
            f"echo '[+] Generated {key_path}.pub:' && cat {q_path}.pub"
        )
        self.terminal.run_command(cmd, elevated=False, reason="Generate SSH Key Pair")

    def save_authorized_keys(self):
        ssh_dir = os.path.expanduser("~/.ssh")
        auth_path = os.path.join(ssh_dir, "authorized_keys")
        try:
            os.makedirs(ssh_dir, mode=0o700, exist_ok=True)
            with open(auth_path, "w") as f:
                f.write(self.auth_keys_edit.toPlainText())
            os.chmod(auth_path, 0o600)
            self.terminal.append_success("Saved ~/.ssh/authorized_keys with 0600 permissions.")
        except Exception as e:
            QMessageBox.critical(self, "Save Error", str(e))
