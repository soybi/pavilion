import sys
from pathlib import Path
import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, GLib, GdkPixbuf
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
