import asyncio
import logging

import httpx
import trafilatura

logger = logging.getLogger(__name__)

FETCH_TIMEOUT_SECONDS = 15
MAX_HTML_BYTES = 1_500_000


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
    if text and len(text.strip()) > 100:
        return text.strip()

    text = await asyncio.to_thread(trafilatura.extract, html, no_fallback=False)
    return text.strip() if text else None
