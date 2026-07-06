from devsweep.rules import known_ecosystems, match_rule


def test_node_modules_matches_with_package_json(tmp_path):
    (tmp_path / "package.json").write_text("{}")
    (tmp_path / "node_modules").mkdir()
    rule = match_rule(tmp_path, "node_modules")
    assert rule is not None
    assert rule.ecosystem == "node"


def test_node_modules_no_match_without_package_json(tmp_path):
    (tmp_path / "node_modules").mkdir()
    assert match_rule(tmp_path, "node_modules") is None


def test_pycache_always_matches_without_marker(tmp_path):
    (tmp_path / "__pycache__").mkdir()
    rule = match_rule(tmp_path, "__pycache__")
    assert rule is not None
    assert rule.ecosystem == "python"


def test_unknown_dir_never_matches(tmp_path):
    (tmp_path / "src").mkdir()
    assert match_rule(tmp_path, "src") is None


def test_venv_matches_with_any_marker(tmp_path):
    (tmp_path / "pyproject.toml").write_text("")
    (tmp_path / ".venv").mkdir()
    rule = match_rule(tmp_path, ".venv")
    assert rule is not None
    assert rule.ecosystem == "python"


def test_venv_no_match_without_marker(tmp_path):
    (tmp_path / ".venv").mkdir()
    assert match_rule(tmp_path, ".venv") is None


def test_target_prefers_rust_over_java_when_both_markers_present(tmp_path):
    (tmp_path / "Cargo.toml").write_text("")
    (tmp_path / "pom.xml").write_text("")
    (tmp_path / "target").mkdir()
    rule = match_rule(tmp_path, "target")
    assert rule is not None
    assert rule.ecosystem == "rust"


def test_target_java_when_only_pom(tmp_path):
    (tmp_path / "pom.xml").write_text("")
    (tmp_path / "target").mkdir()
    rule = match_rule(tmp_path, "target")
    assert rule is not None
    assert rule.ecosystem == "java"


def test_target_no_match_without_any_marker(tmp_path):
    (tmp_path / "target").mkdir()
    assert match_rule(tmp_path, "target") is None


def test_terraform_glob_marker(tmp_path):
    (tmp_path / "main.tf").write_text("")
    (tmp_path / ".terraform").mkdir()
    rule = match_rule(tmp_path, ".terraform")
    assert rule is not None
    assert rule.ecosystem == "terraform"


def test_terraform_no_match_without_tf_file(tmp_path):
    (tmp_path / ".terraform").mkdir()
    assert match_rule(tmp_path, ".terraform") is None


def test_go_vendor_vs_php_vendor(tmp_path):
    (tmp_path / "go.mod").write_text("")
    (tmp_path / "vendor").mkdir()
    rule = match_rule(tmp_path, "vendor")
    assert rule is not None
    assert rule.ecosystem == "go"


def test_php_vendor(tmp_path):
    (tmp_path / "composer.json").write_text("")
    (tmp_path / "vendor").mkdir()
    rule = match_rule(tmp_path, "vendor")
    assert rule is not None
    assert rule.ecosystem == "php"


def test_dotnet_bin_matches_with_csproj(tmp_path):
    (tmp_path / "App.csproj").write_text("")
    (tmp_path / "bin").mkdir()
    rule = match_rule(tmp_path, "bin")
    assert rule is not None
    assert rule.ecosystem == "dotnet"


def test_bin_no_match_without_dotnet_marker(tmp_path):
    (tmp_path / "bin").mkdir()
    assert match_rule(tmp_path, "bin") is None


def test_known_ecosystems_includes_expected_and_has_no_duplicates():
    ecosystems = known_ecosystems()
    assert len(ecosystems) == len(set(ecosystems))
    for expected in ("node", "python", "rust", "java", "go", "php", "terraform", "dotnet"):
        assert expected in ecosystems
