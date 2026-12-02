# Kali Linux Control Center v4.0

A PyQt6 system administration, personalization and security control panel for Kali Linux (XFCE). One window, 20 modules: manage updates, themes, network, services, power, storage, boot and more without typing every command by hand.

> **Warning:** Kali Linux only. This tool changes real system settings (GRUB, kernel modules, services, firewall, sysctl). Use it on your own machine and at your own risk.

## Features

- **Crimson Dragon theme**: Dark Fluent-style UI (Obsidian Black, Crimson Red, Ember Orange, Crisp White) with an SVG dragon emblem.
- **Asynchronous**: Heavy system queries run in background `QThread` workers, so the window stays responsive. Privileged and shell actions run in the built-in terminal dock.

## All 20 modules

| # | Module | File | What it does |
| --- | --- | --- | --- |
| 1 | System & Dashboard | `dashboard.py` | Live vitals, OpSec identity, CPU governor, power actions |
| 2 | System Updates | `maintenance.py` | Smart 2-step upgrade, package analysis, cache cleaner |
| 3 | Personalization & OpSec | `appearance.py` | Wallpapers (desktop and lock screen), GTK/WM/icon/cursor themes, OpSec profiles |
| 4 | Time & Language | `datetime_module.py` | Date, live clock, timezone, NTP sync |
| 5 | XFCE Desktop Tweaks | `tweaks.py` | Desktop icons, compositor vsync, panel autohide and sizing |
| 6 | Display & Graphics | `display.py` | Resolution, persistent 144Hz refresh rate, multi-monitor, night light |
| 7 | Network & Internet | `network.py` | Wi-Fi, MAC randomizer, 1-click DNS switcher, `/etc/hosts` editor |
| 8 | Hardware & Audio | `sensors_audio.py` | CPU/GPU temps, fan speeds, battery, PipeWire volume |
| 9 | Startup Applications | `startup.py` | Enable, disable and add login autostart apps |
| 10 | Services Manager | `services.py` | SSH, Apache, MariaDB, PostgreSQL, Bluetooth, NetworkManager, Tor, Docker, OpenVPN, UFW |
| 11 | Pentest Tools & Staging | `tools_hub.py` | Top 10 Kali essentials, `rockyou` unpacker, payload server |
| 12 | Privacy & Security | `security.py` | UFW rules, open ports (`ss -tuln`), live log viewer |
| 13 | Power & Thermal | `power.py` | CPU governor, TLP and charge thresholds, lid-close and idle sleep policies |
| 14 | Storage & Disk Mounts | `storage.py` | `lsblk` layout, 1-click mount/unmount, `fsck -n`, low-space alerts |
| 15 | Bluetooth & Peripherals | `peripherals.py` | Bluetooth toggle, `bluetoothctl` scan/pair/connect, touchpad and mouse settings |
| 16 | Users, Groups & SSH Keys | `users_keys.py` | User and sudoer overview, `ssh-keygen` (ed25519/rsa), `authorized_keys` editor |
| 17 | Backups & Snapshots | `backup.py` | Timeshift snapshots, Rsync config backup, profile export |
| 18 | GRUB & Boot Config | `boot.py` | `GRUB_TIMEOUT`, kernel parameters, GRUB themes, `update-grub`, `efibootmgr` |
| 19 | Kernel & Modules | `kernel_modules.py` | `lsmod` viewer with search, `/etc/modprobe.d/blacklist.conf` editor |
| 20 | Swap & ZRAM | `swap_zram.py` | Swap/ZRAM status, ZRAM toggle, `vm.swappiness` slider |

## Requirements

- Kali Linux with the XFCE desktop
- Python 3.10+
- PyQt6 (see `requirements.txt`)
- Some modules use system tools such as `ufw`, `timeshift`, `tlp`, `bluetoothctl`, `efibootmgr` and `xfconf-query`. Install the ones you need.

## Installation

```bash
git clone https://github.com/MuhammadInshal231/kali-control-center.git
cd kali-control-center
pip install -r requirements.txt --break-system-packages
python3 app.py
```

Some actions need root. They run through the terminal dock, where you will be asked for your `sudo` password.

## Safety notes

- Changes to GRUB, kernel parameters (for example `mitigations=off`) and module blacklists can affect system security and stability. Create a Timeshift snapshot first.
- Use the network, MAC and security tools only on systems you own or have written permission to test.

## License

Released under the **Inshal Software License**. You may use, modify and sell this software, including commercially, as long as you:
- Keep the license and give credit to **Muhammad Inshal** with a link to this repository.
- Use it lawfully only.

See [LICENSE.md](LICENSE.md) and [LICENSE.pdf](LICENSE.pdf) for the full text.

## Author

**Muhammad Inshal**, cybersecurity student, Karachi, Pakistan  
GitHub: [MuhammadInshal231](https://github.com/MuhammadInshal231) | LinkedIn: [muhammad-inshal-25ba292aa](https://www.linkedin.com/in/muhammad-inshal-25ba292aa)
