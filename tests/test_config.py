"""Loading settings from the user's optional TOML file."""

import pytest

from wopr.config import WOPRConfig


def test_load_saved_settings(tmp_path):
    path = tmp_path / "config.toml"
    config = WOPRConfig()
    config.audio.voice_enabled = False
    config.display.typing_speed = 55
    config.save(path)
    assert WOPRConfig.load(path) == config


@pytest.mark.parametrize("content", ["[audio", "audio = 42", "[display]\nunknown = true"])
def test_invalid_settings_use_defaults(tmp_path, content):
    path = tmp_path / "config.toml"
    path.write_text(content, encoding="utf-8")
    assert WOPRConfig.load(path) == WOPRConfig()


def test_unreadable_settings_use_defaults(tmp_path):
    # A directory is present but cannot be read as a settings file.
    assert WOPRConfig.load(tmp_path) == WOPRConfig()
