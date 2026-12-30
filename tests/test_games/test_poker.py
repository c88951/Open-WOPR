"""Five-card draw ranking and payouts at showdown."""

import pytest

from wopr.games.base import GameResult
from wopr.games.cards.poker import Poker


def cards(text):
    return [(card[:-1], card[-1]) for card in text.split()]


def test_hand_categories_in_increasing_order():
    game = Poker(None, None)
    hands = [
        "A♠ K♥ Q♣ J♦ 9♠",
        "2♠ 2♥ 3♣ 4♦ 5♠",
        "2♠ 2♥ 3♣ 3♦ 4♠",
        "2♠ 2♥ 2♣ 3♦ 4♠",
        "A♠ 2♥ 3♣ 4♦ 5♠",
        "2♣ 3♣ 4♣ 5♣ 7♣",
        "2♠ 2♥ 2♣ 3♦ 3♠",
        "2♠ 2♥ 2♣ 2♦ 3♠",
        "A♦ 2♦ 3♦ 4♦ 5♦",
        "J♥ A♥ K♥ 10♥ Q♥",
    ]
    scores = [game._evaluate_hand(cards(hand)) for hand in hands]
    assert [rank for rank, _ in scores] == list(range(len(game.HAND_RANKS)))


@pytest.mark.parametrize("winner, loser", [
    # A higher group beats a high card outside the group.
    ("K♠ K♥ Q♣ 5♠ 4♥", "A♠ 7♣ 6♥ 2♦ 2♣"),
    ("K♠ K♥ 2♣ 2♠ 4♥", "Q♠ Q♣ J♥ J♦ A♣"),
    ("K♠ K♥ 8♣ 8♠ 4♥", "K♦ K♣ 7♥ 7♦ A♣"),
    ("K♠ K♥ K♣ 5♠ 4♥", "A♠ 7♣ 2♥ 2♦ 2♣"),
    ("K♠ 5♥ K♣ 5♠ K♥", "A♠ 3♣ 3♥ A♦ 3♠"),
    ("K♠ K♥ K♦ K♣ 4♥", "A♠ 2♠ 2♥ 2♦ 2♣"),
    # Fall through to later kickers only when all earlier ranks match.
    ("7♠ 7♥ A♣ Q♠ 4♥", "7♦ 7♣ A♥ Q♦ 3♣"),
    ("7♠ 7♥ 5♣ 5♠ 4♥", "7♦ 7♣ 5♥ 5♦ 3♣"),
    ("A♠ K♥ 9♣ 5♠ 4♥", "A♦ K♣ 9♥ 5♦ 3♣"),
    ("A♠ K♠ 9♠ 5♠ 4♠", "A♦ K♦ 9♦ 5♦ 3♦"),
    # An ace can be low in a straight or straight flush.
    ("2♠ 3♥ 4♣ 5♠ 6♥", "A♠ 2♣ 3♦ 4♥ 5♣"),
    ("2♠ 3♠ 4♠ 5♠ 6♠", "A♣ 2♣ 3♣ 4♣ 5♣"),
])
def test_tiebreakers_within_category(winner, loser):
    game = Poker(None, None)
    high = game._evaluate_hand(cards(winner))
    low = game._evaluate_hand(cards(loser))
    assert high[0] == low[0]
    assert high > low


async def test_showdowns_and_chips_across_deals(monkeypatch):
    # Each deal lists the player's five cards, WOPR's five, then replacement cards.
    deals = iter([
        "K♠ K♥ Q♣ 5♠ 4♥  2♦ 2♣ J♠ 8♠ 3♣  A♠ 7♣ 6♥",
        "A♠ 3♣ 3♥ A♦ Q♣  K♠ 5♥ K♣ 5♠ K♥  3♠",
        "9♠ 7♠ 8♠ 6♠ 5♠  5♦ 6♦ 7♦ 8♦ 9♦",
        "A♠ 2♥ 3♣ 4♦ 5♠  K♠ 5♥ K♣ 5♦ K♥",
    ])
    commands = iter(["KEEP", "DISCARD 5", "KEEP", "Q"])
    output = []
    balances = []

    async def write(text):
        output.append(text)

    async def read():
        balances.append(game._chips)
        return next(commands)

    def deal():
        game._deck = cards(next(deals))[::-1]

    game = Poker(write, read)
    monkeypatch.setattr(game, "_shuffle_deck", deal)
    result = await game.play()

    # Each prompt follows a five-chip ante. The three pots pay 10, 0 and 5.
    assert balances == [95, 100, 95, 95]
    assert result == {"result": GameResult.QUIT, "chips": 95}
    draw, first, second, third = "".join(output).split("*** SHOWDOWN ***")
    assert "WOPR DISCARDS 3 CARDS" in draw
    assert "YOU:  ONE PAIR\nWOPR: ONE PAIR\n\nYOU WIN!" in first
    assert "YOU:  FULL HOUSE\nWOPR: FULL HOUSE\n\nWOPR WINS" in second
    assert "YOU:  STRAIGHT FLUSH\nWOPR: STRAIGHT FLUSH\n\nTIE - SPLIT POT" in third


async def test_bad_draws_preserve_cards_and_last_ante_is_playable():
    commands = iter(["", "bogus", "DISCARD 2,2", "1,2,3,4", "1,6", "0", "FOLD"])
    output, states = [], []

    async def write(text):
        output.append(text)

    async def read():
        states.append((game._chips, tuple(game._player_hand), tuple(game._deck)))
        return next(commands)

    game = Poker(write, read, starting_chips=5)
    assert await game.play() == {"result": GameResult.LOSE, "chips": 0}
    assert len(states) == 7 and len(set(states)) == 1
    assert "".join(output).count("INVALID DISCARD") == 6
    assert "*** SHOWDOWN ***" not in "".join(output)
