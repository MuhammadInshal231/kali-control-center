"""
Kali Linux Control Center - Live Streaming Terminal Dock
Provides an embedded terminal console with live QProcess execution and colorized output.
"""

from PyQt6.QtWidgets import (
    QFrame, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTextEdit, QApplication
)
from PyQt6.QtCore import Qt, QProcess, pyqtSignal
from PyQt6.QtGui import QFont, QTextCursor, QColor
from auth import AuthManager

class TerminalDock(QFrame):
    process_started = pyqtSignal(str)
    process_finished = pyqtSignal(int)
    output_received = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("TerminalDock")
        self.is_collapsed = False
        self.current_process = None
        self.on_complete_callback = None
        self.auth_manager = AuthManager.get_instance()
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 6, 12, 8)
        layout.setSpacing(6)

        # Header Bar
        header = QHBoxLayout()
        header.setSpacing(10)

        # Status icon & title
        self.status_icon = QLabel("●")
        self.status_icon.setStyleSheet("color: #00ff88; font-size: 13px;")

        title = QLabel("TERMINAL OUTPUT CONSOLE")
        title.setFont(QFont("Hack, Courier, monospace", 10, QFont.Weight.Bold))
        title.setStyleSheet("color: #8b949e; letter-spacing: 1px;")

        self.running_info = QLabel("[IDLE]")
        self.running_info.setFont(QFont("Hack, Courier, monospace", 9))
        self.running_info.setStyleSheet("color: #56606d;")

        header.addWidget(self.status_icon)
        header.addWidget(title)
        header.addWidget(self.running_info)
        header.addStretch()

        # Stop button
        self.stop_btn = QPushButton("⏹ Cancel")
        self.stop_btn.setFont(QFont("Hack, monospace", 9))
        self.stop_btn.setFixedHeight(26)
        self.stop_btn.setEnabled(False)
        self.stop_btn.setStyleSheet("""
            QPushButton {
                background-color: #3b1114;
                border: 1px solid #f85149;
                color: #f85149;
                padding: 2px 10px;
                border-radius: 4px;
            }
            QPushButton:hover { background-color: #55191d; color: #fff; }
            QPushButton:disabled { background: transparent; border: 1px solid #222; color: #444; }
        """)
        self.stop_btn.clicked.connect(self.stop_current_process)
        header.addWidget(self.stop_btn)

        # Clear button
        clear_btn = QPushButton("🗑 Clear")
        clear_btn.setFont(QFont("Hack, monospace", 9))
        clear_btn.setFixedHeight(26)
        clear_btn.setStyleSheet("""
            QPushButton {
                background-color: #161b22;
                border: 1px solid #30363d;
                color: #8b949e;
                padding: 2px 10px;
                border-radius: 4px;
            }
            QPushButton:hover { background-color: #21262d; color: #f0f6fc; }
        """)
        clear_btn.clicked.connect(self.clear_terminal)
        header.addWidget(clear_btn)

        # Copy button
        copy_btn = QPushButton("📋 Copy")
        copy_btn.setFont(QFont("Hack, monospace", 9))
        copy_btn.setFixedHeight(26)
        copy_btn.setStyleSheet("""
            QPushButton {
                background-color: #161b22;
                border: 1px solid #30363d;
                color: #8b949e;
                padding: 2px 10px;
                border-radius: 4px;
            }
            QPushButton:hover { background-color: #21262d; color: #f0f6fc; }
        """)
        copy_btn.clicked.connect(self.copy_output)
        header.addWidget(copy_btn)

        # Toggle Collapse Button
        self.toggle_btn = QPushButton("▼ Collapse")
        self.toggle_btn.setFont(QFont("Hack, monospace", 9))
        self.toggle_btn.setFixedHeight(26)
        self.toggle_btn.setStyleSheet("""
            QPushButton {
                background-color: #161b22;
                border: 1px solid #30363d;
                color: #8b949e;
                padding: 2px 10px;
                border-radius: 4px;
            }
            QPushButton:hover { background-color: #21262d; color: #f0f6fc; }
        """)
        self.toggle_btn.clicked.connect(self.toggle_dock)
        header.addWidget(self.toggle_btn)

        layout.addLayout(header)

        # Output Box
        self.output_view = QTextEdit()
        self.output_view.setObjectName("TerminalOutput")
        self.output_view.setReadOnly(True)
        self.output_view.setMinimumHeight(160)
        self.output_view.setMaximumHeight(260)
        self.output_view.setStyleSheet("""
            QTextEdit#TerminalOutput {
                background-color: #05080c;
                border: 1px solid #1a2332;
                border-radius: 6px;
                color: #00ff88;
                font-family: "Hack", "Fira Code", "DejaVu Sans Mono", monospace;
                font-size: 11px;
                line-height: 1.4;
                padding: 8px;
            }
        """)
        layout.addWidget(self.output_view)

        # Print banner
        self.append_text(
            "<span style='color:#56606d;'>// Kali Linux Control Center Live Terminal //</span><br>"
            "<span style='color:#00ff88;'>[root@kali-control-center ~]# ready</span><br>"
        )

    def append_text(self, html_or_text: str, is_html: bool = True):
        self.output_view.moveCursor(QTextCursor.MoveOperation.End)
        if is_html:
            self.output_view.insertHtml(html_or_text)
        else:
            self.output_view.insertPlainText(html_or_text)
        self.output_view.moveCursor(QTextCursor.MoveOperation.End)

    def append_command_header(self, cmd_str: str):
        self.append_text(
            f"<br><span style='color:#38bdf8;'>┌──(kali㉿control-center)-[<b>~</b>]</span><br>"
            f"<span style='color:#38bdf8;'>└─$</span> <span style='color:#f0f6fc;'><b>{cmd_str}</b></span><br>"
        )

    def append_stdout(self, text: str):
        # Escape HTML chars
        safe = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\n", "<br>")
        self.append_text(f"<span style='color:#00ff88;'>{safe}</span>")
        self.output_received.emit(text)

    def append_stderr(self, text: str):
        safe = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\n", "<br>")
        self.append_text(f"<span style='color:#f85149;'>{safe}</span>")
        self.output_received.emit(text)

    def append_info(self, text: str):
        self.append_text(f"<span style='color:#e3b341;'>[*] {text}</span><br>")

    def append_success(self, text: str):
        self.append_text(f"<span style='color:#26ff9a;'>[+] {text}</span><br>")

    def append_error(self, text: str):
        self.append_text(f"<span style='color:#f85149;'>[-] {text}</span><br>")

    def clear_terminal(self):
        self.output_view.clear()
        self.append_text("<span style='color:#56606d;'>[Terminal buffer cleared]</span><br>")

    def copy_output(self):
        clipboard = QApplication.clipboard()
        clipboard.setText(self.output_view.toPlainText())
        self.append_info("Copied terminal buffer to clipboard.")

    def toggle_dock(self):
        if self.is_collapsed:
            self.output_view.show()
            self.toggle_btn.setText("▼ Collapse")
            self.is_collapsed = False
        else:
            self.output_view.hide()
            self.toggle_btn.setText("▲ Expand")
            self.is_collapsed = True

    def run_command(self, cmd: str, elevated: bool = False, on_complete=None, reason="Execute command"):
        if self.current_process is not None and self.current_process.state() == QProcess.ProcessState.Running:
            self.append_error("A command is already running! Please wait or cancel it.")
            return False

        sudo_pass = None
        if elevated:
            sudo_pass = self.auth_manager.get_password(parent=self.window(), reason=reason)
            if not sudo_pass:
                self.append_error("Elevated execution cancelled: Authentication required.")
                return False

        # Make sure dock is visible when running commands
        if self.is_collapsed:
            self.toggle_dock()

        self.on_complete_callback = on_complete
        self.append_command_header(cmd)
        
        self.status_icon.setStyleSheet("color: #e3b341;")
        self.running_info.setText("[RUNNING]")
        self.running_info.setStyleSheet("color: #e3b341;")
        self.stop_btn.setEnabled(True)

        self.current_process = QProcess(self)
        self.current_process.setProcessChannelMode(QProcess.ProcessChannelMode.SeparateChannels)

        self.current_process.readyReadStandardOutput.connect(self._handle_stdout)
        self.current_process.readyReadStandardError.connect(self._handle_stderr)
        self.current_process.finished.connect(self._handle_finished)

        if elevated:
            # Run bash -c with sudo -S
            self.current_process.start("bash", ["-c", f"echo '{sudo_pass}' | sudo -S -p '' bash -c {repr(cmd)}"])
        else:
            self.current_process.start("bash", ["-c", cmd])

        self.process_started.emit(cmd)
        return True

    def _handle_stdout(self):
        if not self.current_process:
            return
        data = self.current_process.readAllStandardOutput().data().decode("utf-8", errors="replace")
        self.append_stdout(data)

    def _handle_stderr(self):
        if not self.current_process:
            return
        data = self.current_process.readAllStandardError().data().decode("utf-8", errors="replace")
        self.append_stderr(data)

    def _handle_finished(self, exit_code, exit_status):
        self.status_icon.setStyleSheet("color: #00ff88;")
        self.running_info.setText("[IDLE]")
        self.running_info.setStyleSheet("color: #56606d;")
        self.stop_btn.setEnabled(False)

        if exit_code == 0:
            self.append_success(f"Command completed successfully (exit code: 0).")
        else:
            self.append_error(f"Process terminated with exit code {exit_code}.")

        cb = self.on_complete_callback
        self.on_complete_callback = None
        self.current_process = None

        if cb:
            cb(exit_code)

        self.process_finished.emit(exit_code)

    def stop_current_process(self):
        if self.current_process and self.current_process.state() == QProcess.ProcessState.Running:
            self.append_error("Terminating running process...")
            self.current_process.terminate()
            QTimer.singleShot(2000, self._force_kill_if_needed)

    def _force_kill_if_needed(self):
        if self.current_process and self.current_process.state() == QProcess.ProcessState.Running:
            self.current_process.kill()
            self.append_error("Process forcibly killed.")

