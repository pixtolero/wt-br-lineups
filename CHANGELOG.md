# Changelog

All notable changes to this project are documented here.
Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) — versioning: [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [1.2.0] - 2027-01-01

### Added
- Home page: list of the latest RB Battle Rating changes, detected when the vehicle list is refreshed, with a nation filter.
- Copy a lineup to the clipboard.
- Keyboard shortcuts: Ctrl+F (search), Ctrl+R or F5 (refresh), Ctrl+E (export PDF), Ctrl+M (mode selection).

### Changed
- Search covers all nations and ignores case, accents, spaces and punctuation.

### Fixed
- Show the matchmaking BR when an aircraft is above the ground BR of a lineup (GUI, PDF, Markdown; `mm_br` in JSON).

## [1.1.3] - 2026-12-19

### Fixed
- Fix GUI lineup generation when Ground RB aircraft inclusion is enabled by initializing the aircraft BR allowance in the GUI options.
- Display GUI generation errors instead of leaving the loading screen running indefinitely.

## [1.1.2] - 2026-12-19

### Added
- Optional Ground RB aircraft inclusion up to +1.0 BR, with a Preferences warning explaining that aircraft can raise the lineup's effective matchmaking BR.
- Home-screen explanation of the aircraft option and its matchmaking consequence, translated into all six interface languages.

### Changed
- Keep Ground RB aircraft excluded by default; aircraft inclusion is controlled by the user's saved preference (and the `--cas` CLI flag).
- Keep the minimum vehicle threshold based on ground vehicles only.

## [1.1.1] - 2026-12-12

### Added
- Flatpak packaging: flatpak-builder manifest (`packaging/flatpak/io.github.pixtolero.WtBrLineups.yml`, GNOME 50 runtime) reusing the `make install` base; the Release workflow attaches a single-file `.flatpak` bundle to each release, checksummed in `SHA256SUMS-packages`.

## [1.1.0] - 2026-12-12

### Added
- System-wide install: `Makefile` (`make install [PREFIX=/usr] [DESTDIR=...]`, `make uninstall`, `make check`) following the FHS / XDG layout, AppStream metadata (`packaging/io.github.pixtolero.WtBrLineups.metainfo.xml.in`) and a `wt-br-lineups-cli` launcher.
- Distribution packages: Debian (`packaging/debian`, `packaging/build-deb.sh`), RPM (`packaging/rpm/wt-br-lineups.spec`), Arch (`packaging/arch/PKGBUILD`) and Nix (`flake.nix`, `packaging/nix`).
- `.github/workflows/packages.yml`: builds and smoke-tests every package format; the Release workflow attaches the packages and `SHA256SUMS-packages` to the release.
- Packaged installs (launcher sets `WT_LINEUPS_PACKAGED=1`) hide the GUI "Check for updates" button: the package manager handles updates.

## [1.0.0] - 2026-12-05

First public release. (Earlier internal numbering v3–v4.3 in the `br_lineups.py` docstring predates the public repository.)

### Added
- GTK4/libadwaita GUI with vehicle thumbnails, nation flags (sub-tree aware) and Premium/Event tags.
- Modes: Ground RB, Naval RB, Infantry (placeholder, "Not yet").
- CAS and helicopter columns, naval aircraft column.
- Six interface languages: fr, en, de, it, es, ru; persistent preferences.
- CLI with JSON / Markdown output and styled PDF export.
- `install.sh` (with `--uninstall` / `--purge`), desktop entry and icons.
- `--version` flag and `--prefixes` diagnostic.
- Update check: `--check-update` on the CLI and a "Check for updates" button in the GUI preferences (queries the latest GitHub release on demand only; nothing is sent automatically).

### Changed
- New blue application icon (tank); SVG source in `packaging/icon-source.svg`.

[Unreleased]: https://github.com/pixtolero/wt-br-lineups/compare/v1.2.0...HEAD
[1.2.0]: https://github.com/pixtolero/wt-br-lineups/compare/v1.1.3...v1.2.0
[1.1.3]: https://github.com/pixtolero/wt-br-lineups/compare/v1.1.2...v1.1.3
[1.1.2]: https://github.com/pixtolero/wt-br-lineups/compare/v1.1.1...v1.1.2
[1.1.1]: https://github.com/pixtolero/wt-br-lineups/compare/v1.1.0...v1.1.1
[1.1.0]: https://github.com/pixtolero/wt-br-lineups/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/pixtolero/wt-br-lineups/releases/tag/v1.0.0
