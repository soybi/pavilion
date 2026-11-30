...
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
