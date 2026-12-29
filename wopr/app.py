"""Main WOPR Textual application."""

import asyncio
from pathlib import Path
from tempfile import gettempdir

from textual import on
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, VerticalScroll
from textual.widgets import Input, Static

from .config import APP_TITLE, WOPRConfig
from .session import Session
from .ui.terminal import TerminalStyle
from .ui.widgets import StatusBar

DEBUG_LOG = Path(gettempdir()) / "wopr_debug.log"


class WOPRApp(App):
    """Main WOPR application."""

    TITLE = APP_TITLE
    CSS = ""  # Will be set dynamically

    BINDINGS = (
        Binding("ctrl+c", "quit", "Quit", show=False),
        Binding("ctrl+q", "quit", "Quit", show=False),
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

        yield Horizontal(
            Static("> ", id="prompt"),
            Input(id="command-input", classes="terminal-input"),
            id="input-container"
        )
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
        self.query_one("#terminal-output", Static).update("".join(self._output_buffer))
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

    def _do_focus(self, widget: Input) -> None:
        """Helper to focus input widget - called via set_timer."""
        # Skip if already focused
        if widget.has_focus:
            self._debug_log("_do_focus: already focused")
            return

        self._debug_log(f"_do_focus: id={widget.id}, current_focus={self.focused}")

        # Use set_focus which is more reliable
        self.set_focus(widget)
        self._debug_log(f"  after set_focus: app.focused={self.focused}")

    async def _get_input(self) -> str:
        """Wait for user input.

        CRITICAL: This method uses asyncio.Event for synchronization.
        The event MUST be cleared to None before AND after use to prevent
        stale events from interfering with subsequent input calls.
        """
        self._debug_log("_get_input START")

        # Clear any previous state FIRST
        self._pending_input = None
        self._input_value = ""

        # Get and prepare input widget
        input_widget = self.query_one("#command-input", Input)
        input_widget.value = ""
        self._debug_log(f"Input widget ready, current focus={self.focused}")

        # Create fresh event for this input
        self._pending_input = asyncio.Event()
        self._debug_log("Event created")

        # Schedule focus with a longer delay to ensure any pending scroll operations
        # have completed. scroll_end() in _output() can steal focus.
        # Use multiple attempts to ensure focus is acquired.
        self.set_timer(0.1, lambda: self._do_focus(input_widget))
        self.set_timer(0.2, lambda: self._do_focus(input_widget))
        self._debug_log("Focus timer scheduled")

        # Wait for input submission
        self._debug_log("Waiting for input...")
        await self._pending_input.wait()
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
