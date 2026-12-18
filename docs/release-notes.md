## Paperwork · The first desktop release

Open your PDFs on your own computer. Paperwork includes **19 tools** and opens in your default browser. The desktop downloads include Python and the local web server.

### Pick one file under Assets

| Your computer | File | Getting started |
| --- | --- | --- |
| Windows x64 | `Paperwork-Windows-x64.zip` | Choose **Extract All** and open **Paperwork.exe**. Leave its folder intact. |
| Mac with an M-series chip | `Paperwork-macOS-Apple-Silicon.zip` | Unzip, move **Paperwork** to **Applications**, and open it. |
| Intel Mac | `Paperwork-macOS-Intel.zip` | Unzip, move **Paperwork** to **Applications**, and open it. |

On a Mac, check **Apple menu → About This Mac** to identify your chip. Skip the two *Source code* archives unless you plan to build the app.

### Try it

- Choose **Organize PDF**, drop in a document and drag the pages into order. Save a new copy with the button at the bottom.
- Convert a PDF to editable Word text, or preserve the layout with page images. Complex layouts can change during editable conversion.
- Click **Quit** to stop Paperwork. The browser address beginning with `127.0.0.1` belongs to your computer.

### Before you open it

- **17 tools are self-contained.** Word to PDF needs [LibreOffice](https://www.libreoffice.org/download/download-libreoffice/). OCR needs [Tesseract](https://tesseract-ocr.github.io/tessdoc/Installation.html) with English data.
- **No verified publisher signature or Apple notarization.** Your OS may warn or block launch. Only open builds you trust. See [Apple’s guidance](https://support.apple.com/en-us/102445). The included SHA256SUMS.txt lists the hashes of all three ZIPs.
- Keep your originals. PDF edits can invalidate signatures. The request limit is 200 MiB including form data.

[View screenshots and the user guide](https://github.com/santiagoflores97/tools#readme)
