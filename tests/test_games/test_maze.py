"""Tests for Falken's Maze."""

from itertools import pairwise

import pytest

from wopr.games.base import GameResult
from wopr.games.maze import FalkensMaze, MazeSolver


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


@pytest.mark.asyncio
async def test_maze_quit():
    """Test quitting the maze."""
    io = MockIO(["Q"])

    game = FalkensMaze(io.output_callback, io.input_callback)
    result = await game.play()

    assert result["result"] == GameResult.QUIT


@pytest.mark.asyncio
async def test_maze_generation():
    """Test maze generation creates valid maze."""
    io = MockIO(["Q"])

    game = FalkensMaze(io.output_callback, io.input_callback, width=11, height=11)
    game._generate_maze()

    # Check maze dimensions
    assert len(game._maze) == 11
    assert len(game._maze[0]) == 11

    # Check start and exit are empty
    assert game._maze[1][1] == " "
    assert game._maze[game._height - 2][game._width - 2] == " "


@pytest.mark.asyncio
async def test_maze_movement():
    io = MockIO(["A", "W", "W", "D", "Q"])
    game = FalkensMaze(io.output_callback, io.input_callback, width=5, height=5)

    def open_maze():
        game._maze = [list(row) for row in ("█████", "█   █", "█   █", "█   █", "█████")]
        game._player_pos = (2, 2)
        game._exit_pos = (3, 3)

    game._generate_maze = open_maze
    assert (await game.play())["result"] == GameResult.QUIT
    assert game._player_pos == (2, 1) and game._moves == 3
    assert io.get_output().count("BLOCKED!") == 1


def test_maze_solver():
    """Test the maze solver utility."""
    # Create a simple solvable maze
    maze = [
        ["█", "█", "█", "█", "█"],
        ["█", " ", " ", " ", "█"],
        ["█", "█", "█", " ", "█"],
        ["█", " ", " ", " ", "█"],
        ["█", "█", "█", "█", "█"],
    ]

    path = MazeSolver.solve(maze, (1, 1), (3, 3))

    assert path is not None
    assert path[0] == (1, 1)  # Start
    assert path[-1] == (3, 3)  # End


def test_maze_solver_unsolvable():
    """Test maze solver with unsolvable maze."""
    # Create an unsolvable maze
    maze = [
        ["█", "█", "█", "█", "█"],
        ["█", " ", "█", " ", "█"],
        ["█", "█", "█", "█", "█"],
        ["█", " ", "█", " ", "█"],
        ["█", "█", "█", "█", "█"],
    ]

    path = MazeSolver.solve(maze, (1, 1), (3, 3))

    assert path is None


async def test_complete_generated_maze():
    io = MockIO([])
    game = FalkensMaze(io.output_callback, io.input_callback)
    game._generate_maze()
    path = MazeSolver.solve(game._maze, game._player_pos, game._exit_pos)
    assert path
    commands = {(1, 0): "D", (-1, 0): "A", (0, 1): "S", (0, -1): "W"}
    io.inputs = [commands[x2 - x, y2 - y] for (x, y), (x2, y2) in pairwise(path)]
    game._generate_maze = lambda: None
    assert await game.play() == {"result": GameResult.WIN, "moves": len(path) - 1}
    assert "MAZE COMPLETED" in io.get_output()


def test_maze_can_move():
    """Test movement validation."""
    game = FalkensMaze(lambda x: None, lambda: "", width=5, height=5)
    game._maze = [
        ["█", "█", "█", "█", "█"],
        ["█", " ", " ", " ", "█"],
        ["█", "█", "█", " ", "█"],
        ["█", " ", " ", " ", "█"],
        ["█", "█", "█", "█", "█"],
    ]

    # Can move to empty space
    assert game._can_move(1, 1) is True
    assert game._can_move(2, 1) is True

    # Cannot move to wall
    assert game._can_move(0, 0) is False
    assert game._can_move(2, 2) is False

    # Cannot move outside bounds
    assert game._can_move(-1, 0) is False
    assert game._can_move(10, 10) is False
