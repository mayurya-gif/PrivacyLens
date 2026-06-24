import SwiftUI

struct RecommendationsView: View {
    let recommendations: [AppRecommendation]
    var isPremium: Bool = true
    var onUpgrade: (() -> Void)?

    private var visibleRecommendations: [AppRecommendation] {
        isPremium ? recommendations : Array(recommendations.prefix(1))
    }

    var body: some View {
        CardSection(title: "What to do") {
            if recommendations.isEmpty {
                HStack {
                    Image(systemName: "checkmark.shield")
                        .foregroundStyle(Color(hex: "#34C759"))
                    Text("No immediate actions needed.")
                        .font(DS.captionFont)
                        .foregroundStyle(.secondary)
                }
                .padding(DS.cardPadding)
            } else {
                ForEach(visibleRecommendations) { rec in
                    RecommendationRow(rec: rec)
                    if rec.priority != visibleRecommendations.last?.priority {
                        Divider().padding(.leading, 48)
                    }
                }
                if !isPremium && recommendations.count > 1, let onUpgrade {
                    Button("See all \(recommendations.count) recommendations — Upgrade to Pro") {
                        onUpgrade()
                    }
                    .font(DS.captionFont.weight(.medium))
                    .foregroundStyle(Color(hex: "#007AFF"))
                    .padding(DS.cardPadding)
                }
            }
        }
    }
}

struct RecommendationRow: View {
    let rec: AppRecommendation

    var body: some View {
        HStack(alignment: .top, spacing: 12) {
            ZStack {
                RoundedRectangle(cornerRadius: 8)
                    .fill(actionColor.opacity(0.12))
                    .frame(width: 36, height: 36)
                Image(systemName: actionIcon)
                    .font(.system(size: 15))
                    .foregroundStyle(actionColor)
            }
            VStack(alignment: .leading, spacing: 4) {
                Text(rec.title)
                    .font(DS.bodyFont.weight(.medium))
                Text(rec.description)
                    .font(DS.captionFont)
                    .foregroundStyle(.secondary)
                    .lineSpacing(3)
                    .fixedSize(horizontal: false, vertical: true)

                if let alt = rec.alternativeApp {
                    HStack(spacing: 6) {
                        Image(systemName: "arrow.right.circle.fill")
                            .font(.system(size: 12))
                            .foregroundStyle(Color(hex: "#34C759"))
                        Text(alt.name)
                            .font(DS.captionFont.weight(.medium))
                            .foregroundStyle(Color(hex: "#007AFF"))
                        Text("— \(alt.reason)")
                            .font(DS.captionFont)
                            .foregroundStyle(.secondary)
                    }
                    .padding(.top, 2)
                }

                if let key = rec.settingsKey,
                   let url = PrivacySettingsLink.forDataType(key) {
                    Button("Open Settings") {
                        UIApplication.shared.open(url)
                    }
                    .font(DS.captionFont.weight(.medium))
                    .foregroundStyle(Color(hex: "#007AFF"))
                    .padding(.top, 2)
                }
            }
        }
        .padding(DS.cardPadding)
    }

    private var actionColor: Color {
        switch rec.actionType {
        case "delete_account": return Color(hex: "#FF3B30")
        case "revoke_permission": return Color(hex: "#FF9500")
        case "switch_app": return Color(hex: "#34C759")
        default: return Color(hex: "#007AFF")
        }
    }

    private var actionIcon: String {
        switch rec.actionType {
        case "delete_account": return "trash.fill"
        case "revoke_permission": return "hand.raised.slash.fill"
        case "switch_app": return "arrow.triangle.swap"
        case "opt_out": return "nosign"
        default: return "gear"
        }
    }
}
