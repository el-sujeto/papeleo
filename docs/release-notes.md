## Papeleo 0.4.0 · Local PDF editing and automation

Choose a file under **Assets**. Each installer includes the desktop app, command line, batch runner and optional local MCP server. No Python or Node setup is needed.

| Computer | Download | Install |
| --- | --- | --- |
| Windows x64 | `Papeleo-Windows-x64-Setup.exe` | Run the installer and open Papeleo from Start |
| Mac with Apple silicon | `Papeleo-macOS-Apple-Silicon.dmg` | Open the image and drag Papeleo to Applications |
| Intel Mac | `Papeleo-macOS-Intel.dmg` | Open the image and drag Papeleo to Applications |
| Debian 12/13 amd64 | `Papeleo-Debian-amd64.deb` | Open in a package installer or run `sudo apt install ./Papeleo-Debian-amd64.deb` |

Prefer a portable copy on Windows or Mac? Choose the matching ZIP and extract the entire folder. To update, quit Papeleo and its automation processes first. Run the new installer or replace the Mac app. The ZIPs and installers have SHA-256 checksums in `SHA256SUMS.txt`.

### What's new

- **Papeleo** is the new name. Update CLI aliases and MCP client paths to point to `papeleo-cli`.
- **PDF engine** uses pypdf, PDFium and ReportLab. The editable Word converter reconstructs styled text, ruled tables and standalone images. Check complex layouts before sharing.
- **Open-source licenses** are available from the footer without an internet connection.

- **Debian** includes the same 19 tools, plus `papeleo-cli`, JSON batch jobs and MCP. Open **Papeleo** from the applications menu.
- **Developer credit** appears in package metadata. Tap the footer credit to reveal a quiet Spanish reminder. Tap again to restore the credit.
- **Watermark PDF** shows your actual document. Try a color, change the angle and opacity, adjust the size and position, then step through pages before saving. Reset restores the defaults.
- **Small previews** show the first page of each input in Merge PDF and individual pages in Organize PDF. Longer documents load thumbnails in small groups.
- **Automation** supports all 19 desktop workflows from the command line and JSON batches. Local MCP clients can run 15 folder-restricted operations. [See commands and client setup](https://github.com/santiagoflores97/papeleo/blob/v0.4.0/docs/automation.md).
- **Local processing** uses the same page and export rules across desktop, browser and native Apple builds. No network connection is required to edit PDFs. The update link opens GitHub only when selected.

### Before installing

Check the publisher and [verify your download](https://github.com/santiagoflores97/papeleo/blob/v0.4.0/docs/distribution.md) before installation. Unsigned Actions artifacts are test builds. Use only a trusted download and keep system protections enabled. OCR requires Tesseract with English data. Word to PDF requires LibreOffice. Keep originals, since editing can invalidate digital signatures. This desktop release has no iOS installer.

[User guide](https://github.com/santiagoflores97/papeleo/blob/v0.4.0/docs/guide.md) · [Report a problem](https://github.com/santiagoflores97/papeleo/issues)

*Made by Santiago Flores (el sujeto)*
