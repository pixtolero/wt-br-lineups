# Changelog

All notable changes to this project are documented here.
Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) — versioning: [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added
- Update check: `--check-update` on the CLI and a "Check for updates" button in the GUI preferences (queries the latest GitHub release on demand only; nothing is sent automatically).

### Changed
- New blue application icon (tank); SVG source in `packaging/icon-source.svg`.

## [1.0.0] - 2026-12-04

First public release. (Earlier internal numbering v3–v4.3 in the `br_lineups.py` docstring predates the public repository.)

### Added
- GTK4/libadwaita GUI with vehicle thumbnails, nation flags (sub-tree aware) and Premium/Event tags.
- Modes: Ground RB, Naval RB, Infantry (placeholder, "Not yet").
- CAS and helicopter columns, naval aircraft column.
- Six interface languages: fr, en, de, it, es, ru; persistent preferences.
- CLI with JSON / Markdown output and styled PDF export.
- `install.sh` (with `--uninstall` / `--purge`), desktop entry and icons.
- `--version` flag and `--prefixes` diagnostic.

[Unreleased]: https://github.com/pixtolero/wt-br-lineups/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/pixtolero/wt-br-lineups/releases/tag/v1.0.0
