"""Exercise the real event loop, renderer and game without opening a desktop window."""

import asyncio
from contextlib import asynccontextmanager

import chess
import pygame as pg
import pytest

from wopr.app import WOPRApp
from wopr.config import WOPRConfig
from wopr.core import GameState
from wopr.games.board.chess import ChessGame
from wopr.games.board.tictactoe import analyze, outcome
from wopr.games.military.thermonuclear_war.game import GlobalThermonuclearWar, scenarios
from wopr.window import Window, run_app


def key(code, char="", mod=0):
    return pg.event.Event(pg.KEYDOWN, key=code, unicode=char, mod=mod)


async def prompt(window, previous=None):
    async def wait():
        while window.pending is None or window.pending is previous or window.pending.done():
            if window.task.done():
                await window.task
                pytest.fail("window exited before the next prompt")
            await asyncio.sleep(.01)
    await asyncio.wait_for(wait(), 60)
    return "\n".join(window.lines)


async def enter(window, command, *, closing=False):
    previous = window.pending
    assert previous and not previous.done()
    for char in command:
        pg.event.post(key(ord(char.lower()), char))
    pg.event.post(key(pg.K_RETURN))
    if closing:
        await asyncio.wait_for(window.task, 2)
        return
    return await prompt(window, previous)


@asynccontextmanager
async def running(**kwargs):
    window = Window(config=WOPRConfig(), no_sound=True, fast_mode=True, **kwargs)
    window.task = asyncio.create_task(window.run())
    try:
        await prompt(window)
        yield window
    finally:
        if not window.task.done():
            pg.event.post(pg.event.Event(pg.QUIT))
            await asyncio.wait_for(window.task, 2)


@pytest.mark.parametrize("supported", [True, False])
def test_startup_icon(screen, monkeypatch, supported):
    """Load the packaged artwork before creating a window, even on a limited driver."""
    set_icon = pg.display.set_icon
    events = []

    def record_icon(icon):
        assert pg.display.get_surface() is None
        assert icon.get_size() == (512, 512)
        assert icon.get_at((0, 0)).a == 0
        assert icon.get_at((256, 256)).a == 255
        events.append("icon")
        if not supported:
            raise pg.error("unsupported icon")
        set_icon(icon)

    async def check_window(window):
        assert window.screen is pg.display.get_surface()
        events.append("window")

    monkeypatch.setattr(pg.display, "set_icon", record_icon)
    monkeypatch.setattr(Window, "run", check_window)
    run_app(config=WOPRConfig(), no_sound=True)
    assert events == ["icon", "window"]


async def test_window_controls(screen):
    async with running() as w:
        assert w.on_title
        w.present(0)
        assert w.event(key(pg.K_F11)) and w.fullscreen
        assert w.event(key(pg.K_ESCAPE)) and not w.fullscreen
        assert not w.event(key(pg.K_q, mod=pg.KMOD_CTRL))


async def test_terminal_session():
    app = WOPRApp(config=WOPRConfig(), no_sound=True, fast_mode=True, start_game="GTW")
    async with app.run_test(size=(120, 48)) as pilot:
        await pilot.pause()
        assert "WHICH SIDE" in "".join(app._output_buffer)
        await pilot.press("1", "enter")
        await pilot.pause()
        assert "COMMAND:" in "".join(app._output_buffer)
        await pilot.press("a", "b", "o", "r", "t", "enter")
        await pilot.pause()
        assert app.session.state.state == GameState.GAME_LIST


async def test_login_to_cancel_and_return(screen):
    async with running(skip_intro=True) as w:
        assert "LOGON" in await prompt(w)
        assert "NOT RECOGNIZED" in await enter(w, "failed")
        assert "SHALL WE PLAY" in await enter(w, "joshua")
        assert "15. GLOBAL THERMONUCLEAR WAR" in await enter(w, "yes")
        assert "PREFER A GOOD GAME" in await enter(w, "gtw")
        assert "WHICH SIDE" in await enter(w, "no")
        await enter(w, "1")
        assert w.plot.side == "US"
        assert "MINSK" in await enter(w, "list")
        assert w.expanded
        await enter(w, "target minsk")
        assert w.plot.selected[0].name == "MINSK" and not w.expanded
        assert "CONFIRM LAUNCH" in await enter(w, "launch")
        assert "CANCELLED" in await enter(w, "n")
        assert "ABORTED" in await enter(w, "abort")
        assert w.plot is None and w.session.state.state == GameState.GAME_LIST
        assert not w.session.state.context.gtw_completed
        assert "SCENARIO REVIEW" not in await prompt(w)
        assert "YOUR MOVE" in await enter(w, "ttt")
        await enter(w, "q")
        await enter(w, "quit", closing=True)


async def test_full_exchange_and_learning(screen):
    async with running(start_game="GTW") as w:
        assert "WHICH SIDE" in await prompt(w)
        frames = {}
        openings = {}
        counts = set()
        runs = {}
        stages = []
        w.session.state.on_transition(lambda _, state, ctx: stages.append(state))
        present = w.present

        def observe(now):
            present(now)
            if w.plot and w.plot.review:
                runs.setdefault(w.plot.review.number, now)
            elif w.plot and 0 < w.plot.progress < 1:
                frames.setdefault(w.plot.wave, now)
            if w.boards:
                openings.setdefault(len(w.boards), now)
                counts.add(w.analyzed)

        w.present = observe
        await enter(w, "2")
        await enter(w, "target seattle")
        await enter(w, "launch")
        text = await enter(w, "y")
        assert set(frames) == set(range(1, 7))
        assert set(openings) == set(range(1, 10))
        assert frames[6] - frames[5] < (frames[2] - frames[1]) / 4
        assert openings[9] - openings[8] < (openings[2] - openings[1]) / 4
        assert 255168 in counts
        assert stages == [GameState.LEARNING, GameState.SCENARIOS, GameState.WISDOM]
        assert frames[6] < openings[1] < openings[9] < runs[1]
        assert runs[49] - runs[48] < (runs[2] - runs[1]) / 4
        assert w.plot is None and not w.boards
        assert w.session.state.context.gtw_completed
        assert text.index("OUTCOME PENDING") < text.index("TOTAL GAMES ANALYZED: 255,168")
        assert text.index("TOTAL GAMES ANALYZED: 255,168") < text.index("SCENARIO REVIEW")
        assert text.count("BOTH LOST") == 49
        assert text.index("RUN 49") < text.index("FINAL ASSESSMENT") < text.index("WINNER: NONE")
        assert text.count("WINNER: NONE") == 1
        assert text.index("WINNER: NONE") < text.index("NICE GAME OF CHESS")
        assert w.session.state.state == GameState.WISDOM
        assert "YOU PLAY WHITE" in await enter(w, "yes")
        assert "ILLEGAL MOVE" in await enter(w, "e2e6")
        assert "WOPR PLAYS" in await enter(w, "e2e4")
        assert len(w.session.state.context.game_instance.position.move_stack) == 2
        w.present(0)
        await enter(w, "q")
        await enter(w, "quit", closing=True)


@pytest.mark.parametrize(("side", "name"), [("US", "MINSK"), ("USSR", "SEATTLE")])
async def test_opening_wave_and_no_duplicate_hits(side, name):
    async def output(_):
        pass

    game = GlobalThermonuclearWar(output, None, plot=lambda _: None)
    game._player_side = side
    assert await game._select_target(name)
    assert not await game._select_target(name)
    waves = list(game._waves())
    assert waves[0][0] == side and [t.name for t in waves[0][1]] == [name]
    hits = [target.name for _, incoming in waves for target in incoming]
    assert len(hits) == len(set(hits))
    runs = scenarios(tuple(waves))
    assert len({run.numbers for run in runs}) == len(runs) == 49
    assert runs[0].tracks[0].name == name
    assert all(run.outcome == "BOTH LOST" for run in runs)
    assert [t.name for t in runs[-1].tracks] == hits


def test_review_uses_only_the_waves_actually_played():
    game = GlobalThermonuclearWar(None, None, plot=lambda _: None)
    game._player_side = "US"
    game._selected_targets = game._targets.get_targets_by_type("CITY", "USSR")
    waves = tuple(game._waves())
    assert len(waves) == 4
    runs = scenarios(waves)
    assert len(runs) == 7
    assert runs[-1].numbers == (1, 2, 3, 4)


def test_all_openings_draw_with_optimal_play():
    assert analyze().games == 255168
    for opening in range(9):
        line = analyze(" " * opening + "X" + " " * (8 - opening))
        assert line.result == outcome(line.path[-1]) == "DRAW"
        assert [board.count(" ") for board in line.path] == list(range(8, -1, -1))
        assert all(outcome(board) is None for board in line.path[:-1])


def test_chess_plays_mate_in_one():
    game = ChessGame(None, None, difficulty=1)
    game._board = chess.Board()
    game._board.push_san("f3")
    game._board.push_san("e5")
    game._board.push_san("g4")
    assert game._get_wopr_move().uci() == "d8h4"


async def test_draw_last_discard(screen):
    async with running(start_game="GIN RUMMY") as w:
        assert "DISCARD: [EMPTY]" in await enter(w, "draw discard")
        await enter(w, "q")
        await enter(w, "quit", closing=True)
