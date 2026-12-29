// node chaos_pendulums/test.cjs BUILT_SITE_DIRECTORY   (see scripts/build-chaos-pendulums.sh)
// Runs the built site's modules in its own WebAssembly runtime and compares
// them with the command line, bit for bit. Set AILANG to choose the command.
const fs = require('fs');
const path = require('path');
const assert = require('assert');
const { execFileSync } = require('child_process');
const site = path.resolve(process.argv[2] || '');
require(path.join(site, 'wasm/wasm_exec.js'));
const { MODULES, loadModules, ailang } = require(path.join(site, 'core.js'));
const read = (f) => fs.readFileSync(path.join(site, f), 'utf8');
const call = (fn, ...args) => ailang('swarm', fn, ...args);

(async () => {
  const go = new Go();
  const { instance } = await WebAssembly.instantiate(fs.readFileSync(path.join(site, 'wasm/ailang.wasm')), go.importObject);
  go.run(instance);
  while (typeof globalThis.ailangCall !== 'function') await new Promise((r) => setTimeout(r, 10));
  loadModules(MODULES, (n) => read(`ail/${n}.ail`));

  // Browser and command line: 30 simulated seconds, asked for six frames at a time.
  for (const [count, seed, degrees] of [[20, 7, '0.1'], [5, 1, '10'], [8, 123456, '0.0001']]) {
    const first = call('begin', count, seed, Number(degrees));
    let state = first;
    for (let f = 0; f < 1800; f += 6) state = call('advance', state, 4, 6).state;
    const cli = execFileSync(path.join(__dirname, 'run.sh'), ['state', count, seed, degrees, 1800], { encoding: 'utf8' }).trim();
    assert.strictEqual(state, cli, `seed ${seed}: browser and command line differ`);
    const drift = call('drift', first, state);
    assert(drift > 0 && drift < 5e-5, `seed ${seed}: energy drift ${drift}`);
  }

  // The layout the page relies on: rods of 1 m, and the start in the first frame.
  const start = call('begin', 3, 7, 1);
  const bytes = call('advance', start, 0, 1).points;
  const p = new Float32Array(bytes.buffer);
  assert.strictEqual(p.length, 3 * 8);
  for (let i = 0; i < 3; i++) {
    const [x1, y1, x2, y2] = p.subarray(8 * i, 8 * i + 4);
    assert(Math.abs(Math.hypot(x1, y1) - 1) < 1e-6 && Math.abs(Math.hypot(x2 - x1, y2 - y1) - 1) < 1e-6);
  }
  // Every value the page can send must work. JavaScript's 1 and 10 are whole numbers.
  const html = read('index.html');
  const options = (id) => [...html.match(new RegExp(`<select id="${id}"[\\s\\S]*?</select>`))[0].matchAll(/value="([^"]+)"/g)].map((m) => Number(m[1]));
  for (const d of options('degrees')) for (const n of options('speed')) {
    const r = call('advance', call('begin', 2, 1, d), n, 6);
    assert.strictEqual(r.points.length, 2 * 4 * 7 * 4);
  }
  for (const dark of [true, false]) assert.strictEqual(new Set(call('colours', 200, dark).split(',')).size > 150, true);
  assert(!/https?:\/\/(?!github\.com\/sunholo-data\/)/.test(html.replace(/xmlns='[^']+'/g, '')), 'no outside addresses');
  console.log('chaos pendulums OK: browser build and command line agree bit for bit over 30 simulated seconds');
  process.exit(0);
})().catch((e) => { console.error(e); process.exit(1); });
