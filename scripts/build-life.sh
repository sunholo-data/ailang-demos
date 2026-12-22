#!/usr/bin/env bash
# Build the Game of Life demo: page, package source, Z3 results, pinned runtime.
# Needs z3 and the CLI pinned in life/.ailang-version. Set AILANG to use a CLI
# that is not on PATH. Run `cd life && ailang lock` first.
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
DEST=${1:?Usage: scripts/build-life.sh OUTPUT_DIRECTORY}
AILANG=${AILANG:-ailang}
VERSION=$(tr -d '[:space:]' < "$ROOT/life/.ailang-version")
PKG=$(python3 - "$ROOT/life/ailang.lock" <<'PY'
import json,os,sys
lock=json.load(open(sys.argv[1]))
p=next(p for p in lock['packages'] if p['name']=='sunholo/life')
assert p['source']=='registry', 'Public build requires a registry lock'
print(os.path.join(os.environ.get('AILANG_CACHE',os.path.expanduser('~/.ailang/cache/registry')),p['name'],p['version']))
PY
)
mkdir -p "$DEST/ail" "$DEST/wasm"
DEST=$(cd "$DEST" && pwd)
cp "$ROOT"/life/site/* "$DEST/"
cp "$ROOT/life/proof.ail" "$ROOT/life/life_web.ail" "$DEST/ail/"
for module in kernel grid packed rle patterns; do cp "$PKG/$module.ail" "$DEST/ail/"; done

# The page shows these results, so they come from this run of Z3. verify exits 1
# because brokenRule has a counterexample; the check below decides.
(cd "$ROOT/life" && "$AILANG" verify --json proof.ail) > "$DEST/verify.json" || true
python3 - "$DEST/verify.json" <<'PY'
import json,sys
got={r['function']:r['status'] for r in json.load(open(sys.argv[1]))['results']}
want={'conway':'verified','fastRule':'verified','brokenRule':'counterexample'}
sys.exit(0 if got==want else f'Z3 results changed: {got}, want {want}')
PY

TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
curl -fsSL --retry 3 "https://github.com/sunholo-data/ailang/releases/download/$VERSION/ailang-wasm.tar.gz" -o "$TMP/runtime.tar.gz"
echo 'f3c9da6b432a3252284abbb206b7a9e8c84dd0723e08b3166aa7cb9f79033263  runtime.tar.gz' > "$TMP/SHA256SUMS"
(cd "$TMP" && shasum -a 256 -c SHA256SUMS)
tar -xzf "$TMP/runtime.tar.gz" -C "$TMP"
cp "$TMP/ailang.wasm" "$TMP/wasm_exec.js" "$DEST/wasm/"
printf 'Built Game of Life demo with %s\n' "$VERSION"
