# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Fixed
- `scan`'s table output no longer wraps or truncates long paths mid-word when stdout isn't a real terminal (piped, redirected, or captured by tests). The fallback console width is now sized to the widest cell in each column instead of a fixed 200.

## [0.1.0] - 2026-07-06

### Added
- Initial release.
- `devsweep scan` and `devsweep clean` commands.
- Marker-aware detection rules for Node, Python, Rust, Java/Gradle/Maven, Go, PHP, Terraform, .NET, Elixir, Haskell, and iOS/Xcode.
- Interactive multi-select deletion with typed confirmation, plus a scriptable `--yes`/`--dry-run`/`--json` mode.
- Filters: `--ecosystem`, `--min-size`, `--older-than`, `--exclude`.
- Git-aware "last activity" heuristic with a file-mtime fallback.
