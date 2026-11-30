<div align="center">
<img src="data/io.github.soybi.pavilion.svg" alt="Pavilion Logo" width="96" height="96" />
<h1>Pavilion</h1>
<p>A lightweight GTK3 system health monitor and one-click XFCE theme switcher built for CachyOS and Arch Linux.</p>

![License](https://shields.io)
![Platform](https://shields.io)
![Desktop](https://shields.io)
![Python](https://shields.io)
</div>

---

## Features

### System Health Monitor (`Health` Tab)
- **Non-Blocking Diagnostics:** Runs hardware and network checks in background threads (`GLib.idle_add`) so the GTK3 interface never freezes.
- **CPU & Hardware Thermals:** Reads live temperature sensors via `lm_sensors` (`sensors`) and drive health/SMART status via `smartmontools`.
- **Memory, Swap & Disk Usage:** Displays real-time RAM, Swap, and filesystem utilization across mounted drives.
- **Network & Latency Checks:** Measures round-trip ping latency and network connectivity status.

### XFCE Theme & Panel Manager (`XFCE Theme` Tab)
- **One-Click Light / Dark Mode Switch:** Synchronizes GTK themes (`xsettings`), window manager borders (`xfwm4`), and `gsettings`/`dconf` color-scheme preferences in a single click.
- **Power Manager Icon Sync:** Automatically restarts `xfce4-power-manager` on theme change so system tray battery/power icons update to match the active palette.
- **Panel Toggle Launcher:** Adds a dedicated theme-toggle launcher button directly to `xfce4-panel` via `xfconf-query` and reloads the panel cleanly.

---

## Screenshots

| System Health Tab | XFCE Theme Switcher |
| :---: | :---: |
| ![Health Tab](docs/screenshots/health-tab.png) | ![Theme Tab](docs/screenshots/theme-tab.png) |

---

## Dependencies

### Required Runtime Dependencies
- `python` (3.10+)
- `python-gobject` (PyGObject / GTK3 bindings)
- `gtk3`
- `xfconf` (`xfconf-query` for XFCE theme and panel configuration)

### Optional Dependencies (Recommended)
- `lm_sensors` — Enables CPU and motherboard thermal readings in the Health tab
- `smartmontools` — Enables SSD/HDD SMART health checks
- `xfce4-panel` — Required for adding the panel toggle button

---

## Installation

### Arch Linux / CachyOS (`PKGBUILD`)
Build and install natively with `pacman`:
```bash
git clone https://github.com/soybi/pavilion
cd pavilion/packaging/arch
makepkg -si
```

### Other Linux Distributions (`Makefile`)
Ensure `python3-gi`, `gir1.2-gtk-3.0`, and `xfconf` are installed via your distro's package manager, then install locally:
```bash
git clone https://github.com/soybi/pavilion
cd pavilion
make install PREFIX=~/.local
```

---

## Usage

Launch **Pavilion** from your XFCE Whisker Menu or run it from a terminal:
```bash
pavilion
```
