# Pavilion v1.0.1
A lightweight GTK3 system health monitor and one-click XFCE theme switcher built for CachyOS and Arch Linux.

## Key Features
- **System Health Dashboard**: Live usage bars for RAM, Swap, and storage; thermal monitoring via `lm_sensors`; S.M.A.R.T. health checks; and privacy filtering (masks local IPs and share paths like `//[hidden-ip]/Share` unless toggled).
- **XFCE Theme & Panel Manager**: One-click light/dark mode synchronization (`xsettings`, `xfwm4`, `dconf`), power manager icon restart, and a dedicated `pavilion --toggle-theme` panel launcher.
- **Diagnostics**: 5-second auto-refresh toggle, raw diagnostics drawer, and plain-text report export.

## Screenshots
Screenshots for the **Hybrid System Health Dashboard** and **XFCE Theme Switcher** are available in `docs/screenshots/`.

---

## Dependencies
- **Required**: `python` (3.10+), `python-gobject`, `gtk3`, `xfconf`
- **Optional**: `lm_sensors` (thermal readings), `smartmontools` (S.M.A.R.T. health checks), `xfce4-panel` (panel theme toggle button)

---

## Installation
- **Arch/CachyOS (Pre-built)**: Download `pavilion-*.pkg.tar.zst` from [Releases](https://github.com) and run `sudo pacman -U pavilion-*.pkg.tar.zst`
- **Arch/CachyOS (Source)**: Clone the repo, navigate to `packaging/arch`, and run `makepkg -si`
- **Other Distros**: Install GTK3/Python bindings via your package manager, then run `make install PREFIX=~/.local` from the repo root

---

## Usage
- Launch from XFCE Whisker Menu or run `pavilion` in a terminal
- Toggle Light/Dark themes headlessly with `pavilion --toggle-theme`
