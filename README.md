# devsweep

**Find and safely reclaim disk space from regenerable build, dependency, and cache directories — across every language ecosystem on your machine, not just Node.**

`node_modules`, `__pycache__`, `.venv`, `target`, `.next`, `vendor`, `.terraform`, `build`, `_build`... every ecosystem grows its own pile of directories that are 100% safe to delete because a single command regenerates them. Most of us only clean these up when the laptop starts complaining it's out of space — and then we only remember `node_modules`.

devsweep scans a directory tree, finds *all* of these across Node, Python, Rust, Java/Gradle/Maven, Go, PHP, Terraform, .NET, Elixir, Haskell, and iOS projects, tells you exactly how much space each one is wasting and how old the project is, and lets you delete the ones you don't need — safely.

```
$ devsweep scan ~/code

  #      Size  Ecosystem   Last activity   Path                                    Regenerate with
  1   2.1 GB   node        3 months ago    ~/code/old-prototype/node_modules       npm install / yarn install / pnpm install
  2   890 MB   rust        yesterday       ~/code/parser-rs/target                 cargo build
  3   410 MB   python      1 year ago      ~/code/scraper/.venv                    python -m venv <name> && pip install -r requirements.txt
  4    75 MB   python      today           ~/code/scraper/__pycache__             regenerated automatically by Python

  Total reclaimable: 3.5 GB across 4 directories

$ devsweep clean ~/code
Enter numbers to delete (e.g. 1,3-5), 'all', or press Enter to cancel:
> 1,3
About to permanently delete 2 directories (2.5 GB):
  - ~/code/old-prototype/node_modules
  - ~/code/scraper/.venv
Type 'yes' to confirm: yes
removed ~/code/old-prototype/node_modules (2.1 GB)
removed ~/code/scraper/.venv (410 MB)

Reclaimed 2.5 GB across 2 directories.
```

## Why devsweep and not X

- **[npkill](https://github.com/voidcosmos/npkill)** is great and does one thing well: `node_modules`. If that's all you need, use it. devsweep exists for everyone whose disk is also full of `target/`, `.venv/`, `vendor/`, and `.next/`.
- Most "clean my disk" tools are either GUI disk analyzers (du/ncdu-style — they show you *what's* big, not *what's safe to delete and how to get it back*) or single-ecosystem package manager plugins.
- devsweep is scriptable (`--json`, `--yes`, `--dry-run`) so it also works as a scheduled job or a CI cache-pruning step, not just an interactive tool.

## Install

```
pipx install devsweep     # recommended — isolated environment
# or
pip install devsweep
```

Requires Python 3.9+. Only one runtime dependency: [`rich`](https://github.com/Textualize/rich), for the table output.

## Usage

```
devsweep scan [PATH]                 # list what's found — never deletes anything
devsweep clean [PATH]                # interactively pick what to delete
devsweep clean [PATH] --yes          # delete everything found, no prompt (scriptable)
devsweep clean [PATH] --yes --dry-run  # preview exactly what --yes would delete
```

Both commands accept the same filters:

| Flag | Example | Meaning |
|---|---|---|
| `--ecosystem` | `--ecosystem node,python` | Only match these ecosystems |
| `--min-size` | `--min-size 50MB` | Ignore anything smaller |
| `--older-than` | `--older-than 30d` (also `w`, `m`, `y`) | Only match projects whose last activity is at least this old |
| `--exclude` | `--exclude "*/legacy/*"` | Skip paths matching a glob (repeatable) |
| `--json` | | Machine-readable output instead of a table |

`PATH` defaults to the current directory.

## Safety design

This is the part that matters most, so it's not an afterthought:

- **Marker-aware detection.** A directory named `build` or `target` or `vendor` is only ever flagged if a sibling file proves what created it (`Cargo.toml` next to `target`, `package.json` next to `node_modules`, `go.mod` next to `vendor`, and so on). Unambiguous names like `__pycache__` and `.pytest_cache` don't need a marker. This is the difference between a tool that's actually safe to run against `~` and one that deletes your handwritten `bin/` scripts folder.
- **Dry-run by default in every ambiguous situation.** `devsweep clean` without `--yes` always shows you the full list and asks for explicit, typed confirmation before deleting anything. Non-interactive contexts (no TTY, e.g. cron or CI) refuse to delete unless you pass `--yes` — there's no silent default that destroys data.
- **Never follows or matches symlinks.** A symlinked `node_modules` (common in pnpm/yarn workspaces) is never reported or touched, so devsweep can't be tricked into deleting a directory shared by another project, and can't loop forever on a symlink cycle.
- **Matched directories are never descended into.** Nested caches inside e.g. `node_modules` are never discovered or double-counted — and devsweep doesn't waste time walking gigabytes of dependency trees it's not going to report on anyway.
- **"Last activity" is a heuristic, not a guarantee.** It prefers the last git commit date touching that path, falling back to file modification times when there's no git repo. A project you're actively editing but haven't committed in a while can look "stale" — always glance at the list before confirming a delete.

## Supported ecosystems

| Ecosystem | Directories detected |
|---|---|
| Node.js | `node_modules`, `dist`, `.next`, `.nuxt`, `.turbo`, `.parcel-cache`, `.svelte-kit`, `.angular` |
| Python | `__pycache__`, `.pytest_cache`, `.mypy_cache`, `.ruff_cache`, `.tox`, `.nox`, `venv`/`.venv`/`env`, `dist`, `build` |
| Rust | `target` |
| Java / Gradle / Maven | `target`, `build`, `.gradle` |
| Go | `vendor` |
| PHP | `vendor` |
| Terraform | `.terraform` |
| .NET | `bin`, `obj` |
| Elixir | `_build`, `deps` |
| Haskell | `.stack-work` |
| iOS / Xcode | `DerivedData` |
| Generic | `.nyc_output`, `htmlcov` (test coverage artifacts) |

Missing your favorite ecosystem or build tool? Adding one is a single entry in `src/devsweep/rules.py` — see [CONTRIBUTING.md](CONTRIBUTING.md).

## Scripting examples

```bash
# Weekly cron job: reclaim anything untouched for 90+ days, quietly
devsweep clean ~/code --older-than 90d --yes >> ~/devsweep.log

# CI: fail the build if a stray cache directory over 500MB shows up
devsweep scan . --min-size 500MB --json | jq -e 'length == 0'
```

## Development

```bash
git clone https://github.com/jainaarav257-netizen/devsweep
cd devsweep
pip install -e ".[dev]"
pytest
ruff check .
mypy src
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for how the rule system works and how to add support for a new ecosystem.

## License

MIT — see [LICENSE](LICENSE).
