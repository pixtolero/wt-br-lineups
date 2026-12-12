# Without flakes:  nix-build packaging/nix   or   pkgs.callPackage ./packaging/nix/package.nix { }
{ pkgs ? import <nixpkgs> { } }:
pkgs.callPackage ./package.nix { }
