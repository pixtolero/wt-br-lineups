{ lib
, stdenv
, python3
, glib
, gtk4
, libadwaita
, adwaita-icon-theme
, gobject-introspection
, wrapGAppsHook4
, desktop-file-utils
, appstream
}:

let
  # Single source of truth: __version__ in br_lineups.py
  sourceLines = lib.splitString "\n" (builtins.readFile ../../br_lineups.py);
  versionLine = lib.findFirst (l: lib.hasPrefix "__version__ = " l) null sourceLines;
  version = lib.removeSuffix "\"" (lib.removePrefix "__version__ = \"" versionLine);
  pythonEnv = python3.withPackages (ps: [ ps.pygobject3 ]);
in
stdenv.mkDerivation {
  pname = "wt-br-lineups";
  inherit version;

  src = lib.cleanSource ../..;

  nativeBuildInputs = [ wrapGAppsHook4 gobject-introspection desktop-file-utils appstream ];
  buildInputs = [ glib gtk4 libadwaita adwaita-icon-theme ];

  dontBuild = true;
  makeFlags = [ "PREFIX=${placeholder "out"}" "PYTHON=${pythonEnv.interpreter}" ];

  doCheck = true;
  checkTarget = "check";

  meta = {
    description = "War Thunder lineups from live Battle Ratings (GTK4 application and CLI)";
    homepage = "https://github.com/pixtolero/wt-br-lineups";
    license = lib.licenses.mit;
    mainProgram = "wt-br-lineups";
    platforms = lib.platforms.linux;
  };
}
