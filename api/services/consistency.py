async def check_discrepancies(
    nutrition_label: dict,
    policy_signals: dict,
) -> list[dict]:
    """
    Compare what the nutrition label claims vs. what the policy says.
    Surface mismatches as discrepancies.
    """
    discrepancies = []

    if not nutrition_label.get("is_tracking"):
        ad_partners = [
            p
            for p in (policy_signals.get("named_third_parties") or [])
            if any(ad in p.lower() for ad in ["meta", "google ads", "facebook", "doubleclick"])
        ]
        if ad_partners:
            discrepancies.append(
                {
                    "flag_type": "tracking_mismatch",
                    "description": (
                        f"Nutrition label claims no tracking but policy names: "
                        f"{', '.join(ad_partners)}"
                    ),
                    "severity": "critical",
                }
            )

    if policy_signals.get("sells_data"):
        discrepancies.append(
            {
                "flag_type": "data_sale_hidden",
                "description": (
                    "Privacy policy discloses data sale not surfaced in App Store label."
                ),
                "severity": "critical",
            }
        )

    label_data = nutrition_label.get("data_types", {})
    policy_categories = policy_signals.get("data_categories_mentioned") or []
    sensitive_in_policy = {"health", "location", "financial", "biometric"}
    for cat in policy_categories:
        cat_key = cat.lower().replace(" ", "_")
        if any(s in cat_key for s in sensitive_in_policy) and cat_key not in label_data:
            discrepancies.append(
                {
                    "flag_type": "undisclosed_data_type",
                    "description": f"Policy mentions '{cat}' but App Store label does not disclose it.",
                    "severity": "warning",
                }
            )

    return discrepancies
