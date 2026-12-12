{
  description = "War Thunder lineups from live Battle Ratings";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";

  outputs = { self, nixpkgs }:
    let
      systems = [ "x86_64-linux" "aarch64-linux" ];
      forAllSystems = f: nixpkgs.lib.genAttrs systems (system: f nixpkgs.legacyPackages.${system} system);
    in
    {
      packages = forAllSystems (pkgs: _: rec {
        wt-br-lineups = pkgs.callPackage ./packaging/nix/package.nix { };
        default = wt-br-lineups;
      });

      apps = forAllSystems (_: system: {
        default = { type = "app"; program = "${self.packages.${system}.default}/bin/wt-br-lineups"; };
        cli = { type = "app"; program = "${self.packages.${system}.default}/bin/wt-br-lineups-cli"; };
      });

      checks = forAllSystems (_: system: { build = self.packages.${system}.default; });

      # NixOS / home-manager:  nixpkgs.overlays = [ wt-br-lineups.overlays.default ];
      overlays.default = final: _prev: {
        wt-br-lineups = final.callPackage ./packaging/nix/package.nix { };
      };
    };
}
