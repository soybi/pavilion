import subprocess
import sys
from pathlib import Path
import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, GLib, GdkPixbuf, Pango
from pavilion import __version__
from pavilion.backend import toggle_xfce_theme
from pavilion.health_tab import HealthTab
from pavilion.theme_tab import ThemeTab


class PavilionWindow(Gtk.Window):
    def __init__(self):
        super().__init__(title="Pavilion")
        self.set_default_size(760, 560)
        self.set_border_width(10)
        self.set_icon_name("io.github.soybi.pavilion")
        self._title_font_provider = None
        self._last_title_css = b""
        self._apply_accent_css()
        self._sync_window_title_font()
        self.connect("style-updated", lambda *_: self._sync_window_title_font())

        header = Gtk.HeaderBar()
        header.set_show_close_button(True)
        header.props.title = "Pavilion"
        header.props.subtitle = "System Health & XFCE Theme"

        about_btn = Gtk.Button.new_from_icon_name(
            "help-about-symbolic", Gtk.IconSize.BUTTON
        )
        about_btn.set_tooltip_text("About Pavilion")
        about_btn.connect("clicked", self.on_about_clicked)
        header.pack_end(about_btn)

        self.set_titlebar(header)

        notebook = Gtk.Notebook()
        self.add(notebook)

        notebook.append_page(HealthTab(self), Gtk.Label(label="System Health"))
        notebook.append_page(ThemeTab(), Gtk.Label(label="XFCE Theme"))

    def _apply_accent_css(self):
        css = b"""
        button:not(.titlebutton):hover {
            background-image: none;
            background-color: alpha(@theme_selected_bg_color, 0.22);
            border-color: @theme_selected_bg_color;
            transition: all 140ms ease;
        }
        button:not(.titlebutton):active {
            background-image: none;
            background-color: alpha(@theme_selected_bg_color, 0.36);
            border-color: @theme_selected_bg_color;
        }
        button.suggested-action:hover {
            background-image: none;
            background-color: shade(@theme_selected_bg_color, 1.12);
            border-color: shade(@theme_selected_bg_color, 1.12);
            color: @theme_selected_fg_color;
        }
        """
        provider = Gtk.CssProvider()
        provider.load_from_data(css)
        screen = Gdk.Screen.get_default()
        if screen:
            Gtk.StyleContext.add_provider_for_screen(
                screen, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
            )

    def _sync_window_title_font(self):
        font_str = ""
        try:
            out = subprocess.check_output(
                ["xfconf-query", "-c", "xfwm4", "-p", "/general/title_font"],
                stderr=subprocess.DEVNULL,
                text=True,
            ).strip()
            if out:
                font_str = out
        except Exception:
            pass

        if not font_str:
            settings = Gtk.Settings.get_default()
            if settings:
                font_str = settings.get_property("gtk-font-name") or ""
        if not font_str:
            return

        desc = Pango.FontDescription.from_string(font_str)
        family = desc.get_family() or "Sans"
        size_pts = (desc.get_size() / Pango.SCALE) if desc.get_size() > 0 else 10.0
        sub_pts = max(8.0, size_pts - 1.5)
        weight_num = int(desc.get_weight())
        style_map = {
            Pango.Style.ITALIC: "italic",
            Pango.Style.OBLIQUE: "oblique",
        }
        font_style = style_map.get(desc.get_style(), "normal")

        css = f"""
        headerbar .title {{
            font-family: "{family}";
            font-size: {size_pts:.1f}pt;
            font-weight: {weight_num};
            font-style: {font_style};
        }}
        headerbar .subtitle {{
            font-family: "{family}";
            font-size: {sub_pts:.1f}pt;
            font-style: {font_style};
        }}
        """.encode("utf-8")

        if css == self._last_title_css:
            return
        self._last_title_css = css
        screen = Gdk.Screen.get_default()
        if not screen:
            return
        if self._title_font_provider is None:
            self._title_font_provider = Gtk.CssProvider()
            Gtk.StyleContext.add_provider_for_screen(
                screen,
                self._title_font_provider,
                Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
            )
        self._title_font_provider.load_from_data(css)

    def on_about_clicked(self, _widget):
        about = Gtk.AboutDialog(transient_for=self, modal=True)
        about.set_program_name("Pavilion")
        about.set_version(__version__)
        about.set_comments(
            "A lightweight GTK3 system health monitor and one-click XFCE theme switcher."
        )
        about.set_website("https://github.com/soybi/pavilion")
        about.set_website_label("GitHub Repository")
        about.set_authors(["Soybi"])
        about.set_license_type(Gtk.License.MIT_X11)

        icon_theme = Gtk.IconTheme.get_default()
        if icon_theme.has_icon("io.github.soybi.pavilion"):
            about.set_logo_icon_name("io.github.soybi.pavilion")
        else:
            svg_path = Path(__file__).resolve().parent.parent / "data" / "io.github.soybi.pavilion.svg"
            if svg_path.exists():
                about.set_logo(GdkPixbuf.Pixbuf.new_from_file_at_scale(str(svg_path), 64, 64, True))

        about.run()
        about.destroy()


def main() -> int:
    if "--toggle-theme" in sys.argv:
        toggle_xfce_theme(notify=True)
        return 0

    # Lets the window match StartupWMClass=pavilion in the .desktop file.
    GLib.set_prgname("pavilion")
    GLib.set_application_name("Pavilion")

    win = PavilionWindow()
    win.connect("destroy", Gtk.main_quit)
    win.show_all()
    Gtk.main()
    return 0
