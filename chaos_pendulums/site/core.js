// Starts AILANG and wraps its calls. Shared by worker.js, test.cjs and the
// speed test, so all of them run the same modules in the same way.
const MODULES = [
  'pkg/sunholo/color/types', 'pkg/sunholo/color/convert', 'pkg/sunholo/prng/rng', 'pendulum', 'swarm',
];

function loadModules(names, read) {
  for (const name of names) {
    const r = globalThis.ailangLoadModule(name, read(name));
    if (!r.success) throw new Error(`${name}: ${r.error}`);
  }
}

// Calls `stage` as each part begins, and resolves to the milliseconds it took.
async function startAilang(names, stage = () => {}) {
  const get = async (url) => { const r = await fetch(url); if (!r.ok) throw new Error(`${url}: HTTP ${r.status}`); return r; };
  const took = {};
  let since = performance.now();
  const done = (part) => { const now = performance.now(); took[part] = now - since; since = now; };
  stage('download');
  const [wasm, ...texts] = await Promise.all([
    get('wasm/ailang.wasm').then((r) => r.arrayBuffer()),
    ...names.map((n) => get(`ail/${n}.ail`).then((r) => r.text())),
  ]);
  done('download');
  stage('start');
  const go = new Go();
  const { instance } = await WebAssembly.instantiate(wasm, go.importObject);
  done('compile');
  go.run(instance);
  while (typeof globalThis.ailangCall !== 'function') await new Promise((r) => setTimeout(r, 5));
  done('runtime');
  loadModules(names, (n) => texts[names.indexOf(n)]);
  done('modules');
  return took;
}

function ailang(module, fn, ...args) {
  const r = globalThis.ailangCall(module, fn, ...args);
  if (!r.success) throw new Error(`${module}.${fn}: ${r.error}`);
  return r.result;
}

if (typeof module !== 'undefined') module.exports = { MODULES, loadModules, ailang };
