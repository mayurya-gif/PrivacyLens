import SwiftUI

struct VaguenessScoreView: View {
    let score: VaguenessScore

    var body: some View {
        VStack(spacing: DS.cardSpacing) {
            clarityCard
            flaggedSentencesCard
            readingLevelCard
        }
    }

    private var clarityCard: some View {
        CardSection(title: "Policy clarity") {
            VStack(alignment: .leading, spacing: 0) {
                HStack(spacing: 16) {
                    ZStack {
                        Circle()
                            .stroke(Color(.tertiarySystemFill), lineWidth: 5)
                        Circle()
                            .trim(from: 0, to: score.overallScore / 100)
                            .stroke(
                                score.gradeColor,
                                style: StrokeStyle(lineWidth: 5, lineCap: .round)
                            )
                            .rotationEffect(.degrees(-90))
                            .animation(.spring(duration: 0.8), value: score.overallScore)
                        VStack(spacing: 0) {
                            Text(score.displayGrade)
                                .font(.system(size: 22, weight: .bold))
                                .foregroundStyle(score.gradeColor)
                            Text("\(Int(score.overallScore))")
                                .font(.system(size: 11))
                                .foregroundStyle(.secondary)
                        }
                    }
                    .frame(width: 64, height: 64)

                    VStack(alignment: .leading, spacing: 4) {
                        Text(score.plainEnglishGrade)
                            .font(DS.titleFont)
                        Text("Based on \(score.sentenceCount ?? 0) sentences · \(score.wordCount ?? 0) words")
                            .font(DS.captionFont)
                            .foregroundStyle(.secondary)
                    }
                }
                .padding(DS.cardPadding)

                Divider()

                VStack(spacing: 10) {
                    DensityRow(
                        label: "Hedging verbs",
                        sublabel: "may, might, could…",
                        value: score.modalityDensity ?? 0,
                        maxValue: 8,
                        color: Color(hex: "#FF3B30")
                    )
                    DensityRow(
                        label: "Vague conditions",
                        sublabel: "as appropriate, from time to time…",
                        value: score.conditionDensity ?? 0,
                        maxValue: 6,
                        color: Color(hex: "#FF9500")
                    )
                    DensityRow(
                        label: "Generalisations",
                        sublabel: "typically, generally, often…",
                        value: score.generalizationDensity ?? 0,
                        maxValue: 6,
                        color: Color(hex: "#FFD60A")
                    )
                    DensityRow(
                        label: "Specificity",
                        sublabel: "named companies, dates, legal refs",
                        value: score.specificityScore ?? 0,
                        maxValue: 100,
                        color: Color(hex: "#34C759"),
                        isPositive: true
                    )
                }
                .padding(DS.cardPadding)
            }
        }
    }

    private var flaggedSentencesCard: some View {
        CardSection(title: "Vague language — examples") {
            if score.flaggedSentences.isEmpty {
                HStack {
                    Image(systemName: "checkmark.circle.fill")
                        .foregroundStyle(Color(hex: "#34C759"))
                    Text("No notably vague sentences found.")
                        .font(DS.captionFont)
                        .foregroundStyle(.secondary)
                }
                .padding(DS.cardPadding)
            } else {
                VStack(spacing: 0) {
                    ForEach(score.flaggedSentences) { sentence in
                        FlaggedSentenceRow(sentence: sentence)
                        if sentence.id != score.flaggedSentences.last?.id {
                            Divider().padding(.leading, DS.cardPadding)
                        }
                    }
                }
            }
        }
    }

    private var readingLevelCard: some View {
        CardSection(title: "Policy readability") {
            HStack(spacing: 14) {
                Image(systemName: "text.book.closed")
                    .font(.system(size: 22))
                    .foregroundStyle(
                        (score.fleschKincaidGrade ?? 0) >= 14
                            ? Color(hex: "#FF3B30")
                            : Color(hex: "#FF9500")
                    )
                VStack(alignment: .leading, spacing: 3) {
                    Text(score.readingLevelDescription)
                        .font(DS.bodyFont.weight(.medium))
                    Text(
                        (score.fleschKincaidGrade ?? 0) >= 14
                        ? "The average user reads at Grade 8. This policy requires a college or law degree to fully understand."
                        : "This policy is more readable than average. Most users could understand it."
                    )
                    .font(DS.captionFont)
                    .foregroundStyle(.secondary)
                    .lineSpacing(3)
                }
            }
            .padding(DS.cardPadding)
        }
    }
}

struct DensityRow: View {
    let label: String
    let sublabel: String
    let value: Double
    let maxValue: Double
    let color: Color
    var isPositive: Bool = false

    private var fillFraction: Double {
        min(value / maxValue, 1.0)
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 4) {
            HStack {
                Text(label)
                    .font(DS.captionFont.weight(.medium))
                Spacer()
                Text(isPositive
                     ? "\(Int(value))/100"
                     : String(format: "%.1f per 100 words", value))
                    .font(DS.captionFont)
                    .foregroundStyle(.secondary)
            }
            GeometryReader { geo in
                ZStack(alignment: .leading) {
                    Capsule()
                        .fill(Color(.tertiarySystemFill))
                        .frame(height: 6)
                    Capsule()
                        .fill(color)
                        .frame(width: geo.size.width * fillFraction, height: 6)
                        .animation(.spring(duration: 0.6), value: fillFraction)
                }
            }
            .frame(height: 6)
            Text(sublabel)
                .font(.system(size: 10))
                .foregroundStyle(Color(.tertiaryLabel))
        }
    }
}

struct FlaggedSentenceRow: View {
    let sentence: FlaggedSentence
    @State private var expanded = false

    var body: some View {
        Button {
            withAnimation(.spring(duration: 0.25)) {
                expanded.toggle()
            }
        } label: {
            VStack(alignment: .leading, spacing: 6) {
                HStack(alignment: .top, spacing: 10) {
                    Text("\(Int(sentence.score))")
                        .font(.system(size: 12, weight: .semibold))
                        .foregroundStyle(.white)
                        .frame(width: 32, height: 22)
                        .background(sentence.scoreColor)
                        .clipShape(RoundedRectangle(cornerRadius: 5))

                    VStack(alignment: .leading, spacing: 3) {
                        if let explanation = sentence.explanation {
                            Text(explanation)
                                .font(DS.captionFont.weight(.medium))
                                .foregroundStyle(.primary)
                                .multilineTextAlignment(.leading)
                                .fixedSize(horizontal: false, vertical: true)
                        }

                        if sentence.isHighStakes {
                            Label("About data sharing",
                                  systemImage: "exclamationmark.triangle.fill")
                                .font(.system(size: 10, weight: .medium))
                                .foregroundStyle(Color(hex: "#FF3B30"))
                        }
                    }

                    Spacer()
                    Image(systemName: expanded ? "chevron.up" : "chevron.down")
                        .font(.system(size: 10, weight: .semibold))
                        .foregroundStyle(Color(.tertiaryLabel))
                }

                if expanded {
                    Text("\"\(sentence.text)\"")
                        .font(DS.captionFont)
                        .foregroundStyle(.secondary)
                        .lineSpacing(3)
                        .fixedSize(horizontal: false, vertical: true)
                        .padding(8)
                        .background(Color(.tertiarySystemFill))
                        .clipShape(RoundedRectangle(cornerRadius: 8))
                        .transition(.opacity.combined(with: .move(edge: .top)))
                }
            }
            .padding(DS.cardPadding)
        }
        .buttonStyle(.plain)
    }
}
