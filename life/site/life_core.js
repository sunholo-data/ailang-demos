// Loads the AILANG modules into the WASM host and wraps the calls. Shared by
// worker.js and test.cjs, so the test runs the code the page runs.
const LIFE_MODULES = ['kernel', 'grid', 'packed', 'rle', 'patterns'];
const LIFE_FILES = [...LIFE_MODULES, 'proof', 'life_web'];

function lifeLoad(read) {
  const load = (name, file) => {
    const r = globalThis.ailangLoadModule(name, read(file));
    if (!r.success) throw new Error(`${file}.ail: ${r.error}`);
  };
  LIFE_MODULES.forEach((m) => load(`pkg/sunholo/life/${m}`, m));
  load('proof', 'proof');
  load('life_web', 'life_web');
}

function lifeCall(fn, ...args) {
  const r = globalThis.ailangCall('life_web', fn, ...args);
  if (!r.success) throw new Error(`${fn}: ${r.error}`);
  return r.result;
}

if (typeof module !== 'undefined') module.exports = { LIFE_FILES, lifeLoad, lifeCall };
