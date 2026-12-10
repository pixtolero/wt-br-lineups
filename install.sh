#!/usr/bin/env bash
# Per-user install of wt-br-lineups: no sudo, nothing outside your home directory.
#
#   ./install.sh              install (or update)
#   ./install.sh --uninstall  remove the app (keeps your cache and settings)
#   ./install.sh --purge      uninstall AND delete cache + settings
#
# Installs to:
#   ~/.local/share/wt-br-lineups/                 the two Python scripts
#   ~/.local/bin/wt-br-lineups                    launcher
#   ~/.local/share/applications/<app-id>.desktop  menu entry
#   ~/.local/share/icons/hicolor/<size>/apps/     icon (PNG, 48 to 512 px)
#   ~/.local/share/icons/hicolor/scalable/actions/ vehicle-type icons for the mode menu (SVG)
set -euo pipefail

APP_ID="io.github.pixtolero.WtBrLineups"
NAME="wt-br-lineups"

DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"
CACHE_HOME="${XDG_CACHE_HOME:-$HOME/.cache}"
CONFIG_HOME="${XDG_CONFIG_HOME:-$HOME/.config}"
APP_DIR="$DATA_HOME/$NAME"
BIN_DIR="${XDG_BIN_HOME:-$HOME/.local/bin}"
LAUNCHER="$BIN_DIR/$NAME"
DESKTOP_DIR="$DATA_HOME/applications"
DESKTOP_FILE="$DESKTOP_DIR/$APP_ID.desktop"
ICON_THEME="$DATA_HOME/icons/hicolor"
ICON_SIZES="48 64 128 256 512"
TYPE_ICONS="tank plane heli ship soldier"          # wt-<name>-symbolic.svg (mode menu)

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

refresh_caches() {
    command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database "$DESKTOP_DIR" 2>/dev/null || true
    command -v gtk-update-icon-cache >/dev/null 2>&1 && gtk-update-icon-cache -q -t "$ICON_THEME" 2>/dev/null || true
}

uninstall() {
    rm -rf "$APP_DIR"
    rm -f "$LAUNCHER" "$DESKTOP_FILE"
    for s in $ICON_SIZES; do rm -f "$ICON_THEME/${s}x${s}/apps/$APP_ID.png"; done
    rm -f "$ICON_THEME/scalable/apps/$APP_ID.svg"        # icon from earlier versions
    for n in $TYPE_ICONS; do rm -f "$ICON_THEME/scalable/actions/wt-$n-symbolic.svg"; done
    refresh_caches
    echo "Uninstalled $NAME."
}

case "${1:-}" in
    --uninstall)
        uninstall
        echo "Cache ($CACHE_HOME/wt_lineups) and settings ($CONFIG_HOME/wt_lineups) were kept; use --purge to remove them."
        exit 0
        ;;
    --purge)
        uninstall
        rm -rf "$CACHE_HOME/wt_lineups" "$CONFIG_HOME/wt_lineups"
        echo "Cache and settings removed."
        exit 0
        ;;
    -h|--help)
        sed -n '2,13p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
        exit 0
        ;;
    "") ;;
    *)
        echo "Unknown option: $1 (try --help)" >&2
        exit 2
        ;;
esac

for f in br_lineups.py br_lineups_gui.py names_override.json \
         "packaging/$APP_ID.desktop" "packaging/icons/512x512/$APP_ID.png" \
         "packaging/icon-theme/hicolor/scalable/actions/wt-tank-symbolic.svg"; do
    [ -f "$SRC/$f" ] || { echo "Missing $f next to install.sh" >&2; exit 1; }
done

if ! python3 - <<'PY' 2>/dev/null
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
PY
then
    cat >&2 <<'MSG'
Warning: GTK4 / libadwaita for Python were not found. The app will not start until you install them:
  Fedora        sudo dnf install python3-gobject gtk4 libadwaita
  Debian/Ubuntu sudo apt install python3-gi gir1.2-gtk-4.0 gir1.2-adw-1
  Arch/CachyOS  sudo pacman -S python-gobject gtk4 libadwaita
Continuing the installation anyway.
MSG
fi

mkdir -p "$APP_DIR" "$BIN_DIR" "$DESKTOP_DIR"
install -m 644 "$SRC/br_lineups.py" "$SRC/br_lineups_gui.py" "$SRC/names_override.json" "$APP_DIR/"
for s in $ICON_SIZES; do
    mkdir -p "$ICON_THEME/${s}x${s}/apps"
    install -m 644 "$SRC/packaging/icons/${s}x${s}/$APP_ID.png" "$ICON_THEME/${s}x${s}/apps/$APP_ID.png"
done
rm -f "$ICON_THEME/scalable/apps/$APP_ID.svg"            # icon from earlier versions
mkdir -p "$ICON_THEME/scalable/actions"
for n in $TYPE_ICONS; do
    install -m 644 "$SRC/packaging/icon-theme/hicolor/scalable/actions/wt-$n-symbolic.svg" \
        "$ICON_THEME/scalable/actions/wt-$n-symbolic.svg"
done

cat > "$LAUNCHER" <<EOF
#!/usr/bin/env bash
exec python3 "$APP_DIR/br_lineups_gui.py" "\$@"
EOF
chmod 755 "$LAUNCHER"

# Absolute Exec path: ~/.local/bin is not always on the PATH of a desktop session.
sed "s|^Exec=.*|Exec=$LAUNCHER|" "$SRC/packaging/$APP_ID.desktop" > "$DESKTOP_FILE"
chmod 644 "$DESKTOP_FILE"

refresh_caches

VERSION="$(sed -n 's/^__version__ = "\(.*\)"/\1/p' "$SRC/br_lineups.py" | head -n 1)"
echo "Installed $NAME ${VERSION:-} -> $APP_DIR"
echo "Launch it from your application menu (\"WT BR Lineups\") or with: $NAME"
case ":$PATH:" in
    *":$BIN_DIR:"*) ;;
    *) echo "Note: $BIN_DIR is not on your PATH; the menu entry works anyway." ;;
esac
