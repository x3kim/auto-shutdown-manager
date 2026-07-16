"""Pfad-Auflösung für Entwicklung und für die gepackte .exe.

PyInstaller entpackt im Onefile-Modus alle mitgelieferten Dateien in ein
temporäres Verzeichnis (sys._MEIPASS) und löscht es beim Beenden wieder.
Neben der .exe liegt also nichts außer der .exe selbst. Daraus folgt die
Trennung:

- resource_path(): mitgeliefert und nur lesend (assets, locales).
  Muss aus _MEIPASS kommen -- neben der .exe gibt es diese Dateien nicht.
- data_path(): schreibbar und muss Neustarts überleben (settings.json,
  app.log). Gehört neben die .exe -- im Temp-Verzeichnis wäre es nach dem
  Beenden weg.
"""

import os
import sys


def _project_root():
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def resource_path(*parts):
    """Pfad zu einer mitgelieferten, nur lesbaren Datei."""
    if getattr(sys, "frozen", False):
        # _MEIPASS fehlt im Onedir-Modus, dann liegt alles neben der .exe
        base = getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
    else:
        base = _project_root()
    return os.path.join(base, *parts)


def data_path(*parts):
    """Pfad zu einer schreibbaren Datei, die dauerhaft bleiben muss."""
    if getattr(sys, "frozen", False):
        base = os.path.dirname(sys.executable)
    else:
        base = _project_root()
    return os.path.join(base, *parts)
