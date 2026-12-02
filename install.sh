#!/usr/bin/env bash
# Kali Linux Control Center - Installer & System Integrator (Blueprint 3.0)
set -e

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" >/dev/null 2>&1 && pwd)"
BIN_TARGET="$HOME/.local/bin"
APP_TARGET="$HOME/.local/share/applications"

echo "[*] Installing Kali Linux Control Center v3.0 (Windows 11 Fluent Edition)..."

mkdir -p "$BIN_TARGET" 2>/dev/null || true
mkdir -p "$APP_TARGET" 2>/dev/null || true

chmod +x "$DIR/run.sh"
chmod +x "$DIR/app.py"

# Create symlinks
ln -sf "$DIR/run.sh" "$BIN_TARGET/kali-control-center" 2>/dev/null || true
ln -sf "$DIR/run.sh" "$BIN_TARGET/kali-settings" 2>/dev/null || true

# Copy desktop entry
cp "$DIR/kali-control-center.desktop" "$APP_TARGET/kali-control-center.desktop" 2>/dev/null || true
chmod +x "$APP_TARGET/kali-control-center.desktop" 2>/dev/null || true

# Bind Super+I keyboard shortcut in XFCE (Phase 7.3)
if which xfconf-query >/dev/null 2>&1; then
    echo "[*] Registering Super+I shortcut in XFCE..."
    xfconf-query -c xfce4-keyboard-shortcuts -p "/commands/custom/<Super>i" -s "$DIR/run.sh" --create -t string 2>/dev/null || true
fi

# Root system-wide registration if elevated
if [ "$EUID" -eq 0 ]; then
    echo "[*] Detected root execution, creating system-wide launchers..."
    mkdir -p /usr/local/bin /usr/share/applications /usr/share/icons/hicolor/scalable/apps
    ln -sf "$DIR/run.sh" "/usr/local/bin/kali-control-center" 2>/dev/null || true
    ln -sf "$DIR/run.sh" "/usr/local/bin/kali-settings" 2>/dev/null || true
    cp "$DIR/kali-control-center.desktop" "/usr/share/applications/kali-control-center.desktop" 2>/dev/null || true
    cp "$DIR/assets/icon.svg" "/usr/share/icons/hicolor/scalable/apps/kali-control-center.svg" 2>/dev/null || true
    which update-desktop-database >/dev/null 2>&1 && update-desktop-database /usr/share/applications 2>/dev/null || true
fi

which update-desktop-database >/dev/null 2>&1 && update-desktop-database "$APP_TARGET" 2>/dev/null || true

echo "[+] Kali Linux Control Center v3.0 installed successfully!"
echo "    - CLI Command: kali-control-center or kali-settings"
echo "    - Super+I shortcut bound to open Control Center"
echo "    - Desktop Menu: Applications -> Settings -> Kali Control Center"
