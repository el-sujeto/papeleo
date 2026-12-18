## Paperwork 0.2.1 · Preview your watermark

Choose a file under **Assets**. Each installer includes the desktop app, command line, batch runner and optional local MCP server. No Python or Node setup is needed.

| Computer | Download | Install |
| --- | --- | --- |
| Windows x64 | `Paperwork-Windows-x64-Setup.exe` | Run the installer and open Paperwork from Start |
| Mac with Apple silicon | `Paperwork-macOS-Apple-Silicon.dmg` | Open the image and drag Paperwork to Applications |
| Intel Mac | `Paperwork-macOS-Intel.dmg` | Open the image and drag Paperwork to Applications |

Prefer a portable copy? Choose the matching ZIP and extract the entire folder. To update, quit Paperwork and its automation processes first. Run the new installer or replace the Mac app. The ZIPs and installers have SHA-256 checksums in `SHA256SUMS.txt`.

### What's new

- **Watermark PDF** shows your actual document. Try a color, change the angle and opacity, adjust the size and position, then step through pages before saving. Reset restores the defaults.
- **Small previews** show the first page of each input in Merge PDF and individual pages in Organize PDF. Longer documents load thumbnails in small groups.
- **Automation** supports all 19 desktop workflows from the command line and JSON batches. Local MCP clients can run 15 folder-restricted operations. [See commands and client setup](https://github.com/santiagoflores97/tools/blob/v0.2.1/docs/automation.md).
- **Local processing** uses the same page and export rules across desktop, browser and native Apple builds. No network connection is required to edit PDFs. The update link opens GitHub only when selected.

### Before installing

The builds have no verified publisher signature or Apple notarization. Your operating system may warn or block launch. Use only a trusted download and keep system protections enabled. OCR requires Tesseract with English data. Word to PDF requires LibreOffice. Keep originals, since editing can invalidate digital signatures. This desktop release has no iOS installer.

[User guide](https://github.com/santiagoflores97/tools/blob/v0.2.1/docs/guide.md) · [Report a problem](https://github.com/santiagoflores97/tools/issues)

*Made by el sujeto*
