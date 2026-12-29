// Runs AILANG off the page's thread. Every number comes from swarm.ail.
importScripts('wasm/wasm_exec.js', 'core.js');

const call = (fn, ...args) => ailang('swarm', fn, ...args);
const position = (state) => new Float32Array(call('advance', state, 0, 1).points.buffer);
let first = '';

const actions = {
  begin({ id, count, seed, degrees, dark }) {
    first = call('begin', count, seed, degrees);
    postMessage({ kind: 'begun', id, state: first, points: position(first), colours: call('colours', count, dark).split(',') });
  },
  colours({ count, dark }) {
    postMessage({ kind: 'colours', colours: call('colours', count, dark).split(',') });
  },
  advance({ id, state, steps, frames }) {
    const t = performance.now();
    const next = call('advance', state, steps, frames);
    const points = new Float32Array(next.points.buffer);
    const drift = call('drift', first, next.state);
    postMessage({ kind: 'frames', id, state: next.state, points, steps, frames, drift, ms: (performance.now() - t) / frames }, [points.buffer]);
  },
};

onmessage = ({ data }) => {
  try { actions[data.kind](data); } catch (err) { postMessage({ kind: 'fatal', text: String(err.message || err) }); }
};

startAilang(MODULES, (stage) => postMessage({ kind: 'stage', stage }))
  .then((took) => postMessage({ kind: 'ready', took }))
  .catch((err) => postMessage({ kind: 'fatal', text: String(err.message || err) }));
