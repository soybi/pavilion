<div align="center">
<img src="data/io.github.soybi.pavilion.svg" alt="Pavilion Logo" width="96" height="96" />
<h1>Pavilion</h1>
<p>A lightweight GTK3 system health monitor and one-click XFCE theme switcher.</p>

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Platform](https://img.shields.io/badge/platform-Arch%20%7C%20CachyOS-1793d1.svg)
![Desktop](https://img.shields.io/badge/desktop-XFCE4-2284f2.svg)
![Python](https://img.shields.io/badge/python-3.10%2B-3776ab.svg)
</div>

---

## Features

### System Health Monitor (`Health` Tab)
- **Live Diagnostics & Privacy:** Features live RAM/Swap/mount progress bars, CPU thermals, S.M.A.R.T. drive checks, failed systemd units, and default local IP/share masking.
- **Background Polling:** Includes a non-blocking 5-second auto-refresh toggle.

### XFCE Theme & Panel Manager (`XFCE Theme` Tab)
- **One-Click Theme Sync:** Synchronizes GTK themes, window manager borders, color schemes, and power manager icons.
- **Panel Launcher:** Easily adds or removes a theme toggle button on `xfce4-panel`.

---

## Screenshots

| System Health Dashboard | Raw Diagnostics Drawer | XFCE Theme Switcher |
| :---: | :---: | :---: |
| ![Health Tab](docs/screenshots/health-tab.png) | ![Raw Diagnostics](docs/screenshots/health-raw.png) | ![Theme Tab](docs/screenshots/theme-tab.png) |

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
