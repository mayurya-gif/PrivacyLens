import httpx
import trafilatura


async def fetch_policy_text(url: str) -> str | None:
    """Fetch and extract clean text from a privacy policy URL."""
    if not url:
        return None

    try:
        async with httpx.AsyncClient(
            timeout=30,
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
            html = resp.text
    except httpx.HTTPError:
        return None

    text = trafilatura.extract(html, include_comments=False, include_tables=False)
    if text and len(text.strip()) > 100:
        return text.strip()

    # Fallback: strip tags with trafilatura's bare extraction
    text = trafilatura.extract(html, no_fallback=False)
    return text.strip() if text else None
