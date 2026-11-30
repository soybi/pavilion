#!/usr/bin/env bash
# Generates the Pavilion project tree (GTK3 system health + XFCE theme toggle).
set -euo pipefail

ROOT="${ROOT:-$HOME/projects/pavilion}"

mkdir -p "$ROOT/pavilion" "$ROOT/data" "$ROOT/packaging/arch"

# ---------------------------------------------------------------- package ---
cat << 'EOF' > "$ROOT/pavilion/__init__.py"
__version__ = "1.0.0"
EOF

cat << 'EOF' > "$ROOT/pavilion/__main__.py"
import sys
from pavilion.app import main

if __name__ == "__main__":
    sys.exit(main())
EOF

# ---------------------------------------------------------------- backend ---
cat << 'EOF' > "$ROOT/pavilion/backend.py"
import os
import re
import shutil
import subprocess
import time

ANSI_ESCAPE = re.compile(r"\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])")


def xfconf_get(channel: str, prop: str) -> str:
    try:
        return subprocess.check_output(
            ["xfconf-query", "-c", channel, "-p", prop],
            stderr=subprocess.DEVNULL,
            text=True,
        ).strip()
    except Exception:
        return "Unknown"


def xfconf_set(channel: str, prop: str, val: str) -> None:
    subprocess.run(
        ["xfconf-query", "-c", channel, "-p", prop, "-s", val],
        stderr=subprocess.DEVNULL,
        check=False,
    )


def theme_exists(name: str) -> bool:
    paths = [
        os.path.expanduser(f"~/.themes/{name}"),
        os.path.expanduser(f"~/.local/share/themes/{name}"),
        f"/usr/share/themes/{name}",
    ]
    return any(os.path.isdir(p) for p in paths)


def icon_exists(name: str) -> bool:
    paths = [
        os.path.expanduser(f"~/.icons/{name}"),
        os.path.expanduser(f"~/.local/share/icons/{name}"),
        f"/usr/share/icons/{name}",
    ]
    return any(os.path.isdir(p) for p in paths)


def get_theme_info() -> dict:
    gtk_theme = xfconf_get("xsettings", "/Net/ThemeName")
    wm_theme = xfconf_get("xfwm4", "/general/theme")
    icon_theme = xfconf_get("xsettings", "/Net/IconThemeName")
    is_dark = bool(re.search(r"-[Dd]ark", gtk_theme))
    return {
        "mode": "Dark Mode" if is_dark else "Light Mode",
        "is_dark": is_dark,
        "gtk": gtk_theme,
        "wm": wm_theme,
        "icons": icon_theme,
    }


def toggle_xfce_theme() -> None:
    info = get_theme_info()
    cur_gtk, cur_wm, cur_icons = info["gtk"], info["wm"], info["icons"]

    if info["is_dark"]:
        color_scheme = "prefer-light"
        target_gtk = re.sub(r"-dark", "-light", re.sub(r"-Dark", "-Light", cur_gtk))
        if not theme_exists(target_gtk):
            stripped = re.sub(r"-[Dd]ark", "", cur_gtk)
            target_gtk = stripped if theme_exists(stripped) else "Adwaita"

        target_wm = re.sub(r"-dark", "-light", re.sub(r"-Dark", "-Light", cur_wm))
        if not theme_exists(target_wm):
            stripped_wm = re.sub(r"-[Dd]ark", "", cur_wm)
            target_wm = stripped_wm if theme_exists(stripped_wm) else target_gtk

        target_icons = re.sub(r"-dark", "-light", re.sub(r"-Dark", "-Light", cur_icons))
        if not icon_exists(target_icons):
            stripped_ic = re.sub(r"-[Dd]ark", "", cur_icons)
            target_icons = stripped_ic if icon_exists(stripped_ic) else "Papirus-Light"
    else:
        color_scheme = "prefer-dark"
        if re.search(r"-[Ll]ight", cur_gtk):
            target_gtk = re.sub(r"-light", "-dark", re.sub(r"-Light", "-Dark", cur_gtk))
        else:
            target_gtk = f"{cur_gtk}-dark" if theme_exists(f"{cur_gtk}-dark") else f"{cur_gtk}-Dark"
        if not theme_exists(target_gtk):
            target_gtk = "Adwaita-dark"

        if re.search(r"-[Ll]ight", cur_wm):
            target_wm = re.sub(r"-light", "-dark", re.sub(r"-Light", "-Dark", cur_wm))
        else:
            target_wm = f"{cur_wm}-dark" if theme_exists(f"{cur_wm}-dark") else f"{cur_wm}-Dark"
        if not theme_exists(target_wm):
            target_wm = target_gtk

        if re.search(r"-[Ll]ight", cur_icons):
            target_icons = re.sub(r"-light", "-dark", re.sub(r"-Light", "-Dark", cur_icons))
        else:
            target_icons = f"{cur_icons}-dark" if icon_exists(f"{cur_icons}-dark") else f"{cur_icons}-Dark"
        if not icon_exists(target_icons):
            target_icons = "Papirus-Dark"

    xfconf_set("xsettings", "/Net/ThemeName", target_gtk)
    xfconf_set("xsettings", "/Net/IconThemeName", target_icons)
    xfconf_set("xfwm4", "/general/theme", target_wm)

    if shutil.which("gsettings"):
        subprocess.run(["gsettings", "set", "org.gnome.desktop.interface", "color-scheme", color_scheme], stderr=subprocess.DEVNULL, check=False)
        subprocess.run(["gsettings", "set", "org.gnome.desktop.interface", "gtk-theme", target_gtk], stderr=subprocess.DEVNULL, check=False)
    elif shutil.which("dconf"):
        subprocess.run(["dconf", "write", "/org/gnome/desktop/interface/color-scheme", f"'{color_scheme}'"], stderr=subprocess.DEVNULL, check=False)
        subprocess.run(["dconf", "write", "/org/gnome/desktop/interface/gtk-theme", f"'{target_gtk}'"], stderr=subprocess.DEVNULL, check=False)

    if subprocess.run(["pgrep", "-f", "[x]fce4-power-manager"], stdout=subprocess.DEVNULL).returncode == 0:
        subprocess.run(["xfce4-power-manager", "--quit"], stderr=subprocess.DEVNULL, check=False)
        time.sleep(0.5)
        subprocess.Popen(["xfce4-power-manager"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)


def panel_toggle_exists() -> bool:
    panel_dir = os.path.expanduser("~/.config/xfce4/panel")
    if not os.path.isdir(panel_dir):
        return False
    for root_dir, _, files in os.walk(panel_dir):
        for fname in files:
            if fname.endswith(".desktop"):
                try:
                    with open(os.path.join(root_dir, fname), "r", encoding="utf-8", errors="ignore") as f:
                        content = f.read()
                        if "pavilion --toggle-theme" in content or "toggle-xfce-theme.sh" in content:
                            return True
                except OSError:
                    pass
    return False


def add_panel_toggle_button() -> str:
    if panel_toggle_exists():
        return "Panel toggle button already exists."

    panels_out = subprocess.check_output(["xfconf-query", "-c", "xfce4-panel", "-p", "/panels"], stderr=subprocess.DEVNULL, text=True)
    panel_ids = sorted(int(line) for line in panels_out.splitlines() if line.strip().isdigit())
    panel_id = panel_ids[0] if panel_ids else 1

    plugins_out = subprocess.check_output(["xfconf-query", "-c", "xfce4-panel", "-p", "/plugins", "-l"], stderr=subprocess.DEVNULL, text=True)
    plugin_nums = [int(m.group(1)) for line in plugins_out.splitlines() if (m := re.search(r"plugin-(\d+)", line))]
    next_id = (max(plugin_nums) if plugin_nums else 0) + 1

    launcher_dir = os.path.expanduser(f"~/.config/xfce4/panel/launcher-{next_id}")
    os.makedirs(launcher_dir, exist_ok=True)
    desktop_name = f"{int(time.time())}1.desktop"
    desktop_file = os.path.join(launcher_dir, desktop_name)

    exec_cmd = shutil.which("pavilion") or os.path.expanduser("~/.local/bin/pavilion")
    with open(desktop_file, "w", encoding="utf-8") as f:
        f.write(
            "[Desktop Entry]\n"
            "Version=1.0\n"
            "Type=Application\n"
            "Name=Toggle Light/Dark Theme\n"
            "Comment=Switch XFCE between Light and Dark mode\n"
            f"Exec={exec_cmd} --toggle-theme\n"
            "Icon=weather-clear-night-symbolic\n"
            "Terminal=false\n"
        )
    os.chmod(desktop_file, 0o755)

    subprocess.run(["xfconf-query", "-c", "xfce4-panel", "-p", f"/plugins/plugin-{next_id}", "-n", "-t", "string", "-s", "launcher"], check=True)
    subprocess.run(["xfconf-query", "-c", "xfce4-panel", "-p", f"/plugins/plugin-{next_id}/items", "-n", "-a", "-t", "string", "-s", desktop_name], check=True)

    cur_ids_out = subprocess.check_output(["xfconf-query", "-c", "xfce4-panel", "-p", f"/panels/panel-{panel_id}/plugin-ids"], stderr=subprocess.DEVNULL, text=True)
    cur_ids = [line.strip() for line in cur_ids_out.splitlines() if line.strip().isdigit()]
    cur_ids.append(str(next_id))

    cmd = ["xfconf-query", "-c", "xfce4-panel", "-p", f"/panels/panel-{panel_id}/plugin-ids"]
    for cid in cur_ids:
        cmd.extend(["-t", "int", "-s", cid])
    subprocess.run(cmd, check=True)
    subprocess.run(["xfce4-panel", "-r"], check=False)
    return f"Added toggle button (plugin-{next_id}) to panel-{panel_id}."


def _ping_ms() -> str:
    if not shutil.which("ping"):
        return ""
    out = subprocess.run(
        ["ping", "-c", "1", "-W", "2", "1.1.1.1"],
        capture_output=True, text=True, check=False,
    ).stdout
    m = re.search(r"time[=<]([\d.]+)\s*ms", out)
    return f"{m.group(1)} ms" if m else ""


def get_health_report(reveal_ip: bool = False) -> str:
    for candidate in ["~/.local/bin/linux-health.sh", "/usr/local/bin/linux-health.sh", "linux-health.sh"]:
        path = os.path.expanduser(candidate) if candidate.startswith("~") else shutil.which(candidate)
        if path and os.path.isfile(path) and os.access(path, os.X_OK):
            env = os.environ.copy()
            env["NO_COLOR"] = "1"
            cmd = [path] + (["--ip"] if reveal_ip else [])
            proc = subprocess.run(cmd, capture_output=True, text=True, env=env, check=False)
            return ANSI_ESCAPE.sub("", proc.stdout or proc.stderr)

    lines = ["==========================================", "         PAVILION SYSTEM HEALTH", "==========================================", ""]
    lines.append("=== SYSTEM & UPTIME ===")
    try:
        with open("/etc/os-release") as f:
            for line in f:
                if line.startswith("PRETTY_NAME="):
                    lines.append("OS:           " + line.split("=", 1)[1].strip().strip('"'))
                    break
    except OSError:
        pass
    lines.append("Kernel:       " + os.uname().release)
    uptime = subprocess.getoutput("uptime -p")
    lines.append("Uptime:       " + (uptime or "N/A"))
    lines.append("")

    lines.append("=== CPU & TEMPERATURES ===")
    if shutil.which("sensors"):
        out = subprocess.getoutput("sensors 2>/dev/null | grep -E '^(Core [0-9]+|Package id [0-9]+|temp[0-9]+):'")
        lines.append(out if out else "No sensor readings available.")
    else:
        lines.append("lm_sensors not installed.")
    lines.append("")

    lines.append("=== MEMORY & SWAP ===")
    lines.append(subprocess.getoutput("free -h"))
    lines.append("")

    lines.append("=== STORAGE ===")
    lines.append(subprocess.getoutput("df -h -x tmpfs -x devtmpfs -x squashfs"))
    lines.append("")

    lines.append("=== NETWORK ===")
    if reveal_ip:
        lines.append("Local IPs:    " + subprocess.getoutput("hostname -I"))
    else:
        lines.append("IPs:          [Hidden - enable Reveal IPs]")
    ping = _ping_ms()
    lines.append("Internet:     " + (f"Online ({ping})" if ping else "Offline / Unreachable"))
    return "\n".join(lines)
EOF

# ------------------------------------------------------------- health tab ---
cat << 'EOF' > "$ROOT/pavilion/health_tab.py"
import threading
import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, GLib, Pango
from pavilion.backend import get_health_report


class HealthTab(Gtk.Box):
    def __init__(self, parent_window: Gtk.Window):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.parent_window = parent_window
        self.set_border_width(8)

        toolbar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)

        self.refresh_btn = Gtk.Button(label="Refresh Report")
        self.refresh_btn.set_image(Gtk.Image.new_from_icon_name("view-refresh-symbolic", Gtk.IconSize.BUTTON))
        self.refresh_btn.connect("clicked", lambda _: self.refresh())
        toolbar.pack_start(self.refresh_btn, False, False, 0)

        self.show_ip_check = Gtk.CheckButton(label="Reveal IPs (--ip)")
        self.show_ip_check.connect("toggled", lambda _: self.refresh())
        toolbar.pack_start(self.show_ip_check, False, False, 0)

        self.spinner = Gtk.Spinner()
        toolbar.pack_start(self.spinner, False, False, 4)

        self.export_btn = Gtk.Button(label="Export Report...")
        self.export_btn.set_image(Gtk.Image.new_from_icon_name("document-save-symbolic", Gtk.IconSize.BUTTON))
        self.export_btn.connect("clicked", self.on_export)
        toolbar.pack_end(self.export_btn, False, False, 0)

        self.pack_start(toolbar, False, False, 0)

        scrolled = Gtk.ScrolledWindow()
        scrolled.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        scrolled.set_shadow_type(Gtk.ShadowType.IN)

        self.textview = Gtk.TextView()
        self.textview.set_editable(False)
        self.textview.set_cursor_visible(False)
        self.textview.set_left_margin(10)
        self.textview.set_right_margin(10)
        self.textview.set_top_margin(8)
        self.textview.set_bottom_margin(8)
        self.textview.override_font(Pango.FontDescription("Monospace 10"))
        self.textbuffer = self.textview.get_buffer()

        scrolled.add(self.textview)
        self.pack_start(scrolled, True, True, 0)

        self.refresh()

    def refresh(self):
        self.refresh_btn.set_sensitive(False)
        self.spinner.start()
        reveal_ip = self.show_ip_check.get_active()

        def worker():
            report = get_health_report(reveal_ip=reveal_ip)
            GLib.idle_add(self._on_done, report)

        threading.Thread(target=worker, daemon=True).start()

    def _on_done(self, report: str):
        self.textbuffer.set_text(report)
        self.spinner.stop()
        self.refresh_btn.set_sensitive(True)

    def on_export(self, _widget):
        dialog = Gtk.FileChooserDialog(
            title="Save Health Report",
            parent=self.parent_window,
            action=Gtk.FileChooserAction.SAVE,
        )
        dialog.add_buttons(Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL, Gtk.STOCK_SAVE, Gtk.ResponseType.OK)
        dialog.set_do_overwrite_confirmation(True)
        dialog.set_current_name("health-report.txt")
        if dialog.run() == Gtk.ResponseType.OK:
            filepath = dialog.get_filename()
            start, end = self.textbuffer.get_bounds()
            text = self.textbuffer.get_text(start, end, True)
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(text)
        dialog.destroy()
EOF

echo "Block 1 complete!"

# -------------------------------------------------------------- theme tab ---
cat << 'EOF' > "$ROOT/pavilion/theme_tab.py"
import threading
import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, GLib
from pavilion.backend import (
    get_theme_info,
    toggle_xfce_theme,
    panel_toggle_exists,
    add_panel_toggle_button,
)


class ThemeTab(Gtk.Box):
    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        self.set_border_width(16)

        info_grid = Gtk.Grid(column_spacing=16, row_spacing=10)
        self.lbl_mode = Gtk.Label(xalign=0)
        self.lbl_gtk = Gtk.Label(xalign=0)
        self.lbl_wm = Gtk.Label(xalign=0)
        self.lbl_icons = Gtk.Label(xalign=0)

        rows = [
            ("Current Mode:", self.lbl_mode),
            ("GTK Style:", self.lbl_gtk),
            ("Window Borders:", self.lbl_wm),
            ("Icon Theme:", self.lbl_icons),
        ]
        for idx, (title, widget) in enumerate(rows):
            lbl = Gtk.Label(label=f"<b>{title}</b>", xalign=0)
            lbl.set_use_markup(True)
            info_grid.attach(lbl, 0, idx, 1, 1)
            info_grid.attach(widget, 1, idx, 1, 1)

        self.pack_start(info_grid, False, False, 0)

        btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)

        toggle_btn = Gtk.Button(label="Switch Light / Dark Theme Now")
        toggle_btn.set_image(Gtk.Image.new_from_icon_name("preferences-desktop-theme-symbolic", Gtk.IconSize.BUTTON))
        toggle_btn.connect("clicked", self.on_toggle_theme)
        btn_row.pack_start(toggle_btn, False, False, 0)

        self.panel_btn = Gtk.Button(label="Add Panel Toggle Button")
        self.panel_btn.set_image(Gtk.Image.new_from_icon_name("list-add-symbolic", Gtk.IconSize.BUTTON))
        self.panel_btn.connect("clicked", self.on_add_panel)
        btn_row.pack_start(self.panel_btn, False, False, 0)

        self.pack_start(btn_row, False, False, 8)

        self.status_lbl = Gtk.Label(xalign=0)
        self.pack_start(self.status_lbl, False, False, 0)

        self.refresh_labels()
        self.update_panel_btn()

    def refresh_labels(self):
        info = get_theme_info()
        self.lbl_mode.set_text(info["mode"])
        self.lbl_gtk.set_text(info["gtk"])
        self.lbl_wm.set_text(info["wm"])
        self.lbl_icons.set_text(info["icons"])

    def update_panel_btn(self):
        if panel_toggle_exists():
            self.panel_btn.set_label("Panel Toggle Button Added")
            self.panel_btn.set_sensitive(False)
        else:
            self.panel_btn.set_label("Add Panel Toggle Button")
            self.panel_btn.set_sensitive(True)

    def on_toggle_theme(self, _widget):
        self.status_lbl.set_text("Switching theme and syncing power manager icon...")

        def worker():
            toggle_xfce_theme()
            GLib.idle_add(self._after_toggle)

        threading.Thread(target=worker, daemon=True).start()

    def _after_toggle(self):
        self.refresh_labels()
        self.status_lbl.set_text("Theme updated.")

    def on_add_panel(self, _widget):
        self.panel_btn.set_sensitive(False)
        self.status_lbl.set_text("Adding panel launcher...")

        def worker():
            try:
                msg = add_panel_toggle_button()
            except Exception as exc:
                msg = f"Failed to add panel button: {exc}"
            GLib.idle_add(self._after_panel, msg)

        threading.Thread(target=worker, daemon=True).start()

    def _after_panel(self, msg: str):
        self.status_lbl.set_text(msg)
        self.update_panel_btn()
EOF

# -------------------------------------------------------------------- app ---
cat << 'EOF' > "$ROOT/pavilion/app.py"
import sys
import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, GLib
from pavilion.backend import toggle_xfce_theme
from pavilion.health_tab import HealthTab
from pavilion.theme_tab import ThemeTab


class PavilionWindow(Gtk.Window):
    def __init__(self):
        super().__init__(title="Pavilion")
        self.set_default_size(760, 560)
        self.set_border_width(10)
        self.set_icon_name("io.github.soybi.pavilion")

        header = Gtk.HeaderBar()
        header.set_show_close_button(True)
        header.props.title = "Pavilion"
        header.props.subtitle = "System Health & XFCE Theme"
        self.set_titlebar(header)

        notebook = Gtk.Notebook()
        self.add(notebook)

        notebook.append_page(HealthTab(self), Gtk.Label(label="System Health"))
        notebook.append_page(ThemeTab(), Gtk.Label(label="XFCE Theme"))


def main() -> int:
    if "--toggle-theme" in sys.argv:
        toggle_xfce_theme()
        return 0

    # Lets the window match StartupWMClass=pavilion in the .desktop file.
    GLib.set_prgname("pavilion")
    GLib.set_application_name("Pavilion")

    win = PavilionWindow()
    win.connect("destroy", Gtk.main_quit)
    win.show_all()
    Gtk.main()
    return 0
EOF

# ------------------------------------------------------------- data files ---
cat << 'EOF' > "$ROOT/data/io.github.soybi.pavilion.desktop"
[Desktop Entry]
Type=Application
Name=Pavilion
Comment=System health diagnostics and XFCE Light/Dark theme switcher
Exec=pavilion
Icon=io.github.soybi.pavilion
Terminal=false
Categories=System;Settings;Utility;
StartupWMClass=pavilion
EOF

cat << 'EOF' > "$ROOT/data/io.github.soybi.pavilion.svg"
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
  <rect x="4" y="4" width="56" height="56" rx="14" fill="#2e3440"/>
  <path d="M12 36h10l5-14 8 24 6-14h11" fill="none" stroke="#88c0d0" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>
  <circle cx="48" cy="18" r="5" fill="#ebcb8b"/>
</svg>
EOF

# ------------------------------------------------------------- packaging ---
cat << 'EOF' > "$ROOT/pyproject.toml"
[build-system]
requires = ["setuptools>=61.0"]
build-backend = "setuptools.build_meta"

[project]
name = "pavilion"
version = "1.0.0"
description = "Cross-distro GTK3 System Health and XFCE Theme Control Center"
readme = "README.md"
requires-python = ">=3.8"
dependencies = ["PyGObject"]

[project.scripts]
pavilion = "pavilion.app:main"

[tool.setuptools]
packages = ["pavilion"]
EOF

# Makefile: recipe lines must start with a real TAB, so write a <TAB> marker
# and convert it afterwards.
cat << 'EOF' > "$ROOT/Makefile"
PREFIX ?= /usr/local
PYTHON ?= python3

.PHONY: install uninstall

install:
<TAB>$(PYTHON) -m pip install --no-deps --no-build-isolation --root="$(DESTDIR)/" --prefix="$(PREFIX)" .
<TAB>install -Dm644 data/io.github.soybi.pavilion.desktop "$(DESTDIR)$(PREFIX)/share/applications/io.github.soybi.pavilion.desktop"
<TAB>install -Dm644 data/io.github.soybi.pavilion.svg "$(DESTDIR)$(PREFIX)/share/icons/hicolor/scalable/apps/io.github.soybi.pavilion.svg"

uninstall:
<TAB>rm -f "$(DESTDIR)$(PREFIX)/bin/pavilion"
<TAB>rm -f "$(DESTDIR)$(PREFIX)/share/applications/io.github.soybi.pavilion.desktop"
<TAB>rm -f "$(DESTDIR)$(PREFIX)/share/icons/hicolor/scalable/apps/io.github.soybi.pavilion.svg"
EOF
sed -i 's/<TAB>/\t/' "$ROOT/Makefile"

cat << 'EOF' > "$ROOT/packaging/arch/PKGBUILD"
pkgname=pavilion
pkgver=1.0.0
pkgrel=1
pkgdesc="Cross-distro GTK3 System Health and XFCE Theme Control Center"
arch=("any")
url="https://github.com/soybi/pavilion"
license=("MIT")
depends=("python" "python-gobject" "gtk3")
makedepends=("python-setuptools" "python-pip")
optdepends=(
    "lm_sensors: CPU and hardware temperature readings"
    "smartmontools: Drive S.M.A.R.T. health status"
    "xfce4-panel: XFCE panel toggle launcher integration"
)

package() {
    cd "$startdir/../.."
    make install DESTDIR="$pkgdir" PREFIX=/usr
}
EOF

cat << 'EOF' > "$ROOT/.gitignore"
__pycache__/
*.py[cod]
build/
dist/
*.egg-info/
packaging/arch/pkg/
packaging/arch/src/
*.pkg.tar.*
EOF

cat << 'EOF' > "$ROOT/README.md"
# Pavilion

A lightweight, cross-distro Python + GTK3 desktop control center tailored for **XFCE**, combining live system diagnostics (`System Health`) and 1-click Light/Dark theme switching (`XFCE Theme`) into a single native Linux application.

## Features
- **System Health Tab:** Displays live OS/kernel info, CPU/hardware temperatures, memory/swap, disk usage, and network status with IP masking by default, an optional `--ip` toggle, and plain-text report export.
- **XFCE Theme Tab:** Shows active GTK, window border, and icon themes, switches Light/Dark modes cleanly (including `xfce4-power-manager` tray icon sync), and provides a 1-click **Add Panel Toggle Button**.
- **Zero External Script Dependencies:** Built-in Python/Shell backend works out of the box (and automatically uses `linux-health.sh` if installed).

## Installation

### Arch Linux / CachyOS (`PKGBUILD`)
```bash
cd packaging/arch
makepkg -si
```

### User Install (`Makefile`)
```bash
make install PREFIX=~/.local
```
EOF

echo "Block 2 complete! Full project ready at $ROOT"
