import Foundation
import Observation

@Observable
final class AppEnvironment {
    let apiClient = APIClient.shared
}
