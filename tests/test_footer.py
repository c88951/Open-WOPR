"""Controls in the graphical window and optional terminal, using dummy displays."""

from itertools import combinations

import pygame as pg
import pytest
from textual.widgets import Input

from wopr.app import InstructionsScreen, WOPRApp
from wopr.config import WOPRConfig
from wopr.display import SIZE
from wopr.navigation import matches

from .test_game_help import labels, ready
from .test_menu import check_menu
from .test_window import enter, key, prompt, running


def center(window, action):
    """Find a real rendered button in the resized physical window."""
    window.render(0)
    frame = pg.Rect((0, 0), SIZE).fit(window.screen.get_rect())
    x, y = window.display.controls[action].center
    return frame.left + x * frame.width // SIZE[0], frame.top + y * frame.height // SIZE[1]


def click(window, action):
    position = center(window, action)
    window.event(pg.event.Event(pg.MOUSEMOTION, pos=position))
    assert window.display.hovered == action
    assert window.event(pg.event.Event(pg.MOUSEBUTTONDOWN, pos=position, button=1))
    return window.event(pg.event.Event(pg.MOUSEBUTTONUP, pos=position, button=1))


async def choose(window, action):
    before = window.pending
    assert click(window, action)
    return await prompt(window, before)


async def escape(window):
    before = window.pending
    assert window.event(key(pg.K_ESCAPE))
    return await prompt(window, before)


async def test_games_then_menu_from_remote_access(screen):
    async with running(skip_intro=True) as window:
        await enter(window, "joshua")
        assert "15. GLOBAL THERMONUCLEAR WAR" in await enter(window, "games")
        assert {"MENU", "ESC  BACK", "TAB  COMPLETE"} <= labels(window)
        text = await enter(window, "menu")
        assert "COMMAND NOT RECOGNIZED" not in text
        check_menu(window.session, text, [])
        check_menu(window.session, await choose(window, "menu"), [])


async def test_tab_preview_does_not_submit_or_guess(screen):
    async with running(start_game="CHESS") as window:
        await enter(window, "MENU")
        before = window.pending
        window.entry = "che"
        assert "TAB  CHECKERS / CHESS" in labels(window)
        assert window.event(key(pg.K_TAB, "\t")) and window.entry == "che"
        assert window.event(key(pg.K_s, "s"))
        assert "TAB  CHESS" in labels(window)
        assert window.event(key(pg.K_TAB, "\t")) and window.entry == "CHESS"
        window.entry = "me"
        assert click(window, "tab") and window.entry == "MENU"
        assert window.pending is before and not before.done()
        assert matches(window.session, "", "system") == ("SYSTEM STATUS",)
        assert not matches(window.session, "", "system sp")
        window.entry = "chess"
        assert "YOUR MOVE" in await enter(window, "")
        window.entry = "e2e"
        assert window.event(key(pg.K_TAB)) and window.entry == "e2e"
        assert not window.session.state.context.game_instance.position.move_stack
        check_menu(window.session, await escape(window), ["CHESS", "CHESS"], games=True)


async def test_escape_closes_one_layer_at_a_time(screen):
    async with running(start_game="13") as window:
        await enter(window, "C")
        await enter(window, "HELP")
        await escape(window)
        assert window.lines[-1].startswith("AMOUNT") and not window.session.active_help
        await escape(window)
        assert "ALLOCATE RESERVES" in window.lines[-1]
        assert window.session.state.context.game_instance._turn == 0
        check_menu(window.session, await escape(window), ["THEATERWIDE TACTICAL WARFARE"], games=True)
        await enter(window, "SYSTEM SPECS")
        await escape(window)
        assert not window.session.showing_specs
        assert "PREFER A GOOD GAME" in await enter(window, "15")
        check_menu(window.session, await escape(window), ["THEATERWIDE TACTICAL WARFARE"], games=True)
        check_menu(window.session, await escape(window), ["THEATERWIDE TACTICAL WARFARE"])


async def test_map_back_does_not_launch_or_forget_selection(screen):
    async with running(start_game="GTW") as window:
        await enter(window, "1")
        await enter(window, "LIST")
        assert window.expanded
        await escape(window)
        assert not window.expanded and window.plot
        await enter(window, "TARGET MINSK")
        await enter(window, "LAUNCH")
        assert "LAUNCH CANCELLED" in await escape(window)
        assert window.plot.selected[0].name == "MINSK"
        check_menu(window.session, await escape(window), ["GLOBAL THERMONUCLEAR WAR"], games=True)


async def test_gin_tab_and_back_preserve_cards(screen):
    async with running(start_game="GIN RUMMY") as window:
        window.entry = "draw d"
        assert window.event(key(pg.K_TAB)) and window.entry == "draw d"
        window.entry = "draw de"
        assert window.event(key(pg.K_TAB)) and window.entry == "DRAW DECK"
        await enter(window, "")
        game = window.session.state.context.game_instance
        cards = game._player_hand.copy()
        assert len(cards) == 11
        await enter(window, "KNOCK")
        assert "DISCARD NUMBER" in window.lines[-1]
        await choose(window, "back")
        assert "DISCARD n" in window.lines[-1] and game._player_hand == cards
        check_menu(window.session, await escape(window), ["GIN RUMMY"], games=True)


async def test_terminal_completion_and_escape():
    app = WOPRApp(config=WOPRConfig(), no_sound=True, fast_mode=True, start_game="HEARTS")
    async with app.run_test(size=(80, 24)) as pilot:
        await ready(app, pilot)
        field = app.query_one(Input)
        await pilot.press("p", "a", "tab")
        assert field.value == "PASS"
        field.value = "HELP"
        await pilot.press("enter")
        await pilot.pause()
        assert isinstance(app.screen, InstructionsScreen)
        await pilot.press("escape")
        await ready(app, pilot)
        assert "PASS THREE" in app._output_buffer[-1]
        await pilot.press("escape")
        await ready(app, pilot)
        check_menu(app.session, "".join(app._output_buffer), ["HEARTS"], games=True)
        await pilot.press("c", "h", "e", "tab")
        assert field.value == "che" and field.has_focus
        await pilot.press("s", "tab")
        assert field.value == "CHESS" and field.has_focus
        field.value = "me"
        await pilot.press("tab")
        assert field.value == "MENU"
        await pilot.press("enter")
        await ready(app, pilot)
        check_menu(app.session, "".join(app._output_buffer), ["HEARTS"])


@pytest.mark.parametrize("size", [(800, 500), (960, 540), (750, 650)])
async def test_click_menu_after_resize(screen, size):
    async with running(start_game="HEARTS") as window:
        window.window_size = size
        window.set_mode(False)
        window.present(0)
        controls = window.display.controls
        assert set(controls) == {"help", "menu", "demo", "up", "down", "live", "fullscreen", "exit", "back", "tab"}
        for lhs, rhs in combinations(controls.values(), 2):
            assert not lhs.colliderect(rhs)
        assert all(window.display.screen.get_rect().contains(rect) for rect in controls.values())
        assert window._control_at((0, 0)) is None
        before = window.pending
        pos = center(window, "menu")
        window.event(pg.event.Event(pg.MOUSEBUTTONDOWN, pos=pos, button=1))
        window.event(pg.event.Event(pg.MOUSEBUTTONUP, pos=(0, 0), button=1))
        assert not before.done()
        check_menu(window.session, await choose(window, "menu"), ["HEARTS"])
        assert "YOUR MOVE" in await enter(window, "7")
        check_menu(window.session, await choose(window, "menu"), ["HEARTS", "CHESS"])


async def test_help_return_and_menu_preserve_prompt(screen):
    async with running(start_game="HEARTS") as window:
        window.entry = "PASS 1,"
        original = list(window.lines)
        await choose(window, "help")
        assert window.session.active_help and "MENU" in labels(window)
        await choose(window, "return")
        assert list(window.lines) == original and window.entry == "PASS 1,"
        await choose(window, "help")
        check_menu(window.session, await choose(window, "menu"), ["HEARTS"])
        assert not window.entry
        await enter(window, "SYSTEM SPECS")
        assert window.session.showing_specs
        await choose(window, "return")
        assert not window.session.showing_specs


async def test_view_controls_mouse_and_keyboard(screen):
    async with running(start_game="HEARTS") as window:
        before = window.pending
        assert click(window, "up") and window.offset == 12
        assert click(window, "down") and not window.offset
        assert window.event(key(pg.K_PAGEUP)) and window.offset == 12
        assert click(window, "live") and not window.offset
        assert click(window, "up") and window.offset == 12
        assert window.event(key(pg.K_END)) and window.offset == 0
        assert click(window, "fullscreen") and window.fullscreen
        assert "F11  WINDOWED" in labels(window)
        assert click(window, "fullscreen") and not window.fullscreen
        assert window.event(key(pg.K_F11)) and window.fullscreen
        assert window.event(key(pg.K_RETURN, mod=pg.KMOD_ALT)) and not window.fullscreen
        assert window.pending is before and not before.done()
        assert not click(window, "exit")


async def test_terminal_footer_clicks():
    app = WOPRApp(config=WOPRConfig(), no_sound=True, fast_mode=True, start_game="HEARTS")
    async with app.run_test(size=(80, 24)) as pilot:
        await ready(app, pilot)
        field = app.query_one(Input)
        field.value = "PASS 1,"
        await pilot.click("#game-hint", offset=(4, 0))
        await pilot.pause()
        assert isinstance(app.screen, InstructionsScreen)
        await pilot.click("#return-hint", offset=(4, 0))
        await ready(app, pilot)
        assert field.value == "PASS 1,"
        output = app.query_one("#main-content")
        await pilot.press("end")
        await pilot.pause()
        bottom = output.scroll_y
        assert bottom > 0
        footer = app.query_one("#game-hint").render_line(0).text
        await pilot.click("#game-hint", offset=(footer.index("PGUP") + 1, 0))
        await pilot.pause()
        assert output.scroll_y < bottom
        await pilot.click("#game-hint", offset=(footer.index("END") + 1, 0))
        await pilot.pause()
        assert output.scroll_y == bottom
        await pilot.click("#game-hint", offset=(footer.index("MENU") + 1, 0))
        await ready(app, pilot)
        check_menu(app.session, "".join(app._output_buffer), ["HEARTS"])
        assert not field.value and field.has_focus
