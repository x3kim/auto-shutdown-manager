import winsound

import customtkinter as ctk

from core.localization import LocalizationManager
from core.monitor import IdleMonitor
from ui import theme
from ui.components.progress_ring import ProgressRing

# Ab hier wird der Countdown rot und der Warnton wiederholt.
CRITICAL_SECONDS = 10
BEEP_AT = (30, 10, 5, 4, 3, 2, 1)


class WarningDialog(ctk.CTkToplevel):
    def __init__(
        self,
        parent,
        idle_monitor: IdleMonitor,
        loc: LocalizationManager,
        action_callback,
    ):
        super().__init__(parent)

        self.idle_monitor = idle_monitor
        self.loc = loc
        self.action_callback = action_callback
        self.parent = parent

        self.total_seconds = 60.0
        self.remaining_seconds = 60

        self._setup_window()
        self._build_widgets()

        self.play_sound()
        self.check_loop()

    def _setup_window(self):
        width, height = 420, 400
        self.title(self.loc.get("WARN_TITLE"))
        self.resizable(False, False)
        self.attributes("-topmost", True)
        self.overrideredirect(True)

        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f"{width}x{height}+{x}+{y}")

        self.configure(fg_color=theme.CARD_BG)
        self.grab_set()

    def _build_widgets(self):
        self.lbl_title = ctk.CTkLabel(
            self,
            text=self.loc.get("WARN_TITLE"),
            font=(theme.FONT_FAMILY, 20, "bold"),
            text_color=theme.DANGER,
            wraplength=380,
        )
        self.lbl_title.pack(pady=(24, 4))

        self.lbl_info = ctk.CTkLabel(
            self,
            text=self.loc.get("WARN_INFO"),
            font=theme.FONT_BODY,
            text_color=theme.TEXT_MUTED,
        )
        self.lbl_info.pack(pady=(0, 12))

        self.ring = ProgressRing(self, size=170, thickness=12)
        self.ring.pack()
        self.ring.set_text(str(self.remaining_seconds), "")
        self.ring.set_progress(1.0, theme.ACCENT)

        self.btn_cancel = ctk.CTkButton(
            self,
            text=self.loc.get("WARN_CANCEL"),
            font=theme.FONT_BUTTON,
            height=44,
            corner_radius=10,
            fg_color=theme.ACCENT,
            hover_color=theme.ACCENT_HOVER,
            command=self.close_dialog,
        )
        self.btn_cancel.pack(pady=(18, 22), padx=40, fill="x")

    def play_sound(self):
        try:
            winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
        except Exception:
            pass

    def check_loop(self):
        # 1. User wieder aktiv -> Abbruch
        if self.idle_monitor.get_idle_seconds() < 1.0:
            self.close_dialog()
            return

        # 2. Zeit abgelaufen -> Aktion ausführen
        if self.remaining_seconds <= 0:
            self.action_callback()
            self.destroy()
            return

        if self.remaining_seconds in BEEP_AT:
            self.play_sound()

        is_critical = self.remaining_seconds <= CRITICAL_SECONDS
        color = theme.DANGER if is_critical else theme.ACCENT

        self.ring.set_text(str(self.remaining_seconds), "")
        self.ring.set_progress(self.remaining_seconds / self.total_seconds, color)

        self.remaining_seconds -= 1
        self.after(1000, self.check_loop)

    def close_dialog(self):
        self.parent.warning_active = False
        self.destroy()
