"""Filesystem scanner: walks a directory tree and yields a Finding for every
regenerable directory it discovers.

Safety properties this module guarantees:

* Matched directories are never descended into, so a nested cache inside
  e.g. ``node_modules`` is never reported (and never even visited, which
  also keeps huge dependency trees fast to skip over).
* Symlinked directories are never treated as matches and never followed,
  so the scanner cannot escape the requested root or double-report a
  shared directory reached through multiple symlinks.
* Permission errors and races (a file disappearing mid-scan) are swallowed
  per-entry rather than aborting the whole scan.
* Nothing in this module deletes anything. Deletion only happens in the
  CLI layer, and only for paths this module actually returned.
"""

from __future__ import annotations

import fnmatch
import os
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path

from .rules import Rule, match_rule

DEFAULT_SKIP_DIRS = {".git", ".hg", ".svn"}


@dataclass(frozen=True)
class Finding:
    path: Path
    project_root: Path
    ecosystem: str
    rule_name: str
    regen_hint: str
    size_bytes: int
    file_count: int
    last_activity_days: float | None


def _is_excluded(child: Path, name: str, patterns: list[str]) -> bool:
    for pattern in patterns:
        if fnmatch.fnmatch(name, pattern) or fnmatch.fnmatch(str(child), pattern):
            return True
    return False


def dir_size(path: Path) -> tuple[int, int]:
    """Return (total_size_bytes, file_count) for everything under `path`.

    Symlinked files/dirs found *inside* the tree are counted by their own
    (small) size and never followed, so this can't wander outside `path` or
    loop forever on a symlink cycle.
    """
    total = 0
    count = 0
    stack: list[os.PathLike[str] | str] = [path]
    while stack:
        current = stack.pop()
        try:
            entries = list(os.scandir(current))
        except OSError:
            continue
        for entry in entries:
            try:
                if entry.is_symlink():
                    total += entry.stat(follow_symlinks=False).st_size
                    count += 1
                elif entry.is_dir(follow_symlinks=False):
                    stack.append(entry.path)
                else:
                    total += entry.stat(follow_symlinks=False).st_size
                    count += 1
            except OSError:
                continue
    return total, count


def _git_last_commit_epoch(path: Path) -> float | None:
    try:
        result = subprocess.run(
            ["git", "-C", str(path), "log", "-1", "--format=%ct", "--", "."],
            capture_output=True,
            text=True,
            timeout=5,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if result.returncode != 0:
        return None
    output = result.stdout.strip()
    if not output.isdigit():
        return None
    return float(output)


def _fallback_last_activity_epoch(project_root: Path, skip_names: set[str]) -> float | None:
    latest: float | None = None
    try:
        entries = list(os.scandir(project_root))
    except OSError:
        return None
    for entry in entries:
        if entry.name in skip_names:
            continue
        try:
            mtime = entry.stat(follow_symlinks=False).st_mtime
        except OSError:
            continue
        if latest is None or mtime > latest:
            latest = mtime
    return latest


def last_activity_days(project_root: Path, skip_names: set[str]) -> float | None:
    """Heuristic "how long ago was this project last touched".

    Prefers the last git commit time affecting `project_root` (scoped with
    `-- .` so an unrelated commit elsewhere in a monorepo doesn't count).
    Falls back to the newest mtime among the directory's direct children
    (excluding `skip_names`, e.g. the junk dir itself and VCS dirs) when
    there is no git repository.

    This is a heuristic, not a guarantee: a fresh `git clone` resets file
    mtimes, and uncommitted edits don't move the git commit time. It's
    intended to help you *prioritize* what to review, not to be blindly
    trusted for irreversible decisions.
    """
    epoch = _git_last_commit_epoch(project_root)
    if epoch is None:
        epoch = _fallback_last_activity_epoch(project_root, skip_names)
    if epoch is None:
        return None
    return max(0.0, (time.time() - epoch) / 86400.0)


def scan(
    root: Path | str,
    ecosystems: set[str] | None = None,
    excludes: list[str] | None = None,
) -> list[Finding]:
    """Walk `root` and return a Finding for every regenerable directory found."""
    excludes = excludes or []
    root = Path(root).resolve()
    findings: list[Finding] = []

    for dirpath, dirnames, _filenames in os.walk(root, topdown=True, followlinks=False):
        current = Path(dirpath)
        keep: list[str] = []
        matched_here: list[tuple[str, Rule]] = []

        for name in dirnames:
            if name in DEFAULT_SKIP_DIRS:
                continue
            child = current / name
            if _is_excluded(child, name, excludes):
                continue
            if child.is_symlink():
                # Never match, never follow: could point outside `root` or
                # be shared by multiple projects.
                keep.append(name)
                continue

            rule = match_rule(current, name)
            if rule is not None:
                # Always prune traversal into a recognized junk directory,
                # regardless of the ecosystem filter below, so we never
                # waste time walking into (e.g.) node_modules just to
                # discover we didn't want it anyway.
                if ecosystems is None or rule.ecosystem in ecosystems:
                    matched_here.append((name, rule))
                continue

            keep.append(name)

        # Mutating dirnames in place is how os.walk's topdown mode is told
        # not to descend into these entries.
        dirnames[:] = keep

        for name, rule in matched_here:
            junk_path = current / name
            size_bytes, file_count = dir_size(junk_path)
            activity = last_activity_days(current, skip_names={name} | DEFAULT_SKIP_DIRS)
            findings.append(
                Finding(
                    path=junk_path,
                    project_root=current,
                    ecosystem=rule.ecosystem,
                    rule_name=rule.name,
                    regen_hint=rule.regen_hint,
                    size_bytes=size_bytes,
                    file_count=file_count,
                    last_activity_days=activity,
                )
            )

    return findings
