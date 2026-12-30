"""DEMO is a separate example at a suspended game prompt."""

import random
from copy import deepcopy

import pygame as pg
import pytest
from textual.widgets import Input

from wopr.app import DemoScreen, WOPRApp
from wopr.config import WOPRConfig
from wopr.core import GameState
from wopr.demo import make_demo

from .test_footer import choose, click, escape
from .test_game_help import game, labels, move, ready, selection  # noqa: F401
from .test_window import enter, key, prompt, running


def snapshot(session):
    context = session.state.context
    current = context.game_instance
    data = {k: v for k, v in vars(current).items() if not callable(v) and k not in ("_map", "_audio", "_voice", "_targets")}
    if hasattr(current, "_targets"):
        data["targets"] = current._targets.get_all_targets()
    return (current, deepcopy(data), context.games_played.copy(), context.gtw_completed,
            session.viewing_map_details, random.getstate())


async def test_tic_tac_toe_playback():
    demo = await make_demo("TIC-TAC-TOE")
    assert not demo.index and not demo.done
    demo.deadline = 0
    assert demo.tick() and demo.index == 1 and demo.frame.command == "2,2"
    demo.control("space")
    demo.deadline = 0
    assert not demo.tick()
    demo.control("enter")
    assert demo.index == 2 and demo.paused and demo.frame.actor == "O"
    assert demo.frames[-1].body.count("X") == 5 and demo.frames[-1].body.count("O") == 4


async def test_chess_playback():
    demo = await make_demo("CHESS")
    assert demo.frames[-1].board.is_checkmate()
    assert demo.frame.board.ply() == 0
    assert not demo.control("enter")
    assert demo.frame.command == "E2E4" and demo.frame.board.ply() == 1
    assert demo.control("escape")


async def test_window_demo(screen, game):  # noqa: F811
    async with running(start_game=selection(game)) as window:
        before = snapshot(window.session)
        original = list(window.lines)
        window.entry = "dem"
        assert "TAB  DEMO" in labels(window)
        assert window.event(key(pg.K_TAB)) and window.entry == "DEMO"
        await enter(window, "")
        demo = window.session.demo
        assert demo and demo.name == game and "PLAYING" in labels(window)
        assert click(window, "hold") and demo.paused
        assert click(window, "step") and demo.index == 1
        await escape(window)
        assert window.session.demo is None and list(window.lines) == original
        assert snapshot(window.session) == before
        window.entry = "draft"
        await choose(window, "demo")
        demo = window.session.demo
        assert not demo.index
        for index in range(1, len(demo.frames)):
            assert window.event(key(pg.K_RETURN)) and demo.index == index
        assert demo.done and "COMPLETE" in labels(window)
        await choose(window, "step")
        assert window.entry == "draft" and window.session.state.state == GameState.PLAYING
        assert list(window.lines) == original and snapshot(window.session) == before
        window.entry = ""
        command, expected = move(window.session)
        assert expected in await enter(window, command)


async def test_terminal_demo(game):  # noqa: F811
    app = WOPRApp(config=WOPRConfig(), no_sound=True, fast_mode=True, start_game=selection(game))
    async with app.run_test(size=(80, 24)) as pilot:
        await ready(app, pilot)
        before = snapshot(app.session)
        original = app._output_buffer.copy()
        field = app.query_one(Input)
        field.value = " dEmO "
        await pilot.press("enter")
        await pilot.pause()
        assert isinstance(app.screen, DemoScreen)
        demo = app.session.demo
        assert demo and demo.name == game and app.screen.query_one("#demo-controls").is_on_screen
        await pilot.press("space", "enter")
        assert demo.index == 1 and demo.paused
        await pilot.press("d", "e", "m", "o", "enter")
        assert demo is app.session.demo and demo.index == 1
        await pilot.press("s", "t", "o", "p", "enter")
        await ready(app, pilot)
        assert app._output_buffer == original and snapshot(app.session) == before
        assert not field.value
        field.value = "draft"
        app.action_demo()
        await pilot.pause()
        demo = app.session.demo
        assert demo and not demo.index
        for index in range(1, len(demo.frames)):
            demo.deadline = 0
            app.screen._tick()
            assert demo.index == index
        assert "COMPLETE" in app.screen.query_one("#demo-heading").content
        await pilot.press("enter")
        await ready(app, pilot)
        assert field.value == "draft" and not app.session.demo
        assert app._output_buffer == original and snapshot(app.session) == before
        command, expected = move(app.session)
        field.value = command
        await pilot.press("enter")
        await ready(app, pilot)
        assert expected in "".join(app._output_buffer)


@pytest.mark.parametrize(("name", "commands", "after", "outcome"), [
    ("GIN RUMMY", ("DRAW DECK", "KNOCK"), "CANCEL", "DISCARD n"),
    ("13", ("C",), "10", "REINFORCED CENTER"),
    ("GTW", ("1", "TARGET MINSK", "LAUNCH"), "N", "LAUNCH CANCELLED"),
    ("BRIDGE", (), "BID 1 CLUBS", "YOU BID 1"),
])
async def test_demo_at_followup_prompt(screen, name, commands, after, outcome):
    async with running(start_game=name) as window:
        for command in commands:
            await enter(window, command)
        before = snapshot(window.session)
        plot = window.plot
        lines = list(window.lines)
        await enter(window, " demo ")
        assert window.session.demo
        original = window.pending
        for char in "stop":
            window.event(key(ord(char), char))
        window.event(key(pg.K_RETURN))
        await prompt(window, original)
        assert window.plot is plot and list(window.lines) == lines
        assert not window.entry and before == snapshot(window.session)
        assert outcome in await enter(window, after)


async def test_terminal_demo_at_confirmation():
    app = WOPRApp(config=WOPRConfig(), no_sound=True, fast_mode=True, start_game="GTW")
    async with app.run_test(size=(48, 14)) as pilot:
        await ready(app, pilot)
        field = app.query_one(Input)
        for command in ("1", "TARGET MINSK", "LAUNCH"):
            field.value = command
            await pilot.press("enter")
            await ready(app, pilot)
        before = snapshot(app.session)
        assert "CONFIRM LAUNCH" in app._output_buffer[-1]
        await pilot.press("d", "e", "tab")
        assert field.value == "DEMO"
        await pilot.press("enter")
        await pilot.pause()
        assert app.screen.query_one("#demo-controls").is_on_screen
        await pilot.press("escape")
        await ready(app, pilot)
        assert snapshot(app.session) == before and "CONFIRM LAUNCH" in app._output_buffer[-1]
        await pilot.press("n", "enter")
        await ready(app, pilot)
        assert "LAUNCH CANCELLED" in "".join(app._output_buffer)


async def test_window_close_during_demo(screen):
    async with running(start_game="13") as window:
        await enter(window, "C")
        await enter(window, "demo")
        assert window.session.demo and window.pending
    assert window.session.demo is None and window.task.done()


async def test_terminal_clicks_and_close_during_demo():
    app = WOPRApp(config=WOPRConfig(), no_sound=True, fast_mode=True, start_game="HEARTS")
    async with app.run_test(size=(80, 24)) as pilot:
        await ready(app, pilot)
        hint = app.query_one("#game-hint")
        assert hint.size.height == 1
        field = app.query_one(Input)
        field.value = "PASS 1,"
        await pilot.click("#game-hint", offset=(hint.visual.plain.index("DEMO") + 1, 0))
        await pilot.pause()
        assert isinstance(app.screen, DemoScreen)
        await pilot.click("#demo-controls", offset=(3, 0))
        assert app.session.demo.paused
        await pilot.press("escape")
        await ready(app, pilot)
        assert field.value == "PASS 1,"
        app.action_demo()
        await pilot.pause()
        assert app.session.demo
    assert app.session.demo is None


@pytest.mark.parametrize("name", ["HEARTS", "BRIDGE"])
async def test_deal_shows_all_four_seats(name):
    demo = await make_demo(name)
    cards = [f for f in demo.frames if f.command.startswith("PLAY ")]
    assert len(cards) == 52
    assert all(len({f.actor for f in cards[i:i+4]}) == 4 for i in range(0, 52, 4))
    assert sum(f.actor == "YOU" for f in cards) == 13
    assert demo.frames[-1].actor == "RESULT"


async def test_demo_never_triggers_the_story():
    demo = await make_demo("GLOBAL THERMONUCLEAR WAR")
    assert [f.command for f in demo.frames[-3:]] == ["LAUNCH", "N", "ABORT"]
    assert "LAUNCH CANCELLED" in demo.frames[-2].body
    assert "MISSION ABORTED" in demo.frames[-1].body
