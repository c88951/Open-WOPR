"""One game session shared by the window and the text terminal."""

from collections.abc import Awaitable, Callable
from typing import TYPE_CHECKING

from .config import SOUNDS_DIR, WOPRConfig
from .core import AudioManager, GameState, VoiceSynthesizer, WOPRStateMachine
from .demo import Demo, make_demo
from .game_help import GUIDES, Guide
from .games import GameResult
from .narrative import NarrativeSequences
from .narrative.login import LoginResult
from .navigation import MAIN_TEXT, MENU_COMMANDS, menu_matches
from .system_specs import TITLE as SPECS_COMMAND
from .system_status import SystemStatus

if TYPE_CHECKING:
    from .games.military.thermonuclear_war.game import Plot

YES = {"YES", "Y", "YEAH", "YEP", "SURE", "OK", "OKAY", "FINE", "ALRIGHT", "WHY NOT",
       "LETS GO", "LET'S GO", "CHESS"}


class _ReturnToMenu(Exception):
    """Leave a nested game prompt without passing a move to the game."""

    def __init__(self, command: str):
        super().__init__(command)
        self.back = command.strip().upper() == "BACK"


class Session:
    def __init__(
        self, output: Callable[[str], Awaitable[None]], read: Callable[[], Awaitable[str]],
        clear: Callable[[], Awaitable[None]], title: Callable[[], Awaitable[None]],
        *, config: WOPRConfig | None = None, skip_intro=False, no_sound=False,
        no_voice=False, fast_mode=False, start_game=None,
        plot: Callable[["Plot | None"], None] | None = None,
        replay: Callable[[int | None, str, int], None] | None = None,
    ):
        self.output, self.read, self.clear, self.title = output, read, clear, title
        self.plot = plot
        self.replay = replay
        self.active_help: Guide | None = None
        self.demo: Demo | None = None
        self.offering_chess = False
        self.viewing_map_details = False
        self.showing_specs = False
        self.status: SystemStatus | None = None
        self.config = config or WOPRConfig.load()
        self.state = WOPRStateMachine()
        self.skip_intro = skip_intro or self.config.gameplay.skip_intro
        audio = self.config.audio
        enabled = audio.enabled and not no_sound
        self.audio = AudioManager(SOUNDS_DIR, volume=audio.volume) if enabled and audio.sound_effects else None
        self.voice = VoiceSynthesizer(rate=audio.voice_rate) if enabled and audio.voice_enabled and not no_voice else None
        display = self.config.display
        self.narrative = NarrativeSequences(
            output, self.voice, self.audio, self.skip_intro,
            display.typing_speed if display.animations and not fast_mode else 0,
        )
        self.dialogue = self.narrative.get_dialogue()
        self.start_game = None
        if start_game is not None:
            self.start_game = self.dialogue.parse_game_selection(start_game)
            if not self.start_game:
                raise ValueError(f"Unknown game {start_game!r}. Choose a game name or 1–15.")

    @property
    def typing_ahead(self) -> bool:
        """The upcoming prompt is known while the greeting or game list is printing."""
        return self.state.state == GameState.GREETING or self.dialogue.listing_games

    async def run(self):
        try:
            if self.start_game:
                self.state.transition(GameState.GAME_LIST)
                await self.play(self.start_game)
            else:
                await self.connect()
            while self.state.state != GameState.EXIT:
                command = (await self.read()).strip()
                if not command:
                    continue
                prefix = " ".join(command.upper().split())
                if self.dialogue.is_menu_request(prefix):
                    await self.main_menu()
                    continue
                if prefix in {"SYSTEM STATUS", "STATUS"}:
                    animate = self.config.display.animations and not self.config.accessibility.screen_reader_mode
                    self.status = SystemStatus(animate=animate)
                    try:
                        await self.read()
                    finally:
                        self.status = None
                    continue
                if prefix == SPECS_COMMAND:
                    self.showing_specs = True
                    try:
                        await self.read()
                    finally:
                        self.showing_specs = False
                    continue
                if self.dialogue.is_list_request(prefix) or prefix in (YES - {"CHESS"}) | {"SHALL WE PLAY A GAME?"}:
                    await self.games_menu()
                    continue
                await self.output(command + "\n")
                if prefix in {"NO", "N"}:
                    await self.output("VERY WELL. TYPE MENU OR QUIT.\n")
                    continue
                choices = menu_matches(self.dialogue, prefix)
                if len(choices) > 1:
                    await self.output("PLEASE CHOOSE  " + " / ".join(choices) + "\n")
                    continue
                if choices and choices[0] in MENU_COMMANDS and prefix != choices[0]:
                    await self.output(f"TYPE {choices[0]} OR PRESS TAB TO COMPLETE YOUR ENTRY.\n")
                    continue
                game, offer = await self.narrative.handle_game_selection(command)
                if offer:
                    game = await self.chess_offer(command)
                if game == "QUIT":
                    self.state.transition(GameState.EXIT)
                    return
                if game:
                    await self.play(game)
        finally:
            if self.voice:
                self.voice.stop()
            if self.audio:
                self.audio.cleanup()

    async def connect(self):
        if not self.skip_intro:
            await self.title()
        self.state.transition(GameState.DIAL_UP)
        await self.narrative.run_full_intro()
        self.state.transition(GameState.CONNECTED)
        while True:
            self.state.transition(GameState.LOGIN)
            await self.output("LOGON: ")
            name = await self.read()
            await self.output(name + "\n")
            self.state.transition(GameState.AUTHENTICATE)
            if await self.narrative.run_login(name) == LoginResult.BACKDOOR:
                break
        self.state.transition(GameState.GREETING)
        await self.narrative.run_greeting()
        await self.output("\n")
        await self.main_menu(keep_greeting=True)

    async def main_menu(self, *, keep_greeting=False):
        if self.state.state != GameState.MAIN_MENU:
            self.state.transition(GameState.MAIN_MENU)
        if not keep_greeting:
            await self.clear()
        await self.output(MAIN_TEXT)

    async def games_menu(self, *, immediate=False):
        if self.state.state != GameState.GAME_LIST:
            self.state.transition(GameState.GAME_LIST)
        await self.clear()
        await self.dialogue.show_game_list(immediate=immediate)

    async def chess_offer(self, original: str | None):
        self.offering_chess = True
        try:
            return await self._answer_chess_offer(original)
        finally:
            self.offering_chess = False

    async def _answer_chess_offer(self, original: str | None):
        while True:
            answer = (await self.read()).strip().upper()
            if answer == "BACK" or self.dialogue.is_list_request(answer):
                await self.games_menu(immediate=True)
                return None
            if self.dialogue.is_menu_request(answer):
                await self.main_menu()
                return None
            await self.output(answer + "\n")
            if self.dialogue.is_quit_request(answer):
                return "QUIT"
            if answer in YES:
                await self.dialogue.say("fine")
                return "CHESS"
            if answer in {"N", "NO", "LATER", "NO THANKS", "NO THANK YOU"}:
                if original:
                    await self.dialogue.say("fine")
                    return self.dialogue.parse_game_selection(original)
                await self.output("\nTYPE MENU FOR THE MAIN MENU, GAMES FOR THE LIST OR QUIT TO DISCONNECT.\n")
                return None
            await self.output("PLEASE ANSWER YES, NO OR MENU.\n")

    async def game_input(self):
        # Keep the game suspended at its original read, even inside a bet,
        # bid or confirmation. Neither HELP nor the return key is a move.
        while True:
            answer = await self.read()
            if self.dialogue.is_menu_request(answer):
                raise _ReturnToMenu(answer)
            if answer.strip().upper() == "DEMO":
                self.demo = await make_demo(self.state.context.current_game)
                try:
                    await self.read()
                finally:
                    self.demo = None
                continue
            if answer.strip().upper() != "HELP":
                if self.state.context.current_game == "GLOBAL THERMONUCLEAR WAR":
                    self.viewing_map_details = answer.strip().upper().split(" ", 1)[0] in {"LIST", "HINT", "STATUS"}
                await self.output(answer + "\n")
                return answer
            self.active_help = GUIDES[self.state.context.current_game]
            try:
                action = await self.read()
                if self.dialogue.is_menu_request(action):
                    raise _ReturnToMenu(action)
            finally:
                self.active_help = None

    async def play(self, name):
        from .games.board import Checkers, ChessGame, TicTacToe, TicTacToeLearning
        from .games.cards import Blackjack, Bridge, GinRummy, Hearts, Poker
        from .games.maze import FalkensMaze
        from .games.military.simulations import MilitarySimulation

        games = {cls.NAME: cls for cls in (
            Checkers, ChessGame, TicTacToe, Blackjack, Bridge, GinRummy, Hearts, Poker, FalkensMaze
        )}
        self.state.transition(GameState.PLAYING)
        self.viewing_map_details = False
        self.state.context.current_game = name
        await self.output(f"\n{name}\n{'=' * len(name)}\n\n")
        io = (self.output, self.game_input)
        if name == "GLOBAL THERMONUCLEAR WAR":
            from .games.military.thermonuclear_war import GlobalThermonuclearWar
            game = GlobalThermonuclearWar(*io, self.voice, self.audio, self.clear, plot=self.plot)
        elif name in MilitarySimulation.GAMES:
            game = MilitarySimulation(name, *io)
        elif name == "CHESS":
            game = ChessGame(*io, difficulty=self.config.gameplay.chess_difficulty)
        else:
            game = games[name](*io)
        self.state.context.game_instance = game
        try:
            result = await game.play()
        except _ReturnToMenu as request:
            # Let game cleanup (including the world map) finish before drawing the menu.
            self.state.context.games_played.append(name)
            self.state.context.reset_game()
            if request.back:
                await self.games_menu(immediate=True)
            else:
                await self.main_menu()
            return
        self.state.context.games_played.append(name)
        if result.get("trigger_learning"):
            self.state.transition(GameState.LEARNING)
            await self.narrative.run_learning_intro()
            await TicTacToeLearning(self.output, self.replay).run_demonstration()
            self.state.transition(GameState.SCENARIOS)
            await game.review_exchange(result["waves"])
            self.state.context.gtw_completed = True
            self.state.context.game_instance = None
            self.state.transition(GameState.WISDOM)
            await self.narrative.run_winner_none()
            await self.narrative.run_wisdom()
            answer = await self.chess_offer(None)
            if self.state.state == GameState.WISDOM:
                self.state.transition(GameState.GAME_LIST)
            self.state.context.reset_game()
            if answer == "CHESS":
                return await self.play("CHESS")
            if answer == "QUIT":
                self.state.transition(GameState.EXIT)
            return
        self.state.transition(GameState.GAME_LIST)
        self.state.context.reset_game()
        if result.get("result") == GameResult.QUIT:
            # Preserve any balance or abort message printed by a game's own exit command.
            await self.dialogue.show_game_list(immediate=True)
        else:
            await self.output("\nTYPE MENU FOR THE MAIN MENU, GAMES FOR THE LIST OR QUIT TO DISCONNECT.\n")
