import sys

# Keep the panel's one-shot theme action lightweight: do not import GTK or tabs.
if "--toggle-theme" in sys.argv:
    from pavilion.backend import toggle_xfce_theme
    toggle_xfce_theme(notify=True)
    raise SystemExit(0)

import subprocess
import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, GLib, Pango
from pavilion.health_tab import HealthTab
from pavilion.theme_tab import ThemeTab
from pavilion.logs_tab import LogsTab
from pavilion.about_tab import AboutTab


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

        self.set_titlebar(header)

        notebook = Gtk.Notebook()
        self.add(notebook)

        notebook.append_page(HealthTab(self), Gtk.Label(label="System Health"))
        notebook.append_page(ThemeTab(), Gtk.Label(label="XFCE Theme"))
        self.logs_tab = LogsTab()
        notebook.append_page(self.logs_tab, Gtk.Label(label="Logs"))
        notebook.append_page(AboutTab(), Gtk.Label(label="About"))
        notebook.connect("switch-page", self._on_notebook_switch)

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

    def _on_notebook_switch(self, _notebook, page, _page_num):
        if page is self.logs_tab:
            self.logs_tab.refresh_logs()

def main() -> int:
    # Lets the window match StartupWMClass=pavilion in the .desktop file.
    GLib.set_prgname("pavilion")
    GLib.set_application_name("Pavilion")

    win = PavilionWindow()
    win.connect("destroy", Gtk.main_quit)
    win.show_all()
    Gtk.main()
    return 0

