// node hidden_signal/test.cjs BUILT_SITE_DIRECTORY   (see scripts/build-hidden-signal.sh)
// Runs the built site's modules in its own WebAssembly runtime and compares them with the command line,
// number for number. Needs `ailang` on the PATH.
const fs = require('fs');
const os = require('os');
const path = require('path');
const assert = require('assert');
const { execFileSync } = require('child_process');
const site = path.resolve(process.argv[2] || '');
require(path.join(site, 'wasm/wasm_exec.js'));
const { startAilang, ailang } = require(path.join(site, 'core.js'));
const read = (f) => fs.readFileSync(path.join(site, f), 'utf8');
const floats = (Type, bytes) => new Type(Uint8Array.from(bytes).buffer);

(async () => {
  const modules = JSON.parse(read('ail/modules.json')).map((n) => [n, read(`ail/${n}.ail`)]);
  await startAilang(await WebAssembly.compile(fs.readFileSync(path.join(site, 'wasm/ailang.wasm'))), modules);

  const truth = [1.37, 0.03, 2.23, 40, 1, -2];   // the command line's settings
  const seed = 3;
  const out = fs.mkdtempSync(path.join(os.tmpdir(), 'hidden-signal-'));
  execFileSync(path.join(__dirname, 'run.sh'), ['run', '--details', '--seed', seed, '--out', out], { env: { ...process.env, AILANG_COMPILE: 'on' } });
  const cli = JSON.parse(fs.readFileSync(path.join(out, 'details.json')));
  const raw = fs.readFileSync(path.join(out, 'signal.csv'), 'utf8').trim().split('\n').slice(1).map((l) => Number(l.split(',')[1]));
  fs.rmSync(out, { recursive: true });
  assert.deepStrictEqual(cli.truth, truth);

  const m = ailang('measure', truth, 0.5, seed);
  assert.deepStrictEqual([...floats(Float64Array, Buffer.from(m.measured, 'base64'))], raw, 'measurements differ');
  assert.deepStrictEqual([...floats(Float32Array, m.clean)], cli.clean.map(Math.fround), 'true motion differs');
  const from = ailang('start', m.measured);
  assert.deepStrictEqual(from.values, cli.fit.start, 'starting values differ');
  const f = ailang('fit', m.measured, from.values);
  assert.deepStrictEqual([f.values, f.low, f.high, f.noise, f.patternless], [cli.fit.value, cli.fit.low, cli.fit.high, cli.fit.noise, cli.fit.ljungBox], 'answers differ');
  assert.deepStrictEqual([f.error, f.clear, f.ringHeard, f.pushHeard], ['', true, true, true]);
  assert.strictEqual(floats(Float32Array, f.curve).length, 2048);
  assert.deepStrictEqual(ailang('again', truth, 0.5, seed), f, 'a repeat must equal the two halves');

  const p = ailang('pattern', m.measured);
  const levels = floats(Float32Array, p.levels);
  assert(levels.length === p.columns * p.rows && levels.every((x) => x <= 0) && levels.includes(0));

  // A push that is too weak must be flagged, and bad input must be an answer, not a crash.
  assert.strictEqual(ailang('again', [1.37, 0.03, 2.23, 10, 1, -2], 1.5, 1).pushHeard, false);
  assert.notStrictEqual(ailang('start', '').error, '');

  // Both ends of every slider must be accepted.
  const html = read('index.html');
  const sliders = [...html.matchAll(/<input type="range"[^>]*>/g)].map(([tag]) => ['min', 'max', 'value'].map((k) => Number(tag.match(new RegExp(`${k}="([^"]+)"`))[1])));
  assert.strictEqual(sliders.length, 7);
  for (const end of [0, 1]) {
    const v = sliders.map((s) => s[end]);
    assert.strictEqual(ailang('measure', v.slice(0, 6), v[6], 1).error, '');
  }
  assert.deepStrictEqual(sliders.map((s) => s[2]), [...truth, 0.5], 'the page must open with the command line\'s settings');
  assert(!/https?:\/\/(?!github\.com\/sunholo-data\/)/.test(html.replace(/xmlns='[^']+'/g, '')), 'no outside addresses');
  console.log('hidden signal OK: browser build and command line agree number for number');
  process.exit(0);
})().catch((e) => { console.error(e); process.exit(1); });
