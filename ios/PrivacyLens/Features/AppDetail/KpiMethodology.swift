import Foundation

enum KpiMethodology {
    static let overallTitle = "Overall privacy grade"
    static let overallSummary =
        "The letter grade combines three arc scores using fixed weights. Higher is better."
    static let overallFormula =
        "Overall = (Collection × 40%) + (Sharing × 40%) + (Transparency × 20%)"
    static let gradeThresholds = [
        "Grade A: overall score ≥ 80%",
        "Grade B: overall score ≥ 65%",
        "Grade C: overall score ≥ 50%",
        "Grade D: overall score ≥ 35%",
        "Grade F: below 35%",
    ]

    struct Item: Identifiable {
        let id: String
        let title: String
        let summary: String
        let formula: String
        let maxRiskPoints: Int?
        let weight: String?
        let dataSources: [String]
        let scoringRules: [String]
    }

    static let items: [Item] = [
        Item(
            id: "data_collected",
            title: "Data collected",
            summary: "Measures how much personal data the app gathers based on App Store disclosures and detected collection signals.",
            formula: "Score = 100% − (collection risk points ÷ 40 × 100%)",
            maxRiskPoints: 40,
            weight: "40% of overall grade",
            dataSources: [
                "App Store privacy nutrition label",
                "Declared data types and linkage",
                "ATT cross-app tracking declaration",
            ],
            scoringRules: [
                "Precise location linked to identity — up to 10 pts",
                "Contacts or browsing history collected — up to 7 pts",
                "Risk points from collection signals are summed and capped at 40",
                "100% means no collection penalties detected",
            ]
        ),
        Item(
            id: "sharing",
            title: "Shared with others",
            summary: "Measures third-party data sharing, advertising trackers, and data sale disclosures.",
            formula: "Score = 100% − (sharing risk points ÷ 40 × 100%)",
            maxRiskPoints: 40,
            weight: "40% of overall grade",
            dataSources: [
                "Privacy policy NLP extraction",
                "Declared and detected third-party SDKs",
                "Tracker database cross-reference",
                "App Store tracking domains",
            ],
            scoringRules: [
                "Data sold to third parties — up to 20 pts",
                "High-risk ad SDK detected — up to 12 pts",
                "Fingerprinting SDK — up to 20 pts",
                "Analytics SDKs are listed for transparency but carry 0 penalty",
                "Risk points are summed and capped at 40",
            ]
        ),
        Item(
            id: "transparency",
            title: "Policy transparency",
            summary: "Measures consistency between the App Store label, privacy policy, and declared practices.",
            formula: "Score = 100% − (transparency risk points ÷ 20 × 100%)",
            maxRiskPoints: 20,
            weight: "20% of overall grade",
            dataSources: [
                "Privacy policy text analysis",
                "App Store label vs. policy consistency checks",
                "Opt-out and deletion mechanism detection",
            ],
            scoringRules: [
                "Label vs. policy mismatch — up to 20 pts",
                "No data deletion mechanism — up to 16 pts",
                "Indefinite data retention — up to 10 pts",
                "Policy can change without notice — up to 6 pts",
                "Risk points are summed and capped at 20",
            ]
        ),
        Item(
            id: "high_risk_trackers",
            title: "High-risk trackers",
            summary: "Count of advertising, profiling, and fingerprinting SDKs matched against known tracker databases.",
            formula: "Each matched high-risk SDK contributes to Sharing arc penalties via threat signals.",
            maxRiskPoints: nil,
            weight: nil,
            dataSources: [
                "App-declared SDK list from privacy manifest",
                "Tracking domains on nutrition label",
                "Exodus Privacy and DuckDuckGo tracker databases",
            ],
            scoringRules: [
                "SDKs classified as advertising, profiling, or fingerprinting are high-risk",
                "High-risk ad SDK signal adds up to 12 pts to Sharing",
                "Fingerprinting SDK signal adds up to 20 pts to Sharing",
                "Undeclared high-risk trackers trigger transparency discrepancies",
            ]
        ),
        Item(
            id: "sells_data",
            title: "Sells data",
            summary: "Whether the privacy policy explicitly discloses sale or monetization of personal data.",
            formula: "If disclosed → data_sold signal fires → up to 20 pts added to Sharing arc.",
            maxRiskPoints: nil,
            weight: nil,
            dataSources: ["Privacy policy NLP extraction"],
            scoringRules: [
                "Yes — policy contains sale/broker/monetization language",
                "No — no explicit sale language found",
                "When Yes, adds up to 20 risk points to the Sharing score",
                "Undisclosed sales also trigger critical transparency flags",
            ]
        ),
    ]
}
