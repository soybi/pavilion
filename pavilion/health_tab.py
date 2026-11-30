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
