#!/bin/bash
# CI-only disposable key. Never sign a build with this fixture.
set -euo pipefail
export GNUPGHOME
GNUPGHOME=$(mktemp -d)
trap 'gpgconf --kill gpg-agent; rm -rf -- "$GNUPGHOME"' EXIT
file="$GNUPGHOME/fixture"
echo 'Example manifest' > "$file"
if PAPERWORK_GPG_FINGERPRINT='' bash packaging/sign-linux.sh "$file"; then exit 1; fi
if PAPERWORK_GPG_FINGERPRINT=deadbeef bash packaging/sign-linux.sh "$file"; then exit 1; fi
test ! -e "$file.asc"
gpg --batch --pinentry-mode loopback --passphrase '' --quick-generate-key 'CI FIXTURE ONLY <fixture@example.invalid>' ed25519 sign 1d
export PAPERWORK_GPG_FINGERPRINT
PAPERWORK_GPG_FINGERPRINT=$(gpg --with-colons --list-keys | awk -F: '$1=="fpr"{print $10;exit}')
bash packaging/sign-linux.sh "$file"
gpg --batch --verify "$file.asc" "$file"
echo tampered >>"$file"
if gpg --batch --verify "$file.asc" "$file"; then exit 1; fi
echo 'Signature and tamper checks passed'
