#!/usr/bin/env bash
# Install the IHP sg13cmos5l PDK with ciel when fossi-foundation.github.io
# (ciel's default manifest host) is unreachable but github.com is reachable.
#
# ciel's "static-web" data source reads two small JSON manifests and then
# downloads .tar.zst assets from GitHub releases. Here we write those
# manifests ourselves, serve them on localhost, and let ciel do the rest,
# so the PDK ends up in exactly the layout LibreLane expects.
#
# Usage: scripts/fetch_pdk.sh [PDK_ROOT]   (default: $PDK_ROOT or ~/pdk)
# Needs: ciel (installed with librelane), python3, curl.
set -euo pipefail

PDK_ROOT="${1:-${PDK_ROOT:-$HOME/pdk}}"
FAMILY=ihp-sg13
VARIANT=ihp-sg13cmos5l
# Pinned by TinyTapeout/tt-gds-action precheck (ttihp27a) and LibreLane 3.1.0rc1.
VERSION=e73adb4045731ddec21634146d536380057f6a26
TAG="$FAMILY-$VERSION"
DL="https://github.com/fossi-foundation/ciel-releases/releases/download/$TAG"
ASSETS=(common sg13cmos5l_io sg13cmos5l_sram sg13cmos5l_stdcell)

MIRROR=$(mktemp -d)
trap 'kill "${SERVER_PID:-}" 2>/dev/null || true; rm -rf "$MIRROR"' EXIT
mkdir -p "$MIRROR/$FAMILY/$VERSION"

cat > "$MIRROR/$FAMILY/manifest.json" <<EOF
{"version": 1, "pdk": "$FAMILY",
 "versions": [{"version": "$VERSION", "date": "2026-01-01T00:00:00Z"}]}
EOF

{
  echo '{"version": 1, "assets": ['
  sep=""
  for a in "${ASSETS[@]}"; do
    printf '%s{"content": "%s", "filename": "%s.tar.zst", "url": "%s/%s.tar.zst"}\n' \
      "$sep" "$a" "$a" "$DL" "$a"
    sep=","
  done
  echo ']}'
} > "$MIRROR/$FAMILY/$VERSION/manifest.json"

PORT=8765
python3 -m http.server "$PORT" --bind 127.0.0.1 --directory "$MIRROR" >/dev/null 2>&1 &
SERVER_PID=$!
until curl -s --noproxy '*' "http://127.0.0.1:$PORT/" >/dev/null; do sleep 0.2; done

mkdir -p "$PDK_ROOT"
no_proxy="127.0.0.1,${no_proxy:-}" NO_PROXY="127.0.0.1,${NO_PROXY:-}" \
CIEL_DATA_SOURCE="static-web:http://127.0.0.1:$PORT" \
  ciel enable --pdk-root "$PDK_ROOT" --pdk-family "$VARIANT" "$VERSION"

echo "PDK $VARIANT@$VERSION enabled in $PDK_ROOT"
