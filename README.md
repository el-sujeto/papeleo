# tools — Paperwork

A single-user local PDF toolbox. Run this on the computer where your files live.

## Setup

Use Python 3.12. Install LibreOffice for DOCX import and Tesseract with English data for OCR. Make sure `soffice` and `tesseract` are on PATH. On macOS, the LibreOffice executable is under /Applications/LibreOffice.app/Contents/MacOS. On Windows, look under C:\Program Files\LibreOffice\program.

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
- Split creates a ZIP of individual pages. Organize accepts ranges such as 4,1-2,7 to extract just those pages in that order. Drag thumbnails or use arrows for documents up to 100 pages. Rotate applies to every page.
- Try lossless compression first. Smaller resamples high-resolution images to 150 DPI. If compression increases size the original is returned.
- PNG and JPG render at 150, 300 or 600 DPI. Multiple pages download as a ZIP. Use 300 for print and 150 for smaller files. Higher DPI cannot restore missing scan detail.
- PDF to Word uses pdf2docx for editable reconstruction. Check tables, columns, fonts and page breaks. For visual fidelity choose Appearance, which embeds 240 DPI page images with no editable text. For scans, try OCR before editable conversion. DOCX to PDF uses LibreOffice. Install the original fonts for closer layout.
- OCR rebuilds pages as 300 DPI scans with searchable English text. This replaces vector content, annotations and fields. Extract text reads existing text layers.
- Fill supports standard AcroForm text fields, checkboxes and single choices. It does not create fields or handle XFA. Flatten makes annotations and fields permanent. Watermarks use a built-in Latin font. Page numbers appear bottom center.
- Protect uses AES-256. Unlock requires a valid password. Clearing document properties and XMP does not redact page contents or remove all hidden data. Editing can invalidate digital signatures. Keep originals.

## Privacy and limits

Installation downloads dependencies. The interface uses local assets and posts to the loopback server only. No account, analytics, remote conversion API or document database. Keep the server on loopback. Other local processes can reach it. Temporary uploads and conversion files can touch disk. Normal cleanup is not secure erasure. Downloads remain on disk. Use trusted files and up-to-date software. External converters are not sandboxed and documents may contain external references. Disconnect networking for strict offline use.

Jobs run one at a time with a 200 MiB request cap. Large or high-DPI conversions can consume much more RAM. Closing the dialog discards the result but does not stop a running job.

Review dependency licenses before distribution, including PyMuPDF's AGPL/commercial licensing.
