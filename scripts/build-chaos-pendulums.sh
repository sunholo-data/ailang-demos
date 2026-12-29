#!/usr/bin/env bash
# Build the chaos pendulums page: site files, AILANG source, pinned runtime.
# Run `cd chaos_pendulums && ailang lock` first, which fetches the packages.
# With --speed the speed test is added at speed.html.
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
DEST=${1:?Usage: scripts/build-chaos-pendulums.sh OUTPUT_DIRECTORY [--speed]}
DEMO="$ROOT/chaos_pendulums"
VERSION=$(tr -d '[:space:]' < "$DEMO/.ailang-version")
SHA256=02c2494be995774960a8a42f5dbda36df826b4e81c6636e36ee51921e29b935d
mkdir -p "$DEST/ail" "$DEST/wasm"
DEST=$(cd "$DEST" && pwd)
cp "$DEMO"/site/* "$DEST/"
cp "$DEMO/pendulum.ail" "$DEMO/swarm.ail" "$DEST/ail/"

FILES="color/types color/convert prng/rng"
if [ "${2:-}" = --speed ]; then
  FILES="$FILES ode/ivp"
  mkdir -p "$DEST/ail/bench"
  cp "$DEMO/bench/designs.ail" "$DEMO/bench/costs.ail" "$DEST/ail/bench/"
  cp "$DEMO/bench/speed.html" "$DEMO/bench/speed_worker.js" "$DEST/"
fi
python3 - "$DEMO/ailang.lock" "$DEST/ail/pkg/sunholo" $FILES <<'PY'
import json, os, pathlib, shutil, sys
lock = {p['name']: p for p in json.load(open(sys.argv[1]))['packages']}
cache = pathlib.Path(os.environ.get('AILANG_CACHE', pathlib.Path.home() / '.ailang/cache/registry'))
for item in sys.argv[3:]:
    package, module = item.split('/')
    p = lock[f'sunholo/{package}']
    assert p['source'] == 'registry', 'Public build requires a registry lock'
    target = pathlib.Path(sys.argv[2], package)
    target.mkdir(parents=True, exist_ok=True)
    shutil.copy(cache / p['name'] / p['version'] / f'{module}.ail', target)
PY

TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
curl -fsSL --retry 3 "https://github.com/sunholo-data/ailang/releases/download/$VERSION/ailang-wasm.tar.gz" -o "$TMP/runtime.tar.gz"
echo "$SHA256  $TMP/runtime.tar.gz" | shasum -a 256 -c - >/dev/null
tar -xzf "$TMP/runtime.tar.gz" -C "$TMP"
cp "$TMP/ailang.wasm" "$TMP/wasm_exec.js" "$DEST/wasm/"
cp "$DEMO/LICENSE" "$DEST/"
cp "$ROOT/THIRD_PARTY_LICENSES.md" "$DEST/wasm/"   # Go's licence, for the runtime
printf 'Built chaos pendulums with %s\n' "$VERSION"
