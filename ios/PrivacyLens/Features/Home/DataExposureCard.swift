// Features/Home/DataExposureCard.swift
// Prominent card showing total estimated data exposure.
// Phase 24B — PrivacyLens

import SwiftUI

struct DataExposure: Codable {
    let totalCompanies: Int
    let appsScanned: Int
    let appsSellingData: Int
    let topCompanies: [String]
    let plainEnglish: String
}

struct DataExposureCard: View {
    let exposure: DataExposure
    @State private var expanded = false

    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            HStack(spacing: 16) {
                VStack(spacing: 2) {
                    Text("\(exposure.totalCompanies)")
                        .font(.system(size: 44, weight: .bold))
                        .foregroundStyle(numberColor)
                    Text("companies")
                        .font(.system(size: 11))
                        .foregroundStyle(.secondary)
                }
                .frame(width: 90)

                VStack(alignment: .leading, spacing: 6) {
                    Text("Your data footprint")
                        .font(DS.titleFont)
                    Text(exposure.plainEnglish)
                        .font(DS.captionFont)
                        .foregroundStyle(.secondary)
                        .lineSpacing(3)
                        .fixedSize(horizontal: false, vertical: true)
                }

                Spacer()

                Button {
                    withAnimation(.spring(duration: 0.25)) { expanded.toggle() }
                } label: {
                    Image(systemName: expanded ? "chevron.up" : "chevron.down")
                        .font(.system(size: 11, weight: .semibold))
                        .foregroundStyle(Color(.tertiaryLabel))
                }
            }
            .padding(DS.cardPadding)

            if expanded && !exposure.topCompanies.isEmpty {
                Divider()
                VStack(alignment: .leading, spacing: 8) {
                    Text("Companies receiving your data")
                        .font(DS.captionFont.weight(.medium))
                        .foregroundStyle(.secondary)
                    ExposureFlowLayout(spacing: 6) {
                        ForEach(exposure.topCompanies, id: \.self) { company in
                            Text(company)
                                .font(.system(size: 11))
                                .padding(.horizontal, 8)
                                .padding(.vertical, 3)
                                .background(Color(.tertiarySystemFill))
                                .clipShape(Capsule())
                        }
                        if exposure.totalCompanies > exposure.topCompanies.count {
                            Text("+\(exposure.totalCompanies - exposure.topCompanies.count) more")
                                .font(.system(size: 11))
                                .foregroundStyle(.secondary)
                        }
                    }
                }
                .padding(DS.cardPadding)
            }

            if exposure.appsSellingData > 0 {
                Divider()
                HStack(spacing: 8) {
                    Image(systemName: "exclamationmark.triangle.fill")
                        .font(.system(size: 12))
                        .foregroundStyle(Color(hex: "#FF3B30"))
                    Text("\(exposure.appsSellingData) of your scanned apps may sell your data")
                        .font(DS.captionFont.weight(.medium))
                        .foregroundStyle(Color(hex: "#FF3B30"))
                    Spacer()
                }
                .padding(DS.cardPadding)
                .background(Color(hex: "#FF3B30").opacity(0.05))
            }
        }
        .background(Color(.secondarySystemGroupedBackground))
        .clipShape(RoundedRectangle(cornerRadius: DS.cardRadius))
        .overlay(
            RoundedRectangle(cornerRadius: DS.cardRadius)
                .stroke(numberColor.opacity(0.2), lineWidth: 0.5)
        )
        .padding(.horizontal, DS.pagePadding)
    }

    private var numberColor: Color {
        if exposure.appsSellingData > 0 { return Color(hex: "#FF3B30") }
        if exposure.totalCompanies > 50 { return Color(hex: "#FF9500") }
        if exposure.totalCompanies > 20 { return Color(hex: "#FFD60A") }
        return Color(hex: "#34C759")
    }
}

struct ExposureFlowLayout: Layout {
    var spacing: CGFloat = 8

    func sizeThatFits(proposal: ProposedViewSize, subviews: Subviews, cache: inout ()) -> CGSize {
        let rows = computeRows(proposal: proposal, subviews: subviews)
        return CGSize(
            width: proposal.width ?? 0,
            height: rows.map(\.height).reduce(0, +) + CGFloat(max(rows.count - 1, 0)) * spacing
        )
    }

    func placeSubviews(in bounds: CGRect, proposal: ProposedViewSize, subviews: Subviews, cache: inout ()) {
        let rows = computeRows(proposal: proposal, subviews: subviews)
        var y = bounds.minY
        for row in rows {
            var x = bounds.minX
            for (view, size) in row.views {
                view.place(at: CGPoint(x: x, y: y), proposal: ProposedViewSize(size))
                x += size.width + spacing
            }
            y += row.height + spacing
        }
    }

    private func computeRows(
        proposal: ProposedViewSize,
        subviews: Subviews
    ) -> [(views: [(LayoutSubview, CGSize)], height: CGFloat)] {
        var rows: [(views: [(LayoutSubview, CGSize)], height: CGFloat)] = []
        var currentRow: [(LayoutSubview, CGSize)] = []
        var currentWidth: CGFloat = 0
        let maxWidth = proposal.width ?? .infinity
        for view in subviews {
            let size = view.sizeThatFits(.unspecified)
            if currentWidth + size.width + spacing > maxWidth && !currentRow.isEmpty {
                rows.append((currentRow, currentRow.map(\.1.height).max() ?? 0))
                currentRow = []
                currentWidth = 0
            }
            currentRow.append((view, size))
            currentWidth += size.width + spacing
        }
        if !currentRow.isEmpty {
            rows.append((currentRow, currentRow.map(\.1.height).max() ?? 0))
        }
        return rows
    }
}
