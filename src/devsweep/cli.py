"""Command-line interface for devsweep."""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

from . import __version__
from .formatting import human_days, human_size, parse_duration_days, parse_size
from .rules import known_ecosystems
from .scanner import Finding, scan
from .tui import select_findings


def _finding_to_dict(f: Finding) -> dict:
    return {
        "path": str(f.path),
        "project_root": str(f.project_root),
        "ecosystem": f.ecosystem,
        "rule": f.rule_name,
        "size_bytes": f.size_bytes,
        "file_count": f.file_count,
        "last_activity_days": f.last_activity_days,
        "regenerate_with": f.regen_hint,
    }


def _filtered_findings(root: Path, args: argparse.Namespace) -> list[Finding]:
    ecosystems = set(args.ecosystem.split(",")) if args.ecosystem else None
    findings = scan(root, ecosystems=ecosystems, excludes=args.exclude)

    if args.min_size is not None:
        min_bytes = parse_size(args.min_size)
        findings = [f for f in findings if f.size_bytes >= min_bytes]

    if args.older_than is not None:
        min_days = parse_duration_days(args.older_than)
        findings = [
            f
            for f in findings
            if f.last_activity_days is None or f.last_activity_days >= min_days
        ]

    findings.sort(key=lambda f: f.size_bytes, reverse=True)
    return findings


def _print_table(findings: list[Finding]) -> None:
    if not findings:
        print("No regenerable directories found. Your machine is already tidy.")
        return

    try:
        from rich.console import Console
        from rich.table import Table
    except ImportError:
        for i, f in enumerate(findings, start=1):
            print(
                f"{i:>3}  {human_size(f.size_bytes):>10}  {f.ecosystem:<10}  "
                f"{human_days(f.last_activity_days):<14}  {f.path}"
            )
        total = sum(f.size_bytes for f in findings)
        print(f"\nTotal reclaimable: {human_size(total)} across {len(findings)} directories")
        return

    headers = ["#", "Size", "Ecosystem", "Last activity", "Path", "Regenerate with"]
    rows = [
        (
            str(i),
            human_size(f.size_bytes),
            f.ecosystem,
            human_days(f.last_activity_days),
            str(f.path),
            f.regen_hint,
        )
        for i, f in enumerate(findings, start=1)
    ]

    table = Table(show_lines=False)
    table.add_column("#", justify="right")
    table.add_column("Size", justify="right")
    table.add_column("Ecosystem")
    table.add_column("Last activity")
    table.add_column("Path")
    table.add_column("Regenerate with", style="dim")
    for row in rows:
        table.add_row(*row)

    # When stdout isn't a real terminal (piped, redirected, or captured by
    # tests) fall back to a width sized to fit every column's widest cell so
    # long paths render on a single line instead of being wrapped or
    # truncated mid-word.
    if sys.stdout.isatty():
        console = Console()
    else:
        column_widths = [
            max(len(header), *(len(row[col]) for row in rows))
            for col, header in enumerate(headers)
        ]
        # 3 chars of padding/border per column, plus 1 for the outer border.
        needed_width = sum(column_widths) + 3 * len(headers) + 1
        console = Console(width=max(200, needed_width))
    console.print(table)
    total = sum(f.size_bytes for f in findings)
    console.print(
        f"[bold]Total reclaimable:[/bold] {human_size(total)} across {len(findings)} directories"
    )


def cmd_scan(args: argparse.Namespace) -> int:
    root = Path(args.path).resolve()
    findings = _filtered_findings(root, args)
    if args.json:
        print(json.dumps([_finding_to_dict(f) for f in findings], indent=2))
    else:
        _print_table(findings)
    return 0


def cmd_clean(args: argparse.Namespace) -> int:
    root = Path(args.path).resolve()
    findings = _filtered_findings(root, args)

    if not findings:
        if args.json:
            print(json.dumps([]))
        else:
            print("No regenerable directories found. Your machine is already tidy.")
        return 0

    if args.yes:
        to_delete = findings
    elif sys.stdin.isatty() and sys.stdout.isatty():
        _print_table(findings)
        to_delete = select_findings(findings)
        if not to_delete:
            print("Nothing selected. No changes made.")
            return 0
    else:
        print(
            "Refusing to delete without confirmation: stdin/stdout is not a terminal "
            "and --yes was not passed. Re-run with --yes to delete non-interactively "
            "(add --dry-run to preview first), or run in an interactive terminal.",
            file=sys.stderr,
        )
        return 2

    total = 0
    removed: list[Finding] = []
    errors: list[tuple[Path, str]] = []

    for f in to_delete:
        if args.dry_run:
            print(f"[dry-run] would remove {f.path} ({human_size(f.size_bytes)})")
            total += f.size_bytes
            removed.append(f)
            continue
        try:
            shutil.rmtree(f.path)
            print(f"removed {f.path} ({human_size(f.size_bytes)})")
            total += f.size_bytes
            removed.append(f)
        except OSError as exc:
            errors.append((f.path, str(exc)))
            print(f"failed to remove {f.path}: {exc}", file=sys.stderr)

    if args.json:
        print(
            json.dumps(
                {
                    "removed": [_finding_to_dict(f) for f in removed],
                    "errors": [{"path": str(p), "error": e} for p, e in errors],
                    "dry_run": args.dry_run,
                    "total_bytes": total,
                },
                indent=2,
            )
        )
    else:
        verb = "Would reclaim" if args.dry_run else "Reclaimed"
        print(f"\n{verb} {human_size(total)} across {len(removed)} directories.")
        if errors:
            noun = "directory" if len(errors) == 1 else "directories"
            print(f"{len(errors)} {noun} could not be removed.", file=sys.stderr)

    return 1 if errors else 0


def _add_common_arguments(sp: argparse.ArgumentParser) -> None:
    sp.add_argument(
        "path",
        nargs="?",
        default=".",
        help="Directory to scan (default: current directory)",
    )
    sp.add_argument(
        "--ecosystem",
        help=f"Comma-separated list of ecosystems to include, e.g. node,python. "
        f"Known ecosystems: {', '.join(known_ecosystems())}",
    )
    sp.add_argument("--min-size", help="Only include directories at least this size, e.g. 10MB")
    sp.add_argument(
        "--older-than",
        help="Only include projects whose last activity is at least this old, e.g. 30d, 6m, 1y",
    )
    sp.add_argument(
        "--exclude",
        action="append",
        default=[],
        help="Glob pattern to exclude from scanning, matched against the directory name "
        "or full path (repeatable)",
    )
    sp.add_argument(
        "--json",
        action="store_true",
        help="Output machine-readable JSON instead of a table",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="devsweep",
        description=(
            "Find and reclaim disk space from regenerable build, dependency, and cache "
            "directories (node_modules, __pycache__, target, .venv, and many more) across "
            "many language ecosystems."
        ),
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    scan_parser = subparsers.add_parser(
        "scan", help="List regenerable directories without deleting anything"
    )
    _add_common_arguments(scan_parser)
    scan_parser.set_defaults(func=cmd_scan)

    clean_parser = subparsers.add_parser(
        "clean", help="Interactively (or with --yes) delete regenerable directories"
    )
    _add_common_arguments(clean_parser)
    clean_parser.add_argument(
        "--yes",
        action="store_true",
        help="Delete all matches without an interactive prompt",
    )
    clean_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be deleted without deleting anything",
    )
    clean_parser.set_defaults(func=cmd_clean)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
