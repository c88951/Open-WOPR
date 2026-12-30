"""The hidden equipment record describes the game world, never the host Mac."""

from .games import GAME_LIST

TITLE = "SYSTEM SPECS"
NAME = "WAR OPERATION PLAN RESPONSE"
RETURN = "ENTER  RETURN"
FIELDS = (
    ("INSTALLATION", "NORAD"),
    ("DESIGNER", "DR. STEPHEN FALKEN"),
    ("CALL SIGN", "JOSHUA"),
    ("MODEM", "2400 BAUD"),
    ("DATA LINK", "8 DATA BITS / NO PARITY"),
    ("GAME INDEX", f"{len(GAME_LIST):02} LISTED / 01 UNLISTED"),
)

# A text-only cabinet for terminals that can't display inline graphics.
CABINET = r"""
                   ____________
       ___________/___________/|
      /__________/|  ::  ::  | |
   __| : : : : | ||   WOPR   | |
  /____________/| |__________| |
 | :: :: :: :: || |  __  __  | |
 | .. .. .. .. || | |  ||  | | /
 |-------------||_| |__||__| |/
 | WOPR |  |  | /  ---------'
 |______|__|__|/
""".strip("\n")
