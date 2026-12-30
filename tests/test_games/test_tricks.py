"""Bridge auctions and complete Hearts and Bridge games with fixed deals."""

import random

import pytest

from wopr.games.base import GameResult
from wopr.games.cards import Bridge, Hearts


def cards(text):
    return [(card[:-1], card[-1]) for card in text.split()]


def scripted(game_type, commands):
    commands = iter(commands)
    output = []

    async def write(text):
        output.append(text)

    async def read():
        return next(commands)

    return game_type(write, read), output


def test_bidding_order_and_computer_ceiling():
    game = Bridge(None, None)
    game._hands[2] = cards("A♠ K♠ Q♠ J♠ 8♠ K♥ 7♥ 6♥ 4♦ 5♦ 6♦ 7♣ 8♣")
    assert game._count_points(game._hands[2]) == 13
    assert game._wopr_bid(2, (7, "NT")) is None
    assert game._wopr_bid(2, (2, "♥")) == (2, "♠")
    bids = [(n, suit) for n in range(1, 8) for suit in ("♣", "♦", "♥", "♠", "NT")]
    for index, bid in enumerate(bids):
        assert not game._higher_bid(bid, bid)
        if index:
            assert game._higher_bid(bid, bids[index - 1])
            assert not game._higher_bid(bids[index - 1], bid)
        response = game._wopr_bid(2, bid)
        assert response is None or response in bids[index + 1:]


async def test_bidding_retries_and_first_bidder_declares():
    game, output = scripted(Bridge, ["", "BID", "BID 8 NT", "BID 1 SPADES", "2 HEARTS", "PASS"])
    game._hands = {0: [], 1: [], 2: cards("A♠ K♠ Q♠ J♠ K♥"), 3: []}
    assert await game._bidding_phase() == (2, "♠", 0)
    text = "".join(output)
    assert text.count("INVALID BID") == 3
    assert text.count("BID MUST BE HIGHER") == 1
    assert text.count("PARTNER BIDS") == 1
    assert text.count("PASSES") == 3
    assert text.count("YOU PASS") == 1


async def test_four_passes_no_contract():
    game, output = scripted(Bridge, ["PASS"])
    game._hands = dict.fromkeys(range(4), ())
    assert await game._bidding_phase() is None
    assert "".join(output).count("PASSES") == 3


@pytest.mark.parametrize("bid, result, score", [
    ("BID 7 NO TRUMP", GameResult.LOSE, [0, 2600]),
    ("7NT", GameResult.LOSE, [0, 2600]),
    ("BID 1 CLUBS", GameResult.WIN, [360, 0]),
])
async def test_four_complete_bridge_deals(bid, result, score):
    # West leads spades. With no trump West wins all 13. With clubs we trump in.
    game, output = scripted(Bridge, [bid, "PLAY 1", *(["1"] * 12)] * 4)

    def deal():
        game._hands = {i: [(rank, suit) for rank in game.RANKS] for i, suit in enumerate("♣♠♦♥")}

    game._deal_hands = deal
    assert (await game.play())["result"] == result
    assert game._scores == score
    assert "".join(output).count("WINS TRICK") == 52
    assert not any(game._hands.values())


async def test_bridge_must_follow_suit_before_quit():
    game, output = scripted(Bridge, ["7NT", "PLAY 2", "QUIT"])

    def deal():
        game._hands = {0: cards("4♣ 3♥"), 1: cards("2♣"), 2: cards("3♣"), 3: cards("5♣")}

    game._deal_hands = deal
    assert (await game.play())["result"] == GameResult.QUIT
    assert "MUST FOLLOW SUIT" in "".join(output)
    assert game._hands[0] == cards("4♣ 3♥")
    assert game._scores == [0, 0]


@pytest.mark.parametrize("number, receiver", [(0, 1), (1, 3), (2, 2), (3, 0), (4, 1)])
async def test_simultaneous_pass_and_hold(number, receiver):
    game, output = scripted(Hearts, [
        "HAND", "SCORE", "1,2", "PASS 1,1,3", "PASS 1,2,14", "PASS 1,,2,3", "PASS 1 2 13",
    ])
    game._hand_number = number
    game._deal_hands()
    before = {seat: hand.copy() for seat, hand in game._hands.items()}
    await game._pass_cards()
    assert len({c for hand in game._hands.values() for c in hand}) == 52
    for seat, hand in game._hands.items():
        assert len(hand) == 13
        assert len(set(hand) & set(before[seat])) == (10 if receiver else 13)
    if receiver:
        assert set(before[0][:2] + before[0][-1:]) <= set(game._hands[receiver])
        assert "".join(output).count("CHOOSE THREE") == 4
    else:
        assert before == game._hands
        assert "NO PASS" in "".join(output)


def test_first_trick_and_leading_restrictions():
    game = Hearts(None, None)
    game._hands[0] = cards("Q♠ 4♥ 5♠ 3♦ 4♦ 5♦ 6♦ 7♦ 8♦ 9♦ J♦ Q♦ K♦")
    assert game._valid_plays(0, "♣") == game._hands[0][2:]
    game._hands[0][-1] = ("2", "♣")
    assert game._valid_plays(0, None) == [("2", "♣")]
    assert game._valid_plays(0, "♣") == [("2", "♣")]
    game._hands[0] = cards("Q♠ 4♥ 5♠")
    assert game._valid_plays(0, None) == cards("Q♠ 5♠")
    assert game._valid_plays(0, "♣") == game._hands[0]
    game._hearts_broken = True
    assert game._valid_plays(0, None) == game._hands[0]


async def test_hearts_moon_and_shared_low_score():
    game, output = scripted(Hearts, [])
    game._scores = [26, 0, 80, 80]

    async def moon():
        return [26, 0, 0, 0]

    game._play_hand = moon
    assert (await game.play())["result"] == GameResult.DRAW
    assert game._scores == [26, 26, 106, 106]
    assert "YOU: 0  WOPR-A: 26  WOPR-B: 26  WOPR-C: 26" in "".join(output)


async def test_complete_hearts_game(monkeypatch):
    monkeypatch.setattr(random, "shuffle", random.Random(47).shuffle)
    output = []

    async def write(text):
        output.append(text)

    async def read():
        assert game._hand_number < 16
        if output[-1].startswith("PASS THREE"):
            return "PASS 1,2,3"
        assert output[-1].startswith("PLAY (card number)")
        suit = game._trick[0][1][1] if game._trick else None
        card = game._valid_plays(0, suit)[0]
        return f"PLAY {game._hands[0].index(card) + 1}"

    game = Hearts(write, read)
    result = await game.play()
    assert result["result"] in {GameResult.WIN, GameResult.LOSE, GameResult.DRAW}
    assert max(game._scores) >= 100
    assert "".join(output).count("TAKES TRICK") == game._hand_number * 13
    assert sum(game._scores) == 26 * game._hand_number + 52 * "".join(output).count("SHOT THE MOON")
    assert not any(game._hands.values())


@pytest.mark.parametrize("game_type", [Hearts, Bridge])
def test_card_numbers_continue_on_new_row(game_type):
    game = game_type(None, None)
    game._deal_hands()
    lines = game._render_hand(game._hands[0]).splitlines()
    assert max(map(len, lines)) <= 69
    assert (lines[0] + " " + lines[6]).split() == [str(n) for n in range(1, 14)]
