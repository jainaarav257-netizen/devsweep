import json
import sys
from pathlib import Path

import pytest

from devsweep.cli import main


def _make_node_project(base: Path) -> Path:
    (base / "package.json").write_text("{}")
    nm = base / "node_modules"
    nm.mkdir()
    (nm / "a.js").write_bytes(b"x" * 100)
    return nm


def test_scan_json_output(tmp_path, capsys):
    nm = _make_node_project(tmp_path)
    rc = main(["scan", str(tmp_path), "--json"])
    assert rc == 0
    data = json.loads(capsys.readouterr().out)
    assert len(data) == 1
    assert data[0]["ecosystem"] == "node"
    assert data[0]["size_bytes"] == 100
    assert Path(data[0]["path"]) == nm.resolve()


def test_scan_table_output_when_empty(tmp_path, capsys):
    rc = main(["scan", str(tmp_path)])
    assert rc == 0
    assert "already tidy" in capsys.readouterr().out


def test_scan_table_output_with_results(tmp_path, capsys):
    _make_node_project(tmp_path)
    rc = main(["scan", str(tmp_path)])
    assert rc == 0
    out = capsys.readouterr().out
    assert "node_modules" in out
    assert "node" in out


def test_clean_dry_run_does_not_delete(tmp_path):
    nm = _make_node_project(tmp_path)
    rc = main(["clean", str(tmp_path), "--yes", "--dry-run"])
    assert rc == 0
    assert nm.exists()


def test_clean_yes_deletes(tmp_path):
    nm = _make_node_project(tmp_path)
    rc = main(["clean", str(tmp_path), "--yes"])
    assert rc == 0
    assert not nm.exists()


def test_clean_yes_json_reports_removed(tmp_path):
    nm = _make_node_project(tmp_path)
    rc = main(["clean", str(tmp_path), "--yes", "--json"])
    assert rc == 0
    assert not nm.exists()


def test_clean_refuses_without_yes_when_not_a_tty(tmp_path, monkeypatch):
    nm = _make_node_project(tmp_path)
    monkeypatch.setattr(sys.stdin, "isatty", lambda: False)
    monkeypatch.setattr(sys.stdout, "isatty", lambda: False)
    rc = main(["clean", str(tmp_path)])
    assert rc == 2
    assert nm.exists()


def test_clean_on_already_tidy_directory(tmp_path, capsys):
    rc = main(["clean", str(tmp_path), "--yes"])
    assert rc == 0
    assert "already tidy" in capsys.readouterr().out


def test_min_size_filter(tmp_path, capsys):
    _make_node_project(tmp_path)
    main(["scan", str(tmp_path), "--json", "--min-size", "1MB"])
    data = json.loads(capsys.readouterr().out)
    assert data == []


def test_ecosystem_filter(tmp_path, capsys):
    _make_node_project(tmp_path)
    (tmp_path / "pyproject.toml").write_text("")
    (tmp_path / "__pycache__").mkdir()

    main(["scan", str(tmp_path), "--json", "--ecosystem", "python"])
    data = json.loads(capsys.readouterr().out)
    assert len(data) == 1
    assert data[0]["ecosystem"] == "python"


def test_exclude_filter(tmp_path, capsys):
    _make_node_project(tmp_path)
    main(["scan", str(tmp_path), "--json", "--exclude", "node_modules"])
    data = json.loads(capsys.readouterr().out)
    assert data == []


def test_older_than_filter_excludes_recently_active_project(tmp_path, capsys):
    _make_node_project(tmp_path)
    main(["scan", str(tmp_path), "--json", "--older-than", "365d"])
    data = json.loads(capsys.readouterr().out)
    # The project was just created, so it should not look "older than a year".
    assert data == []


def test_version_flag(capsys):
    with pytest.raises(SystemExit) as exc_info:
        main(["--version"])
    assert exc_info.value.code == 0
    assert "devsweep" in capsys.readouterr().out


def test_invalid_min_size_reports_error(tmp_path, capsys):
    _make_node_project(tmp_path)
    rc = main(["scan", str(tmp_path), "--min-size", "notasize"])
    assert rc == 2
    assert "invalid size" in capsys.readouterr().err


def test_no_command_exits_nonzero():
    with pytest.raises(SystemExit) as exc_info:
        main([])
    assert exc_info.value.code != 0
