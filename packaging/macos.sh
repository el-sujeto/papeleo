#!/bin/bash
# Run after packaging/build.py with the same Developer ID environment.
set -euo pipefail
case "$(uname -m)" in
  x86_64) target=macOS-Intel ;;
  arm64) target=macOS-Apple-Silicon ;;
  *) exit 2 ;;
esac
app=dist/Paperwork.app
zip="Paperwork-$target.zip"
image="Paperwork-$target.dmg"
verify_publisher() {
  local detail
  codesign --verify --deep --strict "$1"
  detail=$(codesign -dv --verbose=4 "$1" 2>&1)
  grep -Fx "TeamIdentifier=$APPLE_TEAM_ID" <<< "$detail"
  grep -Fx "Authority=$PAPERWORK_MAC_IDENTITY" <<< "$detail"
}
notarize() {
  xcrun notarytool submit "$1" --keychain-profile "$PAPERWORK_NOTARY_PROFILE" --wait
  xcrun stapler staple "$2"
  xcrun stapler validate "$2"
}
case "${1:-test}" in
  signed)
    : "${APPLE_TEAM_ID:?}" "${PAPERWORK_MAC_IDENTITY:?}" "${PAPERWORK_NOTARY_PROFILE:?}"
    [[ "$PAPERWORK_MAC_IDENTITY" == "Developer ID Application: "* ]]
    verify_publisher "$app"
    verify_publisher "$app/Contents/MacOS/paperwork-cli"
    ditto -c -k --keepParent "$app" build/notary.zip
    notarize build/notary.zip "$app"
    spctl --assess --type execute --verbose "$app"
    ;;
  test) codesign --verify --deep --strict "$app" ;;
  *) exit 2 ;;
esac
python packaging/check_console.py "$app/Contents/MacOS/paperwork-cli"
ditto -c -k --keepParent "$app" "$zip"
mkdir build/disk
ditto "$app" build/disk/Paperwork.app
ln -s /Applications build/disk/Applications
hdiutil create -volname Paperwork -srcfolder build/disk -format UDZO "$image"
if [[ "${1:-test}" = signed ]]; then
  codesign --timestamp --sign "$PAPERWORK_MAC_IDENTITY" "$image"
  verify_publisher "$image"
  notarize "$image" "$image"
fi
hdiutil verify "$image"
hdiutil attach -nobrowse -readonly -mountpoint "$PWD/build/mounted" "$image"
test -L build/mounted/Applications
codesign --verify --deep --strict build/mounted/Paperwork.app
for delay in 1 2 4 8; do
  if hdiutil detach "$PWD/build/mounted"; then exit 0; fi
  sleep "$delay"
done
hdiutil detach "$PWD/build/mounted"
