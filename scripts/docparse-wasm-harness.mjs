#!/usr/bin/env node
// docparse-wasm-harness.mjs — run the browser DocParse loaders and parse calls
// against a real AILANG WASM build in Node, without a browser.
//
// For each page profile it drives the page's own loader code (not a copy):
//   docparse  docparse.html + extractor: AilangEngine + loadDocParseModules
//             (invoice_processor_wasm/js), then parseDocumentFile, the
//             extractor's direct calls and the XLSX/PPTX previews
//   portal    Website Builder: initAilang from website_builder/portal/src/ailang.js,
//             then parseDocumentFile routed through callPureModule
//   voice     streaming/voice_docparse: GeminiLiveCore.initWASM with the module
//             and stdlib lists taken from the page's HTML, then callDocParse's routing
//   voice-docparse  the same page config minus the Gemini Live protocol module
//             (streaming/gemini_live/gemini_live_browser), so the DocParse part
//             of that page is still checked when the protocol module fails to load
//
// Each profile runs in its own process so each gets a fresh WASM instance.
// A small fetch shim serves the deploy layout from the checkout (wasm/ from
// AILANG_WASM_DIR, ailang/pkg/ from the vendored packages). JSZip is replaced
// by a shim over `unzip`. There is no DOM: docparse-utils.js places DOCX comments
// with DOMParser, which throws here, so parseDocumentFile returns no comment
// blocks in Node. parseDocxComments is therefore checked by a direct call (same
// arguments parseDocx passes) and its output rendered; the DOM placement step
// itself is only exercised in a browser.
//
// Usage:
//   AILANG_WASM_DIR=/path/to/extracted/ailang-wasm node scripts/docparse-wasm-harness.mjs
//   ... --profile docparse|portal|voice   (one profile)
// AILANG_WASM_DIR must contain ailang.wasm, wasm_exec.js and ailang-repl.js
// (the release ailang-wasm.tar.gz). Default: the checked-in wasm/.

import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import vm from 'node:vm';
import assert from 'node:assert/strict';
import { execFileSync, spawnSync } from 'node:child_process';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { createRequire } from 'node:module';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const WASM_DIR = path.resolve(process.env.AILANG_WASM_DIR || path.join(ROOT, 'wasm'));
const PROFILES = ['docparse', 'portal', 'voice', 'voice-docparse'];
const SAMPLES = {
  docx: 'invoice_processor_wasm/assets/comments.docx',
  docxTables: 'invoice_processor_wasm/assets/tables.docx',
  pptx: 'invoice_processor_wasm/assets/pandoc_basic.pptx',
  xlsx: 'invoice_processor_wasm/assets/pandoc_basic.xlsx',
};

const argIdx = process.argv.indexOf('--profile');
const profile = argIdx > 0 ? process.argv[argIdx + 1] : null;

if (!profile) {
  let failed = 0;
  for (const p of PROFILES) {
    const r = spawnSync(process.execPath, [fileURLToPath(import.meta.url), '--profile', p], { stdio: 'inherit', env: process.env });
    if (r.status !== 0) { failed++; console.log(`FAIL profile ${p} (exit ${r.status})`); }
  }
  console.log(failed ? `${failed} profile(s) failed` : `all ${PROFILES.length} profiles passed`);
  process.exit(failed ? 1 : 0);
}
if (!PROFILES.includes(profile)) throw new Error(`unknown profile ${profile}`);

// ── Browser-ish globals ───────────────────────────────────────────
globalThis.window = globalThis;
globalThis.self = globalThis;
globalThis.localStorage ??= { getItem: () => null, setItem() {}, removeItem() {} };
// Only GeminiLiveCore.escapeHtml touches the DOM on the paths run here.
globalThis.document ??= {
  createElement: () => ({
    textContent: '',
    get innerHTML() { return String(this.textContent).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;'); },
  }),
};

// Deploy layout -> checkout. Pages request paths relative to themselves
// ('wasm/…', './wasm/…', '../../wasm/…', 'ailang/pkg/…', '../../ailang/…').
const fetched = [];
function localPath(url) {
  let p = String(url).split('?')[0].replace(/^(\.\/|\.\.\/)+/, '');
  if (p.startsWith('wasm/')) return path.join(WASM_DIR, p.slice('wasm/'.length));
  if (p.startsWith('ailang/website_builder/')) return path.join(ROOT, 'website_builder', p.slice('ailang/website_builder/'.length));
  if (p.startsWith('ailang/')) return path.join(ROOT, 'invoice_processor_wasm', p);
  throw new Error(`harness fetch: no mapping for ${url}`);
}
globalThis.fetch = async (url) => {
  const file = localPath(url);
  fetched.push(file);
  if (!fs.existsSync(file)) return new Response('not found', { status: 404 });
  const body = fs.readFileSync(file);
  const type = file.endsWith('.wasm') ? 'application/wasm' : 'text/plain';
  return new Response(body, { status: 200, headers: { 'Content-Type': type } });
};

// JSZip stand-in over `unzip` (enough of the API the pages use).
const JSZipShim = {
  async loadAsync(buffer) {
    const tmp = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'dp-harness-')), 'doc.zip');
    fs.writeFileSync(tmp, Buffer.from(buffer));
    const names = execFileSync('unzip', ['-Z1', tmp]).toString('utf8').split('\n').filter(Boolean);
    const files = {};
    for (const name of names) {
      files[name] = {
        name,
        dir: name.endsWith('/'),
        async async(type) {
          const data = execFileSync('unzip', ['-p', tmp, name], { maxBuffer: 1 << 28 });
          return type === 'base64' ? data.toString('base64') : data.toString('utf8');
        },
      };
    }
    return { files, file: (n) => files[n] || null };
  },
};
globalThis.JSZip = JSZipShim;

function runClassic(file) {
  vm.runInThisContext(fs.readFileSync(file, 'utf8'), { filename: file });
}
const require = createRequire(import.meta.url);
require(path.join(WASM_DIR, 'wasm_exec.js'));
runClassic(path.join(WASM_DIR, 'ailang-repl.js'));

const sample = (key) => {
  const file = path.join(ROOT, SAMPLES[key]);
  return new File([fs.readFileSync(file)], path.basename(file));
};
const unzipEntry = (key, entry) => execFileSync('unzip', ['-p', path.join(ROOT, SAMPLES[key]), entry]).toString('utf8');
const pass = (msg) => console.log(`PASS [${profile}] ${msg}`);
const flatten = (blocks) => blocks.flatMap((b) => [b, ...(b.blocks ? flatten(b.blocks) : [])]);

// parseDocxComments exactly as docparse-utils.js parseDocx calls it. Returns the
// parsed blocks after checking the shape parseDocx relies on: one entry per
// <w:comment>, in document order (it maps entry i to the i-th comment's w:id).
function checkComments(callFn) {
  const commentsXml = unzipEntry('docx', 'word/comments.xml');
  const r = callFn('parseDocxComments', commentsXml, unzipEntry('docx', 'word/document.xml'),
    unzipEntry('docx', 'word/commentsExtended.xml'));
  assert.equal(r.success, true, `parseDocxComments: ${r.error}`);
  const blocks = JSON.parse(r.result);
  const ids = [...commentsXml.matchAll(/<w:comment\b[^>]*\bw:id="([^"]*)"/g)].map((m) => m[1]);
  assert.equal(blocks.length, ids.length, 'one block per <w:comment>');
  const comments = flatten(blocks).filter((b) => b.type === 'comment');
  assert.deepEqual(comments.map((c) => String(c.id)), ids, 'comment blocks in <w:comment> order');
  assert(comments.every((c) => typeof c.author === 'string' && typeof c.text === 'string' && c.text.length > 0), 'comment shape');
  const anchored = comments.filter((c) => c.anchored).length;
  pass(`parseDocxComments(commentsXml, documentXml, extXml): ${comments.length} comments, ids ${ids.join(',')}, ${anchored} anchored`);
  return blocks;
}

async function parseThrough(parseDocumentFile, callFn) {
  const results = {};
  for (const key of ['docx', 'docxTables', 'pptx', 'xlsx']) {
    results[key] = await parseDocumentFile(sample(key), { callFn, apiKey: '', JSZip: JSZipShim });
  }
  assert(flatten(results.docx.blocks).some((b) => b.type === 'text' || b.type === 'heading'), 'comments.docx: no text');
  assert(flatten(results.docxTables.blocks).some((b) => b.type === 'table'), 'tables.docx: no table');
  assert(results.pptx.blocks.some((b) => b.type === 'section' && b.kind === 'slide'), 'pandoc_basic.pptx: no slide sections');
  assert(flatten(results.xlsx.blocks).some((b) => b.type === 'table'), 'pandoc_basic.xlsx: no table');
  assert.equal(typeof results.docx.metadata, 'object');
  pass(`parseDocumentFile: comments.docx ${results.docx.blocks.length} blocks (comments not placed: no DOMParser), ` +
    `tables.docx ${results.docxTables.blocks.length}, pandoc_basic.pptx ${results.pptx.blocks.length}, pandoc_basic.xlsx ${results.xlsx.blocks.length}`);
  results.commentBlocks = checkComments(callFn);
  return results;
}

const started = Date.now();

if (profile === 'docparse') {
  const { default: AilangEngine } = await import(pathToFileURL(path.join(ROOT, 'invoice_processor_wasm/js/ailang-wrapper.js')));
  const { loadDocParseModules, DOCPARSE_MODULES, DOCPARSE_MODULE, docparseModuleFor } =
    await import(pathToFileURL(path.join(ROOT, 'invoice_processor_wasm/js/docparse-loader.js')));
  const { parseDocumentFile } = await import(pathToFileURL(path.join(ROOT, 'invoice_processor_wasm/js/docparse-utils.js')));
  const { blockToMarkdown, renderBlocks } = await import(pathToFileURL(path.join(ROOT, 'invoice_processor_wasm/js/docparse-output.js')));
  const { renderXlsxPreview, renderPptxPreview } = await import(pathToFileURL(path.join(ROOT, 'invoice_processor_wasm/js/office-preview.js')));

  const quiet = console.log; console.log = () => {};
  const engine = new AilangEngine();
  await engine.init();
  const loaded = [];
  try { await loadDocParseModules(engine, (i, n, name) => loaded.push(name)); } finally { console.log = quiet; }
  assert.equal(loaded.length, DOCPARSE_MODULES.length);
  pass(`AILANG ${engine.repl.getVersion()} — loadDocParseModules loaded ${loaded.length}/${DOCPARSE_MODULES.length} modules in ${Date.now() - started} ms`);

  // docparse-app.js bridge
  const callFn = (fn, ...args) => engine.callFunction(docparseModuleFor(fn), fn, ...args);
  const results = await parseThrough(parseDocumentFile, callFn);

  // Rendering of the typed comment blocks (as parseDocx would splice them in)
  const blocks = [...results.docx.blocks, ...results.commentBlocks];
  const md = blocks.map(blockToMarkdown).join('');
  const first = flatten(results.commentBlocks).find((b) => b.type === 'comment');
  assert(md.includes(`[${first.author}] ${first.text}`), 'comment markdown');
  const html = renderBlocks({ filename: 'comments.docx', format: 'docx', blocks, metadata: results.docx.metadata });
  assert(html.includes('CommentText') && !/\[comment\]/.test(html), 'comment HTML');
  pass('blockToMarkdown/renderBlocks render comment blocks as "[author] text"');

  // app.js (extractor) direct calls, same module routing
  const docXml = unzipEntry('docx', 'word/document.xml');
  for (const [fn, args] of [
    ['parseMetadataXml', [unzipEntry('docx', 'docProps/core.xml')]],
    ['parseDocxBody', [docXml]],
    ['parseDocxSection', [docXml, 'header']],
    ['parsePptxSlide', [unzipEntry('pptx', 'ppt/slides/slide1.xml')]],
    ['parseXlsxSheet', [unzipEntry('xlsx', 'xl/worksheets/sheet1.xml'), unzipEntry('xlsx', 'xl/sharedStrings.xml'), 'xl/worksheets/sheet1.xml']],
  ]) {
    const r = engine.callFunction(docparseModuleFor(fn), fn, ...args);
    assert.equal(r.success, true, `${fn}: ${r.error}`);
    JSON.parse(r.result);
  }
  const fmt = engine.callFunction(DOCPARSE_MODULE, 'getFormatInfo', 'x.docx');
  assert.equal(JSON.parse(fmt.result).officeType, 'word');
  pass('extractor direct calls: getFormatInfo, parseMetadataXml, parseDocxBody, parseDocxSection, parsePptxSlide, parseXlsxSheet');

  const xlsxHtml = await renderXlsxPreview(fs.readFileSync(path.join(ROOT, SAMPLES.xlsx)), engine, docparseModuleFor('parseXlsxSheet'));
  assert(!xlsxHtml.includes('office-preview-fallback') && xlsxHtml.includes('<table'), 'XLSX preview');
  const pptxHtml = await renderPptxPreview(fs.readFileSync(path.join(ROOT, SAMPLES.pptx)), engine, docparseModuleFor('parsePptxSlide'));
  assert(!pptxHtml.includes('office-preview-fallback'), 'PPTX preview');
  pass('office-preview renderXlsxPreview/renderPptxPreview');
}

if (profile === 'portal') {
  const ailang = await import(pathToFileURL(path.join(ROOT, 'website_builder/portal/src/ailang.js')));
  const { parseDocumentFile } = await import(pathToFileURL(path.join(ROOT, 'invoice_processor_wasm/js/docparse-utils.js')));
  const quiet = console.log; console.log = () => {};
  try { await ailang.initAilang(() => {}); } finally { console.log = quiet; }
  assert(ailang.isReady(), 'initAilang did not finish');
  pass(`initAilang loaded ${ailang.DOCPARSE_MODULES.length} DocParse + website_builder modules in ${Date.now() - started} ms`);

  // BuildStep.vue bridge
  const callFn = (fn, ...args) => {
    try { return { success: true, result: ailang.callPureModule(ailang.docparseModuleFor(fn), fn, ...args) }; }
    catch (err) { return { success: false, error: err.message, result: '' }; }
  };
  await parseThrough(parseDocumentFile, callFn);
}

if (profile === 'voice' || profile === 'voice-docparse') {
  runClassic(path.join(ROOT, 'streaming/shared/gemini-live-core.js'));
  runClassic(path.join(ROOT, 'invoice_processor_wasm/js/docparse-modules.global.js'));
  // Module and stdlib lists exactly as written in the page.
  const html = fs.readFileSync(path.join(ROOT, 'streaming/voice_docparse/browser/index.html'), 'utf8');
  const STREAM_MODULE = /const STREAM_MODULE = '([^']+)'/.exec(html)[1];
  const modulesSrc = /  modules: (\[[\s\S]*?\n  \]),\n/.exec(html)[1];
  const stdlibsSrc = /  stdlibs: (.*),\n/.exec(html)[1];
  const mainSrc = /  mainModule: (\w+),\n/.exec(html)[1];
  const page = new Function('STREAM_MODULE', 'GEMINI_LIVE_PKG_MODULES', 'DocParseModules',
    `return { modules: ${modulesSrc}, stdlibs: ${stdlibsSrc}, mainModule: ${mainSrc} };`)(
    STREAM_MODULE, vm.runInThisContext('GEMINI_LIVE_PKG_MODULES'), globalThis.DocParseModules);
  if (profile === 'voice-docparse') {
    page.modules = page.modules.filter((m) => m.name !== STREAM_MODULE);
    page.mainModule = page.modules[page.modules.length - 1].name;
  }

  const errors = [];
  const GeminiLiveCore = vm.runInThisContext('GeminiLiveCore');
  const core = new GeminiLiveCore({
    ...page,
    onLog: (type, msg) => { if (type === 'err') errors.push(msg); },
    onWasmError: (e) => errors.push(String(e)),
  });
  await core.initWASM();
  assert.equal(core.wasmReady ?? core._wasmReady, true, `initWASM failed: ${errors.join('; ')}`);
  pass(`GeminiLiveCore.initWASM loaded ${page.modules.length} modules (${globalThis.DocParseModules.modules.length} DocParse) in ${Date.now() - started} ms`);

  // callDocParse routing, as in the page
  const callDocParse = (fn, ...args) => core.callAILANGModule(globalThis.DocParseModules.moduleFor(fn), fn, ...args);
  const body = callDocParse('parseDocxBody', unzipEntry('docx', 'word/document.xml'));
  assert(body !== null && JSON.parse(body).length > 0, `parseDocxBody: ${errors.join('; ')}`);
  const slide = callDocParse('parsePptxSlide', unzipEntry('pptx', 'ppt/slides/slide1.xml'));
  assert(slide !== null, `parsePptxSlide: ${errors.join('; ')}`);
  const sheet = callDocParse('parseXlsxSheet', unzipEntry('xlsx', 'xl/worksheets/sheet1.xml'), unzipEntry('xlsx', 'xl/sharedStrings.xml'), 'xl/worksheets/sheet1.xml');
  assert(sheet !== null && JSON.parse(sheet).length > 0, `parseXlsxSheet: ${errors.join('; ')}`);
  pass('callDocParse: parseDocxBody, parsePptxSlide, parseXlsxSheet');

  // callAILANG() must still reach the protocol module (mainModule).
  if (profile === 'voice-docparse') process.exit(0);
  const msg = core.callAILANG('buildTextMessage', 'hello');
  assert(msg !== null && String(msg).includes('hello'), `callAILANG buildTextMessage: ${errors.join('; ')}`);
  pass(`callAILANG('buildTextMessage') reaches ${page.mainModule}`);
}

process.exit(0);
