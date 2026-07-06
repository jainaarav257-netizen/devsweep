"""Detection rules for regenerable directories.

Each :class:`Rule` maps one or more directory names to an ecosystem. To avoid
false positives on generically-named directories (``build``, ``dist``,
``target``, ``bin``...), a rule can require that at least one "marker" file
be present as a *sibling* of the matched directory (i.e. inside its parent)
before it is considered a real match. Markers may be exact filenames or glob
patterns (containing ``*``, ``?``, or ``[``).

Directories with no markers (like ``__pycache__`` or ``.pytest_cache``) are
considered unambiguous enough that no marker check is needed.

Adding support for a new ecosystem is a matter of adding one line here.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class Rule:
    name: str
    dir_names: tuple[str, ...]
    ecosystem: str
    regen_hint: str
    markers: tuple[str, ...] = field(default_factory=tuple)


RULES: tuple[Rule, ...] = (
    Rule(
        "node-modules",
        ("node_modules",),
        "node",
        "npm install / yarn install / pnpm install",
        markers=("package.json",),
    ),
    Rule(
        "python-pycache",
        ("__pycache__",),
        "python",
        "regenerated automatically by Python",
    ),
    Rule(
        "pytest-cache",
        (".pytest_cache",),
        "python",
        "regenerated automatically by pytest",
    ),
    Rule(
        "mypy-cache",
        (".mypy_cache",),
        "python",
        "regenerated automatically by mypy",
    ),
    Rule(
        "ruff-cache",
        (".ruff_cache",),
        "python",
        "regenerated automatically by ruff",
    ),
    Rule(
        "tox",
        (".tox",),
        "python",
        "tox",
        markers=("tox.ini", "pyproject.toml"),
    ),
    Rule(
        "nox",
        (".nox",),
        "python",
        "nox",
        markers=("noxfile.py",),
    ),
    Rule(
        "venv",
        ("venv", ".venv", "env"),
        "python",
        "python -m venv <name> && pip install -r requirements.txt",
        markers=("requirements.txt", "pyproject.toml", "Pipfile", "setup.py", "setup.cfg"),
    ),
    Rule(
        "rust-target",
        ("target",),
        "rust",
        "cargo build",
        markers=("Cargo.toml",),
    ),
    Rule(
        "jvm-target",
        ("target",),
        "java",
        "mvn package",
        markers=("pom.xml",),
    ),
    Rule(
        "gradle-build",
        ("build",),
        "java",
        "gradle build",
        markers=("build.gradle", "build.gradle.kts", "settings.gradle", "settings.gradle.kts"),
    ),
    Rule(
        "gradle-cache",
        (".gradle",),
        "java",
        "gradle build (redownloads dependencies)",
        markers=("build.gradle", "build.gradle.kts", "settings.gradle"),
    ),
    Rule(
        "py-dist",
        ("dist", "build"),
        "python",
        "python -m build",
        markers=("pyproject.toml", "setup.py"),
    ),
    Rule(
        "node-dist",
        ("dist",),
        "node",
        "npm run build",
        markers=("package.json",),
    ),
    Rule(
        "next-cache",
        (".next",),
        "node",
        "regenerated automatically by next dev / next build",
        markers=("next.config.js", "next.config.mjs", "next.config.ts", "package.json"),
    ),
    Rule(
        "nuxt-cache",
        (".nuxt",),
        "node",
        "nuxt build",
        markers=("nuxt.config.js", "nuxt.config.ts"),
    ),
    Rule(
        "turbo-cache",
        (".turbo",),
        "node",
        "regenerated automatically by turborepo",
        markers=("turbo.json",),
    ),
    Rule(
        "parcel-cache",
        (".parcel-cache",),
        "node",
        "regenerated automatically by parcel",
        markers=("package.json",),
    ),
    Rule(
        "svelte-kit",
        (".svelte-kit",),
        "node",
        "regenerated automatically by svelte-kit",
        markers=("svelte.config.js",),
    ),
    Rule(
        "angular-cache",
        (".angular",),
        "node",
        "regenerated automatically by the angular CLI",
        markers=("angular.json",),
    ),
    Rule(
        "coverage-artifacts",
        (".nyc_output", "htmlcov"),
        "generic",
        "re-run your test coverage command",
    ),
    Rule(
        "go-vendor",
        ("vendor",),
        "go",
        "go mod vendor",
        markers=("go.mod",),
    ),
    Rule(
        "php-vendor",
        ("vendor",),
        "php",
        "composer install",
        markers=("composer.json",),
    ),
    Rule(
        "terraform",
        (".terraform",),
        "terraform",
        "terraform init",
        markers=("*.tf",),
    ),
    Rule(
        "xcode-derived-data",
        ("DerivedData",),
        "ios",
        "regenerated automatically by Xcode",
    ),
    Rule(
        "dotnet-build-output",
        ("bin", "obj"),
        "dotnet",
        "dotnet build",
        markers=("*.csproj", "*.sln", "*.fsproj"),
    ),
    Rule(
        "haskell-stack-work",
        (".stack-work",),
        "haskell",
        "stack build",
        markers=("stack.yaml",),
    ),
    Rule(
        "elixir-build",
        ("_build",),
        "elixir",
        "mix compile",
        markers=("mix.exs",),
    ),
    Rule(
        "elixir-deps",
        ("deps",),
        "elixir",
        "mix deps.get",
        markers=("mix.exs",),
    ),
)


def _markers_present(parent: Path, markers: tuple[str, ...]) -> bool:
    if not markers:
        return True
    for marker in markers:
        if any(ch in marker for ch in "*?["):
            try:
                if any(parent.glob(marker)):
                    return True
            except OSError:
                continue
        else:
            if (parent / marker).exists():
                return True
    return False


def match_rule(parent: Path, dir_name: str) -> Rule | None:
    """Return the first rule that matches `dir_name` living inside `parent`,
    or None if no rule matches (including because a required marker file is
    missing).
    """
    for rule in RULES:
        if dir_name in rule.dir_names and _markers_present(parent, rule.markers):
            return rule
    return None


def known_ecosystems() -> tuple[str, ...]:
    seen: list[str] = []
    for rule in RULES:
        if rule.ecosystem not in seen:
            seen.append(rule.ecosystem)
    return tuple(seen)
