"""Coordinate input shared by the two eight-by-eight boards."""

import re


def coordinate_move(text: str, *, promotion: bool = False) -> str | None:
    """Return compact square names, accepting one optional hyphen between them."""
    match = re.fullmatch(r"([a-h][1-8])-?([a-h][1-8])([qrbn]?)", text.strip().lower())
    if not match or (match[3] and not promotion):
        return None
    return "".join(match.groups())
