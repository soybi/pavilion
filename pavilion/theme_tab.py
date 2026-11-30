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
        self.panel_btn.connect("clicked", self.on_panel_btn_clicked)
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
            self.panel_btn.set_label("Remove Panel Toggle Button")
            self.panel_btn.set_image(Gtk.Image.new_from_icon_name("list-remove-symbolic", Gtk.IconSize.BUTTON))
        else:
            self.panel_btn.set_label("Add Panel Toggle Button")
            self.panel_btn.set_image(Gtk.Image.new_from_icon_name("list-add-symbolic", Gtk.IconSize.BUTTON))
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

    def on_panel_btn_clicked(self, _widget):
        removing = panel_toggle_exists()
        self.panel_btn.set_sensitive(False)
        self.status_lbl.set_text("Removing panel launcher..." if removing else "Adding panel launcher...")

        def worker():
            try:
                msg = remove_panel_toggle_button() if removing else add_panel_toggle_button()
            except Exception as exc:
                action = "remove" if removing else "add"
                msg = f"Failed to {action} panel button: {exc}"
            GLib.idle_add(self._after_panel, msg)

        threading.Thread(target=worker, daemon=True).start()

    def _after_panel(self, msg: str):
        self.status_lbl.set_text(msg)
        self.update_panel_btn()
