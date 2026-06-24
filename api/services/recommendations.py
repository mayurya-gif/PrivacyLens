"""Per-app actionable recommendations based on fired signals."""

from dataclasses import dataclass

ALTERNATIVES: dict[str, list[dict]] = {
    "Social Networking": [
        {
            "name": "Mastodon",
            "bundle_id": "social.mastodon.app",
            "reason": "Open protocol, no ad tracking",
        },
        {
            "name": "Signal",
            "bundle_id": "org.whispersystems.signal",
            "reason": "End-to-end encrypted, no ads",
        },
    ],
    "Photo & Video": [
        {
            "name": "Pixelfed",
            "bundle_id": "com.pixelfed.app",
            "reason": "No tracking, open source",
        },
    ],
    "Utilities": [
        {
            "name": "DuckDuckGo Browser",
            "bundle_id": "com.duckduckgo.mobile.ios",
            "reason": "Blocks trackers by default",
        },
    ],
    "Navigation": [
        {
            "name": "OsmAnd Maps",
            "bundle_id": "net.osmand.maps",
            "reason": "OpenStreetMap, no Google tracking",
        },
    ],
    "Email": [
        {
            "name": "ProtonMail",
            "bundle_id": "ch.protonmail.protonmail",
            "reason": "End-to-end encrypted, Switzerland",
        },
        {
            "name": "Tutanota",
            "bundle_id": "de.tutao.tutanota",
            "reason": "End-to-end encrypted, Germany",
        },
    ],
    "Weather": [
        {
            "name": "Mercury Weather",
            "bundle_id": "co.okapi.mercuryweather",
            "reason": "No ads, no data selling",
        },
    ],
}


@dataclass
class Recommendation:
    action_type: str
    title: str
    description: str
    settings_key: str | None
    alternative_app: dict | None
    priority: int


def generate_recommendations(
    fired_signals: list[str],
    data_types: dict | None,
    category: str | None,
    sells_data: bool,
) -> list[Recommendation]:
    recs: list[Recommendation] = []
    priority = 1

    if sells_data:
        recs.append(
            Recommendation(
                action_type="delete_account",
                title="Delete your account",
                description=(
                    "This app sells your data. Deleting your account is the only way to stop it. "
                    "Check the app's settings or website for an account deletion option."
                ),
                settings_key=None,
                alternative_app=None,
                priority=priority,
            )
        )
        priority += 1

    if "fingerprinting_sdk" in fired_signals:
        recs.append(
            Recommendation(
                action_type="opt_out",
                title="Limit ad tracking in iOS Settings",
                description=(
                    "Go to Settings → Privacy & Security → Tracking and disable this app's "
                    "permission. Also enable 'Limit Ad Tracking' to reduce fingerprinting effectiveness."
                ),
                settings_key="tracking",
                alternative_app=None,
                priority=priority,
            )
        )
        priority += 1

    sensitive_types = ("precise_location", "contacts", "camera", "microphone", "health")
    for dtype, linkage in (data_types or {}).items():
        if linkage in ("linked", "shared") and dtype in sensitive_types:
            recs.append(
                Recommendation(
                    action_type="revoke_permission",
                    title=f"Revoke {dtype.replace('_', ' ')} access",
                    description=(
                        f"This app collects your {dtype.replace('_', ' ')} and links it to your identity. "
                        "Unless this is core to the app's function, revoke access."
                    ),
                    settings_key=dtype,
                    alternative_app=None,
                    priority=priority,
                )
            )
            priority += 1

    if category and len(fired_signals) >= 3:
        alts = ALTERNATIVES.get(category, [])
        if alts:
            recs.append(
                Recommendation(
                    action_type="switch_app",
                    title="Switch to a privacy-respecting alternative",
                    description=f"A better option in {category} that collects far less data:",
                    settings_key=None,
                    alternative_app=alts[0],
                    priority=priority,
                )
            )
            priority += 1

    return sorted(recs, key=lambda r: r.priority)[:5]
