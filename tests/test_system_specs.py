"""The cabinet is a hidden, read-only view at game selection."""

from unittest.mock import patch

import pygame as pg
from textual.widgets import Input, Static

from wopr import system_specs
from wopr.app import SystemSpecsScreen, WOPRApp
from wopr.config import ASSETS_DIR, WOPRConfig
from wopr.core import GameState

from .test_game_help import labels, ready
from .test_window import enter, running


async def test_cabinet_from_game_selection(screen):
    async with running(skip_intro=True) as window:
        await enter(window, "joshua")
        menu = await enter(window, "LIST")
        assert system_specs.TITLE not in menu
        assert system_specs.TITLE not in await enter(window, "HELP")
        before = list(window.lines)
        await enter(window, "  system   SpEcS ")
        assert window.session.showing_specs
        assert {system_specs.NAME, "JOSHUA", system_specs.RETURN} <= labels(window)
        source = pg.image.load(ASSETS_DIR / "wopr.png")
        assert pg.image.tobytes(window.display._cabinet, "RGBA") == pg.image.tobytes(source, "RGBA")
        assert window.session.state.context.games_played == []
        await enter(window, "")
        assert not window.session.showing_specs
        assert list(window.lines) == before
        assert window.session.state.state == GameState.GAME_LIST
        assert "YOUR MOVE" in await enter(window, "CHECKERS")


async def test_cabinet_falls_back_to_text_if_asset_is_unavailable(screen):
    async with running(start_game="CHESS") as window:
        await enter(window, "Q")
        with patch.object(pg.image, "load", side_effect=pg.error("image unavailable")):
            await enter(window, "SYSTEM SPECS")
            assert system_specs.RETURN in labels(window)
            assert pg.mask.from_surface(window.display._cabinet).count() > 0
        await enter(window, "")
        assert not window.session.showing_specs


async def test_terminal_specs_scroll_and_return():
    app = WOPRApp(config=WOPRConfig(), no_sound=True, fast_mode=True, start_game="CHECKERS")
    async with app.run_test(size=(48, 14)) as pilot:
        await ready(app, pilot)
        await pilot.press("q", "enter")
        await ready(app, pilot)
        before = app._output_buffer.copy()
        app.query_one(Input).value = "system specs"
        await pilot.press("enter")
        await pilot.pause()
        assert isinstance(app.screen, SystemSpecsScreen)
        assert app.screen.query_one("#return-hint").is_on_screen
        assert app.screen.query_one("#cabinet", Static).content == system_specs.CABINET
        await pilot.press("pagedown")
        await pilot.pause(.35)
        assert app.screen.query_one("#instructions").scroll_y > 0
        await pilot.press("enter")
        await ready(app, pilot)
        assert not app.session.showing_specs
        assert app._output_buffer == before
        assert app.session.state.context.games_played == ["CHECKERS"]
        await pilot.press("7", "enter")
        await ready(app, pilot)
        assert app.session.state.context.current_game == "CHESS"
