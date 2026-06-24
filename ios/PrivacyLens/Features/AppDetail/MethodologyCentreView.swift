// Features/AppDetail/MethodologyCentreView.swift
// In-app methodology centre — no external web server required.
// Phase 23E — PrivacyLens

import SwiftUI

enum MethodologyFocus {
    case full
    case changelog
}

struct MethodologyCentreView: View {
    var focus: MethodologyFocus = .full

    var body: some View {
        ScrollViewReader { proxy in
            ScrollView {
                VStack(alignment: .leading, spacing: DS.sectionSpacing) {
                    headerSection
                    independenceSection
                    dataSourcesSection
                    scoringDimensionsSection
                    overrideRulesSection
                    limitationsSection
                    versionHistorySection
                        .id("changelog")
                }
                .padding(.horizontal, DS.pagePadding)
                .padding(.vertical, DS.sectionSpacing)
            }
            .onAppear {
                guard focus == .changelog else { return }
                DispatchQueue.main.asyncAfter(deadline: .now() + 0.25) {
                    withAnimation {
                        proxy.scrollTo("changelog", anchor: .top)
                    }
                }
            }
        }
        .navigationTitle("How we score apps")
        .navigationBarTitleDisplayMode(.inline)
        .background(Color(.systemGroupedBackground))
    }

    private var headerSection: some View {
        VStack(alignment: .leading, spacing: 8) {
            Text("PrivacyLens · Model v2.0")
                .font(DS.captionFont)
                .foregroundStyle(.secondary)
            Text("Every grade is produced from publicly available information developers disclose to Apple and their users. We do not access app code or intercept network traffic.")
                .font(DS.bodyFont)
                .foregroundStyle(.secondary)
                .lineSpacing(4)
        }
    }

    private var independenceSection: some View {
        VStack(alignment: .leading, spacing: 6) {
            Text("Independence")
                .font(DS.captionFont.weight(.semibold))
                .foregroundStyle(Color(hex: "#248A3D"))
            Text("PrivacyLens earns revenue from subscriptions and B2B API contracts. We accept no payment from app developers we grade.")
                .font(DS.captionFont)
                .foregroundStyle(Color(hex: "#248A3D"))
                .lineSpacing(3)
        }
        .padding(DS.cardPadding)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(Color(hex: "#34C759").opacity(0.1))
        .clipShape(RoundedRectangle(cornerRadius: DS.cardRadius))
    }

    private var dataSourcesSection: some View {
        VStack(alignment: .leading, spacing: 12) {
            sectionTitle("Our three data sources")
            sourceRow(
                num: "1",
                title: "App Store privacy nutrition label",
                detail: "Accessed via Apple's public iTunes Search API. We display declared data as-is."
            )
            sourceRow(
                num: "2",
                title: "Published privacy policy",
                detail: "Fetched from the URL the developer provided to Apple and analysed with automated language tools."
            )
            sourceRow(
                num: "3",
                title: "Public tracker databases",
                detail: "Cross-referenced against Exodus Privacy and DuckDuckGo Tracker Radar for known SDKs."
            )
        }
    }

    private var scoringDimensionsSection: some View {
        VStack(alignment: .leading, spacing: 12) {
            sectionTitle("Scoring dimensions")
            Text("Overall grade = weighted combination of three arcs (0–100 each).")
                .font(DS.captionFont)
                .foregroundStyle(.secondary)
            arcCard(
                title: "Data collection breadth",
                weight: "40%",
                color: DS.collectionColor,
                description: "Sensitive data types declared in the App Store nutrition label, weighted by sensitivity."
            )
            arcCard(
                title: "Third-party sharing",
                weight: "40%",
                color: DS.sharingColor,
                description: "Known advertising/tracking SDKs and named third-party data recipients."
            )
            arcCard(
                title: "Policy clarity",
                weight: "20%",
                color: DS.consistencyColor,
                description: "Vagueness analysis of the privacy policy (Reidenberg/Bhatia taxonomy)."
            )
        }
    }

    private var overrideRulesSection: some View {
        VStack(alignment: .leading, spacing: 12) {
            sectionTitle("Grade override rules")
            Text("Overrides can only lower a grade, never raise it.")
                .font(DS.captionFont)
                .foregroundStyle(.secondary)
            overrideCard(
                title: "Hard floor — Grade F",
                color: Color(hex: "#FF3B30"),
                signals: ["data_sold", "fingerprinting_sdk", "children_data", "label_policy_mismatch"],
                explanation: "Any one critical signal forces Grade F regardless of arc scores."
            )
            overrideCard(
                title: "Soft floor — Grade D",
                color: Color(hex: "#FF9500"),
                signals: ["no_deletion_mechanism", "coppa_risk", "indefinite_retention"],
                explanation: "Serious signals prevent a grade better than D."
            )
            overrideCard(
                title: "Warning cap — Grade C",
                color: Color(hex: "#FFD60A"),
                signals: ["Three or more HIGH-tier signals"],
                explanation: "Many serious signals cap the grade at C."
            )
        }
    }

    private var limitationsSection: some View {
        VStack(alignment: .leading, spacing: 8) {
            sectionTitle("Limitations")
            limitationRow("We score declared intent, not verified behaviour.")
            limitationRow("Assessments are independent analysis, not legal findings.")
            limitationRow("Data is refreshed approximately every 90 days.")
        }
        .padding(DS.cardPadding)
        .background(Color(hex: "#FF9500").opacity(0.08))
        .clipShape(RoundedRectangle(cornerRadius: DS.cardRadius))
    }

    private var versionHistorySection: some View {
        VStack(alignment: .leading, spacing: 12) {
            sectionTitle("Model version history")
            versionCard(
                version: "Model v2.0",
                date: "June 2026",
                bullets: [
                    "Added vagueness scoring engine",
                    "Arc 3 now measures policy clarity",
                    "Added grade override layer for critical signals",
                    "All apps re-scored; previous grades archived",
                ]
            )
            versionCard(
                version: "Model v1.0",
                date: "Initial release",
                bullets: [
                    "Three-arc scoring: collection, sharing, consistency",
                    "20-signal threat taxonomy",
                ]
            )
        }
    }

    private func sectionTitle(_ text: String) -> some View {
        Text(text)
            .font(DS.titleFont)
    }

    private func sourceRow(num: String, title: String, detail: String) -> some View {
        HStack(alignment: .top, spacing: 12) {
            Text(num)
                .font(DS.monoFont)
                .foregroundStyle(.tertiary)
                .frame(width: 16)
            VStack(alignment: .leading, spacing: 4) {
                Text(title)
                    .font(DS.captionFont.weight(.medium))
                Text(detail)
                    .font(DS.captionFont)
                    .foregroundStyle(.secondary)
                    .lineSpacing(2)
            }
        }
        .padding(DS.cardPadding)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(Color(.secondarySystemGroupedBackground))
        .clipShape(RoundedRectangle(cornerRadius: DS.cardRadius))
    }

    private func arcCard(title: String, weight: String, color: Color, description: String) -> some View {
        VStack(alignment: .leading, spacing: 8) {
            HStack {
                Text(title)
                    .font(DS.captionFont.weight(.semibold))
                Spacer()
                Text("\(weight) weight")
                    .font(.system(size: 10, weight: .medium))
                    .foregroundStyle(.secondary)
                    .padding(.horizontal, 8)
                    .padding(.vertical, 3)
                    .background(Color(.tertiarySystemFill))
                    .clipShape(Capsule())
            }
            HStack(spacing: 8) {
                Circle().fill(color).frame(width: 8, height: 8)
                Text(description)
                    .font(DS.captionFont)
                    .foregroundStyle(.secondary)
                    .lineSpacing(2)
            }
        }
        .padding(DS.cardPadding)
        .background(Color(.secondarySystemGroupedBackground))
        .clipShape(RoundedRectangle(cornerRadius: DS.cardRadius))
    }

    private func overrideCard(
        title: String,
        color: Color,
        signals: [String],
        explanation: String
    ) -> some View {
        VStack(alignment: .leading, spacing: 8) {
            Text(title)
                .font(DS.captionFont.weight(.semibold))
                .foregroundStyle(color)
            Text(explanation)
                .font(DS.captionFont)
                .foregroundStyle(.secondary)
                .lineSpacing(2)
            ForEach(signals, id: \.self) { signal in
                Text(signal)
                    .font(.system(size: 10, design: .monospaced))
                    .foregroundStyle(.secondary)
                    .padding(.horizontal, 8)
                    .padding(.vertical, 4)
                    .frame(maxWidth: .infinity, alignment: .leading)
                    .background(Color(.tertiarySystemFill))
                    .clipShape(RoundedRectangle(cornerRadius: 6))
            }
        }
        .padding(DS.cardPadding)
        .background(Color(.secondarySystemGroupedBackground))
        .clipShape(RoundedRectangle(cornerRadius: DS.cardRadius))
    }

    private func limitationRow(_ text: String) -> some View {
        HStack(alignment: .top, spacing: 8) {
            Text("·")
                .foregroundStyle(Color(hex: "#FF9500"))
            Text(text)
                .font(DS.captionFont)
                .foregroundStyle(.secondary)
                .lineSpacing(2)
        }
    }

    private func versionCard(version: String, date: String, bullets: [String]) -> some View {
        VStack(alignment: .leading, spacing: 8) {
            HStack {
                Text(version)
                    .font(DS.captionFont.weight(.semibold))
                Spacer()
                Text(date)
                    .font(.system(size: 10))
                    .foregroundStyle(.tertiary)
            }
            ForEach(bullets, id: \.self) { bullet in
                Text("· \(bullet)")
                    .font(DS.captionFont)
                    .foregroundStyle(.secondary)
                    .lineSpacing(2)
            }
        }
        .padding(DS.cardPadding)
        .background(Color(.secondarySystemGroupedBackground))
        .clipShape(RoundedRectangle(cornerRadius: DS.cardRadius))
    }
}

/// Tappable label styled like a link — use inside NavigationLink.
struct MethodologyLinkLabel: View {
    let text: String
    var showChevron: Bool = false

    var body: some View {
        HStack(spacing: 4) {
            if showChevron {
                Image(systemName: "questionmark.circle")
                    .font(.system(size: 11))
            }
            Text(text)
                .font(.system(size: 11))
            if !showChevron {
                Image(systemName: "chevron.right")
                    .font(.system(size: 9, weight: .semibold))
            }
        }
        .foregroundStyle(Color(hex: "#007AFF"))
    }
}
