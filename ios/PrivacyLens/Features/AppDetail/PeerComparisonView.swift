import SwiftUI

struct PeerComparisonView: View {
    let peer: PeerComparison

    var body: some View {
        CardSection(title: "How it compares") {
            VStack(alignment: .leading, spacing: 16) {
                VStack(alignment: .leading, spacing: 6) {
                    Text(peer.verdict)
                        .font(DS.captionFont)
                        .foregroundStyle(.primary)
                        .lineSpacing(3)

                    GeometryReader { geo in
                        ZStack(alignment: .leading) {
                            Capsule()
                                .fill(Color(.tertiarySystemFill))
                                .frame(height: 8)
                            Capsule()
                                .fill(percentileColor)
                                .frame(width: geo.size.width * peer.percentile, height: 8)
                                .animation(.spring(duration: 0.8), value: peer.percentile)
                        }
                    }
                    .frame(height: 8)

                    HStack {
                        Text("Worst")
                            .font(.system(size: 10))
                            .foregroundStyle(.tertiary)
                        Spacer()
                        Text("#\(peer.rank) of \(peer.total) \(peer.category) apps")
                            .font(.system(size: 11, weight: .medium))
                            .foregroundStyle(.secondary)
                        Spacer()
                        Text("Best")
                            .font(.system(size: 10))
                            .foregroundStyle(.tertiary)
                    }
                }
            }
            .padding(DS.cardPadding)
        }
    }

    private var percentileColor: Color {
        switch peer.percentile {
        case 0.8...: return Color(hex: "#34C759")
        case 0.6...: return Color(hex: "#30D158")
        case 0.4...: return Color(hex: "#FF9500")
        case 0.2...: return Color(hex: "#FF6B00")
        default:     return Color(hex: "#FF3B30")
        }
    }
}
