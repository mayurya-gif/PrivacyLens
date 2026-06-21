import SwiftUI

struct ChangeTimelineView: View {
    let changes: [PolicyChange]

    var body: some View {
        CardSection(title: "Privacy history") {
            if changes.isEmpty {
                HStack {
                    Image(systemName: "clock.badge.checkmark")
                        .foregroundStyle(.secondary)
                    Text("No changes detected since we started monitoring.")
                        .font(DS.captionFont)
                        .foregroundStyle(.secondary)
                }
                .padding(DS.cardPadding)
            } else {
                ForEach(changes) { change in
                    ChangeRow(change: change)
                    if change.id != changes.last?.id {
                        Divider().padding(.leading, 48)
                    }
                }
            }
        }
    }
}

struct ChangeRow: View {
    let change: PolicyChange

    var body: some View {
        HStack(alignment: .top, spacing: 12) {
            VStack(spacing: 0) {
                Circle()
                    .fill(severityColor)
                    .frame(width: 10, height: 10)
                    .padding(.top, 5)
                Rectangle()
                    .fill(Color(.separator))
                    .frame(width: 1)
                    .opacity(0.4)
            }
            .frame(width: 24)

            VStack(alignment: .leading, spacing: 4) {
                Text(change.description)
                    .font(DS.captionFont)
                    .foregroundStyle(.primary)
                    .lineSpacing(3)
                Text(change.detectedAt.formatted(date: .abbreviated, time: .omitted))
                    .font(.system(size: 11))
                    .foregroundStyle(.tertiary)
            }
            .padding(.vertical, 8)
        }
        .padding(.horizontal, DS.cardPadding)
    }

    private var severityColor: Color {
        switch change.severity {
        case "critical": return Color(hex: "#FF3B30")
        case "high":     return Color(hex: "#FF9500")
        default:         return Color(hex: "#34C759")
        }
    }
}
