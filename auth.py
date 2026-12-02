"""
Kali Linux Control Center - Authentication & Privilege Escalation Engine (v4.0)
Provides a retro terminal-styled password modal and in-memory session cache.
"""

import sys
import time
import subprocess
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QFrame, QGraphicsDropShadowEffect
)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QObject
from PyQt6.QtGui import QColor, QFont

class AuthManager(QObject):
    session_changed = pyqtSignal(bool, int)  # (is_active, remaining_seconds)

    _instance = None

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = AuthManager()
        return cls._instance

    def __init__(self):
        super().__init__()
        self._cached_password = None
        self._auth_timestamp = 0
        self._timeout_seconds = 15 * 60  # 15 minutes
        
        self._timer = QTimer(self)
        self._timer.setInterval(1000)
        self._timer.timeout.connect(self._check_timeout)
        self._timer.start()

    def is_authenticated(self) -> bool:
        if self._cached_password is None:
            return False
        if time.time() - self._auth_timestamp > self._timeout_seconds:
            self.lock_session()
            return False
        return True

    def get_remaining_seconds(self) -> int:
        if not self.is_authenticated():
            return 0
        remaining = int(self._timeout_seconds - (time.time() - self._auth_timestamp))
        return max(0, remaining)

    def set_authenticated(self, password: str):
        self._cached_password = password
        self._auth_timestamp = time.time()
        self.session_changed.emit(True, self.get_remaining_seconds())

    def lock_session(self):
        self._cached_password = None
        self._auth_timestamp = 0
        self.session_changed.emit(False, 0)

    def _check_timeout(self):
        if self.is_authenticated():
            remaining = self.get_remaining_seconds()
            self.session_changed.emit(True, remaining)
        else:
            if self._cached_password is not None:
                self.lock_session()

    def get_password(self, parent=None, reason="Administrative Privileges Required") -> str | None:
        if self.is_authenticated():
            return self._cached_password

        # Show stylish terminal-style popup
        dialog = TerminalAuthDialog(reason=reason, parent=parent)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            password = dialog.get_entered_password()
            if self.verify_password(password):
                self.set_authenticated(password)
                return password
            else:
                dialog.show_error("Authentication failed: Incorrect password")
        return None

    def verify_password(self, password: str) -> bool:
        """Verifies sudo password using sudo -S -v"""
        try:
            p = subprocess.Popen(
                ["sudo", "-S", "-v"],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            _, stderr = p.communicate(input=f"{password}\n", timeout=5)
            return p.returncode == 0
        except Exception:
            return False


class TerminalAuthDialog(QDialog):
    """
    Retro hacker terminal-styled password dialog.
    Pitch black background, glowing green text, animated blinking prompt.
    """
    def __init__(self, reason="Elevated privilege required", parent=None):
        super().__init__(parent)
        self.reason = reason
        self.password_value = ""
        self.cursor_blink_state = True
        self.init_ui()

        # Blinking cursor timer
        self.blink_timer = QTimer(self)
        self.blink_timer.setInterval(500)
        self.blink_timer.timeout.connect(self._toggle_blink)
        self.blink_timer.start()

    def _toggle_blink(self):
        self.cursor_blink_state = not self.cursor_blink_state
        self.cursor_symbol.setText("█" if self.cursor_blink_state else " ")

    def init_ui(self):
        self.setWindowTitle("KALI PRIVILEGE ESCALATION [AUTHENTICATION]")
        self.setFixedSize(540, 290)
        self.setWindowFlags(Qt.WindowType.Dialog | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(10, 10, 10, 10)

        container = QFrame()
        container.setStyleSheet("""
            QFrame {
                background-color: #05080c;
                border: 2px solid #00ff88;
                border-radius: 10px;
            }
        """)
        
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(25)
        shadow.setColor(QColor(0, 255, 136, 120))
        shadow.setOffset(0, 0)
        container.setGraphicsEffect(shadow)

        layout = QVBoxLayout(container)
        layout.setContentsMargins(20, 16, 20, 20)
        layout.setSpacing(12)

        # Terminal Header Bar
        header_layout = QHBoxLayout()
        header_dots = QLabel("🔴 🟡 🟢")
        header_dots.setStyleSheet("font-size: 11px;")
        
        header_title = QLabel("root@kali-auth: ~ # sudo")
        header_title.setFont(QFont("Hack, Courier, monospace", 11, QFont.Weight.Bold))
        header_title.setStyleSheet("color: #00ff88; letter-spacing: 1px;")

        close_btn = QPushButton("✕")
        close_btn.setFixedSize(24, 24)
        close_btn.setStyleSheet("""
            QPushButton {
                background: transparent;
                color: #8b949e;
                border: none;
                font-weight: bold;
                font-size: 14px;
            }
            QPushButton:hover { color: #ff5555; }
        """)
        close_btn.clicked.connect(self.reject)

        header_layout.addWidget(header_dots)
        header_layout.addWidget(header_title)
        header_layout.addStretch()
        header_layout.addWidget(close_btn)
        layout.addLayout(header_layout)

        # Divider
        divider = QFrame()
        divider.setFrameShape(QFrame.Shape.HLine)
        divider.setStyleSheet("background-color: #1a2f26; max-height: 1px;")
        layout.addWidget(divider)

        # Prompt Info
        info_label = QLabel(f"[!] {self.reason}")
        info_label.setFont(QFont("Hack, Courier, monospace", 10))
        info_label.setStyleSheet("color: #38bdf8; padding: 2px 0;")
        info_label.setWordWrap(True)
        layout.addWidget(info_label)

        sub_info = QLabel("[sudo] password for current user:")
        sub_info.setFont(QFont("Hack, Courier, monospace", 10))
        sub_info.setStyleSheet("color: #00ff88;")
        layout.addWidget(sub_info)

        # Password Input Frame
        input_frame = QFrame()
        input_frame.setStyleSheet("""
            QFrame {
                background-color: #0b1118;
                border: 1px solid #00ff88;
                border-radius: 6px;
            }
        """)
        input_layout = QHBoxLayout(input_frame)
        input_layout.setContentsMargins(10, 4, 10, 4)

        prompt_sym = QLabel("❯")
        prompt_sym.setStyleSheet("color: #00ff88; font-weight: bold; font-size: 14px;")
        input_layout.addWidget(prompt_sym)

        self.pass_input = QLineEdit()
        self.pass_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.pass_input.setFont(QFont("Hack, Courier, monospace", 12))
        self.pass_input.setStyleSheet("""
            QLineEdit {
                background: transparent;
                border: none;
                color: #ffffff;
                selection-background-color: #00ff88;
                selection-color: #000000;
            }
        """)
        self.pass_input.returnPressed.connect(self.accept_input)
        input_layout.addWidget(self.pass_input)

        self.cursor_symbol = QLabel("█")
        self.cursor_symbol.setStyleSheet("color: #00ff88; font-weight: bold; font-size: 12px;")
        input_layout.addWidget(self.cursor_symbol)

        layout.addWidget(input_frame)

        # Status / Error Label
        self.err_label = QLabel("")
        self.err_label.setFont(QFont("Hack, Courier, monospace", 9))
        self.err_label.setStyleSheet("color: #f85149;")
        layout.addWidget(self.err_label)

        # Bottom Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        cancel_btn = QPushButton("CANCEL [ESC]")
        cancel_btn.setFont(QFont("Hack, monospace", 10))
        cancel_btn.setStyleSheet("""
            QPushButton {
                background-color: #161b22;
                border: 1px solid #30363d;
                color: #8b949e;
                padding: 6px 14px;
                border-radius: 6px;
            }
            QPushButton:hover { background-color: #21262d; color: #f0f6fc; }
        """)
        cancel_btn.clicked.connect(self.reject)

        auth_btn = QPushButton("AUTHENTICATE ↵")
        auth_btn.setFont(QFont("Hack, monospace", 10, QFont.Weight.Bold))
        auth_btn.setStyleSheet("""
            QPushButton {
                background-color: #0c3323;
                border: 1px solid #00ff88;
                color: #00ff88;
                padding: 6px 18px;
                border-radius: 6px;
            }
            QPushButton:hover { background-color: #134e36; color: #ffffff; }
        """)
        auth_btn.clicked.connect(self.accept_input)

        btn_layout.addWidget(cancel_btn)
        btn_layout.addWidget(auth_btn)
        layout.addLayout(btn_layout)

        outer_layout.addWidget(container)
        self.pass_input.setFocus()

    def show_error(self, message: str):
        self.err_label.setText(f"[-] {message}")
        self.pass_input.clear()
        self.pass_input.setFocus()

    def accept_input(self):
        self.password_value = self.pass_input.text()
        if not self.password_value:
            self.show_error("Password cannot be blank")
            return
        self.accept()

    def get_entered_password(self) -> str:
        return self.password_value
