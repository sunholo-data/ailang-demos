// Runs AILANG off the page's thread. Every number comes from hidden_signal/web.ail.
importScripts('wasm/wasm_exec.js', 'core.js');

onmessage = async ({ data }) => {
  try {
    if (data.wasm) { await startAilang(data.wasm, data.modules); postMessage({ ready: true }); return; }
    postMessage({ id: data.id, result: ailang(data.fn, ...data.args) });
  } catch (err) { postMessage({ id: data.id, error: String(err.message || err) }); }
};
