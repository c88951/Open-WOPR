"""Live suggestions at the menu, during its reveal and across prompt changes."""

import asyncio
from unittest.mock import patch

import pygame as pg
import pytest
from textual.widgets import Input

from wopr.app import WOPRApp
from wopr.config import WOPRConfig
from wopr.core import GameState
from wopr.display import AMBER
from wopr.games import GAME_LIST
from wopr.narrative import WOPRDialogue
from wopr.navigation import matches, menu_matches

from .test_game_help import labels, ready
from .test_window import enter, key, prompt, running


@pytest.mark.parametrize(("entry", "name"), [
    ("BJ", "BLACK JACK"), ("gt", "GLOBAL THERMONUCLEAR WAR"),
    ("ttt", "TIC-TAC-TOE"), ("tic tac", "TIC-TAC-TOE"),
    ("air to", "AIR-TO-GROUND ACTIONS"), ("falkens", "FALKEN'S MAZE"),
    ("ginr", "GIN RUMMY"), ("MAZE", "FALKEN'S MAZE"),
    ("WAR", "GLOBAL THERMONUCLEAR WAR"), ("theaterwide b", GAME_LIST[13]),
])
def test_menu_shortcuts_agree_with_selection(entry, name):
    dialogue = WOPRDialogue()
    assert menu_matches(dialogue, entry.upper()) == (name,)
    assert dialogue.parse_game_selection(entry) == name
    assert dialogue.parse_game_selection(name) == name


@pytest.mark.parametrize(("number", "name"), list(enumerate(GAME_LIST, 1)))
def test_preview_number_and_title(number, name):
    dialogue = WOPRDialogue()
    assert menu_matches(dialogue, str(number)) == (name,)
    assert menu_matches(dialogue, name) == (name,)


async def test_main_menu_live_suggestions(screen):
    async with running(start_game="HEARTS") as window:
        await enter(window, "menu")
        window.entry = "che"
        assert "TAB  CHECKERS / CHESS" in labels(window)
        assert "PLEASE CHOOSE  CHECKERS / CHESS" in await enter(window, "")
        assert window.session.state.state == GameState.MAIN_MENU
        assert "PLEASE CHOOSE  HELP / HEARTS" in await enter(window, "he")
        assert "PLEASE CHOOSE" in await enter(window, "theaterwide")
        assert not window.session.state.context.current_game
        await enter(window, "menu")
        window.entry = "bj"
        assert "TAB  BLACK JACK" in labels(window)
        assert window.event(key(pg.K_TAB)) and window.entry == "BLACK JACK"
        window.entry = "ches"
        assert "S" in labels(window) and window.entry == "ches"
        assert window.event(key(pg.K_TAB)) and window.entry == "CHESS"
        assert "YOUR MOVE" in await enter(window, "")
        window.entry = "res"
        assert "TAB  RESIGN" in labels(window)
        assert not window.session.state.context.game_instance.position.move_stack


async def test_logon_only_suggests_help_commands(screen):
    async with running(skip_intro=True) as window:
        window.entry = "jo"
        assert not matches(window.session, "LOGON: ", window.entry)
        assert window.event(key(pg.K_TAB)) and window.entry == "jo"
        window.entry = "he"
        assert "TAB  HELP" in labels(window)
        assert window.event(key(pg.K_TAB)) and window.entry == "HELP"
        window.entry = ""
        await enter(window, "joshua")
        window.entry = "ye"
        assert "TAB  YES" in labels(window)
        window.entry = "list g"
        assert window.event(key(pg.K_TAB)) and window.entry == "LIST GAMES"


async def test_window_tab_during_menu_reveal(screen):
    async with running(start_game="CHESS") as window:
        await enter(window, "menu")
        previous = window.pending
        window.submit("GAMES")
        await asyncio.sleep(0)
        assert window.session.dialogue.listing_games and window.pending is None
        window.entry = "po"
        assert "TAB  POKER" in labels(window)
        assert window.event(key(pg.K_TAB)) and window.entry == "POKER"
        await prompt(window, previous)
        assert window.entry == "POKER" and window.queued is None
        # The final menu still paints the candidate in the selection color.
        with patch.object(window.display, "finish"):  # Before CRT bloom changes the colors.
            window.render(0)
        body = window.display.screen.subsurface((56, 76, 1170, 600))
        highlights = pg.mask.from_threshold(body, AMBER, (1, 1, 1, 255))
        # GAMES starts a new screen. Only the matching numbered title is highlighted.
        visible = list(window.lines)[-(body.get_height() // 26):]
        assert {visible[rect.y // 26].strip() for rect in highlights.get_bounding_rects()} == {"8. POKER"}
        assert "KEEP or FOLD" in await enter(window, "")


async def test_terminal_live_preview_and_backspace():
    app = WOPRApp(config=WOPRConfig(), no_sound=True, fast_mode=True, start_game="HEARTS")
    async with app.run_test(size=(80, 24)) as pilot:
        await ready(app, pilot)
        field = app.query_one(Input)
        hint = app.query_one("#completion")
        await pilot.press("m", "e")
        assert "MENU" in hint.content and field.value == "me"
        assert "meNU" in field.render_line(0).text
        await pilot.press("tab", "enter")
        await ready(app, pilot)
        await pilot.press("c", "h", "e")
        assert "CHECKERS / CHESS" in hint.content and field.value == "che"
        await pilot.press("s")
        assert "chesS" in field.render_line(0).text
        await pilot.press("backspace", "tab")
        assert field.value == "che" and field.has_focus
        field.value = "bj"
        await pilot.pause()
        assert "BLACK JACK" in hint.content and app.query_one("#main-content").max_scroll_y == 0
        await pilot.press("tab")
        assert field.value == "BLACK JACK" and app.session.state.state == GameState.MAIN_MENU


async def test_terminal_tab_during_menu_reveal():
    app = WOPRApp(config=WOPRConfig(), no_sound=True, fast_mode=True, start_game="CHESS")
    async with app.run_test(size=(80, 24)) as pilot:
        await ready(app, pilot)
        await pilot.press("escape")
        await ready(app, pilot)
        field = app.query_one(Input)
        field.value = "games"
        await pilot.press("enter")
        assert app.session.dialogue.listing_games
        await pilot.press("p", "o", "tab")
        await ready(app, pilot)
        assert field.value == "POKER" and app.session.state.state == GameState.GAME_LIST
