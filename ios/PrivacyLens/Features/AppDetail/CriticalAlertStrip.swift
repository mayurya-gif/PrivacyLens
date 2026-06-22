import SwiftUI

struct CriticalAlertStrip: View {
    let signals: [ThreatSignal]

    private var displaySignals: [ThreatSignal] {
        Array(signals.prefix(3))
    }

    private var overflowCount: Int {
        max(0, signals.count - 3)
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            HStack(spacing: 8) {
                Image(systemName: "exclamationmark.triangle.fill")
                    .font(.system(size: 14))
                    .foregroundStyle(.white)
                Text("Critical privacy violations")
                    .font(.system(size: 13, weight: .semibold))
                    .foregroundStyle(.white)
                Spacer()
                if overflowCount > 0 {
                    Text("+\(overflowCount) more")
                        .font(.system(size: 11, weight: .medium))
                        .foregroundStyle(.white.opacity(0.8))
                }
            }
            .padding(.horizontal, DS.cardPadding)
            .padding(.top, DS.cardPadding)
            .padding(.bottom, 10)

            ForEach(displaySignals) { signal in
                Divider()
                    .background(.white.opacity(0.2))

                HStack(alignment: .top, spacing: 10) {
                    Circle()
                        .fill(.white.opacity(0.9))
                        .frame(width: 6, height: 6)
                        .padding(.top, 5)

                    VStack(alignment: .leading, spacing: 2) {
                        Text(signal.title)
                            .font(.system(size: 12, weight: .semibold))
                            .foregroundStyle(.white)
                        Text(signal.description)
                            .font(.system(size: 11))
                            .foregroundStyle(.white.opacity(0.85))
                            .lineSpacing(2)
                            .lineLimit(2)
                    }
                }
                .padding(.horizontal, DS.cardPadding)
                .padding(.vertical, 8)
            }

            Spacer().frame(height: DS.cardPadding)
        }
        .background(Color(hex: "#991B1B"))
        .clipShape(RoundedRectangle(cornerRadius: DS.cardRadius))
        .padding(.horizontal, DS.pagePadding)
    }
}
