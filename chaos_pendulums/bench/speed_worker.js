// Times the designs of designs.ail, the page's own call and the parts of a
// step in the browser's WebAssembly build. Reports milliseconds per frame.
importScripts('wasm/wasm_exec.js', 'core.js');
const DESIGNS = ['ode-each', 'ode-all', 'direct', 'flat', 'swarm', 'none'];
const design = (fn, ...a) => ailang('bench/designs', fn, ...a);

function sample(ms, per, f) {
  for (const t = performance.now(); performance.now() - t < ms / 3;) f();
  const times = [];
  for (const t0 = performance.now(); performance.now() - t0 < ms;) {
    const t = performance.now();
    f();
    times.push((performance.now() - t) / per);
  }
  times.sort((a, b) => a - b);
  return { median: times[times.length >> 1], mean: times.reduce((a, b) => a + b) / times.length, p95: times[Math.floor(times.length * 0.95)] };
}

onmessage = async ({ data: { ms } }) => {
  const took = await startAilang([...MODULES, 'pkg/sunholo/ode/ivp', 'bench/designs', 'bench/costs']);
  const reference = design('run', 'direct', design('start', 3), 240);
  const same = DESIGNS.slice(0, 5).filter((d) => design('run', d, design('start', 3), 240) === reference);
  const frames = [];
  for (const count of [1, 10, 50, 200]) {
    for (const name of DESIGNS) {
      let state = design('start', count);
      frames.push({ name, count, ...sample(ms, 1, () => { state = design('run', name, state, 4); }) });
    }
    // As the page does it: six frames in one call, positions as bytes.
    let state = design('start', count);
    frames.push({ name: 'page', count, ...sample(ms, 6, () => { state = ailang('swarm', 'advance', state, 4, 6).state; }) });
  }
  const parts = ['step', 'trig', 'adds', 'tuples', 'calls', 'cons'].map((name) => ({ name, us: sample(ms, 20, () => ailang('bench/costs', 'cost', name, 20000)).median }));
  const floats = [
    { name: '4,000 floats as bytes', ms: sample(ms, 1, () => ailang('bench/costs', 'blob', 4000)).median },
    { name: '4,000 floats as a list', ms: sample(ms, 1, () => ailang('bench/costs', 'listOut', 4000)).median },
    { name: 'fib(20)', ms: sample(ms, 1, () => ailang('bench/costs', 'fib20')).median },
    { name: '1,000 small calls', ms: sample(ms, 1, () => { for (let i = 0; i < 1000; i++) ailang('bench/costs', 'small', i); }).median },
  ];
  postMessage({ took, same, frames, parts, floats });
};
