#!/bin/bash
# Detached signatures for the Debian package or the complete release manifest.
set -euo pipefail
fingerprint=${PAPERWORK_GPG_FINGERPRINT:?Set the full primary fingerprint of the developer signing key}
[[ "$fingerprint" =~ ^([A-F0-9]{40}|[A-F0-9]{64})$ ]] || exit 2
file=${1:?Supply the release file}
test -s "$file"
gpg --batch --local-user "$fingerprint" --armor --detach-sign --output "$file.asc" -- "$file"
status=$(gpg --batch --status-fd 1 --verify "$file.asc" "$file")
# VALIDSIG reports the signing subkey first and its primary key last.
awk -v key="$fingerprint" '
  $2 == "VALIDSIG" && $NF == key { valid=1 }
  $2 ~ /^(EXPSIG|EXPKEYSIG|REVKEYSIG|BADSIG|ERRSIG)$/ { bad=1 }
  END { exit !(valid && !bad) }
' <<< "$status"
