# Open WOPR

Open WOPR (pronounced “Open Whopper”) is a Python game by **Corey ([@c88951](https://github.com/c88951))**, inspired by the WOPR computer in **WarGames** (1983).

```
██╗    ██╗ ██████╗ ██████╗ ██████╗
██║    ██║██╔═══██╗██╔══██╗██╔══██╗
██║ █╗ ██║██║   ██║██████╔╝██████╔╝
██║███╗██║██║   ██║██╔═══╝ ██╔══██╗
╚███╔███╔╝╚██████╔╝██║     ██║  ██║
 ╚══╝╚══╝  ╚═════╝ ╚═╝     ╚═╝  ╚═╝

       WAR OPERATION PLAN RESPONSE
          NORAD COMPUTER SYSTEM
```

> *"A strange game. The only winning move is not to play. How about a nice game of chess?"*

---

## About

The first challenge is getting in. Dial up, find the name WOPR recognizes and ask what it can play. The same computer that offers you a hand of cards will let you start Global Thermonuclear War. Follow that choice through to the final invitation to play chess.

The default display is a resizable window with a glowing world map, a keyboard prompt and simulated modem sounds. The original text terminal runs the same story.

## Install and play

Clone the repository and install with [uv](https://docs.astral.sh/uv/) in Terminal on macOS or Linux, or PowerShell on Windows. If you're already in the project folder, start at the `uv` command.

```sh
git clone https://github.com/c88951/Open-WOPR.git
cd Open-WOPR
uv tool install --python 3.12 .
wopr
```

This installs an isolated copy for your user. If the shell cannot find `wopr`, run `uv tool update-shell` and reopen it. The interactive `install.py` helper uses the same installer.

To use an existing Python 3.10+ installation without uv, create a clean virtual environment in the project folder.

**Linux and macOS**

```sh
python3 -m venv .venv
.venv/bin/python -m pip install .
.venv/bin/wopr
```

**Windows PowerShell**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\wopr.exe
```

### First connection

1. Press **Enter** to dial. At `LOGON:`, type `help` for a clue or enter `joshua`.
2. Answer `YES` to see the numbered list. Choose a name or number, or try `GTW`.
3. The computer offers chess. Answer `YES` to play or `NO` to continue to the simulation.
4. Pick a side. Type `LIST` to see choices, then `MAP` to return to the plot. For example, after picking `1`, try `TARGET MINSK`.
5. Type `ABORT` to return to the menu, or `LAUNCH` and confirm with `Y` to follow the simulation through the final chess invitation.

### Window controls

| Key | Action |
|---|---|
| Enter | Connect or send a command |
| F11 or Alt+Enter | Toggle full screen |
| Escape | Leave full screen or clear the current line |
| Page Up, Page Down or mouse wheel | Read previous lines |
| End | Return to live output |
| Ctrl+Q or Command+Q | Close the window |

### Command line

| Command | Action |
|---|---|
| `wopr` | Start in a window |
| `wopr --fullscreen` | Start full screen |
| `wopr --terminal` | Use the original text interface, including over SSH |
| `wopr --game GTW` | Go directly to side selection |
| `wopr --game CHESS` | Start a chess game as White |
| `wopr --skip-intro --fast` | Go to login and remove the typing delay |
| `wopr --no-voice` | Keep sound effects without speech |
| `wopr --no-sound` | Disable speech and effects |
| `wopr --help` | List all options |

## Available Games

The menu has 15 entries. The card games and military scenarios use simplified rules.

| # | Game | Description |
|---|------|-------------|
| 1 | **FALKEN'S MAZE** | Navigate through a procedurally generated labyrinth |
| 2 | **BLACK JACK** | Classic casino card game against WOPR as dealer |
| 3 | **GIN RUMMY** | Two-player rummy with knock and gin mechanics |
| 4 | **HEARTS** | Four-player trick avoidance (shoot the moon!) |
| 5 | **BRIDGE** | Simplified contract bridge with bidding |
| 6 | **CHECKERS** | Classic board game with mandatory jumps |
| 7 | **CHESS** | Full chess with AI opponent (configurable difficulty) |
| 8 | **POKER** | Five-card draw against WOPR |
| 9 | **FIGHTER COMBAT** | Air-to-air dogfighting simulation |
| 10 | **GUERRILLA ENGAGEMENT** | Hearts-and-minds counterinsurgency |
| 11 | **DESERT WARFARE** | Armored battalion tactics |
| 12 | **AIR-TO-GROUND ACTIONS** | Close air support strike missions |
| 13 | **THEATERWIDE TACTICAL WARFARE** | Multi-front campaign management |
| 14 | **THEATERWIDE BIOTOXIC AND CHEMICAL WARFARE** | NBC warfare ethical scenarios |
| 15 | **GLOBAL THERMONUCLEAR WAR** | Strategic nuclear warfare simulation |

### Game Shortcuts
- `GTW` - Global Thermonuclear War
- `BJ` - Black Jack
- `TTT` - Play tic-tac-toe yourself

---

## Help System

WOPR includes a hidden help system that provides guidance without breaking immersion.

### At Login
```
LOGON: help
```
Displays classified system documentation with a hint about the backdoor.

### During Game Selection
```
> help
```
Shows available commands, shortcuts, and tips.

### Inside any game

When the bottom bar says **TYPE HELP FOR GAME INSTRUCTIONS**, type `HELP` and press Enter. The instructions show what to type and how to leave that game. Press **Enter** again to return to the same question. Opening help never plays a move or answers a confirmation.

For example, you play White in chess. Find **e** along the bottom of the board and **2** along the side. To move that pawn two squares on your first turn, type `e2e4` and press Enter. You can also use chess notation such as `Nf3`.

### Game selection help commands
- `help` or `HELP`
- `?`
- `hint`
- `commands`

---

## The world map and the ending

The window draws coastlines, selection markers, flight paths and impacts on the same grid. The opening wave follows your choices. Each new wave moves faster, with less time between waves. `STATUS` lists selections, `HINT` suggests a command and `N` cancels launch confirmation. The figures in the assessment are fictional game totals.

WOPR records the exchange and leaves its outcome open. It plays tic-tac-toe against itself from all nine opening squares, then returns to the map to compare combinations of the recorded waves.

The review starts slowly and accelerates. In a six-wave game, three waves per side give seven nonempty combinations each, or 49 two-sided replays. In this fictional game, a side that takes a hit cannot win. The last replay restores your original exchange. Only that exchange counts toward the final assessment.

After WOPR gives its verdict, you can accept the chess invitation and enter moves such as `e2e4` or `Nf3`.

## Configuration

WOPR reads optional settings from `.wopr/config.toml` in your home directory.

```toml
[display]
typing_speed = 30          # Characters per second (0 = instant)
scanlines = false          # Increase CRT scanline contrast when true
animations = true          # Enable dialogue typing
color_scheme = "green"     # green, amber, or white

[audio]
enabled = true
voice_enabled = true
voice_rate = 140           # Words per minute
sound_effects = true
volume = 0.8

[gameplay]
skip_intro = false
chess_difficulty = 3       # 1-5 scale
```

---

## Development

### Display and session

- `wopr/session.py` runs login, conversation, games and the ending for both interfaces.
- `wopr/window.py` handles input and screen changes. `wopr/display.py` draws to a 1280 × 800 canvas with pygame-ce and scales it to fit the window. The map and effects ship with the game.
- `wopr/app.py` handles the Textual interface. Keep focus on its input field and allow one submission per prompt. The terminal map uses Drawille with a fixed left edge and an offset for empty rows above each arc.
- `wopr/games/board/tictactoe.py` caches repeated positions while counting distinct routes to the end of a game.
- Sound effects use the bundled WAV files. On macOS the game speaks with the built-in Fred voice through `say`. Linux and Windows use pyttsx3 with a system speech engine. Each spoken line finishes before the next one begins. Use `--no-voice` to keep just the effects.

### Original design goals

The player sits at a green phosphor terminal, hears the modem connect and
finds a way into WOPR. All 15 games on the list should be playable.
Choosing Global Thermonuclear War takes the player from a world map
with animated missile paths to a game of tic-tac-toe that explains
why nobody wins. The final invitation to play chess is one the player
can accept.

### Project Structure
```
Open-WOPR/
├── pyproject.toml          # Package configuration
├── wopr/
│   ├── __main__.py         # Entry point
│   ├── window.py           # Graphical window
│   ├── display.py          # Graphics and text rendering
│   ├── session.py          # Shared game flow
│   ├── app.py              # Textual interface
│   ├── config.py           # Configuration management
│   ├── core/
│   │   ├── state.py        # State machine
│   │   ├── voice.py        # Text-to-speech
│   │   └── audio.py        # Sound effects (pygame/simpleaudio)
│   ├── narrative/
│   │   ├── dialup.py       # Modem sequence
│   │   ├── login.py        # Authentication ("joshua" backdoor)
│   │   ├── dialogue.py     # WOPR responses
│   │   └── sequences.py    # Story flow
│   ├── ui/
│   │   ├── terminal.py     # Green phosphor styling
│   │   ├── widgets.py      # Custom UI components
│   │   └── animations.py   # Text effects
│   ├── assets/
│   │   ├── sounds/         # WAV sound effects
│   │   ├── maps/           # Bundled coastline data and text map
│   │   └── data/           # Game data (targets, dialogue)
│   └── games/
│       ├── base.py         # Base game class
│       ├── maze.py         # Falken's Maze
│       ├── board/          # Chess, Checkers, Tic-Tac-Toe
│       ├── cards/          # Blackjack, Poker, etc.
│       └── military/       # War simulations + GTW
└── tests/                  # Comprehensive test suite
```

### Running Tests
```bash
python -m pip install -e ".[dev]"
python -m pytest tests/ -v
```

### Regenerating Sound Effects
The WAV files in `wopr/assets/sounds/` were synthesized using numpy/scipy. To regenerate:
```bash
pip3 install numpy scipy
python3 generate_sounds.py
```
This creates all sound effects programmatically (no external audio sources needed).

---

## Platform support

The graphical build targets macOS, Linux and Windows. Use a desktop session for the window. The text mode works best with a large terminal and a monospace font that includes Braille and box-drawing characters. Use a clean environment because pygame-ce supplies the `pygame` module.

The current build has been exercised on macOS with Python 3.12. Package resolution has been checked for Linux and Windows x86-64. Native gameplay on those two platforms still needs verification.

## Contributing

Contributions welcome! Some ideas:
- Additional sound effects
- More sophisticated chess AI
- Network multiplayer for card games
- Additional Cold War era targets for GTW
- CRT shader effects

---

## License

MIT License - See [LICENSE](LICENSE) for details.

---

## Acknowledgments

- **WarGames (1983)** - The film that started it all
- **MGM/United Artists** - Original copyright holders
- **John Badham** - Director
- **Lawrence Lasker & Walter F. Parkes** - Writers
- **Textual** and **pygame-ce** for the two interfaces
- **Natural Earth** for the 1:110m map data bundled with GeoPandas 0.14.4. The game uses simplified coastlines with shared country borders removed.

---

## Disclaimer

This is a fan project for educational and entertainment purposes. It is not affiliated with or endorsed by MGM, United Artists, or any rights holders of the WarGames film.

---

*"The only winning move is not to play."*
