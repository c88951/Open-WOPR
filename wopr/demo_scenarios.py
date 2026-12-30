"""Bounded runs of the existing maze and fictional simulations."""

import random
from itertools import pairwise

from .demo import Frame
from .games.base import GameResult
from .games.maze import FalkensMaze, MazeSolver
from .games.military.simulations import MilitarySimulation
from .games.military.thermonuclear_war import GlobalThermonuclearWar
from .games.military.thermonuclear_war.targets import Target


async def maze():
    frames = []
    route = []
    directions = {(1, 0): "RIGHT", (-1, 0): "LEFT", (0, 1): "DOWN", (0, -1): "UP"}

    async def write(text):
        if "BLOCKED!" in text:
            raise ValueError("Blocked example route")

    async def read():
        if not route:
            path = MazeSolver.solve(game._maze, game._player_pos, game._exit_pos)
            route.extend(directions[x2 - x1, y2 - y1] for (x1, y1), (x2, y2) in pairwise(path))
            frames.append(Frame("START", "FIND E", game._render_maze(), "Follow the @ marker from the top left to the exit."))
        else:
            previous = route[game._moves - 1]
            note = ("Turn at this junction." if previous != route[game._moves] else
                    "Each command moves the marker one square along the passage.")
            frames.append(Frame("PLAYER", previous, game._render_maze(), note))
        return route[game._moves]

    game = FalkensMaze(write, read, width=9, height=7, rng=random.Random(42))
    result = await game.play()
    if result["result"] != GameResult.WIN or game._moves != len(route):
        raise ValueError("Incomplete example route")
    frames.append(Frame("PLAYER", route[-1], game._render_maze(), f"Exit reached in {game._moves} moves."))
    return frames


SCRIPTS = {
    "energy": (
        ("1", "Climbing spends 20 energy. Watch the altitude counter rise."),
        ("2", "Diving restores energy up to the 100 percent limit."),
        ("3", "Turning costs 15 energy. Compare the gauges after the turn."),
    ),
    "hearts_minds": (
        ("2", "Aid uses 25 resources. The support meter changes each month."),
        ("1", "Patrol costs ten resources. Compare the new total with the last month."),
        ("2", "The goal is 80 percent support. This example ends after three months."),
    ),
    "maneuver": (
        ("3", "Defending uses one tank. Check both counters after the turn."),
        ("4", "The game gives you two artillery charges. One remains."),
        ("1", "The objective counter tracks progress independently of the unit counters."),
    ),
    "strike": (
        ("2", "The second option uses one of eight sorties."),
        ("3", "The third option costs two sorties, even on a miss."),
        ("1", "Check the remaining sorties and the score after each choice."),
    ),
    "campaign": (
        ("C", "Select the center bar first. The game asks how many reserves to use."),
        ("10", "Ten points are added before the daily changes to all three bars."),
        ("N", "Selecting a bar alone does not spend reserves."),
        ("CANCEL", "Cancel returns to the same day and restores the choice of front."),
    ),
    "ethical": (
        ("3", "The first decision opens a diplomatic channel."),
        ("3", "The next choice seeks a ceasefire. The game records both scores."),
        ("1", "The final assessment reflects the three decisions in this fictional scenario."),
    ),
    "global": (
        ("1", "The number selects a side for this practice session."),
        ("LIST", "This practice list contains one fictional location."),
        ("TARGET DEMO CITY", "Use the name as it appears in the list."),
        ("STATUS", "Review the example selection and its status."),
        ("LAUNCH", "The game asks for confirmation. This example always cancels."),
        ("N", "Answer N to cancel. No exchange takes place."),
        ("ABORT", "Abort ends the practice session and leaves the story unchanged."),
    ),
}


async def simulation(name: str):
    global_game = name == GlobalThermonuclearWar.NAME
    mode = "global" if global_game else MilitarySimulation.GAMES[name]["mechanics"]
    script = SCRIPTS[mode]
    frames = []
    output = []

    async def write(text):
        output.append(text)

    def record():
        lines = [line.strip() for line in "".join(output).splitlines()]
        output.clear()
        lines = [line for line in lines if line and not line.startswith(("─", "═", "==="))]
        if not frames and global_game:
            lines = lines[lines.index("WHICH SIDE DO YOU WANT?"):]
        if not frames:
            frames.append(Frame("SETUP", "START", "\n".join(lines), "Read the options, then watch the highlighted command and the result."))
        else:
            command, note = script[len(frames) - 1]
            frames.append(Frame("OPERATOR", command, "\n".join(lines), note))

    async def read():
        record()
        if len(frames) > len(script):
            return "QUIT"
        return script[len(frames) - 1][0]

    if global_game:
        game = GlobalThermonuclearWar(write, read, plot=lambda _: None)
        game._targets._targets = [Target("DEMO CITY", "USSR", "CITY", 0, 0)]
    else:
        game = MilitarySimulation(name, write, read, rng=random.Random(42), intro_delay=0)
    result = await game.play()
    if result.get("trigger_learning"):
        raise ValueError("Example must stay out of the story")
    if len(frames) <= len(script):
        record()
    return frames
