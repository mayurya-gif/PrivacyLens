import SwiftUI

struct GradeChangedBanner: View {
    let oldGrade: String
    let newGrade: String
    let reason: String?
    let onDismiss: () -> Void

    var body: some View {
        VStack(alignment: .leading, spacing: 10) {
            HStack {
                Image(systemName: "arrow.triangle.2.circlepath")
                    .font(.system(size: 14))
                    .foregroundStyle(Color(hex: "#FF9500"))
                Text("Scoring updated")
                    .font(.system(size: 13, weight: .semibold))
                Spacer()
                Button {
                    onDismiss()
                } label: {
                    Image(systemName: "xmark")
                        .font(.system(size: 11, weight: .semibold))
                        .foregroundStyle(Color(.tertiaryLabel))
                }
            }

            Text(
                "PrivacyLens updated its scoring model. This app's grade "
                + "changed from \(oldGrade) to \(newGrade)."
            )
            .font(DS.captionFont)
            .foregroundStyle(.primary)
            .lineSpacing(3)

            if let reason = reason {
                Text(reason)
                    .font(DS.captionFont)
                    .foregroundStyle(.secondary)
                    .lineSpacing(3)
            }
        }
        .padding(DS.cardPadding)
        .background(
            Color(hex: "#FF9500").opacity(0.08)
                .clipShape(RoundedRectangle(cornerRadius: DS.cardRadius))
        )
        .overlay(
            RoundedRectangle(cornerRadius: DS.cardRadius)
                .stroke(Color(hex: "#FF9500").opacity(0.2), lineWidth: 0.5)
        )
        .padding(.horizontal, DS.pagePadding)
    }
}
