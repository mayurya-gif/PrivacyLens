import Foundation

struct ThreatSignal: Codable, Identifiable, Hashable {
    let signalKey: String
    let tier: SignalTier
    let title: String
    let description: String
    let source: String
    let evidence: String?
    let detectedAt: Date?

    var id: String { signalKey }

    enum SignalTier: String, Codable, Hashable {
        case critical, high, medium, info
    }
}

struct SignalGroup: Codable, Hashable {
    let critical: [ThreatSignal]
    let high: [ThreatSignal]
    let medium: [ThreatSignal]
    let info: [ThreatSignal]

    var totalThreats: Int { critical.count + high.count + medium.count }
    var hasCritical: Bool { !critical.isEmpty }
}
