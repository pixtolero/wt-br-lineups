# wt-br-lineups: system-wide install following the FHS / XDG layout.
#
#   make install                              # to /usr (needs root)
#   make install PREFIX=/usr/local
#   make install DESTDIR=/tmp/pkgroot         # staging directory, used by all distribution packages
#   make uninstall
#   make check                                # validate the desktop file and the AppStream metadata
#
# Variables a package may override: PREFIX BINDIR DATADIR APPDIR ICONDIR LICENSEDIR PYTHON.
#   PYTHON      interpreter written into the launchers (Nix passes an absolute path)
#   LICENSEDIR  empty = do not install LICENSE (rpm and deb install it their own way)
#
# Installed files (PREFIX=/usr):
#   /usr/bin/wt-br-lineups                      GUI launcher
#   /usr/bin/wt-br-lineups-cli                  command-line tool
#   /usr/share/wt-br-lineups/                   br_lineups.py, br_lineups_gui.py, names_override.json
#   /usr/share/applications/<app-id>.desktop
#   /usr/share/icons/hicolor/...                application icon (PNG) and mode-menu icons (SVG)
#   /usr/share/metainfo/<app-id>.metainfo.xml   generated from packaging/<app-id>.metainfo.xml.in
#   /usr/share/licenses/wt-br-lineups/LICENSE

NAME       := wt-br-lineups
APP_ID     := io.github.pixtolero.WtBrLineups

PREFIX     ?= /usr
DESTDIR    ?=
BINDIR     ?= $(PREFIX)/bin
DATADIR    ?= $(PREFIX)/share
APPDIR     ?= $(DATADIR)/$(NAME)
ICONDIR    ?= $(DATADIR)/icons/hicolor
LICENSEDIR ?= $(DATADIR)/licenses/$(NAME)
PYTHON     ?= python3
INSTALL    ?= install

ICON_SIZES := 48 64 128 256 512
TYPE_ICONS := tank plane heli ship soldier

# Single source of truth: the version in br_lineups.py and its dated heading in CHANGELOG.md.
VERSION := $(shell sed -n 's/^__version__ = "\(.*\)"/\1/p' br_lineups.py | head -n 1)
DATE    := $(shell sed -n 's/^## \[$(VERSION)\] - \(.*\)/\1/p' CHANGELOG.md | head -n 1)

.PHONY: all install uninstall check version

all:
	@echo "Nothing to build. Use: make install [PREFIX=/usr] [DESTDIR=...]"

version:
	@echo $(VERSION)

install:
	@test -n "$(VERSION)" || { echo "cannot read __version__ from br_lineups.py" >&2; exit 1; }
	@test -n "$(DATE)" || { echo "CHANGELOG.md has no '## [$(VERSION)] - YYYY-MM-DD' heading" >&2; exit 1; }
	$(INSTALL) -d "$(DESTDIR)$(APPDIR)" "$(DESTDIR)$(BINDIR)" "$(DESTDIR)$(DATADIR)/applications" "$(DESTDIR)$(DATADIR)/metainfo" "$(DESTDIR)$(ICONDIR)/scalable/actions"
	$(INSTALL) -m 644 br_lineups.py br_lineups_gui.py names_override.json "$(DESTDIR)$(APPDIR)/"
	printf '%s\n' '#!/bin/sh' 'WT_LINEUPS_PACKAGED=1; export WT_LINEUPS_PACKAGED' 'exec "$(PYTHON)" "$(APPDIR)/br_lineups_gui.py" "$$@"' > "$(DESTDIR)$(BINDIR)/$(NAME)"
	printf '%s\n' '#!/bin/sh' 'WT_LINEUPS_PACKAGED=1; export WT_LINEUPS_PACKAGED' 'exec "$(PYTHON)" "$(APPDIR)/br_lineups.py" "$$@"' > "$(DESTDIR)$(BINDIR)/$(NAME)-cli"
	chmod 755 "$(DESTDIR)$(BINDIR)/$(NAME)" "$(DESTDIR)$(BINDIR)/$(NAME)-cli"
	$(INSTALL) -m 644 packaging/$(APP_ID).desktop "$(DESTDIR)$(DATADIR)/applications/$(APP_ID).desktop"
	sed -e 's/@VERSION@/$(VERSION)/g' -e 's/@DATE@/$(DATE)/g' packaging/$(APP_ID).metainfo.xml.in > "$(DESTDIR)$(DATADIR)/metainfo/$(APP_ID).metainfo.xml"
	chmod 644 "$(DESTDIR)$(DATADIR)/metainfo/$(APP_ID).metainfo.xml"
	for s in $(ICON_SIZES); do \
	  $(INSTALL) -d "$(DESTDIR)$(ICONDIR)/$${s}x$${s}/apps" && \
	  $(INSTALL) -m 644 "packaging/icons/$${s}x$${s}/$(APP_ID).png" "$(DESTDIR)$(ICONDIR)/$${s}x$${s}/apps/$(APP_ID).png" || exit 1; \
	done
	for n in $(TYPE_ICONS); do \
	  $(INSTALL) -m 644 "packaging/icon-theme/hicolor/scalable/actions/wt-$$n-symbolic.svg" "$(DESTDIR)$(ICONDIR)/scalable/actions/wt-$$n-symbolic.svg" || exit 1; \
	done
ifneq ($(LICENSEDIR),)
	$(INSTALL) -d "$(DESTDIR)$(LICENSEDIR)"
	$(INSTALL) -m 644 LICENSE "$(DESTDIR)$(LICENSEDIR)/LICENSE"
endif

uninstall:
	rm -rf "$(DESTDIR)$(APPDIR)"
	rm -f "$(DESTDIR)$(BINDIR)/$(NAME)" "$(DESTDIR)$(BINDIR)/$(NAME)-cli"
	rm -f "$(DESTDIR)$(DATADIR)/applications/$(APP_ID).desktop" "$(DESTDIR)$(DATADIR)/metainfo/$(APP_ID).metainfo.xml"
	for s in $(ICON_SIZES); do rm -f "$(DESTDIR)$(ICONDIR)/$${s}x$${s}/apps/$(APP_ID).png"; done
	for n in $(TYPE_ICONS); do rm -f "$(DESTDIR)$(ICONDIR)/scalable/actions/wt-$$n-symbolic.svg"; done
ifneq ($(LICENSEDIR),)
	rm -rf "$(DESTDIR)$(LICENSEDIR)"
endif

check:
	desktop-file-validate packaging/$(APP_ID).desktop
	tmp=$$(mktemp -d) && $(MAKE) install DESTDIR="$$tmp" PREFIX=/usr >/dev/null && \
	  appstreamcli validate --no-net "$$tmp/usr/share/metainfo/$(APP_ID).metainfo.xml"; \
	  rc=$$?; rm -rf "$$tmp"; exit $$rc
