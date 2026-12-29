// Starts AILANG and wraps its calls. Shared by worker.js and test.cjs.
const WEB = 'sunholo/hidden_signal/web';

// `wasm` is a compiled WebAssembly.Module, `modules` a list of [name, source], dependencies first.
async function startAilang(wasm, modules) {
  const go = new Go();
  go.run(await WebAssembly.instantiate(wasm, go.importObject));
  while (typeof globalThis.ailangCall !== 'function') await new Promise((r) => setTimeout(r, 5));
  for (const [name, source] of modules) {
    const r = globalThis.ailangLoadModule(name, source);
    if (!r.success) throw new Error(`${name}: ${r.error}`);
  }
}

function ailang(fn, ...args) {
  const r = globalThis.ailangCall(WEB, fn, ...args);
  if (!r.success) throw new Error(`${fn}: ${r.error}`);
  return r.result;
}

if (typeof module !== 'undefined') module.exports = { startAilang, ailang };
