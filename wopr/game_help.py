"""Player instructions shared by the two displays."""

from dataclasses import dataclass

HELP_HINT = "HELP  GUIDE"
DEMO_HINT = "Type DEMO at the game prompt to watch an example. Escape returns to your game."
MENU_HINT = "MENU"
RETURN_HINT = "ENTER  RETURN TO GAME"


@dataclass(frozen=True)
class Guide:
    goal: str
    commands: tuple[tuple[str, str], ...]
    leave: str = "Type MENU at any game prompt to leave and return to the main menu."


GUIDES = {
    "CHESS": Guide(
        "You play White. Checkmate the black king to win.",
        (
            ("Find a square", "Read the letter along the bottom and the number on the side."),
            ("From / to", "Use upper or lower case for squares. The hyphen is optional."),
            ("E2E4", "To open, move the pawn from E2 to E4. Type E2E4 and press Enter."),
            ("Nf3", "Another opening move. N means knight. f3 is its destination."),
            ("O-O / O-O-O", "Castle on the king's side or the queen's side when legal."),
            ("E7E8Q", "Promotion example. Add Q to turn your pawn into a queen."),
            ("RESIGN", "Concede the game to WOPR."),
        ),
    ),
    "CHECKERS": Guide(
        "You play Red. Capture all black pieces or block every black move.",
        (
            ("A3B4", "Move from A3 to B4. Uppercase or lowercase. A hyphen is optional."),
            ("Move", "Go one square diagonally toward row 8 onto an empty square."),
            ("A3C5", "Jump example. Jump an opponent on B4 to an empty C5."),
            ("C5E7", "Jump again with that piece if Black is on D6 and E7 is empty."),
            ("Capture", "Jumps are mandatory. Enter one jump at a time."),
            ("Kings", "Crowning on row 8 ends your turn. Kings can also move backward."),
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
            ("W / A / S / D", "Move up, left, down or right. W always moves up."),
            ("Example", "Type RIGHT if the space to the right of @ is clear."),
            ("S / E on map", "These mark the starting square and the exit."),
        ),
    ),
    "BLACK JACK": Guide(
        "Beat the dealer's total without going over 21.",
        (
            ("Bet", "Enter a whole number of chips you have. For example, 5."),
            ("Blackjack", "An opening 21 pays 3:2. A 5-chip bet wins 7.5 plus your bet."),
            ("Dealer blackjack", "The hand ends immediately. Two opening 21s return your bet."),
            ("HIT", "Take another card. You lose the hand if you go over 21."),
            ("STAND", "Keep your total and let the dealer play."),
            ("DOUBLE", "With two cards and enough chips, double the bet and draw one."),
            ("Values", "Face cards count as 10. An ace counts as 1 or 11."),
        ),
    ),
    "GIN RUMMY": Guide(
        "Draw one card, then discard one. Keep ten cards in sets and runs.",
        (
            ("DRAW DECK", "Take the top card from the deck. Your hand now has 11 cards."),
            ("DRAW DISCARD", "Take the face-up card instead. Keep it for this turn."),
            ("DISCARD 3", "Drop card 3 from the numbered hand. WOPR plays next."),
            ("HAND", "Review sets of one rank, runs in one suit and unmatched cards."),
            ("KNOCK 3", "Discard and knock with at most 10 unmatched points. Ties lose."),
            ("GIN 3", "Discard card 3 and go gin if all ten remaining cards meld."),
            ("KNOCK / GIN", "Enter the card number at the next prompt or type CANCEL."),
        ),
    ),
    "HEARTS": Guide(
        "Finish with the lowest score. Each heart costs 1 and the queen of spades costs 13.",
        (
            ("PASS 1,2,3", "Pass three different cards left, then right next hand."),
            ("Passing", "Pass across on hand three. Keep all on hand four. Repeat."),
            ("PLAY 3", "Play card 3. Avoid points on the first trick if possible."),
            ("Follow suit", "Play the suit led if you have it. The two of clubs opens."),
            ("Leading hearts", "Wait until a heart is played unless you hold only hearts."),
            ("Shoot the moon", "Take all 26 points to give each opponent 26 instead."),
            ("HAND / SCORE", "Review your cards or see the running scores."),
        ),
    ),
    "BRIDGE": Guide(
        "Bid with your partner, then try to take enough tricks to make the contract.",
        (
            ("BID 2 HEARTS", "Example. Bid for eight tricks with hearts as the trump suit."),
            ("Bidding", "Type BID, a level from 1 to 7 and a suit or NO TRUMP."),
            ("Low to high", "Clubs, diamonds, hearts, spades, no trump. 7NT is highest."),
            ("PASS", "Decline to bid. Each new bid must be higher."),
            ("Playing a card", "Type just its number, for example 3. Follow suit if you can."),
            ("Tricks", "The highest trump wins, otherwise the highest of the suit led."),
        ),
    ),
    "POKER": Guide(
        "Make the strongest five-card hand. Each new deal costs five chips.",
        (
            ("DISCARD 1,3", "Replace one to three different cards, then show hands."),
            ("KEEP", "Go to showdown with all five cards."),
            ("FOLD", "Give up the pot and go to the next deal."),
            ("Low to high", "High card, one pair, two pair, three of a kind, straight."),
            ("Higher ranks", "Flush, full house, four of a kind, straight flush, royal flush."),
        ),
    ),
    "FIGHTER COMBAT": Guide(
        "Manage the energy and distance gauges through the simulated encounter.",
        (
            ("1 / 2", "Climb uses 20 energy. Dive restores up to 30. Limit 20 turns."),
            ("3 / 4 / 5", "Turn, fire or evade. Use the numbers in the action list."),
            ("Example", "Type 3 and press Enter to choose TURN."),
        ),
    ),
    "GUERRILLA ENGAGEMENT": Guide(
        "Reach 80% support or reduce opposing strength to 10% while keeping support.",
        (
            ("1 / 2", "Patrol costs 10 resources. Aid costs 25."),
            ("3 / 4", "Strike costs 20. Intelligence costs 5."),
            ("Budget", "Running out before meeting either goal gives a draw."),
            ("Example", "Type 2 for aid. Review the new support and resource readings."),
        ),
    ),
    "DESERT WARFARE": Guide(
        "Take three objectives or clear the opposing units with at least one tank left.",
        (
            ("1 / 2", "Choose advance or flank."),
            ("3 / 4", "Defend costs one tank. Artillery has two charges per game."),
            ("Draw", "Both sides lose their last unit on the same turn."),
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
        "Hold all three fronts for 10 days. Finish with at least 25% on each to win.",
        (
            ("N / C / S", "Choose the north, center or south bar."),
            ("Amount", "Type a whole number in the range shown at the next prompt."),
            ("Reserves", "One point adds 1% up to 100%. Recover 20 each day."),
            ("Results", "Zero loses immediately. Survive below the goal for a draw."),
            ("Example", "Type C, press Enter, then type 10 if you have enough reserves."),
        ),
        "Type MENU to leave at either prompt. An amount of 0 still uses a turn.",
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
        "Type MENU to leave, even at confirmation. ABORT also works at COMMAND.",
    ),
}
