// node life/test.cjs BUILT_SITE_DIRECTORY   (see scripts/build-life.sh)
// Loads the built site's modules into its own WASM runtime and checks known
// patterns, then checks that the published Z3 results match what the code does.
const fs = require('fs');
const path = require('path');
const assert = require('assert');
const site = path.resolve(process.argv[2] || '');
require(path.join(site, 'wasm/wasm_exec.js'));
const { lifeLoad, lifeCall } = require(path.join(site, 'life_core.js'));
const read = (f) => fs.readFileSync(path.join(site, f), 'utf8');

(async () => {
  const go = new Go();
  const { instance } = await WebAssembly.instantiate(fs.readFileSync(path.join(site, 'wasm/ailang.wasm')), go.importObject);
  go.run(instance);
  while (typeof globalThis.ailangCall !== 'function') await new Promise((r) => setTimeout(r, 10));
  lifeLoad((f) => read(`ail/${f}.ail`));

  const [W, H] = [96, 64];
  const names = [...read('index.html').matchAll(/<option value="(\w+)"/g)].map((m) => m[1]);
  assert.strictEqual(names.length, 8);
  for (const n of names) assert.notStrictEqual(lifeCall('pattern', W, H, n), '', n);
  assert.strictEqual(lifeCall('pattern', W, H, 'nonsense'), '');
  const gun = lifeCall('pattern', W, H, 'gosperGun');
  assert.strictEqual(lifeCall('live', W, H, gun), 36);
  assert.strictEqual(lifeCall('live', W, H, lifeCall('advance', W, H, gun, 30)), 41);
  const glider = lifeCall('pattern', W, H, 'glider');
  assert.strictEqual(lifeCall('advance', W, H, glider, 4 * 192), glider, 'glider returns after wrapping');
  const one = lifeCall('flip', W, H, lifeCall('clear', W, H), 95, 63);
  assert.strictEqual(lifeCall('live', W, H, one), 1);
  assert.strictEqual(lifeCall('flip', W, H, one, 95, 63), lifeCall('clear', W, H));

  // Z3 and exhaustive execution must tell the same story.
  const wrong = (s) => [...s].flatMap((c, i) => (c === '1' ? [] : [i]));
  const fast = lifeCall('agreement', false), broken = lifeCall('agreement', true);
  assert.strictEqual(fast.length, 512);
  assert.deepStrictEqual(wrong(fast), [], 'the proved rule agrees everywhere');
  // Live cells with six neighbours (28 ways), any cell with seven (8 ways, twice).
  assert.strictEqual(wrong(broken).length, 28 + 16);
  const proof = JSON.parse(read('verify.json'));
  const status = Object.fromEntries(proof.results.map((r) => [r.function, r]));
  assert.strictEqual(status.fastRule.status, 'verified');
  assert.strictEqual(status.brokenRule.status, 'counterexample');
  const bits = Number(status.brokenRule.model.find((m) => m.name === 'bits').value);
  assert(wrong(broken).includes(bits), `Z3's counterexample ${bits} is a real failure`);

  let s = lifeCall('random', W, H, 1), k = 0;
  const t = performance.now();
  while (performance.now() - t < 2000) { s = lifeCall('advance', W, H, s, 1); lifeCall('live', W, H, s); k++; }
  console.log(`life demo OK: 512/512 proved cases agree, ${wrong(broken).length} broken cases found, ${(k / 2).toFixed(0)} generations/s at ${W}x${H}`);
  process.exit(0);
})().catch((e) => { console.error(e); process.exit(1); });
