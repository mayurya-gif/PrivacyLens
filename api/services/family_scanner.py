"""COPPA-specific signal detection for family safety mode."""

from dataclasses import dataclass

COPPA_KEYWORDS = [
    "children",
    "child",
    "under 13",
    "under thirteen",
    "coppa",
    "parental consent",
    "kids",
    "child-directed",
    "minors",
]

AD_SDK_CHILD_RISK = [
    "google admob",
    "facebook audience",
    "mopub",
    "ironsource",
    "unity ads",
    "applovin",
    "vungle",
]


@dataclass
class SignalResult:
    signal_key: str
    fired: bool
    evidence: str | None = None


def detect_family_signals(
    policy_text: str,
    nutrition_label: dict,
    sdk_names: list[str],
) -> list[SignalResult]:
    results: list[SignalResult] = []
    text_lower = policy_text.lower()
    sdk_lower = [s.lower() for s in sdk_names]

    coppa_mentioned = any(kw in text_lower for kw in COPPA_KEYWORDS)
    has_consent_mechanism = any(
        phrase in text_lower
        for phrase in ["parental consent", "verifiable parental", "parent or guardian"]
    )

    results.append(
        SignalResult(
            signal_key="coppa_risk",
            fired=coppa_mentioned and not has_consent_mechanism,
            evidence=(
                "Policy mentions children/minors but lacks parental consent mechanism."
                if coppa_mentioned and not has_consent_mechanism
                else None
            ),
        )
    )

    no_age_gate = not any(
        phrase in text_lower
        for phrase in ["age gate", "age verification", "must be 13", "13 years or older"]
    )
    results.append(
        SignalResult(
            signal_key="age_gate_absent",
            fired=no_age_gate and coppa_mentioned,
            evidence="No age verification described in policy." if no_age_gate else None,
        )
    )

    ad_sdk_present = any(
        any(risk in sdk for risk in AD_SDK_CHILD_RISK) for sdk in sdk_lower
    )
    is_tracking = nutrition_label.get("is_tracking", False)
    results.append(
        SignalResult(
            signal_key="third_party_ads_minors",
            fired=ad_sdk_present and (coppa_mentioned or is_tracking),
            evidence=(
                "Advertising SDK detected in app that may be used by minors."
                if ad_sdk_present
                else None
            ),
        )
    )

    return results
