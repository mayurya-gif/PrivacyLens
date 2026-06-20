# PrivacyLens iOS

Native SwiftUI app for iOS 17+.

## Setup in Xcode

1. **File → New → Project → iOS App**
   - Product Name: `PrivacyLens`
   - Bundle ID: `com.yourname.privacylens`
   - Interface: SwiftUI
   - Language: Swift
   - Minimum deployment: iOS 17.0

2. Delete the default `ContentView.swift` and `PrivacyLensApp.swift` Xcode generates.

3. Drag the entire `PrivacyLens/` source folder into the Xcode project (Create groups, Copy items if needed).

4. **Build Settings → User-Defined** (or `.xcconfig`):
   ```
   PRIVACYLENS_API_BASE_URL = http://localhost:8000
   ```
   For device testing, use your machine's LAN IP instead of `localhost`.

5. **Info.plist** — add App Transport Security exception for local dev:
   ```xml
   <key>NSAppTransportSecurity</key>
   <dict>
     <key>NSAllowsLocalNetworking</key>
     <true/>
   </dict>
   ```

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
