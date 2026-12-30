"""Main menu navigation in the real window loop and the headless terminal."""

import pytest
from textual.widgets import Input

from wopr.app import WOPRApp
from wopr.config import WOPRConfig
from wopr.core import GameState
from wopr.games import GAME_LIST, GameResult
from wopr.games.cards import Bridge, Hearts

from .test_game_help import labels, ready, selection
from .test_window import enter, running

GAMES = [*GAME_LIST, "TIC-TAC-TOE"]


def check_menu(session, text, history, *, games=False):
    assert session.state.state == (GameState.GAME_LIST if games else GameState.MAIN_MENU)
    assert session.state.context.current_game is None
    assert session.state.context.game_instance is None
    assert session.state.context.games_played == history
    assert not session.active_help and not session.showing_specs and not session.status
    lines = text.splitlines()
    if not games:
        assert lines[0] == "MAIN MENU"
        assert [line.strip().split("  ")[0] for line in lines[1:-1] if line.strip()] == [
            "GAMES", "SYSTEM STATUS", "HELP", "QUIT"
        ]
        assert lines[-1].startswith("ENTER COMMAND")
        assert "FALKEN'S MAZE" not in text
        return
    assert lines[0].startswith("GAMES")
    assert lines[1:-1] == [f"  {i:2}. {name}" for i, name in enumerate(GAME_LIST, 1)]
    assert lines[-1].startswith("SELECT A GAME BY NUMBER OR NAME")


@pytest.mark.parametrize("game", GAMES)
async def test_window_menu(screen, game):
    async with running(start_game=selection(game)) as window:
        assert window.session.state.context.current_game == game
        assert {"MENU", "HELP  GUIDE", "END  LIVE", "F11  FULL SCREEN"} <= labels(window)
        window.entry = "me"
        assert "TAB  MENU" in labels(window)
        window.entry = ""
        menu = await enter(window, " mEnU ")
        check_menu(window.session, menu, [game])
        assert window.plot is None and not window.expanded
        assert not window.entry and window.queued is None


@pytest.mark.parametrize("game", GAMES)
async def test_terminal_menu(game):
    app = WOPRApp(config=WOPRConfig(), no_sound=True, fast_mode=True, start_game=selection(game))
    async with app.run_test(size=(80, 24)) as pilot:
        await ready(app, pilot)
        hint = app.query_one("#game-hint")
        assert hint.display and "MENU" in hint.content and "HELP" in hint.content
        await pilot.press("m", "e", "tab")
        assert app.query_one(Input).value == "MENU" and app.session.state.context.current_game == game
        await pilot.press("enter")
        await ready(app, pilot)
        check_menu(app.session, "".join(app._output_buffer), [game])
        assert app.query_one("#main-content").max_scroll_y == 0
        assert hint.display and "MENU" in hint.content and not app.query_one(Input).value


async def test_menu_from_confirmation_then_offer_and_new_game(screen):
    async with running(start_game="GTW") as window:
        await enter(window, "1")
        assert "MINSK" in await enter(window, "LIST")
        await enter(window, "TARGET MINSK")
        assert "CONFIRM LAUNCH" in await enter(window, "LAUNCH")
        menu = await enter(window, "MAIN   MENU")
        check_menu(window.session, menu, ["GLOBAL THERMONUCLEAR WAR"])
        assert window.plot is None and not window.session.state.context.gtw_completed
        assert "PREFER A GOOD GAME" in await enter(window, "15")
        check_menu(window.session, await enter(window, "BACK"), ["GLOBAL THERMONUCLEAR WAR"], games=True)
        assert await enter(window, "MENU") == menu
        assert "YOUR MOVE" in await enter(window, "6")
        assert "WOPR PLAYS" in await enter(window, "A3B4")
        check_menu(window.session, await enter(window, "menu"), ["GLOBAL THERMONUCLEAR WAR", "CHECKERS"])
        await enter(window, "quit", closing=True)


async def test_menu_from_amount_after_help(screen):
    async with running(start_game="13") as window:
        assert "AMOUNT" in await enter(window, "C")
        await enter(window, "HELP")
        assert "MENU" in window.session.active_help.leave
        await enter(window, "")
        check_menu(window.session, await enter(window, "MENU"), ["THEATERWIDE TACTICAL WARFARE"])
        assert "YOUR BID" in await enter(window, "BRIDGE")
        result = await enter(window, "Q")
        assert "SELECT A GAME" in result and "FINAL:" not in result


async def test_narrow_terminal_can_scroll_and_switch_games():
    app = WOPRApp(config=WOPRConfig(), no_sound=True, fast_mode=True, start_game="HEARTS")
    async with app.run_test(size=(48, 14)) as pilot:
        await ready(app, pilot)
        await pilot.press("q", "enter")
        await ready(app, pilot)
        text = "".join(app._output_buffer)
        assert "SELECT A GAME" in text and "FINAL SCORES" not in text and "YOU WIN!" not in text
        view = app.query_one("#main-content")
        bottom = view.scroll_y
        await pilot.press("pageup")
        await pilot.pause()
        assert view.scroll_y < bottom
        await pilot.press("pagedown")
        await pilot.pause()
        assert view.scroll_y == bottom and app.query_one(Input).has_focus
        await pilot.press("7", "enter")
        await ready(app, pilot)
        assert app.session.state.context.current_game == "CHESS"
        app.query_one(Input).value = "BACK"
        await pilot.press("enter")
        await ready(app, pilot)
        check_menu(app.session, "".join(app._output_buffer), ["HEARTS", "CHESS"], games=True)


@pytest.mark.parametrize("game", [Bridge, Hearts])
async def test_quit_does_not_score_an_unfinished_hand(game):
    output = []

    async def write(text):
        output.append(text)

    async def read():
        return "QUIT"

    assert await game(write, read).play() == {"result": GameResult.QUIT}
    assert "FINAL" not in "".join(output)
