import logging
import sys

from core.paths import data_path


def setup_logger():
    logger = logging.getLogger("shutdown_app")
    logger.setLevel(logging.INFO)

    # Console handler
    ch = logging.StreamHandler(sys.stdout)
    ch.setLevel(logging.INFO)

    formatter = logging.Formatter("%(asctime)s - %(levelname)s - %(message)s")
    ch.setFormatter(formatter)

    logger.addHandler(ch)

    # File handler -- immer neben Projekt bzw. .exe, nie im Arbeitsverzeichnis
    fh = logging.FileHandler(data_path("app.log"), encoding="utf-8")
    fh.setLevel(logging.INFO)
    fh.setFormatter(formatter)
    logger.addHandler(fh)

    return logger


logger = setup_logger()
__all__ = ["logger"]
