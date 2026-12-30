"""Shared command choices and one-screen navigation for both displays."""

from .core import GameState

MAIN_OPTIONS = (
    ("GAMES", "Select a game"),
    ("SYSTEM STATUS", "Monitor WOPR"),
    ("HELP", "List commands"),
    ("QUIT", "Disconnect"),
)
MAIN_PROMPT = "ENTER COMMAND: "
MAIN_TEXT = "MAIN MENU\n\n" + "".join(
    f"  {command:<18}{detail.upper()}\n" for command, detail in MAIN_OPTIONS
) + "\n" + MAIN_PROMPT
MENUS = (GameState.MAIN_MENU, GameState.GAME_LIST)
MENU = ("MENU", "BACK", "MAIN MENU")
SELECTION = (*MENU, "LIST", "GAMES", "QUIT", "EXIT", "BYE", "LOGOFF", "LOGOUT", "YES", "NO")
MENU_COMMANDS = (*SELECTION, "HELP", "HINT", "COMMANDS", "SHALL WE PLAY A GAME?", "SYSTEM STATUS")
IN_GAME = (*MENU, "HELP", "DEMO", "QUIT")
MOVES = {
    "CHESS": ("BOARD", "RESIGN"),
    "CHECKERS": ("BOARD",),
    "FALKEN'S MAZE": ("UP", "DOWN", "LEFT", "RIGHT"),
    "POKER": ("DISCARD", "KEEP", "FOLD"),
}


def _moves(game: str, prompt: str, prefix: str) -> tuple[str, ...]:
    if game == "BLACK JACK" and "(H)IT" in prompt:
        return ("HIT", "STAND", "DOUBLE")
    if game == "GIN RUMMY":
        if prompt.startswith("DRAW"):
            return ("HAND", "DRAW DECK", "DRAW DISCARD") if "DISCARD" in prompt else ("HAND", "DRAW DECK")
        if "CANCEL" in prompt:
            return ("HAND", "CANCEL")
        return ("HAND", "DISCARD", "KNOCK", "GIN")
    if game == "HEARTS":
        return ("HAND", "SCORE", "PASS" if prompt.startswith("PASS") else "PLAY")
    if game == "BRIDGE":
        if not prompt.startswith("YOUR BID"):
            return ("PLAY",)
        parts = prefix.split()
        if len(parts) >= 2 and parts[0] == "BID" and parts[1] in "1234567" and len(parts[1]) == 1:
            return tuple(f"BID {parts[1]} {suit}" for suit in ("CLUBS", "DIAMONDS", "HEARTS", "SPADES", "NO TRUMP"))
        return ("BID", "PASS")
    if game == "GLOBAL THERMONUCLEAR WAR":
        if prompt.startswith("SELECT"):
            return ("UNITED STATES", "SOVIET UNION", "ABORT")
        return ("LIST", "MAP", "TARGET", "STATUS", "HINT", "LAUNCH", "ABORT")
    if game == "THEATERWIDE TACTICAL WARFARE" and prompt.startswith("AMOUNT"):
        return ("CANCEL",)
    return MOVES.get(game, ())


def menu_matches(dialogue, prefix: str) -> tuple[str, ...]:
    """Show matching commands and titles before looking for shortcuts inside names."""
    if prefix.startswith("LIST "):
        return ("LIST GAMES",) if "LIST GAMES".startswith(prefix) else ()
    if prefix.startswith("ST") and "STATUS".startswith(prefix):
        return ("SYSTEM STATUS",)
    options = tuple(command for command in MENU_COMMANDS if command.startswith(prefix))
    return options + dialogue.game_matches(prefix, titles_only=bool(options))


def matches(session, prompt: str, entry: str) -> tuple[str, ...]:
    """Suggest commands for this prompt only. Never infer credentials or play a move."""
    prefix = " ".join(entry.upper().split())
    if not prefix or session.showing_specs or session.status or session.active_help or session.demo:
        return ()
    state = session.state.state
    prompt = prompt.strip().upper()
    if session.dialogue.listing_games:
        return menu_matches(session.dialogue, prefix)
    if session.offering_chess or state == GameState.WISDOM:
        choices = (*SELECTION, "CHESS", "LATER")
        if prefix.startswith("NO "):
            choices = ("NO THANKS",)
        if prefix.startswith("LIST "):
            choices = ("LIST GAMES",)
    elif state == GameState.GREETING or state in MENUS:
        return menu_matches(session.dialogue, prefix)
    elif state == GameState.PLAYING:
        if prompt.startswith("CONFIRM LAUNCH"):
            choices = (*MENU, "YES", "NO", "HELP", "DEMO")
        else:
            choices = IN_GAME + _moves(session.state.context.current_game, prompt, prefix)
    elif state == GameState.LOGIN:
        choices = ("HELP", "HINT")
    else:
        return ()
    return tuple(choice for choice in choices if choice.startswith(prefix))


def preview(choices: tuple[str, ...], width: int) -> str:
    """Fit the current candidates on one line in either display."""
    if len(choices) == 1:
        name = choices[0]
        return name if len(name) <= width else name[:width - 3] + "..."
    names = " / ".join(choices)
    return names if len(names) <= width else f"{len(choices)} MATCHES"


def back_command(session, prompt: str) -> str | None:
    """Cancel the innermost question before leaving an active game."""
    if session.active_help or session.showing_specs or session.status:
        return ""
    if session.offering_chess:
        return "BACK"
    if session.state.state in MENUS:
        return "MENU"
    if session.state.state != GameState.PLAYING:
        return None
    prompt = prompt.strip().upper()
    game = session.state.context.current_game
    if game == "GLOBAL THERMONUCLEAR WAR":
        if prompt.startswith("CONFIRM LAUNCH"):
            return "N"
        if session.viewing_map_details:
            return "MAP"
    if game == "GIN RUMMY" and "OR CANCEL" in prompt:
        return "CANCEL"
    if game == "THEATERWIDE TACTICAL WARFARE" and prompt.startswith("AMOUNT"):
        return "CANCEL"
    return "BACK"
