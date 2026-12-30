"""Check draw and discard boundaries using deterministic deals."""

import pytest
from textual.widgets import Input

from wopr.app import WOPRApp
from wopr.config import WOPRConfig
from wopr.core import GameState
from wopr.games import GameResult
from wopr.games.cards import GinRummy

from ..test_game_help import ready, window_help
from ..test_window import enter, running

PLAYER = "2♠ 4♠ 6♠ 8♠ 10♠ 2♥ 4♥ 6♥ 8♥ 10♥"
WOPR = "A♣ 3♣ 5♣ 7♣ 9♣ A♦ 3♦ 5♦ 7♦ 9♦"
RUN = "A♠ 2♠ 3♠ 4♠ 5♠ 6♠ 7♠ 8♠ 9♠ K♥"


def cards(text):
    return [(card[:-1], card[-1]) for card in text.split()]


def setup_game(*commands, player=PLAYER, draws="J♦ Q♦ K♦"):
    inputs = iter(commands)
    output, states = [], []

    async def write(text):
        output.append(text)

    async def read():
        all_cards = game._player_hand + game._wopr_hand + game._deck + game._discard_pile
        assert len(all_cards) == len(set(all_cards)) == 52
        assert len(game._wopr_hand) == 10
        assert len(game._player_hand) in (10, 11)
        states.append((game._player_hand.copy(), game._deck.copy(), game._discard_pile.copy()))
        return next(inputs)

    game = GinRummy(write, read, target_score=1)
    deal = cards(f"{player} {WOPR} K♣ {draws}")
    game._deck = [c for c in game._deck if c not in deal] + deal[::-1]
    game._shuffle_deck = lambda: None
    return game, output, states


async def test_two_turns_and_handoff():
    game, output, states = setup_game(
        "DRAW DISCARD", "DRAW DECK", "DISCARD 1", "draw deck", "DRAW DISCARD", "DISCARD 1", "Q",
    )
    assert (await game.play())["result"] == GameResult.QUIT
    assert [len(hand) for hand, _, _ in states] == [10, 11, 11, 10, 11, 11, 10]
    assert states[1] == states[2] and states[1][2] == []
    assert states[4] == states[5]
    assert states[6][2] == cards("2♠ J♦ 4♠ K♦")
    assert "".join(output).count("WOPR'S TURN") == 2


@pytest.mark.parametrize("command", ["DISCARD 1", "KNOCK", "KNOCK 1", "GIN", "GIN 1"])
async def test_first_action_must_be_a_draw(command):
    game, output, states = setup_game(command, "HAND", "QUIT")
    assert (await game.play())["result"] == GameResult.QUIT
    assert states[0] == states[1] == states[2]
    assert "DRAW ONE CARD FIRST" in "".join(output)


@pytest.mark.parametrize("source", ["DECK", "DISCARD"])
async def test_cannot_draw_twice_from_same_source(source):
    game, output, states = setup_game(f"DRAW {source}", f"DRAW {source}", "Q")
    await game.play()
    assert states[1] == states[2]
    assert "ALREADY DREW" in "".join(output)


async def test_invalid_commands_keep_all_eleven_cards_and_the_same_piles():
    game, output, states = setup_game(
        "DRAW DISCARD", "HAND", "DISCARD", "DISCARD 0", "DISCARD 12", "DISCARD 1 2",
        "DISCARD X", "KNOCK 1", "GIN 1", "KNOCK", "CANCEL", "Q",
    )
    await game.play()
    assert all(state == states[1] for state in states[2:])
    assert len(states[1][0]) == 11 and states[1][2] == []
    text = "".join(output)
    assert text.count("INVALID DISCARD") == 5
    assert "TOO HIGH TO KNOCK" in text and "NOT GIN" in text
    assert "WOPR'S TURN" not in text


async def test_face_up_pickup_is_protected_only_for_this_turn():
    # The K of clubs sorts between the five spades and the hearts.
    game, output, states = setup_game(
        "DRAW DISCARD", "DISCARD 6", "KNOCK 6", "GIN 6", "DISCARD 1",
        "DRAW DECK", "DISCARD 5", "Q",
    )
    await game.play()
    assert states[1] == states[2] == states[3] == states[4]
    assert "".join(output).count("KEEP [K♣] THIS TURN") == 3
    assert ("K", "♣") in states[-1][2]


async def test_deck_draw_can_be_discarded_immediately():
    game, _, states = setup_game("DRAW DECK", "DISCARD 11", "Q")
    await game.play()
    assert states[0][0] == states[-1][0]
    assert ("J", "♦") in states[-1][2]


async def test_empty_pile_does_not_consume_draw():
    game, output, states = setup_game("DRAW DISCARD", "DRAW DECK", "QUIT")
    game._deal_hands()
    game._deck.append(game._discard_pile.pop())
    assert await game._player_turn() == "QUIT"
    assert states[0] == states[1] and len(states[2][0]) == 11
    assert "DISCARD PILE EMPTY" in "".join(output)


@pytest.mark.parametrize("commands", [("GIN 11",), ("GIN", "11"), ("KNOCK 11",)])
async def test_gin_counts_only_cards_kept_after_final_discard(commands):
    game, output, _ = setup_game("DRAW DECK", *commands, player=RUN, draws="10♠")
    assert (await game.play())["result"] == GameResult.WIN
    assert len(game._player_hand) == 10 and game._discard_pile[-1] == ("K", "♥")
    assert game._player_score == 75 and game._wopr_score == 0
    assert "GIN! YOU SCORE 75" in "".join(output)


async def test_failed_gin_can_be_retried_as_knock_with_ten_points():
    game, output, states = setup_game("DRAW DECK", "GIN 11", "KNOCK", "11", player=RUN)
    assert (await game.play())["result"] == GameResult.WIN
    assert states[1] == states[2] == states[3]
    assert game._player_score == 40
    assert "YOU KNOCK WITH 10" in "".join(output)


async def test_last_stock_draw_still_allows_a_final_discard():
    game, output, _ = setup_game("DRAW DECK", "GIN 11", player=RUN, draws="10♠")
    # Only three cards remain in the stock. Move the rest under the opening discard.
    deal = game._deal_hands

    def short_stock():
        deal()
        game._discard_pile[:0] = game._deck[:-3]
        game._deck = game._deck[-3:]

    game._deal_hands = short_stock
    assert (await game.play())["result"] == GameResult.WIN
    assert len(game._deck) == 2 and len(game._player_hand) == 10
    assert "DECK EXHAUSTED" not in "".join(output)


def test_wopr_keeps_its_face_up_pickup_even_when_all_eleven_cards_meld():
    game = GinRummy(None, None)
    game._wopr_hand = cards("7♣ 8♣ 9♣ 2♦ 3♦ 4♦ 5♦ 6♦ 8♥ 9♥")
    game._discard_pile = cards("10♥")
    assert game._wopr_turn()
    assert ("10", "♥") in game._wopr_hand and len(game._wopr_hand) == 10
    assert len(game._discard_pile) == 1 and game._deadwood_value(game._wopr_hand) == 0


@pytest.mark.parametrize("hand", [
    "4♣ 4♦ 4♥ 5♣ 5♦ 5♥ 6♣ 6♦ 6♥ 7♥",
    "4♣ 4♦ 4♥ 4♠ 5♠ 6♠ 7♣ 8♣ 9♣ 10♣",
    "3♣ 4♣ 5♣ 6♣ 6♦ 6♥ 7♣ 8♣ 9♣ 10♣",
])
def test_optimal_melds_allow_overlaps_without_reusing_cards(hand):
    game = GinRummy(None, None)
    melds, deadwood = game._find_melds(cards(hand))
    assert not deadwood
    assert sorted(c for meld in melds for c in meld) == sorted(cards(hand))
    assert game._deadwood_value(cards(hand)[::-1]) == 0


def test_knock_allows_chained_layoffs_but_gin_does_not():
    game = GinRummy(None, None)
    defender = cards("2♠ 3♠ 7♠ 8♠ K♥ A♣ 3♣ 5♣ 7♣ 9♣")
    knock = cards("4♠ 5♠ 6♠ K♣ K♠ K♦ 2♦ 3♦ 4♦ 5♥")
    gin = cards("4♠ 5♠ 6♠ K♣ K♠ K♦ 2♦ 3♦ 4♦ 5♦")
    assert game._knock_counts(knock, defender) == (5, 25)
    assert game._knock_counts(gin, defender) == (0, 55)


@pytest.mark.parametrize("player_knocks", [True, False])
async def test_tied_knock_awards_defender_25(player_knocks):
    game, _, _ = setup_game("DRAW DECK", "KNOCK 11" if player_knocks else "DISCARD 11")

    def deal():
        game._player_hand = cards(RUN)
        game._wopr_hand = cards("A♥ 2♥ 3♥ 4♥ 5♥ 6♥ 7♥ 8♥ 9♥ J♣")
        game._discard_pile = cards("Q♣")
        game._deck = [c for c in game._deck if c not in game._player_hand + game._wopr_hand + game._discard_pile]
        game._deck.remove(("J", "♦"))
        game._deck.append(("J", "♦"))

    game._deal_hands = deal
    game._wopr_turn = lambda: True
    assert (await game.play())["result"] == (GameResult.LOSE if player_knocks else GameResult.WIN)
    assert (game._player_score, game._wopr_score) == ((0, 25) if player_knocks else (25, 0))


async def test_window_help_and_menu_during_declaration(screen):
    async with running(start_game="GIN RUMMY") as window:
        assert "DISCARD: [EMPTY]" in await enter(window, "DRAW DISCARD")
        await enter(window, "KNOCK")
        assert "DISCARD NUMBER" in window.lines[-1]
        await window_help(window)
        assert "DISCARD n" in await enter(window, "CANCEL")
        game = window.session.state.context.game_instance
        assert len(game._player_hand) == 11 and not game._discard_pile
        await enter(window, "GIN")
        assert "MAIN MENU" in await enter(window, "MENU")
        assert window.session.state.state == GameState.MAIN_MENU
        assert len(game._player_hand) == 11 and not game._discard_pile


async def test_terminal_help_cannot_reset_the_draw():
    app = WOPRApp(config=WOPRConfig(), no_sound=True, fast_mode=True, start_game="GIN RUMMY")
    async with app.run_test(size=(80, 24)) as pilot:
        await ready(app, pilot)
        app.query_one(Input).value = "DRAW DECK"
        await pilot.press("enter")
        await ready(app, pilot)
        game = app.session.state.context.game_instance
        before = game._player_hand.copy()
        await pilot.press("h", "e", "l", "p", "enter")
        await pilot.pause()
        assert app.screen.prompt.strip().startswith("DISCARD n")
        await pilot.press("enter")
        await ready(app, pilot)
        app.query_one(Input).value = "DRAW DISCARD"
        await pilot.press("enter")
        await ready(app, pilot)
        assert game._player_hand == before and len(before) == 11
        assert "ALREADY DREW" in "".join(app._output_buffer)
