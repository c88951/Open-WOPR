"""Check turn ownership using positions with known captures."""

import pytest

from wopr.games.base import GameResult
from wopr.games.board.checkers import Checkers


def square(name):
    return 8 - int(name[1]), ord(name[0]) - ord("A")


def position(*commands, **pieces):
    inputs = iter(commands)
    lines = []

    async def read():
        return next(inputs)

    async def output(text):
        lines.append(text)

    game = Checkers(output, read)
    if pieces:
        game._board = [[None] * 8 for _ in range(8)]
        for name, piece in pieces.items():
            row, col = square(name)
            game._board[row][col] = piece
    return game, lines


@pytest.mark.parametrize("move", ["A3B4", "a3b4", "a3-b4", " A3-B4 "])
async def test_checkers_opening(move):
    game, lines = position(move, "QUIT")
    assert (await game.play())["result"] == GameResult.QUIT
    assert game._board[4][1] == "r"
    assert "YOUR MOVE (e.g., A3B4)" in "".join(lines)
    assert "".join(lines).count("WOPR PLAYS:") == 1


async def test_capture_chain_wins_before_wopr_can_recapture():
    game, lines = position("A3C5", "c5-E7", A3="r", B4="b", D6="b")
    assert (await game.play())["result"] == GameResult.WIN
    assert game._count_pieces() == (1, 0)
    assert game._board[1][4] == "r"
    assert "JUMP AGAIN FROM C5 (C5E7)" in "".join(lines)
    assert "WOPR PLAYS:" not in "".join(lines)


async def test_cannot_switch_pieces_skip_a_capture_or_escape_with_board_or_help():
    game, lines = position(
        "A3C5", "HELP", "BOARD", "H2F4", "C5B6", "C5--E7", "Q",
        A3="r", H2="r", B4="b", D6="b", G3="b",
    )
    assert (await game.play())["result"] == GameResult.QUIT
    text = "".join(lines)
    assert text.count("ILLEGAL MOVE") == 2
    assert "INVALID FORMAT. JUMP AGAIN FROM C5" in text
    assert "WOPR PLAYS:" not in text
    assert game._board[3][2] == "r" and game._board[6][7] == "r"
    assert game._count_pieces() == (2, 2)


@pytest.mark.parametrize("destination", ["C7", "G7"])
async def test_player_chooses_between_follow_up_jumps(destination):
    game, lines = position("C3E5", "E5" + destination, "Q", C3="r", D4="b", D6="b", F6="b")
    await game.play()
    assert "C7 OR E5G7" in "".join(lines)
    row, col = square(destination)
    assert game._board[row][col] == "r"


async def test_wopr_finishes_both_jumps_before_returning_control():
    game, lines = position("C5D6", C5="r", B4="r", E7="b")
    assert (await game.play())["result"] == GameResult.LOSE
    assert game._board[5][0] == "b"
    assert [line.strip() for line in lines if line.startswith("WOPR PLAYS:")] == [
        "WOPR PLAYS: E7C5", "WOPR PLAYS: C5A3",
    ]


async def test_existing_king_can_reverse_direction_mid_chain():
    game, _ = position("A3-C5", "C5E3", A3="R", B4="b", D4="b")
    assert (await game.play())["result"] == GameResult.WIN
    assert game._board[5][4] == "R"


@pytest.mark.parametrize("piece,start,over,end,other,back", [
    ("r", "B6", "C7", "D8", "E7", "F6"),
    ("b", "B3", "C2", "D1", "E2", "F3"),
])
def test_new_king_waits_until_next_turn(piece, start, over, end, other, back):
    enemy = "b" if piece == "r" else "r"
    game, _ = position(**{start: piece, over: enemy, other: enemy})
    assert game._make_move(square(start), square(end), True) == []
    assert (square(end), square(back), True) in game._get_valid_moves(is_red=piece == "r")
