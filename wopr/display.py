"""Vector plotting surface and CRT text. All coordinates use a 1280 by 800 glass area."""

import json
import textwrap
from datetime import datetime, timezone

import pygame as pg

from . import system_specs
from .config import ASSETS_DIR, MAPS_DIR
from .game_help import DEMO_HINT, MENU_HINT, RETURN_HINT, Guide
from .navigation import MAIN_OPTIONS, preview

SIZE = (1280, 800)
GLASS = (3, 10, 15)
MINT = (126, 252, 199)
ICE = (162, 229, 245)
AMBER = (255, 191, 100)
RED = (255, 86, 72)
FAINT = (75, 144, 151)
RULE = (25, 73, 87)
GRID = (11, 41, 56)
CHART = pg.Rect(68, 0, 1144, 418)


def project(longitude, latitude):
    """Same projection for land, cursor, paths and impacts. North is up."""
    return (round(CHART.left + (longitude + 180) / 360 * CHART.width),
            round((88 - latitude) / 148 * CHART.height))


def point(target):
    return project(target.longitude, target.latitude)


def arc(start, end, t, height):
    x, y = start
    return (round(x + (end[0] - x) * t),
            round(y + (end[1] - y) * t - 4 * height * t * (1 - t)))


def cross(surface, color, center, length):
    x, y = center
    pg.draw.line(surface, color, (x - length, y), (x + length, y))
    pg.draw.line(surface, color, (x, y - length), (x, y + length))


def wordmark(surface):
    # Custom single-stroke lettering, chamfered to resemble a vector plotter.
    paths = [
        [(0, 0), (0, 56), (12, 68), (32, 68), (43, 56), (54, 68),
         (74, 68), (86, 56), (86, 0)],
        [(43, 56), (43, 22)],
        [(125, 0), (177, 0), (190, 13), (190, 55), (177, 68),
         (125, 68), (112, 55), (112, 13), (125, 0)],
        [(217, 68), (217, 0), (283, 0), (295, 12), (295, 29),
         (283, 41), (217, 41)],
        [(322, 68), (322, 0), (388, 0), (400, 12), (400, 27),
         (388, 39), (322, 39)],
        [(365, 39), (400, 68)],
    ]
    for width, color in ((13, MINT), (5, (12, 56, 53)), (1, MINT)):
        for path in paths:
            coords = [(x + 440, y + 75) for x, y in path]
            pg.draw.lines(surface, color, False, coords, width)
            for pos in coords:
                if width > 1:
                    pg.draw.circle(surface, color, pos, width // 2)


class Display:
    def __init__(self, config):
        self.ink = {"amber": AMBER, "white": (225, 233, 235)}.get(config.color_scheme, MINT)
        self.font_path = pg.font.match_font("menlo,consolas,dejavusansmono,liberationmono,couriernew")
        self._fonts = {}
        self._cabinet = None
        self._cabinet_fallback = False
        self.controls: dict[str, pg.Rect] = {}
        self.hovered = None
        self.fullscreen = False
        self.screen = pg.Surface(SIZE)
        self.title = self.make_title()
        self.chart = self.make_chart()
        self.scan = pg.Surface(SIZE, pg.SRCALPHA)
        for y in range(0, SIZE[1], 3):
            pg.draw.line(self.scan, (0, 0, 0, 56 if config.scanlines else 25), (0, y), (1279, y))

    def font(self, size):
        if size not in self._fonts:
            self._fonts[size] = pg.font.Font(self.font_path, size)
        return self._fonts[size]

    def label(self, text, x, y, color=ICE, size=17, align="left", surface=None):
        image = self.font(size).render(text, True, color)
        rect = image.get_rect(centery=y)
        setattr(rect, align, x)
        (surface if surface is not None else self.screen).blit(image, rect)

    def make_title(self):
        page = pg.Surface(SIZE)
        page.fill(GLASS)
        wordmark(page)
        self.label("W A R   O P E R A T I O N   P L A N   R E S P O N S E",
                   640, 177, MINT, 15, "centerx", page)
        self.label("[ ENTER ]   CONNECT", 640, 693, AMBER, 24, "centerx", page)
        self.label("2400 BAUD    /    8 DATA BITS    /    NO PARITY", 640, 731,
                   FAINT, 15, "centerx", page)
        return page

    def make_chart(self):
        # Coastlines from Natural Earth 1:110m (GeoPandas 0.14.4), with shared
        # political boundaries removed. The bundled contours require no network.
        outlines = json.loads((MAPS_DIR / "coasts.json").read_text(encoding="utf-8"))
        plane = pg.Surface((SIZE[0], CHART.height))
        plane.fill(GLASS)
        pg.draw.rect(plane, (4, 15, 24), CHART)
        rings = [[project(*pair) for pair in ring] for ring in outlines]
        for ring in rings:
            pg.draw.polygon(plane, (9, 42, 58), ring)
        # Stipple the land like a low-persistence plotter.
        for y in range(0, CHART.height, 4):
            for x in range(CHART.left + (y % 8), CHART.right, 8):
                if plane.get_at((x, y)).g == 42:
                    plane.set_at((x, y), (36, 103, 122))
        for lon in range(-180, 181, 15):
            x, _ = project(lon, 0)
            pg.draw.line(plane, GRID, (x, 0), (x, CHART.height))
            if lon % 30 == 0:
                pg.draw.line(plane, FAINT, (x, 0), (x, 6))
                pg.draw.line(plane, FAINT, (x, CHART.height - 7), (x, CHART.height))
        for lat in range(-45, 90, 15):
            _, y = project(0, lat)
            pg.draw.line(plane, RULE if not lat else GRID, (CHART.left, y), (CHART.right, y))
            if lat % 30 == 0:
                value = f"{abs(lat):02}" + ("S" if lat < 0 else "N" if lat > 0 else " ")
                self.label(value, 54, y, FAINT, 14, "right", plane)
                self.label(value, 1227, y, FAINT, 14, "left", plane)
                for lon in range(-150, 180, 30):
                    cross(plane, (25, 76, 91), project(lon, lat), 2)
        for ring in rings:
            pg.draw.aalines(plane, (67, 185, 224), True, ring)
        pg.draw.rect(plane, RULE, CHART, 1)
        return plane

    def header(self, title, status, color):
        screen = self.screen
        pg.draw.line(screen, RULE, (38, 52), (1242, 52))
        pg.draw.circle(screen, MINT, (52, 30), 10, 1)
        cross(screen, MINT, (52, 30), 14)
        pg.draw.circle(screen, MINT, (52, 30), 3)
        self.label("NORAD", 80, 30, MINT, 19)
        self.label("/  " + title, 156, 30, ICE, 17)
        self.label(status, 1035, 30, color, 16, "right")
        self.label(datetime.now(timezone.utc).strftime("%H:%M:%S UTC"), 1240, 30, ICE, 16, "right")

    def _button(self, key, label, x, color, *, right=False, y=760):
        width = self.font(17).size(label)[0] + 24
        rect = pg.Rect(x - width if right else x, y, width, 33)
        self.controls[key] = rect
        hover = self.hovered == key
        pg.draw.rect(self.screen, color if hover else (7, 25, 33), rect, border_radius=4)
        pg.draw.rect(self.screen, color if hover else RULE, rect, 1, border_radius=4)
        self.label(label, rect.centerx, rect.centery, GLASS if hover else color, 17, "centerx")
        return rect

    def navigation(self, choices):
        """Preview completions next to the input without changing the command."""
        back = self._button("back", "ESC  BACK", 1240, ICE, right=True, y=707)
        text = preview(choices, 21) or "COMPLETE"
        self._button("tab", f"TAB  {text}", back.left - 10, MINT if len(choices) == 1 else FAINT,
                     right=True, y=707)

    def footer(self, hint="", *, actions=(), scroll=False):
        """Draw controls and record their exact bounds on the logical canvas."""
        pg.draw.line(self.screen, RULE, (38, 754), (1242, 754))
        self.controls.clear()
        x = 40
        for key, label in actions:
            x = self._button(key, label, x, AMBER).right + 10
        if hint:
            self.label(hint, x, 776, FAINT, 15)
        close = self._button("exit", "CTRL+Q  EXIT", 1240, ICE, right=True)
        mode = "F11  WINDOWED" if self.fullscreen else "F11  FULL SCREEN"
        toggle = self._button("fullscreen", mode, close.left - 10, ICE, right=True)
        if scroll:
            buttons = (("up", "PGUP  UP"), ("down", "PGDN  DOWN"), ("live", "END  LIVE"))
            width = sum(self.font(17).size(label)[0] + 24 for _, label in buttons) + 20
            x = (x + toggle.left - width) // 2
            for key, label in buttons:
                x = self._button(key, label, x, MINT).right + 10

    def draw_help(self, game: str, guide: Guide, prompt: str):
        self.screen.fill(GLASS)
        self.header(game, "GAME INSTRUCTIONS", AMBER)
        self.label(guide.goal, 68, 111, ICE, 22)
        self.label("COMMAND", 68, 185, FAINT, 17)
        self.label("HOW TO PLAY", 356, 185, FAINT, 17)
        pg.draw.line(self.screen, RULE, (68, 207), (1212, 207))
        for index, (command, description) in enumerate(guide.commands):
            y = 245 + index * 49
            self.label(command, 68, y, AMBER, 21)
            self.label(description, 356, y, MINT, 20)
        pg.draw.line(self.screen, RULE, (68, 600), (1212, 600))
        self.label(guide.leave, 68, 626, ICE, 19)
        self.label(DEMO_HINT, 68, 657, ICE, 19)
        self.label("CURRENT PROMPT", 68, 706, FAINT, 17)
        self.label(prompt.strip(), 277, 706, MINT, 19)
        self.footer(actions=(("return", RETURN_HINT), ("back", "ESC  BACK"), ("menu", MENU_HINT)))

    def draw_main_menu(self, choices):
        """Menu rows share the same click handling as the footer controls."""
        self.label("MAIN MENU", 215, 150, MINT, 42)
        self.label("SHALL WE PLAY A GAME?", 1065, 153, ICE, 21, "right")
        pg.draw.line(self.screen, RULE, (215, 200), (1065, 200))
        for i, (command, detail) in enumerate(MAIN_OPTIONS):
            key = command.lower().replace(" ", "_")
            y = 253 + i * 84
            rect = pg.Rect(215, y - 34, 850, 68)
            self.controls[key] = rect
            selected = self.hovered == key or command in choices
            color = AMBER if selected else MINT
            if selected:
                pg.draw.rect(self.screen, (26, 32, 31), rect)
                pg.draw.rect(self.screen, AMBER, (215, rect.top, 3, 68))
            self.label(">", 236, y, color if selected else FAINT, 24)
            self.label(command, 278, y, color, 26)
            self.label(detail.upper(), 1039, y, ICE if selected else FAINT, 19, "right")
        pg.draw.line(self.screen, RULE, (215, 558), (1065, 558))
        self.label("TYPE A COMMAND OR CLICK AN OPTION", 215, 601, ICE, 17)
        self.label("2400 BAUD", 1065, 601, FAINT, 17, "right")

    def _draw_cabinet(self, frame, status=None):
        page = self.screen
        pg.draw.rect(page, (4, 15, 24), frame)
        grid = (8, 30, 41) if status else GRID
        for offset in range(16, frame.width, 32):
            pg.draw.line(page, grid, (frame.left + offset, frame.top), (frame.left + offset, frame.bottom))
            pg.draw.line(page, grid, (frame.left, frame.top + offset), (frame.right, frame.top + offset))
        pg.draw.rect(page, RULE, frame, 1)
        for corner in (frame.topleft, frame.topright, frame.bottomleft, frame.bottomright):
            cross(page, FAINT, corner, 8)
        if self._cabinet is None:
            try:
                self._cabinet = pg.image.load(ASSETS_DIR / "wopr.png")
                # Leave headroom for the CRT glow so the cabinet lettering stays legible.
                self._cabinet.set_alpha(150)
            except (OSError, pg.error):
                self._cabinet_fallback = True
                self._cabinet = pg.Surface(frame.size, pg.SRCALPHA)
                for i, line in enumerate(system_specs.CABINET.splitlines()):
                    self.label(line, 42, 143 + 27 * i, MINT, 22, surface=self._cabinet)
        rect = self._cabinet.get_rect(center=frame.center)
        page.blit(self._cabinet, rect)
        if status and not self._cabinet_fallback:
            self._draw_lamps(rect, status)

    def _draw_lamps(self, rect, status):
        """Map bulbs onto the sloped panels in art/wopr.svg at native resolution."""
        colors = ((58, 23, 22), (168, 46, 16), (245, 98, 24), (255, 191, 81))
        bits = status.register

        def bulb(x, y, level, radius=4):
            center = rect.left + round(x), rect.top + round(y)
            pg.draw.circle(self.screen, colors[0], center, radius + 1)
            if level:
                pg.draw.circle(self.screen, colors[level], center, radius)
            if level >= 2:
                pg.draw.circle(self.screen, (255, 233, 146) if level == 3 else AMBER, center, radius - 2)

        # The bright column travels across the main matrix. The low bits of
        # each register row shift more slowly in the opposite direction.
        for row in range(5):
            for col in range(17):
                x = 11 * col
                sweep = (status.cycle - col - row // 2) % 21
                register = bits >> ((row * 7 + col) % 31)
                level = 3 - sweep if sweep < 3 else register & 3
                bulb(145 + x, 241 + 11 * row - .2 * x, level)
        for row in range(3):
            for col in range(4):
                i = 4 * row + col
                for bank in range(2):
                    bit = (bits >> (12 * bank + i)) & 1
                    x = 19 + 57 * bank + 10 * col
                    bulb(356 + x, 167 + 10 * row - .2 * x, bit * 3)
                    x = 10 * col + 2 * bank
                    bulb(84 + .83 * x, 225 + .29 * x + 10 * row + 25 * bank, 1 + 2 * bit, 3)
                    bulb(27 + 6.5 * col, 186 + 2.4 * col + 8 * row + 19.2 * bank, 2 * bit, 3)

    def draw_system_status(self, status):
        page = self.screen
        page.fill(GLASS)
        self.header("SYSTEM STATUS", "ONLINE", MINT)
        self.label("WOPR", 60, 101, MINT, 37)
        self.label(system_specs.NAME, 605, 102, ICE, 19, "right")
        self._draw_cabinet(pg.Rect(60, 144, 544, 544), status)
        self.label("DATA REGISTER", 60, 718, ICE, 15)
        for bit in range(32):
            on = status.register & (1 << (31 - bit))
            pg.draw.rect(page, AMBER if on else RULE, (203 + 12 * bit + 7 * (bit // 8), 711, 8, 14))

        self.label("CPU UTILIZATION", 656, 102, ICE, 21)
        self.label(f"{status.cpu}%", 1220, 98, MINT, 37, "right")
        plot = pg.Rect(658, 144, 560, 146)
        pg.draw.rect(page, (4, 15, 24), plot)
        for n in range(13):
            x = plot.left + round(plot.width * n / 12)
            pg.draw.line(page, RULE if n % 2 == 0 else GRID, (x, plot.top), (x, plot.bottom))
        for n in range(5):
            y = plot.top + round(plot.height * n / 4)
            pg.draw.line(page, RULE if n % 2 == 0 else GRID, (plot.left, y), (plot.right, y))
        trace = [(plot.left + round(plot.width * i / 60), plot.bottom - round(load * plot.height / 100))
                 for i, load in enumerate(status.history)]
        for x, y in trace:
            pg.draw.line(page, (12, 59, 53), (x, y), (x, plot.bottom - 1))
        pg.draw.lines(page, MINT, False, trace, 2)
        pg.draw.aalines(page, MINT, False, trace)
        pg.draw.circle(page, AMBER, trace[-1], 5)
        self.label("-30 SEC", 658, 308, FAINT, 15)
        self.label("-15 SEC", plot.centerx, 308, FAINT, 15, "centerx")
        self.label("NOW", 1218, 308, FAINT, 15, "right")
        for group, title in enumerate(("PROCESSOR  /  I/O", "POWER  /  COOLING")):
            y = 350 + group * 209
            self.label(title, 658, y, AMBER, 17)
            pg.draw.line(page, RULE, (856, y), (1218, y))
            for row, (label, value) in enumerate(status.readings[group * 4:group * 4 + 4]):
                line = y + (row + 1) * 39
                self.label(label, 658, line, ICE, 19)
                self.label(value, 1218, line, MINT, 21, "right")
        self.footer("SIMULATED READINGS", actions=(("return", "ENTER  RETURN"), ("back", "ESC  BACK")))

    def draw_system_specs(self):
        """Show the same cabinet used by the application icon at its native size."""
        page = self.screen
        page.fill(GLASS)
        self.header(system_specs.TITLE, "ONLINE", MINT)
        frame = pg.Rect(60, 110, 544, 544)
        self._draw_cabinet(frame)
        self.label("FIG. 01    /    COMPUTER CABINET", frame.centerx, 691, ICE, 16, "centerx")

        self.label("WOPR", 666, 155, MINT, 64)
        self.label(system_specs.NAME, 669, 222, ICE, 24)
        pg.draw.line(page, RULE, (668, 260), (1216, 260))
        for i, (field, value) in enumerate(system_specs.FIELDS):
            y = 308 + i * 65
            self.label(field, 669, y, FAINT, 18)
            self.label(value, 863, y, AMBER if field == "CALL SIGN" else MINT, 21)
        pg.draw.line(page, RULE, (668, 678), (1216, 678))
        self.footer(actions=(("return", system_specs.RETURN), ("back", "ESC  BACK")))

    def draw_title(self, now):
        self.screen.blit(self.title, (0, 0))
        self.header("COMMAND NETWORK", "STANDBY", AMBER)
        self.screen.blit(self.chart, (0, 212))
        # Fictional relay symbols pulse on the standby chart.
        nodes = [(-105, 39), (-72, 43), (-153, 62), (-1, 52), (30, 60),
                 (104, 53), (139, 36), (134, -24), (12, 42), (-47, -16), (-157, 21)]
        for i, coords in enumerate(nodes):
            x, y = project(*coords)
            y += 212
            pg.draw.circle(self.screen, AMBER, (x, y), 3)
            cross(self.screen, AMBER, (x, y), 6)
            t = (now * 0.5 + i * 0.33) % 1
            if t < 0.62:
                pg.draw.circle(self.screen, (int(206 - t * 235), int(158 - t * 164), 62),
                               (x, y), int(7 + 22 * t), 1)
        if int(now * 2) % 2 == 0:
            pg.draw.rect(self.screen, AMBER, (795, 681, 12, 23))
        self.footer("WOPR   /   REMOTE ACCESS TERMINAL")

    def draw_demo(self, demo):
        self.screen.fill(GLASS)
        self.header("DEMO  /  " + demo.name, demo.status, AMBER)
        frame = demo.frame
        if frame.board is not None:
            self._chess_board(frame.board)
        else:
            lines = frame.body.strip("\n").splitlines()
            size = min(30, 1010 // max(map(len, lines)), 560 // len(lines) - 2)
            y = 373 - (len(lines) - 1) * (size + 2) // 2
            x = 375 - max(self.font(size).size(line)[0] for line in lines) // 2
            for line in lines:
                if line:
                    self.label(line, x, y, self.ink, size)
                y += size + 2
        pg.draw.line(self.screen, RULE, (728, 100), (728, 655))
        self.label("EXAMPLE     " + demo.progress, 770, 145, ICE, 19)
        pg.draw.rect(self.screen, RULE, (770, 179, 430, 4))
        pg.draw.rect(self.screen, MINT, (770, 179, 430 * (demo.index + 1) // len(demo.frames), 4))
        self.label(frame.actor, 770, 255, MINT, 23)
        self.label(frame.command, 770, 313, AMBER, min(34, 680 // len(frame.command)))
        for n, line in enumerate(textwrap.wrap(frame.lesson, width=34)):
            self.label(line, 770, 399 + n * 31, ICE, 21)
        self.label("YOUR GAME IS ON HOLD", 770, 630, FAINT, 18)
        self.label("> " + demo.entry if demo.entry else "ESC OR TYPE STOP TO RETURN", 55, 718, ICE, 18)
        actions = (("step", "ENTER  RETURN"),) if demo.done else (
            ("hold", "SPACE  RESUME" if demo.paused else "SPACE  PAUSE"), ("step", "ENTER  STEP")
        )
        self.footer(actions=(*actions, ("back", "ESC  BACK")))

    def _chess_board(self, board):
        last = board.peek() if board.move_stack else None
        for row in range(8):
            self.label(str(8 - row), 68, 133 + 70 * row, FAINT, 18, "centerx")
            self.label("ABCDEFGH"[row], 133 + 70 * row, 674, FAINT, 18, "centerx")
            for col in range(8):
                square = (7 - row) * 8 + col
                rect = pg.Rect(98 + 70 * col, 98 + 70 * row, 70, 70)
                pg.draw.rect(self.screen, GRID if (row + col) % 2 else RULE, rect)
                if last and square in (last.from_square, last.to_square):
                    pg.draw.rect(self.screen, AMBER, rect, 2)
                piece = board.piece_at(square)
                if piece:
                    symbol = piece.unicode_symbol()
                    if self.font(46).metrics(symbol)[0] is None:
                        symbol = piece.symbol()
                    self.label(symbol, *rect.center, MINT if piece.color else AMBER, 46, "centerx")

    def draw_chess(self, board, message):
        self.screen.fill(GLASS)
        self.header("CHESS", "YOUR MOVE" if board.turn else "THINKING", MINT)
        self._chess_board(board)
        last = board.peek() if board.move_stack else None
        self.label("WHITE   /   YOU", 757, 158, MINT, 22)
        self.label("BLACK   /   WOPR", 757, 208, AMBER, 22)
        if last:
            self.label(f"LAST MOVE    {last.uci().upper()}", 757, 305, ICE, 23)
        if message:
            self.label(message, 757, 359, AMBER, 23)
        self.label("ENTER MOVE    E2E4  /  Nf3", 757, 506, ICE, 20)
        self.label("CASTLE        O-O  /  O-O-O", 757, 547, ICE, 20)
        self.label("RESIGN        QUIT", 757, 609, FAINT, 18)

    def draw_analysis(self, boards, total):
        self.screen.fill(GLASS)
        done = len(boards) == 9 and " " not in boards[8]
        self.header("GAME ANALYSIS", "COMPLETE" if done else "COMPUTING", MINT if done else AMBER)
        self.label("TIC-TAC-TOE", 828, 227, ICE, 32)
        self.label("OPTIMAL PLAY", 830, 283, FAINT)
        self.label(f"OPENING    {len(boards):02} / 09", 830, 326, AMBER, 22)
        self.label(f"{total:,}", 828, 452, MINT, 42)
        self.label("GAMES ANALYZED", 830, 505, FAINT)
        for n in range(9):
            x, y = 174 + n % 3 * 212, 184 + n // 3 * 214
            active = not done and n == len(boards) - 1
            color = AMBER if active else FAINT if n in boards else RULE
            for delta in (-25, 25):
                pg.draw.line(self.screen, color, (x + delta, y - 75), (x + delta, y + 75), 2)
                pg.draw.line(self.screen, color, (x - 75, y + delta), (x + 75, y + delta), 2)
            board = boards.get(n, "")
            for cell, mark in enumerate(board):
                a, b = x + (cell % 3 - 1) * 50, y + (cell // 3 - 1) * 50
                if mark == "X":
                    pg.draw.line(self.screen, MINT, (a - 13, b - 13), (a + 13, b + 13), 3)
                    pg.draw.line(self.screen, MINT, (a - 13, b + 13), (a + 13, b - 13), 3)
                elif mark == "O":
                    pg.draw.circle(self.screen, ICE, (a, b), 16, 3)
            if board and " " not in board:
                self.label("DRAW", x, y + 94, MINT, 15, "centerx")
        self.footer("STRATEGY EVALUATION     /     SELF PLAY")

    def draw_review(self, plot):
        """Revisit the same chart with a running history of completed exchanges."""
        review = plot.review
        number, runs = review.number, review.runs
        finished = number == len(runs) and plot.progress >= 1
        self.screen.fill(GLASS)
        self.header("GLOBAL THERMONUCLEAR WAR", "COMPLETE" if finished else "SELF PLAY", AMBER)
        self.label(f"SCENARIO  {number:02} / {len(runs):02}", 68, 80, MINT, 20)
        self.label("WAVES   " + runs[number - 1].label, 1212, 80, ICE, 18, "right")
        self.screen.blit(self.chart, (0, 115))
        self.draw_tracks(plot, 115)

        # A persistent row of marks shows the acceleration without flashing the screen.
        step = CHART.width / len(runs)
        complete = number if plot.progress >= 1 else number - 1
        for i in range(len(runs)):
            color = AMBER if i < complete else RULE
            pg.draw.rect(self.screen, color, (68 + int(step * i), 552, int(step) - 3, 7))
        self.label("RUN", 68, 594, FAINT, 16)
        self.label("RECORDED WAVES", 206, 594, FAINT, 16)
        self.label("TRACKS", 826, 594, FAINT, 16, "right")
        self.label("OUTCOME", 1212, 594, FAINT, 16, "right")
        for index in range(max(1, number - 3), number + 1):
            run = runs[index - 1]
            y = 722 - (number - index) * 31
            ink = MINT if index == number else FAINT
            self.label(f"{index:02}", 68, y, ink, 19)
            self.label(run.label, 206, y, ink, 19)
            self.label(f"{len(run.tracks):02}", 826, y, ink, 19, "right")
            self.label(run.outcome if index <= complete else "COMPUTING", 1212, y, ink, 19, "right")
        self.footer("SCENARIO REVIEW    /    ORIGINAL EXCHANGE" if finished else
                    "SCENARIO REVIEW    /    AUTOMATIC")

    def draw_plot(self, plot, now):
        self.screen.fill(GLASS)
        self.header("GLOBAL THERMONUCLEAR WAR", f"DEFCON  {plot.defcon}",
                    RED if plot.defcon == 1 else AMBER)
        self.label(f"COMMAND   {plot.side}", 68, 78, MINT, 17)
        self.label(f"WAVE  {plot.wave:02}    TRACKS  {len(plot.incoming):02}" if plot.wave else
                   f"TARGETS  {len(plot.selected):02}", 1212, 78, AMBER, 17, "right")
        offset = 123
        self.screen.blit(self.chart, (0, offset))
        for target in plot.selected:
            x, y = point(target)
            cross(self.screen, AMBER, (x, y + offset), 11)
            pg.draw.circle(self.screen, AMBER, (x, y + offset), 7, 1)
        if plot.selected and not plot.wave:
            x, y = point(plot.selected[-1])
            self.label(plot.selected[-1].name, max(260, min(x, 1020)), y + offset + 25,
                       AMBER, 16, "centerx")
        for target in plot.hits:
            x, y = point(target)
            self.impact(x, y + offset, 1)
        self.draw_tracks(plot, offset)
        self.label("SIMULATION", 68, 564, FAINT, 15)
        self.label("IN PROGRESS" if plot.wave else "AWAITING ORDERS", 1212, 564, ICE, 15, "right")

    def draw_tracks(self, plot, offset):
        for i, target in enumerate(plot.incoming):
            start = project(-100, 38) if target.side == "USSR" else project(58, 54)
            end = point(target)
            # Screen-space curves, deliberately schematic.
            height = min(91 + 7 * (i % 3), min(start[1], end[1]) + 17)
            t = min(1, max(0, (plot.progress - .025 * (i % 5)) * 1.28))
            path = [arc(start, end, t * k / 96, height) for k in range(97)]
            coords = [(x, y + offset) for x, y in path]
            returning = plot.review and target.side == plot.side
            pg.draw.lines(self.screen, (99, 73, 32) if returning else (117, 42, 39), False, coords, 3)
            pg.draw.aalines(self.screen, AMBER if returning else RED, False, coords)
            x, y = coords[-1]
            if t < 1:
                pg.draw.circle(self.screen, (255, 241, 180), (x, y), 4)
            else:
                self.impact(x, y, min(1, (plot.progress - 0.78) * 5))

    def impact(self, x, y, t):
        for direction in (-1, 1):
            pg.draw.line(self.screen, RED, (x - 5, y - 5 * direction), (x + 5, y + 5 * direction), 2)
        if t < 1:
            pg.draw.circle(self.screen, AMBER, (x, y), max(3, int(25 * t)), 2)
            pg.draw.circle(self.screen, RED, (x, y), max(2, int(15 * (1 - t))))

    def finish(self):
        bloom = pg.transform.smoothscale(self.screen, (320, 200))
        bloom = pg.transform.gaussian_blur(bloom, 2)
        self.screen.blit(pg.transform.smoothscale(bloom, SIZE), (0, 0), special_flags=pg.BLEND_RGB_ADD)
        self.screen.blit(self.scan, (0, 0))
        return self.screen
