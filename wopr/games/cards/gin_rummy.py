"""Gin Rummy card game."""

import random
import re
from collections import defaultdict
from functools import cache
from itertools import combinations
from typing import Any

from ..base import CardGame, GameResult

Card = tuple[str, str]


class GinRummy(CardGame):
    """Gin Rummy against WOPR."""

    NAME = "GIN RUMMY"
    DESCRIPTION = "Classic two-player rummy game"
    INSTRUCTIONS = """
GIN RUMMY

Form melds (sets of 3-4 same rank, or runs of 3+ same suit).
Minimize deadwood (unmelded cards).
Draw once, then discard one card to return to 10.
If you take the face-up card, keep it until your next turn.

Commands:
  DRAW DECK    - Draw from deck
  DRAW DISCARD - Take the discard
  DISCARD n    - Discard card at position n
  KNOCK n      - Discard card n and knock (10 or less deadwood)
  GIN n        - Discard card n and declare gin (no deadwood)
  HAND         - Show your hand
  QUIT         - Leave game

Face cards = 10 points, Aces = 1, others = face value.
After a knock, the defender may add cards to the exposed melds.
Tied or lower deadwood wins the defender the difference plus 25.
Gin scores 25 plus the defender's deadwood with no layoffs.
"""

    def __init__(self, *args, target_score: int = 100, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self._player_hand: list[tuple[str, str]] = []
        self._wopr_hand: list[tuple[str, str]] = []
        self._discard_pile: list[tuple[str, str]] = []
        self._player_score = 0
        self._wopr_score = 0
        self._target_score = target_score

    def _card_points(self, card: tuple[str, str]) -> int:
        """Get point value of a card."""
        rank = card[0]
        if rank in ["J", "Q", "K"]:
            return 10
        elif rank == "A":
            return 1
        else:
            return int(rank)

    def _rank_index(self, rank: str) -> int:
        """Get numeric index of a rank for run checking."""
        return self.RANKS.index(rank)

    def _meld_options(self, hand: list[Card]) -> list[tuple[Card, ...]]:
        """Include shorter sets and runs so their end cards can go elsewhere."""
        by_rank = defaultdict(list)
        by_suit = defaultdict(list)
        for card in hand:
            by_rank[card[0]].append(card)
            by_suit[card[1]].append(card)

        options = []
        for group in by_rank.values():
            options.extend(combinations(group, 4))
            options.extend(combinations(group, 3))
        for group in by_suit.values():
            group.sort(key=lambda card: self._rank_index(card[0]))
            for start in range(len(group) - 2):
                first = self._rank_index(group[start][0])
                for end in range(start + 2, len(group)):
                    if self._rank_index(group[end][0]) != first + end - start:
                        break
                    options.append(tuple(group[start:end + 1]))
        return options

    def _layoffs(self, hand: list[Card], exposed: list[list[Card]]) -> list[tuple[Card, ...]]:
        """List legal additions to a knocker's sets and both ends of each run."""
        options = []
        for meld in exposed:
            rank, suit = meld[0]
            if rank == meld[1][0]:
                options.extend((card,) for card in hand if card[0] == rank)
                continue
            below = self.RANKS[:self._rank_index(rank)][::-1]
            above = self.RANKS[self._rank_index(meld[-1][0]) + 1:]
            for ranks in (below, above):
                chain = []
                for next_rank in ranks:
                    card = (next_rank, suit)
                    if card not in hand:
                        break
                    chain.append(card)
                    options.append(tuple(chain))
        return options

    def _find_melds(
        self, hand: list[Card], exposed: list[list[Card]] | None = None,
    ) -> tuple[list[list[Card]], list[Card]]:
        """Minimize unmatched points, counting each card at most once."""
        options = self._meld_options(hand)
        if exposed:
            options.extend(self._layoffs(hand, exposed))
        groups = [(option, frozenset(option)) for option in options]

        @cache
        def best(remaining: frozenset[Card]) -> tuple[int, tuple[tuple[Card, ...], ...]]:
            points = sum(self._card_points(card) for card in remaining)
            chosen = ()
            for option, cards in groups:
                if cards <= remaining:
                    score, rest = best(remaining - cards)
                    if score < points or (score == points and len(rest) + 1 < len(chosen)):
                        points, chosen = score, (option, *rest)
            return points, chosen

        _, melds = best(frozenset(hand))
        used = {card for group in melds for card in group}
        return [list(group) for group in melds], [c for c in hand if c not in used]

    def _knock_counts(self, knocker: list[Card], defender: list[Card]) -> tuple[int, int]:
        """An ordinary knock permits layoffs. Gin closes the hand immediately."""
        melds, unmatched = self._find_melds(knocker)
        _, defended = self._find_melds(defender, melds if unmatched else None)
        return sum(map(self._card_points, unmatched)), sum(map(self._card_points, defended))

    def _deadwood_value(self, hand: list[tuple[str, str]]) -> int:
        """Calculate total deadwood points."""
        _, deadwood = self._find_melds(hand)
        return sum(self._card_points(c) for c in deadwood)

    def _sorted_hand(self, hand: list[tuple[str, str]]) -> list[tuple[str, str]]:
        """Use the same positions for display and discard commands."""
        return sorted(hand, key=lambda c: (c[1], self._rank_index(c[0])))

    def _render_hand(self, hand: list[tuple[str, str]], numbered: bool = True) -> str:
        """Render hand with position numbers using larger ASCII art."""
        return self._render_hand_art(self._sorted_hand(hand), numbered=numbered)

    def _deal_hands(self) -> None:
        """Deal 10 cards to each player."""
        self._shuffle_deck()
        self._player_hand = [self._draw_card() for _ in range(10)]
        self._wopr_hand = [self._draw_card() for _ in range(10)]
        self._discard_pile = [self._draw_card()]

    async def _player_turn(self) -> str:
        """Finish a draw and discard together, even on the last playable draw."""
        hand = self._player_hand
        pickup = None
        declaration = None
        while True:
            top = self._card_str(self._discard_pile[-1]) if self._discard_pile else "EMPTY"
            await self.output(f"\nDISCARD: [{top}]\n")
            await self.output(f"YOUR HAND ({len(hand)} cards, {self._deadwood_value(hand)} deadwood):\n")
            await self.output(self._render_hand(hand) + "\n")

            needs_draw = len(hand) == 10
            if needs_draw:
                prompt = "DRAW DECK OR DRAW DISCARD" if self._discard_pile else "DRAW DECK"
            elif declaration:
                prompt = f"{declaration} - DISCARD NUMBER (1-11) OR CANCEL"
            else:
                prompt = "DISCARD n, KNOCK n OR GIN n (1-11)"
            await self.output(f"\n{prompt}: ")
            cmd = " ".join((await self._input()).upper().split())

            if cmd in {"QUIT", "Q"}:
                return "QUIT"
            if cmd == "HAND":
                melds, deadwood = self._find_melds(hand)
                await self.output("MELDS:\n")
                for meld in melds:
                    await self.output(f"  {self._render_hand(meld, False)}\n")
                await self.output("DEADWOOD:\n")
                await self.output(f"{self._render_hand(deadwood, False)}\n")
                continue

            if needs_draw:
                if cmd == "DRAW DECK":
                    card = self._draw_card()
                    hand.append(card)
                    await self.output(f"DREW: [{self._card_str(card)}]\n")
                elif cmd == "DRAW DISCARD" and self._discard_pile:
                    pickup = self._discard_pile.pop()
                    hand.append(pickup)
                    await self.output(f"TOOK: [{self._card_str(pickup)}]\n")
                elif cmd == "DRAW DISCARD":
                    await self.output("DISCARD PILE EMPTY. DRAW DECK.\n")
                else:
                    await self.output("DRAW ONE CARD FIRST.\n")
                continue

            if cmd in {"DRAW DECK", "DRAW DISCARD"}:
                await self.output("ALREADY DREW. DISCARD ONE CARD.\n")
                continue
            if cmd in {"KNOCK", "GIN"}:
                declaration = cmd
                continue
            if declaration:
                if cmd == "CANCEL":
                    declaration = None
                    continue
                cmd = f"{declaration} {cmd}"

            match = re.fullmatch(r"(DISCARD|KNOCK|GIN) ([1-9]|10|11)", cmd)
            if not match:
                await self.output("INVALID DISCARD. CHOOSE A CARD NUMBER FROM 1 TO 11.\n")
                continue
            action, number = match.groups()
            card = self._sorted_hand(hand)[int(number) - 1]
            if card == pickup:
                await self.output(f"KEEP [{self._card_str(card)}] THIS TURN. CHOOSE ANOTHER CARD.\n")
                continue

            # A rejected declaration must leave both the hand and the pile untouched.
            if action != "DISCARD":
                remaining = self._deadwood_value([c for c in hand if c != card])
                if action == "GIN" and remaining:
                    await self.output(f"NOT GIN - {remaining} DEADWOOD AFTER DISCARD.\n")
                    continue
                if remaining > 10:
                    await self.output(f"TOO HIGH TO KNOCK - {remaining} DEADWOOD AFTER DISCARD.\n")
                    continue

            hand.remove(card)
            self._discard_pile.append(card)
            await self.output(f"DISCARDED: [{self._card_str(card)}]\n")
            return action

    def _wopr_turn(self) -> bool:
        """Execute WOPR's turn. Returns True if WOPR knocks/gins."""
        # Decide whether to take discard
        discard_top = self._discard_pile[-1] if self._discard_pile else None

        # Take a face-up card only to extend a meld and strictly improve the hand.
        take_discard = False
        if discard_top:
            _, current = self._find_melds(self._wopr_hand)
            _, potential = self._find_melds([*self._wopr_hand, discard_top])
            points = sum(map(self._card_points, current))
            take_discard = len(potential) < len(current) and any(
                self._deadwood_value([c for c in self._wopr_hand if c != dropped] + [discard_top]) < points
                for dropped in self._wopr_hand
            )

        if take_discard and self._discard_pile:
            self._wopr_hand.append(self._discard_pile.pop())
        else:
            card = self._draw_card()
            if card:
                self._wopr_hand.append(card)

        # A face-up pickup must stay in WOPR's hand too, even if all 11 cards meld.
        legal = [c for c in self._wopr_hand if not take_discard or c != discard_top]
        worst = min(legal, key=lambda card: (
            self._deadwood_value([c for c in self._wopr_hand if c != card]),
            -self._card_points(card),
        ))

        self._wopr_hand.remove(worst)
        self._discard_pile.append(worst)

        # Check for knock/gin
        deadwood_value = self._deadwood_value(self._wopr_hand)
        if deadwood_value == 0:
            return True  # Gin
        elif deadwood_value <= 10:
            return (self._rng or random).random() < 0.3  # Sometimes knock

        return False

    async def play(self) -> dict[str, Any]:
        """Play Gin Rummy."""
        await self.show_instructions()

        while self._player_score < self._target_score and self._wopr_score < self._target_score:
            self._deal_hands()
            await self.output(f"\nSCORE - YOU: {self._player_score}  WOPR: {self._wopr_score}\n")
            await self.output(f"TARGET: {self._target_score}\n\n")

            game_over = False
            player_turn = True

            while not game_over and len(self._deck) > 2:
                if player_turn:
                    action = await self._player_turn()
                    if action == "QUIT":
                        return {"result": GameResult.QUIT}
                    if action == "DISCARD":
                        player_turn = False
                        continue

                    game_over = True
                    deadwood, wopr_deadwood = self._knock_counts(self._player_hand, self._wopr_hand)
                    await self.output(f"\nYOU {'GIN' if deadwood == 0 else 'KNOCK'} WITH {deadwood}\n")
                    await self.output(f"WOPR HAS {wopr_deadwood} DEADWOOD\n")

                    if deadwood == 0:
                        points = wopr_deadwood + 25
                        self._player_score += points
                        await self.output(f"GIN! YOU SCORE {points}\n")
                    elif wopr_deadwood <= deadwood:
                        points = deadwood - wopr_deadwood + 25
                        self._wopr_score += points
                        await self.output(f"UNDERCUT! WOPR SCORES {points}\n")
                    else:
                        points = wopr_deadwood - deadwood
                        self._player_score += points
                        await self.output(f"YOU SCORE {points}\n")

                else:
                    # WOPR's turn
                    await self.output("\nWOPR'S TURN...\n")
                    knocked = self._wopr_turn()

                    if knocked:
                        game_over = True
                        wopr_deadwood, player_deadwood = self._knock_counts(self._wopr_hand, self._player_hand)

                        if wopr_deadwood == 0:
                            points = player_deadwood + 25
                            self._wopr_score += points
                            await self.output(f"WOPR GINS! SCORES {points}\n")
                        elif player_deadwood <= wopr_deadwood:
                            points = wopr_deadwood - player_deadwood + 25
                            self._player_score += points
                            await self.output(f"YOU UNDERCUT! SCORE {points}\n")
                        else:
                            points = player_deadwood - wopr_deadwood
                            self._wopr_score += points
                            await self.output(f"WOPR KNOCKS AND SCORES {points}\n")
                    else:
                        await self.output(f"WOPR DISCARDS [{self._card_str(self._discard_pile[-1])}]\n")
                        player_turn = True

            if not game_over:
                await self.output("\nDECK EXHAUSTED - NO SCORE\n")

        # Game complete
        if self._player_score >= self._target_score:
            await self.output(f"\nYOU WIN! {self._player_score} to {self._wopr_score}\n")
            return {"result": GameResult.WIN}
        else:
            await self.output(f"\nWOPR WINS! {self._wopr_score} to {self._player_score}\n")
            return {"result": GameResult.LOSE}
