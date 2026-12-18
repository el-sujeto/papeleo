# Paperwork for iPhone and iPad

Native SwiftUI app for iOS and iPadOS 17 or later. Uses PDFKit, PhotosPicker, Image I/O and Vision. The app contains no web view, analytics, account requirement or network client.

**Development build.** The desktop installers and ZIPs in GitHub Releases run on Windows and Mac. The iOS app currently builds in GitHub Actions. Installing it on a physical iPhone requires Apple signing. There is no TestFlight invitation yet.

## On the iPhone simulator

<p>
  <img src="../../docs/ios/Toolbox.png" width="31%" alt="Paperwork toolbox on iPhone">
  <img src="../../docs/ios/Organizer.png" width="31%" alt="Three-page sample in the page organizer">
  <img src="../../docs/ios/Preview.png" width="31%" alt="Rotated first page in the native PDF viewer">
</p>

## Try it in Simulator

1. Open **Organize PDF** and choose **Try sample PDF** to load a three-page field journal. Or import your own PDF from Files.
2. Tap a page to zoom in, or use its rotate control. Choose **Edit** to drag pages into order or remove one.
3. Tap **Save PDF**, then **Save to Files** to keep a copy. To merge, choose **Merge PDFs** and select two files or use **Add files**.
4. For images, select items in order from Photos or Files. For scans, **Recognize text** uses Apple Vision to export a text file. It does not add a searchable layer to the PDF.

| Workflow | Output |
| --- | --- |
| Organize, merge, rotate | One PDF with the selected pages |
| Split | One PDF per page |
| Images to PDF | One document, one page per image |
| PDF to PNG or JPEG | One image per page at 96, 150 or 300 DPI |
| Extract text, recognize text | UTF-8 text file |
| Watermark PDF | Choose color, opacity, angle, size and position with a live page preview |
| Compress scans | Flattened 120 DPI PDF if the result is smaller |

To try a watermark, open **Watermark PDF** and choose **Try sample PDF**. Step through pages, adjust the sliders and share a new PDF. Tapping the page list shows the unmarked original. Export redraws the PDF, which may flatten interactive fields and remove links.

Use the [desktop version](../../README.md) for Word conversion, passwords, form editing and other desktop-only operations.

## Develop without a Mac

The [iOS workflow](https://github.com/santiagoflores97/tools/actions/workflows/ios.yml) runs on a GitHub-hosted Mac. Push changes under `apps/ios/` or `core/` to an `ios/` branch, open a pull request, or select **Run workflow**. The build generates the Xcode project, compiles for a generic physical device without signing, boots an installed iPhone or iPad simulator and runs unit and UI tests. Manual runs let you choose the device family. Open **Artifacts → Paperwork-iOS-tests** on the run page for screenshots and the Xcode result bundle. Artifacts expire after seven days. The bundle contains test results, not an installable app.

Use a checkout of the full repository. XcodeGen includes the [shared planner](../../docs/architecture.md) as an app resource and its examples in the test bundle. Apple’s JavaScriptCore executes the bundled planner locally. No Node installation is required to build the app.

With a Mac and Xcode, install XcodeGen, install an iOS Simulator runtime, then run `./check.sh` from this folder. Use `DEVICE_FAMILY=iPad ./check.sh` for the tablet checks. To develop interactively, run `xcodegen generate`, open `Paperwork.xcodeproj`, select an iPhone or iPad simulator and press Run. Project settings live in `project.yml`.

## Privacy and document limits

- Imported documents stay in memory while editing. The app never writes over a source file. Exports use temporary files with complete file protection. Closing the share sheet removes them. The next launch removes leftover exports from interrupted sessions.
- iCloud or other file providers may download inputs or synchronize saved copies. Choose local storage to keep files off those services. The share destination controls what happens to exported files.
- Keep your originals. Rebuilding pages can affect bookmarks, signatures and interactive forms. Encrypted PDFs must be unlocked first. Compression replaces pages with images, removing selectable text and interactive content.
- Image import respects EXIF orientation and limits the longest side to 5,000 pixels. Image export caps each render at 16 megapixels and 8,192 pixels per side. Try a lower DPI for oversized pages. Very large documents may exceed available device memory.
- Review OCR before relying on its output. Recognition accuracy depends on scan quality and supported languages.

## Before the first TestFlight build

The proposed bundle ID is `com.santiagoflores97.paperwork.ios`. Confirm it is available with the intended Apple Developer team. Register the app in App Store Connect and configure distribution signing through a protected CI environment. Keep certificates, provisioning profiles and App Store Connect credentials out of the repository. Validate Files, Photos, Vision, share sheet behavior and large documents on physical devices before release. Review privacy declarations and current App Store submission requirements.

### Release archive

The hosted Mac also runs `./archive.sh preflight` to build an unsigned Release archive and check that its executable, icon assets and shared workflow are present. On a protected Mac runner configured with Xcode signing access, set `APPLE_TEAM_ID` and a unique numeric `BUILD_NUMBER`, then run `./archive.sh signed`. The script verifies the team on the archive and the exported IPA in a fresh `build/TestFlight-*/` directory. Upload to App Store Connect is a separate step. Keep signing credentials in the protected environment.

Made by **el sujeto**
