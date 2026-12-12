#!/usr/bin/env bash
# Build the .deb from the working tree (tracked + untracked files, minus ignored ones).
#   packaging/build-deb.sh [OUTDIR]        needs: dpkg-dev debhelper make   (OUTDIR defaults to ./dist)
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT="$(mkdir -p "${1:-$ROOT/dist}" && cd "${1:-$ROOT/dist}" && pwd)"
VERSION="$(make -s -C "$ROOT" version)"
DEBVERSION="${VERSION//-/~}"                       # 1.1.0-rc1 -> 1.1.0~rc1 (sorts before 1.1.0)
WORK="$(mktemp -d)"; trap 'rm -rf "$WORK"' EXIT
SRC="$WORK/wt-br-lineups-$DEBVERSION"
mkdir -p "$SRC"
(cd "$ROOT" && git ls-files -z --cached --others --exclude-standard | xargs -0 cp --parents -t "$SRC")
cp -r "$ROOT/packaging/debian" "$SRC/debian"
{
  echo "wt-br-lineups ($DEBVERSION) unstable; urgency=medium"
  echo
  echo "  * Upstream release $VERSION, see CHANGELOG.md."
  echo
  echo " -- $(sed -n 's/^Maintainer: //p' "$ROOT/packaging/debian/control")  $(LC_ALL=C date -u -R -d "@${SOURCE_DATE_EPOCH:-$(date +%s)}")"
} > "$SRC/debian/changelog"
(cd "$SRC" && dpkg-buildpackage -us -uc -b)
cp "$WORK"/wt-br-lineups_"$DEBVERSION"_all.deb "$OUT/"
echo "Built $OUT/wt-br-lineups_${DEBVERSION}_all.deb"
