# Changelog

All notable changes to this project are documented here.
Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) — versioning: [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added
- `--inspect-junk [FILTER]`: lists every vehicle removed by a blacklist pattern or SPAA-system fusion, grouped by reason, with an obsolete-pattern check and a `*` on probable false positives.
- `names_override.json` (`ids` and `tokens`) for display-name exceptions; `--names FILE`, `$WT_LINEUPS_NAMES`, `~/.config/wt_lineups/names_override.json`. Shipped and installed with the app.
- `--strict-slots`: leave a slot empty (`—` in the PDF and markdown, `missing_slots` in the JSON) when no vehicle of its class is in the BR window. Default behaviour is unchanged: the slot takes the best unused vehicle of the mode.
- Vehicles carry `display_id` and `junk_reason`; JSON output has `display_id` and `missing_slots`.
- System-wide install: `Makefile` (`make install [PREFIX=/usr] [DESTDIR=...]`, `make uninstall`, `make check`) following the FHS / XDG layout, AppStream metadata (`packaging/io.github.pixtolero.WtBrLineups.metainfo.xml.in`) and a `wt-br-lineups-cli` launcher.
- Distribution packages: Debian (`packaging/debian`, `packaging/build-deb.sh`), RPM (`packaging/rpm/wt-br-lineups.spec`), Arch (`packaging/arch/PKGBUILD`) and Nix (`flake.nix`, `packaging/nix`).
- `.github/workflows/packages.yml`: builds and smoke-tests every package format; the Release workflow attaches the packages and `SHA256SUMS-packages` to the release.
- `/etc/wt-br-lineups/names_override.json` is read for system-wide name overrides.
- Packaged installs (launcher sets `WT_LINEUPS_PACKAGED=1`) hide the GUI "Check for updates" button: the package manager handles updates.

### Changed
- When a slot is filled by a vehicle of another class, or a lineup has fewer vehicles than slots, one summary line on stderr says how many lineups are concerned and for which slots.
- PDF text is measured with the exact Helvetica / Helvetica-Bold AFM widths instead of per-class estimates (right alignment and truncation are now accurate; a name too long for a single word is cut with an ellipsis).

### Fixed
- `dedupe_systems` no longer overwrites a vehicle's `id` (the API identifier is kept; the fused SPAA system's stem is in `display_id`), and `diag()` no longer depends on `vehicles` and the raw list staying aligned.
- Short real words (`Ram`, `Lee`, `Leo`, `Cat`...) are no longer forced to uppercase when listed in `names_override.json`.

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

[Unreleased]: https://github.com/pixtolero/wt-br-lineups/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/pixtolero/wt-br-lineups/releases/tag/v1.0.0
