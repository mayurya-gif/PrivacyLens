import SwiftUI

struct HealthScoreCard: View {
    let health: HealthScore
    var isBlurred: Bool = false

    var body: some View {
        VStack(spacing: 0) {
            HStack(spacing: 20) {
                ZStack {
                    Circle()
                        .stroke(Color(.tertiarySystemFill), lineWidth: 6)
                    Circle()
                        .trim(from: 0, to: Double(health.score) / 100.0)
                        .stroke(DS.gradeColor(health.grade),
                                style: StrokeStyle(lineWidth: 6, lineCap: .round))
                        .rotationEffect(.degrees(-90))
                        .animation(.spring(duration: 0.8), value: health.score)
                    VStack(spacing: 0) {
                        Text("\(health.score)")
                            .font(.system(size: 28, weight: .bold))
                            .foregroundStyle(DS.gradeColor(health.grade))
                        Text("/ 100")
                            .font(.system(size: 11))
                            .foregroundStyle(.secondary)
                    }
                }
                .frame(width: 80, height: 80)

                VStack(alignment: .leading, spacing: 6) {
                    Text("Your privacy health")
                        .font(DS.captionFont)
                        .foregroundStyle(.secondary)
                    Text(health.topRisk)
                        .font(DS.bodyFont)
                        .fixedSize(horizontal: false, vertical: true)
                    Text("\(health.appsScanned) apps scanned")
                        .font(DS.captionFont)
                        .foregroundStyle(.secondary)
                }
            }
            .padding(DS.cardPadding)
            .blur(radius: isBlurred ? 6 : 0)

            Divider()

            HStack(alignment: .top, spacing: 10) {
                Image(systemName: "lightbulb")
                    .font(.system(size: 14))
                    .foregroundStyle(Color(hex: "#FF9500"))
                    .padding(.top, 1)
                Text(health.improvementTip)
                    .font(DS.captionFont)
                    .foregroundStyle(.secondary)
                    .lineSpacing(3)
                    .fixedSize(horizontal: false, vertical: true)
            }
            .padding(DS.cardPadding)
            .blur(radius: isBlurred ? 6 : 0)

            if isBlurred {
                Text("Upgrade to PrivacyLens Pro for your full privacy health score.")
                    .font(DS.captionFont.weight(.medium))
                    .foregroundStyle(Color(hex: "#007AFF"))
                    .padding(.bottom, DS.cardPadding)
            }
        }
        .background(Color(.secondarySystemGroupedBackground))
        .clipShape(RoundedRectangle(cornerRadius: DS.cardRadius))
        .padding(.horizontal, DS.pagePadding)
    }
}
