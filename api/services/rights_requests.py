"""Pre-filled GDPR and CCPA rights request letter templates."""

from dataclasses import dataclass
from datetime import date

REQUEST_TYPES = frozenset(
    {
        "gdpr_access",
        "gdpr_delete",
        "gdpr_portability",
        "ccpa_know",
        "ccpa_delete",
        "ccpa_opt_out",
    }
)


@dataclass
class RightsTemplate:
    request_type: str
    title: str
    subject: str
    body: str
    law_reference: str
    recipient_hint: str


def _developer_line(developer_name: str | None, app_name: str) -> str:
    if developer_name:
        return f"{developer_name} (developer of {app_name})"
    return f"the developer of {app_name}"


def generate_rights_template(
    request_type: str,
    user_name: str,
    user_email: str,
    app_name: str,
    developer_name: str | None = None,
    privacy_policy_url: str | None = None,
) -> RightsTemplate:
    if request_type not in REQUEST_TYPES:
        raise ValueError(f"Unknown request type: {request_type}")

    today = date.today().isoformat()
    recipient = _developer_line(developer_name, app_name)
    policy_line = (
        f"\n\nI am referring to the privacy policy published at: {privacy_policy_url}"
        if privacy_policy_url
        else ""
    )

    templates: dict[str, RightsTemplate] = {
        "gdpr_access": RightsTemplate(
            request_type="gdpr_access",
            title="GDPR — Right of access (Art. 15)",
            subject=f"GDPR Article 15 access request — {app_name}",
            body=(
                f"Date: {today}\n\n"
                f"To: Data Protection Officer / Privacy Team at {recipient}\n\n"
                f"Dear Sir or Madam,\n\n"
                f"I am writing to exercise my right of access under Article 15 of the "
                f"General Data Protection Regulation (GDPR).\n\n"
                f"Please provide confirmation of whether you process my personal data in "
                f"connection with the {app_name} application, and if so:\n"
                f"• The categories of personal data processed\n"
                f"• The purposes of processing\n"
                f"• Recipients or categories of recipients\n"
                f"• The retention period or criteria used to determine it\n"
                f"• Information about automated decision-making, if any\n"
                f"• A copy of my personal data in a commonly used electronic format\n\n"
                f"Account identifier / email associated with my use: {user_email}\n"
                f"{policy_line}\n\n"
                f"Please respond within one month as required by GDPR Article 12(3).\n\n"
                f"Sincerely,\n{user_name}\n{user_email}"
            ),
            law_reference="GDPR Article 15",
            recipient_hint=f"Send to the privacy contact listed in {app_name}'s privacy policy.",
        ),
        "gdpr_delete": RightsTemplate(
            request_type="gdpr_delete",
            title="GDPR — Right to erasure (Art. 17)",
            subject=f"GDPR Article 17 erasure request — {app_name}",
            body=(
                f"Date: {today}\n\n"
                f"To: Data Protection Officer / Privacy Team at {recipient}\n\n"
                f"Dear Sir or Madam,\n\n"
                f"I am writing to exercise my right to erasure ('right to be forgotten') under "
                f"Article 17 of the GDPR.\n\n"
                f"I request that you delete all personal data you hold about me in connection "
                f"with the {app_name} application, including any data shared with third-party "
                f"processors, unless a legal exception applies.\n\n"
                f"Account identifier / email: {user_email}\n"
                f"{policy_line}\n\n"
                f"Please confirm deletion in writing within one month.\n\n"
                f"Sincerely,\n{user_name}\n{user_email}"
            ),
            law_reference="GDPR Article 17",
            recipient_hint=f"Send to the privacy contact listed in {app_name}'s privacy policy.",
        ),
        "gdpr_portability": RightsTemplate(
            request_type="gdpr_portability",
            title="GDPR — Right to data portability (Art. 20)",
            subject=f"GDPR Article 20 portability request — {app_name}",
            body=(
                f"Date: {today}\n\n"
                f"To: Data Protection Officer / Privacy Team at {recipient}\n\n"
                f"Dear Sir or Madam,\n\n"
                f"I am writing to exercise my right to data portability under Article 20 of "
                f"the GDPR.\n\n"
                f"Please provide my personal data processed by {app_name} in a structured, "
                f"commonly used, machine-readable format (e.g. JSON or CSV), and where "
                f"technically feasible, transmit it directly to me at {user_email}.\n\n"
                f"Account identifier: {user_email}\n"
                f"{policy_line}\n\n"
                f"Please respond within one month.\n\n"
                f"Sincerely,\n{user_name}\n{user_email}"
            ),
            law_reference="GDPR Article 20",
            recipient_hint=f"Send to the privacy contact listed in {app_name}'s privacy policy.",
        ),
        "ccpa_know": RightsTemplate(
            request_type="ccpa_know",
            title="CCPA — Right to know",
            subject=f"CCPA right to know request — {app_name}",
            body=(
                f"Date: {today}\n\n"
                f"To: Privacy Team at {recipient}\n\n"
                f"Dear Sir or Madam,\n\n"
                f"Pursuant to the California Consumer Privacy Act (CCPA) as amended by CPRA, "
                f"I am submitting a request to know what personal information you collect, use, "
                f"disclose, and sell about me in connection with {app_name}.\n\n"
                f"Please disclose:\n"
                f"• Categories of personal information collected\n"
                f"• Sources of personal information\n"
                f"• Business or commercial purposes for collection\n"
                f"• Categories of third parties with whom data is shared or sold\n"
                f"• Specific pieces of personal information you hold about me\n\n"
                f"Consumer email: {user_email}\n"
                f"{policy_line}\n\n"
                f"I am a California resident. Please respond within 45 days as required by "
                f"CCPA §1798.130.\n\n"
                f"Sincerely,\n{user_name}\n{user_email}"
            ),
            law_reference="CCPA §1798.100–1798.110",
            recipient_hint="Send to the 'Do Not Sell My Personal Information' or privacy contact.",
        ),
        "ccpa_delete": RightsTemplate(
            request_type="ccpa_delete",
            title="CCPA — Right to delete",
            subject=f"CCPA deletion request — {app_name}",
            body=(
                f"Date: {today}\n\n"
                f"To: Privacy Team at {recipient}\n\n"
                f"Dear Sir or Madam,\n\n"
                f"Pursuant to the California Consumer Privacy Act (CCPA/CPRA), I request that "
                f"you delete all personal information you have collected about me through "
                f"{app_name} and direct your service providers to do the same, subject to "
                f"applicable exceptions.\n\n"
                f"Consumer email: {user_email}\n"
                f"{policy_line}\n\n"
                f"I am a California resident. Please confirm deletion within 45 days.\n\n"
                f"Sincerely,\n{user_name}\n{user_email}"
            ),
            law_reference="CCPA §1798.105",
            recipient_hint="Send to the privacy contact listed in the app's privacy policy.",
        ),
        "ccpa_opt_out": RightsTemplate(
            request_type="ccpa_opt_out",
            title="CCPA — Opt out of sale/sharing",
            subject=f"CCPA opt-out of sale/sharing — {app_name}",
            body=(
                f"Date: {today}\n\n"
                f"To: Privacy Team at {recipient}\n\n"
                f"Dear Sir or Madam,\n\n"
                f"Pursuant to the California Consumer Privacy Act (CCPA/CPRA), I opt out of "
                f"the sale or sharing of my personal information collected through {app_name} "
                f"for cross-context behavioural advertising.\n\n"
                f"Consumer email: {user_email}\n"
                f"{policy_line}\n\n"
                f"Please confirm that my opt-out preference has been applied and will be "
                f"honoured going forward.\n\n"
                f"Sincerely,\n{user_name}\n{user_email}"
            ),
            law_reference="CCPA §1798.120",
            recipient_hint="Also use the in-app 'Do Not Sell My Personal Information' link if available.",
        ),
    }

    return templates[request_type]
