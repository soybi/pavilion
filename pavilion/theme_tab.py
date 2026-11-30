import threading
import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, GLib
from pavilion.backend import (
    get_theme_info,
    toggle_xfce_theme,
    panel_toggle_exists,
    add_panel_toggle_button,
    remove_panel_toggle_button,
    list_installed_themes,
    list_installed_icons,
    load_config,
    save_config,
)


def _build_combo(items: list[str], current_val: str) -> Gtk.ComboBoxText:
    combo = Gtk.ComboBoxText()
    combo.append("", "Auto (Detect)")
    active_idx = 0
    for idx, item in enumerate(items, start=1):
        combo.append(item, item)
        if item == current_val:
            active_idx = idx
    combo.set_active(active_idx)
    return combo


class ThemeTab(Gtk.Box):
    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        self.set_border_width(14)

        scrolled = Gtk.ScrolledWindow()
        scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)

        cur_frame = Gtk.Frame()
        cur_frame.set_shadow_type(Gtk.ShadowType.ETCHED_IN)
        cur_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        cur_box.set_border_width(12)
        cur_hdr = Gtk.Label(xalign=0)
        cur_hdr.set_markup("<b>Active Desktop Appearance</b>")
        cur_box.pack_start(cur_hdr, False, False, 0)
        cur_box.pack_start(Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL), False, False, 0)

        info_grid = Gtk.Grid(column_spacing=24, row_spacing=6)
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
            lbl = Gtk.Label(xalign=0)
            lbl.set_markup(f"<b>{title}</b>")
            info_grid.attach(lbl, 0, idx, 1, 1)
            info_grid.attach(widget, 1, idx, 1, 1)

        cur_box.pack_start(info_grid, False, False, 0)
        cur_frame.add(cur_box)
        inner.pack_start(cur_frame, False, False, 0)

        preset_frame = Gtk.Frame()
        preset_frame.set_shadow_type(Gtk.ShadowType.ETCHED_IN)
        preset_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        preset_box.set_border_width(12)
        preset_hdr = Gtk.Label(xalign=0)
        preset_hdr.set_markup("<b>Light &amp; Dark Theme Presets</b>")
        preset_box.pack_start(preset_hdr, False, False, 0)
        preset_box.pack_start(Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL), False, False, 0)

        gtk_themes, wm_themes = list_installed_themes()
        icon_themes = list_installed_icons()
        cfg = load_config()

        p_grid = Gtk.Grid(column_spacing=16, row_spacing=8)
        hdr_l = Gtk.Label(xalign=0)
        hdr_l.set_markup("<b>Light Preset</b>")
        hdr_d = Gtk.Label(xalign=0)
        hdr_d.set_markup("<b>Dark Preset</b>")
        p_grid.attach(hdr_l, 1, 0, 1, 1)
        p_grid.attach(hdr_d, 2, 0, 1, 1)

        self.cmb_light_gtk = _build_combo(gtk_themes, cfg.get("light_gtk", ""))
        self.cmb_dark_gtk = _build_combo(gtk_themes, cfg.get("dark_gtk", ""))
        self.cmb_light_wm = _build_combo(wm_themes, cfg.get("light_wm", ""))
        self.cmb_dark_wm = _build_combo(wm_themes, cfg.get("dark_wm", ""))
        self.cmb_light_icons = _build_combo(icon_themes, cfg.get("light_icons", ""))
        self.cmb_dark_icons = _build_combo(icon_themes, cfg.get("dark_icons", ""))

        preset_rows = [
            ("GTK Theme:", self.cmb_light_gtk, self.cmb_dark_gtk),
            ("Window Borders:", self.cmb_light_wm, self.cmb_dark_wm),
            ("Icon Theme:", self.cmb_light_icons, self.cmb_dark_icons),
        ]
        for r_idx, (label_txt, w_light, w_dark) in enumerate(preset_rows, start=1):
            rl = Gtk.Label(xalign=0)
            rl.set_markup(f"<b>{label_txt}</b>")
            w_light.set_hexpand(True)
            w_dark.set_hexpand(True)
            p_grid.attach(rl, 0, r_idx, 1, 1)
            p_grid.attach(w_light, 1, r_idx, 1, 1)
            p_grid.attach(w_dark, 2, r_idx, 1, 1)

        preset_box.pack_start(p_grid, False, False, 0)

        save_btn = Gtk.Button(label="Save Presets")
        save_btn.set_image(Gtk.Image.new_from_icon_name("document-save-symbolic", Gtk.IconSize.BUTTON))
        save_btn.connect("clicked", self.on_save_presets)
        save_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        save_row.pack_end(save_btn, False, False, 0)
        preset_box.pack_start(save_row, False, False, 2)

        preset_frame.add(preset_box)
        inner.pack_start(preset_frame, False, False, 0)

        btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)

        toggle_btn = Gtk.Button(label="Switch Light / Dark Theme Now")
        toggle_btn.set_image(Gtk.Image.new_from_icon_name("preferences-desktop-theme-symbolic", Gtk.IconSize.BUTTON))
        toggle_btn.connect("clicked", self.on_toggle_theme)
        btn_row.pack_start(toggle_btn, False, False, 0)

        self.panel_btn = Gtk.Button(label="Add Panel Toggle Button")
        self.panel_btn.set_image(Gtk.Image.new_from_icon_name("list-add-symbolic", Gtk.IconSize.BUTTON))
        self.panel_btn.connect("clicked", self.on_panel_btn_clicked)
        btn_row.pack_start(self.panel_btn, False, False, 0)

        inner.pack_start(btn_row, False, False, 4)

        self._last_status = ("", "info")
        self.status_lbl = Gtk.Label(xalign=0)
        inner.pack_start(self.status_lbl, False, False, 0)
        self.connect("style-updated", self._on_theme_style_updated)

        scrolled.add(inner)
        self.pack_start(scrolled, True, True, 0)

        self.refresh_labels()
        self.update_panel_btn()

    def _on_theme_style_updated(self, *_args):
        self.refresh_labels()
        msg, kind = getattr(self, "_last_status", ("", "info"))
        if msg:
            self._set_status(msg, kind)

    def _set_status(self, msg: str, kind: str = "info"):
        self._last_status = (msg, kind)
        if not msg:
            self.status_lbl.set_text("")
            return
        is_dark = self._is_dark_mode(get_theme_info().get("mode", ""))
        if kind == "err":
            color = "#e06c75" if is_dark else "#991b1b"
        elif kind == "warn":
            color = "#e5c07b" if is_dark else "#92400e"
        else:
            color = "#56b6c2" if is_dark else "#0c4a6e"
        self.status_lbl.set_markup(f"<span foreground='{color}'><b>{GLib.markup_escape_text(msg)}</b></span>")

    def on_save_presets(self, _widget):
        cfg = load_config()
        cfg["light_gtk"] = self.cmb_light_gtk.get_active_id() or ""
        cfg["dark_gtk"] = self.cmb_dark_gtk.get_active_id() or ""
        cfg["light_wm"] = self.cmb_light_wm.get_active_id() or ""
        cfg["dark_wm"] = self.cmb_dark_wm.get_active_id() or ""
        cfg["light_icons"] = self.cmb_light_icons.get_active_id() or ""
        cfg["dark_icons"] = self.cmb_dark_icons.get_active_id() or ""
        save_config(cfg)
        self._set_status("Theme presets saved to ~/.config/pavilion/config.json", "info")

    def _is_dark_mode(self, mode_str: str) -> bool:
        if "dark" in mode_str.lower():
            return True
        if "light" in mode_str.lower():
            return False
        settings = Gtk.Settings.get_default()
        if settings:
            theme_name = (settings.get_property("gtk-theme-name") or "").lower()
            return "dark" in theme_name or "noir" in theme_name or "night" in theme_name
        return False

    def refresh_labels(self):
        info = get_theme_info()
        is_dark = self._is_dark_mode(info["mode"])

        val_color = "#56b6c2" if is_dark else "#0c4a6e"
        mode_color = gtk_color = wm_color = icon_color = val_color

        self.lbl_mode.set_markup(f"<span foreground='{mode_color}'><b>{GLib.markup_escape_text(info['mode'])}</b></span>")
        self.lbl_gtk.set_markup(f"<span foreground='{gtk_color}'><b>{GLib.markup_escape_text(info['gtk'])}</b></span>")
        self.lbl_wm.set_markup(f"<span foreground='{wm_color}'><b>{GLib.markup_escape_text(info['wm'])}</b></span>")
        self.lbl_icons.set_markup(f"<span foreground='{icon_color}'><b>{GLib.markup_escape_text(info['icons'])}</b></span>")

    def update_panel_btn(self):
        if panel_toggle_exists():
            self.panel_btn.set_label("Remove Panel Toggle Button")
            self.panel_btn.set_image(Gtk.Image.new_from_icon_name("list-remove-symbolic", Gtk.IconSize.BUTTON))
        else:
            self.panel_btn.set_label("Add Panel Toggle Button")
            self.panel_btn.set_image(Gtk.Image.new_from_icon_name("list-add-symbolic", Gtk.IconSize.BUTTON))
        self.panel_btn.set_sensitive(True)

    def on_toggle_theme(self, _widget):
        self._set_status("Switching theme and syncing power manager icon...", "warn")

        def worker():
            new_mode = toggle_xfce_theme(notify=False)
            GLib.idle_add(self._after_toggle, new_mode)

        threading.Thread(target=worker, daemon=True).start()

    def _after_toggle(self, new_mode: str):
        self.refresh_labels()
        self._set_status(f"Switched to {new_mode}.", "info")

    def on_panel_btn_clicked(self, _widget):
        removing = panel_toggle_exists()
        self.panel_btn.set_sensitive(False)
        self._set_status("Removing panel launcher..." if removing else "Adding panel launcher...", "warn")

        def worker():
            try:
                msg = remove_panel_toggle_button() if removing else add_panel_toggle_button()
            except Exception as exc:
                action = "remove" if removing else "add"
                msg = f"Failed to {action} panel button: {exc}"
            GLib.idle_add(self._after_panel, msg)

        threading.Thread(target=worker, daemon=True).start()

    def _after_panel(self, msg: str):
        self._set_status(msg, "err" if msg.startswith("Failed") else "info")
        self.update_panel_btn()
