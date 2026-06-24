import logging
import re
from urllib.parse import urlparse

import httpx

logger = logging.getLogger(__name__)

ITUNES_LOOKUP = "https://itunes.apple.com/lookup"
ITUNES_SEARCH = "https://itunes.apple.com/search"
AMP_API_BASE = "https://amp-api.apps.apple.com/v1/catalog/us/apps"
APP_STORE_PAGE = "https://apps.apple.com/us/app/id{apple_id}"
_APP_STORE_MIN_SUMMARY_CHARS = 200

_URL_RE = re.compile(r"https?://[^\s\"'<>\\]+", re.IGNORECASE)
_EXCLUDED_POLICY_DOMAINS = (
    "apple.com",
    "mzstatic.com",
    "icloud.com",
    "wikipedia.org",
    "orbitz.com",
)

# Public bearer token used by App Store web — may need periodic refresh
AMP_API_BEARER = (
    "Bearer eyJhbGciOiJFUzI1NiIsInR5cCI6IkpXVCIsImtpZCI6IldlYlVTS2RLIn0."
    "eyJpc3MiOiJzdXBhIiwiaWF0IjoxNzM0MDk2MDAwLCJleHAiOjE3MzQxMDk2MDB9"
    ".placeholder"
)


def _clean_scraped_url(raw: str) -> str:
    return raw.rstrip(".,;)'\"\\")


def _is_privacy_policy_candidate(url: str) -> bool:
    lower = url.lower()
    if any(domain in lower for domain in _EXCLUDED_POLICY_DOMAINS):
        return False
    return "privacy" in lower or "/legal/" in lower


def _seller_domains(seller_url: str | None) -> set[str]:
    if not seller_url:
        return set()
    parsed = urlparse(seller_url)
    host = (parsed.netloc or "").lower().removeprefix("www.")
    if not host:
        return set()
    parts = host.split(".")
    root = ".".join(parts[-2:]) if len(parts) >= 2 else host
    return {host, root}


def _rank_privacy_url(url: str, seller_url: str | None = None) -> tuple[int, int]:
    lower = url.lower()
    score = 0
    if "/privacy" in lower:
        score += 4
    if "privacy-policy" in lower or "privacy_policy" in lower:
        score += 3
    if "/legal/" in lower:
        score += 2
    if lower.startswith("https://"):
        score += 1

    host = (urlparse(url).netloc or "").lower().removeprefix("www.")
    for domain in _seller_domains(seller_url):
        if host == domain or host.endswith("." + domain):
            score += 20
            break

    return (-score, len(url))


async def discover_privacy_policy_url(
    apple_id: str,
    seller_url: str | None = None,
) -> str | None:
    """
    Scrape the App Store product page for a developer privacy policy link.

    iTunes lookup no longer returns privacyPolicyUrl for most apps (2025+).
    """
    if not apple_id:
        return None

    page_url = APP_STORE_PAGE.format(apple_id=apple_id)
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        ),
        "Accept-Language": "en-US,en;q=0.9",
    }

    try:
        async with httpx.AsyncClient(timeout=20, follow_redirects=True, headers=headers) as client:
            resp = await client.get(page_url)
            resp.raise_for_status()
            html = resp.text
    except httpx.HTTPError as exc:
        logger.warning("App Store page fetch failed for %s: %s", apple_id, exc)
        return None

    candidates: list[str] = []
    seen: set[str] = set()
    for raw in _URL_RE.findall(html):
        url = _clean_scraped_url(raw)
        if url in seen or not _is_privacy_policy_candidate(url):
            continue
        seen.add(url)
        candidates.append(url)

    if not candidates:
        return None

    candidates.sort(key=lambda url: _rank_privacy_url(url, seller_url))
    return candidates[0]


async def fetch_app_store_privacy_summary(apple_id: str) -> str | None:
    """
    Extract App Store privacy nutrition label text from the product page.

    Fallback when developer policy pages are JavaScript-rendered and cannot
    be scraped with trafilatura (common for Meta apps).
    """
    if not apple_id:
        return None

    page_url = APP_STORE_PAGE.format(apple_id=apple_id)
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        ),
        "Accept-Language": "en-US,en;q=0.9",
    }

    try:
        async with httpx.AsyncClient(timeout=20, follow_redirects=True, headers=headers) as client:
            resp = await client.get(page_url)
            resp.raise_for_status()
            html = resp.text
    except httpx.HTTPError as exc:
        logger.warning("App Store privacy summary fetch failed for %s: %s", apple_id, exc)
        return None

    sections = [
        "App Privacy",
        "Data Used to Track You",
        "Data Linked to You",
        "Data Not Linked to You",
        "Privacy Policy",
    ]
    parts: list[str] = []
    for heading in sections:
        idx = html.find(heading)
        if idx < 0:
            continue
        chunk = html[idx : idx + 4000]
        text = re.sub(r"<script[^>]*>.*?</script>", " ", chunk, flags=re.S | re.I)
        text = re.sub(r"<style[^>]*>.*?</style>", " ", text, flags=re.S | re.I)
        text = re.sub(r"<[^>]+>", " ", text)
        text = re.sub(r"\s+", " ", text).strip()
        if len(text) > len(heading) + 20:
            parts.append(text)

    if not parts:
        return None

    summary = (
        "The following summary is derived from the App Store privacy nutrition label. "
        + " ".join(parts)
    )
    return summary if len(summary) >= _APP_STORE_MIN_SUMMARY_CHARS else None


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
        apple_id = str(result.get("trackId", ""))
        privacy_policy_url = result.get("privacyPolicyUrl")
        if not privacy_policy_url and apple_id:
            privacy_policy_url = await discover_privacy_policy_url(
                apple_id,
                seller_url=result.get("sellerUrl"),
            )

        return {
            "bundle_id": result.get("bundleId"),
            "app_name": result.get("trackName"),
            "developer_name": result.get("sellerName"),
            "app_store_url": result.get("trackViewUrl"),
            "icon_url": result.get("artworkUrl512") or result.get("artworkUrl100"),
            "category": result.get("primaryGenreName"),
            "privacy_policy_url": privacy_policy_url,
            "apple_id": apple_id,
            "seller_url": result.get("sellerUrl"),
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
