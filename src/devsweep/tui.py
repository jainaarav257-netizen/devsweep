"""Minimal interactive selection prompt.

The selection *parsing* is a pure function (`parse_selection`) so it is
fully unit-testable without a real terminal or any I/O mocking gymnastics.
The `select_findings` function is the thin, mostly-untested I/O shell around
it: it just reads input(), calls the pure function, and prints results.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .formatting import human_size

if TYPE_CHECKING:
    from .scanner import Finding


def parse_selection(text: str, count: int) -> set[int]:
    """Parse a selection string into a zero-based set of indices.

    Accepts: 'all'/'a' (everything), ''/'n'/'none'/'q'/'quit' (nothing),
    or a comma-separated list of 1-based indices and inclusive ranges,
    e.g. '1,3-5,7'.

    Raises ValueError (with a human-readable message) on malformed input
    or an out-of-range index. `count` must be >= 0.
    """
    normalized = text.strip().lower()
    if normalized in ("a", "all"):
        return set(range(count))
    if normalized in ("", "n", "none", "q", "quit"):
        return set()

    result: set[int] = set()
    for raw_part in normalized.split(","):
        part = raw_part.strip()
        if not part:
            continue
        if "-" in part:
            start_s, _, end_s = part.partition("-")
            start, end = int(start_s), int(end_s)
        else:
            start = end = int(part)
        if start < 1 or end > count or start > end:
            raise ValueError(f"selection {part!r} is out of range (1-{count})")
        result.update(range(start - 1, end))
    return result


def select_findings(findings: list[Finding]) -> list[Finding]:
    """Interactively ask the user which findings to delete.

    Returns the list of findings the user confirmed for deletion (possibly
    empty if they cancelled).
    """
    print("\nEnter numbers to delete (e.g. 1,3-5), 'all', or press Enter to cancel:")
    while True:
        try:
            raw = input("> ")
        except EOFError:
            return []
        try:
            indices = parse_selection(raw, len(findings))
        except ValueError as exc:
            print(f"  {exc}. Try again.")
            continue
        break

    if not indices:
        return []

    selected = [findings[i] for i in sorted(indices)]
    total = sum(f.size_bytes for f in selected)
    print(f"\nAbout to permanently delete {len(selected)} directories ({human_size(total)}):")
    for f in selected:
        print(f"  - {f.path}")

    try:
        confirm = input("Type 'yes' to confirm: ").strip().lower()
    except EOFError:
        confirm = ""
    if confirm != "yes":
        print("Cancelled. No changes made.")
        return []
    return selected
