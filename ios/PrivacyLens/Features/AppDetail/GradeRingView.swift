import SwiftUI

struct GradeRingView: View {
    let score: RiskScore
    let size: CGFloat

    private var ringWidth: CGFloat { max(size * 0.10, 3) }
    private var ringSpacing: CGFloat { size * 0.04 }

    var body: some View {
        ZStack {
            RingArc(progress: score.collectionScore, color: DS.collectionColor,
                    diameter: size, lineWidth: ringWidth)
            RingArc(progress: score.sharingScore, color: DS.sharingColor,
                    diameter: size - (ringWidth + ringSpacing) * 2,
                    lineWidth: ringWidth)
            RingArc(progress: score.consistencyScore, color: DS.consistencyColor,
                    diameter: size - (ringWidth + ringSpacing) * 4,
                    lineWidth: ringWidth)

            if size >= 80 {
                VStack(spacing: 0) {
                    Text(score.overallGrade)
                        .font(size >= 150 ? DS.gradeFont : .system(size: size * 0.35, weight: .bold))
                        .foregroundStyle(DS.gradeColor(score.overallGrade))
                    if size >= 150 {
                        Text("grade")
                            .font(DS.captionFont)
                            .foregroundStyle(.secondary)
                    }
                }
            } else {
                Text(score.overallGrade)
                    .font(.system(size: size * 0.28, weight: .bold))
                    .foregroundStyle(DS.gradeColor(score.overallGrade))
            }
        }
        .frame(width: size, height: size)
        .accessibilityLabel("Privacy grade \(score.overallGrade)")
    }
}

struct RingArc: View {
    let progress: Double
    let color: Color
    let diameter: CGFloat
    let lineWidth: CGFloat

    var body: some View {
        ZStack {
            Circle()
                .stroke(color.opacity(0.15), lineWidth: lineWidth)
                .frame(width: diameter, height: diameter)
            Circle()
                .trim(from: 0, to: min(max(progress, 0), 1))
                .stroke(color, style: StrokeStyle(lineWidth: lineWidth, lineCap: .round))
                .frame(width: diameter, height: diameter)
                .rotationEffect(.degrees(-90))
                .animation(.spring(duration: 0.8), value: progress)
        }
    }
}
