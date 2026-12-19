<p align="center"><img src="docs/logo.svg" width="58" alt=""></p>
<h1 align="center">Papeleo</h1>
<p align="center"><strong>19 PDF tools on your own computer</strong><br>
Merge scans, fill forms and convert documents without sending them to a conversion service.</p>
<p align="center"><a href="https://github.com/santiagoflores97/papeleo/releases"><strong>Release history</strong></a> · <a href="#first-launch">First launch</a> · <a href="apps/ios/README.md">iPhone and iPad</a> · <a href="docs/automation.md">CLI, batch and MCP</a> · <a href="docs/guide.md">Detailed guide</a></p>

![Papeleo desktop toolbox with search, filters and PDF tools](docs/toolbox.png)

## Choose your download

**Papeleo 0.4.0 is in testing.** Earlier releases carry the former name and use different PDF engines. [GitHub Releases](https://github.com/santiagoflores97/papeleo/releases) lists published versions and their available downloads. No developer-signed release is available yet. Repository collaborators can test unsigned builds under **[Desktop downloads](https://github.com/santiagoflores97/papeleo/actions/workflows/desktop.yml) → successful all-target run → Artifacts**. Sign in, download the matching artifact and extract it first.

| Computer | File in the v0.4.0 test build | Install |
| --- | --- | --- |
| Windows 64-bit | `Papeleo-Windows-x64-Setup.exe` | Run Setup and open **Papeleo** from Start |
| Mac with Apple silicon | `Papeleo-macOS-Apple-Silicon.dmg` | Open the image and drag **Papeleo** to **Applications** |
| Intel Mac | `Papeleo-macOS-Intel.dmg` | Open the image and drag **Papeleo** to **Applications** |
| Debian 12 or 13, Intel/AMD 64-bit | `Papeleo-Debian-amd64.deb` | Open with your graphical package installer, then launch **Papeleo** |

**Debian** · From a terminal in the download folder, you can also run `sudo apt install ./Papeleo-Debian-amd64.deb`. This installs the app, `papeleo-cli` and `papeleo-desktop`. A desktop browser is needed for the graphical interface. The CLI works without one. For OCR and Word import, run `sudo apt install tesseract-ocr tesseract-ocr-eng libreoffice-writer`. To uninstall, run `sudo apt remove papeleo`.

**Which Mac?** Open the Apple menu → **About This Mac**. Look for an Apple chip or an Intel processor.

**Portable ZIPs** · For Windows and Mac, extract the full archive for your platform and open Papeleo inside. Keep the folder together.

**iPhone and iPad** · [The native SwiftUI app](apps/ios/README.md) is in development for iOS 17 and later. It has eleven workflows, including live watermark previews. [See the latest simulator checks](https://github.com/santiagoflores97/papeleo/actions/workflows/ios.yml). TestFlight distribution is pending Apple signing.

<details>
<summary><strong>See the native watermark editor on iPhone and iPad</strong></summary>

<img src="docs/ios/Watermark.png" width="27%" alt="Watermark editor in the iPhone 17 Pro simulator">
<img src="docs/ios/iPad-Watermark.png" width="62%" alt="The iPad simulator showing a live Draft stamp, page selector and thumbnail list">

</details>

## First launch

1. **Open Papeleo.** Your default browser opens a local address beginning with `127.0.0.1`. The app runs on your computer, even when Wi-Fi is off.
2. **Choose a tool.** Try **Organize PDF** with a copy of a document. Drag the thumbnails into order or type a range like `3,1-2`.
3. **Save the result.** The button at the bottom downloads a new file through your browser. Check your Downloads folder and keep the original.
4. **Select Quit** in the top bar when finished. If you close the tab instead, the app exits after about 30 minutes without a browser check-in. Reopen the app icon to start again.

To check for a new build, use **Check for updates** at the bottom of the toolbox to compare the displayed version with GitHub. Quit the app and any automation processes. Install the new package or replace the Mac app. Papeleo makes no background update requests.

> **Security notice**
> These builds have no verified publisher signature or Apple notarization. Windows or macOS may warn you or block launch. Only open a download you trust from this repository. On Mac, see [Apple’s guidance for opening an unverified app](https://support.apple.com/en-us/102445). Keep system security protections enabled. See [signing and license status](docs/distribution.md) before distributing builds.

## What you can do

| | Tools |
| --- | --- |
| Organize | Merge · Split · Organize pages · Rotate |
| Optimize | Compress · OCR |
| Convert | PDF to Word · Word to PDF · PDF to PNG · PDF to JPG · Images to PDF · Extract text |
| Edit | Fill PDF forms · Watermark · Page numbers · Flatten |
| Security | Protect with a password · Unlock · Clear metadata |

<details>
<summary><strong>See the page organizer</strong></summary>

<img src="docs/organize.png" width="390" alt="The three pages of Atlas.pdf rearranged to 2, 1, 3">

<img src="docs/merge.png" width="390" alt="Merge PDF with a thumbnail for each input">

See a cover thumbnail for each PDF and a preview for each page. Longer lists show 48 items at a time. Use page ranges to jump across a long document.
</details>

### Preview a watermark

Open **Watermark PDF**, choose a document and step through the preview. Change the text, color, opacity, angle, size and position. Reset restores a centered **Draft** at 30% opacity and a 30° angle. Save to apply it to every page.

![Live watermark preview on the second page of an example document](docs/watermark.png)

### Automate repetitive work

The v0.4.0 test builds include a console launcher. Run all 19 operations in a terminal, chain them in a JSON batch, or connect an MCP client to a dedicated local folder. [See the automation guide and ready-to-copy configuration](docs/automation.md).

### Getting better conversions

- **Need editable Word text?** Choose **Editable**. Review columns, tables, page breaks and fonts after conversion. For a scan, run OCR first.
- **Need the page to look the same?** Choose **Appearance**. Each page becomes a 240 DPI image in Word. Text in that image cannot be edited.
- **Printing a PDF as images?** Start with 300 DPI PNG. For smaller PDFs, try lossless compression before resampling images.

### Two optional extras

The other 17 tools work out of the box. Install these only if you need them, then quit and reopen Papeleo.

| Tool | Extra software |
| --- | --- |
| Word to PDF | [LibreOffice](https://www.libreoffice.org/download/download-libreoffice/). Install in the default location and use the original document fonts when possible. |
| Searchable scans | [Tesseract OCR](https://tesseract-ocr.github.io/tessdoc/Installation.html) with English data. On Mac, Papeleo recognizes standard Homebrew installations. |

### Privacy and limits

Papeleo serves its interface on loopback only. No account, telemetry or cloud conversion service is built in. Local temporary files and browser downloads can remain on disk. Use trusted documents, especially with external converters, and disconnect the network for strict offline work.

Allow up to 200 MiB per request, including form data. Large scans can use considerable memory. Editing can invalidate digital signatures. Clearing metadata does not redact sensitive content.

## Licenses and builds

The desktop and web footers link to offline third-party notices. See [component licenses](docs/licenses.md) and [manual workflows and cost controls](docs/distribution.md#keeping-actions-within-the-free-allowance). If you used the previous command-line tools, update your launcher and MCP path using the [automation guide](docs/automation.md). The batch format is unchanged.

## Development

Windows, macOS, Debian, iOS, iPadOS and the [browser app](apps/web/) share a local workflow for page selection, rotation and exports. Each build bundles the core and its own PDF libraries. [See the architecture, platform differences and tests](docs/architecture.md).

[Run from source or build the app](docs/guide.md) · [Release history](https://github.com/santiagoflores97/papeleo/releases) · [Report a problem](https://github.com/santiagoflores97/papeleo/issues)

If reporting a problem, include your OS, Papeleo version and the tool you used. Leave private documents out of the report.

---

Made by **Santiago Flores (el sujeto)**
