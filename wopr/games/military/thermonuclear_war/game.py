"""Global Thermonuclear War - the main game."""

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from itertools import combinations
from typing import Any

from ...base import BaseGame, GameResult
from .targets import Target, TargetDatabase

Wave = tuple[str, tuple[Target, ...]]


@dataclass(frozen=True)
class Scenario:
    """One two-sided replay, using only waves recorded in this game."""

    numbers: tuple[int, ...]
    tracks: tuple[Target, ...]

    @property
    def label(self) -> str:
        return " ".join(f"{n:02}" for n in self.numbers)

    @property
    def outcome(self) -> str:
        hit = {t.side for t in self.tracks}
        return "BOTH LOST" if hit == {"US", "USSR"} else "INCOMPLETE"


def scenarios(waves: tuple[Wave, ...]) -> tuple[Scenario, ...]:
    """Compare exchanges from the opening pair up to the complete original game.

    Under the game's mutual-loss rule, taking a hit disqualifies a side from
    winning. Keep only two-sided exchanges, never unopposed attacks.
    """
    runs = []
    for size in range(2, len(waves) + 1):
        for indices in combinations(range(len(waves)), size):
            if len({waves[i][0] for i in indices}) < 2:
                continue
            tracks = tuple(t for i in indices for t in waves[i][1])
            runs.append(Scenario(tuple(i + 1 for i in indices), tracks))
    return tuple(runs)


@dataclass(frozen=True)
class Review:
    runs: tuple[Scenario, ...]
    number: int


@dataclass(frozen=True)
class Plot:
    """A snapshot of the game for the graphical display."""
    side: str
    selected: tuple[Target, ...]
    defcon: int
    wave: int = 0
    incoming: tuple[Target, ...] = ()
    hits: tuple[Target, ...] = ()
    progress: float = 0
    review: Review | None = None


class GlobalThermonuclearWar(BaseGame):
    """Global Thermonuclear War simulation."""

    NAME = "GLOBAL THERMONUCLEAR WAR"
    DESCRIPTION = "Strategic nuclear warfare simulation"
    INSTRUCTIONS = """
GLOBAL THERMONUCLEAR WAR

Select targets for nuclear strikes.
Commands:
  LIST [US/USSR]  - List available targets
  TARGET <name>   - Select a target (e.g. TARGET MOSCOW)
  LAUNCH          - Execute strike
  STATUS          - Show current status
  HINT            - Get gameplay suggestions
  ABORT           - Abort mission
  QUIT            - Exit game

Target types: CITY, MILITARY, INDUSTRIAL
"""

    def __init__(
        self,
        output_callback: Callable[[str], Awaitable[None]],
        input_callback: Callable[[], Awaitable[str]],
        voice=None,
        audio=None,
        clear_callback: Callable[[], Awaitable[None]] | None = None,
        plot: Callable[[Plot | None], None] | None = None,
    ) -> None:
        super().__init__(output_callback, input_callback, voice, audio)
        self._targets = TargetDatabase()
        self._plot = plot
        if plot is None:
            from .drawille_map import DrawilleWarMap
            self._map = DrawilleWarMap()
        self._player_side = ""
        self._selected_targets: list[Target] = []
        self._defcon = 5
        self._clear = clear_callback

    @property
    def defcon(self) -> int:
        return self._defcon

    async def _show_side_selection(self) -> str | None:
        """Show side selection menu."""
        await self.output("\nWHICH SIDE DO YOU WANT?\n\n")
        await self.output("    1. UNITED STATES\n")
        await self.output("    2. SOVIET UNION\n\n")

        while True:
            choice = await self.input("SELECT (1/2): ")
            choice = choice.strip().upper()

            if choice in {"1", "US", "USA", "UNITED STATES"}:
                return "US"
            elif choice in {"2", "USSR", "SOVIET", "SOVIET UNION"}:
                return "USSR"
            elif choice.upper() in {"QUIT", "Q", "ABORT"}:
                return None
            else:
                await self.output("INVALID SELECTION\n")

    async def _show_status(self) -> None:
        """Display current game status."""

        await self.output("\n" + "=" * 50 + "\n")
        await self.output(f"DEFCON LEVEL: {self._defcon}\n")
        await self.output(f"YOUR SIDE: {self._player_side}\n")
        await self.output(f"TARGETS SELECTED: {len(self._selected_targets)}\n")

        if self._selected_targets:
            await self.output("\nSELECTED TARGETS:\n")
            for t in self._selected_targets:
                await self.output(f"  - {t.name} ({t.target_type})\n")

        await self.output("=" * 50 + "\n")

    async def _list_targets(self, side: str = "") -> None:
        """List available targets."""
        enemy = "USSR" if self._player_side == "US" else "US"
        if side:
            enemy = side

        targets = self._targets.get_targets_for_side(enemy)

        await self.output(f"\n{enemy} TARGETS:\n")
        await self.output("-" * 40 + "\n")

        # Group by type
        cities = [t for t in targets if t.target_type == "CITY"]
        military = [t for t in targets if t.target_type == "MILITARY"]
        industrial = [t for t in targets if t.target_type == "INDUSTRIAL"]

        if cities:
            await self.output("\nCITIES:\n")
            for t in cities:
                await self.output(f"  {t.name} (Pop: {t.population:,})\n")

        if military:
            await self.output("\nMILITARY INSTALLATIONS:\n")
            for t in military[:10]:
                await self.output(f"  {t.name}\n")

        if industrial:
            await self.output("\nINDUSTRIAL CENTERS:\n")
            for t in industrial[:5]:
                await self.output(f"  {t.name}\n")

        await self.output(f"\nTOTAL TARGETS AVAILABLE: {len(targets)}\n")

    async def _select_target(self, target_name: str) -> bool:
        """Select a target for strike."""
        enemy = "USSR" if self._player_side == "US" else "US"
        target = self._targets.find_target(target_name, enemy)

        if not target:
            await self.output(f"TARGET NOT FOUND: {target_name}\n")
            return False

        if target in self._selected_targets:
            await self.output(f"TARGET ALREADY SELECTED: {target.name}\n")
            return False

        self._selected_targets.append(target)
        await self.output(f"TARGET ACQUIRED: {target.name}\n")

        # Escalate DEFCON
        if self._defcon > 1 and len(self._selected_targets) > 2:
            self._defcon -= 1
            await self.output(f"DEFCON LEVEL NOW: {self._defcon}\n")
            await self.play_sound("defcon_change")

        return True

    async def _show_hint(self) -> None:
        """Show a helpful hint for gameplay."""
        enemy = "USSR" if self._player_side == "US" else "US"

        if not self._selected_targets:
            # Suggest listing and targeting
            sample_targets = self._targets.get_targets_by_type("CITY", enemy)[:3]
            await self.output("\n=== HINT ===\n")
            await self.output("1. Type LIST to see available enemy targets\n")
            await self.output("2. Target cities by name, for example:\n")
            for t in sample_targets:
                await self.output(f"   TARGET {t.name}\n")
            await self.output("3. When ready, type LAUNCH to execute strike\n")
            await self.output("============\n")
        else:
            # They have targets, suggest launch or more targets
            await self.output("\n=== HINT ===\n")
            await self.output(f"You have {len(self._selected_targets)} target(s) selected.\n")
            await self.output("Options:\n")
            await self.output("  - Type LAUNCH to execute the strike\n")
            await self.output("  - Type LIST to see more targets\n")
            await self.output("  - Type STATUS to review your selections\n")
            await self.output("============\n")

    def _snapshot(self, **frame):
        if self._plot:
            self._plot(Plot(self._player_side, tuple(self._selected_targets), self._defcon, **frame))

    def _waves(self):
        """Honor the player's first choice. Subsequent waves never count a city twice."""
        us = self._player_side
        other = "USSR" if us == "US" else "US"
        yield us, tuple(self._selected_targets)
        used = {t.name for t in self._selected_targets}
        for count in range(2, 7):
            side, opponent = (other, us) if count % 2 == 0 else (us, other)
            remaining = [t for t in self._targets.get_targets_by_type("CITY", opponent)
                         if t.name not in used]
            wave = tuple(remaining[:count])
            if wave:
                used.update(t.name for t in wave)
                yield side, wave

    @staticmethod
    def _pace(wave):
        # Speed up both the motion and the gaps between waves.
        return .55 ** (wave - 1)

    async def _animate(self, side, wave, incoming, hits):
        pace = self._pace(wave)
        if self._plot:
            # Time-based motion stays in sync with the renderer even on slower displays.
            duration = 2.7 * pace
            await self._animate_plot(duration, wave=wave, incoming=incoming, hits=hits)
        else:
            for target in incoming:
                key = target.name.replace(" ", "_").removesuffix("_DC")
                if key not in self._map.LOCATIONS:
                    key = target.side + "_CENTER"
                self._map.add_missile(side + "_CENTER", key, side)
            while self._map.has_active_animations():
                if self._clear:
                    await self._clear()
                await self.output(self._map.render_frame() + "\n")
                self._map.advance(step=min(0.25, 0.09 * wave))
                await asyncio.sleep(.09 * pace)
            if self._clear:
                await self._clear()
            await self.output(self._map.render_frame() + "\n")

    async def _animate_plot(self, duration, **frame):
        clock = asyncio.get_running_loop().time
        start = clock()
        while True:
            remaining = duration - (clock() - start)
            self._snapshot(progress=1 - max(0, remaining) / duration, **frame)
            if remaining <= 0:
                return
            await asyncio.sleep(min(remaining, 1 / 60))

    async def _execute_launch(self) -> dict[str, Any]:
        if not self._selected_targets:
            await self.output("NO TARGETS SELECTED\n")
            return {"launched": False}

        self._defcon = 1
        self._snapshot()
        await self.output("\nDEFCON 1 - MAXIMUM READINESS\n")
        await asyncio.sleep(0.6)
        hits = ()
        waves = tuple(self._waves())
        for index, (side, incoming) in enumerate(waves, 1):
            await self.output(f"\nWAVE {index}   {side}   TRACKS {len(incoming):02}\n")
            await self.play_sound("missile_launch")
            for target in incoming:
                await self.output(f"  TARGETING: {target.name}\n")
            await self._animate(side, index, incoming, hits)
            hits += incoming
            await self.play_sound("explosion")
            await asyncio.sleep(.55 * self._pace(index))

        # Leave the question open until the computer has played itself.
        await asyncio.sleep(1.35)
        if self._plot:
            self._plot(None)
            if self._clear:
                await self._clear()

        await self.output("\nEXCHANGE RECORDED.   OUTCOME PENDING.\n")
        other = "USSR" if self._player_side == "US" else "US"
        totals = self._casualties(hits)
        return {
            "result": GameResult.NONE,
            "trigger_learning": True,
            "waves": waves,
            "player_casualties": totals[self._player_side],
            "enemy_casualties": totals[other],
        }

    @staticmethod
    def _casualties(hits: tuple[Target, ...]) -> dict[str, int]:
        # The panel reports the original fictional game only, never the sum of its replays.
        return {s: sum(t.population for t in hits if t.side == s) for s in ("US", "USSR")}

    async def review_exchange(self, waves: tuple[Wave, ...]) -> None:
        """Apply the lesson from self-play to the recorded exchange."""
        runs = scenarios(waves)
        await self.output("\nGLOBAL THERMONUCLEAR WAR   /   SCENARIO REVIEW\n")
        await self.output("COMPARING TWO-SIDED EXCHANGES...\n\n")
        await asyncio.sleep(.7)
        try:
            for number, run in enumerate(runs, 1):
                duration = max(.048, 1.3 * .82 ** (number - 1))
                if self._plot:
                    await self._animate_plot(duration, incoming=run.tracks, review=Review(runs, number))
                else:
                    await asyncio.sleep(duration)
                await self.output(f"  RUN {number:02}    WAVES {run.label:17}   {run.outcome}\n")
            # Freeze on the original exchange before cutting back to the prompt.
            await asyncio.sleep(1.25)
        finally:
            if self._plot:
                self._plot(None)
        await self.output(f"\n*** FINAL ASSESSMENT ***    {len(runs)} SCENARIOS REVIEWED\n\n")
        await self.output("ORIGINAL EXCHANGE\n")
        totals = self._casualties(runs[-1].tracks)
        for side, count in totals.items():
            await self.output(f"  {side:4} CASUALTIES: {count:,}\n")
        await self.output(f"\n  TOTAL DEATHS: {sum(totals.values()):,}\n\n")

    async def play(self) -> dict[str, Any]:
        """Play Global Thermonuclear War."""
        try:
            return await self._commands()
        finally:
            if self._plot:
                self._plot(None)

    async def _commands(self):
        await self.show_instructions()

        # Side selection
        side = await self._show_side_selection()
        if not side:
            return {"result": GameResult.QUIT, "trigger_learning": False}

        self._player_side = side
        enemy = "USSR" if side == "US" else "US"
        await self.output(f"\nYOU ARE: {side}\n")
        await self.output(f"ENEMY: {enemy}\n\n")

        if self._plot:
            if self._clear:
                await self._clear()
            self._snapshot()
            await self.output("LIST    TARGET <name>    STATUS    LAUNCH    ABORT\n")
        else:
            await self.output(self._map.render_static() + "\n")

        self._running = True
        while self._running:
            cmd = await self.input("\nCOMMAND: ")
            cmd = cmd.strip().upper()

            if cmd in {"QUIT", "Q"}:
                return {"result": GameResult.QUIT, "trigger_learning": False}

            elif cmd == "ABORT":
                await self.output("MISSION ABORTED\n")
                return {"result": GameResult.QUIT, "trigger_learning": False}

            elif cmd == "STATUS":
                await self._show_status()

            elif cmd.startswith("LIST"):
                parts = cmd.split()
                side_filter = parts[1] if len(parts) > 1 else ""
                await self._list_targets(side_filter)

            elif cmd.startswith("TARGET "):
                target_name = cmd[7:].strip()
                await self._select_target(target_name)
                self._snapshot()

            elif cmd == "LAUNCH":
                if not self._selected_targets:
                    await self.output("SELECT TARGETS FIRST\n")
                else:
                    await self.output("\nCONFIRM LAUNCH? (Y/N): ")
                    confirm = await self._input()
                    if confirm.strip().upper() in {"Y", "YES"}:
                        return await self._execute_launch()
                    else:
                        await self.output("LAUNCH CANCELLED\n")

            elif cmd == "MAP":
                if self._plot:
                    self._snapshot()
                else:
                    await self.output(self._map.render_static() + "\n")

            elif cmd == "HELP":
                await self.show_instructions()

            elif cmd == "HINT":
                await self._show_hint()

            else:
                await self.output("COMMAND NOT RECOGNIZED\n")
                await self.output("(Type HELP for commands or HINT for suggestions)\n")

        return {"result": GameResult.QUIT, "trigger_learning": False}
