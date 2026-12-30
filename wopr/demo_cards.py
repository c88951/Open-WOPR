"""One isolated deal per example. Drive the same prompts and scoring as live play."""

import random
import re

from .demo import Frame
from .games.cards import Blackjack, Bridge, GinRummy, Hearts, Poker


class _Deal(random.Random):
    """Put the teaching cards at the top of an otherwise shuffled private deck."""

    def __init__(self, cards: str):
        super().__init__(42)
        self.first = [(card[:-1], card[-1]) for card in cards.split()]

    def shuffle(self, deck):
        super().shuffle(deck)
        for card in self.first:
            deck.remove(card)
        deck.extend(reversed(self.first))


class _HandComplete(Exception):
    """Stop at scoring, before the next ante or deal."""


async def _play(game):
    try:
        await game.play()
    except _HandComplete:
        return
    raise ValueError("Example did not reach the end of its hand")


async def blackjack():
    frames = [Frame("SETUP", "BET", "CHIPS   100\n\nBET       0", "Enter a whole number of chips to bet.")]

    def table(hidden):
        dealer = game._render_hand(game._dealer_hand, hide_first=hidden)
        player = game._render_hand(game._player_hand)
        total = "" if hidden else str(game._hand_value(game._dealer_hand))
        return f"DEALER  {total}\n{dealer}\n\nPLAYER  {game._hand_value(game._player_hand)}\n{player}"

    async def read():
        if not game._bet:
            return "5"
        if len(game._player_hand) == 2:
            frames.append(Frame("PLAYER", "5", table(True), "Five chips buy this hand. The dealer has one card hidden."))
            return "HIT"
        frames.append(Frame("PLAYER", "HIT", table(True), "An eight brings the total to 19. Another hit risks a bust."))
        return "STAND"

    async def write(text):
        if "DEALER'S TURN..." in text:
            frames.append(Frame("PLAYER", "STAND", table(False), "The dealer reveals 13 and must draw below 17."))
        if text.startswith("DEALER DRAWS"):
            frames.append(Frame("DEALER", "DRAW", table(False), "The dealer stands at 18. Compare the two hands."))
        if text.startswith("\nCHIPS:") and game._bet:
            frames.append(Frame("RESULT", f"{game._chips} CHIPS", table(False), "19 beats 18. The stake returns with five chips of profit."))
            raise _HandComplete

    game = Blackjack(write, read, rng=_Deal("5♣ 6♠ 7♦ 6♥ 8♣ 5♦"))
    await _play(game)
    return frames


async def poker():
    frames = []

    async def read():
        if frames:
            raise ValueError("Unexpected second poker draw")
        hand = game._render_hand(game._player_hand, numbered=True)
        frames.append(Frame("SETUP", "FIVE-CARD DRAW", hand, "The two kings are a pair. Keep positions 1 and 2."))
        return "DISCARD 3,4,5"

    async def write(text):
        if text.startswith("DREW "):
            frames.append(Frame("PLAYER", "DISCARD 3,4,5", game._render_hand(game._player_hand),
                                "Replace three different positions. A third king makes three of a kind."))
        if text.startswith("WOPR DISCARDS"):
            frames.append(Frame("WOPR", text.strip().removeprefix("WOPR "), game._render_hand_art(
                game._wopr_hand, hidden_indices=set(range(5))), "Only the discard count is public until showdown."))
        if text == "YOU WIN!\n":
            body = "PLAYER\n" + game._render_hand(game._player_hand) + "\n\nWOPR\n" + game._render_hand(game._wopr_hand)
            frames.append(Frame("SHOWDOWN", "YOU WIN", body, "Three kings beat a pair of twos. The pot holds ten chips."))
            raise _HandComplete

    cards = "K♣ K♦ 3♠ 5♦ J♣ 2♣ 2♠ 6♥ 7♣ 9♦ 4♥ 8♥ K♠ A♣ 9♣ Q♦"
    game = Poker(write, read, rng=_Deal(cards))
    await _play(game)
    return frames


async def gin():
    frames = []
    command = ""
    # The exposed card, first draw, opponent draw and second draw follow both hands.
    cards = ("3♣ 4♣ 5♣ 6♦ 7♦ 8♦ 9♥ 10♥ J♥ K♠ "
             "A♠ 3♦ 6♠ 8♥ Q♣ 5♠ 2♦ 10♣ K♦ 4♥ 2♥ Q♠ 7♣ Q♥")

    def hand():
        return game._render_hand(game._player_hand) + "\n\nDISCARD   " + game._card_str(game._discard_pile[-1])

    async def read():
        nonlocal command
        if len(frames) > 5:
            raise ValueError("Unexpected gin turn")
        if len(game._player_hand) == 10:
            if not frames:
                frames.append(Frame("SETUP", "TEN CARDS", hand(), "Three runs cover nine cards. The king is unmatched."))
            return "DRAW DECK"
        ordered = game._sorted_hand(game._player_hand)
        if ("K", "♠") in ordered:
            frames.append(Frame("PLAYER", "DRAW DECK", hand(), "Draw once, then discard the king by its position."))
            command = f"DISCARD {ordered.index(('K', '♠')) + 1}"
        else:
            frames.append(Frame("PLAYER", "DRAW DECK", hand(), "The queen of hearts extends the heart run. Discard the other queen."))
            command = f"GIN {ordered.index(('Q', '♠')) + 1}"
        return command

    async def write(text):
        if text.startswith("DISCARDED:"):
            first = len(frames) == 2
            lesson = "Ten cards remain. WOPR takes a turn." if first else "The ten remaining cards all belong to runs."
            frames.append(Frame("PLAYER", command, hand(), lesson))
        if text.startswith("WOPR DISCARDS"):
            frames.append(Frame("WOPR", text.strip().removeprefix("WOPR "), hand(), "Only the opponent's discard is visible."))
        if text.startswith("GIN! YOU SCORE"):
            frames.append(Frame("RESULT", text.strip(), hand(), "Gin earns a bonus of 25 plus the opponent's unmatched points."))
            raise _HandComplete

    game = GinRummy(write, read, rng=_Deal(cards))
    await _play(game)
    return frames


async def tricks(bridge: bool):
    """Record one four-seat deal. Only expose a card when its seat plays it."""
    frames = []
    table = []
    bidding = []
    trick = 0
    command = ""

    def table_view(cards):
        rows = [f"TRICK {trick:02} / 13", *table, "", "PLAYER HAND"]
        rows.append(game._render_hand_art(cards, numbered=True) if cards else "NO CARDS LEFT")
        return "\n".join(rows)

    async def read():
        nonlocal command
        hand = game._hands[0]
        if not trick:
            if not frames:
                lesson = ("A level-one bid asks for seven tricks with clubs as trump." if bridge else
                          "Pass three different positions to the left before the first trick.")
                frames.append(Frame("SETUP", "THIRTEEN CARDS", game._render_hand(hand), lesson))
                command = "BID 1 CLUBS" if bridge else "PASS 1,2,3"
            else:
                command = "PASS"
        else:
            suit = table[0][-1] if table else None
            if bridge:
                legal = [card for card in hand if card[1] == suit] or hand
            else:
                legal = game._valid_plays(0, suit)
            command = f"PLAY {hand.index(legal[0]) + 1}"
        return command

    async def write(text):
        nonlocal trick
        line = text.strip()
        if line.startswith(("INVALID", "MUST FOLLOW", "BID MUST", "CHOOSE THREE")):
            raise ValueError(line)
        if line.startswith(("=== TRICK ", "--- TRICK ")):
            trick += 1
            table.clear()
        elif line.startswith("RECEIVED:"):
            frames.append(Frame("PLAYER", command, line + "\n" + game._render_hand(game._hands[0]),
                                "These cards replace the ones passed. The two of clubs opens the hand."))
        elif bridge and re.match(r"^(YOU|WEST|PARTNER|EAST) (PASS|BID)", line):
            bidding.append(line)
            seat, _, action = line.partition(" ")
            frames.append(Frame(seat, command if seat == "YOU" else action, "\n".join(bidding),
                                "Bids must rise. Three passes after a bid end the auction."))
        elif line.startswith("CONTRACT:"):
            frames.append(Frame("AUCTION", "CONTRACT", line, "The seat to the left of the declarer leads. Partners sit opposite."))
        elif play := re.fullmatch(r"(\S+) PLAYS?:? \[(.+)\]", line):
            seat, card = play.groups()
            table.append(f"{seat:<10}   {card}")
            remaining = [c for c in game._hands[0] if game._card_str(c) != card]
            action = command if seat == "YOU" else f"PLAY {card}"
            lesson = ("This card sets the suit to follow." if len(table) == 1 else
                      "Follow the led suit when you can. Card numbers change after each play.")
            frames.append(Frame(seat, action, table_view(remaining), lesson))
        elif " TAKES TRICK (" in line or " WINS TRICK (" in line:
            last = frames[-1]
            frames[-1] = Frame(last.actor, last.command, last.body, line)
        elif line.startswith(("CONTRACT MADE!", "CONTRACT DOWN", "HAND COMPLETE.")):
            result = line if bridge else "LOW SCORE WINS"
            seats = ("NS", "EW") if bridge else ("YOU", "WOPR-A", "WOPR-B", "WOPR-C")
            scores = "\n".join(f"{seat:<10}{score:>4}" for seat, score in zip(seats, game._scores, strict=True))
            frames.append(Frame("RESULT", "ONE DEAL", scores, result))
            raise _HandComplete

    game = (Bridge if bridge else Hearts)(write, read, rng=random.Random(42))
    await _play(game)
    return frames
