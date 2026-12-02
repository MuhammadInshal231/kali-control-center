"""
Kali Linux Control Center - Master Application (Blueprint 3.0 & Windows 11 UI Overhaul)
Windows 11 Fluent Design Architecture: 270px Left Navigation Rail, Breadcrumb Bar,
Maximized Full-Screen Startup, Sticky Breadcrumb Bar, and Time & Language Integration.
"""

import sys
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QFrame, QLabel, QLineEdit, QListWidget, QListWidgetItem,
    QStackedWidget, QPushButton, QSplitter
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QIcon, QGuiApplication

from theme import MAIN_STYLE_SHEET, DRAGON_SVG, KALI_COLORS, BreadcrumbBar
from auth import AuthManager, TerminalAuthDialog
from terminal import TerminalDock

# Submodules
from modules.dashboard import DashboardTab
from modules.maintenance import MaintenanceTab
from modules.appearance import AppearanceTab
from modules.datetime_module import DateTimeTab
from modules.tweaks import TweaksTab
from modules.display import DisplayTab
from modules.network import NetworkTab
from modules.sensors_audio import SensorsAudioTab
from modules.startup import StartupTab
from modules.services import ServicesTab
from modules.tools_hub import ToolsHubTab
from modules.security import SecurityTab
from modules.power import PowerTab
from modules.storage import StorageTab
from modules.peripherals import PeripheralsTab
from modules.users_keys import UsersKeysTab
from modules.backup import BackupTab
from modules.boot import BootTab
from modules.kernel_modules import KernelModulesTab
from modules.swap_zram import SwapZramTab

NAVIGATION_ITEMS = [
    ("dashboard", "📊  System & Dashboard", "System vitals, OpSec identity, CPU governor, power actions", "System"),
    ("updates", "🔄  System Updates", "Smart 2-step upgrade, packages analysis, cache cleaner", "Maintenance"),
    ("appearance", "🎨  Personalization & OpSec", "Wallpapers, themes, Hacking & Screen-Share Safe modes", "Personalization"),
    ("datetime", "🕒  Time & Language", "Date, live clock, timezone, and NTP network synchronization", "Time & Language"),
    ("tweaks", "⚙️  XFCE Desktop Tweaks", "Desktop icons, compositor vsync, panel autohide & sizing", "Personalization"),
    ("display", "🖥️  Display & Graphics", "Resolution, persistent 144Hz refresh rate, multi-monitor, night light", "System"),
    ("network", "🌐  Network & Internet", "Live Wi-Fi, MAC randomizer, 1-click DNS switcher, /etc/hosts", "Network"),
    ("sensors", "🌡️  Hardware & Audio", "CPU/GPU temperatures, fan speeds, battery, PipeWire volume", "Hardware"),
    ("startup", "🚀  Startup Applications", "Login autostart apps manager, enable/disable/add", "Apps"),
    ("services", "🔧  Services Manager", "SSH, Apache, MySQL, Postgres, Tor, Docker control", "System"),
    ("tools", "📦  Pentest Tools & Staging", "Top 10 Kali essentials, rockyou unpacker, payload server", "Tools"),
    ("security", "🛡️  Privacy & Security", "UFW rules, open ports (ss -tuln), live log viewer", "Security"),
    ("power", "⚡  Power & Thermal", "CPU governor, TLP, battery thresholds, sleep policy", "System"),
    ("storage", "💾  Storage & Disk Mounts", "Partition layout, 1-click mount/unmount, fsck & alerts", "Hardware"),
    ("peripherals", "🎧  Bluetooth & Peripherals", "Bluetooth devices, touchpad & mouse settings", "Hardware"),
    ("users_keys", "🔑  Users, Groups & SSH Keys", "Local users, sudoers, SSH key generator & authorized_keys", "Security"),
    ("backup", "📦  Backups & Snapshots", "Timeshift snapshots, Rsync config backup, profile export", "Maintenance"),
    ("boot", "🥾  GRUB & Boot Config", "GRUB timeout, kernel parameters, UEFI boot entries", "System"),
    ("kernel_modules", "🧩  Kernel & Modules", "Loaded modules (lsmod), modprobe blacklist editor", "System"),
    ("swap_zram", "🔥  Swap & ZRAM", "Active swap/ZRAM usage, ZRAM toggle, vm.swappiness", "System"),
]

class KaliControlCenter(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Kali Linux Control Center v4.0")
        icon_path = os.path.join(BASE_DIR, "assets", "icon.png")
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))
        
        # Phase 3.1: Enforce full-screen / maximized startup with responsive minimum
        self.setMinimumSize(1024, 700)

        self.auth_manager = AuthManager.get_instance()
        self.auth_manager.session_changed.connect(self.on_session_state_changed)

        self.init_ui()

    def init_ui(self):
        self.setStyleSheet(MAIN_STYLE_SHEET)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        root_layout = QVBoxLayout(central_widget)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # 1. Top Header Frame (Windows 11 Fluent Header)
        header = self._create_header_bar()
        root_layout.addWidget(header)

        # 2. Main Splitter for Body View and Collapsible Terminal
        v_splitter = QSplitter(Qt.Orientation.Vertical)
        v_splitter.setHandleWidth(1)

        # Body Frame (Left Rail 270px + Right Viewport fluid flex:1)
        body_frame = QFrame()
        body_layout = QHBoxLayout(body_frame)
        body_layout.setContentsMargins(0, 0, 0, 0)
        body_layout.setSpacing(0)

        # Phase 1.1: Fixed Left Navigation Rail (270px)
        self.sidebar_frame = self._create_sidebar()
        body_layout.addWidget(self.sidebar_frame)

        # Phase 1.1: Right Content Viewport (Fluid Width flex: 1)
        right_viewport = QFrame()
        right_layout = QVBoxLayout(right_viewport)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(0)

        # Phase 1.3: Sticky Breadcrumb Bar (Category > Sub-page)
        self.breadcrumb_bar = BreadcrumbBar()
        right_layout.addWidget(self.breadcrumb_bar)

        # Content Stack
        self.stack = QStackedWidget()
        self.stack.setObjectName("ContentStack")
        right_layout.addWidget(self.stack, 1)

        body_layout.addWidget(right_viewport, 1)
        v_splitter.addWidget(body_frame)

        # 3. Persistent Bottom Mini-Terminal
        self.terminal_dock = TerminalDock()
        v_splitter.addWidget(self.terminal_dock)

        # 76% body viewport height, 24% terminal dock
        v_splitter.setStretchFactor(0, 76)
        v_splitter.setStretchFactor(1, 24)

        root_layout.addWidget(v_splitter, 1)

        # 4. Instantiate Tabs and Add to Stack
        self._init_tabs()

        self.sidebar_list.setCurrentRow(0)

    def _create_header_bar(self) -> QFrame:
        header = QFrame()
        header.setObjectName("HeaderFrame")
        header.setFixedHeight(58)

        h_layout = QHBoxLayout(header)
        h_layout.setContentsMargins(18, 8, 18, 8)
        h_layout.setSpacing(16)

        from PyQt6.QtGui import QPixmap
        logo_lbl = QLabel()
        logo_pix = QPixmap()
        logo_pix.loadFromData(bytearray(DRAGON_SVG, "utf-8"), "SVG")
        logo_lbl.setPixmap(logo_pix.scaled(36, 36, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        logo_lbl.setFixedSize(36, 36)
        h_layout.addWidget(logo_lbl)

        title_lbl = QLabel("KALI CONTROL CENTER")
        title_lbl.setFont(QFont("Segoe UI, Cantarell, sans-serif", 13, QFont.Weight.Bold))
        title_lbl.setStyleSheet("color: #F97316; letter-spacing: 1.2px;")
        h_layout.addWidget(title_lbl)

        h_layout.addSpacing(24)

        # Global Search Bar
        self.search_bar = QLineEdit()
        self.search_bar.setObjectName("SearchBar")
        self.search_bar.setPlaceholderText("🔍 Search settings, tools, services, or actions (Ctrl+F)...")
        self.search_bar.setFixedWidth(420)
        self.search_bar.textChanged.connect(self.on_search_text_changed)
        h_layout.addWidget(self.search_bar)

        h_layout.addStretch()

        # Session Auth Badge & Lock Button
        self.session_badge = QLabel("🔓 Sudo: Locked")
        self.session_badge.setFont(QFont("Hack, monospace", 10, QFont.Weight.Bold))
        self.session_badge.setStyleSheet("""
            QLabel {
                background-color: #242424;
                color: #A0A0A0;
                border: 1px solid #383838;
                border-radius: 6px;
                padding: 6px 12px;
            }
        """)
        h_layout.addWidget(self.session_badge)

        self.auth_action_btn = QPushButton("Unlock")
        self.auth_action_btn.setFixedHeight(30)
        self.auth_action_btn.setStyleSheet("""
            QPushButton {
                background-color: #141418;
                border: 1px solid #F97316;
                color: #F97316;
                font-weight: bold;
                padding: 4px 14px;
                border-radius: 6px;
            }
            QPushButton:hover { background-color: #10592e; color: #fff; }
        """)
        self.auth_action_btn.clicked.connect(self.toggle_auth_session)
        h_layout.addWidget(self.auth_action_btn)

        return header

    def _create_sidebar(self) -> QFrame:
        sidebar = QFrame()
        sidebar.setObjectName("SidebarFrame")
        sidebar.setFixedWidth(270)  # Phase 1.1: Fixed 270px Navigation Rail

        s_layout = QVBoxLayout(sidebar)
        s_layout.setContentsMargins(8, 10, 8, 10)
        s_layout.setSpacing(4)

        self.sidebar_list = QListWidget()
        self.sidebar_list.setObjectName("SidebarList")

        for key, label_text, desc, category in NAVIGATION_ITEMS:
            item = QListWidgetItem(label_text)
            item.setData(Qt.ItemDataRole.UserRole, key)
            item.setData(Qt.ItemDataRole.UserRole + 1, category)
            item.setToolTip(desc)
            self.sidebar_list.addItem(item)

        self.sidebar_list.currentRowChanged.connect(self.on_nav_changed)
        s_layout.addWidget(self.sidebar_list)

        return sidebar

    def _init_tabs(self):
        # 0. Dashboard
        self.tab_dashboard = DashboardTab(self.terminal_dock, self)
        self.tab_dashboard.navigate_to_tab.connect(self.switch_to_tab_key)
        self.stack.addWidget(self.tab_dashboard)

        # 1. Updates
        self.tab_updates = MaintenanceTab(self.terminal_dock, self)
        self.stack.addWidget(self.tab_updates)

        # 2. Appearance
        self.tab_appearance = AppearanceTab(self.terminal_dock, self)
        self.stack.addWidget(self.tab_appearance)

        # 3. Date & Time (Phase 6)
        self.tab_datetime = DateTimeTab(self.terminal_dock, self)
        self.stack.addWidget(self.tab_datetime)

        # 4. Tweaks
        self.tab_tweaks = TweaksTab(self.terminal_dock, self)
        self.stack.addWidget(self.tab_tweaks)

        # 5. Display (Phase 5: Persistent 144Hz)
        self.tab_display = DisplayTab(self.terminal_dock, self)
        self.stack.addWidget(self.tab_display)

        # 6. Network (Phase 4: Real-time sync)
        self.tab_network = NetworkTab(self.terminal_dock, self)
        self.stack.addWidget(self.tab_network)

        # 7. Sensors
        self.tab_sensors = SensorsAudioTab(self.terminal_dock, self)
        self.stack.addWidget(self.tab_sensors)

        # 8. Startup (Phase 2: Overflow fix)
        self.tab_startup = StartupTab(self.terminal_dock, self)
        self.stack.addWidget(self.tab_startup)

        # 9. Services (Phase 2: Overflow fix)
        self.tab_services = ServicesTab(self.terminal_dock, self)
        self.stack.addWidget(self.tab_services)

        # 10. Tools (Phase 2: Overflow fix)
        self.tab_tools = ToolsHubTab(self.terminal_dock, self)
        self.stack.addWidget(self.tab_tools)

        # 11. Security
        self.tab_security = SecurityTab(self.terminal_dock, self)
        self.stack.addWidget(self.tab_security)

        self.tab_power = PowerTab(self.terminal_dock, self)
        self.stack.addWidget(self.tab_power)

        self.tab_storage = StorageTab(self.terminal_dock, self)
        self.stack.addWidget(self.tab_storage)

        self.tab_peripherals = PeripheralsTab(self.terminal_dock, self)
        self.stack.addWidget(self.tab_peripherals)

        self.tab_users_keys = UsersKeysTab(self.terminal_dock, self)
        self.stack.addWidget(self.tab_users_keys)

        self.tab_backup = BackupTab(self.terminal_dock, self)
        self.stack.addWidget(self.tab_backup)

        self.tab_boot = BootTab(self.terminal_dock, self)
        self.stack.addWidget(self.tab_boot)

        self.tab_kernel_modules = KernelModulesTab(self.terminal_dock, self)
        self.stack.addWidget(self.tab_kernel_modules)

        self.tab_swap_zram = SwapZramTab(self.terminal_dock, self)
        self.stack.addWidget(self.tab_swap_zram)

    def on_nav_changed(self, index: int):
        if 0 <= index < self.stack.count():
            self.stack.setCurrentIndex(index)
            
            # Phase 1.3: Update Breadcrumb Bar
            key, label_text, _, category = NAVIGATION_ITEMS[index]
            clean_name = label_text.split("  ")[-1].strip()
            self.breadcrumb_bar.set_path(category, clean_name)

    def switch_to_tab_key(self, tab_key: str):
        for i, (key, _, _, _) in enumerate(NAVIGATION_ITEMS):
            if key == tab_key:
                self.sidebar_list.setCurrentRow(i)
                break

    def on_search_text_changed(self, text: str):
        query = text.strip().lower()
        if not query:
            for i in range(self.sidebar_list.count()):
                self.sidebar_list.item(i).setHidden(False)
            return

        first_match = -1
        for i in range(self.sidebar_list.count()):
            item = self.sidebar_list.item(i)
            key, label, desc, category = NAVIGATION_ITEMS[i]
            match = query in key.lower() or query in label.lower() or query in desc.lower() or query in category.lower()
            item.setHidden(not match)
            if match and first_match == -1:
                first_match = i

        if first_match != -1:
            self.sidebar_list.setCurrentRow(first_match)

    def toggle_auth_session(self):
        if self.auth_manager.is_authenticated():
            self.auth_manager.lock_session()
            self.terminal_dock.append_info("Sudo session manually locked. Cached credentials discarded.")
        else:
            self.auth_manager.get_password(parent=self, reason="Manual Session Unlock")

    def on_session_state_changed(self, is_active: bool, remaining_seconds: int):
        if is_active:
            mins, secs = divmod(remaining_seconds, 60)
            self.session_badge.setText(f"🔒 Sudo: Active ({mins:02d}:{secs:02d})")
            self.session_badge.setStyleSheet("""
                QLabel {
                    background-color: #141418;
                    color: #F97316;
                    border: 1px solid #F97316;
                    border-radius: 6px;
                    padding: 6px 12px;
                }
            """)
            self.auth_action_btn.setText("Lock")
            self.auth_action_btn.setStyleSheet("""
                QPushButton {
                    background-color: #40181b;
                    border: 1px solid #FF5252;
                    color: #FF5252;
                    font-weight: bold;
                    padding: 4px 14px;
                    border-radius: 6px;
                }
                QPushButton:hover { background-color: #5e2227; color: #fff; }
            """)
        else:
            self.session_badge.setText("🔓 Sudo: Locked")
            self.session_badge.setStyleSheet("""
                QLabel {
                    background-color: #242424;
                    color: #A0A0A0;
                    border: 1px solid #383838;
                    border-radius: 6px;
                    padding: 6px 12px;
                }
            """)
            self.auth_action_btn.setText("Unlock")
            self.auth_action_btn.setStyleSheet("""
                QPushButton {
                    background-color: #141418;
                    border: 1px solid #F97316;
                    color: #F97316;
                    font-weight: bold;
                    padding: 4px 14px;
                    border-radius: 6px;
                }
                QPushButton:hover { background-color: #10592e; color: #fff; }
            """)

def main():
    app = QApplication(sys.argv)
    app.setApplicationName("KaliControlCenter")
    window = KaliControlCenter()
    # Phase 3.1: Enforce full-screen / maximized startup
    window.showMaximized()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
