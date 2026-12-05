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

### System Health Monitor (`System Health` Tab)
- **Live Diagnostics & Privacy:** Features live RAM, Swap, and mount progress bars, CPU thermals, S.M.A.R.T. drive checks (including temperature, wear level, power-on hours, and SSD TBW), failed systemd units, and default local IP/share masking.
- **Theme-Adaptive UI & Polling:** Automatically matches progress bar and readout accent colors to your active GTK theme, with a non-blocking 5-second auto-refresh toggle and raw report export.

### XFCE Theme & Panel Manager (`XFCE Theme` Tab)
- **One-Click Theme Sync:** Synchronizes GTK themes, window manager borders, icon themes, GNOME/Flatpak color schemes, Qt5ct/Qt6ct palettes, XFCE panel dark mode (`/panels/dark-mode`), and power manager tray icons.
- **Custom Presets & Multi-Panel Launcher:** Supports custom Light/Dark theme presets, GTK4/`libadwaita` readiness checks, rapid-click debouncing, and adding or removing the theme toggle button on any `xfce4-panel`.

### Activity & Event History (`Logs` Tab)
- **Internal Audit Log:** Tracks theme switches, panel launcher changes, and System Health interactions with severity filtering (`All Activity` vs. `Warnings & Errors`), keyword search, IP masking, and one-click clipboard copy.

### Application Info (`About` Tab)
- **Version & Metadata:** Displays the installed Pavilion version, MIT license, and direct repository link.

## Screenshots

### Dark Mode

| System Health Dashboard | Raw Diagnostics Drawer | XFCE Theme Switcher |
| :---: | :---: | :---: |
| ![Health Tab Dark](docs/screenshots/health-tab.png) | ![Raw Diagnostics Dark](docs/screenshots/health-raw.png) | ![Theme Tab Dark](docs/screenshots/theme-tab.png) |

### Light Mode

| System Health Dashboard | Raw Diagnostics Drawer | XFCE Theme Switcher |
| :---: | :---: | :---: |
| ![Health Tab Light](docs/screenshots/health-tab-light.png) | ![Raw Diagnostics Light](docs/screenshots/health-raw-light.png) | ![Theme Tab Light](docs/screenshots/theme-tab-light.png) |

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

### Quick Install (Arch, CachyOS, Debian, Ubuntu, Mint, Fedora)
Run the universal installer script to automatically install dependencies and the latest release:
```bash
curl -fsSL https://raw.githubusercontent.com/soybi/pavilion/refs/heads/main/install.sh | bash
```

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

### Uninstall

- **Arch Linux / CachyOS:** `sudo pacman -Rns pavilion`
- **Other Linux Distributions:** Run `make uninstall PREFIX=~/.local` from the cloned repository directory.

## Usage

Launch **Pavilion** from your XFCE Whisker Menu or run it from a terminal:
```bash
pavilion
```
---

## Troubleshooting & FAQ

- **CPU temperatures do not appear (`No thermal sensors detected`):**
  Install `lm_sensors` and run `sudo sensors-detect --auto` (followed by `sudo modprobe coretemp` on Intel systems or a reboot) so kernel thermal modules are loaded.
- **Drive S.M.A.R.T. health shows `Active` instead of `PASSED`:**
  `smartctl -H -A` requires root privileges. Pavilion checks `sudo -n smartctl -H -A` without prompting for a password—if you want S.M.A.R.T. health results in the dashboard, allow passwordless `smartctl` for your user in `/etc/sudoers.d/smartctl`.
- **Panel toggle button does not appear after clicking Add:**
  Ensure `xfce4-panel` is running in your active XFCE session. Clicking the panel launcher runs `pavilion --toggle-theme` headlessly and sends a desktop notification via `libnotify` (`notify-send`).
- **XFCE panel stays dark after switching to Light Mode:** Some distributions (such as Xubuntu) enable the panel's independent dark theme by default. Enable **Sync XFCE panel dark mode (`/panels/dark-mode`)** in the **XFCE Theme** tab (enabled by default), or turn off **Dark mode** under **Settings → Panel → Appearance**.
