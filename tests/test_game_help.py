"""Exercise HELP at real game prompts in both isolated frontends."""

import asyncio
import random
from unittest.mock import patch

import pytest
from textual.widgets import Input

from wopr.app import InstructionsScreen, WOPRApp
from wopr.config import WOPRConfig
from wopr.game_help import GUIDES, HELP_HINT, RETURN_HINT
from wopr.games import GAME_LIST
from wopr.games.board import Checkers

from .test_window import enter, running

MOVES = {
    "FALKEN'S MAZE": ("DOWN", "MOVES: 1"),
    "BLACK JACK": ("10", "BET: 10"),
    "GIN RUMMY": ("DRAW DISCARD", "DISCARD: [EMPTY]"),
    "HEARTS": ("PASS 1,2,3", "YOU PASSED LEFT"),
    "BRIDGE": ("BID 2 HEARTS", "YOU BID 2"),
    "CHECKERS": ("A3B4", "WOPR PLAYS:"),
    "CHESS": ("E2E4", "WOPR PLAYS:"),
    "POKER": ("KEEP", "*** SHOWDOWN ***"),
    "FIGHTER COMBAT": ("3", "TURN 2"),
    "GUERRILLA ENGAGEMENT": ("1", "MONTH 2"),
    "DESERT WARFARE": ("3", "PHASE 2"),
    "AIR-TO-GROUND ACTIONS": ("2", "◆◆◆◆◆◆◆◇] 7"),
    "THEATERWIDE TACTICAL WARFARE": ("C", "AMOUNT (0-100)"),
    "THEATERWIDE BIOTOXIC AND CHEMICAL WARFARE": ("3", "SCENARIO 2"),
    "GLOBAL THERMONUCLEAR WAR": ("1", "COMMAND:"),
    "TIC-TAC-TOE": ("2,2", "WOPR PLAYS:"),
}


@pytest.fixture(params=[*GAME_LIST, "TIC-TAC-TOE"])
def game(request):
    state = random.getstate()
    random.seed(47)
    try:
        yield request.param
    finally:
        random.setstate(state)


def move(session):
    name = session.state.context.current_game
    instance = session.state.context.game_instance
    command, expected = MOVES[name]
    if name == "FALKEN'S MAZE" and instance._can_move(2, 1):
        command = "RIGHT"
    return command, expected


def labels(window):
    with patch.object(window.display, "label", wraps=window.display.label) as label:
        window.render(0)
    return {call.args[0] for call in label.call_args_list}


async def window_help(window):
    guide = GUIDES[window.session.state.context.current_game]
    original = list(window.lines)
    rng = random.getstate()
    assert HELP_HINT in labels(window)
    await enter(window, " hElP ")
    assert window.session.active_help is guide
    assert {guide.goal, original[-1].strip(), RETURN_HINT} <= labels(window)
    await enter(window, "")
    assert window.session.active_help is None
    assert list(window.lines) == original
    assert random.getstate() == rng
    assert HELP_HINT in labels(window)


def selection(game):
    return "TTT" if game == "TIC-TAC-TOE" else game


async def test_window_help(screen, game):
    async with running(start_game=selection(game)) as window:
        assert window.session.state.context.current_game == game
        await window_help(window)
        if game == "CHESS":
            await window_help(window)
        command, expected = move(window.session)
        assert expected in await enter(window, command)
        if game == "CHESS":
            assert len(window.session.state.context.game_instance.position.move_stack) == 2
        if game == "BRIDGE":
            assert window.lines[-1].startswith(("YOUR BID", "PLAY (card number)"))
            await window_help(window)
        if game == "HEARTS":
            await window_help(window)
            instance = window.session.state.context.game_instance
            suit = instance._trick[0][1][1] if instance._trick else None
            card = instance._valid_plays(0, suit)[0]
            number = instance._hands[0].index(card) + 1
            assert "YOU PLAY:" in await enter(window, f"PLAY {number}")
            assert len(instance._hands[0]) == 12
        if game == "BLACK JACK" and "(H)IT" in window.lines[-1]:
            await window_help(window)
            assert "BET (or Q to quit)" in await enter(window, "STAND")


async def test_checkers_help_during_double_jump(screen, monkeypatch):
    def setup(game):
        game._board[5][0] = "r"  # A3
        game._board[4][1] = "b"  # B4
        game._board[2][3] = "b"  # D6

    monkeypatch.setattr(Checkers, "_init_board", setup)
    async with running(start_game="CHECKERS") as window:
        assert "JUMP AGAIN FROM C5 (C5E7)" in await enter(window, "A3-C5")
        await window_help(window)
        result = await enter(window, "c5e7")
        assert "YOU WIN!" in result and "WOPR PLAYS:" not in result


async def test_confirmation_and_list(screen):
    async with running(start_game="GTW") as window:
        await enter(window, "1")
        await enter(window, "list")
        await window_help(window)
        assert window.expanded
        await enter(window, "target minsk")
        assert "CONFIRM LAUNCH" in await enter(window, "launch")
        await window_help(window)
        assert window.plot.selected[0].name == "MINSK"
        assert "CANCELLED" in await enter(window, "n")
        assert "ABORTED" in await enter(window, "abort")
        assert HELP_HINT not in labels(window)


async def test_amount_prompt(screen):
    async with running(start_game="13") as window:
        assert "AMOUNT" in await enter(window, "C")
        await window_help(window)
        assert "REINFORCED CENTER" in await enter(window, "10")


async def ready(app, pilot):
    async def waiting():
        while app._pending_input is None or app._pending_input.is_set():
            await asyncio.sleep(.01)
    await asyncio.wait_for(waiting(), 10)
    await pilot.pause()
    assert app.query_one(Input).has_focus


async def test_terminal_help(game):
    app = WOPRApp(config=WOPRConfig(), no_sound=True, fast_mode=True, start_game=selection(game))
    async with app.run_test(size=(80, 24)) as pilot:
        await ready(app, pilot)
        assert app.session.state.context.current_game == game
        original = app._output_buffer.copy()
        assert app.query_one("#game-hint").display
        await pilot.press("h", "e", "l", "p", "enter")
        await pilot.pause()
        assert isinstance(app.screen, InstructionsScreen)
        assert app.screen.guide is GUIDES[game]
        assert app.screen.prompt == original[-1]
        assert app.screen.query_one("#return-hint").is_on_screen
        await pilot.press("enter")
        await ready(app, pilot)
        assert app.session.active_help is None
        assert app._output_buffer == original
        assert app.query_one("#game-hint").display
        command, expected = move(app.session)
        app.query_one(Input).value = command
        await pilot.press("enter")
        await ready(app, pilot)
        assert expected in "".join(app._output_buffer)


async def test_narrow_terminal_repeated_help():
    app = WOPRApp(config=WOPRConfig(), no_sound=True, fast_mode=True, start_game="7")
    async with app.run_test(size=(48, 14)) as pilot:
        await ready(app, pilot)
        for _ in range(2):
            await pilot.press("h", "e", "l", "p", "enter")
            await pilot.pause()
            instructions = app.screen.query_one("#instructions")
            assert instructions.scroll_y == 0
            await pilot.press("pagedown")
            await pilot.pause(.35)
            assert instructions.scroll_y > 0
            assert app.screen.query_one("#return-hint").is_on_screen
            await pilot.press("enter")
            await ready(app, pilot)
        await pilot.press("e", "2", "e", "4", "enter")
        await ready(app, pilot)
        assert len(app.session.state.context.game_instance.position.move_stack) == 2
