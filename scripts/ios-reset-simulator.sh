#!/usr/bin/env bash
# Fix Xcode "Application failed preflight checks" / Busy on iOS Simulator.
set -euo pipefail

BUNDLE_ID="com.privacylens.app"
SIMULATOR_UDID="${1:-762EBEA5-0C63-45B4-8C28-5A76C9429BC0}"

echo "Stopping Simulator..."
osascript -e 'quit app "Simulator"' 2>/dev/null || true
killall Simulator 2>/dev/null || true
sleep 1

echo "Shutting down simulators..."
xcrun simctl shutdown all 2>/dev/null || true

if xcrun simctl list devices | grep -q "$SIMULATOR_UDID"; then
  echo "Uninstalling stale $BUNDLE_ID from $SIMULATOR_UDID..."
  xcrun simctl boot "$SIMULATOR_UDID" 2>/dev/null || true
  xcrun simctl uninstall "$SIMULATOR_UDID" "$BUNDLE_ID" 2>/dev/null || true
  echo "Erasing simulator $SIMULATOR_UDID..."
  xcrun simctl shutdown "$SIMULATOR_UDID" 2>/dev/null || true
  xcrun simctl erase "$SIMULATOR_UDID"
else
  echo "Simulator $SIMULATOR_UDID not found; skipping erase."
fi

echo ""
echo "Done. In Xcode:"
echo "  1. Product -> Clean Build Folder (Shift+Cmd+K)"
echo "  2. Select your simulator"
echo "  3. Product -> Run (Cmd+R)"
echo ""
echo "If it still fails: Debug -> View Debugging -> disable overlays, then restart Xcode."
