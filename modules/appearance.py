"""
Kali Linux Control Center - Appearance & OpSec Profiles Module (v4.0)
Desktop & Lockscreen Wallpapers, GTK/Icons/Cursors, and OpSec Profiles
(Hacking Mode, Clean, OLED Black, Screen-Share Safe Mode, and Kali Default).
"""

import os
import glob
import json
import shlex
import subprocess
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QPushButton, QComboBox, QFileDialog, QFrame, QScrollArea,
    QMessageBox, QInputDialog
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont, QPixmap, QIcon

def get_profiles_file():
    target_dir = os.path.expanduser("~/.config/kali-control-center")
    try:
        os.makedirs(target_dir, exist_ok=True)
        return os.path.join(target_dir, "profiles.json")
    except OSError:
        fallback_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config")
        os.makedirs(fallback_dir, exist_ok=True)
        return os.path.join(fallback_dir, "profiles.json")

PROFILES_FILE = get_profiles_file()

class AppearanceTab(QWidget):
    def __init__(self, terminal_dock, parent=None):
        super().__init__(parent)
        self.terminal = terminal_dock
        self.current_wallpaper_path = ""
        self.ensure_config_dir()
        self.init_ui()
        self.populate_system_themes()
        self.load_custom_profiles()

    def ensure_config_dir(self):
        os.makedirs(os.path.dirname(PROFILES_FILE), exist_ok=True)
        if not os.path.exists(PROFILES_FILE):
            defaults = {
                "Crimson Dragon": {
                    "gtk": "Kali-Dark",
                    "icons": "Flat-Remix-Red-Dark",
                    "cursor": "default",
                    "wallpaper": "/usr/share/backgrounds/kali-16x9/kali-hack.jpg",
                    "desktop_icons": True
                },
                "Hacking Mode": {
                    "gtk": "Kali-Green-Dark",
                    "icons": "Flat-Remix-Green-Dark",
                    "cursor": "default",
                    "wallpaper": "/usr/share/backgrounds/kali-16x9/kali-hack.jpg",
                    "desktop_icons": True
                },
                "Clean Mode": {
                    "gtk": "Kali-Dark",
                    "icons": "Flat-Remix-Blue-Dark",
                    "cursor": "default",
                    "wallpaper": "/usr/share/backgrounds/kali-16x9/kali-cubes.jpg",
                    "desktop_icons": True
                },
                "OLED Pure Black": {
                    "gtk": "Kali-Dark",
                    "icons": "Flat-Remix-Slate-Dark",
                    "cursor": "default",
                    "wallpaper": "/usr/share/backgrounds/kali-16x9/kali-tiles.jpg",
                    "desktop_icons": True
                },
                "Screen-Share Safe Mode": {
                    "gtk": "Kali-Dark",
                    "icons": "Flat-Remix-Blue-Dark",
                    "cursor": "default",
                    "wallpaper": "/usr/share/backgrounds/kali-16x9/kali-oleo.png",
                    "desktop_icons": False
                }
            }
            try:
                with open(PROFILES_FILE, "w") as f:
                    json.dump(defaults, f, indent=2)
            except Exception:
                pass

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

        # 1. Section Header & Profiles Bar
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
        title = QLabel("🎨 Appearance, Themes & OpSec Profiles")
        title.setFont(QFont("Cantarell, sans-serif", 16, QFont.Weight.Bold))
        title.setStyleSheet("color: #00ff88;")

        desc = QLabel("Customize themes and switch instantly between Hacking, Clean, OLED, and Screen-Share Safe modes.")
        desc.setStyleSheet("color: #8b949e; font-size: 12px;")
        hdr_layout.addWidget(title)
        hdr_layout.addWidget(desc)
        layout.addWidget(hdr_frame)

        # 2. OpSec Appearance Profiles Card
        prof_card = QFrame()
        prof_card.setStyleSheet("""
            QFrame {
                background-color: #161b24;
                border: 1px solid #273142;
                border-radius: 10px;
                padding: 16px;
            }
        """)
        p_layout = QVBoxLayout(prof_card)
        p_layout.setSpacing(12)

        p_title = QLabel("⚡ One-Click OpSec Profiles")
        p_title.setFont(QFont("Cantarell, sans-serif", 13, QFont.Weight.Bold))
        p_title.setStyleSheet("color: #f0f6fc;")
        p_layout.addWidget(p_title)

        p_btn_row = QHBoxLayout()
        p_btn_row.setSpacing(10)

        btn_hack = QPushButton("🐉 Hacking Mode")
        btn_hack.clicked.connect(lambda: self.apply_named_profile("Hacking Mode"))
        p_btn_row.addWidget(btn_hack)

        btn_clean = QPushButton("✨ Clean Mode")
        btn_clean.clicked.connect(lambda: self.apply_named_profile("Clean Mode"))
        p_btn_row.addWidget(btn_clean)

        btn_oled = QPushButton("🖤 OLED Black")
        btn_oled.clicked.connect(lambda: self.apply_named_profile("OLED Pure Black"))
        p_btn_row.addWidget(btn_oled)

        btn_safe = QPushButton("🛡️ Screen-Share Safe")
        btn_safe.setToolTip("Hides desktop icons, sets neutral wallpaper and clean theme for client demos & streaming")
        btn_safe.setStyleSheet("""
            QPushButton {
                background-color: #1a2f44;
                border: 1px solid #1f8eed;
                color: #38bdf8;
                font-weight: bold;
            }
            QPushButton:hover { background-color: #24415e; color: #fff; }
        """)
        btn_safe.clicked.connect(lambda: self.apply_named_profile("Screen-Share Safe Mode"))
        p_btn_row.addWidget(btn_safe)

        btn_reset = QPushButton("↺ Kali Default")
        btn_reset.setStyleSheet("""
            QPushButton {
                background-color: #272210;
                border: 1px solid #d29922;
                color: #d29922;
                font-weight: bold;
            }
            QPushButton:hover { background-color: #3b3218; color: #fff; }
        """)
        btn_reset.clicked.connect(self.reset_to_kali_default)
        p_btn_row.addWidget(btn_reset)

        p_layout.addLayout(p_btn_row)

        # Custom Save / Load row
        save_row = QHBoxLayout()
        self.profile_combo = QComboBox()
        self.profile_combo.setMinimumWidth(180)
        save_row.addWidget(QLabel("Saved Profiles:"))
        save_row.addWidget(self.profile_combo)

        load_btn = QPushButton("Load Profile")
        load_btn.clicked.connect(self.load_selected_profile)
        save_row.addWidget(load_btn)

        save_btn = QPushButton("💾 Save Current As...")
        save_btn.clicked.connect(self.save_current_as_profile)
        save_row.addWidget(save_btn)
        save_row.addStretch()

        p_layout.addLayout(save_row)
        layout.addWidget(prof_card)

        # 3. Wallpaper Section
        wall_card = QFrame()
        wall_card.setStyleSheet("""
            QFrame {
                background-color: #161b24;
                border: 1px solid #273142;
                border-radius: 10px;
                padding: 16px;
            }
        """)
        w_layout = QVBoxLayout(wall_card)
        w_layout.setSpacing(14)

        w_title = QLabel("🖼️ Desktop & Lock Screen Wallpaper")
        w_title.setFont(QFont("Cantarell, sans-serif", 13, QFont.Weight.Bold))
        w_title.setStyleSheet("color: #f0f6fc;")
        w_layout.addWidget(w_title)

        preview_row = QHBoxLayout()
        preview_row.setSpacing(18)

        # Thumbnail preview
        self.wall_preview = QLabel("No Wallpaper Selected")
        self.wall_preview.setFixedSize(260, 150)
        self.wall_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.wall_preview.setStyleSheet("""
            QLabel {
                background-color: #0b0f15;
                border: 2px solid #273142;
                border-radius: 8px;
                color: #8b949e;
            }
        """)
        preview_row.addWidget(self.wall_preview)

        # Wallpaper Controls
        ctrl_box = QVBoxLayout()
        ctrl_box.setSpacing(10)

        self.wall_path_lbl = QLabel("Select an official Kali wallpaper or browse your files:")
        self.wall_path_lbl.setStyleSheet("color: #8b949e; font-size: 11px;")
        ctrl_box.addWidget(self.wall_path_lbl)

        self.kali_wallpapers_combo = QComboBox()
        self.populate_kali_wallpapers()
        self.kali_wallpapers_combo.currentIndexChanged.connect(self.on_kali_wall_selected)
        ctrl_box.addWidget(self.kali_wallpapers_combo)

        browse_btn = QPushButton("📂 Browse Custom Image...")
        browse_btn.clicked.connect(self.browse_wallpaper)
        ctrl_box.addWidget(browse_btn)

        apply_row = QHBoxLayout()
        set_desk_btn = QPushButton("Apply to Desktop")
        set_desk_btn.clicked.connect(self.apply_desktop_wallpaper)
        apply_row.addWidget(set_desk_btn)

        set_lock_btn = QPushButton("Apply to Lockscreen")
        set_lock_btn.clicked.connect(self.apply_lockscreen_wallpaper)
        apply_row.addWidget(set_lock_btn)

        set_both_btn = QPushButton("Apply to Both")
        set_both_btn.setStyleSheet("""
            QPushButton {
                background-color: #0c3323;
                border: 1px solid #00ff88;
                color: #00ff88;
                font-weight: bold;
            }
            QPushButton:hover { background-color: #124d35; color: #fff; }
        """)
        set_both_btn.clicked.connect(self.apply_both_wallpaper)
        apply_row.addWidget(set_both_btn)

        ctrl_box.addLayout(apply_row)
        preview_row.addLayout(ctrl_box)
        w_layout.addLayout(preview_row)
        layout.addWidget(wall_card)

        # 4. Themes & Icons Section
        thm_card = QFrame()
        thm_card.setStyleSheet("""
            QFrame {
                background-color: #161b24;
                border: 1px solid #273142;
                border-radius: 10px;
                padding: 16px;
            }
        """)
        t_layout = QVBoxLayout(thm_card)
        t_layout.setSpacing(14)

        t_title = QLabel("🎭 Themes, Cursors & Icons")
        t_title.setFont(QFont("Cantarell, sans-serif", 13, QFont.Weight.Bold))
        t_title.setStyleSheet("color: #f0f6fc;")
        t_layout.addWidget(t_title)

        grid = QGridLayout()
        grid.setSpacing(12)

        grid.addWidget(QLabel("GTK / Window Theme:"), 0, 0)
        self.gtk_combo = QComboBox()
        grid.addWidget(self.gtk_combo, 0, 1)

        grid.addWidget(QLabel("Window Border Theme:"), 1, 0)
        self.wm_combo = QComboBox()
        grid.addWidget(self.wm_combo, 1, 1)

        grid.addWidget(QLabel("Icon Theme:"), 2, 0)
        self.icon_combo = QComboBox()
        grid.addWidget(self.icon_combo, 2, 1)

        grid.addWidget(QLabel("Mouse Cursor Theme:"), 3, 0)
        self.cursor_combo = QComboBox()
        grid.addWidget(self.cursor_combo, 3, 1)

        t_layout.addLayout(grid)

        thm_apply_btn = QPushButton("Apply Selected Themes")
        thm_apply_btn.setFixedHeight(38)
        thm_apply_btn.setStyleSheet("""
            QPushButton {
                background-color: #1a2f44;
                border: 1px solid #1f8eed;
                color: #38bdf8;
                font-weight: bold;
            }
            QPushButton:hover { background-color: #24415e; color: #fff; }
        """)
        thm_apply_btn.clicked.connect(self.apply_selected_themes)
        t_layout.addWidget(thm_apply_btn)

        layout.addWidget(thm_card)
        layout.addStretch()

        scroll.setWidget(container)
        main_layout.addWidget(scroll)

    def populate_kali_wallpapers(self):
        self.kali_wallpapers_combo.clear()
        paths = glob.glob("/usr/share/backgrounds/kali*/*.*") + glob.glob("/usr/share/backgrounds/xfce/*.*")
        for p in sorted(paths):
            self.kali_wallpapers_combo.addItem(os.path.basename(p), p)
        if self.kali_wallpapers_combo.count() > 0:
            self.on_kali_wall_selected(0)

    def on_kali_wall_selected(self, index):
        path = self.kali_wallpapers_combo.currentData()
        if path and os.path.exists(path):
            self.set_preview_image(path)

    def browse_wallpaper(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Select Wallpaper Image",
            os.path.expanduser("~"),
            "Images (*.png *.jpg *.jpeg *.bmp *.webp)"
        )
        if file_path:
            self.set_preview_image(file_path)

    def set_preview_image(self, path: str):
        self.current_wallpaper_path = path
        pix = QPixmap(path)
        if not pix.isNull():
            scaled = pix.scaled(260, 150, Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation)
            self.wall_preview.setPixmap(scaled)
            self.wall_path_lbl.setText(f"Selected: {os.path.basename(path)}")

    def populate_system_themes(self):
        themes = set()
        for p in ["/usr/share/themes", os.path.expanduser("~/.themes")]:
            if os.path.exists(p):
                for t in os.listdir(p):
                    if not t.startswith("."):
                        themes.add(t)

        sorted_themes = sorted(list(themes))
        self.gtk_combo.addItems(sorted_themes)
        self.wm_combo.addItems(sorted_themes)

        if "Kali-Dark" in sorted_themes:
            self.gtk_combo.setCurrentText("Kali-Dark")
            self.wm_combo.setCurrentText("Kali-Dark")

        icons = set()
        for p in ["/usr/share/icons", os.path.expanduser("~/.icons")]:
            if os.path.exists(p):
                for i in os.listdir(p):
                    if not i.startswith("."):
                        icons.add(i)

        sorted_icons = sorted(list(icons))
        self.icon_combo.addItems(sorted_icons)
        self.cursor_combo.addItems(sorted_icons)

        if "Flat-Remix-Blue-Dark" in sorted_icons:
            self.icon_combo.setCurrentText("Flat-Remix-Blue-Dark")

    def apply_desktop_wallpaper(self):
        if not self.current_wallpaper_path:
            QMessageBox.warning(self, "No Wallpaper", "Please select a wallpaper image first.")
            return

        cmd = (
            f"for p in $(xfconf-query -c xfce4-desktop -l | grep last-image 2>/dev/null); do "
            f"xfconf-query -c xfce4-desktop -p \"$p\" -s '{self.current_wallpaper_path}'; done; "
            f"which xfdesktop >/dev/null 2>&1 && xfdesktop --reload || true; "
            f"echo '[+] Desktop wallpaper updated to {os.path.basename(self.current_wallpaper_path)}'"
        )
        self.terminal.run_command(cmd, elevated=False, reason="Apply Desktop Wallpaper")

    def apply_lockscreen_wallpaper(self):
        if not self.current_wallpaper_path:
            QMessageBox.warning(self, "No Wallpaper", "Please select a wallpaper image first.")
            return

        # LightDM runs as the 'lightdm' user and cannot read files inside a user's
        # private home directory, which causes a black lock screen for custom wallpapers.
        # Copy the selected image to a world-readable system location first.
        _, ext = os.path.splitext(self.current_wallpaper_path)
        ext = ext if ext else ".png"
        dest_path = f"/usr/share/backgrounds/kali-control-center-lockscreen{ext}"
        src_quoted = shlex.quote(self.current_wallpaper_path)
        dest_quoted = shlex.quote(dest_path)

        cmd = (
            f"mkdir -p /usr/share/backgrounds && "
            f"cp -f {src_quoted} {dest_quoted} && "
            f"chmod 644 {dest_quoted} && "
            f"which lightdm >/dev/null 2>&1 && "
            f"sed -i 's|^background =.*|background = {dest_path}|' /etc/lightdm/lightdm-gtk-greeter.conf 2>/dev/null || true; "
            f"echo '[+] Lock screen wallpaper configured.'"
        )
        self.terminal.run_command(cmd, elevated=True, reason="Update Lock Screen Wallpaper")

    def apply_both_wallpaper(self):
        self.apply_desktop_wallpaper()
        self.apply_lockscreen_wallpaper()

    def apply_selected_themes(self):
        gtk = self.gtk_combo.currentText()
        wm = self.wm_combo.currentText()
        icon = self.icon_combo.currentText()
        cursor = self.cursor_combo.currentText()

        cmd = (
            f"xfconf-query -c xsettings -p /Net/ThemeName -s '{gtk}' -n -t string; "
            f"xfconf-query -c xfwm4 -p /general/theme -s '{wm}' -n -t string; "
            f"xfconf-query -c xsettings -p /Net/IconThemeName -s '{icon}' -n -t string; "
            f"xfconf-query -c xsettings -p /Gtk/CursorThemeName -s '{cursor}' -n -t string; "
            f"echo '[+] Applied Themes: GTK={gtk}, WM={wm}, Icons={icon}, Cursor={cursor}'"
        )
        self.terminal.run_command(cmd, elevated=False, reason="Apply GTK & Icon Themes")

    def load_custom_profiles(self):
        self.profile_combo.clear()
        if os.path.exists(PROFILES_FILE):
            try:
                with open(PROFILES_FILE) as f:
                    data = json.load(f)
                    self.profile_combo.addItems(list(data.keys()))
            except Exception:
                pass

    def apply_named_profile(self, name: str):
        if not os.path.exists(PROFILES_FILE):
            return
        try:
            with open(PROFILES_FILE) as f:
                data = json.load(f)
            if name in data:
                p = data[name]
                if "gtk" in p:
                    self.gtk_combo.setCurrentText(p["gtk"])
                if "icons" in p:
                    self.icon_combo.setCurrentText(p["icons"])
                if "cursor" in p:
                    self.cursor_combo.setCurrentText(p["cursor"])
                if "wallpaper" in p and os.path.exists(p["wallpaper"]):
                    self.set_preview_image(p["wallpaper"])
                    self.apply_desktop_wallpaper()
                
                # Check OpSec safe mode desktop icon setting
                if "desktop_icons" in p:
                    val = 2 if p["desktop_icons"] else 0
                    subprocess.Popen(["bash", "-c", f"xfconf-query -c xfce4-desktop -p /desktop-icons/style -s {val} -n -t int 2>/dev/null || true"])

                self.apply_selected_themes()
                self.terminal.append_success(f"OpSec Profile '{name}' activated successfully.")
        except Exception as e:
            self.terminal.append_error(f"Error loading profile: {e}")

    def load_selected_profile(self):
        name = self.profile_combo.currentText()
        if name:
            self.apply_named_profile(name)

    def save_current_as_profile(self):
        name, ok = QInputDialog.getText(self, "Save Profile", "Enter a name for this appearance profile:")
        if ok and name:
            try:
                data = {}
                if os.path.exists(PROFILES_FILE):
                    with open(PROFILES_FILE) as f:
                        data = json.load(f)
                data[name] = {
                    "gtk": self.gtk_combo.currentText(),
                    "wm": self.wm_combo.currentText(),
                    "icons": self.icon_combo.currentText(),
                    "cursor": self.cursor_combo.currentText(),
                    "wallpaper": self.current_wallpaper_path,
                    "desktop_icons": True
                }
                with open(PROFILES_FILE, "w") as f:
                    json.dump(data, f, indent=2)
                self.load_custom_profiles()
                self.profile_combo.setCurrentText(name)
                QMessageBox.information(self, "Profile Saved", f"Profile '{name}' saved successfully!")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to save profile: {e}")

    def reset_to_kali_default(self):
        reply = QMessageBox.question(
            self, "Reset Appearance",
            "Reset all themes, icons, cursor, and wallpaper to official Kali defaults?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            default_wall = "/usr/share/backgrounds/kali-16x9/default"
            if not os.path.exists(default_wall):
                default_wall = "/usr/share/backgrounds/kali/kali-dragon-icon.png"
            
            self.gtk_combo.setCurrentText("Kali-Dark")
            self.wm_combo.setCurrentText("Kali-Dark")
            self.icon_combo.setCurrentText("Flat-Remix-Blue-Dark")
            self.cursor_combo.setCurrentText("default")
            if os.path.exists(default_wall):
                self.set_preview_image(default_wall)
                self.apply_desktop_wallpaper()
            self.apply_selected_themes()
            subprocess.Popen(["bash", "-c", "xfconf-query -c xfce4-desktop -p /desktop-icons/style -s 2 -n -t int 2>/dev/null || true"])
            self.terminal.append_success("Restored official Kali default appearance.")
