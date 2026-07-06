"""Small, pure, heavily-testable helpers for human-readable formatting and
for parsing the human-friendly size/duration strings accepted on the CLI.
"""

from __future__ import annotations

import re

_SIZE_UNITS = {"b": 1, "kb": 1024, "mb": 1024**2, "gb": 1024**3, "tb": 1024**4}
_DURATION_UNITS = {"d": 1.0, "w": 7.0, "m": 30.0, "y": 365.0}
_NUMBER_UNIT_RE = re.compile(r"^\s*([0-9]*\.?[0-9]+)\s*([a-zA-Z]*)\s*$")


def human_size(num_bytes: int) -> str:
    """Render a byte count as a short human-readable string, e.g. '2.3 GB'."""
    size = float(num_bytes)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size < 1024 or unit == "TB":
            if unit == "B":
                return f"{int(size)} {unit}"
            return f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} PB"  # pragma: no cover - effectively unreachable


def human_days(days: float | None) -> str:
    """Render a day count as a short human-readable string."""
    if days is None:
        return "unknown"
    if days < 1:
        return "today"
    if days < 2:
        return "yesterday"
    if days < 30:
        return f"{int(days)} days ago"
    if days < 365:
        months = max(1, int(days // 30))
        return f"{months} month{'s' if months != 1 else ''} ago"
    years = max(1, int(days // 365))
    return f"{years} year{'s' if years != 1 else ''} ago"


def parse_size(text: str) -> int:
    """Parse a size string like '10MB', '1.5gb', or '500' (bytes) into bytes.

    Raises ValueError with a human-readable message on bad input.
    """
    match = _NUMBER_UNIT_RE.match(text)
    if not match:
        raise ValueError(f"invalid size {text!r}, expected something like '10MB'")
    number, unit = match.groups()
    unit = (unit or "b").lower()
    if unit not in _SIZE_UNITS:
        raise ValueError(f"unknown size unit {unit!r} in {text!r} (try b, kb, mb, gb, tb)")
    return int(float(number) * _SIZE_UNITS[unit])


def parse_duration_days(text: str) -> float:
    """Parse a duration string like '30d', '2w', '6m', or '1y' into days.

    A bare number is treated as days. Raises ValueError on bad input.
    """
    match = _NUMBER_UNIT_RE.match(text)
    if not match:
        raise ValueError(f"invalid duration {text!r}, expected something like '30d'")
    number, unit = match.groups()
    unit = (unit or "d").lower()
    if unit not in _DURATION_UNITS:
        raise ValueError(f"unknown duration unit {unit!r} in {text!r} (try d, w, m, y)")
    return float(number) * _DURATION_UNITS[unit]
