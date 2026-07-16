"""Kreisförmiger Fortschrittsring auf Basis von CTkCanvas.

CustomTkinter bringt keinen runden Fortschrittsbalken mit, daher wird hier
direkt auf einen Canvas gezeichnet. Zwei Eigenheiten dabei:

1. Ein Canvas versteht keine (Light, Dark) Farbtupel wie der Rest von CTk.
   Farben werden deshalb als Spezifikation gespeichert und erst beim Zeichnen
   aufgelöst -- sonst bliebe nach einem Moduswechsel die alte Farbe stehen.
2. Ein Canvas kann nicht transparent sein und braucht die echte
   Hintergrundfarbe des Elternteils, sonst steht ein Rechteck um den Ring.

Die Canvas-Elemente werden einmal angelegt und danach nur per itemconfig
aktualisiert -- ein Neuaufbau pro Sekunde würde sichtbar flackern.
"""

from __future__ import annotations

import customtkinter as ctk

from ui import theme


class ProgressRing(ctk.CTkFrame):
    def __init__(
        self,
        master,
        size: int = theme.RING_SIZE,
        thickness: int = theme.RING_THICKNESS,
        **kwargs,
    ):
        super().__init__(master, fg_color="transparent", **kwargs)

        self.size = size
        self.thickness = thickness
        self._progress = 0.0
        self._arc_color_spec = theme.ACCENT

        self.canvas = ctk.CTkCanvas(
            self,
            width=size,
            height=size,
            highlightthickness=0,
            borderwidth=0,
        )
        self.canvas.pack()

        # Tk zeichnet Bögen in die Bounding-Box, die Linienstärke ragt dabei je
        # zur Hälfte nach innen und außen -> entsprechend einrücken.
        pad = thickness / 2 + 1
        box = (pad, pad, size - pad, size - pad)

        self._track_id = self.canvas.create_oval(*box, width=thickness, outline="")

        # start=90 -> oben; extent negativ -> im Uhrzeigersinn
        self._arc_id = self.canvas.create_arc(
            *box,
            start=90,
            extent=0,
            style="arc",
            width=thickness,
            outline="",
        )

        center = size / 2
        self._time_id = self.canvas.create_text(
            center, center - 10, text="--:--", font=theme.FONT_RING_TIME
        )
        self._sub_id = self.canvas.create_text(
            center, center + 22, text="", font=theme.FONT_RING_SUB
        )

        self._apply_colors()

    # --- Öffentliche API ---

    def set_progress(self, value: float, color=None):
        """value: 0.0 bis 1.0. color darf ein (Light, Dark) Tupel sein."""
        self._progress = max(0.0, min(1.0, value))
        if color is not None:
            self._arc_color_spec = color
        self._redraw_arc()

    def set_text(self, time_text: str, sub_text: str = ""):
        self.canvas.itemconfig(self._time_id, text=time_text)
        self.canvas.itemconfig(self._sub_id, text=sub_text)

    def reset(self):
        self.set_progress(0.0, theme.ACCENT)

    # --- Zeichnen ---

    def _redraw_arc(self):
        # Tk zeichnet bei extent=0 nichts und bei exakt -360 ebenfalls nichts.
        self.canvas.itemconfig(
            self._arc_id,
            extent=-359.99 * self._progress,
            outline=self._apply_appearance_mode(self._arc_color_spec),
        )

    def _resolve_parent_bg(self):
        """Sucht die erste echte Hintergrundfarbe oberhalb im Widget-Baum.

        Immer erst fg_color abfragen: ein Fenster darf eine eigene Farbe
        gesetzt haben (der Warndialog tut das), die dann gilt und nicht der
        Theme-Standard.
        """
        widget = self.master
        while widget is not None:
            try:
                color = widget.cget("fg_color")
            except (AttributeError, ValueError, TypeError):
                color = None
            if color is not None and color != "transparent":
                return color
            widget = getattr(widget, "master", None)
        return ctk.ThemeManager.theme["CTk"]["fg_color"]

    def _apply_colors(self):
        """Setzt alle Farben passend zum aktuellen Appearance Mode."""
        self.canvas.configure(bg=self._apply_appearance_mode(self._resolve_parent_bg()))
        self.canvas.itemconfig(
            self._track_id, outline=self._apply_appearance_mode(theme.RING_TRACK)
        )
        self.canvas.itemconfig(
            self._time_id, fill=self._apply_appearance_mode(theme.TEXT_STRONG)
        )
        self.canvas.itemconfig(
            self._sub_id, fill=self._apply_appearance_mode(theme.TEXT_MUTED)
        )
        self._redraw_arc()

    def _set_appearance_mode(self, mode_string):
        """Hook von CustomTkinter beim Light/Dark-Wechsel."""
        super()._set_appearance_mode(mode_string)
        self._apply_colors()
