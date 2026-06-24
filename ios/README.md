# PrivacyLens iOS

Native SwiftUI app for iOS 17+.

## Setup in Xcode

The Xcode project is generated from `project.yml` via [XcodeGen](https://github.com/yonaskolb/XcodeGen).

### Quick start

1. Install XcodeGen (once): `brew install xcodegen`
2. Generate the project:
   ```bash
   cd ios && xcodegen generate
   ```
3. Open **`ios/PrivacyLens.xcodeproj`** in Xcode.
4. Start the backend (required for search/analyze):
   ```bash
   npm run dev:ios
   ```
5. Select your **Signing Team** under **PrivacyLens target → Signing & Capabilities** (Personal Team works for device testing).
6. **Product → Run** (Simulator or a connected iPhone).

The scheme is preconfigured with:

- **StoreKit Configuration:** `PrivacyLens.storekit`
- **Environment variable:** `PRIVACYLENS_API_BASE_URL=http://localhost:8000`

For **device testing**, change the scheme env var to your Mac’s LAN IP (e.g. `http://192.168.1.42:8000`) and start the API bound to all interfaces:

```bash
npm run dev:api:device
```

Or on the iPhone: **Tools → Developer → API URL** (DEBUG builds only).

`Info.plist` already includes `NSAllowsLocalNetworking` for local dev HTTP.

### Regenerating after source changes

If you add/remove Swift files under `PrivacyLens/`, rerun `xcodegen generate` from `ios/`. XcodeGen picks up all `.swift` files in that folder automatically.

### Simulator launch errors ("preflight checks" / Busy)

This usually means the **simulator is stuck**, not that the app is broken. The app bundle is valid (it installs via `simctl`).

1. Reset the simulator:
   ```bash
   npm run ios:reset-simulator
   ```
2. In Xcode: **Product → Clean Build Folder** (⇧⌘K), then **Run** (⌘R)
3. If it still fails: **Debug → View Debugging** → disable view debugging overlays, then quit and reopen Xcode
4. Ensure **Signing & Capabilities → Team** is selected (Personal Team is fine)

The project disables debug dylib injection (`ENABLE_DEBUG_DYLIB = NO`) which can trigger preflight failures on iOS 26 simulators.

### Manual setup (legacy)

If you prefer not to use XcodeGen, you can still create a project manually: **File → New → Project → iOS App**, then drag in the `PrivacyLens/` source folder. Match bundle ID `com.privacylens.app`, deployment target iOS 17, and the settings above.

## Architecture

- `@Observable` view models (no Combine)
- SwiftData for watchlist + grade alerts
- StoreKit 2 freemium gate (`StoreKitManager`, `PaywallView`)
- Swift Charts for score history
- `APIClient` actor for async network calls
- `GradeRingView` — signature three-arc privacy grade visualization

## StoreKit setup

1. In Xcode: **Product → Scheme → Edit Scheme → Run → Options**
2. Set **StoreKit Configuration** to `PrivacyLens.storekit`
3. Product ID: `com.privacylens.pro.monthly` ($4.99/mo)

Free tier limits: 5 analyses/day, 5 watchlist apps. Pro unlocks unlimited usage + grade alerts.

## Key screens

| Screen | File |
|--------|------|
| Main tabs | `App/MainTabView.swift` |
| Watchlist | `Features/AppList/AppListView.swift` |
| Search | `Features/Search/SearchView.swift` |
| Detail | `Features/AppDetail/AppDetailView.swift` |
| Paywall | `Features/Premium/PaywallView.swift` |
| Alerts | `Features/Alerts/AlertsView.swift` |

## Disclaimer

Every detail screen includes: *"Based on publicly declared information. Actual data practices may differ."*
