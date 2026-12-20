# Developer identity and distribution

**Current status** · Santiago Flores (el sujeto) is the developer credit. There are no enrolled signing identities for this project yet. Treat CI downloads as unsigned test builds, including Mac builds signed ad hoc for local execution. No new release draft is generated while signing is disabled.

The operating system displays the certificate holder’s verified name. It may differ from the credit. App signing authenticates a download. It does not sign a user’s PDFs.

## Getting set up

| Platform | What the developer needs | What Papeleo checks |
| --- | --- | --- |
| Debian | A developer-controlled [OpenPGP key](https://www.gnupg.org/gph/en/manual/c14.html), plus a public key and primary fingerprint published through a trusted channel | Detached signatures on the DEB and SHA-256 manifest, checked against the configured fingerprint |
| Windows | A trusted code-signing certificate available to [SignTool](https://learn.microsoft.com/en-us/windows/win32/seccrypto/signtool) in the signing user’s certificate store | Authenticode publisher thumbprint, trust and timestamp on both launchers, installer and uninstaller |
| macOS | [Developer ID Application](https://developer.apple.com/developer-id/) certificate and [notarization](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution) access | Developer ID identity, Apple team, nested code, notarization and stapled tickets for the app and disk image |
| iOS and iPadOS | [Apple Developer Program](https://developer.apple.com/programs/), a registered bundle identifier and configured Xcode distribution signing | The team on both the archive and exported IPA. [Native build instructions](../apps/ios/README.md#release-archive) |

A personal Mac is optional. GitHub-hosted Macs run the unsigned simulator checks. A configured Mac runner can be rented for signing. Never paste passwords, private keys or certificate exports into chat, Git, issues or logs.

### Debian first

Create the key on a machine you control with `gpg --full-generate-key`. Use a passphrase and keep an offline backup and revocation certificate. Inspect the primary fingerprint with `gpg --list-secret-keys --fingerprint`. Export only the public portion with `gpg --armor --export YOUR_FINGERPRINT > papeleo-public.asc`.

To sign just a reviewed Debian build on that machine, set `PAPERWORK_GPG_FINGERPRINT` to the complete uppercase primary fingerprint without spaces and run `bash packaging/sign-linux.sh dist/Papeleo-Debian-amd64.deb`. The output is a separate `.deb.asc` file. A local DEB install does not automatically verify that file.

To verify a future signed release, get the public key and check its fingerprint against the developer’s independently published fingerprint before importing it. Then run the applicable checks in the download directory.

```sh
gpg --show-keys --fingerprint papeleo-public.asc
# Continue only after matching the full fingerprint.
gpg --import papeleo-public.asc
gpg --verify Papeleo-Debian-amd64.deb.asc Papeleo-Debian-amd64.deb
gpg --verify SHA256SUMS.txt.asc SHA256SUMS.txt
sha256sum --check --ignore-missing SHA256SUMS.txt
```

Check the actual download has a matching entry and the signature belongs to the expected key. On Windows check **Properties → Digital Signatures** on Setup. On macOS keep Gatekeeper enabled and use `spctl --assess --type execute --verbose /Applications/Papeleo.app`.

## Public repository checklist

See the [owner review policy and GitHub rules](repository.md) for the controls to verify before launch.

- Review tracked files and all branches and tags for personal data, credentials, sample documents and third-party material. Also review GitHub releases, drafts, Actions logs and artifacts. A source scan cannot clear those separate downloads. Keep legacy binary releases private until distribution rights and source obligations have been checked.
- For a source-only launch, use `git archive --format=zip --prefix=papeleo/ -o papeleo-source.zip HEAD` from the reviewed commit. Inspect the archive and run the [local checks](architecture.md#local-checks) from a fresh extraction. Import only the extracted files into an empty repository. Preserve executable permissions on the shell scripts. Check the canonical URL in the README, metadata and update links before launch.
- Keep privileged runners and signing secrets in a separate private repository. Disconnect any existing privileged runners before a visibility change. A contributor can propose changes to workflow files, including their guards. Never run untrusted code on a signing machine.
- Set read-only default workflow permissions. Require approval for external workflows, protect the default branch and release tags, and review changes to dependencies and workflows. Enable secret scanning, push protection and private vulnerability reporting where available. Confirm that the [reporting instructions](../SECURITY.md) work from a contributor account.
- Test the public clone and source ZIP. Publish binaries only after checking signatures, offline notices, matching source availability and the full target-specific tests.

## Release automation

[Desktop downloads](../.github/workflows/desktop.yml) is manual. Pull requests run a separate read-only workflow without packaging or signing. The default **windows** option runs a single installer verification without uploading binaries. Choose **all** only when you need every installer. Build artifacts expire after one day. Apple simulator screenshots are opt-in. The Debian job builds on Bookworm, tests a real installation and removes it. No user PDFs or production keys are needed for testing.

### Publish an unsigned preview

1. Run **all** with signing off. Wait for every installer and the regression suite to pass. Check the source commit and run ID in GitHub Actions.
2. As owner, create a lightweight tag on that exact commit with `git push origin COMMIT_SHA:refs/tags/vVERSION-preview.RUN_ID`. Substitute the full tested SHA, package version and run ID. This is separate because a workflow token may lack permission to create a tag on a different commit.
3. Before the artifacts expire, dispatch **Desktop downloads** on the reviewed branch with **preview** and the successful run ID. Leave signing off. The job checks the owner, run, tag and packages, then drafts the four standalone installers with SHA-256 checksums.
If GitHub denies automated draft creation, create an empty prerelease draft for the same tag using [these notes](preview.md), replacing relative filenames with release download URLs. Dispatch **preview** again to attach the files.

4. Verify the source commit, all four filenames, checksums, license notices and unsigned warning before publishing as a prerelease. Update the README links to the published tag. Keep the signed release process separate.

### Keeping Actions within the free allowance

Use the [local test commands](architecture.md#local-checks) first. On a private repository, [standard hosted runners and artifact storage](https://docs.github.com/en/billing/concepts/product-billing/github-actions) use the owner's allowance. GitHub enforces billing limits. Keep the Actions budget at $0 with **Stop usage when budget limit is reached** enabled. A notification alone cannot cap charges. Check remaining usage before starting a run. If GitHub blocks a job, wait for the allowance to renew or run the checks on your own hardware. A workflow timeout limits duration, never the bill.

### Signing a release

Only the owner of a private, non-fork personal repository can start or rerun a signed build. Public copies can run the manual unsigned checks. For a public project, use a separate private release repository containing the reviewed source. The draft is created there. A maintainer must separately verify and publish approved files alongside the matching public source.

Review the source, dependencies, licenses and release notes. Configure the following once.

1. Restrict creation and updates of `v*` tags to release maintainers. Protect the GitHub environment `papeleo-signing` with tag restrictions and approvals. Use dedicated, disposable runners restricted to reviewed release workflows. Never allow PR code on signing machines. Keep keys in their native stores and out of the checkout.
2. Provide the labels and environment variables below. Use isolated Windows profiles since the installer test installs and removes Papeleo. Configure signing agents for authorized noninteractive use.
3. Set the **repository** variable `PAPERWORK_SIGN_RELEASES=true` only after all runners and controls are ready. Create a protected tag matching the version in `pyproject.toml`, such as `v0.4.0`. Dispatch the desktop workflow on that tag with target **all** and signing enabled. For example, run `gh workflow run desktop.yml --ref v0.4.0 -f target=all -f signed=true`. The workflow tests all four desktop targets, verifies the archives, signs the DEB and manifest, and prepares a **draft**. Missing credentials prevent completion. Inspect the signatures, license notices and source availability before publishing. Do not publish the superseded 0.2.1 draft.

| Release runner label | Required configuration |
| --- | --- |
| `papeleo-Windows-x64` | Windows SDK SignTool on PATH, Inno Setup 6 and `PAPERWORK_WINDOWS_THUMBPRINT` identifying the trusted certificate. SHA-256 is used for signatures and timestamps. |
| `papeleo-macOS-Apple-Silicon` and `papeleo-macOS-Intel` | Matching CPU, Xcode, `PAPERWORK_MAC_IDENTITY` holding the full Developer ID Application certificate name, `APPLE_TEAM_ID`, and `PAPERWORK_NOTARY_PROFILE` naming a notarytool keychain profile. |
| `papeleo-release-linux` | GitHub CLI, unzip, dpkg, GnuPG and `PAPERWORK_GPG_FINGERPRINT`. The private key remains under the developer's control. |

The iOS archive export is a separate step. Neither workflow submits to a store.

## Rights review before sharing

The optional credit reveals a single ordinary Spanish sentence. It uses no character names, artwork, voices, branding or additional dialogue. Avoid implying endorsement or highlighting the reference in store materials. Earlier tags can still contain the longer wording.

The [US Copyright Office](https://www.copyright.gov/circs/circ33.pdf) generally excludes short phrases from copyright. [Fair use](https://www.copyright.gov/fair-use/) depends on context and has no guaranteed word count. Quotation exceptions vary. [Spain’s Article 32.1](https://www.boe.es/buscar/act.php?id=BOE-A-1996-8930#a32) limits its quotation provision to teaching or research, and [Germany’s Section 51](https://www.gesetze-im-internet.de/englisch_urhg/englisch_urhg.html) looks at the purpose and extent of the quotation. The app does not rely on these exceptions.

Papeleo replaces the previous product name, which is also used by an [unrelated document manager](https://openpaper.work/). The Apple catalog search in Germany, Spain and the United States returned some longer titles using the word. No exact title match appeared in those results. This check is not trademark clearance. Assess [likelihood of confusion](https://www.uspto.gov/trademarks/search/likelihood-confusion) in the intended markets before store submission.

See [third-party licenses](licenses.md) for the replacement PDF engines and distribution notices. Earlier downloads use the old dependencies. Keep them out of new releases.

This checklist is a practical risk review. Get legal advice for the intended distribution model and jurisdictions.
