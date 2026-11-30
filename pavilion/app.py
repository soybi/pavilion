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
