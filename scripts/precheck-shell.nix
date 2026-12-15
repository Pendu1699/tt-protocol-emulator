# Same toolchain as tt-support-tools/precheck/default.nix, but importing
# nixpkgs from local git checkouts of the SAME pinned commits instead of
# fetchTarball (GitHub archive URLs are blocked in our cloud sandbox).
#   nixpkgsBase    -> NixOS/nixpkgs@cee01fe2c16da2d972b56c595d96b53fdd8ecc3f (magic)
#   nixpkgsKlayout -> NixOS/nixpkgs@ffa10e26ae11d676b2db836259889f1f571cb14f (klayout)
{ nixpkgsBase, nixpkgsKlayout }:
let
  pkgs = import nixpkgsBase { };
  klayoutPkgs = import nixpkgsKlayout { };
in
pkgs.mkShell {
  buildInputs = [ klayoutPkgs.klayout pkgs.magic-vlsi pkgs.python3 ];
}
