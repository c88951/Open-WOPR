"""Simplified Bridge card game."""

from typing import Any, ClassVar

from ..base import CardGame, GameResult


class PlayerQuit(Exception):
    """Raised when player wants to quit the game."""


class Bridge(CardGame):
    """Simplified Contract Bridge against WOPR."""

    NAME = "BRIDGE"
    DESCRIPTION = "Simplified contract bridge"
    INSTRUCTIONS = """
BRIDGE (SIMPLIFIED)

You and WOPR-Partner vs WOPR-East and WOPR-West.
Each hand: bid for tricks, then play.

Bidding: BID <number> <suit> (e.g., BID 3 HEARTS) or PASS
Suits: CLUBS, DIAMONDS, HEARTS, SPADES, NO TRUMP

Raise the level (1-7) or bid a higher suit at the same level.
Win six tricks plus the level. Follow suit when you can.
Playing: Enter the card number, for example 3 or PLAY 3.

Scoring simplified:
  Making contract: bid level × 30
  Overtricks: tricks × 10
  Undertricks: opponents earn 50 each

Commands: BID, PASS, HELP, QUIT
"""

    SEATS = ("YOU", "WEST", "PARTNER", "EAST")
    SUITS_ORDER = ("♣", "♦", "♥", "♠", "NT")
    SUIT_NAMES: ClassVar[dict[str, str]] = {
        "CLUBS": "♣", "DIAMONDS": "♦", "HEARTS": "♥", "SPADES": "♠",
        "NO TRUMP": "NT", "NOTRUMP": "NT", "NT": "NT",
    }

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self._hands: dict[int, list[tuple[str, str]]] = {}  # Opposite seats form a team.
        self._scores = [0, 0]  # [NS, EW]

    def _card_value(self, card: tuple[str, str]) -> int:
        """Get numeric value for ordering."""
        ranks = ["2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A"]
        return ranks.index(card[0])

    def _deal_hands(self) -> None:
        """Deal 13 cards to each player."""
        self._shuffle_deck()
        for i in range(4):
            self._hands[i] = [self._draw_card() for _ in range(13)]
            self._hands[i].sort(key=lambda c: (["♣", "♦", "♥", "♠"].index(c[1]), self._card_value(c)))

    def _count_points(self, hand: list[tuple[str, str]]) -> int:
        """Count high card points."""
        points = 0
        for card in hand:
            if card[0] == "A":
                points += 4
            elif card[0] == "K":
                points += 3
            elif card[0] == "Q":
                points += 2
            elif card[0] == "J":
                points += 1
        return points

    def _higher_bid(self, bid: tuple[int, str], current: tuple[int, str] | None) -> bool:
        level, suit = bid
        if not 1 <= level <= 7 or suit not in self.SUITS_ORDER:
            return False
        return current is None or (level, self.SUITS_ORDER.index(suit)) > (
            current[0], self.SUITS_ORDER.index(current[1])
        )

    def _wopr_bid(self, player: int, current_bid: tuple[int, str] | None) -> tuple[int, str] | None:
        """Bid the longest suit within one level of the hand's strength."""
        hand = self._hands[player]
        points = self._count_points(hand)
        if points < 12:
            return None
        level = 4 if points >= 20 else 3 if points >= 16 else 2
        suit = max(self.SUITS, key=lambda s: sum(card[1] == s for card in hand))
        for bid in ((level, suit), (level + 1, suit)):
            if self._higher_bid(bid, current_bid):
                return bid
        return None

    def _render_hand(self, hand: list[tuple[str, str]]) -> str:
        """Render hand with position numbers using larger ASCII art."""
        return self._render_hand_art(hand, numbered=True)

    async def _bidding_phase(self) -> tuple[int, str, int] | None:
        """Run bidding phase. Returns (level, suit, declarer) or None if passed out."""
        await self.output("\n=== BIDDING ===\n")
        await self.output(f"YOUR HAND ({self._count_points(self._hands[0])} HCP):\n")
        await self.output(self._render_hand(self._hands[0]) + "\n\n")

        current_bid = None
        first_bidder = {}
        passes = 0
        bidder = 0
        while passes < (3 if current_bid else 4):
            if bidder == 0:
                shown = f"{current_bid[0]} {current_bid[1]}" if current_bid else "NONE"
                await self.output(f"CURRENT BID: {shown}\n")
                cmd = (await self.input("YOUR BID (e.g., BID 2 HEARTS or PASS): ")).strip().upper()
                if cmd in {"QUIT", "Q"}:
                    raise PlayerQuit()
                bid = None
                if cmd != "PASS":
                    value = " ".join(cmd.split()).removeprefix("BID ")
                    suit = self.SUIT_NAMES.get(value[1:].strip())
                    if not suit or value[0] not in "1234567":
                        await self.output("INVALID BID. TRY BID 2 HEARTS OR PASS\n")
                        continue
                    bid = (int(value[0]), suit)
                    if not self._higher_bid(bid, current_bid):
                        await self.output("BID MUST BE HIGHER\n")
                        continue
            else:
                bid = self._wopr_bid(bidder, current_bid)

            name = self.SEATS[bidder]
            if bid is None:
                passes += 1
                await self.output("YOU PASS\n" if bidder == 0 else f"{name} PASSES\n")
            else:
                current_bid = bid
                declarer = first_bidder.setdefault((bidder % 2, bid[1]), bidder)
                passes = 0
                verb = "BID" if bidder == 0 else "BIDS"
                await self.output(f"{name} {verb} {bid[0]} {bid[1]}\n")
            bidder = (bidder + 1) % 4

        if current_bid is None:
            return None
        return (*current_bid, declarer)

    async def _play_hand(self, contract: tuple[int, str, int]) -> tuple[int, int]:
        """Play the hand. Returns (NS tricks, EW tricks)."""
        level, trump, declarer = contract
        tricks = [0, 0]  # NS, EW
        leader = (declarer + 1) % 4  # Left of declarer leads

        await self.output(f"\nCONTRACT: {level} {trump} BY {self.SEATS[declarer]}\n")

        for trick_num in range(13):
            await self.output(f"\n--- TRICK {trick_num + 1} ---\n")
            trick = []
            lead_suit = None

            for i in range(4):
                current = (leader + i) % 4
                hand = self._hands[current]

                valid = [card for card in hand if card[1] == lead_suit] or hand
                if current == 0:
                    await self.output(f"YOUR HAND:\n{self._render_hand(hand)}\n")
                    if trick:
                        trick_str = " ".join(f"[{self._card_str(c)}]" for _, c in trick)
                        await self.output(f"TRICK: {trick_str}\n")
                    while True:
                        cmd = (await self.input("PLAY (card number): ")).strip().upper()
                        if cmd in {"QUIT", "Q"}:
                            raise PlayerQuit()
                        number = cmd.removeprefix("PLAY ").strip()
                        if number not in {str(i + 1) for i in range(len(hand))}:
                            await self.output("INVALID CARD NUMBER\n")
                            continue
                        card = hand[int(number) - 1]
                        if card in valid:
                            break
                        await self.output("MUST FOLLOW SUIT\n")
                    await self.output(f"YOU PLAY [{self._card_str(card)}]\n")
                else:
                    select = max if len(trick) == 3 else min
                    card = select(valid, key=self._card_value)
                    await self.output(f"{self.SEATS[current]} PLAYS [{self._card_str(card)}]\n")

                hand.remove(card)
                trick.append((current, card))
                lead_suit = lead_suit or card[1]

            winner, _ = max(trick, key=lambda play: (
                play[1][1] == trump, play[1][1] == lead_suit, self._card_value(play[1])
            ))
            tricks[winner % 2] += 1
            name = self.SEATS[winner]
            await self.output(f"{name} WINS TRICK (NS: {tricks[0]}, EW: {tricks[1]})\n")
            leader = winner

        return tuple(tricks)

    async def play(self) -> dict[str, Any]:
        """Play Bridge."""
        await self.show_instructions()

        try:
            for hand_num in range(4):  # Play 4 hands
                await self.output(f"\n{'='*40}\nHAND {hand_num + 1}\n")
                await self.output(f"SCORE: NS={self._scores[0]} EW={self._scores[1]}\n")

                self._deal_hands()
                contract = await self._bidding_phase()

                if not contract:
                    await self.output("PASSED OUT - NO SCORE\n")
                    continue

                level, _, declarer = contract
                ns_tricks, ew_tricks = await self._play_hand(contract)

                # Score
                declaring_team = declarer % 2
                tricks_needed = level + 6
                tricks_made = ns_tricks if declaring_team == 0 else ew_tricks

                if tricks_made >= tricks_needed:
                    score = level * 30 + (tricks_made - tricks_needed) * 10
                    self._scores[declaring_team] += score
                    await self.output(f"CONTRACT MADE! +{score}\n")
                else:
                    penalty = (tricks_needed - tricks_made) * 50
                    self._scores[1 - declaring_team] += penalty
                    await self.output(f"CONTRACT DOWN {tricks_needed - tricks_made}. DEFENDERS +{penalty}\n")

        except PlayerQuit:
            return {"result": GameResult.QUIT}

        await self.output(f"\nFINAL: NS={self._scores[0]} EW={self._scores[1]}\n")

        if self._scores[0] > self._scores[1]:
            await self.output("YOU WIN!\n")
            return {"result": GameResult.WIN}
        elif self._scores[0] < self._scores[1]:
            await self.output("WOPR WINS\n")
            return {"result": GameResult.LOSE}
        else:
            await self.output("TIE\n")
            return {"result": GameResult.DRAW}
