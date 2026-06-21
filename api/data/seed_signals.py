"""
Seed the threat_signals table with the full 20-signal taxonomy.
Run: python -m api.data.seed_signals
"""

from sqlalchemy.ext.asyncio import AsyncSession

import asyncio

from sqlalchemy.dialects.postgresql import insert
from api.database import async_session_factory
from api.models.threat_intel import ThreatSignal

SIGNALS = [
    {
        "signal_key": "data_sold",
        "tier": "critical",
        "title": "Data sold to third parties",
        "description": (
            "Privacy policy explicitly discloses that your personal data is sold to "
            "advertisers, data brokers, or other companies. Your information becomes "
            "a commodity traded without your ongoing consent."
        ),
        "source": "policy_extraction",
        "score_penalty": 20.0,
        "arc": "sharing",
    },
    {
        "signal_key": "label_policy_mismatch",
        "tier": "critical",
        "title": "Label vs. policy mismatch",
        "description": (
            "The App Store label claims no tracking, but the privacy policy names known "
            "ad networks (Meta, Google Ads, DoubleClick). The public disclosure is "
            "inconsistent — a strong signal of intentional opacity."
        ),
        "source": "consistency_check",
        "score_penalty": 20.0,
        "arc": "consistency",
    },
    {
        "signal_key": "fingerprinting_sdk",
        "tier": "critical",
        "title": "Fingerprinting SDK detected",
        "description": (
            "App embeds a tracker that collects device characteristics (screen size, "
            "font list, battery level, IP) to build a persistent identity without "
            "consent — bypassing Apple's ATT entirely."
        ),
        "source": "sdk_database",
        "score_penalty": 20.0,
        "arc": "sharing",
    },
    {
        "signal_key": "no_deletion_mechanism",
        "tier": "critical",
        "title": "No data deletion mechanism",
        "description": (
            "Policy contains no mechanism to request deletion of your data, despite "
            "GDPR, CCPA, and similar laws requiring this. Your data may be retained "
            "indefinitely with no recourse."
        ),
        "source": "policy_extraction",
        "score_penalty": 16.0,
        "arc": "consistency",
    },
    {
        "signal_key": "children_data",
        "tier": "critical",
        "title": "Children's data collected",
        "description": (
            "App targets or permits use by under-13s while collecting personal data — "
            "a potential COPPA violation with serious legal and safety implications."
        ),
        "source": "policy_extraction",
        "score_penalty": 20.0,
        "arc": "sharing",
    },
    {
        "signal_key": "high_risk_ad_sdk",
        "tier": "high",
        "title": "High-risk advertising trackers",
        "description": (
            "App embeds known ad SDKs (Meta Audience Network, Google AdMob, AppsFlyer, "
            "Adjust) that share your behaviour with large advertising ecosystems for "
            "cross-app profiling."
        ),
        "source": "sdk_database",
        "score_penalty": 12.0,
        "arc": "sharing",
    },
    {
        "signal_key": "precise_location_linked",
        "tier": "high",
        "title": "Precise location linked to identity",
        "description": (
            "App collects your exact GPS coordinates and links them to your account or "
            "device ID. Precise location reveals your home, workplace, medical visits, "
            "and daily patterns."
        ),
        "source": "nutrition_label",
        "score_penalty": 10.0,
        "arc": "collection",
    },
    {
        "signal_key": "health_financial_shared",
        "tier": "high",
        "title": "Health or financial data shared",
        "description": (
            "App collects health, fitness, or financial data and shares it with third "
            "parties. These categories receive special legal protections — sharing "
            "without explicit consent may be unlawful."
        ),
        "source": "nutrition_label",
        "score_penalty": 15.0,
        "arc": "sharing",
    },
    {
        "signal_key": "indefinite_retention",
        "tier": "high",
        "title": "Data retained indefinitely",
        "description": (
            "Policy states your data is kept 'as long as necessary' or 'indefinitely' "
            "with no specific time limit. Indefinite retention significantly amplifies "
            "breach risk and limits your ability to be forgotten."
        ),
        "source": "policy_extraction",
        "score_penalty": 10.0,
        "arc": "consistency",
    },
    {
        "signal_key": "unsafe_international_transfer",
        "tier": "high",
        "title": "International transfer without safeguards",
        "description": (
            "Your data is sent to countries with weaker privacy laws and no transfer "
            "mechanism (e.g. Standard Contractual Clauses) is disclosed. Your data "
            "may lose its legal protections."
        ),
        "source": "policy_extraction",
        "score_penalty": 8.0,
        "arc": "sharing",
    },
    {
        "signal_key": "undisclosed_sdk_domains",
        "tier": "high",
        "title": "Undisclosed SDK tracking domains",
        "description": (
            "The privacy manifest lists tracking domains not mentioned in the App Store "
            "nutrition label. These domains are operated by data broker or advertising "
            "companies."
        ),
        "source": "consistency_check",
        "score_penalty": 12.0,
        "arc": "consistency",
    },
    {
        "signal_key": "cross_app_tracking_opted_in",
        "tier": "medium",
        "title": "Cross-app tracking (user opted in)",
        "description": (
            "App received ATT permission to track you across other apps and websites. "
            "The system worked as intended — but your activity is being profiled across "
            "multiple services."
        ),
        "source": "att_framework",
        "score_penalty": 5.0,
        "arc": "sharing",
    },
    {
        "signal_key": "contacts_browsing_collected",
        "tier": "medium",
        "title": "Contacts or browsing history collected",
        "description": (
            "App collects your contacts or browsing history and links them to your "
            "identity. This enables social graph mapping and behavioural profiling "
            "beyond the app's stated purpose."
        ),
        "source": "nutrition_label",
        "score_penalty": 7.0,
        "arc": "collection",
    },
    {
        "signal_key": "policy_can_change_silently",
        "tier": "medium",
        "title": "Policy can change without notice",
        "description": (
            "Privacy policy states it can be updated at any time with no obligation "
            "to notify users. Practices you consented to today may silently change — "
            "including introducing data sale or new third-party sharing."
        ),
        "source": "policy_extraction",
        "score_penalty": 6.0,
        "arc": "consistency",
    },
    {
        "signal_key": "law_enforcement_no_warrant",
        "tier": "medium",
        "title": "Law enforcement disclosure without warrant",
        "description": (
            "Policy states data may be shared with government or law enforcement "
            "without requiring a warrant or court order — only upon 'request'. This "
            "is a meaningful civil liberties concern."
        ),
        "source": "policy_extraction",
        "score_penalty": 6.0,
        "arc": "consistency",
    },
    {
        "signal_key": "many_third_parties",
        "tier": "medium",
        "title": "More than 10 named third-party recipients",
        "description": (
            "Policy lists a large number of companies receiving your data — analytics "
            "providers, ad networks, payment processors, support tools. Even individually "
            "benign, the aggregate sharing surface is substantial."
        ),
        "source": "policy_extraction",
        "score_penalty": 4.0,
        "arc": "sharing",
    },
    {
        "signal_key": "analytics_sdk_present",
        "tier": "info",
        "title": "Analytics SDKs present",
        "description": (
            "App uses standard analytics tools (Firebase, Mixpanel, Amplitude) that "
            "collect usage patterns. Data is typically aggregated and carries lower "
            "individual risk than advertising trackers."
        ),
        "source": "sdk_database",
        "score_penalty": 0.0,
        "arc": "sharing",
    },
    {
        "signal_key": "opt_out_available",
        "tier": "info",
        "title": "Opt-out mechanism available",
        "description": (
            "App provides a real mechanism to opt out of data collection or delete "
            "your account. The presence of this control is a strong signal of "
            "good-faith privacy practice."
        ),
        "source": "policy_extraction",
        "score_penalty": 0.0,
        "arc": "consistency",
    },
    {
        "signal_key": "crash_reporting_sdk",
        "tier": "info",
        "title": "Crash reporting SDK present",
        "description": (
            "App uses crash reporting tools (Sentry, Crashlytics, Bugsnag) that may "
            "collect device state and stack traces. Generally low risk — data is used "
            "for debugging, not advertising."
        ),
        "source": "sdk_database",
        "score_penalty": 0.0,
        "arc": "sharing",
    },
    {
        "signal_key": "data_not_linked_to_identity",
        "tier": "info",
        "title": "Data not linked to identity",
        "description": (
            "App collects some data but declares it is not linked to your identity or "
            "device. Lower individual risk than linked data, though this is "
            "self-declared by the developer."
        ),
        "source": "nutrition_label",
        "score_penalty": 0.0,
        "arc": "collection",
    },
    {
        "signal_key": "coppa_risk",
        "tier": "critical",
        "title": "COPPA compliance risk",
        "description": (
            "App targets or is used by children under 13 and collects personal data "
            "without verified parental consent — a potential violation of the Children's "
            "Online Privacy Protection Act."
        ),
        "source": "policy_extraction",
        "score_penalty": 20.0,
        "arc": "sharing",
    },
    {
        "signal_key": "age_gate_absent",
        "tier": "high",
        "title": "No age verification",
        "description": (
            "App collects personal data but has no age gate or parental consent "
            "mechanism, meaning children can access it with no safeguards."
        ),
        "source": "policy_extraction",
        "score_penalty": 10.0,
        "arc": "consistency",
    },
    {
        "signal_key": "third_party_ads_minors",
        "tier": "critical",
        "title": "Third-party ads shown to minors",
        "description": (
            "App shows behavioural advertising to users who may be under 13, "
            "sharing their data with ad networks without parental consent."
        ),
        "source": "sdk_database",
        "score_penalty": 20.0,
        "arc": "sharing",
    },
]


async def _seed_into(db: AsyncSession) -> None:
    for signal in SIGNALS:
        stmt = insert(ThreatSignal).values(**signal)
        stmt = stmt.on_conflict_do_update(
            index_elements=["signal_key"],
            set_={
                "tier": stmt.excluded.tier,
                "title": stmt.excluded.title,
                "description": stmt.excluded.description,
                "source": stmt.excluded.source,
                "score_penalty": stmt.excluded.score_penalty,
                "arc": stmt.excluded.arc,
            },
        )
        await db.execute(stmt)


async def seed(db: AsyncSession | None = None) -> None:
    if db is not None:
        await _seed_into(db)
    else:
        async with async_session_factory() as session:
            await _seed_into(session)
            await session.commit()
    print(f"Seeded {len(SIGNALS)} signals.")


if __name__ == "__main__":
    asyncio.run(seed())
