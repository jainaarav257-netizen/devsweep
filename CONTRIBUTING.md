# Contributing to devsweep

Thanks for considering it. This project is intentionally small and readable — most contributions fall into one of two categories.

## Adding support for a new ecosystem or build tool

This is the most common and most welcome contribution. It usually takes one entry:

1. Open `src/devsweep/rules.py`.
2. Add a `Rule(name, dir_names, ecosystem, regen_hint, markers=...)` entry to the `RULES` tuple.
   - `dir_names`: the directory name(s) this rule matches, e.g. `("node_modules",)`.
   - `markers`: sibling files (exact names or glob patterns like `*.tf`) that must exist next to the matched directory for it to count as a real match. Leave empty only if the directory name is unambiguous enough on its own (like `__pycache__`).
   - `regen_hint`: the one-line command someone would run to get the directory back.
3. Add tests in `tests/test_rules.py` (marker present → matches; marker absent → does not match) and, if it's meaningfully different from existing cases, a case in `tests/test_scanner.py`.

**On markers:** please err on the side of requiring one. A false "safe to delete" is far worse than a missed one. If you're not sure what a good marker is, open an issue describing the ecosystem and someone can help.

## Everything else

- Core logic lives in `src/devsweep/scanner.py` (the filesystem walk) and `src/devsweep/rules.py` (what counts as junk). Keep these pure/testable — no printing, no interactive prompts.
- The CLI (`src/devsweep/cli.py`) and interactive prompt (`src/devsweep/tui.py`) are thin wrappers. The parsing logic inside `tui.py` (`parse_selection`) is deliberately separated from the `input()` loop so it can be unit tested without mocking stdin.
- Run `pytest`, `ruff check .`, and `mypy src` before opening a PR — CI runs all three across Python 3.9–3.12 on Linux, macOS, and Windows.
- Please add a test for any bug fix or new behavior. This project's entire pitch is "safe to run against your whole disk" — that only stays true if the test suite actually proves it.

## Reporting a false positive or a missed deletion opportunity

Please open an issue with:
- The exact directory name and the files sitting next to it.
- What you expected devsweep to do.

False positives (devsweep wants to delete something it shouldn't) are treated as high priority.
