import json
from unittest.mock import patch

import pytest

from core.config import ConfigManager


@pytest.fixture
def config(tmp_path):
    """ConfigManager, der in ein temporäres settings.json schreibt."""
    manager = ConfigManager()
    manager.config_path = str(tmp_path / "settings.json")
    manager.settings = ConfigManager.DEFAULT_SETTINGS.copy()
    return manager


def test_new_automation_keys_have_safe_defaults():
    """Nichts davon darf ohne Zutun des Users an sein."""
    defaults = ConfigManager.DEFAULT_SETTINGS
    assert defaults["auto_start_monitoring"] is False
    assert defaults["run_on_windows_startup"] is False
    assert defaults["start_minimized"] is False


def test_get_falls_back_to_default_for_unknown_key(config):
    assert config.get("does_not_exist") is None


def test_get_returns_default_when_key_absent_from_settings(config):
    del config.settings["auto_start_monitoring"]
    assert config.get("auto_start_monitoring") is False


def test_set_persists_to_disk(config):
    config.set("auto_start_monitoring", True)

    with open(config.config_path, encoding="utf-8") as f:
        assert json.load(f)["auto_start_monitoring"] is True


def test_load_merges_partial_file_over_defaults(tmp_path):
    """Alte settings.json ohne die neuen Keys darf nicht crashen."""
    path = tmp_path / "settings.json"
    path.write_text(
        json.dumps({"language": "en", "target_minutes": 42}), encoding="utf-8"
    )

    manager = ConfigManager()
    manager.config_path = str(path)
    manager.settings = ConfigManager.DEFAULT_SETTINGS.copy()
    manager.load()

    assert manager.get("language") == "en"
    assert manager.get("target_minutes") == 42
    assert manager.get("start_minimized") is False


def test_load_logs_and_survives_corrupt_json(tmp_path):
    path = tmp_path / "settings.json"
    path.write_text("{ not valid json", encoding="utf-8")

    manager = ConfigManager()
    manager.config_path = str(path)
    manager.settings = ConfigManager.DEFAULT_SETTINGS.copy()

    with patch("core.logger.logger") as mock_logger:
        manager.load()
        mock_logger.error.assert_called()

    assert manager.get("language") == "de"
