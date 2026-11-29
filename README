# wt-br-lineups

Generate **Ground RB lineups** for War Thunder from live datamined Battle Ratings — with a CLI, a styled PDF report, and a GTK4 / libadwaita GUI.

Data comes from the [WarThunder-Vehicles-API](https://github.com/Sgambe33/WarThunder-Vehicles-API), which mines the game files after every update, so BRs always match the current game version.

> ⚠️ Not affiliated with, or endorsed by, Gaijin Entertainment.

<!-- Screenshots: drop a GUI capture and one PDF page here before publishing
![GUI screenshot](screenshots/gui.png)
![PDF sample](screenshots/pdf.png)
-->

## Features

- **One-BR-step lineups**: for every top BR of a nation, builds a lineup from vehicles within `0.4` BR below the top vehicle (configurable, e.g. `--br-gap 1.0` for the classic RB matchmaking window).
- **Slot composition**: fills slots in priority order (default `MBT, MBT, TD, Light, SPAA`), fully customizable.
- **CAS & helicopters**: optionally include aircraft and helicopters, using their *Ground RB* BR (exactly what matters for a lineup).
- **Styled PDF report**: cover page with nation index and page references, one section per nation, purple BR badges, two-column layout, atomic lineup blocks (never split across pages). Pure Python stdlib — no reportlab, no pip.
- **GTK4 GUI** (libadwaita): nation sidebar with flags, BR-band filters, name search, vehicle thumbnails fetched in the background, origin-country flags (sub-trees like Greek vehicles in the Israeli tree), Premium/Event/Pack tags, CAS/helicopter companion column per lineup.
- **Smart cleaning**: SPAA systems (FCS + launcher + radar + command post) fused into one entry, tutorial/killstreak/event-junk filtered, marketplace 3D skins deduplicated.
- **i18n**: French / English interface, preferences saved.
- **Offline-friendly**: vehicle list cached locally with TTL; falls back to the stale cache if the API is down.

## Installation

### GUI (GTK4 / libadwaita, system packages only — no pip)

```bash
# Fedora
sudo dnf install python3-gobject gtk4 libadwaita

# Debian / Ubuntu
sudo apt install python3-gi gir1.2-gtk-4.0 gir1.2-adw-1

# Arch / CachyOS
sudo pacman -S python-gobject gtk4 libadwaita
```

Emojis (flags, tags) need an emoji font, e.g. `noto-fonts-emoji`.

### CLI

Nothing to install: `br_lineups.py` is pure Python 3 stdlib.

## Usage

Copy both scripts into the same folder (`br_lineups_gui.py` imports `br_lineups.py`).

### GUI

```bash
python3 br_lineups_gui.py
```

### CLI

```bash
python3 br_lineups.py --update                                   # force re-download
python3 br_lineups.py --inspect                                  # diagnostics: countries/types/junk
python3 br_lineups.py --inspect panther                          # dump data for matching vehicles
python3 br_lineups.py --country germany --pdf lineups.pdf
python3 br_lineups.py --country all --br-gap 0.4 --pdf out.pdf   # strict one-BR-step windows (default)
python3 br_lineups.py --country usa --br-gap 1.0                 # classic ±1.0 RB matchmaking window
python3 br_lineups.py --country all --include-premium --cas --heli --pdf full.pdf --json --out lineups.json
```

| Option | Effect |
|---|---|
| `--country all\|usa\|germany\|...` | Nation(s) to process (accepts aliases like `uk`, `ussr`) |
| `--br-gap` | Max BR distance below the top vehicle (`0.4` = one BR step, default) |
| `--slots` | Slot order, case-insensitive: `MBT, TD, Light, Heavy, SPAA, Fighter, CAS, Heli` |
| `--min-vehicles` | Skip lineups smaller than this (default 3) |
| `--include-premium` | Include premium / pack / marketplace / event vehicles |
| `--cas` / `--heli` | Allow CAS aircraft / helicopters (independently) |
| `--br` / `--range 5.0-7.0` | Restrict to one top BR or a top-BR range |
| `--pdf FILE` | Write the styled PDF report |
| `--json` / `--out FILE` | Machine-readable output (stdout if `--out` omitted) |
| `--update` / `--inspect [FILTER]` | Force re-download / diagnostics |

### Sub-tree flags

Vehicle origin flags (e.g. Greek vehicles in the Israeli tree) are inferred from the identifier. To audit what the API really provides:

```bash
python3 br_lineups_gui.py --prefixes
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

## License

MIT — see [LICENSE](LICENSE).

