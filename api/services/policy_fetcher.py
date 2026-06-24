import asyncio
import logging
from urllib.parse import urljoin, urlparse

import httpx
import trafilatura

from api.services.appstore import (
    discover_privacy_policy_url,
    fetch_app_store_privacy_summary,
    _rank_privacy_url,
)

logger = logging.getLogger(__name__)

FETCH_TIMEOUT_SECONDS = 15
MAX_HTML_BYTES = 1_500_000
MIN_POLICY_CHARS = 200

_COMMON_PRIVACY_PATHS = (
    "/privacy",
    "/privacy-policy",
    "/privacy-policy/",
    "/legal/privacy",
    "/legal/privacy/",
    "/legal/privacy-policy",
    "/legal/privacy-policy/",
    "/us/legal/privacy-policy/",
    "/en/privacy",
    "/en/privacy-policy",
    "/policy/privacy",
    "/policies/privacy",
    "/web/en-US/content/privacy.aspx",
)


async def fetch_policy_text(url: str) -> str | None:
    """Fetch and extract clean text from a privacy policy URL."""
    if not url:
        return None

    try:
        async with httpx.AsyncClient(
            timeout=FETCH_TIMEOUT_SECONDS,
            follow_redirects=True,
            headers={
                "User-Agent": (
                    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
                ),
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.9",
            },
        ) as client:
            resp = await client.get(url)
            resp.raise_for_status()
            html = resp.text[:MAX_HTML_BYTES]
    except httpx.HTTPError as exc:
        logger.warning("Policy fetch failed for %s: %s", url, exc)
        return None

    text = await asyncio.to_thread(
        trafilatura.extract,
        html,
        include_comments=False,
        include_tables=False,
    )
    if text and len(text.strip()) >= MIN_POLICY_CHARS:
        return text.strip()

    text = await asyncio.to_thread(trafilatura.extract, html, no_fallback=False)
    if text and len(text.strip()) >= MIN_POLICY_CHARS:
        return text.strip()

    return None


def _seller_origin(seller_url: str | None) -> str | None:
    if not seller_url:
        return None
    parsed = urlparse(seller_url)
    if not parsed.scheme or not parsed.netloc:
        return None
    return f"{parsed.scheme}://{parsed.netloc}"


def _candidate_policy_urls(
    policy_url: str | None,
    discovered_url: str | None,
    seller_url: str | None,
) -> list[str]:
    candidates: list[str] = []
    seen: set[str] = set()

    def add(url: str | None) -> None:
        if not url:
            return
        normalized = url.strip()
        if normalized and normalized not in seen:
            seen.add(normalized)
            candidates.append(normalized)

    add(policy_url)
    add(discovered_url)

    origin = _seller_origin(seller_url)
    if origin:
        for path in _COMMON_PRIVACY_PATHS:
            add(urljoin(origin + "/", path.lstrip("/")))

    candidates.sort(key=lambda url: _rank_privacy_url(url, seller_url))
    return candidates


async def resolve_policy_text(
    policy_url: str | None,
    apple_id: str | None = None,
    seller_url: str | None = None,
) -> tuple[str | None, str | None]:
    """
    Try multiple sources/URLs to obtain privacy policy text.

    Returns (policy_text, resolved_url).
    """
    discovered = (
        await discover_privacy_policy_url(apple_id, seller_url=seller_url)
        if apple_id
        else None
    )
    for url in _candidate_policy_urls(policy_url, discovered, seller_url):
        text = await fetch_policy_text(url)
        if text:
            return text, url

    if apple_id:
        summary = await fetch_app_store_privacy_summary(apple_id)
        if summary:
            return summary, discovered or policy_url

    return None, discovered or policy_url
