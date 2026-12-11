# CI passes: --define "pkgver 1.1.0~rc1" --define "upstream 1.1.0-rc1"
%{!?pkgver:%global pkgver 1.0.0}
%{!?upstream:%global upstream %{pkgver}}

Name:           wt-br-lineups
Version:        %{pkgver}
Release:        1%{?dist}
Summary:        War Thunder lineups from live Battle Ratings
License:        MIT
URL:            https://github.com/pixtolero/wt-br-lineups
Source0:        %{name}-%{upstream}.tar.gz
BuildArch:      noarch

BuildRequires:  make
BuildRequires:  desktop-file-utils
BuildRequires:  libappstream-glib
Requires:       python3
Requires:       python3-gobject
Requires:       gtk4
Requires:       libadwaita
Requires:       hicolor-icon-theme

%description
WT BR Lineups builds lineups for several War Thunder game modes from Battle
Ratings that are datamined after every game update. A GTK4 / libadwaita
application (wt-br-lineups) and a command-line tool (wt-br-lineups-cli, PDF /
Markdown / JSON export) are included.

Unofficial tool, not affiliated with Gaijin Entertainment.

%prep
%autosetup -n %{name}-%{upstream}

%build
# nothing to build

%install
%make_install PREFIX=%{_prefix} LICENSEDIR=

%check
desktop-file-validate %{buildroot}%{_datadir}/applications/io.github.pixtolero.WtBrLineups.desktop
appstream-util validate-relax --nonet %{buildroot}%{_metainfodir}/io.github.pixtolero.WtBrLineups.metainfo.xml

%files
%license LICENSE
%doc README.md
%{_bindir}/wt-br-lineups
%{_bindir}/wt-br-lineups-cli
%{_datadir}/wt-br-lineups/
%{_datadir}/applications/io.github.pixtolero.WtBrLineups.desktop
%{_metainfodir}/io.github.pixtolero.WtBrLineups.metainfo.xml
%{_datadir}/icons/hicolor/*/apps/io.github.pixtolero.WtBrLineups.png
%{_datadir}/icons/hicolor/scalable/actions/wt-*-symbolic.svg

%changelog
* Fri Dec 11 2026 Pixtolero <noreply@github.com> - %{version}-1
- Upstream release %{upstream}, see CHANGELOG.md
