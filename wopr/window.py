"""Native window for WOPR. SDL events and story coroutines share the main thread."""

import asyncio
import contextlib
from collections import deque

import pygame as pg

from .config import APP_TITLE, ASSETS_DIR
from .core.state import GameState
from .display import AMBER, FAINT, GLASS, MINT, RULE, SIZE, Display
from .game_help import HELP_HINT, MENU_HINT
from .navigation import MAIN_PROMPT, MENUS, back_command, matches
from .session import Session


class Window:
    def __init__(self, fullscreen=False, debug=False, **options):
        self.lines = deque([""], maxlen=1200)
        self.entry = ""
        self.queued = None
        self.pending = None
        self._shown_prompt = None
        self._pressed = None
        self.offset = 0
        self.plot = None
        self.boards = {}
        self.analyzed = 0
        self.expanded = False
        self.on_title = False
        self.dirty = True
        self.session = Session(self.write, self.read, self.clear, self.title,
                               plot=self.set_plot, replay=self.replay, **options)
        self.display = Display(self.session.config.display)
        width, height = pg.display.get_desktop_sizes()[0]
        scale = min(1, width * .91 / SIZE[0], height * .87 / SIZE[1])
        self.window_size = tuple(round(d * scale) for d in SIZE)
        self.set_mode(fullscreen)

    def set_mode(self, fullscreen):
        if fullscreen:
            self.screen = pg.display.set_mode((0, 0), pg.FULLSCREEN)
        else:
            self.screen = pg.display.set_mode(self.window_size, pg.RESIZABLE)
        self.fullscreen = fullscreen
        self.display.fullscreen = fullscreen
        self.display.hovered = None
        self._pressed = None
        self.dirty = True

    def set_plot(self, plot):
        self.plot = plot
        self.expanded = False
        self.dirty = True

    def replay(self, opening, board, total):
        if opening is None:
            self.boards.clear()
        else:
            self.boards[opening] = board
        self.analyzed = total
        self.dirty = True

    async def write(self, text):
        for char in text:
            if char == "\r":
                self.lines[-1] = ""
            elif char == "\n":
                self.lines.append("")
            else:
                self.lines[-1] += char
        self.dirty = True

    async def clear(self):
        self.lines.clear()
        self.lines.append("")
        self.offset = 0
        self.dirty = True

    async def title(self):
        self.on_title = True
        await self.read()
        self.on_title = False
        await self.clear()

    async def read(self):
        if self.queued is not None:
            answer, self.queued = self.queued, None
            return answer
        self.pending = asyncio.get_running_loop().create_future()
        self.dirty = True
        try:
            return await self.pending
        finally:
            self.pending = None
            self.dirty = True

    def submit(self, command=None):
        line = self.entry.strip() if command is None else command
        if self.pending is None:
            # A quick reply to a question can arrive during its trailing delay.
            # Never queue commands during a game or launch confirmation.
            if not line or self.queued is not None or self.session.state.state not in (
                GameState.GREETING, *MENUS, GameState.WISDOM
            ):
                return
            self.queued = line
        elif self.pending.done():
            return
        else:
            self.pending.set_result(line)
        # A clicked guide or demo leaves any draft at the suspended prompt.
        preserve = (command in ("HELP", "DEMO") and self.session.state.state == GameState.PLAYING) or (
            command == "" and (self.session.active_help or self.session.demo)
        )
        if not preserve:
            self.entry = ""
        if self.session.showing_specs or self.session.status or self.session.active_help or self.session.demo or (
            line.upper() in ("HELP", "DEMO") and self.session.state.state == GameState.PLAYING
        ):
            # Keep the map/list and scroll position exactly as they were.
            return
        self.offset = 0
        if self.plot:
            self.expanded = line.upper().split(" ", 1)[0] in {"LIST", "HINT", "STATUS"}
        if self.session.audio:
            self.session.audio.play("terminal_beep")

    def _control_at(self, pos):
        """Undo the exact scaling and letterboxing used by present()."""
        frame = self.display.screen.get_rect().fit(self.screen.get_rect())
        if not frame.collidepoint(pos):
            return None
        x = (pos[0] - frame.left) * SIZE[0] // frame.width
        y = (pos[1] - frame.top) * SIZE[1] // frame.height
        return next((key for key, rect in self.display.controls.items() if rect.collidepoint(x, y)), None)

    def _activate(self, key):
        if key == "exit":
            return False
        if key == "fullscreen":
            self.set_mode(not self.fullscreen)
        elif self.session.demo:
            self._demo_key({"step": "enter", "hold": "space", "back": "escape"}.get(key, ""))
        elif key == "live":
            self.offset = 0
        elif key in {"up", "down"}:
            self.scroll(12 if key == "up" else -12)
        elif key == "back":
            if self.offset and not (self.session.active_help or self.session.showing_specs or self.session.status):
                self.offset = 0
            elif self.pending is not None and not self.pending.done():
                command = back_command(self.session, self.lines[-1])
                if command is not None:
                    self.submit(command)
                elif self.fullscreen:
                    self.set_mode(False)
                else:
                    self.entry = ""
            elif self.fullscreen:
                self.set_mode(False)
        elif key == "tab":
            if self.session.typing_ahead or (self.pending is not None and not self.pending.done()):
                choices = matches(self.session, self.lines[-1], self.entry)
                if len(choices) == 1:
                    self.entry = choices[0]
        elif self.pending is not None and self.pending is self._shown_prompt:
            self.submit("" if key == "return" else key.replace("_", " ").upper())
        return True

    def _demo_key(self, key):
        if self.session.demo.control(key):
            self.submit("")

    def event(self, event):
        """Return False on an explicit request to close this window."""
        if event.type == pg.QUIT:
            return False
        if event.type in (pg.WINDOWLEAVE, pg.WINDOWFOCUSLOST, pg.WINDOWRESIZED):
            self.display.hovered = None
            self._pressed = None
            self.dirty = True
        if event.type in (pg.MOUSEMOTION, pg.MOUSEBUTTONDOWN, pg.MOUSEBUTTONUP):
            key = self._control_at(event.pos)
            if key != self.display.hovered:
                self.display.hovered = key
                self.dirty = True
            if event.type == pg.MOUSEMOTION or event.button != 1:
                return True
            if event.type == pg.MOUSEBUTTONDOWN:
                self._pressed = (key, self._shown_prompt)
                return True
            pressed, self._pressed = self._pressed, None
            if key and pressed == (key, self._shown_prompt) and self.pending is self._shown_prompt:
                self.dirty = True
                return self._activate(key)
            return True
        if event.type in (pg.KEYDOWN, pg.WINDOWRESIZED, pg.WINDOWEXPOSED, pg.MOUSEWHEEL):
            self.dirty = True
        overlay = self.session.active_help or self.session.showing_specs or self.session.status or self.session.demo
        if overlay and event.type == pg.MOUSEWHEEL:
            return True
        if event.type == pg.WINDOWRESIZED and not self.fullscreen:
            self.window_size = self.screen.get_size()
        if event.type == pg.MOUSEWHEEL:
            self.scroll(event.y * 3)
        if event.type != pg.KEYDOWN:
            return True
        key = event.key
        modifier = event.mod & (pg.KMOD_CTRL | pg.KMOD_GUI)
        if modifier and key in (pg.K_q, pg.K_c):
            return self._activate("exit")
        if key == pg.K_F11 or (key == pg.K_RETURN and event.mod & pg.KMOD_ALT):
            return self._activate("fullscreen")
        elif self.session.demo:
            if not getattr(event, "repeat", False):
                controls = {pg.K_ESCAPE: "escape", pg.K_SPACE: "space", pg.K_RETURN: "enter",
                            pg.K_KP_ENTER: "enter", pg.K_TAB: "tab", pg.K_BACKSPACE: "backspace"}
                self._demo_key(controls.get(key, event.unicode))
            return True
        elif key == pg.K_ESCAPE:
            if not getattr(event, "repeat", False):
                return self._activate("back")
        elif key in (pg.K_RETURN, pg.K_KP_ENTER):
            self.submit("" if overlay else None)
        elif overlay:
            return True
        elif key == pg.K_TAB:
            return self._activate("tab")
        elif key == pg.K_PAGEUP:
            return self._activate("up")
        elif key == pg.K_PAGEDOWN:
            return self._activate("down")
        elif key == pg.K_END:
            return self._activate("live")
        elif not self.on_title:
            if key == pg.K_BACKSPACE:
                self.entry = self.entry[:-1]
            elif key == pg.K_u and modifier:
                self.entry = ""
            elif not modifier and event.unicode.isprintable() and len(self.entry) < 128:
                self.entry += event.unicode
                self.offset = 0
        return True

    def scroll(self, delta):
        self.offset = max(0, min(len(self.lines) - 1, self.offset + delta))

    def render(self, now):
        view = self.display
        self._shown_prompt = self.pending
        if self.session.demo:
            self.session.demo.tick()
            view.draw_demo(self.session.demo)
            return view.finish()
        if self.session.status:
            self.session.status.tick(now)
            view.draw_system_status(self.session.status)
            return view.finish()
        if self.session.showing_specs:
            view.draw_system_specs()
            return view.finish()
        if self.session.active_help:
            view.draw_help(self.session.state.context.current_game, self.session.active_help, self.lines[-1])
            return view.finish()
        if self.on_title:
            view.draw_title(now)
            return view.finish()
        if self.boards and not self.offset:
            view.draw_analysis(self.boards, self.analyzed)
            return view.finish()
        if self.plot and self.plot.review and not self.offset:
            view.draw_review(self.plot)
            return view.finish()

        state = self.session.state.state
        waiting = self.pending is not None and not self.pending.done()
        navigation = self.session.typing_ahead or (waiting and state in (
            GameState.LOGIN, GameState.PLAYING, *MENUS, GameState.WISDOM
        ))
        choices = matches(self.session, self.lines[-1], self.entry) if navigation else ()
        main = (waiting and state == GameState.MAIN_MENU and self.lines[-1] == MAIN_PROMPT
                and not self.offset and not self.session.offering_chess)
        game = self.session.state.context.current_game
        instance = self.session.state.context.game_instance
        chess = game == "CHESS" and instance and instance.position and not self.offset
        chart = self.plot is not None and not self.expanded and not self.offset
        if chess:
            message = "CHECK!" if instance.position.is_check() else ""
            if instance.invalid_move:
                message = "ILLEGAL MOVE"
            view.draw_chess(instance.position, message)
        elif chart:
            view.draw_plot(self.plot, now)
        else:
            view.screen.fill(GLASS)
            heading = game or "REMOTE ACCESS"
            if state in (GameState.LEARNING, GameState.SCENARIOS, GameState.WISDOM):
                heading = "GAME ANALYSIS"
            view.header(heading, "DIALING" if state == GameState.DIAL_UP else "CONNECTED", MINT)
        lines = list(self.lines)
        if lines and not lines[-1]:
            lines.pop()
        end = max(0, len(lines) - self.offset)
        # Preserve the spacing of the original boards and multi-card hands.
        size = 22
        if game == "CHECKERS":
            size = 13
        elif game == "CHESS":
            size = 15
        elif game in ("BRIDGE", "HEARTS", "GIN RUMMY"):
            size = 13
        elif chart:
            size = 17
        font = view.font(size)
        line_height = size + (1 if size <= 15 else 4)
        top, bottom = (584 if chart else 76), 685
        rows = (bottom - top) // line_height
        visible = [] if chess or main else lines[max(0, end - rows):end]
        y = top + line_height // 2
        for line in visible:
            if line:
                selected = state == GameState.GAME_LIST and line.lstrip().partition(". ")[2] in choices
                image = font.render(line, True, AMBER if selected else view.ink)
                if image.get_width() > 1170:
                    image = pg.transform.smoothscale(image, (1170, image.get_height()))
                view.screen.blit(image, (56, y - image.get_height() // 2))
            y += line_height
        pg.draw.line(view.screen, RULE, (40, 694), (1240, 694))
        if self.pending is not None or self.entry or self.session.typing_ahead:
            text = "> " + self.entry[-48 if navigation else -75:]
            view.label(text, 56, 723, AMBER, 23)
            x = 56 + view.font(23).size(text)[0]
            suffix = ""
            if len(choices) == 1 and choices[0].startswith(self.entry.upper()):
                suffix = choices[0][len(self.entry):]
                if suffix:
                    view.label(suffix, x, 723, FAINT, 23)
            if int(now * 2) % 2 == 0:
                pg.draw.rect(view.screen, AMBER, (x, 712, 12, 23))
                if suffix:
                    view.label(suffix[0], x, 723, GLASS, 23)
        else:
            view.label("RECEIVING " + "." * (1 + int(now * 4) % 3), 56, 723, FAINT, 16)
        if self.offset:
            view.label(f"SCROLLBACK   {self.offset} LINES", 810, 723, AMBER, 16, "right")
        elif self.plot and not self.entry and waiting:
            view.label("LIST    TARGET <NAME>    MAP    LAUNCH    ABORT", 810, 723, FAINT, 15, "right")
        actions = ()
        if waiting:
            if state == GameState.PLAYING:
                actions = (("help", HELP_HINT), ("menu", MENU_HINT), ("demo", "DEMO"))
            elif state == GameState.LOGIN:
                actions = (("help", "HELP  SYSTEM DOCUMENTATION"),)
            elif state in (*MENUS, GameState.WISDOM):
                actions = (("menu", MENU_HINT),)
                if not main and not self.session.offering_chess:
                    actions += (("help", "HELP  COMMANDS"),)
        view.footer(actions=actions, scroll=True)
        if main:
            view.draw_main_menu(choices)
        if navigation:
            view.navigation(choices)
        return view.finish()

    def present(self, now):
        canvas = self.render(now)
        rect = canvas.get_rect().fit(self.screen.get_rect())
        if rect.width and rect.height:
            self.screen.fill((0, 0, 0))
            image = canvas if rect.size == SIZE else pg.transform.smoothscale(canvas, rect.size)
            self.screen.blit(image, rect)
            pg.display.flip()
        self.dirty = False

    async def run(self):
        task = asyncio.create_task(self.session.run())
        clock = asyncio.get_running_loop().time
        previous = 0
        try:
            await asyncio.sleep(0)  # Let the session set up its first screen before polling.
            while not task.done():
                for event in pg.event.get():
                    if not self.event(event):
                        return
                now = clock()
                interval = 1 / 20 if self.on_title else .2
                if self.session.status and self.session.status.animate:
                    interval = .125
                if self.dirty or now - previous >= interval:
                    self.present(now)
                    previous = now
                await asyncio.sleep(max(.002, 1 / 60 - (clock() - now)))
            await task
        finally:
            if not task.done():
                task.cancel()
                with contextlib.suppress(asyncio.CancelledError):
                    await task


def run_app(**options):
    try:
        pg.display.init()
        if pg.display.get_driver() == "offscreen":
            raise RuntimeError("No desktop display available")
        pg.font.init()
        pg.display.set_caption(APP_TITLE)
        # Set the runtime icon before SDL creates the first window.
        with contextlib.suppress(OSError, pg.error):
            pg.display.set_icon(pg.image.load(ASSETS_DIR / "wopr.png"))
        pg.key.set_repeat(400, 45)
        window = Window(**options)
        asyncio.run(window.run())
    finally:
        pg.quit()
