import Charts
import SwiftUI

struct ScoreHistoryChartView: View {
    let history: [RiskScoreHistoryEntry]

    var body: some View {
        if history.count < 2 {
            EmptyView()
        } else {
            CardSection(title: "Score history") {
                Chart(history) { entry in
                    LineMark(
                        x: .value("Date", entry.computedAt),
                        y: .value("Score", entry.overallScore * 100)
                    )
                    .foregroundStyle(DS.gradeColor("A"))
                    .interpolationMethod(.catmullRom)

                    PointMark(
                        x: .value("Date", entry.computedAt),
                        y: .value("Score", entry.overallScore * 100)
                    )
                    .foregroundStyle(DS.gradeColor(entry.overallGrade))
                }
                .chartYScale(domain: 0...100)
                .chartYAxis {
                    AxisMarks(position: .leading)
                }
                .frame(height: 180)
                .allowsHitTesting(false)
                .padding(DS.cardPadding)
            }
        }
    }
}

struct RiskScoreHistoryEntry: Codable, Identifiable, Hashable {
    var id: String { "\(computedAt.timeIntervalSince1970)-\(overallGrade)" }
    let overallGrade: String
    let overallScore: Double
    let collectionScore: Double
    let sharingScore: Double
    let consistencyScore: Double
    let highRiskSdks: Int
    let sellsData: Bool
    let computedAt: Date
}
