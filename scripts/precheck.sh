#!/usr/bin/env bash
# Run the Tiny Tapeout precheck locally, mirroring
# TinyTapeout/tt-gds-action/precheck (ttihp27a):
#   magic + klayout from pinned nixpkgs, PDK ihp-sg13cmos5l@e73adb40,
#   precheck.py from tt-support-tools against tt_submission/*.gds.
#
# Runs inside the long-lived `ttprecheck` Docker container (nixos/nix), which
# must mount this repo, $PDK_ROOT and the two nixpkgs checkouts at /nixpkgs.
# Prerequisite: ./tt/tt_tool.py --create-tt-submission --pdk ihp-sg13cmos5l
set -euo pipefail

REPO=$(cd "$(dirname "$0")/.." && pwd)
CONTAINER=${CONTAINER:-ttprecheck}
NIX_ARGS="--arg nixpkgsBase /nixpkgs/cee01fe2c16da2d972b56c595d96b53fdd8ecc3f \
          --arg nixpkgsKlayout /nixpkgs/ffa10e26ae11d676b2db836259889f1f571cb14f"

ls "$REPO"/tt_submission/*.gds* >/dev/null

# precheck.py reads the PDK name from $PDK (default sky130A), as CI sets it.
docker exec -w "$REPO" -e PDK=ihp-sg13cmos5l -e PDK_ROOT="${PDK_ROOT:-/home/user/pdk}" "$CONTAINER" sh -c "
  nix-shell scripts/precheck-shell.nix $NIX_ARGS --run '
    set -e
    cd tt/precheck
    [ -x /root/precheck-venv/bin/python3.11 ] || python3.11 -m venv /root/precheck-venv
    . /root/precheck-venv/bin/activate
    pip install -q -r requirements.txt
    python precheck.py --gds $REPO/tt_submission/*.gds* --tech ihp-sg13cmos5l
  '
"
echo "Precheck reports: $REPO/tt/precheck/reports/"
