# wt-br-lineups

![](packaging/icons/128x128/io.github.pixtolero.WtBrLineups.png)

Generate **ground and naval RB lineups** for War Thunder from live datamined Battle Ratings — with a CLI, a styled PDF report, and a GTK4 / libadwaita GUI.

Data comes from the [WarThunder-Vehicles-API](https://github.com/Sgambe33/WarThunder-Vehicles-API), which mines the game files after every update, so BRs always match the current game version.

> ⚠️ Not affiliated with, or endorsed by, Gaijin Entertainment.

## Screenshots

### Application

| Home / mode selection | Ground RB lineups |
|---|---|
| ![Home screen](screenshots/home.png) | ![Ground RB lineups](screenshots/ground.png) |

| Naval RB lineups | Preferences |
|---|---|
| ![Naval RB lineups](screenshots/naval.png) | ![Preferences](screenshots/preferences.png) |

### PDF report

![PDF sample](screenshots/pdf.png)

## Features

- **Game modes**: *mixed ground RB* and *mixed naval RB* (ships use their naval RB BR; aircraft can be shown next to naval lineups too). The GUI asks which one at startup, with a vehicle-type icon strip next to each mode (tank + aircraft + helicopter, ship + aircraft), can remember your choice, and has a button to switch. *Infantry* is listed as **Not yet**: the mode isn't in the game.
- **One-BR-step lineups**: for every top BR of a nation, builds a lineup from vehicles within `0.4` BR below the top vehicle (configurable, e.g. `--br-gap 1.0` for the classic RB matchmaking window).
- **Slot composition**: fills slots in priority order, fully customizable per mode (ground default `MBT, MBT, TD, Light, SPAA`; naval default `Destroyer, Destroyer, Cruiser, Boat, Boat`).
- **CAS & helicopters**: optionally include aircraft and helicopters, using their *Ground RB* BR (exactly what matters for a lineup). If the API has no ground BR for an aircraft, its air RB BR is used instead.
- **Styled PDF report**: cover page with nation index and page references, one section per nation, purple BR badges, two-column layout, atomic lineup blocks (never split across pages). Pure Python stdlib — no reportlab, no pip.
- **GTK4 GUI** (libadwaita): nation sidebar with flags, BR-band filters, name search, vehicle thumbnails fetched in the background, origin-country flags (sub-trees like Greek vehicles in the Israeli tree), Premium/Event/Pack tags, CAS/helicopter companion column per lineup.
- **Smart cleaning**: SPAA systems (FCS + launcher + radar + command post) fused into one entry, tutorial/killstreak/event-junk filtered, marketplace 3D skins deduplicated.
- **i18n**: English, French, German, Italian, Spanish and Russian interface, preferences saved.
- **Offline-friendly**: vehicle list cached locally with TTL; falls back to the stale cache if the API is down.

## Installation

Pick the way that fits your system. Packages install system-wide (`/usr`) and are updated by your package manager; the per-user script needs no root.

| Your system | Recommended | Needs root |
|---|---|---|
| Debian, Ubuntu, Mint, Pop!_OS… | [`.deb` package](#debian--ubuntu-deb) | yes |
| Fedora, RHEL-family | [`.rpm` package](#fedora-rpm) | yes |
| Arch, Manjaro, CachyOS, EndeavourOS | [pacman package](#arch-linux-pacman) | yes |
| NixOS, Nix on any distro | [flake](#nixos--nix) | no (Nix) |
| Anything else, or no root | [per-user install script](#per-user-install-no-root) | no |

> Packages are attached to each [release](https://github.com/pixtolero/wt-br-lineups/releases) by the **Release** workflow, starting with the first release made after packaging was added. Until then, use the per-user script, or build the package yourself ([Building packages](#building-packages-from-source)).

Each release also has `SHA256SUMS-packages`; check a download with `sha256sum -c --ignore-missing SHA256SUMS-packages`.

### Debian / Ubuntu (.deb)

```bash
# Download wt-br-lineups_X.Y.Z_all.deb from the Releases page, then:
sudo apt install ./wt-br-lineups_X.Y.Z_all.deb
```

`apt` pulls the dependencies for you (`python3-gi`, `gir1.2-gtk-4.0`, `gir1.2-adw-1`). The distribution must provide GTK 4 and libadwaita 1 (`gir1.2-gtk-4.0`, `gir1.2-adw-1`).

### Fedora (.rpm)

```bash
sudo dnf install ./wt-br-lineups-X.Y.Z-1.fcNN.noarch.rpm
```

Dependencies (`python3-gobject`, `gtk4`, `libadwaita`) are installed automatically.

### Arch Linux (pacman)

```bash
sudo pacman -U wt-br-lineups-X.Y.Z-1-any.pkg.tar.zst
```

Dependencies (`python-gobject`, `gtk4`, `libadwaita`) come from the official repositories. The package definition is in [`packaging/arch/PKGBUILD`](packaging/arch/PKGBUILD); it is not on the AUR yet.

### NixOS / Nix

With flakes enabled:

```bash
nix run github:pixtolero/wt-br-lineups           # run the GUI without installing
nix run github:pixtolero/wt-br-lineups#cli -- --version
nix profile install github:pixtolero/wt-br-lineups
```

On NixOS, add it to your flake-based configuration:

```nix
{
  inputs.wt-br-lineups.url = "github:pixtolero/wt-br-lineups";
  # ...
  outputs = { nixpkgs, wt-br-lineups, ... }: {
    nixosConfigurations.myhost = nixpkgs.lib.nixosSystem {
      system = "x86_64-linux";
      modules = [
        ({ pkgs, ... }: {
          nixpkgs.overlays = [ wt-br-lineups.overlays.default ];
          environment.systemPackages = [ pkgs.wt-br-lineups ];
        })
      ];
    };
  };
}
```

Without flakes: `nix-build packaging/nix` in a clone, or `pkgs.callPackage ./packaging/nix/package.nix { }`.

### What the packages install

| What | Where |
|---|---|
| GUI launcher | `/usr/bin/wt-br-lineups` |
| Command-line tool | `/usr/bin/wt-br-lineups-cli` |
| Python scripts and default `names_override.json` | `/usr/share/wt-br-lineups/` |
| Menu entry | `/usr/share/applications/io.github.pixtolero.WtBrLineups.desktop` |
| Icons | `/usr/share/icons/hicolor/` |
| AppStream metadata (software centers) | `/usr/share/metainfo/io.github.pixtolero.WtBrLineups.metainfo.xml` |
| Licence | `/usr/share/licenses/wt-br-lineups/` (Debian: `/usr/share/doc/wt-br-lineups/copyright`; Fedora: `/usr/share/licenses/wt-br-lineups/`) |
| Optional system-wide name overrides | `/etc/wt-br-lineups/names_override.json` (not shipped, create it if needed) |

Your cache and settings stay per user (`~/.cache/wt_lineups`, `~/.config/wt_lineups`). The *Check for updates* button is hidden in packaged installs: update with your package manager.

Emojis (flags, tags) need an emoji font, e.g. `noto-fonts-emoji` / `fonts-noto-color-emoji`. The CLI needs nothing beyond Python 3.

### Per-user install (no root)

For distributions without a package, or if you cannot use sudo. First install the dependencies (system packages only — no pip):

```bash
# Fedora
sudo dnf install python3-gobject gtk4 libadwaita

# Debian / Ubuntu
sudo apt install python3-gi gir1.2-gtk-4.0 gir1.2-adw-1

# Arch / CachyOS
sudo pacman -S python-gobject gtk4 libadwaita
```

Then:

```bash
git clone https://github.com/pixtolero/wt-br-lineups.git
cd wt-br-lineups
./install.sh
```

The install is **per-user: no sudo, nothing outside your home directory**. It adds:

| What | Where |
|---|---|
| The Python scripts and default `names_override.json` | `~/.local/share/wt-br-lineups/` |
| Launcher (`wt-br-lineups`) | `~/.local/bin/` |
| Menu entry ("WT BR Lineups") | `~/.local/share/applications/io.github.pixtolero.WtBrLineups.desktop` |
| Icon (48 to 512 px) | `~/.local/share/icons/hicolor/<size>/apps/` |
| Vehicle-type icons (mode menu) | `~/.local/share/icons/hicolor/scalable/actions/wt-*-symbolic.svg` |

(`$XDG_DATA_HOME` and `$XDG_BIN_HOME` are honored if set.) The script warns if GTK4 / libadwaita are missing, but installs anyway.

To **update**, `git pull` and run `./install.sh` again.

### Run without installing

Keep both scripts in the same folder (`br_lineups_gui.py` imports `br_lineups.py`) and run `python3 br_lineups_gui.py`.

### Building packages from source

```bash
make install PREFIX=/usr DESTDIR=/tmp/root     # the common base of every package (FHS layout, see "What the packages install")
sudo make install                              # system-wide install straight from a clone; `sudo make uninstall` removes it
packaging/build-deb.sh dist                    # .deb   (needs dpkg-dev, debhelper)
rpmbuild -ba packaging/rpm/wt-br-lineups.spec  # .rpm   (needs the release tarball in ~/rpmbuild/SOURCES)
cd packaging/arch && makepkg -si               # Arch   (PKGBUILD downloads the tagged release tarball)
nix build                                      # Nix    (flake)
```

`make check` validates the desktop file and the AppStream metadata (`desktop-file-utils` and `appstream` needed). `make install` accepts `PREFIX`, `DESTDIR`, `PYTHON` and `LICENSEDIR` (empty = do not install the licence file).

## Uninstall

| Installed with | Remove with |
|---|---|
| `.deb` | `sudo apt remove wt-br-lineups` |
| `.rpm` | `sudo dnf remove wt-br-lineups` |
| pacman package | `sudo pacman -R wt-br-lineups` |
| Nix | `nix profile remove wt-br-lineups` |
| `sudo make install` | `sudo make uninstall` (from the same clone) |
| `./install.sh` | `./install.sh --uninstall` (keeps cache and settings) or `./install.sh --purge` (removes them too) |

Packages never touch your cache (`~/.cache/wt_lineups`) and settings (`~/.config/wt_lineups`); delete those folders yourself if you want a clean slate.

For a per-user install whose clone you already deleted, remove the files by hand:

```bash
rm -rf ~/.local/share/wt-br-lineups ~/.local/bin/wt-br-lineups
rm -f ~/.local/share/applications/io.github.pixtolero.WtBrLineups.desktop
rm -f ~/.local/share/icons/hicolor/*/apps/io.github.pixtolero.WtBrLineups.png
rm -rf ~/.cache/wt_lineups ~/.config/wt_lineups      # optional: cache and settings
```

## Usage

### GUI

At startup, pick **Mixed ground RB** or **Mixed naval RB** (Infantry is shown as *Not yet*). Use the home button in the header to switch mode later; *Preferences → Interface* lets you skip this screen and reopen your last mode directly. Slots are saved separately for each mode.

Launch **WT BR Lineups** from your application menu, or run `wt-br-lineups`. From a source checkout: `python3 br_lineups_gui.py`.

### CLI

Run from the repository folder (or from `~/.local/share/wt-br-lineups/` once installed):

```bash
python3 br_lineups.py --update                                   # force re-download
python3 br_lineups.py --inspect                                  # diagnostics: countries/types/junk
python3 br_lineups.py --inspect panther                          # dump data for matching vehicles
python3 br_lineups.py --inspect-junk                             # everything the filters removed, grouped by reason
python3 br_lineups.py --country germany --pdf lineups.pdf
python3 br_lineups.py --mode naval --country usa --pdf naval.pdf   # naval RB lineups
python3 br_lineups.py --country all --br-gap 0.4 --pdf out.pdf   # strict one-BR-step windows (default)
python3 br_lineups.py --country usa --br-gap 1.0                 # classic ±1.0 RB matchmaking window
python3 br_lineups.py --country all --include-premium --cas --heli --pdf full.pdf --json --out lineups.json
```

| Option | Effect |
|---|---|
| `--mode ground\|naval` | Game mode (default `ground`). `infantry` is reserved and only prints a notice: not in the game yet |
| `--country all\|usa\|germany\|...` | Nation(s) to process (accepts aliases like `uk`, `ussr`) |
| `--br-gap` | Max BR distance below the top vehicle (`0.4` = one BR step, default) |
| `--slots` | Slot order, case-insensitive. Ground: `MBT, TD, Light, Heavy, SPAA, Fighter, CAS, Heli`. Naval: `Boat, Barge, Frigate, Destroyer, Cruiser, Battleship` |
| `--min-vehicles` | Skip lineups smaller than this (default 3) |
| `--include-premium` | Include premium / pack / marketplace / event vehicles |
| `--cas` / `--heli` | Allow aircraft / helicopters (independently). `--heli` is ground mode only. Aircraft only enter a lineup through a `Fighter` / `CAS` slot in `--slots`; the GUI shows them in a column next to each lineup instead |
| `--br` / `--range 5.0-7.0` | Restrict to one top BR or a top-BR range |
| `--pdf FILE` | Write the styled PDF report |
| `--json` / `--out FILE` | Machine-readable output (stdout if `--out` omitted) |
| `--update` / `--inspect [FILTER]` | Force re-download / diagnostics |
| `--inspect-junk [FILTER]` | List every vehicle removed by a blacklist pattern or SPAA-system fusion, with the reason; `*` marks entries that look like real vehicles (possible false positives). Run it after each game update |
| `--strict-slots` | By default a slot with no vehicle of its class takes the best unused vehicle of the mode (a message on stderr tells how many lineups needed it). With `--strict-slots` it stays empty: `—` in the PDF / markdown, `missing_slots` in the JSON |
| `--names FILE` | Display-name overrides, see below |

### Display-name overrides

Names are derived from the API identifiers by a few heuristics (unknown words of 3 letters or fewer are uppercased: `BMP`, `ZSU`...). Exceptions go in a JSON file instead of new regexes. It is looked up in this order: `--names FILE`, `$WT_LINEUPS_NAMES`, `~/.config/wt_lineups/names_override.json`, `/etc/wt-br-lineups/names_override.json` (system-wide), then `names_override.json` next to the script (a starter file is shipped and installed):

```json
{
  "ids":    {"usa_m3_lee": "M3 Lee"},
  "tokens": {"ram": "Ram", "leo": "Leo"}
}
```

`ids` replaces the whole display name of one vehicle (API identifier, lowercase); `tokens` fixes one word wherever it appears and also prevents the "letters + number" merge (`Ram 1`, not `RAM-1`). Keys starting with `_` are ignored. A malformed file is an error, never silently skipped.

### Naval mode

Ships are recognised from the API's vehicle type (boat, barge, frigate, destroyer, cruiser, battleship, including sub-types such as `torpedo_boat` or `heavy_boat`) and use `realistic_br`, the naval RB BR. Submarines are not classified (and so are left out). If a ship class is missing or a nation shows no naval lineup, run:

```bash
python3 br_lineups.py --inspect          # see "unmapped type combos" at the end
```

The mapping is one small table (`NAVAL_SUBSTR`).

**Aircraft in naval mode.** The GUI shows the aircraft (fighters, attackers, bombers) whose BR falls in the same window in a column next to each naval lineup (preference *Aircraft*, on by default for naval, saved separately from the ground *CAS* setting). Helicopters are not offered in naval mode. The API has no dedicated naval-aircraft BR, so these aircraft use their **air RB BR** (`realistic_br`); the field is a single constant, `NAVAL_AIR_BR_KEY` in `br_lineups.py`, if you want to try another one.

### Sub-tree flags

Vehicle origin flags (e.g. Greek vehicles in the Israeli tree) are inferred from the identifier. To audit what the API really provides:

```bash
wt-br-lineups --prefixes          # or: python3 br_lineups_gui.py --prefixes
```

To override a flag, edit `~/.config/wt_lineups/flags.json` — by exact identifier or by prefix:

```json
{ "il_some_greek_tank": "GR", "gr_": "GR" }
```

## Configuration

| Env var | Default | Meaning |
|---|---|---|
| `WT_LINEUPS_CACHE` | `~/.cache/wt_lineups` | Cache directory (vehicle list + images) |
| `WT_LINEUPS_CACHE_TTL_H` | `24` | Vehicle list TTL in hours (`0` = never expire) |

GUI preferences live in `~/.config/wt_lineups/gui.json` (language, BR gap, slots, premium/CAS/heli toggles).

## Data source & rate limits

- [WarThunder-Vehicles-API](https://github.com/Sgambe33/WarThunder-Vehicles-API) — BRs mined from the game files after every update.
- Limits: 120 req/min burst, 10k req/72 h. The script paginates with a delay and caches everything, so normal use stays far below the limits.

## Releases & versioning

The project follows [Semantic Versioning](https://semver.org/); the version lives in `__version__` in `br_lineups.py` and changes are listed in [CHANGELOG.md](CHANGELOG.md). Check yours with `python3 br_lineups.py --version`, and look for a newer release with `python3 br_lineups.py --check-update` (or the *Check for updates* button in the GUI preferences). The check only runs when you ask for it and contacts `api.github.com`.

Each release on the [Releases page](https://github.com/pixtolero/wt-br-lineups/releases) provides a `.tar.gz`, a `.zip` and a `SHA256SUMS` file, plus the `.deb`, `.rpm` and Arch packages with `SHA256SUMS-packages` (see [Installation](#installation)). To install from one:

```bash
tar xzf wt-br-lineups-X.Y.Z.tar.gz && cd wt-br-lineups-X.Y.Z && ./install.sh
```

### Releasing (maintainers)

1. Add entries under `## [Unreleased]` in `CHANGELOG.md` while developing.
2. On a clean `main`: `python3 scripts/release.py prepare X.Y.Z` (use `--dry-run` to preview). It bumps `__version__`, dates the changelog section, commits `Release vX.Y.Z` and creates the annotated tag.
3. Publish: `git push origin main vX.Y.Z`. The **Release** workflow checks version/changelog/tag consistency, runs the tests, builds the archives and creates the GitHub release with the changelog section as notes.

The **CI** workflow runs syntax checks, unit tests (`python3 -m unittest discover -s tests`) and the changelog check on every push and pull request.

After the release is published, the **Packages** workflow (`.github/workflows/packages.yml`, called by *Release*) builds the `.deb`, `.rpm` and Arch packages in their native environments (Debian/Ubuntu runner, Fedora and Arch containers), runs lintian, installs each package and starts the CLI, builds the Nix flake, and attaches the packages to the release. It also runs on pull requests that touch the packaging. Version and date for all formats come from `__version__` and the dated `CHANGELOG.md` heading, so `release.py prepare` needs no extra step. The maintainer address in `packaging/debian/control`, `packaging/rpm/wt-br-lineups.spec` and `packaging/arch/PKGBUILD` is a placeholder (`noreply@github.com`): replace it before publishing to the AUR or a distribution.

## License

MIT — see [LICENSE](LICENSE).

