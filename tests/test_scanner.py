import os
import subprocess
import time
from pathlib import Path

import pytest

from devsweep.scanner import dir_size, last_activity_days, scan


def _write_file(path: Path, size: int = 10) -> None:
    path.write_bytes(b"x" * size)


def test_scan_finds_node_modules_with_marker(tmp_path):
    (tmp_path / "package.json").write_text("{}")
    nm = tmp_path / "node_modules"
    nm.mkdir()
    _write_file(nm / "a.js", 100)
    _write_file(nm / "b.js", 50)

    findings = scan(tmp_path)
    assert len(findings) == 1
    f = findings[0]
    assert f.ecosystem == "node"
    assert f.path == nm.resolve()
    assert f.size_bytes == 150
    assert f.file_count == 2


def test_scan_does_not_flag_generic_build_without_marker(tmp_path):
    (tmp_path / "build").mkdir()
    findings = scan(tmp_path)
    assert findings == []


def test_scan_prunes_traversal_into_matched_dirs(tmp_path):
    # A __pycache__ living *inside* node_modules must never be reported,
    # and must not even be visited, once node_modules itself is matched.
    (tmp_path / "package.json").write_text("{}")
    nm = tmp_path / "node_modules"
    nested_pycache = nm / "some_pkg" / "__pycache__"
    nested_pycache.mkdir(parents=True)
    _write_file(nested_pycache / "mod.pyc", 20)

    findings = scan(tmp_path)
    assert len(findings) == 1
    assert findings[0].rule_name == "node-modules"


def test_scan_ecosystem_filter_still_prunes_but_does_not_yield(tmp_path):
    (tmp_path / "package.json").write_text("{}")
    nm = tmp_path / "node_modules"
    nested_pycache = nm / "some_pkg" / "__pycache__"
    nested_pycache.mkdir(parents=True)

    findings = scan(tmp_path, ecosystems={"python"})
    # node_modules is filtered out, and because it's pruned regardless of
    # the filter, the __pycache__ nested inside it is never discovered.
    assert findings == []


def test_scan_respects_exclude_pattern(tmp_path):
    (tmp_path / "package.json").write_text("{}")
    (tmp_path / "node_modules").mkdir()

    findings = scan(tmp_path, excludes=["node_modules"])
    assert findings == []


def test_scan_multiple_ecosystems_in_one_tree(tmp_path):
    node_dir = tmp_path / "frontend"
    node_dir.mkdir()
    (node_dir / "package.json").write_text("{}")
    (node_dir / "node_modules").mkdir()

    python_dir = tmp_path / "backend"
    python_dir.mkdir()
    (python_dir / "pyproject.toml").write_text("")
    (python_dir / "__pycache__").mkdir()
    (python_dir / ".venv").mkdir()

    findings = scan(tmp_path)
    ecosystems = {f.ecosystem for f in findings}
    assert ecosystems == {"node", "python"}
    rule_names = {f.rule_name for f in findings}
    assert rule_names == {"node-modules", "python-pycache", "venv"}


def test_scan_skips_symlinked_directory_named_like_a_match(tmp_path):
    real_target = tmp_path / "real_shared_dir"
    real_target.mkdir()
    _write_file(real_target / "big.bin", 10_000)

    project = tmp_path / "project"
    project.mkdir()
    (project / "package.json").write_text("{}")
    symlink_path = project / "node_modules"
    try:
        os.symlink(real_target, symlink_path, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("symlinks not supported on this platform/user")

    findings = scan(tmp_path)
    assert findings == []


@pytest.mark.skipif(os.name == "nt", reason="permission bits behave differently on Windows")
def test_scan_survives_permission_denied_directory(tmp_path):
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        pytest.skip("running as root, permission bits are not enforced")

    (tmp_path / "package.json").write_text("{}")
    locked = tmp_path / "node_modules"
    locked.mkdir()
    (locked / "inner").mkdir()
    _write_file(locked / "inner" / "f.txt", 5)

    original_mode = locked.stat().st_mode
    try:
        locked.chmod(0o000)
        findings = scan(tmp_path)
    finally:
        locked.chmod(original_mode)

    assert len(findings) == 1
    assert findings[0].size_bytes == 0


def test_dir_size_counts_nested_files(tmp_path):
    base = tmp_path / "d"
    (base / "a" / "b").mkdir(parents=True)
    _write_file(base / "top.txt", 10)
    _write_file(base / "a" / "mid.txt", 20)
    _write_file(base / "a" / "b" / "deep.txt", 30)

    size, count = dir_size(base)
    assert size == 60
    assert count == 3


def test_last_activity_days_git_repo(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "file.txt").write_text("hello")

    ten_days_ago = int(time.time()) - 10 * 86400
    env = dict(os.environ)
    env.update(
        {
            "GIT_AUTHOR_NAME": "Test",
            "GIT_AUTHOR_EMAIL": "test@example.com",
            "GIT_COMMITTER_NAME": "Test",
            "GIT_COMMITTER_EMAIL": "test@example.com",
            "GIT_AUTHOR_DATE": f"{ten_days_ago} +0000",
            "GIT_COMMITTER_DATE": f"{ten_days_ago} +0000",
        }
    )

    def run(*args):
        subprocess.run(["git", *args], cwd=repo, env=env, check=True, capture_output=True)

    try:
        run("init", "-q")
        run("add", "file.txt")
        run("commit", "-q", "-m", "initial commit")
    except (FileNotFoundError, subprocess.CalledProcessError):
        pytest.skip("git is not available in this environment")

    days = last_activity_days(repo, skip_names=set())
    assert days is not None
    assert 9.5 < days < 10.5


def test_last_activity_days_fallback_to_mtime_without_git(tmp_path):
    project = tmp_path / "project"
    project.mkdir()
    (project / "file.txt").write_text("hello")

    days = last_activity_days(project, skip_names=set())
    assert days is not None
    assert days < 1


def test_last_activity_days_none_when_nothing_to_go_on(tmp_path):
    empty = tmp_path / "empty"
    empty.mkdir()
    days = last_activity_days(empty, skip_names=set())
    assert days is None
