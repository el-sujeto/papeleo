#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
xcodebuild -version
xcodegen generate
args=(-project Paperwork.xcodeproj -scheme Paperwork -configuration Debug -derivedDataPath DerivedData)
# Use an installed device from the newest runtime, regardless of runner image updates.
export DEVICE_FAMILY="${DEVICE_FAMILY:-iPhone}"
device=$(xcrun simctl list devices available -j | python3 -c '
import json,os,sys
devices=json.load(sys.stdin)["devices"]
for runtime in sorted((r for r in devices if ".iOS-" in r),reverse=True):
    matches=[d for d in devices[runtime] if d["name"].startswith(os.environ["DEVICE_FAMILY"])]
    if matches:
        print(matches[0]["udid"])
        break
else:
    sys.exit("Install an iOS Simulator runtime in Xcode.")
')
xcrun simctl boot "$device" || xcrun simctl bootstatus "$device" -b
xcodebuild "${args[@]}" -destination "generic/platform=iOS" CODE_SIGNING_ALLOWED=NO build -quiet
xcodebuild "${args[@]}" -destination "platform=iOS Simulator,id=$device,arch=$(uname -m)" \
  -parallel-testing-enabled NO -resultBundlePath "Tests-$(date +%s).xcresult" test -quiet
