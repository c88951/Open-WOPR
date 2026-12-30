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
2. Choose `GAMES` at the main menu to see the numbered list. `YES` also works. Choose a name or number, or try `GTW`.
3. The computer offers chess. Answer `YES` to play or `NO` to continue to the simulation.
4. Pick a side. Type `LIST` to see choices, then `MAP` to return to the plot. For example, after picking `1`, try `TARGET MINSK`.
5. Type `ABORT` to return to the games list, or `LAUNCH` and confirm with `Y` to follow the simulation through the final chess invitation.

### Returning to the main menu

Type **`MENU`** and press **Enter** at any game prompt, including a bet, bid or confirmation. This ends the current game and opens the main menu. Choose **GAMES**, **SYSTEM STATUS**, **HELP** or **QUIT** by clicking a command or typing it. `MAIN MENU` also works.

**GAMES** opens the original numbered game list. Direct shortcuts like `7` for Chess still work at either menu. `BACK` returns from a game to the list and from the list to the main menu. `QUIT` disconnects at either menu. Use **Page Up** and **Page Down** to read the list in a short terminal. Inside Global Thermonuclear War, `LIST` still shows targets.

### System Status

Click **SYSTEM STATUS** or type `sys`, press **Tab**, then **Enter**. Watch the cabinet lamps shift as the CPU trace scrolls. The other instruments show vector processing speed, memory, I/O channels, queued jobs, coolant temperatures, pump flow and power draw. WOPR simulates these readings locally without reading your computer's hardware or changing game outcomes.

**Enter** or **Escape** returns to the previous menu. The terminal uses a text cabinet. Turning off display animations or enabling screen reader mode in the configuration holds the readings steady.

### Watch a demonstration

At any game prompt, type **`DEMO`** and press Enter, or click **DEMO**. WOPR plays a separate example and explains the commands as it goes. Your game stays at its current question, even during a bid, bet or confirmation. Clicking DEMO also keeps any unfinished input.

| During a demo | Action |
|---|---|
| Space | Pause or resume automatic play |
| Enter | Advance one step and hold there |
| Escape or `STOP` followed by Enter | Return to your original game |
| Enter on the last step | Return after reviewing the result |

Try `wopr --game CHESS` and enter `DEMO` to see a seven-move checkmate. Checkers starts from a short endgame with a double jump. The card games show one deal, including every seat in Hearts and Bridge. The maze follows a route to the exit. The simulations use short examples. Global Thermonuclear War shows how to cancel a confirmation using a fictional practice location.

### Window controls

Click the controls along the bottom edge or use their keyboard shortcuts. **MENU** returns to the main menu, including from a follow-up question. **END LIVE** returns to the latest line after scrolling. **F11** switches between the window and full screen.

Both the window and the terminal preview available commands as you type, from login help through the main menu and each game. You can start typing while the greeting or game list appears. Press **Tab** to fill in a single match and **Enter** to send it. Moves, bets and login names stay yours to type.

At the menu, try `bj` for Black Jack, `7` for Chess or `me` for MENU. With `che`, both Checkers and Chess match. Tab leaves your text alone and Enter keeps you at the menu. Add `s` to `che` and Tab completes `CHESS`. The window highlights matching titles in the list.

**Escape** goes back one screen. For example, while choosing a reserve amount, open `HELP`. Escape closes the guide. Press it again to return to the front selection without spending a turn. From a game's main prompt, Escape leaves the game. At the main menu it keeps you connected.

| Key | Action |
|---|---|
| Enter | Connect or send a command |
| Tab | Complete an unambiguous command or game name without sending it |
| Escape | Close a guide or demo, cancel a follow-up question or return to game selection |
| Type `MENU`, then Enter | Leave the current game and show the main menu |
| Type `HELP`, then Enter | Open the guide. Press Enter again to return |
| Type `DEMO`, then Enter | Watch WOPR play an example of the current game |
| F11 or Alt+Enter | Toggle full screen |
| Ctrl+U | Clear the current line in the window |
| Page Up, Page Down or mouse wheel | Read previous lines |
| End | Return to live output |
| Ctrl+Q or Command+Q | Close the window |

In `--terminal` mode, Tab and Escape work at the command prompt too. Full screen is controlled by the terminal application.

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

The games list has 15 entries. The card games and military scenarios use simplified rules.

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

The bottom bar shows **HELP**, **MENU** and **DEMO**. Type `HELP` and press Enter to read the instructions. Press **Enter** again to return to the same question. Opening help never plays a move or answers a confirmation. To leave the game, type `MENU` at the prompt.

In chess and checkers, type the starting square followed by the destination and press **Enter**. Read the letter along the bottom and the number along the side. Uppercase and lowercase coordinates both work. The hyphen is optional.

- **Chess** · Open with `E2E4` to move your pawn from E2 to E4. You can also use `e2-e4` or chess notation such as `Nf3`.
- **Checkers** · Open with `A3B4` or `a3-b4`. If a jump is available, you must take it. Enter one jump at a time. For example, if you jump from A3 to C5 and can jump again to E7, enter `A3C5`, then `C5E7` at the next prompt. Keep using the same piece until it has no jumps left or becomes a king.
- **Falken's Maze** · Use `W`, `A`, `S`, `D` for up, left, down and right. The words `UP`, `LEFT`, `DOWN` and `RIGHT` also work.

### Black Jack payouts

Bet in whole chips. A winning two-card 21 pays 3:2. For example, a five-chip bet returns the five chips plus 7.5 in winnings, taking a balance of 100 to 107.5. A dealer blackjack ends the hand immediately. Two opening blackjacks tie and return your bet. Half chips carry over between hands. If you have only half a chip left, the table closes because the minimum bet is one chip.

### Gin Rummy turns

1. Start with ten cards. Type `DRAW DECK` or `DRAW DISCARD` to take one card. A face-up card you take must stay in your hand for this turn.
2. Check the numbers on the new eleven-card hand. Type `DISCARD 3` to drop card 3 and pass play to WOPR.
3. To end the hand instead, use `KNOCK 3` or `GIN 3` in place of `DISCARD 3`. The ten cards you keep must have at most ten unmatched points for a knock or zero for gin. An invalid declaration leaves the cards in place.

`KNOCK` and `GIN` on their own ask for a card number. Type `CANCEL` to return to the discard prompt. `HAND` shows your melds and unmatched cards without using a turn.

WOPR finds the arrangement of sets and runs with the fewest unmatched points. After a knock, the defender can add cards to the knocker's melds automatically. The knocker wins the difference if their unmatched points are lower. A tie or a lower defender score earns the defender the difference plus 25. Gin prevents these additions and pays 25 plus the defender's unmatched points.

### Hearts, Bridge and Poker

- **Hearts** · Start with `PASS 1,2,3` or choose three other positions. Pass left, right, across, then keep your hand. Repeat that four-hand cycle. The two of clubs opens. Follow suit and avoid points on the first trick whenever possible. Lead hearts only once someone has played a heart or you hold only hearts. A heart costs 1 and the queen of spades costs 13. Take all 26 to give each opponent 26 instead. At 100 or more, lowest score wins. A shared low score ties.
- **Bridge** · You and your partner play North-South for four deals. `BID 2 HEARTS` means eight tricks with hearts as trump. Raise the level or bid a higher suit at the same level. The order is clubs, diamonds, hearts, spades, then no trump. `7NT` is the highest bid. Three passes end a contract auction. Four opening passes give no score. Play a card by number and follow suit when possible. Making the contract earns 30 per level plus 10 per extra trick. Defenders earn 50 per missing trick.
- **Poker** · Each deal costs five chips. Use `DISCARD 1,3` to replace up to three distinct cards, `KEEP` to show your hand or `FOLD` to give up the pot.

### Simulation rules

Choose a listed option. An invalid or unaffordable choice leaves the current turn open.

| Game | Rules |
|---|---|
| Fighter Combat | Climbing spends 20 energy. Diving restores up to 30. Survive 20 turns without a winner for a draw. |
| Guerrilla Engagement | Reach 80% support or reduce opposing strength to 10% or less. Losing all support loses the game. Exhausting the budget first gives a draw. |
| Desert Warfare | Take three objectives or clear all opposing units with at least one tank left. Defending costs one tank. You have two artillery charges. Losing both forces together gives a draw. |
| Air-to-Ground Actions | Complete five missions in eight sorties. Options 1 and 2 cost one sortie each. Option 3 costs two. |
| Theaterwide Tactical Warfare | Keep all three fronts above zero for ten days. Finish with each at 25% or higher to win. Otherwise surviving gives a draw. Each reserve adds one point up to 100%. Recover 20 reserves daily. Entering zero spends the day. |
| Theaterwide Biotoxic and Chemical Warfare | The assessment follows three valid decisions. The ending reflects your choices without declaring a winner. |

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

After WOPR gives its verdict, you can accept the chess invitation and enter moves such as `E2E4` or `Nf3`.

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
