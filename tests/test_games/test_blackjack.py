"""Tests for Blackjack game logic."""

import pytest

from wopr.app import WOPRApp
from wopr.config import WOPRConfig
from wopr.games import GameResult
from wopr.games.cards.blackjack import Blackjack

from ..test_game_help import ready, window_help
from ..test_window import enter, running

NATURAL = "A♠ K♥ 10♦ 7♣"


def fixed_deals(game, *hands):
    """Deal player, dealer, then any draws in order, using the game's real deal routine."""
    deals = iter(hands)

    def shuffle():
        game._deck = [(card[:-1], card[-1]) for card in reversed(next(deals).split())]

    game._shuffle_deck = shuffle


class MockIO:
    def __init__(self, inputs: list[str]):
        self.inputs = inputs.copy()
        self.input_index = 0
        self.output = []

    async def output_callback(self, text: str) -> None:
        self.output.append(text)

    async def input_callback(self) -> str:
        if self.input_index < len(self.inputs):
            result = self.inputs[self.input_index]
            self.input_index += 1
            return result
        return "Q"

    def get_output(self) -> str:
        return "".join(self.output)


def test_card_value():
    """Test card value calculation."""
    game = Blackjack(lambda x: None, lambda: "")

    assert game._card_value(("A", "♠")) == 11
    assert game._card_value(("K", "♥")) == 10
    assert game._card_value(("Q", "♦")) == 10
    assert game._card_value(("J", "♣")) == 10
    assert game._card_value(("5", "♠")) == 5
    assert game._card_value(("2", "♥")) == 2


def test_hand_value():
    """Test hand value calculation with ace handling."""
    game = Blackjack(lambda x: None, lambda: "")

    # Simple hand
    hand = [("K", "♠"), ("5", "♥")]
    assert game._hand_value(hand) == 15

    # Blackjack
    hand = [("A", "♠"), ("K", "♥")]
    assert game._hand_value(hand) == 21

    # Ace adjustment (would bust with 11)
    hand = [("A", "♠"), ("8", "♥"), ("5", "♦")]
    assert game._hand_value(hand) == 14  # Ace counts as 1

    # Multiple aces
    hand = [("A", "♠"), ("A", "♥"), ("9", "♦")]
    assert game._hand_value(hand) == 21  # One ace = 11, one = 1


@pytest.mark.asyncio
async def test_blackjack_quit():
    """Test quitting the game."""
    io = MockIO(["Q"])

    game = Blackjack(io.output_callback, io.input_callback)
    result = await game.play()

    assert result == {"result": GameResult.QUIT, "chips": 100}


@pytest.mark.asyncio
async def test_blackjack_bet_and_stand():
    """Test betting and standing."""
    io = MockIO([
        "10",  # Bet 10
        "S",   # Stand
        "Q",   # Quit after hand
    ])

    game = Blackjack(io.output_callback, io.input_callback)
    fixed_deals(game, "10♠ 9♥ 10♦ 7♣")
    result = await game.play()

    output = io.get_output()
    assert result == {"result": GameResult.QUIT, "chips": 110}
    assert "CHIPS" in output
    assert "DEALER" in output


@pytest.mark.asyncio
async def test_blackjack_invalid_bet():
    """Test invalid bet handling."""
    io = MockIO([
        "abc",   # Invalid
        "1000",  # Too high
        "Q",     # Quit
    ])

    game = Blackjack(io.output_callback, io.input_callback)
    result = await game.play()

    output = io.get_output()
    assert "INVALID BET" in output and "WHOLE NUMBER" in output
    assert result == {"result": GameResult.QUIT, "chips": 100}


@pytest.mark.parametrize("bet, balance", [(1, 101.5), (3, 104.5), (5, 107.5), (10, 115), (99, 248.5), (100, 250)])
async def test_natural_pays_full_three_to_two(bet, balance):
    io = MockIO([str(bet), "Q"])
    game = Blackjack(io.output_callback, io.input_callback)
    fixed_deals(game, NATURAL)
    assert await game.play() == {"result": GameResult.QUIT, "chips": balance}
    assert f"CHIPS: {balance}\n" in io.get_output()
    assert f"YOU LEAVE WITH {balance} CHIPS" in io.get_output()


async def test_two_odd_wins_make_a_whole_chip_and_bets_stay_whole():
    io = MockIO(["5", "107.5", "108", "5", "Q"])
    game = Blackjack(io.output_callback, io.input_callback)
    fixed_deals(game, NATURAL, "Q♥ A♦ 10♣ 8♠")
    assert await game.play() == {"result": GameResult.QUIT, "chips": 115}
    text = io.get_output()
    assert text.count("PROFIT: 7.5 CHIPS") == 2
    assert "WHOLE NUMBER" in text and "INVALID BET" in text
    assert "CHIPS: 102.5        BET: 5" in text
    assert "YOU LEAVE WITH 115 CHIPS" in text


@pytest.mark.parametrize("hand, commands, balance", [
    ("A♠ Q♣ A♥ K♦", [], 107.5),         # Both open with 21.
    ("10♠ 7♣ 10♦ 7♥", ["S"], 107.5),   # Ordinary push.
    ("10♠ 5♥ 10♦ 7♣ 6♠", ["H"], 112.5),  # Three-card 21 pays even money.
    ("5♠ 6♥ 10♦ 7♣ K♠", ["D"], 117.5),
    ("K♠ 6♥ 10♦ 7♣ 9♣", ["H"], 102.5),
])
async def test_half_chip_carries_through_next_hand(hand, commands, balance):
    io = MockIO(["5", "5", *commands, "Q"])
    game = Blackjack(io.output_callback, io.input_callback)
    fixed_deals(game, NATURAL, hand)
    assert await game.play() == {"result": GameResult.QUIT, "chips": balance}
    assert io.get_output().count("YOU WIN 3:2!") == 1


async def test_dealer_natural_ends_hand_before_hit_or_double():
    io = MockIO(["5", "Q"])
    game = Blackjack(io.output_callback, io.input_callback)
    fixed_deals(game, "5♠ 6♥ A♦ K♣ 10♠")
    assert await game.play() == {"result": GameResult.QUIT, "chips": 95}
    assert "DEALER BLACKJACK" in io.get_output() and "(H)IT" not in io.get_output()
    assert game._deck == [("10", "♠")]


async def test_half_chip_left_cannot_fund_a_bet():
    io = MockIO(["1", "2", "STAND"])
    game = Blackjack(io.output_callback, io.input_callback, starting_chips=1)
    fixed_deals(game, NATURAL, "9♠ 7♥ 10♦ 8♣")
    assert await game.play() == {"result": GameResult.LOSE, "chips": 0.5}
    text = io.get_output()
    assert text.count("BET (or Q to quit)") == 2
    assert "MINIMUM BET IS 1 CHIP. YOU HAVE 0.5 CHIPS LEFT" in text
    assert "BROKE" not in text


async def test_quitting_mid_hand_preserves_unbet_half_chip():
    io = MockIO(["1", "2", "Q"])
    game = Blackjack(io.output_callback, io.input_callback, starting_chips=1)
    fixed_deals(game, NATURAL, "9♠ 7♥ 10♦ 8♣")
    assert await game.play() == {"result": GameResult.QUIT, "chips": 0.5}
    assert "YOU LEAVE WITH 0.5 CHIPS" in io.get_output()


async def test_losing_last_whole_chip_ends_the_game():
    io = MockIO(["1", "STAND"])
    game = Blackjack(io.output_callback, io.input_callback, starting_chips=1)
    fixed_deals(game, "9♠ 7♥ 10♦ 8♣")
    assert await game.play() == {"result": GameResult.LOSE, "chips": 0}
    assert "BROKE" in io.get_output()


async def test_window_shows_natural_profit_and_balance(screen):
    async with running(start_game="BJ") as window:
        fixed_deals(window.session.state.context.game_instance, NATURAL)
        await window_help(window)
        text = await enter(window, "5")
        assert "PROFIT: 7.5 CHIPS" in text and "CHIPS: 107.5" in text
        assert "YOU LEAVE WITH 107.5 CHIPS" in await enter(window, "Q")


async def test_terminal_shows_natural_profit_and_balance():
    app = WOPRApp(config=WOPRConfig(), no_sound=True, fast_mode=True, start_game="2")
    async with app.run_test(size=(80, 24)) as pilot:
        await ready(app, pilot)
        fixed_deals(app.session.state.context.game_instance, NATURAL)
        await pilot.press("5", "enter")
        await ready(app, pilot)
        text = "".join(app._output_buffer)
        assert "PROFIT: 7.5 CHIPS" in text and "CHIPS: 107.5" in text
        await pilot.press("q", "enter")
        await ready(app, pilot)
        assert "YOU LEAVE WITH 107.5 CHIPS" in "".join(app._output_buffer)
