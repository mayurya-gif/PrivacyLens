import SwiftUI

struct OverrideExplanationBanner: View {
    let reason: String

    var body: some View {
        HStack(alignment: .top, spacing: 12) {
            Image(systemName: "info.circle.fill")
                .font(.system(size: 16))
                .foregroundStyle(Color(hex: "#FF3B30"))
                .padding(.top, 1)

            VStack(alignment: .leading, spacing: 4) {
                Text("Why this grade?")
                    .font(.system(size: 13, weight: .semibold))
                Text(reason)
                    .font(DS.captionFont)
                    .foregroundStyle(.secondary)
                    .lineSpacing(3)
                    .fixedSize(horizontal: false, vertical: true)
            }
        }
        .padding(DS.cardPadding)
        .background(
            Color(hex: "#FF3B30").opacity(0.07)
                .clipShape(RoundedRectangle(cornerRadius: DS.cardRadius))
        )
        .overlay(
            RoundedRectangle(cornerRadius: DS.cardRadius)
                .stroke(Color(hex: "#FF3B30").opacity(0.2), lineWidth: 0.5)
        )
        .padding(.horizontal, DS.pagePadding)
    }
}
