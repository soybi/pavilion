import re
import threading
import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, GLib, Pango, Gdk
from pavilion.backend import get_health_data, log_event
from pavilion.theme_tab import resolve_theme_palette

_BAR_PROVIDER = None


def _style_bar(bar: Gtk.ProgressBar, frac: float) -> None:
    ctx = bar.get_style_context()
    for cls in ("bar-ok", "bar-warn", "bar-crit"):
        ctx.remove_class(cls)
    if frac >= 0.85:
        ctx.add_class("bar-crit")
    elif frac >= 0.70:
        ctx.add_class("bar-warn")
    else:
        ctx.add_class("bar-ok")


def _apply_css(pal: dict | None = None):
    global _BAR_PROVIDER
    if _BAR_PROVIDER is None:
        _BAR_PROVIDER = Gtk.CssProvider()
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(),
            _BAR_PROVIDER,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
        )
    ok_c = (pal or {}).get("green", "#2ec27e")
    warn_c = (pal or {}).get("amber", "#e5a50a")
    crit_c = (pal or {}).get("red", "#e01b24")
    css = f"""
progressbar trough, progressbar progress {{
    min-height: 10px;
    border-radius: 5px;
}}
progressbar.bar-ok progress {{
    background-color: {ok_c};
    background-image: none;
}}
progressbar.bar-warn progress {{
    background-color: {warn_c};
    background-image: none;
}}
progressbar.bar-crit progress {{
    background-color: {crit_c};
    background-image: none;
}}
""".encode("utf-8")
    _BAR_PROVIDER.load_from_data(css)


def _make_card(title: str) -> tuple[Gtk.Frame, Gtk.Box]:
    frame = Gtk.Frame()
    frame.set_shadow_type(Gtk.ShadowType.ETCHED_IN)
    outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
    outer.set_border_width(14)

    hdr = Gtk.Label(xalign=0)
    hdr.set_markup(f"<span size='large'><b>{GLib.markup_escape_text(title)}</b></span>")
    outer.pack_start(hdr, False, False, 0)

    sep = Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL)
    outer.pack_start(sep, False, False, 2)

    frame.add(outer)
    return frame, outer


def _make_labeled_bar() -> tuple[Gtk.Box, Gtk.Label, Gtk.Label, Gtk.ProgressBar]:
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
    top = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
    left_lbl = Gtk.Label(xalign=0)
    left_lbl.set_ellipsize(Pango.EllipsizeMode.END)
    right_lbl = Gtk.Label(xalign=1)
    top.pack_start(left_lbl, True, True, 0)
    top.pack_end(right_lbl, False, False, 0)

    bar = Gtk.ProgressBar()
    bar.set_show_text(False)

    box.pack_start(top, False, False, 0)
    box.pack_start(bar, False, False, 0)
    return box, left_lbl, right_lbl, bar


class HealthTab(Gtk.Box):
    def __init__(self, parent_window: Gtk.Window):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.parent_window = parent_window
        self.set_border_width(10)
        self._auto_timer_id = None
        self._is_refreshing = False
        self._last_report = ""
        _apply_css()

        toolbar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)

        self.refresh_btn = Gtk.Button(label="Refresh")
        self.refresh_btn.set_image(Gtk.Image.new_from_icon_name("view-refresh-symbolic", Gtk.IconSize.BUTTON))
        self.refresh_btn.connect("clicked", self._on_manual_refresh)
        toolbar.pack_start(self.refresh_btn, False, False, 0)

        auto_lbl = Gtk.Label(label="Auto (5s):")
        toolbar.pack_start(auto_lbl, False, False, 4)

        self.auto_switch = Gtk.Switch()
        self.auto_switch.set_valign(Gtk.Align.CENTER)
        self.auto_switch.connect("notify::active", self.on_auto_toggled)
        toolbar.pack_start(self.auto_switch, False, False, 0)

        self.show_ip_check = Gtk.CheckButton(label="Reveal IPs")
        self.show_ip_check.connect("toggled", self._on_reveal_ip_toggled)
        toolbar.pack_start(self.show_ip_check, False, False, 0)

        self.spinner = Gtk.Spinner()
        toolbar.pack_start(self.spinner, False, False, 4)

        self.export_btn = Gtk.Button(label="Export Report...")
        self.export_btn.set_image(Gtk.Image.new_from_icon_name("document-save-symbolic", Gtk.IconSize.BUTTON))
        self.export_btn.connect("clicked", self.on_export)
        toolbar.pack_end(self.export_btn, False, False, 0)

        self.pack_start(toolbar, False, False, 0)

        scrolled = Gtk.ScrolledWindow()
        scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)

        main_vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        main_vbox.set_border_width(4)

        top_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        top_row.set_homogeneous(True)

        sys_card, sys_box = _make_card("System & Services")
        sys_grid = Gtk.Grid(column_spacing=24, row_spacing=8)
        self.lbl_os = Gtk.Label(xalign=0)
        self.lbl_kernel = Gtk.Label(xalign=0)
        self.lbl_uptime = Gtk.Label(xalign=0)
        self.lbl_load = Gtk.Label(xalign=0)
        self.lbl_units = Gtk.Label(xalign=0)
        sys_rows = [
            ("OS:", self.lbl_os),
            ("Kernel:", self.lbl_kernel),
            ("Uptime:", self.lbl_uptime),
            ("Load Avg:", self.lbl_load),
            ("Systemd:", self.lbl_units),
        ]
        for idx, (k, val_w) in enumerate(sys_rows):
            kl = Gtk.Label(xalign=0)
            kl.set_markup(f"<b>{k}</b>")
            val_w.set_ellipsize(Pango.EllipsizeMode.END)
            sys_grid.attach(kl, 0, idx, 1, 1)
            sys_grid.attach(val_w, 1, idx, 1, 1)
        sys_box.pack_start(sys_grid, False, False, 0)
        top_row.pack_start(sys_card, True, True, 0)

        net_card, net_box = _make_card("Network & Thermals")
        net_grid = Gtk.Grid(column_spacing=24, row_spacing=8)
        self.lbl_inet = Gtk.Label(xalign=0)
        self.lbl_ip = Gtk.Label(xalign=0)
        self.lbl_temps = Gtk.Label(xalign=0)
        self.lbl_temps.set_line_wrap(True)
        net_rows = [
            ("Internet:", self.lbl_inet),
            ("Local IPs:", self.lbl_ip),
            ("Thermals:", self.lbl_temps),
        ]
        for idx, (k, val_w) in enumerate(net_rows):
            kl = Gtk.Label(xalign=0, yalign=0)
            kl.set_markup(f"<b>{k}</b>")
            net_grid.attach(kl, 0, idx, 1, 1)
            net_grid.attach(val_w, 1, idx, 1, 1)
        net_box.pack_start(net_grid, False, False, 0)
        top_row.pack_start(net_card, True, True, 0)

        main_vbox.pack_start(top_row, False, False, 0)

        mem_card, mem_box = _make_card("Memory & Swap")
        ram_row, self.ram_left, self.ram_right, self.ram_bar = _make_labeled_bar()
        self.ram_left.set_markup("<b>RAM</b>")
        swap_row, self.swap_left, self.swap_right, self.swap_bar = _make_labeled_bar()
        self.swap_left.set_markup("<b>Swap</b>")
        mem_box.pack_start(ram_row, False, False, 2)
        mem_box.pack_start(swap_row, False, False, 2)
        main_vbox.pack_start(mem_card, False, False, 0)

        disk_card, disk_box = _make_card("Storage & Drives")
        self.disk_list_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        disk_box.pack_start(self.disk_list_box, False, False, 0)
        self.lbl_smart = Gtk.Label(xalign=0)
        self.lbl_smart.set_line_wrap(True)
        disk_box.pack_start(self.lbl_smart, False, False, 4)
        main_vbox.pack_start(disk_card, False, False, 0)

        proc_card, proc_box = _make_card("Top Resource Processes")
        proc_cols = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=16)
        proc_cols.set_homogeneous(True)
        self.lbl_top_cpu = Gtk.Label(xalign=0)
        self.lbl_top_mem = Gtk.Label(xalign=0)
        proc_cols.pack_start(self.lbl_top_cpu, True, True, 0)
        proc_cols.pack_start(self.lbl_top_mem, True, True, 0)
        proc_box.pack_start(proc_cols, False, False, 0)
        main_vbox.pack_start(proc_card, False, False, 0)

        self.raw_expander = Gtk.Expander(label="Raw Diagnostics Output")
        self.raw_expander.set_expanded(False)
        self.raw_expander.connect("notify::expanded", self._on_raw_expander_toggled)

        raw_frame = Gtk.Frame()
        raw_frame.set_shadow_type(Gtk.ShadowType.IN)
        self.textview = Gtk.TextView()
        self.textview.set_editable(False)
        self.textview.set_cursor_visible(False)
        self.textview.set_left_margin(12)
        self.textview.set_right_margin(12)
        self.textview.set_top_margin(10)
        self.textview.set_bottom_margin(10)
        self.textview.override_font(Pango.FontDescription("Monospace 10"))
        self.textbuffer = self.textview.get_buffer()
        self._init_report_tags()
        self._last_data = None
        self.textview.connect("style-updated", self._on_theme_style_updated)
        raw_frame.add(self.textview)
        self.raw_expander.add(raw_frame)

        main_vbox.pack_start(self.raw_expander, False, False, 4)

        scrolled.add(main_vbox)
        self.pack_start(scrolled, True, True, 0)

        self.connect("destroy", self._on_destroy)
        self.refresh()

    def _on_destroy(self, _widget):
        if self._auto_timer_id is not None:
            GLib.source_remove(self._auto_timer_id)
            self._auto_timer_id = None

    def _on_manual_refresh(self, _widget):
        log_event("INFO", "Refreshed system health diagnostics")
        self.refresh()

    def _on_reveal_ip_toggled(self, widget: Gtk.CheckButton):
        state = "Enabled" if widget.get_active() else "Disabled"
        log_event("INFO", f"{state} Reveal IPs in System Health")
        self.refresh()

    def on_auto_toggled(self, switch: Gtk.Switch, _pspec):
        state = "Enabled" if switch.get_active() else "Disabled"
        log_event("INFO", f"{state} auto-refresh (5s) in System Health")
        if switch.get_active():
            if self._auto_timer_id is None:
                self._auto_timer_id = GLib.timeout_add_seconds(5, self._on_auto_tick)
        else:
            if self._auto_timer_id is not None:
                GLib.source_remove(self._auto_timer_id)
                self._auto_timer_id = None

    def _on_auto_tick(self) -> bool:
        if not self.auto_switch.get_active():
            self._auto_timer_id = None
            return False
        if self.get_mapped() and not self._is_refreshing:
            self.refresh()
        return True

    def refresh(self):
        if self._is_refreshing:
            return
        self._is_refreshing = True
        self.refresh_btn.set_sensitive(False)
        self.spinner.start()
        reveal_ip = self.show_ip_check.get_active()

        def worker():
            data = get_health_data(reveal_ip=reveal_ip)
            GLib.idle_add(self._on_done, data)

        threading.Thread(target=worker, daemon=True).start()

    def _on_theme_style_updated(self, *_args):
        if getattr(self, "_last_data", None):
            self._apply_health_data(
                self._last_data,
                render_report=self.raw_expander.get_expanded(),
            )

    def _on_raw_expander_toggled(self, expander, _pspec):
        if expander.get_expanded() and self._last_report:
            self._render_colored_report(self._last_report)

    def _on_done(self, data: dict):
        self._is_refreshing = False
        self._last_data = data
        self._last_report = data["raw_report"]
        self._apply_health_data(data, render_report=self.raw_expander.get_expanded())

    def _apply_health_data(self, data: dict, render_report: bool = False):

        pal = self._palette()
        _apply_css(pal)

        def _pct_color(pct: float) -> str:
            if pct >= 0.90:
                return pal["red"]
            if pct >= 0.75:
                return pal["amber"]
            return pal["green"]

        self.lbl_os.set_markup(f"<span foreground='{pal['blue']}'><b>{GLib.markup_escape_text(data['os'])}</b></span>")
        self.lbl_kernel.set_markup(f"<span foreground='{pal['blue']}'>{GLib.markup_escape_text(data['kernel'])}</span>")
        self.lbl_uptime.set_markup(f"<span foreground='{pal['cyan']}'>{GLib.markup_escape_text(data['uptime'])}</span>")
        self.lbl_load.set_markup(f"<span foreground='{pal['cyan']}'>{GLib.markup_escape_text(data['load_avg'])}</span>")

        failed = data["failed_units"]
        if failed:
            units_str = f"<span foreground='{pal['red']}'><b>● {len(failed)} failed</b> ({GLib.markup_escape_text(', '.join(failed))})</span>"
        else:
            units_str = f"<span foreground='{pal['green']}'><b>● 0 failed units</b></span>"
        self.lbl_units.set_markup(units_str)

        if data["ping"]:
            inet_markup = f"<span foreground='{pal['green']}'><b>● Online</b></span> (<span foreground='{pal['cyan']}'>{GLib.markup_escape_text(data['ping'])}</span>)"
        else:
            inet_markup = f"<span foreground='{pal['red']}'><b>● Offline / Unreachable</b></span>"
        self.lbl_inet.set_markup(inet_markup)

        ip_val = GLib.markup_escape_text(data['local_ips'])
        ip_color = pal["amber"] if data['local_ips'].startswith("Hidden") else pal["blue"]
        self.lbl_ip.set_markup(f"<span foreground='{ip_color}'>{ip_val}</span>")

        temps = data["temps"]
        if temps:
            temp_parts = []
            for lbl, val in temps:
                esc_lbl = GLib.markup_escape_text(lbl)
                if val >= 85.0:
                    temp_parts.append(f"{esc_lbl}: <span foreground='{pal['red']}'><b>{val:.1f}°C</b></span>")
                elif val >= 75.0:
                    temp_parts.append(f"{esc_lbl}: <span foreground='{pal['amber']}'><b>{val:.1f}°C</b></span>")
                else:
                    temp_parts.append(f"{esc_lbl}: <span foreground='{pal['green']}'><b>{val:.1f}°C</b></span>")
            self.lbl_temps.set_markup("  |  ".join(temp_parts))
        else:
            self.lbl_temps.set_markup(f"<span foreground='{pal['amber']}'>No thermal sensors detected</span>")

        mem = data["mem"]
        self.ram_bar.set_fraction(mem["mem_pct"])
        _style_bar(self.ram_bar, mem["mem_pct"])
        self.ram_right.set_markup(f"<span foreground='{_pct_color(mem['mem_pct'])}'><b>{GLib.markup_escape_text(mem['mem_text'])}</b></span>")
        self.swap_bar.set_fraction(mem["swap_pct"])
        _style_bar(self.swap_bar, mem["swap_pct"])
        self.swap_right.set_markup(f"<span foreground='{_pct_color(mem['swap_pct'])}'><b>{GLib.markup_escape_text(mem['swap_text'])}</b></span>")

        for child in self.disk_list_box.get_children():
            self.disk_list_box.remove(child)

        for m in data["mounts"]:
            row, left, right, bar = _make_labeled_bar()
            fs_disp = GLib.markup_escape_text(m['fs']).replace("[hidden-ip]", f"<span foreground='{pal['amber']}'><b>[hidden-ip]</b></span>")
            left.set_markup(f"<b>{GLib.markup_escape_text(m['mount'])}</b>  <span alpha='75%'>({fs_disp})</span>")
            right.set_markup(f"<span foreground='{_pct_color(m['pct'])}'><b>{GLib.markup_escape_text(m['used'])} / {GLib.markup_escape_text(m['size'])} ({GLib.markup_escape_text(m['pct_str'])})</b></span>")
            bar.set_fraction(m["pct"])
            _style_bar(bar, m["pct"])
            self.disk_list_box.pack_start(row, False, False, 0)
        self.disk_list_box.show_all()

        smart_items = []
        for s in data["smart"]:
            esc_s = GLib.markup_escape_text(s)
            esc_s = esc_s.replace("PASSED", f"<span foreground='{pal['green']}'><b>PASSED</b></span>")
            esc_s = esc_s.replace("Active", f"<span foreground='{pal['amber']}'><b>Active</b></span>")
            esc_s = esc_s.replace("FAILED", f"<span foreground='{pal['red']}'><b>FAILED</b></span>")
            smart_items.append(esc_s)
        self.lbl_smart.set_markup("<b>Drives:</b>  " + "   |   ".join(smart_items))

        procs = data["procs"]
        cpu_lines = ["<b>Top CPU</b>"] + [
            f"• {GLib.markup_escape_text(n)}: <span foreground='{pal['blue']}'><b>{GLib.markup_escape_text(c)}</b></span>"
            for n, c, _ in procs["cpu"]
        ]
        mem_lines = ["<b>Top RAM</b>"] + [
            f"• {GLib.markup_escape_text(n)}: <span foreground='{pal['cyan']}'><b>{GLib.markup_escape_text(r)}</b></span>"
            for n, r, _ in procs["mem"]
        ]
        self.lbl_top_cpu.set_markup(chr(10).join(cpu_lines))
        self.lbl_top_mem.set_markup(chr(10).join(mem_lines))

        if render_report and self.raw_expander.get_expanded():
            self._render_colored_report(self._last_report)
        self.spinner.stop()
        self.refresh_btn.set_sensitive(True)

    def _is_dark_theme(self) -> bool:
        settings = Gtk.Settings.get_default()
        if settings:
            theme_name = (settings.get_property("gtk-theme-name") or "").lower()
            if "dark" in theme_name or "noir" in theme_name or "night" in theme_name:
                return True
            if "light" in theme_name or theme_name in ("matcha-sea", "matcha-azul", "matcha-aliz", "adwaita", "elementary"):
                return False
        ctx = self.textview.get_style_context() if hasattr(self, "textview") else self.get_style_context()
        bg = ctx.get_background_color(Gtk.StateFlags.NORMAL)
        if bg.alpha > 0.1:
            lum = 0.299 * bg.red + 0.587 * bg.green + 0.114 * bg.blue
            return lum < 0.5
        return False

    def _palette(self) -> dict:
        target = self.textview if hasattr(self, "textview") else self
        return resolve_theme_palette(target, self._is_dark_theme())

    def _init_report_tags(self):
        self._tag_header = self.textbuffer.create_tag("header", weight=Pango.Weight.BOLD)
        self._tag_key = self.textbuffer.create_tag("key", weight=Pango.Weight.BOLD)
        self._tag_ok = self.textbuffer.create_tag("ok", weight=Pango.Weight.BOLD)
        self._tag_warn = self.textbuffer.create_tag("warn", weight=Pango.Weight.BOLD)
        self._tag_err = self.textbuffer.create_tag("err", weight=Pango.Weight.BOLD)
        self._tag_val = self.textbuffer.create_tag("val", weight=Pango.Weight.BOLD)
        self._tag_sysval = self.textbuffer.create_tag("sysval", weight=Pango.Weight.BOLD)

    def _sync_report_tag_colors(self):
        pal = self._palette()
        self._tag_header.set_property("foreground", pal["blue"])
        self._tag_key.set_property("foreground", pal["key"])
        self._tag_ok.set_property("foreground", pal["green"])
        self._tag_warn.set_property("foreground", pal["amber"])
        self._tag_err.set_property("foreground", pal["red"])
        self._tag_val.set_property("foreground", pal["cyan"])
        self._tag_sysval.set_property("foreground", pal["deep_blue"])

    def _render_colored_report(self, report: str):
        self._sync_report_tag_colors()
        buf = self.textbuffer
        buf.set_text(report)

        patterns = [
            ("header", r"^=== .+ ===$"),
            ("key", r"^[A-Za-z0-9 .()/]+?:(?=\s)"),
            ("ok", r"(?:Online|PASSED|0 failed)"),
            ("err", r"(?:Offline|Unreachable|FAILED|[1-9]\d* failed)"),
            ("warn", r"\[hidden-ip\]|Hidden \(enable Reveal IPs\)|(?<=:\s)Active\b|lm_sensors not available"),
            ("val", r"\(\d+(?:\.\d+)? ms\)|\(\d+(?:\.\d+)?% (?:CPU|RAM)\)"),
        ]

        for tag_name, pat in patterns:
            for m in re.finditer(pat, report, flags=re.MULTILINE):
                buf.apply_tag_by_name(tag_name, buf.get_iter_at_offset(m.start()), buf.get_iter_at_offset(m.end()))

        for m in re.finditer(r"^(?:OS|Kernel|Uptime|Load Average):\s+(.+)$", report, flags=re.MULTILINE):
            buf.apply_tag_by_name("sysval", buf.get_iter_at_offset(m.start(1)), buf.get_iter_at_offset(m.end(1)))

        for m in re.finditer(r"\+(\d+(?:\.\d+)?)°C", report):
            val = float(m.group(1))
            tag = "err" if val >= 85.0 else ("warn" if val >= 75.0 else "ok")
            buf.apply_tag_by_name(tag, buf.get_iter_at_offset(m.start()), buf.get_iter_at_offset(m.end()))

        for m in re.finditer(r"\((\d+)%\)", report):
            pct = int(m.group(1))
            tag = "err" if pct >= 90 else ("warn" if pct >= 75 else "ok")
            buf.apply_tag_by_name(tag, buf.get_iter_at_offset(m.start()), buf.get_iter_at_offset(m.end()))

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
            try:
                with open(filepath, "w", encoding="utf-8") as f:
                    f.write(self._last_report)
                log_event("INFO", f"Exported system health report to {filepath}")
            except OSError as exc:
                log_event("ERROR", f"Failed to export health report: {exc}")
        dialog.destroy()
