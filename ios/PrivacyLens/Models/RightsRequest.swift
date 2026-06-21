import Foundation

struct RightsRequestType: Codable, Identifiable, Hashable {
    let id: String
    let title: String
    let law: String
}

struct RightsTemplate: Codable {
    let requestType: String
    let title: String
    let subject: String
    let body: String
    let lawReference: String
    let recipientHint: String
    let appName: String
    let developerName: String?
    let privacyPolicyUrl: String?
}

struct RemovalStatus: Codable {
    let status: String
    let sitesFound: Int?
    let sitesRemoved: Int?
    let provider: String?
    let profileId: String?

    enum CodingKeys: String, CodingKey {
        case status
        case sitesFound
        case sitesRemoved
        case provider
        case profileId
    }

    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        status = try c.decode(String.self, forKey: .status)
        sitesFound = try c.decodeIfPresent(Int.self, forKey: .sitesFound)
        sitesRemoved = try c.decodeIfPresent(Int.self, forKey: .sitesRemoved)
        provider = try c.decodeIfPresent(String.self, forKey: .provider)
        profileId = try c.decodeIfPresent(String.self, forKey: .profileId)
    }
}

struct FamilySafetySignal: Codable, Identifiable {
    let signalKey: String
    let fired: Bool
    let evidence: String?

    var id: String { signalKey }
}
