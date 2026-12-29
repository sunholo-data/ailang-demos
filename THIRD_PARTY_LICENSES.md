# Files from other people

Our own code and text in this repository is under the [Apache License 2.0](LICENSE),
copyright Holosun ApS. **The files below are not ours and that licence does not cover them.**
They keep their own terms. If you find something missing here, or something of yours that
should not be here, please open an issue.

## Code, fonts and schemas

| Path | From | Licence |
|---|---|---|
| `wasm/wasm_exec.js` | The Go Authors | BSD-3-Clause, text below |
| `wasm/ailang.wasm` | AILANG (Holosun ApS), containing the Go runtime and Go libraries | Apache-2.0; Go parts BSD-3-Clause and others |
| `decisions/site/assets/brand/Montserrat-*.ttf` | The Montserrat.Git Project Authors | OFL-1.1, [text](decisions/site/assets/brand/OFL.txt) |
| `discord/tests/schemas/*.json` | [a2ui-project/a2ui](https://github.com/a2ui-project/a2ui) | Apache-2.0, [text](discord/tests/schemas/LICENSE) |
| icon paths in `website_builder/portal/src/components/SvgIcon.vue` | [Lucide](https://lucide.dev) | see Lucide's licence (ISC, some icons MIT) |
| `ecommerce/ui/public/vite.svg`, `ecommerce/ui/src/assets/react.svg` | Vite and React project logos | trademarks of their owners |

`invoice_processor_wasm/ailang/pkg/sunholo/` holds copies of our own registry packages
(Apache-2.0).

## Sample documents used as test input

`docparse/data/test_files/` and the copies in `invoice_processor_wasm/assets/` come from the
test suites of other projects, listed file by file in [docparse/DESIGN.md](docparse/DESIGN.md).
They keep the licence of the project they came from:

| Project | Licence |
|---|---|
| [Pandoc](https://github.com/jgm/pandoc) | GPL-2.0-or-later |
| [python-pptx](https://github.com/scanny/python-pptx) | MIT |
| [docx2python](https://github.com/ShayHill/docx2python) | MIT |
| [Unstructured](https://github.com/Unstructured-IO/unstructured) | Apache-2.0 |
| [XlsxWriter](https://github.com/jmcnamara/XlsxWriter) | BSD-2-Clause |

These documents are data that the programs read. No Pandoc code is included.

## Data

| Path | From | Licence |
|---|---|---|
| `prediction_workbook/data/penguins_raw.csv` | [palmerpenguins](https://github.com/allisonhorst/palmerpenguins) by Allison Horst, Alison Hill and Kristen Gorman; collected by Kristen Gorman and the Palmer Station LTER | CC0-1.0, [text](prediction_workbook/data/LICENSE-CC0.md) |

## Other people's words

| Path | What it is |
|---|---|
| `site/linkedin/topics/` | Pages that show text extracted from public websites. The quoted text belongs to those sites. |
| `linkedin/data/comments.json` and pages made from it | Comments written by LinkedIn users. They belong to their authors. |
| `streaming/project-livewire.pdf` | Material about Google's [Project Livewire](https://github.com/nickhobbs-at-google/project-livewire), which inspired the ambient assistant. Not ours to license. |

Product names and logos shown in screenshots belong to their owners.

## Go licence (BSD-3-Clause)

```text
Copyright 2009 The Go Authors.

Redistribution and use in source and binary forms, with or without
modification, are permitted provided that the following conditions are
met:

   * Redistributions of source code must retain the above copyright
notice, this list of conditions and the following disclaimer.
   * Redistributions in binary form must reproduce the above
copyright notice, this list of conditions and the following disclaimer
in the documentation and/or other materials provided with the
distribution.
   * Neither the name of Google LLC nor the names of its
contributors may be used to endorse or promote products derived from
this software without specific prior written permission.

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS
"AS IS" AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT
LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR
A PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT
OWNER OR CONTRIBUTORS BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL,
SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT
LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES; LOSS OF USE,
DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY
THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT
(INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
```
