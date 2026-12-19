# Developer identity and distribution

**Current status** · Santiago Flores (el sujeto) is the developer credit. There are no enrolled signing identities for this project yet. Treat CI downloads as unsigned test builds, including Mac builds signed ad hoc for local execution. No new release draft is generated while signing is disabled.

The operating system displays the certificate holder’s verified name. It may differ from the credit. App signing authenticates a download. It does not sign a user’s PDFs.

## Getting set up

| Platform | What the developer needs | What Paperwork checks |
| --- | --- | --- |
| Debian | A developer-controlled [OpenPGP key](https://www.gnupg.org/gph/en/manual/c14.html), plus a public key and primary fingerprint published through a trusted channel | Detached signatures on the DEB and SHA-256 manifest, checked against the configured fingerprint |
| Windows | A trusted code-signing certificate available to [SignTool](https://learn.microsoft.com/en-us/windows/win32/seccrypto/signtool) in the signing user’s certificate store | Authenticode publisher thumbprint, trust and timestamp on both launchers, installer and uninstaller |
| macOS | [Developer ID Application](https://developer.apple.com/developer-id/) certificate and [notarization](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution) access | Developer ID identity, Apple team, nested code, notarization and stapled tickets for the app and disk image |
| iOS and iPadOS | [Apple Developer Program](https://developer.apple.com/programs/), a registered bundle identifier and configured Xcode distribution signing | The team on both the archive and exported IPA. [Native build instructions](../apps/ios/README.md#release-archive) |

A personal Mac is optional. GitHub-hosted Macs run the unsigned simulator checks. A configured Mac runner can be rented for signing. Never paste passwords, private keys or certificate exports into chat, Git, issues or logs.

### Debian first

Create the key on a machine you control with `gpg --full-generate-key`. Use a passphrase and keep an offline backup and revocation certificate. Inspect the primary fingerprint with `gpg --list-secret-keys --fingerprint`. Export only the public portion with `gpg --armor --export YOUR_FINGERPRINT > paperwork-public.asc`.

To sign just a reviewed Debian build on that machine, set `PAPERWORK_GPG_FINGERPRINT` to the complete uppercase primary fingerprint without spaces and run `bash packaging/sign-linux.sh dist/Paperwork-Debian-amd64.deb`. The output is a separate `.deb.asc` file. A local DEB install does not automatically verify that file.

To verify a future signed release, get the public key and check its fingerprint against the developer’s independently published fingerprint before importing it. Then run the applicable checks in the download directory.

```sh
gpg --show-keys --fingerprint paperwork-public.asc
# Continue only after matching the full fingerprint.
gpg --import paperwork-public.asc
gpg --verify Paperwork-Debian-amd64.deb.asc Paperwork-Debian-amd64.deb
gpg --verify SHA256SUMS.txt.asc SHA256SUMS.txt
sha256sum --check --ignore-missing SHA256SUMS.txt
```

Check the actual download has a matching entry and the signature belongs to the expected key. On Windows check **Properties → Digital Signatures** on Setup. On macOS keep Gatekeeper enabled and use `spctl --assess --type execute --verbose /Applications/Paperwork.app`.

## Release automation

[Desktop downloads](../.github/workflows/desktop.yml) builds test packages on hosted runners for branch checks, pull requests and manual runs. The Debian job builds on Bookworm, tests a real installation and removes it. No user PDFs or production keys are needed for testing.

For the first signed release, review the source, dependencies, licenses and release notes. Configure the following once.

1. Restrict creation and updates of `v*` tags to release maintainers. Protect the GitHub environment `paperwork-signing` with tag restrictions and approvals. Use dedicated, disposable runners restricted to reviewed release workflows. Never allow PR code on signing machines. Keep keys in their native stores and out of the checkout.
2. Provide the labels and environment variables below. Use isolated Windows profiles since the installer test installs and removes Paperwork. Configure signing agents for authorized noninteractive use.
3. Set the **repository** variable `PAPERWORK_SIGN_RELEASES=true` only after all runners and controls are ready. Push a fresh tag matching the version in `pyproject.toml`, such as `v0.3.0`. The workflow tests all four desktop targets, verifies the archives, signs the DEB and manifest, and prepares a **draft**. Missing credentials prevent completion. Inspect the signatures, license notices and source availability before publishing. Do not publish the superseded 0.2.1 draft.

| Release runner label | Required configuration |
| --- | --- |
| `paperwork-Windows-x64` | Windows SDK SignTool on PATH, Inno Setup 6 and `PAPERWORK_WINDOWS_THUMBPRINT` identifying the trusted certificate. SHA-256 is used for signatures and timestamps. |
| `paperwork-macOS-Apple-Silicon` and `paperwork-macOS-Intel` | Matching CPU, Xcode, `PAPERWORK_MAC_IDENTITY` holding the full Developer ID Application certificate name, `APPLE_TEAM_ID`, and `PAPERWORK_NOTARY_PROFILE` naming a notarytool keychain profile. |
| `paperwork-release-linux` | GitHub CLI, unzip, dpkg, GnuPG and `PAPERWORK_GPG_FINGERPRINT`. The private key remains under the developer's control. |

The iOS archive export is a separate step. Neither workflow submits to a store.

## Rights review before sharing

The optional credit reveals a single ordinary Spanish sentence. It uses no character names, artwork, voices, branding or additional dialogue. Avoid implying endorsement or highlighting the reference in store materials. Earlier tags can still contain the longer wording.

The [US Copyright Office](https://www.copyright.gov/circs/circ33.pdf) generally excludes short phrases from copyright. [Fair use](https://www.copyright.gov/fair-use/) depends on context and has no guaranteed word count. Quotation exceptions vary. [Spain’s Article 32.1](https://www.boe.es/buscar/act.php?id=BOE-A-1996-8930#a32) limits its quotation provision to teaching or research, and [Germany’s Section 51](https://www.gesetze-im-internet.de/englisch_urhg/englisch_urhg.html) looks at the purpose and extent of the quotation. The app does not rely on these exceptions.

An [unrelated document manager](https://openpaper.work/) uses the Paperwork name on Debian. This package uses `paperwork-local` and distinct launchers to avoid file conflicts. Before public launch, check name availability and [likelihood of confusion](https://www.uspto.gov/trademarks/search/likelihood-confusion) in target markets. Package names alone do not clear a trademark.

The desktop and CLI builds bundle [PyMuPDF 1.26.6](https://pymupdf.readthedocs.io/en/latest/about.html) under AGPLv3 or a commercial license and [pdf2docx 0.5.8](https://pypi.org/project/pdf2docx/0.5.8/) under GPLv3. Review all bundled components and notices before distributing binaries. Plan the applicable license terms and corresponding source delivery, or secure suitable licenses or replacements for a closed-source release. A commercial PyMuPDF license alone does not resolve pdf2docx. The native Apple app uses PDFKit and the browser has a separate dependency set. Review each distribution separately.

This checklist is a practical risk review. Get legal advice for the intended distribution model and jurisdictions.
