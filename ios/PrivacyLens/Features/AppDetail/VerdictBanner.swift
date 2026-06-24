import SwiftUI

struct VerdictBanner: View {
    let verdict: String
    let grade: String

    var body: some View {
        HStack(alignment: .top, spacing: 14) {
            Image(systemName: gradeIcon)
                .font(.system(size: 22))
                .foregroundStyle(DS.gradeColor(grade))
                .frame(width: 28)

            Text(verdict)
                .font(DS.bodyFont)
                .foregroundStyle(.primary)
                .lineSpacing(4)
                .fixedSize(horizontal: false, vertical: true)
        }
        .padding(DS.cardPadding)
        .background(
            DS.gradeColor(grade).opacity(0.08)
                .clipShape(RoundedRectangle(cornerRadius: DS.cardRadius))
        )
        .overlay(
            RoundedRectangle(cornerRadius: DS.cardRadius)
                .stroke(DS.gradeColor(grade).opacity(0.25), lineWidth: 0.5)
        )
        .padding(.horizontal, DS.pagePadding)
    }

    private var gradeIcon: String {
        switch grade {
        case "A": return "checkmark.shield.fill"
        case "B": return "shield.fill"
        case "C": return "exclamationmark.shield"
        case "D": return "exclamationmark.triangle.fill"
        default:  return "xmark.shield.fill"
        }
    }
}
