"""Zentrale Farb- und Schrift-Definitionen.

Farben sind (Light, Dark) Tupel -- CustomTkinter wählt anhand des Appearance
Mode selbst aus, es muss also beim Umschalten nichts von Hand nachgezogen
werden. Wer einen dieser Werte auf einen Canvas malt (siehe ProgressRing),
muss das Tupel vorher selbst auflösen.

Die Werte sind gegen CustomTkinters Fensterhintergrund geprüft
(CTk fg_color: gray92 hell / gray14 dunkel). Richtwerte: Text >= 4.5:1,
große/fette Schrift und UI-Elemente >= 3:1, reine Flächentrennung ~1.2:1.
"""

# --- Akzent (Primäraktion, Fortschritt) ---
# Hell braucht einen dunkleren Blauton, sonst kippt der Kontrast auf ~3:1.
ACCENT = ("#2563EB", "#3B82F6")
ACCENT_HOVER = ("#1D4ED8", "#2563EB")

# --- Statusfarben ---
SUCCESS = ("#136B34", "#22C55E")
WARNING = ("#B45309", "#F59E0B")
DANGER = ("#DC2626", "#EF4444")
DANGER_HOVER = ("#B91C1C", "#DC2626")

# --- Flächen ---
# Karte muss sich vom Fenster absetzen: hell = weiß auf grau,
# dunkel = eine Stufe heller als der Fensterhintergrund.
CARD_BG = ("#FFFFFF", "#2E343B")
CARD_BORDER = ("#DDE1E7", "#3D454F")

# --- Ring ---
# Die Bahn liegt auf dem Fensterhintergrund, nicht auf einer Karte.
RING_TRACK = ("#D4D9E0", "#3A424B")

# --- Text ---
TEXT_MUTED = ("#5A6472", "#9CA3AF")
TEXT_STRONG = ("#111827", "#F9FAFB")

# --- Schriften ---
FONT_FAMILY = "Segoe UI"
FONT_MONO = "Consolas"

FONT_TITLE = (FONT_FAMILY, 22, "bold")
FONT_SUB = (FONT_FAMILY, 12)
FONT_CARD_LABEL = (FONT_FAMILY, 12, "bold")
FONT_BODY = (FONT_FAMILY, 13)
FONT_BUTTON = (FONT_FAMILY, 15, "bold")
FONT_RING_TIME = (FONT_MONO, 30, "bold")
FONT_RING_SUB = (FONT_FAMILY, 12)

# --- Radien / Maße ---
CORNER_RADIUS = 12
RING_SIZE = 210
RING_THICKNESS = 14
