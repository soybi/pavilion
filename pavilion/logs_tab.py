import threading
import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, GLib
import re
from pavilion.backend import get_logs, clear_logs, get_theme_info
from pavilion.theme_tab import resolve_theme_palette


class LogsTab(Gtk.Box):
    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.set_border_width(14)
        self._raw_text = ""

        top_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)

        self.sev_combo = Gtk.ComboBoxText()
        self.sev_combo.append("all", "All Activity")
        self.sev_combo.append("err", "Warnings & Errors")
        self.sev_combo.set_active(0)
        self.sev_combo.connect("changed", lambda *_: self.refresh_logs())
        top_row.pack_start(self.sev_combo, False, False, 0)

        self.search_entry = Gtk.SearchEntry()
        self.search_entry.set_placeholder_text("Filter Pavilion logs by keyword...")
        self.search_entry.connect("search-changed", lambda *_: self._apply_filter())
        top_row.pack_start(self.search_entry, True, True, 0)

        self.pack_start(top_row, False, False, 0)

        scrolled = Gtk.ScrolledWindow()
        scrolled.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        scrolled.set_shadow_type(Gtk.ShadowType.ETCHED_IN)

        self.text_view = Gtk.TextView()
        self.text_view.set_editable(False)
        self.text_view.set_cursor_visible(False)
        self.text_view.set_monospace(True)
        self.text_view.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        self.text_view.set_left_margin(8)
        self.text_view.set_right_margin(8)
        self.text_view.set_top_margin(8)
        self.text_view.set_bottom_margin(8)
        self._buf = self.text_view.get_buffer()
        self._tag_ts = self._buf.create_tag("ts", foreground="#888888")
        self._tag_info = self._buf.create_tag("info", weight=700)
        self._tag_warn = self._buf.create_tag("warn", weight=700)
        self._tag_err = self._buf.create_tag("err", weight=700)
        self.text_view.connect("style-updated", lambda *_: self._apply_filter())
        scrolled.add(self.text_view)
        self.pack_start(scrolled, True, True, 0)

        bot_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)

        self.status_lbl = Gtk.Label(xalign=0)
        bot_row.pack_start(self.status_lbl, True, True, 0)

        self.clear_btn = Gtk.Button(label="Clear")
        self.clear_btn.set_image(Gtk.Image.new_from_icon_name("edit-clear-symbolic", Gtk.IconSize.BUTTON))
        self.clear_btn.connect("clicked", self._on_clear)
        bot_row.pack_end(self.clear_btn, False, False, 0)

        self.copy_btn = Gtk.Button(label="Copy Logs")
        self.copy_btn.set_image(Gtk.Image.new_from_icon_name("edit-copy-symbolic", Gtk.IconSize.BUTTON))
        self.copy_btn.connect("clicked", self._on_copy)
        bot_row.pack_end(self.copy_btn, False, False, 0)

        self.pack_start(bot_row, False, False, 0)
        self.refresh_logs()

    def refresh_logs(self):
        err_only = (self.sev_combo.get_active_id() == "err")

        def worker():
            text = get_logs(errors_only=err_only)
            GLib.idle_add(self._on_loaded, text)

        threading.Thread(target=worker, daemon=True).start()

    def _on_loaded(self, text: str):
        self._raw_text = text
        self._apply_filter()

    def _apply_filter(self):
        kw = self.search_entry.get_text().strip().lower()
        lines = self._raw_text.splitlines()
        if kw:
            filtered = [ln for ln in lines if kw in ln.lower()]
            display = chr(10).join(filtered) if filtered else f"No lines matching {kw!r}."
            self.status_lbl.set_text(f"{len(filtered)} / {len(lines)} lines")
        else:
            display = self._raw_text
            self.status_lbl.set_text(f"{len(lines)} lines")
        is_dark = get_theme_info().get("is_dark", False)
        pal = resolve_theme_palette(self.text_view, is_dark)
        self._tag_info.set_property("foreground", pal["accent"])
        self._tag_warn.set_property("foreground", pal["amber"])
        self._tag_err.set_property("foreground", pal["red"])
        self._buf.set_text(display)
        for m in re.finditer(r"^\[\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\]", display, flags=re.M):
            self._buf.apply_tag(self._tag_ts, self._buf.get_iter_at_offset(m.start()), self._buf.get_iter_at_offset(m.end()))
        for tag, pat in ((self._tag_info, r"\[INFO\]"), (self._tag_warn, r"\[WARN(?:ING)?\]"), (self._tag_err, r"\[ERROR\]")):
            for m in re.finditer(pat, display):
                self._buf.apply_tag(tag, self._buf.get_iter_at_offset(m.start()), self._buf.get_iter_at_offset(m.end()))

    def _on_clear(self, _widget):
        clear_logs()
        self.refresh_logs()

    def _on_copy(self, _widget):
        buf = self.text_view.get_buffer()
        text = buf.get_text(buf.get_start_iter(), buf.get_end_iter(), True)
        cb = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)
        cb.set_text(text, -1)
        self.status_lbl.set_text("Copied logs to clipboard.")
