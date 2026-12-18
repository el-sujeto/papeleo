<p align="center"><img src="docs/logo.svg" width="58" alt=""></p>
<h1 align="center">Paperwork</h1>
<p align="center"><strong>19 PDF tools on your own computer</strong><br>
Merge scans, fill forms and convert documents without sending them to a conversion service.</p>
<p align="center"><a href="https://github.com/santiagoflores97/tools/releases/latest"><strong>Download for desktop</strong></a> · <a href="#first-launch">First launch</a> · <a href="apps/ios/README.md">iPhone and iPad</a> · <a href="docs/guide.md">Detailed guide</a></p>

![Paperwork desktop toolbox with search, filters and PDF tools](docs/toolbox.png)

## Choose your download

**iPhone and iPad** · [The native SwiftUI app](apps/ios/README.md) is in development for iOS 17 and later. It has ten workflows for organizing, converting and reading documents on device. [See the latest simulator checks](https://github.com/santiagoflores97/tools/actions/workflows/ios.yml). TestFlight distribution is pending Apple signing.

**Windows and macOS** · [Latest desktop release](https://github.com/santiagoflores97/tools/releases/latest)

You only need one ZIP. The desktop builds include Python, so you can skip the terminal, Git and package installation.

| Computer | Download | After downloading |
| --- | --- | --- |
| Windows · Intel or AMD 64-bit | [Windows x64](https://github.com/santiagoflores97/tools/releases/latest/download/Paperwork-Windows-x64.zip) | Right-click the ZIP, choose **Extract All**, then open **Paperwork.exe** inside the extracted folder. Keep the folder together. |
| Mac · M-series chip | [Mac with Apple silicon](https://github.com/santiagoflores97/tools/releases/latest/download/Paperwork-macOS-Apple-Silicon.zip) | Double-click the ZIP, drag **Paperwork** to **Applications**, then open it. |
| Mac · Intel processor | [Mac with Intel](https://github.com/santiagoflores97/tools/releases/latest/download/Paperwork-macOS-Intel.zip) | Double-click the ZIP, drag **Paperwork** to **Applications**, then open it. |

**Which Mac?** Open the Apple menu → **About This Mac**. Look for an Apple chip or an Intel processor. If you land on the release page, expand **Assets** and choose the matching Paperwork ZIP. The automatic *Source code* downloads are for developers.

## First launch

1. **Open Paperwork.** Your default browser opens a local address beginning with `127.0.0.1`. The app runs on your computer, even when Wi-Fi is off.
2. **Choose a tool.** Try **Organize PDF** with a copy of a document. Drag the thumbnails into order or type a range like `3,1-2`.
3. **Save the result.** The button at the bottom downloads a new file through your browser. Check your Downloads folder and keep the original.
4. **Select Quit** in the top bar when finished. If you close the tab instead, the app exits after about 30 minutes without a browser check-in. Reopen the app icon to start again.

> **First-release security notice**
> These builds have no verified publisher signature or Apple notarization. Windows or macOS may warn you or block launch. Only open a download you trust from this repository. On Mac, see [Apple’s guidance for opening an unverified app](https://support.apple.com/en-us/102445). Keep system security protections enabled. Checksums are included with the release.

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

Thumbnails are available for up to 100 pages. For longer documents, use page numbers and ranges.
</details>

### Getting better conversions

- **Need editable Word text?** Choose **Editable**. Review columns, tables, page breaks and fonts after conversion. For a scan, run OCR first.
- **Need the page to look the same?** Choose **Appearance**. Each page becomes a 240 DPI image in Word. Text in that image cannot be edited.
- **Printing a PDF as images?** Start with 300 DPI PNG. For smaller PDFs, try lossless compression before resampling images.

### Two optional extras

The other 17 tools work out of the box. Install these only if you need them, then quit and reopen Paperwork.

| Tool | Extra software |
| --- | --- |
| Word to PDF | [LibreOffice](https://www.libreoffice.org/download/download-libreoffice/). Install in the default location and use the original document fonts when possible. |
| Searchable scans | [Tesseract OCR](https://tesseract-ocr.github.io/tessdoc/Installation.html) with English data. On Mac, Paperwork recognizes standard Homebrew installations. |

### Privacy and limits

Paperwork serves its interface on loopback only. No account, telemetry or cloud conversion service is built in. Local temporary files and browser downloads can remain on disk. Use trusted documents, especially with external converters, and disconnect the network for strict offline work.

Allow up to 200 MiB per request, including form data. Large scans can use considerable memory. Editing can invalidate digital signatures. Clearing metadata does not redact sensitive content.

## Development

Windows, macOS, iOS, iPadOS and the [browser app](apps/web/) share a local workflow for page selection, rotation and exports. Each build bundles the core and its own PDF libraries. [See the architecture, platform differences and tests](docs/architecture.md).

[Run from source or build the app](docs/guide.md) · [Release history](https://github.com/santiagoflores97/tools/releases) · [Report a problem](https://github.com/santiagoflores97/tools/issues)

If reporting a problem, include your OS, Paperwork version and the tool you used. Leave private documents out of the report.
