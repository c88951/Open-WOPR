"""WOPR dialogue system."""

import asyncio
import random
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import ClassVar

from ..games import GAME_LIST as GAMES


@dataclass
class DialogueLine:
    """A line of WOPR dialogue."""
    text: str
    voice_key: str | None = None
    delay_after: float = 0.5
    typing_speed: int = 30


class WOPRDialogue:
    """Manages WOPR's dialogue and responses."""

    # Standard WOPR responses
    RESPONSES: ClassVar[dict[str, DialogueLine]] = {
        "greeting": DialogueLine(
            text="GREETINGS PROFESSOR FALKEN.",
            voice_key="greeting",
            delay_after=1.0
        ),
        "play_game": DialogueLine(
            text="SHALL WE PLAY A GAME?",
            voice_key="play_game",
            delay_after=1.0
        ),
        "prefer_chess": DialogueLine(
            text="WOULDN'T YOU PREFER A GOOD GAME OF CHESS?",
            voice_key="prefer_chess",
            delay_after=0.5
        ),
        "fine": DialogueLine(
            text="FINE.",
            voice_key="fine",
            delay_after=0.5
        ),
        "which_side": DialogueLine(
            text="WHICH SIDE DO YOU WANT?\n\n    1. UNITED STATES\n    2. SOVIET UNION",
            voice_key="which_side",
            delay_after=0.5
        ),
        "strange_game": DialogueLine(
            text="A STRANGE GAME.",
            voice_key="strange_game",
            delay_after=1.5
        ),
        "winning_move": DialogueLine(
            text="THE ONLY WINNING MOVE IS NOT TO PLAY.",
            voice_key="only_winning_move",
            delay_after=1.5
        ),
        "nice_chess": DialogueLine(
            text="HOW ABOUT A NICE GAME OF CHESS?",
            voice_key="nice_chess",
            delay_after=1.0
        ),
        "winner_none": DialogueLine(
            text="WINNER: NONE",
            voice_key="winner_none",
            delay_after=2.0
        ),
    }

    # Game list
    GAME_LIST = GAMES

    # Command patterns
    CHESS_SUGGEST_GAMES: ClassVar[set[str]] = {
        "GLOBAL THERMONUCLEAR WAR",
        "FIGHTER COMBAT",
        "GUERRILLA ENGAGEMENT",
        "DESERT WARFARE",
        "AIR-TO-GROUND ACTIONS",
        "THEATERWIDE TACTICAL WARFARE",
        "THEATERWIDE BIOTOXIC AND CHEMICAL WARFARE",
    }

    def __init__(
        self,
        output_callback: Callable[[str], Awaitable[None]] | None = None,
        voice_synthesizer=None,
        typing_speed: int = 30
    ) -> None:
        """Initialize dialogue system.

        Args:
            output_callback: Async function for output
            voice_synthesizer: Optional VoiceSynthesizer
            typing_speed: Characters per second for typing effect
        """
        self._output = output_callback
        self._voice = voice_synthesizer
        self._typing_speed = typing_speed
        self.listing_games = False

    async def _display(self, text: str, typing: bool = True) -> None:
        """Display text with optional typing effect."""
        if not self._output:
            return

        if typing and self._typing_speed > 0:
            delay = 1.0 / self._typing_speed
            for char in text:
                await self._output(char)
                await asyncio.sleep(delay)
        else:
            await self._output(text)

    async def say(self, key: str) -> None:
        """Say a predefined dialogue line."""
        if key not in self.RESPONSES:
            return

        line = self.RESPONSES[key]

        async def show_line():
            await self._display(line.text + "\n")
            await asyncio.sleep(line.delay_after)

        if self._voice and line.voice_key:
            await asyncio.gather(show_line(), self._voice.speak_phrase(line.voice_key))
        else:
            await show_line()

    async def show_game_list(self, *, immediate: bool = False) -> None:
        """Keep the initial reveal, but return to the menu without a delay."""
        lines = ["GAMES    /    MENU  RETURN    HELP  COMMANDS\n"]
        lines.extend(f"  {i:2}. {game}\n" for i, game in enumerate(self.GAME_LIST, 1))
        lines.append("SELECT A GAME BY NUMBER OR NAME: ")
        if immediate:
            await self._display("".join(lines), typing=False)
            return
        self.listing_games = True
        try:
            await self._display(lines[0], typing=False)
            for line in lines[1:-1]:
                await self._display(line, typing=False)
                await asyncio.sleep(0.05)
            await self._display(lines[-1], typing=False)
        finally:
            self.listing_games = False

    @staticmethod
    def _name_key(name: str) -> str:
        """Match titles with or without spaces, hyphens and apostrophes."""
        return "".join(name.upper().split()).translate(str.maketrans("", "", "'’-"))

    def game_matches(self, user_input: str, *, titles_only: bool = False) -> tuple[str, ...]:
        """Resolve menu numbers, titles and shortcuts without guessing between games."""
        prefix = " ".join(user_input.upper().split())
        key = self._name_key(prefix)
        if not key:
            return ()
        if prefix.isascii() and prefix.isdecimal() and len(prefix) <= 2:
            number = int(prefix)
            if 1 <= number <= len(self.GAME_LIST):
                return (self.GAME_LIST[number - 1],)

        titles = (*self.GAME_LIST, "TIC-TAC-TOE")
        names = tuple(name for name in titles if self._name_key(name).startswith(key))
        if names or titles_only or len(key) < 2:
            return names

        # Common abbreviations and misspellings
        abbreviations = {
            # Global Thermonuclear War
            "GTW": "GLOBAL THERMONUCLEAR WAR",
            "THERMONUCLEAR": "GLOBAL THERMONUCLEAR WAR",
            "NUKE": "GLOBAL THERMONUCLEAR WAR",
            "WAR": "GLOBAL THERMONUCLEAR WAR",
            "NUCLEAR": "GLOBAL THERMONUCLEAR WAR",
            "NUKES": "GLOBAL THERMONUCLEAR WAR",
            # Tic-Tac-Toe (for learning sequence)
            "TTT": "TIC-TAC-TOE",
            # Black Jack
            "BJ": "BLACK JACK",
            "BLACKJACK": "BLACK JACK",
            "21": "BLACK JACK",
            # Poker
            "POKR": "POKER",
            "POLER": "POKER",
            "POKKER": "POKER",
            # Chess
            "CHEES": "CHESS",
            "CHES": "CHESS",
            # Checkers
            "CHECKRS": "CHECKERS",
            "CHEKERS": "CHECKERS",
            "CHEKKERS": "CHECKERS",
            "DRAUGHTS": "CHECKERS",
            # Falken's Maze
            "FALKENS MAZE": "FALKEN'S MAZE",
            "FALKEN MAZE": "FALKEN'S MAZE",
            "FALKENS": "FALKEN'S MAZE",
            "FALKEN": "FALKEN'S MAZE",
            "MAZE": "FALKEN'S MAZE",
            "LABYRINTH": "FALKEN'S MAZE",
            # Gin Rummy
            "GIN": "GIN RUMMY",
            "RUMMY": "GIN RUMMY",
            "GINRUMMY": "GIN RUMMY",
            # Hearts
            "HEART": "HEARTS",
            # Fighter Combat
            "FIGHTER": "FIGHTER COMBAT",
            "DOGFIGHT": "FIGHTER COMBAT",
            "F15": "FIGHTER COMBAT",
            "F-15": "FIGHTER COMBAT",
            # Guerrilla Engagement
            "GUERILLA": "GUERRILLA ENGAGEMENT",  # Common misspelling
            "GUERRILA": "GUERRILLA ENGAGEMENT",
            "GORILLA": "GUERRILLA ENGAGEMENT",  # Very common mistake
            "INSURGENCY": "GUERRILLA ENGAGEMENT",
            # Desert Warfare
            "DESERT": "DESERT WARFARE",
            "TANKS": "DESERT WARFARE",
            "ARMOR": "DESERT WARFARE",
            # Air-to-Ground
            "AIR TO GROUND": "AIR-TO-GROUND ACTIONS",
            "AIRTOGROUND": "AIR-TO-GROUND ACTIONS",
            "A10": "AIR-TO-GROUND ACTIONS",
            "A-10": "AIR-TO-GROUND ACTIONS",
            "CAS": "AIR-TO-GROUND ACTIONS",  # Close Air Support
            # Theaterwide Tactical
            "TACTICAL": "THEATERWIDE TACTICAL WARFARE",
            # Biotoxic
            "BIOTOXIC": "THEATERWIDE BIOTOXIC AND CHEMICAL WARFARE",
            "CHEMICAL": "THEATERWIDE BIOTOXIC AND CHEMICAL WARFARE",
            "NBC": "THEATERWIDE BIOTOXIC AND CHEMICAL WARFARE",
            "CHEM": "THEATERWIDE BIOTOXIC AND CHEMICAL WARFARE",
        }
        if prefix in abbreviations:
            return (abbreviations[prefix],)
        # Prefer whole names above. For example, CHE must not include CHEMICAL.
        aliases = {game for alias, game in abbreviations.items() if self._name_key(alias).startswith(key)}
        return tuple(name for name in titles if name in aliases or key in self._name_key(name))

    def parse_game_selection(self, user_input: str) -> str | None:
        """Never launch the first game in an ambiguous list."""
        if len(user_input.strip()) < 2 and not user_input.strip().isdecimal():
            return None
        games = self.game_matches(user_input)
        return games[0] if len(games) == 1 else None

    async def handle_game_request(self, game_name: str) -> tuple[str | None, bool]:
        """Handle a game selection request.

        Args:
            game_name: The requested game

        Returns:
            Tuple of (game to play, should suggest chess first)
        """
        # For military games, WOPR might suggest chess instead
        if game_name in self.CHESS_SUGGEST_GAMES and (
            game_name == "GLOBAL THERMONUCLEAR WAR" or random.random() < 0.3
        ):
            await self.say("prefer_chess")
            return None, True

        await self.say("fine")
        return game_name, False

    async def wisdom_sequence(self) -> None:
        """Play the final wisdom sequence."""
        await asyncio.sleep(1.0)
        await self.say("strange_game")
        await asyncio.sleep(1.0)
        await self.say("winning_move")
        await asyncio.sleep(1.5)
        await self.say("nice_chess")

    @staticmethod
    def is_menu_request(user_input: str) -> bool:
        """These commands also work inside games, where LIST may have another meaning."""
        return " ".join(user_input.upper().split()) in {"MENU", "MAIN MENU", "BACK"}

    def is_list_request(self, user_input: str) -> bool:
        """Check if user is requesting the game list."""
        user_input = user_input.strip().upper()
        return user_input in {"LIST", "LIST GAMES", "GAMES"}

    def is_help_request(self, user_input: str) -> bool:
        """Check if user is requesting help."""
        user_input = user_input.strip().upper()
        return user_input in {"HELP", "?", "HINT", "COMMANDS"}

    def is_quit_request(self, user_input: str) -> bool:
        """Check if user wants to quit."""
        user_input = user_input.strip().upper()
        return user_input in {"QUIT", "EXIT", "BYE", "LOGOUT", "LOGOFF"}

    async def show_help(self) -> None:
        """Display help information."""
        help_text = """
╔══════════════════════════════════════════════════════════════╗
║                    WOPR COMMAND INTERFACE                    ║
╠══════════════════════════════════════════════════════════════╣
║                                                              ║
║  AVAILABLE COMMANDS:                                         ║
║                                                              ║
║    MENU          - Return to the main menu                   ║
║    GAMES or LIST - Display available games                   ║
║    SYSTEM STATUS - Monitor WOPR and its cooling system       ║
║    <GAME NAME>   - Start a game (e.g., CHESS)               ║
║    <NUMBER>      - Start game by number (1-15)              ║
║    QUIT          - Disconnect from system                    ║
║    HELP          - Display this message                      ║
║                                                              ║
║  GAME SHORTCUTS:                                             ║
║                                                              ║
║    GTW           - Global Thermonuclear War                  ║
║    BJ            - Black Jack                                ║
║                                                              ║
║  DURING GAMES:                                               ║
║                                                              ║
║    MENU          - Leave the game and show the main menu     ║
║    HELP          - Read instructions, then Enter to resume   ║
║    DEMO          - Watch an example, then Escape to return   ║
║                                                              ║
║  TIP: Try asking "SHALL WE PLAY A GAME?"                    ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
"""
        await self._display(help_text, typing=False)
