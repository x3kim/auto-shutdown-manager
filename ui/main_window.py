import os
import sys

import customtkinter as ctk

from core import autostart
from core.config import ConfigManager
from core.localization import LocalizationManager
from core.monitor import IdleMonitor
from core.paths import resource_path
from core.tray import SystemTrayIcon
from ui import theme
from ui.components.progress_ring import ProgressRing
from ui.warning_dialog import WarningDialog

# So lange vor dem Limit erscheint der Warndialog.
WARNING_LEAD_SECONDS = 60

# Unter diesem Idle-Wert gilt der Nutzer als gerade aktiv gewesen.
ACTIVE_THRESHOLD_SECONDS = 1.0


def evaluate_trigger(idle_sec: float, limit_sec: int, action_fired: bool):
    """Entscheidet, ob gewarnt wird und ob neu scharf geschaltet werden darf.

    Nach dem Auslösen wird erst wieder scharf geschaltet, wenn der Nutzer
    wirklich aktiv war. Ohne diese Sperre baut eine fehlgeschlagene Aktion
    -- etwa `shutdown /h` bei in Windows deaktiviertem Ruhezustand -- sofort
    den nächsten Dialog, weil die Idle-Zeit ja hoch bleibt. Das Ergebnis
    wären endlos neue Warnfenster im Minutentakt.

    Gibt (warnen, action_fired) zurück.
    """
    if idle_sec < ACTIVE_THRESHOLD_SECONDS:
        action_fired = False

    warn = idle_sec >= limit_sec - WARNING_LEAD_SECONDS and not action_fired
    return warn, action_fired


class MainWindow(ctk.CTk):
    def __init__(self):
        super().__init__()

        # Services
        self.config = ConfigManager()
        self.monitor = IdleMonitor()
        self.loc = LocalizationManager(self.config.get("language"))

        self.appearance_mode = self.config.get("appearance_mode")
        ctk.set_appearance_mode(self.appearance_mode)

        self.is_monitoring = False
        self.warning_active = False
        self.action_fired = False
        self.is_minimized = False
        self.target_minutes = int(self.config.get("target_minutes"))
        self.minimize_to_tray_active = bool(self.config.get("minimize_to_tray"))

        self.setup_window()
        self.setup_widgets()
        self.update_ui_texts()

        # --- TRAY ICON ---
        self.tray = SystemTrayIcon(self, "Auto Shutdown Manager", self.loc)
        self.tray.run()

        # --- EVENT HANDLING ---
        # "X" Button -> Beendet die App komplett (Standard)
        self.protocol("WM_DELETE_WINDOW", self.quit_app)

        # <Unmap> feuert, wenn das Fenster unsichtbar wird (Minimieren oder
        # Desktop-Wechsel), <Map> wenn es wieder sichtbar wird.
        self.bind("<Unmap>", self.on_window_minimize)
        self.bind("<Map>", self.on_window_restore)

        self.apply_startup_behaviour()
        self.main_loop()

    def setup_window(self):
        self.title("Auto Shutdown Manager v2")
        self.geometry("560x820")
        self.minsize(520, 760)
        ctk.set_default_color_theme("blue")

        icon_path = resource_path("assets", "icon.ico")
        if os.path.exists(icon_path):
            self.iconbitmap(icon_path)

    # ------------------------------------------------------------------
    # Aufbau
    # ------------------------------------------------------------------

    def setup_widgets(self):
        self.grid_columnconfigure(0, weight=1)

        self._build_header()
        self._build_ring()
        self._build_action_card()
        self._build_time_card()
        self._build_automation_card()
        self._build_footer()

    def _card(self, title_key):
        """Erzeugt eine Karte mit Überschrift. Gibt (frame, label) zurück."""
        card = ctk.CTkFrame(
            self,
            corner_radius=theme.CORNER_RADIUS,
            fg_color=theme.CARD_BG,
            border_width=1,
            border_color=theme.CARD_BORDER,
        )
        card.pack(pady=6, padx=20, fill="x")

        label = ctk.CTkLabel(
            card,
            text=title_key,
            font=theme.FONT_CARD_LABEL,
            text_color=theme.TEXT_MUTED,
            anchor="w",
        )
        label.pack(pady=(12, 6), padx=16, fill="x")
        return card, label

    def _build_header(self):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(pady=(16, 0), padx=20, fill="x")

        self.lbl_head = ctk.CTkLabel(
            header, text="TITLE", font=theme.FONT_TITLE, anchor="w"
        )
        self.lbl_head.pack(side="left")

        controls = ctk.CTkFrame(header, fg_color="transparent")
        controls.pack(side="right")

        self.combo_lang = ctk.CTkOptionMenu(
            controls,
            values=["Deutsch", "English"],
            command=self.change_language,
            width=104,
            font=theme.FONT_BODY,
            fg_color=theme.ACCENT,
            button_color=theme.ACCENT_HOVER,
            button_hover_color=theme.ACCENT_HOVER,
        )
        self.combo_lang.set(
            "Deutsch" if self.config.get("language") == "de" else "English"
        )
        self.combo_lang.pack(side="right")

        self.switch_dark = ctk.CTkSwitch(
            controls,
            text="Dark",
            command=self.toggle_appearance,
            font=theme.FONT_BODY,
            progress_color=theme.ACCENT,
        )
        if self.appearance_mode == "Dark":
            self.switch_dark.select()
        else:
            self.switch_dark.deselect()
        self.switch_dark.pack(side="right", padx=(0, 14))

        self.lbl_sub = ctk.CTkLabel(
            self,
            text="SUBTITLE",
            font=theme.FONT_SUB,
            text_color=theme.TEXT_MUTED,
            anchor="w",
        )
        self.lbl_sub.pack(pady=(2, 0), padx=22, fill="x")

    def _build_ring(self):
        wrapper = ctk.CTkFrame(self, fg_color="transparent")
        wrapper.pack(pady=(14, 4))

        self.ring = ProgressRing(wrapper)
        self.ring.pack()

        self.lbl_status = ctk.CTkLabel(
            self, text="Status", font=theme.FONT_BODY, text_color=theme.TEXT_MUTED
        )
        self.lbl_status.pack(pady=(2, 8))

    def _build_action_card(self):
        card, self.lbl_action = self._card("Action")

        self.action_keys = ["shutdown", "restart", "sleep", "hibernate"]
        self.action_map = {
            "shutdown": "ACTION_SHUTDOWN",
            "restart": "ACTION_RESTART",
            "sleep": "ACTION_SLEEP",
            "hibernate": "ACTION_HIBERNATE",
        }

        self.seg_action = ctk.CTkSegmentedButton(
            card,
            values=["..."],
            command=self.change_action,
            font=(theme.FONT_FAMILY, 11),
            selected_color=theme.ACCENT,
            selected_hover_color=theme.ACCENT_HOVER,
        )
        self.seg_action.pack(pady=(0, 14), padx=16, fill="x")

    def _build_time_card(self):
        card, self.lbl_time = self._card("Limit")

        presets = ctk.CTkFrame(card, fg_color="transparent")
        presets.pack(pady=(0, 10), padx=16, fill="x")
        for i, (label, minutes) in enumerate(
            [("30 min", 30), ("1 h", 60), ("2 h", 120), ("4 h", 240)]
        ):
            presets.grid_columnconfigure(i, weight=1)
            ctk.CTkButton(
                presets,
                text=label,
                height=30,
                corner_radius=8,
                fg_color="transparent",
                border_width=1,
                border_color=theme.TEXT_MUTED,
                text_color=theme.TEXT_STRONG,
                hover_color=theme.ACCENT,
                font=theme.FONT_BODY,
                command=lambda m=minutes: self.set_time(m),
            ).grid(row=0, column=i, padx=4, sticky="ew")

        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=16, pady=(0, 14))

        self.slider = ctk.CTkSlider(
            row,
            from_=1,
            to=480,
            number_of_steps=479,
            command=self.on_slider,
            progress_color=theme.ACCENT,
            button_color=theme.ACCENT,
            button_hover_color=theme.ACCENT_HOVER,
        )
        self.slider.set(self.target_minutes)
        self.slider.pack(side="left", fill="x", expand=True, padx=(0, 10))

        self.entry_time = ctk.CTkEntry(
            row, width=62, justify="center", font=theme.FONT_BODY
        )
        self.entry_time.insert(0, str(self.target_minutes))
        self.entry_time.pack(side="right")
        self.entry_time.bind("<Return>", self.on_entry_enter)
        self.entry_time.bind("<FocusOut>", self.on_entry_enter)

    def _build_automation_card(self):
        card, self.lbl_automation = self._card("Automation")

        grid = ctk.CTkFrame(card, fg_color="transparent")
        grid.pack(fill="x", padx=16, pady=(0, 14))
        grid.grid_columnconfigure(0, weight=1)
        grid.grid_columnconfigure(1, weight=1)

        def make_check(row, col, command):
            box = ctk.CTkCheckBox(
                grid,
                text="",
                command=command,
                font=theme.FONT_BODY,
                fg_color=theme.ACCENT,
                hover_color=theme.ACCENT_HOVER,
                checkbox_width=20,
                checkbox_height=20,
            )
            box.grid(row=row, column=col, sticky="w", pady=5, padx=(0, 8))
            return box

        self.chk_auto_monitor = make_check(0, 0, self.toggle_auto_start_monitoring)
        self.chk_startup = make_check(0, 1, self.toggle_run_on_startup)
        self.chk_start_min = make_check(1, 0, self.toggle_start_minimized)
        self.chk_tray = make_check(1, 1, self.toggle_tray_setting)

        self._set_check(self.chk_auto_monitor, self.config.get("auto_start_monitoring"))
        self._set_check(self.chk_start_min, self.config.get("start_minimized"))
        self._set_check(self.chk_tray, self.minimize_to_tray_active)

        # Die Registry ist die Wahrheit, nicht die settings.json: der User kann
        # den Eintrag jederzeit über msconfig/Task-Manager entfernt haben.
        self.sync_startup_state()

    def _build_footer(self):
        self.btn_toggle = ctk.CTkButton(
            self,
            text="START",
            command=self.toggle_monitoring,
            height=48,
            corner_radius=10,
            font=theme.FONT_BUTTON,
            fg_color=theme.ACCENT,
            hover_color=theme.ACCENT_HOVER,
        )
        self.btn_toggle.pack(pady=(10, 20), padx=20, fill="x")

    @staticmethod
    def _set_check(box, value):
        if value:
            box.select()
        else:
            box.deselect()

    # ------------------------------------------------------------------
    # Start-Verhalten
    # ------------------------------------------------------------------

    def sync_startup_state(self):
        """Gleicht Checkbox und settings.json mit dem echten Registry-Zustand ab."""
        registered = autostart.is_enabled()
        self._set_check(self.chk_startup, registered)
        if bool(self.config.get("run_on_windows_startup")) != registered:
            self.config.set("run_on_windows_startup", registered)

        # Falls die .exe verschoben wurde, zeigt der alte Eintrag ins Leere.
        if registered:
            expected = autostart.get_startup_command()
            if autostart.get_registered_command() != expected:
                autostart.enable()

    def apply_startup_behaviour(self):
        """Wendet 'Überwachung automatisch starten' und 'Minimiert starten' an."""
        if self.config.get("auto_start_monitoring"):
            self.set_monitoring(True)

        if self.config.get("start_minimized"):
            if self.minimize_to_tray_active:
                self.withdraw()
            else:
                self.iconify()
            self.is_minimized = True

    # ------------------------------------------------------------------
    # Fenster-Logik
    # ------------------------------------------------------------------

    def toggle_tray_setting(self):
        self.minimize_to_tray_active = bool(self.chk_tray.get())
        self.config.set("minimize_to_tray", self.minimize_to_tray_active)

    def toggle_auto_start_monitoring(self):
        self.config.set("auto_start_monitoring", bool(self.chk_auto_monitor.get()))

    def toggle_start_minimized(self):
        self.config.set("start_minimized", bool(self.chk_start_min.get()))

    def toggle_run_on_startup(self):
        wanted = bool(self.chk_startup.get())
        if autostart.sync(wanted):
            self.config.set("run_on_windows_startup", wanted)
        else:
            # Registry-Zugriff fehlgeschlagen -> Checkbox zurücksetzen, damit
            # die UI keinen Zustand behauptet, den es nicht gibt.
            self._set_check(self.chk_startup, not wanted)
            self.show_startup_error()

    def show_startup_error(self):
        from tkinter import messagebox

        messagebox.showerror(
            self.loc.get("ERR_STARTUP_TITLE"), self.loc.get("ERR_STARTUP_MSG")
        )

    def on_window_minimize(self, event):
        """Feuert bei Fensterstatus-Änderungen (z.B. Minimieren)."""
        if event.widget == self and self.state() == "iconic":
            self.is_minimized = True
            if self.minimize_to_tray_active:
                self.withdraw()  # Aus Taskleiste entfernen
                if self.is_monitoring:
                    self.tray.show_notification(
                        self.loc.get("TRAY_BG_TITLE"), self.loc.get("TRAY_BG_MSG")
                    )

    def on_window_restore(self, event):
        if event.widget == self and self.state() == "normal":
            self.is_minimized = False

    def show_window(self):
        """Aufruf durch Tray-Icon 'Öffnen'."""
        self.deiconify()
        self.state("normal")
        self.lift()
        self.attributes("-topmost", True)
        self.attributes("-topmost", False)

    def quit_app(self):
        """X-Button oder Tray-Beenden."""
        self.monitor.set_keep_awake(False)
        # Tray-Icon stoppen, sonst läuft der Prozess weiter
        if hasattr(self, "tray") and self.tray.icon:
            self.tray.icon.stop()
        self.destroy()
        sys.exit(0)

    # ------------------------------------------------------------------
    # UI-Logik
    # ------------------------------------------------------------------

    def toggle_appearance(self):
        new_mode = "Dark" if self.switch_dark.get() == 1 else "Light"
        self.appearance_mode = new_mode
        ctk.set_appearance_mode(new_mode)
        self.config.set("appearance_mode", new_mode)

    def change_language(self, choice):
        lang_code = "de" if choice == "Deutsch" else "en"
        self.loc.set_language(lang_code)
        self.config.set("language", lang_code)
        self.update_ui_texts()

    def change_action(self, choice):
        for key, trans_key in self.action_map.items():
            if self.loc.get(trans_key) == choice:
                self.config.set("action", key)
                break

    def update_ui_texts(self):
        self.lbl_head.configure(text=self.loc.get("HEADER_TITLE"))
        self.lbl_sub.configure(text=self.loc.get("HEADER_SUB"))
        self.lbl_action.configure(text=self.loc.get("LBL_ACTION"))
        self.lbl_time.configure(text=self.loc.get("LBL_LIMIT"))
        self.lbl_automation.configure(text=self.loc.get("LBL_AUTOMATION"))
        self.switch_dark.configure(text=self.loc.get("LBL_DARKMODE"))

        self.chk_auto_monitor.configure(text=self.loc.get("LBL_AUTO_START_MONITORING"))
        self.chk_startup.configure(text=self.loc.get("LBL_RUN_ON_STARTUP"))
        self.chk_start_min.configure(text=self.loc.get("LBL_START_MINIMIZED"))
        self.chk_tray.configure(text=self.loc.get("LBL_MINIMIZE_TRAY"))

        self.seg_action.configure(
            values=[self.loc.get(self.action_map[k]) for k in self.action_keys]
        )
        current_key = self.config.get("action")
        self.seg_action.set(
            self.loc.get(self.action_map.get(current_key, "ACTION_SHUTDOWN"))
        )

        if hasattr(self, "tray"):
            self.tray.refresh_menu()

        if self.is_monitoring:
            self.lbl_status.configure(
                text=self.loc.get("STATUS_ACTIVE"), text_color=theme.SUCCESS
            )
            self.btn_toggle.configure(text=self.loc.get("BTN_STOP"))
        else:
            self.lbl_status.configure(
                text=self.loc.get("STATUS_INACTIVE"), text_color=theme.TEXT_MUTED
            )
            self.btn_toggle.configure(text=self.loc.get("BTN_START"))
            self.ring.set_text("--:--", self.loc.get("RING_WAITING"))
            self.ring.reset()

    def set_time(self, minutes):
        if self.is_monitoring:
            return
        self.target_minutes = int(minutes)
        self.slider.set(self.target_minutes)
        self.entry_time.delete(0, "end")
        self.entry_time.insert(0, str(self.target_minutes))
        self.config.set("target_minutes", self.target_minutes)

    def on_slider(self, value):
        val = int(value)
        self.target_minutes = val
        if self.focus_get() != self.entry_time:
            self.entry_time.delete(0, "end")
            self.entry_time.insert(0, str(val))
        self.config.set("target_minutes", self.target_minutes)

    def on_entry_enter(self, event=None):
        try:
            val = int(self.entry_time.get())
            val = max(1, min(480, val))
            self.set_time(val)
            self.focus_set()
        except ValueError:
            self.set_time(self.target_minutes)

    def toggle_monitoring(self):
        self.set_monitoring(not self.is_monitoring)

    def set_monitoring(self, enabled: bool):
        self.is_monitoring = enabled
        self.monitor.set_keep_awake(enabled)

        state = "disabled" if enabled else "normal"
        self.slider.configure(state=state)
        self.entry_time.configure(state=state)
        self.seg_action.configure(state=state)

        if enabled:
            self.btn_toggle.configure(
                fg_color=theme.DANGER, hover_color=theme.DANGER_HOVER
            )
        else:
            self.btn_toggle.configure(
                fg_color=theme.ACCENT, hover_color=theme.ACCENT_HOVER
            )
        self.update_ui_texts()

    # ------------------------------------------------------------------
    # Haupt-Loop
    # ------------------------------------------------------------------

    def main_loop(self):
        if self.is_monitoring and not self.warning_active:
            idle_sec = self.monitor.get_idle_seconds()
            limit_sec = self.target_minutes * 60

            curr_m, curr_s = divmod(int(idle_sec), 60)
            lim_m = limit_sec // 60

            self.ring.set_text(
                f"{curr_m:02d}:{curr_s:02d}",
                f"{self.loc.get('RING_IDLE_SUB')} / {lim_m:02d}:00",
            )

            if limit_sec > 0:
                progress = min(idle_sec / limit_sec, 1.0)
                color = theme.DANGER if progress > 0.9 else theme.ACCENT
                self.ring.set_progress(progress, color)

            warn, self.action_fired = evaluate_trigger(
                idle_sec, limit_sec, self.action_fired
            )

            if warn:
                self.warning_active = True
                self.deiconify()
                self.state("normal")  # Falls minimiert, hochholen
                self.lift()
                WarningDialog(self, self.monitor, self.loc, self.on_warning_action)

        self.after(1000, self.main_loop)

    def on_warning_action(self):
        action = self.config.get("action")
        self.monitor.execute_action(action)
        self.warning_active = False
        # Gesperrt bis der Nutzer wieder aktiv war, siehe evaluate_trigger()
        self.action_fired = True
