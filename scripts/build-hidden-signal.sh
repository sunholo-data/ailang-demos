#!/usr/bin/env bash
# Build the hidden signal page: site files, AILANG source, pinned runtime.
# Run `cd hidden_signal && ailang lock` first, which fetches the packages.
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
DEST=${1:?Usage: scripts/build-hidden-signal.sh OUTPUT_DIRECTORY}
DEMO="$ROOT/hidden_signal"
VERSION=$(tr -d '[:space:]' < "$DEMO/.ailang-version")
SHA256=02c2494be995774960a8a42f5dbda36df826b4e81c6636e36ee51921e29b935d
mkdir -p "$DEST/ail" "$DEST/wasm"
DEST=$(cd "$DEST" && pwd)
cp "$DEMO"/site/* "$DEST/"

# Every module that web.ail needs, dependencies first, and the list of them.
python3 - "$DEMO" "$DEST/ail" <<'PY'
import json, os, pathlib, re, shutil, sys
demo, dest = map(pathlib.Path, sys.argv[1:])
lock = {p['name']: p for p in json.load(open(demo / 'ailang.lock'))['packages']}
cache = pathlib.Path(os.environ.get('AILANG_CACHE', pathlib.Path.home() / '.ailang/cache/registry'))
OWN = 'sunholo/hidden_signal/'
names, seen = [], set()

def source(name):
    if name.startswith(OWN):
        return demo / f'{name[len(OWN):]}.ail'
    _, owner, package, module = name.split('/', 3)
    p = lock[f'{owner}/{package}']
    assert p['source'] == 'registry', 'Public build requires a registry lock'
    return cache / p['name'] / p['version'] / f'{module}.ail'

def visit(name):
    if name in seen:
        return
    seen.add(name)
    for used in re.findall(r'^import (\S+)', source(name).read_text(), re.M):
        if used.startswith('./'):
            used = name.rsplit('/', 1)[0] + used[1:]
        elif used.startswith('sunholo/') and not used.startswith(OWN):
            used = 'pkg/' + used
        if not used.startswith('std/'):
            visit(used)
    target = dest / f'{name}.ail'
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(source(name), target)
    names.append(name)

visit(OWN + 'web')
(dest / 'modules.json').write_text(json.dumps(names))
PY

TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
curl -fsSL --retry 3 "https://github.com/sunholo-data/ailang/releases/download/$VERSION/ailang-wasm.tar.gz" -o "$TMP/runtime.tar.gz"
echo "$SHA256  $TMP/runtime.tar.gz" | shasum -a 256 -c - >/dev/null
tar -xzf "$TMP/runtime.tar.gz" -C "$TMP"
cp "$TMP/ailang.wasm" "$TMP/wasm_exec.js" "$DEST/wasm/"
cp "$DEMO/LICENSE" "$DEST/"
cp "$ROOT/THIRD_PARTY_LICENSES.md" "$DEST/wasm/"   # Go's licence, for the runtime
printf 'Built hidden signal with %s\n' "$VERSION"
