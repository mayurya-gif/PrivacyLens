import Foundation

struct PeerComparison: Codable, Hashable {
    let rank: Int
    let total: Int
    let percentile: Double
    let category: String
    let verdict: String
}
