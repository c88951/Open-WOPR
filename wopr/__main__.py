"""Entry point for Open WOPR: python3 -m wopr"""

import argparse
import os
import sys

from . import __version__
from .config import APP_NAME, APP_TITLE


def main() -> int:
    """Main entry point."""
    parser = argparse.ArgumentParser(
        prog="wopr",
        description=f"{APP_TITLE}. A retro game inspired by WarGames (1983).",
    )

    display = parser.add_mutually_exclusive_group()
    display.add_argument("--terminal", action="store_true", help="Use the original text interface")
    display.add_argument("--fullscreen", action="store_true", help="Open the display full screen")

    parser.add_argument(
        "--version",
        action="version",
        version=f"{APP_NAME} {__version__}",
    )

    parser.add_argument(
        "--skip-intro",
        action="store_true",
        help="Skip the modem dialup sequence",
    )

    parser.add_argument(
        "--no-sound",
        action="store_true",
        help="Disable all audio",
    )

    parser.add_argument(
        "--no-voice",
        action="store_true",
        help="Disable voice synthesis only",
    )

    parser.add_argument(
        "--fast",
        action="store_true",
        help="Disable typing animations",
    )

    parser.add_argument(
        "--game",
        type=str,
        metavar="GAME",
        help="Jump directly to a specific game",
    )

    parser.add_argument(
        "--debug",
        action="store_true",
        help="Enable debug mode",
    )

    args = parser.parse_args()

    os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
    try:
        if args.terminal:
            from .app import run_app
            options = {}
        else:
            from .window import run_app
            options = {"fullscreen": args.fullscreen}
        run_app(
            skip_intro=args.skip_intro,
            no_sound=args.no_sound,
            no_voice=args.no_voice,
            fast_mode=args.fast,
            start_game=args.game,
            debug=args.debug,
            **options,
        )
        return 0
    except KeyboardInterrupt:
        print("\n\nCONNECTION TERMINATED")
        return 0
    except Exception as e:
        if args.debug:
            raise
        print(f"\nERROR: {e}", file=sys.stderr)
        if not args.terminal:
            print("For text mode, run wopr --terminal.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
