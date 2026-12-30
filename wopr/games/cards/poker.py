"""Five-card draw poker game."""

from collections import Counter
from typing import Any

from ..base import CardGame, GameResult


class Poker(CardGame):
    """Five-card draw poker against WOPR."""

    NAME = "POKER"
    DESCRIPTION = "Five-card draw poker"
    INSTRUCTIONS = """
POKER - FIVE CARD DRAW

You play against WOPR. Each player is dealt 5 cards.
You may discard up to 3 cards and draw new ones.

Hand rankings (highest to lowest):
  Royal Flush, Straight Flush, Four of a Kind,
  Full House, Flush, Straight, Three of a Kind,
  Two Pair, One Pair, High Card

Commands:
  DISCARD 1,2,3  - Discard cards by position
  KEEP           - Keep all cards
  FOLD           - Forfeit the hand
  QUIT           - Leave the game
"""

    HAND_RANKS = (
        "HIGH CARD",
        "ONE PAIR",
        "TWO PAIR",
        "THREE OF A KIND",
        "STRAIGHT",
        "FLUSH",
        "FULL HOUSE",
        "FOUR OF A KIND",
        "STRAIGHT FLUSH",
        "ROYAL FLUSH",
    )

    def __init__(self, *args, starting_chips: int = 100, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self._chips = starting_chips
        self._player_hand: list[tuple[str, str]] = []
        self._wopr_hand: list[tuple[str, str]] = []
        self._pot = 0
        self._ante = 5

    def _rank_value(self, rank: str) -> int:
        """Get numeric value of a rank."""
        if rank == "A":
            return 14
        elif rank == "K":
            return 13
        elif rank == "Q":
            return 12
        elif rank == "J":
            return 11
        else:
            return int(rank)

    def _evaluate_hand(self, hand: list[tuple[str, str]]) -> tuple[int, list[int]]:
        """Return the hand category and ranks in showdown comparison order."""
        counts = Counter(self._rank_value(rank) for rank, _ in hand)
        # Larger groups come first. Two pair compares high pair, low pair, then kicker.
        ranks = sorted(counts, key=lambda rank: (counts[rank], rank), reverse=True)
        match [counts[rank] for rank in ranks]:
            case [4, 1]:
                return 7, ranks  # Four of a kind
            case [3, 2]:
                return 6, ranks  # Full house
            case [3, 1, 1]:
                return 3, ranks  # Three of a kind
            case [2, 2, 1]:
                return 2, ranks  # Two pair
            case [2, 1, 1, 1]:
                return 1, ranks  # One pair

        # Five distinct ranks. An ace plays low only in a five-high straight.
        if ranks == [14, 5, 4, 3, 2]:
            ranks = [5, 4, 3, 2, 1]
        is_straight = ranks[0] - ranks[-1] == 4
        is_flush = len({suit for _, suit in hand}) == 1
        if is_straight and is_flush:
            if ranks[0] == 14:
                return 9, ranks  # Royal flush
            return 8, ranks  # Straight flush
        if is_flush:
            return 5, ranks
        if is_straight:
            return 4, ranks
        return 0, ranks  # High card

    def _render_card(self, card: tuple[str, str]) -> list[str]:
        """Render a single card as ASCII art lines."""
        rank, suit = card
        # Handle 10 which is 2 chars
        if rank == "10":
            top = f"│{rank}     │"
            bot = f"│     {rank}│"
        else:
            top = f"│{rank}      │"
            bot = f"│      {rank}│"

        return [
            "┌───────┐",
            top,
            f"│   {suit}   │",
            bot,
            "└───────┘",
        ]

    def _render_hand_large(self, hand: list[tuple[str, str]], numbered: bool = False) -> str:
        """Render a hand as larger ASCII art cards."""
        if not hand:
            return ""

        # Render each card
        card_renders = [self._render_card(card) for card in hand]

        # Combine horizontally with spacing
        lines = []

        # Position numbers if requested
        if numbered:
            num_line = "  ".join(f"    {i + 1}    " for i in range(len(hand)))
            lines.append(num_line)

        for row in range(5):
            line = "  ".join(render[row] for render in card_renders)
            lines.append(line)

        return "\n".join(lines)

    def _render_hand(self, hand: list[tuple[str, str]], numbered: bool = False) -> str:
        """Render a hand - now uses large format."""
        return self._render_hand_large(hand, numbered)

    def _deal_hands(self) -> None:
        """Deal fresh hands to both players."""
        self._shuffle_deck()
        self._player_hand = [self._draw_card() for _ in range(5)]
        self._wopr_hand = [self._draw_card() for _ in range(5)]

    def _wopr_discard(self) -> int:
        """WOPR decides which cards to discard."""
        rank_idx, _ = self._evaluate_hand(self._wopr_hand)

        # Simple AI: keep pairs and high cards
        if rank_idx >= 3:  # Three of a kind or better
            return 0  # Keep all

        ranks = [self._rank_value(c[0]) for c in self._wopr_hand]
        rank_counts = Counter(ranks)

        # Keep pairs
        keep_ranks = {r for r, count in rank_counts.items() if count >= 2}
        if not keep_ranks:
            # Keep highest two cards
            sorted_ranks = sorted(set(ranks), reverse=True)[:2]
            keep_ranks = set(sorted_ranks)

        replace = [i for i, card in enumerate(self._wopr_hand) if self._rank_value(card[0]) not in keep_ranks]
        for index in replace:
            self._wopr_hand[index] = self._draw_card()
        return len(replace)

    async def play(self) -> dict[str, Any]:
        """Play poker."""
        await self.show_instructions()

        while self._chips >= self._ante:
            # Ante up
            self._pot = self._ante * 2
            self._chips -= self._ante
            await self.output(f"\nCHIPS: {self._chips}  ANTE: {self._ante}  POT: {self._pot}\n")

            # Deal
            self._deal_hands()
            await self.output("\nYOUR HAND:\n")
            await self.output(self._render_hand(self._player_hand, numbered=True) + "\n")

            while True:
                cmd = (await self.input("\nDISCARD 1-3 positions (e.g., 1,3,5), KEEP or FOLD: ")).strip().upper()
                if cmd in {"QUIT", "Q"}:
                    await self.output(f"\nYOU LEAVE WITH {self._chips} CHIPS\n")
                    return {"result": GameResult.QUIT, "chips": self._chips}
                if cmd in {"FOLD", "F", "KEEP", "K"}:
                    break
                positions = [p.strip() for p in cmd.removeprefix("DISCARD ").split(",")]
                if (
                    1 <= len(positions) <= 3
                    and len(set(positions)) == len(positions)
                    and set(positions) <= {"1", "2", "3", "4", "5"}
                ):
                    for pos in sorted(positions, reverse=True):
                        self._player_hand[int(pos) - 1] = self._draw_card()
                    await self.output(f"DREW {len(positions)} NEW CARDS\n")
                    break
                await self.output("INVALID DISCARD. CHOOSE UP TO THREE DIFFERENT CARDS OR KEEP.\n")

            if cmd in {"FOLD", "F"}:
                await self.output("YOU FOLD. WOPR WINS POT.\n")
                continue

            discarded = self._wopr_discard()
            if discarded > 0:
                await self.output(f"WOPR DISCARDS {discarded} CARDS\n")
            else:
                await self.output("WOPR KEEPS ALL CARDS\n")

            # Showdown
            await self.output("\n*** SHOWDOWN ***\n\n")
            await self.output("YOUR HAND:\n")
            await self.output(self._render_hand(self._player_hand) + "\n")
            await self.output("WOPR HAND:\n")
            await self.output(self._render_hand(self._wopr_hand) + "\n\n")

            player_rank = self._evaluate_hand(self._player_hand)
            wopr_rank = self._evaluate_hand(self._wopr_hand)

            await self.output(f"YOU:  {self.HAND_RANKS[player_rank[0]]}\n")
            await self.output(f"WOPR: {self.HAND_RANKS[wopr_rank[0]]}\n\n")

            if player_rank > wopr_rank:
                await self.output("YOU WIN!\n")
                self._chips += self._pot
            elif wopr_rank > player_rank:
                await self.output("WOPR WINS\n")
            else:
                await self.output("TIE - SPLIT POT\n")
                self._chips += self._pot // 2

        await self.output("\nNOT ENOUGH CHIPS TO CONTINUE\n")
        return {"result": GameResult.LOSE, "chips": self._chips}
