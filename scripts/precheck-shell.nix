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
  # CI runs precheck.py under Python 3.11 (actions/setup-python), and its
  # pinned numpy 1.26.4 has no Python 3.13 wheel. Prebuilt (manylinux) wheels
  # need libstdc++/zlib, which NixOS does not put on the default search path.
  buildInputs = [ klayoutPkgs.klayout pkgs.magic-vlsi pkgs.python311 ];
  LD_LIBRARY_PATH = pkgs.lib.makeLibraryPath [ pkgs.stdenv.cc.cc.lib pkgs.zlib ];
}
