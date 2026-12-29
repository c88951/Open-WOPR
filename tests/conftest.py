"""Isolate graphics tests from the user's display and audio devices."""

import pygame as pg
import pytest


@pytest.fixture
def screen(monkeypatch):
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    monkeypatch.setenv("SDL_AUDIODRIVER", "dummy")
    pg.display.init()
    pg.font.init()
    try:
        assert pg.display.get_driver() == "dummy"
        yield
    finally:
        pg.quit()
