// Features/Home/PrivacyProgressCard.swift
// Privacy improvement score and streak.
// Phase 24C — PrivacyLens

import SwiftUI

struct PrivacyProgress: Codable {
    let totalScore: Int
    let actionsCompleted: Int
    let currentStreakWeeks: Int
    let grade: String
    let nextMilestone: Int
    let plainEnglish: String
}

struct PrivacyProgressCard: View {
    let progress: PrivacyProgress

    private var fillFraction: Double {
        let prev = previousMilestone(progress.totalScore)
        let next = progress.nextMilestone
        let range = max(next - prev, 1)
        let current = progress.totalScore - prev
        return min(Double(current) / Double(range), 1.0)
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            HStack {
                VStack(alignment: .leading, spacing: 2) {
                    Text("Your privacy improvement")
                        .font(DS.captionFont)
                        .foregroundStyle(.secondary)
                    Text(progress.plainEnglish)
                        .font(DS.bodyFont.weight(.medium))
                        .lineSpacing(2)
                }
                Spacer()
                Text(progress.grade)
                    .font(.system(size: 28, weight: .bold))
                    .foregroundStyle(DS.gradeColor(progress.grade))
                    .frame(width: 44, height: 44)
                    .background(DS.gradeColor(progress.grade).opacity(0.1))
                    .clipShape(RoundedRectangle(cornerRadius: 10))
            }

            VStack(alignment: .leading, spacing: 4) {
                GeometryReader { geo in
                    ZStack(alignment: .leading) {
                        Capsule()
                            .fill(Color(.tertiarySystemFill))
                            .frame(height: 8)
                        Capsule()
                            .fill(DS.gradeColor(progress.grade))
                            .frame(width: geo.size.width * fillFraction, height: 8)
                            .animation(.spring(duration: 0.6), value: fillFraction)
                    }
                }
                .frame(height: 8)

                HStack {
                    Text("\(progress.totalScore) pts")
                        .font(.system(size: 10))
                        .foregroundStyle(.secondary)
                    Spacer()
                    Text("Next: \(progress.nextMilestone) pts")
                        .font(.system(size: 10))
                        .foregroundStyle(.secondary)
                }
            }

            HStack(spacing: 0) {
                statCell("\(progress.actionsCompleted)", "actions")
                Divider().frame(height: 28)
                statCell("\(progress.currentStreakWeeks)", "week streak")
                Divider().frame(height: 28)
                statCell(progress.grade, "privacy grade")
            }
        }
        .padding(DS.cardPadding)
        .background(Color(.secondarySystemGroupedBackground))
        .clipShape(RoundedRectangle(cornerRadius: DS.cardRadius))
        .padding(.horizontal, DS.pagePadding)
    }

    @ViewBuilder
    private func statCell(_ value: String, _ label: String) -> some View {
        VStack(spacing: 2) {
            Text(value)
                .font(.system(size: 16, weight: .semibold))
            Text(label)
                .font(.system(size: 10))
                .foregroundStyle(.secondary)
        }
        .frame(maxWidth: .infinity)
    }

    private func previousMilestone(_ score: Int) -> Int {
        for milestone in [500, 300, 150, 50].reversed() where score >= milestone {
            return milestone
        }
        return 0
    }
}
