"""Live cabinet, simulated instruments and the two levels of navigation."""

import asyncio
import random
from itertools import combinations

import pygame as pg
from textual.widgets import Input, Static

from wopr.app import SystemStatusScreen, WOPRApp
from wopr.config import WOPRConfig
from wopr.core import GameState
from wopr.system_status import SystemStatus

from .test_footer import choose, escape
from .test_game_help import labels, ready
from .test_menu import check_menu
from .test_window import enter, key, running


async def test_window_status_and_games(screen):
    async with running(start_game="CHESS") as window:
        menu = await choose(window, "menu")
        check_menu(window.session, menu, ["CHESS"])
        assert {"GAMES", "SYSTEM STATUS", "HELP", "QUIT"} <= labels(window)
        window.entry = "sys"
        assert window.event(key(pg.K_TAB)) and window.entry == "SYSTEM STATUS"
        await enter(window, "")
        assert window.session.status and not window.session.showing_specs
        assert {"CPU UTILIZATION", "COOLANT RETURN", "DATA REGISTER"} <= labels(window)
        assert await escape(window) == menu and window.session.status is None
        check_menu(window.session, await choose(window, "games"), ["CHESS"], games=True)
        assert "YOUR MOVE" in await enter(window, "7")
        check_menu(window.session, await escape(window), ["CHESS", "CHESS"], games=True)
        check_menu(window.session, await escape(window), ["CHESS", "CHESS"])


async def test_terminal_status_and_games():
    app = WOPRApp(config=WOPRConfig(), no_sound=True, fast_mode=True, start_game="HEARTS")
    async with app.run_test(size=(80, 24)) as pilot:
        await ready(app, pilot)
        await pilot.press("m", "e", "tab", "enter")
        await ready(app, pilot)
        before = app._output_buffer.copy()
        check_menu(app.session, "".join(before), ["HEARTS"])
        await pilot.press("s", "y", "tab")
        assert app.query_one(Input).value == "SYSTEM STATUS"
        await pilot.press("enter")
        await pilot.pause()
        assert isinstance(app.screen, SystemStatusScreen)
        assert app.screen.query_one("#return-hint").is_on_screen
        assert "PUMP FLOW" in app.screen.query_one("#readings", Static).content
        await pilot.press("escape")
        await ready(app, pilot)
        assert app.session.status is None and app._output_buffer == before
        await pilot.press("g", "a", "tab", "enter")
        await ready(app, pilot)
        check_menu(app.session, "".join(app._output_buffer), ["HEARTS"], games=True)
        assert app.query_one("#main-content").max_scroll_y == 0
        await pilot.press("escape")
        await ready(app, pilot)
        assert app._output_buffer == before


async def test_cabinet_lamps_and_trace_move(screen):
    async with running(skip_intro=True) as window:
        welcome = await enter(window, "joshua")
        assert "SHALL WE PLAY" in welcome and "SYSTEM STATUS" in welcome and "15." not in welcome
        assert window.session.state.state == GameState.MAIN_MENU
        window.window_size = (750, 650)
        window.set_mode(False)
        window.present(0)
        for left, right in combinations(window.display.controls.values(), 2):
            assert not left.colliderect(right)
        state = random.getstate()
        await choose(window, "system_status")
        now = asyncio.get_running_loop().time()
        first = window.render(now).copy()
        status = window.session.status
        second = window.render(now + .7)
        # Compare the front panel and graph separately, excluding the clock.
        for area in ((220, 325, 195, 94), (658, 144, 560, 146)):
            assert pg.image.tobytes(first.subsurface(area), "RGB") != pg.image.tobytes(second.subsurface(area), "RGB")
        assert random.getstate() == state
        assert await choose(window, "return") == welcome
        assert window.session.status is None
        await enter(window, "status")
        assert window.session.status is not status
        assert await escape(window) == welcome
        assert window.session.state.context.games_played == []


async def test_terminal_clicks_and_narrow_display():
    app = WOPRApp(config=WOPRConfig(), no_sound=True, fast_mode=True, start_game="CHESS")
    async with app.run_test(size=(48, 14)) as pilot:
        await ready(app, pilot)
        app.action_menu()
        await ready(app, pilot)
        await pilot.click("#terminal-output", offset=(4, 3))
        await pilot.pause()
        assert isinstance(app.screen, SystemStatusScreen)
        status = app.session.status
        cabinet = app.screen.query_one("#cabinet", Static)
        before = cabinet.content
        readings = app.screen.query_one("#readings", Static)
        original = readings.content
        await pilot.press("pagedown")
        await pilot.pause(.82)
        assert app.screen.query_one("#instructions").scroll_y > 0
        assert app.screen.query_one("#return-hint").is_on_screen
        assert status.cycle > 0 and cabinet.content != before and readings.content != original
        await pilot.click("#return-hint", offset=(4, 0))
        await ready(app, pilot)
        cycle = status.cycle
        await pilot.click("#terminal-output", offset=(4, 2))
        await ready(app, pilot)
        check_menu(app.session, "".join(app._output_buffer), ["CHESS"], games=True)
        assert app.session.status is None and status.cycle == cycle


def test_instruments_are_bounded_and_private():
    state = random.getstate()
    status = SystemStatus(seed=3)
    status.tick(1)
    initial = status.terminal_readings()
    status.tick(1.15)
    assert status.cycle == 1 and status.terminal_readings() == initial
    status.tick(1.5)
    assert status.cycle == 2 and status.terminal_readings() != initial
    for t in range(2, 602):
        status.tick(t)
        assert len(status.history) == 61 and 0 <= status.history[-1] == status.cpu <= 100
        assert 0 <= status.memory <= 8192 and 0 <= status.channels <= 16
        assert 0 < status.supply < status.return_temp < 35
        assert status.flow > 0 and status.power > 0
    assert random.getstate() == state
    fixed = SystemStatus(animate=False)
    snapshot = fixed.terminal_readings(), fixed.terminal_cabinet()
    fixed.tick(0)
    fixed.tick(200)
    assert (fixed.terminal_readings(), fixed.terminal_cabinet()) == snapshot
