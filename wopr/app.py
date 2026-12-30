"""Main WOPR Textual application."""

import asyncio
from pathlib import Path
from tempfile import gettempdir
from time import monotonic

from textual import on
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, VerticalScroll
from textual.screen import ModalScreen
from textual.suggester import Suggester
from textual.widgets import Input, Static

from . import system_specs
from .config import APP_TITLE, WOPRConfig
from .core import GameState
from .demo import Demo
from .game_help import DEMO_HINT, HELP_HINT, MENU_HINT, RETURN_HINT, Guide
from .navigation import MAIN_OPTIONS, MAIN_TEXT, MENUS, back_command, matches, preview
from .session import Session
from .system_status import SystemStatus
from .ui.terminal import TerminalStyle
from .ui.widgets import StatusBar

DEBUG_LOG = Path(gettempdir()) / "wopr_debug.log"


class CommandSuggester(Suggester):
    """Draw only a true suffix inline. Shortcuts and multiple matches use the side hint."""

    def __init__(self, choices):
        super().__init__(use_cache=False)
        self.choices = choices

    async def get_suggestion(self, value: str) -> str | None:
        options = self.choices(value)
        if len(options) == 1 and options[0].startswith(value.upper()):
            return options[0]
        return None


class ReferenceScreen(ModalScreen):
    """Scrollable text with a fixed way back to the original prompt."""

    BINDINGS = (
        Binding("enter", "dismiss", show=False),
        Binding("escape", "dismiss", show=False),
        Binding("ctrl+q", "app.quit", show=False),
        Binding("ctrl+c", "app.quit", show=False),
    )
    DEFAULT_CSS = """
    #instructions { height: 1fr; }
    #instructions Static { padding: 0 2; }
    #return-hint { dock: bottom; padding: 0 1; text-style: bold; }
    """


class SystemSpecsScreen(ReferenceScreen):
    def compose(self) -> ComposeResult:
        with VerticalScroll(id="instructions"):
            yield Static(f"NORAD  /  {system_specs.TITLE}", classes="terminal-header")
            yield Static(system_specs.CABINET, id="cabinet", markup=False, classes="terminal-bright")
            yield Static(system_specs.NAME + "\n", classes="terminal-header")
            for field, value in system_specs.FIELDS:
                yield Static(f"{field:<15}{value}", markup=False)
        yield Static(f"[@click=screen.dismiss]{system_specs.RETURN}   ESC BACK[/]", id="return-hint",
                     classes="terminal-bright")


class SystemStatusScreen(ReferenceScreen):
    """Text-only instruments. No escape sequences for inline graphics."""

    def __init__(self, status: SystemStatus):
        super().__init__()
        self.status = status

    def compose(self) -> ComposeResult:
        with VerticalScroll(id="instructions"):
            yield Static("NORAD  /  SYSTEM STATUS     ONLINE", classes="terminal-header")
            yield Static(self.status.terminal_cabinet(), id="cabinet", markup=False, classes="terminal-bright")
            yield Static(self.status.terminal_readings(), id="readings", markup=False)
        yield Static("[@click=screen.dismiss]ENTER RETURN   ESC BACK[/]   SIMULATED", id="return-hint",
                     classes="terminal-bright")

    def on_mount(self):
        if self.status.animate:
            self.status.tick(monotonic())
            self.set_interval(.25, self._tick)

    def _tick(self):
        self.status.tick(monotonic())
        self.query_one("#cabinet", Static).update(self.status.terminal_cabinet())
        self.query_one("#readings", Static).update(self.status.terminal_readings())


class InstructionsScreen(ReferenceScreen):
    def __init__(self, game: str, guide: Guide, prompt: str):
        super().__init__()
        self.game = game
        self.guide = guide
        self.prompt = prompt

    def compose(self) -> ComposeResult:
        with VerticalScroll(id="instructions"):
            yield Static(f"{self.game}  /  GAME INSTRUCTIONS\n", classes="terminal-header")
            yield Static(self.guide.goal + "\n", markup=False)
            yield Static(f"CURRENT PROMPT   {self.prompt.strip()}\n", markup=False, classes="terminal-bright")
            for command, description in self.guide.commands:
                yield Static(f"{command}   {description}", markup=False)
            yield Static("\n" + self.guide.leave + "\n" + DEMO_HINT)
        yield Static(
            f"[@click=screen.dismiss]{RETURN_HINT}   ESC BACK[/]   [@click=screen.main_menu]{MENU_HINT}[/]   PGUP / PGDN",
            id="return-hint", classes="terminal-bright",
        )

    def action_main_menu(self) -> None:
        self.dismiss("MENU")


class DemoScreen(ModalScreen):
    """Keep all playback input, timers and output on this temporary screen."""

    DEFAULT_CSS = """
    #demo-heading, #demo-controls { height: auto; padding: 0 1; }
    #instructions { height: 1fr; padding: 0 1; }
    """

    def __init__(self, demo: Demo):
        super().__init__()
        self.demo = demo

    def compose(self) -> ComposeResult:
        yield Static("", id="demo-heading", classes="terminal-header", markup=False)
        with VerticalScroll(id="instructions", can_focus=False):
            yield Static("", id="demo-body", markup=False)
        yield Static("", id="demo-entry", markup=False)
        yield Static("", id="demo-controls", classes="terminal-bright")

    def on_mount(self):
        self._paint_frame()
        self.set_interval(.1, self._tick)

    def _tick(self):
        if self.demo.tick():
            self._paint_frame()

    def _paint_frame(self):
        demo = self.demo
        frame = demo.frame
        self.query_one("#demo-heading", Static).update(
            f"DEMO  /  {demo.name}   {demo.status}   {demo.progress}\n{frame.actor}   > {frame.command}"
        )
        self.query_one("#demo-body", Static).update(frame.lesson + "\n\n" + frame.body.strip("\n"))
        hold = "RESUME" if demo.paused else "PAUSE"
        actions = "[@click=screen.step]ENTER RETURN[/]" if demo.done else (
            f"[@click=screen.hold]SPACE {hold}[/]   [@click=screen.step]ENTER STEP[/]"
        )
        self.query_one("#demo-controls", Static).update(
            f"{actions}   [@click=screen.dismiss]ESC BACK[/]   STOP"
        )
        self.query_one("#demo-entry", Static).update("> " + demo.entry)

    def _handle(self, key: str):
        if self.demo.control(key):
            self.dismiss()
        else:
            self._paint_frame()

    def action_hold(self):
        self._handle("space")

    def action_step(self):
        self._handle("enter")

    def on_key(self, event):
        if event.key in {"escape", "enter", "space", "tab", "backspace"} or event.is_printable:
            event.stop()
            event.prevent_default()
            self._handle(event.key if not event.is_printable or event.key == "space" else event.character)


class WOPRApp(App):
    """Main WOPR application."""

    TITLE = APP_TITLE
    CSS = ""  # Will be set dynamically

    BINDINGS = (
        Binding("ctrl+c", "quit", "Quit", show=False),
        Binding("ctrl+q", "quit", "Quit", show=False),
        Binding("pageup", "previous_page", show=False),
        Binding("pagedown", "next_page", show=False),
        Binding("end", "live", show=False, priority=True),
        Binding("escape", "back", show=False, priority=True),
        Binding("tab", "complete", show=False, priority=True),
    )

    def __init__(
        self,
        config: WOPRConfig | None = None,
        skip_intro: bool = False,
        no_sound: bool = False,
        no_voice: bool = False,
        fast_mode: bool = False,
        start_game: str | None = None,
        debug: bool = False,
    ) -> None:
        super().__init__()

        self.session = Session(
            self._output, self._get_input, self._clear_output, self._show_title_screen,
            config=config, skip_intro=skip_intro, no_sound=no_sound, no_voice=no_voice,
            fast_mode=fast_mode, start_game=start_game,
        )
        self._style = TerminalStyle(self.session.config.display.color_scheme)

        # Text output buffer
        self._output_buffer: list[str] = []

        # Input handling state - MUST be initialized here
        self._pending_input: asyncio.Event | None = None
        self._input_value: str = ""
        self._draft = ""
        self._early_answer: str | None = None
        self._debug = debug

        # Set up CSS
        self.CSS = self._style.get_css()

    def compose(self) -> ComposeResult:
        """Compose the main screen layout."""
        yield Static(
            f"  {APP_TITLE}\n  NORAD COMPUTER SYSTEM",
            id="header"
        )
        # Disable focus on scroll container - mouse clicks were stealing focus from Input
        # markup=True - Rich markup for colored missile trails
        # Special chars in ASCII map are escaped in drawille_map.py
        scroll = VerticalScroll(
            Static("", id="terminal-output", markup=True),
            id="main-content"
        )
        scroll.can_focus = False
        yield scroll

        completion = Static("", id="completion", classes="terminal-bright")
        completion.styles.width = "auto"
        completion.styles.height = 1
        yield Horizontal(
            Static("> ", id="prompt"),
            Input(id="command-input", classes="terminal-input", suggester=CommandSuggester(self._choices)),
            completion,
            id="input-container"
        )
        hint = Static("", id="game-hint", classes="terminal-bright")
        hint.display = False
        yield hint
        yield StatusBar(id="status-bar")

    def on_mount(self) -> None:
        """Initialize the application when mounted."""
        # Clear debug log on start
        if self._debug:
            with open(DEBUG_LOG, "w") as f:
                f.write("=== WOPR Debug Log ===\n")
        self._debug_log("on_mount called")

        self.run_worker(self._run_narrative())

    async def _run_narrative(self) -> None:
        await self.session.run()
        self.exit()

    async def _output(self, text: str) -> None:
        """Output text to the terminal."""
        self._output_buffer.append(text)
        game = self.session.state.context.game_instance
        self.query_one("#status-bar", StatusBar).defcon = getattr(game, "defcon", 5)
        output = "".join(self._output_buffer)
        if text == MAIN_TEXT:
            links = MAIN_TEXT
            for index, (command, _) in enumerate(MAIN_OPTIONS):
                links = links.replace(command, f"[@click=app.select_option({index})]{command}[/]", 1)
            output = output.removesuffix(MAIN_TEXT) + links
        self.query_one("#terminal-output", Static).update(output)
        self.query_one("#main-content", VerticalScroll).scroll_end(animate=False)

    async def _clear_output(self) -> None:
        """Clear the terminal output."""
        self._output_buffer = []
        output_widget = self.query_one("#terminal-output", Static)
        output_widget.update("")

    def _debug_log(self, msg: str) -> None:
        """Write debug message to file if debug mode enabled.

        Note: Textual captures stderr, so we must write directly to a file.
        """
        if getattr(self, '_debug', False):
            import datetime
            timestamp = datetime.datetime.now().strftime("%H:%M:%S.%f")[:-3]
            with open(DEBUG_LOG, "a") as f:
                f.write(f"[{timestamp}] {msg}\n")
                f.flush()

    async def _get_input(self) -> str:
        """Wait for user input.

        CRITICAL: This method uses asyncio.Event for synchronization.
        The event MUST be cleared to None before AND after use to prevent
        stale events from interfering with subsequent input calls.
        """
        self._debug_log("_get_input START")
        if self.session.demo:
            await self.push_screen(DemoScreen(self.session.demo), wait_for_dismiss=True)
            return ""
        if self.session.status:
            await self.push_screen(SystemStatusScreen(self.session.status), wait_for_dismiss=True)
            return ""
        if self.session.showing_specs:
            await self.push_screen(SystemSpecsScreen(), wait_for_dismiss=True)
            return ""
        if self.session.active_help:
            screen = InstructionsScreen(
                self.session.state.context.current_game, self.session.active_help, self._output_buffer[-1]
            )
            result = await self.push_screen(screen, wait_for_dismiss=True)
            if result == "MENU":
                self._draft = ""
            return result or ""

        if self._early_answer is not None:
            answer, self._early_answer = self._early_answer, None
            return answer

        # Clear any previous state FIRST
        self._pending_input = None
        self._input_value = ""

        # Get and prepare input widget
        input_widget = self.query_one("#command-input", Input)
        hint = self.query_one("#game-hint", Static)
        playing = self.session.state.state == GameState.PLAYING
        selecting = self.session.state.state in MENUS or self.session.offering_chess
        hint.display = playing or selecting
        if hint.display:
            help_link = "" if self.session.offering_chess else f"[@click=app.guide]{HELP_HINT}[/]   "
            back = " [@click=app.demo]DEMO[/] [@click=app.back]ESC[/]" if playing else "  [@click=app.back]ESC BACK[/]"
            hint.update(
                f"  {help_link}[@click=app.menu]{MENU_HINT}[/]"
                "   [@click=app.previous_page]PGUP[/]  [@click=app.next_page]PGDN[/]"
                "   [@click=app.live]END  LIVE[/]  [@click=app.complete]TAB[/]"
                f"{back}  [@click=app.quit]^Q EXIT[/]"
            )
        # Keep all 15 choices and the prompt visible at 80 x 24.
        self.query_one("#main-content").styles.padding = (1, 1, 0 if selecting else 1, 4)
        # Keep input started during the animated greeting or menu reveal.
        if not selecting or self._draft:
            input_widget.value = self._draft
        self._draft = ""
        # Let Textual focus this prompt without timers firing over help or after exit.
        input_widget.focus()
        self._debug_log(f"Input widget ready, current focus={self.focused}")

        # Create fresh event for this input
        self._pending_input = asyncio.Event()
        self._refresh_completion()
        self._debug_log("Event created")

        # Wait for input submission
        self._debug_log("Waiting for input...")
        await self._pending_input.wait()
        hint.display = False
        self.query_one("#completion", Static).update("")
        self._debug_log(f"Input received: '{self._input_value}'")

        # Store result and clear event IMMEDIATELY
        result = self._input_value
        self._pending_input = None
        self._debug_log("_get_input END")
        return result

    @on(Input.Submitted, "#command-input")
    def handle_input_submitted(self, event: Input.Submitted) -> None:
        """Handle input submission.

        CRITICAL: Only process if there's a pending input event that
        hasn't been set yet. This prevents stale events and double-triggers.
        """
        self._debug_log(f"handle_input_submitted: value='{event.value}', pending={self._pending_input is not None}")

        # Check if we have a valid, unset pending input event
        if (self._pending_input is not None and
            not self._pending_input.is_set()):
            self._input_value = event.value
            self._pending_input.set()
            self._debug_log("Event SET")
        elif self.session.typing_ahead and self._early_answer is None and event.value.strip():
            self._early_answer = event.value
        else:
            self._debug_log("Event IGNORED (no pending or already set)")
        # Always clear the input widget
        event.input.value = ""

    async def _show_title_screen(self) -> None:
        """Display the title screen."""
        self._debug_log("_show_title_screen START")
        title = """
██╗    ██╗ ██████╗ ██████╗ ██████╗
██║    ██║██╔═══██╗██╔══██╗██╔══██╗
██║ █╗ ██║██║   ██║██████╔╝██████╔╝
██║███╗██║██║   ██║██╔═══╝ ██╔══██╗
╚███╔███╔╝╚██████╔╝██║     ██║  ██║
 ╚══╝╚══╝  ╚═════╝ ╚═╝     ╚═╝  ╚═╝

       WAR OPERATION PLAN RESPONSE
          NORAD COMPUTER SYSTEM


"""
        await self._output(title)
        await self._output("      [PRESS ENTER TO CONNECT...]\n\n")
        await self._get_input()
        await self._clear_output()

    def _send_command(self, command: str) -> None:
        if self._pending_input is None or self._pending_input.is_set():
            return
        field = self.query_one("#command-input", Input)
        if command in ("HELP", "DEMO") and self.session.state.state == GameState.PLAYING:
            self._draft = field.value
        field.value = ""
        self._input_value = command
        self._pending_input.set()

    def action_guide(self) -> None:
        self._send_command("HELP")

    def action_select_option(self, index: int) -> None:
        if self.session.state.state == GameState.MAIN_MENU and self._output_buffer[-1] == MAIN_TEXT:
            self._send_command(MAIN_OPTIONS[index][0])

    def action_demo(self) -> None:
        self._send_command("DEMO")

    def action_menu(self) -> None:
        self._send_command("MENU")

    def action_back(self) -> None:
        if isinstance(self.screen, (ReferenceScreen, DemoScreen)):
            self.screen.dismiss()
            return
        if self._pending_input is None or self._pending_input.is_set():
            return
        command = back_command(self.session, self._output_buffer[-1])
        if command is not None:
            self._send_command(command)

    def _choices(self, text: str) -> tuple[str, ...]:
        waiting = self._pending_input is not None and not self._pending_input.is_set()
        if not text or not (waiting or self.session.typing_ahead):
            return ()
        return matches(self.session, self._output_buffer[-1] if self._output_buffer else "", text)

    @on(Input.Changed, "#command-input")
    def _refresh_completion(self) -> None:
        if isinstance(self.screen, (ReferenceScreen, DemoScreen)):
            return
        field = self.query_one("#command-input", Input)
        options = self._choices(field.value)
        width = max(12, min(42, self.size.width - len(field.value) - 16))
        hint = preview(options, width)
        text = f" [@click=app.complete]TAB  {hint}[/]" if hint else ""
        self.query_one("#completion", Static).update(text)

    def action_complete(self) -> None:
        if isinstance(self.screen, DemoScreen):
            self.screen._handle("tab")
            return
        if isinstance(self.screen, ReferenceScreen):
            return
        field = self.query_one("#command-input", Input)
        choices = self._choices(field.value)
        if len(choices) == 1:
            field.value = choices[0]
            field.cursor_position = len(field.value)
        field.focus()

    def action_live(self) -> None:
        if isinstance(self.screen, (ReferenceScreen, DemoScreen)):
            self.screen.query_one("#instructions", VerticalScroll).scroll_end(animate=False)
            return
        self.query_one("#main-content", VerticalScroll).scroll_end(animate=False)
        field = self.query_one("#command-input", Input)
        field.cursor_position = len(field.value)
        field.focus()

    def action_previous_page(self) -> None:
        if isinstance(self.screen, DemoScreen):
            self.screen.query_one("#instructions", VerticalScroll).scroll_page_up(animate=False)
            return
        self.query_one("#main-content", VerticalScroll).scroll_page_up(animate=False)

    def action_next_page(self) -> None:
        if isinstance(self.screen, DemoScreen):
            self.screen.query_one("#instructions", VerticalScroll).scroll_page_down(animate=False)
            return
        self.query_one("#main-content", VerticalScroll).scroll_page_down(animate=False)

    def action_quit(self) -> None:
        """Quit the application."""
        self.exit()


def run_app(
    skip_intro: bool = False,
    no_sound: bool = False,
    no_voice: bool = False,
    fast_mode: bool = False,
    start_game: str | None = None,
    debug: bool = False,
) -> None:
    """Run the WOPR application.

    Args:
        skip_intro: Skip the dialup sequence
        no_sound: Disable all audio
        no_voice: Disable voice synthesis
        fast_mode: Disable typing animations
        start_game: Jump directly to a specific game
        debug: Enable debug mode
    """
    app = WOPRApp(
        skip_intro=skip_intro,
        no_sound=no_sound,
        no_voice=no_voice,
        fast_mode=fast_mode,
        start_game=start_game,
        debug=debug,
    )
    app.run()
