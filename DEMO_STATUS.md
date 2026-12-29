# Demo audit — 5 September 2026

Public showcase: https://www.sunholo.com/ailang-demos/

Audited checkout: `af18c03ddb818f55d87870484d789d72d2cdaff0`, plus the local repairs from this audit. Deployment follow-up: fixes reconciled with remote main; the LinkedIn `FS` annotation is restored for the pinned compiler. Deployment is tracked in GitHub Actions. Remote main at audit time was `d2ff2e029d3c0d986b6f1eb34304e0aed430bb8d` (75 commits ahead at the original audit).

## Toolchain move to v1.0.0-rc.5 — 7 December 2026

rc.5 fixes the AILANG bug that blocked the Gemini Live pages on rc.4
(sunholo-data/ailang#2665: the WASM refused an effectful `onEvent` handler that
the CLI accepted). `.ailang-version` and `decisions/.ailang-version` are
v1.0.0-rc.5, and `scripts/build-decisions.sh` pins rc.5's `ailang-wasm.tar.gz`
checksum (`03ad8217…`, from the release `SHA256SUMS`).

| Check, on the v1.0.0-rc.5 release | Result |
|---|---|
| `scripts/check_demos.sh` | 30 pass, 0 fail, 2 skipped (Discord) |
| `scripts/build-decisions.sh` | checksum OK; site built |
| `decisions/test-wasm.cjs` on the rc.5 WASM | 19 PASS |
| `scripts/docparse-wasm-harness.mjs` on the rc.5 WASM | all 4 profiles pass, 14 PASS; **voice now loads all 24 modules**, including `gemini_live_browser`, and `callAILANG('buildTextMessage')` reaches it |

The rc.4 notes below stay as the record of that move. Their "still open" Gemini
Live item is resolved by rc.5. The browser click-through has not been done.

## Toolchain move to v1.0.0-rc.4 — 7 December 2026

`.ailang-version` and `decisions/.ailang-version` now both pin
**v1.0.0-rc.4** (they were v0.35.2 and v0.40.2), as part of the AILANG v1.0.0
soak. 14 entry points failed on rc.4. The soak triage found the same 14 failing
identically on v0.64.1, so they are language changes accumulated since v0.35.2,
not rc regressions.

Verified against the downloaded **v1.0.0-rc.4 release CLI** (commit `a3572ea`)
and, for the Nouls, the **v1.0.0-rc.4 release WASM**. No browser was run:

| Suite | Result |
|---|---|
| `scripts/check_demos.sh` | **30/30**, 2 skipped (Discord) — was 16/30 on rc.4 before this work |
| LinkedIn pure tests (`linkedin/tests/run.sh`) | 18/18 |
| LinkedIn rubric (`linkedin/tests/test_rubric.ail`) | 58/58 assertions |
| Ecommerce inline tests (`ailang test ecommerce/services/ga4_queries.ail`) | 20 pass, 0 fail, 7 property tests skipped (random inputs miss the `requires`) |
| Decisions native (`check --package`, `test --package`, `identity_test`, `selftest`) | 16/16, 75/75, 14 PASS, SELFTEST OK |
| Decisions WASM (`decisions/test-wasm.cjs`, artifact from `scripts/build-decisions.sh`) | 19 PASS (7 module loads, 12 scenarios) on the rc.4 release WASM |
| Decisions transport/session (`node --test`) | 14/14 (JavaScript only) |
| WASM wrapper regression (`node --test scripts/smoke/wrapper.test.mjs`) | 8/8 (mocks the WASM; toolchain-independent) |
| Website Builder portal (`server.test.js`, `preview.test.js`) | 118/118 (43 + 75; does not invoke AILANG) |
| Browser routes (`scripts/smoke`), Nouls browser checks | not run |
| Discord offline integration | not run (see below) |

What had to change, and why:

- **Every `StreamEvent` match must cover `SourceText` and `SourceBytes`**
  (and `SSEData`/`Binary`), as exhaustiveness is now enforced (`TC_MATCH_002`).
  Eight handlers gained explicit arms that return `true`, as `Ping` does: an SSE
  connection never delivers `Binary`/`Source*`, and a WebSocket never delivers
  `SSEData`/`Source*`, so behaviour is unchanged. The constructors are now
  imported from `std/stream`.
- **Pre-1.0 stdlib names were removed** (`IMP010`); the replacements have the
  same type and behaviour. Demos: `readFileBytes` became `readFileBase64` (base64
  text) at four call sites in gemini_live, ambient_assistant and linkedin.
  Nouls: `abs_Float`, `nth_or`, `rand_float`, `rand_seed` and `printErr` became
  `absFloat`, `nthOr`, `randFloat`, `randSeed` and `eprint`. The new names arrived
  in v0.60.3, so `decisions/ailang.toml`'s floor moves to `>=0.60.3`.
- **`EditOutcome` derives `Eq`.** Contracts are now type-checked like function
  bodies, so the `result.outcome != Accepted` clause in `applyManifestoEdit`'s
  `ensures` needs equality on the type (`TC_CONTRACT_001`).
- **voice_docparse matches `ToolDecl` as a record.** `ToolDecl` is a record type,
  not a constructor, and `ToolDecl({...})` as a pattern is now rejected
  (`TC_MATCH_001`). The arm is the plain record pattern with the same bindings.
- **`sunholo/ailang_parse` moves from 0.12.1 to 0.64.0.** 0.12.1 does not
  type-check on rc.4 (`pptx_parser.ail:315`, non-exhaustive match on `Block`).
  The two older versions tried that keep the old browser API (0.27.0 and 0.47.0)
  also fail on rc.4, because they import `readFileBytes`. 0.64.0 requires AILANG 0.61.0, so the root floor is now
  `>=0.61.0`. `ailang lock` re-resolved the transitive packages (a2ui 0.2.0,
  gemini_files 0.2.3, external_backend added, http_helpers dropped).
  `invoice_processor_wasm/ailang/pkg` was regenerated with
  `scripts/vendor-wasm-packages.sh`, as CI does. `renderMarkdown` moved to
  `docparse/services/markdown_writer`, so voice_docparse's import follows it.
- **`scripts/build-decisions.sh` pins the rc.4 WASM tarball hash**
  (`4c35fec2…`, from the release `SHA256SUMS`). The old hash was v0.40.2's.

### Browser JavaScript moved to ailang_parse 0.64.0

The three DocParse loaders serve four pages: `docparse-loader.js` (DocParse and
the invoice extractor), the Website Builder's `portal/src/ailang.js`, and the
voice_docparse page. They listed 0.12.1's module set, so on 0.64.0 every one
would have failed at boot. Now:

- **One generated module list.** `scripts/gen-docparse-modules.mjs` reads the
  vendored package's import graph and writes `invoice_processor_wasm/js/docparse-modules.js`
  (ES module) and `docparse-modules.global.js` (for the voice page's classic
  script). They contain the 19 modules in load order, the 15 stdlib modules
  they import, and which module exports each function. All three loaders use
  it, with paths under `ailang/pkg/`. Re-run it after re-vendoring; `--check`
  reports a stale list.
- **Calls go to the module that exports them.** `docparseModuleFor(fn)` (or
  `DocParseModules.moduleFor` on the voice page) routes `parseDocxBody`,
  `parseDocxSection` and `parseMetadataXml` to `browser_docx`, `parsePptxSlide`
  to `browser_pptx` and `parseXlsxSheet` to `browser_xlsx`. Format detection and
  the AI path stay on `docparse_browser`. An unknown name throws instead of
  falling back.
- **`parseDocxComments(commentsXml, documentXml, extXml)`.** `docparse-utils.js`
  already read `word/document.xml`, and now reads it before the comments. It
  passes `word/commentsExtended.xml`, or `''` when the file is absent. The
  function still returns one block per `<w:comment>`, in document order, which
  is what the id mapping relies on. Each entry is now a `comment` section that
  wraps a typed `comment` block (author, text, anchor, reply and resolved
  fields), not a `CommentText` text block. `docparse-output.js` renders it as
  the same `[author] text` line as before.
- **The voice page pins `mainModule`.** It must be the Gemini Live protocol
  module, because `callAILANG()` otherwise uses the last module loaded, which
  is now a DocParse binding.
- **Return shapes.** Read from the AILANG source:
  - `parseDocxBody`, `parseDocxSection`, `parseMetadataXml`, `parsePptxSlide`
    and `parseXlsxSheet(sheetXml, sharedStringsXml, sheetName)` keep the
    signatures and JSON shapes the JavaScript uses.
  - Only the comment blocks changed.
- **Leftovers.** `website_builder/portal/public/ailang/docparse/` holds per-file
  symlinks that are no longer loaded. So do the deploy step that copies
  `docparse/{types,services}` for the portal. Both are left in place.

**Checked without a browser** by `scripts/docparse-wasm-harness.mjs`. It runs
on Node with the rc.4 release WASM (`AILANG_WASM_DIR`) and drives each page's
own loader code. It uses fetch and `unzip` shims and samples from
`invoice_processor_wasm/assets/`:

| Profile | Result on the rc.4 release WASM |
|---|---|
| `docparse` (`loadDocParseModules`, `parseDocumentFile`, extractor calls, XLSX/PPTX previews) | 6 PASS: 19/19 modules; comments/tables DOCX, PPTX and XLSX parse; `parseDocxComments` gives 5 comments in id order, all anchored; comment blocks render |
| `portal` (`initAilang`, `BuildStep` routing) | 3 PASS: DocParse and Website Builder modules load; same parses |
| `voice` (the page's full module list) | **FAIL**: see below |
| `voice-docparse` (same list without the Gemini Live module) | 2 PASS: 23 modules load; `parseDocxBody`, `parsePptxSlide` and `parseXlsxSheet` succeed |

Not covered in Node:

- `docparse-utils.js` places DOCX comments with `DOMParser`, which Node lacks.
  The harness therefore calls `parseDocxComments` directly. The placement step
  is checked only in a browser.
- The portal's Vite build was not run.
- `scripts/check_demos.sh` is 30/30 (2 skipped) on rc.4 and on ailang HEAD
  (`ae09f8e74`). The wrapper regression test is 8/8. The portal tests are 43/43
  and 75/75.

### Still open on rc.4

- **Resolved in rc.5 (#2665).** **The Gemini Live protocol module fails to load in the rc.4 WASM.** This blocks
  the voice_docparse, gemini_live, safe_agent and ambient_assistant pages,
  which all load it through `GeminiLiveCore`.
  - `streaming/gemini_live/gemini_live_browser.ail:80` passes an effectful
    lambda to `std/stream.onEvent`. The rc.4 WASM rejects it: "argument 2 of
    `onEvent` performs {IO, Stream}, but `onEvent` takes a pure function there".
  - The rc.4 CLI and ailang HEAD accept the same file, and a 5-line repro. This
    is a CLI/WASM disagreement in AILANG, not a DocParse issue.
  - The old checked-in `wasm/ailang.wasm` loads the module.
  - Other browser modules pass effectful handlers to `onEvent` in the same way
    (`claude_chat_browser`, `ambient_browser`, `co_presenter`). They were not
    tried in the WASM.
- **Discord** is skipped without the sibling `ailang-packages`. With a local
  checkout of it on another branch (`build/v0.4.0/decisions-use-case-map`, not the
  branch the README names), both entries fail inside the package:
  `packages/discord/client.ail:230` has an `ensures` clause that calls string
  `length` on a `list[Json]`. That fix belongs in the package.
- `wasm/ailang.wasm` in git is a dev build from ailang `3011da868`
  (v0.40.2-9, dirty), committed 20 Sep 2026. The deploy workflow replaces it
  with the release `ailang-wasm.tar.gz` for `.ailang-version`, so the next
  deploy serves the rc.4 WASM. `scripts/check-wasm-freshness.sh --rebuild` is the
  local route (`make build-wasm` in an ailang checkout). Its version scan only
  matches `v0.x` stamps.

## Toolchain move to v0.35.2 — 8 September 2026

`.ailang-version` now pins **v0.35.2** (was v0.20.1). The whole repo type-checks
and boots on the current release; there is no longer a demo that only compiles
under an old compiler.

Verified against the downloaded **v0.35.2 release binary and WASM**, not a local
dev build:

| Suite | Result |
|---|---|
| `scripts/check_demos.sh` | **32/32** (was 23/32 on v0.35.2 before this work) |
| Browser routes (`scripts/smoke`) | **21/21** on v0.35.2 WASM |
| Discord offline integration | 4/4 suites |
| LinkedIn | 18/18 pure tests, 58/58 rubric assertions |
| Website Builder portal | 118/118 (43 server + 75 preview) |
| WASM wrapper regression | 8/8 |

What had to change, and why:

- **A spurious `! {FS}` on `linkedinIsHashtagLine` was removed.** It was added on
  5 Sep to satisfy v0.20.1, which inferred an effect for a pure `find` call. The
  function is pure string matching; v0.35 types it correctly, and the annotation
  propagated a phantom `FS` up the call chain.
- **Genuine missing effects were declared** on `test_sse`, `bigquery_demo`,
  `trusted_analytics_demo` and `handleSearchNotes` (which reaches `getEnvOr`),
  and `Env` propagated through ambient's `handleToolCall`/`handleJsonMessage`/
  `handleEvent`.
- **`jnum` takes a float.** Four `jnum(code)` sites on WebSocket close codes
  became `jnum(intToFloat(code))`, matching the idiom already used elsewhere in
  the same files.
- **`connect` returns `Result[StreamConn, StreamErrorKind]`.**
  `streaming/test_stream_basic.ail` was a suite asserting that `Ok(StreamConn)`
  auto-unwrapped; it was rewritten to match on the Result at every call site.
- **`exec`'s `Result` may no longer be dropped** as a function's tail
  expression; ambient's cleanup `exec("rm", ...)` now matches explicitly.
- **`co-presenter/` was renamed `co_presenter/`** so the directory matches its
  `module co_presenter/co_presenter` declaration (MOD010). The published URL
  stays `/co-presenter/` — `serve.sh` and the deploy workflow map source to site
  path explicitly.
- **The WASM type-check budget is raised to 15s by the host.** v0.35 enforces a
  2s *wall-clock* budget per module, which the larger modules (docparse's
  `tex_parser`, `ambient_browser`, `co_presenter`) exceed on slower machines.
  Both shared loaders now call `ailangSetTypeCheckBudget` when it exists. It is
  set in the demo loaders rather than in `wasm/ailang-repl.js`, because CI
  overwrites that vendored file from the release tarball on every deploy.

### Known gap: two compilers, one repo

`leak_lab/wasm/` is gitignored and built by `leak_lab/build.sh` from its own Go
module pinned to **v0.35.0**, so the leak lab route fails a local smoke run
until that script has been run once. Everything else runs the shared
`wasm/ailang.wasm` at **v0.35.2**.

That split is deliberate, not neglect. In v0.35.2 `types.CheckModuleIFC` has one
production call site — `internal/pipeline/pipeline_module_compile.go:235`, the
CLI path. The browser path (`ailangLoadModule` → `WasmREPL.LoadModule` →
`internal/repl/module_registry_load.go`) never calls it, so the shared WASM
accepts modules the CLI rejects and publishes their exports. Loading
`leak_lab/examples/direct.ail` through the v0.35.2 release WASM returns
`success: true`; `ailang check` on the same file reports an information-flow
violation. A lab about catching leaks cannot be built on a runtime that misses
them, so it ships its own checker.

**The intent is one AILANG install.** The fix is already written as
`leak_lab/upstream/repl-ifc.patch` (the gate plus a 129-line test) and filed
upstream as [ailang#1114](https://github.com/sunholo-data/ailang/issues/1114).
When it lands, `leak_lab/compiler/` can be deleted, the lab moves to the shared
runtime, and `.ailang-version` becomes the repo's single pin. Until then, do not
bump `leak_lab/compiler/go.mod` in isolation — its verdicts are the demo's
content, so any bump needs `go test ./...` and a leak lab smoke run.

## Leak lab addition

The showcase now includes **Can you make it leak?**, linked from the homepage
header, main navigation, featured section and README. The expanded local browser
suite passes **21/21** routes, including seven IFC scenarios and invalid-source
handling. Desktop/mobile layouts and failed-download recovery also pass. The lab
uses its own pinned v0.35.0 compiler; the existing demos retain v0.20.1.
See [the build and upstream fix notes](leak_lab/README.md).

## Original audit results

- **30/30** CLI checks pass using pinned AILANG **v0.20.1**, after installing the locked dependencies and repairing symlinks. No skips.
- **20/20** local browser routes pass using the **v0.20.1 release WASM**. Includes functional checks below.
- Website Builder: **118/118** server/preview tests pass; production Vite build succeeds (bundle-size warning remains).
- LinkedIn: **18/18** pure tests and **58/58** rubric assertions pass.
- WASM wrapper: **8/8** regression tests pass.
- Cognitive Commons CLI consensus exercise and ecommerce runtime contracts pass.

| Demo or page | Public findings | Locally verified after repairs | Not verified end-to-end |
|---|---|---|---|
| Hub, Document Intelligence, Streaming hub | Pages load | All three load without errors | Every outbound link |
| Document Extractor | Boots; obsolete nav script returns 404 | Invoice, contract, résumé demo data validated in AILANG; Clear All works | Live AI/schema detection, PDF extraction |
| DocParse | Boots; Slides PPTX preset contains three blank slides; obsolete nav 404 | All eight Office presets produce content, including merged tables, track changes and comments | AI PDF/image parsing |
| Z3 Verify | Boots, but Try It crashes on numeric results (`cleaned.match is not a function`); obsolete nav 404 | Runtime calls return clampPrice=250, taxRate=2100, roleWeight=100, roomCapacity=20 | Published static proof totals are not reproducible; see below |
| AI + Contracts | Static research page, not an interactive extraction app; obsolete nav 404 | Loads without errors | Independent reproduction of the cited research |
| Claude Chat | Boots | WASM readiness and page resources | Anthropic SSE response |
| Gemini Live | Boots | WASM readiness and page resources | Live audio and provider connection |
| Safe Agent | Boots | WASM readiness; CLI type-checks | Live tool calls and adversarial safety cases |
| Voice DocParse | Boots | WASM readiness; CLI type-checks | Voice conversation with documents |
| Ambient Assistant | Boots | WASM readiness; CLI type-checks | Microphone, screen sharing, live tools |
| Co-Presenter | Boots | WASM readiness; CLI module type-checks | Live audio/session controls |
| Cognitive Commons | Reports ready but logs errors importing unused std/dom and std/cognition | Clean boot; deterministic CLI consensus exercise | Live AI debate across multiple tabs |
| Website Builder | Portal loads | Portal loads, production build and 118 tests pass | Google sign-in, AI generation, Cloud build, publishing |
| Ecommerce / GA4 | Landing page has missing openapi-redoc.png | Both screenshots load; runtime contracts pass; entry points type-check | BigQuery, AI recommendations, separate React dashboard runtime |
| LinkedIn overview + three leaderboards | All four pages load; refresh workflow succeeds | Pages load; 76 assertions pass | Posting/OAuth flow; every generated sketch page |

Archived transcription, voice analytics and voice pipeline examples under `streaming/_archive/` are not current public demos and were not run. Marketing materials, benchmarks, and deliberate bug reproductions are not runnable showcase entries.

## Repairs in this checkout

1. Preserve typed numeric/boolean/object results in the shared WASM wrapper instead of calling string methods on them. Regression tests run in CI.
2. Remove unused std/dom and std/cognition imports from Cognitive Commons boot.
3. Include both ecommerce screenshots in the Pages artifact.
4. Replace the blank Slides PPTX preset with the existing content-bearing `pandoc_basic.pptx` (since replaced by our own `garden_slides.pptx`).
5. Remove obsolete nav.js references from the four document pages. Their navigation is already inline.
6. Replace 13 machine-specific absolute symlinks with relative links, and point eight stale Website Builder DocParse links at the vendored parser package. Local site assembly now keeps generated module links inside `_site` rather than rewriting the source links.
7. Propagate failed WASM parsing calls rather than silently returning a successful partial/empty document.
8. Expand browser coverage from 7 to 20 routes and add functional parsing, extraction, and verification checks. Stop ignoring nav.js failures. Missing CLI entries now fail instead of skipping; CI prints failure details and triggers on smoke-test changes.

## Deployment and automation

The [latest Pages deployment](https://github.com/sunholo-data/ailang-demos/actions/runs/33938043178), at 02:04 UTC on September 5, failed its LinkedIn type-check. Its browser/deploy stages did not run. The [17:01 UTC LinkedIn refresh](https://github.com/sunholo-data/ailang-demos/actions/runs/33979657301) succeeded; all three workflows are active. A successful refresh does not establish that refreshed content reached Pages.

Reproduced the remote failure in an isolated copy with v0.20.1:

```text
linkedin/services/linkedin_content_loader.ail
Function 'linkedinIsHashtagLine' uses effects not declared in signature
Missing effects: FS
```

Remote main removed the `FS` annotation. Restore this line when reconciling upstream (this checkout already has it):

```ailang
func linkedinIsHashtagLine(line: string) -> bool ! {FS} {
```

The comments workflow installs the latest compiler while Pages uses `.ailang-version`, creating a compatibility gap. Avoid changing the global pin without retesting the entire showcase.

## Static verification limit

With v0.20.1, Z3 installed, and recursive depth 10 for arithmetic:

| Module | Verified | Counterexamples | Solver errors |
|---|---:|---:|---:|
| Arithmetic | 8 | 3 | 0 |
| Billing | 12 | 2 | 0 |
| Access policy | 4 | 2 | 6 |
| Scheduling | 10 | 2 | 3 |
| Total | 34 | 9 | 9 |

The solver errors concern undeclared enum sorts/constructors in generated SMT (`Role`, `Action`, `Priority`). The installed v0.35.1 development compiler skips those same nine properties instead of proving them (34 verified, 9 counterexamples, 9 skipped). Intentional counterexamples are part of the demonstration. The browser displays prerecorded results claiming more proofs; its Try It contract text is informational, not a new Z3 proof. No compiler changes or upstream messages were made.

## Reproduction

Commands and scope: [scripts/README.md](scripts/README.md#showcase-regression-checks).

The initial system CLI was v0.35.1-dirty and several locked package versions were absent. Its initial failures are not evidence that the pinned public runtime is broken. Dependencies were restored using a temporary manifest copy so the repository lockfile remained unchanged. Browser tests used an isolated context with no API keys or existing login state; no messages, posts, builds, or sites were published.
