// Features/AppDetail/GradeChangeDiffView.swift
// Shows before/after grade comparison when a grade moved.
// Phase 23C — PrivacyLens

import SwiftUI

struct GradeDiff: Codable {
    let hasDiff: Bool
    let direction: String?
    let oldGrade: String?
    let newGrade: String?
    let oldModel: String?
    let newModel: String?
    let overrideApplied: Bool?
    let overrideReason: String?
    let arcChanges: [ArcChange]?
    let plainEnglish: String?
}

struct ArcChange: Codable, Identifiable {
    let arc: String
    let label: String
    let oldScore: Int
    let newScore: Int
    let delta: Int
    var id: String { arc }
}

struct GradeChangeDiffView: View {
    let diff: GradeDiff
    let onDismiss: () -> Void

    var body: some View {
        if diff.hasDiff,
           let old = diff.oldGrade,
           let new = diff.newGrade {
            content(old: old, new: new)
        }
    }

    private func content(old: String, new: String) -> some View {
        VStack(alignment: .leading, spacing: 12) {
            HStack {
                Image(systemName: "arrow.triangle.2.circlepath.circle.fill")
                    .font(.system(size: 15))
                    .foregroundStyle(headerColor)
                Text("Grade updated — \(diff.newModel ?? "v2.0") scoring")
                    .font(DS.captionFont.weight(.semibold))
                Spacer()
                Button(action: onDismiss) {
                    Image(systemName: "xmark")
                        .font(.system(size: 11, weight: .semibold))
                        .foregroundStyle(Color(.tertiaryLabel))
                }
            }

            HStack(spacing: 0) {
                gradeBox(old, label: "Before (\(diff.oldModel ?? "v1.0"))")
                Image(systemName: "arrow.right")
                    .font(.system(size: 14))
                    .foregroundStyle(.secondary)
                    .padding(.horizontal, 12)
                gradeBox(new, label: "Now (\(diff.newModel ?? "v2.0"))")
            }

            if let explanation = diff.plainEnglish {
                Text(explanation)
                    .font(DS.captionFont)
                    .foregroundStyle(.secondary)
                    .lineSpacing(3)
            }

            if let changes = diff.arcChanges, !changes.isEmpty {
                VStack(spacing: 5) {
                    ForEach(changes) { change in
                        HStack(spacing: 8) {
                            Text(change.label)
                                .font(.system(size: 11))
                                .foregroundStyle(.secondary)
                                .frame(width: 130, alignment: .leading)
                            Text("\(change.oldScore)")
                                .font(DS.monoFont)
                                .foregroundStyle(.secondary)
                            Image(systemName: change.delta > 0
                                  ? "arrow.up" : "arrow.down")
                                .font(.system(size: 9, weight: .semibold))
                                .foregroundStyle(
                                    change.delta > 0
                                        ? Color(hex: "#34C759")
                                        : Color(hex: "#FF3B30")
                                )
                            Text("\(change.newScore)")
                                .font(DS.monoFont.weight(.medium))
                        }
                    }
                }
                .padding(.vertical, 4)
            }

            HStack {
                Link("What changed in scoring v2.0? →",
                     destination: URL(
                         string: "https://privacylens.app/methodology#changelog"
                     )!)
                    .font(.system(size: 11))
                    .foregroundStyle(Color(hex: "#007AFF"))
                Spacer()
            }
        }
        .padding(DS.cardPadding)
        .background(
            headerColor.opacity(0.07)
                .clipShape(RoundedRectangle(cornerRadius: DS.cardRadius))
        )
        .overlay(
            RoundedRectangle(cornerRadius: DS.cardRadius)
                .stroke(headerColor.opacity(0.2), lineWidth: 0.5)
        )
        .padding(.horizontal, DS.pagePadding)
    }

    @ViewBuilder
    private func gradeBox(_ grade: String, label: String) -> some View {
        VStack(spacing: 2) {
            Text(grade)
                .font(.system(size: 32, weight: .bold))
                .foregroundStyle(DS.gradeColor(grade))
            Text(label)
                .font(.system(size: 10))
                .foregroundStyle(.secondary)
        }
        .frame(width: 80)
    }

    private var headerColor: Color {
        switch diff.direction {
        case "worsened": return Color(hex: "#FF3B30")
        case "improved": return Color(hex: "#34C759")
        default:         return Color(hex: "#007AFF")
        }
    }
}

struct DataFreshnessView: View {
    let computedAt: Date?

    private var daysAgo: Int {
        guard let date = computedAt else { return -1 }
        return Calendar.current.dateComponents(
            [.day], from: date, to: Date()
        ).day ?? 0
    }

    private var freshnessColor: Color {
        daysAgo < 30 ? Color(hex: "#34C759") :
        daysAgo < 90 ? Color(hex: "#FF9500") :
                       Color(hex: "#FF3B30")
    }

    private var freshnessLabel: String {
        daysAgo < 0   ? "Unknown" :
        daysAgo == 0  ? "Updated today" :
        daysAgo == 1  ? "Updated yesterday" :
        daysAgo < 30  ? "Updated \(daysAgo) days ago" :
        daysAgo < 90  ? "Updated \(daysAgo / 30) months ago — refresh recommended" :
                        "Data is stale — please refresh"
    }

    var body: some View {
        HStack(spacing: 5) {
            Circle()
                .fill(freshnessColor)
                .frame(width: 7, height: 7)
            Text(freshnessLabel)
                .font(.system(size: 11))
                .foregroundStyle(.secondary)
        }
    }
}
