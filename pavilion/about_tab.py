from pathlib import Path
import subprocess
import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, GdkPixbuf, GLib
from pavilion import __version__
from pavilion.backend import get_theme_info
from pavilion.theme_tab import resolve_theme_palette

REPO_URL = "https://github.com/soybi/pavilion"


class AboutTab(Gtk.Box):
    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        self.set_border_width(18)

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        outer.set_valign(Gtk.Align.CENTER)
        outer.set_halign(Gtk.Align.CENTER)

        logo = Gtk.Image()
        icon_theme = Gtk.IconTheme.get_default()
        if icon_theme.has_icon("io.github.soybi.pavilion"):
            logo.set_from_icon_name("io.github.soybi.pavilion", Gtk.IconSize.DIALOG)
            logo.set_pixel_size(72)
        else:
            svg_path = Path(__file__).resolve().parent.parent / "data" / "io.github.soybi.pavilion.svg"
            if svg_path.exists():
                pb = GdkPixbuf.Pixbuf.new_from_file_at_scale(str(svg_path), 72, 72, True)
                logo.set_from_pixbuf(pb)
        outer.pack_start(logo, False, False, 4)

        title_lbl = Gtk.Label()
        title_lbl.set_markup("<span size='x-large'><b>Pavilion</b></span>")
        outer.pack_start(title_lbl, False, False, 0)

        self.ver_lbl = Gtk.Label()
        outer.pack_start(self.ver_lbl, False, False, 0)

        desc_lbl = Gtk.Label(
            label="A lightweight GTK3 system health monitor and one-click XFCE theme switcher."
        )
        desc_lbl.set_line_wrap(True)
        desc_lbl.set_max_width_chars(56)
        desc_lbl.set_justify(Gtk.Justification.CENTER)
        outer.pack_start(desc_lbl, False, False, 4)

        card = Gtk.Frame()
        card.set_shadow_type(Gtk.ShadowType.ETCHED_IN)
        grid = Gtk.Grid(column_spacing=24, row_spacing=8)
        grid.set_border_width(14)

        link_btn = Gtk.LinkButton.new_with_label(REPO_URL, "github.com/soybi/pavilion")
        link_btn.set_halign(Gtk.Align.START)
        link_btn.connect("activate-link", self._on_open_repo)

        rows = [
            ("Author:", Gtk.Label(label="Soybi", xalign=0)),
            ("License:", Gtk.Label(label="MIT License", xalign=0)),
            ("Repository:", link_btn),
        ]
        for idx, (k, w) in enumerate(rows):
            kl = Gtk.Label(xalign=0)
            kl.set_markup(f"<b>{k}</b>")
            grid.attach(kl, 0, idx, 1, 1)
            grid.attach(w, 1, idx, 1, 1)

        card.add(grid)
        outer.pack_start(card, False, False, 6)

        self.pack_start(outer, True, True, 0)
        self.connect("style-updated", lambda *_: self._refresh_colors())
        self._refresh_colors()

    def _on_open_repo(self, _btn: Gtk.LinkButton) -> bool:
        try:
            Gtk.show_uri_on_window(self.get_toplevel(), REPO_URL, Gtk.get_current_event_time())
            return True
        except Exception:
            subprocess.Popen(["xdg-open", REPO_URL], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True

    def _refresh_colors(self):
        is_dark = get_theme_info().get("is_dark", False)
        accent = resolve_theme_palette(self, is_dark)["accent"]
        self.ver_lbl.set_markup(
            f"<span foreground='{accent}'><b>Version {GLib.markup_escape_text(__version__)}</b></span>"
        )
