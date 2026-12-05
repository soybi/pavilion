from pathlib import Path
import configparser
import json
import os
import re
import shutil
import subprocess
import time

ANSI_ESCAPE = re.compile(r"\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])")
LOCK_FILE = Path(os.environ.get("XDG_RUNTIME_DIR", "/tmp")) / "pavilion-theme-toggle.lock"
DEBOUNCE_SECONDS = 1.5


def _acquire_toggle_debounce() -> bool:
    now = time.monotonic()
    try:
        if LOCK_FILE.exists():
            last = float(LOCK_FILE.read_text(encoding="utf-8").strip() or 0)
            if (now - last) < DEBOUNCE_SECONDS:
                return False
        LOCK_FILE.write_text(str(now), encoding="utf-8")
        return True
    except (OSError, ValueError):
        return True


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


CONFIG_PATH = os.path.expanduser("~/.config/pavilion/config.json")


def load_config() -> dict:
    try:
        if os.path.isfile(CONFIG_PATH):
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    return data
    except Exception:
        pass
    return {}


def save_config(cfg: dict) -> None:
    os.makedirs(os.path.dirname(CONFIG_PATH), exist_ok=True)
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)



def get_xfce_panels() -> list[int]:
    try:
        out = subprocess.check_output(
            ["xfconf-query", "-c", "xfce4-panel", "-p", "/panels"],
            stderr=subprocess.DEVNULL, text=True
        )
        ids = sorted(int(x) for x in out.splitlines() if x.strip().isdigit())
        return ids if ids else [1]
    except Exception:
        return [1]


def check_gtk4_readiness() -> list[str]:
    warnings = []
    portals = ["/usr/lib/xdg-desktop-portal-gtk", "/usr/libexec/xdg-desktop-portal-gtk"]
    if not any(os.path.exists(p) for p in portals) and not shutil.which("xdg-desktop-portal-gtk"):
        warnings.append("xdg-desktop-portal-gtk not found: GTK4/libadwaita apps may not switch live.")
    css = os.path.expanduser("~/.config/gtk-4.0/gtk.css")
    if os.path.exists(css) or os.path.islink(css):
        warnings.append("Custom ~/.config/gtk-4.0/gtk.css detected: overrides live libadwaita color-scheme.")
    return warnings


def _sync_extra_targets(is_dark: bool, sync_panel_dark: bool) -> None:
    if sync_panel_dark:
        subprocess.run(
            ["xfconf-query", "-c", "xfce4-panel", "-p", "/panels/dark-mode",
             "-n", "-t", "bool", "-s", "true" if is_dark else "false"],
            stderr=subprocess.DEVNULL, check=False
        )
    for qt_ver in ("qt5ct", "qt6ct"):
        conf = Path.home() / ".config" / qt_ver / f"{qt_ver}.conf"
        if conf.is_file():
            try:
                cp = configparser.ConfigParser()
                cp.optionxform = str
                cp.read(conf, encoding="utf-8")
                if "Appearance" in cp and "custom_palette" in cp["Appearance"]:
                    cp["Appearance"]["custom_palette"] = "true" if is_dark else "false"
                    with conf.open("w", encoding="utf-8") as f:
                        cp.write(f, space_around_delimiters=False)
            except Exception:
                pass


def list_installed_themes() -> tuple[list[str], list[str]]:
    gtk_themes = set()
    wm_themes = set()
    bases = [
        os.path.expanduser("~/.themes"),
        os.path.expanduser("~/.local/share/themes"),
        "/usr/share/themes",
    ]
    for base in bases:
        if not os.path.isdir(base):
            continue
        for entry in os.listdir(base):
            full = os.path.join(base, entry)
            if not os.path.isdir(full):
                continue
            if os.path.isdir(os.path.join(full, "gtk-3.0")) or os.path.isdir(os.path.join(full, "gtk-2.0")):
                gtk_themes.add(entry)
            if os.path.isdir(os.path.join(full, "xfwm4")):
                wm_themes.add(entry)
    return sorted(gtk_themes, key=str.lower), sorted(wm_themes, key=str.lower)


def list_installed_icons() -> list[str]:
    icons = set()
    bases = [
        os.path.expanduser("~/.icons"),
        os.path.expanduser("~/.local/share/icons"),
        "/usr/share/icons",
    ]
    for base in bases:
        if not os.path.isdir(base):
            continue
        for entry in os.listdir(base):
            if entry in ("default", "hicolor", "locolor"):
                continue
            full = os.path.join(base, entry)
            if os.path.isfile(os.path.join(full, "index.theme")):
                icons.add(entry)
    return sorted(icons, key=str.lower)


def get_theme_info() -> dict:
    gtk_theme = xfconf_get("xsettings", "/Net/ThemeName")
    wm_theme = xfconf_get("xfwm4", "/general/theme")
    icon_theme = xfconf_get("xsettings", "/Net/IconThemeName")
    cfg = load_config()
    if cfg.get("dark_gtk") and gtk_theme == cfg["dark_gtk"]:
        is_dark = True
    elif cfg.get("light_gtk") and gtk_theme == cfg["light_gtk"]:
        is_dark = False
    else:
        is_dark = bool(re.search(r"-[Dd]ark", gtk_theme))
    return {
        "mode": "Dark Mode" if is_dark else "Light Mode",
        "is_dark": is_dark,
        "gtk": gtk_theme,
        "wm": wm_theme,
        "icons": icon_theme,
    }


def toggle_xfce_theme(notify: bool = False) -> str:
    info = get_theme_info()
    cur_gtk, cur_wm, cur_icons = info["gtk"], info["wm"], info["icons"]
    cfg = load_config()

    if info["is_dark"]:
        new_mode = "Light Mode"
        color_scheme = "prefer-light"
        target_gtk = cfg.get("light_gtk") or re.sub(r"-dark", "-light", re.sub(r"-Dark", "-Light", cur_gtk))
        if not theme_exists(target_gtk):
            stripped = re.sub(r"-[Dd]ark", "", cur_gtk)
            target_gtk = stripped if theme_exists(stripped) else "Adwaita"

        target_wm = cfg.get("light_wm") or re.sub(r"-dark", "-light", re.sub(r"-Dark", "-Light", cur_wm))
        if not theme_exists(target_wm):
            stripped_wm = re.sub(r"-[Dd]ark", "", cur_wm)
            target_wm = stripped_wm if theme_exists(stripped_wm) else target_gtk

        target_icons = cfg.get("light_icons") or re.sub(r"-dark", "-light", re.sub(r"-Dark", "-Light", cur_icons))
        if not icon_exists(target_icons):
            stripped_ic = re.sub(r"-[Dd]ark", "", cur_icons)
            target_icons = stripped_ic if icon_exists(stripped_ic) else "Papirus-Light"
    else:
        new_mode = "Dark Mode"
        color_scheme = "prefer-dark"
        if cfg.get("dark_gtk"):
            target_gtk = cfg["dark_gtk"]
        elif re.search(r"-[Ll]ight", cur_gtk):
            target_gtk = re.sub(r"-light", "-dark", re.sub(r"-Light", "-Dark", cur_gtk))
        else:
            target_gtk = f"{cur_gtk}-dark" if theme_exists(f"{cur_gtk}-dark") else f"{cur_gtk}-Dark"
        if not theme_exists(target_gtk):
            target_gtk = "Adwaita-dark"

        if cfg.get("dark_wm"):
            target_wm = cfg["dark_wm"]
        elif re.search(r"-[Ll]ight", cur_wm):
            target_wm = re.sub(r"-light", "-dark", re.sub(r"-Light", "-Dark", cur_wm))
        else:
            target_wm = f"{cur_wm}-dark" if theme_exists(f"{cur_wm}-dark") else f"{cur_wm}-Dark"
        if not theme_exists(target_wm):
            target_wm = target_gtk

        if cfg.get("dark_icons"):
            target_icons = cfg["dark_icons"]
        elif re.search(r"-[Ll]ight", cur_icons):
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

    if notify and shutil.which("notify-send"):
        icon_name = "weather-clear-night-symbolic" if new_mode == "Dark Mode" else "weather-clear-symbolic"
        subprocess.run(
            ["notify-send", "-a", "Pavilion", "-i", icon_name, f"Switched to {new_mode}", f"GTK: {target_gtk} | Icons: {target_icons}"],
            stderr=subprocess.DEVNULL,
            check=False,
        )

    log_event("INFO", f"Switched theme to {new_mode} (GTK: {target_gtk}, Icons: {target_icons})")
    return new_mode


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


def add_panel_toggle_button(panel_id: int | None = None) -> str:
    if panel_toggle_exists():
        return "Panel toggle button already exists."

    panel_ids = get_xfce_panels()
    if panel_id is None or panel_id not in panel_ids:
        panel_id = panel_ids[0]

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

    try:
        cur_ids_out = subprocess.check_output(
            ["xfconf-query", "-c", "xfce4-panel", "-p", f"/panels/panel-{panel_id}/plugin-ids"],
            stderr=subprocess.DEVNULL,
            text=True,
        )
        cur_ids = [line.strip() for line in cur_ids_out.splitlines() if line.strip().isdigit()]
    except subprocess.CalledProcessError:
        cur_ids = []
    cur_ids.append(str(next_id))

    cmd = ["xfconf-query", "-c", "xfce4-panel", "-p", f"/panels/panel-{panel_id}/plugin-ids"]
    if len(cur_ids) == 1:
        cmd.extend(["-n", "-a"])
    for cid in cur_ids:
        cmd.extend(["-t", "int", "-s", cid])
    subprocess.run(cmd, check=True)
    subprocess.run(["xfce4-panel", "-r"], check=False)
    msg = f"Added toggle button (plugin-{next_id}) to panel-{panel_id}."
    log_event("INFO", msg)
    return msg


def remove_panel_toggle_button() -> str:
    panel_dir = os.path.expanduser("~/.config/xfce4/panel")
    if not os.path.isdir(panel_dir):
        return "No panel toggle button found."

    target_ids = []
    target_files = []
    for root_dir, _, files in os.walk(panel_dir):
        for fname in files:
            if fname.endswith(".desktop"):
                fpath = os.path.join(root_dir, fname)
                try:
                    with open(fpath, "r", encoding="utf-8", errors="ignore") as f:
                        content = f.read()
                    if "pavilion --toggle-theme" in content or "toggle-xfce-theme.sh" in content:
                        target_files.append(fpath)
                        m = re.search(r"launcher-([0-9]+)", root_dir)
                        if m and m.group(1) not in target_ids:
                            target_ids.append(m.group(1))
                except OSError:
                    pass

    if not target_ids and not target_files:
        return "No panel toggle button found."

    panels_out = subprocess.check_output(
        ["xfconf-query", "-c", "xfce4-panel", "-p", "/panels"],
        stderr=subprocess.DEVNULL, text=True
    )
    panel_ids = sorted(int(line) for line in panels_out.splitlines() if line.strip().isdigit())

    for pid in panel_ids:
        prop = f"/panels/panel-{pid}/plugin-ids"
        try:
            cur_out = subprocess.check_output(
                ["xfconf-query", "-c", "xfce4-panel", "-p", prop],
                stderr=subprocess.DEVNULL, text=True
            )
        except subprocess.CalledProcessError:
            continue
        cur_ids = [line.strip() for line in cur_out.splitlines() if line.strip().isdigit()]
        new_ids = [cid for cid in cur_ids if cid not in target_ids]
        if len(new_ids) != len(cur_ids):
            subprocess.run(["xfconf-query", "-c", "xfce4-panel", "-p", prop, "-r", "-R"], check=False)
            if new_ids:
                cmd = ["xfconf-query", "-c", "xfce4-panel", "-p", prop, "-n", "-a"]
                for cid in new_ids:
                    cmd.extend(["-t", "int", "-s", cid])
                subprocess.run(cmd, check=True)

    for tid in target_ids:
        subprocess.run(
            ["xfconf-query", "-c", "xfce4-panel", "-p", f"/plugins/plugin-{tid}", "-r", "-R"],
            stderr=subprocess.DEVNULL, check=False
        )
        shutil.rmtree(os.path.join(panel_dir, f"launcher-{tid}"), ignore_errors=True)

    for fpath in target_files:
        if os.path.exists(fpath):
            os.remove(fpath)

    subprocess.run(["xfce4-panel", "-r"], check=False)
    removed = ", ".join(f"plugin-{tid}" for tid in target_ids) or "launcher"
    msg = f"Removed toggle button ({removed}) from panel."
    log_event("INFO", msg)
    return msg


def _ping_ms() -> str:
    if not shutil.which("ping"):
        return ""
    out = subprocess.run(
        ["ping", "-c", "1", "-W", "2", "1.1.1.1"],
        capture_output=True, text=True, check=False,
    ).stdout
    m = re.search(r"time[=<]([\d.]+)\s*ms", out)
    return f"{m.group(1)} ms" if m else ""


def _fmt_bytes(num_bytes: int) -> str:
    val = float(num_bytes)
    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if val < 1024.0 or unit == "TiB":
            return f"{val:.1f} {unit}" if unit != "B" else f"{int(val)} B"
        val /= 1024.0
    return f"{num_bytes} B"


def _parse_meminfo() -> dict:
    info = {}
    try:
        with open("/proc/meminfo", "r", encoding="utf-8") as f:
            for line in f:
                parts = line.split()
                if len(parts) >= 2 and parts[1].isdigit():
                    info[parts[0].rstrip(":")] = int(parts[1]) * 1024
    except OSError:
        pass
    mem_total = info.get("MemTotal", 0)
    mem_avail = info.get("MemAvailable", info.get("MemFree", 0))
    mem_used = max(0, mem_total - mem_avail)
    swap_total = info.get("SwapTotal", 0)
    swap_free = info.get("SwapFree", 0)
    swap_used = max(0, swap_total - swap_free)
    return {
        "mem_total": mem_total,
        "mem_used": mem_used,
        "mem_pct": (mem_used / mem_total) if mem_total else 0.0,
        "mem_text": f"{_fmt_bytes(mem_used)} / {_fmt_bytes(mem_total)} ({int(round((mem_used / mem_total) * 100)) if mem_total else 0}%)",
        "swap_total": swap_total,
        "swap_used": swap_used,
        "swap_pct": (swap_used / swap_total) if swap_total else 0.0,
        "swap_text": (
            f"{_fmt_bytes(swap_used)} / {_fmt_bytes(swap_total)} ({int(round((swap_used / swap_total) * 100))}%)"
            if swap_total else "Disabled / 0 B"
        ),
    }


def _parse_temps() -> list:
    readings = []
    if shutil.which("sensors"):
        raw = ANSI_ESCAPE.sub("", subprocess.getoutput("sensors"))
        for line in raw.splitlines():
            m = re.match(r"^([^:]+):\s*\+?([0-9]+(?:\.[0-9]+)?)°C", line.strip())
            if m:
                readings.append((m.group(1).strip(), float(m.group(2))))
    if not readings and os.path.isdir("/sys/class/thermal"):
        for zone in sorted(os.listdir("/sys/class/thermal")):
            if not zone.startswith("thermal_zone"):
                continue
            zdir = os.path.join("/sys/class/thermal", zone)
            try:
                with open(os.path.join(zdir, "temp"), "r", encoding="utf-8") as f:
                    raw_t = int(f.read().strip())
                if raw_t > 0:
                    ztype = zone
                    tfile = os.path.join(zdir, "type")
                    if os.path.isfile(tfile):
                        with open(tfile, "r", encoding="utf-8") as f:
                            ztype = f.read().strip() or zone
                    readings.append((ztype, raw_t / 1000.0))
            except (OSError, ValueError):
                pass
    return readings[:8]


def _wake_network_automounts() -> None:
    fstab = Path("/etc/fstab")
    if not fstab.exists():
        return
    targets = []
    for raw in fstab.read_text(errors="ignore").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        if len(parts) >= 3:
            fstype = parts.pop(2)
            mountpoint = parts.pop(1)
            if fstype in ("cifs", "smb3", "nfs", "nfs4"):
                targets.append(mountpoint)
    if not targets:
        return
    import concurrent.futures
    with concurrent.futures.ThreadPoolExecutor(max_workers=len(targets)) as pool:
        futs = [pool.submit(os.listdir, mp) for mp in targets]
        concurrent.futures.wait(futs, timeout=2.5)


def _get_storage_mounts() -> list:
    _wake_network_automounts()
    cmd = (
        "df -hP "
        "-x tmpfs -x devtmpfs -x squashfs -x efivarfs "
        "-x fuse.gvfsd-fuse -x fuse-overlayfs -x overlay"
    )
    out = subprocess.getoutput(cmd)
    mounts = []
    for line in out.splitlines()[1:]:
        parts = line.split()
        if len(parts) < 6:
            continue
        fs, size, used, avail, pct_str = parts[0], parts[1], parts[2], parts[3], parts[4]
        mountpoint = " ".join(parts[5:])
        if fs in ("fuse-overlayfs", "overlay", "tmpfs", "devtmpfs") or mountpoint.startswith("/run/user/"):
            continue
        try:
            pct = min(1.0, max(0.0, int(pct_str.rstrip("%")) / 100.0))
        except ValueError:
            pct = 0.0
        mounts.append({
            "fs": fs,
            "size": size,
            "used": used,
            "avail": avail,
            "pct_str": pct_str,
            "pct": pct,
            "mount": mountpoint,
        })
    return mounts


def _parse_smart_details(smart_out: str) -> str:
    temp = wear = hours = tbw = ""
    for line in smart_out.splitlines():
        s = line.strip()
        parts = s.split()
        if not parts:
            continue
        if not temp:
            if s.startswith("Temperature:") and len(parts) >= 2:
                temp = f"{parts[1]}°C"
            elif "Temperature_Celsius" in s and len(parts) >= 10:
                temp = f"{parts[9]}°C"
        if not wear:
            if s.startswith("Percentage Used:") and len(parts) >= 3:
                try:
                    wear = f"{100 - int(parts[2].rstrip("%"))}% life left"
                except ValueError:
                    pass
            elif any(k in s for k in ("Wear_Leveling_Count", "Media_Wearout_Indicator")) and len(parts) >= 4:
                try:
                    wear = f"{int(parts[3])}% life left"
                except ValueError:
                    pass
            elif "SSD_Life_Left" in s and len(parts) >= 10:
                try:
                    wear = f"{int(parts[9])}% life left"
                except ValueError:
                    pass
        if not hours:
            if s.startswith("Power On Hours:") and len(parts) >= 4:
                hours = f"{parts[3].replace(",", "")}h"
            elif "Power_On_Hours" in s and len(parts) >= 10:
                hours = f"{parts[9]}h"
        if not tbw:
            if "Lifetime_Writes_GiB" in s and len(parts) >= 10 and parts[9].isdigit():
                tbw = f"{(int(parts[9]) * 1073741824) / 1000000000000:.2f} TB"
            elif "Total_LBAs_Written" in s and len(parts) >= 10 and parts[9].isdigit():
                tbw = f"{(int(parts[9]) * 512) / 1000000000000:.2f} TB"
            elif s.startswith("Data Units Written:") and len(parts) >= 4:
                raw_u = parts[3].replace(",", "")
                if raw_u.isdigit():
                    tbw = f"{(int(raw_u) * 512000) / 1000000000000:.2f} TB"

    details = []
    if temp:
        details.append(f"Temp: {temp}")
    if wear:
        details.append(f"Health: {wear}")
    if hours:
        details.append(f"Power-On: {hours}")
    if tbw:
        details.append(f"TBW: {tbw}")
    return f" ({chr(32).join(["|", ""])})" if False else (f" ({' | '.join(details)})" if details else "")


def _get_smart_status() -> list:
    devs = sorted({
        m.group(1)
        for name in os.listdir("/sys/block")
        if (m := re.match(r"^(sd[a-z]+|nvme[0-9]+n[0-9]+)$", name))
    })
    if not devs:
        return ["No physical drives detected"]
    results = []
    for dev in devs:
        model_path = f"/sys/block/{dev}/device/model"
        rot_path = f"/sys/block/{dev}/queue/rotational"
        model = ""
        if os.path.isfile(model_path):
            try:
                model = open(model_path, "r", encoding="utf-8", errors="ignore").read().strip()
            except OSError:
                pass
        kind = ""
        if os.path.isfile(rot_path):
            try:
                kind = "HDD" if open(rot_path).read().strip() == "1" else "SSD"
            except OSError:
                pass
        label = f"/dev/{dev}"
        if model or kind:
            extra = " ".join(x for x in (model, f"({kind})" if kind else "") if x)
            label = f"{label} [{extra}]"

        if shutil.which("smartctl"):
            res = subprocess.run(
                ["sudo", "-n", "smartctl", "-H", "-A", f"/dev/{dev}"],
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                text=True,
                check=False,
            )
            out = res.stdout or ""
            extra = _parse_smart_details(out)
            if "PASSED" in out or "OK" in out:
                results.append(f"{label}: S.M.A.R.T. PASSED{extra}")
                continue
            elif "FAILED" in out:
                results.append(f"{label}: S.M.A.R.T. FAILED{extra}")
                continue
        results.append(f"{label}: Active")
    return results


def _get_failed_units() -> list:
    if not shutil.which("systemctl"):
        return []
    out = subprocess.getoutput("systemctl --failed --no-legend --plain").strip()
    if not out:
        return []
    units = []
    for line in out.splitlines():
        parts = line.split()
        if parts:
            units.append(next(iter(parts)))
    return units


def _get_top_processes() -> dict:
    cpu_out = subprocess.getoutput("ps -eo comm,%cpu,%mem --sort=-%cpu").splitlines()[1:4]
    mem_out = subprocess.getoutput("ps -eo comm,%cpu,%mem --sort=-%mem").splitlines()[1:4]
    top_cpu = []
    for line in cpu_out:
        parts = line.rsplit(None, 2)
        if len(parts) == 3:
            top_cpu.append((parts[0].strip(), f"{parts[1]}% CPU", f"{parts[2]}% RAM"))
    top_mem = []
    for line in mem_out:
        parts = line.rsplit(None, 2)
        if len(parts) == 3:
            top_mem.append((parts[0].strip(), f"{parts[2]}% RAM", f"{parts[1]}% CPU"))
    return {"cpu": top_cpu, "mem": top_mem}


def get_health_data(reveal_ip: bool = False) -> dict:
    os_name = "Linux"
    if os.path.isfile("/etc/os-release"):
        with open("/etc/os-release", "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                if line.startswith("PRETTY_NAME="):
                    os_name = line.split("=", 1)[1].strip().strip('"')
                    break

    kernel = os.uname().release
    uptime = subprocess.getoutput("uptime -p").strip() or "Unknown"
    try:
        l1, l5, l15 = os.getloadavg()
        load_avg = f"{l1:.2f}, {l5:.2f}, {l15:.2f}"
    except OSError:
        load_avg = "Unknown"

    if reveal_ip:
        ips = [
            tok.split("/")[0]
            for ln in subprocess.getoutput("ip -4 -o addr show scope global").splitlines()
            for tok in ln.split()
            if "/" in tok
        ]
        local_ips = " ".join(ips) if ips else "None"
    else:
        local_ips = "Hidden (enable Reveal IPs)"

    ping = _ping_ms()
    mem = _parse_meminfo()
    temps = _parse_temps()
    mounts = _get_storage_mounts()
    if not reveal_ip:
        for m in mounts:
            m["fs"] = re.sub(r"\b\d{1,3}(?:\.\d{1,3}){3}\b", "[hidden-ip]", m["fs"])
    smart = _get_smart_status()
    failed_units = _get_failed_units()
    procs = _get_top_processes()

    report_lines = [
        "=== SYSTEM & LOAD ===",
        f"OS:           {os_name}",
        f"Kernel:       {kernel}",
        f"Uptime:       {uptime}",
        f"Load Average: {load_avg}",
        "",
        "=== CPU & TEMPERATURES ===",
    ]
    if temps:
        for lbl, val in temps:
            report_lines.append(f"{lbl:<16} +{val:.1f}°C")
    else:
        report_lines.append("lm_sensors not available")

    report_lines.extend([
        "",
        "=== MEMORY & SWAP ===",
        f"RAM:          {mem['mem_text']}",
        f"Swap:         {mem['swap_text']}",
        "",
        "=== STORAGE (FILTERED) ===",
    ])
    for m in mounts:
        report_lines.append(f"{m['mount']:<18} {m['used']}/{m['size']} ({m['pct_str']}) [{m['fs']}]")

    report_lines.extend([
        "",
        "=== DRIVE S.M.A.R.T. & SERVICES ===",
        "S.M.A.R.T.:   " + "; ".join(smart),
        "Failed Units: " + (", ".join((str(next(iter(u), "")) if isinstance(u, (list, tuple)) else str(u)) for u in failed_units) if failed_units else "0 failed"),
        "",
        "=== TOP PROCESSES ===",
        "Top CPU:      " + (", ".join(f"{n} ({c})" for n, c, _ in procs["cpu"]) or "N/A"),
        "Top RAM:      " + (", ".join(f"{n} ({r})" for n, r, _ in procs["mem"]) or "N/A"),
        "",
        "=== NETWORK ===",
        f"Local IPs:    {local_ips}",
        "Internet:     " + (f"Online ({ping})" if ping else "Offline / Unreachable"),
    ])

    return {
        "os": os_name,
        "kernel": kernel,
        "uptime": uptime,
        "load_avg": load_avg,
        "local_ips": local_ips,
        "ping": ping,
        "mem": mem,
        "temps": temps,
        "mounts": mounts,
        "smart": smart,
        "failed_units": failed_units,
        "procs": procs,
        "raw_report": chr(10).join(report_lines),
    }


def get_health_report(reveal_ip: bool = False) -> str:
    return get_health_data(reveal_ip=reveal_ip)["raw_report"]


LOG_FILE = Path(os.path.expanduser("~/.local/state/pavilion/pavilion.log"))


def log_event(level: str, message: str) -> None:
    try:
        LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
        ts = time.strftime("%Y-%m-%d %H:%M:%S")
        entry = f"[{ts}] [{level.upper()}] {message}" + chr(10)
        lines = LOG_FILE.read_text(encoding="utf-8", errors="ignore").splitlines(True) if LOG_FILE.exists() else []
        lines.append(entry)
        LOG_FILE.write_text("".join(lines[-300:]), encoding="utf-8")
    except OSError:
        pass


def get_logs(errors_only: bool = False) -> str:
    if not LOG_FILE.is_file():
        return "No Pavilion activity recorded yet. Toggle a theme or panel button to generate entries."
    lines = LOG_FILE.read_text(encoding="utf-8", errors="ignore").splitlines()
    if errors_only:
        lines = [ln for ln in lines if "[ERROR]" in ln or "[WARN" in ln]
    out = chr(10).join(lines[-300:]).strip()
    out = ANSI_ESCAPE.sub("", out)
    out = re.sub(r"\b\d{1,3}(?:\.\d{1,3}){3}\b", "[hidden-ip]", out)
    return out or "No matching Pavilion log entries."


def clear_logs() -> None:
    try:
        if LOG_FILE.exists():
            LOG_FILE.write_text("", encoding="utf-8")
    except OSError:
        pass
