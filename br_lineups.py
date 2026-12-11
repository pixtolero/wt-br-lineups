#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
br_lineups.py — War Thunder Ground RB lineups + styled PDF report.

Data source (v4.2.1):
    WarThunder-Vehicles-API — https://wtvehiclesapi.duckdns.org/
    (open source: https://github.com/Sgambe33/WarThunder-Vehicles-API — data mined from
    the game files after every update; the official wiki only lists BR on individual pages).

    GET /api/vehicles?limit=200&page=N[&country=...&type=...&isPremium=true]
    Per vehicle: identifier, country, vehicle_type, vehicle_sub_types, era,
      arcade_br, realistic_br, realistic_ground_br, simulator_br, simulator_ground_br,
      event, is_premium, is_pack, on_marketplace, squadron_vehicle

    Ground vehicles use realistic_ground_br (= ground RB BR).
    Aircraft/helicopters in a CAS slot ALSO use realistic_ground_br — the BR they have
    in Ground RB battles, exactly what a lineup needs.

    Rate limits: 120 req/min burst, 10k req/72h. Pages are fetched with a delay and cached
    in ~/.cache/wt_lineups (override with $WT_LINEUPS_CACHE).

Presentation (v4.2.1, stdlib-only PDF):
    * Cover page: title banner, generation date, summary stats, nation index WITH page
      references (cover is built last so page numbers are always correct).
    * One page section per nation: colored header band with nation name + lineup count.
    * Two-column layout: each Top BR gets a purple BR badge and a mini-table
      (Name | Class | BR) with alternating row shading; top vehicle in bold.
      Lineup blocks are atomic: never split across a page or column boundary.

v4.4: --mode ground|naval (default ground). Naval lineups use the ship classes Boat, Barge, Frigate,
    Destroyer, Cruiser and Battleship with the naval RB BR (realistic_br). "--mode infantry" is
    reserved: the mode is not in the game yet, so it only prints a notice.

v4.3 fixes (code review):
    * --slots was passed through str.capitalize(): "MBT,TD,SPAA" became "Mbt,Td,Spaa", which never
      matched a vehicle class, so only "Light"/"Heavy" slots worked and every other slot silently fell
      back to "best BR of any class". Slots are now matched case-insensitively.
    * --heli was parsed but never used, and --cas also let helicopters in. Now --cas = fighters +
      attackers/bombers, --heli = helicopters, independently.
    * Israel added (the PixtoMonitor menu offered it, argparse rejected it).
    * Class detection no longer splits on "_" (keys like "light_tank" could never match).
    * The vehicle cache expires (default 24 h, $WT_LINEUPS_CACHE_TTL_H) and is written atomically;
      if the API is down the stale cache is used instead of failing.
    * PDF cover shows the REAL --br-gap; continuation pages repeat the nation name.
    * Malformed --range is now an error instead of being silently ignored.

v4.2.1 fix (user screenshot: "Begleitpanzer 57" rendered inside the nation band):
    The full-width nation band lowered the cursor of column 1, but when flow jumped to
    column 2 the cursor was reset to the very top of the page, ignoring the band. The
    first block of the right column was therefore painted OVER the band. Fixed by
    tracking col_top (usable top below the band) and resuming column 2 from there.

v4.2 fixes (found by inspecting the user's generated full_lineups.pdf):
    * Orphan blocks eliminated: block height (badge + rows + gap) is reserved BEFORE
      drawing, so a lineup can no longer sit with its heading on one page and its
      vehicles on the next.
    * CONTENTS now shows the page span of each nation section.
    * Name casing: digit-led designations uppercased ("Leopard 2a7v" -> "Leopard
      2A7V", "Strv 122b Plss" -> "Strv 122B PLSS", "Ztz 99a" -> "ZTZ-99A");
      known acronyms uppercased ("Vbci" -> "VBCI", "Msc" -> "MSC", "Ags" -> "AGS").
    * Marketplace 3D skins ("kit_3rank") blacklisted — they duplicated real vehicles
      at identical BRs.

v4.1 fixes:
    * BR column no longer overflows its column (right-alignment was computed 28pt past
      the column edge, colliding with the next column's names).
    * Country prefix stripping harmonized (us_, ger_ now stripped like the others).

v3 fixes retained:
    * Display names: "fr_leclerc_s1" -> "Leclerc S1".
    * SPAA systems fused: "xxx_fcs" + "xxx_launcher" (+ radar/command post) appear once.
    * Junk filtered: *_tutorial, *_event, *_promo, yt_cup, killstreaks, April Fools tanks;
      event vehicles behave like premiums (excluded unless --include-premium).

Usage:
    python br_lineups.py --update                              # force re-download
    python br_lineups.py --inspect                             # countries/types seen + junk report
    python br_lineups.py --inspect panther                     # show data for one vehicle
    python br_lineups.py --country germany --pdf lineups.pdf
    python br_lineups.py --country all --br-gap 0.4            # strict one-BR-step windows (default)
    python br_lineups.py --country usa --br-gap 1.0            # classic ±1.0 RB matchmaking window
    python br_lineups.py --country all --pdf out.pdf --json --out lineups.json
    python br_lineups.py --country all --include-premium --cas --heli --pdf full.pdf
    python br_lineups.py --inspect-junk                        # everything the filters removed, by reason
    python br_lineups.py --inspect-junk sdi_                   # ... narrowed to a substring
    python br_lineups.py --country all --strict-slots --pdf strict.pdf   # leave a slot empty ("—") if its class is missing
    python br_lineups.py --names my_names.json --pdf out.pdf

Lineup rule: for every top BR B of a nation, vehicles with B - br-gap <= BR <= B form a
candidate pool; --slots composes a preset from that pool (MBT, MBT, TD, Light, SPAA by default).
A slot with no vehicle of its class in the window is filled with the best unused vehicle of the mode
(a message on stderr says how many lineups needed it); --strict-slots leaves it EMPTY instead,
shown as "—" in the PDF / markdown and listed in "missing_slots" in the JSON.
Adjacent top BRs share vehicles by design (overlapping 0.4 windows).

Name overrides (names_override.json):
    Looked up in this order: --names FILE, $WT_LINEUPS_NAMES, ~/.config/wt_lineups/names_override.json,
    /etc/wt-br-lineups/names_override.json (system-wide, for administrators), then names_override.json
    next to this script (the default file shipped with the app). Format:
        {
          "ids":    {"usa_m3_lee": "M3 Lee"},       # whole vehicle: API identifier -> display name
          "tokens": {"ram": "Ram", "leo": "Leo"}    # one word, wherever it appears
        }
    Keys starting with "_" are ignored (use "_comment"). A token override also stops the
    "letters + number" merge ("Ram 1" instead of "RAM-1"). Unknown tokens of <= 3 letters are
    still uppercased by default (BMP, ZSU, SU, IS ...): real words go in "tokens".
"""

import argparse
import json
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.request
from collections import defaultdict
from datetime import datetime
from pathlib import Path

# Single source of truth for the project version (semantic versioning, see CHANGELOG.md).
# scripts/release.py bumps this line; the release workflow checks it against the git tag.
__version__ = "1.0.0"

API_BASE = "https://wtvehiclesapi.duckdns.org"
CACHE_DIR = Path(os.environ.get("WT_LINEUPS_CACHE", Path.home() / ".cache" / "wt_lineups"))
CACHE_FILE = CACHE_DIR / "vehicles_all.json"
PAGE_SIZE = 200          # API hard cap
PAGE_DELAY = 0.7         # stay well under the 120 req/min burst limit
CACHE_TTL_H = float(os.environ.get("WT_LINEUPS_CACHE_TTL_H", "24"))   # 0 = never expire

COUNTRIES = ["usa", "germany", "ussr", "britain", "japan", "china", "italy", "france", "sweden", "israel"]
COUNTRY_ALIASES = {
    "usa": "usa", "us": "usa", "america": "usa",
    "germany": "germany", "ger": "germany",
    "ussr": "ussr", "russia": "ussr",
    "britain": "britain", "greatbritain": "britain", "uk": "britain", "england": "britain",
    "japan": "japan", "jp": "japan",
    "china": "china", "cn": "china",
    "italy": "italy", "it": "italy",
    "france": "france", "fr": "france",
    "sweden": "sweden", "sw": "sweden",
    "israel": "israel", "il": "israel",
}

CLASS_TOKENS = {
    "lighttank": "Light", "light_tank": "Light",
    "mediumtank": "MBT", "medium_tank": "MBT", "mbt": "MBT", "mainbattletank": "MBT",
    "heavytank": "Heavy", "heavy_tank": "Heavy",
    "tankdestroyer": "TD", "tank_destroyer": "TD", "td": "TD", "assaultgun": "TD",
    "selfpropelledantiaircraftgun": "SPAA", "self_propelled_antiaircraft_gun": "SPAA",
    "spaa": "SPAA", "antiaircraft": "SPAA",
    "fighter": "Fighter", "jet_fighter": "Fighter", "interceptor": "Fighter",
    "attacker": "CAS", "attack_aircraft": "CAS", "strike_aircraft": "CAS",
    "bomber": "CAS", "naval_bomber": "CAS", "torpedo_bomber": "CAS", "dive_bomber": "CAS",
    "frontline_bomber": "CAS", "strategic_bomber": "CAS",
    "helicopter": "Heli", "attack_helicopter": "Heli", "utility_helicopter": "Heli",
    "gunship_helicopter": "Heli", "naval_helicopter": "Heli",
}
GROUND_CLASSES = {"Light", "MBT", "Heavy", "TD", "SPAA"}
AIR_CLASSES = {"Fighter", "CAS", "Heli"}
CAS_CLASSES = {"Fighter", "CAS"}      # enabled by --cas
HELI_CLASSES = {"Heli"}               # enabled by --heli
NAVAL_CLASSES = {"Boat", "Barge", "Frigate", "Destroyer", "Cruiser", "Battleship"}
# Canonical class names, keyed by UPPERCASE, so --slots is case-insensitive.
CLASS_CANON = {c.upper(): c for c in GROUND_CLASSES | AIR_CLASSES | NAVAL_CLASSES}

DEFAULT_SLOTS = ["MBT", "MBT", "TD", "Light", "SPAA"]
DEFAULT_NAVAL_SLOTS = ["Destroyer", "Destroyer", "Cruiser", "Boat", "Boat"]

# Ship types are matched by substring when no exact token matched (the API's exact spelling of
# naval types is checked with --inspect). "tank_destroyer" is never touched: it is an exact token.
NAVAL_SUBSTR = (
    ("battleship", "Battleship"), ("battlecruiser", "Battleship"), ("cruiser", "Cruiser"),
    ("destroyer", "Destroyer"), ("frigate", "Frigate"), ("barge", "Barge"),
    ("chaser", "Boat"), ("torpedo", "Boat"), ("boat", "Boat"),
)

# Game modes. "ground" and "naval" are implemented; "infantry" is not in the game yet.
MODES = {
    "ground": {"label": "Ground RB", "classes": GROUND_CLASSES, "slots": DEFAULT_SLOTS,
               "slot_classes": GROUND_CLASSES | AIR_CLASSES},
    "naval": {"label": "Naval RB", "classes": NAVAL_CLASSES, "slots": DEFAULT_NAVAL_SLOTS,
              "slot_classes": NAVAL_CLASSES | CAS_CLASSES},
}
# Aircraft shown with a naval lineup use this API field as their BR. The API has no dedicated
# "naval aircraft" BR, so the air RB BR is used; change this one constant to try another field.
NAVAL_AIR_BR_KEY = "realistic_br"
INFANTRY_MESSAGE = "Infantry mode is not available yet: it isn't in the game."

BLACKLIST_PATTERNS = [
    r"_tutorial$", r"killstreak", r"_promo$", r"_trb$", r"_event$", r"yt_cup",
    r"^sdi_", r"^destroyer_", r"^garford_putilov$",
    r"kit_3rank",                # marketplace 3D skins duplicating real vehicles
]
SYSTEM_SUFFIXES = ("_fcs", "_launcher", "_radar", "_command_post")

log = lambda msg: print(msg, file=sys.stderr)


# --------------------------------------------------------------------------- #
#  Update check                                                                #
# --------------------------------------------------------------------------- #
RELEASES_API = "https://api.github.com/repos/pixtolero/wt-br-lineups/releases/latest"
# Set by the launcher of distribution packages (deb, rpm, Arch, Nix): updates come from the package
# manager, so the GUI hides its "check for updates" button.
PACKAGED = os.environ.get("WT_LINEUPS_PACKAGED", "") not in ("", "0")


def version_key(v):
    """Sort key for 'X.Y.Z[-pre]' (a leading 'v' is accepted); a release sorts after its pre-releases."""
    m = re.match(r"^v?(\d+)\.(\d+)\.(\d+)(?:-([0-9A-Za-z.-]+))?$", str(v).strip())
    if not m:
        raise ValueError(f"invalid version: {v!r}")
    pre = m.group(4)
    return (int(m.group(1)), int(m.group(2)), int(m.group(3)), 1 if pre is None else 0, pre or "")


def check_for_update(current=None, fetch=None):
    """Ask GitHub for the latest release. Returns {"current", "latest", "url", "newer"}.
    Raises RuntimeError if the check cannot be completed (offline, rate limit, bad answer).
    `fetch` (url -> dict) is injectable for tests."""
    current = current or __version__
    def _fetch(url):
        req = urllib.request.Request(url, headers={
            "User-Agent": f"br_lineups/{__version__}", "Accept": "application/vnd.github+json"})
        with urllib.request.urlopen(req, timeout=10) as r:
            return json.loads(r.read().decode("utf-8"))
    try:
        data = (fetch or _fetch)(RELEASES_API)
        tag = str(data["tag_name"])
        latest = tag.lstrip("v")
        newer = version_key(latest) > version_key(current)
        url = data.get("html_url") or "https://github.com/pixtolero/wt-br-lineups/releases"
    except urllib.error.HTTPError as e:
        raise RuntimeError("no published release found" if e.code == 404 else str(e)) from e
    except Exception as e:
        raise RuntimeError(str(e)) from e
    return {"current": current, "latest": latest, "url": url, "newer": newer}


# --------------------------------------------------------------------------- #
#  Data loading                                                                #
# --------------------------------------------------------------------------- #
def api_get(path, retries=3):
    url = API_BASE + path
    req = urllib.request.Request(url, headers={"User-Agent": f"br_lineups/{__version__} (+lineup generator)"})
    for attempt in range(1, retries + 1):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:
            log(f"[warn] {url} -> {e} (attempt {attempt}/{retries})")
            if attempt < retries:
                time.sleep(2 * attempt)
    raise RuntimeError(f"failed to fetch {url}")


def _read_cache():
    """Cached vehicle list, or None if missing/corrupt."""
    try:
        data = json.loads(CACHE_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, list) and data else None
    except (OSError, ValueError):
        return None


def _cache_age_hours():
    try:
        return (time.time() - CACHE_FILE.stat().st_mtime) / 3600
    except OSError:
        return None


def load_vehicles(force=False):
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cached = _read_cache() if CACHE_FILE.exists() else None
    age = _cache_age_hours()
    fresh = cached is not None and (CACHE_TTL_H <= 0 or (age is not None and age < CACHE_TTL_H))
    if fresh and not force:
        log(f"[cache] {CACHE_FILE} ({CACHE_FILE.stat().st_size/1e6:.1f} MB, {age:.1f} h old) — --update to refresh")
        return cached
    if cached is not None and not force:
        log(f"[cache] stale ({age:.0f} h > {CACHE_TTL_H:g} h) — refreshing from the API")

    log("[dl] fetching full vehicle list from the API…")
    all_vehicles = []
    page = 0
    try:
        while True:
            batch = api_get(f"/api/vehicles?limit={PAGE_SIZE}&page={page}")
            if not isinstance(batch, list) or not batch:
                break
            all_vehicles.extend(batch)
            log(f"[dl] page {page}: {len(batch)} vehicles (total {len(all_vehicles)})")
            if len(batch) < PAGE_SIZE:
                break
            page += 1
            time.sleep(PAGE_DELAY)
    except RuntimeError as exc:
        log(f"[warn] download failed: {exc}")
        all_vehicles = []
    if not all_vehicles:
        if cached is not None:
            log("[warn] API unavailable — falling back to the STALE cache (BR may be outdated)")
            return cached
        raise RuntimeError("API returned no vehicles — service down or blocked?")
    tmp = CACHE_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(all_vehicles), encoding="utf-8")
    tmp.replace(CACHE_FILE)      # atomic: an interrupted write can't corrupt the cache
    log(f"[ok] cached {len(all_vehicles)} vehicles -> {CACHE_FILE}")
    return all_vehicles


# --------------------------------------------------------------------------- #
#  Display names                                                               #
# --------------------------------------------------------------------------- #
ROMAN = {"ii", "iii", "iv", "vi", "vii", "viii", "ix", "xi", "xii", "xiii"}
NO_MERGE = {"type"}
PREFIX_RE = re.compile(r"^(usa|us|germ|ger|ussr|uk|jp|cn|fr|it|sw|il|is)_")
LETTER_LED = re.compile(r"[a-z]{1,3}\d[a-z0-9]*")
DIGIT_LED = re.compile(r"\d+[a-z]+")
ACRONYMS = {"vbci", "msc", "ags", "embt", "afv", "ifv", "isv", "mcv", "gbt", "sarc",
            "lep", "bn", "tes", "ttd", "hstv", "adats", "ebrc", "mgs", "ffl", "aml",
            "itv", "mttd", "cvr", "tl"}

# Loaded from names_override.json (see load_name_overrides). Keys are lowercase.
NAME_IDS = {}       # API identifier -> full display name
NAME_TOKENS = {}    # single word    -> display form


class NamesFileError(RuntimeError):
    """names_override.json (or --names FILE) is missing or malformed."""


def _names_candidates(explicit):
    if explicit:
        return [Path(explicit)]
    cands = []
    env = os.environ.get("WT_LINEUPS_NAMES")
    if env:
        cands.append(Path(env))
    cands.append(Path.home() / ".config" / "wt_lineups" / "names_override.json")
    cands.append(Path("/etc/wt-br-lineups/names_override.json"))
    cands.append(Path(__file__).resolve().with_name("names_override.json"))
    return cands


def load_name_overrides(explicit=None):
    """Fill NAME_IDS / NAME_TOKENS from the first names_override.json found; returns its path or None.

    A file that exists but is malformed raises NamesFileError: silently ignoring it would hide
    exactly the corrections the user wrote."""
    NAME_IDS.clear()
    NAME_TOKENS.clear()
    for path in _names_candidates(explicit):
        if not path.is_file():
            if explicit:
                raise NamesFileError(f"--names: file not found: {path}")
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise NamesFileError(f"name overrides {path}: cannot read ({exc})")
        if not isinstance(data, dict):
            raise NamesFileError(f"name overrides {path}: top level must be an object with 'ids' and/or 'tokens'")
        for key, target in (("ids", NAME_IDS), ("tokens", NAME_TOKENS)):
            section = data.get(key, {})
            if not isinstance(section, dict):
                raise NamesFileError(f"name overrides {path}: '{key}' must be an object")
            for k, val in section.items():
                if str(k).startswith("_") or not isinstance(val, str) or not val.strip():
                    continue
                target[str(k).strip().lower()] = val.strip()
        log(f"[names] {path} ({len(NAME_IDS)} ids, {len(NAME_TOKENS)} tokens)")
        return path
    return None


def prettify(unit_id):
    override = NAME_IDS.get(unit_id.lower())
    if override:
        return override
    core = PREFIX_RE.sub("", unit_id)
    tokens = [t for t in core.split("_") if t]
    out, protected = [], []        # protected[i]: token came from NAME_TOKENS, never merged

    def push(text, prot=False):
        out.append(text)
        protected.append(prot)

    for t in tokens:
        fixed = NAME_TOKENS.get(t.lower())
        if fixed is not None:
            push(fixed, True)
        elif t.isdigit():
            merged = False
            if out and not protected[-1]:
                prev = out[-1]
                if re.fullmatch(r"[A-Za-z]{1,4}", prev) and prev.lower() not in NO_MERGE:
                    out[-1] = prev.upper() + "-" + t
                    merged = True
            if not merged:
                push(t)
        elif LETTER_LED.fullmatch(t):
            m = re.match(r"([a-z]{1,3})(\d.*)", t)
            push(m.group(1).upper() + "-" + m.group(2).upper())
        elif DIGIT_LED.fullmatch(t):
            push(t.upper())                            # 2a7v -> 2A7V, 122b -> 122B
        elif t.lower() in ACRONYMS or t.lower() in ROMAN or len(t) <= 3:
            push(t.upper())                            # vbci -> VBCI, bmp -> BMP; real words: names_override.json
        else:
            push(t[0].upper() + t[1:])
    return " ".join(out)


# --------------------------------------------------------------------------- #
#  Normalization + cleaning                                                    #
# --------------------------------------------------------------------------- #
def blacklist_reason(unit_id):
    """'pattern <regex>' for the first blacklist pattern that matches, else None."""
    for pat in BLACKLIST_PATTERNS:
        if re.search(pat, unit_id, re.IGNORECASE):
            return f"pattern {pat}"
    return None


def is_blacklisted(unit_id):
    return blacklist_reason(unit_id) is not None


def naval_class(tokens):
    """Ship class from raw type tokens by substring, or None. Ground types never match."""
    for tok in tokens:
        t = str(tok).lower()
        if not t or "tank" in t:
            continue
        for key, cls in NAVAL_SUBSTR:
            if key in t:
                return cls
    return None


def normalize(raw):
    country_raw = str(raw.get("country") or "").strip().lower().replace(" ", "")
    country = COUNTRY_ALIASES.get(country_raw, country_raw or None)

    types = []
    vt = raw.get("vehicle_type")
    if isinstance(vt, str):
        types.append(vt)
    elif isinstance(vt, list):
        types.extend(str(x) for x in vt)
    sub = raw.get("vehicle_sub_types")
    if isinstance(sub, list):
        types.extend(str(x) for x in sub)
    elif isinstance(sub, str):
        types.extend(re.split(r"[,;/ ]+", sub))

    vtype = " ".join(types).lower()
    cls = None
    for tok in re.split(r"[,;/ ]+", vtype):            # keep "_" so "light_tank" can match
        mapped = CLASS_TOKENS.get(tok) or CLASS_TOKENS.get(tok.replace("_", ""))
        if mapped:
            cls = mapped
            break
    if cls is None:
        for token in (vt if isinstance(vt, list) else [vt]):
            mapped = CLASS_TOKENS.get(str(token).lower())
            if mapped:
                cls = mapped
                break

    if cls is None:
        cls = naval_class(types)

    if cls in NAVAL_CLASSES:                     # ships: naval RB BR
        br = raw.get("realistic_br")
        if br is None:
            br = raw.get("realistic_ground_br")
    else:                                        # ground vehicles, CAS, helicopters: ground RB BR
        br = raw.get("realistic_ground_br")
        if br is None:
            br = raw.get("realistic_br")

    uid = raw.get("identifier") or ""
    premium = bool(raw.get("is_premium")) or bool(raw.get("is_pack")) \
        or bool(raw.get("on_marketplace")) or bool(raw.get("event"))

    reason = blacklist_reason(uid)

    return {
        "id": uid,                      # API identifier: never rewritten after this point
        "display_id": uid,              # what the name was built from (the stem for fused systems)
        "name": prettify(uid),
        "country": country,
        "class": cls,
        "br": float(br) if br is not None else None,
        # Air RB BR: the BR an aircraft carries next to a naval lineup (see NAVAL_AIR_BR_KEY)
        "br_air": float(raw[NAVAL_AIR_BR_KEY]) if raw.get(NAVAL_AIR_BR_KEY) is not None else None,
        "type_raw": types,
        "premium": premium,
        "blacklisted": reason is not None,
        "junk_reason": reason,          # why it was filtered (None = kept); see --inspect-junk
    }


def dedupe_systems(vehicles):
    """Fuse radar-battery parts (xxx_fcs + xxx_launcher + ...) into ONE entry.

    The representative keeps its original "id"; only "display_id" and "name" refer to
    the shared stem. The other parts are flagged as junk with a reason."""
    by_id = {v["id"]: v for v in vehicles}
    groups = defaultdict(list)
    for v in vehicles:
        for suf in SYSTEM_SUFFIXES:
            if v["id"].endswith(suf):
                groups[v["id"][:-len(suf)]].append(v)
    dropped = []
    for stem, members in groups.items():
        if not stem:
            continue
        if stem in by_id:
            for m in members:
                dropped.append(m["id"])
                m["blacklisted"] = True
                m["junk_reason"] = m.get("junk_reason") or f"system part of existing vehicle '{stem}'"
            continue
        members.sort(key=lambda v: 0 if v["id"].endswith("_fcs") else 1)
        rep = members[0]
        rep["display_id"] = stem
        rep["name"] = prettify(stem)
        dropped.extend(m["id"] for m in members[1:])
        for m in members[1:]:
            m["blacklisted"] = True
            m["junk_reason"] = m.get("junk_reason") or f"fused into '{stem}' (kept: {rep['id']})"
    if dropped:
        log(f"[clean] fused {len(dropped)} radar-battery duplicates: {', '.join(sorted(dropped)[:6])}…")
    return vehicles


def load_and_normalize(args):
    load_name_overrides(getattr(args, "names", None))     # before normalize(): prettify() reads the overrides
    raws = load_vehicles(force=args.update)
    vehicles = [normalize(r) for r in raws]
    vehicles = dedupe_systems(vehicles)
    return vehicles, raws


# --------------------------------------------------------------------------- #
#  Diagnostics                                                                 #
# --------------------------------------------------------------------------- #
def diag(vehicles, raws):
    junk = [v for v in vehicles if v["blacklisted"]]
    alive = [v for v in vehicles if not v["blacklisted"]]
    countries = defaultdict(int)
    types = defaultdict(int)
    unmapped = defaultdict(int)
    for v in alive:
        countries[v["country"]] += 1
        types[repr(v["type_raw"])] += 1
        if v["class"] is None:
            unmapped[repr(v["type_raw"])] += 1
    with_br = sum(1 for v in alive if v["br"] is not None)
    print(f"vehicles: {len(raws)}  |  kept: {len(alive)}  |  junk/duplicates removed: {len(junk)}")
    print(f"kept with BR: {with_br}  |  kept without BR: {len(alive)-with_br}")
    print("\njunk filtered (first 20) — full list with reasons: --inspect-junk")
    for v in junk[:20]:
        print(f"  {v['id']}")
    print("\ncountries seen:")
    for c, n in sorted(countries.items(), key=lambda x: -x[1]):
        print(f"  {c!r}: {n}")
    print("\nvehicle_type combos seen (top 40):")
    for t, n in sorted(types.items(), key=lambda x: -x[1])[:40]:
        print(f"  {t}: {n}")
    print("\nunmapped type combos (no class inferred):")
    for t, n in sorted(unmapped.items(), key=lambda x: -x[1])[:40]:
        print(f"  {t}: {n}")


def _looks_like_real_vehicle(v):
    return v["class"] is not None and v["br"] is not None and v["country"] in COUNTRIES


def junk_report(vehicles, filt=""):
    """Everything removed by a blacklist pattern or by system fusion, grouped by reason.

    '*' marks entries that look like regular vehicles (known nation, class and BR): if one of them
    is a real playable vehicle, the pattern that caught it is a false positive."""
    f = (filt or "").lower()
    all_junk = [v for v in vehicles if v["blacklisted"]]
    junk = [v for v in all_junk
            if not f or f in v["id"].lower() or f in (v.get("junk_reason") or "").lower()
            or f in (v["country"] or "")]
    head = f"vehicles: {len(vehicles)}  |  filtered out: {len(all_junk)}"
    if f:
        head += f"  |  shown for filter {filt!r}: {len(junk)}"
    print(head)

    print("\nblacklist patterns (independent hit count over ALL vehicles):")
    for pat in BLACKLIST_PATTERNS:
        n = sum(1 for v in vehicles if re.search(pat, v["id"], re.IGNORECASE))
        print(f"  {n:4d}  {pat}" + ("" if n else "    <- matches nothing (obsolete?)"))
    print(f"  system suffixes fused: {', '.join(SYSTEM_SUFFIXES)}")

    groups = defaultdict(list)
    for v in junk:
        groups[v.get("junk_reason")].append(v)
    suspects = 0
    for reason, items in sorted(groups.items(), key=lambda kv: (-len(kv[1]), str(kv[0]))):
        print(f"\n== {reason} — {len(items)} vehicle(s)")
        for v in sorted(items, key=lambda x: (str(x["country"]), x["br"] if x["br"] is not None else -1, x["id"])):
            sus = _looks_like_real_vehicle(v)
            suspects += sus
            br_txt = f"{v['br']:g}" if v["br"] is not None else "-"
            print(f" {'*' if sus else ' '} {v['id']:<42} {str(v['country']):<8} {str(v['class']):<9} {br_txt:>5}"
                  f"{'  [P]' if v['premium'] else ''}")
    if suspects:
        print(f"\n* = {suspects} entr{'y' if suspects == 1 else 'ies'} with a known nation, class and BR: "
              "if one is a real playable vehicle, its pattern is a false positive.")
    elif not junk:
        print("\n(nothing to show)")


# --------------------------------------------------------------------------- #
#  Lineup generation                                                           #
# --------------------------------------------------------------------------- #
def compose_lineup(window, slots, fallback=None):
    """One entry per requested slot: {"slot": <class>, "vehicle": <vehicle or None>, "substituted": bool}.

    A slot without a vehicle of its class stays empty (vehicle=None) unless <fallback> (a set of
    classes) is given: then the best unused vehicle of those classes takes it ("substituted")."""
    used = set()
    entries = []
    pool = sorted(window, key=lambda v: (-v["br"], v["id"]))
    for slot in slots:
        pick = next((v for v in pool if v["class"] == slot and v["id"] not in used), None)
        if pick is None and fallback:
            pick = next((v for v in pool if v["class"] in fallback and v["id"] not in used), None)
        if pick:
            used.add(pick["id"])
        entries.append({"slot": slot, "vehicle": pick,
                        "substituted": bool(pick and pick["class"] != slot)})
    return entries


def generate_lineups(vehicles, args):
    gap = args.br_gap
    out = []
    mode = getattr(args, "mode", "ground")
    main_classes = MODES[mode]["classes"]
    air_ok = set()
    if args.cas:                                 # fighters / attackers / bombers (ground and naval)
        air_ok |= CAS_CLASSES
    if args.heli and mode == "ground":           # helicopters only make sense in ground lineups
        air_ok |= HELI_CLASSES
    countries = COUNTRIES if args.country == "all" else [args.country]
    for ctry in countries:
        grounds = []
        for v in vehicles:
            if v["country"] != ctry or v["blacklisted"]:
                continue
            if not (v["class"] in main_classes or v["class"] in air_ok):
                continue
            if not (args.include_premium or not v["premium"]):
                continue
            if mode == "naval" and v["class"] in AIR_CLASSES:
                if v.get("br_air") is None:
                    continue
                v = {**v, "br": v["br_air"]}     # aircraft next to ships: air RB BR
            elif v["br"] is None:
                continue
            grounds.append(v)
        tops = sorted({round(v["br"], 2) for v in grounds if v["class"] in main_classes})
        for top in tops:
            if args.br is not None and abs(top - args.br) > 1e-9:
                continue
            if args.range and not (args.range[0] <= top <= args.range[1]):
                continue
            window = [v for v in grounds if top - gap - 1e-9 <= v["br"] <= top + 1e-9]
            if len(window) < args.min_vehicles:
                continue
            strict = getattr(args, "strict_slots", False)
            entries = compose_lineup(window, list(args.slots), None if strict else main_classes)
            filled = sorted((e for e in entries if e["vehicle"]), key=lambda e: -e["vehicle"]["br"])
            empty = [e for e in entries if not e["vehicle"]]
            if len(filled) >= max(2, args.min_vehicles - 2):
                out.append({"country": ctry, "top_br": top, "mode": mode,
                            "vehicles": [e["vehicle"] for e in filled],
                            # rows to draw: filled ones by BR; with --strict-slots also the empty slots
                            "entries": filled + empty if strict else filled,
                            "missing": [e["slot"] for e in empty],
                            "substituted": [e["slot"] for e in filled if e["substituted"]]})
    _log_slot_report(out, strict=getattr(args, "strict_slots", False))
    return out


def _log_slot_report(lineups, strict=False):
    """One stderr summary: which slots had no vehicle of their class and what happened to them."""
    def tally(key):
        per_slot, n = defaultdict(int), 0
        for l in lineups:
            if l[key]:
                n += 1
                for sl in l[key]:
                    per_slot[sl] += 1
        return n, ", ".join(f"{sl}: {c}" for sl, c in sorted(per_slot.items()))

    n_sub, d_sub = tally("substituted")
    n_miss, d_miss = tally("missing")
    if n_sub:
        log(f"[info] {n_sub}/{len(lineups)} lineups use a vehicle of another class to fill a slot ({d_sub}); "
            f"--strict-slots leaves such slots empty instead")
    if n_miss:
        if strict:
            log(f"[warn] {n_miss}/{len(lineups)} lineups have an unfilled slot ({d_miss}) — shown as '—'")
        else:
            log(f"[info] {n_miss}/{len(lineups)} lineups have fewer vehicles than slots ({d_miss}): "
                f"not enough vehicles in the BR window")


def render_markdown(lineups):
    label = MODES[lineups[0].get("mode", "ground")]["label"] if lineups else "Ground RB"
    lines = [f"# War Thunder — {label} lineups (BR via WarThunder-Vehicles-API)", ""]
    cur = None
    for l in lineups:
        if l["country"] != cur:
            cur = l["country"]
            lines.append(f"\n## {cur.upper()}")
        lines.append(f"\n### Top BR {l['top_br']}")
        for e in l["entries"]:
            v = e["vehicle"]
            if v is None:
                lines.append(f"- — (no {e['slot']} in this BR window)")
                continue
            prem = " [premium]" if v["premium"] else ""
            lines.append(f"- {v['name']} — {v['br']} {v['class']}{prem}")
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------- #
#  Styled PDF writer (stdlib only)                                             #
# --------------------------------------------------------------------------- #
BR_GREY = (0.42, 0.42, 0.46)
ACCENT = (0.427, 0.29, 1.0)     # purple
BAND = (0.16, 0.12, 0.38)       # deep indigo
SHADE = (0.94, 0.94, 0.96)
LINEGREY = (0.82, 0.82, 0.86)

NATION_LABELS = {
    "usa": "USA", "germany": "Germany", "ussr": "USSR / Russia", "britain": "Great Britain",
    "japan": "Japan", "china": "China", "italy": "Italy", "france": "France", "sweden": "Sweden",
    "israel": "Israel",
}
BADGE_H = 16
BADGE_GAP = 4
ROW_H = 12
BLOCK_GAP = 12


# Advance widths (1/1000 em) for codes 32..126 (WinAnsi), taken from the Adobe core-14 AFM files
# (Helvetica, Helvetica-Bold); 39 = quotesingle and 96 = grave as in WinAnsiEncoding.
_AFM_REG = (
    278, 278, 355, 556, 556, 889, 667, 191, 333, 333, 389, 584, 278, 333, 278, 278, 556, 556, 556,
    556, 556, 556, 556, 556, 556, 556, 278, 278, 584, 584, 584, 556, 1015, 667, 667, 722, 722, 667,
    611, 778, 722, 278, 500, 667, 556, 833, 722, 778, 667, 778, 722, 667, 611, 722, 667, 944, 667,
    667, 611, 278, 278, 278, 469, 556, 333, 556, 556, 500, 556, 556, 278, 556, 556, 222, 222, 500,
    222, 833, 556, 556, 556, 556, 333, 500, 278, 556, 500, 722, 500, 500, 500, 334, 260, 334, 584,
)
_AFM_BOLD = (
    278, 333, 474, 556, 556, 889, 722, 238, 333, 333, 389, 584, 278, 333, 278, 278, 556, 556, 556,
    556, 556, 556, 556, 556, 556, 556, 333, 333, 584, 584, 584, 611, 975, 722, 722, 722, 722, 667,
    611, 778, 722, 278, 556, 722, 611, 833, 722, 778, 667, 778, 722, 667, 611, 722, 667, 944, 667,
    667, 611, 333, 278, 333, 584, 556, 333, 556, 611, 556, 611, 556, 333, 611, 611, 278, 278, 556,
    278, 889, 611, 611, 611, 611, 389, 556, 333, 611, 556, 778, 556, 556, 500, 389, 280, 389, 584,
)

# Common WinAnsi characters outside ASCII: (regular, bold) advance widths.
_EXTRA_W = {
    "–": (556, 556), "—": (1000, 1000), "…": (1000, 1000),   # en dash, em dash, ellipsis
    "•": (350, 350), "·": (278, 278), "°": (400, 400),        # bullet, middle dot, degree
    "×": (584, 584), "±": (584, 584), "ß": (611, 611),        # multiply, plus-minus, sharp s
}
_DEFAULT_W = (556, 556)


def _char_w(ch, bold):
    o = ord(ch)
    table = _AFM_BOLD if bold else _AFM_REG
    if 32 <= o <= 126:
        return table[o - 32]
    if ch in _EXTRA_W:
        return _EXTRA_W[ch][1 if bold else 0]
    base = unicodedata.normalize("NFD", ch)[:1]            # accented letter -> same width as its base
    if base and base != ch and 32 <= ord(base) <= 126:
        return table[ord(base) - 32]
    return _DEFAULT_W[1 if bold else 0]


def text_w(text, size, bold=False):
    """Exact advance width in points of <text> in Helvetica(-Bold) at <size> pt (no kerning, as the PDF shows it)."""
    return sum(_char_w(c, bold) for c in str(text)) * size / 1000.0


def truncate_to(text, size, max_w, bold=False):
    words = str(text).split()
    while words and text_w(" ".join(words), size, bold) > max_w:
        words.pop()
    if words:
        return " ".join(words)
    # even the first word is too wide: cut characters and mark it
    s = str(text)
    while s and text_w(s + "…", size, bold) > max_w:
        s = s[:-1]
    return (s + "…") if s else str(text)[:1]


class PdfBuilder:
    W, H = 595, 842          # A4 in points
    MX = 46
    MT = 56
    MB = 52
    GUTTER = 16
    COL_W = (W - 2 * MX - GUTTER) / 2

    def __init__(self):
        self.pages = []
        self.cur = None
        self.col = 0
        self.top = self.H - self.MT
        self.col_top = self.H - self.MT   # usable top for a fresh column (below any band)
        self.nation = None                # label repeated on continuation pages

    # -- page / column flow ---------------------------------------------------
    def _new_page(self):
        self.cur = []
        self.pages.append(self.cur)
        self.col = 0
        self.top = self.H - self.MT
        self.col_top = self.H - self.MT

    def _rg(self, rgb):
        if self.cur is None:
            self._new_page()
        self.cur.append(f"{rgb[0]:.3f} {rgb[1]:.3f} {rgb[2]:.3f} rg")

    def _ensure(self, height):
        """Reserve <height> points before drawing a block, so it never splits."""
        if self.cur is None:
            self._new_page()
        if self.top < self.MB + height:
            if self.col == 0:
                self.col = 1
                # Resume BELOW the nation band, not at the page top (v4.2.1 fix):
                # previously the first block of column 2 was painted over the band.
                self.top = self.col_top
            else:
                self._new_page()
                self._continuation_header()

    def _continuation_header(self):
        """Slim band on overflow pages so the reader knows which nation this is."""
        if not self.nation:
            return
        h = 18
        y = self.top - h
        self.rect(self.MX, y, self.W - 2 * self.MX, h, BAND)
        self.text_at(self.MX + 10, y + 5, f"{self.nation} (continued)", 10, bold=True, rgb=(1, 1, 1))
        self.top = y - 8
        self.col_top = self.top

    # -- primitives -------------------------------------------------------------
    @staticmethod
    def _esc(text):
        text = str(text).replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        return text.encode("cp1252", errors="replace").decode("cp1252")

    def rect(self, x, y, w, h, rgb):
        self._rg(rgb)
        self.cur.append(f"{x:.1f} {y:.1f} {w:.1f} {h:.1f} re f")
        self.cur.append("0 0 0 rg")

    def hline(self, x, y, w, rgb):
        self._rg(rgb)
        self.cur.append(f"{x:.1f} {y:.1f} m {x + w:.1f} {y:.1f} l 0.6 w S")
        self.cur.append("0 0 0 rg")

    def text_at(self, x, y, text, size, bold=False, rgb=(0, 0, 0), align=None, width=None):
        if self.cur is None:
            self._new_page()
        if align == "right" and width is not None:
            x = x + width - text_w(text, size, bold)
        elif align == "center" and width is not None:
            x = x + (width - text_w(text, size, bold)) / 2
        font = "/F2" if bold else "/F1"
        self._rg(rgb)
        self.cur.append(
            f"BT {font} {size} Tf 1 0 0 1 {x:.1f} {y:.1f} Tm ({self._esc(text)}) Tj ET"
        )
        self.cur.append("0 0 0 rg")

    # -- higher-level blocks ------------------------------------------------------
    def full_band(self, text, sub, height=30):
        self._ensure(height + 8)
        y = self.top - height
        self.rect(self.MX, y, self.W - 2 * self.MX, height, BAND)
        self.text_at(self.MX + 12, y + height / 2 - 5, text, 14, bold=True, rgb=(1, 1, 1))
        if sub:
            self.text_at(self.W - self.MX - 12 - text_w(sub, 9), y + height / 2 - 3,
                         sub, 9, rgb=(0.85, 0.85, 0.95))
        self.top = y - 10
        self.col_top = self.top             # column 2 must also start below the band

    def br_badge(self, label, filled, total=None):
        """Purple badge 'TOP BR x.x — N vehicles'; fills the current column."""
        total = filled if total is None else total
        y = self.top - BADGE_H
        bw = self.COL_W
        bx = self.MX + self.col * (self.COL_W + self.GUTTER)
        self.rect(bx, y, bw, BADGE_H, ACCENT)
        self.text_at(bx + 8, y + 4.5, f"TOP BR {label}", 9.5, bold=True, rgb=(1, 1, 1))
        tail = f"{filled} vehicles" if filled == total else f"{filled}/{total} slots filled"
        self.text_at(bx + bw - 8 - text_w(tail, 8), y + 5, tail, 8, rgb=(0.92, 0.92, 1))
        self.top = y - BADGE_GAP

    def vehicle_row(self, y_base, idx, name, cls, br, premium, bold_top):
        x = self.MX + self.col * (self.COL_W + self.GUTTER)
        h = ROW_H
        if idx % 2 == 1:
            self.rect(x, y_base - h, self.COL_W, h, SHADE)
        if bold_top:
            self.hline(x, y_base + 1, self.COL_W, LINEGREY)
        cy = y_base - h / 2 - 2.8          # vertically centred in the row
        # Name: clipped so it can never reach the class column.
        name_txt = truncate_to(name + ("  [P]" if premium else ""), 8.5, self.COL_W - 84, bold=bold_top)
        self.text_at(x + 4, cy, name_txt, 8.5, bold=bold_top)
        # Class: fixed slot near the right edge.
        self.text_at(x + self.COL_W - 70, cy, cls, 8, rgb=BR_GREY)
        # BR: right-aligned with its right edge INSIDE the column (was overflowing 28pt).
        self.text_at(x + self.COL_W - 40, cy, f"{br:g}", 8.5, bold=bold_top, align="right", width=36)

    def empty_row(self, y_base, idx, slot):
        """A slot with no vehicle of that class in the BR window: '—' instead of a name."""
        x = self.MX + self.col * (self.COL_W + self.GUTTER)
        if idx % 2 == 1:
            self.rect(x, y_base - ROW_H, self.COL_W, ROW_H, SHADE)
        cy = y_base - ROW_H / 2 - 2.8
        self.text_at(x + 4, cy, "\u2014  empty slot", 8.5, rgb=BR_GREY)
        self.text_at(x + self.COL_W - 70, cy, slot, 8, rgb=BR_GREY)
        self.text_at(x + self.COL_W - 40, cy, "\u2014", 8.5, rgb=BR_GREY, align="right", width=36)

    # -- save ------------------------------------------------------------------------
    def save(self, path):
        total = len(self.pages)
        gen = datetime.now().strftime("%d %b %Y %H:%M")
        foot = f"Generated {gen} from WarThunder-Vehicles-API"
        for idx, ops in enumerate(self.pages, 1):
            ops.append("0.45 0.45 0.5 rg")
            ops.append(f"BT /F1 7.5 Tf 1 0 0 1 {self.MX} 30 Tm ({self._esc(foot)}) Tj ET")
            pg = f"Page {idx}/{total}"
            ops.append(
                f"BT /F1 7.5 Tf 1 0 0 1 {self.W - self.MX - text_w(pg, 7.5)} 30 Tm "
                f"({self._esc(pg)}) Tj ET"
            )
            ops.append("0 0 0 rg")

        objs = [
            b"<< /Type /Catalog /Pages 2 0 R >>",
            None,
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>",
        ]
        page_ids, content_ids = [], []
        next_id = 5
        for ops in self.pages:
            stream = "\n".join(ops).encode("cp1252", errors="replace")
            content_ids.append((next_id + 1, stream))
            page_ids.append(next_id)
            objs.append(
                (f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {self.W} {self.H}] "
                 f"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> "
                 f"/Contents {next_id + 1} 0 R >>").encode()
            )
            objs.append(None)
            next_id += 2
        objs[1] = f"<< /Type /Pages /Kids [{' '.join(f'{p} 0 R' for p in page_ids)}] /Count {len(page_ids)} >>".encode()
        for cid, stream in content_ids:
            objs[cid - 1] = (f"<< /Length {len(stream)} >>\nstream\n".encode() + stream + b"\nendstream")

        buf = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        offsets = [0]
        for num, body in enumerate(objs, 1):
            offsets.append(len(buf))
            buf += f"{num} 0 obj\n".encode() + body + b"\nendobj\n"
        xref_pos = len(buf)
        buf += f"xref\n0 {len(objs)+1}\n".encode() + b"0000000000 65535 f \n"
        for off in offsets[1:]:
            buf += f"{off:010d} 00000 n \n".encode()
        buf += (f"trailer\n<< /Size {len(objs)+1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n").encode()
        Path(path).write_bytes(bytes(buf))


def render_pdf(lineups, path, gap=0.4, mode=None):
    mode = mode or (lineups[0].get("mode") if lineups else None) or "ground"
    mode_label = MODES[mode]["label"]
    pdf = PdfBuilder()
    by_nation = defaultdict(list)
    for l in lineups:
        by_nation[l["country"]].append(l)
    total_vehs = sum(len(l["vehicles"]) for l in lineups)
    empty_slots = sum(1 for l in lineups for e in l["entries"] if e["vehicle"] is None)   # only --strict-slots draws them

    # ---- nation sections first (their page starts feed the cover) ----------------
    starts = {}
    for ctry in COUNTRIES:
        lists = sorted(by_nation.get(ctry, []), key=lambda l: -l["top_br"])
        if not lists:
            continue
        pdf.nation = None
        pdf._new_page()                      # each nation starts on a fresh page
        starts[ctry] = len(pdf.pages)        # page number of the nation's first page
        pdf.full_band(NATION_LABELS.get(ctry, ctry).upper(), f"{len(lists)} lineups")
        pdf.nation = NATION_LABELS.get(ctry, ctry)
        for l in lists:
            # Reserve the FULL block (badge + rows + trailing gap) before drawing:
            # a lineup block can never be split across a page or column boundary.
            n_rows = len(l["entries"])
            block_h = BADGE_H + BADGE_GAP + ROW_H * n_rows + BLOCK_GAP
            pdf._ensure(block_h)
            pdf.br_badge(f"{l['top_br']:g}", len(l["vehicles"]), n_rows)
            y_base = pdf.top
            for i, e in enumerate(l["entries"]):
                v = e["vehicle"]
                if v is None:
                    pdf.empty_row(y_base, i, e["slot"])
                else:
                    pdf.vehicle_row(y_base, i, v["name"], v["class"], v["br"], v["premium"], bold_top=(i == 0))
                y_base -= ROW_H
            pdf.top = y_base - BLOCK_GAP

    if not lineups:
        pdf._new_page()
        pdf.text_at(pdf.MX, pdf.H - pdf.MT, "No lineups found — run with --inspect to diagnose mapping.", 11)

    pre_cover_total = len(pdf.pages)

    # ---- cover page built last, then moved to the front ---------------------------
    pdf.nation = None
    cover_start = len(pdf.pages)
    pdf._new_page()
    pdf.rect(pdf.MX, pdf.H - pdf.MT - 64, pdf.W - 2 * pdf.MX, 64, BAND)
    pdf.text_at(pdf.MX + 16, pdf.H - pdf.MT - 40, f"War Thunder — {mode_label} Lineups", 22, bold=True, rgb=(1, 1, 1))
    pdf.text_at(pdf.MX + 16, pdf.H - pdf.MT - 54,
                (("One BR-step windows" if gap <= 0.4 else f"{gap:g} BR windows") +
                 " — vehicles sorted by Battle Rating"), 10, rgb=(0.85, 0.85, 0.95))
    y = pdf.H - pdf.MT - 92
    stats = [
        ("Generated", datetime.now().strftime("%d %B %Y at %H:%M")),
        ("Data source", "WarThunder-Vehicles-API (datamine of current game version)"),
        ("Lineup rule", f"vehicles within {gap:g} BR below each Top BR"),
    ]
    if empty_slots:
        stats.append(("Empty slots", f"{empty_slots} shown as \u2014 (no vehicle of that class in the BR window)"))
    for label, value in stats:
        pdf.text_at(pdf.MX, y, label, 9, bold=True, rgb=BR_GREY)
        pdf.text_at(pdf.MX + 90, y, value, 9)
        y -= 14
    y -= 6
    pdf.text_at(pdf.MX, y, f"{len(lineups)} lineups   |   {total_vehs} vehicle slots   |   "
                           f"{len(by_nation)} nations", 10, bold=True)
    y -= 22
    pdf.text_at(pdf.MX, y, "CONTENTS", 9, bold=True, rgb=ACCENT)
    y -= 16
    present = [c for c in COUNTRIES if c in starts]
    for i, ctry in enumerate(present):
        tops = sorted((l["top_br"] for l in by_nation[ctry]), reverse=True)
        span = f"{tops[-1]:g} - {tops[0]:g}" if tops else "-"
        n_veh = sum(len(l["vehicles"]) for l in by_nation[ctry])
        s = starts[ctry] + 1                                        # +1: cover shifts all pages
        e = (starts[present[i + 1]] if i + 1 < len(present) else pre_cover_total + 1)
        page_ref = f"p. {s}" if e <= s else f"p. {s}-{e}"
        pdf.text_at(pdf.MX, y, NATION_LABELS.get(ctry, ctry), 10, bold=True)
        pdf.text_at(pdf.MX + 150, y, f"{len(tops)} lineups, {n_veh} vehicles, BR {span}", 9, rgb=BR_GREY)
        pdf.text_at(pdf.MX, y, page_ref, 9, rgb=ACCENT, align="right", width=pdf.W - 2 * pdf.MX)
        pdf.hline(pdf.MX, y - 3, pdf.W - 2 * pdf.MX, LINEGREY)
        y -= 14
        if y < pdf.MB:
            pdf._new_page()
            y = pdf.top
    cover_pages = pdf.pages[cover_start:]          # cover (+ overflow pages, if any)
    del pdf.pages[cover_start:]
    pdf.pages[0:0] = cover_pages

    pdf.save(path)
    log(f"[ok] PDF written -> {path} ({total_vehs} vehicle slots, {len(lineups)} lineups)")


# --------------------------------------------------------------------------- #
#  CLI                                                                         #
# --------------------------------------------------------------------------- #
def main():
    ap = argparse.ArgumentParser(description="WT Ground / Naval RB lineups (one-BR-step windows) + styled PDF, data from WarThunder-Vehicles-API.")
    ap.add_argument("--version", action="version", version=f"wt-br-lineups {__version__}")
    ap.add_argument("--check-update", action="store_true",
                    help="check GitHub for a newer release and exit (the only network call besides the API data)")
    ap.add_argument("--mode", default="ground", choices=["ground", "naval", "infantry"],
                    help="ground (default) or naval; infantry is reserved (not in the game yet)")
    ap.add_argument("--country", default="all", choices=COUNTRIES + ["all"])
    ap.add_argument("--br", type=float, default=None, help="only lineups with this exact top BR")
    ap.add_argument("--range", default=None, help="top-BR range, e.g. 5.0-7.0")
    ap.add_argument("--br-gap", type=float, default=0.4,
                    help="max BR distance below the top vehicle (0.4 = one BR step, default; 1.0 = RB matchmaking)")
    ap.add_argument("--slots", default=None,
                    help="comma-separated classes; default depends on --mode "
                         "(ground: MBT,MBT,TD,Light,SPAA — naval: Destroyer,Destroyer,Cruiser,Boat,Boat)")
    ap.add_argument("--min-vehicles", type=int, default=3)
    ap.add_argument("--include-premium", action="store_true",
                    help="also include premium/pack/marketplace/event vehicles")
    ap.add_argument("--cas", action="store_true",
                    help="allow aircraft (fighters/attackers/bombers) in lineups: ground RB BR in ground mode, "
                         "air RB BR in naval mode (add Fighter/CAS to --slots)")
    ap.add_argument("--heli", action="store_true", help="allow helicopters in lineups (ground RB BR used)")
    ap.add_argument("--strict-slots", action="store_true",
                    help="leave a slot empty ('—' in the PDF / markdown, 'missing_slots' in the JSON) when no vehicle "
                         "of its class is in the BR window (default: fill it with the best unused vehicle of the mode)")
    ap.add_argument("--names", metavar="FILE", default=None,
                    help="display-name overrides (JSON with 'ids' and/or 'tokens'); default: "
                         "$WT_LINEUPS_NAMES, ~/.config/wt_lineups/names_override.json, "
                         "/etc/wt-br-lineups/names_override.json, then next to the script")
    ap.add_argument("--update", action="store_true", help="force re-download of the vehicle list")
    ap.add_argument("--inspect", nargs="?", const="", metavar="FILTER",
                    help="no arg: diagnostics (countries/types/junk). With arg: dump matching vehicles")
    ap.add_argument("--inspect-junk", nargs="?", const="", metavar="FILTER",
                    help="list every vehicle removed by a blacklist pattern or system fusion, grouped by reason "
                         "(optional substring filter on id / reason / country)")
    ap.add_argument("--pdf", metavar="FILE", help="write the PDF report to FILE")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--out", default=None, help="write stdout output (md/json) to FILE")
    args = ap.parse_args()
    if args.check_update:
        try:
            res = check_for_update()
        except RuntimeError as e:
            print(f"Update check failed: {e}", file=sys.stderr)
            sys.exit(1)
        if res["newer"]:
            print(f"New version available: {res['latest']} (installed: {res['current']})\n{res['url']}")
        else:
            print(f"Up to date ({res['current']}).")
        sys.exit(0)

    if args.range:
        m = re.match(r"^([\d.]+)-([\d.]+)$", args.range)
        if not m:
            ap.error(f"--range must look like 5.0-7.0 (got {args.range!r})")
        args.range = (float(m.group(1)), float(m.group(2)))
    if args.mode == "infantry":
        log(INFANTRY_MESSAGE)
        sys.exit(1)
    valid = MODES[args.mode]["slot_classes"]
    slots = []
    for s in (args.slots.split(",") if args.slots else MODES[args.mode]["slots"]):
        s = s.strip()
        if not s:
            continue
        canon = CLASS_CANON.get(s.upper())
        if canon is None or canon not in valid:
            ap.error(f"unknown slot {s!r} for --mode {args.mode} — valid: {', '.join(sorted(valid))}")
        slots.append(canon)
    args.slots = slots

    try:
        vehicles, raws = load_and_normalize(args)
    except NamesFileError as exc:
        log(f"[error] {exc}")
        sys.exit(2)

    if args.inspect_junk is not None:
        junk_report(vehicles, args.inspect_junk)
        return

    if args.inspect is not None:
        if args.inspect == "":
            diag(vehicles, raws)
            return
        matches = [v for v in vehicles
                   if args.inspect.lower() in v["id"].lower()
                   or args.inspect.lower() in v["display_id"].lower()
                   or any(args.inspect.lower() in t.lower() for t in v["type_raw"])]
        print(json.dumps(matches[:20], indent=2, default=str))
        return

    lineups = generate_lineups(vehicles, args)
    if not lineups:
        log("[!] no lineups generated — run 'br_lineups.py --inspect' and check country/type mapping")

    if args.pdf:
        render_pdf(lineups, args.pdf, gap=args.br_gap, mode=args.mode)

    text = json.dumps(
        [{"country": l["country"], "mode": l.get("mode", args.mode), "top_br": l["top_br"],
          "vehicles": [{"id": v["id"], "display_id": v.get("display_id", v["id"]), "name": v["name"],
                        "br": v["br"], "class": v["class"], "premium": v["premium"]} for v in l["vehicles"]],
          "missing_slots": l["missing"]}
         for l in lineups],
        indent=2) if args.json else render_markdown(lineups)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
        log(f"[ok] written -> {args.out}")
    else:
        print(text)


if __name__ == "__main__":
    main()

