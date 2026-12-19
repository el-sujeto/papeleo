# How Papeleo shares document logic

Every app bundles [the same workflow module](../core/PaperworkCore.js). A local PDF library reads the inputs, the module plans the job, and an adapter executes the plan. There is no remote document service. Windows, macOS and Debian also share the entire desktop implementation.

| Concern | Where to make the change |
| --- | --- |
| Operation IDs, page order, rotations, output selection, validation and common render settings | [Portable core](../core/PaperworkCore.js) and [examples](../core/cases.json) |
| CLI, JSON manifests and MCP | [Job schema and file policy](../automation/paperwork/jobs.py), [console](../automation/paperwork/cli.py) and [stdio server](../automation/paperwork/agent.py) |
| Shared desktop and web controls | [Watermark editor](../static/watermark.js) and [thumbnail queue](../static/thumbnails.js) |
| Desktop transport, browser controls and startup | [Flask routes](../app.py), [UI](../static/), [packaging](../packaging/) |
| Desktop job execution | [Python API](../backend/engine.py), [QuickJS bridge](../backend/workflow.py), [pypdf edits](../backend/pdf.py), [PDFium rendering](../backend/render.py), [forms](../backend/forms.py), [Word reconstruction](../backend/word.py) and [external converters](../backend/converters.py) |
| iOS and iPadOS | [JavaScriptCore bridge](../apps/ios/Paperwork/Workflow.swift), [PDFKit and Vision](../apps/ios/Paperwork/DocumentEngine.swift), SwiftUI for controls and sharing |
| Standalone browser app | [PDF editing](../apps/web/src/pdf.js), [rendering and text](../apps/web/src/renderer.js), [UI](../apps/web/src/main.js) |

## One plan per job

The planner is ordinary ES2020 with no imports, I/O, DOM or platform detection. Only include page counts, original rotations, page references and the options required for planning. Keep PDF bytes, filenames, passwords and form values in the adapter. Both native bridges pass JSON as an argument to a bundled function. Never interpolate user input into JavaScript or download code at runtime.

For example, to combine a page from the second document with a rotated copy of the last page from the first, the host calls `PaperworkCore.plan` with this request.

```json
{
  "tool": "merge",
  "sources": [{"count": 2, "rotations": [0, 270]}, {"count": 1}],
  "selection": [
    {"source": 1, "index": 0},
    {"source": 0, "index": 1, "turns": 2}
  ]
}
```

The version 1 plan asks for a PDF composition. It emits the pages in selection order with absolute rotations of 0° and 90°. The second rotation includes the existing 270° plus two quarter turns. The adapter can copy these pages without rasterizing them.

- Source and page indices are zero-based. A single-document `range` uses one-based numbers such as `3,1-2,1`. Omit both selection and range for all pages.
- A plan allows up to 10,000 output pages. Image exports accept 1–600 DPI. Apps can offer fewer presets or enforce tighter memory limits. JPEG export quality is 0.95 and scan compression uses 0.75 at 120 DPI.
- Per-page outputs use names like `page-0001.png`. Desktop and web use the archive flag for ZIP downloads. Apple’s share sheet accepts several files directly.
- Python and Swift call `planJSON` and check the returned version. Change the version for an incompatible contract and update the bridges and fixtures together.

The core also validates watermark settings and calculates placement inside the visible rotated crop box. Each adapter measures its font locally. Desktop and native code pass per-page metrics for planning. The browser uses the same placement function with pdf-lib. Preview and export share the drawing path.

The two JavaScript interfaces share one thumbnail queue. It renders a single job at a time, keeps 64 recent images and releases the list on close. Desktop fetches covers or up to 12 pages per loopback request. The browser app releases each merge reader after its cover. SwiftUI uses a bounded thumbnail cache and keeps only the current preview document open in its thumbnail actor.

## What stays in each adapter

The supported tools depend on the libraries bundled with the app. A new rule applies to every adapter using that operation. A new PDF primitive still needs a compatible implementation in each engine that offers it.

| Capability | Windows, macOS and Debian | iPhone and iPad | Browser |
| --- | --- | --- | --- |
| Organize, merge, rotate, split, images, text | pypdf, ReportLab and Pillow | PDFKit and Image I/O | pdf-lib and PDF.js |
| Watermarks | ReportLab and pypdf | PDFKit and UIKit | pdf-lib and PDF.js |
| Compression | Lossless or resample embedded images | Rebuild scans | Rebuild scans |
| OCR | Searchable PDF via Tesseract | Text via Vision | Unavailable |
| Word | Editable or page images, DOCX import via LibreOffice | Unavailable | Text-only DOCX export |
| Forms | Fill and flatten | Unavailable | Fill and flatten |
| Passwords and metadata removal | pypdf | Unavailable | Unavailable |

## Make a change once

1. Reproduce the behavior in `core/cases.json`. Add shared policy to the planner. Keep labels and device controls in the user interface.
2. Reuse an existing action where possible. If a library needs a new primitive, add it to the relevant adapter and test the actual exported file. Expose a tool only where the adapter supports it.
3. Run the tests below. Use the manual workflows for platform checks. Public pull requests to `main` run lightweight Linux checks and dependency review. Releases still require rebuilding each distribution.

### Local checks

With the [desktop dependencies](guide.md) and Node 22 or later, run from the repository root.

```sh
node tests/core.test.cjs
python -m unittest discover -s tests
python smoke.py
npm --prefix apps/web ci --ignore-scripts --omit=optional
npm --prefix apps/web run build
npm --prefix apps/web test
```

The [Apple checks](../apps/ios/README.md) run the same examples through JavaScriptCore. Python runs them through QuickJS. Node checks both the direct call and the JSON bridge. The browser build copies the core, application code, pinned libraries, worker, fonts and licenses into `apps/web/dist/`. Deploy that output to the static host. Make all edits in this repository and rebuild to keep hosted assets in sync.

For a desktop integration you can call the engine directly, without starting Flask.

```python
from pathlib import Path
from backend.engine import execute

source = Path("input.pdf").read_bytes()
result = execute("order", [source], value="3,1-2")
Path("reordered.pdf").write_bytes(result.data)
```

Keep desktop jobs serialized within a process. For parallel execution use separate processes with their own PDF handles and JavaScript contexts.
