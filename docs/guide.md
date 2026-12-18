# Paperwork user and developer guide

A single-user local PDF toolbox. Run this on the computer where your files live.

## Run from source

Use Python 3.12. After updating an existing checkout, reinstall the requirements to include QuickJS for the [shared workflow](architecture.md). Desktop users need no separate JavaScript installation. Install LibreOffice for DOCX import and Tesseract with English data for OCR. Paperwork checks PATH and common installation directories. On macOS, the LibreOffice executable is under /Applications/LibreOffice.app/Contents/MacOS. On Windows, look under C:\Program Files\LibreOffice\program.

From the extracted folder on macOS or Linux:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

On Windows in PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

Open http://127.0.0.1:8765 and keep the terminal open. Stop with Ctrl+C. For subsequent runs skip environment creation and installation. To test all operations with generated data, run smoke.py using the same interpreter with both external tools installed.

## Workflows

- Merge PDFs or combine PNG/JPEG files in list order. Use the arrows to rearrange files.
- Split creates a ZIP of individual pages. Organize accepts ranges such as 4,1-2,7 to extract just those pages in that order. Drag thumbnails or use arrows. The editor displays up to 48 items at a time and caches recent thumbnails. Merge shows the first page of each file. Rotate applies to every page.
- Try lossless compression first. Smaller resamples high-resolution images to 150 DPI. If compression increases size the original is returned.
- PNG and JPG render at 150, 300 or 600 DPI. Multiple pages download as a ZIP. Use 300 for print and 150 for smaller files. Higher DPI cannot restore missing scan detail.
- PDF to Word uses pdf2docx for editable reconstruction. Check tables, columns, fonts and page breaks. For visual fidelity choose Appearance, which embeds 240 DPI page images with no editable text. For scans, try OCR before editable conversion. DOCX to PDF uses LibreOffice. Install the original fonts for closer layout.
- OCR rebuilds pages as 300 DPI scans with searchable English text. This replaces vector content, annotations and fields. Extract text reads existing text layers.
- Fill supports standard AcroForm text fields, checkboxes and single choices. It does not create fields or handle XFA. Flatten makes annotations and fields permanent. Watermarks use a built-in Latin font and a live preview. Select color, opacity (1–100%), angle (−180° to 180°), maximum size (8–144 pt) and position. The label shrinks when needed to fit the page. Page numbers appear bottom center.
- Protect uses AES-256. Unlock requires a valid password. Clearing document properties and XMP does not redact page contents or remove all hidden data. Editing can invalidate digital signatures. Keep originals.

## Privacy and limits

Installation downloads dependencies. The interface uses local assets and posts to the loopback server only. No account, analytics, remote conversion API or document database. Keep the server on loopback. Other local processes can reach it. Temporary uploads and conversion files can touch disk. Normal cleanup is not secure erasure. Downloads remain on disk. Use trusted files and up-to-date software. External converters are not sandboxed and documents may contain external references. Disconnect networking for strict offline use.

Jobs run one at a time with a 200 MiB request cap and a limit of 10,000 selected pages per job. Large or high-DPI conversions can consume much more RAM. Closing the dialog discards the result but does not stop a running job.

Review dependency licenses before distribution, including PyMuPDF's AGPL/commercial licensing.

## Desktop builds

For a local build, use a fresh Python 3.12 environment on the target machine with the dependencies above. Run these commands from the repository root.

```sh
python -m pip install ".[mcp]" "pyinstaller>=6.15,<7"
python packaging/build.py
python packaging/check.py
```

The packaged test starts the executable with a fixed test port on loopback, uses generated documents to exercise its HTTP endpoints, and verifies shutdown. Install both external tools before running the full suite. Set the environment variable `PAPERWORK_CORE_ONLY=1` to skip LibreOffice and Tesseract. Normal launches use a free port selected by the OS.

The [desktop workflow](https://github.com/santiagoflores97/tools/actions/workflows/desktop.yml) builds on Windows x64, Apple silicon and Intel Macs. Each job tests its own packaged executable before archiving it. The [full regression suite](https://github.com/santiagoflores97/tools/actions/workflows/test.yml) runs on Linux with both optional tools installed. The tests cover the built-in conversions but cannot check OS trust prompts or visual fidelity on arbitrary documents.

Install the local Python package again after automation or engine changes before packaging, so the bundled console entry point has the current code. See [automation](automation.md) for standalone use.

For a new release, update [the release notes](release-notes.md) and push a new version tag such as `v0.2.0` from the reviewed commit. GitHub builds all three apps and runs the full regression suite. After every job passes, it tests each ZIP, checks for the Windows setup file and both Mac disk images, computes checksums and creates a draft with all six builds. Review the draft, then publish it from **Releases**. Manual workflow runs only build and test.

### Distribution options

- The Windows installer uses Inno Setup in per-user mode. For verified publisher identity, sign the executable and installer with an appropriate Authenticode certificate, timestamp both signatures and verify them before publishing checksums.
- The Mac workflow verifies the app’s local code signature and mounts each DMG to check it. Developer ID signing, hardened runtime, notarization and stapling require Apple signing credentials. The current images have no notarization.
- Homebrew Cask and WinGet distribution depend on stable, fetchable installer URLs and checksums. The current repository requires GitHub authentication. A public package index would need a separate decision about distributing builds, dependency licenses and signing. For now, GitHub Releases and a local pipx install are supported.

Made by **el sujeto**
