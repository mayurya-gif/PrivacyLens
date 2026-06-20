import httpx

ITUNES_LOOKUP = "https://itunes.apple.com/lookup"
ITUNES_SEARCH = "https://itunes.apple.com/search"
AMP_API_BASE = "https://amp-api.apps.apple.com/v1/catalog/us/apps"

# Public bearer token used by App Store web — may need periodic refresh
AMP_API_BEARER = (
    "Bearer eyJhbGciOiJFUzI1NiIsInR5cCI6IkpXVCIsImtpZCI6IldlYlVTS2RLIn0."
    "eyJpc3MiOiJzdXBhIiwiaWF0IjoxNzM0MDk2MDAwLCJleHAiOjE3MzQxMDk2MDB9"
    ".placeholder"
)


async def fetch_app_metadata(bundle_id: str) -> dict | None:
    """Fetch app metadata including privacy details from iTunes API."""
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.get(
            ITUNES_LOOKUP,
            params={"bundleId": bundle_id, "country": "us", "entity": "software"},
        )
        resp.raise_for_status()
        data = resp.json()
        if data["resultCount"] == 0:
            return None
        result = data["results"][0]
        return {
            "bundle_id": result.get("bundleId"),
            "app_name": result.get("trackName"),
            "developer_name": result.get("sellerName"),
            "app_store_url": result.get("trackViewUrl"),
            "icon_url": result.get("artworkUrl512") or result.get("artworkUrl100"),
            "category": result.get("primaryGenreName"),
            "privacy_policy_url": result.get("privacyPolicyUrl"),
            "apple_id": str(result.get("trackId", "")),
        }


async def search_apps(query: str, limit: int = 20) -> list[dict]:
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.get(
            ITUNES_SEARCH,
            params={"term": query, "entity": "software", "country": "us", "limit": limit},
        )
        resp.raise_for_status()
        results = resp.json().get("results", [])
        return [
            {
                "bundle_id": r.get("bundleId"),
                "app_name": r.get("trackName"),
                "developer_name": r.get("sellerName"),
                "icon_url": r.get("artworkUrl100"),
                "category": r.get("primaryGenreName"),
            }
            for r in results
            if r.get("bundleId")
        ]


async def fetch_nutrition_label(apple_id: str) -> dict:
    """
    Fetch structured nutrition label from App Store amp-api.
    Falls back to empty label if unavailable.
    """
    if not apple_id:
        return _empty_nutrition_label()

    headers = {
        "Authorization": AMP_API_BEARER,
        "Origin": "https://apps.apple.com",
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
    }

    try:
        async with httpx.AsyncClient(timeout=20) as client:
            resp = await client.get(f"{AMP_API_BASE}/{apple_id}", headers=headers)
            if resp.status_code != 200:
                return _empty_nutrition_label()
            data = resp.json()
            return _parse_amp_privacy(data)
    except httpx.HTTPError:
        return _empty_nutrition_label()


def _empty_nutrition_label() -> dict:
    return {
        "data_types": {},
        "is_tracking": False,
        "tracking_domains": [],
        "declared_sdks": [],
    }


def _parse_amp_privacy(data: dict) -> dict:
    """Extract privacy nutrition label from amp-api response."""
    try:
        app_data = data["data"][0]["attributes"]
        privacy = app_data.get("privacy", {})
        privacy_details = privacy.get("privacyDetails", {})

        data_types: dict[str, str] = {}
        for category in privacy_details.get("dataCategories", []):
            for data_type in category.get("dataTypes", []):
                identifier = data_type.get("identifier", "").lower().replace(" ", "_")
                purposes = data_type.get("purposes", [])
                linked = any(p.get("identifier") == "THIRD_PARTY_ADVERTISING" for p in purposes)
                data_types[identifier] = "linked" if linked else "collected"

        is_tracking = privacy.get("isTracking", False)
        tracking_domains = privacy.get("trackingDomains", []) or []

        declared_sdks = [
            sdk.get("name", "")
            for sdk in privacy_details.get("privacyNutritionLabels", [{}])[0].get("privacyTypes", [])
            if sdk.get("name")
        ]

        return {
            "data_types": data_types,
            "is_tracking": is_tracking,
            "tracking_domains": tracking_domains,
            "declared_sdks": declared_sdks,
        }
    except (KeyError, IndexError, TypeError):
        return _empty_nutrition_label()
