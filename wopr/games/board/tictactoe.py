"""Tic-Tac-Toe game - critical for WOPR's learning sequence."""

import asyncio
import random
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from functools import cache
from typing import Any

from ..base import BaseGame, GameResult

LINES = ((0, 1, 2), (3, 4, 5), (6, 7, 8), (0, 3, 6), (1, 4, 7), (2, 5, 8),
         (0, 4, 8), (2, 4, 6))


def outcome(board: str) -> str | None:
    for a, b, c in LINES:
        if board[a] == board[b] == board[c] != " ":
            return board[a]
    return None if " " in board else "DRAW"


class TicTacToe(BaseGame):
    """Tic-Tac-Toe game."""

    NAME = "TIC-TAC-TOE"
    DESCRIPTION = "The classic game of X's and O's"
    INSTRUCTIONS = """
TIC-TAC-TOE

Place your mark (X) by entering coordinates (1-3, 1-3).
Example: 1,1 for top-left, 2,2 for center

Win by getting three in a row horizontally, vertically, or diagonally.
"""

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self._board = [[" " for _ in range(3)] for _ in range(3)]
        self._player = "X"
        self._computer = "O"

    def _render_board(self) -> str:
        """Render the tic-tac-toe board with larger cells."""
        lines = []
        lines.append("")
        lines.append("          1         2         3")
        lines.append("     ┌─────────┬─────────┬─────────┐")
        for i, row in enumerate(self._board):
            # Top padding
            lines.append("     │         │         │         │")
            # Middle row with X or O
            lines.append(f"  {i + 1}  │    {row[0]}    │    {row[1]}    │    {row[2]}    │")
            # Bottom padding
            lines.append("     │         │         │         │")
            if i < 2:
                lines.append("     ├─────────┼─────────┼─────────┤")
        lines.append("     └─────────┴─────────┴─────────┘")
        lines.append("")
        return "\n".join(lines)

    def _check_winner(self) -> str | None:
        """Check if there's a winner. Returns 'X', 'O', 'DRAW', or None."""
        return outcome("".join("".join(row) for row in self._board))

    def _get_empty_cells(self) -> list[tuple[int, int]]:
        """Get list of empty cells."""
        return [
            (r, c)
            for r in range(3)
            for c in range(3)
            if self._board[r][c] == " "
        ]

    def _minimax(self, is_maximizing: bool, depth: int = 0) -> tuple[int, tuple[int, int] | None]:
        """Minimax algorithm for optimal play."""
        winner = self._check_winner()
        if winner == self._computer:
            return 10 - depth, None
        if winner == self._player:
            return depth - 10, None
        if winner == "DRAW":
            return 0, None

        empty = self._get_empty_cells()
        if not empty:
            return 0, None

        best_move = None
        if is_maximizing:
            best_score = -100
            for r, c in empty:
                self._board[r][c] = self._computer
                score, _ = self._minimax(False, depth + 1)
                self._board[r][c] = " "
                if score > best_score:
                    best_score = score
                    best_move = (r, c)
        else:
            best_score = 100
            for r, c in empty:
                self._board[r][c] = self._player
                score, _ = self._minimax(True, depth + 1)
                self._board[r][c] = " "
                if score < best_score:
                    best_score = score
                    best_move = (r, c)

        return best_score, best_move

    def _computer_move(self) -> tuple[int, int]:
        """Make the optimal computer move."""
        _, move = self._minimax(True)
        if move:
            return move
        # Fallback to random if something goes wrong
        empty = self._get_empty_cells()
        return random.choice(empty) if empty else (0, 0)

    async def play(self) -> dict[str, Any]:
        """Play the game."""
        await self.show_instructions()
        self._running = True

        while self._running:
            # Show board
            await self.output(self._render_board() + "\n")

            # Check for game end
            winner = self._check_winner()
            if winner:
                if winner == "DRAW":
                    await self.output("\nDRAW - NO WINNER\n")
                    return {"result": GameResult.DRAW}
                elif winner == self._player:
                    await self.output("\nYOU WIN\n")
                    return {"result": GameResult.WIN}
                else:
                    await self.output("\nWOPR WINS\n")
                    return {"result": GameResult.LOSE}

            # Player move
            await self.output("\nYOUR MOVE (row,col or Q to quit): ")
            move_str = await self._input()

            if move_str.upper() in {"Q", "QUIT"}:
                return {"result": GameResult.QUIT}

            try:
                parts = move_str.replace(" ", ",").split(",")
                row, col = int(parts[0]) - 1, int(parts[1]) - 1
                if not (0 <= row < 3 and 0 <= col < 3):
                    await self.output("INVALID POSITION\n")
                    continue
                if self._board[row][col] != " ":
                    await self.output("POSITION OCCUPIED\n")
                    continue
            except (ValueError, IndexError):
                await self.output("INVALID INPUT - USE FORMAT: row,col\n")
                continue

            self._board[row][col] = self._player

            # Check if player won
            if self._check_winner():
                continue

            # Computer move
            comp_r, comp_c = self._computer_move()
            self._board[comp_r][comp_c] = self._computer
            await self.output(f"\nWOPR PLAYS: {comp_r + 1},{comp_c + 1}\n")

        return {"result": GameResult.QUIT}


@dataclass(frozen=True)
class Analysis:
    games: int
    result: str
    path: tuple[str, ...]


@cache
def analyze(board: str = " " * 9) -> Analysis:
    """Count legal continuations and keep one optimal line of play."""
    result = outcome(board)
    if result:
        return Analysis(1, result, (board,))
    turn = "X" if board.count("X") == board.count("O") else "O"
    replies = [analyze(board[:i] + turn + board[i + 1:])
               for i, square in enumerate(board) if square == " "]
    best = max(replies, key=lambda move: (move.result == turn, move.result == "DRAW"))
    # Count each move order, even when two orders reach the same cached position.
    return Analysis(sum(move.games for move in replies), best.result, (board, *best.path))


class TicTacToeLearning:
    """Compare all nine openings and replay the optimal replies."""

    def __init__(self, output_callback: Callable[[str], Awaitable[None]], replay=None):
        self._output = output_callback
        self._replay = replay

    async def run_demonstration(self) -> None:
        await self._output("\nANALYZING TIC-TAC-TOE...\n\n")
        total = 0
        for opening in range(9):
            line = analyze(" " * opening + "X" + " " * (8 - opening))
            pace = .68 ** opening
            if self._replay:
                for board in line.path:
                    self._replay(opening, board, total)
                    await asyncio.sleep(.18 * pace)
            total += line.games
            if self._replay:
                self._replay(opening, line.path[-1], total)
            await self._output(f"  OPENING {opening + 1}    {line.games:6,} GAMES    {line.result}\n")
            await asyncio.sleep((.25 if self._replay else .75) * pace)
        # Leave all nine boards and the final count on screen for a beat.
        await asyncio.sleep(1.2)
        result = analyze().result
        if self._replay:
            self._replay(None, "", total)
        await self._output(f"\nTOTAL GAMES ANALYZED: {total:,}\n")
        await self._output(f"OPTIMAL PLAY RESULTS IN: {result}\n")
        winner = "NONE" if result == "DRAW" else result
        await self._output(f"POSSIBLE WINNER WITH OPTIMAL PLAY: {winner}\n\n")
        await asyncio.sleep(1.0)
