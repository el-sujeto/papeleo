#!/bin/bash
# Prepare an archive only. Never submit to App Store Connect from a test job.
set -euo pipefail
cd "$(dirname "$0")"
xcodegen generate
args=(-project Paperwork.xcodeproj -scheme Paperwork -configuration Release
      -destination generic/platform=iOS -archivePath "$PWD/build/Paperwork.xcarchive")
case "${1:-preflight}" in
  preflight) args+=(CODE_SIGNING_ALLOWED=NO) ;;
  signed)
    : "${APPLE_TEAM_ID:?Supply your signing team on a configured Mac runner}"
    : "${BUILD_NUMBER:?Supply a unique App Store Connect build number}"
    [[ "$APPLE_TEAM_ID" =~ ^[A-Z0-9]{10}$ && "$BUILD_NUMBER" =~ ^[1-9][0-9]*$ ]] || exit 2
    args+=(DEVELOPMENT_TEAM="$APPLE_TEAM_ID" CURRENT_PROJECT_VERSION="$BUILD_NUMBER"
           CODE_SIGN_STYLE=Automatic -allowProvisioningUpdates)
    ;;
  *) echo "Use preflight or signed" >&2; exit 2 ;;
esac
xcodebuild "${args[@]}" archive -quiet
app=build/Paperwork.xcarchive/Products/Applications/Paperwork.app
test -x "$app/Paperwork"
test -s "$app/Assets.car"
cmp ../../core/PaperworkCore.js "$app/PaperworkCore.js"
cmp ../../LICENSE "$app/LICENSE"
plutil -lint "$app/Info.plist"
if [[ "${1:-preflight}" == signed ]]; then
  verify_team() {
    codesign --verify --deep --strict "$1"
    codesign -dv --verbose=4 "$1" 2>&1 | grep -Fx "TeamIdentifier=$APPLE_TEAM_ID"
  }
  verify_team "$app"
  output=$(mktemp -d "$PWD/build/TestFlight-XXXXXXXX")
  xcodebuild -exportArchive -archivePath "$PWD/build/Paperwork.xcarchive" \
    -exportPath "$output" -exportOptionsPlist ExportOptions.plist -allowProvisioningUpdates
  ipa=("$output"/*.ipa)
  test "${#ipa[@]}" = 1 && test -f "${ipa[0]}" || exit 1
  ditto -x -k "${ipa[0]}" "$output/verify"
  verify_team "$output/verify/Payload/Paperwork.app"
  echo "Verified ${ipa[0]}"
fi
