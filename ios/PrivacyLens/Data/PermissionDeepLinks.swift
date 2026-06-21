import Foundation

enum PrivacySettingsLink {
    static let locationServices = URL(string: "App-prefs:Privacy&path=LOCATION")
    static let contacts = URL(string: "App-prefs:Privacy&path=CONTACTS")
    static let camera = URL(string: "App-prefs:Privacy&path=CAMERA")
    static let microphone = URL(string: "App-prefs:Privacy&path=MICROPHONE")
    static let photos = URL(string: "App-prefs:Privacy&path=PHOTOS")
    static let tracking = URL(string: "App-prefs:Privacy&path=ADVERTISING")
    static let health = URL(string: "App-prefs:Privacy&path=HEALTH")
    static let motion = URL(string: "App-prefs:Privacy&path=MOTION")

    static func forDataType(_ type: String) -> URL? {
        switch type.lowercased() {
        case "location", "precise_location": return locationServices
        case "contacts": return contacts
        case "camera": return camera
        case "microphone": return microphone
        case "photos": return photos
        case "health": return health
        case "motion": return motion
        case "tracking": return tracking
        default: return nil
        }
    }
}
