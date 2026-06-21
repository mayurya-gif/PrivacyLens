# api/services/signal_detector.py
"""Map extracted data to the 20-signal threat catalogue."""

from dataclasses import dataclass

AD_SDK_KEYWORDS = [
    "meta audience",
    "facebook ads",
    "google admob",
    "mopub",
    "appsflyer",
    "adjust",
    "branch",
    "singular",
    "kochava",
    "ironsource",
    "unity ads",
    "applovin",
    "vungle",
    "chartboost",
    "fyber",
]
FINGERPRINT_SDK_KEYWORDS = [
    "fingerprintjs",
    "devicecheck",
    "threatmetrix",
    "iovation",
    "lexisnexis",
]
ANALYTICS_SDK_KEYWORDS = [
    "firebase",
    "mixpanel",
    "amplitude",
    "segment",
    "heap",
    "fullstory",
    "hotjar",
    "datadog",
    "new relic",
]
CRASH_SDK_KEYWORDS = [
    "sentry",
    "crashlytics",
    "bugsnag",
    "instabug",
    "rollbar",
    "raygun",
]
AD_NETWORK_POLICY_KEYWORDS = [
    "meta",
    "facebook",
    "google ads",
    "doubleclick",
    "adsense",
    "taboola",
    "outbrain",
    "criteo",
    "the trade desk",
    "pubmatic",
    "appnexus",
]


@dataclass
class SignalResult:
    signal_key: str
    fired: bool
    evidence: str | None = None


def _sdk_names(declared_sdks: list[str], sdk_matches: list[dict]) -> list[str]:
    names = list(declared_sdks or [])
    for match in sdk_matches or []:
        name = match.get("sdk_name") or match.get("data_shared_with")
        if name:
            names.append(name)
    return names


def detect_signals(
    nutrition_label: dict,
    policy_signals: dict,
    sdk_matches: list[dict],
    declared_sdks: list[str] | None = None,
) -> list[SignalResult]:
    results: list[SignalResult] = []
    sdk_names_lower = [s.lower() for s in _sdk_names(declared_sdks or [], sdk_matches)]

    is_tracking = nutrition_label.get("is_tracking", False)
    named_parties = [p.lower() for p in (policy_signals.get("named_third_parties") or [])]
    ad_in_policy = any(
        kw in " ".join(named_parties) for kw in AD_NETWORK_POLICY_KEYWORDS
    )
    data_types = nutrition_label.get("data_types", {})
    policy_text = (policy_signals.get("raw_policy_text") or "").lower()

    results.append(
        SignalResult(
            signal_key="data_sold",
            fired=bool(policy_signals.get("sells_data")),
            evidence="Privacy policy discloses data sale to third parties.",
        )
    )

    mismatch_parties = [
        p
        for p in (policy_signals.get("named_third_parties") or [])
        if any(kw in p.lower() for kw in AD_NETWORK_POLICY_KEYWORDS)
    ]
    results.append(
        SignalResult(
            signal_key="label_policy_mismatch",
            fired=(not is_tracking and ad_in_policy),
            evidence=(
                f"Label: no tracking. Policy names: {', '.join(mismatch_parties)}"
                if not is_tracking and ad_in_policy
                else None
            ),
        )
    )

    fingerprint_found = next(
        (s for s in sdk_names_lower if any(kw in s for kw in FINGERPRINT_SDK_KEYWORDS)),
        None,
    )
    results.append(
        SignalResult(
            signal_key="fingerprinting_sdk",
            fired=bool(fingerprint_found),
            evidence=f"Fingerprinting SDK detected: {fingerprint_found}" if fingerprint_found else None,
        )
    )

    results.append(
        SignalResult(
            signal_key="no_deletion_mechanism",
            fired=not bool(policy_signals.get("has_opt_out")),
            evidence="No data deletion or opt-out mechanism found in policy.",
        )
    )

    results.append(
        SignalResult(
            signal_key="children_data",
            fired=bool(policy_signals.get("collects_children_data")),
            evidence="Policy references collection of data from users under 13.",
        )
    )

    ad_sdk_found = next(
        (s for s in sdk_names_lower if any(kw in s for kw in AD_SDK_KEYWORDS)),
        None,
    )
    results.append(
        SignalResult(
            signal_key="high_risk_ad_sdk",
            fired=bool(ad_sdk_found),
            evidence=f"Ad SDK detected: {ad_sdk_found}" if ad_sdk_found else None,
        )
    )

    results.append(
        SignalResult(
            signal_key="precise_location_linked",
            fired=data_types.get("precise_location") == "linked",
            evidence="Precise location collected and linked to user identity.",
        )
    )

    health_or_financial = data_types.get("health") in (
        "linked",
        "shared",
    ) or data_types.get("financial") in ("linked", "shared")
    results.append(
        SignalResult(
            signal_key="health_financial_shared",
            fired=health_or_financial,
            evidence="Health or financial data collected and shared with third parties.",
        )
    )

    retention = (policy_signals.get("retention_period") or "").lower()
    results.append(
        SignalResult(
            signal_key="indefinite_retention",
            fired=("indefinit" in retention or "as long as" in retention or retention == ""),
            evidence=f"Retention period stated as: '{retention or 'not specified'}'",
        )
    )

    results.append(
        SignalResult(
            signal_key="unsafe_international_transfer",
            fired=bool(policy_signals.get("transfers_internationally"))
            and not bool(policy_signals.get("has_transfer_safeguards")),
            evidence="Data transferred internationally without disclosed safeguards.",
        )
    )

    tracking_domains = set(nutrition_label.get("tracking_domains") or [])
    declared_domains = set(policy_signals.get("declared_tracking_domains") or [])
    undisclosed = tracking_domains - declared_domains
    results.append(
        SignalResult(
            signal_key="undisclosed_sdk_domains",
            fired=bool(undisclosed),
            evidence=(
                f"Undisclosed tracking domains: {', '.join(list(undisclosed)[:3])}"
                if undisclosed
                else None
            ),
        )
    )

    results.append(
        SignalResult(
            signal_key="cross_app_tracking_opted_in",
            fired=bool(is_tracking),
            evidence="App Store label declares cross-app tracking with ATT permission.",
        )
    )

    contacts_browsing = "contacts" in data_types or "browsing_history" in data_types
    results.append(
        SignalResult(
            signal_key="contacts_browsing_collected",
            fired=contacts_browsing,
            evidence="Contacts or browsing history collected and linked to identity.",
        )
    )

    silent_change = any(
        phrase in policy_text
        for phrase in [
            "at any time",
            "without notice",
            "without prior notice",
            "reserve the right to modify",
        ]
    )
    results.append(
        SignalResult(
            signal_key="policy_can_change_silently",
            fired=silent_change,
            evidence="Policy contains language allowing silent modification.",
        )
    )

    law_enforcement = any(
        phrase in policy_text
        for phrase in [
            "law enforcement",
            "government request",
            "legal request",
            "without a warrant",
        ]
    )
    results.append(
        SignalResult(
            signal_key="law_enforcement_no_warrant",
            fired=law_enforcement,
            evidence="Policy allows disclosure to law enforcement without warrant requirement.",
        )
    )

    third_party_count = len(policy_signals.get("named_third_parties") or [])
    results.append(
        SignalResult(
            signal_key="many_third_parties",
            fired=third_party_count > 10,
            evidence=f"{third_party_count} named third-party recipients in policy.",
        )
    )

    analytics_found = next(
        (s for s in sdk_names_lower if any(kw in s for kw in ANALYTICS_SDK_KEYWORDS)),
        None,
    )
    results.append(
        SignalResult(
            signal_key="analytics_sdk_present",
            fired=bool(analytics_found),
            evidence=f"Analytics SDK: {analytics_found}" if analytics_found else None,
        )
    )

    results.append(
        SignalResult(
            signal_key="opt_out_available",
            fired=bool(policy_signals.get("has_opt_out")),
            evidence="Policy includes opt-out or data deletion mechanism.",
        )
    )

    crash_found = next(
        (s for s in sdk_names_lower if any(kw in s for kw in CRASH_SDK_KEYWORDS)),
        None,
    )
    results.append(
        SignalResult(
            signal_key="crash_reporting_sdk",
            fired=bool(crash_found),
            evidence=f"Crash SDK: {crash_found}" if crash_found else None,
        )
    )

    not_linked = any(v == "not_linked" for v in data_types.values())
    results.append(
        SignalResult(
            signal_key="data_not_linked_to_identity",
            fired=not_linked,
            evidence="App Store label declares data is not linked to user identity.",
        )
    )

    return results
