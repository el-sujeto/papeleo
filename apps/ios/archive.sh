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
plutil -lint "$app/Info.plist"
if [[ "${1:-preflight}" == signed ]]; then
  codesign --verify --deep --strict "$app"
  xcodebuild -exportArchive -archivePath "$PWD/build/Paperwork.xcarchive" \
    -exportPath "$PWD/build/TestFlight" -exportOptionsPlist ExportOptions.plist -allowProvisioningUpdates
fi
