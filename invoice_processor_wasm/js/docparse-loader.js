/**
 * DocParse Module Loader
 * Shared between invoice processor (app.js) and docparse standalone (docparse-app.js).
 * Loads AILANG modules in dependency order from the sunholo/ailang_parse registry package.
 */

import { DOCPARSE_MODULE_FILES, DOCPARSE_STDLIBS, docparseModuleFor } from './docparse-modules.js';

// Module used for format detection and the AI path. The per-format bindings
// live in docparse/services/browser_<format>: route a call with docparseModuleFor.
export const DOCPARSE_MODULE = 'docparse/services/docparse_browser';
export { docparseModuleFor };

// Modules to load, in dependency order, generated from the vendored
// sunholo/ailang_parse package by scripts/gen-docparse-modules.mjs.
// Module names stay bare (docparse/...) because the package declares
// module_prefix = "docparse".
export const DOCPARSE_MODULES = DOCPARSE_MODULE_FILES.map(({ name, file }) => ({
  name,
  path: `ailang/pkg/${file}`,
}));

// Stdlib modules to import beyond what AilangEngine.init() provides: the ones
// this page has always imported plus every one the DocParse modules import.
const EXTRA_STDLIBS = Array.from(new Set([
  'std/xml', 'std/list', 'std/io', 'std/map', 'std/bytes', 'std/zip', 'std/gzip', 'std/tar', 'std/ai', 'std/fs', 'std/env',
  ...DOCPARSE_STDLIBS,
]));

/**
 * Load all DocParse AILANG modules into an AilangEngine instance.
 * @param {AilangEngine} engine - Initialized engine instance
 * @param {Function} [onProgress] - Optional callback(index, total, moduleName)
 * @returns {Promise<void>}
 */
export async function loadDocParseModules(engine, onProgress) {
  for (const lib of EXTRA_STDLIBS) {
    const r = engine.repl.importModule(lib);
    console.log(`Import ${lib}:`, r);
  }

  for (let i = 0; i < DOCPARSE_MODULES.length; i++) {
    const mod = DOCPARSE_MODULES[i];
    if (onProgress) onProgress(i, DOCPARSE_MODULES.length, mod.name);

    const resp = await fetch(mod.path + '?v=' + Date.now());
    if (!resp.ok) throw new Error(`Failed to fetch ${mod.path}`);
    const code = await resp.text();

    const result = engine.loadDynamicModule(mod.name, code);
    if (!result.success) {
      throw new Error(`Module ${mod.name} load failed: ${result.error}`);
    }
    console.log(`Loaded ${mod.name}: ${(result.exports || []).length} exports`);
  }
}
