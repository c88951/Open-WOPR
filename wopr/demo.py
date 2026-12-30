"""Isolated game examples and playback shared by both input surfaces."""

from dataclasses import dataclass, field
from time import monotonic

import chess

from .games.board import Checkers, TicTacToe
from .games.board.checkers import move_name

STEP_SECONDS = 2.8


@dataclass(frozen=True)
class Frame:
    actor: str
    command: str
    body: str
    lesson: str
    board: chess.Board | None = None


@dataclass
class Demo:
    name: str
    frames: tuple[Frame, ...]
    index: int = 0
    paused: bool = False
    entry: str = ""
    deadline: float = field(default_factory=lambda: monotonic() + STEP_SECONDS)

    @property
    def frame(self) -> Frame:
        return self.frames[self.index]

    @property
    def done(self) -> bool:
        return self.index == len(self.frames) - 1

    @property
    def status(self) -> str:
        if self.done:
            return "COMPLETE"
        return "PAUSED" if self.paused else "PLAYING"

    @property
    def progress(self) -> str:
        return f"{self.index + 1:02} / {len(self.frames):02}"

    def tick(self) -> bool:
        """Advance at most once even after a slow frame or a sleeping computer."""
        if self.paused or self.done or monotonic() < self.deadline:
            return False
        self.index += 1
        self.deadline = monotonic() + STEP_SECONDS
        return True

    def control(self, key: str) -> bool:
        """Return True only on an explicit request to leave the example."""
        if key == "escape":
            return True
        if key == "enter":
            if self.entry:
                command, self.entry = self.entry, ""
                return command == "STOP"
            if self.done:
                return True
            self.paused = True
            self.index += 1
        elif key == "space" and not self.done:
            self.paused = not self.paused
            self.deadline = monotonic() + STEP_SECONDS
        elif key == "backspace":
            self.entry = self.entry[:-1]
        elif key == "tab" and self.entry and "STOP".startswith(self.entry):
            self.entry = "STOP"
        elif len(key) == 1 and key.isprintable() and len(self.entry) < 12:
            self.entry += key.upper()
        return False


def _tic_tac_toe():
    game = TicTacToe(None, None)
    yield Frame("SETUP", "X FIRST", game._render_board(), "Enter a row and a column. The center is 2,2.")
    moves = (
        ("2,2", "The center belongs to four possible lines."),
        ("1,1", "Take a corner to block one of the center diagonals."),
        ("1,3", "Two X marks now point toward the bottom left."),
        ("3,1", "Block the diagonal and threaten the left column."),
        ("2,1", "Block the left column. X now threatens the middle row."),
        ("2,3", "Close the middle row before X can finish it."),
        ("3,2", "The middle column needs just one more X."),
        ("1,2", "Block the last open threat."),
        ("3,3", "All nine squares are full. Neither player made a line. Draw."),
    )
    for turn, (command, lesson) in enumerate(moves):
        cell = int(command[0]) - 1, int(command[2]) - 1
        if game._check_winner() or cell not in game._get_empty_cells():
            raise ValueError("Invalid example square")
        actor = "XO"[turn % 2]
        game._board[cell[0]][cell[1]] = actor
        yield Frame(actor, command, game._render_board(), lesson)


def _chess():
    board = chess.Board()
    moves = (
        ("", "Watch how White brings the bishop and queen together against F7."),
        ("E2E4", "The pawn opens diagonals for the queen and bishop."),
        ("E7E5", "Black takes a share of the center."),
        ("F1C4", "The bishop now attacks F7, guarded only by the king."),
        ("B8C6", "The knight defends the pawn on E5."),
        ("D1H5", "The queen joins the attack on F7. Black must defend it."),
        ("G8F6", "The knight attacks the queen but leaves F7 exposed."),
        ("H5F7", "Checkmate. The bishop protects the queen on F7 and the king has no escape."),
    )
    for command, lesson in moves:
        actor = "WHITE" if board.turn else "BLACK"
        if command:
            board.push_uci(command.lower())
        rows = [f"{8 - rank}  {line}" for rank, line in enumerate(str(board).splitlines())]
        rows.append("   a b c d e f g h")
        yield Frame(actor if command else "SETUP", command or "WHITE FIRST",
                    "\n".join(rows), lesson, board.copy())


def _checkers():
    game = Checkers(None, None)
    game._board = [[None] * 8 for _ in range(8)]
    game._board[5][0] = "r"
    game._board[4][1] = game._board[2][3] = "b"
    game._board[0][7] = "B"

    def diagram():
        rows = ["    A  B  C  D  E  F  G  H"]
        for row, pieces in enumerate(game._board):
            rows.append(f"{8 - row}   " + "  ".join(piece or "·" for piece in pieces))
        return "\n".join(rows + ["", "r RED    b BLACK    R/B KING"])

    yield Frame("ENDGAME", "RED FIRST", diagram(), "Look for jumps first. Captures are compulsory.")
    chain = []
    red = True
    for command, lesson in (
        ("A3C5", "Jump over B4. Another jump is available from C5."),
        ("C5E7", "Finish the double jump with the same red piece."),
        ("H8G7", "The black king moves down one row on the diagonal."),
        ("E7D8", "Red reaches the far row. The capital R is a king."),
        ("G7F6", "Black moves into position beside the king's next square."),
        ("D8E7", "A king can move backwards. This move leaves it open to capture."),
        ("F6D8", "The black king jumps backwards over the last red piece. Black wins."),
    ):
        legal = chain or game._get_valid_moves(is_red=red)
        step = {move_name(move): move for move in legal}[command]
        chain = game._make_move(*step)
        yield Frame("RED" if red else "BLACK", command, diagram(), lesson)
        if not chain:
            red = not red


async def make_demo(name: str) -> Demo:
    """Only the game's name crosses from the live session into an example."""
    from . import demo_cards, demo_scenarios

    if name == "CHESS":
        return Demo(name, tuple(_chess()))
    if name == "TIC-TAC-TOE":
        return Demo(name, tuple(_tic_tac_toe()))
    if name == "CHECKERS":
        return Demo(name, tuple(_checkers()))
    deals = {"BLACK JACK": demo_cards.blackjack, "POKER": demo_cards.poker, "GIN RUMMY": demo_cards.gin}
    if name in deals:
        return Demo(name, tuple(await deals[name]()))
    if name in ("BRIDGE", "HEARTS"):
        return Demo(name, tuple(await demo_cards.tricks(name == "BRIDGE")))
    if name == "FALKEN'S MAZE":
        return Demo(name, tuple(await demo_scenarios.maze()))
    return Demo(name, tuple(await demo_scenarios.simulation(name)))
