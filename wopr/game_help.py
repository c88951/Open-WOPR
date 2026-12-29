"""Player instructions shared by the two displays."""

from dataclasses import dataclass

HELP_HINT = "TYPE HELP FOR GAME INSTRUCTIONS"
RETURN_HINT = "ENTER  RETURN TO GAME"


@dataclass(frozen=True)
class Guide:
    goal: str
    commands: tuple[tuple[str, str], ...]
    leave: str = "Type Q to leave the game."


GUIDES = {
    "CHESS": Guide(
        "You play White. Checkmate the black king to win.",
        (
            ("Find a square", "Read the letter along the bottom and the number on the side."),
            ("From / to", "Type the starting square first, then the destination. No spaces."),
            ("e2e4", "To open, move the pawn from e2 to e4. Type e2e4 and press Enter."),
            ("Nf3", "Another opening move. N means knight. f3 is its destination."),
            ("O-O / O-O-O", "Castle on the king's side or the queen's side when legal."),
            ("e7e8q", "Promotion example. Add q to turn your pawn into a queen."),
            ("RESIGN", "Concede the game to WOPR."),
        ),
    ),
    "CHECKERS": Guide(
        "You play Red. Capture all black pieces or block every black move.",
        (
            ("A3-B4", "Opening example. Type the two squares with a hyphen between."),
            ("Move", "Go one square diagonally toward row 8 onto an empty square."),
            ("A3-C5", "Jump example. Leap over an opponent on B4 to an empty C5."),
            ("Capture", "If a jump is available, you must take a jump."),
            ("Kings", "Reach row 8 to become a king and move in either direction."),
            ("BOARD", "Display the position again."),
        ),
    ),
    "TIC-TAC-TOE": Guide(
        "You are X. Make a line of three across, down or diagonally.",
        (
            ("Row, column", "Count rows from the top and columns from the left, 1 to 3."),
            ("2,2", "Opening example. Put your X in the center."),
            ("1,1 / 3,3", "Top left or bottom right. Choose an empty square."),
            ("After your move", "WOPR places an O. A full board with no line is a draw."),
        ),
    ),
    "FALKEN'S MAZE": Guide(
        "Guide the @ marker through the passages to the exit marked E.",
        (
            ("UP / DOWN", "Move one step vertically. Type the word and press Enter."),
            ("LEFT / RIGHT", "Move one step horizontally. A wall blocks that direction."),
            ("Example", "Type RIGHT if the space to the right of @ is clear."),
            ("S / E on map", "These mark the starting square and the exit."),
        ),
    ),
    "BLACK JACK": Guide(
        "Beat the dealer's total without going over 21.",
        (
            ("Bet", "Enter a whole number of chips you have. For example, 5."),
            ("HIT", "Take another card. You lose the hand if you go over 21."),
            ("STAND", "Keep your total and let the dealer play."),
            ("DOUBLE", "With two cards and enough chips, double the bet and draw one."),
            ("Values", "Face cards count as 10. An ace counts as 1 or 11."),
        ),
    ),
    "GIN RUMMY": Guide(
        "Collect sets and runs. Reduce the value of your unmatched cards.",
        (
            ("DRAW DECK", "Start your turn by drawing the top card from the deck."),
            ("DRAW DISCARD", "Instead, take the face-up discard if there is one."),
            ("DISCARD 3", "Example. Discard the third card in your hand to end your turn."),
            ("HAND", "Review sets of one rank, runs in one suit and unmatched cards."),
            ("KNOCK / GIN", "Knock with 10 or fewer unmatched points. Gin requires zero."),
        ),
    ),
    "HEARTS": Guide(
        "Finish with the lowest score. Each heart costs 1 and the queen of spades costs 13.",
        (
            ("PLAY 3", "Example. Play card number 3 from the hand on screen."),
            ("Follow suit", "Play the suit led if you have it. The two of clubs opens."),
            ("Tricks", "The highest card in the suit led takes all points in the trick."),
            ("HAND / SCORE", "Review your cards or see the running scores."),
        ),
    ),
    "BRIDGE": Guide(
        "Bid with your partner, then try to take enough tricks to make the contract.",
        (
            ("BID 2 HEARTS", "Example. Bid for eight tricks with hearts as the trump suit."),
            ("Bidding", "Type BID, a level from 1 to 7 and a suit or NO TRUMP."),
            ("PASS", "Decline to bid. Each new bid must be higher."),
            ("Playing a card", "Type just its number, for example 3. Follow suit if you can."),
            ("Tricks", "The highest trump wins, otherwise the highest of the suit led."),
        ),
    ),
    "POKER": Guide(
        "Make the strongest five-card hand. Each new deal costs five chips.",
        (
            ("DISCARD 1,3", "Example. Replace the first and third cards, then show hands."),
            ("KEEP", "Go to showdown with all five cards."),
            ("FOLD", "Give up the pot and go to the next deal."),
            ("Low to high", "High card, one pair, two pair, three of a kind, straight."),
            ("Higher ranks", "Flush, full house, four of a kind, straight flush, royal flush."),
        ),
    ),
    "FIGHTER COMBAT": Guide(
        "Manage the energy and distance gauges through the simulated encounter.",
        (
            ("1 / 2", "Climb or dive. Climbing uses energy. Diving restores energy."),
            ("3 / 4 / 5", "Turn, fire or evade. Use the numbers in the action list."),
            ("Example", "Type 3 and press Enter to choose TURN."),
        ),
    ),
    "GUERRILLA ENGAGEMENT": Guide(
        "Keep public support up while managing the resources shown each month.",
        (
            ("1 / 2", "Choose patrol or aid."),
            ("3 / 4", "Choose strike or intelligence."),
            ("Example", "Type 2 for aid. Review the new support and resource readings."),
        ),
    ),
    "DESERT WARFARE": Guide(
        "Complete the three objectives before your unit count reaches zero.",
        (
            ("1 / 2", "Choose advance or flank."),
            ("3 / 4", "Choose defend or artillery."),
            ("Example", "Type 3 for DEFEND. Check the counters after each phase."),
        ),
    ),
    "AIR-TO-GROUND ACTIONS": Guide(
        "Complete the simulated missions before the sortie counter runs out.",
        (
            ("1 / 2 / 3", "Enter the number beside your aircraft choice."),
            ("Sorties", "Options 1 and 2 use one sortie. Option 3 uses two."),
            ("Example", "Type 2 and press Enter to select the second option."),
        ),
    ),
    "THEATERWIDE TACTICAL WARFARE": Guide(
        "Keep the three control bars above zero as the days pass.",
        (
            ("N / C / S", "Choose the north, center or south bar."),
            ("Amount", "Type a whole number in the range shown at the next prompt."),
            ("Example", "Type C, press Enter, then type 10 if you have enough reserves."),
        ),
        "Type Q at the front selection prompt. An amount of 0 still uses a turn.",
    ),
    "THEATERWIDE BIOTOXIC AND CHEMICAL WARFARE": Guide(
        "Consider the consequences of three fictional decisions.",
        (
            ("1 / 2 / 3", "Read all three options and choose one number per question."),
            ("Example", "Type 2 to choose the second response on the current screen."),
            ("Assessment", "After three decisions the game displays the outcome and rating."),
        ),
    ),
    "GLOBAL THERMONUCLEAR WAR": Guide(
        "Explore the fictional simulation or return to the game list.",
        (
            ("1 / 2", "Choose a side at the opening prompt."),
            ("LIST / MAP", "Show available names or return to the map."),
            ("TARGET <name>", "Replace <name> with a name from the list."),
            ("STATUS / HINT", "Review your selections or ask for the next command."),
            ("LAUNCH", "Request the simulation. A separate question asks you to confirm."),
            ("Y / N", "At confirmation, Y starts the sequence and N cancels it."),
        ),
        "Type ABORT to leave. At the confirmation prompt, type N first.",
    ),
}
