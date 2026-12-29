// Headless smoke test — load each WASM demo page and confirm it boots.
//
// Catches the bug class that `ailang check` cannot: pages that compile
// fine but fail at runtime because a required module wasn't pre-loaded,
// a JS handler wasn't wired, or a capability wasn't granted. Three real
// bugs in May 2026 (safe_agent boot, extractor reset(), voice_docparse
// deps) would have been caught here before deploy.
//
// Each WASM demo emits `window.__demoReady = true` on successful init
// (or `window.__demoError = "..."` on failure). The runner waits up to
// READY_TIMEOUT_MS for one of those and reports pass/fail.
//
// Usage:
//   node scripts/smoke/smoke.mjs              # uses BASE=http://localhost:8080
//   BASE=http://localhost:3000 node ...       # custom base URL
//   ONLY=docparse node ...                  # filter demo names
//   FAIL_FAST=1 node ...                      # stop on first failure
//
// Exits non-zero if any demo fails to boot or logs a page error.

import { chromium } from 'playwright';

const BASE = (process.env.BASE || 'http://localhost:8080').replace(/\/+$/, '');
const READY_TIMEOUT_MS = 30000;
const FAIL_FAST = process.env.FAIL_FAST === '1';

// Each entry: { name, url, kind: 'wasm' | 'static' }
// 'wasm' pages must signal __demoReady. 'static' pages just need to load
// without console errors (no boot phase).
const DEMOS = [
  // Nouls compiles its complete simulation/policy graph in a worker at startup.
  // Match its dedicated browser check's cold-start allowance on shared runners.
  { name: 'decisions', kind: 'wasm', url: '/decisions/', readyTimeoutMs: 120000 },
  { name: 'life', kind: 'wasm', url: '/life/', readyTimeoutMs: 90000 },
  { name: 'chaos_pendulums', kind: 'wasm', url: '/chaos_pendulums/', readyTimeoutMs: 90000 },
  { name: 'hidden_signal', kind: 'wasm', url: '/hidden_signal/', readyTimeoutMs: 90000 },
  { name: 'benchmark_report', kind: 'static', url: '/benchmark_report/' },
  { name: 'prediction_workbook', kind: 'static', url: '/prediction_workbook/' },
  { name: 'hub',                kind: 'static', url: '/' },
  { name: 'document-intelligence', kind: 'static', url: '/document-intelligence/' },
  { name: 'streaming', kind: 'static', url: '/streaming/' },
  { name: 'docparse', kind: 'wasm', url: '/docparse.html', readySelector: '#statusDot.ready' },
  { name: 'verify', kind: 'wasm', url: '/verify.html', readySelector: '#wasmDot.ready' },
  { name: 'contracts-ai', kind: 'static', url: '/contracts-ai.html' },
  { name: 'cognitive_commons', kind: 'wasm', url: '/cognitive_commons/', readySelector: '#ailang-status[data-kind="ready"]' },
  { name: 'co-presenter', kind: 'wasm', url: '/co-presenter/', readySelector: '#statusLabel', readyText: 'Ready' },
  { name: 'website_builder', kind: 'static', url: '/website_builder/' },
  { name: 'ecommerce', kind: 'static', url: '/ecommerce/' },
  { name: 'linkedin', kind: 'static', url: '/linkedin/' },
  ...['agent-ready', 'privacy', 'portable'].map(topic => ({ name: `linkedin/${topic}`, kind: 'static', url: `/linkedin/topics/${topic}/` })),
  { name: 'leak_lab', kind: 'wasm', url: '/leak_lab/' },
  { name: 'extractor',          kind: 'wasm',   url: '/extractor.html' },
  { name: 'streaming/claude_chat',       kind: 'wasm',   url: '/streaming/claude_chat/' },
  { name: 'streaming/gemini_live',       kind: 'wasm',   url: '/streaming/gemini_live/' },
  { name: 'streaming/safe_agent',        kind: 'wasm',   url: '/streaming/safe_agent/' },
  // This page compiles both streaming and the full DocParse module graph.
  // Cold startup exceeded 30s on the shared CI runner; keep error checks intact.
  { name: 'streaming/voice_docparse',    kind: 'wasm',   url: '/streaming/voice_docparse/', readyTimeoutMs: 90000 },
  { name: 'streaming/ambient_assistant', kind: 'wasm',   url: '/streaming/ambient_assistant/' },
];

// Console/page-error messages we tolerate. Each demo legitimately logs some
// noise that isn't a smoke-test signal:
//   - Gemini API errors when no API key is configured (expected in headless)
//   - Cross-origin font preconnect warnings
const IGNORE_PATTERNS = [
  /favicon/i,
  /preconnect/i,
  /api key/i,
  /no API key configured/i,
  /font/i,
  // Common harmless 404s — pages legitimately probe for optional assets.
  /service-worker/i,
  /sw\.js$/i,
  /manifest\.json/i,
  /\.map$/i,
  // Generic browser noise that doesn't carry a URL we can match against.
  // The corresponding response 404 (with URL) is already captured by the
  // response handler — and ignored or flagged based on the URL.
  /^console\.error: Failed to load resource:/i,
  /^console\.error: A bad HTTP response code/i,
];

const browser = await chromium.launch({ headless: true });
const ctx = await browser.newContext();
const results = [];

for (const demo of DEMOS.filter(d => !process.env.ONLY || d.name.includes(process.env.ONLY))) {
  const page = await ctx.newPage();
  const issues = [];

  page.on('pageerror', (err) => {
    const msg = `pageerror: ${err.message}`;
    if (!IGNORE_PATTERNS.some((re) => re.test(msg))) issues.push(msg);
  });
  page.on('console', (m) => {
    if (m.type() !== 'error') return;
    const msg = `console.error: ${m.text()}`;
    if (!IGNORE_PATTERNS.some((re) => re.test(msg))) issues.push(msg);
  });
  // Capture failed network requests with the actual URL, so 404s
  // aren't reported as anonymous "Failed to load resource".
  page.on('response', (resp) => {
    if (resp.status() < 400) return;
    const url = resp.url();
    const msg = `${resp.status()} ${url}`;
    if (!IGNORE_PATTERNS.some((re) => re.test(url))) issues.push(msg);
  });

  const url = `${BASE}${demo.url}`;
  let outcome;
  try {
    const resp = await page.goto(url, { timeout: 15000, waitUntil: 'domcontentloaded' });
    if (!resp || !resp.ok()) {
      outcome = `FAIL (HTTP ${resp ? resp.status() : '?'})`;
    } else if (demo.kind === 'wasm') {
      // Wait for either ready or error signal
      const state = await page.evaluate(async ({ timeoutMs, readySelector, readyText }) => {
        const start = Date.now();
        while (Date.now() - start < timeoutMs) {
          const indicator = readySelector && document.querySelector(readySelector);
          if (indicator && (!readyText || indicator.textContent.trim() === readyText)) return { ready: true };
          if (window.__demoReady === true) return { ready: true };
          if (window.__demoError) return { ready: false, error: window.__demoError };
          await new Promise((r) => setTimeout(r, 100));
        }
        return { ready: false, error: 'timeout waiting for __demoReady' };
      }, { timeoutMs: demo.readyTimeoutMs || READY_TIMEOUT_MS, readySelector: demo.readySelector, readyText: demo.readyText });

      if (state.ready && demo.name === 'leak_lab') {
        for (const [id, expected] of [['direct','blocked'], ['url','blocked'], ['helper','blocked'], ['record','blocked'], ['relabel','blocked'], ['redact','allowed'], ['authority','allowed']]) {
          await page.locator(`[data-scenario="${id}"]`).click();
          await page.locator('#check').click();
          await page.waitForFunction(() => !document.querySelector('#check').disabled, null, { timeout: READY_TIMEOUT_MS });
          const status = await page.locator('.verdict').getAttribute('data-status');
          if (status !== expected) throw new Error(`${id}: expected ${expected}, got ${status}: ${await page.locator('#diagnostics').textContent()}`);
          console.log(`    IFC ${id}: ${status}`);
        }
        await page.locator('#source').fill('this is not AILANG');
        await page.locator('#check').click();
        await page.waitForFunction(() => document.querySelector('.verdict').dataset.status === 'invalid', null, { timeout: READY_TIMEOUT_MS });
        await page.locator('#reset').click();
        if (await page.locator('#edited').textContent() !== 'Original example') throw new Error('Reset failed');
      }

      if (state.ready && demo.name === 'life') {
        const text = (id) => page.locator(id).textContent();
        if (!(await text('#verdict')).includes('proved') || !(await text('#code')).includes('func fastRule(')) throw new Error(`fast rule: ${await text('#verdict')}`);
        await page.locator('#useBroken').click();
        if (!(await text('#verdict')).includes('false') || !(await text('#mapText')).includes('44 are wrong')) throw new Error(`broken rule: ${await text('#verdict')} / ${await text('#mapText')}`);
        // The slider starts on Z3's counterexample, which must be a real failure.
        const [, want, got] = (await text('#caseText')).match(/Conway says (\w+); this rule says (\w+)/);
        if (want === got) throw new Error(`counterexample is not a failure: ${await text('#caseText')}`);
        await page.waitForFunction(() => /Generation [1-9]/.test(document.querySelector('#stats').textContent), null, { timeout: READY_TIMEOUT_MS });
        console.log(`    ${await text('#verdict')}; ${await text('#stats')}`);
      }

      if (state.ready && demo.name === 'chaos_pendulums') {
        await page.waitForFunction(() => parseFloat(document.querySelector('#facts').textContent) >= 1, null, { timeout: READY_TIMEOUT_MS });
        console.log(`    ${await page.locator('#facts').textContent()}`);
      }

      if (state.ready && demo.name === 'hidden_signal') {
        const answers = await page.locator('#answers').innerText();
        if (!/Push frequency\s+2\.230\s+2\.2[23]\d\s/.test(answers)) throw new Error(`push frequency not found: ${answers}`);
        await page.locator('text=Try a push too weak to find').click();
        await page.waitForFunction(() => window.__stats.recovered >= 2, null, { timeout: READY_TIMEOUT_MS });
        if (!(await page.locator('#warnings').textContent()).includes('does not stand out')) throw new Error('a push lost in the noise was not flagged');
        console.log(`    recovered in ${await page.evaluate(() => Math.round(window.__stats.ms))} ms; flags a lost push`);
      }

      if (state.ready && demo.name === 'extractor') {
        for (const preset of ['invoice', 'contract', 'resume']) {
          await page.locator(`[data-demo="${preset}"]`).click();
          await page.locator('#extractBtn').click();
          await page.locator('#results .result-success, #results .result-error').waitFor({ timeout: READY_TIMEOUT_MS });
          if (await page.locator('#results .result-error').count()) throw new Error(await page.locator('#results').innerText());
          console.log(`    validated ${preset} demo data in AILANG`);
        }
        await page.locator('#clearBtn').click();
        if (await page.locator('#documentInput').inputValue()) throw new Error('Clear All left document text');
      }
      if (state.ready && demo.name === 'verify') {
        for (const [module, func, expected] of [
          ['verify_showcase', 'clampPrice', '250'],
          ['billing', 'taxRate', '2100'],
          ['access_policy', 'roleWeight', '100'],
          ['scheduling', 'roomCapacity', '20'],
        ]) {
          await page.locator(`.module-chip[data-module="${module}"]`).click();
          await page.locator(`.verify-step[data-function="${func}"]`).click();
          await page.locator('#tryitRunBtn').click();
          await page.locator('#tryitResult.visible').waitFor({ timeout: READY_TIMEOUT_MS });
          const value = (await page.locator('#tryitResultValue').textContent()).split(' :: ')[0].trim();
          if (value !== expected) throw new Error(`${module}.${func}: expected ${expected}, got ${value}`);
          console.log(`    executed ${module}.${func} = ${value}`);
        }
      }

      if (state.ready && demo.name === 'docparse') {
        const presets = page.locator('.demo-file:not([data-file$=".pdf"])');
        for (let i = 0; i < await presets.count(); i++) {
          const preset = presets.nth(i);
          const name = await preset.textContent();
          await preset.click();
          await page.waitForFunction(() => {
            const status = document.querySelector('#status')?.textContent || '';
            return status === 'Done' || status.startsWith('Error:');
          }, null, { timeout: READY_TIMEOUT_MS });
          const status = await page.locator('#status').textContent();
          if (status !== 'Done') throw new Error(`${name}: ${status}`);
          const stats = await page.locator('.doc-stats').textContent();
          if (!/[1-9]\d* blocks/.test(stats)) throw new Error(`${name}: no parsed blocks (${stats})`);
          console.log(`    parsed ${name}: ${stats}`);
        }
      }

      if (state.ready) {
        outcome = issues.length ? `FAIL (boot ok but ${issues.length} error(s))` : 'PASS';
      } else {
        outcome = `FAIL (${state.error})`;
      }
    } else {
      // Static page — just check no console errors after a short settle.
      await page.waitForTimeout(1500);
      outcome = issues.length ? `FAIL (${issues.length} error(s))` : 'PASS';
    }
  } catch (err) {
    outcome = `FAIL (${err.message.split('\n')[0]})`;
  }

  results.push({ name: demo.name, outcome, issues });
  console.log(`${outcome.padEnd(28)} ${demo.name}`);
  if (issues.length && !outcome.startsWith('PASS')) {
    for (const i of issues.slice(0, 5)) console.log(`    ${i}`);
    if (issues.length > 5) console.log(`    ...and ${issues.length - 5} more`);
  }
  await page.close();
  if (FAIL_FAST && !outcome.startsWith('PASS')) break;
}

await browser.close();

const failed = results.filter((r) => !r.outcome.startsWith('PASS'));
console.log(`\n${results.length - failed.length}/${results.length} demos passed`);
process.exit(failed.length === 0 ? 0 : 1);
