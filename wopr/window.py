"""Native window for WOPR. SDL events and story coroutines share the main thread."""

import asyncio
import contextlib
from collections import deque

import pygame as pg

from .config import APP_TITLE
from .core.state import GameState
from .display import AMBER, FAINT, GLASS, MINT, RULE, SIZE, Display
from .game_help import HELP_HINT
from .session import Session


class Window:
    def __init__(self, fullscreen=False, debug=False, **options):
        self.lines = deque([""], maxlen=1200)
        self.entry = ""
        self.queued = None
        self.pending = None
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

    def submit(self):
        line = self.entry.strip()
        if self.pending is None:
            # A quick reply to a question can arrive during its trailing delay.
            # Never queue commands during a game or launch confirmation.
            if not line or self.queued is not None or self.session.state.state not in (
                GameState.GREETING, GameState.GAME_LIST, GameState.WISDOM
            ):
                return
            self.queued = line
        elif self.pending.done():
            return
        else:
            self.pending.set_result(line)
        self.entry = ""
        if self.session.active_help or (line.upper() == "HELP" and self.session.state.state == GameState.PLAYING):
            # Keep the map/list and scroll position exactly as they were.
            return
        self.offset = 0
        if self.plot:
            self.expanded = line.upper().split(" ", 1)[0] in {"LIST", "HINT", "STATUS"}
        if self.session.audio:
            self.session.audio.play("terminal_beep")

    def event(self, event):
        """Return False on an explicit request to close this window."""
        if event.type == pg.QUIT:
            return False
        if event.type in (pg.KEYDOWN, pg.WINDOWRESIZED, pg.WINDOWEXPOSED, pg.MOUSEWHEEL):
            self.dirty = True
        if self.session.active_help and event.type == pg.MOUSEWHEEL:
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
            return False
        if key == pg.K_F11 or (key == pg.K_RETURN and event.mod & pg.KMOD_ALT):
            self.set_mode(not self.fullscreen)
        elif key == pg.K_ESCAPE and self.fullscreen:
            self.set_mode(False)
        elif key in (pg.K_RETURN, pg.K_KP_ENTER):
            self.submit()
        elif self.session.active_help:
            return True
        elif key == pg.K_PAGEUP:
            self.scroll(12)
        elif key == pg.K_PAGEDOWN:
            self.scroll(-12)
        elif key == pg.K_END:
            self.offset = 0
        elif not self.on_title:
            if key == pg.K_BACKSPACE:
                self.entry = self.entry[:-1]
            elif key == pg.K_ESCAPE or (key == pg.K_u and modifier):
                self.entry = ""
            elif not modifier and event.unicode.isprintable() and len(self.entry) < 128:
                self.entry += event.unicode
                self.offset = 0
        return True

    def scroll(self, delta):
        self.offset = max(0, min(len(self.lines) - 1, self.offset + delta))

    def render(self, now):
        view = self.display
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
        visible = [] if chess else lines[max(0, end - rows):end]
        y = top + line_height // 2
        for line in visible:
            if line:
                image = font.render(line, True, view.ink)
                if image.get_width() > 1170:
                    image = pg.transform.smoothscale(image, (1170, image.get_height()))
                view.screen.blit(image, (56, y - image.get_height() // 2))
            y += line_height
        pg.draw.line(view.screen, RULE, (40, 694), (1240, 694))
        if self.pending is not None or self.entry:
            text = "> " + self.entry[-75:]
            view.label(text, 56, 723, AMBER, 23)
            if int(now * 2) % 2 == 0:
                x = 59 + view.font(23).size(text)[0]
                pg.draw.rect(view.screen, AMBER, (x, 712, 12, 23))
        else:
            view.label("RECEIVING " + "." * (1 + int(now * 4) % 3), 56, 723, FAINT, 16)
        if self.offset:
            hint = f"SCROLLBACK   {self.offset} LINES     END  LIVE"
        elif self.plot:
            hint = "LIST    TARGET <NAME>    MAP    LAUNCH    ABORT"
        elif state == GameState.LOGIN:
            hint = "LOGON    /    HELP FOR SYSTEM DOCUMENTATION"
        elif state == GameState.GAME_LIST:
            hint = "LIST  GAMES     HELP  COMMANDS     QUIT  DISCONNECT"
        else:
            hint = "PGUP / PGDN  SCROLL     END  LIVE"
        waiting_in_game = state == GameState.PLAYING and self.pending is not None
        view.footer(hint, action=HELP_HINT if waiting_in_game else None)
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
        pg.key.set_repeat(400, 45)
        window = Window(**options)
        asyncio.run(window.run())
    finally:
        pg.quit()
