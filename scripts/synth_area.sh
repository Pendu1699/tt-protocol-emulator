#!/usr/bin/env bash
# Quick area estimate: synthesise a module to IHP sg13cmos5l standard cells
# with Yosys and print cell count and area. Takes seconds, versus ~70 min for
# a full LibreLane harden, so run it after every RTL change.
#
# It is an ESTIMATE: no placement, no clock tree, no buffering for timing.
# The real flow usually comes out somewhat larger.
#
# Usage: scripts/synth_area.sh <top_module> <file.v>... [-- -set PARAM VALUE]
#   e.g. scripts/synth_area.sh uart_tx src/uart_tx.v
# Needs: yowasp-yosys (in the tt-support-tools venv) and $PDK_ROOT.
set -euo pipefail

TOP=$1; shift
FILES=(); while [ $# -gt 0 ] && [ "$1" != "--" ]; do FILES+=("$1"); shift; done
[ "${1:-}" = "--" ] && shift
CHPARAM=""; [ $# -gt 0 ] && CHPARAM="chparam $* $TOP;"

PDK_ROOT=${PDK_ROOT:-$HOME/pdk}
LIB=$PDK_ROOT/ihp-sg13cmos5l/libs.ref/sg13cmos5l_stdcell/lib/sg13cmos5l_stdcell_typ_1p20V_25C.lib
YOSYS=${YOSYS:-yowasp-yosys}

# One tile is about 202 x 155 um (per info.yaml); 8x4 is 32 tiles.
"$YOSYS" -p "
  read_verilog -sv ${FILES[*]};
  $CHPARAM
  synth -flatten -top $TOP;
  dfflibmap -liberty $LIB;
  abc -liberty $LIB;
  opt_clean;
  stat -liberty $LIB;
"  | awk '/Printing statistics/{p=1} p' | grep -vE '^\s*$|Printing statistics|^[0-9]+\. '
echo "(1 tile ~ 31310 um^2; 8x4 budget ~ 1,000,000 um^2 of die, less after routing/fill)"
